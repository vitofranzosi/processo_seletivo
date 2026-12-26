"""O dia declarado da extração, conferido na Revisão e nos atos do Edital (227, FR-12905, SC-6501).

A Caixa é a gravada em 03/11/2026: último o 6114, de domingo, 01/11. O dia declarado sai do relógio,
e o número esperado sai da mesma contagem que a regra faz: o que se prova aqui é que o aviso chega
a cada ato e fica no registro dele. A contagem, contra o calendário que a Caixa cumpriu, é provada
em `tests/unit/sorteios/test_conferencia.py`.
"""

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.interface.views import _pendencias
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.retificacoes import advertencias_do_ato
from processo_seletivo.sorteios.domain import conferencia
from tests.fixtures.caixa_gravada import extracao_que_bate
from tests.fixtures.publicacao import create_retification, publish_original, publish_retification
from tests.integration.publicacoes.test_publicacao_confere_a_referencia import (
    _conferencias,
    _gravar,
    _homologar,
    _publicar,
    _submeter,
    em_elaboracao,  # noqa: F401 - fixture
)
from tests.integration.publicacoes.test_publicacao_confere_a_referencia import (
    _rascunho as _rascunho_do_marco,
)

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.usefixtures("de_antes_da_217"),
]

CODIGO = "draw_occurrence_date_unexpected"
SEGUNDA = 0


def _rascunho(numero, ocorre_em, fonte="Loteria Federal"):
    rascunho = _rascunho_do_marco(numero)
    rascunho["profiles"][0]["classificationMilestones"][0]["drawMethod"].update(
        {"source": fonte, "occurrenceAt": ocorre_em}
    )
    return rascunho


def _avisos(resposta):
    return [a for a in resposta.json()["validationFindings"] if a["code"] == CODIGO]


def test_o_numero_e_o_dia_que_batem_nao_geram_aviso(api_client, em_elaboracao, caixa):  # noqa: F811
    caixa.usar_gravacao()
    _gravar(api_client, em_elaboracao, _rascunho(*extracao_que_bate()))
    assert [p for p in _pendencias(em_elaboracao) if p["codigo"] == CODIGO] == []

    resposta = _submeter(api_client, em_elaboracao)

    assert resposta.status_code == 200, resposta.content
    assert _avisos(resposta) == []
    (registro,) = _conferencias(em_elaboracao, "SUBMETER")
    assert "avisoDaData" not in registro
    assert registro["decisao"] == "PROSSEGUIU"


def test_o_dia_sem_extracao_aparece_na_revisao_e_em_cada_ato(
    api_client,
    em_elaboracao,  # noqa: F811
    caixa,
):
    """SC-6501: a Revisão não consulta a Caixa, e diz o dia da semana assim mesmo."""
    caixa.usar_gravacao()
    _gravar(api_client, em_elaboracao, _rascunho(*extracao_que_bate(SEGUNDA)))

    (pendencia,) = [p for p in _pendencias(em_elaboracao) if p["codigo"] == CODIGO]
    assert pendencia["severidade"] == "aviso"
    assert "não costuma extrair em segunda-feira" in pendencia["mensagem"]
    assert caixa.chamadas == 0

    # Avisa, e não recusa: submissão e publicação passam.
    resposta = _submeter(api_client, em_elaboracao)
    assert resposta.status_code == 200, resposta.content
    (aviso,) = _avisos(resposta)
    assert aviso["severity"] == "WARNING"
    assert "Contando duas extrações por semana" in aviso["message"]
    _homologar(api_client, em_elaboracao)
    publicada = _publicar(api_client, em_elaboracao)
    assert publicada.status_code == 201, publicada.content
    for operacao in ("SUBMETER", "PUBLICAR"):
        (registro,) = _conferencias(em_elaboracao, operacao)
        assert registro["decisao"] == "PROSSEGUIU_COM_ADVERTENCIA"
        assert registro["avisoDaData"] in conferencia.mensagem_do_registro(registro)
        assert "segunda-feira" in registro["avisoDaData"]


def test_o_numero_de_outro_dia_e_avisado_na_submissao(api_client, em_elaboracao, caixa):  # noqa: F811
    caixa.usar_gravacao()
    esperado, ocorre_em = extracao_que_bate()
    _gravar(api_client, em_elaboracao, _rascunho(str(int(esperado) - 1), ocorre_em))
    # Sem a Caixa não há de onde contar: a Revisão se cala, e o ato diz.
    assert [p for p in _pendencias(em_elaboracao) if p["codigo"] == CODIGO] == []

    (aviso,) = _avisos(_submeter(api_client, em_elaboracao))

    assert f"chega-se ao {esperado} em quarta-feira" in aviso["message"]


def test_a_caixa_fora_do_ar_deixa_so_o_dia_da_semana(api_client, em_elaboracao, caixa):  # noqa: F811
    caixa.fora_do_ar()
    _gravar(api_client, em_elaboracao, _rascunho("6200", extracao_que_bate(SEGUNDA)[1]))
    (aviso,) = _avisos(_submeter(api_client, em_elaboracao))
    assert "segunda-feira" in aviso["message"]
    assert "Contando" not in aviso["message"]


@pytest.mark.parametrize("fonte", ["Fonte de demonstração", "Fonte de demonstração (só a data)"])
def test_outra_fonte_nao_tem_o_calendario_da_loteria(
    api_client,
    em_elaboracao,  # noqa: F811
    caixa,
    fonte,
):
    """Publicar só a data não é extrair às quartas: a contagem é da Loteria Federal."""
    _gravar(api_client, em_elaboracao, _rascunho("6200", extracao_que_bate(SEGUNDA)[1], fonte))
    assert [p for p in _pendencias(em_elaboracao) if p["codigo"] == CODIGO] == []
    assert _avisos(_submeter(api_client, em_elaboracao)) == []


def test_a_retificacao_avisa_so_da_extracao_que_introduz(
    api_client, manager_headers, process_payload, caixa
):
    caixa.usar_gravacao()
    rascunho = _rascunho("6200", extracao_que_bate(SEGUNDA)[1])
    edital = publish_original(api_client, manager_headers, process_payload, draft=rascunho)
    edital = Edital.objects.get(pk=edital.pk)
    perfil = rascunho["profiles"][0]
    marco = perfil["classificationMilestones"][0]["id"]
    metodo = f"/profiles/id={perfil['id']}/classificationMilestones/id={marco}/drawMethod"

    def retificar(caminho, valor):
        return create_retification(
            api_client,
            edital,
            [{"targetPath": caminho, "operation": "REPLACE", "newValue": valor}],
            suffix=valor.replace(" ", "-"),
        )

    # A Retificação que não toca o concurso não herda o aviso do que já está publicado.
    outra = retificar(f"/profiles/id={perfil['id']}/name", "Outro nome")
    assert CODIGO not in {a.code for a in advertencias_do_ato(outra)}

    troca = retificar(f"{metodo}/occurrence", "6201")
    (aviso,) = [a for a in advertencias_do_ato(troca) if a.code == CODIGO]
    assert "segunda-feira" in aviso.message
    publish_retification(api_client, troca)
    (registro,) = RegistroAuditoria.objects.get(
        aggregate_type="Retificacao", aggregate_id=troca.pk, operation="PUBLICAR"
    ).detalhe["conferenciaDaReferencia"]
    assert "segunda-feira" in registro["avisoDaData"]
