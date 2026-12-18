from datetime import UTC, datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.coincidencias.application import decisao, selectors
from processo_seletivo.coincidencias.application.instrucao import registrar_manifestacao
from processo_seletivo.coincidencias.models import ConclusaoDaIdentidade, ManifestacaoDoCaso
from processo_seletivo.comissoes.models import Funcao, MembroComissao
from processo_seletivo.interface import atividades
from tests.builders.coincidencias import conclusao_da_outra
from tests.conftest import ator_institucional
from tests.interface.conftest import identificar

Compatibilidade = ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def _decidir(cenario, ator):
    conclusoes = {
        **conclusao_da_outra(cenario),
        cenario.inscricao.identity_subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
        },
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


def test_caso_decidido_sai_das_atividades_sem_espera(client, settings, caso_de_cpf_da_maria):
    """193 (FR-9533): a decisão vale na confirmação; não há prazo de revisão a aguardar."""
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "gustavo.gestor", ["gestor"])
    ator = ator_institucional("gustavo.gestor", "comissao:gerir")
    _decidir(caso_de_cpf_da_maria, ator)

    resposta = client.get(reverse("interface:minhas-etapas"))
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert "Analisar 1 caso de CPF coincidente" not in corpo
    assert "Aguardar revisão" not in corpo
    assert "prazo de revisão" not in corpo


def test_a_linha_do_caso_leva_o_prazo_do_envio(caso_de_cpf_da_maria):
    prazo = datetime(2026, 12, 4, 2, 59, tzinfo=UTC)
    resumo = selectors.ResumoDeAtividade(
        edital=caso_de_cpf_da_maria.caso.edital,
        quantidade=2,
        prazo=prazo,
        por_gestao=True,
    )

    [linha] = atividades.linhas_de_coincidencia([resumo])

    assert linha.providencia.ato == "Analisar 2 casos de CPF coincidente"
    assert linha.providencia.ate == prazo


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


def test_quem_confere_todos_os_perfis_tambem_analisa_o_caso(caso_de_cpf_da_maria):
    """196, FR-9823, linha 17: `pode_analisar` aceitava o conferente de todos os Perfis, e a lista
    pessoal não o cobrava."""
    from processo_seletivo.comissoes.models import AlocacaoAConferencia

    caso = caso_de_cpf_da_maria.caso
    agora = timezone.now()
    membro = MembroComissao.objects.create(
        processo=caso.edital.processo,
        identity_subject="clara.conferente",
        display_label="Clara Conferente",
        funcao=Funcao.MEMBRO,
        ativo=True,
        criado_em=agora,
        criado_por="teste",
    )
    AlocacaoAConferencia.objects.create(
        membro=membro, edital=caso.edital, perfil_id=None, criado_em=agora, criado_por="teste"
    )
    clara = ator_institucional("clara.conferente")
    [resumo] = selectors.resumos_para_atividades(
        ator=clara,
        editais_presididos=[],
        agora=agora,
        editais_da_conferencia={caso.edital.id: None},
    )
    assert resumo.por_conferencia and not resumo.por_gestao
    [linha] = atividades.linhas_de_coincidencia([resumo])
    assert linha.bases == (atividades.CONFERENCIA,)


def test_o_gestor_conferente_de_um_perfil_nao_recebe_os_casos_da_presidencia(
    caso_de_cpf_da_maria,
):
    """196, FR-9823 (code review de 18/12): onde há presidência, o Gestor alocado à conferência
    recebe só os casos que a alocação cobre. Pela porta da gestão, `pode_analisar` aceitava o Edital
    inteiro, e a lista pessoal repetia o trabalho da presidência."""
    import uuid

    from processo_seletivo.comissoes.models import AlocacaoAConferencia

    caso = caso_de_cpf_da_maria.caso
    agora = timezone.now()
    for subject, funcao in (("paulo.presidente", Funcao.PRESIDENTE), ("gustavo.gestor", None)):
        membro = MembroComissao.objects.create(
            processo=caso.edital.processo,
            identity_subject=subject,
            display_label=subject,
            funcao=funcao or Funcao.MEMBRO,
            ativo=True,
            criado_em=agora,
            criado_por="teste",
        )
    outro_perfil = str(uuid.uuid4())
    AlocacaoAConferencia.objects.create(
        membro=membro,
        edital=caso.edital,
        perfil_id=outro_perfil,
        criado_em=agora,
        criado_por="teste",
    )
    gestor = ator_institucional("gustavo.gestor", "comissao:gerir")

    assert (
        selectors.resumos_para_atividades(
            ator=gestor,
            editais_presididos=[],
            agora=agora,
            editais_da_conferencia={caso.edital.id: {outro_perfil}},
        )
        == []
    )
    from processo_seletivo.inscricoes.models import Inscricao

    perfis_do_caso = {
        str(perfil)
        for perfil in Inscricao.objects.filter(
            edital=caso.edital, cpf_normalizado=caso.cpf_normalizado
        ).values_list("profile_id", flat=True)
    }
    [resumo] = selectors.resumos_para_atividades(
        ator=gestor,
        editais_presididos=[],
        agora=agora,
        editais_da_conferencia={caso.edital.id: perfis_do_caso},
    )
    assert resumo.por_conferencia and not resumo.por_gestao
