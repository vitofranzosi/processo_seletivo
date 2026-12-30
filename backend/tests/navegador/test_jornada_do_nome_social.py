"""O nome social, de "Seus dados" à conferência do documento, pelas telas (243).

`NAVEGADOR_CAPTURAS=<pasta>` grava os passos.
"""

import re
from datetime import date

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402
from django.utils import timezone  # noqa: E402

from processo_seletivo.identidade.models import CandidateIdentity  # noqa: E402
from tests.fixtures import responsavel as r  # noqa: E402
from tests.fixtures.corte import MARCO  # noqa: E402
from tests.fixtures.nome_social import LIA, conta_de  # noqa: E402
from tests.navegador.test_jornada_do_atendimento import LARGURAS, fx, tela  # noqa: E402, F401
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402
    sem_rolagem_horizontal,
)

pytestmark = pytest.mark.django_db(transaction=True)


def endereco(tela, rota, *args):  # noqa: F811
    return tela.servidor.url + reverse(rota, args=args)


def da_pessoa(cenario, anos):
    """A conta com o cadastro completo: o cenário da convocação grava a inscrição direto."""
    conta = conta_de(cenario.pessoa)
    nascimento = date(timezone.localdate().year - anos, 1, 1)
    CandidateIdentity.objects.filter(pk=conta.pk).update(
        nome_civil=cenario.pessoa.nome_civil,
        cpf_normalizado=cenario.pessoa.cpf_normalizado,
        data_nascimento=nascimento,
    )
    return conta


@pytest.mark.parametrize("largura", [375, 1280])
def test_lia_informa_e_quem_confere_ve_os_dois(tela, fx, largura):  # noqa: F811
    cenario = r.montar(fx, f"nav-lia-{largura}", exige=False, idade=30)
    da_pessoa(cenario, 30)
    civil = cenario.pessoa.nome_civil
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS[largura])
    pagina.goto(endereco(tela, "portal:meus-dados"))
    expect(pagina.get_by_label("Nome social (opcional)")).to_be_visible()
    expect(pagina.get_by_label("Nome do responsável legal")).to_be_hidden()
    pagina.get_by_label("Nome social (opcional)").fill(LIA)
    expect(pagina.get_by_label("Nome do responsável legal")).to_be_hidden()
    pagina.get_by_text("O que muda com o nome social").click()
    expect(pagina.get_by_text("Registro Acadêmico na matrícula")).to_be_visible()
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, f"243-1-seus-dados-{largura}")
    pagina.get_by_role("button", name="Continuar").click()
    expect(pagina.get_by_text("Seus dados foram guardados.")).to_be_visible()

    pagina.goto(endereco(tela, "portal:convocacao", cenario.pessoa.id))
    expect(pagina.locator("main")).to_contain_text(LIA.split()[0])
    expect(pagina.locator("main")).not_to_contain_text(civil)
    tela.capturar(pagina, f"243-2-convocacao-{largura}")

    # No Requerimento em etapas (246), os dois nomes, com o social primeiro e o civil identificado.
    pagina.goto(endereco(tela, "portal:requerimento", cenario.pessoa.id))
    lidos = pagina.locator(".quem-e .lido")
    expect(lidos).to_have_text(
        [
            re.compile(f"Nome social.*{LIA}"),
            re.compile(f"Nome civil.*{civil}"),
            re.compile("CPF"),
            "Alterar dados cadastrais",
        ]
    )
    rotulos = pagina.evaluate(
        """() => [...document.querySelectorAll('.quem-e .lido')].slice(1, 3).map((lido) => {
          const antes = getComputedStyle(lido.querySelector('.valor-do-lido'), '::before').content;
          return lido.querySelector('.nome-do-lido').offsetWidth > 1 || antes !== 'none';
        })"""
    )
    assert rotulos == [True, True], "nenhum nome aparece sem dizer qual é"
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, f"243-6-requerimento-{largura}")

    gestao = tela.gestao("carlos", ["gestor"])
    gestao.goto(
        endereco(
            tela,
            "interface:documentos-da-convocacao",
            cenario.edital.id,
            MARCO,
            cenario.convocacao.id,
        )
    )
    expect(gestao.locator("main")).to_contain_text(f"Nome civil, como no documento: {civil}.")
    tela.capturar(gestao, f"243-3-conferencia-{largura}")
    gestao.goto(endereco(tela, "interface:convocacao", cenario.edital.id, MARCO))
    expect(gestao.locator("main")).to_contain_text(LIA)
    expect(gestao.locator("main")).not_to_contain_text(civil)
    tela.capturar(gestao, f"243-4-quadro-{largura}")


def test_teo_tem_dezesseis_anos(tela, fx):  # noqa: F811
    cenario = r.montar(fx, "nav-teo", exige=False, idade=16)
    conta = da_pessoa(cenario, 16)
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS[375])
    pagina.goto(endereco(tela, "portal:meus-dados"))
    responsavel = pagina.get_by_label("Nome do responsável legal")
    expect(responsavel).to_be_hidden()
    pagina.get_by_label("Nome social (opcional)").fill("Téo Prado")
    expect(responsavel).to_be_visible()
    pagina.get_by_role("button", name="Continuar").click()
    expect(pagina.get_by_text("Informe o nome do seu responsável legal.")).to_be_visible()
    expect(responsavel).to_be_focused()
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, "243-5-menor")
    responsavel.fill("Helena Prado Nunes")
    pagina.get_by_label("Declaro que faço este pedido com o meu responsável legal.").check()
    pagina.get_by_role("button", name="Continuar").click()
    expect(pagina.get_by_text("Seus dados foram guardados.")).to_be_visible()
    conta.refresh_from_db()
    assert conta.nome == "Téo Prado"
