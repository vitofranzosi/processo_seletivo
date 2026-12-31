import copy
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.divulgacao.application import etapas
from processo_seletivo.divulgacao.application.definitivas_da_etapa import definitivas_do_recorte
from processo_seletivo.interface import andamento
from processo_seletivo.portal.identidade import IdentidadeDoCandidato
from processo_seletivo.processos.application import pendencias_do_edital as pendencias
from processo_seletivo.publicacoes.application.retificacoes import (
    _recusar_mudanca_de_regime_com_ato_dependente,
)
from processo_seletivo.recursos.application.interpor import _janelas_pertinentes, interpor
from processo_seletivo.recursos.application.julgar import julgar
from processo_seletivo.recursos.models import DecisaoRecurso
from processo_seletivo.resultados.application.selectors import resultados_visiveis
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.agenda_da_etapa import configuracao, montar_completa, publicar_agenda
from tests.fixtures.alcance import MODALIDADE_PCD, MODALIDADE_PPI, montar_com_alcance
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.comissao import inscrever
from tests.fixtures.edital import identificador
from tests.fixtures.recursos import admitir
from tests.fixtures.recursos_us4 import julgador
from tests.integration.resultados.test_retirada_da_reserva import _ausencia
from tests.interface.conftest import identificar
from tests.interface.test_fluxo import texto_de_pdf_bytes

pytestmark = [pytest.mark.integration, pytest.mark.django_db]
SEMENTE = 185
ETAPA_PCD = identificador(609, SEMENTE)


def _rascunho(rascunho, agora):
    etapas_do_rascunho = rascunho["stages"]
    etapa_ppi = etapas_do_rascunho[1]
    _prever_atos(rascunho, etapa_ppi, agora)
    etapa_pcd = {**etapa_ppi, "id": ETAPA_PCD, "name": "Verificação PcD", "order": 3}
    etapa_pcd["modalityCodes"] = ["PCD"]
    _prever_atos(rascunho, etapa_pcd, agora, deslocamento=10)
    etapas_do_rascunho[2]["order"] = 4
    etapas_do_rascunho.insert(2, etapa_pcd)


def _prever_atos(rascunho, etapa, agora, deslocamento=0):
    """Os quatro Eventos vinculados pela marca; o da entrevista, pela Etapa (185, D-001)."""
    for ordem, papel in enumerate(
        ("CONVOCACAO", "entrevista", "PRELIMINAR", "RECURSO", "DEFINITIVA"), 2 + deslocamento
    ):
        inicio = agora + timedelta(days=ordem)
        identidade = identificador(500 + ordem, SEMENTE)
        rascunho["schedule"].append(
            {
                "id": identidade,
                "type": "OUTRO",
                "description": papel.capitalize(),
                "startAt": inicio.isoformat(),
                "endAt": (inicio + timedelta(hours=2)).isoformat(),
                "order": ordem,
                "stageResult": (
                    None if papel == "entrevista" else {"stageId": etapa["id"], "role": papel}
                ),
            }
        )
        if papel == "entrevista":
            etapa["scheduleEventId"] = identidade
    etapa["ownResultPublication"] = True


def preliminar_da_agenda(edital, etapa_id):
    from processo_seletivo.agendamento.models import AgendaDaEtapa

    return AgendaDaEtapa.objects.get(edital=edital, etapa_id=etapa_id).pk


def _aguardam_o_ato(edital, etapa_id):
    """Os papéis cujos Eventos o portal diz que aguardam publicação (225, FR-12751)."""
    from processo_seletivo.comissoes.domain.etapas import conteudo_vigente

    conteudo = conteudo_vigente(edital)
    sem_ato = etapas.eventos_sem_ato(edital.pk, conteudo)
    eventos = etapas.eventos_do_resultado(conteudo, etapa_id)
    return {papel for papel, evento in eventos.items() if evento["id"] in sem_ato}


def _impede_encerrar(edital):
    """O que impede encerrar o Edital por causa desta Etapa: as situações com o nome dela (256)."""
    return [
        situacao.tipo
        for situacao in pendencias.impedimentos(edital, agora=timezone.now())
        if situacao.marco == "Heteroidentificação"
    ]


def _no_mapa(edital, ator):
    """`(ato, situação, é sua)` das providências de publicação própria no mapa do Edital."""
    return [
        (item.ato, item.situacao, item.sua)
        for item in andamento.do_edital(edital, ator).providencias
        if item.natureza == andamento.PUBLICAR_ETAPA
    ]


def _agenda_no_mapa(edital):
    """`{etapa: (ato, url)}` das providências de agenda que a presidência vê no mapa do Edital."""
    return {
        str(item.chave[1]): (item.ato, item.url)
        for item in andamento.do_edital(edital, ator_institucional("maria")).providencias
        if item.natureza == andamento.AGENDA
    }


def test_o_mapa_manda_montar_a_agenda_de_que_o_resultado_depende(
    gestor, api_client, manager_headers, client, seletor_ligado
):
    """FR-8715: o Centro calava, e o preliminar só era recusado depois das entrevistas."""
    agora = timezone.localtime().replace(hour=8, minute=0, second=0, microsecond=0)
    cenario = montar_com_alcance(
        gestor,
        api_client,
        manager_headers,
        seed=SEMENTE,
        codigo="185",
        completar_rascunho=lambda rascunho: _rascunho(rascunho, agora),
    )
    edital, etapa_id = cenario["edital"], cenario["hetero"]
    (inscricao,) = inscrever(
        edital, quantos=1, perfil=cenario["perfil"], modalidades={0: MODALIDADE_PPI}
    )

    # Só a Etapa com quem convocar: a da PcD não tem participante, e as sem resultado próprio não
    # pedem agenda que ninguém configurou (D-001 da `167`).
    montar = (
        andamento.ATO_DE_MONTAR_A_AGENDA,
        reverse("interface:agenda-configurar", args=[edital.pk, etapa_id]),
    )
    assert _agenda_no_mapa(edital) == {str(etapa_id): montar}

    # Consolidada a Etapa, a cobrança continua: o resultado ainda não pode ser publicado.
    _ausencia(cenario, [inscricao], chave="185-ausencia-sem-agenda")
    assert _agenda_no_mapa(edital) == {str(etapa_id): montar}
    identificar(client, "publicador", ["publicador"])
    tela = client.get(
        reverse("interface:publicar-resultado-da-etapa", args=[edital.pk, etapa_id])
    ).content.decode()
    assert "Falta publicar a agenda desta Etapa" in tela


def test_convocacao_preliminar_e_definitiva_sem_ato_de_ordenacao(
    gestor, api_client, manager_headers, client, monkeypatch, seletor_ligado
):
    agora = timezone.localtime().replace(hour=8, minute=0, second=0, microsecond=0)
    cenario = montar_com_alcance(
        gestor,
        api_client,
        manager_headers,
        seed=SEMENTE,
        codigo="185",
        completar_rascunho=lambda rascunho: _rascunho(rascunho, agora),
    )
    edital, etapa_id = cenario["edital"], cenario["hetero"]
    inscricao, _ = inscrever(
        edital,
        quantos=2,
        perfil=cenario["perfil"],
        modalidades={0: MODALIDADE_PPI, 1: MODALIDADE_PCD},
    )
    data_da_entrevista = (agora + timedelta(days=3)).date()
    montar_completa(
        gestor,
        edital,
        etapa_id,
        config=configuracao(dias=((data_da_entrevista, configuracao().dias[0][1]),)),
    )
    assert _aguardam_o_ato(edital, etapa_id) == {
        "CONVOCACAO",
        "PRELIMINAR",
        "RECURSO",
        "DEFINITIVA",
    }
    publicar_agenda(gestor, edital, etapa_id)
    assert _aguardam_o_ato(edital, etapa_id) == {"PRELIMINAR", "RECURSO", "DEFINITIVA"}
    # A outra verificação do Edital não herda o ato desta.
    assert "CONVOCACAO" in _aguardam_o_ato(edital, ETAPA_PCD)
    with pytest.raises(DomainError, match="sem desfecho"):
        etapas.preparar(edital, etapa_id, etapas.PRELIMINAR, agora=timezone.now())
    _ausencia(cenario, [inscricao], chave="185-ausencia")
    assert resultados_visiveis(inscricao) == []
    # Só se publica com o Edital em andamento, e por isso encerrá-lo espera a publicação (256).
    assert _impede_encerrar(edital) == [pendencias.RESULTADO_POR_DIVULGAR]
    publicador = ator_institucional("publicador", "resultado:publicar")
    # O mapa leva quem publica à preliminar, e não diz que nada depende da Etapa (FR-8715).
    mapa = andamento.do_edital(edital, publicador)
    assert "Heteroidentificação" not in [atencao.etapa for atencao in mapa.atencoes]
    assert _no_mapa(edital, publicador) == [
        ("Publicar o resultado preliminar de Heteroidentificação", andamento.PENDENTE, True)
    ]
    previa = etapas.preparar(edital, etapa_id, etapas.PRELIMINAR, agora=timezone.now())
    argumentos = {
        "actor": publicador,
        "edital_id": edital.pk,
        "etapa_id": etapa_id,
        "autoridade": AUTORIDADE_DA_SUITE,
    }
    rota_da_gestao = reverse("interface:publicar-resultado-da-etapa", args=[edital.pk, etapa_id])
    identificar(client, "publicador", ["publicador"])
    tela = client.get(rota_da_gestao).content.decode()
    assert inscricao.protocolo in tela
    assert "1 inscrição convocada" in tela
    # A convocação pública tem o nome do link que a página da seleção lhe dá (185).
    agenda = client.get(
        reverse("portal:agenda-da-etapa", args=[preliminar_da_agenda(edital, etapa_id)])
    ).content.decode()
    assert "<h1>Convocação para verificação: Heteroidentificação</h1>" in agenda
    confirmacao = {
        "autoridade": str(AUTORIDADE_DA_SUITE),
        "natureza": etapas.PRELIMINAR,
        "assinatura": previa.assinatura,
        "chave": "185-preliminar",
    }
    assert client.post(rota_da_gestao, {**confirmacao, "assinatura": "obsoleta"}).status_code == 409
    resposta = client.post(rota_da_gestao, confirmacao)
    assert resposta.status_code == 302
    preliminar = etapas.vigente(edital, etapa_id)
    assert _aguardam_o_ato(edital, etapa_id) == {"DEFINITIVA"}
    assert _impede_encerrar(edital) == [pendencias.PRAZO_RECURSAL_EM_CURSO]
    assert _no_mapa(edital, publicador) == [
        ("Publicar o resultado definitivo de Heteroidentificação", andamento.AGUARDA, False)
    ]
    assert client.post(rota_da_gestao, confirmacao)["Location"] == resposta["Location"]
    resultado = preliminar.linhas.get().resultado
    assert resultados_visiveis(inscricao)[0]["id"] == resultado.pk
    # O prazo abre no início do período publicado, e não na publicação, que saiu antes dele.
    recurso_publicado = etapas.eventos_do_resultado(preliminar.versao.content, etapa_id)["RECURSO"]
    abre = datetime.fromisoformat(recurso_publicado["startAt"])
    assert abre > preliminar.publicado_em
    assert _janelas_pertinentes(inscricao, None, resultado, timezone.now()) == (
        [(abre, preliminar.recurso_ate)],
        False,
    )
    rota = reverse("portal:resultado-da-etapa", args=[preliminar.pk])
    assert "Segue apenas na ampla concorrência" in client.get(rota).content.decode()
    # O vínculo publicado é a marca do Evento (185, D-001), e o prazo de recurso vem dele.
    marcados = [item for item in preliminar.versao.content["schedule"] if item["stageResult"]]
    assert {
        item["stageResult"]["role"]
        for item in marcados
        if item["stageResult"]["stageId"] == str(etapa_id)
    } == {"CONVOCACAO", "PRELIMINAR", "RECURSO", "DEFINITIVA"}
    # Publicada a preliminar, a Retificação não desliga a publicação própria (FR-8713, SC-3027).
    retificado = copy.deepcopy(preliminar.versao.content)
    next(item for item in retificado["stages"] if item["id"] == str(etapa_id))[
        "ownResultPublication"
    ] = False
    with pytest.raises(DomainError, match="resultado publicado em ato próprio"):
        _recusar_mudanca_de_regime_com_ato_dependente(edital, preliminar.versao.content, retificado)
    assert bytes(preliminar.documento).startswith(b"%PDF")
    # O documento oficial diz o período inteiro do recurso, e não só o fim (FR-8705).
    assert "PRAZO DE RECURSO" in texto_de_pdf_bytes(bytes(preliminar.documento))
    with pytest.raises(DomainError, match=r"prazo de recurso, em \d{2}/\d{2}/\d{4} às"):
        etapas.preparar(edital, etapa_id, etapas.DEFINITIVA, agora=timezone.now())
    pedido = {
        "identidade": IdentidadeDoCandidato(inscricao.identity_subject),
        "inscricao": inscricao,
        "resultado": resultado,
        "fundamentacao": "Peço revisão do desfecho da verificação.",
        "assinatura_do_objeto": str(resultado.pk),
    }
    # Chegar antes do período não é recusado — a regra de toda janela é só o fim, a favor de quem
    # recorre —, mas a peça grava o prazo que o Edital publicou, e não o que a publicação abriu.
    recurso = interpor(**pedido, idempotency_key="185-recurso")
    assert (recurso.janela_abriu_em, recurso.janela_fecha_em) == (abre, preliminar.recurso_ate)
    assert recurso.desfecho_publicado_da_etapa.publicacao_id == preliminar.pk
    admitir(recurso)
    julgar(
        actor=julgador(),
        recurso_id=recurso.pk,
        especie=DecisaoRecurso.Especie.CORRECAO_FIXADA,
        motivacao="A conferência mostrou que a inscrição permanece na reserva.",
        etapa_id=etapa_id,
        sentido="FAVORAVEL",
        assinatura_do_resultado=str(resultado.pk),
        idempotency_key="185-julgamento",
    )
    visivel = resultados_visiveis(inscricao)[0]
    assert visivel["id"] == resultado.pk
    # Antes da definitiva, o titular lê o divulgado e, junto, a correção que o recurso deferiu.
    assert visivel["correcao_a_publicar"]["desfecho"] == "Permanece na reserva"
    assert visivel["correcao_a_publicar"]["protocolo"] == recurso.protocolo
    # Uma inscrição PPI esquecida é chamada por ato individual depois da preliminar, e é avaliada.
    # A definitiva relê a agenda vigente e a inclui; sem isso, ela nunca mais conferiria com os
    # Resultados vigentes, e a classificação do recorte ficaria presa (achado da revisão do #598).
    (esquecida,) = inscrever(
        edital, 1, primeiro=9, perfil=cenario["perfil"], modalidades=MODALIDADE_PPI
    )
    _ausencia(cenario, [esquecida], chave="185-ausencia-esquecida")
    agenda_vigente = etapas.vigentes_da_agenda
    monkeypatch.setattr(
        etapas,
        "vigentes_da_agenda",
        lambda agenda: [*agenda_vigente(agenda), SimpleNamespace(inscricao=esquecida)],
    )
    depois = preliminar.recurso_ate + timedelta(seconds=1)
    monkeypatch.setattr(timezone, "now", lambda: depois)
    assert _impede_encerrar(edital) == [pendencias.CORRECAO_POR_PUBLICAR]
    previa = etapas.preparar(edital, etapa_id, etapas.DEFINITIVA, agora=depois)
    definitiva = etapas.publicar(
        **argumentos,
        natureza=etapas.DEFINITIVA,
        assinatura=previa.assinatura,
        chave="185-definitiva",
    )
    assert definitiva.anterior == preliminar
    assert _impede_encerrar(edital) == []
    assert _aguardam_o_ato(edital, etapa_id) == set()
    assert _no_mapa(edital, publicador) == []
    assert definitiva.linhas.get(inscricao=inscricao).desfecho == "HABILITADA"
    assert definitiva.linhas.get(inscricao=esquecida).desfecho == "RETIRADA_DA_RESERVA"
    assert resultados_visiveis(inscricao)[0]["habilitada"]
    assert client.get(rota).status_code == 200
    conteudo = definitiva.versao.content
    perfil = conteudo["profiles"][0]
    marco = perfil["classificationMilestones"][0]
    marco["drawMethod"]["qualifyingStageId"] = cenario["prova"]
    assert definitivas_do_recorte(edital, conteudo, perfil["id"], marco["id"], MODALIDADE_PPI) == {
        str(etapa_id): str(definitiva.pk)
    }
    with pytest.raises(DomainError, match="Aguarde o resultado definitivo de Verificação PcD"):
        definitivas_do_recorte(edital, conteudo, perfil["id"], marco["id"], MODALIDADE_PCD)
