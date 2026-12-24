"""A mensagem de teste, e o recebimento (224, FR-12637 a FR-12650).

**O correio é um servidor de verdade**, local e de vida curta (`correio_falso`): o que se confere é
a conversa — o envelope, um destinatário, nenhum envio a mais — e a resposta que o servidor dá. O
`locmem` do Django não serviria: ele é justamente o mecanismo que "não entrega a ninguém", e ali o
teste nem é oferecido.
"""

import socket
import threading
from datetime import timedelta

import pytest
from django.core import mail
from django.db import connection, connections
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.avisos.models import Aviso
from processo_seletivo.diagnostico.application import acesso, mensagem_de_teste
from processo_seletivo.diagnostico.domain import degraus, limites
from processo_seletivo.diagnostico.models import MensagemDeTeste
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.diagnostico import administradora, ator_de, gravar_mensagem
from tests.integration.diagnostico.conftest import so_no_postgresql

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

ENDERECO = "selecao.exemplo.test"
SENHA = "senha-do-correio-sentinela"


@pytest.fixture
def ines():
    return administradora()


@pytest.fixture
def ator(ines):
    return ator_de(ines)


# --- O envio --------------------------------------------------------------------------------------


def test_a_mensagem_vai_a_caixa_de_quem_pediu_e_a_mais_ninguem(ator, ines, correio_falso):
    """FR-12637, FR-12642, SC-6204: um destinatário, sem cópia, fora da fila dos avisos."""
    servidor = correio_falso()

    mensagem = mensagem_de_teste.enviar(ator, endereco_publico=ENDERECO, correlation_id="teste-1")

    assert (mensagem.envio, mensagem.recusa) == (degraus.ACEITA, "")
    (recebida,) = servidor.mensagens
    assert recebida["para"] == ["ines@exemplo.test"]
    assert recebida["de"] == "selecao@exemplo.test"
    cabecalhos = recebida["conteudo"].split("\n\n", 1)[0].replace("\r", "")
    assert "\nTo: ines@exemplo.test" in cabecalhos
    assert "\nCc:" not in cabecalhos and "\nBcc:" not in cabecalhos
    # Fora da fila dos avisos, e fora da caixa de saída em memória: a conversa foi com o servidor.
    assert not Aviso.objects.exists()
    assert mail.outbox == []
    assert MensagemDeTeste.objects.get() == mensagem
    assert mensagem.autor == ines


def test_o_endereco_que_chega_na_requisicao_nao_tem_por_onde_entrar(ator):
    """FR-12637, D-007: nenhum caso de uso da mensagem tem parâmetro de endereço de destino."""
    import inspect

    for funcao in (mensagem_de_teste.enviar, mensagem_de_teste.conferir):
        parametros = set(inspect.signature(funcao).parameters)
        assert not parametros & {"destinatario", "email", "para", "endereco", "to"}, funcao


def test_o_texto_identifica_o_teste_e_nao_traz_link_nem_resultado(ator, correio_falso):
    """FR-12643: o sistema, o ambiente, o instante e a referência; nada que autentique ou vaze."""
    servidor = correio_falso()

    mensagem = mensagem_de_teste.enviar(ator, endereco_publico=ENDERECO)

    assunto = mensagem_de_teste.assunto(ENDERECO)
    corpo = mensagem_de_teste.corpo(mensagem, ENDERECO)
    assert assunto == "[GPS] Mensagem de teste — selecao.exemplo.test"
    quando = timezone.localtime(mensagem.pedida_em)
    assert f"em {quando:%d/%m/%Y} às {quando:%H:%M}" in corpo
    assert f"Referência do teste: {mensagem.referencia}" in corpo
    assert "Ambiente: desenvolvimento — selecao.exemplo.test" in corpo
    assert "informe o recebimento" in corpo
    assert "Se você não pediu este teste" in corpo
    for proibido in ("http://", "https://", "www.", "veredito", "comprometido", SENHA, "smtp"):
        assert proibido not in corpo.lower(), proibido
    assert "ines@exemplo.test" not in corpo
    # O que o servidor recebeu é esse texto, e o registro não guarda o endereço (FR-12650).
    assert mensagem.referencia in servidor.mensagens[0]["conteudo"]
    campos = {campo.name for campo in MensagemDeTeste._meta.get_fields()}
    assert campos == {
        "id",
        "autor",
        "pedida_em",
        "referencia",
        "envio",
        "recusa",
        "recebimento",
        "recebimento_em",
    }


def test_o_endereco_publico_que_nao_e_nome_de_servidor_nao_vai_ao_assunto():
    """O endereço vem do cabeçalho da requisição: o que não parece servidor fica de fora."""
    assert mensagem_de_teste.assunto("selecao.exemplo.test:8443").endswith(":8443")
    for estranho in ("exemplo.test\r\nBcc: x@y", "a b", "<script>", ""):
        assert mensagem_de_teste.assunto(estranho) == "[GPS] Mensagem de teste"


def test_cada_mensagem_grava_um_evento_na_trilha_aceita_ou_nao(ator, ines, correio_falso):
    """FR-12644, FR-12645: o desfecho e a classe, sem endereço e sem resposta do servidor."""
    correio_falso()
    aceita = mensagem_de_teste.enviar(ator, correlation_id="c-1")
    correio_falso(aceita_o_remetente=False)
    recusada = mensagem_de_teste.enviar(ator, correlation_id="c-2")

    eventos = list(RegistroAuditoria.objects.order_by("occurred_at"))
    assert [e.operation for e in eventos] == [mensagem_de_teste.OPERACAO_DO_ENVIO] * 2
    assert [e.aggregate_id for e in eventos] == [aceita.id, recusada.id]
    assert [e.detalhe for e in eventos] == [
        {"envio": degraus.ACEITA, "recusa": ""},
        {"envio": degraus.NAO_ACEITA, "recusa": degraus.REMETENTE},
    ]
    assert {e.actor_subject for e in eventos} == {ines.username}
    assert {e.permission for e in eventos} == {acesso.PERMISSAO}
    assert "exemplo.test" not in str([e.detalhe for e in eventos])


def test_sem_email_na_entrada_institucional_nao_ha_teste(correio_falso):
    """FR-12638: a página diz por quê, e não oferece digitar um endereço."""
    correio_falso()
    sem_email = ator_de(administradora("caio", nome="Caio Institucional", email=""))

    assert mensagem_de_teste.conferir(sem_email)["recusa"].code == (
        mensagem_de_teste.SEM_DESTINATARIO
    )
    with pytest.raises(DomainError) as recusa:
        mensagem_de_teste.enviar(sem_email)

    assert recusa.value.code == mensagem_de_teste.SEM_DESTINATARIO
    assert "não trouxe um endereço de e-mail" in recusa.value.detail
    assert not MensagemDeTeste.objects.exists()
    assert not RegistroAuditoria.objects.exists()


def test_onde_o_correio_nao_entrega_o_teste_nao_e_enviado(ator):
    """FR-12639: o mecanismo da suíte guarda a mensagem na memória e não a entrega a ninguém."""
    assert mensagem_de_teste.correio_entrega() is False
    assert mensagem_de_teste.conferir(ator)["recusa"].code == mensagem_de_teste.CORREIO_NAO_ENTREGA

    with pytest.raises(DomainError) as recusa:
        mensagem_de_teste.enviar(ator)

    assert recusa.value.code == mensagem_de_teste.CORREIO_NAO_ENTREGA
    assert mail.outbox == []
    assert not MensagemDeTeste.objects.exists()


# --- O limite -------------------------------------------------------------------------------------


def test_a_quarta_da_hora_e_recusada_e_diz_quando_a_proxima_pode_sair(ator, ines, correio_falso):
    """FR-12640, SC-6210: três por hora, para o sistema inteiro, aceitas ou não."""
    servidor = correio_falso()
    bia = administradora("bia", nome="Bia Institucional", email="bia@exemplo.test")
    mais_antiga = gravar_mensagem(bia, ha=timedelta(minutes=50))
    gravar_mensagem(ines, ha=timedelta(minutes=30), envio=degraus.NAO_ACEITA)
    gravar_mensagem(ines, ha=timedelta(minutes=10))

    conferida = mensagem_de_teste.conferir(ator)
    with pytest.raises(DomainError) as recusa:
        mensagem_de_teste.enviar(ator)

    assert (recusa.value.code, recusa.value.status) == (mensagem_de_teste.LIMITE_ATINGIDO, 429)
    proxima = timezone.localtime(mais_antiga.pedida_em + limites.JANELA_DAS_MENSAGENS)
    assert f"a partir das {proxima:%H:%M}" in recusa.value.detail
    assert (conferida["restam"], conferida["recusa"].code) == (0, mensagem_de_teste.LIMITE_ATINGIDO)
    assert servidor.mensagens == []
    assert MensagemDeTeste.objects.count() == 3


def test_o_que_saiu_ha_mais_de_uma_hora_nao_conta(ator, ines, correio_falso):
    correio_falso()
    for minutos in (61, 90, 200):
        gravar_mensagem(ines, ha=timedelta(minutes=minutos))

    assert mensagem_de_teste.conferir(ator)["restam"] == 3
    mensagem_de_teste.enviar(ator)

    assert mensagem_de_teste.conferir(ator)["restam"] == 2


def test_a_tentativa_e_gravada_antes_do_envio_como_nao_aceita(ator, correio_falso, monkeypatch):
    """D-008: o processo que morrer no meio deixa uma tentativa contada e não aceita."""
    correio_falso()
    visto = {}

    def espiar(mensagem, destinatario, endereco_publico):
        gravada = MensagemDeTeste.objects.get(id=mensagem.id)
        visto["estado"] = (gravada.envio, gravada.recusa)
        raise RuntimeError("o processo morreu no meio do envio")

    monkeypatch.setattr(mensagem_de_teste, "_despachar", espiar)

    with pytest.raises(RuntimeError):
        mensagem_de_teste.enviar(ator)

    assert visto["estado"] == (degraus.NAO_ACEITA, degraus.OUTRA)
    # A linha ficou, contada para o limite, e nenhuma trilha afirma um desfecho que não houve.
    assert mensagem_de_teste.conferir(ator)["restam"] == 2
    assert not RegistroAuditoria.objects.exists()


@so_no_postgresql
@pytest.mark.django_db(transaction=True)
def test_duas_confirmacoes_simultaneas_nao_furam_o_limite(correio_falso):
    """D-008, FR-12640: com duas já contadas, de duas simultâneas só uma sai."""
    correio_falso()
    ines = administradora()
    ator = ator_de(ines)
    gravar_mensagem(ines, ha=timedelta(minutes=20))
    gravar_mensagem(ines, ha=timedelta(minutes=10))
    largada = threading.Barrier(2)
    desfechos = []

    def confirmar():
        try:
            largada.wait(timeout=10)
            mensagem_de_teste.enviar(ator)
            desfechos.append("enviou")
        except DomainError as recusa:
            desfechos.append(recusa.code)
        finally:
            connections.close_all()

    fios = [threading.Thread(target=confirmar) for _ in range(2)]
    for fio in fios:
        fio.start()
    for fio in fios:
        fio.join(timeout=30)

    assert sorted(desfechos) == sorted(["enviou", mensagem_de_teste.LIMITE_ATINGIDO])
    assert MensagemDeTeste.objects.count() == 3
    connection.close()


# --- O desfecho, por classe -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("opcoes", "classe"),
    [
        ({"aceita_a_conta": False}, degraus.AUTENTICACAO),
        ({"aceita_o_remetente": False}, degraus.REMETENTE),
        ({"aceita_o_destinatario": False}, degraus.DESTINATARIO),
        ({"apresenta_se": False}, degraus.CONEXAO),
    ],
)
def test_a_recusa_do_servidor_e_guardada_pela_classe(ator, correio_falso, logs, opcoes, classe):
    """FR-12644, FR-12663: a classe na tela e no registro; nada do que o servidor respondeu."""
    correio_falso(**opcoes)

    mensagem = mensagem_de_teste.enviar(ator)

    assert (mensagem.envio, mensagem.recusa) == (degraus.NAO_ACEITA, classe)
    registro = "\n".join(logs)
    assert "diagnostico_mensagem_de_teste_nao_aceita" in registro
    for proibido in (SENHA, "ines@exemplo.test", "gps-sentinela", "recusado pela conta"):
        assert proibido not in registro, proibido


def test_a_porta_fechada_e_o_tempo_esgotado_tem_classe_propria(
    ator, correio_falso, settings, monkeypatch
):
    correio_falso()
    with socket.socket() as livre:
        livre.bind(("127.0.0.1", 0))
        settings.EMAIL_PORT = livre.getsockname()[1]
    assert mensagem_de_teste.enviar(ator).recusa == degraus.CONEXAO

    def sem_resposta(**_):
        raise TimeoutError("timed out")

    monkeypatch.setattr(mensagem_de_teste, "get_connection", sem_resposta)
    assert mensagem_de_teste.enviar(ator).recusa == degraus.TEMPO_ESGOTADO

    def quebrou(**_):
        raise ValueError("resposta inesperada de gps-sentinela")

    monkeypatch.setattr(mensagem_de_teste, "get_connection", quebrou)
    assert mensagem_de_teste.enviar(ator).recusa == degraus.OUTRA


def test_o_tempo_limite_do_envio_e_o_do_teste_e_nao_o_dos_avisos(
    ator, correio_falso, settings, monkeypatch
):
    """FR-12642, D-006: dez segundos, e não os vinte do envio aos candidatos."""
    correio_falso()
    settings.EMAIL_TIMEOUT = 20
    original = mensagem_de_teste.get_connection
    pedido = {}

    def espiar(**opcoes):
        pedido.update(opcoes)
        return original(**opcoes)

    monkeypatch.setattr(mensagem_de_teste, "get_connection", espiar)
    mensagem_de_teste.enviar(ator)

    assert pedido == {"fail_silently": False, "timeout": 10.0}


# --- O recebimento --------------------------------------------------------------------------------


def test_quem_pediu_informa_o_recebimento_e_pode_informar_de_novo(ator, ines):
    """FR-12647, FR-12648: vale o último, e cada registro grava um evento na trilha."""
    mensagem = gravar_mensagem(ines, ha=timedelta(hours=2))

    mensagem_de_teste.informar_recebimento(ator, mensagem.id, degraus.NAO_CHEGOU)
    mensagem_de_teste.informar_recebimento(ator, mensagem.id, degraus.LIXO_ELETRONICO)

    mensagem.refresh_from_db()
    assert mensagem.recebimento == degraus.LIXO_ELETRONICO
    assert mensagem.recebimento_em is not None
    eventos = list(
        RegistroAuditoria.objects.filter(
            operation=mensagem_de_teste.OPERACAO_DO_RECEBIMENTO
        ).order_by("occurred_at")
    )
    assert [(e.previous_state, e.new_state) for e in eventos] == [
        ("", degraus.NAO_CHEGOU),
        (degraus.NAO_CHEGOU, degraus.LIXO_ELETRONICO),
    ]
    assert eventos[-1].detalhe == {"recebimento": degraus.LIXO_ELETRONICO}
    assert MensagemDeTeste.objects.count() == 1


def test_so_quem_pediu_informa(ines):
    """FR-12647: a outra Administradora institucional tem a permissão, e não tem a mensagem."""
    mensagem = gravar_mensagem(ines)
    bia = ator_de(administradora("bia", nome="Bia Institucional", email="bia@exemplo.test"))

    with pytest.raises(DomainError) as recusa:
        mensagem_de_teste.informar_recebimento(bia, mensagem.id, degraus.CAIXA_DE_ENTRADA)

    assert (recusa.value.code, recusa.value.status) == (mensagem_de_teste.DE_OUTRA_PESSOA, 403)
    mensagem.refresh_from_db()
    assert mensagem.recebimento == ""
    assert not RegistroAuditoria.objects.exists()


def test_so_de_mensagem_aceita_e_so_enquanto_o_teste_vale(ator, ines):
    """FR-12646, FR-12647: a mensagem demorou mais de sete dias — o teste não vale mais."""
    recusada = gravar_mensagem(ines, envio=degraus.NAO_ACEITA, recusa=degraus.CONEXAO)
    vencida = gravar_mensagem(ines, ha=limites.VALIDADE_DO_TESTE + timedelta(minutes=1))

    with pytest.raises(DomainError) as nao_aceita:
        mensagem_de_teste.informar_recebimento(ator, recusada.id, degraus.CAIXA_DE_ENTRADA)
    with pytest.raises(DomainError) as fora_da_validade:
        mensagem_de_teste.informar_recebimento(ator, vencida.id, degraus.CAIXA_DE_ENTRADA)

    assert nao_aceita.value.code == mensagem_de_teste.NAO_ACEITA
    assert fora_da_validade.value.code == mensagem_de_teste.FORA_DA_VALIDADE
    assert not RegistroAuditoria.objects.exists()


def test_valor_fora_dos_tres_e_recusado_sem_gravar(ator, ines):
    mensagem = gravar_mensagem(ines)

    for valor in ("", "chegou", "spam", "caixa-de-entrada "):
        with pytest.raises(DomainError) as recusa:
            mensagem_de_teste.informar_recebimento(ator, mensagem.id, valor)
        assert recusa.value.code == mensagem_de_teste.RECEBIMENTO_INVALIDO

    mensagem.refresh_from_db()
    assert mensagem.recebimento == ""
    assert not RegistroAuditoria.objects.exists()


def test_a_mensagem_que_nao_existe_e_404(ator):
    import uuid

    with pytest.raises(DomainError) as recusa:
        mensagem_de_teste.informar_recebimento(ator, uuid.uuid4(), degraus.CAIXA_DE_ENTRADA)

    assert (recusa.value.code, recusa.value.status) == (mensagem_de_teste.INEXISTENTE, 404)


def test_quem_perdeu_o_papel_nao_informa(ines):
    """O caso-limite "quem pediu a mensagem perdeu o papel": a permissão é conferida de novo."""
    mensagem = gravar_mensagem(ines)
    sem_o_papel = ator_de(ines, "unidade:administrar")

    with pytest.raises(DomainError) as recusa:
        mensagem_de_teste.informar_recebimento(sem_o_papel, mensagem.id, degraus.CAIXA_DE_ENTRADA)

    assert (recusa.value.code, recusa.value.status) == ("forbidden", 403)
    mensagem.refresh_from_db()
    assert mensagem.recebimento == ""
