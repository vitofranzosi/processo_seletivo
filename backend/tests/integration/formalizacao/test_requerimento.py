"""O Requerimento de Matrícula entre os documentos do setor (221).

A escolha da presidência, a leitura e o pacote, quem alcança, o que nunca vaza, e a atualização
enviada depois do pacote.
"""

import json
import re

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.auditoria.selectors import _atos_da_conducao
from processo_seletivo.convocacao.application.documentos import gravar_lista_da_chamada
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.formalizacao.application import conjunto, definir, situacao
from processo_seletivo.formalizacao.domain import nomes
from processo_seletivo.formalizacao.models import ExportacaoDeFormalizacao
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula
from tests.fixtures.documentos_da_convocacao import HISTORICO, Titular
from tests.fixtures.formalizacao import (
    definir_documentos,
    designar_direto,
    gerar_pacote,
    montar_cenario_da_formalizacao,
    servido,
    tornar_apta,
)
from tests.fixtures.requerimento import campos_de_exemplo, enviar_atualizacao
from tests.integration.formalizacao.apoio import (
    abrir_zip,
    baixar,
    comprovante_da,
    conferencia,
    documentos_do,
    exportar_pessoa,
    relacao,
    sha,
    verificar,
)
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

COM_ELE = [HISTORICO, nomes.REQUERIMENTO]
#: Valores declarados que não podem aparecer fora do PDF (FR-401 da `029`; FR-12331).
DECLARADOS = ("Maria da Silva", "1234567", "Barão de Mauá", "29040860", "29040-860", "SSP-ES")


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, seletor):
    montado = montar_cenario_da_formalizacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        aptas=2,
        nomes=["Alice Souza", "Bernardo Lima"],
        prefixo="requerimento-221",
        requerimento=True,
    )
    designar_direto(montado.edital, "rui")
    return montado


@pytest.fixture
def setor(client, cenario):
    identificar(client, "rui", ["formalizacao"])
    return client


def texto(resposta):
    corpo = resposta.content.decode().split("<main", 1)[1]
    return " ".join(re.sub(r"<[^>]+>", " ", corpo).split())


def pessoa_de(cenario, posicao=0):
    inscricao = cenario.inscricoes_aptas[posicao]
    return next(
        p
        for p in conjunto.aptos(cenario.edital, definicao=definir.vigente(cenario.edital))
        if p.inscricao_id == str(inscricao.id)
    )


def o_requerimento(cenario, posicao=0):
    return next(d for d in pessoa_de(cenario, posicao).documentos if d.gerado)


def url_dele(cenario, posicao=0, documento=None):
    documento = documento or o_requerimento(cenario, posicao)
    return reverse(
        "interface:formalizacao-documento",
        args=[
            cenario.edital.id,
            cenario.inscricoes_aptas[posicao].id,
            nomes.ORIGEM_REQUERIMENTO,
            documento.objeto_id,
        ],
    )


def atualizar(inscricao, **ajustes):
    return enviar_atualizacao(
        inscricao, {**campos_de_exemplo(), **ajustes}, identidade=Titular(inscricao)
    )


# --- A escolha (FR-12310 a FR-12313) --------------------------------------------------------------


def test_e_a_ultima_opcao_desmarcada_e_diz_o_que_leva(client, cenario):
    identificar(client, "maria", [])
    url = reverse("interface:formalizacao-definicao", args=[cenario.edital.id])
    html = client.get(url).content.decode()
    opcoes = re.findall(r'name="requisito" value="([^"]+)"( checked)?', html)
    assert opcoes[-1] == (nomes.REQUERIMENTO, "")
    assert nomes.AVISO_DO_REQUERIMENTO in html
    # A nota de que ele sai por outra porta não disputa com a opção (FR-12337).
    assert "requerimento-por-outra-porta" not in html


def test_o_atalho_marca_os_documentos_e_nao_ele(client, cenario):
    identificar(client, "maria", [])
    url = reverse("interface:formalizacao-definicao", args=[cenario.edital.id])
    html = client.post(url, {"atalho": "convocacao"}).content.decode()
    marcados = re.findall(r'name="requisito" value="([^"]+)" checked', html)
    assert marcados
    assert nomes.REQUERIMENTO not in marcados


def test_incluir_e_uma_versao_com_motivo_e_historico(client, cenario):
    identificar(client, "maria", [])
    url = reverse("interface:formalizacao-definicao", args=[cenario.edital.id])
    dados = {"requisito": COM_ELE, "motivo": "O Registro Acadêmico matricula com ele."}
    assert client.post(url, {**dados, "motivo": ""}).status_code == 422
    assert definir.vigente(cenario.edital) is None
    assert client.post(url, dados).status_code == 302
    versao = definir.historico(cenario.edital)[0]
    assert "Requerimento de Matrícula" in versao.acrescentados


def test_sem_inclui_lo_nada_muda_para_o_setor(setor, cenario, gestor):
    """FR-12312, SC-5963: quem já tinha definição continua com a mesma página e o mesmo pacote."""
    definir_documentos(cenario.edital, gestor, [HISTORICO])
    pessoa = pessoa_de(cenario)
    assert [d.nome for d in pessoa.documentos] == ["Histórico escolar"]
    pagina = texto(setor.get(reverse("interface:formalizacao-edital", args=[cenario.edital.id])))
    assert "a presidência da comissão pode incluí-lo" in pagina
    pacote = abrir_zip(exportar_pessoa(setor, cenario.edital, cenario.inscricoes_aptas[0]))
    assert not [n for n in documentos_do(pacote) if "Requerimento" in n]


def test_a_definicao_so_com_ele_vale(setor, cenario, gestor):
    definir_documentos(cenario.edital, gestor, [nomes.REQUERIMENTO])
    pacote = abrir_zip(exportar_pessoa(setor, cenario.edital, cenario.inscricoes_aptas[0]))
    assert len(documentos_do(pacote)) == 1


# --- No setor (FR-12330 a FR-12334) ---------------------------------------------------------------


def test_o_setor_o_ve_baixa_e_a_trilha_do_edital_o_alcanca(setor, cenario, gestor):
    definir_documentos(cenario.edital, gestor, COM_ELE)
    inscricao = cenario.inscricoes_aptas[0]
    pagina = setor.get(
        reverse("interface:formalizacao-pessoa", args=[cenario.edital.id, inscricao.id])
    )
    assert "declarado pela pessoa; sem conferência, enviado em" in texto(pagina)
    assert "Declarado" in texto(pagina)
    assert "requerimento-por-outra-porta" not in pagina.content.decode()

    visto = setor.get(url_dele(cenario))
    assert visto["Content-Disposition"].startswith("inline")
    assert "no-store" in visto["Cache-Control"]
    assert servido(visto).startswith(b"%PDF-")
    baixado = setor.get(url_dele(cenario) + "?baixar=1")
    assert "Requerimento" in baixado["Content-Disposition"]
    servido(baixado)

    requerimento = RequerimentoDeMatricula.objects.get(inscricao=inscricao)
    eventos = RegistroAuditoria.objects.filter(aggregate_id=requerimento.id)
    assert {nomes.VISUALIZAR, nomes.DOWNLOAD} <= set(eventos.values_list("operation", flat=True))
    assert requerimento.id in _atos_da_conducao(cenario.edital)


def test_o_pacote_o_traz_com_as_duas_relacoes_e_o_resumo(setor, cenario, gestor):
    definir_documentos(cenario.edital, gestor, COM_ELE)
    resposta = verificar(setor, cenario.edital)
    pacote = abrir_zip(baixar(setor, cenario.edital, comprovante_da(resposta)))
    dele = [n for n in documentos_do(pacote) if n.endswith(" - Requerimento de Matrícula.pdf")]
    assert len(dele) == 2

    # Ninguém o confere: nem o ✓ da comissão na relação, nem uma data na conferência técnica.
    cabecalho, colunas, linhas = relacao(pacote)
    assert cabecalho["✓ declarado"] == "arquivo no pacote, declarado pela pessoa e sem conferência"
    alice = next(x for x in linhas if "Alice Souza" in x)
    assert alice[colunas.index(nomes.NOME_DO_REQUERIMENTO)] == "✓ declarado"
    _, colunas, linhas = conferencia(pacote)
    dos_requerimentos = [
        x for x in linhas if nomes.REQUERIMENTO in x and x[colunas.index("SHA-256")]
    ]
    assert {x[colunas.index("Conferência")] for x in dos_requerimentos} == {nomes.DECLARADO}
    resumos = {x[colunas.index("SHA-256")] for x in linhas if nomes.REQUERIMENTO in x}
    assert resumos == {sha(pacote.read(n)) for n in dele}
    registro = ExportacaoDeFormalizacao.objects.get()
    assert resumos == {
        d["sha256"] for d in registro.documentos if d["origem"] == nomes.ORIGEM_REQUERIMENTO
    }


def test_nenhum_dado_declarado_sai_do_pdf(setor, cenario, gestor):
    """FR-12331, FR-12340, SC-5961."""
    definir_documentos(cenario.edital, gestor, COM_ELE)
    inscricao = cenario.inscricoes_aptas[0]
    endereco = url_dele(cenario)
    servido(setor.get(endereco))
    resposta = verificar(setor, cenario.edital)
    telas = [
        resposta.content.decode(),
        endereco,
        setor.get(reverse("interface:formalizacao-edital", args=[cenario.edital.id])),
        setor.get(reverse("interface:formalizacao-pessoa", args=[cenario.edital.id, inscricao.id])),
    ]
    telas = [t if isinstance(t, str) else t.content.decode() for t in telas]
    pacote = abrir_zip(baixar(setor, cenario.edital, comprovante_da(resposta)))
    indices = [pacote.read(n).decode() for n in pacote.namelist() if n.endswith(".csv")]
    trilha = json.dumps(
        list(
            RegistroAuditoria.objects.filter(operation__startswith="FORMALIZACAO_").values(
                "reason", "detalhe", "new_state"
            )
        ),
        default=str,
    )
    for lugar in (*telas, *indices, *pacote.namelist(), trilha):
        for valor in DECLARADOS:
            assert valor not in lugar, valor


@pytest.mark.parametrize(
    ("quem", "papeis", "esperado"),
    [
        ("maria", [], 403),
        ("gil", ["gestor"], 403),
        ("ana", ["auditor"], 403),
        ("eva", ["exportador"], 403),
        ("bia", ["formalizacao"], 404),
    ],
)
def test_ninguem_mais_o_alcanca(client, cenario, gestor, quem, papeis, esperado):
    """SC-5960: a presidência que o inclui também não o abre (FR-3665 da `117`)."""
    definir_documentos(cenario.edital, gestor, COM_ELE)
    identificar(client, quem, papeis)
    assert client.get(url_dele(cenario)).status_code == esperado


def test_fora_da_definicao_o_endereco_nao_existe(setor, cenario, gestor):
    definir_documentos(cenario.edital, gestor, COM_ELE)
    endereco = url_dele(cenario)
    definir_documentos(cenario.edital, gestor, [HISTORICO])
    assert setor.get(endereco).status_code == 404


def test_sem_envio_e_nao_apresentado_e_a_pessoa_sai_no_pacote(setor, cenario, gestor, monkeypatch):
    """FR-12333: o aceite anterior à `211` podia nascer sem ele."""
    definir_documentos(cenario.edital, gestor, COM_ELE)
    from processo_seletivo.formalizacao.application import requerimento

    monkeypatch.setattr(requerimento, "enviados", lambda ids: {})
    assert o_requerimento(cenario).situacao == nomes.NAO_APRESENTADO
    pacote = abrir_zip(exportar_pessoa(setor, cenario.edital, cenario.inscricoes_aptas[0]))
    assert len(documentos_do(pacote)) == 1


# --- A atualização (FR-12335, FR-12336) -----------------------------------------------------------


def chamar_de_novo(cenario, gestor, posicao, *, numero):
    """A segunda chamada da mesma pessoa, em aberto: é nela que a `189` deixa atualizar."""
    inscricao, primeira = cenario.aptas[posicao]
    segunda = Convocacao.objects.create(
        **{
            campo.attname: getattr(primeira, campo.attname)
            for campo in Convocacao._meta.concrete_fields
            if campo.name not in ("id", "chamada", "criado_em")
        },
        chamada=2,
        criado_em=timezone.now(),
    )
    gravar_lista_da_chamada(segunda, versao=segunda.versao)
    atualizar(inscricao, logradouro="Rua Nova")
    tornar_apta(cenario.edital, gestor, inscricao, segunda, numero=numero)


def test_atualizar_numa_chamada_nova_devolve_a_pessoa_com_a_razao(setor, cenario, gestor):
    definir_documentos(cenario.edital, gestor, [nomes.REQUERIMENTO])
    gerar_pacote(cenario.edital, *cenario.inscricoes_aptas)
    chamar_de_novo(cenario, gestor, 1, numero=92)
    leitura = situacao.ler(cenario.edital, definicao=definir.vigente(cenario.edital))
    assert [p.nome for p in leitura.das(situacao.A_EXPORTAR)] == ["Bernardo Lima"]
    pagina = texto(setor.get(reverse("interface:formalizacao-edital", args=[cenario.edital.id])))
    assert "Requerimento de Matrícula (a pessoa o atualizou depois do último pacote)" in pagina


def test_incluir_depois_do_pacote_devolve_pela_definicao(cenario, gestor):
    definir_documentos(cenario.edital, gestor, [HISTORICO])
    gerar_pacote(cenario.edital, *cenario.inscricoes_aptas)
    definir_documentos(cenario.edital, gestor, COM_ELE)
    leitura = situacao.ler(cenario.edital, definicao=definir.vigente(cenario.edital))
    falta = [f for faltas in leitura.faltas.values() for f in faltas]
    assert len(falta) == 2
    assert all(f.entrou_em and not f.atualizado for f in falta)


def test_o_resumo_da_verificacao_cobre_o_arquivo_gerado(setor, cenario, gestor, monkeypatch):
    """FR-12336: o que se baixa é o que se verificou, também quando não há resumo gravado."""
    definir_documentos(cenario.edital, gestor, COM_ELE)
    comprovante = comprovante_da(verificar(setor, cenario.edital))
    monkeypatch.setattr(nomes, "CAMPOS_FORA_DO_SETOR", ("cor_raca",))
    recusa = baixar(setor, cenario.edital, comprovante)
    assert recusa.status_code == 409
    assert not ExportacaoDeFormalizacao.objects.exists()


def test_as_consultas_nao_crescem_com_as_pessoas(cenario, gestor):
    """SC-5964: um a mais, e um só, que a leitura sem ele."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    def consultas(requisitos):
        definicao = definir_documentos(cenario.edital, gestor, requisitos)
        with CaptureQueriesContext(connection) as medidas:
            conjunto.aptos(cenario.edital, definicao=definicao)
        return len(medidas)

    consultas([HISTORICO])
    assert consultas(COM_ELE) == consultas([HISTORICO]) + 1
