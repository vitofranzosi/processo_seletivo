"""O não atendimento um a um: só de quem não respondeu (211, US4; RT-46 a RT-53, RT-64, RT-65).

**Nenhuma marca o dispensa.** A proposta original pedia ciência, e o usuário a recusou na aprovação:
havendo entrega, a ciência não caracteriza um não atendimento. A decisão de quem respondeu em parte
é o indeferimento, que diz o que faltou.
"""

from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

import pytest
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import DesfechoDaConvocacao
from processo_seletivo.ocupacao.models import EfeitoDeOcupacao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import jornada_do_convocado as j

pytestmark = pytest.mark.django_db(transaction=True)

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
    return mock.patch("django.utils.timezone.now", return_value=timezone.now() + timedelta(days=9))


def registrar(cenario, gestor, convocacao, especie=nomes.NAO_ATENDIMENTO, chave="ind", **extra):
    with vencida():
        return desfechar(
            actor=gestor,
            processo_id=cenario[0].processo_id,
            convocacao_id=convocacao.id,
            especie=especie,
            fundamento="Registrado em processo.",
            idempotency_key=chave,
            correlation_id="teste-211",
            **extra,
        )


def recusado(cenario, gestor, convocacao, codigo, **extra):
    """O ato é recusado com o código, e nada fica gravado."""
    desfechos, efeitos = DesfechoDaConvocacao.objects.count(), EfeitoDeOcupacao.objects.count()
    with pytest.raises(DomainError) as recusa:
        registrar(cenario, gestor, convocacao, **extra)
    assert recusa.value.code == codigo
    assert DesfechoDaConvocacao.objects.count() == desfechos
    assert EfeitoDeOcupacao.objects.count() == efeitos
    return recusa.value


def trilha():
    return RegistroAuditoria.objects.filter(operation="CONVOCACAO_DESFECHAR").latest("occurred_at")


TODA_MARCA = {
    "outros_canais": True,
    "ciencia": {"assinatura": "", "marcada": True},
    "ciencia_do_aceite": True,
    "ciencia_da_saida": True,
}


@pytest.mark.parametrize("marcas", [{}, TODA_MARCA], ids=["sem-marca", "com-toda-marca"])
def test_quem_enviou_em_parte_nao_deixou_de_atender(fx, marcas):
    """RT-46, SC-5307."""
    cenario = j.certame(fx, prefixo="211-parcial", documentos=d.documentos_do_aluno())
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="parcial")
    d.apresentar(pessoa, convocacao, d.CERTIDAO)

    recusa = recusado(cenario, fx.gestor, convocacao, nomes.NAO_ATENDIMENTO_COM_RESPOSTA, **marcas)
    assert "indeferimento" in recusa.detail

    # A decisão que descreve o caso continua cabendo, e a trilha diz qual é ele (FR-11523).
    registrar(cenario, fx.gestor, convocacao, nomes.INDEFERIMENTO, chave="indefere", **marcas)
    assert "Resposta da pessoa: ENVIOU. Entrega incompleta." in trilha().reason
    assert "Documentação desconforme" not in trilha().reason


def test_a_documentacao_desconforme_tem_o_nome_dela(fx):
    cenario = j.certame(fx, prefixo="211-desc", documentos=d.documentos_do_aluno())
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="desc")
    for requisito in OS_QUATRO:
        d.apresentar(pessoa, convocacao, requisito)
    d.conferir(
        fx.gestor, convocacao, d.HISTORICO, nomes.PENDENTE, chave="p", motivo="Falta a página 2."
    )

    recusado(cenario, fx.gestor, convocacao, nomes.NAO_ATENDIMENTO_COM_RESPOSTA)
    registrar(cenario, fx.gestor, convocacao, nomes.INDEFERIMENTO, chave="indefere")
    assert "ENVIOU. Documentação desconforme." in trilha().reason


def test_so_o_requerimento_enviado_tambem_e_resposta(fx):
    """RT-11, pelo caminho individual."""
    cenario = j.certame(
        fx, prefixo="211-soreq", documentos=d.documentos_do_aluno(), requerimento=True
    )
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="soreq")
    j.enviar_requerimento(pessoa)
    recusado(cenario, fx.gestor, convocacao, nomes.NAO_ATENDIMENTO_COM_RESPOSTA)


def test_quem_nada_enviou_e_devia_continua_como_era(fx):
    """RT-48: nenhuma marca a mais; o rascunho do requerimento vai à trilha (Q-3)."""
    cenario = j.certame(
        fx, prefixo="211-ind-nada", documentos=d.documentos_do_aluno(), requerimento=True
    )
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="inada")
    j.abrir_rascunho(pessoa)

    registrar(cenario, fx.gestor, convocacao)

    assert "SEM_RESPOSTA. Requerimento começado e não enviado." in trilha().reason


def test_onde_o_gps_nada_exigiu_pede_a_declaracao(fx):
    """RT-49, FR-11522."""
    cenario = j.certame(fx, prefixo="211-canais", documentos=d.documentos_do_aluno()[:1])
    _, convocacao = j.convocar(cenario, fx.gestor, letra="canais")

    recusado(cenario, fx.gestor, convocacao, nomes.DECLARACAO_DOS_OUTROS_CANAIS)
    registrar(cenario, fx.gestor, convocacao, outros_canais=True, chave="com-a-marca")

    assert "outros canais foram verificados" in trilha().reason


def test_a_declaracao_nao_vale_depois_que_a_pessoa_respondeu(fx):
    """RT-50, FR-11522: só um facultativo era pedido, e ele chegou antes da confirmação."""
    facultativo = {**d.documentos_do_bolsista()[1], "required": False}
    cenario = j.certame(
        fx, prefixo="211-facul", documentos=[d.documentos_do_aluno()[0], facultativo]
    )
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="facul")
    recusado(cenario, fx.gestor, convocacao, nomes.DECLARACAO_DOS_OUTROS_CANAIS)

    d.apresentar(pessoa, convocacao, d.FICHA)

    recusado(
        cenario,
        fx.gestor,
        convocacao,
        nomes.NAO_ATENDIMENTO_COM_RESPOSTA,
        outros_canais=True,
    )


def test_tudo_satisfeito_por_aproveitamento_nao_e_nao_atendimento(fx):
    """RT-64, Q-5: à espera da comissão antes da conferência; já atendida depois."""
    cenario = j.certame(
        fx,
        prefixo="211-satisf",
        documentos=d.documentos_do_certificado(),
        documentos_da_inscricao=(d.IDENTIDADE, d.CERTIFICADO),
    )
    _, convocacao = j.convocar(cenario, fx.gestor, letra="satisf")

    antes = recusado(
        cenario, fx.gestor, convocacao, nomes.NAO_ATENDIMENTO_COM_RESPOSTA, **TODA_MARCA
    )
    assert "à espera da comissão" in antes.detail
    d.conferir(fx.gestor, convocacao, d.CERTIFICADO_NA_CONVOCACAO, nomes.CONFORME, chave="satisf-c")
    depois = recusado(cenario, fx.gestor, convocacao, nomes.NAO_ATENDIMENTO_COM_RESPOSTA)
    assert "já satisfez" in depois.detail


def test_suceder_outro_desfecho_nao_contorna(fx):
    """RT-65, FR-11520: a regra vale para o desfecho raiz e para o sucessor."""
    cenario = j.certame(fx, prefixo="211-sucede", documentos=d.documentos_do_aluno())
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="sucede")
    d.apresentar(pessoa, convocacao, d.CERTIDAO)
    registrar(cenario, fx.gestor, convocacao, nomes.INDEFERIMENTO, chave="primeiro")

    recusado(
        cenario,
        fx.gestor,
        convocacao,
        nomes.NAO_ATENDIMENTO_COM_RESPOSTA,
        motivo="Troca de desfecho.",
    )
