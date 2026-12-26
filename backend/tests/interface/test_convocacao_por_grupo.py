"""O que a tela da convocação e a da Retificação dizem dos grupos de prioridade (204)."""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.interface.views import _onde_e_campo
from tests.fixtures.atendimento import pagina_da_pessoa
from tests.fixtures.grupos import (
    GRUPO_1,
    GRUPO_2,
    GRUPO_3,
    GRUPOS,
    MARCO_2,
    ate_a_vaga,
    convocar,
    montar,
)
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

AVISO = "E, no fim, a frase do grupo de prioridade da pessoa"
FRASE = "Grupo de prioridade: Grupo 1 — Campus."


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    montado = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        pontuacoes=["62.0000", "95.0000", "99.0000"],
        grupos={0: GRUPO_1, 1: GRUPO_2, 2: GRUPO_3, 3: GRUPO_1},
        alvo=4,
        ppi=None,
    )
    return ate_a_vaga(montado, {0: "62.0000", 1: "95.0000", 2: "99.0000"})


def _abrir(client, cenario):
    identificar(client, "carlos", ["gestor"])
    return client.get(
        reverse("interface:convocacao", args=[cenario["edital"].id, MARCO_2])
    ).content.decode()


def test_a_chamada_individual_avisa_que_a_frase_do_grupo_vira(client, cenario):
    """O fundamento por espécie aparece antes de se escolher a pessoa, e a frase é da pessoa."""
    assert AVISO in _abrir(client, cenario)


def test_a_previa_da_correcao_e_o_texto_que_o_ato_grava(client, cenario):
    """Com complemento, a frase do grupo continua no fim, na prévia e no registro."""
    convocar(cenario, cenario["inscricoes"][0], vencimento=timezone.now() + timedelta(days=3))
    raiz = Convocacao.objects.get()
    identificar(client, "carlos", ["gestor"])
    corpo = pagina_da_pessoa(client, raiz)
    dados = {
        "chave": "g204-corrigir",
        "inscricao": str(raiz.inscricao_id),
        "corrige": str(raiz.id),
        "previa": re.search(r'name="previa" value="([0-9a-f]+)"', corpo).group(1),
        "motivo": "A mensagem saiu com atraso.",
        "vencimento": timezone.localtime(timezone.now() + timedelta(days=6)).strftime(
            "%Y-%m-%dT%H:%M"
        ),
        "complemento": "Item 9.1 do Edital",
    }
    destino = reverse("interface:convocar", args=[cenario["edital"].id, MARCO_2])
    client.post(destino, dados)
    conferencia = client.session["conferencia_do_texto"]
    client.post(
        destino,
        {**dados, "etapa": "confirmar", "texto_conferido": conferencia["resumo"]},
    )

    sucessora = Convocacao.objects.get(convocacao_anterior=raiz)
    # As duas camadas do portal (156, FR-6404): por que a pessoa foi chamada, e o fundamento.
    (_, primeiro), (recolhido, texto) = conferencia["previa"]
    assert primeiro.startswith("A comissão chamou você")
    assert recolhido == "Recolhido em “Fundamento da convocação”"
    assert sucessora.fundamento == texto
    assert sucessora.fundamento.index("Item 9.1") < sucessora.fundamento.index(FRASE)


@pytest.mark.parametrize(
    ("campo", "rotulo"),
    [("name", "Nome"), ("definition", "Quem é do grupo"), ("position", "Ordem de prioridade")],
)
def test_a_conferencia_da_retificacao_nomeia_o_grupo_e_o_campo(campo, rotulo):
    onde = _onde_e_campo({"priorityGroups": GRUPOS}, f"/priorityGroups/id={GRUPO_1}/{campo}")

    assert onde == ("Grupo de prioridade “Grupo 1 — Campus”", rotulo)
