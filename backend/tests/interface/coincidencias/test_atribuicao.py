from datetime import UTC, datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.coincidencias.application import decisao, selectors
from processo_seletivo.coincidencias.application.instrucao import registrar_manifestacao
from processo_seletivo.coincidencias.models import ConclusaoDaIdentidade, ManifestacaoDoCaso
from processo_seletivo.comissoes.models import Funcao, MembroComissao
from processo_seletivo.interface import atividades
from tests.builders.coincidencias import acrescentar_inscricao
from tests.conftest import ator_institucional
from tests.interface.conftest import identificar

Compatibilidade = ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def caso_de_cpf_da_maria(caso_de_cpf_da_maria):
    """O caso como a detecção o abre: duas identidades com o mesmo CPF.

    O atalho compartilhado monta o caso com uma inscrição só. Desde a `187` (FR-8926), um caso com
    menos de duas identidades é lido como dissolvido, e não é trabalho de ninguém — justamente o
    que estes testes medem.
    """
    acrescentar_inscricao(caso_de_cpf_da_maria)
    return caso_de_cpf_da_maria


def _decidir(cenario, ator):
    conclusoes = {
        inscricao.identity_subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
        }
        for inscricao in cenario.caso.edital.inscricoes.filter(
            cpf_normalizado=cenario.caso.cpf_normalizado
        )
    }
    return decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=decisao.preparar(ator=ator, caso=cenario.caso, conclusoes=conclusoes),
        fundamentacao="Documento e consulta cadastral conferidos pela gestão.",
    )


def test_sem_presidencia_o_gestor_recebe_o_caso_em_minhas_atividades(
    client, settings, caso_de_cpf_da_maria
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "gustavo.gestor", ["gestor"])
    caso = caso_de_cpf_da_maria.caso

    resposta = client.get(reverse("interface:minhas-etapas"))
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert "Analisar 1 caso de CPF coincidente" in corpo
    assert "Gestão" in corpo
    assert (
        reverse("interface:coincidencias-fila", args=[caso.edital.processo_id, caso.edital_id])
        in corpo
    )


def test_com_presidencia_o_trabalho_deixa_de_ser_fallback_do_gestor(caso_de_cpf_da_maria):
    caso = caso_de_cpf_da_maria.caso
    agora = timezone.now()
    MembroComissao.objects.create(
        processo=caso.edital.processo,
        identity_subject="paulo.presidente",
        display_label="Paulo Presidente",
        funcao=Funcao.PRESIDENTE,
        ativo=True,
        criado_em=agora,
        criado_por="teste",
    )
    gestor = ator_institucional("gustavo.gestor", "comissao:gerir")
    presidente = ator_institucional("paulo.presidente")

    assert selectors.resumos_para_atividades(ator=gestor, editais_presididos=[], agora=agora) == []
    resumo = selectors.resumos_para_atividades(
        ator=presidente, editais_presididos=[caso.edital], agora=agora
    )
    assert len(resumo) == 1
    assert resumo[0].quantidade == 1
    assert resumo[0].por_gestao is False
    assert resumo[0].em_espera is False


def test_caso_decidido_aguardando_revisao_fica_em_espera(client, settings, caso_de_cpf_da_maria):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "gustavo.gestor", ["gestor"])
    ator = ator_institucional("gustavo.gestor", "comissao:gerir")
    _decidir(caso_de_cpf_da_maria, ator)

    resposta = client.get(reverse("interface:minhas-etapas"))
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert "Analisar 1 caso de CPF coincidente" not in corpo
    assert "Aguardar revisão de 1 caso de CPF coincidente" in corpo
    assert "Em espera nos seus Editais · 1" in corpo
    assert "prazo de revisão aberto" in corpo


def test_prazo_de_revisao_usa_a_data_institucional_na_razao(caso_de_cpf_da_maria):
    prazo = datetime(2026, 12, 4, 2, 59, tzinfo=UTC)
    resumo = selectors.ResumoDeAtividade(
        edital=caso_de_cpf_da_maria.caso.edital,
        quantidade=1,
        prazo=prazo,
        por_gestao=True,
        em_espera=True,
    )

    _, linhas_em_espera = atividades.linhas_de_coincidencia([resumo])

    assert linhas_em_espera[0].providencia.ate == prazo
    assert linhas_em_espera[0].providencia.razao == ("prazo de revisão aberto até 03/12/2026")


def test_manifestacao_de_revisao_devolve_caso_decidido_para_fazer_agora(
    client, settings, caso_de_cpf_da_maria
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "gustavo.gestor", ["gestor"])
    ator = ator_institucional("gustavo.gestor", "comissao:gerir")
    _decidir(caso_de_cpf_da_maria, ator)
    registrar_manifestacao(
        ator=ator,
        caso=caso_de_cpf_da_maria.caso,
        identity_subject=caso_de_cpf_da_maria.inscricao.identity_subject,
        natureza=ManifestacaoDoCaso.Natureza.REVISAO,
        resumo_do_contato="Pedido de revisão recebido pelo canal institucional.",
        recebida_em=timezone.now(),
    )

    resposta = client.get(reverse("interface:minhas-etapas"))
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert "Analisar 1 caso de CPF coincidente" in corpo
    assert "Aguardar revisão de 1 caso de CPF coincidente" not in corpo


def test_gestor_encontra_a_fila_pela_pagina_normal_do_edital(
    client, settings, caso_de_cpf_da_maria
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "gustavo.gestor", ["gestor"])
    caso = caso_de_cpf_da_maria.caso

    resposta = client.get(reverse("interface:detalhe", args=[caso.edital_id]))
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert "Coincidências de CPF (1 em aberto)" in corpo
    assert (
        reverse("interface:coincidencias-fila", args=[caso.edital.processo_id, caso.edital_id])
        in corpo
    )
    assert caso.cpf_normalizado not in corpo
