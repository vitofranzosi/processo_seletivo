"""O que a 236 acrescenta à lista de inscrições, ao aviso e à ficha (FR-13860 a FR-13862)."""

import pytest
from django.core import mail
from django.urls import reverse

from processo_seletivo.avisos.models import Aviso, ResultadoDaTentativa
from processo_seletivo.identidade.models import CandidateIdentity
from tests.fixtures.avisos import avisar_resultado
from tests.fixtures.cancelamento import enviar
from tests.fixtures.candidato import MARIA
from tests.fixtures.divulgacao import montar_ato_publicavel, publicar_o_ato

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def test_a_lista_de_inscricoes_acha_pelo_email(equipe, inscricao_de_maria):
    enviar(inscricao_de_maria)
    rota = reverse("interface:inscricoes", args=[inscricao_de_maria.edital_id])
    gestor = equipe("gestor")
    assert "Maria Silva" in gestor.get(rota, {"busca": MARIA.email}).content.decode()
    assert "Maria Silva" not in gestor.get(rota, {"busca": "outra@ex.br"}).content.decode()


def test_a_ficha_leva_ao_apoio(equipe, inscricao_de_maria):
    enviar(inscricao_de_maria)
    conta = CandidateIdentity.objects.get(subject=MARIA.subject)
    ficha = equipe("gestor").get(
        reverse("interface:inscricao-recebida", args=[inscricao_de_maria.pk])
    )
    assert reverse("interface:apoio-pessoa", args=[conta.pk]) in ficha.content.decode()


def test_o_aviso_diz_o_endereco_a_ultima_tentativa_e_o_motivo(
    equipe, gestor, api_client, manager_headers, process_payload, correio_falso
):
    from processo_seletivo.avisos.application.despacho import despachar

    cenario = montar_ato_publicavel(
        gestor, api_client, manager_headers, process_payload, pontuacoes=("90.0000", "70.0000")
    )
    publicacao = publicar_o_ato(cenario)
    mail.outbox.clear()
    avisar_resultado(cenario["edital"], publicacao.marco_id)
    aviso = Aviso.objects.get()
    correio_falso(aceita_o_destinatario=False)
    despachar()
    recusadas = ResultadoDaTentativa.objects.filter(resultado="FALHA_DEFINITIVA").count()
    assert recusadas

    corpo = equipe("gestor").get(reverse("interface:aviso", args=[aviso.pk])).content.decode()
    enderecos = list(aviso.destinatarios.values_list("endereco", flat=True))
    assert len(enderecos) == 2
    for endereco in enderecos:
        assert endereco in corpo
    assert corpo.count("O servidor recusou o endereço em definitivo") == recusadas
    assert "a última em" in corpo
