"""Achar, conferir e voltar, num navegador de verdade (123, FR-3949).

Só o que o navegador prova: a lista da busca, o foco, o filtro e a contagem. O que o servidor
entrega está em `tests/interface/test_retificar_conferencia.py`, e a regra da busca, em
`tests/javascript/retificacao.test.js`.
"""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402

from processo_seletivo.publicacoes.models_retificacao import Retificacao  # noqa: E402
from tests.interface.test_retificar_conferencia import edital  # noqa: E402, F401
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402, F401
    sem_rolagem_horizontal,
    tela,
)

pytestmark = pytest.mark.django_db(transaction=True)

VAGAS_DO_PERFIL = "Perfis de Vaga › Perfil P1"


@pytest.fixture
def pagina(tela, edital):  # noqa: F811
    aberta = tela.gestao("ana.elaboradora", ["elaborador"])
    aberta.goto(tela.servidor.url + reverse("interface:retificar", args=[edital.id]))
    return aberta


def em_foco(pagina):
    return pagina.locator(":focus")


def test_da_palavra_ao_campo_e_da_conferencia_ao_que_corrige_so_com_o_teclado(pagina):
    """Os cenários B e D da auditoria: a busca, o impeditivo, a correção e a proposta limpa."""
    teclado = pagina.keyboard
    pagina.get_by_label("Encontrar").focus()
    teclado.type("vagas")
    resultados = pagina.locator(".resultados-da-busca li")
    expect(resultados.first).to_contain_text("Vagas imediatas")
    expect(resultados.first).to_contain_text(VAGAS_DO_PERFIL)

    # Enter não envia: leva ao primeiro resultado, e nele, ao campo.
    teclado.press("Enter")
    teclado.press("Enter")
    expect(em_foco(pagina)).to_have_attribute("type", "number")
    teclado.press("ControlOrMeta+a")
    teclado.type("2")
    expect(pagina.locator(".contagem")).to_have_text("1 campo alterado")

    pagina.get_by_role("button", name="Ver o que vai mudar").focus()
    teclado.press("Enter")
    expect(pagina.locator(".estado-da-proposta")).to_have_text("Na proposta: 1 cartão alterado")
    expect(pagina.locator(".contagem")).to_have_text(
        "Nenhuma alteração nova desde a última conferência"
    )
    expect(pagina.locator("[data-na-proposta]")).to_have_count(1)

    # O impeditivo leva à linha do quadro; corrigida ali, a marca de agora é a da linha.
    pagina.locator("#impeditivos a").focus()
    teclado.press("Enter")
    corrigida = pagina.locator("fieldset.linha", has=pagina.locator(":focus"))
    expect(corrigida).to_contain_text("Linha do quadro de vagas")
    em_foco(pagina).locator("xpath=ancestor::fieldset").get_by_label("Vagas imediatas").fill("2")
    expect(corrigida.locator(".alterada")).to_be_visible()
    expect(pagina.locator(".contagem")).to_have_text("1 campo alterado desde a última conferência")
    pagina.get_by_role("button", name="Ver o que vai mudar").click()
    expect(pagina.locator(".estado-da-proposta")).to_have_text("Na proposta: 2 cartões alterados")
    expect(pagina.locator("#impeditivos")).to_have_count(0)

    # A linha do resumo volta ao campo dela, mesmo com o cartão escondido por outra busca.
    pagina.get_by_label("Encontrar").fill("remuneração")
    pagina.get_by_role("link", name="Ir ao campo Vagas imediatas").last.focus()
    teclado.press("Enter")
    expect(em_foco(pagina)).to_be_visible()
    expect(em_foco(pagina)).to_have_value("2")

    pagina.get_by_label("Encontrar").fill("")
    pagina.get_by_label("Só o que eu alterei").check()
    expect(pagina.locator("fieldset.linha[data-linha]:visible")).to_have_count(2)

    # Com a marca ligada, a busca só vê os dois cartões; sem ela, corta no teto e o diz.
    pagina.get_by_label("Encontrar").fill("vagas")
    expect(resultados).to_have_count(2)
    pagina.get_by_label("Só o que eu alterei").uncheck()
    pagina.get_by_label("Encontrar").fill("de")
    expect(resultados).to_have_count(25)
    expect(pagina.locator(".achados")).to_contain_text("Os primeiros 25 de")
    pagina.get_by_label("Encontrar").fill("d")
    expect(resultados).to_have_count(0)
    assert not Retificacao.objects.exists()


def test_no_celular_a_busca_preserva_o_digitado_e_nada_rola_de_lado(pagina):
    pagina.set_viewport_size({"width": 375, "height": 812})
    remuneracao = pagina.get_by_label("Remuneração").first
    remuneracao.fill("R$ 4.000,00")

    pagina.get_by_label("Encontrar").fill("4.000")
    expect(pagina.locator(".achados")).to_have_text("1 resultado")
    sem_rolagem_horizontal(pagina)
    pagina.get_by_label("Encontrar").fill("vagas")
    pagina.locator(".resultados-da-busca a").first.click()
    expect(em_foco(pagina)).to_have_attribute("type", "number")
    em_foco(pagina).fill("2")
    pagina.get_by_role("button", name="Ver o que vai mudar").click()

    expect(pagina.locator("#impeditivos")).to_be_visible()
    sem_rolagem_horizontal(pagina)
    expect(pagina.get_by_label("Remuneração").first).to_have_value("R$ 4.000,00")
