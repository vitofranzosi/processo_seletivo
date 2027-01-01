"""A ação do Centro leva aonde ela se pratica, em todas as listas (FR-4766, emendada em 01/01/2027).

Achado percorrendo um Edital com cotas do começo ao fim: com a ampla classificada, "Classificar a
lista · EP, PCD e PPP" abria a ampla, pronta e sem botão. Quem seguia o Centro não saía do lugar.
Aqui, a ação é seguida até acabar, como a pessoa a seguiria.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.classificacao.models import AtoDeOrdenacao, Corte
from tests.integration.resultados.test_espera_pela_verificacao import (  # noqa: F401 — fixture
    MARCO,
    PCD,
    PPI,
    _de_nota,
    montar,
)
from tests.interface.conftest import identificar

pytestmark = [
    pytest.mark.integration,
    pytest.mark.django_db(transaction=True),
    pytest.mark.usefixtures("seletor_ligado"),
]

#: Quem preside o Processo, sem papel nenhum na unidade; e quem gere, com a presidência ativa.
PAPEIS = [("maria", []), ("carlos", ["gestor"])]


@pytest.fixture
def com_cotas(montar):  # noqa: F811
    return montar([_de_nota("P", 1), _de_nota("G", 2)], alimenta="G", pcd=(1,), alvo=2)


def o_que_o_centro_manda(client, certame, natureza):
    """O endereço da providência daquela natureza, como a página do Edital o escreve."""
    resposta = client.get(reverse("interface:detalhe", args=[certame.edital.id]))
    assert resposta.status_code == 200
    itens = [
        item
        for item in resposta.context["andamento"].nivel_1.itens
        if item.natureza == natureza and item.url
    ]
    return itens[0].url if itens else None


def praticar(client, certame, pagina, gesto, rota):
    """Pratica a ação que o Centro anunciou, na tela em que ele deixou a pessoa.

    Na de todas as listas, são dois passos: o botão e a conferência. Na de uma só, que é a própria
    conferência, um.
    """
    numa = reverse(f"interface:{rota}", args=[certame.edital.id, MARCO])
    for _ in range(2):
        formularios = [
            (endereco, corpo)
            for endereco, corpo in re.findall(
                r'<form method="post" action="([^"]+)"[^>]*>(.*?)</form>',
                pagina.content.decode(),
                re.S,
            )
            if (endereco == numa or endereco.endswith(f"/conducao/{gesto}")) and "<button" in corpo
        ]
        assert formularios, "a ação do Centro abriu uma tela sem o que fazer"
        endereco, corpo = formularios[0]
        campos = {}
        ocultos = r'<input type="hidden" name="([^"]+)" value="([^"]*)"'
        for nome, valor in re.findall(ocultos, corpo):
            campos.setdefault(nome, []).append(valor)
        pagina = client.post(endereco, campos, follow=True)
        assert pagina.status_code == 200
        if endereco == numa:
            return


@pytest.mark.parametrize("pessoa,papeis", PAPEIS)
def test_com_a_ampla_pronta_o_centro_leva_as_cotas(client, com_cotas, pessoa, papeis):
    com_cotas.ordenar(None)
    identificar(client, pessoa, papeis)

    for natureza, gesto, rota, modelo in (
        ("ordem", "ordenar", "emitir-ordenacao", AtoDeOrdenacao),
        ("corte", "cortar", "emitir-corte", Corte),
    ):
        if natureza == "corte":
            com_cotas.cortar(None)
        voltas = 0
        while destino := o_que_o_centro_manda(client, com_cotas, natureza):
            voltas += 1
            assert voltas <= 2, f"o Centro não sai do lugar: {destino}"
            praticar(client, com_cotas, client.get(destino), gesto, rota)
        feitas = {str(a.lista_id or "") for a in modelo.objects.filter(edital=com_cotas.edital)}
        assert feitas == {"", PPI, PCD}
