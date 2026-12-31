"""Os atos da equipe: pedir, aprovar e encerrar (237, FR-13920 a FR-13927)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from processo_seletivo.identidade.application import associacao, recuperacao
from processo_seletivo.identidade.models import VALIDADE_DA_APROVACAO, RecuperacaoDeAcesso
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface.identidade import ESCOPO_PADRAO, permissoes_de
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.candidato import MARIA, registrar
from tests.fixtures.recuperacao import (
    GESTORA,
    LUCIA,
    NOVO,
    PAULO,
    PERDIDO,
    aprovada,
    conta_com_inscricao,
    inscrever_noutra_unidade,
    inscricao_enviada,
    pedir,
    promover,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def conta(selecao):
    return conta_com_inscricao(selecao)[0]


def recusado(codigo, faz, status=None):
    with pytest.raises(DomainError) as erro:
        faz()
    assert erro.value.code == codigo
    if status:
        assert erro.value.status == status
    return erro.value


def test_o_pedido_nao_muda_nada_no_acesso(conta):
    feito = pedir(conta)
    assert feito.situacao(timezone.now()) == "A_ESPERA"
    assert associacao.correspondencia_historica(NOVO) == []
    assert conta.credenciais.get().email_canonico == PERDIDO


def test_aprovado_o_email_novo_alcanca_so_aquela_conta(conta):
    aprovada(conta)
    assert associacao.correspondencia_historica(NOVO) == [conta]


# --- Quem pode ------------------------------------------------------------------------------------


def test_quem_pediu_nao_aprova_ainda_que_possa_aprovar(conta):
    feito = pedir(conta, ator=GESTORA)
    recusado("mesma_pessoa", lambda: recuperacao.aprovar(GESTORA, feito.pk), 403)
    assert recuperacao.aprovar(PAULO, feito.pk).aprovado_por == PAULO.subject


def test_o_apoio_pede_e_nao_aprova(conta):
    feito = pedir(conta, ator=LUCIA)
    outra = Actor("celia.apoio", ESCOPO_PADRAO, permissoes_de(["apoio"]))
    recusado("forbidden", lambda: recuperacao.aprovar(outra, feito.pk), 403)


@pytest.mark.parametrize("papel", ["elaborador", "publicador", "auditor", "julgador", "captacao"])
def test_nenhum_outro_papel_faz_nada(conta, papel):
    alguem = Actor("alguem", ESCOPO_PADRAO, permissoes_de([papel]))
    recusado("forbidden", lambda: pedir(conta, ator=alguem), 403)
    feito = pedir(conta)
    recusado("forbidden", lambda: recuperacao.aprovar(alguem, feito.pk), 403)
    recusado("forbidden", lambda: recuperacao.encerrar(alguem, feito.pk, motivo="x"), 403)


def test_de_outra_unidade_e_como_se_nao_existisse(conta):
    feito = pedir(conta)
    de_fora = Actor("fora", "outra-unidade", permissoes_de(["gestor"]))
    recusado("not_found", lambda: recuperacao.aprovar(de_fora, feito.pk), 404)
    recusado("not_found", lambda: recuperacao.encerrar(de_fora, feito.pk, motivo="x"), 404)


# --- Que conta cabe -------------------------------------------------------------------------------


def test_so_com_inscricao_enviada(inscricao_de_maria):
    """Só começada, ou nenhuma: a pessoa entra com outro e-mail e recomeça."""
    so_comecou = registrar(MARIA)
    assert inscricao_de_maria.status == Inscricao.Status.RASCUNHO
    nenhuma = associacao.criar_identidade_com("nova@exemplo.test", "nova@exemplo.test")
    for conta in (so_comecou, nenhuma):
        assert recuperacao.impedimento(conta, ESCOPO_PADRAO) == recuperacao.SEM_INSCRICAO_ENVIADA
        recusado("nao_cabe", lambda conta=conta: pedir(conta))
    promover(inscricao_de_maria)
    assert recuperacao.impedimento(so_comecou, ESCOPO_PADRAO) == ""


def test_com_inscricao_noutra_unidade_nao_cabe_nem_na_aprovacao(conta, selecao):
    feito = pedir(conta)
    inscrever_noutra_unidade(conta, selecao)
    assert recuperacao.impedimento(conta, ESCOPO_PADRAO) == recuperacao.FORA_DA_UNIDADE
    recusado("nao_cabe", lambda: recuperacao.aprovar(PAULO, feito.pk))


# --- O que se informa -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("campos", "codigo", "campo"),
    [
        ({"email": "sem-arroba"}, "email_invalido", "email"),
        ({"email": PERDIDO.upper()}, "email_ja_e_da_conta", "email"),
        ({"prova": "FOTO"}, "prova_obrigatoria", "prova"),
        ({"recebido_em": None}, "recebimento_obrigatorio", "recebido_em"),
        ({"motivo": "   "}, "motivo_obrigatorio", "motivo"),
    ],
)
def test_o_que_falta_ou_nao_serve_e_dito_no_campo(conta, campos, codigo, campo):
    assert recusado(codigo, lambda: pedir(conta, **campos)).campo == campo
    assert not RecuperacaoDeAcesso.objects.exists()


def test_a_pessoa_nao_pediu_no_futuro(conta):
    depois = timezone.now() + timedelta(minutes=5)
    recusado("recebimento_futuro", lambda: pedir(conta, recebido_em=depois))


def test_o_email_de_outra_conta_com_inscricao_e_recusado_sem_dizer_por_que(conta, selecao):
    outra = associacao.criar_identidade_com(NOVO, NOVO)
    inscricao_enviada(selecao, subject=outra.subject, email=NOVO)
    erro = recusado("email_indisponivel", lambda: pedir(conta))
    assert "outra conta" not in erro.detail and "inscrição" not in erro.detail


def test_o_email_que_abre_uma_conta_vazia_serve(conta):
    associacao.criar_identidade_com(NOVO, NOVO)
    assert pedir(conta).pk


def test_o_email_que_ganhou_inscricao_no_meio_nao_se_aprova(conta, selecao):
    feito = pedir(conta)
    outra = associacao.criar_identidade_com(NOVO, NOVO)
    inscricao_enviada(selecao, subject=outra.subject, email=NOVO)
    recusado("email_indisponivel", lambda: recuperacao.aprovar(PAULO, feito.pk))


# --- Um por vez, e o fim de cada um ---------------------------------------------------------------


def test_um_em_aberto_por_conta_e_por_email(conta, selecao):
    pedir(conta)
    recusado("ja_ha_pedido", lambda: pedir(conta, email="outro@exemplo.test"))
    outra = associacao.criar_identidade_com("joao@exemplo.test", "joao@exemplo.test")
    inscricao_enviada(selecao, subject=outra.subject, email="joao@exemplo.test")
    recusado("email_indisponivel", lambda: pedir(outra))


@pytest.mark.parametrize("aprovado", [False, True])
def test_encerrar_pede_motivo_e_fecha_a_porta(conta, aprovado):
    feito = aprovada(conta) if aprovado else pedir(conta)
    recusado("motivo_obrigatorio", lambda: recuperacao.encerrar(LUCIA, feito.pk, motivo=" "))
    recuperacao.encerrar(LUCIA, feito.pk, motivo="A titular disse que não pediu.")
    assert associacao.correspondencia_historica(NOVO) == []
    recusado("situacao_mudou", lambda: recuperacao.aprovar(PAULO, feito.pk), 409)
    recusado("situacao_mudou", lambda: recuperacao.encerrar(PAULO, feito.pk, motivo="de novo"))
    assert pedir(conta).pk != feito.pk


def test_nao_se_aprova_duas_vezes(conta):
    feito = aprovada(conta)
    recusado("situacao_mudou", lambda: recuperacao.aprovar(GESTORA, feito.pk), 409)


def _vencer(feito):
    antes = timezone.now() - VALIDADE_DA_APROVACAO
    RecuperacaoDeAcesso.objects.filter(pk=feito.pk).update(
        pedido_em=antes, recebido_em=antes, aprovado_em=antes
    )


def test_a_vencida_nao_abre_e_nao_impede_outro_pedido(conta):
    feito = aprovada(conta)
    _vencer(feito)
    assert associacao.correspondencia_historica(NOVO) == []
    novo = pedir(conta, ator=GESTORA)
    feito.refresh_from_db()
    assert (feito.motivo_do_encerramento, feito.encerrado_por) == (
        recuperacao.APROVACAO_VENCIDA,
        GESTORA.subject,
    )
    assert novo.situacao(timezone.now()) == "A_ESPERA"


def test_a_vencida_de_outra_conta_com_o_mesmo_email_tambem_sai_do_caminho(conta, selecao):
    _vencer(aprovada(conta))
    outra = associacao.criar_identidade_com("joao@exemplo.test", "joao@exemplo.test")
    inscricao_enviada(selecao, subject=outra.subject, email="joao@exemplo.test")
    assert pedir(outra).email_canonico == NOVO
