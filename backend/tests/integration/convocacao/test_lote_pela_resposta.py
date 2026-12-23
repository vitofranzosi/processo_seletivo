"""O lote do não atendimento olha o que a pessoa fez, e não só o prazo (211, US1; RT-01 a RT-26).

**Cada exclusão convive com quem entra** onde o cenário permite: um lote que alcança zero passaria
em qualquer afirmação de que alguém ficou de fora. Os casos de uma pessoa só provam a partição; o do
recorte inteiro, o gesto.
"""

import threading
from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

import pytest
from django.db import connection
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application import documentos as servico
from processo_seletivo.convocacao.application import fluxo, selectors
from processo_seletivo.convocacao.application.convocar import convocar as praticar
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import (
    ApresentacaoDeDocumento,
    Convocacao,
    DesfechoDaConvocacao,
)
from processo_seletivo.requerimentos.application.exigencia import vigente_de
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import jornada_do_convocado as j
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.requerimento import sucessor_em_rascunho_legado

pytestmark = pytest.mark.django_db(transaction=True)

RECORTE = {"perfil_id": PROFILE_ID, "marco_id": MARCO}
OS_QUATRO = (d.CERTIDAO, d.HISTORICO, d.CERTIFICADO_DO_MEDIO, d.RESIDENCIA)


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


def vencida():
    """O relógio depois do vencimento de cinco dias que `jornada.convocar` dá."""
    return mock.patch("django.utils.timezone.now", return_value=timezone.now() + timedelta(days=9))


def previa(edital):
    return fluxo.previa_dos_vencidos(edital=edital, **RECORTE)


def gesto(edital, gestor, assinatura, chave="lote-211"):
    return fluxo.registrar_nao_atendimento_dos_vencidos(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        alcance_confirmado=assinatura,
        idempotency_key=chave,
        **RECORTE,
    )


def _enviar(pessoa, convocacao, *requisitos):
    for requisito in requisitos:
        d.apresentar(pessoa, convocacao, requisito)


def _conferir_todos(gestor, convocacao, *requisitos):
    for n, requisito in enumerate(requisitos):
        d.conferir(gestor, convocacao, requisito, nomes.CONFORME, chave=f"conf-{n}")


def _nada(*_):
    pass


def _tudo(p, c, g):
    _enviar(p, c, *OS_QUATRO)


def _tudo_conforme(p, c, g):
    _tudo(p, c, g)
    _conferir_todos(g, c, *OS_QUATRO)


def _um(p, c, g):
    _enviar(p, c, d.CERTIDAO)


def _pendente(p, c, g):
    _tudo(p, c, g)
    d.conferir(g, c, d.HISTORICO, nomes.PENDENTE, chave="pend", motivo="Falta a página 2.")


def _corrigido(p, c, g):
    _pendente(p, c, g)
    d.apresentar(p, c, d.HISTORICO, corpo=b"com a pagina 2")


@pytest.mark.parametrize(
    "agir, razao",
    [
        pytest.param(_tudo, "enviou", id="RT-01-completa-sem-conferencia"),
        pytest.param(_tudo_conforme, "enviou", id="RT-02-completa-e-conforme"),
        pytest.param(_um, "enviou", id="RT-03-parcial"),
        pytest.param(_pendente, "enviou", id="RT-04-pendente"),
        pytest.param(_corrigido, "enviou", id="RT-05-pendente-corrigido"),
        pytest.param(_nada, None, id="RT-06-nada-enviado"),
    ],
)
def test_os_documentos_dizem_quem_entra(fx, agir, razao):
    cenario = j.certame(fx, prefixo="211-docs", documentos=d.documentos_do_aluno())
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="docs")
    agir(pessoa, convocacao, fx.gestor)

    with vencida():
        lida = previa(cenario[0])

    _partiu(lida, convocacao, razao)


def _partiu(lida, convocacao, razao):
    if razao is None:
        assert [linha["convocacao"].id for linha in lida["linhas"]] == [convocacao.id]
        assert lida["individuais"] == []
    else:
        assert lida["linhas"] == []
        assert [linha["convocacao"].id for linha in lida["individuais"]] == [convocacao.id]
        assert lida["fora"][razao] == 1


@pytest.mark.parametrize(
    "agir, razao, comecado",
    [
        pytest.param(j.enviar_requerimento, "enviou", False, id="RT-08-enviado"),
        pytest.param(j.abrir_rascunho, None, True, id="RT-09-rascunho"),
        pytest.param(_nada, None, False, id="RT-10-ausente"),
    ],
)
def test_so_o_requerimento_tambem_diz(fx, agir, razao, comecado):
    """Q-3: rascunho não é submissão, e continua à vista na linha."""
    cenario = j.certame(
        fx, prefixo="211-req", documentos=d.documentos_do_aluno()[:1], requerimento=True
    )
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="req")
    agir(pessoa)

    with vencida():
        lida = previa(cenario[0])

    _partiu(lida, convocacao, razao)
    if razao is None:
        assert lida["linhas"][0]["resposta"].requerimento.comecado is comecado


def test_o_envio_que_um_rascunho_legado_sucedeu_ainda_e_resposta(fx):
    """RT-67: a atualização em dois atos (189) deixou um rascunho por cima do que foi enviado."""
    cenario = j.certame(
        fx, prefixo="211-suc", documentos=d.documentos_do_aluno()[:1], requerimento=True
    )
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="suc")
    j.enviar_requerimento(pessoa)
    sucessor_em_rascunho_legado(vigente_de(pessoa), convocacao)

    with vencida():
        lida = previa(cenario[0])

    _partiu(lida, convocacao, "enviou")
    # O que falta continua sendo o do vigente, que é como a planilha o lê (RT-33).
    assert lida["individuais"][0]["resposta"].requerimento.falta


def test_o_requerimento_enviado_responde_pelos_documentos_que_faltam(fx):
    """RT-11: houve resposta, e a falta é de entrega."""
    cenario = j.certame(fx, prefixo="211-rd", documentos=d.documentos_do_aluno(), requerimento=True)
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="rd")
    j.enviar_requerimento(pessoa)

    with vencida():
        lida = previa(cenario[0])

    _partiu(lida, convocacao, "enviou")
    assert lida["individuais"][0]["resposta"].entrega_incompleta


def test_o_edital_que_nada_pede_nao_alcanca_ninguem(fx):
    """RT-12, Q-2: o vencimento seria a única prova."""
    cenario = j.certame(fx, prefixo="211-nada", documentos=d.documentos_do_aluno()[:1])
    _, convocacao = j.convocar(cenario, fx.gestor, letra="nada")

    with vencida():
        _partiu(previa(cenario[0]), convocacao, "semExigencia")


class TestOAproveitamento:
    """RT-13, RT-14, RT-64, Q-5."""

    def _certame(self, fx, documentos, letra):
        cenario = j.certame(
            fx,
            prefixo=f"211-{letra}",
            documentos=documentos,
            documentos_da_inscricao=(d.IDENTIDADE, d.CERTIFICADO),
        )
        return cenario, *j.convocar(cenario, fx.gestor, letra=letra)

    def test_por_conferir_e_da_comissao_e_conforme_ja_atendeu(self, fx):
        cenario, _, convocacao = self._certame(fx, d.documentos_do_certificado(), "aprov")
        with vencida():
            _partiu(previa(cenario[0]), convocacao, "naComissao")
        d.conferir(
            fx.gestor, convocacao, d.CERTIFICADO_NA_CONVOCACAO, nomes.CONFORME, chave="aprov-c"
        )
        with vencida():
            _partiu(previa(cenario[0]), convocacao, "atendida")

    def test_restando_obrigacao_nao_cumprida_entra(self, fx):
        outro = {**d.documentos_do_bolsista()[1], "order": 4}
        cenario, _, convocacao = self._certame(fx, [*d.documentos_do_certificado(), outro], "resta")
        with vencida():
            _partiu(previa(cenario[0]), convocacao, "naComissao")
        d.conferir(
            fx.gestor, convocacao, d.CERTIFICADO_NA_CONVOCACAO, nomes.CONFORME, chave="resta-c"
        )
        with vencida():
            _partiu(previa(cenario[0]), convocacao, None)


def test_o_condicional_espera_a_comissao(fx):
    """RT-15, RT-16: sozinho não prova dever; dado por pendente, prova."""
    condicional = {**d.documentos_do_bolsista()[1], "requiredWhen": "quem já recebe outra bolsa"}
    cenario = j.certame(
        fx, prefixo="211-cond", documentos=[d.documentos_do_aluno()[0], condicional]
    )
    _, convocacao = j.convocar(cenario, fx.gestor, letra="cond")
    with vencida():
        _partiu(previa(cenario[0]), convocacao, "naComissao")
        d.conferir(
            fx.gestor, convocacao, d.FICHA, nomes.PENDENTE, chave="cond-p", motivo="Recebe bolsa."
        )
        _partiu(previa(cenario[0]), convocacao, None)


def test_a_lista_incompleta_nao_prova_nada(fx):
    """RT-17, FR-11504: a falha é do registro da convocação."""
    with mock.patch.object(servico, "gravar_lista_da_chamada", return_value=[]):
        with mock.patch(
            "processo_seletivo.convocacao.application.convocar.gravar_lista_da_chamada",
            return_value=[],
            create=True,
        ):
            cenario = j.certame(fx, prefixo="211-lista", documentos=d.documentos_do_aluno())
            _, convocacao = j.convocar(cenario, fx.gestor, letra="lista")

    with vencida():
        _partiu(previa(cenario[0]), convocacao, "listaIncompleta")


def test_o_enviado_antes_da_correcao_continua_contando(fx):
    """RT-19, FR-11505: a chamada é uma só."""
    cenario = j.certame(fx, prefixo="211-corr", documentos=d.documentos_do_aluno())
    edital = cenario[0]
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="corr")
    _um(pessoa, convocacao, fx.gestor)
    declarado = praticar(
        actor=fx.gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        inscricao_id=pessoa.id,
        fundamento="Prazo corrigido.",
        motivo="O prazo saiu com a data errada.",
        vencimento=timezone.now() + timedelta(days=6),
        idempotency_key="211-corrigir",
        correlation_id="teste-211",
        **RECORTE,
    )
    corrigida = Convocacao.objects.get(id=declarado["id"])
    assert corrigida.convocacao_anterior_id == convocacao.id
    d.comunicar(edital, fx.gestor, corrigida, chave="211-corr-com")

    with vencida():
        _partiu(previa(edital), corrigida, "enviou")


@pytest.fixture
def dois(fx):
    """Dois titulares do mesmo recorte, cada um com um documento a enviar e cinco dias."""
    cenario = d.montar(
        fx.gestor,
        fx.api_client,
        fx.manager_headers,
        fx.process_payload,
        documentos=d.documentos_do_bolsista(),
        prefixo="211-dois",
        geral=2,
        cut=regra(surplusCount=1),
    )
    edital, _, inscricoes = cenario
    antes = fluxo.previa_dos_titulares(edital=edital, **RECORTE)
    fluxo.convocar_titulares(
        actor=fx.gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        alcance_confirmado=antes["assinatura"],
        idempotency_key="211-titulares",
        vencimento=timezone.now() + timedelta(days=5),
        **RECORTE,
    )
    convocadas = list(Convocacao.objects.order_by("id"))
    assert len(convocadas) == 2
    por_id = {i.id: i for i in inscricoes}
    return SimpleNamespace(edital=edital, pares=[(por_id[c.inscricao_id], c) for c in convocadas])


class TestOGesto:
    def test_um_desfecho_so_e_quem_enviou_continua_ocupando(self, dois, fx):
        """RT-21, RT-26, SC-5300."""
        (enviou, chamada_dela), (_, chamada_do_outro) = dois.pares
        d.apresentar(enviou, chamada_dela, d.FICHA)

        with vencida():
            lida = previa(dois.edital)
            resultado = gesto(dois.edital, fx.gestor, lida["assinatura"])
            contexto = selectors.contexto_do_recorte(edital=dois.edital, lista_id=None, **RECORTE)

        assert len(resultado["desfechos"]) == 1
        desfecho = DesfechoDaConvocacao.objects.get()
        assert desfecho.convocacao_id == chamada_do_outro.id
        assert "sem que nada do que foi pedido fosse enviado" in desfecho.fundamento
        assert str(enviou.id) in {str(i) for i in contexto["ocupando"]}
        trilha = RegistroAuditoria.objects.get(operation="CONVOCACAO_DESFECHAR")
        assert "Resposta da pessoa: SEM_RESPOSTA." in trilha.reason

    def test_a_chave_repetida_devolve_o_mesmo_registro(self, dois, fx):
        """RT-25: o duplo clique não registra duas vezes, nem é recusado como alcance mudado."""
        with vencida():
            lida = previa(dois.edital)
            primeiro = gesto(dois.edital, fx.gestor, lida["assinatura"])
            segundo = gesto(dois.edital, fx.gestor, lida["assinatura"])

        assert segundo["desfechos"] == primeiro["desfechos"]
        assert DesfechoDaConvocacao.objects.count() == 2

    def test_enviar_entre_a_previa_e_o_clique_muda_o_alcance(self, dois, fx):
        """RT-22: a prévia prometeu dois, e um deles respondeu."""
        with vencida():
            lida = previa(dois.edital)
        assert len(lida["linhas"]) == 2
        pessoa, chamada = dois.pares[0]
        d.apresentar(pessoa, chamada, d.FICHA)

        with vencida(), pytest.raises(DomainError) as recusa:
            gesto(dois.edital, fx.gestor, lida["assinatura"])

        assert recusa.value.code == nomes.ALCANCE_MUDOU
        assert not DesfechoDaConvocacao.objects.exists()

    def test_todos_enviaram_e_o_gesto_nao_acontece(self, dois, fx):
        """RT-24: gesto sem ninguém é recusado, e não ato vazio."""
        for pessoa, chamada in dois.pares:
            d.apresentar(pessoa, chamada, d.FICHA)
        with vencida():
            lida = previa(dois.edital)
            assert lida["linhas"] == [] and len(lida["individuais"]) == 2
            with pytest.raises(DomainError) as recusa:
                gesto(dois.edital, fx.gestor, lida["assinatura"])
        assert recusa.value.code == nomes.NENHUMA_CONVOCACAO_VENCIDA

    @pytest.mark.skipif(connection.vendor != "postgresql", reason="a trava é do PostgreSQL")
    def test_o_arquivo_a_meio_caminho_e_esperado(self, dois, fx):
        """RT-23, FR-11514: o envio que começou no prazo trava a inscrição, e o gesto o espera.

        O envio é segurado **depois** de tomar a trava e **antes** de gravar. Sem a trava do gesto,
        ele leria "nada enviado" e gravaria os dois desfechos.
        """
        pessoa, chamada = dois.pares[0]
        with vencida():
            lida = previa(dois.edital)
        travou, soltar = threading.Event(), threading.Event()
        aceitar = servico_aceitar()
        resultados = {}

        def aceitar_devagar(*args, **kwargs):
            travou.set()
            assert soltar.wait(timeout=20)
            return aceitar(*args, **kwargs)

        def enviar():
            try:
                with mock.patch(
                    "processo_seletivo.shared.arquivos.aceitar", side_effect=aceitar_devagar
                ):
                    d.apresentar(pessoa, chamada, d.FICHA)
                resultados["envio"] = "ok"
            finally:
                connection.close()

        def encerrar():
            try:
                gesto(dois.edital, fx.gestor, lida["assinatura"])
                resultados["gesto"] = "ok"
            except DomainError as recusa:
                resultados["gesto"] = recusa.code
            finally:
                connection.close()

        envio = threading.Thread(target=enviar)
        envio.start()
        assert travou.wait(timeout=20)
        with vencida():
            encerramento = threading.Thread(target=encerrar)
            encerramento.start()
            encerramento.join(timeout=1.5)
            assert encerramento.is_alive(), "o gesto não esperou o envio"
            soltar.set()
            envio.join(timeout=20)
            encerramento.join(timeout=20)

        assert resultados == {"envio": "ok", "gesto": nomes.ALCANCE_MUDOU}
        assert ApresentacaoDeDocumento.objects.filter(item__chamada=chamada).count() == 1
        assert not DesfechoDaConvocacao.objects.exists()


def servico_aceitar():
    from processo_seletivo.shared import arquivos

    return arquivos.aceitar


def test_a_leitura_nao_cresce_com_as_convocacoes(dois, django_assert_num_queries):
    """RT-44 (o núcleo), FR-11558: uma ou duas chamadas custam o mesmo."""
    from django.test.utils import CaptureQueriesContext

    from processo_seletivo.convocacao.application.resposta import respostas_das

    chamadas = [c for _, c in dois.pares]
    with CaptureQueriesContext(connection) as uma:
        respostas_das(chamadas[:1])
    with django_assert_num_queries(len(uma)):
        assert len(respostas_das(chamadas)) == 2
