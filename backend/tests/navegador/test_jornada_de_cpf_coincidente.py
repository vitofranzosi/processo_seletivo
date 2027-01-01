"""A evidência privada atravessa candidato e comissão num navegador real (182, SC-2948)."""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.test import Client  # noqa: E402
from django.urls import reverse  # noqa: E402

from processo_seletivo.coincidencias.models import EvidenciaDeIdentificacao  # noqa: E402
from tests.builders.coincidencias import acrescentar_inscricao  # noqa: E402
from tests.fixtures.arquivo_pdf import pdf_de  # noqa: E402
from tests.fixtures.candidato import MARIA, identificar  # noqa: E402
from tests.seguranca.apoio import pessoa, vincular  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

OUVIR_A_CSP = """
window.__violacoes = [];
document.addEventListener('securitypolicyviolation', (e) => {
  window.__violacoes.push(e.violatedDirective + ' ' + (e.blockedURI || 'inline'));
});
"""


def _cookie_do_candidato(live_server):
    cliente = Client()
    identificar(cliente, MARIA)
    return {
        "name": "sessionid",
        "value": cliente.cookies["sessionid"].value,
        "url": live_server.url,
    }


def test_candidato_envia_e_comissao_visualiza_sem_vazamento_entre_as_telas(
    jornada, live_server, caso_de_cpf_da_maria, raiz_de_arquivos
):
    cenario = caso_de_cpf_da_maria
    acrescentar_inscricao(cenario)

    candidata = jornada.pessoa()
    candidata.context.add_cookies([_cookie_do_candidato(live_server)])
    candidata.context.add_init_script(OUVIR_A_CSP)
    candidata.goto(live_server.url + reverse("portal:identificacao", args=[cenario.inscricao.id]))
    expect(candidata.get_by_role("heading", name="Identificação da inscrição")).to_be_visible()
    expect(candidata.get_by_text("Sua inscrição continua enviada")).to_be_visible()
    candidata.get_by_label("Arquivo em PDF").set_input_files(
        {
            "name": "identidade-sintetica.pdf",
            "mimeType": "application/pdf",
            "buffer": pdf_de(b"evidencia sintetica sem dado pessoal real"),
        }
    )
    candidata.get_by_role("button", name="Enviar documento").click()
    # Desde a `191` a situação tem título próprio, além da mensagem do envio (FR-9311).
    expect(candidata.get_by_role("heading", name="Documento recebido")).to_be_visible()
    expect(candidata.get_by_role("link", name="Ver arquivo")).to_be_visible()
    assert str(cenario.caso.id) not in candidata.content()
    assert candidata.evaluate("window.__violacoes") == []
    jornada.capturar(candidata, "candidato-documento-recebido")

    gestora = pessoa("gestora-cpf", nome="Gestora da seleção")
    vincular(gestora, "cefor", "gestor")
    comissao = jornada.pessoa()
    comissao.context.add_init_script(OUVIR_A_CSP)
    jornada.entrar(comissao, "gestora-cpf", nome="Gestora da seleção")
    comissao.goto(
        live_server.url
        + reverse(
            "interface:coincidencias-detalhe",
            args=[
                cenario.inscricao.edital.processo_id,
                cenario.inscricao.edital_id,
                cenario.caso.id,
            ],
        )
    )
    expect(comissao.get_by_role("heading", name="Análise de coincidência de CPF")).to_be_visible()
    expect(comissao.get_by_role("link", name="Baixar arquivo para conferência")).to_be_visible()
    expect(comissao.get_by_text("Nenhum arquivo adicional recebido.")).to_have_count(0)
    assert comissao.evaluate("window.__violacoes") == []
    jornada.capturar(comissao, "comissao-evidencia-disponivel")

    evidencia = EvidenciaDeIdentificacao.objects.get()
    assert evidencia.solicitacao.caso_id == cenario.caso.id
    assert evidencia.nome_original == "identidade-sintetica.pdf"
