"""A situação de uma Etapa de avaliação, em palavras: o que falta e o que fazer (293).

**Nenhuma regra aqui.** O que a Etapa pede, e de quem, é da derivação do Centro
(`andamento.da_etapa`), com os nomes dele; os números são os do resumo da distribuição (`012`,
`013`). Este módulo escolhe a frase, põe a ação da vez na frente e diz o que mais já pode ser feito.

**A ação é oferecida onde o comando a aceita** (FR-20001). A tela oferecia "Propor distribuição" sem
ninguém designado, sem nada a distribuir e com o Processo encerrado, e o clique só levava à recusa.
O contrário também vale: o que o comando aceita continua ao alcance, mesmo quando não é a vez.
"""

from dataclasses import dataclass

from django.urls import reverse

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import providencias as prov
from processo_seletivo.interface.andamento import _n
from processo_seletivo.resultados.application import prontidao

#: As ações que são um formulário desta tela; as outras são um link.
DISTRIBUIR, CONSOLIDAR = "distribuir", "consolidar"


@dataclass(frozen=True)
class Acao:
    rotulo: str
    url: str = ""
    forma: str = ""


@dataclass(frozen=True)
class Situacao:
    frase: str
    complemento: tuple = ()
    acao: Acao | None = None
    #: O que mais já pode ser feito, com os nomes do Centro.
    tambem: tuple = ()
    #: Processo encerrado ou cancelado: nenhum ato é oferecido.
    so_consulta: bool = False
    #: Os formulários que a tela desenha: só onde o comando aceita.
    distribui: bool = False
    consolida: bool = False
    #: Todo participante já tem resultado: a tela mostra o próximo passo do Edital.
    concluida: bool = False


def explicar(
    edital, etapa_id, *, resumo, lida, carga, final="", bloqueio=None, em_curso=False, minhas=0
):
    """A `Situacao` da Etapa. `lida` é o que `andamento.da_etapa` devolve.

    `final` é o estado do Processo que já não aceita ato ("encerrado", "cancelado"); `em_curso`, as
    inscrições ainda abertas: é a única espera em que o comando recusa distribuir e consolidar.
    `minhas`, as avaliações da própria pessoa: o Centro as cala em algumas esperas, e a Mesa não.
    """
    celula, providencias, sem_efeito = lida
    total = resumo["inscricoes"]
    if final:
        pendentes = pendentes_de(resumo)
        return Situacao(
            f"Processo {final}. Esta tela é só para consulta.",
            (f"{_n(pendentes, 'inscrição ficou', 'inscrições ficaram')} sem avaliação.",)
            if pendentes
            else (),
            so_consulta=True,
        )
    abertas = max(total - (resumo.get("consolidadas") or 0), 0)
    # **Só as inscrições abertas impedem distribuir.** A Etapa que espera o corte de um Perfil já
    # recebe as inscrições do outro, e o resumo só conta quem participa.
    sem_avaliador = resumo["carentes_abertas"]
    distribui = bool(carga and sem_avaliador) and not em_curso
    praticaveis, impedidas, de_outros = [], [], []
    for item in prov.ordenar(prov.agrupar(providencias)):
        if item.grupo == prov.EM_ESPERA:
            impedidas.append(item)
            continue
        acao = _acao_de(item, edital, etapa_id)
        if acao.url or acao.forma:
            praticaveis.append((item, acao))
        elif item.natureza != a.AVALIAR:
            # O ato é de outro papel: dito, e não oferecido num botão sem destino.
            de_outros.append(item)
    # As que o vídeo não confirmou estão prontas e não se consolidam: vão à entrevista (166).
    a_encaminhar = sum(
        item.contagem or 0 for item, _ in praticaveis if item.ato.startswith("Encaminhar ")
    )
    prontas = (resumo.get("prontas") or 0) - a_encaminhar
    consolida = prontas > 0 and not bloqueio and not em_curso
    formas = {outra.forma for _, outra in praticaveis}
    tambem = [outra for _, outra in praticaveis[1:]]
    acao = praticaveis[0][1] if praticaveis else None
    # O que o comando aceita e o Centro não cobra agora: a Etapa impedida de consolidar ainda se
    # distribui, e a que espera o corte de um Perfil já tem inscrições do outro (FR-20001).
    da_vez = praticaveis[0][0] if praticaveis else None
    extra = []
    if distribui and DISTRIBUIR not in formas:
        extra.append(Acao(_conferir_a_distribuicao(sem_avaliador), forma=DISTRIBUIR))
    if consolida and CONSOLIDAR not in formas:
        extra.append(Acao(_consolidar(prontas), forma=CONSOLIDAR))
    if minhas and not any(item.natureza == a.AVALIAR for item, _ in praticaveis):
        url = reverse("interface:minha-etapa", args=[edital.id, etapa_id])
        extra.append(Acao(a.ato_de_avaliar(minhas), url))
    if acao is None:
        acao = _saida_da_espera(impedidas)
    # Com o corte para trás, quem participa ainda pode mudar: distribuir é aceito, e não é a vez.
    corte_para_tras = any(item.natureza == a.CORTE for item in impedidas)
    distribui_primeiro = (
        acao is None and not corte_para_tras and bool(extra) and extra[0].forma == DISTRIBUIR
    )
    if distribui_primeiro:
        acao = extra.pop(0)
    # Com gente esperando a Etapa anterior ou o corte, a Etapa não terminou.
    concluida = (
        bool(total)
        and not abertas
        and not praticaveis
        and not (resumo.get("aguardando_anterior") or 0)
    )
    frase, complemento = _frase(
        celula,
        da_vez,
        impedidas,
        resumo,
        sem_avaliador=sem_avaliador,
        prontas=prontas,
        concluida=concluida,
        distribui=distribui_primeiro,
    )
    complemento += [f"{item.nome}: com {_minuscula(item.texto_do_papel)}." for item in de_outros]
    if sem_efeito:
        complemento.append("Nenhum ato do GPS depende do resultado desta Etapa.")
    return Situacao(
        frase,
        tuple(complemento),
        acao=acao,
        tambem=(*tambem, *extra),
        distribui=distribui,
        consolida=consolida,
        concluida=concluida,
    )


def pendentes_de(resumo):
    """As inscrições que ainda esperam avaliação: nem avaliadas, nem consolidadas sem ela."""
    return max(resumo["inscricoes"] - resumo["avaliadas"] - resumo["sem_avaliacao"], 0)


def numeros(resumo):
    """Inscrições, avaliadas e pendentes, e a parte das avaliações já concluída (FR-20003).

    **As avaliações, e não as inscrições**, na parte concluída: com duas por inscrição, a que já tem
    uma está a meio caminho. Arredonda para baixo, para 100% ser só quando acabou.
    """
    previstas = (resumo["inscricoes"] - resumo["sem_avaliacao"]) * resumo["previstas"]
    return {
        "total": resumo["inscricoes"],
        "avaliadas": resumo["avaliadas"],
        "pendentes": pendentes_de(resumo),
        "sem_avaliacao": resumo["sem_avaliacao"],
        "parte": 100 * resumo["conclusoes"] // previstas if previstas else None,
    }


#: O filtro "Mostrar" da lista: as contagens da `012` e da `013`, só as que existem (FR-20003).
GRUPOS = (
    ("cobertura", "carente", "carentes_abertas", "Sem avaliador suficiente"),
    ("cobertura", "incompleta", None, "Com parte dos avaliadores"),
    ("prontidao", prontidao.PRONTA, "prontas", "Prontas para consolidar"),
    ("prontidao", prontidao.NAO_CONSOLIDAVEL, "nao_consolidaveis", "Ainda não consolidáveis"),
    ("prontidao", prontidao.REAVALIACAO, "reavaliacoes", "Com reavaliação determinada"),
    ("prontidao", prontidao.CONSOLIDADA, "consolidadas", "Já consolidadas"),
    (
        "prontidao",
        prontidao.AGUARDANDO_ANTERIOR,
        "aguardando_anterior",
        "Aguardando a Etapa anterior",
    ),
    ("prontidao", prontidao.ELIMINADA_ANTES, "eliminadas_antes", "Eliminadas antes"),
    ("prontidao", prontidao.FORA_DO_CORTE, "fora_do_corte", "Fora do corte"),
    ("prontidao", prontidao.FORA_DO_ALCANCE, "fora_do_alcance", "Fora do alcance desta Etapa"),
)


def grupos(resumo, *, cobertura="", prontidao_="", mostrar=""):
    """`[(valor, rótulo, quantas, escolhido)]` do filtro. O escolhido aparece mesmo com zero."""
    escolhido = mostrar or (f"cobertura:{cobertura}" if cobertura else "")
    escolhido = escolhido or (f"prontidao:{prontidao_}" if prontidao_ else "")
    saida = []
    for campo, valor, contagem, rotulo in GRUPOS:
        chave = f"{campo}:{valor}"
        if contagem is None:
            # Só com mais de um avaliador por inscrição há parte deles.
            quantas = resumo["carentes"] - resumo["sem_nenhum"] if resumo["previstas"] > 1 else 0
        else:
            quantas = resumo.get(contagem) or 0
        if valor == prontidao.NAO_CONSOLIDAVEL and resumo.get("aguardando_pareceres"):
            # Na Etapa colegiada, as que só esperam os pareceres (165, FR-7079).
            rotulo = f"{rotulo}, {resumo['aguardando_pareceres']} aguardando pareceres"
        if quantas or chave == escolhido:
            saida.append((chave, rotulo, quantas, chave == escolhido))
    antigos = {
        "cobertura:sem_nenhum": ("Sem nenhum avaliador", resumo["sem_nenhum"]),
        "cobertura:completa": ("Com todos os avaliadores", resumo["completas"]),
        "cobertura:avaliacao_pendente": ("Com avaliação pendente", resumo["sem_conclusao"]),
    }
    if escolhido in antigos:
        rotulo, quantas = antigos[escolhido]
        saida.append((escolhido, rotulo, quantas, True))
    return saida


def em_ordem_do_que_falta(carga):
    """A carga com o nome, quem tem mais pendências primeiro (FR-20004).

    Só a ordem e a parte concluída: nenhuma classificação de quem avalia (D-003).
    """
    nomes = nomes_dos_membros([linha["membro"] for linha in carga])
    linhas = [
        {
            **linha,
            "nome": nomes[linha["membro"].id],
            "parte": 100 * linha["concluidas"] // linha["atribuidas"]
            if linha["atribuidas"]
            else None,
        }
        for linha in carga
    ]
    return sorted(linhas, key=lambda linha: (-linha["pendentes"], linha["nome"].casefold()))


def nomes_dos_membros(membros):
    """`{id: nome}`: o rótulo, ou o nome da pessoa, e não `pessoa-<uuid>` (107, FR-3150)."""
    from processo_seletivo.seguranca.application.acessos import nomes_dos_autores
    from processo_seletivo.seguranca.autenticacao import PREFIXO_DO_IDENTIFICADOR

    # Uma consulta, e só se alguém não tem rótulo.
    sem_rotulo = [
        m.identity_subject
        for m in membros
        if not m.display_label and m.identity_subject.startswith(PREFIXO_DO_IDENTIFICADOR)
    ]
    nomes = nomes_dos_autores(sem_rotulo) if sem_rotulo else {}
    return {
        m.id: m.display_label or nomes.get(m.identity_subject, m.identity_subject) for m in membros
    }


def quem_filtra(avaliadores, sairam, escolhido):
    """`[(identificador, nome, escolhido)]` do filtro: quem avalia, quem saiu e o que veio no link.

    Sem quem saiu, o link antigo filtrava e o campo não dizia por quem, e filtrar de novo perdia a
    escolha (FR-20007).
    """
    nomes = {linha["membro"].identity_subject: linha["nome"] for linha in avaliadores}
    fora = nomes_dos_membros(sairam)
    for membro in sairam:
        nomes.setdefault(membro.identity_subject, f"{fora[membro.id]} (saiu da Etapa)")
    if escolhido:
        nomes.setdefault(escolhido, escolhido)
    return [
        (quem, nome, quem == escolhido)
        for quem, nome in sorted(nomes.items(), key=lambda par: par[1].casefold())
    ]


def _consolidar(quantas):
    # O clique abre a conferência, e é o que o rótulo diz: o ato que não se desfaz vem depois dela.
    if quantas == 1:
        return "Conferir e consolidar a inscrição pronta"
    return f"Conferir e consolidar as {quantas}"


def _conferir_a_distribuicao(quantas):
    if quantas == 1:
        return "Conferir a distribuição da inscrição"
    return f"Conferir a distribuição das {quantas}"


def _acao_de(item, edital, etapa_id):
    """O gesto de cada ato do Centro **nesta** tela: o formulário dela, a lista, ou a outra tela."""
    aqui = reverse("interface:distribuicao", args=[edital.id, etapa_id])
    if item.natureza == a.DISTRIBUIR and item.ato.startswith("Distribuir ") and item.url:
        return Acao(_conferir_a_distribuicao(item.contagem or 0), forma=DISTRIBUIR)
    if item.natureza == a.CONSOLIDAR and item.ato.startswith("Consolidar ") and item.url:
        return Acao(_consolidar(item.contagem or 0), forma=CONSOLIDAR)
    lista = {
        a.REAVALIAR: f"?prontidao={prontidao.REAVALIACAO}#inscricoes",
        a.CONSOLIDAR: f"?prontidao={prontidao.NAO_CONSOLIDAVEL}#inscricoes",
        a.DISTRIBUIR: "?pendentes=1#inscricoes",
    }
    url = item.url
    if url == aqui and item.natureza in lista:
        # O Centro traz para cá; daqui, o caminho é a lista das inscrições do ato.
        url = f"{aqui}{lista[item.natureza]}"
    return Acao(item.nome, url or item.url_da_saida)


def _saida_da_espera(impedidas):
    """O caminho de quem resolve o que impede, quando é a própria pessoa (196, FR-9818)."""
    for item in impedidas:
        if item.url_da_saida:
            return Acao(
                "Abrir a Equipe do Processo" if item.natureza == a.ALOCAR else "Retificar o Edital",
                item.url_da_saida,
            )
    return None


def _frase(celula, primeiro, impedidas, resumo, *, sem_avaliador, prontas, concluida, distribui):
    """`(frase, [complemento])`. `primeiro` é a providência da ação da vez, ou `None`."""
    total = resumo["inscricoes"]
    natureza = primeiro.natureza if primeiro else None
    ato = primeiro.ato if primeiro else ""
    contagem = (primeiro.contagem or 0) if primeiro else 0
    complemento = []
    # Dois pareceres por inscrição mudam a leitura de todo número da tela.
    if resumo["previstas"] > 1:
        complemento.append(f"Cada inscrição recebe {resumo['previstas']} avaliações.")
    if primeiro is not None or distribui:
        complemento += [_da_espera(item) for item in impedidas]
    if distribui:
        if celula is not None and celula.situacao == a.DEPOIS:
            complemento.append(f"Outras esperam: {_ponto(celula.razao)}")
        return _falta_distribuir(sem_avaliador, resumo), complemento
    if natureza == a.REAVALIAR:
        frase = _n(
            contagem,
            "reavaliação determinada por recurso a cumprir.",
            "reavaliações determinadas por recurso a cumprir.",
        )
        # Vale antes de distribuir, durante a avaliação e quando falta consolidar.
        return frase, [
            *complemento,
            "Outro avaliador refaz a avaliação, e ela se consolida pela lista, uma a uma.",
        ]
    if natureza == a.ALOCAR:
        return _ponto(_maiuscula(primeiro.razao)), complemento
    if natureza == a.DISTRIBUIR and ato.startswith("Distribuir "):
        return _falta_distribuir(contagem, resumo), complemento
    if natureza == a.DISTRIBUIR and ato.startswith("Redistribuir "):
        quantas = _n(contagem, "inscrição está", "inscrições estão")
        return f"{quantas} com quem saiu desta Etapa.", complemento
    if natureza == a.CONSOLIDAR and ato.startswith("Consolidar "):
        if prontas == total - (resumo.get("consolidadas") or 0):
            return (
                "A inscrição foi avaliada. Falta consolidar o resultado."
                if prontas == 1
                else f"As {prontas} inscrições foram avaliadas. Falta consolidar os resultados.",
                complemento,
            )
        podem = _n(
            prontas, "inscrição já pode ser consolidada", "inscrições já podem ser consolidadas"
        )
        return f"{podem}.", complemento
    if natureza == a.AVALIAR:
        return f"{_n(contagem, 'avaliação espera', 'avaliações esperam')} por você.", complemento
    if primeiro is not None:
        razao = [_ponto(_maiuscula(primeiro.razao))] if primeiro.razao else []
        return f"{primeiro.nome}.", [*complemento, *razao]
    if impedidas:
        primeira, *outras = impedidas
        complemento += [_da_espera(item) for item in outras]
        if primeira.natureza == a.DISTRIBUIR:
            razao = _ponto(_maiuscula(primeira.razao))
            return "Ainda não é possível distribuir esta Etapa.", [*complemento, razao]
        return _da_espera(primeira), complemento
    if concluida:
        return f"Etapa concluída: {total} de {total} com resultado.", complemento
    # Quem espera a Etapa anterior e quem espera o corte: a mesma contagem do panorama.
    esperam = resumo.get("aguardando_anterior") or 0
    if total and esperam and not resumo["inscricoes"] - (resumo.get("consolidadas") or 0):
        quantas = _n(esperam, "inscrição ainda espera", "inscrições ainda esperam")
        razao = celula.razao if celula is not None and celula.situacao == a.DEPOIS else ""
        complemento += [_ponto(_maiuscula(razao))] if razao else []
        return f"{total} de {total} com resultado, e {quantas} a vez.", complemento
    if celula is not None and celula.situacao == a.DEPOIS:
        return _ponto(_maiuscula(celula.razao)), complemento
    pendentes = pendentes_de(resumo)
    if pendentes and not sem_avaliador:
        quantas = _n(pendentes, "inscrição", "inscrições")
        return f"{quantas} em avaliação. Nada depende de você agora.", complemento
    if not total:
        if esperam:
            quantas = _n(esperam, "inscrição aguarda", "inscrições aguardam")
            return f"{quantas} o resultado da Etapa anterior.", complemento
        return "Nenhuma inscrição participa desta Etapa.", complemento
    # Participantes sem conclusão, sem avaliação a fazer e sem providência: a lista diz por quê.
    return "Veja na lista o que cada inscrição espera.", complemento


def _falta_distribuir(quantas, resumo):
    total = resumo["inscricoes"]
    # Com duas avaliações e uma já distribuída, "falta distribuir as 4" parecia que nenhuma foi.
    if resumo["carentes"] != resumo["sem_nenhum"]:
        if total == 1:
            return "Falta avaliador na inscrição."
        onde = f"nas {total}" if quantas == total else f"em {quantas} das {total}"
        return f"Falta avaliador {onde} inscrições."
    if total == 1:
        return "Falta distribuir a inscrição."
    quais = f"as {total}" if quantas == total else f"{quantas} das {total}"
    return f"Falta distribuir {quais} inscrições."


def _da_espera(item):
    """O que impede, com a razão do domínio: "Esta Etapa não pode ser consolidada: …"."""
    razao = _ponto(_minuscula(item.razao))
    if item.natureza == a.ETAPA and item.ato.startswith("Consolidar "):
        return f"Esta Etapa não pode ser consolidada: {razao}"
    return f"{item.nome}: {razao}"


def _maiuscula(texto):
    return texto[:1].upper() + texto[1:] if texto else ""


def _minuscula(texto):
    return texto[:1].lower() + texto[1:] if texto else ""


def _ponto(texto):
    return texto if texto.endswith(".") else f"{texto}."
