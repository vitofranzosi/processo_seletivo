"""A entrega, as falhas e a operação (210, US2, US5; FR-11415 a FR-11425, SC-5203, SC-5205).

O tempo anda por `timezone.now`, e só ele: o horário assinado de cada requisição é o do relógio
real, e o servidor falso o confere contra a janela de verdade.
"""

import logging
from contextlib import contextmanager
from datetime import timedelta
from unittest import mock

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.utils import timezone

from processo_seletivo.integracao_ifes_ads import models
from processo_seletivo.integracao_ifes_ads.application import liberacao, situacao
from processo_seletivo.integracao_ifes_ads.application.envio import enviar_eventos
from processo_seletivo.integracao_ifes_ads.domain import nomes
from processo_seletivo.integracao_ifes_ads.models import (
    EventoDeConversao,
    LiberacaoDeEventos,
    ResultadoDaEntrega,
    SinalDeAlerta,
    TentativaDeEntrega,
)

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

_AGORA_REAL = timezone.now


@contextmanager
def daqui_a(delta):
    with mock.patch.object(timezone, "now", lambda: _AGORA_REAL() + delta):
        yield


def _resultados(tipo=None):
    filtro = {"tentativa__evento__tipo": tipo} if tipo else {}
    return list(
        ResultadoDaEntrega.objects.filter(**filtro)
        .order_by("tentativa__evento__ocorrido_em", "tentativa__numero")
        .values_list("resultado", flat=True)
    )


# ---------------------------------------------------------------------------
# A tabela de respostas, pelo fio (FR-11415)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("codigo", "corpo", "resultado", "alerta"),
    [
        (200, {"situacao": "ja_recebido"}, nomes.JA_RECEBIDO, False),
        (401, {"erro": "horario_fora_da_janela"}, nomes.FORA_DA_JANELA, True),
        (401, {"erro": "assinatura_invalida"}, nomes.RECUSADO, True),
        (400, {"erro": "payload_invalido", "campos": ["edital.titulo"]}, nomes.RECUSADO, True),
        (413, {"erro": "corpo_grande_demais"}, nomes.RECUSADO, True),
        (503, {"erro": "integracao_desligada"}, nomes.INDISPONIVEL, False),
        (500, {"erro": "erro_interno"}, nomes.INDISPONIVEL, False),
        (302, b"", nomes.RECUSADO, True),
        (200, b"<html>portal</html>", nomes.RECUSADO, True),
    ],
)
def test_cada_resposta_e_classificada_e_alerta_quando_deve(
    ligada, selecao, codigo, corpo, resultado, alerta
):
    ligada.responder((codigo, corpo))

    resumo = enviar_eventos()

    assert _resultados() == [resultado]
    assert bool(resumo.alertas) is alerta, "SC-5205: o alerta sai na mesma execução"
    gravado = ResultadoDaEntrega.objects.get()
    assert gravado.codigo_http == codigo
    assert (gravado.proxima_em is not None) is (resultado in nomes.TEMPORARIAS)


def test_a_assinatura_errada_e_recusada_e_o_comando_sinaliza(ligada, selecao, settings, tmp_path):
    """O segredo trocado no ifes-ads e esquecido no GPS (US5)."""
    outro = tmp_path / "outro"
    outro.write_text("x" * 40, encoding="utf-8")
    settings.INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO = str(outro)

    with pytest.raises(CommandError) as alerta:
        call_command("enviar_eventos_ao_ifes_ads")

    assert "1 recusado" in str(alerta.value)
    gravado = ResultadoDaEntrega.objects.get()
    assert (gravado.resultado, gravado.codigo_erro) == (nomes.RECUSADO, "assinatura_invalida")


def test_o_tempo_esgotado_e_falha_temporaria(ligada, selecao):
    ligada.atraso = 1.0

    resumo = enviar_eventos()

    assert resumo.resultados == {nomes.INDISPONIVEL: 1}
    gravado = ResultadoDaEntrega.objects.get()
    assert gravado.codigo_http is None
    assert "Timeout" in gravado.codigo_erro or "timed out" in gravado.codigo_erro.lower()


# ---------------------------------------------------------------------------
# A escada, o prazo e a tentativa interrompida (FR-11416, FR-11417)
# ---------------------------------------------------------------------------


def test_a_falha_temporaria_espera_o_degrau_e_depois_entrega(ligada, selecao):
    ligada.responder(
        (503, {"erro": "integracao_desligada"}), (503, {"erro": "integracao_desligada"})
    )

    enviar_eventos()
    primeira = ResultadoDaEntrega.objects.get()
    assert primeira.proxima_em - primeira.registrado_em == timedelta(minutes=1)

    assert enviar_eventos().tentadas == 0, "antes do degrau, ninguém tenta"

    with daqui_a(timedelta(minutes=2)):
        enviar_eventos()
    segunda = ResultadoDaEntrega.objects.order_by("-tentativa__numero").first()
    assert segunda.proxima_em - segunda.registrado_em == timedelta(minutes=5)

    with daqui_a(timedelta(minutes=8)):
        enviar_eventos()
    assert _resultados() == [nomes.INDISPONIVEL, nomes.INDISPONIVEL, nomes.ACEITO]
    assert len(ligada.recebidos) == 3
    assert len({corpo["id_evento"] for corpo in ligada.recebidos}) == 1, "o mesmo id_evento"


def test_a_volta_do_ifes_ads_acaba_com_a_espera_dos_outros(ligada, enviada):
    """SC-5202, D-014: a entrega de um evento abre a espera dos que falharam antes dela."""
    indisponivel = (503, {"erro": "integracao_desligada"})
    ligada.responder(indisponivel, indisponivel, indisponivel)

    enviar_eventos()
    with daqui_a(timedelta(minutes=2)):
        enviar_eventos(limite=1)
    edital = ResultadoDaEntrega.objects.filter(
        tentativa__evento__tipo=nomes.EDITAL_ATUALIZADO
    ).latest("registrado_em")
    assert edital.proxima_em > _AGORA_REAL() + timedelta(minutes=6), "o edital subiu um degrau"

    with daqui_a(timedelta(minutes=3)):
        enviar_eventos()
    assert _resultados(nomes.INSCRICAO_ENVIADA)[-1] == nomes.ACEITO

    with daqui_a(timedelta(minutes=4)):
        resumo = enviar_eventos()

    assert resumo.tentadas == 1, "o edital não espera o degrau: o destino voltou"
    assert _resultados(nomes.EDITAL_ATUALIZADO)[-1] == nomes.ACEITO


def test_sem_nada_registrado_ha_quinze_minutos_a_sonda_tenta_o_mais_antigo(ligada, selecao):
    """SC-5202, D-014: sem ato novo, a volta do ifes-ads é percebida em até 15 minutos."""
    ligada.responder(*[(503, {"erro": "integracao_desligada"})] * 4)
    for minutos in (0, 2, 8, 24):
        with daqui_a(timedelta(minutes=minutos)):
            enviar_eventos()
    ultima = ResultadoDaEntrega.objects.latest("registrado_em")
    assert ultima.proxima_em - ultima.registrado_em == timedelta(minutes=30)

    with daqui_a(timedelta(minutes=30)):
        assert enviar_eventos().tentadas == 0, "a sonda espera 15 minutos sem registro"
    with daqui_a(timedelta(minutes=40)):
        resumo = enviar_eventos()

    assert resumo.tentadas == 1, "a sonda tenta antes do degrau de 30 minutos"
    assert _resultados()[-1] == nomes.ACEITO


def test_passados_sete_dias_tentando_o_evento_expira_e_alerta(ligada, selecao, settings):
    ligada.responder(*[(503, {"erro": "integracao_desligada"})] * 3)

    enviar_eventos()
    with daqui_a(timedelta(days=6, hours=23)):
        enviar_eventos()
    with daqui_a(timedelta(days=7, hours=1)):
        resumo = enviar_eventos()

    assert _resultados()[-1] == nomes.EXPIRADO
    assert any("expirado" in alerta for alerta in resumo.alertas)
    with daqui_a(timedelta(days=8)):
        assert enviar_eventos().tentadas == 0, "expirado espera a liberação"


def test_a_tentativa_interrompida_volta_a_fila_e_e_entregue(ligada, selecao):
    """FR-11417: repetir é seguro, porque o ifes-ads ignora o `id_evento` repetido."""
    from processo_seletivo.integracao_ifes_ads.application import descoberta

    descoberta.descobrir(desde=timezone.now() - timedelta(days=1))
    evento = EventoDeConversao.objects.get()
    TentativaDeEntrega.objects.create(evento=evento, numero=1, iniciada_em=timezone.now())

    resumo = enviar_eventos()

    assert resumo.orfas == 1
    assert _resultados() == [nomes.INTERROMPIDA, nomes.ACEITO]
    interrompida = ResultadoDaEntrega.objects.get(resultado=nomes.INTERROMPIDA)
    assert interrompida.codigo_erro == nomes.ERRO_EXECUCAO_INTERROMPIDA
    assert not resumo.alertas


# ---------------------------------------------------------------------------
# Ordem e tetos (FR-11403, FR-11418, D-009)
# ---------------------------------------------------------------------------


def test_o_evento_em_falha_nao_segura_os_seguintes(ligada, enviada):
    ligada.responder((400, {"erro": "payload_invalido", "campos": ["edital"]}))

    enviar_eventos()

    assert ligada.tipos() == [nomes.EDITAL_ATUALIZADO, nomes.INSCRICAO_ENVIADA]
    assert _resultados(nomes.EDITAL_ATUALIZADO) == [nomes.RECUSADO]
    assert _resultados(nomes.INSCRICAO_ENVIADA) == [nomes.ACEITO]


def test_o_teto_de_quantidade(ligada, enviada):
    resumo = enviar_eventos(limite=1)

    assert resumo.tentadas == 1
    assert ligada.tipos() == [nomes.EDITAL_ATUALIZADO]
    assert enviar_eventos(limite=1).tentadas == 1
    assert ligada.tipos() == [nomes.EDITAL_ATUALIZADO, nomes.INSCRICAO_ENVIADA]


def test_o_teto_de_tempo_para_de_iniciar_tentativas(ligada, enviada):
    relogio = iter([0.0, 0.0, 1000.0])

    resumo = enviar_eventos(relogio=lambda: next(relogio))

    assert resumo.tentadas == 1
    assert resumo.parou_por
    assert not TentativaDeEntrega.objects.filter(resultado__isnull=True).exists()


# ---------------------------------------------------------------------------
# Liberação e situação (FR-11424, FR-11425)
# ---------------------------------------------------------------------------


def test_a_liberacao_devolve_a_fila_com_motivo_e_autor(ligada, selecao, capsys):
    ligada.responder((401, {"erro": "assinatura_invalida"}))
    enviar_eventos()
    assert enviar_eventos().tentadas == 0, "a falha definitiva espera a operação"

    call_command(
        "liberar_eventos_ao_ifes_ads",
        "--tipo",
        nomes.EDITAL_ATUALIZADO,
        "--motivo",
        "segredo alinhado (chamado 1234)",
        "--por",
        "operador",
    )

    assert "1 evento(s) de volta à fila" in capsys.readouterr().out
    registro = LiberacaoDeEventos.objects.get()
    assert (registro.motivo, registro.liberado_por, registro.criterio) == (
        "segredo alinhado (chamado 1234)",
        "operador",
        "tipo=edital_atualizado",
    )
    assert enviar_eventos().resultados == {nomes.ACEITO: 1}
    assert _resultados() == [nomes.RECUSADO, nomes.ACEITO]


def test_a_liberacao_recomeca_o_prazo(ligada, selecao):
    ligada.responder(*[(503, {"erro": "integracao_desligada"})] * 2)
    enviar_eventos()
    with daqui_a(timedelta(days=7, hours=1)):
        enviar_eventos()
    assert _resultados()[-1] == nomes.EXPIRADO

    with daqui_a(timedelta(days=8)):
        liberacao.liberar(motivo="ifes-ads de volta", por="operador", tipo=nomes.EDITAL_ATUALIZADO)
        ligada.responder((503, {"erro": "integracao_desligada"}))
        enviar_eventos()

    ultimo = ResultadoDaEntrega.objects.order_by("-tentativa__numero").first()
    assert ultimo.resultado == nomes.INDISPONIVEL, "o prazo recomeçou na liberação"
    assert ultimo.proxima_em - ultimo.registrado_em == timedelta(minutes=1), "e a escada também"


@pytest.mark.parametrize(
    ("argumentos", "mensagem"),
    [
        ({"motivo": "", "por": "op", "tipo": nomes.EDITAL_ATUALIZADO}, "motivo"),
        ({"motivo": "m", "por": "", "tipo": nomes.EDITAL_ATUALIZADO}, "quem libera"),
        ({"motivo": "m", "por": "op"}, "tipo ou os identificadores"),
        ({"motivo": "m", "por": "op", "eventos": ["nao-e-uuid"]}, "inválido"),
        ({"motivo": "m", "por": "op", "tipo": nomes.EDITAL_ATUALIZADO}, "nenhum evento"),
    ],
)
def test_a_liberacao_recusada_nao_grava(ligada, selecao, argumentos, mensagem):
    enviar_eventos()  # entregue: nada em falha
    with pytest.raises(liberacao.LiberacaoRecusada) as recusa:
        liberacao.liberar(**argumentos)
    assert mensagem in str(recusa.value)
    assert not LiberacaoDeEventos.objects.exists()


def test_a_situacao_mostra_totais_pendente_e_falhas(ligada, enviada, capsys):
    ligada.responder((400, {"erro": "payload_invalido", "campos": ["x"]}), (503, {}))
    enviar_eventos()

    retrato = situacao.situacao()

    assert retrato.totais == {
        nomes.EDITAL_ATUALIZADO: {nomes.EM_FALHA: 1},
        nomes.INSCRICAO_ENVIADA: {nomes.AGUARDANDO: 1},
    }
    assert retrato.pendente_mais_antigo["tipo"] == nomes.INSCRICAO_ENVIADA
    assert retrato.pendente_mais_antigo["ultimo_resultado"] == nomes.INDISPONIVEL
    [falha] = retrato.falhas_definitivas
    assert (falha["tipo"], falha["codigo_http"], falha["codigo_erro"]) == (
        nomes.EDITAL_ATUALIZADO,
        400,
        "payload_invalido",
    )
    assert falha["ainda_em_falha"]

    call_command("situacao_dos_eventos_ao_ifes_ads")
    saida = capsys.readouterr().out
    assert "ligada" in saida
    assert "payload_invalido" in saida
    assert "12345678909" not in saida and "m@ex.br" not in saida


# ---------------------------------------------------------------------------
# A pendência antiga alerta uma vez por dia (FR-11423, D-010)
# ---------------------------------------------------------------------------


def test_a_pendencia_antiga_alerta_uma_vez_por_dia(ligada, selecao):
    ligada.responder(*[(503, {"erro": "integracao_desligada"})] * 5)
    assert not enviar_eventos().alertas

    with daqui_a(timedelta(hours=25)):
        primeira = enviar_eventos()
    with daqui_a(timedelta(hours=26)):
        segunda = enviar_eventos()
    with daqui_a(timedelta(hours=50)):
        terceira = enviar_eventos()

    assert any("pendente há mais de 24 horas" in alerta for alerta in primeira.alertas)
    assert not segunda.alertas
    assert terceira.alertas
    assert SinalDeAlerta.objects.count() == 2


# ---------------------------------------------------------------------------
# Nada de dado pessoal no registro nem no log (FR-11420, SC-5203)
# ---------------------------------------------------------------------------

SENTINELAS = ("12345678909", "123.456.789-09", "m@ex.br", "Maria Silva")


def _todo_o_registro():
    linhas = []
    for modelo in (
        models.EventoDeConversao,
        models.TentativaDeEntrega,
        models.ResultadoDaEntrega,
        models.LiberacaoDeEventos,
        models.EventoLiberado,
        models.SinalDeAlerta,
    ):
        linhas.extend(str(linha) for linha in modelo.objects.values())
    return "\n".join(linhas)


def test_cpf_e_email_nao_ficam_no_registro_nem_no_log(ligada, enviada, caplog, capsys):
    caplog.set_level(logging.DEBUG)
    ligada.responder(
        (503, {"erro": "integracao_desligada"}),
        (401, {"erro": "horario_fora_da_janela"}),
    )
    enviar_eventos()
    with daqui_a(timedelta(minutes=2)):
        ligada.responder((400, {"erro": "payload_invalido", "campos": ["candidato.cpf"]}))
        enviar_eventos()
    with daqui_a(timedelta(minutes=3)):
        liberacao.liberar(motivo="contrato corrigido", por="op", tipo=nomes.EDITAL_ATUALIZADO)
        enviar_eventos()
        call_command("situacao_dos_eventos_ao_ifes_ads")

    assert any(
        corpo["tipo"] == nomes.INSCRICAO_ENVIADA and corpo["candidato"]["cpf"] == "12345678909"
        for corpo in ligada.recebidos
    ), "o CPF foi enviado: o teste procura o que existiu"
    resultados = set(ResultadoDaEntrega.objects.values_list("resultado", flat=True))
    assert {nomes.ACEITO, nomes.INDISPONIVEL, nomes.FORA_DA_JANELA, nomes.RECUSADO} <= resultados
    registro = _todo_o_registro()
    saidas = caplog.text + capsys.readouterr().out
    for sentinela in SENTINELAS:
        assert sentinela not in registro
        assert sentinela not in saidas


# ---------------------------------------------------------------------------
# Append-only (FR-11419)
# ---------------------------------------------------------------------------


def test_o_orm_recusa_alterar_e_excluir(ligada, selecao):
    enviar_eventos()
    for linha in (
        EventoDeConversao.objects.get(),
        TentativaDeEntrega.objects.get(),
        ResultadoDaEntrega.objects.get(),
    ):
        with pytest.raises(TypeError):
            linha.save()
        with pytest.raises(TypeError):
            linha.delete()


@pytest.mark.skipif(connection.vendor != "postgresql", reason="o gatilho é do PostgreSQL")
@pytest.mark.parametrize(
    "tabela",
    [
        "integracao_ifes_ads_eventodeconversao",
        "integracao_ifes_ads_tentativadeentrega",
        "integracao_ifes_ads_resultadodaentrega",
    ],
)
def test_o_gatilho_recusa_alterar_e_excluir(ligada, selecao, tabela):
    from django.db import DatabaseError, transaction

    enviar_eventos()
    coluna = "id_evento" if tabela.endswith("eventodeconversao") else "id"
    for instrucao in (f"UPDATE {tabela} SET {coluna} = {coluna}", f"DELETE FROM {tabela}"):
        with pytest.raises(DatabaseError, match="imutável"), transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(instrucao)


# ---------------------------------------------------------------------------
# Achados da revisão do PR #709
# ---------------------------------------------------------------------------


def test_o_evento_sem_resultado_e_pendente_na_situacao_e_no_alerta(ligada, enviada):
    """Novo ou em tentativa, sem resultado: o `NOT IN` com `NULL` não pode escondê-lo."""
    from processo_seletivo.integracao_ifes_ads.application import consultas, descoberta, envio

    descoberta.descobrir(desde=timezone.now() - timedelta(days=1))
    em_tentativa = EventoDeConversao.objects.order_by("ocorrido_em").last()
    TentativaDeEntrega.objects.create(evento=em_tentativa, numero=1, iniciada_em=timezone.now())

    assert consultas.pendentes().count() == 2
    with daqui_a(timedelta(hours=25)):
        assert situacao.situacao().pendente_mais_antigo is not None
        assert envio._pendencia_antiga(timezone.now()), "a fila sem tentativa também alerta"


@pytest.mark.parametrize("onde", ["montar", "enviar"])
def test_a_excecao_inesperada_num_evento_nao_segura_a_fila(
    ligada, enviada, monkeypatch, caplog, onde
):
    """FR-11418: a exceção vira falha definitiva daquele evento, e os seguintes são entregues."""
    from processo_seletivo.integracao_ifes_ads.application import envio

    if onde == "montar":
        original = envio.montar

        def quebrar(evento):
            if evento.tipo == nomes.EDITAL_ATUALIZADO:
                raise AttributeError("conteúdo com 12345678909")
            return original(evento)

        monkeypatch.setattr(envio, "montar", quebrar)
    else:
        original = envio.cliente.enviar

        def quebrar(**argumentos):
            if b'"tipo":"edital_atualizado"' in argumentos["corpo_bruto"]:
                raise AttributeError("conteúdo com 12345678909")
            return original(**argumentos)

        monkeypatch.setattr(envio.cliente, "enviar", quebrar)

    with caplog.at_level(logging.DEBUG):
        resumo = enviar_eventos()

    assert _resultados(nomes.EDITAL_ATUALIZADO) == [nomes.NAO_MONTADO]
    assert ResultadoDaEntrega.objects.get(resultado=nomes.NAO_MONTADO).codigo_erro == (
        "erro_inesperado:AttributeError"
    )
    assert _resultados(nomes.INSCRICAO_ENVIADA) == [nomes.ACEITO]
    assert resumo.alertas
    assert "12345678909" not in caplog.text, "só a classe da exceção vai ao log"
    assert not TentativaDeEntrega.objects.filter(resultado__isnull=True).exists()
    assert enviar_eventos().tentadas == 0, "nada órfão para voltar à fila"


def _registrar(evento, numero, resultado, quando, proxima_em=None):
    tentativa = TentativaDeEntrega.objects.create(evento=evento, numero=numero, iniciada_em=quando)
    ResultadoDaEntrega.objects.create(
        tentativa=tentativa, resultado=resultado, proxima_em=proxima_em, registrado_em=quando
    )


@pytest.mark.parametrize(("entregue_antes", "elegivel"), [(False, True), (True, False)])
def test_so_a_falha_de_quando_o_destino_estava_fora_acaba_com_a_volta(
    ligada, enviada, entregue_antes, elegivel
):
    """D-014: o corpo que o ifes-ads recusa sempre, entre entregas dos outros, segue a escada."""
    import uuid

    from processo_seletivo.integracao_ifes_ads.application import consultas, descoberta

    descoberta.descobrir(desde=timezone.now() - timedelta(days=1))
    edital, inscricao = EventoDeConversao.objects.order_by("ocorrido_em", "tipo")
    outro = EventoDeConversao.objects.create(
        id_evento=uuid.uuid4(),
        tipo=nomes.INSCRICAO_CANCELADA,
        tipo_origem=nomes.CANCELAMENTO,
        origem_id=uuid.uuid4(),
        edital_id=edital.edital_id,
        ocorrido_em=timezone.now(),
        descoberto_em=timezone.now(),
    )
    falha = timezone.now() - timedelta(minutes=10)
    if entregue_antes:
        _registrar(inscricao, 1, nomes.ACEITO, falha - timedelta(minutes=2))
    _registrar(edital, 1, nomes.INDISPONIVEL, falha, proxima_em=falha + timedelta(minutes=30))
    _registrar(outro, 1, nomes.ACEITO, falha + timedelta(minutes=1))

    elegiveis = set(consultas.elegiveis(agora=timezone.now()).values_list("pk", flat=True))

    assert (edital.pk in elegiveis) is elegivel
