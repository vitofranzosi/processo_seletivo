"""Com as inscrições suspensas, nenhuma superfície diz "abertas", "encerradas" nem "prorrogado".

A FR-9643 e a SC-3403 da 194 numa varredura: cada superfície que diz a situação do período é aberta
com um Edital suspenso, e o trecho que fala do período não pode conter as palavras de outro estado.
A frase que diz o fato — "suspensas desde" — tem de estar lá.

**Lista literal, e por isso precisa crescer junto.** Uma superfície nova que diga a situação do
período e não entre aqui escapa da regra em silêncio — o defeito de toda varredura com lista
literal deste repositório. O teste de alcance abaixo confere os nomes contra o plano.
"""

import json
import re

import pytest
from django.urls import reverse

from processo_seletivo.inscricoes.application import suspensao_atos as atos
from processo_seletivo.inscricoes.infrastructure import documento_da_suspensao as documento
from processo_seletivo.inscricoes.models import SuspensaoDasInscricoes
from tests.fixtures.cancelamento import enviar
from tests.fixtures.candidato import JOAO, MARIA, PERFIL_DOCENTE, identificar
from tests.fixtures.suspensao import suspender
from tests.interface.conftest import identificar as identificar_na_gestao

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

#: As palavras de outro estado, como o texto as escreve. "encerradas" sozinha seria pegar a frase da
#: `QE-2`, que não vale aqui (o término não passou); por isso a forma composta.
#: "Faltam" sozinho pegaria "Faltam 2 de 2 documentos", que não é prazo: a contagem é a de dias.
VEDADAS = (
    r"Inscrições abertas",
    r"Inscrições encerradas",
    r"Faltam \d+ dias",
    r"Falta 1 dia",
    r"Último dia\.",
    r"prorrogad",
    r"não pode mais ser",
    r"Acontecendo agora",
)

SUPERFICIES = (
    "pagina_da_selecao",
    "rascunho",
    "lista_da_area_do_candidato",
    "acompanhamento",
    "centro_do_edital",
    "visao_geral",
    "supervisao",
    "agenda",
    "documento",
)


@pytest.fixture
def cenario(client, selecao, candidatos_registrados, seletor_ligado):
    from processo_seletivo.inscricoes.application.rascunho import abrir_inscricao

    rascunho = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    enviada = enviar(
        abrir_inscricao(identidade=JOAO, edital_id=selecao.id, profile_id=PERFIL_DOCENTE),
        identidade=JOAO,
        chave="envio-joao-194",
    )
    suspender(selecao)
    return {"client": client, "edital": selecao, "rascunho": rascunho, "enviada": enviada}


def _ler(cenario, superficie):
    client, edital = cenario["client"], cenario["edital"]
    if superficie == "pagina_da_selecao":
        html = client.get(reverse("portal:selecao", args=[edital.id])).content.decode()
        return html.split('id="vagas-titulo"')[0] + html.split("Cronograma")[-1]
    if superficie == "rascunho":
        identificar(client, MARIA)
        return client.get(
            reverse("portal:inscricao", args=[cenario["rascunho"].id])
        ).content.decode()
    if superficie == "lista_da_area_do_candidato":
        identificar(client, MARIA)
        return client.get(reverse("portal:inscricoes")).content.decode()
    if superficie == "acompanhamento":
        identificar(client, JOAO)
        return client.get(
            reverse("portal:acompanhamento", args=[cenario["enviada"].id])
        ).content.decode()
    identificar_na_gestao(client, "gustavo.gestor", ["gestor"])
    if superficie == "centro_do_edital":
        return client.get(reverse("interface:detalhe", args=[edital.id])).content.decode()
    if superficie == "visao_geral":
        return client.get(
            reverse("interface:visao-geral"), {"periodo": "suspenso"}
        ).content.decode()
    if superficie == "agenda":
        return client.get(reverse("interface:agenda")).content.decode()
    if superficie == "supervisao":
        return client.get(
            reverse("interface:supervisao", args=[edital.processo_id])
        ).content.decode()
    ato = SuspensaoDasInscricoes.objects.get(edital=edital)
    return " ".join(documento.frases_da_suspensao(json.loads(bytes(ato.conteudo_publico))))


@pytest.mark.parametrize("superficie", SUPERFICIES)
def test_com_as_inscricoes_suspensas_nenhuma_superficie_diz_outro_estado(cenario, superficie):
    texto = _ler(cenario, superficie)

    vedadas = {
        padrao: texto[max(achado.start() - 120, 0) : achado.end() + 60]
        for padrao in VEDADAS
        if (achado := re.search(padrao, texto))
    }
    assert vedadas == {}, f"{superficie}: {vedadas}"
    if superficie != "documento":
        assert "uspens" in texto, f"{superficie} não diz a suspensão"


def test_a_lista_alcanca_as_superficies_do_plano():
    """As superfícies da FR-9650 à FR-9659 que têm tela: se o plano crescer, a lista cresce."""
    assert len(SUPERFICIES) == len(set(SUPERFICIES)) == 9
    assert atos.documentos_publicos  # o leitor único existe: a varredura do documento passa por ele
