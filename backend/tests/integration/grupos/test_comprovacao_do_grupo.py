"""O grupo comprovado, no Resultado da Etapa indicada (204, T043; Q-GP-5, FR-10824 a FR-10826)."""

from decimal import Decimal

import pytest

from processo_seletivo.classificacao.application.corte import estado_do_corte
from processo_seletivo.classificacao.application.selectors import ato_vigente, estado_do_marco
from processo_seletivo.recursos.application.julgar import julgar
from processo_seletivo.recursos.domain.pejus import PIORA
from processo_seletivo.recursos.models import DecisaoRecurso
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.grupos import (
    GRUPO_1,
    GRUPO_2,
    GRUPO_3,
    MARCO_1,
    consolidar_a_ultima,
    cortar,
    montar,
    ordenar,
)
from tests.fixtures.recursos import admitir, interpor
from tests.fixtures.recursos_us4 import julgador

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

MOTIVO = "O vínculo comprovado é com outro campus."


@pytest.fixture
def abrir(gestor, api_client, manager_headers, process_payload):
    """A última inscrição, ainda sem nota, declarou o Grupo 2; as outras têm um grupo cada."""

    def _abrir(**opcoes):
        return montar(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            pontuacoes=["70.0000", "75.0000", "80.0000"],
            grupos={0: GRUPO_1, 1: GRUPO_2, 2: GRUPO_3, 3: opcoes.pop("declarado", GRUPO_1)},
            alvo=4,
            **opcoes,
        )

    return _abrir


def _vigente(cenario, inscricao):
    return ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=cenario["pontuada"]["id"])


def _ordem(cenario):
    ato = ato_vigente(edital=cenario["edital"], marco_id=MARCO_1, lista_id=None)
    indice = {item.id: n for n, item in enumerate(cenario["inscricoes"])}
    return [
        indice[p.inscricao_id]
        for p in ato.posicoes.filter(posicao__isnull=False).order_by("posicao")
    ]


def _peca(cenario, resultado):
    peca = interpor(inscricao=resultado.inscricao, versao=resultado.versao, resultado=resultado)
    admitir(peca)
    return peca


def _julgar(peca, resultado, **extra):
    return julgar(
        **{
            "actor": julgador(),
            "recurso_id": peca.id,
            "especie": DecisaoRecurso.Especie.CORRECAO_FIXADA,
            "motivacao": "A portaria de lotação foi juntada na inscrição.",
            "etapa_id": str(resultado.etapa_id),
            "pontuacao": Decimal("90.0000"),
            "assinatura_do_resultado": str(resultado.id),
            "idempotency_key": "julgar-204",
            **extra,
        }
    )


def test_o_grupo_comprovado_entra_no_resultado_e_governa_a_ordem(abrir):
    cenario = abrir()
    ultima = consolidar_a_ultima(cenario, "90.0000", grupos={"grupo": GRUPO_2, "motivo": MOTIVO})

    resultado = _vigente(cenario, ultima)
    assert (str(resultado.grupo_comprovado_id), resultado.motivo_do_grupo) == (GRUPO_2, MOTIVO)
    assert resultado.consequencia == ResultadoEtapa.Consequencia.HABILITADA
    assert MOTIVO not in resultado.motivo, "o motivo da consequência é o da regra publicada"
    ultima.refresh_from_db()
    assert str(ultima.grupo_id) == GRUPO_1, "o declarado continua o que a pessoa declarou"
    ordenar(cenario)
    assert _ordem(cenario) == [0, 3, 1, 2]


def test_sem_vinculo_nenhum_e_o_ultimo_grupo(abrir):
    cenario = abrir()
    consolidar_a_ultima(cenario, "90.0000", grupos={"grupo": GRUPO_3, "motivo": MOTIVO})
    ordenar(cenario)
    assert _ordem(cenario) == [0, 1, 3, 2]


def test_nada_dito_e_o_declarado(abrir):
    cenario = abrir()
    resultado = _vigente(cenario, consolidar_a_ultima(cenario, "90.0000"))
    assert (resultado.grupo_comprovado_id, resultado.motivo_do_grupo) == (None, "")


@pytest.mark.parametrize(
    ("dito", "codigo"),
    [
        ({"grupo": GRUPO_1, "motivo": MOTIVO}, "group_not_lower"),
        ({"grupo": "outro", "motivo": MOTIVO}, "group_not_lower"),
        ({"grupo": GRUPO_3, "motivo": "  "}, "group_reason_required"),
    ],
)
def test_o_ato_so_rebaixa_e_sempre_com_motivo(abrir, dito, codigo):
    cenario = abrir(declarado=GRUPO_2)
    with pytest.raises(DomainError) as recusa:
        consolidar_a_ultima(cenario, "90.0000", grupos=dito)
    assert recusa.value.code == codigo
    assert not ResultadoEtapa.objects.filter(inscricao=cenario["inscricoes"][-1]).exists()


def test_fora_da_etapa_indicada_o_registro_nao_existe(abrir):
    """FR-10830: sem indicação, não há onde registrar."""
    cenario = abrir(comprova=False)
    with pytest.raises(DomainError) as recusa:
        consolidar_a_ultima(cenario, "90.0000", grupos={"grupo": GRUPO_2, "motivo": MOTIVO})
    assert recusa.value.code == "group_proof_not_available"


def test_o_recurso_provido_devolve_o_declarado_e_a_ordem_e_o_corte_ficam_para_tras(abrir):
    """FR-10825 e FR-10826: a decisão muda só o grupo, e os atos já emitidos são acusados."""
    cenario = abrir()
    ultima = consolidar_a_ultima(cenario, "90.0000", grupos={"grupo": GRUPO_3, "motivo": MOTIVO})
    ordem = ordenar(cenario)
    cortar(cenario)
    contestado = _vigente(cenario, ultima)

    _decisao, sucessor = _julgar(_peca(cenario, contestado), contestado, grupo_id=GRUPO_1)

    assert (sucessor.grupo_comprovado_id, sucessor.motivo_do_grupo) == (None, "")
    contestado.refresh_from_db()
    assert str(contestado.grupo_comprovado_id) == GRUPO_3, "superar não é reescrever"
    assert estado_do_marco(edital=cenario["edital"], marco_id=MARCO_1)["obsoleto"] is True
    ordem.refresh_from_db()
    assert _ordem(cenario) == [0, 1, 3, 2], "o ato emitido continua como foi emitido"
    ordenar(cenario, chave="segunda", motivo="Recurso provido.")
    assert _ordem(cenario) == [3, 0, 1, 2]
    corte = estado_do_corte(edital=cenario["edital"], perfil_id=PROFILE_ID, marco_id=MARCO_1)
    assert corte["obsoleto"] is True


def test_o_recurso_so_sobre_a_nota_nao_decide_o_grupo_em_silencio(abrir):
    cenario = abrir()
    ultima = consolidar_a_ultima(cenario, "85.0000", grupos={"grupo": GRUPO_2, "motivo": MOTIVO})
    contestado = _vigente(cenario, ultima)
    peca = _peca(cenario, contestado)

    with pytest.raises(DomainError) as recusa:
        _julgar(peca, contestado)
    assert recusa.value.code == "appeal_group_required"

    _decisao, sucessor = _julgar(peca, contestado, grupo_id=GRUPO_2)
    assert (str(sucessor.grupo_comprovado_id), sucessor.motivo_do_grupo) == (GRUPO_2, MOTIVO)


def test_o_julgamento_nao_rebaixa_mais(abrir):
    """Non reformatio in pejus: quem recorre do Grupo 2 não sai no 3 (FR-10824)."""
    cenario = abrir()
    ultima = consolidar_a_ultima(cenario, "85.0000", grupos={"grupo": GRUPO_2, "motivo": MOTIVO})
    contestado = _vigente(cenario, ultima)

    with pytest.raises(DomainError) as recusa:
        _julgar(_peca(cenario, contestado), contestado, grupo_id=GRUPO_3)
    assert recusa.value.code == PIORA
    assert not DecisaoRecurso.objects.exists()


def test_o_recurso_nao_leva_acima_do_declarado(abrir):
    cenario = abrir(declarado=GRUPO_2)
    ultima = consolidar_a_ultima(cenario, "85.0000", grupos={"grupo": GRUPO_3, "motivo": MOTIVO})
    contestado = _vigente(cenario, ultima)

    with pytest.raises(DomainError) as recusa:
        _julgar(_peca(cenario, contestado), contestado, grupo_id=GRUPO_1)
    assert recusa.value.code == "group_not_lower"


def test_o_grupo_nao_comprovado_vai_a_trilha_sem_o_motivo(abrir):
    from processo_seletivo.auditoria.models import RegistroAuditoria
    from processo_seletivo.resultados.application.consolidacao import CONSOLIDAR

    cenario = abrir()
    ultima = consolidar_a_ultima(cenario, "85.0000", grupos={"grupo": GRUPO_2, "motivo": MOTIVO})
    evento = RegistroAuditoria.objects.get(
        operation=CONSOLIDAR, aggregate_id=_vigente(cenario, ultima).id
    )
    assert "Grupo de prioridade considerado: Grupo 2 — Outros campi." in evento.reason
    assert MOTIVO not in evento.reason
