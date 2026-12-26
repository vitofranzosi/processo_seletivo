"""Ninguém é aceito sem o Requerimento que o Edital exige (211, US2; RT-27 a RT-36, RT-62).

O aceite fecha o envio do requerimento, e a planilha de matrícula recusa a turma inteira por causa
de quem foi aceito sem ele: por isso a regra não tem exceção, e lê o que a planilha lê.
"""

import threading
from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

import pytest
from django.db import connection
from django.utils import timezone

from processo_seletivo.convocacao.application import selectors
from processo_seletivo.convocacao.application.convocar import convocar as praticar
from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from processo_seletivo.matriculas.application.exportar import compor
from processo_seletivo.matriculas.domain import nomes as nomes_da_matricula
from processo_seletivo.matriculas.domain.nomes import EXPORTAR
from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao, EfeitoDeOcupacao
from processo_seletivo.requerimentos.application import exigencia, preencher
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import jornada_do_convocado as j
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.matriculas import aceitar_sem_requerimento
from tests.fixtures.requerimento import sucessor_em_rascunho_legado

pytestmark = pytest.mark.django_db(transaction=True)

RECORTE = {"perfil_id": PROFILE_ID, "marco_id": MARCO}
SO_NA_INSCRICAO = d.documentos_do_aluno()[:1]


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


def aceitar(cenario, gestor, convocacao, chave="aceite", especie=nomes.ACEITE, **extra):
    return desfechar(
        actor=gestor,
        processo_id=cenario[0].processo_id,
        convocacao_id=convocacao.id,
        especie=especie,
        fundamento="Aceitou a vaga.",
        idempotency_key=chave,
        correlation_id="teste-211",
        **extra,
    )


def _gravados():
    return (
        DesfechoDaConvocacao.objects.count(),
        EfeitoDeOcupacao.objects.count(),
        ApuracaoDeOcupacao.objects.count(),
        ResultadoEtapa.objects.count(),
    )


def recusado(cenario, gestor, convocacao, **extra):
    antes = _gravados()
    with pytest.raises(DomainError) as recusa:
        aceitar(cenario, gestor, convocacao, **extra)
    assert recusa.value.code == nomes.REQUERIMENTO_NAO_ENVIADO
    assert "Requerimento de Matrícula" in recusa.value.detail
    assert _gravados() == antes, "a recusa não grava nada"
    return recusa.value.detail


def test_com_todos_os_documentos_conformes_so_o_enviado_abre_o_aceite(fx):
    """RT-27, RT-29, RT-62: independente dos documentos, e sem marca que dispense."""
    cenario = j.certame(
        fx, prefixo="211-aceite", documentos=d.documentos_do_bolsista(), requerimento=True
    )
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="aceite")
    d.apresentar(pessoa, convocacao, d.FICHA)
    d.conferir(fx.gestor, convocacao, d.FICHA, nomes.CONFORME, chave="aceite-c")

    assert "ainda não o enviou" in recusado(cenario, fx.gestor, convocacao)
    recusado(
        cenario,
        fx.gestor,
        convocacao,
        ciencia={"assinatura": "", "marcada": True},
        ciencia_do_aceite=True,
        ciencia_da_saida=True,
        outros_canais=True,
    )
    j.enviar_requerimento(pessoa)
    assert aceitar(cenario, fx.gestor, convocacao, chave="agora-sim")["especie"] == nomes.ACEITE


def test_sem_documento_nenhum_o_requerimento_tambem_e_exigido(fx):
    """RT-28: ausente e em rascunho; a frase diz qual."""
    cenario = j.certame(fx, prefixo="211-soreq", documentos=SO_NA_INSCRICAO, requerimento=True)
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="soreq")

    assert "ainda não o enviou" in recusado(cenario, fx.gestor, convocacao)
    j.abrir_rascunho(pessoa)
    assert "o começou" in recusado(cenario, fx.gestor, convocacao)


def test_o_edital_que_nao_o_exige_aceita_como_antes(fx):
    """RT-30, FR-11534."""
    cenario = j.certame(fx, prefixo="211-semreq", documentos=SO_NA_INSCRICAO)
    _, convocacao = j.convocar(cenario, fx.gestor, letra="semreq")
    assert aceitar(cenario, fx.gestor, convocacao)["especie"] == nomes.ACEITE


def test_a_regularizacao_sem_ele_nao_habilita_ninguem(fx):
    """RT-31: a recusa vem antes de o resultado sucessor nascer."""
    cenario = montar_cenario_da_convocacao(
        fx.gestor,
        fx.api_client,
        fx.manager_headers,
        fx.process_payload,
        prefixo="211-regul",
        indeferidas=(0, 1),
        publicar=j.publicar_com_requerimento,
    )
    edital, _, inscricoes = cenario
    primeiro = selectors.contexto_do_recorte(edital=edital, lista_id=None, **RECORTE)[
        "regularizaveis"
    ][0]
    declarado = praticar(
        actor=fx.gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        inscricao_id=primeiro,
        especie=nomes.PARA_REGULARIZAR,
        fundamento="Item 8.2 do Edital: convocação para regularização documental.",
        idempotency_key="211-regul",
        correlation_id="teste-211",
        **RECORTE,
    )
    convocacao = Convocacao.objects.get(id=declarado["id"])
    d.comunicar(edital, fx.gestor, convocacao, chave="211-regul-com")

    recusado(cenario, fx.gestor, convocacao, especie=nomes.REGULARIZACAO)
    pessoa = next(i for i in inscricoes if i.id == primeiro)
    j.enviar_requerimento(pessoa)
    aceitar(cenario, fx.gestor, convocacao, chave="regulariza", especie=nomes.REGULARIZACAO)
    assert ResultadoEtapa.objects.filter(
        inscricao=pessoa, origem=ResultadoEtapa.Origem.REGULARIZACAO
    ).exists()


def test_suceder_outro_desfecho_nao_contorna(fx):
    """RT-32, FR-11532."""
    cenario = j.certame(fx, prefixo="211-asuc", documentos=SO_NA_INSCRICAO, requerimento=True)
    _, convocacao = j.convocar(cenario, fx.gestor, letra="asuc")
    aceitar(
        cenario,
        fx.gestor,
        convocacao,
        chave="indef",
        especie=nomes.INDEFERIMENTO,
        ciencia_do_prazo=True,
    )

    recusado(cenario, fx.gestor, convocacao, motivo="Reconsiderado.", chave="suc")


def test_a_atualizacao_legada_em_rascunho_e_lida_como_a_planilha_a_le(fx):
    """RT-33, FR-11531: aceitar o que a exportação recusa seria o defeito de volta."""
    cenario = j.certame(fx, prefixo="211-legado", documentos=SO_NA_INSCRICAO, requerimento=True)
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="legado")
    j.enviar_requerimento(pessoa)
    sucessor_em_rascunho_legado(exigencia.vigente_de(pessoa), convocacao)

    recusado(cenario, fx.gestor, convocacao)
    # A planilha só cobra o requerimento de quem foi aceito (219): o aceite é o do acervo.
    aceitar_sem_requerimento(cenario[0], fx.gestor, pessoa, chave="211-legado-aceite")
    with pytest.raises(DomainError) as recusa:
        _planilha(cenario[0])
    assert recusa.value.code == nomes_da_matricula.DECLARACAO_FALTANDO


def _planilha(edital):
    return compor(
        ator=ator_institucional("exportadora", EXPORTAR),
        edital=edital,
        especie=nomes_da_matricula.CONVOCACAO,
        referencia=str(MARCO),
    )


def test_vencido_o_prazo_a_correcao_reabre_e_a_planilha_sai(fx):
    """RT-35, RT-36, SC-5302: a recusa diz a saída, e a saída chega até a planilha."""
    cenario = j.certame(
        fx, prefixo="211-saida", documentos=d.documentos_do_bolsista(), requerimento=True
    )
    edital = cenario[0]
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="saida")
    d.apresentar(pessoa, convocacao, d.FICHA)
    d.conferir(fx.gestor, convocacao, d.FICHA, nomes.CONFORME, chave="saida-c")

    depois = timezone.now() + timedelta(days=9)
    with mock.patch("django.utils.timezone.now", return_value=depois):
        assert "corrija esta convocação" in recusado(cenario, fx.gestor, convocacao)
        with pytest.raises(DomainError):
            j.enviar_requerimento(pessoa)
        declarado = praticar(
            actor=fx.gestor,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            inscricao_id=pessoa.id,
            fundamento="Prazo reaberto para o Requerimento de Matrícula.",
            motivo="A pessoa entregou os documentos e não enviou o requerimento.",
            vencimento=depois + timedelta(days=2),
            idempotency_key="211-reabre",
            correlation_id="teste-211",
            **RECORTE,
        )
        corrigida = Convocacao.objects.get(id=declarado["id"])
        d.comunicar(edital, fx.gestor, corrigida, chave="211-reabre-com")
        j.enviar_requerimento(pessoa)
        aceitar(cenario, fx.gestor, corrigida, chave="aceite-final")

    assert _planilha(edital).quantidade == 1


@pytest.mark.skipif(connection.vendor != "postgresql", reason="a trava é do PostgreSQL")
def test_o_aceite_espera_o_requerimento_que_esta_sendo_enviado(fx):
    """RT-34, FR-11535: o envio segura o Processo em `FOR SHARE`, e o aceite o lê terminado."""
    cenario = j.certame(fx, prefixo="211-corrida", documentos=SO_NA_INSCRICAO, requerimento=True)
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="corrida")
    travou, soltar = threading.Event(), threading.Event()
    conferir = preencher._conferir_o_aceite
    resultados = {}

    def conferir_devagar(*args):
        travou.set()
        assert soltar.wait(timeout=20)
        return conferir(*args)

    def correr(nome, ato):
        try:
            ato()
            resultados[nome] = "ok"
        except DomainError as recusa:
            resultados[nome] = recusa.code
        finally:
            connection.close()

    with mock.patch.object(preencher, "_conferir_o_aceite", side_effect=conferir_devagar):
        envio = threading.Thread(
            target=correr, args=("envio", lambda: j.enviar_requerimento(pessoa))
        )
        envio.start()
        assert travou.wait(timeout=20)
        aceite = threading.Thread(
            target=correr, args=("aceite", lambda: aceitar(cenario, fx.gestor, convocacao))
        )
        aceite.start()
        aceite.join(timeout=1.5)
        assert aceite.is_alive(), "o aceite não esperou o envio"
        soltar.set()
        envio.join(timeout=20)
        aceite.join(timeout=20)

    assert resultados == {"envio": "ok", "aceite": "ok"}
