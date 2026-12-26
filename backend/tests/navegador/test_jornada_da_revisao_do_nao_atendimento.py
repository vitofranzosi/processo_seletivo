"""Do não atendimento registrado por engano à revisão, num navegador de verdade (212, SC-5400).

O caminho inteiro da comissão: registrar, chamar a próxima, descobrir o engano, ler as duas pessoas
na conferência, tornar o registro sem efeito com a ciência e ver o excesso nas telas. E a pessoa lê
o que mudou. A 1280 e a 375 px, sem rolagem horizontal e sem violação da CSP.

`NAVEGADOR_CAPTURAS=<pasta>` grava cada tela.
"""

import os
from pathlib import Path

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402

from processo_seletivo.convocacao.domain import nomes  # noqa: E402
from processo_seletivo.convocacao.models import (  # noqa: E402
    Convocacao,
    RevisaoDoNaoAtendimento,
)
from tests.fixtures.atendimento import endereco_da_pessoa  # noqa: E402
from tests.fixtures.candidato import identificar as identificar_candidato  # noqa: E402
from tests.fixtures.duas_listas import montar_duas_listas  # noqa: E402
from tests.fixtures.renuncia import identidade_de  # noqa: E402
from tests.fixtures.revisao import MOTIVO  # noqa: E402
from tests.fixtures.sorteio import LISTA_PPI, MARCO  # noqa: E402
from tests.navegador.test_jornada_da_renuncia import (  # noqa: E402
    _cabe_na_largura,
    _da_comissao,
    _pagina,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def curso(settings, gestor, api_client, manager_headers, process_payload):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    montado = montar_duas_listas(
        gestor, api_client, manager_headers, process_payload, prefixo="212n"
    )
    montado.publicar(montado.chamar(LISTA_PPI, montado.pessoa, chave="212n-chama"))
    return montado


def _capturar(pagina, rotulo):
    pasta = os.getenv("NAVEGADOR_CAPTURAS")
    if pasta:
        destino = Path(pasta) / f"212-{rotulo}.png"
        destino.parent.mkdir(parents=True, exist_ok=True)
        pagina.screenshot(path=str(destino), full_page=True)


@pytest.mark.parametrize("largura", [1280, 375])
def test_do_registro_a_revisao_e_a_nova_conta(navegador, live_server, curso, largura):
    convocacao = Convocacao.objects.get(inscricao_id=curso.pessoa)
    da_pessoa = live_server.url + endereco_da_pessoa(convocacao)
    comissao = _da_comissao(navegador, live_server, largura=largura)

    def ver(rotulo):
        _cabe_na_largura(comissao)
        assert comissao.evaluate("window.__violacoes") == []
        _capturar(comissao, f"{largura}-{rotulo}")

    # O registro, pela tela.
    comissao.goto(da_pessoa)
    comissao.get_by_text("Registrar desfecho").first.click()
    comissao.get_by_label("O que aconteceu").select_option(nomes.NAO_ATENDIMENTO)
    comissao.get_by_label("Fundamento", exact=True).fill("O prazo terminou sem resposta.")
    comissao.get_by_role("button", name="Registrar desfecho").click()
    conferencia = comissao.locator("#conferir-o-texto")
    conferencia.get_by_role("checkbox").first.check()
    conferencia.get_by_role("button", name="Registrar desfecho").click()
    expect(comissao.get_by_text("1 a ocupar")).to_be_visible()
    expect(comissao.get_by_text("Tornar sem efeito o não atendimento")).to_be_visible()
    ver("1-ausente")

    # A próxima é chamada para a vaga, e só depois o engano aparece.
    proxima = next(i for i in curso.fila(LISTA_PPI) if i != curso.pessoa)
    ato = curso.chamar(LISTA_PPI, proxima, chave="212n-proxima", justifica_precedencia=True)
    outra = Convocacao.objects.get(id=ato["id"]).inscricao
    comissao.goto(da_pessoa)
    comissao.get_by_text("Tornar sem efeito o não atendimento").click()
    comissao.get_by_label("Por que o registro não vale").select_option("ERRO")
    comissao.get_by_label("Motivo da decisão").fill(MOTIVO)
    ver("2-formulario")
    comissao.get_by_role("button", name="Conferir a decisão").click()

    expect(conferencia).to_contain_text(f"{outra.nome} · {outra.protocolo}, convocada em")
    expect(conferencia).to_contain_text("2 pessoas para 1 vaga")
    ver("3-conferencia")
    confirmar = conferencia.get_by_role("button", name="Tornar sem efeito")
    # Sem a ciência, o navegador nem envia.
    confirmar.click()
    assert not RevisaoDoNaoAtendimento.objects.exists()
    conferencia.get_by_role("checkbox").check()
    confirmar.click()

    expect(comissao.get_by_text("Esta lista ficou com 2 pessoas para 1 vaga.")).to_be_visible()
    expect(comissao.get_by_text("Não atendimento tornado sem efeito.").last).to_be_visible()
    ver("4-reaberta")
    comissao.goto(
        live_server.url
        + reverse("interface:convocacao", args=[curso.edital.id, MARCO])
        + f"?lista={LISTA_PPI}"
    )
    expect(comissao.get_by_text("1 pessoa a mais do que as vagas desta lista")).to_be_visible()
    ver("5-recorte")

    # As duas aceitas: a ocupação diz a diferença que o "0 a ocupar" esconderia.
    for indice, alvo in enumerate((ato["id"], convocacao.id)):
        curso.desfechar(alvo, nomes.ACEITE, chave=f"212n-aceite-{indice}")
    comissao.goto(live_server.url + reverse("interface:ocupacao", args=[curso.edital.id, MARCO]))
    expect(comissao.get_by_text("Esta lista tem 1 pessoa além das vagas dela.")).to_be_visible()
    ver("6-ocupacao")
    comissao.goto(
        live_server.url
        + reverse("interface:convocacao-historico", args=[curso.edital.id, MARCO])
        + f"?lista={LISTA_PPI}"
    )
    expect(comissao.get_by_role("heading", name="Não atendimentos revistos")).to_be_visible()
    ver("7-historico")


@pytest.mark.parametrize("largura", [1280, 375])
def test_a_pessoa_le_o_que_mudou(navegador, live_server, curso, largura):
    from tests.fixtures.revisao import rever

    convocacao = Convocacao.objects.get(inscricao_id=curso.pessoa)
    curso.desfechar(convocacao.id, nomes.NAO_ATENDIMENTO, chave="212n-x", outros_canais=True)
    portal = _pagina(
        navegador,
        live_server,
        lambda cliente: identificar_candidato(cliente, identidade_de(curso.pessoa)),
        largura=largura,
    )
    destino = live_server.url + reverse("portal:convocacao", args=[curso.pessoa])
    portal.goto(destino)
    expect(portal.get_by_text("sem que ela fosse atendida").first).to_be_visible()
    _capturar(portal, f"{largura}-portal-antes")

    rever(curso.gestor, convocacao.desfechos.get())
    portal.goto(destino)

    aviso = portal.get_by_text("foi tornado sem efeito em")
    expect(aviso).to_contain_text("A comissão vai analisar a sua convocação")
    portal.get_by_text("Motivo da revisão").click()
    expect(portal.get_by_text(MOTIVO)).to_be_visible()
    _cabe_na_largura(portal)
    assert portal.evaluate("window.__violacoes") == []
    _capturar(portal, f"{largura}-portal-depois")
