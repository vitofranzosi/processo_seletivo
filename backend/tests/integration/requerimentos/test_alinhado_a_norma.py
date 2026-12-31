"""Nascimento, renda por pessoa e RG facultativo no envio (242, Entrega 1)."""

import pytest

from processo_seletivo.requerimentos.application import exigencia, preencher
from processo_seletivo.requerimentos.domain import nomes
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.candidato import MARIA
from tests.fixtures.requerimento import DECLARACAO

pytestmark = pytest.mark.django_db(transaction=True)

SEM_RG = {"rg": "", "rg_orgao_emissor": "", "rg_expedido_em": ""}


def enviar(inscricao, dados):
    preencher.abrir_rascunho(inscricao=inscricao)
    preencher.gravar(inscricao=inscricao, dados=dados, expected_revision=None)
    return preencher.enviar(
        identidade=MARIA,
        inscricao=inscricao,
        versao_exibida_id=str(exigencia.versao_vigente(inscricao).id),
        declaracao_exibida=DECLARACAO,
        aceite=True,
    )


@pytest.mark.parametrize(
    ("resposta", "gravado"),
    [
        ({"nacionalidade": nomes.BRASIL, "uf_natal": "ES"}, ("ES", "")),
        # O que não cabe chega sem script, e não se grava.
        (
            {
                "nacionalidade": nomes.BRASILEIRA_DO_EXTERIOR,
                "municipio_natal": "Lisboa",
                "uf_natal": "ES",
                "pais_da_nacionalidade": "PT",
            },
            ("", ""),
        ),
        (
            {
                "nacionalidade": nomes.ESTRANGEIRA,
                "municipio_natal": "",
                "uf_natal": "AC",
                "pais_da_nacionalidade": "PT",
            },
            ("", "PT"),
        ),
    ],
    ids=["nascida-no-brasil", "brasileira-do-exterior", "estrangeira"],
)
def test_cada_nacionalidade_envia_sem_rg_e_sem_declarar_nada_falso(
    inscricao_na_inscricao, campos_declarados, resposta, gravado
):
    """SC-7802, FR-14421, FR-14422, FR-14440."""
    enviado = enviar(inscricao_na_inscricao, {**campos_declarados, **SEM_RG, **resposta})

    assert enviado.status == nomes.ENVIADO
    assert (enviado.uf_natal, enviado.pais_da_nacionalidade) == gravado
    assert enviado.rg_expedido_em is None


@pytest.mark.parametrize(
    ("resposta", "falta"),
    [
        ({"nacionalidade": nomes.BRASIL, "uf_natal": ""}, "a UF de nascimento"),
        ({"nacionalidade": nomes.ESTRANGEIRA}, "o país da nacionalidade"),
        ({"renda_por_pessoa_faixa": ""}, "a faixa de renda por pessoa"),
    ],
)
def test_o_que_cabe_e_falta_continua_impedindo(
    inscricao_na_inscricao, campos_declarados, resposta, falta
):
    with pytest.raises(DomainError) as recusa:
        enviar(inscricao_na_inscricao, {**campos_declarados, **resposta})
    assert falta in recusa.value.detail


def test_o_rg_pela_metade_e_aceito(inscricao_na_inscricao, campos_declarados):
    """FR-14441."""
    enviado = enviar(inscricao_na_inscricao, {**campos_declarados, **SEM_RG, "rg": "123"})
    assert (enviado.rg, enviado.rg_orgao_emissor) == ("123", "")


def test_a_soma_da_familia_nao_se_copia_e_continua_legivel(
    inscricao_na_inscricao, segunda_inscricao_da_mesma_pessoa, campos_declarados
):
    """FR-14432: a pessoa responde de novo, e o enviado diz o que disse."""
    from processo_seletivo.requerimentos.domain import rotulos
    from processo_seletivo.requerimentos.models import RequerimentoDeMatricula

    preencher.abrir_rascunho(inscricao=inscricao_na_inscricao)
    # Como o banco guardava antes da `242`.
    RequerimentoDeMatricula.objects.update(renda_familiar_faixa=nomes.ATE_MEIO)
    enviado = enviar(inscricao_na_inscricao, campos_declarados)
    enviado.renda_por_pessoa_faixa = ""

    novo = preencher.abrir_rascunho(inscricao=segunda_inscricao_da_mesma_pessoa)

    assert novo.renda_familiar_faixa == ""
    campos = [campo for _, grupo in rotulos.grupos_de(enviado) for campo in grupo]
    assert "renda_familiar_faixa" in campos
    assert "renda_por_pessoa_faixa" not in campos


def test_sao_treze_os_obrigatorios_de_quem_nasceu_no_brasil():
    """SC-7804: eram dezesseis."""
    from types import SimpleNamespace

    vazio = SimpleNamespace(
        **dict.fromkeys(preencher.CAMPOS_DECLARADOS, ""),
    )
    vazio.nacionalidade = nomes.BRASIL
    # A própria nacionalidade está respondida: são as outras doze.
    assert len(preencher.faltando_para_enviar(vazio)) == 12
