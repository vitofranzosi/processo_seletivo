"""A composição da página Equipe do Processo (250).

**Lê, e não decide.** Quem integra e quem atua vêm dos seletores da comissão; quem entra no GPS, de
`comissoes/application/acesso.py`; quem responde pelo que é do Edital e da unidade, do resolvedor da
`161` (`responsaveis.py`). A prontidão junta essas leituras com o que o Edital pede, e não grava
estado (FR-15301, FR-15318).
"""

from collections import Counter
from dataclasses import dataclass

from django.db.models import Count, Exists, Q
from django.urls import reverse
from django.utils.http import urlencode

from processo_seletivo.avaliacoes.application import selectors as avaliacoes
from processo_seletivo.avaliacoes.models import Atribuicao, Avaliacao, Impedimento
from processo_seletivo.comissoes.application import acesso, selectors
from processo_seletivo.comissoes.application.acesso import DEMONSTRACAO, SEM_CONTA
from processo_seletivo.comissoes.domain.etapas import etapa_vigente
from processo_seletivo.comissoes.models import AlocacaoAConferencia, Funcao, MembroComissao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import responsaveis
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import participantes_em_lote
from processo_seletivo.seguranca.application import acessos

PESSOAS, RESPONSABILIDADES = "pessoas", "responsabilidades"
#: A coluna da conferência na matriz: não é Etapa, e tem comando próprio (115).
CONFERENCIA = "conferencia"


@dataclass(frozen=True)
class Pendencia:
    """Uma coisa que falta, com a ação que a resolve ou quem a resolve (FR-15320)."""

    texto: str
    detalhe: str = ""
    acao: str = ""
    url: str = ""
    grave: bool = False


def endereco(processo, **parametros):
    return endereco_de(processo.id, **parametros)


def endereco_de(processo_id, **parametros):
    base = reverse("interface:comissao", args=[processo_id])
    limpos = {k: v for k, v in parametros.items() if v}
    return f"{base}?{urlencode(limpos)}" if limpos else base


def apta(membro):
    """Quem pode trabalhar: tem conta e não está suspensa (FR-15319)."""
    return membro.acesso is None or membro.acesso is DEMONSTRACAO


def nome_do(membro, nomes):
    return membro.display_label or nomes.get(membro.identity_subject, membro.identity_subject)


def identificar(membros):
    """O nome de cada membro, e o e-mail quando há homônimo (FR-15302).

    Uma consulta. `desambigua` é o que distingue dois iguais: o e-mail da conta, ou o próprio texto
    de quem não tem conta.
    """
    from django.contrib.auth import get_user_model

    from processo_seletivo.seguranca.application.acessos import nome_legivel

    contas = {
        c.username: c
        for c in get_user_model().objects.filter(
            username__in={
                m.identity_subject for m in membros if acesso.e_institucional(m.identity_subject)
            }
        )
    }
    nomes = {subject: nome_legivel(conta) for subject, conta in contas.items()}
    for membro in membros:
        membro.nome = nome_do(membro, nomes)
        conta = contas.get(membro.identity_subject)
        membro.email = conta.email if conta else ""
    vezes = Counter(m.nome.casefold() for m in membros)
    for membro in membros:
        repetido = vezes[membro.nome.casefold()] > 1
        membro.desambigua = (membro.email or membro.identity_subject) if repetido else ""
        membro.nome_inequivoco = (
            f"{membro.nome} ({membro.desambigua})" if membro.desambigua else membro.nome
        )
    return membros


def ler(processo, ator, *, edital_id="", busca="", so_sem_atribuicao=False, demonstracao=False):
    """Tudo o que a página mostra, sem consulta por membro (SC-8403)."""
    membros = identificar(selectors.membros(processo))
    acesso.marcar(membros, processo.institution_scope, demonstracao=demonstracao)
    por_id = {m.id: m for m in membros}
    organizacao = selectors.organizacao(processo)
    publicados = [g for g in organizacao if g["publicado"]]
    escolhido = next(
        (g for g in publicados if str(g["edital"].id) == str(edital_id)),
        publicados[0] if publicados else None,
    )
    conferencias = _conferencias(publicados)
    trabalho = avaliacoes.trabalho_nas_etapas(por_id)
    atuacao = _atuacao(publicados, conferencias)
    linhas = []
    if escolhido is not None:
        linhas = selectors.matriz(
            processo, busca=busca, edital_id=escolhido["edital"].id, organizada=organizacao
        )
        linhas = [
            _linha(linha, por_id, escolhido["edital"], conferencias, atuacao, trabalho)
            for linha in linhas["linhas"]
        ]
    elif membros:
        alvo = selectors.chave_de_leitura(busca) if busca else ""
        linhas = [
            _linha({"membro": m, "celulas": []}, por_id, None, conferencias, atuacao, trabalho)
            for m in membros
            if alvo in selectors.chave_de_leitura(f"{m.nome} {m.email} {m.identity_subject}")
        ]
    # Conta a comissão inteira, e não a busca: é a pergunta de quem monta uma banca grande.
    sem_atribuicao = sum(
        1 for m in membros if m.funcao != Funcao.PRESIDENTE and not atuacao.get(m.id)
    )
    if so_sem_atribuicao:
        linhas = [linha for linha in linhas if linha["sem_atribuicao"]]
    _outros_processos(processo, ator, linhas)
    colunas = (
        [_coluna(etapa, escolhido["edital"], por_id) for etapa in escolhido["etapas"]]
        if escolhido
        else []
    )
    aberto = processo.status not in PROCESSO_FINAL
    return {
        "processo": processo,
        "membros": membros,
        "presidentes": [m for m in membros if m.funcao == Funcao.PRESIDENTE],
        "editais": [g["edital"] for g in publicados],
        "sem_publicacao": [g["edital"] for g in organizacao if not g["publicado"]],
        "escolhido": escolhido["edital"] if escolhido else None,
        "colunas": _com_todas(colunas, linhas),
        "com_conferencia": bool(escolhido) and escolhido["edital"].id in conferencias["editais"],
        "linhas": linhas,
        "sem_atribuicao": sem_atribuicao,
        "so_sem_atribuicao": so_sem_atribuicao,
        "orfas": selectors.orfas(processo),
        "total_de_etapas": sum(len(g["etapas"]) for g in publicados),
        "aberto": aberto,
        "pendencias": (
            prontidao(processo, membros, publicados, trabalho) if aberto and membros else []
        ),
        "conferencias": conferencias,
        "atuacao": atuacao,
        "trabalho": trabalho,
    }


#: Os papéis de quem conduz o Edital, na ordem em que o trabalho passa de um ao outro.
PAPEIS_DO_EDITAL = ("elaborador", "homologador", "publicador", "julgador")


#: Os três sem os quais o Edital não sai. O julgador só faz falta se houver recurso.
PARA_PUBLICAR = PAPEIS_DO_EDITAL[:3]
AGORA = "Agora"
#: De quem é a vez no Edital que ainda vai à publicação. O que vem depois dela, na ordem acima, só
#: fará falta depois; o que veio antes já foi feito.
DE_QUEM_E_A_VEZ = {
    Edital.Status.EM_ELABORACAO: "elaborador",
    Edital.Status.EM_REVISAO: "homologador",
    Edital.Status.HOMOLOGADO: "publicador",
}
#: Quando cada papel faz falta sem Edital nenhum à espera dele.
SEM_EDITAL_A_ESPERA = {
    "elaborador": "Para retificar o Edital",
    "homologador": "Para retificar o Edital",
    "publicador": "Para divulgar resultados",
    "julgador": "Se houver recurso",
}


def papeis(processo):
    """Quem tem cada papel do Edital neste Processo, de onde vem e quando faz falta (259, 260).

    Diferença entre faltar agora e faltar depois: sem quem elabore, o Edital em elaboração não anda,
    e sem quem homologue, o enviado; sem quem julgue, nada para até haver recurso (FR-16406). Nada
    aqui impede ato nenhum.
    """
    catalogo = acessos.catalogo()
    quando = dict(SEM_EDITAL_A_ESPERA)
    situacoes = processo.editais.values_list("status", flat=True)
    vezes = {DE_QUEM_E_A_VEZ[s] for s in situacoes if s in DE_QUEM_E_A_VEZ}
    ainda = PARA_PUBLICAR[min(map(PARA_PUBLICAR.index, vezes)) :] if vezes else ()
    quando |= dict.fromkeys(ainda, "Para publicar o Edital") | dict.fromkeys(vezes, AGORA)
    quem = {papel: {} for papel in PAPEIS_DO_EDITAL}
    for vinculo in (
        acessos.que_valem(acessos.em_vigor())
        .filter(Q(processo__isnull=True) | Q(processo=processo))
        .filter(escopo=processo.institution_scope, papel__in=PAPEIS_DO_EDITAL)
        .select_related("pessoa")
        .order_by("pessoa__first_name", "pessoa__username")
    ):
        # Uma vez só quem tem o papel nos dois alcances: o da unidade já inclui este Processo.
        dela = quem[vinculo.papel].setdefault(
            vinculo.pessoa_id,
            {
                "subject": vinculo.pessoa.username,
                "nome": acessos.nome_legivel(vinculo.pessoa),
                "so_aqui": True,
            },
        )
        dela["so_aqui"] = dela["so_aqui"] and vinculo.processo_id is not None
    return [
        {
            "chave": papel,
            "papel": catalogo[papel][0],
            "pessoas": list(quem[papel].values()),
            "quando": quando[papel],
            "falta": papel in ainda and not quem[papel],
            # Só a falta que para o trabalho agora leva cor.
            "falta_agora": quando[papel] == AGORA and not quem[papel],
        }
        for papel in PAPEIS_DO_EDITAL
    ]


def _em_frase(nomes):
    if not nomes:
        return ""
    return nomes[0] if len(nomes) == 1 else f"{', '.join(nomes[:-1])} e {nomes[-1]}"


#: O que se diz de cada etapa do Edital que ainda vai à publicação (261): o verbo no infinitivo, a
#: terceira pessoa, e a frase com um Edital e com vários.
ETAPAS_ATE_A_PUBLICACAO = {
    Edital.Status.EM_ELABORACAO: (
        "elaborar",
        "elabora",
        "já pode ser elaborado",
        "já podem ser elaborados",
    ),
    Edital.Status.EM_REVISAO: (
        "homologar",
        "homologa",
        "aguarda homologação",
        "aguardam homologação",
    ),
    Edital.Status.HOMOLOGADO: (
        "publicar",
        "publica",
        "aguarda publicação",
        "aguardam publicação",
    ),
}


def _os_primeiros(nomes, quantos=3):
    resto = len(nomes) - quantos
    return _em_frase([*nomes[:quantos], f"mais {resto}"] if resto > 0 else nomes)


def orientacoes(processo, editais, *, da_pessoa=()):
    """O próximo passo dos Editais até a publicação, uma frase por etapa (260; 261, FR-16505).

    Os papéis são do Processo, e não do Edital: dezesseis em elaboração pedem uma frase só. A falta
    que para o trabalho vem antes. `da_pessoa` são os Editais cujo ato quem lê já recebe na página:
    deles se diz só o que ainda falta para publicar.
    """
    por_etapa = {}
    for edital in editais:
        if edital.status in ETAPAS_ATE_A_PUBLICACAO:
            por_etapa.setdefault(edital.status, []).append(edital)
    if not por_etapa:
        return []
    por_papel = {linha["chave"]: linha for linha in papeis(processo)}
    impedidas = _quem_nao_publica(por_etapa.get(Edital.Status.HOMOLOGADO, ()))
    saida = []
    for status in ETAPAS_ATE_A_PUBLICACAO:
        linha = por_papel[DE_QUEM_E_A_VEZ[status]]
        # Quem enviou e homologou não publica: por ela, o Edital continua parado.
        com, sem = {}, []
        for edital in por_etapa.get(status, ()):
            podem = [p for p in linha["pessoas"] if p["subject"] != impedidas.get(edital.id)]
            if podem:
                com[edital] = podem
            else:
                sem.append(edital)
        impedida = next((p["nome"] for p in linha["pessoas"] if sem), "")
        if sem:
            saida.append(_orientacao(status, linha, sem, falta=True, impedida=impedida))
        if com:
            nomes = {p["subject"]: p["nome"] for podem in com.values() for p in podem}
            saida.append(
                _orientacao(status, linha, list(com), quem=_os_primeiros(list(nomes.values())))
            )
    saida.sort(key=lambda dita: not dita["falta"])
    faltam = [linha["papel"] for linha in por_papel.values() if linha["falta"]]
    faltam = [papel for papel in faltam if papel not in {d["papel"] for d in saida if d["falta"]}]
    # Uma vez só, e na primeira: o resto do que falta para publicar.
    saida[0]["faltam"], saida[0]["faltam_varios"] = _em_frase(faltam), len(faltam) > 1
    saida[0]["sozinha"] = Edital.Status.EM_ELABORACAO in por_etapa and _uma_so(por_papel)
    da_pessoa = set(da_pessoa)
    for dita in saida:
        dita["da_pessoa"] = da_pessoa.issuperset(e.id for e in dita["editais"])
    # O que já está oferecido a quem lê, sem nada a acrescentar, não se repete.
    return [d for d in saida if not d["da_pessoa"] or d.get("faltam") or d.get("sozinha")]


def _orientacao(status, linha, editais, *, falta=False, quem="", impedida=""):
    verbo, faz, um, varios = ETAPAS_ATE_A_PUBLICACAO[status]
    return {
        "editais": editais,
        "edital": editais[0] if len(editais) == 1 else None,
        "verbo": verbo,
        "faz": faz,
        "frase": um if len(editais) == 1 else varios,
        "papel": linha["papel"],
        "falta": falta,
        "quem": quem,
        "impedida": impedida,
    }


def _quem_nao_publica(homologados):
    """`{edital: quem enviou e homologou}`, só onde é a mesma pessoa. Em lote (104)."""
    if not homologados:
        return {}
    return {
        edital_id: dele["elaborou"]
        for edital_id, dele in participantes_em_lote(homologados).items()
        if dele["elaborou"] and dele["elaborou"] == dele["homologou"]
    }


def _uma_so(por_papel):
    """Se os três papéis são de uma pessoa só: o Edital que ela levar até o fim, ela não publica."""
    de_cada = [{p["subject"] for p in por_papel[papel]["pessoas"]} for papel in PARA_PUBLICAR]
    return all(de_cada) and len(set().union(*de_cada)) == 1


def _conferencias(publicados):
    """Os Editais que pedem documento na convocação, e quem confere cada um."""
    editais = {g["edital"].id for g in publicados if g["pede_documento"]}
    if not editais:
        return {"editais": editais, "alocacoes": []}
    return {
        "editais": editais,
        "alocacoes": list(
            AlocacaoAConferencia.objects.filter(
                edital_id__in=editais, ativo=True, membro__ativo=True
            )
            .select_related("edital")
            .order_by("criado_em", "id")
        ),
    }


def _atuacao(publicados, conferencias):
    """`{membro_id: [o que faz]}`, em todos os Editais, na ordem da tela."""
    saida = {}
    for grupo in publicados:
        for etapa in grupo["etapas"]:
            for alocacao in etapa["alocacoes"]:
                saida.setdefault(alocacao.membro_id, []).append(
                    {
                        "tipo": "etapa",
                        "id": alocacao.id,
                        "nome": etapa["nome"],
                        "edital": grupo["edital"],
                        "etapa_id": etapa["id"],
                    }
                )
    for alocacao in conferencias["alocacoes"]:
        saida.setdefault(alocacao.membro_id, []).append(
            {
                "tipo": CONFERENCIA,
                "id": alocacao.id,
                "nome": "Conferência dos documentos",
                "edital": alocacao.edital,
                "perfil_id": alocacao.perfil_id,
            }
        )
    return saida


def _coluna(etapa, edital, por_id):
    aptas = sum(
        1 for a in etapa["alocacoes"] if a.membro_id in por_id and apta(por_id[a.membro_id])
    )
    return {
        "nome": etapa["nome"],
        "etapa_id": etapa["id"],
        "edital": edital,
        "chave": f"{edital.id}:{etapa['id']}",
        "aptas": aptas,
        "previstas": etapa["previstas"],
        "faltam": max(etapa["previstas"] - aptas, 0),
    }


def _com_todas(colunas, linhas):
    """Se a coluna inteira está marcada entre as linhas da tela: o que o botão dela oferece."""
    for indice, coluna in enumerate(colunas):
        # Menos quem preside: marcar a coluna é para quem avalia, como na inclusão em lote.
        avaliam = [linha for linha in linhas if linha["membro"].funcao != Funcao.PRESIDENTE]
        coluna["todas"] = bool(avaliam) and all(
            linha["celulas"][indice]["marcada"] for linha in avaliam
        )
    return colunas


def _linha(linha, por_id, edital, conferencias, atuacao, trabalho):
    membro = por_id[linha["membro"].id]
    faz = atuacao.get(membro.id, [])
    aqui = [f for f in faz if edital is not None and f["edital"].id == edital.id]
    dela = [f for f in aqui if f["tipo"] == CONFERENCIA]
    pendentes = sum(p for (m, _, _), (p, _) in trabalho.items() if m == membro.id)
    return {
        "membro": membro,
        "celulas": linha["celulas"],
        "confere": any(f["perfil_id"] is None for f in dela),
        # Só alguns Perfis: a coluna não a altera, e quem ajusta é a outra vista (EC-2).
        "confere_em_parte": sum(1 for f in dela if f["perfil_id"] is not None),
        "resumo": [f["nome"] for f in aqui],
        "outros_editais": sorted(
            {f"{f['edital'].number}/{f['edital'].year}" for f in faz if f not in aqui}
        ),
        "pendentes": pendentes,
        "sem_atribuicao": not faz and membro.funcao != Funcao.PRESIDENTE,
        "outros_processos": [],
    }


def _outros_processos(processo, ator, linhas):
    """Os outros Processos em andamento da pessoa, só para quem gere toda comissão da unidade.

    Quem só preside não vê o que não é do Processo dela.
    """
    if not linhas or not ator.can("comissao:gerir"):
        return
    por_subject = {}
    for subject, codigo in (
        MembroComissao.objects.filter(
            ativo=True,
            identity_subject__in=[linha["membro"].identity_subject for linha in linhas],
            processo__institution_scope=processo.institution_scope,
        )
        .exclude(processo=processo)
        .exclude(processo__status__in=PROCESSO_FINAL)
        .order_by("processo__institutional_code")
        .values_list("identity_subject", "processo__institutional_code")
    ):
        por_subject.setdefault(subject, []).append(codigo)
    for linha in linhas:
        linha["outros_processos"] = por_subject.get(linha["membro"].identity_subject, [])


# --- a prontidão -----------------------------------------------------------------------------


def _n(quantas, um, varios):
    return f"{quantas} {um if quantas == 1 else varios}"


def _faltam(quantas):
    return ("Falta " if quantas == 1 else "Faltam ") + _n(quantas, "pessoa apta", "pessoas aptas")


def _do_edital(nome, edital, varios):
    return f"{nome} ({edital.number}/{edital.year})" if varios else nome


def prontidao(processo, membros, publicados, trabalho):
    """O que falta para a equipe trabalhar, do mais grave ao menos (FR-15318)."""
    por_id = {m.id: m for m in membros}
    varios = len(publicados) > 1
    saida = [*_paradas(processo, publicados, varios)]
    # A regra de quem conduz tem um dono só (227): a página pergunta, e não a refaz.
    tem_presidencia, sem_acesso = selectors.situacao_da_presidencia(processo)
    if not tem_presidencia:
        saida.append(
            Pendencia(
                "Falta escolher quem preside",
                "Sem presidência, nenhuma Etapa recebe avaliador.",
                "Escolher a presidência",
                endereco(processo, painel="presidencia"),
                grave=True,
            )
        )
    elif sem_acesso:
        saida.append(
            Pendencia(
                "A presidência está com o acesso suspenso",
                "Enquanto durar, os Gestores da unidade respondem pela condução.",
                "Escolher a presidência",
                endereco(processo, painel="presidencia"),
                grave=True,
            )
        )
    impedidas = _impedidas(processo, membros)
    for grupo in publicados:
        saida += _das_etapas(processo, grupo, por_id, impedidas, varios)
    return [*saida, *_quem_nao_entra(processo, membros, trabalho)]


def _das_etapas(processo, grupo, por_id, impedidas, varios):
    """O que falta nas Etapas de um Edital. **As sem ninguém vêm numa linha só**: dez iguais,
    no começo do certame, empurravam a tabela que as resolve para fora da tela."""
    edital = grupo["edital"]
    saida, sem_ninguem = [], []
    for etapa in grupo["etapas"]:
        coluna = _coluna(etapa, edital, por_id)
        nome = _do_edital(etapa["nome"], edital, varios)
        alvo = endereco(processo, edital=edital.id) + f"#etapa-{etapa['id']}"
        if not etapa["alocacoes"]:
            sem_ninguem.append((etapa, alvo))
            continue
        if coluna["faltam"]:
            pede = etapa["previstas"]
            saida.append(
                Pendencia(
                    f"{nome}: {_faltam(coluna['faltam']).lower()}",
                    f"O Edital pede {pede} avaliações por inscrição." if pede > 1 else "",
                    "Designar avaliadores",
                    alvo,
                )
            )
            continue
        sem_gente = _sem_quem_possa(edital, etapa, por_id, impedidas)
        if sem_gente:
            saida.append(
                Pendencia(
                    f"{nome}: {_n(sem_gente, 'inscrição', 'inscrições')} sem avaliador possível, "
                    "por impedimento",
                    "",
                    "Designar avaliadores",
                    alvo,
                )
            )
    if sem_ninguem:
        nomes = ", ".join(etapa["nome"] for etapa, _ in sem_ninguem)
        um = len(sem_ninguem) == 1
        titulo = nomes if um else f"{len(sem_ninguem)} Etapas"
        saida.insert(
            0,
            Pendencia(
                f"{_do_edital(titulo, edital, varios)}: sem avaliador designado",
                "" if um else nomes + ".",
                "Designar avaliadores",
                sem_ninguem[0][1],
            ),
        )
    return saida


def _paradas(processo, publicados, varios):
    """As avaliações de quem saiu da Etapa (248), só onde há alguma: o resto não custa nada."""
    from processo_seletivo.resultados.application.prontidao import panorama_da_etapa

    com_parada = set(
        Atribuicao.objects.filter(edital__processo=processo, ativo=True)
        .exclude(avaliacao__estado=Avaliacao.Estado.CONCLUIDA)
        .exclude(Exists(avaliacoes.alocacao_do_membro()))
        .values_list("edital_id", "etapa_id")
        .annotate(total=Count("id"))
        .order_by()
        .values_list("edital_id", "etapa_id")
    )
    saida = []
    for grupo in publicados:
        edital = grupo["edital"]
        for etapa in grupo["etapas"]:
            if (edital.id, etapa["id"]) not in com_parada:
                continue
            panorama = panorama_da_etapa(
                edital=edital, etapa=etapa_vigente(edital, etapa["id"]), exigir_periodo=False
            )
            pessoas = avaliacoes.avaliacoes_paradas(
                edital=edital, etapa_id=etapa["id"], resolvidas=panorama["resultados"]
            )
            quantas = sum(len(p["atribuicoes"]) for p in pessoas)
            if quantas:
                saida.append(
                    Pendencia(
                        f"{_n(quantas, 'avaliação parada', 'avaliações paradas')} em "
                        + _do_edital(etapa["nome"], edital, varios),
                        "Estavam com quem não está mais na Etapa, e ninguém pode concluí-las.",
                        "Redistribuir avaliações",
                        reverse("interface:distribuicao", args=[edital.id, etapa["id"]])
                        + "#avaliacoes-paradas",
                        grave=True,
                    )
                )
    return saida


def _impedidas(processo, membros):
    """`{(edital, inscrição): {subject}}` dos impedimentos de quem está na equipe."""
    saida = {}
    for subject, edital_id, inscricao_id in Impedimento.objects.filter(
        identity_subject__in=[m.identity_subject for m in membros],
        inscricao__edital__processo=processo,
        inscricao__status=Inscricao.Status.SUBMETIDA,
    ).values_list("identity_subject", "inscricao__edital_id", "inscricao_id"):
        saida.setdefault((edital_id, inscricao_id), set()).add(subject)
    return saida


def _sem_quem_possa(edital, etapa, por_id, impedidas):
    """Quantas inscrições a Etapa não consegue avaliar com quem está nela, por impedimento."""
    from processo_seletivo.resultados.application.prontidao import panorama_da_etapa

    aptas = {
        por_id[a.membro_id].identity_subject
        for a in etapa["alocacoes"]
        if a.membro_id in por_id and apta(por_id[a.membro_id])
    }
    criticas = {
        inscricao
        for (edital_id, inscricao), quem in impedidas.items()
        if edital_id == edital.id and len(aptas - quem) < etapa["previstas"]
    }
    if not criticas:
        return 0
    # Só a que participa da Etapa e ainda não tem Resultado: a eliminada antes não espera ninguém.
    panorama = panorama_da_etapa(
        edital=edital, etapa=etapa_vigente(edital, etapa["id"]), exigir_periodo=False
    )
    return len((criticas & set(panorama["participantes"])) - set(panorama["resultados"]))


def _quem_nao_entra(processo, membros, trabalho):
    saida, quem_resolve = [], None
    for membro in membros:
        if apta(membro):
            continue
        pendentes = sum(p for (m, _, _), (p, _) in trabalho.items() if m == membro.id)
        detalhe = membro.acesso.resolve
        if membro.acesso is acesso.SUSPENSA_NA_UNIDADE:
            # Pelo nome, para não procurar a quem pedir; uma consulta, e só quando há alguém assim.
            if quem_resolve is None:
                quem_resolve = ", ".join(
                    acesso.quem_administra_os_acessos(processo.institution_scope)
                )
            detalhe += f" Fale com {quem_resolve}." if quem_resolve else ""
        if pendentes:
            detalhe = (
                f"Tem {_n(pendentes, 'avaliação pendente', 'avaliações pendentes')}. {detalhe}"
            )
        saida.append(
            Pendencia(
                f"{membro.nome_inequivoco}: {membro.acesso.texto}",
                detalhe,
                "Remover" if membro.acesso is SEM_CONTA else "Substituir",
                endereco(
                    processo,
                    pessoa=membro.id,
                    ato="" if membro.acesso is SEM_CONTA else "substituir",
                )
                + "#painel-da-equipe",
                grave=bool(pendentes),
            )
        )
    return saida


# --- por responsabilidade --------------------------------------------------------------------


def por_responsabilidade(contexto, ator):
    """O que é do Processo, do Edital, de cada Etapa e da unidade (FR-15322)."""
    from processo_seletivo.formalizacao.domain.autorizacao import pode_designar
    from processo_seletivo.interface import andamento

    edital = contexto["escolhido"]
    por_id = {m.id: m for m in contexto["membros"]}
    niveis = [
        {
            "titulo": "Do Processo",
            "nota": "Vale para todos os Editais deste Processo.",
            "linhas": [
                {
                    "nome": "Presidência",
                    "quem": [m.nome_inequivoco for m in contexto["presidentes"]],
                    "falta": "" if contexto["presidentes"] else "Falta escolher quem preside",
                    "acao": "Alterar a presidência",
                    "url": endereco(contexto["processo"], painel="presidencia")
                    + "#painel-da-equipe",
                }
            ],
        }
    ]
    if edital is None:
        return niveis
    bases = responsaveis.ler(edital)
    colunas = {c["etapa_id"]: c for c in contexto["colunas"]}
    da_etapa = {}
    for membro_id, faz in contexto["atuacao"].items():
        for item in faz:
            if item["tipo"] == "etapa" and item["edital"].id == edital.id and membro_id in por_id:
                da_etapa.setdefault(item["etapa_id"], []).append(por_id[membro_id])
    niveis.append(
        {
            "titulo": f"De cada Etapa do Edital {edital.number}/{edital.year}",
            "nota": "Quem avalia. Vale para todos os Perfis do Edital.",
            "linhas": [
                {
                    "nome": coluna["nome"],
                    "quem": [
                        m.nome_inequivoco
                        for m in sorted(da_etapa.get(etapa_id, []), key=lambda m: m.nome.casefold())
                    ],
                    "falta": (_faltam(coluna["faltam"]) if coluna["faltam"] else ""),
                    "acao": "Designar avaliadores",
                    "url": endereco(contexto["processo"], edital=edital.id) + f"#etapa-{etapa_id}",
                }
                for etapa_id, coluna in colunas.items()
            ],
        }
    )
    do_edital = []
    designa = pode_designar(ator, edital) is not None
    do_edital.append(
        {
            "nome": "Recebimento dos documentos para a formalização",
            "quem": [p.nome for p, _ in bases.designacoes],
            "nota": ""
            if designa
            else "Quem designa é a presidência ou a administração de acessos.",
            "acao": "Designar" if designa else "",
            "url": reverse("interface:formalizacao-definicao", args=[edital.id]) if designa else "",
        }
    )
    niveis.append(
        {
            "titulo": f"Do Edital {edital.number}/{edital.year}",
            "nota": "",
            # Quem confere os documentos se lê e se altera no mesmo lugar, dentro deste nível.
            "traz_a_conferencia": True,
            "linhas": do_edital,
        }
    )
    niveis.append(
        {
            "titulo": "Da unidade",
            "nota": "Papéis que valem para todos os Processos, concedidos pela administração de "
            "acessos.",
            "linhas": [
                {
                    "nome": nome,
                    "quem": [p.nome for p in bases.por_papel.get(papel, ())],
                    "falta": "" if bases.por_papel.get(papel) else "Ninguém com o papel registrado",
                }
                for nome, papel in (
                    ("Publicação de resultados", andamento.PUBLICA),
                    ("Julgamento de recursos", andamento.JULGA),
                )
            ],
        }
    )
    return niveis


# --- reaproveitar ----------------------------------------------------------------------------


def processos_para_reaproveitar(processo, ator):
    """Os Processos da unidade com equipe, que a pessoa gere ou preside (FR-15324)."""
    from processo_seletivo.processos.models import ProcessoSeletivo

    consulta = ProcessoSeletivo.objects.filter(
        institution_scope=processo.institution_scope, membros_da_comissao__ativo=True
    ).exclude(pk=processo.pk)
    if not ator.can("comissao:gerir"):
        consulta = consulta.filter(
            Exists(
                MembroComissao.objects.filter(
                    processo_id=_ref("pk"),
                    identity_subject=ator.subject,
                    ativo=True,
                    funcao=Funcao.PRESIDENTE,
                )
            )
        )
    return list(
        consulta.annotate(pessoas=Count("membros_da_comissao", distinct=True)).order_by(
            "-created_at", "id"
        )[:30]
    )


def _ref(campo):
    from django.db.models import OuterRef

    return OuterRef(campo)


def equipe_a_trazer(origem, processo, *, demonstracao):
    """As pessoas da origem com as funções que existem aqui, reconferidas agora (FR-15325).

    A Etapa casa pelo nome: a identidade é de cada Edital. O que não existe aqui é dito, e não vem.
    A conferência dos documentos e a designação da formalização não entram na lista: dão acesso a
    documento, e se decidem a cada Edital.
    """
    pessoas = identificar(selectors.membros(origem))
    acesso.marcar(pessoas, processo.institution_scope, demonstracao=demonstracao)
    aqui = {}
    for grupo in selectors.organizacao(processo):
        for etapa in grupo["etapas"]:
            aqui.setdefault(selectors.chave_de_leitura(etapa["nome"]), []).append(
                f"{grupo['edital'].id}:{etapa['id']}"
            )
    por_membro = selectors.etapas_por_membro(origem)
    ja = {m.identity_subject for m in selectors.membros(processo)}
    tem_presidencia = selectors.tem_presidente(processo)
    saida = []
    for membro in pessoas:
        nomes = dict.fromkeys(item["nome"] for item in por_membro.get(membro.id, []))
        saida.append(
            {
                "membro": membro,
                "ja_integra": membro.identity_subject in ja,
                "pode": apta(membro),
                "presidia": membro.funcao == Funcao.PRESIDENTE,
                "pode_presidir": membro.funcao == Funcao.PRESIDENTE and not tem_presidencia,
                "etapas": [
                    {"nome": nome, "chaves": aqui[selectors.chave_de_leitura(nome)]}
                    for nome in nomes
                    if selectors.chave_de_leitura(nome) in aqui
                ],
                "nao_vem": [n for n in nomes if selectors.chave_de_leitura(n) not in aqui],
            }
        )
    return saida
