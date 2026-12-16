"""O Centro do Edital com caso de CPF coincidente em aberto (182 sobre 127 e 138).

**A trava da 182 é das operações, e não da leitura.** O panorama da Etapa pergunta a participação
pela mesma porta que distribuir e consolidar usam (`aferir_e_exigir`), e a porta recusa enquanto há
caso pendente. Na derivação do andamento essa recusa derrubava o andamento inteiro: a página caía
no detalhe de antes da 127, que não tem caminho para a fila de coincidências — justamente o
Edital em que a comissão mais precisa dele. Foi o Edital 101/2026 da homologação, em 16/12/2026.
"""

import json
from copy import deepcopy
from datetime import timedelta
from uuid import uuid4

import pytest
from django.db import connection, transaction
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente
from processo_seletivo.interface import andamento
from processo_seletivo.publicacoes.application.selectors import effective_version
from tests.conftest import ator_institucional
from tests.fixtures.andamento import certame_p1
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def _com_regra_de_cpf(edital):
    """A regra de CPF coincidente na versão vigente, como o Edital 101 a publicou.

    Escrita depois da distribuição do `p1`, e não antes: a distribuição é operação, e com a regra
    e o caso já postos ela seria recusada pela mesma trava que este teste exercita.
    """
    versao = effective_version(edital_id=edital.id)
    conteudo = deepcopy(versao.content)
    evento = str(uuid4())
    conteudo["schedule"] = [
        *conteudo.get("schedule", []),
        {
            "id": evento,
            "type": "CPF_REVIEW",
            "description": "Revisão da coincidência",
            "startAt": (timezone.now() + timedelta(days=1)).isoformat(),
            "endAt": (timezone.now() + timedelta(days=3)).isoformat(),
        },
    ]
    conteudo["coincidentCpfRule"] = {
        "evidenceEventId": evento,
        "reviewEventId": evento,
        "institutionalEmail": "selecao@example.test",
        "instructions": "Envie documento oficial.",
        "retentionDays": 90,
        "effectiveRegistrationRule": "LATEST_PER_PROFILE_THEN_TOTAL_LIMIT",
    }
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL session_replication_role = replica")
        cursor.execute(
            f"UPDATE {versao._meta.db_table} SET content = %s::jsonb WHERE id = %s",
            [json.dumps(conteudo), versao.id],
        )


@pytest.fixture
def p1_com_cpf_pendente(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    cenario = certame_p1(gestor, api_client, manager_headers, process_payload)
    edital = cenario["edital"]
    _com_regra_de_cpf(edital)
    # `inscrever` dá o mesmo CPF a todas as inscrições do `p1`: um caso só as alcança todas.
    agora = timezone.now()
    CasoDeCpfCoincidente.objects.create(
        edital=edital,
        cpf_normalizado=cenario["inscricoes"][0].cpf_normalizado,
        detectado_em=agora,
        alterado_em=agora,
    )
    return cenario


def _esperas_das_etapas(resultado):
    return [
        celula
        for perfil in resultado.perfis
        for ponto in perfil.pontos
        if ponto.tipo == andamento.ETAPA
        for celula in [ponto.celula(None)]
        if celula is not None and celula.situacao == andamento.AGUARDA
    ]


def _fila(edital):
    return reverse("interface:coincidencias-fila", args=[edital.processo_id, edital.id])


def test_o_andamento_sobrevive_ao_caso_pendente(p1_com_cpf_pendente):
    """A recusa vira a situação da Etapa, e não a ausência do andamento."""
    edital = p1_com_cpf_pendente["edital"]
    resultado = andamento.do_edital(edital, ator_institucional("maria"))

    assert resultado is not None
    celulas = _esperas_das_etapas(resultado)
    assert any("CPF coincidente" in celula.razao for celula in celulas), celulas
    # A presidência alcança o caso, e a espera a leva à fila.
    assert {celula.url for celula in celulas} == {_fila(edital)}


def test_o_gestor_sem_vinculo_na_comissao_tambem_chega_a_fila(client, gestor, p1_com_cpf_pendente):
    """As duas bases da gestão valem sozinhas (011): haver comissão não tira o Gestor da fila.

    `carlos` tem `comissao:gerir` e não é membro da comissão do P1 — que tem presidência, `maria`.
    """
    edital = p1_com_cpf_pendente["edital"]
    assert "carlos" not in p1_com_cpf_pendente["membros"]

    celulas = _esperas_das_etapas(andamento.do_edital(edital, gestor))
    assert celulas
    assert {celula.url for celula in celulas} == {_fila(edital)}

    identificar(client, "carlos", ["gestor"])
    corpo = client.get(reverse("interface:detalhe", args=[edital.id])).content.decode()
    assert "Coincidências de CPF (1 em aberto)" in corpo
    assert _fila(edital) in corpo


def test_o_membro_que_nao_alcanca_o_caso_le_a_espera_sem_o_link(client, p1_com_cpf_pendente):
    """`joao` avalia a Prova, mas não está alocado à conferência: lê por que espera, e só.

    Oferecer a fila a quem ela recusa seria o `N-03` da 038.
    """
    edital = p1_com_cpf_pendente["edital"]

    celulas = _esperas_das_etapas(andamento.do_edital(edital, ator_institucional("joao")))
    assert celulas
    assert {celula.url for celula in celulas} == {""}

    identificar(client, "joao", ["avaliador"])
    corpo = client.get(reverse("interface:detalhe", args=[edital.id])).content.decode()
    assert "a conclusão dos casos de CPF coincidente" in corpo
    assert _fila(edital) not in corpo


def test_a_afericao_do_edital_e_feita_uma_vez_e_nao_por_etapa(p1_com_cpf_pendente, monkeypatch):
    """A recusa é do Edital inteiro: depois da primeira, as Etapas seguintes não a repetem."""
    from processo_seletivo.coincidencias.application import participacao

    original, chamadas = participacao.aferir_e_exigir, []

    def contada(**argumentos):
        chamadas.append(argumentos.get("operacao"))
        return original(**argumentos)

    monkeypatch.setattr(participacao, "aferir_e_exigir", contada)

    assert andamento.do_edital(p1_com_cpf_pendente["edital"], ator_institucional("maria"))
    assert chamadas == ["determinar a participação na Etapa"]


def test_a_agenda_por_publicar_da_etapa_sem_efeito_nao_derruba_o_andamento(p1_com_cpf_pendente):
    """A Entrevista do P1 nada consome, mas a agenda dela lê a participação pela mesma porta."""
    from processo_seletivo.agendamento.models import AgendaDaEtapa

    edital = p1_com_cpf_pendente["edital"]
    conteudo = effective_version(edital_id=edital.id).content
    entrevista = next(e for e in conteudo["stages"] if e.get("name") == "Entrevista")
    agora = timezone.now()
    AgendaDaEtapa.objects.create(
        edital=edital,
        etapa_id=entrevista["id"],
        forma="REMOTA",
        duracao_minutos=10,
        intervalo_minutos=0,
        criada_por="t",
        criada_em=agora,
        atualizada_por="t",
        atualizada_em=agora,
    )

    resultado = andamento.do_edital(edital, ator_institucional("maria"))

    assert resultado is not None
    assert not any(p.natureza == andamento.AGENDA for p in resultado.providencias)


def test_o_ato_anterior_sem_sucessor_impede_a_etapa_sem_derrubar_o_andamento(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, monkeypatch
):
    """A outra recusa da mesma porta (182, FR-8457) vira o impedimento da Etapa, com a frase."""
    from processo_seletivo.coincidencias.application.divergencias import CADEIA_SEM_SUCESSOR
    from processo_seletivo.resultados.application import prontidao
    from processo_seletivo.shared.api.problems import DomainError

    cenario = certame_p1(gestor, api_client, manager_headers, process_payload)

    def recusa(**_):
        raise DomainError(
            CADEIA_SEM_SUCESSOR,
            "Existe ato anterior incompatível com a participação vigente. "
            "Emita a correção sucessora antes de prosseguir (avaliacao).",
            409,
        )

    monkeypatch.setattr(prontidao, "panorama_da_etapa", recusa)

    resultado = andamento.do_edital(cenario["edital"], ator_institucional("maria"))

    assert resultado is not None
    impedidas = [p for p in resultado.providencias if p.situacao == andamento.IMPEDIDO]
    assert any("correção sucessora" in p.razao for p in impedidas), impedidas


def test_a_pagina_do_edital_e_o_centro_com_o_caminho_da_fila(client, p1_com_cpf_pendente):
    """O que a pessoa lê: o Centro, e não o detalhe de antes — com o caminho até a fila."""
    edital = p1_com_cpf_pendente["edital"]
    identificar(client, "maria", ["avaliador"])

    resposta = client.get(reverse("interface:detalhe", args=[edital.id]))

    assert resposta.status_code == 200
    assert resposta.context["andamento"] is not None
    corpo = resposta.content.decode()
    fila = reverse("interface:coincidencias-fila", args=[edital.processo_id, edital.id])
    assert fila in corpo
    assert "Coincidências de CPF (1 em aberto)" in corpo
    # A razão sai com a inicial maiúscula no "Por quê" do Centro.
    assert "a conclusão dos casos de CPF coincidente" in corpo
