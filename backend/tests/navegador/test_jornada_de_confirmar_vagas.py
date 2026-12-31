"""Confirmar vagas em lote no navegador (251): a contagem, o teclado, a largura e sem script."""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402

from processo_seletivo.convocacao.models import DesfechoDaConvocacao  # noqa: E402
from tests.fixtures import jornada_do_convocado as jornada  # noqa: E402
from tests.fixtures.confirmar_vagas import Turma  # noqa: E402
from tests.fixtures.corte import MARCO  # noqa: E402
from tests.interface.test_confirmar_vagas import vencer  # noqa: E402
from tests.navegador.test_jornada_da_convocacao_121 import tela  # noqa: E402, F401
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402
    sem_rolagem_horizontal,
)

pytestmark = pytest.mark.django_db(transaction=True)
LARGA = {"width": 1440, "height": 900}


@pytest.fixture
def turma(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)
    return Turma(fx, 5, prefixo="nav-251").aprontar()


def endereco(tela, turma, rota="confirmar-vagas-em-lote"):  # noqa: F811
    return tela.servidor.url + reverse(f"interface:{rota}", args=[turma.edital.id, MARCO])


def test_do_quadro_a_confirmacao_em_tres_cliques(tela, turma):  # noqa: F811
    """SC-8500: o cenário do relato, com todas no prazo."""
    pagina = tela.gestao("carlos", ["gestor"], viewport=LARGA)
    pagina.goto(endereco(tela, turma, "convocacao"))
    tela.capturar(pagina, "quadro")
    pagina.locator(".cc-agora").get_by_role("link", name="Conferir confirmações").click()
    botao = pagina.get_by_role("button", name="Confirmar 5 vagas")
    expect(botao).to_be_visible()
    tela.capturar(pagina, "conferencia")

    botao.click()
    assert not DesfechoDaConvocacao.objects.exists(), "a ciência é exigida antes"
    pagina.get_by_label("Sei disso, e quero confirmar antes do fim do prazo.").check()
    botao.click()

    expect(pagina.get_by_text("5 vagas confirmadas.")).to_be_visible()
    tela.capturar(pagina, "depois")
    assert DesfechoDaConvocacao.objects.count() == 5


def test_a_contagem_acompanha_a_escolha_e_o_teclado_basta(tela, turma):  # noqa: F811
    """US2, FR-15514."""
    vencer([c.id for c in turma.chamadas[:3]])
    pagina = tela.gestao("carlos", ["gestor"], viewport=LARGA)
    pagina.goto(endereco(tela, turma))
    botao = pagina.locator("[data-botao]")
    expect(botao).to_have_text("Confirmar 3 vagas")
    tela.capturar(pagina, "prazos-misturados")

    opcao = pagina.locator("#incluir-no-prazo")
    opcao.focus()
    pagina.keyboard.press("Space")
    expect(botao).to_have_text("Confirmar 5 vagas")
    pagina.locator("input[name=encerrada]").first.focus()
    pagina.keyboard.press("Space")
    expect(botao).to_have_text("Confirmar 4 vagas")

    pagina.get_by_label("Achar pelo nome ou protocolo").fill(turma.pessoas[4].protocolo)
    expect(pagina.locator(".a-confirmar tbody tr:visible")).to_have_count(1)
    expect(botao).to_have_text("Confirmar 4 vagas")
    botao.focus()
    pagina.keyboard.press("Enter")

    expect(pagina.get_by_text("4 vagas confirmadas.", exact=True)).to_be_visible()
    assert not DesfechoDaConvocacao.objects.filter(convocacao=turma.chamadas[0]).exists()


def test_sem_ninguem_marcado_o_botao_nao_confirma(tela, turma):  # noqa: F811
    pagina = tela.gestao("carlos", ["gestor"], viewport=LARGA)
    pagina.goto(endereco(tela, turma))
    for caixa in pagina.locator("input[name=no_prazo]").all():
        caixa.uncheck()

    expect(pagina.locator("[data-botao]")).to_be_disabled()
    expect(pagina.get_by_text("Nenhuma pessoa marcada.")).to_be_visible()


def test_cabe_em_quatro_larguras(tela, turma):  # noqa: F811
    pagina = tela.gestao("carlos", ["gestor"], viewport=LARGA)
    for largura in (1280, 768, 375, 320):
        pagina.set_viewport_size({"width": largura, "height": 900})
        for rota in ("convocacao", "confirmar-vagas-em-lote"):
            pagina.goto(endereco(tela, turma, rota))
            sem_rolagem_horizontal(pagina)
        tela.capturar(pagina, f"conferencia-{largura}")


def test_sem_script_o_ato_e_o_mesmo(tela, turma):  # noqa: F811
    """FR-15514: a opção do prazo e as caixas são do servidor."""
    pagina = tela.gestao("carlos", ["gestor"], viewport=LARGA)
    pagina.route("**/confirmar-vagas.js*", lambda rota: rota.abort())
    pagina.goto(endereco(tela, turma))
    botao = pagina.get_by_role("button", name="Confirmar as vagas marcadas")
    pagina.locator("input[name=no_prazo]").first.uncheck()
    pagina.locator("#incluir-no-prazo").check()
    botao.click()

    expect(pagina.get_by_text("4 vagas confirmadas.", exact=True)).to_be_visible()
