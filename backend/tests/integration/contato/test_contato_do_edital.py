"""O contato do Edital do nascimento à Retificação, e a quem se responde (238)."""

import hashlib
import re

import pytest
from django.core import mail
from django.urls import reverse

from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.sondas import ambiente
from processo_seletivo.editais.domain import contato
from processo_seletivo.editais.domain.contato import Contato
from processo_seletivo.identidade.application.mensagem import enviar_codigo
from processo_seletivo.inscricoes.application.mensagem import enviar_comprovante
from processo_seletivo.portal import canal_da_conta
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.publicacoes.application import atendimento
from processo_seletivo.publicacoes.models import Publicacao
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from tests.fixtures.autoridades import declarar_canal
from tests.fixtures.candidato import MARIA
from tests.fixtures.edital import actor_headers, complete_draft
from tests.fixtures.legado import publicar_na_versao_anterior
from tests.fixtures.publicacao import create_retification, publish_original, retify
from tests.integration.diagnostico.conftest import contexto
from tests.interface.conftest import identificar
from tests.unit.publicacoes.test_pdf import texto_de

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

EMAIL = "selecao@exemplo.test"
NOVO = "nova.caixa@exemplo.test"
UNIDADE = "unidade@exemplo.test"
NUMERO = "(27) 3198-0925"
HORARIO = "segunda a sexta, das 8h às 17h"


def _troca(valor, campo="contactEmail"):
    return {"targetPath": f"/{campo}", "operation": "REPLACE", "newValue": valor}


def _documento(edital):
    publicacao = Publicacao.objects.filter(edital=edital).latest("publication_order")
    return " ".join(texto_de(bytes(publicacao.documento.bytes)).split())


@pytest.fixture
def publicado(api_client, manager_headers, process_payload):
    return publish_original(api_client, manager_headers, process_payload)


@pytest.fixture
def do_acervo(api_client, manager_headers, process_payload):
    return publicar_na_versao_anterior(api_client, manager_headers, process_payload)


# --- Criar e compor -------------------------------------------------------------------------------


@pytest.mark.parametrize("email", [None, "", "sem-arroba"])
def test_criar_sem_e_mail_valido_nao_grava_nada(
    api_client, manager_headers, process_payload, email
):
    """FR-14001: a recusa é anterior a qualquer escrita."""
    process_payload["firstEdital"]["contactEmail"] = email
    if email is None:
        del process_payload["firstEdital"]["contactEmail"]
    resposta = api_client.post(
        "/api/v1/admin/processos", process_payload, format="json", **manager_headers
    )
    assert resposta.status_code in (400, 422), resposta.content
    assert not ProcessoSeletivo.objects.exists() and not Edital.objects.exists()


def test_o_rascunho_troca_o_contato_e_o_silencio_o_preserva(
    api_client, manager_headers, process_payload
):
    api_client.post("/api/v1/admin/processos", process_payload, format="json", **manager_headers)
    edital = Edital.objects.get()

    def gravar(**extra):
        edital.refresh_from_db()
        resposta = api_client.put(
            f"/api/v1/admin/editais/{edital.id}/rascunho",
            {**complete_draft(), **extra},
            format="json",
            **actor_headers("elaboradora", ["edital:elaborar"], key="rascunho-contato-0001"),
            HTTP_IF_MATCH=f'"{edital.revision}"',
        )
        edital.refresh_from_db()
        return resposta

    declarado = {
        "contactEmail": NOVO,
        "contactPhone": "2731980925",
        "contactPhoneIsWhatsapp": True,
        "contactHours": HORARIO,
    }
    assert gravar(**declarado).status_code == 200
    assert gravar().status_code == 200
    assert contato.do_edital_em_elaboracao(edital) == Contato(NOVO, NUMERO, True, HORARIO)
    assert gravar(contactPhone=NUMERO).status_code == 422, "quem fala do contato diz o e-mail"


def test_a_publicacao_recusa_o_edital_sem_contato(
    api_client, manager_headers, process_payload, de_antes_da_217
):
    """FR-14023: o Edital que ficou em elaboração desde antes da `238`."""
    api_client.post("/api/v1/admin/processos", process_payload, format="json", **manager_headers)
    edital = Edital.objects.get()
    preparador = actor_headers(
        "preparador", ["edital:elaborar", "edital:submeter"], key="sem-contato-0001"
    )
    gravado = api_client.put(
        f"/api/v1/admin/editais/{edital.id}/rascunho",
        complete_draft(),
        format="json",
        **preparador,
        HTTP_IF_MATCH=f'"{edital.revision}"',
    )
    assert gravado.status_code == 200, gravado.content
    Edital.objects.filter(pk=edital.pk).update(contato_email="")
    edital.refresh_from_db()
    submetido = api_client.post(
        f"/api/v1/admin/editais/{edital.id}/submissoes",
        format="json",
        **preparador,
        HTTP_IF_MATCH=f'"{edital.revision}"',
    )
    assert submetido.status_code >= 400
    assert "não informa o e-mail de contato" in submetido.json()["detail"]


# --- O documento e a página -----------------------------------------------------------------------


def test_o_documento_traz_o_item_e_a_linha_do_resumo(publicado):
    """FR-14010, FR-14011, FR-14014: gerados ainda que o texto da seção esteja vazio."""
    texto = _documento(publicado)
    assert "Dúvidas e contato" in texto
    assert f"exclusivamente pelo e-mail: {EMAIL}." in texto
    # A linha do resumo remete ao número do item, como as demais (FR-1370 da `069`).
    assert re.search(rf"Dúvidas:? {re.escape(EMAIL)}\W+(ver )?item \d", texto), texto[:3000]


def test_a_pagina_publica_mostra_o_contato_vigente(client, api_client, publicado):
    """FR-14044, com o telefone que uma Retificação acrescentou."""
    endereco = reverse("portal:selecao", args=[publicado.id])
    assert f'href="mailto:{EMAIL}"' in client.get(endereco).content.decode()
    retify(
        api_client,
        publicado,
        [_troca(NUMERO, "contactPhone"), _troca(True, "contactPhoneIsWhatsapp")],
    )
    assert f"ou WhatsApp {NUMERO}" in client.get(endereco).content.decode()


def test_o_acervo_sem_contato_fica_como_estava(client, api_client, do_acervo):
    """FR-14015, FR-14024, FR-14026: nada se inventa, e outro assunto se retifica."""
    pagina = client.get(reverse("portal:selecao", args=[do_acervo.id])).content.decode()
    assert "Dúvidas sobre este Edital" not in pagina
    assert atendimento.contato_vigente(do_acervo.id) == Contato()
    retify(api_client, do_acervo, [_troca("Título corrigido", "title")])
    assert "Dúvidas e contato" not in _documento(do_acervo)


@pytest.mark.parametrize(
    ("edital", "diz"),
    [
        ("publicado", EMAIL),
        (
            "do_acervo",
            "Não foi declarado neste Edital. As mensagens do GPS citam o canal da unidade",
        ),
    ],
)
def test_a_pagina_da_gestao_diz_o_contato_e_como_ele_muda(client, settings, request, edital, diz):
    """UX-4103."""
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "gestora", ["gestor"])
    alvo = request.getfixturevalue(edital)
    corpo = client.get(reverse("interface:detalhe", args=[alvo.id])).content.decode()
    texto = " ".join(corpo.split())
    assert diz in texto and "Altera-se por Retificação." in texto


# --- A Retificação --------------------------------------------------------------------------------


def test_o_horario_entra_e_sai_por_retificacao(client, api_client, publicado):
    """FR-14009, FR-14025: sai no documento e na página, e sai deles quando retirado."""
    endereco = reverse("portal:selecao", args=[publicado.id])
    assert "Horário de atendimento" not in _documento(publicado)
    retify(api_client, publicado, [_troca(HORARIO, "contactHours")])
    documento = _documento(publicado)
    assert f"pelo e-mail: {EMAIL}. Horário de atendimento: {HORARIO}." in documento
    assert f"{EMAIL}; horário de atendimento: {HORARIO}" in documento
    assert f"Horário de atendimento: {HORARIO}" in client.get(endereco).content.decode()
    retify(api_client, publicado, [_troca("", "contactHours")], suffix="b")
    assert "Horário de atendimento" not in _documento(publicado)
    # A lista do que a Retificação mudou segue dizendo o nome do campo; o horário é que sai.
    assert "Horário de atendimento:" not in client.get(endereco).content.decode()


def test_o_acervo_declara_o_contato_por_retificacao(api_client, do_acervo):
    """FR-14025."""
    retify(api_client, do_acervo, [_troca(NOVO)])
    assert atendimento.contato_vigente(do_acervo.id).email == NOVO


def test_a_retificacao_troca_e_o_documento_publicado_nao_muda(api_client, publicado):
    """FR-14022, FR-14026."""
    original = Publicacao.objects.get(edital=publicado)
    antes = hashlib.sha256(bytes(original.documento.bytes)).hexdigest()
    versao = VersaoConsolidada.objects.get(edital=publicado)
    retify(api_client, publicado, [_troca(NOVO)])
    assert atendimento.contato_vigente(publicado.id).email == NOVO
    original.refresh_from_db()
    versao.refresh_from_db()
    assert hashlib.sha256(bytes(original.documento.bytes)).hexdigest() == antes
    assert versao.content["contactEmail"] == EMAIL
    assert f"pelo e-mail: {NOVO}." in _documento(publicado)


@pytest.mark.parametrize("valor", [None, ""])
def test_o_e_mail_declarado_nao_se_apaga(api_client, publicado, valor):
    """FR-14025."""
    recusa = create_retification(api_client, publicado, [_troca(valor)], esperar=422)
    assert recusa["code"] == "contact_email_removed"


# --- A quem se responde ---------------------------------------------------------------------------


def test_a_resposta_vai_ao_contato_do_edital_e_a_dos_demais_a_quem_envia(settings):
    """FR-14030 a FR-14033: cada mensagem com o seu, sem mexer no remetente nem no destinatário."""
    settings.DEFAULT_FROM_EMAIL = "Seleções <nao-responda@exemplo.test>"
    dados = {
        "protocolo": "P1",
        "verificacao": "V1",
        "selecao": "Seleção\nEdital 1/2026",
        "perfil": "Perfil",
        "modalidade": "AC",
        "quando": "01/10/2026",
        "documentos": [],
        "endereco": "http://x/",
    }
    mail.outbox = []
    enviar_comprovante(para="a@exemplo.test", dados=dados, contato=EMAIL)
    enviar_comprovante(para="b@exemplo.test", dados=dados, contato=NOVO)
    enviar_codigo(para="c@exemplo.test", codigo="123456")
    assert [m.reply_to for m in mail.outbox] == [[EMAIL], [NOVO], ["nao-responda@exemplo.test"]]
    assert {m.from_email for m in mail.outbox} == {settings.DEFAULT_FROM_EMAIL}
    assert [m.to for m in mail.outbox] == [
        ["a@exemplo.test"],
        ["b@exemplo.test"],
        ["c@exemplo.test"],
    ]
    for mensagem in mail.outbox:
        # FR-14040: a mensagem segue pedindo que não se responda.
        assert "não responda" in mensagem.body


# --- O canal: do Edital, senão da unidade ---------------------------------------------------------


def test_o_canal_e_o_do_edital_senao_o_da_unidade(api_client, do_acervo):
    """FR-14041: a decisão que aposentou o canal da instalação."""
    declarar_canal(UNIDADE)
    assert atendimento.do_edital(do_acervo).canal() == UNIDADE
    retify(api_client, do_acervo, [_troca(NOVO)])
    assert atendimento.do_edital(do_acervo).canal() == NOVO


def test_antes_de_provar_quem_e_so_o_destino_conta(inscricao_de_maria):
    """FR-14051, FR-14052: o canal não denuncia em que Edital alguém se inscreveu. O de quem já
    enviou inscrição está em `portal/test_saidas_e_falhas.py`."""
    declarar_canal(UNIDADE)
    selecao = reverse("portal:selecao", args=[inscricao_de_maria.edital_id])
    assert canal_da_conta.da_requisicao(None, "") == UNIDADE
    assert canal_da_conta.da_requisicao(None, "/nao-existe/") == UNIDADE
    assert canal_da_conta.da_requisicao(None, selecao) == EMAIL
    # Rascunho não é participação.
    assert canal_da_conta.da_requisicao(MARIA, "") == UNIDADE


def test_o_diagnostico_acusa_a_unidade_ativa_sem_canal():
    """FR-14054."""
    declarar_canal("")
    lida = ambiente.canal_de_atendimento(contexto())
    assert lida.situacao == nomes.ATENCAO and "Cefor" in lida.evidencia
    declarar_canal(UNIDADE)
    assert ambiente.canal_de_atendimento(contexto()).situacao == nomes.OPERACIONAL
