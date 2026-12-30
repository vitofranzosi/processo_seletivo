"""O Requerimento não perde resposta e não sobrescreve sem avisar, no navegador (246).

São os defeitos que só existem entre a página e o servidor: a conexão que cai no meio, a sessão que
acaba com a tela aberta, a segunda janela, o Voltar e o Atualizar do navegador, o toque duplo. As
regras do servidor estão em `interface/test_requerimento_em_partes.py`.
"""

import re

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.contrib.sessions.models import Session  # noqa: E402
from django.urls import reverse  # noqa: E402

from processo_seletivo.auditoria.models import RegistroAuditoria  # noqa: E402
from processo_seletivo.requerimentos.application import exigencia  # noqa: E402
from processo_seletivo.requerimentos.domain import nomes  # noqa: E402
from tests.fixtures import jornada_do_convocado as jornada  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP  # noqa: E402
from tests.navegador.test_jornada_do_requerimento import (  # noqa: E402
    CAMPOS,
    CONFERENCIA,
    percorrer,
    preencher,
    tela,  # noqa: F401
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def pessoa(gestor, api_client, manager_headers, process_payload):
    fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)
    return jornada.montar("B", fx).pessoa


@pytest.fixture
def pagina(tela, pessoa):  # noqa: F811
    aberta = tela.candidato(pessoa, viewport=DESKTOP)
    aberta.goto(aqui(tela, pessoa))
    return aberta


def aqui(tela, pessoa, parte=""):  # noqa: F811
    destino = tela.servidor.url + reverse("portal:requerimento", args=[pessoa.id])
    return f"{destino}?parte={parte}" if parte else destino


def continuar(pagina):
    pagina.locator("[name=continuar]").click()


def titulo(pagina, texto):
    expect(pagina.locator("#titulo-da-parte")).to_have_text(texto)


def recado(pagina):
    return pagina.locator("#recado-do-salvamento")


def gravado(pessoa):
    return exigencia.vigente_de(pessoa)


class TestAConexaoQueCai:
    """FR-14816."""

    def test_sem_internet_as_respostas_ficam_e_tentar_de_novo_grava(self, pagina, pessoa, tela):  # noqa: F811
        preencher(pagina, CAMPOS)
        pagina.context.set_offline(True)
        continuar(pagina)

        expect(recado(pagina)).to_contain_text("Não conseguimos salvar.")
        expect(recado(pagina)).to_contain_text("toque de novo em “Continuar”")
        expect(pagina.locator("#nome_da_mae")).to_have_value(CAMPOS["nome_da_mae"])
        assert gravado(pessoa).nome_da_mae == ""
        tela.capturar(pagina, "sem-internet")

        pagina.context.set_offline(False)
        continuar(pagina)
        titulo(pagina, "Contato e endereço")
        assert gravado(pessoa).nome_da_mae == CAMPOS["nome_da_mae"]

    def test_a_pagina_de_erro_nao_toma_o_lugar_das_respostas(self, pagina):
        preencher(pagina, CAMPOS)
        fora = {"status": 502, "content_type": "text/html", "body": "<h1>Bad gateway</h1>"}
        pagina.route("**/requerimento*", lambda rota: rota.fulfill(**fora))
        continuar(pagina)
        expect(recado(pagina)).to_contain_text("Não conseguimos salvar.")
        titulo(pagina, "Dados pessoais")

    def test_a_resposta_que_se_perdeu_nao_vira_conflito(self, pagina, pessoa):
        """Gravou, e a página não soube. O segundo toque segue, sem acusar outra janela."""
        preencher(pagina, CAMPOS)
        perdidas = []

        def gravar_e_perder(rota):
            if rota.request.method == "POST" and not perdidas:
                perdidas.append(rota.fetch().status)
                rota.abort()
            else:
                rota.continue_()

        pagina.route("**/requerimento*", gravar_e_perder)
        continuar(pagina)
        expect(recado(pagina)).to_contain_text("Não conseguimos salvar.")
        assert perdidas == [200] and gravado(pessoa).nome_da_mae == CAMPOS["nome_da_mae"]
        continuar(pagina)
        titulo(pagina, "Contato e endereço")

    def test_o_envio_que_se_perdeu_e_um_envio_so(self, pagina, pessoa):
        """FR-14812."""
        percorrer(pagina, CAMPOS)
        pagina.locator("#aceite").check()
        perdidas = []

        def enviar_e_perder(rota):
            if rota.request.method == "POST" and not perdidas:
                perdidas.append(rota.fetch().status)
                rota.abort()
            else:
                rota.continue_()

        pagina.route("**/requerimento*", enviar_e_perder)
        pagina.get_by_role("button", name="Enviar requerimento").click()
        expect(recado(pagina)).to_contain_text("Não conseguimos confirmar o envio.")
        pagina.get_by_role("button", name="Enviar requerimento").click()
        expect(pagina).to_have_url(re.compile(r"/convocacao$"))
        assert RegistroAuditoria.objects.filter(operation=nomes.OPERACAO_ENVIO).count() == 1


class TestASessaoQueAcaba:
    """FR-14811."""

    def test_entra_de_novo_noutra_janela_e_nada_se_perde(self, pagina, pessoa, tela):  # noqa: F811
        preencher(pagina, CAMPOS)
        Session.objects.all().delete()
        continuar(pagina)

        expect(recado(pagina)).to_contain_text("Seu acesso terminou, e isto ainda não foi salvo.")
        expect(pagina.locator("#nome_da_mae")).to_have_value(CAMPOS["nome_da_mae"])
        tela.capturar(pagina, "sessao-expirada")
        with pagina.context.expect_page() as nova:
            pagina.get_by_role("link", name="Entrar de novo, em outra janela").click()
        expect(nova.value.get_by_label("Seu e-mail")).to_be_visible()

        # Entrou: a sessão é outra, e o cookie é do mesmo navegador.
        outra = tela.candidato(pessoa)
        pagina.context.add_cookies(outra.context.cookies())
        continuar(pagina)
        titulo(pagina, "Contato e endereço")
        assert gravado(pessoa).nome_da_mae == CAMPOS["nome_da_mae"]


class TestDuasJanelas:
    """FR-14810."""

    @pytest.fixture
    def conflito(self, pagina, pessoa, tela):  # noqa: F811
        segunda = pagina.context.new_page()
        segunda.goto(aqui(tela, pessoa))
        segunda.locator("#nome_da_mae").fill("Escrito na segunda")
        segunda.get_by_role("button", name="Salvar e sair").click()
        expect(segunda).to_have_url(re.compile(r"/convocacao$"))

        preencher(pagina, {**CAMPOS, "nome_da_mae": "Escrito na primeira"})
        continuar(pagina)
        expect(recado(pagina)).to_contain_text("O requerimento mudou em outra janela")
        assert gravado(pessoa).nome_da_mae == "Escrito na segunda"
        tela.capturar(pagina, "duas-janelas")
        return pagina

    def test_a_pessoa_escolhe_o_que_esta_na_tela(self, conflito, pessoa):
        conflito.get_by_role("button", name="Valer o que está nesta tela").click()
        titulo(conflito, "Contato e endereço")
        assert gravado(pessoa).nome_da_mae == "Escrito na primeira"

    def test_ou_o_que_esta_salvo(self, conflito, pessoa):
        conflito.get_by_role("button", name="Ver o que está salvo").click()
        expect(conflito.locator("#nome_da_mae")).to_have_value("Escrito na segunda")
        expect(recado(conflito)).to_be_hidden()


def test_o_que_outra_janela_ja_enviou_nao_parece_falta_de_internet(pagina, pessoa, tela):  # noqa: F811
    percorrer(pagina, CAMPOS)
    antiga = pagina.context.new_page()
    antiga.goto(aqui(tela, pessoa, "renda"))
    pagina.locator("#aceite").check()
    pagina.get_by_role("button", name="Enviar requerimento").click()
    expect(pagina).to_have_url(re.compile(r"/convocacao$"))

    continuar(antiga)
    expect(recado(antiga)).to_contain_text("já foi enviado em outra janela")
    antiga.get_by_role("button", name="Ver o requerimento").click()
    expect(antiga.get_by_role("heading", name="O que você enviou")).to_be_visible()


class TestOsBotoesDoNavegador:
    def test_voltar_e_atualizar_mostram_o_que_esta_salvo(self, pagina, pessoa):
        """FR-14802: e corrigir depois de voltar não acusa conflito com a própria pessoa."""
        preencher(pagina, CAMPOS)
        continuar(pagina)
        titulo(pagina, "Contato e endereço")

        pagina.go_back()
        titulo(pagina, "Dados pessoais")
        expect(pagina.locator("#nome_da_mae")).to_have_value(CAMPOS["nome_da_mae"])
        pagina.locator("#nome_da_mae").fill("Corrigido")
        continuar(pagina)
        titulo(pagina, "Contato e endereço")
        assert gravado(pessoa).nome_da_mae == "Corrigido"

        pagina.reload()
        titulo(pagina, "Contato e endereço")

    @pytest.mark.parametrize("mexeu", [True, False])
    def test_sair_com_resposta_por_salvar_pede_confirmacao(self, pagina, mexeu):
        """FR-14805: só quando há o que perder."""
        perguntas = []

        def responder(dialogo):
            perguntas.append(dialogo.type)
            dialogo.accept()

        pagina.on("dialog", responder)
        pagina.locator("#nome_da_mae").click()
        if mexeu:
            pagina.keyboard.type("Maria")
        pagina.get_by_role("link", name="← Voltar à convocação").click()
        expect(pagina).to_have_url(re.compile(r"/convocacao$"))
        assert perguntas == (["beforeunload"] if mexeu else [])

    def test_o_toque_duplo_grava_uma_vez(self, pagina, pessoa):
        pedidos = []
        pagina.on("request", lambda r: pedidos.append(r) if r.method == "POST" else None)
        preencher(pagina, CAMPOS)
        pagina.get_by_role("button", name="Continuar").dblclick()
        titulo(pagina, "Contato e endereço")
        assert len(pedidos) == 1


# As linhas de campos em que algum controle ficou mais baixo que o vizinho.
DESALINHADAS = """() => {
  const linhas = {};
  document.querySelectorAll('.campos-do-passo .campo').forEach((c) => {
    const topo = c.getBoundingClientRect().top;
    const controle = c.querySelector('input:not([type=radio]), select, .opcoes-em-linha');
    if (!c.offsetWidth) return;
    const chave = Math.round(topo);
    (linhas[chave] ||= []).push([c.innerText, Math.round(controle.getBoundingClientRect().top)]);
  });
  return Object.values(linhas).filter((l) => new Set(l.map((x) => x[1])).size > 1);
}"""


class TestOPreenchimento:
    def test_a_data_que_nao_existe_se_explica_no_campo(self, pagina, pessoa):
        """FR-14806: a frase embaixo do campo, ligada a ele, e nada do que se digitou some."""
        preencher(pagina, {**CAMPOS, "data_de_nascimento": "31/02/1990"})
        continuar(pagina)
        campo = pagina.locator("#data_de_nascimento")
        expect(campo).to_have_accessible_description(re.compile("Confira a data de nascimento"))
        expect(campo).to_be_focused()
        expect(campo).to_have_value("31/02/1990")
        expect(pagina.locator("#nome_da_mae")).to_have_value(CAMPOS["nome_da_mae"])
        assert gravado(pessoa).nome_da_mae == ""

        campo.fill("14/03/1990")
        expect(pagina.locator(".recusa")).to_have_count(0)
        expect(campo).to_have_accessible_description("")
        continuar(pagina)
        titulo(pagina, "Contato e endereço")

    def test_o_cep_traz_o_endereco_e_leva_ao_numero(self, pagina, pessoa, tela):  # noqa: F811
        """FR-14809: digitar o oitavo número basta."""
        pagina.goto(aqui(tela, pessoa, "contato"))
        titulo(pagina, "Contato e endereço")
        expect(pagina.locator("#logradouro")).to_be_hidden()
        pagina.locator("#cep").press_sequentially("29040-860")
        expect(pagina.locator("#logradouro")).to_have_value("Rua Barão de Mauá")
        expect(pagina.locator("#numero")).to_be_focused()

    def test_o_atendimento_aparece_e_some_com_a_caixa(self, pagina, pessoa, tela):  # noqa: F811
        pagina.goto(aqui(tela, pessoa, "renda"))
        texto = pagina.locator("#necessidade_especifica")
        expect(texto).to_be_hidden()
        pagina.get_by_label("Preciso de atendimento específico durante o curso").check()
        expect(texto).to_be_visible()
        continuar(pagina)
        expect(pagina.get_by_text("Conte do que você precisa, ou desmarque")).to_be_visible()
        assert gravado(pessoa).renda_por_pessoa_faixa == "", "marcada e em branco, nada seguiu"

    @pytest.mark.parametrize("largura", [320, 820, 1093, 1366, 1920])
    def test_as_linhas_fecham_na_margem_do_painel(self, tela, pessoa, largura):  # noqa: F811
        """UX-4170, UX-4173, UX-4174: a sobra à direita não volta, e nada rola para o lado."""
        medir = """() => {
          const caixa = document.querySelector('.respostas-do-assunto').getBoundingClientRect();
          const linhas = {};
          document.querySelectorAll('.campos-do-passo :is(.campo, .lido)').forEach((c) => {
            const b = c.getBoundingClientRect();
            if (b.width) (linhas[Math.round(b.top)] ||= []).push(b.right);
          });
          return {fim: caixa.right, linhas: Object.values(linhas).map((l) => Math.max(...l)),
                  sobra: document.documentElement.scrollWidth - innerWidth};
        }"""
        pagina = tela.candidato(pessoa, viewport={"width": largura, "height": 800})
        pagina.goto(aqui(tela, pessoa))
        lido = pagina.evaluate(medir)
        assert lido["sobra"] <= 0
        assert max(lido["linhas"]) <= lido["fim"] + 1, "nenhum campo sai do painel"
        # Com "Falta" em todos os rótulos, os campos de uma linha continuam na mesma altura.
        continuar(pagina)
        expect(pagina.locator(".faltam")).to_be_visible()
        pagina.locator(".documentos-recolhidos > summary").click()
        assert pagina.evaluate(DESALINHADAS) == []
        # E com a letra larga, que quebra o rótulo em duas linhas: a fonte é a do aparelho, e este é
        # o espaçamento que a WCAG (1.4.12) manda a página aguentar.
        pagina.evaluate("document.body.style.letterSpacing = '.12em'")
        assert pagina.evaluate(DESALINHADAS) == []
        fechadas = [fim for fim in lido["linhas"] if abs(fim - lido["fim"]) <= 1]
        assert len(fechadas) >= 3, lido

    def test_so_com_o_teclado(self, pagina, pessoa, tela):  # noqa: F811
        """Sem rato: Tab, setas, Espaço e Enter, do primeiro campo à confirmação."""
        teclas = pagina.keyboard

        def ir(nome, voltas=30):
            for _ in range(voltas):
                if pagina.evaluate("document.activeElement.id") == nome:
                    return
                teclas.press("Tab")
            raise AssertionError(f"o Tab não chegou em {nome}")

        def acionar(rotulo):
            for _ in range(30):
                if pagina.evaluate("document.activeElement.textContent.trim()") == rotulo:
                    teclas.press("Enter")
                    return
                teclas.press("Tab")
            raise AssertionError(f"o Tab não chegou em {rotulo}")

        ir("data_de_nascimento")
        teclas.type("14031990")
        # Letras sem acento: o Playwright não *tecla* "ó", insere-o — e no último campo de texto.
        for nome, texto in (
            ("nacionalidade", "Brasileira"),
            ("uf_natal", "Esp"),
            ("municipio_natal", "Vit"),
        ):
            # A cidade abre com a lista, buscada quando a pessoa chega ao estado.
            expect(pagina.locator(f"#{nome}")).to_be_enabled()
            ir(nome)
            teclas.type(texto)
        ir("sexo")
        teclas.press("Space")
        ir("estado_civil")
        teclas.type("Solteiro")
        ir("cor_raca")
        teclas.type("Parda")
        acionar("Continuar")
        titulo(pagina, "Contato e endereço")
        ir("telefone_celular")
        teclas.type("27999990000")
        ir("cep")
        teclas.type("29040860")
        expect(pagina.locator("#numero")).to_be_focused()
        teclas.type("30")
        acionar("Continuar")
        titulo(pagina, "Renda e atendimento")
        ir("renda_por_pessoa_faixa")
        # Opções à vista: as setas andam entre elas, e a de agora se marca (UX-4176).
        teclas.press("ArrowDown")
        expect(pagina.get_by_label("De meio a 1 salário mínimo")).to_be_checked()
        acionar("Conferir respostas")
        titulo(pagina, CONFERENCIA)
        ir("aceite")
        teclas.press("Space")
        acionar("Enviar requerimento")
        expect(pagina).to_have_url(re.compile(r"/convocacao$"))
        assert gravado(pessoa).status == nomes.ENVIADO

    def test_sem_script_a_pessoa_conclui(self, tela, pessoa):  # noqa: F811
        """O script só acrescenta: sem ele, os campos estão à vista e os botões enviam a página."""
        pagina = tela.candidato(pessoa, viewport=CELULAR, java_script_enabled=False)
        pagina.goto(aqui(tela, pessoa))
        percorrer(pagina, CAMPOS, sem_script=True)
        pagina.locator("#aceite").check()
        pagina.get_by_role("button", name="Enviar requerimento").click()
        expect(pagina).to_have_url(re.compile(r"/convocacao$"))
        assert gravado(pessoa).status == nomes.ENVIADO
