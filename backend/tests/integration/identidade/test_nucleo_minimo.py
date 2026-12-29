"""Nome e CPF: pedidos uma vez, reusados sempre, e nunca a quem veio da `009`.

A `009` os coletava a cada identificação, porque a identidade era efêmera. Com ela persistida, pedir
de novo seria cobrar duas vezes o mesmo — e é o tipo de atrito que esta feature existe para tirar.
"""

import uuid
from datetime import date

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.identidade.application import associacao
from processo_seletivo.identidade.application import credenciais as nucleo
from processo_seletivo.identidade.models import CandidateIdentity, novo_subject
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.candidato import PERFIL_DOCENTE, PERFIL_TECNICO

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CPF = "123.456.789-09"


@pytest.fixture
def nova(client):
    identidade = associacao.criar_identidade_com("nova@exemplo.test", "nova@exemplo.test")
    sessao = client.session
    sessao["portal_identidade"] = str(identidade.pk)
    sessao.save()
    return identidade


def test_a_identidade_nova_nao_tem_nucleo(nova):
    assert nucleo.falta_o_nucleo(nova)


def test_a_vaga_leva_ao_formulario_quando_falta_o_nucleo(client, nova, selecao):
    vaga = reverse("portal:inscrever", args=[selecao.id, PERFIL_DOCENTE])
    resposta = client.post(vaga)
    assert resposta["Location"] == reverse("portal:meus-dados")


def test_informados_uma_vez_nao_sao_pedidos_de_novo(client, nova, selecao):
    vaga = reverse("portal:inscrever", args=[selecao.id, PERFIL_DOCENTE])
    client.post(vaga)
    client.post(
        reverse("portal:meus-dados"),
        {"nome": "Maria Silva", "cpf": CPF, "data_nascimento": "01/01/2000"},
    )
    client.post(vaga)

    outra = reverse("portal:inscrever", args=[selecao.id, PERFIL_TECNICO])
    resposta = client.post(outra)

    assert reverse("portal:meus-dados") not in resposta["Location"]
    assert Inscricao.objects.count() == 2


def test_o_rascunho_recebe_o_nucleo_da_identidade(client, nova, selecao):
    client.post(
        reverse("portal:meus-dados"),
        {"nome": "Maria Silva", "cpf": CPF, "data_nascimento": "01/01/2000"},
    )
    client.post(reverse("portal:inscrever", args=[selecao.id, PERFIL_DOCENTE]))

    inscricao = Inscricao.objects.get()
    assert inscricao.nome == "Maria Silva"
    assert inscricao.cpf_normalizado == "12345678909"


def test_quem_veio_da_009_nunca_ve_o_formulario(client, selecao):
    """A reconciliação já trouxe nome e CPF: pedi-los seria pedir o que o sistema já sabe.

    **Com a data de nascimento, desde a `180`.** A reconciliação não a traz, e quem veio da `009`
    sem ela vai a "Seus dados" na próxima vaga — só para a data, com nome e CPF já preenchidos
    (FR-8302; `test_nascimento_no_nucleo.py`). Este caso é o de quem já a informou.
    """
    legada = CandidateIdentity.objects.create(
        subject=novo_subject(),
        nome_civil="Maria Silva",
        cpf_normalizado="12345678909",
        data_nascimento=date(1998, 3, 7),
        created_at=timezone.now(),
    )
    associacao.associar_credencial(legada, "maria@exemplo.test", "maria@exemplo.test")
    sessao = client.session
    sessao["portal_identidade"] = str(legada.pk)
    sessao.save()

    resposta = client.post(reverse("portal:inscrever", args=[selecao.id, PERFIL_DOCENTE]))

    assert reverse("portal:meus-dados") not in resposta["Location"]


def test_cpf_invalido_e_recusado_com_explicacao(client, nova):
    resposta = client.post(
        reverse("portal:meus-dados"),
        {"nome": "Maria Silva", "cpf": "111.111.111-11", "data_nascimento": "01/01/2000"},
    )
    corpo = resposta.content.decode()
    # A recusa afirma o que o sistema confere — os dígitos verificadores —, e não a existência do
    # número: nenhuma consulta à Receita acontece aqui.
    assert "não formam um CPF válido" in corpo
    assert "não existe" not in corpo


def test_primeiro_nome_sozinho_e_recusado(client, nova):
    """O nome vai no comprovante, e é por ele que a conferência documental acontece."""
    resposta = client.post(
        reverse("portal:meus-dados"), {"nome": "Maria", "cpf": CPF, "data_nascimento": "01/01/2000"}
    )
    assert "nome completo" in resposta.content.decode()


def test_o_cpf_congela_depois_da_primeira_enviada(client, nova, selecao):
    from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

    client.post(
        reverse("portal:meus-dados"),
        {"nome": "Maria Silva", "cpf": CPF, "data_nascimento": "01/01/2000"},
    )
    Inscricao.objects.create(
        id=uuid.uuid4(),
        identity_subject=nova.subject,
        edital_id=selecao.id,
        profile_id=PERFIL_DOCENTE,
        nome_civil="Maria Silva",
        cpf=CPF,
        cpf_normalizado="12345678909",
        email="nova@exemplo.test",
        created_at=timezone.now(),
    )
    Inscricao.objects.update(
        status="SUBMETIDA",
        submitted_at=timezone.now(),
        declaracoes_aceitas_em=timezone.now(),
        versao_aceita=VersaoConsolidada.objects.filter(edital_id=selecao.id).first(),
        protocolo="INS-2027-AAAA1111",
    )
    nova.refresh_from_db()

    assert nucleo.cpf_congelado(nova)
    client.post(
        reverse("portal:meus-dados"),
        {"nome": "Maria Silva", "cpf": "987.654.321-00", "data_nascimento": "01/01/2000"},
    )
    nova.refresh_from_db()
    assert nova.cpf_normalizado == "12345678909", "o CPF que consta do comprovante não muda"


def test_corrigir_o_nome_alcanca_o_rascunho_e_nao_a_enviada(client, nova, selecao):
    """Uma regra só para os três campos do núcleo: rascunho acompanha, enviada congela (FR-014)."""
    client.post(
        reverse("portal:meus-dados"),
        {"nome": "Maria Silva", "cpf": CPF, "data_nascimento": "01/01/2000"},
    )
    client.post(reverse("portal:inscrever", args=[selecao.id, PERFIL_DOCENTE]))

    client.post(
        reverse("portal:meus-dados"),
        {"nome": "Maria S. Silva", "cpf": CPF, "data_nascimento": "01/01/2000"},
    )

    inscricao = Inscricao.objects.get()
    corpo = client.get(reverse("portal:inscricao", args=[inscricao.id])).content.decode()
    assert "Maria S. Silva" in corpo, "o rascunho aberto acompanha a identidade"


def test_quem_informou_o_nucleo_volta_para_a_vaga_que_escolheu(client, nova, selecao):
    """O retorno é a página da vaga, e não mais um interstício que não dizia nada.

    A tela que ficava aqui — "Tudo certo", uma frase e um botão — não nomeava a seleção nem a vaga,
    e não trazia nada que a página seguinte não trouxesse. O clique continua existindo, porque
    abrir rascunho é ato auditado e `inscrever` é POST desde a `009`; o que muda é onde ele
    acontece.
    """
    client.post(reverse("portal:inscrever", args=[selecao.id, PERFIL_DOCENTE]))

    resposta = client.post(
        reverse("portal:meus-dados"),
        {"nome": "Maria Silva", "cpf": CPF, "data_nascimento": "01/01/2000"},
    )

    vaga = reverse("portal:selecao", args=[selecao.id])
    assert resposta["Location"] == f"{vaga}#vaga-{PERFIL_DOCENTE}"
    assert Inscricao.objects.count() == 0, "voltar à vaga não pratica o ato"


def test_destino_que_nao_e_vaga_volta_para_as_inscricoes(client, nova):
    """Um destino inesperado não é convite a praticar ato nenhum."""
    from processo_seletivo.portal.views import CHAVE_DO_DESTINO

    sessao = client.session
    sessao[CHAVE_DO_DESTINO] = "/portal/sair"
    sessao.save()

    resposta = client.post(
        reverse("portal:meus-dados"),
        {"nome": "Maria Silva", "cpf": CPF, "data_nascimento": "01/01/2000"},
    )

    assert resposta["Location"] == reverse("portal:inscricoes")
