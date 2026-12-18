"""A publicação das inscrições devida em "Minhas atividades" (196, FR-9815, linhas 20 a 22).

Decidida pelo usuário em 18/12: a relação de recebidas em todo Edital com o período encerrado e
inscrição enviada; o preliminar só com análise antes da classificação, quando ela termina; a
homologação em todo Edital, depois do preliminar, do prazo e dos recursos quando há análise. A
natureza posterior dispensa as anteriores, e nada trava por falta dela (FR-5401 da `148`). É
atividade do Publicador.
"""

import pytest
from django.urls import reverse

from processo_seletivo.interface import atividades as at
from tests.fixtures.inscricoes_publicadas import (
    PUBLICADORA,
    analisar,
    evento_de_recurso,
    inscrever_no,
    montar,
    publicar,
)
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

RECEBIDAS = "Publicar a relação de inscrições recebidas"
PRELIMINAR = "Publicar o resultado preliminar da análise das inscrições"
HOMOLOGACAO = "Publicar a homologação das inscrições"


def _abrir(client):
    resposta = client.get(reverse("interface:minhas-etapas"))
    assert resposta.status_code == 200
    return resposta.context["atividades"]


def _das_inscricoes(grupos):
    return [
        linha
        for grupo in grupos
        for linha in grupo.linhas
        if linha.providencia.natureza == "publicar_inscricoes"
    ]


def _atos(grupos):
    return [linha.providencia.ato for linha in _das_inscricoes(grupos)]


def test_com_analise_a_publicadora_ve_cada_publicacao_quando_ela_e_devida(
    client, seletor_ligado, gestor, api_client, manager_headers
):
    cenario = montar(gestor, api_client, manager_headers, seed=1960, codigo="1960")
    inscricoes = inscrever_no(cenario, 2, primeiro=1960)
    identificar(client, PUBLICADORA, ["publicador"])

    # Período encerrado, inscrições enviadas, análise por fazer: só a relação de recebidas.
    atividades = _abrir(client)
    [linha] = _das_inscricoes(atividades.para_fazer)
    assert linha.providencia.ato == RECEBIDAS
    assert linha.bases == (at.PUBLICADOR,)
    destino = reverse("interface:publicacoes-das-inscricoes", args=[cenario["edital"].id])
    assert linha.providencia.url == f"{destino}?natureza=RECEBIDAS"
    assert client.get(linha.providencia.url).status_code == 200

    # A análise terminou: o preliminar entra, e a relação continua devida.
    analisar(cenario, gestor, [(i, "FAVORAVEL") for i in inscricoes], sufixo="1960")
    assert _atos(_abrir(client).para_fazer) == [RECEBIDAS, PRELIMINAR]

    # O preliminar dispensa a relação; a homologação espera o prazo de recurso, com a data.
    publicar(cenario, "PRELIMINAR", prazo=evento_de_recurso(cenario["seed"]), chave="1960-p")
    atividades = _abrir(client)
    assert _das_inscricoes(atividades.para_fazer) == []
    [espera] = _das_inscricoes(atividades.aguardando_prazo)
    assert espera.providencia.ato == HOMOLOGACAO
    assert espera.providencia.ate is not None


def test_sem_analise_a_homologacao_e_direta_e_some_quando_publicada(
    client, seletor_ligado, gestor, api_client, manager_headers
):
    cenario = montar(gestor, api_client, manager_headers, seed=1961, codigo="1961", decisoria=False)
    inscrever_no(cenario, 2, primeiro=1961)
    identificar(client, PUBLICADORA, ["publicador"])
    assert _atos(_abrir(client).para_fazer) == [RECEBIDAS, HOMOLOGACAO]

    publicar(cenario, "HOMOLOGACAO", chave="1961-h")
    assert _atos(_abrir(client).para_fazer) == []


def test_quem_nao_publica_nao_ve_a_publicacao_das_inscricoes(
    client, seletor_ligado, gestor, api_client, manager_headers
):
    """A presidência vê o ato no Centro, em "Com outros papéis"; em Minhas atividades, não."""
    cenario = montar(gestor, api_client, manager_headers, seed=1962, codigo="1962")
    inscrever_no(cenario, 1, primeiro=1962)
    identificar(client, "maria", [])
    atividades = _abrir(client)
    assert _das_inscricoes(atividades.para_fazer) == []
    assert _das_inscricoes(atividades.aguardando_prazo) == []


def test_com_caso_de_cpf_pendente_toda_publicacao_aguarda(
    client, seletor_ligado, gestor, api_client, manager_headers
):
    """A tela da `148` recusa toda natureza com caso pendente: a cobrança espera, e não manda à
    recusa (code review do #648; FR-9840)."""
    from django.utils import timezone

    from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente
    from processo_seletivo.interface import andamento as a

    cenario = montar(gestor, api_client, manager_headers, seed=1963, codigo="1963", decisoria=False)
    # `inscrever` dá o mesmo CPF às inscrições: um caso as alcança, e sem decisão ele pende.
    [inscricao, _] = inscrever_no(cenario, 2, primeiro=1963)
    agora = timezone.now()
    CasoDeCpfCoincidente.objects.create(
        edital=cenario["edital"],
        cpf_normalizado=inscricao.cpf_normalizado,
        detectado_em=agora,
        alterado_em=agora,
    )
    identificar(client, PUBLICADORA, ["publicador"])
    atividades = _abrir(client)
    assert _das_inscricoes(atividades.para_fazer) == []
    # As duas esperam pela mesma razão, e o agrupamento do Centro as junta numa linha.
    [espera] = _das_inscricoes(atividades.aguardando_prazo)
    assert espera.providencia.ato == f"{RECEBIDAS}; {HOMOLOGACAO}"
    assert espera.providencia.razao == a.RAZAO_DO_CPF_NA_PUBLICACAO


def test_o_pre_filtro_larga_o_edital_que_ja_cumpriu_a_relacao_e_analisa_depois(
    gestor, api_client, manager_headers, monkeypatch
):
    """Com a análise só depois da classificação e a relação publicada, nada mais é devido: o
    Edital sai do pré-filtro do Publicador, e a derivação não roda nele (code review do #648)."""
    from processo_seletivo.interface import andamento as a
    from processo_seletivo.interface import prefiltros

    cenario = montar(gestor, api_client, manager_headers, seed=1964, codigo="1964")
    inscrever_no(cenario, 1, primeiro=1964)
    escopo = cenario["edital"].processo.institution_scope
    assert cenario["edital"].id in {e.id for e in prefiltros.resultados_a_publicar(escopo)}

    publicar(cenario, "RECEBIDAS", chave="1964-r")
    # A análise deste Edital vem antes da classificação: ainda cabe o preliminar.
    assert cenario["edital"].id in {e.id for e in prefiltros.resultados_a_publicar(escopo)}
    monkeypatch.setattr(a, "analise_das_inscricoes", lambda conteudo: (a.ANALISE_DEPOIS, ()))
    assert cenario["edital"].id not in {e.id for e in prefiltros.resultados_a_publicar(escopo)}
