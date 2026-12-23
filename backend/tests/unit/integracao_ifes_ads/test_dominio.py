"""As regras puras da integração com o ifes-ads (210): identidade, desfecho, e-mails e estado."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from processo_seletivo.convocacao.domain import nomes as convocacao
from processo_seletivo.integracao_ifes_ads.domain import emails, nomes
from processo_seletivo.integracao_ifes_ads.domain import estado as estado_
from processo_seletivo.integracao_ifes_ads.domain.desfecho import (
    DO_CONTRATO,
    EspecieSemCorrespondencia,
    resultado_e_motivo,
)
from processo_seletivo.integracao_ifes_ads.domain.identidade import (
    NAMESPACE_CONVERSOES,
    id_evento,
)

AGORA = datetime(2027, 2, 1, 12, 0, tzinfo=UTC)
ESCADA = (1, 5, 15, 30, 60, 120, 360)
SETE_DIAS = timedelta(days=7)


# ---------------------------------------------------------------------------
# O `id_evento` (FR-11412, D-005)
# ---------------------------------------------------------------------------


def test_o_mesmo_ato_da_sempre_o_mesmo_id_evento():
    origem = uuid.uuid4()
    primeiro = id_evento(
        tipo=nomes.INSCRICAO_ENVIADA, tipo_origem=nomes.INSCRICAO, origem_id=origem
    )
    segundo = id_evento(
        tipo=nomes.INSCRICAO_ENVIADA, tipo_origem=nomes.INSCRICAO, origem_id=str(origem)
    )
    assert primeiro == segundo
    assert primeiro.version == 5


def test_o_namespace_e_o_do_data_model_e_nunca_muda():
    """O ato descoberto de novo, depois de uma restauração, volta com o mesmo `id_evento`.

    Com outro namespace, ele chegaria ao ifes-ads com outro id e seria contado duas vezes.
    """
    assert NAMESPACE_CONVERSOES == uuid.uuid5(
        uuid.NAMESPACE_URL, "https://gps.ifes.edu.br/conversoes/v1"
    )
    origem = uuid.UUID("00000000-0000-0000-0000-000000000001")
    assert id_evento(
        tipo=nomes.INSCRICAO_ENVIADA, tipo_origem=nomes.INSCRICAO, origem_id=origem
    ) == uuid.uuid5(NAMESPACE_CONVERSOES, f"inscricao_enviada:{origem}")
    assert id_evento(
        tipo=nomes.EDITAL_ATUALIZADO, tipo_origem=nomes.VERSAO_CONSOLIDADA, origem_id=origem
    ) == uuid.uuid5(NAMESPACE_CONVERSOES, f"edital_atualizado:versao:{origem}")


def test_tipos_e_origens_diferentes_nao_colidem_com_o_mesmo_uuid():
    origem = uuid.uuid4()
    ids = {
        id_evento(
            tipo=nomes.EDITAL_ATUALIZADO, tipo_origem=nomes.VERSAO_CONSOLIDADA, origem_id=origem
        ),
        id_evento(
            tipo=nomes.EDITAL_ATUALIZADO, tipo_origem=nomes.ATO_ADMINISTRATIVO, origem_id=origem
        ),
        id_evento(tipo=nomes.INSCRICAO_ENVIADA, tipo_origem=nomes.INSCRICAO, origem_id=origem),
        id_evento(tipo=nomes.DESFECHO_DA_CONVOCACAO, tipo_origem=nomes.DESFECHO, origem_id=origem),
    }
    assert len(ids) == 4


# ---------------------------------------------------------------------------
# O desfecho no vocabulário do contrato (FR-11411)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("especie", "esperado"),
    [
        (convocacao.ACEITE, ("ocupou_vaga", "aceite")),
        (convocacao.REGULARIZACAO, ("ocupou_vaga", "regularizacao")),
        (convocacao.DESISTENCIA_EXPRESSA, ("nao_ocupou_vaga", "desistencia")),
        (convocacao.NAO_ATENDIMENTO, ("nao_ocupou_vaga", "nao_atendimento")),
        (convocacao.INERCIA, ("nao_ocupou_vaga", "inercia")),
        (convocacao.INDEFERIMENTO, ("nao_ocupou_vaga", "outros")),
        (convocacao.RECLASSIFICACAO, ("nao_ocupou_vaga", "outros")),
    ],
)
def test_cada_desfecho_tem_a_linha_da_tabela_do_contrato(especie, esperado):
    assert resultado_e_motivo(especie) == esperado


def test_toda_especie_do_gps_tem_correspondencia():
    """Uma espécie nova no GPS sem linha aqui viraria `nao_montado` em produção."""
    assert set(DO_CONTRATO) == set(convocacao.ESPECIES_DE_DESFECHO)


def test_especie_desconhecida_e_recusada():
    with pytest.raises(EspecieSemCorrespondencia):
        resultado_e_motivo("OUTRA")


# ---------------------------------------------------------------------------
# Os e-mails do evento da inscrição (FR-11409)
# ---------------------------------------------------------------------------


def test_principal_primeiro_depois_o_da_inscricao_sem_repeticao_em_minusculas():
    assert emails.lista(
        principal="Maria@Ex.br",
        da_inscricao="maria.trabalho@ex.br",
        demais=["maria@ex.br", "OUTRO@ex.br"],
    ) == ["maria@ex.br", "maria.trabalho@ex.br", "outro@ex.br"]


def test_no_maximo_dez():
    demais = [f"pessoa{n}@ex.br" for n in range(20)]
    lista = emails.lista(principal="p@ex.br", da_inscricao="i@ex.br", demais=demais)
    assert len(lista) == emails.MAXIMO == 10
    assert lista[:2] == ["p@ex.br", "i@ex.br"]


def test_sem_credencial_vai_so_o_da_inscricao_e_sem_nada_vai_vazia():
    assert emails.lista(principal="", da_inscricao="i@ex.br", demais=[]) == ["i@ex.br"]
    assert emails.lista(principal="", da_inscricao="", demais=[]) == []


# ---------------------------------------------------------------------------
# O estado derivado e o prazo (FR-11416, FR-11417, D-006)
# ---------------------------------------------------------------------------


def _t(numero, inicio, resultado=None, proxima=None):
    return estado_.Tentativa(numero, inicio, resultado, inicio, proxima)


def test_estado_pela_ultima_tentativa():
    assert estado_.estado([], liberado_em=None, agora=AGORA) == nomes.NOVO
    assert estado_.estado([_t(1, AGORA)], liberado_em=None, agora=AGORA) == nomes.EM_TENTATIVA
    entregue = [_t(1, AGORA, nomes.ACEITO)]
    assert estado_.estado(entregue, liberado_em=None, agora=AGORA) == nomes.ENTREGUE
    depois = AGORA + timedelta(minutes=1)
    esperando = [_t(1, AGORA, nomes.INDISPONIVEL, depois)]
    assert estado_.estado(esperando, liberado_em=None, agora=AGORA) == nomes.AGUARDANDO
    assert estado_.estado(esperando, liberado_em=None, agora=depois) == nomes.ELEGIVEL


def test_a_falha_definitiva_espera_a_liberacao_e_a_entrega_e_final():
    falha = [_t(1, AGORA, nomes.RECUSADO)]
    assert estado_.estado(falha, liberado_em=None, agora=AGORA) == nomes.EM_FALHA
    antes = AGORA - timedelta(minutes=1)
    assert estado_.estado(falha, liberado_em=antes, agora=AGORA) == nomes.EM_FALHA
    depois = AGORA + timedelta(minutes=1)
    assert estado_.estado(falha, liberado_em=depois, agora=depois) == nomes.ELEGIVEL
    entregue = [_t(1, AGORA, nomes.JA_RECEBIDO)]
    assert estado_.estado(entregue, liberado_em=depois, agora=depois) == nomes.ENTREGUE


def test_a_escada_cresce_e_o_ultimo_degrau_se_repete():
    esperas = [
        estado_.depois_da_temporaria(
            feitas_no_prazo=feitas,
            registrado_em=AGORA,
            inicio_do_prazo=AGORA,
            intervalos=ESCADA,
            prazo=SETE_DIAS,
        )
        - AGORA
        for feitas in range(1, 10)
    ]
    assert [espera.total_seconds() / 60 for espera in esperas] == [
        1,
        5,
        15,
        30,
        60,
        120,
        360,
        360,
        360,
    ]


def test_passado_o_prazo_a_proxima_nao_existe():
    """A próxima que cairia depois de 7 dias da primeira tentativa é expiração (FR-11416)."""
    inicio = AGORA - SETE_DIAS + timedelta(minutes=30)
    assert (
        estado_.depois_da_temporaria(
            feitas_no_prazo=9,
            registrado_em=AGORA,
            inicio_do_prazo=inicio,
            intervalos=ESCADA,
            prazo=SETE_DIAS,
        )
        is None
    )


def test_o_prazo_conta_da_primeira_tentativa_ou_da_ultima_liberacao():
    """Não do ato (D-006): a integração desligada por uma semana não expira nada ao religar."""
    primeira = AGORA - timedelta(days=3)
    tentativas = [_t(1, primeira, nomes.INDISPONIVEL), _t(2, AGORA, nomes.RECUSADO)]
    assert estado_.inicio_do_prazo(tentativas, liberado_em=None) == primeira
    liberacao = AGORA + timedelta(hours=1)
    assert estado_.inicio_do_prazo(tentativas, liberado_em=liberacao) == liberacao
    assert estado_.tentativas_no_prazo(tentativas, liberado_em=liberacao) == []
    assert estado_.inicio_do_prazo([], liberado_em=None) is None


def test_as_classes_dos_resultados():
    assert {nomes.classe(r) for r in nomes.ENTREGUES} == {nomes.ENTREGUE}
    assert {nomes.classe(r) for r in nomes.TEMPORARIAS} == {nomes.TEMPORARIA}
    assert {nomes.classe(r) for r in nomes.DEFINITIVAS} == {nomes.DEFINITIVA}
    assert set(nomes.RESULTADOS) == set(nomes.ENTREGUES + nomes.TEMPORARIAS + nomes.DEFINITIVAS)
    # `fora_da_janela` é temporária e alerta; a indisponibilidade comum não alerta (FR-11423).
    assert nomes.FORA_DA_JANELA in nomes.QUE_ALERTAM
    assert nomes.INDISPONIVEL not in nomes.QUE_ALERTAM
    assert nomes.INTERROMPIDA not in nomes.QUE_ALERTAM
    with pytest.raises(ValueError):
        nomes.classe("outro")
