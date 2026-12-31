"""A central de captação numa televisão (232): o que só o navegador mostra.

As contas estão em `tests/captacao/` e as regras da tela em `tests/javascript/central.test.js`. Aqui
ficam a política de conteúdo de verdade, o que cabe em 1920 × 1080 e a tela que muda sozinha.
"""

import os
import re
from datetime import timedelta
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")

from django.core import mail  # noqa: E402
from django.urls import reverse  # noqa: E402
from django.utils import timezone  # noqa: E402

from tests.fixtures.captacao import (  # noqa: E402
    CHAVE,
    cancelar,
    criar_tv,
    inscrever,
    oferta,
    publicar,
)
from tests.fixtures.suspensao import suspender  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

LONGO = (
    "Curso de Pós-Graduação Lato Sensu em Informática na Educação, na modalidade a distância, com "
    "oferta em sete polos"
)
POLOS = (
    ("Polo Bom Jesus do Norte", 48),
    ("Polo Iúna", 61),
    ("Polo Montanha", 38),
    ("Polo Piúma", 97),
    ("Polo Santa Leopoldina", 72),
    ("Polo São Mateus", 158),
    ("Polo Vargem Alta", 31),
    ("Polo Cachoeiro de Itapemirim", 12),
)
DADOS = re.compile(r"/central-de-captacao/dados")
CIDADES = ("Serra", "Vitória", "Vila Velha", "Iúna", "Piúma", "São Mateus", "Montanha")

# O que transborda ou se corta: quem rola sem querer, e o texto maior que a própria caixa. O nome
# da seleção tem corte declarado em duas linhas, e é medido como os outros.
DEFEITOS = """() => {
  const achados = [];
  // 14 px em 1920; a tela que se apresenta menor encolhe por inteiro, na mesma proporção.
  const menorCorpo = (14 * innerWidth) / 1920;
  const corpo = (el) => parseFloat(getComputedStyle(el).fontSize);
  const { scrollHeight: altura, scrollWidth: largura } = document.documentElement;
  if (altura > innerHeight + 1 || largura > innerWidth + 1) achados.push("a página rola");
  for (const el of document.querySelectorAll("main *")) {
    if (el.closest("svg") || !el.offsetParent) continue;
    const estilo = getComputedStyle(el);
    const nome = `${el.tagName}.${el.className} "${el.textContent.trim().slice(0, 40)}"`;
    if (estilo.display !== "inline") {
      // O número grande pinta um pouco fora da própria linha; só importa onde há corte ou filho.
      const mede = el.children.length || estilo.overflowY !== "visible";
      if (mede && el.scrollHeight > el.clientHeight + 3) achados.push("altura: " + nome);
      if (el.scrollWidth > el.clientWidth + 2) achados.push("largura: " + nome);
    }
    const temTexto = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (temTexto && corpo(el) < menorCorpo) achados.push("letra pequena: " + nome);
  }
  for (const texto of document.querySelectorAll(".grafico text")) {
    if (corpo(texto) < menorCorpo) achados.push("letra pequena no gráfico");
  }
  return achados;
}"""


@pytest.fixture
def televisao(navegador, live_server):
    contexto = navegador.new_context(viewport={"width": 1920, "height": 1080})
    pagina = contexto.new_page()
    pagina.set_default_timeout(10_000)
    pagina.recusas = []
    pagina.on(
        "console",
        lambda m: pagina.recusas.append(m.text) if m.type in ("error", "warning") else None,
    )
    pagina.on("pageerror", lambda erro: pagina.recusas.append(str(erro)))
    pagina.tv = criar_tv()
    pagina.central = live_server.url + reverse("interface:central-de-captacao")
    yield pagina
    contexto.close()


def capturar(pagina, nome):
    if pasta := os.environ.get("NAVEGADOR_CAPTURAS"):
        pagina.screenshot(path=str(Path(pasta) / f"232-{nome}.png"))


def _abrir(pagina, consulta=""):
    # O endereço salvo na televisão: a chave some da barra antes de a página existir (FR-13445).
    pagina.goto(f"{pagina.central}?chave={CHAVE}{consulta.replace('?', '&')}")
    assert "chave" not in pagina.url
    pagina.locator(".resumo").first.wait_for()


def test_tudo_cabe_na_televisao_com_seis_selecoes_e_oito_polos(
    televisao, api_client, manager_headers
):
    """FR-13427, FR-13428, FR-13423, EC-1, EC-2, EC-3."""
    agora = timezone.now()
    polos = [oferta(nome) for nome, _ in POLOS]
    grande = publicar(api_client, manager_headers, "28", polos, titulo=LONGO, pergunta=True)
    for ordem, (polo, (_, quantas)) in enumerate(zip(polos, POLOS, strict=True)):
        for dia in range(quantas):
            inscrever(
                grande,
                polo["id"],
                1,
                quando=agora - timedelta(days=dia % 11, minutes=ordem * 7),
                onde=("ES", CIDADES[(dia * dia + ordem) % len(CIDADES)]),
            )
    fic = [
        oferta(n, 200)
        for n in ("Mediadores Pedagógicos", "Orientação de Trabalhos", "Acessibilização")
    ]
    unificado = publicar(
        api_client, manager_headers, "58", fic, titulo=LONGO, fim=agora + timedelta(days=2)
    )
    for cada in fic:
        inscrever(unificado, cada["id"], 150)
    unica = oferta("Técnico em Multimeios Didáticos", 6, localidade="Cefor, Vitória/ES")
    inscrever(publicar(api_client, manager_headers, "69", [unica], titulo=LONGO), unica["id"], 43)
    reserva = [oferta(f"Polo {n}", 0) for n in "ABCDE"]
    inscrever(
        publicar(api_client, manager_headers, "76", reserva, titulo=LONGO), reserva[0]["id"], 17
    )
    parada = oferta("Libras", 40)
    suspensa = publicar(api_client, manager_headers, "78", [parada], titulo=LONGO)
    inscrever(suspensa, parada["id"], 21)
    suspender(suspensa)
    publicar(api_client, manager_headers, "91", [oferta("Nova")], titulo=LONGO)
    abre = agora + timedelta(days=3)
    publicar(
        api_client,
        manager_headers,
        "92",
        [oferta("Em breve")],
        inicio=abre,
        fim=abre + timedelta(days=9),
    )

    _abrir(televisao)
    capturar(televisao, "geral")
    assert televisao.evaluate(DEFEITOS) == []
    assert televisao.locator(".selecao").count() == 6
    # A que ainda vai abrir fica à parte, também com seleções em andamento (FR-13400).
    assert "Edital 92/2026, em " in televisao.locator(".proximas").inner_text()
    # A que acabou de abrir não alarma; a que fecha em dois dias, abaixo de uma por vaga, sim.
    assert "tom-inicio" in televisao.locator(".selecao", has_text="Edital 91").get_attribute(
        "class"
    )
    assert "tom-baixo" in televisao.locator(".selecao", has_text="Edital 58").get_attribute("class")
    # A barra tem a largura que diz: com `style` no texto, a política de conteúdo a deixaria cheia.
    larguras = (
        televisao.locator(".selecao")
        .nth(0)
        .evaluate("e => ['.barra > i', '.barra'].map((s) => e.querySelector(s).offsetWidth)")
    )
    assert abs(larguras[0] / larguras[1] - 517 / 1280) < 0.02

    televisao.locator(".selecao", has_text="Edital 28").click()
    televisao.locator(".ofertas").wait_for()
    capturar(televisao, "selecao")
    assert televisao.evaluate(DEFEITOS) == []
    # A mesma televisão, como o navegador de muita Android TV a apresenta.
    televisao.set_viewport_size({"width": 960, "height": 540})
    capturar(televisao, "selecao-960")
    assert televisao.evaluate(DEFEITOS) == []
    televisao.get_by_role("button", name="Seleções", exact=True).click()
    capturar(televisao, "geral-960")
    assert televisao.evaluate(DEFEITOS) == []
    televisao.set_viewport_size({"width": 1920, "height": 1080})
    televisao.locator(".selecao", has_text="Edital 28").click()
    televisao.locator(".ofertas").wait_for()
    assert televisao.locator(".municipio.faixa-4").count() >= 1

    televisao.locator(".oferta", has_text="Polo São Mateus").click()
    televisao.locator(".grafico svg").wait_for()
    capturar(televisao, "oferta")
    assert televisao.evaluate(DEFEITOS) == []
    televisao.get_by_role("button", name="Hoje").click()
    capturar(televisao, "oferta-hoje")
    assert televisao.evaluate(DEFEITOS) == []

    for numero in ("58", "69", "76", "78", "91"):
        televisao.get_by_role("button", name="Seleções", exact=True).click()
        televisao.locator(".selecao", has_text=f"Edital {numero}").click()
        televisao.locator(".dois").wait_for()
        capturar(televisao, f"edital-{numero}")
        assert televisao.evaluate(DEFEITOS) == [], numero
    assert televisao.recusas == []


def test_a_tela_muda_sozinha_comemora_uma_vez_e_corrige_em_silencio(
    televisao, api_client, manager_headers
):
    """FR-13420 a FR-13422, FR-13412, SC-7000."""
    polo = oferta("Polo Iúna", 3, localidade="Praça Central")
    edital = publicar(api_client, manager_headers, "28", [polo], titulo="Curso", pergunta=True)
    inscrever(edital, polo["id"], 1, onde=("ES", "Serra"))
    _abrir(televisao)
    total = televisao.locator(".protagonista > strong")
    assert total.inner_text() == "1"
    hora = televisao.locator("#hora").inner_text()

    nova = inscrever(edital, polo["id"], 1, onde=("ES", "Serra"))
    televisao.locator(".aviso.visivel").wait_for(timeout=15_000)
    capturar(televisao, "aviso")
    aviso = televisao.locator("#aviso").inner_text()
    assert (
        "Nova inscrição enviada" in aviso
        and "Polo Iúna · Praça Central" in aviso
        and "Serra" not in aviso
    )
    assert total.inner_text() == "2"
    assert televisao.locator("#hora").inner_text() != hora

    inscrever(edital, polo["id"], 1)
    televisao.locator("#marco:not([hidden])").wait_for(timeout=15_000)
    capturar(televisao, "marco")
    assert "Uma inscrição para cada vaga!" in televisao.locator("#marco").inner_text()
    televisao.get_by_role("button", name="Voltar ao painel").click()

    cancelar(nova)
    televisao.locator(".protagonista > strong", has_text="2").wait_for(timeout=15_000)
    assert televisao.locator("#marco").is_hidden()


def test_sem_resposta_os_numeros_ficam_e_o_rodizio_comeca_pelo_endereco(
    televisao, api_client, manager_headers
):
    """FR-13421, FR-13424, EC-6."""
    polo = oferta("Polo Iúna", 3)
    inscrever(publicar(api_client, manager_headers, "28", [polo]), polo["id"], 2)
    _abrir(televisao, "?rodizio&editais=28/2026,99/2026")
    assert televisao.locator("#rodizio").get_attribute("aria-pressed") == "true"
    assert televisao.locator("#posicao").inner_text() == "1 de 2"
    assert "Não encontrado: 99/2026" in televisao.locator("#fonte").inner_text()

    televisao.route(DADOS, lambda rota: rota.abort())
    televisao.locator("#estado.parado").wait_for(timeout=15_000)
    assert televisao.locator("#estado").inner_text() == "Sem resposta do GPS"
    assert televisao.locator(".protagonista > strong").inner_text() == "2"

    televisao.unroute(DADOS)
    televisao.locator("#estado:not(.parado)").wait_for(timeout=15_000)
    televisao.locator("h1", has_text="Seleção").wait_for(timeout=20_000)
    assert televisao.locator("#posicao").inner_text() == "2 de 2"


def test_do_link_criado_na_tela_a_tv_ligada_e_retirada(
    televisao, navegador, live_server, api_client, manager_headers, settings
):
    """234: FR-13604, FR-13605, FR-13607, FR-13608, FR-13610, FR-13611, SC-7005, SC-7006."""
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    for numero in ("28", "58"):
        polo = oferta("Polo Iúna", 3)
        inscrever(
            publicar(api_client, manager_headers, numero, [polo], titulo=LONGO), polo["id"], 2
        )
    _abrir(televisao)
    mesa = navegador.new_context(viewport={"width": 1280, "height": 800})
    mesa.grant_permissions(["clipboard-read", "clipboard-write"], origin=live_server.url)
    gestao = mesa.new_page()
    gestao.set_default_timeout(10_000)
    recusas = []
    gestao.on("console", lambda m: recusas.append(m.text) if m.type == "error" else None)
    gestao.goto(televisao.central)
    gestao.get_by_text("Acessar ambiente de demonstração").click()
    gestao.locator(".identidade-da-demonstracao", has_text="Conduz os Processos").click()
    gestao.get_by_role("link", name="Mostrar numa TV").click()
    gestao.get_by_text("TV é um aparelho na parede da sala, e não uma pessoa").wait_for()
    gestao.get_by_label("Nome da TV").fill("TV da direção")
    gestao.get_by_label(re.compile("Edital 58/2026")).check()
    capturar(gestao, "tvs")
    gestao.get_by_role("button", name="Criar link").click()
    gestao.get_by_role("button", name="Copiar").click()
    gestao.get_by_text("Texto copiado").wait_for()
    link = gestao.evaluate("navigator.clipboard.readText()")
    capturar(gestao, "link-da-tv")
    assert recusas == []

    parede = navegador.new_context(viewport={"width": 1920, "height": 1080})
    nova = parede.new_page()
    nova.set_default_timeout(10_000)
    nova.goto(link)
    nova.locator(".selecao").first.wait_for()
    assert "chave" not in nova.url
    assert nova.locator(".selecao").count() == 1
    assert "Edital 58/2026" in nova.locator(".selecao").inner_text()
    assert nova.locator("#rodizio").get_attribute("aria-pressed") == "true"

    gestao.goto(live_server.url + reverse("interface:central-de-captacao-tvs"))
    assert link.partition("chave=")[2] not in gestao.content()
    linha = gestao.locator("tr", has_text="TV da direção")
    assert "Ainda não abriu" not in linha.inner_text()
    linha.scroll_into_view_if_needed()
    capturar(gestao, "tvs-com-link")
    gestao.set_viewport_size({"width": 375, "height": 740})
    assert gestao.evaluate("document.documentElement.scrollWidth") <= 375
    capturar(gestao, "tvs-no-celular")
    linha.get_by_role("button", name="Retirar o link de TV da direção").click()
    gestao.get_by_text('Link de "TV da direção" retirado').wait_for()

    nova.wait_for_url("**/gestao/identificar*", timeout=15_000)
    televisao.wait_for_timeout(500)
    assert "identificar" not in televisao.url, "a outra TV continua"
    assert televisao.locator("#estado.parado").count() == 0
    mesa.close()
    parede.close()


def test_a_pessoa_entra_pela_gestao_e_volta_a_ela(
    navegador, live_server, api_client, manager_headers, settings
):
    """FR-13440, FR-13441, FR-13443: do endereço ao login, do login à central, dela ao menu."""
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    polo = oferta("Polo Iúna")
    inscrever(publicar(api_client, manager_headers, "28", [polo]), polo["id"], 12)
    contexto = navegador.new_context(viewport={"width": 1280, "height": 800})
    pagina = contexto.new_page()
    pagina.set_default_timeout(10_000)

    pagina.goto(live_server.url + reverse("interface:central-de-captacao"))
    pagina.get_by_text("Acessar ambiente de demonstração").click()
    capturar(pagina, "entrada-da-pessoa")
    pagina.locator(".identidade-da-demonstracao", has_text="Acompanha, na central").click()
    pagina.locator(".protagonista > strong", has_text="12").wait_for()
    capturar(pagina, "pessoa")

    pagina.get_by_role("link", name="Voltar à gestão").click()
    item = pagina.locator(".barra-lateral").get_by_role("link", name="Central de captação")
    capturar(pagina, "menu")
    item.click()
    pagina.locator(".protagonista > strong", has_text="12").wait_for()
    contexto.close()


def test_o_convidado_entra_pelo_celular(
    navegador, live_server, api_client, manager_headers, settings
):
    """FR-13508, SC-7003: o convite, o código e o painel, na largura de um telefone."""
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    settings.ENDERECO_DO_PORTAL = live_server.url
    polos = [oferta("Polo Iúna"), oferta("Polo Piúma")]
    edital = publicar(api_client, manager_headers, "28", polos, titulo=LONGO)
    inscrever(edital, polos[0]["id"], 12)
    mesa = navegador.new_context(viewport={"width": 1280, "height": 800})
    gestao = mesa.new_page()
    gestao.set_default_timeout(10_000)
    convidar = reverse("interface:central-de-captacao-quem-acompanha", args=[edital.pk])
    gestao.goto(live_server.url + convidar)
    gestao.get_by_text("Acessar ambiente de demonstração").click()
    gestao.locator(".identidade-da-demonstracao", has_text="Conduz os Processos").click()
    gestao.goto(live_server.url + reverse("interface:detalhe", args=[edital.pk]))
    gestao.get_by_role("link", name="Convidar para acompanhar as inscrições").click()
    gestao.get_by_label("Nome").fill("Coordenação da Universidade Aberta Capixaba")
    gestao.get_by_label("E-mail").fill("coordenacao@programa.es.gov.br")
    gestao.get_by_role("button", name="Enviar convite").click()
    gestao.get_by_text("Convite enviado para").wait_for()
    capturar(gestao, "quem-acompanha")

    celular = navegador.new_context(viewport={"width": 375, "height": 740})
    pagina = celular.new_page()
    pagina.set_default_timeout(10_000)
    pagina.goto(re.search(r"http\S+/convite/\S+", mail.outbox[-1].body)[0])
    capturar(pagina, "convite")
    pagina.get_by_role("button", name="Enviar o código").click()
    pagina.get_by_label("Código", exact=True).fill(re.search(r"\b\d{6}\b", mail.outbox[-1].body)[0])
    capturar(pagina, "convite-codigo")
    pagina.get_by_role("button", name="Abrir o painel").click()
    pagina.locator(".protagonista > strong", has_text="12").wait_for()
    # Um Edital só: já abre nele, com os polos.
    pagina.get_by_text("Inscrições por polo").wait_for()
    pagina.get_by_text("Acesso pessoal de Coordenação da Universidade").wait_for()
    assert pagina.evaluate("document.documentElement.scrollWidth") <= 375
    cortadas = "els => els.filter(el => el.scrollHeight > el.clientHeight + 3).length"
    assert pagina.locator(".oferta, .painel").evaluate_all(cortadas) == 0
    capturar(pagina, "convidado-no-celular")
    pagina.set_viewport_size({"width": 1280, "height": 720})
    pagina.wait_for_timeout(300)
    capturar(pagina, "convidado")
    pagina.get_by_role("button", name="Sair").click()
    pagina.get_by_role("button", name="Enviar o código").wait_for()
    mesa.close()
    celular.close()


def test_o_periodo_cancelado_nao_diz_a_data_que_nao_chegou(
    televisao, api_client, manager_headers, monkeypatch
):
    """EC-8 da 233: encerrado pela Retificação, antes do fim que o Edital dizia."""
    from processo_seletivo.captacao import leitura

    publicar(api_client, manager_headers, "28", [oferta("Polo Iúna")])
    real = leitura.ler

    def encerrada(**argumentos):
        retrato = real(**argumentos)
        for selecao in retrato["selecoes"]:
            selecao["periodo"]["estado"] = "encerrado"
        return retrato

    monkeypatch.setattr(leitura, "ler", encerrada)
    _abrir(televisao)

    televisao.locator(".selecao", has_text="Encerradas").wait_for()
    assert "encerradas em" not in televisao.locator(".selecao .prazo").inner_text()
