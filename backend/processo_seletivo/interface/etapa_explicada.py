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
    edital, etapa_id, *, resumo, lida, carga, ativo, bloqueio=None, minhas=0, minha_url=""
):
    """A `Situacao` da Etapa. `lida` é o que `andamento.da_etapa` devolve."""
    celula, providencias, sem_efeito = lida
    total = resumo["inscricoes"]
    if not ativo:
        pendentes = pendentes_de(resumo)
        return Situacao(
            "Processo encerrado. Esta tela é só para consulta.",
            (f"{_n(pendentes, 'inscrição ficou', 'inscrições ficaram')} sem avaliação.",)
            if pendentes
            else (),
            so_consulta=True,
        )
    abertas = max(total - (resumo.get("consolidadas") or 0), 0)
    sem_avaliador = resumo["carentes_abertas"]
    espera = celula is not None and celula.situacao in (a.AGUARDA, a.DEPOIS)
    distribui = bool(carga and sem_avaliador) and not espera
    consolida = bool(resumo.get("prontas")) and not bloqueio
    praticaveis, impedidas = [], []
    for item in prov.ordenar(prov.agrupar(providencias)):
        if item.grupo == prov.EM_ESPERA:
            impedidas.append(item)
        elif item.natureza != a.AVALIAR:
            praticaveis.append((item, _acao_de(item, edital, etapa_id, resumo)))
    if minhas:
        praticaveis.append((None, Acao(a.ato_de_avaliar(minhas), minha_url)))
    acao = praticaveis[0][1] if praticaveis else _saida_da_espera(impedidas)
    tambem = [outra for _, outra in praticaveis[1:]]
    # O que o comando aceita e o Centro não cobra agora: a Etapa impedida de consolidar ainda se
    # distribui (FR-20001).
    formas = {outra.forma for _, outra in praticaveis}
    if distribui and DISTRIBUIR not in formas:
        tambem.append(
            Acao(f"Distribuir {_n(sem_avaliador, 'inscrição', 'inscrições')}", forma=DISTRIBUIR)
        )
    if consolida and CONSOLIDAR not in formas:
        tambem.append(Acao(_consolidar(resumo["prontas"]), forma=CONSOLIDAR))
    concluida = bool(total) and not abertas and not praticaveis
    frase, complemento = _frase(
        celula,
        praticaveis[0][0] if praticaveis else None,
        impedidas,
        resumo,
        sem_avaliador=sem_avaliador,
        concluida=concluida,
        minhas=minhas,
    )
    if sem_efeito:
        complemento = [*complemento, "Nenhum ato do GPS depende do resultado desta Etapa."]
    return Situacao(
        frase,
        tuple(complemento),
        acao=acao,
        tambem=tuple(tambem),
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
        "parte": min(100 * resumo["conclusoes"] // previstas, 100) if previstas else None,
    }


#: O filtro "Mostrar" da lista: as contagens da `012` e da `013`, só as que existem (FR-20003).
GRUPOS = (
    ("cobertura", "carente", "carentes", "Sem avaliador suficiente"),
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
    conhecidos = {chave for chave, *_ in saida}
    antigos = {
        "cobertura:sem_nenhum": ("Sem nenhum avaliador", resumo["sem_nenhum"]),
        "cobertura:completa": ("Com todos os avaliadores", resumo["completas"]),
        "cobertura:avaliacao_pendente": ("Com avaliação pendente", resumo["sem_conclusao"]),
    }
    if escolhido in antigos and escolhido not in conhecidos:
        rotulo, quantas = antigos[escolhido]
        saida.append((escolhido, rotulo, quantas, True))
    return saida


def em_ordem_do_que_falta(carga):
    """A carga com o nome, quem tem mais pendências primeiro (FR-20004).

    Só a ordem e a parte concluída: nenhuma classificação de quem avalia (D-003).
    """
    from processo_seletivo.seguranca.application.acessos import nomes_dos_autores
    from processo_seletivo.seguranca.autenticacao import PREFIXO_DO_IDENTIFICADOR

    # O nome, e não `pessoa-<uuid>` (107, FR-3150). Uma consulta, e só se alguém não tem rótulo.
    sem_rotulo = [
        linha["membro"].identity_subject
        for linha in carga
        if not linha["membro"].display_label
        and linha["membro"].identity_subject.startswith(PREFIXO_DO_IDENTIFICADOR)
    ]
    nomes = nomes_dos_autores(sem_rotulo) if sem_rotulo else {}
    linhas = []
    for linha in carga:
        membro = linha["membro"]
        recebidas = linha["concluidas"] + linha["pendentes"]
        linhas.append(
            {
                **linha,
                "nome": membro.display_label
                or nomes.get(membro.identity_subject, membro.identity_subject),
                "parte": 100 * linha["concluidas"] // recebidas if recebidas else None,
            }
        )
    return sorted(linhas, key=lambda linha: (-linha["pendentes"], linha["nome"].casefold()))


def _consolidar(quantas):
    # O clique abre a conferência, e é o que o rótulo diz: o ato que não se desfaz vem depois dela.
    if quantas == 1:
        return "Conferir e consolidar a inscrição pronta"
    return f"Conferir e consolidar as {quantas}"


def _acao_de(item, edital, etapa_id, resumo):
    """O gesto de cada ato do Centro **nesta** tela: o formulário dela, a lista, ou a outra tela."""
    aqui = reverse("interface:distribuicao", args=[edital.id, etapa_id])
    if item.natureza == a.DISTRIBUIR and item.ato.startswith("Distribuir "):
        quantas = item.contagem or 0
        return Acao(
            "Conferir a distribuição da inscrição"
            if quantas == 1
            else f"Conferir a distribuição das {quantas}",
            forma=DISTRIBUIR,
        )
    if item.natureza == a.CONSOLIDAR and item.ato.startswith("Consolidar "):
        # O número é o do formulário, que alcança as prontas da Etapa.
        return Acao(_consolidar(resumo["prontas"]), forma=CONSOLIDAR)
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


def _frase(celula, primeiro, impedidas, resumo, *, sem_avaliador, concluida, minhas):
    total = resumo["inscricoes"]
    natureza = primeiro.natureza if primeiro else None
    ato = primeiro.ato if primeiro else ""
    contagem = (primeiro.contagem or 0) if primeiro else 0
    complemento = []
    # Dois pareceres por inscrição mudam a leitura de todo número da tela.
    if resumo["previstas"] > 1:
        complemento.append(f"Cada inscrição recebe {resumo['previstas']} avaliações.")
    complemento += [f"{item.nome}: {_minuscula(item.razao)}" for item in impedidas if primeiro]
    if natureza == a.REAVALIAR:
        return (
            _n(
                contagem,
                "reavaliação determinada por recurso espera outro avaliador.",
                "reavaliações determinadas por recurso esperam outro avaliador.",
            ),
            complemento,
        )
    if natureza == a.ALOCAR:
        return _maiuscula(primeiro.razao) + ".", complemento
    if natureza == a.DISTRIBUIR and ato.startswith("Distribuir "):
        if contagem == total:
            frase = (
                "Falta distribuir a inscrição."
                if total == 1
                else f"Falta distribuir as {total} inscrições."
            )
        else:
            frase = f"Falta distribuir {contagem} das {total} inscrições."
        return frase, complemento
    if natureza == a.DISTRIBUIR and ato.startswith("Redistribuir "):
        return (
            _n(contagem, "inscrição está", "inscrições estão") + " com quem saiu desta Etapa.",
            complemento,
        )
    if natureza == a.CONSOLIDAR and ato.startswith("Consolidar "):
        prontas = resumo["prontas"]
        if prontas == total - (resumo.get("consolidadas") or 0):
            return (
                "A inscrição foi avaliada. Falta consolidar o resultado."
                if prontas == 1
                else f"As {prontas} inscrições foram avaliadas. Falta consolidar os resultados.",
                complemento,
            )
        return (
            f"{_n(prontas, 'inscrição já pode', 'inscrições já podem')} ser "
            f"{'consolidada' if prontas == 1 else 'consolidadas'}.",
            complemento,
        )
    if primeiro is not None:
        return f"{primeiro.nome}.", [
            *complemento,
            *([_maiuscula(primeiro.razao) + "."] if primeiro.razao else []),
        ]
    if impedidas:
        item = impedidas[0]
        if item.natureza == a.DISTRIBUIR:
            return "Ainda não é possível distribuir esta Etapa.", [
                *complemento,
                _ponto(_maiuscula(item.razao)),
            ]
        return f"{item.nome}: {_ponto(_minuscula(item.razao))}", complemento
    if concluida:
        return f"Etapa concluída: {total} de {total} com resultado.", complemento
    if minhas:
        return f"{_n(minhas, 'avaliação espera', 'avaliações esperam')} por você.", complemento
    pendentes = pendentes_de(resumo)
    if pendentes and not sem_avaliador:
        return (
            f"{_n(pendentes, 'inscrição', 'inscrições')} em avaliação. Nada depende de você agora.",
            complemento,
        )
    if not total:
        aguardam = resumo.get("aguardando_anterior") or 0
        if aguardam:
            return (
                _n(aguardam, "inscrição aguarda", "inscrições aguardam")
                + " o resultado da Etapa anterior.",
                complemento,
            )
        if celula is not None and celula.razao:
            return _ponto(_maiuscula(celula.razao)), complemento
        return "Nenhuma inscrição participa desta Etapa.", complemento
    # Participantes sem conclusão, sem avaliação a fazer e sem providência: a lista diz por quê.
    return "Veja na lista o que cada inscrição espera.", complemento


def _maiuscula(texto):
    return texto[:1].upper() + texto[1:] if texto else ""


def _minuscula(texto):
    return texto[:1].lower() + texto[1:] if texto else ""


def _ponto(texto):
    return texto if texto.endswith(".") else f"{texto}."
