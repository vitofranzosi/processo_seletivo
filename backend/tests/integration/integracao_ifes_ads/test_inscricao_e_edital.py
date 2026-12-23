"""A inscrição e o Edital chegam ao ifes-ads, e nenhum ato do GPS percebe (210, US1, US2, US4).

Os atos são os reais, praticados pelos comandos da aplicação; o ifes-ads é o servidor falso do
contrato.
"""

from datetime import datetime, timedelta
from unittest import mock

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from processo_seletivo.identidade.application.associacao import associar_credencial
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.integracao_ifes_ads.application import configuracao, descoberta
from processo_seletivo.integracao_ifes_ads.application.envio import enviar_eventos
from processo_seletivo.integracao_ifes_ads.domain import nomes
from processo_seletivo.integracao_ifes_ads.infrastructure import cliente
from processo_seletivo.integracao_ifes_ads.models import EventoDeConversao, ResultadoDaEntrega
from processo_seletivo.processos.models import AtoAdministrativo
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from tests.fixtures.cancelamento import cancelar
from tests.fixtures.candidato import MARIA, registrar
from tests.fixtures.publicacao import publish_original, retify
from tests.integration.integracao_ifes_ads.servidor import porta_fechada

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

CHAVES_DO_EDITAL = {"id", "numero", "ano", "titulo", "unidade", "situacao"}


def _por_tipo(servidor, tipo):
    return [corpo for corpo in servidor.recebidos if corpo["tipo"] == tipo]


# ---------------------------------------------------------------------------
# US1: a inscrição enviada e cancelada
# ---------------------------------------------------------------------------


def test_a_inscricao_enviada_chega_com_o_cpf_e_os_emails(ligada, enviada):
    resumo = enviar_eventos()

    assert resumo.tentadas == 2
    assert resumo.resultados == {nomes.ACEITO: 2}
    assert not resumo.alertas
    assert ligada.tipos() == [nomes.EDITAL_ATUALIZADO, nomes.INSCRICAO_ENVIADA]
    [corpo] = _por_tipo(ligada, nomes.INSCRICAO_ENVIADA)
    inscricao = Inscricao.objects.get(pk=enviada.pk)
    assert set(corpo) == {
        "versao",
        "id_evento",
        "tipo",
        "ocorrido_em",
        "inscricao",
        "edital",
        "candidato",
    }
    assert corpo["versao"] == 1
    assert corpo["candidato"] == {"cpf": "12345678909", "emails": ["m@ex.br"]}
    assert corpo["inscricao"]["id"] == str(inscricao.id)
    assert set(corpo["inscricao"]["perfil"]) == {"id", "nome"}
    assert corpo["inscricao"]["perfil"]["id"] == str(inscricao.profile_id)
    assert corpo["inscricao"]["perfil"]["nome"]
    assert set(corpo["edital"]) == CHAVES_DO_EDITAL
    assert corpo["edital"]["id"] == str(inscricao.edital_id)
    assert corpo["edital"]["situacao"] == "PUBLICADO"
    ocorrido = datetime.fromisoformat(corpo["ocorrido_em"])
    assert ocorrido == inscricao.submitted_at
    assert ocorrido.utcoffset() is not None
    cabecalho = ligada.cabecalhos[1]
    assert cabecalho["X-IfesAds-Cliente"] == "processo-seletivo"
    assert cabecalho["Content-Type"] == "application/json; charset=utf-8"


def test_a_segunda_execucao_nao_reenvia_o_que_foi_entregue(ligada, enviada):
    enviar_eventos()
    segunda = enviar_eventos()

    assert segunda.descobertos == 0
    assert segunda.tentadas == 0
    assert len(ligada.recebidos) == 2


def test_o_cancelamento_chega_sem_dado_pessoal_e_depois_do_envio(ligada, enviada):
    """Os dois saem na ordem dos atos, ainda que o envio não tenha sido entregue antes."""
    cancelar(Inscricao.objects.get(pk=enviada.pk))

    enviar_eventos()

    assert ligada.tipos() == [
        nomes.EDITAL_ATUALIZADO,
        nomes.INSCRICAO_ENVIADA,
        nomes.INSCRICAO_CANCELADA,
    ]
    [corpo] = _por_tipo(ligada, nomes.INSCRICAO_CANCELADA)
    assert set(corpo) == {"versao", "id_evento", "tipo", "ocorrido_em", "inscricao"}
    assert corpo["inscricao"] == {"id": str(enviada.pk)}


def test_os_emails_sao_os_confirmados_no_momento_do_envio(ligada, enviada):
    """Confirmado depois da inscrição e antes da entrega, o e-mail vai (casos-limite)."""
    associar_credencial(registrar(MARIA), "maria.outra@ex.br", "Maria.Outra@ex.br")

    enviar_eventos()

    [corpo] = _por_tipo(ligada, nomes.INSCRICAO_ENVIADA)
    assert corpo["candidato"]["emails"] == ["m@ex.br", "maria.outra@ex.br"]


def test_o_conteudo_nao_e_guardado(ligada, enviada):
    """FR-11413: o registro sabe o ato e o resultado, e nada do que foi enviado."""
    enviar_eventos()

    evento = EventoDeConversao.objects.get(tipo=nomes.INSCRICAO_ENVIADA)
    assert evento.origem_id == enviada.pk
    assert evento.tipo_origem == nomes.INSCRICAO
    resultado = ResultadoDaEntrega.objects.get(tentativa__evento=evento)
    assert (resultado.resultado, resultado.codigo_http, resultado.codigo_erro) == (
        nomes.ACEITO,
        202,
        "",
    )
    assert resultado.proxima_em is None


# ---------------------------------------------------------------------------
# US4: o retrato do Edital
# ---------------------------------------------------------------------------


def test_o_edital_publicado_chega_com_o_retrato_publicado(ligada, selecao):
    enviar_eventos()

    [corpo] = _por_tipo(ligada, nomes.EDITAL_ATUALIZADO)
    versao = VersaoConsolidada.objects.select_related("source_publication").get(edital=selecao)
    assert corpo["edital"] == {
        "id": str(selecao.id),
        "numero": str(versao.content["number"]),
        "ano": versao.content["year"],
        "titulo": versao.content["title"],
        "unidade": versao.source_publication.unidade_nome,
        "situacao": "PUBLICADO",
    }
    assert corpo["edital"]["unidade"], "a unidade publicada vai junto"


def test_a_retificacao_que_muda_o_titulo_manda_um_retrato_novo(
    ligada, api_client, manager_headers, process_payload
):
    edital = publish_original(api_client, manager_headers, process_payload)
    enviar_eventos()
    retify(
        api_client,
        edital,
        [{"targetPath": "/title", "operation": "REPLACE", "newValue": "Título retificado"}],
    )

    enviar_eventos()

    titulos = [corpo["edital"]["titulo"] for corpo in _por_tipo(ligada, nomes.EDITAL_ATUALIZADO)]
    assert titulos[-1] == "Título retificado"
    assert len(titulos) == 2


def test_a_versao_rematerializada_nao_gera_evento(ligada, selecao):
    """Uma retificação refaz a versão de uma vigência futura: só a mais nova vale (D-003)."""
    original = VersaoConsolidada.objects.get(edital=selecao)
    refeita = VersaoConsolidada.objects.create(
        edital=selecao,
        valid_from=original.valid_from,
        materialized_at=original.materialized_at + timedelta(seconds=1),
        source_publication=original.source_publication,
        content={**original.content, "title": "Refeita"},
        canonical_content=original.canonical_content,
        content_hash=original.content_hash,
        applied_publications=original.applied_publications,
    )

    enviar_eventos()

    [corpo] = _por_tipo(ligada, nomes.EDITAL_ATUALIZADO)
    assert corpo["edital"]["titulo"] == "Refeita"
    assert EventoDeConversao.objects.get().origem_id == refeita.id


@pytest.mark.parametrize(
    ("operacao", "situacao"), [("ENCERRAR", "ENCERRADO"), ("CANCELAR", "CANCELADO")]
)
def test_encerramento_e_cancelamento_mandam_a_nova_situacao(ligada, selecao, operacao, situacao):
    """O fato mora no ato append-only, e não na coluna mutável (D-003)."""
    ato = AtoAdministrativo.objects.create(
        aggregate_type="Edital",
        aggregate_id=selecao.id,
        operation=operacao,
        actor_subject="carlos",
        reason="Fim do certame.",
        occurred_at=timezone.now(),
    )

    enviar_eventos()

    assert ligada.tipos() == [nomes.EDITAL_ATUALIZADO, nomes.EDITAL_ATUALIZADO]
    ultimo = ligada.recebidos[-1]
    assert ultimo["edital"]["situacao"] == situacao
    assert ultimo["edital"]["id"] == str(selecao.id)
    assert datetime.fromisoformat(ultimo["ocorrido_em"]) == ato.occurred_at


def test_o_edital_nunca_publicado_nao_gera_evento_ao_ser_cancelado(ligada, selecao):
    AtoAdministrativo.objects.create(
        aggregate_type="Edital",
        aggregate_id=selecao.processo_id,
        operation="CANCELAR",
        actor_subject="carlos",
        reason="Nunca publicado.",
        occurred_at=timezone.now(),
    )

    enviar_eventos()

    assert ligada.tipos() == [nomes.EDITAL_ATUALIZADO]


# ---------------------------------------------------------------------------
# O marco, a chave e a configuração (FR-11406, FR-11421, FR-11422)
# ---------------------------------------------------------------------------


def test_ato_anterior_ao_marco_nunca_gera_evento(ligada, enviada, settings):
    settings.IFES_ADS_CONVERSOES_DESDE = (timezone.now() + timedelta(seconds=1)).isoformat()

    resumo = enviar_eventos()

    assert resumo.descobertos == 0
    assert ligada.recebidos == []


def test_desligada_nada_se_envia_e_nada_se_perde(ligada, enviada, settings):
    settings.IFES_ADS_CONVERSOES = False

    resumo = enviar_eventos()

    assert resumo.desligada
    assert ligada.recebidos == []
    assert not EventoDeConversao.objects.exists()

    settings.IFES_ADS_CONVERSOES = True
    religada = enviar_eventos()
    assert religada.resultados == {nomes.ACEITO: 2}


def test_o_comando_desligado_sai_com_zero(settings, capsys):
    settings.IFES_ADS_CONVERSOES = False
    call_command("enviar_eventos_ao_ifes_ads")
    assert "desligada" in capsys.readouterr().out


def test_o_comando_incompleto_recusa_nomeando_o_item(ligada, settings):
    settings.IFES_ADS_CONVERSOES_SEGREDO_ARQUIVO = ""
    with pytest.raises(CommandError) as recusa:
        call_command("enviar_eventos_ao_ifes_ads")
    assert "IFES_ADS_CONVERSOES_SEGREDO_ARQUIVO" in str(recusa.value)
    assert ligada.url not in str(recusa.value)


# ---------------------------------------------------------------------------
# US2: nenhum ato espera pelo ifes-ads (FR-11400, SC-5200)
# ---------------------------------------------------------------------------


def test_os_atos_nao_chamam_o_ifes_ads(ligada, inscricao_de_maria):
    """Enviar e cancelar com a integração ligada: nenhuma chamada, nenhum evento registrado."""
    from tests.fixtures.cancelamento import enviar

    def proibido(**_):
        raise AssertionError("um ato chamou o ifes-ads")

    with mock.patch.object(cliente, "enviar", proibido):
        enviada = enviar(inscricao_de_maria)
        cancelar(Inscricao.objects.get(pk=enviada.pk))

    assert ligada.recebidos == []
    assert not EventoDeConversao.objects.exists()
    assert Inscricao.objects.get(pk=enviada.pk).status == Inscricao.Status.CANCELADA


def test_com_o_ifes_ads_fora_do_ar_o_ato_conclui_e_a_execucao_so_registra(
    ligada, settings, inscricao_de_maria
):
    from tests.fixtures.cancelamento import enviar

    settings.IFES_ADS_CONVERSOES_URL = porta_fechada()
    enviada = enviar(inscricao_de_maria)
    assert enviada.protocolo

    resumo = enviar_eventos()

    assert resumo.resultados == {nomes.INDISPONIVEL: 2}
    assert not resumo.alertas, "indisponibilidade comum não alerta"
    resultados = ResultadoDaEntrega.objects.all()
    assert {r.codigo_erro.split(":")[0] for r in resultados} == {"URLError"}
    assert all(r.proxima_em > r.registrado_em for r in resultados)


def test_configuracao_lida_nao_traz_o_segredo_na_representacao(ligada):
    lida = configuracao.ler()
    assert "segredo-de-teste" not in repr(lida)


def test_a_descoberta_registra_cada_ato_uma_vez(ligada, enviada):
    desde = configuracao.ler().desde
    primeira = descoberta.descobrir(desde=desde)
    segunda = descoberta.descobrir(desde=desde)

    assert (primeira, segunda) == (2, 0)
    assert EventoDeConversao.objects.count() == 2


def test_a_execucao_so_le_as_tabelas_dos_atos(ligada, enviada):
    """FR-11401: nenhuma trava de linha e nenhuma escrita fora das tabelas da própria integração."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    with CaptureQueriesContext(connection) as capturadas:
        resumo = enviar_eventos()

    assert resumo.tentadas == 2
    sqls = [consulta["sql"].upper() for consulta in capturadas.captured_queries]
    assert not [sql for sql in sqls if "FOR UPDATE" in sql or "FOR SHARE" in sql]
    assert any(sql.lstrip().startswith("INSERT") for sql in sqls), "a captura vê as escritas"
    escritas = [
        sql
        for sql in sqls
        if sql.lstrip().startswith(("INSERT", "UPDATE", "DELETE"))
        and "INTEGRACAO_IFES_ADS_" not in sql.split("(")[0]
    ]
    assert escritas == [], escritas


def test_a_retificacao_futura_de_edital_cancelado_nao_o_reabre(ligada, selecao):
    """A versão que passaria a valer depois do cancelamento não chega como `PUBLICADO`."""
    original = VersaoConsolidada.objects.get(edital=selecao)
    agora = timezone.now()
    futura = VersaoConsolidada.objects.create(
        edital=selecao,
        valid_from=agora + timedelta(hours=1),
        materialized_at=agora,
        source_publication=original.source_publication,
        content={**original.content, "title": "Futura"},
        canonical_content=original.canonical_content,
        content_hash=original.content_hash,
        applied_publications=original.applied_publications,
    )
    AtoAdministrativo.objects.create(
        aggregate_type="Edital",
        aggregate_id=selecao.id,
        operation="CANCELAR",
        actor_subject="carlos",
        reason="Cancelado antes da retificação valer.",
        occurred_at=agora,
    )
    enviar_eventos()

    depois = agora + timedelta(hours=2)
    with mock.patch.object(timezone, "now", lambda: depois):
        enviar_eventos()

    situacoes = [c["edital"]["situacao"] for c in _por_tipo(ligada, nomes.EDITAL_ATUALIZADO)]
    assert situacoes == ["PUBLICADO", "CANCELADO"]
    assert not EventoDeConversao.objects.filter(origem_id=futura.id).exists()
