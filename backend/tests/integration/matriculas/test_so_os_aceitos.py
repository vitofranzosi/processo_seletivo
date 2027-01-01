"""A planilha leva quem foi aceito, e as mesmas pessoas do pacote de documentos (219).

**A igualdade com a formalização é o centro deste arquivo** (SC-5941). A regra não se repete na
`matriculas` — ela chama o seletor da `117` —, e estes casos provam que chamá-lo basta: que o
recorte por marco não perde nem acrescenta ninguém, e que quem fica de fora é dito.
"""

from dataclasses import replace
from datetime import datetime
from unittest import mock
from zoneinfo import ZoneInfo

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from processo_seletivo.convocacao.application.selectors import contexto_do_recorte
from processo_seletivo.convocacao.domain import nomes as da_convocacao
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.divulgacao.models import Natureza
from processo_seletivo.formalizacao.application.conjunto import aptos
from processo_seletivo.matriculas.application.exportar import _rotulo_do_registro, compor
from processo_seletivo.matriculas.application.populacao import Populacao, opcoes, repartir
from processo_seletivo.matriculas.domain import nomes
from processo_seletivo.matriculas.models import GeracaoDeArquivo
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.convocacao import convocar, montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO
from tests.fixtures.documentos_da_convocacao import desfechar
from tests.fixtures.duas_listas import montar_duas_listas
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.formalizacao import convocar_direto, inscrever
from tests.fixtures.matriculas import (
    aceitar_sem_requerimento,
    conferir_e_aceitar,
    montar_cenario_da_exportacao,
    montar_turma_mista,
)
from tests.fixtures.renuncia import registrar_a_renuncia, renuncia_de, tornar_sem_efeito
from tests.fixtures.sorteio import LISTA_PPI
from tests.integration.matriculas.test_geracao import aberto, gerar_do_cenario
from tests.integration.matriculas.test_populacao import divulgar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

VITORIA = ZoneInfo("America/Sao_Paulo")


def dos_marcos(edital):
    """`(quem vai, {protocolo: razão})` somando as planilhas de todos os marcos do Edital."""
    vao, fora = [], {}
    for opcao in opcoes(edital):
        if opcao.especie == nomes.CONVOCACAO:
            lida = repartir(edital, opcao)
            vao += [str(alcancado.inscricao.id) for alcancado in lida.alcancados]
            fora.update(lida.de_fora)
    assert len(vao) == len(set(vao)), "ninguém vai duas vezes"
    return set(vao), fora


def do_pacote(edital):
    return {pessoa.inscricao_id for pessoa in aptos(edital, definicao=None)}


def compor_o_marco(ator, edital):
    [marco] = [o for o in opcoes(edital) if o.especie == nomes.CONVOCACAO]
    return compor(ator=ator, edital=edital, especie=marco.especie, referencia=marco.referencia)


def sucessora(convocacao, **mudancas):
    """Uma convocação gravada direto a partir de outra: correção, ou chamada posterior."""
    copiados = (
        "edital perfil_id marco_id lista_id inscricao especie fundamento apuracao "
        "ato_de_ordenacao_id corte_id versao"
    ).split()
    campos = {campo: getattr(convocacao, campo) for campo in copiados}
    campos |= {"criado_por": "teste-219", "criado_em": timezone.now()}
    return Convocacao.objects.create(**(campos | mudancas))


# ---------------------------------------------------------------------------
# O caso da auditoria
# ---------------------------------------------------------------------------


@pytest.fixture
def turma(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return montar_turma_mista(gestor, api_client, manager_headers, process_payload)


def test_so_a_aceita_vai_na_planilha(turma, quem_exporta):
    """SC-5940: uma linha no arquivo **aberto**, com as três tendo enviado o requerimento."""
    arquivo = gerar_do_cenario(quem_exporta, turma.edital)

    aba = aberto(arquivo).active
    assert [linha[0] for linha in aba.iter_rows(min_row=2, values_only=True)] == [
        turma.aceita.protocolo
    ]
    assert dict(arquivo.composicao.de_fora) == {
        turma.pendente.protocolo: nomes.SEM_DECISAO,
        turma.sem_decisao.protocolo: nomes.SEM_DECISAO,
    }
    assert arquivo.composicao.sem_decisao == 2


def test_o_registro_conta_quem_ficou_de_fora_e_nao_diz_quem(turma, quem_exporta):
    """FR-12266, SC-5943."""
    gerar_do_cenario(quem_exporta, turma.edital)

    registro = GeracaoDeArquivo.objects.get()
    assert registro.quantidade_de_linhas == 1
    assert registro.populacao_rotulo.endswith(" (fora do arquivo: 2)")
    for pessoa in (turma.aceita, turma.pendente, turma.sem_decisao):
        assert pessoa.protocolo not in registro.populacao_rotulo


def test_o_rotulo_longo_perde_o_nome_e_nao_a_contagem(turma, quem_exporta):
    """D-003: a coluna tem 255 caracteres, e Perfil e marco não têm limite que caiba nela."""
    longa = Populacao(nomes.CONVOCACAO, "", "x" * 300)
    composicao = replace(compor_o_marco(quem_exporta, turma.edital), populacao=longa)

    rotulo = _rotulo_do_registro(composicao)
    assert len(rotulo) == 255
    assert rotulo.endswith("… (fora do arquivo: 2)")


def test_a_decidida_entra_no_arquivo_seguinte_com_as_de_antes(turma, gestor, quem_exporta):
    """UX-3741: o próximo arquivo traz todos os aceitos, e não só os novos."""
    conferir_e_aceitar(turma.edital, gestor, turma.sem_decisao, chave="219-depois")

    composicao = compor_o_marco(quem_exporta, turma.edital)

    assert {linha[0] for linha in composicao.linhas} == {
        turma.aceita.protocolo,
        turma.sem_decisao.protocolo,
    }
    assert [protocolo for protocolo, _ in composicao.de_fora] == [turma.pendente.protocolo]


def test_aceite_no_intervalo_recusa_o_download_e_indeferimento_de_aberta_nao(
    turma, gestor, quem_exporta
):
    """D-004: a assinatura responde se o arquivo é o conferido, e não se o mundo parou."""
    antes = compor_o_marco(quem_exporta, turma.edital).assinatura
    desfechar(
        turma.edital,
        gestor,
        turma.pendente.convocacoes.get(),
        da_convocacao.INDEFERIMENTO,
        "219-indefere",
    )
    assert compor_o_marco(quem_exporta, turma.edital).assinatura == antes

    conferir_e_aceitar(turma.edital, gestor, turma.sem_decisao, chave="219-aceita")
    assert compor_o_marco(quem_exporta, turma.edital).assinatura != antes


# ---------------------------------------------------------------------------
# O requerimento que falta
# ---------------------------------------------------------------------------


def test_a_aberta_sem_requerimento_nao_impede_e_a_aceita_sem_requerimento_impede(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, quem_exporta
):
    """FR-12261, FR-12262, SC-5944."""
    edital, [aceita] = montar_cenario_da_exportacao(
        gestor, api_client, manager_headers, process_payload, prefixo="219-sem-req", quantos=1
    )
    outra = inscrever(edital, 1, documentos=())
    convocar_direto(edital, outra)

    composicao = compor_o_marco(quem_exporta, edital)
    assert [linha[0] for linha in composicao.linhas] == [aceita.protocolo]
    assert composicao.de_fora == ((outra.protocolo, nomes.SEM_DECISAO),)

    aceitar_sem_requerimento(edital, gestor, outra, chave="219-sem-req-aceite")
    with pytest.raises(DomainError) as recusa:
        compor_o_marco(quem_exporta, edital)
    assert recusa.value.code == nomes.DECLARACAO_FALTANDO
    assert outra.protocolo in recusa.value.detail


def test_sem_nenhum_aceito_a_recusa_diz_quem_falta_decidir(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, quem_exporta
):
    """FR-12265: há gente, e o que falta é a decisão. Dizer "não tem ninguém" mandaria embora."""
    edital, convocadas = montar_cenario_da_exportacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="219-ninguem",
        aceitar=False,
    )

    with pytest.raises(DomainError) as recusa:
        compor_o_marco(quem_exporta, edital)

    assert recusa.value.code == nomes.POPULACAO_VAZIA
    assert "não tem ninguém" not in recusa.value.detail
    assert nomes.SEM_DECISAO in recusa.value.detail
    for pessoa in convocadas:
        assert pessoa.protocolo in recusa.value.detail


# ---------------------------------------------------------------------------
# As mesmas pessoas do pacote de documentos (SC-5941)
# ---------------------------------------------------------------------------


@pytest.fixture
def convocadas(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """Duas aceitas, no estado de partida de cada caso."""
    return montar_cenario_da_exportacao(
        gestor, api_client, manager_headers, process_payload, prefixo="219-igual"
    )


def corrigir_o_aceite(edital, gestor, pessoa):
    from processo_seletivo.convocacao.application.desfechar import desfechar as registrar

    registrar(
        actor=gestor,
        processo_id=edital.processo_id,
        convocacao_id=pessoa.convocacoes.get().id,
        especie=da_convocacao.INDEFERIMENTO,
        fundamento="Documento falso.",
        motivo="Correção do aceite.",
        ciencia_da_saida=True,
        idempotency_key="219-corrige",
        correlation_id="teste-219",
    )


def corrigir_a_convocacao(edital, gestor, pessoa):
    anterior = pessoa.convocacoes.get()
    sucessora(anterior, convocacao_anterior=anterior, motivo_da_sucessao="Vencimento corrigido")


def chamar_de_novo(edital, gestor, pessoa):
    sucessora(pessoa.convocacoes.get(), chamada=2)


def chamar_em_outro_marco(edital, gestor, pessoa):
    sucessora(pessoa.convocacoes.get(), marco_id=pessoa.pk)


def renunciar(edital, gestor, pessoa):
    renuncia_de(pessoa)


def renunciar_e_registrar(edital, gestor, pessoa):
    registrar_a_renuncia(gestor, renuncia_de(pessoa), ciencia_do_aceite=True)


@pytest.mark.parametrize(
    ("acontecer", "razao"),
    [
        (corrigir_o_aceite, None),
        (corrigir_a_convocacao, nomes.SEM_DECISAO),
        (chamar_de_novo, nomes.SEM_DECISAO),
        (chamar_em_outro_marco, nomes.ACEITE_SUPERADO),
        (renunciar, nomes.RENUNCIA_A_ESPERA),
        (renunciar_e_registrar, None),
    ],
)
def test_quem_deixa_de_ser_apta_sai_dos_dois_e_a_tela_diz(convocadas, gestor, acontecer, razao):
    edital, [pessoa, outra] = convocadas
    assert dos_marcos(edital) == ({str(pessoa.id), str(outra.id)}, {})
    assert do_pacote(edital) == {str(pessoa.id), str(outra.id)}

    acontecer(edital, gestor, pessoa)

    vao, fora = dos_marcos(edital)
    assert vao == do_pacote(edital) == {str(outra.id)}
    assert fora == ({pessoa.protocolo: razao} if razao else {})


def test_a_renuncia_tornada_sem_efeito_devolve_a_pessoa_aos_dois(convocadas, gestor):
    edital, [pessoa, outra] = convocadas

    tornar_sem_efeito(gestor, renuncia_de(pessoa))

    vao, fora = dos_marcos(edital)
    assert vao == do_pacote(edital) == {str(pessoa.id), str(outra.id)}
    assert fora == {}


def test_a_regularizada_vai_nos_dois(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """FR-12260: regularização inclui, como o aceite."""
    edital, _, _ = montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="219-regulariza",
        indeferidas=(0, 1),
    )
    primeira = contexto_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )["regularizaveis"][0]
    convocar(
        edital,
        gestor,
        primeira,
        especie=da_convocacao.PARA_REGULARIZAR,
        idempotency_key="219-regulariza-convocar",
    )
    convocacao = Convocacao.objects.get(edital=edital)
    desfechar(edital, gestor, convocacao, da_convocacao.REGULARIZACAO, "219-regulariza")

    vao, _ = dos_marcos(edital)
    assert vao == do_pacote(edital) == {str(primeira)}


@pytest.mark.parametrize("aceita_em", [None, LISTA_PPI])
def test_nas_duas_listas_do_curso_vale_a_chamada_mais_recente(
    aceita_em, gestor, api_client, manager_headers, process_payload
):
    """D-002: a mais recente é a da PPI. Aceita só na ampla, ela fica fora dos dois destinos.

    A regra é a da `117`, e o achado está no `research.md`: aqui se prova que os dois destinos não
    divergem e que a pessoa **não some em silêncio** da planilha.
    """
    duas = montar_duas_listas(gestor, api_client, manager_headers, process_payload, prefixo="219")
    atos = dict(zip((None, LISTA_PPI), duas.chamar_nas_duas(), strict=True))
    duas.publicar(*atos.values())
    outra = LISTA_PPI if aceita_em is None else None
    duas.desfechar(atos[aceita_em]["id"], da_convocacao.ACEITE, chave="219-aceite")
    protocolo = Convocacao.objects.get(id=atos[None]["id"]).inscricao.protocolo

    vao, fora = dos_marcos(duas.edital)
    assert vao == do_pacote(duas.edital)
    assert (duas.pessoa in vao) is (aceita_em == LISTA_PPI)
    if aceita_em is None:
        assert fora[protocolo] == nomes.SEM_DECISAO

    duas.desfechar(atos[outra]["id"], da_convocacao.INDEFERIMENTO, chave="219-indefere")

    vao, fora = dos_marcos(duas.edital)
    assert vao == do_pacote(duas.edital)
    assert (duas.pessoa in vao) is (aceita_em == LISTA_PPI)
    assert fora.get(protocolo) == (nomes.ACEITE_SUPERADO if aceita_em is None else None)


# ---------------------------------------------------------------------------
# A hora e o custo
# ---------------------------------------------------------------------------


@pytest.mark.usefixtures("em_dezembro_de_2026")
def test_o_nome_do_arquivo_traz_a_hora_do_relogio_da_parede(convocadas, quem_exporta):
    """FR-12268, SC-5942: às 22h30 de 24/12 em Vitória já é 25/12 em UTC."""
    edital, _ = convocadas
    noite = datetime(2027, 12, 24, 22, 30, tzinfo=VITORIA).astimezone(ZoneInfo("UTC"))
    with mock.patch("django.utils.timezone.now", return_value=noite):
        arquivo = gerar_do_cenario(quem_exporta, edital)

    assert arquivo.nome == f"matriculas-{edital.number}-{edital.year}-20271224-2230.xlsx"


@pytest.mark.usefixtures("em_dezembro_de_2026")
def test_o_rotulo_do_resultado_traz_o_dia_do_relogio_da_parede(convocadas):
    edital, _ = convocadas
    noite = datetime(2027, 12, 23, 22, 30, tzinfo=VITORIA).astimezone(ZoneInfo("UTC"))
    with mock.patch("django.utils.timezone.now", return_value=noite):
        divulgar(edital, natureza=Natureza.DEFINITIVA, chave="219-definitivo")
    [resultado] = [o for o in opcoes(edital) if o.especie == nomes.RESULTADO]

    assert resultado.rotulo == "Resultado definitivo divulgado em 23/12/2027"


def test_as_consultas_nao_crescem_com_quem_esta_em_aberto(convocadas, quem_exporta):
    """O caso normal passa a ser muita gente em aberto e poucos aceitos."""
    edital, _ = convocadas

    def consultas():
        with CaptureQueriesContext(connection) as capturadas:
            compor_o_marco(quem_exporta, edital)
        return len(capturadas)

    convocar_direto(edital, inscrever(edital, 1, documentos=()))
    consultas()  # a primeira leitura enche os caches do processo, e não conta
    com_uma = consultas()
    for numero in range(2, 8):
        convocar_direto(edital, inscrever(edital, numero, documentos=()))

    assert consultas() == com_uma
