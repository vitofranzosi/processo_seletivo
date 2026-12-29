from datetime import date, timedelta

import pytest
from django.utils import timezone

from processo_seletivo.coincidencias.application import participacao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.candidato import PERFIL_DOCENTE

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def test_nova_submissao_invalida_assinatura_lida_antes_do_ato(caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    instante = timezone.now()
    lida = participacao.aferir(edital_id=cenario.inscricao.edital_id, instante=instante)
    primeira = cenario.inscricao
    Inscricao.objects.create(
        identity_subject="cand:concorrente",
        edital=primeira.edital,
        profile_id=PERFIL_DOCENTE,
        status=Inscricao.Status.SUBMETIDA,
        nome_civil="Submissão concorrente",
        cpf=primeira.cpf,
        cpf_normalizado=primeira.cpf_normalizado,
        data_nascimento=date(1990, 5, 20),
        email="concorrente@example.test",
        versao_reconhecida=primeira.versao_aceita,
        versao_aceita=primeira.versao_aceita,
        declaracoes_aceitas_em=instante + timedelta(seconds=1),
        submitted_at=instante + timedelta(seconds=1),
        protocolo="INS-2026-CONCORRENTE",
        created_at=instante + timedelta(seconds=1),
    )
    atual = participacao.aferir(edital_id=primeira.edital_id, instante=instante)

    with pytest.raises(DomainError) as erro:
        participacao.confirmar_com_assinatura(lida.assinatura, atual)

    assert erro.value.code == "participacao_obsoleta"
