"""A jornada do diagnóstico do ambiente, num navegador de verdade (223, SC-6107, UX-3810, UX-3811).

O que só o navegador prova:

- **a jornada do roteiro B**, do item na barra ao relatório baixado: a Administradora institucional
  abre a página, pede a verificação completa, envia a mensagem de teste, informa o recebimento e
  baixa o relatório — com o teclado no gesto principal;
- **o celular**: a 375 px, a página não rola na horizontal em cinco estados — pronto, comprometido,
  sem execução, a confirmação da mensagem e a recusa por intervalo;
- **a política de conteúdo**: nenhuma violação no console, em nenhum dos estados. Estilo ou script
  embutido seria recusado em silêncio, e a única pista é essa.
"""

from datetime import timedelta

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.utils import timezone  # noqa: E402

from processo_seletivo.auditoria.models import RegistroAuditoria  # noqa: E402
from processo_seletivo.diagnostico.domain import degraus, nomes  # noqa: E402
from processo_seletivo.diagnostico.models import (  # noqa: E402
    ExecucaoDoDiagnostico,
    MensagemDeTeste,
)
from tests.fixtures import diagnostico as estado  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

INES = {"nome": "Inês Institucional", "email": "ines@exemplo.test"}
FALHA_DO_DESPACHO = (nomes.FALHA, "O despacho dos avisos não roda há 42 minutos.")
LARGURAS = "[document.documentElement.scrollWidth, document.documentElement.clientWidth]"


def _ouvir_o_console(pagina):
    """As mensagens de console e os erros da página, para acusar a política de conteúdo."""
    ouvido = []
    pagina.on("console", lambda mensagem: ouvido.append(mensagem.text))
    pagina.on("pageerror", lambda erro: ouvido.append(str(erro)))
    return ouvido


def _sem_violacao(ouvido):
    violacoes = [linha for linha in ouvido if "Content Security Policy" in linha]
    assert violacoes == [], violacoes


def _nao_rola_na_horizontal(pagina, estado_da_pagina):
    total, visivel = pagina.evaluate(LARGURAS)
    assert total <= visivel, f"{estado_da_pagina}: a página tem {total} px e a janela, {visivel}"


def test_do_item_na_barra_ao_relatorio_baixado(jornada, correio_falso, raiz_de_arquivos):
    # Preparação.
    servidor = correio_falso()
    pessoa = estado.administradora(**INES)
    ines = jornada.pessoa()
    console = _ouvir_o_console(ines)

    # Ações — ela entra e abre a página pelo item da barra.
    jornada.entrar(ines, "ines", **INES)
    ines.get_by_role("link", name="Diagnóstico do ambiente").click()
    expect(ines.get_by_role("heading", name="Diagnóstico do ambiente", level=1)).to_be_visible()
    expect(ines.get_by_text("Prontidão não comprovada")).to_be_visible()
    expect(ines.get_by_text("Nenhuma verificação foi registrada neste ambiente.")).to_be_visible()
    assert not ExecucaoDoDiagnostico.objects.exists(), "abrir a página não executa nada"
    jornada.capturar(ines, "sem-execucao")

    # Ações — "Verificar tudo agora", pelo teclado.
    botao = ines.get_by_role("button", name="Verificar tudo agora")
    botao.focus()
    ines.keyboard.press("Enter")
    expect(ines.get_by_text("Verificação completa concluída às")).to_be_visible(timeout=40_000)
    expect(ines.locator("ul.capacidades > li")).to_have_count(8)
    expect(ines.locator("ol.degraus > li")).to_have_count(5)
    jornada.capturar(ines, "verificado")

    # Ações — a mensagem de teste, com a confirmação antes.
    ines.get_by_role("link", name="Enviar mensagem de teste").click()
    expect(ines.get_by_role("heading", name="Enviar mensagem de teste")).to_be_visible()
    expect(ines.get_by_text("ines@exemplo.test. Não se envia a outro endereço.")).to_be_visible()
    assert ines.locator("main input:not([type=hidden]), main textarea, main select").count() == 0
    jornada.capturar(ines, "confirmacao")
    ines.get_by_role("button", name="Enviar a mensagem de teste").click()
    expect(ines.get_by_text("O servidor de correio aceitou a mensagem de teste.")).to_be_visible()

    # Ações — o recebimento, e o relatório.
    ines.get_by_role("button", name="Chegou à caixa de entrada").click()
    expect(ines.get_by_text("Recebimento registrado.")).to_be_visible()
    expect(ines.get_by_text("Quem pediu informou que a mensagem chegou à caixa")).to_be_visible()
    jornada.capturar(ines, "recebimento")
    with ines.expect_download() as baixado:
        ines.get_by_role("button", name="Baixar o relatório em PDF").click()
    assert baixado.value.suggested_filename.startswith("diagnostico-do-ambiente-")
    assert baixado.value.suggested_filename.endswith(".pdf")

    # Verificações.
    execucao = ExecucaoDoDiagnostico.objects.get()
    assert (execucao.conjunto, execucao.origem, execucao.autor) == (
        nomes.COMPLETA,
        nomes.DE_PESSOA,
        pessoa,
    )
    mensagem = MensagemDeTeste.objects.get()
    assert (mensagem.envio, mensagem.recebimento) == (degraus.ACEITA, degraus.CAIXA_DE_ENTRADA)
    assert [m["para"] for m in servidor.mensagens] == [["ines@exemplo.test"]]
    operacoes = set(
        RegistroAuditoria.objects.filter(operation__startswith="ambiente.").values_list(
            "operation", flat=True
        )
    )
    assert operacoes == {
        "ambiente.verificacao_pedida",
        "ambiente.mensagem_de_teste",
        "ambiente.recebimento_informado",
        "ambiente.relatorio_gerado",
    }
    _sem_violacao(console)


def test_a_375_px_a_pagina_nao_rola_na_horizontal_em_cinco_estados(jornada, correio_falso):
    """UX-3810, e o caso-limite "texto longo de evidência": as tabelas rolam dentro da caixa."""
    correio_falso()
    pessoa = estado.administradora(**INES)
    celular = jornada.pessoa()
    celular.set_viewport_size({"width": 375, "height": 812})
    console = _ouvir_o_console(celular)
    jornada.entrar(celular, "ines", **INES)
    pagina = f"{jornada.servidor.url}/gestao/administracao-do-ambiente"

    # Sem execução.
    celular.goto(pagina)
    expect(celular.get_by_text("Prontidão não comprovada")).to_be_visible()
    _nao_rola_na_horizontal(celular, "sem execução")

    # Pronto.
    estado.gravar_execucao()
    celular.goto(pagina)
    expect(celular.get_by_text("Ambiente pronto", exact=True)).to_be_visible()
    _nao_rola_na_horizontal(celular, "pronto")

    # Comprometido, com uma evidência longa e sem espaço para quebrar.
    longa = "Não conectou a " + "servidor-de-correio-com-nome-muito-comprido." * 6 + "test:587."
    estado.gravar_execucao(
        {
            "rotina-despacho-dos-avisos": FALHA_DO_DESPACHO,
            "correio-conexao": (nomes.FALHA, longa),
            "evidencia-restauracao": nomes.NAO_VERIFICADO,
        }
    )
    estado.gravar_mensagem(pessoa, ha=timedelta(hours=1))
    celular.goto(pagina)
    expect(celular.get_by_text("Ambiente comprometido")).to_be_visible()
    _nao_rola_na_horizontal(celular, "comprometido")
    # Os cartões ficam um por linha, e os degraus empilham: são listas, e não tabelas.
    cartoes = celular.locator("ul.capacidades > li")
    assert cartoes.nth(0).bounding_box()["x"] == cartoes.nth(1).bounding_box()["x"]
    jornada.capturar(celular, "comprometido-375")

    # A confirmação da mensagem de teste.
    celular.get_by_role("link", name="Enviar mensagem de teste").click()
    expect(celular.get_by_role("heading", name="Enviar mensagem de teste")).to_be_visible()
    _nao_rola_na_horizontal(celular, "confirmação da mensagem")
    celular.get_by_role("link", name="Voltar sem enviar").click()

    # A recusa por intervalo: alguém pediu a verificação há um minuto.
    estado.gravar_execucao(
        origem=nomes.DE_PESSOA, autor=pessoa, quando=timezone.now() - timedelta(minutes=1)
    )
    celular.get_by_role("button", name="Verificar tudo agora").click()
    expect(celular.get_by_role("alert")).to_contain_text("A última verificação pedida foi às")
    _nao_rola_na_horizontal(celular, "recusa por intervalo")
    assert ExecucaoDoDiagnostico.objects.filter(origem=nomes.DE_PESSOA).count() == 1
    _sem_violacao(console)
