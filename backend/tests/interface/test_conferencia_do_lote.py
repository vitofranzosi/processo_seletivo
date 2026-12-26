"""A conferência do não atendimento em lote, em página própria (216, US2; 211, FR-11518)."""

import re
from datetime import timedelta
from html import unescape

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import DesfechoDaConvocacao
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures.corte import MARCO
from tests.fixtures.jornada_do_convocado import encerrar_o_processo
from tests.interface.conftest import identificar
from tests.interface.test_pagina_da_pessoa_convocada import ler, tres, vencida

__all__ = ["tres"]

pytestmark = pytest.mark.django_db(transaction=True)


def endereco(cenario):
    return reverse("interface:nao-atendimento-dos-vencidos", args=[cenario.edital.id, MARCO])


def campos(pagina):
    painel = pagina.split('class="painel-do-lote"')[1].split("</form>")[0]
    return dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', painel))


def corpo(resposta):
    return re.sub(r"\s+", " ", unescape(resposta.content.decode()))


def test_ler_a_conferencia_nao_grava_nada_nem_na_sessao(client, seletor_ligado, tres):
    """RT-70, FR-12140 a FR-12145."""
    identificar(client, "carlos", ["gestor"])

    with vencida():
        antes = dict(client.session)
        pagina = ler(client, endereco(tres))

    assert not DesfechoDaConvocacao.objects.exists()
    assert dict(client.session) == antes, "nenhum nome fica para depois"
    assert "Registrar o não atendimento de 3 pessoas" in pagina
    for pessoa in tres.pessoas:
        assert pessoa.nome in pagina and pessoa.protocolo in pagina
    assert "Prazo, igual para todas" in pagina and "1 documento" in pagina
    ordem = [
        "Quem entra",
        "Quem será alcançado",
        "O que cada pessoa vai ler",
        "Acrescentar uma frase",
        "Ao confirmar",
        "O GPS só sabe do que foi enviado por ele.",
        "Registrar o não atendimento das 3",
    ]
    posicoes = [pagina.rindex(trecho) for trecho in ordem]
    assert posicoes == sorted(posicoes), "a ordem de leitura do contrato"


def test_confirmar_registra_um_por_pessoa_e_repetir_nao_repete(client, seletor_ligado, tres):
    """FR-12147, FR-12148."""
    identificar(client, "carlos", ["gestor"])

    with vencida():
        confirmar = {**campos(ler(client, endereco(tres))), "etapa": "confirmar"}
        volta = client.post(endereco(tres), confirmar)
        assert DesfechoDaConvocacao.objects.filter(especie=nomes.NAO_ATENDIMENTO).count() == 3
        depois = ler(client, volta["Location"])
        repetida = client.post(endereco(tres), confirmar)

    assert "grupo=decidida" in volta["Location"]
    assert "3 desfechos de não atendimento registrados" in depois
    assert repetida["Location"] == volta["Location"]
    assert DesfechoDaConvocacao.objects.count() == 3


@pytest.mark.parametrize("mudanca", [{"texto_conferido": ""}, {"complemento": "Outra frase."}])
def test_texto_que_nao_foi_conferido_nao_se_confirma(client, seletor_ligado, tres, mudanca):
    """FR-12146: sem o resumo, ou com outro texto, a página volta com o texto de agora."""
    identificar(client, "carlos", ["gestor"])

    with vencida():
        dados = campos(ler(client, endereco(tres)))
        resposta = client.post(endereco(tres), {**dados, **mudanca, "etapa": "confirmar"})

    assert resposta.status_code == 422
    assert "O texto mudou." in corpo(resposta)
    assert not DesfechoDaConvocacao.objects.exists()


def test_atualizar_o_texto_mostra_a_frase_e_ela_vai_ao_desfecho(client, seletor_ligado, tres):
    identificar(client, "carlos", ["gestor"])
    frase = "Dúvidas: selecao@exemplo.test."

    with vencida():
        dados = campos(ler(client, endereco(tres)))
        conferida = client.post(
            endereco(tres), {**dados, "complemento": frase, "etapa": "conferir"}
        )
        assert conferida.status_code == 200 and not DesfechoDaConvocacao.objects.exists()
        pagina = corpo(conferida)
        # As duas camadas do portal (156, FR-6404): a frase, e o fundamento recolhido.
        primeiro, recolhido = [
            p.split("</blockquote>")[0] for p in pagina.split("<blockquote>")[1:]
        ]
        assert primeiro.startswith("Convocação não atendida. O prazo desta convocação terminou em")
        assert frase in recolhido and frase not in primeiro
        client.post(endereco(tres), {**campos(pagina), "complemento": frase, "etapa": "confirmar"})

    assert all(x.fundamento.endswith(frase) for x in DesfechoDaConvocacao.objects.all())
    assert DesfechoDaConvocacao.objects.count() == 3


def test_o_alcance_que_mudou_e_recusado_com_a_relacao_de_agora(client, seletor_ligado, tres):
    """RT-71; 211, FR-11514."""
    identificar(client, "carlos", ["gestor"])

    with vencida():
        dados = campos(ler(client, endereco(tres)))
    d.apresentar(tres.pessoas[0], tres.chamadas[0], d.FICHA)
    with vencida():
        resposta = client.post(endereco(tres), {**dados, "etapa": "confirmar"})
        pagina = corpo(resposta)
        assert resposta.status_code == 409
        assert "mudou desde que a tela foi aberta" in pagina
        assert not DesfechoDaConvocacao.objects.exists()
        assert tres.pessoas[0].protocolo not in pagina
        assert "1 se decide uma a uma</a> (1 enviou algo)" in pagina
        # E o caminho segue dali.
        client.post(endereco(tres), {**campos(pagina), "etapa": "confirmar"})

    assert DesfechoDaConvocacao.objects.count() == 2


def test_processo_encerrado_nao_oferece_o_botao(client, seletor_ligado, tres):
    """FR-12147."""
    identificar(client, "carlos", ["gestor"])
    encerrar_o_processo(tres.edital)

    with vencida():
        resposta = client.get(endereco(tres))

    assert resposta.status_code == 409
    assert "Nada foi registrado." in corpo(resposta)
    assert "painel-do-lote" not in corpo(resposta).split("</head>")[1]


def test_sem_ninguem_no_alcance_volta_a_tela_com_a_razao(client, seletor_ligado, tres):
    identificar(client, "carlos", ["gestor"])

    volta = client.get(endereco(tres))

    assert volta.status_code == 302
    assert "Não há convocação vencida sem nenhum envio" in ler(client, volta["Location"])


def test_quem_nao_conduz_nao_abre(client, seletor_ligado, tres):
    identificar(client, "alba", ["auditor"])

    with vencida():
        assert client.get(endereco(tres)).status_code == 403
        assert client.post(endereco(tres), {"etapa": "confirmar"}).status_code == 403
        quadro = reverse("interface:convocacao", args=[tres.edital.id, MARCO])
        pagina = ler(client, quadro + "?grupo=sem_envio")

    assert endereco(tres) not in pagina
    assert "é ato de quem conduz" in pagina


def test_prazos_diferentes_se_dizem_na_linha(client, seletor_ligado, tres):
    """FR-12143. O vencimento é do ato, e nasce diferente quando as chamadas são de gestos
    diferentes: aqui, muda-se o que a leitura devolve, porque a tabela não se altera."""
    from processo_seletivo.convocacao.application import fluxo

    identificar(client, "carlos", ["gestor"])
    original = fluxo.previa_dos_vencidos

    def com_outro_prazo(**argumentos):
        previa = original(**argumentos)
        previa["linhas"][0]["convocacao"].vencimento -= timedelta(days=2)
        return previa

    with vencida(), pytest.MonkeyPatch.context() as troca:
        troca.setattr(fluxo, "previa_dos_vencidos", com_outro_prazo)
        pagina = ler(client, endereco(tres))

    assert "Prazos diferentes" in pagina
    assert '<th scope="col">Vencimento</th>' in pagina
    assert (timezone.now() + timedelta(days=3)).strftime("%Y") in pagina
