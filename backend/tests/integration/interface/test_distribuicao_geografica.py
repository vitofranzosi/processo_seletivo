"""A leitura da distribuição geográfica, contra o banco (205, FR-10926 a FR-10931).

Inscrições gravadas direto, porque o que se prova é a conta: quantas de cada lugar, o que se soma,
o que não se diz. O caminho do candidato até a coluna é de `test_residencia_na_inscricao.py`.
"""

import uuid
from types import SimpleNamespace

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from processo_seletivo.editais.domain import residencia as pergunta
from processo_seletivo.inscricoes.domain import residencia
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import distribuicao_geografica
from processo_seletivo.requerimentos.domain import nomes
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula
from tests.fixtures import requerimento
from tests.integration.requerimentos.conftest import (  # noqa: F401
    inscricao,
    versao_consolidada,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

NA_INSCRICAO = {pergunta.CHAVE: True}
NO_REQUERIMENTO = {pergunta.CHAVE: True, "matriculationRequest": {"moment": "AT_ENROLLMENT"}}
SERRA = residencia.ler("ES", "Serra")
VITORIA = residencia.ler("ES", "Vitória")
VIANA = residencia.ler("ES", "Viana")
FORA = residencia.Resposta(residencia.EXTERIOR)
CALADA = residencia.Resposta(residencia.NAO_INFORMADA)
DO_EDITAL, DO_PERFIL = "frase do edital", "frase do perfil"


@pytest.fixture
def edital(inscricao, versao_consolidada):  # noqa: F811
    return inscricao.edital


def _perfil(nome="Curso A", motivo=""):
    return SimpleNamespace(id=str(uuid.uuid4()), nome=nome, local="Serra", motivo_da_omissao=motivo)


def _inscrever(edital, perfil, resposta, quantas, **campos):
    agora = timezone.now()
    enviada = {
        "status": Inscricao.Status.SUBMETIDA,
        "submitted_at": agora,
        "versao_aceita": edital.versoes_consolidadas.first(),
        "declaracoes_aceitas_em": agora,
    }
    return Inscricao.objects.bulk_create(
        Inscricao(
            identity_subject=f"cand:{uuid.uuid4().hex}",
            edital=edital,
            profile_id=perfil.id,
            created_at=agora,
            cpf_normalizado="52998224725",
            protocolo=f"P-{uuid.uuid4().hex[:10]}",
            **{**enviada, **resposta.colunas(), **campos},
        )
        for _ in range(quantas)
    )


def _ler(edital, perfis, conteudo=NA_INSCRICAO):
    return distribuicao_geografica.ler(
        edital, conteudo, perfis, minimo=5, frase_do_edital=DO_EDITAL, frase_do_perfil=DO_PERFIL
    )


def _linhas(distribuicao):
    return [(linha.localidade, linha.inscricoes) for linha in distribuicao.linhas]


def test_sem_a_pergunta_nao_ha_secao_nem_consulta(edital):
    with CaptureQueriesContext(connection) as consultas:
        assert _ler(edital, [_perfil()], conteudo={}) is None
    assert not consultas.captured_queries


def test_as_linhas_somam_no_edital_e_em_cada_curso(edital):
    a, b = _perfil("A"), _perfil("B")
    _inscrever(edital, a, SERRA, 8)
    _inscrever(edital, a, VITORIA, 3)
    _inscrever(edital, a, CALADA, 1)
    _inscrever(edital, b, VITORIA, 6)
    _inscrever(edital, b, FORA, 9)
    _inscrever(edital, b, VIANA, 2)

    with CaptureQueriesContext(connection) as consultas:
        secao = _ler(edital, [a, b])

    assert len(consultas.captured_queries) == 1
    assert _linhas(secao.geral) == [
        ("Fora do Brasil", 9),
        ("Vitória/ES", 9),
        ("Serra/ES", 8),
        ("Outras localidades", 2),
        ("Prefere não informar", 1),
    ]
    do_a, do_b = secao.por_oferta
    assert _linhas(do_a) == [
        ("Serra/ES", 8),
        ("Outras localidades", 3),
        ("Prefere não informar", 1),
    ]
    assert _linhas(do_b) == [
        ("Fora do Brasil", 9),
        ("Vitória/ES", 6),
        ("Outras localidades", 2),
    ]


def test_rascunho_e_cancelada_nao_contam(edital):
    perfil = _perfil()
    _inscrever(edital, perfil, SERRA, 5)
    _inscrever(
        edital,
        perfil,
        SERRA,
        4,
        status=Inscricao.Status.RASCUNHO,
        submitted_at=None,
        versao_aceita=None,
        declaracoes_aceitas_em=None,
    )
    _inscrever(edital, perfil, VITORIA, 6, status=Inscricao.Status.CANCELADA)

    assert _linhas(_ler(edital, [perfil]).geral) == [("Serra/ES", 5)]


def test_com_um_so_curso_a_tabela_dele_e_a_geral(edital):
    perfil = _perfil()
    _inscrever(edital, perfil, SERRA, 5)

    assert _ler(edital, [perfil]).por_oferta == ()


def test_quem_o_relatorio_ja_omite_nao_tem_tabela(edital):
    grande, omitido, vazio = _perfil("A"), _perfil("B", motivo="complemento"), _perfil("C")
    _inscrever(edital, grande, SERRA, 7)
    _inscrever(edital, omitido, VITORIA, 7)

    secao = _ler(edital, [grande, omitido, vazio])

    assert [(d.motivo, bool(d.linhas)) for d in secao.por_oferta] == [
        ("", True),
        ("complemento", False),
        (DO_PERFIL, False),
    ]


def test_edital_com_menos_de_cinco_diz_so_a_frase(edital):
    perfil = _perfil()
    _inscrever(edital, perfil, SERRA, 4)

    geral = _ler(edital, [perfil]).geral
    assert (geral.motivo, geral.linhas) == (DO_EDITAL, ())


def _requerer(inscricoes, versao, *, uf, municipio, status=nomes.ENVIADO):
    agora = timezone.now()
    return RequerimentoDeMatricula.objects.bulk_create(
        RequerimentoDeMatricula(
            inscricao=enviada,
            status=status,
            disponibilizado_em=agora,
            created_at=agora,
            enviado_em=agora,
            versao_aceita=versao,
            declaracao_hash="0" * 64,
            declaracao_aceita_em=agora,
            **{**requerimento.campos_de_exemplo(), "uf": uf, "municipio": municipio},
        )
        for enviada in inscricoes
    )


def test_com_o_requerimento_a_fonte_e_o_endereco_dele(edital, versao_consolidada):  # noqa: F811
    """Grafia diferente da mesma cidade se soma; o que não está na lista não vira lugar nenhum."""
    perfil = _perfil()
    vazia = residencia.Resposta()
    _requerer(
        _inscrever(edital, perfil, vazia, 3), versao_consolidada, uf="ES", municipio="VITORIA"
    )
    _requerer(
        _inscrever(edital, perfil, vazia, 4), versao_consolidada, uf="ES", municipio="Vitória"
    )
    _requerer(
        _inscrever(edital, perfil, vazia, 2), versao_consolidada, uf="ES", municipio="Vila Nova"
    )
    _inscrever(edital, perfil, vazia, 1)

    assert _linhas(_ler(edital, [perfil], NO_REQUERIMENTO).geral) == [
        ("Vitória/ES", 7),
        ("Não identificado", 3),
    ]
