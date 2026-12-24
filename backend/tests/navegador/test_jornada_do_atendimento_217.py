"""O Edital diz como se atende: a página, a etapa Perfis e o recebimento, sem script (217, UX-3605).

`NAVEGADOR_CAPTURAS=<pasta>` grava as telas, para comparar com os protótipos.
"""

import os
from pathlib import Path

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402

from processo_seletivo.convocacao.application.recebimento import (  # noqa: E402
    registrar_recebimento,
)
from tests.fixtures import documentos_da_convocacao as d  # noqa: E402
from tests.fixtures import forma_de_atender as a  # noqa: E402
from tests.fixtures.corte import MARCO  # noqa: E402
from tests.navegador.test_jornada_do_atendimento import (  # noqa: E402, F401
    LARGURAS,
    fx,
    tela,
)
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402
    sem_rolagem_horizontal,
)

pytestmark = pytest.mark.django_db(transaction=True)
FALTOU = "Trouxe só a primeira página."


def montar(fx, caso):  # noqa: F811
    aluno = d.documentos_do_aluno()
    if caso == "nada":
        return a.montar(fx, a.Declaracao(a.NADA), prefixo="nav-nada")
    if caso == "outro-canal":
        local = "https://suap.ifes.edu.br/matricula"
        return a.montar(
            fx, a.do_balcao(forma=a.OUTRO_CANAL, local=local), prefixo="nav-oc", documentos=aluno
        )
    cenario = a.montar(
        fx,
        a.do_balcao(),
        prefixo=f"nav-{caso}",
        documentos=aluno,
        requerimento=caso == "com-requerimento",
    )
    if caso in ("recebida", "a-levar"):
        historico = d.item(cenario.convocacao, d.HISTORICO).id
        registrar_recebimento(
            actor=fx.gestor,
            convocacao_id=cenario.convocacao.id,
            faltaram={historico: FALTOU} if caso == "a-levar" else {},
            idempotency_key="nav",
            correlation_id="nav",
        )
    return cenario


def guardar(pagina, nome):
    if saida := os.getenv("NAVEGADOR_CAPTURAS"):
        Path(saida).mkdir(parents=True, exist_ok=True)
        pagina.screenshot(path=str(Path(saida) / f"217-{nome}.png"), full_page=True)


@pytest.mark.parametrize(
    "caso, titulo",
    [
        ("presencial", "Entregar os documentos pessoalmente"),
        ("com-requerimento", "Preencher e enviar o Requerimento de Matrícula"),
        ("outro-canal", "Atender por outro canal"),
        ("nada", "Você não precisa fazer nada"),
        ("recebida", "Aguardar o resultado"),
        ("a-levar", "Levar o que falta"),
    ],
)
def test_a_pagina_nas_quatro_larguras(tela, fx, caso, titulo):  # noqa: F811
    cenario = montar(fx, caso)
    for largura, medida in LARGURAS.items():
        pagina = tela.candidato(cenario.pessoa, viewport=medida, java_script_enabled=False)
        pagina.goto(tela.servidor.url + reverse("portal:convocacao", args=[cenario.pessoa.id]))
        expect(pagina.locator("#o-que-fazer-titulo")).to_have_text(titulo)
        assert pagina.locator("input[type=file]").count() == 0
        larguras = pagina.locator("html").evaluate("e => [e.scrollWidth, e.clientWidth]")
        assert larguras[0] <= larguras[1], (caso, largura, larguras)
        caixa = pagina.locator("#o-que-fazer-titulo").bounding_box()
        if largura >= 375:  # em 320 × 568, o título mais longo passa sete pixels da dobra
            assert caixa["y"] + caixa["height"] <= medida["height"], (caso, largura, caixa)
        if largura in (375, 1280):
            guardar(pagina, f"{caso}-{largura}")


def test_a_lista_do_que_levar_se_alcanca_pelo_teclado(tela, fx):  # noqa: F811
    cenario = montar(fx, "presencial")
    pagina = tela.candidato(cenario.pessoa)
    pagina.goto(tela.servidor.url + reverse("portal:convocacao", args=[cenario.pessoa.id]))
    pagina.get_by_role("link", name="Ver o que levar").press("Enter")
    expect(pagina.locator("#o-que-levar")).to_be_focused()


def test_registrar_o_recebimento_em_dois_cliques_e_o_motivo_so_aparece_quando_falta(
    tela,  # noqa: F811
    fx,  # noqa: F811
):
    """SC-5810, UX-3603."""
    cenario = montar(fx, "presencial")
    pagina = tela.gestao("carlos", ["gestor"])
    pagina.goto(
        tela.servidor.url
        + reverse(
            "interface:convocacao-da-pessoa",
            args=[cenario.edital.id, MARCO, cenario.convocacao.id],
        )
    )
    atos = pagina.locator(f"#convocacao-{cenario.convocacao.id}")
    atos.locator("summary", has_text="Registrar recebimento").click()
    motivo = atos.locator(f"#motivo-{d.item(cenario.convocacao, d.HISTORICO).id}")
    expect(motivo).to_be_hidden()
    marca = atos.get_by_label("Histórico escolar do ensino médio")
    marca.uncheck()
    expect(motivo).to_be_visible()
    guardar(pagina, "recebimento-1280")
    marca.check()
    expect(motivo).to_be_hidden()
    sem_rolagem_horizontal(pagina)
    atos.get_by_role("button", name="Registrar recebimento").click()
    expect(pagina.get_by_text("Nada ficou pendente.")).to_be_visible()


#: Os endereços que os modelos do GPS trazem nas instruções: sem espaço, mais largos que o celular.
ENDERECO = (
    "https://servicos.receita.fazenda.gov.br/Servicos/CPF/ConsultaSituacao/ConsultaPublica.asp"
)


@pytest.mark.parametrize("forma", [a.PESSOALMENTE, a.PELO_PORTAL])
def test_endereco_longo_na_instrucao_nao_rola_a_pagina(tela, fx, forma):  # noqa: F811
    """A instrução vem do Edital: um link sem espaço alargava a lista a 674 px numa tela de 375."""
    documentos = d.documentos_do_aluno()
    curta, longa = documentos[1], documentos[2]
    curta["instructions"] = f"Comprovante obtido em {ENDERECO}"
    longa["instructions"] = f"Todas as páginas, em arquivo único, conforme {ENDERECO}. " * 2
    cenario = a.montar(fx, a.do_balcao(forma=forma), prefixo="nav-link", documentos=documentos)
    for largura, medida in LARGURAS.items():
        pagina = tela.candidato(cenario.pessoa, viewport=medida)
        pagina.goto(tela.servidor.url + reverse("portal:convocacao", args=[cenario.pessoa.id]))
        pagina.locator("details").evaluate_all("todos => todos.forEach(e => e.open = true)")
        expect(pagina.locator(".instrucao", has_text=ENDERECO)).to_have_count(2)
        larguras = pagina.locator("html").evaluate("e => [e.scrollWidth, e.clientWidth]")
        assert larguras[0] <= larguras[1], (forma, largura, larguras)
        if largura == 375:
            guardar(pagina, f"endereco-longo-{forma}-{largura}")
