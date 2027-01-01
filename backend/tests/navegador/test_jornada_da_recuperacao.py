"""Ana volta à conta, pelas telas de cada um (237, SC-7300).

Ana foi convocada e perdeu o e-mail. Lúcia, do Apoio ao atendimento, registra o pedido; Paulo,
Gestor, aprova; Ana entra com o e-mail novo e envia o documento da convocação. Nenhum passo da
jornada usa o banco ou o terminal: a preparação é o certame, e as verificações, o que se lê na tela.
"""

import re
from pathlib import Path

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.core import mail  # noqa: E402
from django.urls import reverse  # noqa: E402

from processo_seletivo.identidade.application import associacao  # noqa: E402
from processo_seletivo.identidade.models import (  # noqa: E402
    CandidateIdentity,
    DesafioDeAcesso,
)
from tests.fixtures import documentos_da_convocacao as cenarios  # noqa: E402
from tests.fixtures import jornada_do_convocado as jornada  # noqa: E402
from tests.fixtures.arquivo_pdf import pdf_de  # noqa: E402
from tests.fixtures.autoridades import declarar_canal  # noqa: E402
from tests.fixtures.recuperacao import codigo_da_caixa  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402
    sem_rolagem_horizontal,
)

pytestmark = pytest.mark.django_db(transaction=True)

PERDIDO = "ana@empresa.test"
NOVO = "ana.nova@exemplo.test"


@pytest.fixture
def tela(navegador, live_server, settings, request, raiz_de_arquivos):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    declarar_canal("contato@exemplo.test")
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    mail.outbox.clear()
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual.violacoes == [], "violação da política de conteúdo no console"


@pytest.fixture
def convocada(gestor, api_client, manager_headers, process_payload):
    """Ana, com a convocação em aberto e uma conta que abre só pelo e-mail do trabalho."""
    fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)
    cenario = jornada.montar("A", fx)
    pessoa = cenario.pessoa
    conta, _ = CandidateIdentity.objects.update_or_create(
        subject=pessoa.identity_subject,
        defaults={
            "nome_civil": "Ana Exemplo",
            "cpf_normalizado": "12345678909",
            "created_at": pessoa.created_at,
        },
    )
    associacao.associar_credencial(conta, PERDIDO, PERDIDO)
    cenario.conta = conta
    return cenario


def entrar_no_portal(tela, pagina, email, destino=None):
    pagina.goto(tela.servidor.url + (destino or reverse("portal:acesso")))
    pagina.get_by_label("Seu e-mail").fill(email)
    pagina.get_by_role("button", name="Receber código").click()
    expect(pagina.get_by_label("Código de seis dígitos")).to_be_visible()
    pagina.get_by_label("Código de seis dígitos").fill(codigo_da_caixa(email))
    pagina.get_by_role("button", name="Entrar", exact=True).click()
    pagina.wait_for_load_state()


def registrar_o_pedido(tela, pagina, arquivo, email=NOVO):
    pagina.goto(tela.servidor.url + reverse("interface:apoio"))
    pagina.locator("input[name=termo]").fill(PERDIDO)
    pagina.get_by_role("button", name=re.compile("Procurar")).click()
    pagina.locator(".achados-da-procura a").first.click()
    tela.capturar(pagina, "pagina-da-pessoa")
    pagina.get_by_role("link", name="Perdeu todos os e-mails? Recuperar o acesso").click()
    pagina.get_by_label("E-mail novo").fill(email)
    pagina.get_by_label("Requerimento com assinatura eletrônica verificada").check()
    pagina.get_by_label("Requerimento assinado, em PDF").set_input_files(str(arquivo))
    pagina.get_by_label("Quando a pessoa pediu").fill("2026-01-05T09:00")
    pagina.get_by_label("Motivo").fill(
        "Saiu do emprego. Assinatura conferida por mim no validador."
    )
    tela.capturar(pagina, "pedido-preenchido")
    pagina.get_by_role("button", name="Registrar o pedido").click()
    expect(pagina.get_by_role("heading", name="Pedido à espera de aprovação")).to_be_visible()


def test_ana_volta_e_envia_o_documento(tela, convocada, tmp_path):
    convocacao = reverse("portal:convocacao", args=[convocada.pessoa.id])
    endereco = tela.servidor.url + reverse("interface:apoio-recuperar", args=[convocada.conta.pk])

    # O colega que ficou com a caixa está dentro.
    colega = tela._nova(CELULAR)
    entrar_no_portal(tela, colega, PERDIDO)
    expect(colega.get_by_role("heading", name="Minhas inscrições")).to_be_visible()
    expect(colega.get_by_text("Você entra por um e-mail só.")).to_be_visible()
    sem_rolagem_horizontal(colega)
    tela.capturar(colega, "convite-do-segundo-email")

    lucia = tela.gestao("lucia.apoio", ["apoio"])
    requerimento = tmp_path / "requerimento-de-ana.pdf"
    requerimento.write_bytes(pdf_de(b"requerimento assinado por Ana"))
    registrar_o_pedido(tela, lucia, requerimento)
    expect(lucia.get_by_role("button", name="Aprovar o e-mail novo")).to_have_count(0)
    tela.capturar(lucia, "a-espera-para-quem-pediu")
    assert any(m.to == [PERDIDO] and "Nada mudou ainda" in m.body for m in mail.outbox)

    paulo = tela.gestao("paulo.gestor", ["gestor"])
    paulo.goto(endereco)
    expect(paulo.get_by_role("heading", name="O que o GPS registrou")).to_be_visible()
    tela.capturar(paulo, "para-quem-aprova")
    # A prova que Lúcia conferiu, nas mãos de quem aprova, e igual ao original.
    with paulo.expect_download() as baixado:
        paulo.get_by_role("link", name="Baixar o original").click()
    assert Path(baixado.value.path()).read_bytes() == requerimento.read_bytes()
    assert baixado.value.suggested_filename == "requerimento.pdf"
    paulo.get_by_role("button", name="Aprovar o e-mail novo").click()
    expect(paulo.get_by_role("heading", name="Aprovado: falta a pessoa entrar")).to_be_visible()

    # Ana, a caminho da convocação, pelo teclado no campo do CPF.
    ana = tela._nova(CELULAR)
    entrar_no_portal(tela, ana, NOVO, destino=convocacao)
    expect(ana.get_by_role("heading", name="Confirme que é você")).to_be_visible()
    sem_rolagem_horizontal(ana)
    tela.capturar(ana, "confirme-que-e-voce")
    ana.keyboard.type("12345678909")
    ana.keyboard.press("Enter")
    expect(ana).to_have_url(tela.servidor.url + convocacao)
    tela.capturar(ana, "a-convocacao")

    # O documento da convocação de antes, com o prazo de antes.
    arquivo = tmp_path / "certidao.pdf"
    arquivo.write_bytes(pdf_de(b"certidao"))
    item = cenarios.item(convocada.convocacao, cenarios.CERTIDAO)
    ana.locator(f"#item-{item.id} input[type=file]").set_input_files(str(arquivo))
    ana.locator("[data-enviar-os-escolhidos]").click()
    expect(ana.locator("#confirmacao")).to_contain_text("Recebemos")
    tela.capturar(ana, "documento-recebido")

    # E o colega, na página seguinte, está fora — e não volta.
    colega.goto(tela.servidor.url + convocacao)
    expect(colega.get_by_label("Seu e-mail")).to_be_visible()
    DesafioDeAcesso.objects.all().delete()  # a espera de um minuto entre dois códigos
    colega = tela._nova(CELULAR)
    entrar_no_portal(tela, colega, PERDIDO)
    expect(colega.get_by_text("Você ainda não possui inscrições.")).to_be_visible()
    expect(colega.get_by_text("Já participou antes?")).to_have_count(0)
    sem_rolagem_horizontal(colega)
    tela.capturar(colega, "a-caixa-antiga-abre-outra-conta")

    paulo.goto(endereco)
    expect(paulo.get_by_role("heading", name="Pedidos anteriores")).to_be_visible()
    expect(paulo.get_by_text("A pessoa entrou")).to_be_visible()
    tela.capturar(paulo, "concluida")


def test_as_recusas_e_o_encerramento(tela, convocada):
    lucia = tela.gestao("lucia.apoio", ["apoio"], viewport=CELULAR)
    lucia.goto(tela.servidor.url + reverse("interface:apoio-recuperar", args=[convocada.conta.pk]))
    sem_rolagem_horizontal(lucia)
    lucia.get_by_label("E-mail novo").fill(PERDIDO)
    lucia.get_by_label("Documento oficial original com foto, mostrado pessoalmente").check()
    lucia.get_by_label("Quando a pessoa pediu").fill("2026-01-05T09:00")
    lucia.get_by_label("Motivo").fill("Conferido no balcão.")
    lucia.get_by_role("button", name="Registrar o pedido").click()
    recusa = lucia.get_by_role("alert")
    expect(recusa).to_contain_text("a pessoa pode entrar por ele")
    expect(recusa).to_be_focused()
    expect(lucia.get_by_label("Motivo")).to_have_value("Conferido no balcão.")
    sem_rolagem_horizontal(lucia)
    tela.capturar(lucia, "recusa-com-o-que-foi-digitado")

    lucia.get_by_label("E-mail novo").fill(NOVO)
    lucia.get_by_role("button", name="Registrar o pedido").click()
    expect(lucia.get_by_role("heading", name="Pedido à espera de aprovação")).to_be_visible()
    sem_rolagem_horizontal(lucia)

    # A titular avisou que não pediu.
    lucia.get_by_label("Motivo para encerrar").fill("A titular disse que não pediu.")
    lucia.get_by_role("button", name="Encerrar o pedido").click()
    expect(lucia.get_by_text("A titular disse que não pediu.")).to_be_visible()
    tela.capturar(lucia, "encerrado")

    golpista = tela._nova(DESKTOP)
    entrar_no_portal(tela, golpista, NOVO)
    expect(golpista.get_by_text("Você ainda não possui inscrições.")).to_be_visible()


def test_a_tela_do_codigo_diz_o_que_fazer(tela):
    pagina = tela._nova(CELULAR)
    pagina.goto(tela.servidor.url + reverse("portal:acesso"))
    pagina.get_by_label("Seu e-mail").fill("ninguem@exemplo.test")
    pagina.get_by_role("button", name="Receber código").click()
    expect(pagina.get_by_text("Não abre mais este e-mail?")).to_be_visible()
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, "tela-do-codigo")
