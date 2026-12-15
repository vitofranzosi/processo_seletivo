"""Roteiro de captura da auditoria do Requerimento na jornada do candidato (15/12/2026).

**Não é teste da suíte, e não afirma nada sobre o produto.** Ele percorre, num Chromium de verdade,
os cenários A–E da auditoria e grava, por passo, a captura da página inteira e o que a pessoa
encontra nela: endereço, títulos, mensagens, links e botões da área principal, a altura da página e
a posição das ações. É de onde saem a matriz de testes e as capturas do relatório.

Para reproduzir, copie para `backend/tests/navegador/` (é lá que as fixtures alcançam) e rode, com
os grupos `dev` e `navegador` instalados:

    AUDITORIA_SAIDA=<pasta> TEST_DB_ENGINE=postgresql DB_USER=$USER DB_RUNTIME_USER=$USER \
        DB_NAME=ps_auditoria_req uv run pytest tests/navegador/roteiro-de-captura.py -q -p no:randomly

Apague a cópia depois: o arquivo não pertence à suíte, e acrescentaria pulados à contagem dela.
"""

import json
import os
from datetime import timedelta
from pathlib import Path
from unittest import mock

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

from django.urls import reverse  # noqa: E402
from django.utils import timezone  # noqa: E402

from processo_seletivo.requerimentos.application import preencher  # noqa: E402
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula  # noqa: E402
from tests.fixtures import jornada_do_convocado as jornada  # noqa: E402
from tests.fixtures.requerimento import (  # noqa: E402
    campos_de_exemplo,
    pronta_para_enviar,
    publicar_com_requerimento,
)
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

SAIDA = Path(os.environ.get("AUDITORIA_SAIDA", "/tmp/auditoria-requerimento"))
INTERMEDIARIO = {"width": 768, "height": 1024}
VIEWPORTS = {"375": CELULAR, "768": INTERMEDIARIO, "1280": DESKTOP}

OBSERVAR = """() => {
  const main = document.querySelector('main') || document.body;
  const txt = (e) => (e.innerText || e.textContent || '').trim().replace(/\\s+/g, ' ');
  const y = (e) => Math.round(e.getBoundingClientRect().top + window.scrollY);
  return {
    titulo: document.title,
    h1: [...main.querySelectorAll('h1')].map(txt),
    h2: [...main.querySelectorAll('h2')].map(txt),
    etapas: !!document.querySelector('nav.etapas'),
    mensagens: [...main.querySelectorAll('[role=status],[role=alert]')].map(txt).filter(Boolean),
    links: [...main.querySelectorAll('a')].map(a => ({texto: txt(a), href: a.getAttribute('href'), y: y(a)})),
    botoes: [...main.querySelectorAll('button')].map(b => ({texto: txt(b), y: y(b), principal: b.classList.contains('principal')})),
    principais: [...main.querySelectorAll('.principal')].map(txt),
    altura: document.documentElement.scrollHeight,
    largura: document.documentElement.scrollWidth,
    janela: window.innerHeight,
  };
}"""


class Diario:
    """O que cada passo mostrou, em JSON, e a captura de página inteira ao lado."""

    def __init__(self, cenario):
        self.cenario = cenario
        self.passos = []
        self.pasta = SAIDA / cenario
        self.pasta.mkdir(parents=True, exist_ok=True)

    def registrar(self, pagina, rotulo, **extra):
        numero = len(self.passos) + 1
        try:
            visto = pagina.evaluate(OBSERVAR)
        except Exception as erro:  # página de erro do navegador não tem `main`
            visto = {"erro_ao_observar": str(erro)}
        visto.update({"passo": numero, "rotulo": rotulo, "url": pagina.url, **extra})
        arquivo = self.pasta / f"{numero:02d}-{rotulo}.png"
        try:
            pagina.screenshot(path=str(arquivo), full_page=True)
            visto["captura"] = str(arquivo.relative_to(SAIDA))
        except Exception as erro:
            visto["captura_falhou"] = str(erro)
        self.passos.append(visto)
        (self.pasta / "diario.json").write_text(
            json.dumps(self.passos, ensure_ascii=False, indent=2)
        )
        return visto


@pytest.fixture
def tela(navegador, live_server, settings, request, raiz_de_arquivos):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload):
    return jornada.Montagem(gestor, api_client, manager_headers, process_payload)


def url(tela, nome, inscricao):
    return tela.servidor.url + reverse(nome, args=[inscricao.id])


def preencher_campos(pagina, campos=None, *, aceite=True):
    campos = campos if campos is not None else campos_de_exemplo()
    for nome, valor in campos.items():
        alvo = pagina.locator(f"#{nome}")
        if not alvo.count():
            continue
        if alvo.evaluate("e => e.tagName") == "SELECT":
            alvo.select_option(valor)
        else:
            alvo.fill(valor)
    if aceite:
        pagina.check("#aceite")


def preencher_fatos_da_revisao(pagina):
    for campo in pagina.locator("input[name^=fato-]").all():
        campo.fill("1990-03-14" if campo.get_attribute("type") == "date" else "12")
    for caixa in ("#veracidade", "#ciencia"):
        if pagina.locator(caixa).count():
            pagina.check(caixa)


def historico(pagina):
    """As entradas do histórico da aba, como o navegador as guarda (CDP)."""
    cdp = pagina.context.new_cdp_session(pagina)
    lido = cdp.send("Page.getNavigationHistory")
    cdp.detach()
    return lido


def voltar_ate(pagina, diario, destino, limite=6):
    """Quantos toques em Voltar levam de volta a `destino`, e o que aparece em cada um.

    Pelo `history.back()` da própria página, e não pelo `go_back` do Playwright: este desiste da aba
    quando a entrada anterior é a página de erro do reenvio de formulário (ERR_CACHE_MISS).
    """
    caminho = []
    for toque in range(1, limite + 1):
        try:
            with pagina.expect_navigation(wait_until="commit", timeout=5_000):
                pagina.evaluate("history.back()")
        except Exception as erro:
            caminho.append({"toque": toque, "erro": str(erro)[:160], "url": pagina.url})
        pagina.wait_for_timeout(400)
        visto = diario.registrar(pagina, f"voltar-{toque}")
        caminho.append(
            {"toque": toque, "url": pagina.url, "h1": visto.get("h1"), "erro_de_pagina": pagina.url.startswith("chrome-error")}
        )
        if pagina.url.startswith("chrome-error"):
            # É o que a pessoa vê: "Confirmar reenvio do formulário". Daqui o Voltar do navegador
            # ainda funciona — o da página não, porque a página de erro não roda script nosso.
            try:
                cdp = pagina.context.new_cdp_session(pagina)
                lido = cdp.send("Page.getNavigationHistory")
                anterior = lido["entries"][lido["currentIndex"] - 1]
                cdp.send("Page.navigateToHistoryEntry", {"entryId": anterior["id"]})
                cdp.detach()
                pagina.wait_for_load_state("load", timeout=5_000)
                visto = diario.registrar(pagina, f"voltar-{toque}-depois-do-erro")
                caminho.append({"toque": f"{toque}b", "url": pagina.url, "h1": visto.get("h1")})
            except Exception as erro:
                caminho.append({"toque": f"{toque}b", "erro": str(erro)[:160]})
        if pagina.url.rstrip("/") == destino.rstrip("/"):
            break
    return caminho


# --- Cenário A: controle, sem Requerimento ------------------------------------------------------


def test_a_sem_requerimento(tela, api_client, manager_headers, process_payload, candidatos_registrados):
    from tests.fixtures.selecao import publicar_selecao, rascunho_aberto_com_documentos

    edital = publicar_selecao(
        api_client,
        manager_headers,
        process_payload,
        rascunho=rascunho_aberto_com_documentos(timezone.now() - timedelta(seconds=1)),
    )
    inscricao = pronta_para_enviar(edital)
    diario = Diario("A-sem-requerimento")
    pagina = tela.candidato(inscricao, viewport=DESKTOP)

    pagina.goto(url(tela, "portal:inscricao", inscricao))
    diario.registrar(pagina, "inscricao")
    pagina.click(".barra-de-acao button.principal")
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "revisao")
    preencher_fatos_da_revisao(pagina)
    pagina.get_by_role("button", name="Enviar inscrição").click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "comprovante")

    # Acesso direto ao endereço do Requerimento num Edital que não o declara (FR-371).
    resposta = pagina.goto(url(tela, "portal:requerimento", inscricao))
    diario.registrar(pagina, "requerimento-por-url", status=resposta.status)


# --- Cenário B: Requerimento na inscrição -------------------------------------------------------


def _certame_na_inscricao(api_client, manager_headers, process_payload):
    edital = publicar_com_requerimento(api_client, manager_headers, process_payload, "AT_ENROLLMENT")
    return edital, pronta_para_enviar(edital)


def test_b_na_inscricao_jornada_completa(
    tela, api_client, manager_headers, process_payload, candidatos_registrados
):
    edital, inscricao = _certame_na_inscricao(api_client, manager_headers, process_payload)
    diario = Diario("B-na-inscricao")
    pagina = tela.candidato(inscricao, viewport=DESKTOP)
    da_inscricao = url(tela, "portal:inscricao", inscricao)

    pagina.goto(da_inscricao)
    diario.registrar(pagina, "inscricao-requerimento-pendente")

    # B.1 — a revisão antes do Requerimento: ela anuncia a falta, ou só recusa no clique?
    pagina.click(".barra-de-acao button.principal")
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "revisao-sem-requerimento")
    preencher_fatos_da_revisao(pagina)
    if pagina.get_by_role("button", name="Enviar inscrição").count():
        pagina.get_by_role("button", name="Enviar inscrição").click()
        pagina.wait_for_load_state("load")
        diario.registrar(pagina, "revisao-recusada")

    # B.2 — o caminho do cartão até o Requerimento.
    pagina.goto(da_inscricao)
    pagina.get_by_role("link", name="Preencher o requerimento").click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "requerimento-aberto")

    # B.3 — guardar com campos pendentes.
    pagina.fill("#municipio_natal", "Vitória")
    pagina.get_by_role("button", name="Guardar e continuar depois").click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "depois-de-guardar")

    # B.4 — enviar sem aceite: a recusa, e o que fica preenchido.
    preencher_campos(pagina, aceite=False)
    pagina.get_by_role("button", name="Enviar requerimento").click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "enviar-sem-aceite")

    # B.5 — enviar com aceite: o relato.
    pagina.check("#aceite")
    pagina.get_by_role("button", name="Enviar requerimento").click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "depois-de-enviar")

    # B.6 — quantos "Voltar" até a inscrição, e o que aparece no caminho.
    (diario.pasta / "historico.json").write_text(
        json.dumps(historico(pagina), ensure_ascii=False, indent=2)
    )
    caminho = voltar_ate(pagina, diario, da_inscricao)
    (diario.pasta / "voltar.json").write_text(json.dumps(caminho, ensure_ascii=False, indent=2))

    # B.7 — de volta à inscrição pelo cabeçalho, como quem não usa o Voltar.
    pagina.goto(url(tela, "portal:requerimento", inscricao))
    pagina.locator("header").get_by_role("link", name="Minhas inscrições").click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "minhas-inscricoes")
    pagina.get_by_role("link", name="Continuar inscrição").first.click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "inscricao-requerimento-enviado")
    pagina.click(".barra-de-acao button.principal")
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "revisao-com-requerimento")
    preencher_fatos_da_revisao(pagina)
    pagina.get_by_role("button", name="Enviar inscrição").click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "comprovante")

    # B.8 — o Requerimento depois da inscrição enviada, sem convocação.
    pagina.goto(url(tela, "portal:requerimento", inscricao))
    diario.registrar(pagina, "requerimento-apos-inscricao-enviada")
    pagina.goto(url(tela, "portal:acompanhamento", inscricao))
    diario.registrar(pagina, "acompanhamento")


def test_b_voltar_sem_recusa(
    tela, api_client, manager_headers, process_payload, candidatos_registrados
):
    """O caminho mais curto, sem recusa nenhuma: abrir, guardar uma vez, enviar — e voltar."""
    edital, inscricao = _certame_na_inscricao(api_client, manager_headers, process_payload)
    diario = Diario("B-voltar-sem-recusa")
    pagina = tela.candidato(inscricao, viewport=DESKTOP)
    da_inscricao = url(tela, "portal:inscricao", inscricao)
    pagina.goto(da_inscricao)
    pagina.get_by_role("link", name="Preencher o requerimento").click()
    pagina.wait_for_load_state("load")
    preencher_campos(pagina, aceite=False)
    pagina.get_by_role("button", name="Guardar e continuar depois").click()
    pagina.wait_for_load_state("load")
    pagina.check("#aceite")
    pagina.get_by_role("button", name="Enviar requerimento").click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "depois-de-enviar")
    (diario.pasta / "historico.json").write_text(
        json.dumps(historico(pagina), ensure_ascii=False, indent=2)
    )
    caminho = voltar_ate(pagina, diario, da_inscricao)
    (diario.pasta / "voltar.json").write_text(json.dumps(caminho, ensure_ascii=False, indent=2))


def test_b_excecoes(tela, api_client, manager_headers, process_payload, candidatos_registrados):
    """Cenário D no momento *na inscrição*: duplo clique, sessão, falha de rede e prazo."""
    edital, inscricao = _certame_na_inscricao(api_client, manager_headers, process_payload)
    diario = Diario("D-na-inscricao")
    endereco = url(tela, "portal:requerimento", inscricao)

    # D.1 — duplo clique em Enviar.
    pagina = tela.candidato(inscricao, viewport=DESKTOP)
    respostas = []
    pagina.on(
        "response",
        lambda r: respostas.append(
            {"metodo": r.request.method, "status": r.status, "url": r.url[-40:],
             "destino": r.headers.get("location", "")}
        )
        if "/requerimento" in r.url
        else None,
    )
    pagina.goto(endereco)
    preencher_campos(pagina)
    preenchido = pagina.locator("#nome_da_mae").input_value()
    pagina.get_by_role("button", name="Enviar requerimento").dblclick()
    pagina.wait_for_load_state("load")
    pagina.wait_for_timeout(1_500)
    (diario.pasta / "respostas-do-duplo-clique.json").write_text(
        json.dumps({"preenchido": preenchido, "respostas": respostas}, ensure_ascii=False, indent=2)
    )
    diario.registrar(
        pagina,
        "duplo-clique",
        cadeia=list(
            RequerimentoDeMatricula.objects.filter(inscricao=inscricao).values_list("status", flat=True)
        ),
    )

    # D.2 — atualizar a página que veio do duplo clique.
    try:
        pagina.reload()
    except Exception as erro:
        diario.registrar(pagina, "atualizar-erro", erro=str(erro)[:200])
    diario.registrar(pagina, "atualizar-depois-do-duplo-clique")


def test_b_sessao_rede_e_prazo(
    tela, api_client, manager_headers, process_payload, candidatos_registrados
):
    edital, inscricao = _certame_na_inscricao(api_client, manager_headers, process_payload)
    diario = Diario("D-sessao-rede-prazo")
    endereco = url(tela, "portal:requerimento", inscricao)

    # D.3 — falha de comunicação no salvamento: o que a pessoa vê, e o que sobra no formulário.
    pagina = tela.candidato(inscricao, viewport=DESKTOP)
    pagina.goto(endereco)
    pagina.fill("#nome_da_mae", "Maria da Silva")

    def cair(rota):
        if rota.request.method == "POST":
            rota.abort("connectionreset")
        else:
            rota.continue_()

    pagina.route("**/requerimento", cair)
    try:
        pagina.get_by_role("button", name="Guardar e continuar depois").click()
        pagina.wait_for_load_state("load")
    except Exception as erro:
        diario.registrar(pagina, "rede-caiu-erro", erro=str(erro)[:200])
    diario.registrar(pagina, "rede-caiu")
    pagina.unroute("**/requerimento")
    try:
        pagina.go_back(wait_until="load", timeout=5_000)
    except Exception:
        pass
    diario.registrar(
        pagina,
        "rede-caiu-voltar",
        mae_no_campo=pagina.locator("#nome_da_mae").input_value()
        if pagina.locator("#nome_da_mae").count()
        else None,
        mae_gravada=preencher.vigente_de(inscricao).nome_da_mae,
    )

    # D.4 — sessão expirada entre abrir e guardar.
    pagina.goto(endereco)
    pagina.fill("#nome_do_pai", "José da Silva")
    pagina.context.clear_cookies()
    pagina.get_by_role("button", name="Guardar e continuar depois").click()
    pagina.wait_for_load_state("load")
    diario.registrar(
        pagina, "sessao-expirada", pai_gravado=preencher.vigente_de(inscricao).nome_do_pai
    )

    # D.4b — só a sessão expira (o csrftoken continua), que é o caso comum.
    pagina = tela.candidato(inscricao, viewport=DESKTOP)
    pagina.goto(endereco)
    pagina.fill("#nome_do_pai", "José da Silva")
    pagina.context.clear_cookies(name="sessionid")
    pagina.get_by_role("button", name="Guardar e continuar depois").click()
    pagina.wait_for_load_state("load")
    diario.registrar(
        pagina, "sessao-expirada-so-sessionid", pai_gravado=preencher.vigente_de(inscricao).nome_do_pai
    )

    # D.5 — o período de inscrição encerrado, com a inscrição e o Requerimento em rascunho.
    from django.contrib.sessions.models import Session

    depois = timezone.now() + timedelta(days=30)
    pagina = tela.candidato(inscricao, viewport=DESKTOP)
    # A sessão vence pelo mesmo relógio: sem isto o adiantado a derruba, e a tela é a da recusa.
    Session.objects.update(expire_date=timezone.now() + timedelta(days=400))
    with mock.patch("django.utils.timezone.now", return_value=depois):
        pagina.goto(url(tela, "portal:inscricao", inscricao))
        diario.registrar(pagina, "inscricao-fora-do-periodo")
        pagina.goto(endereco)
        diario.registrar(pagina, "requerimento-fora-do-periodo")
        if pagina.get_by_role("button", name="Guardar e continuar depois").count():
            pagina.fill("#rg_orgao_emissor", "SSP-ES")
            pagina.get_by_role("button", name="Guardar e continuar depois").click()
            pagina.wait_for_load_state("load")
            diario.registrar(
                pagina,
                "guardar-fora-do-periodo",
                orgao_gravado=preencher.vigente_de(inscricao).rg_orgao_emissor,
            )


# --- Cenário C: Requerimento na convocação ------------------------------------------------------


@pytest.mark.parametrize("letra", ["B", "C1"])
def test_c_na_convocacao(tela, fx, letra):
    """B da 118: só o Requerimento; C1: documentos e Requerimento, nada enviado."""
    cenario = jornada.montar(letra, fx)
    diario = Diario(f"C-na-convocacao-{letra}")
    pagina = tela.candidato(cenario.pessoa, viewport=DESKTOP)

    pagina.goto(url(tela, "portal:acompanhamento", cenario.pessoa))
    diario.registrar(pagina, "acompanhamento")
    pagina.goto(url(tela, "portal:convocacao", cenario.pessoa))
    diario.registrar(pagina, "convocacao")
    pagina.locator("main a[href$='/requerimento']").first.click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "requerimento-aberto")

    pagina.fill("#municipio_natal", "Vitória")
    pagina.get_by_role("button", name="Guardar e continuar depois").click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "depois-de-guardar")

    preencher_campos(pagina)
    pagina.get_by_role("button", name="Enviar requerimento").click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "depois-de-enviar")

    voltar = pagina.get_by_role("link", name="Voltar à convocação")
    if voltar.count():
        voltar.first.click()
        pagina.wait_for_load_state("load")
        diario.registrar(pagina, "convocacao-depois-do-envio")
    pagina.goto(url(tela, "portal:acompanhamento", cenario.pessoa))
    diario.registrar(pagina, "acompanhamento-depois-do-envio")

    # Conferir e atualizar (FR-410): o caminho de volta depois da atualização.
    pagina.goto(url(tela, "portal:requerimento", cenario.pessoa))
    conferir = pagina.get_by_role("link", name="Conferir e atualizar")
    if conferir.count():
        conferir.click()
        pagina.wait_for_load_state("load")
        diario.registrar(pagina, "conferir-e-atualizar")
        pagina.fill("#numero", "31")
        pagina.get_by_role("button", name="Salvar a atualização").click()
        pagina.wait_for_load_state("load")
        diario.registrar(
            pagina,
            "depois-de-atualizar",
            vigente=preencher.vigente_de(cenario.pessoa).status,
            cadeia=list(
                RequerimentoDeMatricula.objects.filter(inscricao=cenario.pessoa)
                .order_by("created_at")
                .values_list("status", flat=True)
            ),
        )
        # Quem sai aqui, achando que "Salvar a atualização" bastou: o que a convocação diz?
        pagina.goto(url(tela, "portal:convocacao", cenario.pessoa))
        diario.registrar(pagina, "convocacao-com-sucessor-em-rascunho")
        pagina.goto(url(tela, "portal:acompanhamento", cenario.pessoa))
        diario.registrar(pagina, "acompanhamento-com-sucessor-em-rascunho")


# --- Cenário E: dispositivos ---------------------------------------------------------------------


@pytest.mark.parametrize("largura", list(VIEWPORTS))
def test_e_dispositivos(tela, api_client, manager_headers, process_payload, candidatos_registrados, largura):
    edital, inscricao = _certame_na_inscricao(api_client, manager_headers, process_payload)
    diario = Diario(f"E-{largura}")
    pagina = tela.candidato(inscricao, viewport=VIEWPORTS[largura])

    pagina.goto(url(tela, "portal:inscricao", inscricao))
    diario.registrar(pagina, "inscricao")
    pagina.get_by_role("link", name="Preencher o requerimento").click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "requerimento")
    caixa = pagina.locator("#aceite").bounding_box()
    rotulo = pagina.locator("#aceite").locator("xpath=..").bounding_box()
    preencher_campos(pagina)
    pagina.get_by_role("button", name="Enviar requerimento").click()
    pagina.wait_for_load_state("load")
    diario.registrar(pagina, "enviado", caixa_do_aceite=caixa, rotulo_do_aceite=rotulo)
