"""A escolha da modalidade em cartões: toque, teclado e a volta ao mesmo ponto (276).

`NAVEGADOR_CAPTURAS=<pasta>` grava as telas.
"""

import time
from datetime import timedelta

import pytest
from django.utils import timezone

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.inscricoes.models import Inscricao  # noqa: E402
from processo_seletivo.portal import views  # noqa: E402
from tests.fixtures.candidato import MODALIDADE_PPP  # noqa: E402
from tests.fixtures.jornada_de_inscricao import Pessoa  # noqa: E402
from tests.fixtures.selecao import publicar_selecao, rascunho_aberto_com_documentos  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
PCD = "00000000-0000-0000-0000-000000004040"


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual.violacoes == [], "violação da política de conteúdo no console"


@pytest.fixture
def abrir(tela, raiz_de_arquivos, api_client, manager_headers, process_payload):
    """Uma vaga com a ampla e duas reservas explicadas, e a inscrição de alguém aberta nela."""
    rascunho = rascunho_aberto_com_documentos(timezone.now() - timedelta(seconds=1))
    docente = rascunho["profiles"][0]
    _, ppi = docente["competitionModalities"]
    ppi["description"] = (
        "Para quem se autodeclara preto, pardo ou indígena. Pessoas pretas e pardas passam por "
        "uma entrevista de verificação."
    )
    regra = {**ppi["normativeRule"], "id": "00000000-0000-0000-0000-000000004050"}
    docente["competitionModalities"].append(
        {
            "id": PCD,
            "code": "PcD",
            "name": "Pessoas com deficiência",
            "description": "Para quem tem deficiência comprovada por laudo médico.",
            "normativeRule": regra,
        }
    )
    docente["immediateVacancies"] = 3
    reserva = docente["vacancyTable"][1]
    docente["vacancyTable"].append(
        {**reserva, "id": "00000000-0000-0000-0000-000000004060", "modalityId": PCD}
    )
    edital = publicar_selecao(api_client, manager_headers, process_payload, rascunho=rascunho)
    pessoa = Pessoa(edital).ate_abrir()

    def _abrir(viewport):
        pagina = tela._nova(viewport)
        cookie = pessoa.client.cookies["sessionid"].value
        pagina.context.add_cookies(
            [{"name": "sessionid", "value": cookie, "url": tela.servidor.url}]
        )
        pagina.goto(f"{tela.servidor.url}/selecoes/inscricoes/{Inscricao.objects.get().pk}/")
        return pagina

    return _abrir


@pytest.mark.parametrize("viewport", [CELULAR, DESKTOP], ids=["375", "1280"])
def test_tocar_no_cartao_guarda_e_a_pessoa_continua_ali(tela, abrir, viewport):
    pagina = abrir(viewport)
    grupo = pagina.get_by_role("radiogroup", name="Como você deseja concorrer?")
    expect(grupo.get_by_role("radio")).to_have_count(3)
    expect(grupo.get_by_role("radio", checked=True)).to_have_count(0)
    expect(grupo).to_have_accessible_description(
        "A escolha decide quais documentos serão pedidos a você. "
        "Quem escolhe uma reserva também concorre à ampla concorrência."
    )
    # O cartão inteiro é o alvo, e não só a bolinha.
    with pagina.expect_navigation():
        grupo.get_by_text("uma entrevista de verificação").click()
    escolhida = pagina.locator(f'[name=modalidade][value="{MODALIDADE_PPP}"]')
    expect(escolhida).to_be_checked()
    expect(escolhida).to_be_in_viewport()
    expect(pagina.get_by_text("Escolha guardada.")).to_be_in_viewport()
    expect(pagina.get_by_text("0 de 3 documentos obrigatórios anexados.")).to_be_visible()
    assert pagina.evaluate(
        "document.documentElement.scrollWidth <= document.documentElement.clientWidth"
    )
    tela.capturar(pagina, "escolhida")


def test_pelas_setas_se_percorrem_todas_e_so_a_ultima_se_guarda(abrir):
    """Guardar a cada seta recarregava a página, e a terceira opção era inalcançável."""
    pagina = abrir(DESKTOP)
    cargas = []
    pagina.on("request", lambda pedido: pedido.method == "POST" and cargas.append(pedido.url))
    radios = pagina.locator("#modalidade input[name=modalidade]")
    radios.first.focus()
    pagina.keyboard.press("ArrowDown")
    pagina.keyboard.press("ArrowDown")
    expect(radios.nth(2)).to_be_checked()
    pagina.wait_for_timeout(300)
    assert cargas == [] and Inscricao.objects.get().modality_id is None
    with pagina.expect_navigation():
        pagina.keyboard.press("Tab")
    terceira = pagina.locator("#modalidade input[name=modalidade]").nth(2)
    expect(terceira).to_be_checked()
    expect(terceira).to_be_focused()
    assert str(Inscricao.objects.get().modality_id) == terceira.get_attribute("value")
    assert len(cargas) == 1


def test_corrigir_depressa_a_escolha_fica_com_a_ultima(abrir, monkeypatch):
    """A segunda era ignorada, e a tela dizia "Escolha guardada" com a primeira."""
    pagina = abrir(CELULAR)
    verdadeiro = views.gravar_dados

    def lento(**kwargs):
        time.sleep(0.8)
        return verdadeiro(**kwargs)

    monkeypatch.setattr(views, "gravar_dados", lento)
    pagina.locator("#modalidade").evaluate("g => g.scrollIntoView({block: 'center'})")
    for nome in ("autodeclara", "laudo médico"):
        alvo = pagina.locator("#modalidade").get_by_text(nome).bounding_box()
        pagina.mouse.click(alvo["x"] + 20, alvo["y"] + 8)
        pagina.wait_for_timeout(250)
    expect(pagina.get_by_text("Escolha guardada.")).to_be_visible()
    expect(pagina.locator(f'[name=modalidade][value="{PCD}"]')).to_be_checked()
    assert str(Inscricao.objects.get().modality_id) == PCD


def test_a_recusa_do_telefone_depois_de_escolher_fica_na_tela(abrir):
    """A âncora da volta ficava no endereço, e levava a página para longe da recusa."""
    pagina = abrir(CELULAR)
    with pagina.expect_navigation():
        pagina.locator("#modalidade").get_by_text("autodeclara").click()
    escolhida = pagina.locator(f'[name=modalidade][value="{MODALIDADE_PPP}"]')
    expect(escolhida).to_be_focused()
    expect(escolhida).to_have_accessible_description(
        "Escolha guardada. A lista de documentos foi atualizada."
    )
    assert "#" not in pagina.url
    pagina.locator("#telefone").fill("(00) 99999-0000")
    pagina.get_by_role("button", name="Revisar inscrição").click()
    expect(pagina.locator("#telefone-recusa")).to_be_in_viewport()
    expect(pagina.locator("#telefone")).to_be_focused()


def test_das_setas_direto_para_revisar_num_clique_so(abrir):
    pagina = abrir(DESKTOP)
    pagina.locator("#telefone").fill("(27) 99999-0000")
    pagina.locator("#modalidade input[name=modalidade]").first.focus()
    pagina.keyboard.press("ArrowDown")
    botao = pagina.get_by_role("button", name="Revisar inscrição")
    botao.scroll_into_view_if_needed()
    botao.click(delay=150)
    expect(pagina.get_by_role("heading", name="Revisar e enviar")).to_be_visible()
    expect(pagina.get_by_text("Você concorre pela lista reservada")).to_be_visible()


def test_a_revisao_mostra_a_escolha_e_a_consequencia(tela, abrir):
    pagina = abrir(CELULAR)
    with pagina.expect_navigation():
        pagina.get_by_label("Ampla concorrência").check()
    pagina.locator("#telefone").fill("(27) 99999-0000")
    pagina.get_by_role("button", name="Revisar inscrição").click()
    expect(pagina.get_by_role("heading", name="Revisar e enviar")).to_be_visible()
    expect(pagina.get_by_text("Você não vai concorrer às vagas reservadas.")).to_be_visible()
    tela.capturar(pagina, "revisao")
