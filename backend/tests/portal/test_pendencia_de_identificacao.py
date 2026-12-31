"""A pendência de identificação dita, destacada e alcançada (191, US1 a US3).

O caso é o da `182`, montado como a detecção o abre: Maria e outra identidade com o mesmo CPF no
mesmo Edital. Os testes medem o que Maria lê e por onde é levada; a regra do caso não muda.
"""

import json
from copy import deepcopy
from datetime import datetime, time, timedelta
from types import SimpleNamespace

import pytest
from django.db import connection, transaction
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.coincidencias.application.evidencias import (
    INSTRUCOES,
    acoes_por_inscricao,
    pendencias_de_identificacao,
)
from processo_seletivo.coincidencias.models import EvidenciaDeIdentificacao
from processo_seletivo.portal.identidade import CHAVE_IDENTIFICACAO_MOSTRADA
from tests.builders.coincidencias import caso_com_solicitacao
from tests.fixtures.cancelamento import cancelar, fechar_o_prazo
from tests.fixtures.candidato import JOAO, MARIA, identificar, pdf

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

#: O que o candidato não lê, em nenhuma tela do caso (UX-1161): a outra inscrição pode ser dele.
PALAVRAS_PROIBIDAS = ("coincid", "duplic", "outra pessoa", "fraude", "irregular")


def _identificacao(cenario):
    return reverse("portal:identificacao", args=[cenario.inscricao.id])


def _lista(client, **params):
    return client.get(reverse("portal:inscricoes"), params)


def _ja_viu(client):
    sessao = client.session
    sessao[CHAVE_IDENTIFICACAO_MOSTRADA] = True
    sessao.save()


def _enviar_documento(client, cenario):
    return client.post(
        _identificacao(cenario),
        {"tipo": EvidenciaDeIdentificacao.Tipo.DOCUMENTO_COM_FOTO, "arquivo": pdf("rg.pdf")},
        follow=True,
    )


def _republicar(versao, conteudo):
    """O snapshot publicado é append-only: como `republicar`, só com os gatilhos desligados."""
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL session_replication_role = replica")
        cursor.execute(
            f"UPDATE {versao._meta.db_table} SET content = %s::jsonb WHERE id = %s",
            [json.dumps(conteudo), versao.id],
        )


def _prazo(cenario, quando):
    """O fim do envio de Maria: o período de inscrições que a solicitação aponta (193)."""
    versao = cenario.solicitacao.versao_consolidada
    conteudo = deepcopy(versao.content)
    for evento in conteudo["schedule"]:
        if str(evento.get("id")) == str(cenario.solicitacao.evento_id_publicado):
            evento["endAt"] = quando.isoformat()
    _republicar(versao, conteudo)


# ---------------------------------------------------------------------------
# US1 — o motivo, o destaque e o que não se diz
# ---------------------------------------------------------------------------


def test_a_tela_abre_pelo_bloco_de_acao_com_o_motivo(client, caso_de_cpf_da_maria):
    """FR-9300, FR-9303, FR-9310: o bloco de atenção vem antes de tudo, com motivo e envio."""
    identificar(client, MARIA)

    corpo = client.get(_identificacao(caso_de_cpf_da_maria)).content.decode()

    bloco = corpo.index('class="acao-da-pessoa"')
    assert bloco < corpo.index("Por que isso aconteceu")
    assert "Confirme sua identidade" in corpo
    assert "aparece em mais de uma inscrição enviada neste" in corpo
    assert "feitas com e-mails diferentes" in corpo
    assert "Enviar documento" in corpo
    assert "Sua inscrição continua enviada" in corpo
    assert "não a cancela nem a invalida" in corpo


def test_a_tela_orienta_quem_fez_e_quem_nao_reconhece(client, caso_de_cpf_da_maria):
    """FR-9302: os dois casos, sem presumir nenhum."""
    identificar(client, MARIA)

    corpo = client.get(_identificacao(caso_de_cpf_da_maria)).content.decode()

    assert "Se você fez mais de uma inscrição" in corpo
    assert "Se você não reconhece outra inscrição" in corpo


def test_a_instrucao_vem_depois_do_motivo_e_e_a_do_sistema(client, caso_de_cpf_da_maria):
    """FR-9306, emendada pela `193` (FR-9552): a instrução é do sistema, não da regra legada."""
    versao = caso_de_cpf_da_maria.solicitacao.versao_consolidada
    conteudo = deepcopy(versao.content)
    conteudo["coincidentCpfRule"] = {
        **(conteudo.get("coincidentCpfRule") or {}),
        "instructions": "Envie a carteira de identidade.",
    }
    _republicar(versao, conteudo)
    identificar(client, MARIA)

    corpo = client.get(_identificacao(caso_de_cpf_da_maria)).content.decode()

    assert corpo.index("feitas com e-mails diferentes") < corpo.index(INSTRUCOES)
    assert "Envie a carteira de identidade." not in corpo


def test_documento_recebido_sai_da_moldura_de_acao(client, caso_de_cpf_da_maria):
    """FR-9311: o que já foi feito é situação neutra, e a substituição continua possível."""
    identificar(client, MARIA)

    corpo = _enviar_documento(client, caso_de_cpf_da_maria).content.decode()

    assert 'class="acao-da-pessoa"' not in corpo
    assert 'class="situacao-da-identificacao"' in corpo
    assert "Documento recebido" in corpo
    assert "Enviar outro arquivo" in corpo


def test_prazo_vencido_e_situacao_neutra(client, caso_de_cpf_da_maria):
    """FR-9311: o prazo vencido não pede nada, e não parece que ainda dá tempo."""
    _prazo(caso_de_cpf_da_maria, timezone.now() - timedelta(days=1))
    identificar(client, MARIA)

    corpo = client.get(_identificacao(caso_de_cpf_da_maria)).content.decode()

    assert 'class="acao-da-pessoa"' not in corpo
    assert "Prazo de envio encerrado" in corpo
    assert "Enviar documento" not in corpo


def test_prazo_proximo_leva_a_marca_de_urgencia(client, caso_de_cpf_da_maria):
    """FR-9312: a urgência é a da vitrine, menos de três dias, contados no calendário."""
    amanha = timezone.localdate() + timedelta(days=1)
    _prazo(
        caso_de_cpf_da_maria,
        timezone.make_aware(datetime.combine(amanha, time(23, 0))),
    )
    identificar(client, MARIA)

    corpo = client.get(_identificacao(caso_de_cpf_da_maria)).content.decode()

    assert 'class="prazo urgente"' in corpo
    assert "Falta 1 dia." in corpo


def test_caso_dissolvido_nao_pede_nem_explica(client, selecao):
    """FR-9311: o dissolvido é neutro, sem motivo nem cancelamento (a `190` não conta por quê)."""
    cenario = caso_com_solicitacao(selecao, outra_identidade=None)
    identificar(client, MARIA)

    corpo = client.get(_identificacao(cenario)).content.decode()

    assert "Nada a fazer" in corpo
    assert 'class="acao-da-pessoa"' not in corpo
    assert "e-mails diferentes" not in corpo
    assert "Cancelar esta inscrição" not in corpo


def test_minhas_inscricoes_nomeia_a_acao(client, caso_de_cpf_da_maria):
    """FR-9304, FR-9313: o selo e a ação dizem o que fazer, com a moldura de atenção."""
    identificar(client, MARIA)
    _ja_viu(client)

    corpo = _lista(client).content.decode()

    assert "Ação de identificação" not in corpo
    assert "Confirme sua identidade" in corpo
    assert "Enviar documento de identificação" in corpo
    assert "selo-da-inscricao atencao" in corpo


def test_o_comprovante_diz_para_onde_o_link_leva(client, caso_de_cpf_da_maria):
    """FR-9305: o texto dizia "Minhas inscrições" e levava à tela da pendência."""
    identificar(client, MARIA)

    corpo = client.get(
        reverse("portal:comprovante", args=[caso_de_cpf_da_maria.inscricao.id])
    ).content.decode()

    destino = _identificacao(caso_de_cpf_da_maria)
    assert f'<a href="{destino}">Ver a ação de identificação e o prazo</a>' in corpo


@pytest.mark.parametrize("tela", ["identificacao", "inscricoes", "comprovante", "acompanhamento"])
def test_nenhuma_tela_do_caso_expoe_a_outra_inscricao(client, caso_de_cpf_da_maria, tela):
    """FR-9301, SC-3172, UX-1161: a existência, e nada além — nem o vocabulário que acusa."""
    outra = caso_de_cpf_da_maria.outra
    identificar(client, MARIA)
    _ja_viu(client)
    rota = (
        reverse("portal:inscricoes")
        if tela == "inscricoes"
        else reverse(f"portal:{tela}", args=[caso_de_cpf_da_maria.inscricao.id])
    )

    corpo = client.get(rota).content.decode()

    assert outra.protocolo not in corpo
    assert outra.email not in corpo
    assert outra.nome not in corpo
    assert outra.identity_subject not in corpo
    assert str(outra.id) not in corpo
    visivel = corpo.lower()
    for palavra in PALAVRAS_PROIBIDAS:
        assert palavra not in visivel, palavra


# ---------------------------------------------------------------------------
# US2 — levar à pendência uma vez por acesso
# ---------------------------------------------------------------------------


def test_a_primeira_abertura_leva_a_pendencia(client, caso_de_cpf_da_maria):
    """FR-9320, SC-3170: sem clique a mais."""
    identificar(client, MARIA)

    resposta = _lista(client)

    assert resposta.status_code == 302
    assert resposta["Location"] == _identificacao(caso_de_cpf_da_maria)


def test_a_segunda_abertura_mostra_a_lista_com_o_bloco_do_topo(client, caso_de_cpf_da_maria):
    """FR-9321: depois do desvio, a lista; a pendência continua no topo, com o caminho."""
    identificar(client, MARIA)
    _lista(client)

    resposta = _lista(client)
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert corpo.index('class="acao-da-pessoa pendencias-de-identificacao"') < corpo.index(
        'class="selecoes minhas-inscricoes"'
    )
    assert _identificacao(caso_de_cpf_da_maria) in corpo


def test_abrir_a_pendencia_por_outro_caminho_conta_como_ter_visto(client, caso_de_cpf_da_maria):
    """D-002: quem chegou pela ação do cartão não é levado de volta à mesma tela."""
    identificar(client, MARIA)
    client.get(_identificacao(caso_de_cpf_da_maria))

    assert _lista(client).status_code == 200


def test_ver_todas_nao_redireciona(client, caso_de_cpf_da_maria):
    """FR-9324: o caminho da tela da pendência para a lista não volta à tela."""
    identificar(client, MARIA)

    assert _lista(client, todas=1).status_code == 200
    assert _lista(client).status_code == 200


def test_a_tela_da_pendencia_oferece_ver_todas(client, caso_de_cpf_da_maria):
    identificar(client, MARIA)

    corpo = client.get(_identificacao(caso_de_cpf_da_maria)).content.decode()

    assert f'href="{reverse("portal:inscricoes")}?todas=1"' in corpo
    assert "Ver todas as minhas inscrições" in corpo


def test_entrar_de_novo_zera_a_marca(client, caso_de_cpf_da_maria):
    """US2-3, D-002: `cycle_key` preserva a sessão, e a marca do acesso anterior iria junto."""
    from processo_seletivo.portal.identidade import abrir_sessao
    from tests.fixtures.candidato import registrar

    identificar(client, MARIA)
    _lista(client)
    requisicao = SimpleNamespace(session=client.session)
    assert requisicao.session.get(CHAVE_IDENTIFICACAO_MOSTRADA)

    abrir_sessao(requisicao, registrar(MARIA), provado_em=timezone.now())

    assert CHAVE_IDENTIFICACAO_MOSTRADA not in requisicao.session


def test_sair_zera_a_marca(client, caso_de_cpf_da_maria):
    identificar(client, MARIA)
    _lista(client)

    client.post(reverse("portal:sair"))

    assert CHAVE_IDENTIFICACAO_MOSTRADA not in client.session


def test_sem_pendencia_a_lista_abre(client, caso_de_cpf_da_maria):
    """US2-4: documento já recebido não é pendência."""
    identificar(client, MARIA)
    _enviar_documento(client, caso_de_cpf_da_maria)
    sessao = client.session
    sessao.pop(CHAVE_IDENTIFICACAO_MOSTRADA, None)
    sessao.save()

    resposta = _lista(client)

    assert resposta.status_code == 200
    assert "pendencias-de-identificacao" not in resposta.content.decode()


def test_caso_dissolvido_nao_redireciona(client, selecao):
    caso_com_solicitacao(selecao, outra_identidade=None)
    identificar(client, MARIA)

    assert _lista(client).status_code == 200


def test_outro_destino_nao_e_desviado_nem_consome_a_marca(client, caso_de_cpf_da_maria):
    """FR-9323: o comprovante abre, e a primeira abertura da lista ainda desvia."""
    identificar(client, MARIA)

    comprovante = client.get(
        reverse("portal:comprovante", args=[caso_de_cpf_da_maria.inscricao.id])
    )

    assert comprovante.status_code == 200
    assert _lista(client).status_code == 302


def test_quem_nao_tem_caso_nao_e_desviado(client, caso_de_cpf_da_maria):
    """FR-9325: a pendência de Maria não alcança João."""
    identificar(client, JOAO)

    assert _lista(client).status_code == 200
    assert client.get(_identificacao(caso_de_cpf_da_maria)).status_code == 404


def test_duas_pendencias_o_prazo_mais_proximo_primeiro():
    """FR-9322: prazo mais próximo; sem prazo depois; no empate, a mais recente."""
    agora = timezone.now()
    antiga = SimpleNamespace(id="antiga", submitted_at=agora - timedelta(days=3))
    recente = SimpleNamespace(id="recente", submitted_at=agora - timedelta(days=1))
    acoes = {
        antiga.id: {"pode_enviar": True, "prazo": agora + timedelta(days=5)},
        recente.id: {"pode_enviar": True, "prazo": agora + timedelta(days=2)},
    }

    assert [
        item["inscricao_id"] for item in pendencias_de_identificacao(acoes, [antiga, recente])
    ] == [
        recente.id,
        antiga.id,
    ]

    acoes[recente.id]["prazo"] = None
    assert pendencias_de_identificacao(acoes, [antiga, recente])[0]["inscricao_id"] == antiga.id

    acoes[recente.id]["prazo"] = acoes[antiga.id]["prazo"]
    assert pendencias_de_identificacao(acoes, [antiga, recente])[0]["inscricao_id"] == recente.id

    acoes[antiga.id]["pode_enviar"] = False
    assert [
        item["inscricao_id"] for item in pendencias_de_identificacao(acoes, [antiga, recente])
    ] == [recente.id]


def test_o_rotulo_do_prazo_vencido_nao_parece_pendencia(caso_de_cpf_da_maria):
    """FR-9304: sem documento e sem prazo, o selo diz que acabou."""
    _prazo(caso_de_cpf_da_maria, timezone.now() - timedelta(hours=1))

    acoes = acoes_por_inscricao(
        [caso_de_cpf_da_maria.inscricao], identity_subject=MARIA.subject, agora=timezone.now()
    )

    assert acoes[caso_de_cpf_da_maria.inscricao.id]["rotulo"] == "Identificação: prazo encerrado"


# ---------------------------------------------------------------------------
# US3 — o cancelamento como saída
# ---------------------------------------------------------------------------


def test_na_janela_a_tela_oferece_o_cancelamento(client, caso_de_cpf_da_maria):
    """FR-9330, FR-9331: secundário, depois do envio, com o que o cancelamento faz e não faz."""
    identificar(client, MARIA)

    corpo = client.get(_identificacao(caso_de_cpf_da_maria)).content.decode()

    destino = reverse("portal:cancelar-inscricao", args=[caso_de_cpf_da_maria.inscricao.id])
    assert f'href="{destino}"' in corpo
    assert corpo.index("Enviar documento") < corpo.index("Cancelar esta inscrição")
    assert "O cancelamento é definitivo" in corpo
    assert "não muda a inscrição feita com o outro e-mail" in corpo


def test_fora_da_janela_o_cancelamento_nao_aparece(client, caso_de_cpf_da_maria, monkeypatch):
    """FR-9332: nem o link, nem a explicação de que já não dá."""
    fechar_o_prazo(monkeypatch)
    identificar(client, MARIA)

    corpo = client.get(_identificacao(caso_de_cpf_da_maria)).content.decode()

    assert "Cancelar esta inscrição" not in corpo
    assert "Se você não quer esta inscrição" not in corpo


def test_o_link_leva_as_consequencias_da_190(client, caso_de_cpf_da_maria):
    """FR-9333: o fluxo é o da `190`, que começa pelas consequências e não altera nada."""
    identificar(client, MARIA)

    resposta = client.get(
        reverse("portal:cancelar-inscricao", args=[caso_de_cpf_da_maria.inscricao.id])
    )

    assert resposta.status_code == 200
    assert "Voltar sem cancelar" in resposta.content.decode()


def test_depois_do_cancelamento_a_pendencia_some(client, caso_de_cpf_da_maria):
    """FR-9334, SC-3175: sem outra inscrição no caso, nada pende e nada desvia."""
    desfecho = cancelar(caso_de_cpf_da_maria.inscricao)
    assert desfecho.cancelada
    identificar(client, MARIA)

    resposta = _lista(client)

    assert resposta.status_code == 200
    assert "pendencias-de-identificacao" not in resposta.content.decode()


# ---------------------------------------------------------------------------
# Revisão do PR #610
# ---------------------------------------------------------------------------


def test_documento_reaproveitado_nao_e_pendencia_na_lista_nem_na_tela(
    client, caso_de_cpf_da_maria, monkeypatch
):
    """D-001: a lista e a tela fazem a mesma pergunta. A lista ignorava o reaproveitado e levava a
    uma tela que dizia "Documento já recebido", sem formulário."""
    monkeypatch.setattr(
        "processo_seletivo.coincidencias.application.evidencias.documentos_reaproveitaveis",
        lambda **_: [object()],
    )
    identificar(client, MARIA)

    lista = _lista(client)
    tela = client.get(_identificacao(caso_de_cpf_da_maria)).content.decode()

    assert lista.status_code == 200
    assert "pendencias-de-identificacao" not in lista.content.decode()
    assert "Documento recebido" in lista.content.decode()
    assert "Documento já recebido" in tela
    assert 'class="acao-da-pessoa"' not in tela


def test_ver_um_caso_sem_pendencia_nao_consome_o_desvio(client, caso_de_cpf_da_maria):
    """FR-9323: só a pendência vista conta; o caso já resolvido não apaga o desvio para outro."""
    _prazo(caso_de_cpf_da_maria, timezone.now() - timedelta(days=1))
    identificar(client, MARIA)

    client.get(_identificacao(caso_de_cpf_da_maria))

    assert CHAVE_IDENTIFICACAO_MOSTRADA not in client.session


def test_a_oferta_de_cancelamento_le_a_versao_vigente(client, caso_de_cpf_da_maria, monkeypatch):
    """FR-9330: a pergunta é a do comando, sobre a versão vigente, e não a aceita no envio — que
    não vê a Retificação que estendeu ou encurtou o período."""
    from processo_seletivo.inscricoes.application import cancelamento

    original = cancelamento.admissao
    lidas = []

    def espiar(inscricao, *, agora, conteudo=None):
        lidas.append(conteudo)
        return original(inscricao, agora=agora, conteudo=conteudo)

    monkeypatch.setattr(cancelamento, "admissao", espiar)
    identificar(client, MARIA)

    client.get(_identificacao(caso_de_cpf_da_maria))

    assert lidas == [None]


def test_envio_depois_do_prazo_diz_a_recusa(client, caso_de_cpf_da_maria):
    """A recusa não some com o formulário: o prazo venceu entre abrir a tela e enviar."""
    _prazo(caso_de_cpf_da_maria, timezone.now() - timedelta(minutes=1))
    identificar(client, MARIA)

    corpo = _enviar_documento(client, caso_de_cpf_da_maria).content.decode()

    assert "O prazo para enviar este documento terminou" in corpo
    assert not EvidenciaDeIdentificacao.objects.exists()


@pytest.mark.parametrize(
    ("agora", "prazo", "dias"),
    [
        # 23 horas antes, mas no dia seguinte: falta 1 dia, e não "Último dia."
        ((2026, 12, 16, 18), (2026, 12, 17, 17), 1),
        ((2026, 12, 16, 8), (2026, 12, 16, 23), 0),
        ((2026, 12, 16, 23), (2026, 12, 19, 1), 3),
    ],
)
def test_os_dias_do_prazo_sao_do_calendario(agora, prazo, dias):
    from processo_seletivo.portal.views import _dias_de_calendario_ate

    def instante(ano, mes, dia, hora):
        return timezone.make_aware(datetime(ano, mes, dia, hora))

    assert _dias_de_calendario_ate(instante(*prazo), instante(*agora)) == dias
