"""O vermelho da confirmação diz uma coisa só: o ato retira, cancela ou encerra (225, FR-12766).

Era também a cor de convocar, publicar, cortar e classificar — atos que fazem o certame avançar —, e
quem confirmava não tinha como ler nele o que o ato faz. O que não se desfaz é dito em texto.

A lista é por extenso de propósito: tela nova com botão vermelho passa por aqui, com o que retira.
"""

from pathlib import Path

import pytest

TELAS = Path(__file__).resolve().parents[1] / "processo_seletivo/interface/templates/interface"

VERMELHO_SEMPRE = {
    "agenda_cancelar.html": "cancela o agendamento",
    "aviso.html": "interrompe o envio",
    "aviso_interromper.html": "interrompe o envio",
    "distribuicao_remover_confirmar.html": "retira as atribuições",
    "habilitacao_do_assistente.html": "desabilita o piloto",
    "impedimentos.html": "retira a inscrição de quem a avaliaria",
    "modelo_de_edital_confirmar.html": "descarta o conteúdo do rascunho",
    "nao_atendimento_conferir.html": "declara o não atendimento",
    "ocupacao_nao_preenchida.html": "desfaz a destinação da vaga ou a declaração de não preenchida",
    "ocorrencia.html": "elimina a inscrição da Etapa",
    "reaproveitar_confirmar.html": "descarta o conteúdo do rascunho",
    "_formulario_da_anulacao.html": "anula o sorteio",
}

AVANCAM = [
    "agenda_conferir.html",
    "aviso_previa.html",
    "confirmar_vagas.html",
    "consolidacao_confirmar.html",
    "convocacao_conferir.html",
    "corte.html",
    "corte_confirmar.html",
    "encaminhar_ao_vivo.html",
    "marco_conferir.html",
    "ordenacao.html",
    "previa_de_publicacao.html",
    "publicacao_de_convocados.html",
    "publicacoes_das_inscricoes.html",
    "resultados_da_etapa.html",
    "validade_do_processo_seletivo.html",
]


def test_o_botao_vermelho_so_existe_onde_se_retira_cancela_ou_encerra():
    achadas = {
        tela.name for tela in TELAS.glob("*.html") if 'class="botao perigoso"' in tela.read_text()
    }

    assert achadas - set(VERMELHO_SEMPRE) == set()


@pytest.mark.parametrize("tela", AVANCAM)
def test_o_ato_que_faz_avancar_continua_dizendo_o_que_nao_se_desfaz(tela):
    texto = " ".join((TELAS / tela).read_text().split())

    assert any(
        frase in texto
        for frase in (
            "não se desfaz",
            "não se apaga",
            "imutável",
            "rreversível",
            "Não há desfazer",
        )
    ), tela
