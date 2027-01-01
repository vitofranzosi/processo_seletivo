"""A data de nascimento que o Edital exige é a do cadastro, e ninguém a digita de novo (281)."""

import dataclasses
import re
from datetime import date

import pytest
from django.urls import reverse

from processo_seletivo.identidade.models import CandidateIdentity
from processo_seletivo.inscricoes.models import Inscricao, ValorDeFato
from tests.fixtures.candidato import MARIA, TELEFONE, identificar, informar
from tests.fixtures.publicacao import retify
from tests.integration.inscricoes.test_fatos_congelados import (
    NASCIMENTO,
    OUTRO,
    PERFIL_DOCENTE,
    PERFIL_TECNICO,
    declarar_fato,
    pronta,
)

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]
NO_CADASTRO = MARIA.data_nascimento


def texto(html):
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


@pytest.fixture
def edital(api_client, selecao, candidatos_registrados):
    declarar_fato(api_client, selecao, NASCIMENTO, "NASCIMENTO", "NASCIMENTO", sufixo="cadastro")
    return selecao


@pytest.fixture
def inscricao(client, edital):
    identificar(client, MARIA)
    return pronta(edital)


def pagina(client, inscricao, rota="inscricao"):
    return client.get(reverse(f"portal:{rota}", args=[inscricao.id])).content.decode()


def enviar(client, inscricao, **campos):
    return client.post(
        reverse("portal:revisao", args=[inscricao.id]),
        {"veracidade": "on", "ciencia": "on", **campos},
    )


def test_a_pessoa_ve_a_data_e_nao_a_digita(client, inscricao):
    corpo = pagina(client, inscricao)

    assert f"Dado NASCIMENTO {NO_CADASTRO:%d/%m/%Y} É a do seu cadastro" in texto(corpo)
    assert 'name="fato-' not in corpo
    revisao = pagina(client, inscricao, "revisao")
    assert f"{NO_CADASTRO:%d/%m/%Y}, a do seu cadastro" in texto(revisao)
    assert "Enviar inscrição</button>" in revisao, "nada falta"


def test_a_tela_so_fala_em_desempate_quando_o_edital_a_usa_nele(
    client, api_client, edital, inscricao
):
    assert "critério de desempate" not in texto(pagina(client, inscricao))
    conteudo = edital.versoes_consolidadas.latest("materialized_at").content
    perfil = next(p for p in conteudo["profiles"] if str(p["id"]) == str(PERFIL_DOCENTE))
    marco = perfil["classificationMilestones"][0]
    retify(
        api_client,
        edital,
        [
            {
                "targetPath": f"/profiles/id={PERFIL_DOCENTE}/classificationMilestones/"
                f"id={marco['id']}/tiebreakers/-",
                "operation": "ADD",
                "newValue": {
                    "id": "00000000-0000-0000-0000-0000000005d1",
                    "order": len(marco["tiebreakers"]) + 1,
                    "type": "MENOR_VALOR_DE_FATO",
                    "parameters": {"factId": NASCIMENTO},
                    "whenMissing": "ULTIMO_NO_CRITERIO",
                },
            }
        ],
        suffix="desempate",
    )

    assert "serve de critério de desempate, conforme o Edital" in texto(pagina(client, inscricao))


def test_corrigir_em_seus_dados_volta_a_inscricao_com_a_data_nova(client, inscricao):
    aqui = reverse("portal:inscricao", args=[inscricao.id])
    dados = f"{reverse('portal:meus-dados')}?destino={aqui}"
    assert f'href="{dados}"' in pagina(client, inscricao)

    client.get(dados)
    resposta = client.post(
        reverse("portal:meus-dados"),
        {"nome": MARIA.nome, "cpf": MARIA.cpf, "data_nascimento": "07/03/1998"},
    )

    assert resposta["Location"] == aqui
    assert "07/03/1998" in pagina(client, inscricao)


def test_o_envio_congela_a_mesma_data_nos_dois_lugares(client, inscricao):
    """E o que alguém montar no pedido não conta: não há duas datas para a mesma finalidade."""
    enviar(client, inscricao, **{f"fato-{NASCIMENTO}": "1950-05-05"})

    enviada = Inscricao.objects.get()
    assert enviada.status == Inscricao.Status.SUBMETIDA
    assert enviada.data_nascimento == NO_CADASTRO
    assert ValorDeFato.objects.get(inscricao=enviada).valor_data == NO_CADASTRO
    assert f"Dado NASCIMENTO {NO_CADASTRO:%d/%m/%Y}" in texto(pagina(client, inscricao))


def test_a_data_nao_se_guarda_no_rascunho_nem_por_pedido_montado(client, inscricao):
    client.post(
        reverse("portal:guardar-campos", args=[inscricao.id]), {f"fato-{NASCIMENTO}": "1950-05-05"}
    )
    client.post(
        reverse("portal:inscricao", args=[inscricao.id]),
        {"telefone": TELEFONE, "modalidade": str(inscricao.modality_id), f"fato-{NASCIMENTO}": "x"},
    )
    informar(inscricao, {NASCIMENTO: "1950-05-05"}, identidade=MARIA)

    assert inscricao.fatos_do_rascunho == {}


def test_mudar_o_cadastro_depois_nao_muda_a_enviada(client, inscricao):
    enviar(client, inscricao)

    CandidateIdentity.objects.filter(subject=MARIA.subject).update(data_nascimento=date(1950, 5, 5))

    enviada = Inscricao.objects.get()
    assert enviada.data_nascimento == ValorDeFato.objects.get().valor_data == NO_CADASTRO


def test_sem_data_no_cadastro_o_envio_leva_ate_ela(client, edital):
    CandidateIdentity.objects.filter(subject=MARIA.subject).update(data_nascimento=None)
    identificar(client, dataclasses.replace(MARIA, data_nascimento=None))
    inscricao = pronta(edital)

    revisao = pagina(client, inscricao, "revisao")

    assert "Falta informar sua data de nascimento." in texto(revisao)
    assert "Enviar inscrição</button>" not in revisao


def test_com_a_data_congelada_a_tela_diz_com_quem_falar(client, api_client, edital, inscricao):
    """Desde a primeira enviada, a data do cadastro é corrigida pela instituição (180, D-001)."""
    retify(
        api_client,
        edital,
        [
            {
                "targetPath": f"/profiles/id={PERFIL_TECNICO}/declaredFacts/-",
                "operation": "ADD",
                "newValue": {
                    "id": OUTRO,
                    "code": "NASC",
                    "label": "Data de nascimento",
                    "type": "NASCIMENTO",
                },
            }
        ],
        suffix="tecnico",
    )
    client.post(reverse("portal:revisao", args=[inscricao.id]), {"reconhecer_versao": "1"})
    enviar(client, inscricao)
    assert Inscricao.objects.get().status == Inscricao.Status.SUBMETIDA

    corpo = pagina(client, pronta(edital, PERFIL_TECNICO))

    assert "Você já enviou uma inscrição com ela. Se estiver errada, fale antes" in texto(corpo)
    assert "corrija em Seus dados" not in corpo


def test_ao_lado_de_outro_dado_so_o_outro_se_pergunta(client, api_client, edital, inscricao):
    declarar_fato(api_client, edital, OUTRO, "MESES", "INTEIRO", sufixo="meses")

    corpo = pagina(client, inscricao)

    assert f'name="fato-{OUTRO}"' in corpo and f'name="fato-{NASCIMENTO}"' not in corpo
    assert "Informe Dado MESES." in texto(pagina(client, inscricao, "revisao"))


def test_o_apoio_nao_diz_que_falta_o_que_o_cadastro_tem(edital, inscricao):
    from processo_seletivo.apoio.application.cartao import _dados_que_faltam

    conteudo = edital.versoes_consolidadas.latest("materialized_at").content
    assert _dados_que_faltam(inscricao, conteudo, falta_o_telefone=False) == []
