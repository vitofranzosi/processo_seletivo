"""O grupo comprovado nas telas: quem consolida, quem julga, quem lê (204, T046; UX-2503)."""

import re
from uuid import uuid4

import pytest
from django.urls import reverse

from processo_seletivo.resultados.models import ResultadoEtapa
from tests.fixtures.divulgacao import entrar_como_titular
from tests.fixtures.grupos import (
    GRUPO_1,
    GRUPO_2,
    GRUPO_3,
    MARCO_1,
    MARCO_2,
    MODALIDADE_PPI,
    ate_a_vaga,
    avaliar_a_ultima,
    consolidar_a_ultima,
    montar,
    ordenar,
)
from tests.fixtures.marco_intermediario import _publicar
from tests.fixtures.recursos import admitir, interpor
from tests.fixtures.recursos_us4 import JULGADORA
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

MOTIVO = "O vínculo comprovado é com outro campus."


@pytest.fixture
def abrir(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    def _abrir(declarado=GRUPO_1, **opcoes):
        return montar(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            pontuacoes=["70.0000", "75.0000"],
            grupos={0: GRUPO_1, 1: GRUPO_2, 2: declarado},
            **{"alvo": 4, **opcoes},
        )

    return _abrir


def _consolidar(client, cenario, inscricao, **campos):
    identificar(client, cenario["gestor"].subject, ["gestor"])
    return client.post(
        reverse(
            "interface:consolidar-resultados",
            args=[cenario["edital"].id, cenario["pontuada"]["id"]],
        ),
        {"inscricoes": str(inscricao.id), "chave_idempotencia": uuid4().hex, **campos},
    )


def _opcoes(corpo, inscricao):
    seletor = re.search(rf'<select[^>]*id="grupo-{inscricao.id}".*?</select>', corpo, re.S)
    return re.findall(r'value="([^"]*)"( selected)?>([^<]*)<', seletor.group(0))


def test_a_conferencia_oferece_o_declarado_e_so_os_de_prioridade_menor(client, abrir):
    cenario = abrir(declarado=GRUPO_2)
    ultima = avaliar_a_ultima(cenario, "85.0000")
    corpo = _consolidar(client, cenario, ultima).content.decode()

    assert _opcoes(corpo, ultima) == [
        ("", "", "Comprovou o declarado (Grupo 2 — Outros campi)"),
        (GRUPO_3, "", "Grupo 3 — Externos"),
    ]
    assert f'name="motivo-do-grupo-{ultima.id}"' in corpo


def test_quem_declarou_o_ultimo_nao_tem_o_que_escolher(client, abrir):
    cenario = abrir(declarado=GRUPO_3)
    ultima = avaliar_a_ultima(cenario, "85.0000")
    corpo = _consolidar(client, cenario, ultima).content.decode()

    assert "<select" not in corpo.split('id="alcance"')[1].split("</table>")[0]
    assert "<td>Grupo 3 — Externos</td>" in corpo


def test_a_confirmacao_grava_o_grupo_e_o_motivo(client, abrir):
    cenario = abrir()
    ultima = avaliar_a_ultima(cenario, "85.0000")
    resposta = _consolidar(
        client,
        cenario,
        ultima,
        confirmar="1",
        **{f"grupo-{ultima.id}": GRUPO_3, f"motivo-do-grupo-{ultima.id}": MOTIVO},
    )

    assert resposta.status_code == 302
    gravado = ResultadoEtapa.objects.get(inscricao=ultima)
    assert (str(gravado.grupo_comprovado_id), gravado.motivo_do_grupo) == (GRUPO_3, MOTIVO)


def test_sem_motivo_a_conferencia_volta_com_a_escolha_e_nada_gravado(client, abrir):
    cenario = abrir()
    ultima = avaliar_a_ultima(cenario, "85.0000")
    resposta = _consolidar(
        client, cenario, ultima, confirmar="1", **{f"grupo-{ultima.id}": GRUPO_2}
    )
    corpo = resposta.content.decode()

    assert resposta.status_code == 422
    assert "escreva por que a documentação não comprova o grupo declarado" in corpo
    assert (GRUPO_2, " selected", "Grupo 2 — Outros campi") in _opcoes(corpo, ultima)
    assert not ResultadoEtapa.objects.filter(inscricao=ultima).exists()


def test_fora_da_etapa_da_comprovacao_a_conferencia_e_a_de_antes(client, abrir):
    cenario = abrir(comprova=False)
    ultima = avaliar_a_ultima(cenario, "85.0000")
    corpo = _consolidar(client, cenario, ultima).content.decode()

    assert "Grupo comprovado" not in corpo


def _rebaixada(cenario):
    ultima = consolidar_a_ultima(cenario, "85.0000", grupos={"grupo": GRUPO_2, "motivo": MOTIVO})
    resultado = ResultadoEtapa.vigentes.get(inscricao=ultima, etapa_id=cenario["pontuada"]["id"])
    return ultima, resultado


def test_quem_julga_diz_o_grupo_e_so_entre_o_declarado_e_o_considerado(client, abrir):
    cenario = abrir()
    _ultima, resultado = _rebaixada(cenario)
    peca = interpor(inscricao=resultado.inscricao, versao=resultado.versao, resultado=resultado)
    admitir(peca)
    identificar(client, JULGADORA, ["julgador"])

    corpo = client.get(reverse("interface:recurso", args=[peca.id])).content.decode()
    seletor = re.search(r'<select id="grupo-.*?</select>', corpo, re.S).group(0)
    assert re.findall(r'value="([^"]*)">([^<]*)<', seletor) == [
        ("", "Escolha o grupo"),
        (GRUPO_1, "Grupo 1 — Campus (o declarado)"),
        (GRUPO_2, "Grupo 2 — Outros campi (o considerado hoje)"),
    ]

    etapa = resultado.etapa_id
    pedido = {
        "especie": "CORRECAO_FIXADA",
        "etapa": f"{etapa}|{resultado.id}",
        f"pontuacao-{etapa}": "85",
        "motivacao": "A portaria de lotação foi juntada na inscrição.",
    }
    rota = reverse("interface:recurso-julgar", args=[peca.id])
    recusada = client.post(rota, pedido)
    assert recusada.status_code == 422
    assert "Diga em que grupo de prioridade" in recusada.content.decode()
    assert client.post(rota, {**pedido, f"grupo-{etapa}": GRUPO_1}).status_code == 302
    vigente = ResultadoEtapa.vigentes.get(inscricao=resultado.inscricao, etapa_id=etapa)
    assert vigente.grupo_comprovado_id is None


def test_a_pessoa_le_o_grupo_considerado_e_o_motivo(client, abrir):
    cenario = abrir()
    ultima, _resultado = _rebaixada(cenario)
    for lista in (None, MODALIDADE_PPI):
        ordenar(cenario, MARCO_1, lista)
    _publicar(cenario, MARCO_1, "PRELIMINAR")

    entrar_como_titular(client, ultima)
    corpo = client.get(reverse("portal:acompanhamento", args=[ultima.id])).content.decode()
    assert f"Grupo considerado: <strong>Grupo 2 — Outros campi</strong> — {MOTIVO}" in corpo

    outra = cenario["inscricoes"][0]
    entrar_como_titular(client, outra)
    corpo = client.get(reverse("portal:acompanhamento", args=[outra.id])).content.decode()
    assert "Grupo considerado: <strong>Grupo 1 — Campus</strong></p>" in corpo


def test_a_conferencia_da_convocacao_mostra_o_grupo_de_cada_pessoa(client, abrir):
    cenario = abrir(ppi=None, geral=2)
    ate_a_vaga(cenario, {0: "70.0000", 1: "75.0000"})
    identificar(client, cenario["gestor"].subject, ["gestor"])

    corpo = client.get(
        reverse("interface:convocacao", args=[cenario["edital"].id, MARCO_2])
    ).content.decode()

    assert "Grupo de prioridade: Grupo 1 — Campus." in corpo
    assert "ninguém do “Grupo 1 — Campus” aguarda chamada nesta lista." in corpo
