"""O requerimento novo parte do município dito na inscrição (205, FR-10922 a FR-10925).

As quatro linhas da tabela do data-model, e o que o preenchimento **não** muda: rascunho que já
existe, o que o CEP decide e o que falta para enviar.
"""

import pytest

from processo_seletivo.editais.domain import residencia
from processo_seletivo.interface import distribuicao_geografica
from processo_seletivo.requerimentos.application import preencher
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.requerimento import campos_de_exemplo, enviar_atualizacao
from tests.fixtures.residencia import SERRA, VITORIA, abrir, publicar_perguntando, responder

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

ENDERECO = ("cep", "logradouro", "numero", "complemento", "bairro")
EM_BRANCO = ("",) * len(ENDERECO)


@pytest.fixture
def publicar(
    raiz_de_arquivos, api_client, manager_headers, process_payload, candidatos_registrados
):
    def publicar(momento, *, outro=False):
        return publicar_perguntando(
            api_client, manager_headers, process_payload, momento, outro=outro
        )

    return publicar


@pytest.fixture
def requerimento_de_antes(publicar):
    """Um certame anterior em que a pessoa enviou o requerimento, com endereço em Vitória."""
    from tests.fixtures.candidato import MARIA

    inscricao = abrir(publicar("AT_ENROLLMENT"))
    rascunho = preencher.abrir_rascunho(inscricao=inscricao)
    preencher.gravar(
        inscricao=inscricao, dados=campos_de_exemplo(), expected_revision=rascunho.revision
    )
    versao = preencher._conteudo(inscricao)
    return preencher.enviar(
        identidade=MARIA,
        inscricao=inscricao,
        versao_exibida_id=versao.id,
        declaracao_exibida=preencher.declaracao_publicada(versao.content),
        aceite=True,
    )


def _inscrita(publicar, onde=None):
    """Uma inscrição no certame novo, que pergunta o município ali, com a resposta dada."""
    from processo_seletivo.editais.models.perfis import PerfilVaga

    edital = publicar("AT_CALL", outro=True)
    perfil = PerfilVaga.objects.filter(edital=edital, code="TEC-LAB").get()
    inscricao = abrir(edital, perfil=perfil.id)
    return responder(inscricao, onde) if onde else inscricao


def _copiado(inscricao):
    """O que o rascunho novo receberia. A chamada que o abre é da 019, e não muda esta cópia."""
    return preencher._copiar_para_a_frente(inscricao)


def _resto(copiado):
    return tuple(copiado.get(campo, "") for campo in ENDERECO)


def test_sem_requerimento_anterior_vem_o_municipio_da_inscricao(publicar):
    copiado = _copiado(_inscrita(publicar, SERRA))

    assert (copiado["municipio"], copiado["uf"]) == ("Serra", "ES")
    assert _resto(copiado) == EM_BRANCO
    assert copiado["codigo_ibge"] == ""
    assert copiado["endereco_conferido_por_referencia"] is False


def test_o_mesmo_municipio_traz_o_endereco_inteiro(publicar, requerimento_de_antes):
    copiado = _copiado(_inscrita(publicar, VITORIA))

    assert (copiado["municipio"], copiado["uf"]) == ("Vitória", "ES")
    assert copiado["logradouro"] == "Rua Barão de Mauá"
    assert copiado["cep"] == requerimento_de_antes.cep


def test_quem_se_mudou_nao_recebe_a_rua_de_antes(publicar, requerimento_de_antes):
    copiado = _copiado(_inscrita(publicar, SERRA))

    assert (copiado["municipio"], copiado["uf"]) == ("Serra", "ES")
    assert _resto(copiado) == EM_BRANCO
    assert copiado["nome_da_mae"] == "Maria da Silva", "o resto da declaração continua vindo"


@pytest.mark.parametrize("opcao", ["EXTERIOR", "NAO_INFORMADA"])
def test_as_respostas_sem_municipio_nao_mexem_no_endereco(publicar, requerimento_de_antes, opcao):
    copiado = _copiado(_inscrita(publicar, {"estado": opcao, "municipio": ""}))

    assert copiado["municipio"] == "Vitória"
    assert copiado["logradouro"] == "Rua Barão de Mauá"


def test_a_inscricao_nova_nasce_com_o_municipio_do_requerimento(publicar, requerimento_de_antes):
    """O outro sentido da mesma regra (FR-10921), contra o banco e pelo comando."""
    inscricao = _inscrita(publicar)

    assert (inscricao.residencia_municipio, inscricao.residencia_uf) == ("Vitória", "ES")


def test_o_rascunho_que_ja_existe_nao_e_reescrito(publicar):
    inscricao = abrir(publicar("AT_ENROLLMENT"))
    rascunho = preencher.abrir_rascunho(inscricao=inscricao)
    assert rascunho.municipio == ""

    responder(_inscrita(publicar), SERRA)

    assert preencher.abrir_rascunho(inscricao=inscricao).municipio == ""


def test_a_tela_diz_de_onde_o_municipio_veio_ate_o_cep_chegar(publicar):
    _inscrita(publicar, SERRA)
    inscricao = abrir(publicar("AT_ENROLLMENT"))
    rascunho = preencher.abrir_rascunho(inscricao=inscricao)

    assert (rascunho.municipio, rascunho.uf) == ("Serra", "ES")
    assert preencher.municipio_veio_da_inscricao(rascunho)

    preencher.gravar(
        inscricao=inscricao, dados=campos_de_exemplo(), expected_revision=rascunho.revision
    )
    rascunho.refresh_from_db()
    assert not preencher.municipio_veio_da_inscricao(rascunho)


def test_o_que_falta_para_enviar_nao_muda(publicar):
    """FR-10925: preencher o município não dispensa o CEP nem mais nada."""
    _inscrita(publicar, SERRA)
    inscricao = abrir(publicar("AT_ENROLLMENT"))
    rascunho = preencher.abrir_rascunho(inscricao=inscricao)

    faltando = " ".join(preencher.faltando_para_enviar(rascunho))
    assert "CEP" in faltando


def test_a_correcao_posterior_do_requerimento_nao_muda_a_origem(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """O relatório lê o requerimento que acompanhou a inscrição, e não o sucessor (R-008)."""
    montagem = jornada.Montagem(gestor, api_client, manager_headers, process_payload)
    pessoa = jornada.montar("B2", montagem).pessoa
    enviar_atualizacao(pessoa, {**campos_de_exemplo(), "cep": "29160004", "municipio": "Serra"})
    assert pessoa.requerimentos.count() == 2

    secao = distribuicao_geografica.ler(
        pessoa.edital,
        {residencia.CHAVE: True, "matriculationRequest": {"moment": "AT_ENROLLMENT"}},
        [],
        minimo=1,
        frase_do_edital="",
        frase_do_perfil="",
    )

    lugares = {linha.localidade for linha in secao.geral.linhas}
    assert "Vitória/ES" in lugares and "Serra/ES" not in lugares
