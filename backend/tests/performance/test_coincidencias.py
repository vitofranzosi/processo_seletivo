from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from processo_seletivo.coincidencias.application import selectors
from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente
from processo_seletivo.inscricoes.models import Inscricao
from tests.conftest import ator_institucional

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.performance]


def test_dez_mil_inscricoes_quinhentos_casos_e_fila_de_cinquenta_sem_n_mais_um(
    caso_de_cpf_da_maria,
):
    base = caso_de_cpf_da_maria.inscricao
    agora = timezone.now()
    inscricoes = []
    for indice in range(1, 10_000):
        cpf = f"{indice + 100_000_000:011d}"
        inscricoes.append(
            Inscricao(
                identity_subject=f"carga:{indice}",
                edital=base.edital,
                profile_id=base.profile_id,
                status=Inscricao.Status.SUBMETIDA,
                nome_civil=f"Pessoa sintética {indice}",
                cpf=cpf,
                cpf_normalizado=cpf,
                data_nascimento=base.data_nascimento,
                email=f"carga-{indice}@example.test",
                versao_reconhecida=base.versao_reconhecida,
                versao_aceita=base.versao_aceita,
                declaracoes_aceitas_em=agora,
                submitted_at=agora + timedelta(microseconds=indice),
                protocolo=f"CARGA-{indice:05d}",
                created_at=agora,
            )
        )
    Inscricao.objects.bulk_create(inscricoes, batch_size=1000)
    CasoDeCpfCoincidente.objects.bulk_create(
        [
            CasoDeCpfCoincidente(
                edital=base.edital,
                cpf_normalizado=f"{indice + 100_000_000:011d}",
                detectado_em=agora,
                alterado_em=agora,
            )
            for indice in range(1, 500)
        ],
        batch_size=500,
    )

    with CaptureQueriesContext(connection) as consultas:
        pagina = selectors.fila(
            ator=ator_institucional("gestor", "comissao:gerir"),
            processo_id=base.edital.processo_id,
            edital_id=base.edital_id,
        )

    assert len(pagina.object_list) == 50
    # 193 (FR-9520): +2 para ler, uma vez por Edital, a versão vigente que dá o fim do período de
    # inscrições — o prazo do envio — e o teto que a decisão precisa manter. Fixo, com 500 casos.
    assert len(consultas) <= 12
