"""O concurso que a Caixa pulou, declarado pela comissão (227, FR-12910, FR-12911).

**O risco que este arquivo prende é descartar por engano a extração que aconteceu.** A linha é
append-only e consome a cadeia de substituição para sempre. Por isso cada caso de recusa confere que
nada foi gravado, e a única combinação que grava é a das três provas juntas.

As respostas são as que a Caixa deu em 03/11/2026 (`tests/fixtures/caixa`): o 500 com o 404 interno
do 6115, que ainda não tinha acontecido. O último concurso maior que ele é a resposta gravada do
6114 com outro número: a Caixa não pulou concurso nenhum naqueles dias.
"""

import json
from urllib import error

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.sorteios.application.ocorrencia import (
    DECLARAR,
    EXTRACAO_PULADA,
    declarar_nao_realizada,
    observar_ocorrencia,
)
from processo_seletivo.sorteios.domain import substituicao
from processo_seletivo.sorteios.infrastructure.fontes.loteria_federal import LoteriaFederal
from processo_seletivo.sorteios.models import OcorrenciaDaFonte
from tests.fixtures.caixa_gravada import Servidor, gravada
from tests.fixtures.sorteio import METODO, certame_de_sorteio, presidente

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]

LF = "Loteria Federal"
METODO_DA_CAIXA = {**METODO, "source": LF, "occurrence": "6115"}


def ultimo(numero, em="08/11/2026"):
    resposta = gravada("ultimo")
    return {
        **resposta,
        "corpo": {**resposta["corpo"], "numero": numero, "dataApuracao": em},
    }


def _erro_500(corpo):
    return {"status": 500, "corpo": corpo}


@pytest.fixture
def certame(gestor, api_client, manager_headers, process_payload):
    return certame_de_sorteio(
        gestor, api_client, manager_headers, process_payload, metodo=METODO_DA_CAIXA
    )


def _observar(certame, **outros):
    from django.utils.dateparse import parse_datetime

    return observar_ocorrencia(
        **{
            "actor": presidente(),
            "processo_id": certame["processo"].id,
            "fonte": LF,
            "referencia": "6115",
            "idempotency_key": "observar-227",
            "correlation_id": "teste-227",
            "ocorre_em": parse_datetime(METODO["occurrenceAt"]),
            **outros,
        }
    )


def _declarar(certame, **outros):
    from django.utils.dateparse import parse_datetime

    return declarar_nao_realizada(
        **{
            "actor": presidente(),
            "processo_id": certame["processo"].id,
            "fonte": LF,
            "referencia": "6115",
            "ocorre_em": parse_datetime(METODO["occurrenceAt"]),
            "motivo": "A Caixa suspendeu a extração por comunicado.",
            "ciente": True,
            "idempotency_key": "declarar-227",
            "correlation_id": "teste-227",
            **outros,
        }
    )


# --- o que a resposta da Caixa diz --------------------------------------------------------------


@pytest.mark.parametrize("nome", ["6115", "0"])
def test_o_500_com_o_404_interno_diz_que_o_concurso_nao_existe(caixa, nome):
    caixa.pela_rede(Servidor(**{"6115": nome}))
    observacao = LoteriaFederal().observar(fonte=LF, referencia="6115")
    assert observacao.concurso_inexistente is True
    # Continua uma falha de acesso: sozinha, a resposta não grava nada.
    assert observacao.falha_de_acesso is True and observacao.indisponivel is False
    assert "a Caixa respondeu que esse concurso não existe" in observacao.evidencia


@pytest.mark.parametrize(
    "resposta",
    [
        pytest.param("99999", id="500 com 412 interno"),
        pytest.param("abc", id="400"),
        pytest.param(_erro_500(b""), id="500 vazio"),
        pytest.param(_erro_500(b"<html>Service Unavailable</html>"), id="500 em HTML"),
        pytest.param(_erro_500({"message": "Ocorreu um erro inesperado."}), id="500 sem o interno"),
        pytest.param(_erro_500({"exceptionMessage": "Timeout"}), id="500 com outro texto"),
        pytest.param(
            _erro_500({"exceptionMessage": json.dumps({"StatusCode": 503})}), id="500 com 503"
        ),
        pytest.param(_erro_500({"exceptionMessage": "404"}), id="500 com um número solto"),
        pytest.param(
            {"status": 404, "corpo": gravada("6115")["corpo"]}, id="404 de outro servidor"
        ),
        pytest.param(error.URLError("timed out"), id="rede fora"),
        pytest.param(TimeoutError("timed out"), id="tempo esgotado"),
    ],
)
def test_nenhuma_outra_falha_diz_que_o_concurso_nao_existe(caixa, resposta):
    caixa.pela_rede(Servidor(**{"6115": resposta}))
    observacao = LoteriaFederal().observar(fonte=LF, referencia="6115")
    assert observacao.concurso_inexistente is False
    assert observacao.falha_de_acesso is True


def test_um_erro_no_meio_das_tentativas_desfaz_a_prova(caixa):
    """Serviço instável não prova ausência: as três tentativas precisam dizer o mesmo."""
    respostas = iter([error.URLError("timed out"), None, None])
    gravadas = Servidor()

    def urlopen(url, timeout=None):
        falha = next(respostas)
        if falha is not None:
            raise falha
        return gravadas(url, timeout)

    caixa.pela_rede(urlopen)
    assert LoteriaFederal().observar(fonte=LF, referencia="6115").concurso_inexistente is False


# --- a observação, que continua sem gravar --------------------------------------------------------


def test_o_concurso_que_ainda_nao_chegou_nao_abre_declaracao(certame, caixa):
    """Último 6114, declarado 6115: a mesma resposta, e nada além de esperar."""
    caixa.pela_rede(Servidor(federal="ultimo"))
    with pytest.raises(DomainError) as recusa:
        _observar(certame)
    assert recusa.value.code == "occurrence_not_at_source"
    assert "a Caixa respondeu que esse concurso não existe" in recusa.value.detail
    assert "o 6115 ainda pode acontecer" in recusa.value.detail
    assert not OcorrenciaDaFonte.objects.exists()


def test_o_concurso_pulado_e_dito_e_nada_se_grava_ao_observar(certame, caixa):
    caixa.pela_rede(Servidor(federal=ultimo(6116)))
    with pytest.raises(DomainError) as recusa:
        _observar(certame)
    assert recusa.value.code == EXTRACAO_PULADA
    assert "já é o 6116, de 08/11/2026" in recusa.value.detail
    assert not OcorrenciaDaFonte.objects.exists()


def test_a_rede_fora_continua_com_a_mensagem_de_antes(certame, caixa):
    caixa.pela_rede(Servidor(**{"6115": error.URLError("sem rota"), "federal": ultimo(6116)}))
    with pytest.raises(DomainError) as recusa:
        _observar(certame)
    assert recusa.value.code == "source_unreachable"
    assert "não existe" not in recusa.value.detail


# --- a declaração -------------------------------------------------------------------------------


def test_com_as_tres_provas_a_declaracao_grava_e_a_regra_passa_a_seguinte(certame, caixa):
    caixa.pela_rede(Servidor(federal=ultimo(6117)))

    declarado = _declarar(certame)

    assert declarado["indisponivel"] is True
    ocorrencia = OcorrenciaDaFonte.objects.get()
    assert (ocorrencia.referencia, ocorrencia.indisponivel) == ("6115", True)
    assert ocorrencia.observada_por == "maria"
    for parte in (
        "declarada pela comissão",
        "a Caixa respondeu que esse concurso não existe",
        "era o 6117, de 08/11/2026",
    ):
        assert parte in ocorrencia.evidencia
    # O motivo é deste ato, e a linha aparece em todo Edital que declare o concurso.
    assert "suspendeu" not in ocorrencia.evidencia
    registro = RegistroAuditoria.objects.get(operation=DECLARAR)
    assert registro.actor_subject == "maria"
    assert registro.reason == "A Caixa suspendeu a extração por comunicado."
    assert registro.detalhe == {"evidencia": ocorrencia.evidencia}
    assert substituicao.proxima_a_observar(METODO_DA_CAIXA, {"6115"}) == "6116"


@pytest.mark.parametrize(
    ("respostas", "outros", "porque"),
    [
        pytest.param({"federal": "ultimo"}, {}, "ainda pode acontecer", id="último menor"),
        pytest.param({"federal": ultimo(6115)}, {}, "ainda pode acontecer", id="último igual"),
        pytest.param(
            {"federal": error.URLError("sem rota")}, {}, "Não foi possível saber", id="sem o último"
        ),
        pytest.param(
            {"federal": ultimo(6117), "6115": error.URLError("sem rota")},
            {},
            "não foi possível falar com a Caixa",
            id="rede fora",
        ),
        pytest.param(
            {"federal": ultimo(6117), "6115": _erro_500(b"")},
            {},
            "a Caixa respondeu com um erro",
            id="500 qualquer",
        ),
        pytest.param(
            {"federal": ultimo(6117), "6115": "6113"}, {}, "agora entrega", id="a extração existe"
        ),
        pytest.param({"federal": ultimo(6117)}, {"ocorre_em": None}, "não declara", id="sem hora"),
        pytest.param(
            {"federal": ultimo(6117)}, {"futuro": True}, "ainda não chegou", id="antes da hora"
        ),
    ],
)
def test_faltando_uma_prova_nada_se_grava(certame, caixa, respostas, outros, porque):
    from datetime import timedelta

    from django.utils import timezone

    caixa.pela_rede(Servidor(**respostas))
    if outros.pop("futuro", False):
        outros = {"ocorre_em": timezone.now() + timedelta(minutes=5)}
    with pytest.raises(DomainError) as recusa:
        _declarar(certame, **outros)
    assert recusa.value.code == "not_held_without_evidence"
    assert porque in recusa.value.detail
    assert not OcorrenciaDaFonte.objects.exists()
    assert not RegistroAuditoria.objects.filter(operation=DECLARAR).exists()


@pytest.mark.parametrize(
    ("outros", "codigo"),
    [
        ({"motivo": "  "}, "not_held_reason_required"),
        ({"ciente": False}, "not_held_acknowledgement_required"),
    ],
)
def test_sem_motivo_ou_ciencia_nao_se_consulta_nem_grava(certame, caixa, outros, codigo):
    servidor = Servidor(federal=ultimo(6117))
    caixa.pela_rede(servidor)
    with pytest.raises(DomainError) as recusa:
        _declarar(certame, **outros)
    assert recusa.value.code == codigo
    assert servidor.pedidos == []
    assert not OcorrenciaDaFonte.objects.exists()


def test_quem_nao_conduz_nao_declara_nem_faz_a_consulta(certame, caixa):
    servidor = Servidor(federal=ultimo(6117))
    caixa.pela_rede(servidor)
    with pytest.raises(DomainError) as recusa:
        _declarar(certame, actor=presidente("joana"))
    assert recusa.value.status == 404
    assert servidor.pedidos == []


def test_a_extracao_obtida_nao_se_declara_e_a_declarada_responde_igual(certame, caixa):
    servidor = Servidor(federal=ultimo(6117))
    caixa.pela_rede(servidor)
    primeira = _declarar(certame)
    assert _declarar(certame, idempotency_key="outra") == primeira
    assert RegistroAuditoria.objects.filter(operation=DECLARAR).count() == 1

    servidor.respostas["6116"] = "6113"
    _observar(certame, referencia="6116", idempotency_key="observar-6116")
    with pytest.raises(DomainError) as recusa:
        _declarar(certame, referencia="6116", idempotency_key="terceira")
    assert recusa.value.code == "occurrence_already_observed"


def test_quem_obteve_a_extracao_no_meio_da_declaracao_vence(certame, caixa):
    """A linha gravada por outra sessão entre a conferência e a trava é a que vale."""
    from django.utils import timezone

    class OutraSessaoObserva(LoteriaFederal):
        def consultar_ultimo(self):
            OcorrenciaDaFonte.objects.create(
                fonte=LF, referencia="6115", material_bruto="1", observada_em=timezone.now()
            )
            return super().consultar_ultimo()

    caixa.pela_rede(Servidor(federal=ultimo(6117)))
    with pytest.raises(DomainError) as recusa:
        _declarar(certame, fonte_externa=OutraSessaoObserva())
    assert recusa.value.code == "occurrence_already_observed"
    assert OcorrenciaDaFonte.objects.get().indisponivel is False
    assert not RegistroAuditoria.objects.filter(operation=DECLARAR).exists()
