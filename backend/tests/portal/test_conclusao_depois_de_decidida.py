"""Quem volta à conclusão depois que a seleção andou não lê o que já não vale (282, FR-18703).

O link da mensagem de confirmação leva a esta página por meses. Cada caso usa a montagem da
entrega que decidiu a situação.
"""

import re
from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.coincidencias.application import decisao
from processo_seletivo.coincidencias.models import ConclusaoDaIdentidade
from processo_seletivo.processos.models import Edital
from tests.builders.coincidencias import acrescentar_inscricao, conclusao_da_outra
from tests.conftest import ator_institucional
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.candidato import MARIA, identificar
from tests.fixtures.comissao import inscrever
from tests.fixtures.divulgacao import entrar_como_titular
from tests.fixtures.renuncia import identidade_de, renunciar
from tests.portal.test_degrau_do_passo import _montar, antes  # noqa: F401
from tests.portal.test_renuncia_no_portal import cenario  # noqa: F401

pytestmark = pytest.mark.django_db(transaction=True)
GENERICA = "Enviar a inscrição não garante a vaga."


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


def o_que_se_ve(client, inscricao_id):
    """O texto da página acima da prova recolhida."""
    resposta = client.get(reverse("portal:comprovante", args=[inscricao_id]))
    assert resposta.status_code == 200
    topo = resposta.content.decode().split('<details class="comprovante-completo"')[0]
    return " ".join(re.sub(r"<[^>]+>", " ", topo).split())


def test_a_convocacao_aberta_aparece_e_some_com_a_renuncia(client, cenario):  # noqa: F811
    identificar(client, identidade_de(cenario.pessoa))
    assert "Há uma convocação aberta para você." in o_que_se_ve(client, cenario.pessoa)

    renunciar(cenario.pessoa)

    depois = o_que_se_ve(client, cenario.pessoa)
    assert "convocação aberta" not in depois and GENERICA not in depois
    assert "Ver a situação da sua inscrição" in depois


def test_a_vaga_confirmada_nao_le_que_enviar_nao_garante(
    client, fx, seletor_ligado, raiz_de_arquivos
):
    pessoa = jornada.montar("I1", fx).pessoa
    entrar_como_titular(client, pessoa)

    topo = o_que_se_ve(client, pessoa.pk)

    assert GENERICA not in topo and "Próxima data" not in topo
    assert "A seleção já andou depois do seu envio. Ver a situação da sua inscrição" in topo


def test_a_que_perdeu_o_efeito_nao_diz_em_destaque_que_foi_enviada(client, caso_de_cpf_da_maria):
    caso = caso_de_cpf_da_maria
    segunda = acrescentar_inscricao(caso, subject="cand:segunda-identidade")
    ator = ator_institucional("presidente", "comissao:gerir")
    conclusoes = {
        inscricao.identity_subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": (
                ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.COMPATIVEL
            ),
        }
        for inscricao in (caso.inscricao, segunda)
    } | conclusao_da_outra(caso)
    decisao.confirmar(
        ator=ator,
        caso=caso.caso,
        previa=decisao.preparar(ator=ator, caso=caso.caso, conclusoes=conclusoes),
        fundamentacao="Conferidas pela comissão.",
    )
    identificar(client, MARIA)

    topo = o_que_se_ve(client, caso.inscricao.pk)

    assert "Inscrição sem efeito Esta inscrição não vale para a seleção." in topo
    assert "Sua inscrição foi enviada" not in topo and "O que acontece agora" not in topo
    assert "Baixar o comprovante do envio em PDF" in topo


def test_o_passo_que_falta_vem_com_o_nome_da_etapa(client, antes, seletor_ligado):  # noqa: F811
    alcancada = antes["inscricoes"][0]
    entrar_como_titular(client, alcancada)
    topo = o_que_se_ve(client, alcancada.pk)
    assert "Nada mais a fazer por enquanto. Mais adiante, você terá um passo a cumprir:" in topo
    assert "Ver quando e como" in topo and "Falta um passo seu" not in topo and ".." not in topo

    (so_na_ampla,) = inscrever(antes["edital"], 1, primeiro=90, perfil=antes["perfil"])
    entrar_como_titular(client, so_na_ampla)
    assert GENERICA in o_que_se_ve(client, so_na_ampla.pk)


def test_o_passo_em_curso_diz_que_falta(
    client, gestor, api_client, manager_headers, seletor_ligado
):
    agora = timezone.now()
    em_curso = _montar(
        gestor,
        api_client,
        manager_headers,
        seed=6803,
        inicio=agora - timedelta(days=1),
        fim=agora + timedelta(days=3),
    )
    alcancada = em_curso["inscricoes"][0]
    entrar_como_titular(client, alcancada)

    topo = o_que_se_ve(client, alcancada.pk)

    assert "Falta um passo seu:" in topo and "Ver o que fazer" in topo


@pytest.mark.parametrize(
    ("estado", "frase"),
    [
        (Edital.Status.CANCELADO, "Este Edital foi cancelado."),
        (Edital.Status.ENCERRADO, "Este Edital já terminou."),
    ],
)
def test_o_edital_que_terminou_diz_como(client, antes, seletor_ligado, estado, frase):  # noqa: F811
    inscricao = antes["inscricoes"][0]
    Edital.objects.filter(pk=antes["edital"].pk).update(status=estado)
    entrar_como_titular(client, inscricao)

    topo = o_que_se_ve(client, inscricao.pk)

    assert frase in topo and "Falta um passo seu" not in topo and GENERICA not in topo
