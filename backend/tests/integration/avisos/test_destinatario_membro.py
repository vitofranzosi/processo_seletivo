"""O destinatário que é membro da comissão, e não inscrição (179, FR-8227, data-model §3).

As constraints da origem `PROGRAMACAO` e o vínculo exclusivo. O despacho, o reenvio e as telas com
este destinatário estão em `tests/integration/avaliacoes/test_aviso_da_programacao.py` e
`tests/interface/test_avisar_os_avaliadores.py`.
"""

from uuid import uuid4

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from processo_seletivo.avisos.domain import nomes
from processo_seletivo.avisos.models import Aviso, DestinatarioDoAviso
from processo_seletivo.comissoes.models import MembroComissao
from tests.fixtures.comissao import inscrever

pytestmark = pytest.mark.django_db


@pytest.fixture
def membro(edital_a):
    return MembroComissao.objects.create(
        processo=edital_a.processo,
        identity_subject="ana",
        criado_em=timezone.now(),
        criado_por="teste",
    )


def aviso(edital, **mudancas):
    return Aviso.objects.create(
        **{
            "edital": edital,
            "institution_scope": edital.institution_scope,
            "origem": nomes.PROGRAMACAO,
            "motivo": nomes.PRIMEIRO_AVISO,
            "etapa_id": uuid4(),
            "assunto": "a",
            "corpo": "c",
            "solicitado_por": "teste",
            "solicitado_em": timezone.now(),
            "idempotency_key": "k",
            **mudancas,
        }
    )


def destinatario(do_aviso, **campos):
    return DestinatarioDoAviso.objects.create(
        aviso=do_aviso, elegibilidade=nomes.ELEGIVEL, endereco="a@exemplo.test", **campos
    )


def test_um_membro_no_lugar_da_inscricao(edital_a, membro):
    gravado = destinatario(aviso(edital_a), membro=membro, resumo_da_programacao="x" * 64)
    assert gravado.inscricao_id is None
    assert str(gravado).startswith("membro ")


@pytest.mark.parametrize(
    "quem",
    [
        "ninguém",
        "os dois",
        "membro sem o resumo do que foi avisado",
        "inscrição com resumo de programação",
    ],
)
def test_e_um_ou_outro_e_o_resumo_e_so_do_membro(edital_a, membro, quem):
    (inscricao,) = inscrever(edital_a, 1)
    campos = {
        "ninguém": {},
        "os dois": {"membro": membro, "inscricao": inscricao, "resumo_da_programacao": "x"},
        "membro sem o resumo do que foi avisado": {"membro": membro},
        "inscrição com resumo de programação": {
            "inscricao": inscricao,
            "resumo_da_programacao": "x",
        },
    }[quem]
    with (
        pytest.raises(IntegrityError, match="ck_destinatario_inscricao_ou_membro"),
        transaction.atomic(),
    ):
        destinatario(aviso(edital_a), **campos)


def test_o_membro_entra_uma_vez_em_cada_aviso(edital_a, membro):
    um = aviso(edital_a)
    destinatario(um, membro=membro, resumo_da_programacao="x")
    with pytest.raises(IntegrityError, match="uq_destinatario_membro|UNIQUE"), transaction.atomic():
        destinatario(um, membro=membro, resumo_da_programacao="y")


@pytest.mark.parametrize(
    ("mudanca", "constraint"),
    [
        ({"etapa_id": None}, "ck_aviso_etapa_da_origem"),
        ({"perfil_id": uuid4()}, "ck_aviso_etapa_da_origem"),
        ({"marco_id": uuid4()}, "ck_aviso_etapa_da_origem"),
        ({"natureza": nomes.PRELIMINAR}, "ck_aviso_ato_da_origem"),
        ({"referencia_da_publicacao": "Agenda"}, "ck_aviso_ato_da_origem"),
    ],
)
def test_a_programacao_cita_a_etapa_e_so_ela(edital_a, mudanca, constraint):
    with pytest.raises(IntegrityError, match=constraint), transaction.atomic():
        aviso(edital_a, **mudanca)


def test_as_origens_da_inscricao_continuam_pedindo_perfil(edital_a):
    with pytest.raises(IntegrityError, match="ck_aviso_etapa_da_origem"), transaction.atomic():
        aviso(edital_a, origem=nomes.PENDENCIA, marco_id=uuid4(), etapa_id=None)
