"""A prorrogação da validade como documento oficial (187, FR-8932, T-010).

Entra pela costura de sempre — `Composicao` medida pela fonte que o arquivo embute e
`render_documento` em PDF/A (178) —, e com o timbre, a identificação, a autoridade e a integridade
da publicação de convocados, que já resolveram as mesmas perguntas: a unidade congelada no dia, o
instante no fuso da instituição, o signatário sem assinatura eletrônica e o resumo do conteúdo.

**Nada aqui consulta banco, e o documento é determinístico**: o conteúdo canônico é composto uma
vez, gravado no ato, e o documento sai dele. O mesmo conteúdo produz sempre o mesmo arquivo.
"""

from processo_seletivo.convocacao.infrastructure.documento import (
    ENTRE_SECOES,
    _autoridade,
    _identificacao,
    _integridade,
    _timbre,
)
from processo_seletivo.editais.domain import validade as regra_da_validade
from processo_seletivo.publicacoes.infrastructure.pdf import (
    ANTES_DE_LINHA,
    CORPO_SECAO,
    CORPO_TEXTO,
    METRICA_DO_EDITAL,
    NEGRITO,
    Composicao,
    render_documento,
)


def titulo(numero):
    return f"Prorrogação da validade nº {numero}"


def conteudo_da_prorrogacao(
    *,
    edital,
    versao,
    regra,
    numero,
    inicio,
    termino_anterior,
    termino_novo,
    motivo,
    agora,
    assinante,
    unidade,
):
    """O conteúdo canônico do ato, congelado no dia: é dele que saem a página e o documento."""
    from processo_seletivo.classificacao.domain.nomes import edital_por_extenso

    conteudo = versao.content or {}
    return {
        "cabecalho": {
            "unidade": {
                "cabecalho": list(unidade.cabecalho),
                "local": unidade.local,
                "sigla": unidade.sigla,
                "nome": unidade.nome,
            },
            "edital": edital_por_extenso(conteudo, edital),
            "processo": conteudo.get("processoTitle", "") or "",
            "numero": numero,
            "titulo": titulo(numero),
            "publicadoEm": agora.isoformat(),
            "signatario": {
                "nome": assinante.nome,
                "cargo": assinante.cargo,
                "atoDeNomeacao": assinante.ato_de_nomeacao,
            },
        },
        "regra": regra,
        "clausula": regra_da_validade.clausula(regra),
        "inicio": inicio.isoformat(),
        "terminoAnterior": termino_anterior.isoformat(),
        "terminoNovo": termino_novo.isoformat(),
        "motivo": motivo,
    }


def _data(texto):
    ano, mes, dia = texto.split("-")
    return f"{dia}/{mes}/{ano}"


def render_prorrogacao_pdf(conteudo: dict) -> bytes:
    """O documento do ato de prorrogação, dos bytes que a página também lê."""
    cabecalho = conteudo["cabecalho"]
    composicao = Composicao(metrica=METRICA_DO_EDITAL)
    _timbre(composicao, cabecalho)
    _identificacao(composicao, cabecalho)
    composicao.escrever(
        "Do ato", tamanho=CORPO_SECAO, fonte=NEGRITO, antes=ENTRE_SECOES, junto=True
    )
    composicao.escrever(
        f"A validade do processo seletivo regido pelo {cabecalho['edital']}, iniciada em "
        f"{_data(conteudo['inicio'])}, fica prorrogada de {_data(conteudo['terminoAnterior'])} "
        f"para {_data(conteudo['terminoNovo'])}, com fundamento na regra publicada no Edital:",
        tamanho=CORPO_TEXTO,
        antes=ANTES_DE_LINHA,
        justificar=True,
    )
    composicao.escrever(
        conteudo["clausula"] or "", tamanho=CORPO_TEXTO, antes=ANTES_DE_LINHA, justificar=True
    )
    composicao.escrever(
        "Motivo", tamanho=CORPO_SECAO, fonte=NEGRITO, antes=ENTRE_SECOES, junto=True
    )
    composicao.escrever(
        conteudo["motivo"], tamanho=CORPO_TEXTO, antes=ANTES_DE_LINHA, justificar=True
    )
    _autoridade(composicao, cabecalho)
    _integridade(composicao, conteudo)
    return render_documento(
        composicao, identificacao=f"{cabecalho['edital']} · {cabecalho['titulo']}"
    )


__all__ = ["conteudo_da_prorrogacao", "render_prorrogacao_pdf", "titulo"]
