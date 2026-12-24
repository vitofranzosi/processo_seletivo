"""A conferência da convocação no navegador (215): o que só ele prova.

O que aparece conforme a opção marcada é decisão da folha, a altura é do layout, e o teclado é do
navegador. O que o servidor decide está em `tests/interface/test_conferencia_da_convocacao_215.py`.
"""

import os
from datetime import timedelta
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
from django.urls import reverse  # noqa: E402
from django.utils import timezone  # noqa: E402

from processo_seletivo.convocacao.models import (  # noqa: E402
    Convocacao,
    PublicacaoDeConvocados,
)
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (  # noqa: E402
    FORMA_POR_MENSAGEM_INDIVIDUAL,
    FORMA_POR_PUBLICACAO,
)
from tests.fixtures.convocacao import montar_cenario_da_convocacao  # noqa: E402
from tests.fixtures.corte import MARCO, regra  # noqa: E402
from tests.interface.test_conferencia_da_convocacao_215 import (  # noqa: E402
    deixar_uma_autoridade,
)
from tests.navegador.test_jornada_da_convocacao_121 import (  # noqa: E402, F401
    ESTREITA,
    tela,
)
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402
    sem_rolagem_horizontal,
)

pytestmark = pytest.mark.django_db(transaction=True)

COMPUTADOR = {"width": 1280, "height": 900}
NO_GPS = "Na página desta seleção, no GPS"
FORA = "Em outro lugar, como o site do campus"
SO_DO_GPS = ("o prazo começa a contar.\n", "a partir da publicação", "Quem assina a publicação")
SO_DE_FORA = ("à sua espera", "a pessoa não vê a convocação", "Nada até o registro")


@pytest.fixture
def montar(gestor, api_client, manager_headers, process_payload):
    def _montar(forma=FORMA_POR_PUBLICACAO):
        edital, _, _ = montar_cenario_da_convocacao(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            prefixo="nav-215",
            forma=forma,
            geral=2,
            cut=regra(surplusCount=1),
        )
        return edital

    return _montar


def abrir_a_conferencia(tela, pagina, edital):  # noqa: F811
    pagina.goto(tela.servidor.url + reverse("interface:convocacao", args=[edital.id, MARCO]))
    pagina.locator("summary", has_text="Chamar uma pessoa da fila").click()
    formulario = pagina.locator("form", has=pagina.locator("select[name=inscricao]")).first
    formulario.locator("select[name=inscricao]").select_option(index=0)
    formulario.locator("input[name=vencimento]").fill(
        (timezone.localtime() + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M")
    )
    formulario.locator("button[type=submit]").click()
    pagina.locator("form.conferencia-da-convocacao").wait_for()


def a_vista(pagina):
    return pagina.locator("main").inner_text()


def confirmar(pagina):
    return pagina.locator("button[value=confirmar]:visible")


def cabe_na_tela(pagina):
    caixa = confirmar(pagina).bounding_box()
    return caixa["y"] + caixa["height"] <= pagina.viewport_size["height"]


def test_um_botao_e_so_as_regras_do_lugar_marcado(tela, montar):  # noqa: F811
    """SC-5702, SC-5703, FR-11906, FR-11911."""
    pagina = tela.gestao("carlos", ["gestor"], viewport=COMPUTADOR)
    abrir_a_conferencia(tela, pagina, montar())

    sem_lugar = a_vista(pagina)
    assert "Marque onde a convocação será publicada para ver o que acontece." in sem_lugar
    assert not any(frase in sem_lugar for frase in SO_DE_FORA)
    assert not pagina.locator("input[name=declaracao_do_veiculo]").is_visible()

    for marcada, mostra, esconde, rotulo in (
        (NO_GPS, SO_DO_GPS[1:], SO_DE_FORA, "e publicar"),
        (FORA, SO_DE_FORA, SO_DO_GPS[1:], "sem publicar"),
    ):
        pagina.get_by_label(marcada).check()
        corpo = a_vista(pagina)
        assert all(frase in corpo for frase in mostra), marcada
        assert not any(frase in corpo for frase in esconde), marcada
        assert confirmar(pagina).count() == 1
        assert rotulo in confirmar(pagina).inner_text()


def test_a_segunda_convocacao_sai_sem_digitar_nada_e_cabe_na_tela(
    tela,  # noqa: F811
    montar,
    monkeypatch,
):
    """SC-5700, SC-5701, SC-5707."""
    deixar_uma_autoridade(monkeypatch)
    edital = montar()
    pagina = tela.gestao("carlos", ["gestor"], viewport=COMPUTADOR)
    abrir_a_conferencia(tela, pagina, edital)
    pagina.get_by_label(NO_GPS).check()
    pagina.get_by_label("Item do Edital que diz isso").fill("item 7.2")
    confirmar(pagina).click()
    pagina.get_by_text("convocação feita e publicada").wait_for()

    abrir_a_conferencia(tela, pagina, edital)

    assert "«item 7.2»" in a_vista(pagina)
    assert cabe_na_tela(pagina)
    for tamanho in ({"width": 375, "height": 812}, ESTREITA, COMPUTADOR):
        pagina.set_viewport_size(tamanho)
        sem_rolagem_horizontal(pagina)
    confirmar(pagina).click()
    pagina.get_by_text("convocação feita e publicada").wait_for()
    assert PublicacaoDeConvocados.objects.count() == 2


def test_por_mensagem_ha_um_botao_e_cabe_na_tela(tela, montar, monkeypatch):  # noqa: F811
    """SC-5700, SC-5702, na forma que não pergunta o lugar."""
    deixar_uma_autoridade(monkeypatch)
    pagina = tela.gestao("carlos", ["gestor"], viewport=COMPUTADOR)
    abrir_a_conferencia(tela, pagina, montar(FORMA_POR_MENSAGEM_INDIVIDUAL))

    assert confirmar(pagina).count() == 1 and cabe_na_tela(pagina)
    pagina.set_viewport_size(ESTREITA)
    sem_rolagem_horizontal(pagina)


def test_pelo_teclado_se_escolhe_e_a_recusa_fica_ligada_ao_campo(tela, montar):  # noqa: F811
    """UX-3505, FR-11933: setas escolhem, Enter não pratica, e o foco vai ao campo recusado."""
    pagina = tela.gestao("carlos", ["gestor"], viewport=COMPUTADOR)
    abrir_a_conferencia(tela, pagina, montar())

    pagina.get_by_label(NO_GPS).focus()
    pagina.keyboard.press("Space")
    pagina.keyboard.press("ArrowDown")
    assert pagina.get_by_label(FORA).is_checked()
    pagina.keyboard.press("ArrowUp")
    pagina.keyboard.press("Enter")
    assert pagina.get_by_label(NO_GPS).is_checked()
    pagina.locator("select[name=autoridade]").select_option(index=1)
    confirmar(pagina).click()

    item = pagina.locator("input[name=declaracao_do_veiculo]")
    pagina.get_by_text("Informe o item do Edital.").first.wait_for()
    assert item.get_attribute("aria-invalid") == "true"
    assert "recusa-item" in item.get_attribute("aria-describedby")
    assert item.evaluate("campo => campo === document.activeElement")
    assert Convocacao.objects.count() == 0


def test_alterado_o_lugar_a_resposta_antiga_nao_volta(tela, montar, monkeypatch):  # noqa: F811
    """Revisão da 215: recolhido, o bloco voltava a dizer "item 7.2", e o ato gravava 9.1."""
    deixar_uma_autoridade(monkeypatch)
    edital = montar()
    pagina = tela.gestao("carlos", ["gestor"], viewport=COMPUTADOR)
    abrir_a_conferencia(tela, pagina, edital)
    pagina.get_by_label(NO_GPS).check()
    pagina.get_by_label("Item do Edital que diz isso").fill("item 7.2")
    confirmar(pagina).click()
    pagina.get_by_text("convocação feita e publicada").wait_for()
    abrir_a_conferencia(tela, pagina, edital)

    alterar = pagina.locator("summary", has_text="Alterar onde será publicada")
    alterar.focus()
    pagina.keyboard.press("Enter")
    pagina.keyboard.press("Tab")
    assert pagina.get_by_label(NO_GPS).evaluate("campo => campo === document.activeElement")
    pagina.get_by_label("Item do Edital que diz isso").fill("item 9.1")

    assert not alterar.is_visible()
    assert "«item 7.2»" not in a_vista(pagina)
    confirmar(pagina).click()
    pagina.get_by_text("convocação feita e publicada").wait_for()
    assert set(PublicacaoDeConvocados.objects.values_list("declaracao_do_veiculo", flat=True)) == {
        "item 7.2",
        "item 9.1",
    }


def test_o_prazo_e_o_texto_se_atualizam_antes_de_escolher_quem_assina(tela, montar):  # noqa: F811
    """Revisão da 215: por mensagem, a lista de quem assina prendia os dois botões."""
    pagina = tela.gestao("carlos", ["gestor"], viewport=COMPUTADOR)
    abrir_a_conferencia(tela, pagina, montar(FORMA_POR_MENSAGEM_INDIVIDUAL))
    assert pagina.locator("select[name=autoridade][required]").input_value() == ""

    pagina.locator("summary", has_text="Alterar o prazo").click()
    pagina.locator("form.conferencia-da-convocacao input[name=vencimento]").fill(
        (timezone.localtime() + timedelta(days=9)).strftime("%Y-%m-%dT%H:%M")
    )
    pagina.get_by_role("button", name="Atualizar o prazo").click()
    pagina.get_by_text("Vence em 9 dias.").wait_for()
    pagina.locator("summary", has_text="Ler a explicação").click()
    pagina.get_by_label("Frase a acrescentar").fill("Ofício 12/2026.")
    pagina.get_by_role("button", name="Atualizar a explicação").click()
    pagina.get_by_text("Complemento: Ofício 12/2026.").first.wait_for()

    assert Convocacao.objects.count() == 0


def test_como_a_pessoa_atende_se_diz_na_conferencia_e_cabe_nas_larguras(tela, montar):  # noqa: F811
    """214, FR-11871, UX-3407: campos só com um atendimento marcado, e a leitura antes do botão."""
    pagina = tela.gestao("carlos", ["gestor"], viewport=COMPUTADOR)
    abrir_a_conferencia(tela, pagina, montar(FORMA_POR_MENSAGEM_INDIVIDUAL))
    local = pagina.locator("input[name=orientacao_local]")
    pagina.locator("summary", has_text="Dizer como a pessoa atende").click()
    assert not local.is_visible()
    pagina.get_by_label("Nada a fazer").check()
    assert not local.is_visible()
    pagina.get_by_label("Pessoalmente").check()
    local.fill("Secretaria do Cefor")
    capturar(pagina, "gestao-perguntando")
    pagina.get_by_role("button", name="Atualizar e ver como fica").click()
    pagina.get_by_text("O que o candidato lerá").wait_for()
    assert "Comparecer pessoalmente" in a_vista(pagina)
    capturar(pagina, "gestao-conferida")
    pagina.locator("summary", has_text="Alterar como a pessoa atende").click()
    for tamanho in ({"width": 375, "height": 812}, ESTREITA, COMPUTADOR):
        pagina.set_viewport_size(tamanho)
        sem_rolagem_horizontal(pagina)


def capturar(pagina, nome):
    pasta = os.getenv("NAVEGADOR_CAPTURAS")
    if pasta:
        Path(pasta).mkdir(parents=True, exist_ok=True)
        pagina.screenshot(path=str(Path(pasta) / f"{nome}.png"), full_page=True)
