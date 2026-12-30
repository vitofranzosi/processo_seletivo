"""Dizer se a resposta esclareceu, num navegador de verdade, no celular e em tela larga (257).

O que só o navegador mostra: que avaliar troca só o trecho, sem rolar a conversa até o fim nem
apagar o que a pessoa digitava (UX-4802), que a pergunta cabe numa linha a 375 px (UX-4800), e o que
ela lê quando o envio falha (UX-4804).
"""

import pytest
from django.urls import reverse

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.duvidas.models import TrocaDoPiloto  # noqa: E402
from tests.fixtures.corpus import publicar_do_corpus  # noqa: E402
from tests.fixtures.inferencia import sem_rede  # noqa: E402, F401

pytestmark = pytest.mark.django_db(transaction=True)

PERGUNTA = "Essa resposta esclareceu sua dúvida?"


@pytest.mark.usefixtures("sem_rede")
@pytest.mark.parametrize(
    ("largura", "fonte_larga"),
    [(375, False), (375, True), (1280, False)],
    ids=["375", "375-fonte-larga", "1280"],
)
def test_sim_alterar_para_nao_e_continuar(jornada, api_client, settings, largura, fonte_larga):
    settings.ASSISTENTE_NA_PAGINA_DO_EDITAL = True
    edital, _ = publicar_do_corpus(api_client, "91", chave=f"esclareceu{largura}{fonte_larga}")
    rotulo = f"{largura}{'-fonte-larga' if fonte_larga else ''}"
    pagina = jornada.pessoa()
    pagina.set_viewport_size({"width": largura, "height": 812})
    recusas_da_politica = []
    pagina.on(
        "console",
        lambda m: recusas_da_politica.append(m.text) if "Content Security" in m.text else None,
    )
    pagina.goto(jornada.servidor.url + reverse("portal:selecao", args=[edital.id]))
    if fonte_larga:
        # O caso do Android e do runner: ali a pergunta já não cabe ao lado dos dois botões.
        pagina.evaluate("document.body.style.fontFamily = 'Verdana, \"DejaVu Sans\", sans-serif'")
    pagina.get_by_role("link", name="Dúvidas sobre este Edital").click()
    for texto in ("Até quando posso me inscrever?", "Quais são as próximas datas?"):
        if not pagina.get_by_role("button", name=texto).first.is_visible():
            pagina.locator(".pd-mais summary").click()
        pagina.get_by_role("button", name=texto).first.click()
        expect(pagina.locator(".pd-pergunta", has_text=texto)).to_be_visible()
    trechos = pagina.locator(".pd-esclareceu")
    expect(trechos).to_have_count(2)
    primeiro, segundo = trechos.nth(0), trechos.nth(1)

    # UX-4800: a pergunta e os botões na mesma linha; UX-4803: altura para o toque.
    primeiro.scroll_into_view_if_needed()
    texto, sim = primeiro.get_by_text(PERGUNTA), primeiro.get_by_role("button", name="Sim")
    caixa_do_texto, caixa_do_sim = texto.bounding_box(), sim.bounding_box()
    caixa_do_nao = primeiro.get_by_role("button", name="Não").bounding_box()
    assert caixa_do_sim["y"] == caixa_do_nao["y"]
    assert abs(caixa_do_texto["y"] - caixa_do_sim["y"]) < caixa_do_sim["height"]
    assert caixa_do_sim["height"] >= 24
    # Os dois ao lado da pergunta, e dentro da tela, também quando é ela que quebra.
    assert caixa_do_texto["x"] + caixa_do_texto["width"] <= caixa_do_sim["x"]
    assert caixa_do_nao["x"] + caixa_do_nao["width"] <= largura
    jornada.capturar(pagina, f"{rotulo}-pergunta")

    # Avaliar a primeira não rola até o fim, não mostra a espera e não apaga o que se digitava.
    campo = pagina.get_by_label("Sua pergunta sobre este Edital")
    campo.fill("Estou escrevendo")
    conversa = pagina.locator("#pd-conversa")
    primeiro.scroll_into_view_if_needed()
    rolagem = conversa.evaluate("no => no.scrollTop")
    sim.click()
    expect(primeiro.get_by_text("Obrigado pela avaliação!")).to_be_visible()
    assert abs(conversa.evaluate("no => no.scrollTop") - rolagem) < 40
    expect(campo).to_have_value("Estou escrevendo")
    expect(segundo.get_by_text(PERGUNTA)).to_be_visible()
    expect(pagina.locator("#pd-pendente")).to_be_hidden()
    assert primeiro.bounding_box()["height"] < 40  # UX-4801: uma linha
    jornada.capturar(pagina, f"{rotulo}-sim")

    # Alterar para Não, e o contato da comissão.
    primeiro.locator("summary").click()
    primeiro.get_by_role("button", name="Não").click()
    expect(primeiro.get_by_text("entre em contato com a comissão")).to_be_visible()
    jornada.capturar(pagina, f"{rotulo}-nao")
    marcas = list(TrocaDoPiloto.objects.order_by("ordem").values_list("esclareceu", flat=True))
    assert marcas == [False, None]

    # O envio que falha diz, e deixa tentar de novo.
    rota = "**/assistente/esclareceu"
    pagina.route(rota, lambda pedido: pedido.abort())
    segundo.get_by_role("button", name="Sim").click()
    expect(segundo.get_by_role("alert")).to_contain_text("Não foi possível registrar agora")
    pagina.unroute(rota)
    segundo.get_by_role("button", name="Sim").click()
    expect(segundo.get_by_text("Obrigado pela avaliação!")).to_be_visible()

    # Quem volta a digitar durante o envio não perde o foco.
    presos = []
    pagina.route(rota, lambda pedido: presos.append(pedido))
    segundo.locator("summary").click()
    segundo.get_by_role("button", name="Não").click()
    campo.click()
    campo.press_sequentially(" ainda")
    pagina.wait_for_function("document.activeElement.id === 'pd-campo-pergunta'")
    assert len(presos) == 1
    presos[0].continue_()
    expect(segundo.get_by_text("entre em contato com a comissão")).to_be_visible()
    expect(campo).to_be_focused()
    pagina.unroute(rota)

    # "Nova conversa" noutra aba: a avaliação da antiga não é registrada, e a pessoa fica sabendo.
    outra = pagina.context.new_page()
    outra.goto(pagina.url)
    outra.get_by_role("button", name="Nova conversa").click()
    outra.close()
    segundo.locator("summary").click()
    segundo.get_by_role("button", name="Sim").click()
    expect(segundo.get_by_role("alert")).to_contain_text("Esta conversa deu lugar a outra")

    # E a conversa segue, agora na nova.
    pagina.locator(".pd-mais summary").click()
    pagina.get_by_role("button", name="Onde tiro dúvidas?").first.click()
    expect(trechos).to_have_count(1)
    assert pagina.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert recusas_da_politica == []
