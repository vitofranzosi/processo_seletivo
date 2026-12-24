"""A orientação de atendimento no ato de convocar: grava, não muda, e a correção a sucede (214)."""

from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

import pytest
from django.db import connection, transaction
from django.db.utils import DatabaseError
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application import fluxo
from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.application.orientacao import de_partida
from processo_seletivo.convocacao.application.resposta import resposta_da
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import orientacao as dominio
from processo_seletivo.convocacao.domain import resposta as respostas
from processo_seletivo.convocacao.models import Convocacao, OrientacaoDeAtendimento
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import jornada_do_convocado as j
from tests.fixtures.convocacao import convocar
from tests.fixtures.corte import MARCO
from tests.fixtures.edital import PROFILE_ID

pytestmark = pytest.mark.django_db(transaction=True)

NADA = dominio.Orientacao(tipo=dominio.NADA_A_FAZER)
OUTRA = dominio.Orientacao(tipo=dominio.PRESENCIAL, local="Sala 12")


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


def corrigir(cenario, fx, *, orientacao, vencimento="mesmo", chave="corrigir-214"):
    """A correção pela porta da tela, com a prévia de agora."""
    from processo_seletivo.convocacao.application.selectors import leitura_do_recorte

    edital, convocacao = cenario.edital, cenario.convocacao
    agora = timezone.now()
    leitura = leitura_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None, at=agora
    )
    versao = effective_version(edital_id=edital.id)
    previa = fluxo.previa_das_correcoes(
        leitura, versao=versao, perfil_id=PROFILE_ID, fundamentos={}
    )[str(convocacao.id)]
    declarado = fluxo.convocar_e_comunicar(
        actor=fx.gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        inscricao_id=cenario.pessoa.id,
        vencimento=convocacao.vencimento if vencimento == "mesmo" else vencimento,
        motivo="O local mudou.",
        idempotency_key=chave,
        correlation_id="teste-214",
        orientacao=orientacao,
        correcao={"convocacao_id": convocacao.id, "assinatura": previa["assinatura"]},
    )
    return Convocacao.objects.get(id=declarado["convocacao"]["id"])


def test_a_orientacao_e_do_ato_e_nao_muda(fx):
    """FR-11874, CA-F6: nem pelo modelo, nem pelo banco."""
    cenario = j.montar("orientada", fx)
    gravada = cenario.convocacao.orientacao
    assert (gravada.tipo, gravada.local) == (j.PRESENCIAL.tipo, j.PRESENCIAL.local)
    trilha = RegistroAuditoria.objects.get(aggregate_id=cenario.convocacao.id).reason
    assert f"Orientação de atendimento: Pessoalmente ({gravada.id})." in trilha

    gravada.local = "Outro lugar"
    for agir in (gravada.save, gravada.delete):
        with pytest.raises(TypeError):
            agir()
    if connection.vendor == "postgresql":
        for agir in (
            lambda: OrientacaoDeAtendimento.objects.update(local="Outro lugar"),
            lambda: OrientacaoDeAtendimento.objects.all()._raw_delete("default"),
        ):
            with pytest.raises(DatabaseError), transaction.atomic():
                agir()


def test_convocar_sem_tocar_na_orientacao_nao_grava_nada(fx):
    """CA-F3."""
    cenario = j.montar("externo", fx)
    assert cenario.convocacao.orientacao is None
    assert not OrientacaoDeAtendimento.objects.exists()


@pytest.mark.parametrize("requerimento", [True, False], ids=["requerimento", "documentos"])
def test_nada_a_fazer_e_recusado_quando_algo_e_pedido(fx, requerimento):
    """FR-11881, CA-F9, CA-F10: a recusa desfaz a convocação inteira."""
    documentos = d.documentos_do_aluno()
    c = j.certame(
        fx,
        prefixo="214-pede",
        documentos=documentos[:1] if requerimento else documentos,
        requerimento=requerimento,
    )
    with pytest.raises(DomainError) as erro:
        j.convocar(c, fx.gestor, letra="pede", orientacao=NADA)
    assert erro.value.code == dominio.NADA_COM_PEDIDO
    assert not Convocacao.objects.exists() and not OrientacaoDeAtendimento.objects.exists()


def test_a_mesma_chave_com_outra_orientacao_e_outro_pedido(fx):
    c = j.certame(fx, prefixo="214-chave")
    pessoa = d.primeira_da_fila(c[0], c[2])
    convocar(c[0], fx.gestor, pessoa.id, orientacao=NADA)
    repetido = convocar(c[0], fx.gestor, pessoa.id, orientacao=NADA)
    assert Convocacao.objects.get().id == Convocacao.objects.get(id=repetido["id"]).id
    with pytest.raises(DomainError) as erro:
        convocar(c[0], fx.gestor, pessoa.id, orientacao=OUTRA)
    assert erro.value.code == "idempotency_conflict"


# --- A correção ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "nova, tipo, local",
    [
        pytest.param(None, dominio.PRESENCIAL, j.PRESENCIAL.local, id="sem falar dela, mantém"),
        pytest.param(OUTRA, dominio.PRESENCIAL, "Sala 12", id="outra"),
        pytest.param(dominio.Orientacao(), None, None, id="apagada"),
    ],
)
def test_a_correcao_grava_a_sua(fx, nova, tipo, local):
    """FR-11874."""
    cenario = j.montar("orientada", fx)
    sucessora = corrigir(cenario, fx, orientacao=nova)
    assert getattr(sucessora.orientacao, "tipo", None) == tipo
    assert getattr(sucessora.orientacao, "local", None) == local
    assert sucessora.orientacao_id != cenario.convocacao.orientacao_id


def test_sem_vencimento_so_a_orientacao_se_corrige(fx):
    """FR-11874, T071: a correção não cria um prazo que o Edital não publica."""
    c = j.certame(fx, prefixo="214-sem")
    pessoa, conv = j.convocar(c, fx.gestor, letra="sem", vencimento_em=None, orientacao=OUTRA)
    cenario = j.Cenario("sem", c[0], pessoa, conv)
    recusas = [
        dict(orientacao=None, vencimento=None),
        dict(orientacao=OUTRA, vencimento=None),
        dict(orientacao=j.PRESENCIAL, vencimento=timezone.now() + timedelta(days=3)),
    ]
    for n, argumentos in enumerate(recusas):
        with pytest.raises(DomainError) as erro:
            corrigir(cenario, fx, chave=f"recusa-{n}", **argumentos)
        assert erro.value.code == nomes.CORRECAO_SEM_VENCIMENTO
    sucessora = corrigir(cenario, fx, orientacao=j.PRESENCIAL, vencimento=None)
    assert sucessora.vencimento is None and sucessora.orientacao.local == j.PRESENCIAL.local


def test_com_vencimento_a_correcao_continua_a_exigi_lo(fx):
    cenario = j.montar("orientada", fx)
    with pytest.raises(DomainError) as erro:
        corrigir(cenario, fx, orientacao=OUTRA, vencimento=None)
    assert erro.value.code == nomes.VENCIMENTO_DA_CORRECAO_OBRIGATORIO


# --- O ponto de partida --------------------------------------------------------------------------


def test_a_proxima_convocacao_parte_da_ultima_sem_as_datas(fx):
    """FR-11873, FR-11884."""
    cenario = j.montar("orientada", fx)
    versao = effective_version(edital_id=cenario.edital.id)
    partida, anterior, evento = de_partida(
        edital=cenario.edital, versao=versao, perfil_id=PROFILE_ID
    )
    assert partida == dominio.sem_as_datas(j.PRESENCIAL)
    assert anterior.id == cenario.convocacao.orientacao_id and evento is None

    corrigir(cenario, fx, orientacao=dominio.Orientacao())
    partida, anterior, _ = de_partida(edital=cenario.edital, versao=versao, perfil_id=PROFILE_ID)
    assert partida == dominio.Orientacao() and anterior is None, "a apagada não volta"


# --- O não atendimento ---------------------------------------------------------------------------


def _vencida():
    return mock.patch("django.utils.timezone.now", return_value=timezone.now() + timedelta(days=9))


def _nao_atendimento(cenario, fx, **kwargs):
    return desfechar(
        actor=fx.gestor,
        processo_id=cenario.edital.processo_id,
        convocacao_id=cenario.convocacao.id,
        especie=nomes.NAO_ATENDIMENTO,
        fundamento="Não atendeu.",
        idempotency_key="nao-atendeu-214",
        correlation_id="teste-214",
        **kwargs,
    )


def test_quem_foi_mandado_a_outro_lugar_fica_fora_do_lote(fx):
    """FR-11879, CA-F7, SC-5609: faltou enviar, mas pode ter ido aonde a comissão mandou."""
    cenario = j.montar("orientada-docs", fx)
    with _vencida():
        previa = fluxo.previa_dos_vencidos(
            edital=cenario.edital, perfil_id=PROFILE_ID, marco_id=MARCO
        )
        assert previa["linhas"] == [] and previa["fora"]["outroMeio"] == 1
        with pytest.raises(DomainError):
            _nao_atendimento(cenario, fx)
        _nao_atendimento(cenario, fx, outros_canais=True)


def test_nada_a_fazer_recusa_o_nao_atendimento_em_lote_e_um_a_um(fx):
    """FR-11882, CA-F9."""
    cenario = j.montar("nada-a-fazer", fx)
    assert resposta_da(cenario.convocacao).situacao == respostas.NADA_A_ATENDER
    with _vencida():
        previa = fluxo.previa_dos_vencidos(
            edital=cenario.edital, perfil_id=PROFILE_ID, marco_id=MARCO
        )
        assert previa["linhas"] == [] and previa["fora"]["nadaAFazer"] == 1
        with pytest.raises(DomainError) as erro:
            _nao_atendimento(cenario, fx, outros_canais=True)
    assert erro.value.code == nomes.NAO_ATENDIMENTO_COM_RESPOSTA
    assert "não precisava fazer nada" in erro.value.detail
