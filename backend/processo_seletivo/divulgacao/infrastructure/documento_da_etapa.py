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
    if cabecalho["prazo"]:
        _par(composicao, "RECURSO ATÉ", _instante(cabecalho["prazo"]))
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
