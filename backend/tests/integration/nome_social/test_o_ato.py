"""Informar, mudar e retirar o nome social (243, FR-14500 a FR-14509)."""

from datetime import date

import pytest
from django.db import DatabaseError, connection, transaction
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.application import associacao, nome_social
from processo_seletivo.identidade.models import CandidateIdentity, NomeSocialRegistrado
from processo_seletivo.inscricoes.application.rascunho import abrir_inscricao
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.candidato import MARIA, PERFIL_DOCENTE, identificar
from tests.fixtures.nome_social import LIA, informar

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]
TELA = "portal:meus-dados"


def nascimento(anos):
    hoje = timezone.localdate()
    return date(hoje.year - anos, 1, 1)


def enviar(client, **campos):
    dados = {"nome": MARIA.nome, "cpf": MARIA.cpf, "data_nascimento": "01/01/2000", **campos}
    return client.post(reverse(TELA), dados)


def test_vale_na_hora_e_em_todas_as_inscricoes(inscricao_de_maria, client):
    conta = identificar(client, MARIA)
    assert enviar(client, nome_social="  Lia \u200b  Prado ").status_code == 302

    conta.refresh_from_db()
    inscricao_de_maria.refresh_from_db()
    assert (conta.nome, conta.nome_civil) == (LIA, MARIA.nome)
    assert (inscricao_de_maria.nome, inscricao_de_maria.nome_civil) == (LIA, MARIA.nome)
    # E a lista que ordena ou lê pelo banco também.
    assert list(Inscricao.objects.order_by("nome").values_list("nome", flat=True)) == [LIA]


def test_mudar_e_retirar_deixam_historico_e_a_trilha_nao_diz_o_nome(inscricao_de_maria, client):
    conta = identificar(client, MARIA)
    for nome in (LIA, "Lia Moraes", "Lia Moraes", ""):
        nome_social.gravar(conta, nome)
    inscricao_de_maria.refresh_from_db()
    assert inscricao_de_maria.nome == MARIA.nome
    assert list(
        NomeSocialRegistrado.objects.order_by("registrado_em").values_list("nome_social", flat=True)
    ) == [LIA, "Lia Moraes", ""]
    eventos = RegistroAuditoria.objects.filter(operation__contains="NOME_SOCIAL")
    assert [e.operation for e in eventos.order_by("occurred_at")] == [
        nome_social.INFORMAR,
        nome_social.MUDAR,
        nome_social.RETIRAR,
    ]
    assert not any("Lia" in f"{e.reason}{e.detalhe}" for e in eventos)


def test_a_enviada_so_aceita_o_nome_da_conta(inscricao_enviada, client):
    """O gatilho: nem outro nome, nem outra coluna junto."""
    identificar(client, MARIA)
    linha = Inscricao.objects.filter(pk=inscricao_enviada.pk)
    for campos in ({"nome_social": "Outra"}, {"nome_social": LIA, "telefone": "1"}):
        with pytest.raises(DatabaseError), transaction.atomic():
            linha.update(**campos)
    informar(inscricao_enviada)
    assert linha.get().nome == LIA
    with pytest.raises(DatabaseError), transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("UPDATE inscricoes_inscricao SET nome_social = ''")


def test_o_historico_nao_se_reescreve(inscricao_enviada, client):
    identificar(client, MARIA)
    informar(inscricao_enviada)
    for ato in ("update", "delete"):
        with pytest.raises(DatabaseError), transaction.atomic():
            linhas = NomeSocialRegistrado.objects.all()
            linhas.update(nome_social="") if ato == "update" else linhas._raw_delete("default")


def test_gravar_em_nome_e_recusado(inscricao_enviada):
    with pytest.raises(TypeError):
        Inscricao(nome="X")
    with pytest.raises(TypeError):
        CandidateIdentity.objects.update(nome="X")


def test_a_inscricao_aberta_depois_ja_nasce_com_ele(selecao, client):
    conta = identificar(client, MARIA)
    nome_social.gravar(conta, LIA)
    # O contrato da sessão é o de antes: quem responde é a conta, sob a trava.
    nova = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    nova.refresh_from_db()
    assert (nova.nome, nova.nome_civil) == (LIA, MARIA.nome)


@pytest.mark.parametrize(
    ("digitado", "frase"),
    [
        ("maria  SILVA", "É igual ao nome civil"),
        ("123", "Escreva o nome social com letras"),
        ("L" * 256, "no máximo 255"),
    ],
)
def test_o_que_a_tela_recusa(client, digitado, frase):
    conta = identificar(client, MARIA)
    resposta = enviar(client, nome_social=digitado)
    assert frase in resposta.content.decode()
    conta.refresh_from_db()
    assert conta.nome_social == ""


def test_quem_nao_tem_nome_social_nao_nota_diferenca(client):
    conta = identificar(client, MARIA)
    assert enviar(client, nome_social="").status_code == 302
    assert not NomeSocialRegistrado.objects.exists()
    conta.refresh_from_db()
    assert conta.nome == MARIA.nome


@pytest.mark.parametrize("campos", [{"nome_social": "", "nome_social_exibido": ""}, {}])
def test_a_aba_aberta_antes_nao_retira_o_nome_informado_noutra(client, campos):
    """A aba velha guarda outro dado com o campo vazio, ou o formulário nem o traz."""
    conta = identificar(client, MARIA)
    nome_social.gravar(conta, LIA)
    assert enviar(client, nome="Maria Souza", **campos).status_code == 302
    conta.refresh_from_db()
    assert (conta.nome, conta.nome_civil) == (LIA, "Maria Souza")


def test_retirar_e_de_quem_ve_o_nome_na_tela(client):
    conta = identificar(client, MARIA)
    nome_social.gravar(conta, LIA)
    assert f'name="nome_social_exibido" value="{LIA}"' in client.get(reverse(TELA)).content.decode()
    assert enviar(client, nome_social="", nome_social_exibido=LIA).status_code == 302
    conta.refresh_from_db()
    assert conta.nome == MARIA.nome


# --- Quem tem menos de 18 anos --------------------------------------------------------------------


@pytest.fixture
def teo(client):
    conta = identificar(client, MARIA)
    CandidateIdentity.objects.filter(pk=conta.pk).update(data_nascimento=nascimento(16))
    return conta


def do_teo(client, **campos):
    return enviar(client, data_nascimento=f"{nascimento(16):%d/%m/%Y}", **campos)


def test_o_menor_diz_com_quem_pede_e_vale_na_hora(client, teo):
    recusada = do_teo(client, nome_social="Téo").content.decode()
    assert "Informe o nome do seu responsável legal." in recusada
    assert "Marque a declaração" in recusada
    assert 'id="pedido-do-nome-social" data-pedido-do-nome' in recusada

    aceita = do_teo(
        client,
        nome_social="Téo",
        responsavel_do_nome="Helena Prado",
        pedido_com_o_responsavel="1",
    )
    assert aceita.status_code == 302
    teo.refresh_from_db()
    assert teo.nome == "Téo"
    assert NomeSocialRegistrado.objects.get().responsavel == "Helena Prado"


def test_o_menor_corrige_outro_dado_ou_retira_sem_o_responsavel(client, teo):
    nome_social.gravar(teo, "Téo", responsavel="Helena Prado")
    na_tela = {"nome": "Maria Souza", "nome_social_exibido": "Téo"}
    assert do_teo(client, nome_social="Téo", **na_tela).status_code == 302
    assert do_teo(client, nome_social="", **na_tela).status_code == 302
    teo.refresh_from_db()
    assert (teo.nome, teo.nome_social) == ("Maria Souza", "")


def test_do_adulto_nao_se_guarda_responsavel(client):
    identificar(client, MARIA)
    enviar(client, nome_social=LIA, responsavel_do_nome="Alguém", pedido_com_o_responsavel="1")
    assert NomeSocialRegistrado.objects.get().responsavel == ""


# --- A conta que se retoma ------------------------------------------------------------------------


def test_o_nome_informado_na_conta_vazia_acompanha_quem_retoma_a_antiga(inscricao_enviada, client):
    antiga = identificar(client, MARIA)
    vazia = associacao.criar_identidade_com("outro@ex.br", "outro@ex.br")
    nome_social.gravar(vazia, LIA)
    assert associacao.retomar(vazia=vazia, destino=antiga)
    inscricao_enviada.refresh_from_db()
    assert inscricao_enviada.nome == LIA


def test_grava_com_os_privilegios_de_producao(inscricao_enviada, client, como_producao):
    """A role de runtime não altera nem exclui o histórico, e o ato não precisa disso."""
    conta = identificar(client, MARIA)
    with como_producao():
        nome_social.gravar(conta, LIA)
        nome_social.gravar(conta, "Lia Moraes")
    inscricao_enviada.refresh_from_db()
    assert inscricao_enviada.nome == "Lia Moraes"
