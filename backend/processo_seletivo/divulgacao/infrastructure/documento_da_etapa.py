"""Documento oficial da verificação, composto a partir da relação pública."""

from processo_seletivo.divulgacao.infrastructure.documento import (
    _autoridade,
    _instante,
    _integridade,
    _par,
    _timbre,
)
from processo_seletivo.publicacoes.infrastructure.pdf import (
    METRICA_DO_EDITAL,
    Composicao,
    _tabela,
    render_documento,
)


def render_pdf(cabecalho, linhas):
    composicao = Composicao(metrica=METRICA_DO_EDITAL)
    _timbre(composicao, cabecalho)
    _par(composicao, "EDITAL", cabecalho["edital"])
    _par(composicao, "ETAPA", cabecalho["etapa"])
    _par(composicao, "PUBLICADO EM", _instante(cabecalho["publicado_em"]))
    if cabecalho["prazo"] and cabecalho.get("prazo_de"):
        # O período inteiro, e não só o fim (185, FR-8705): a preliminar pode sair antes do início
        # publicado, e o candidato precisa saber desde quando recorre.
        _par(
            composicao,
            "PRAZO DE RECURSO",
            f"de {_instante(cabecalho['prazo_de'])} até {_instante(cabecalho['prazo'])}",
        )
    elif cabecalho["prazo"]:
        _par(composicao, "RECURSO ATÉ", _instante(cabecalho["prazo"]))
    if cabecalho.get("prazo_da_correcao"):
        _par(composicao, "ALCANCE DO PRAZO", cabecalho["prazo_da_correcao"])
    if cabecalho["motivo"]:
        _par(composicao, "MOTIVO DA SUCESSÃO", cabecalho["motivo"])
    _tabela(
        composicao,
        ["Protocolo", "Perfil", "Desfecho"],
        linhas,
    )
    _autoridade(composicao, cabecalho)
    _integridade(composicao, {"cabecalho": cabecalho, "linhas": linhas})
    return render_documento(
        composicao, identificacao=f"{cabecalho['edital']} · {cabecalho['titulo']}"
    )
