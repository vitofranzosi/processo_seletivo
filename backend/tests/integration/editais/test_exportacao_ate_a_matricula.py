"""O Edital importado de um arquivo conduz o certame até o fim (253, SC-8651).

O estudo de 30/12 deixou quatro lacunas: recurso, convocação com Requerimento, matrícula e
encerramento não tinham sido conduzidos no Edital importado. Este módulo as fecha, pelo mesmo
caminho do reaproveitamento (`test_reaproveitamento_ate_a_matricula.py`): os cenários da suíte
conduzem o certame pelas identidades fixas do rascunho deles; a origem publica o mesmo rascunho
com identidades **trocadas**, e a importação é guiada de volta às do cenário pelo mapa de
identidades. O destino continua sem identidade em comum com a origem.

**Com os privilégios de produção** (`como_producao`): exportar e importar rodam com a role de
runtime, que não pode alterar nem excluir nas tabelas imutáveis. É o que prova que a função não
depende de privilégio que só a suíte tem.
"""

import io
import json
import uuid
import zipfile
from unittest import mock

import pytest
from django.urls import reverse

from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.editais.application import exportacao as servico
from processo_seletivo.editais.application import reaproveitamento as copia
from processo_seletivo.editais.domain import reaproveitamento as dominio
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.matriculas.domain import nomes as nomes_da_matricula
from processo_seletivo.matriculas.models import GeracaoDeArquivo
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.recursos.models import Recurso
from processo_seletivo.requerimentos.application import preencher
from processo_seletivo.requerimentos.domain import nomes
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula
from tests.conftest import ator_institucional
from tests.fixtures import divulgacao
from tests.fixtures.convocacao import convocar, montar_cenario_da_convocacao
from tests.fixtures.edital import cabe_recurso
from tests.fixtures.matriculas import (
    montar_cenario_da_exportacao,
    publicar_coletando_requerimento,
)
from tests.fixtures.papel_de_producao import como_producao  # noqa: F401
from tests.fixtures.publicacao import levar_a_publicacao, publish_original
from tests.fixtures.requerimento import DECLARACAO, UUID_NO_TEXTO
from tests.fixtures.requerimento import declarar as declarar_requerimento
from tests.integration.matriculas.test_geracao import gerar_do_cenario
from tests.interface.test_portal_caminho_da_convocacao import entrar_como, primeira_da_fila

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

ELABORADORA = ator_institucional("preparadora", "edital:elaborar")


def com_identidades_trocadas(rascunho):
    """O rascunho com toda identidade trocada, e o caminho de volta de cada uma."""
    texto = json.dumps(rascunho)
    novas = {antiga: str(uuid.uuid4()) for antiga in set(UUID_NO_TEXTO.findall(texto))}
    for antiga, nova in novas.items():
        texto = texto.replace(antiga, nova)
    return json.loads(texto), {nova: antiga for antiga, nova in novas.items()}


def exportar_e_importar(api_client, manager_headers, origem, de_volta, *, numero, contexto):
    """Exporta a origem, cria o destino pelo Gestor e importa o arquivo, guiando as identidades."""
    with contexto():
        exportado = servico.exportar_edital(actor=ELABORADORA, edital_id=origem.id)
    criado = api_client.post(
        "/api/v1/admin/processos",
        {
            "institutionalCode": f"PS-2027-{numero}",
            "title": "Processo Seletivo 2027",
            "firstEdital": {
                "number": numero,
                "year": 2027,
                "contactEmail": "selecao@exemplo.test",
                "title": "Edital importado",
            },
        },
        format="json",
        **{**manager_headers, "HTTP_IDEMPOTENCY_KEY": f"253-destino-importado-{numero}"},
    )
    assert criado.status_code == 201, criado.content
    destino = Edital.objects.get(processo_id=criado.json()["id"])

    def mapa_guiado(conteudo):
        mapa = dominio.mapa_de_identidades(conteudo)
        return {daqui: de_volta.get(daqui, para) for daqui, para in mapa.items()}

    with mock.patch.object(copia, "mapa_de_identidades", mapa_guiado), contexto():
        servico.importar_edital_exportado(
            actor=ELABORADORA,
            edital_id=destino.id,
            expected_revision=destino.revision,
            dados=exportado.dados,
            nome_do_arquivo=exportado.nome,
            idempotency_key=f"253-importar-arquivo-{numero}",
            correlation_id="correlacao-253",
        )
    return destino, exportado


def publicar_importando(contexto, guardados, *, antes_de_submeter=None, numero="90"):
    """O `publicar` do cenário, trocado por *publicar a origem, exportar, importar e publicar*."""

    def publicar(api_client, manager_headers, process_payload, *, draft=None, **extras):
        rascunho_da_origem, de_volta = com_identidades_trocadas(draft)
        origem = publish_original(
            api_client,
            manager_headers,
            process_payload,
            draft=rascunho_da_origem,
            antes_de_submeter=antes_de_submeter,
        )
        destino, exportado = exportar_e_importar(
            api_client, manager_headers, origem, de_volta, numero=numero, contexto=contexto
        )
        # Sem regravar o rascunho: o `PUT` do ajudante poria o rascunho mínimo por cima do
        # importado, e o Edital publicado seria outro.
        publicado = levar_a_publicacao(
            api_client, destino, chave=f"253-publicacao-destino-{numero}", regravar_rascunho=False
        )
        guardados.update(origem=origem, destino=publicado, arquivo=exportado.dados)
        return publicado

    return publicar


@pytest.fixture
def guardados():
    return {}


@pytest.fixture
def certame_importado(
    db,
    gestor,
    api_client,
    manager_headers,
    process_payload,
    raiz_de_arquivos,
    como_producao,  # noqa: F811
    guardados,
):
    return montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="253-convocacao",
        publicar=publicar_importando(
            como_producao,
            guardados,
            antes_de_submeter=declarar_requerimento(nomes.NA_CONVOCACAO),
        ),
    )


def test_o_edital_importado_publica_o_requerimento_da_origem(certame_importado, guardados):
    edital, _, _ = certame_importado
    origem, destino = guardados["origem"], guardados["destino"]
    assert edital.pk == destino.pk != origem.pk

    publicado = effective_version(edital_id=destino.id).content

    assert publicado["matriculationRequest"] == {
        "moment": nomes.NA_CONVOCACAO,
        "declarationText": DECLARACAO,
    }
    assert publicado["number"] == "90" and publicado["year"] == 2027


def test_a_convocada_do_edital_importado_recebe_o_requerimento(certame_importado, gestor, client):
    """A ordem, o corte e a apuração já correram no Edital importado; aqui, a chamada e o portal."""
    edital, _, inscricoes = certame_importado
    conteudo = effective_version(edital_id=edital.id).content
    pessoa = primeira_da_fila(edital, inscricoes)

    antes = preencher.apurar(pessoa, conteudo)
    assert (antes.exigido, antes.momento, antes.disponivel) == (True, nomes.NA_CONVOCACAO, False)

    convocar(edital, gestor, pessoa.id, idempotency_key="253-convocar")
    assert preencher.apurar(pessoa, conteudo).disponivel is True

    entrar_como(client, pessoa)
    resposta = client.get(reverse("portal:requerimento", args=[pessoa.id]))
    assert resposta.status_code == 200
    assert "Etapa 1 de 4" in resposta.content.decode()


@pytest.fixture
def matricula_no_importado(
    db,
    gestor,
    api_client,
    manager_headers,
    process_payload,
    raiz_de_arquivos,
    como_producao,  # noqa: F811
    guardados,
):
    return montar_cenario_da_exportacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="253-matricula",
        publicar=publicar_importando(
            como_producao,
            guardados,
            antes_de_submeter=declarar_requerimento(nomes.NA_CONVOCACAO),
            numero="91",
        ),
    )


def test_a_planilha_de_matricula_sai_do_edital_importado(matricula_no_importado, guardados):
    """Convocação, Requerimento enviado, aceite e a planilha: o caminho inteiro, no importado."""
    edital, convocadas = matricula_no_importado
    origem, destino = guardados["origem"], guardados["destino"]

    arquivo = gerar_do_cenario(
        ator_institucional("exportadora", nomes_da_matricula.EXPORTAR), edital
    )

    registro = GeracaoDeArquivo.objects.get(pk=arquivo.geracao.pk)
    assert registro.edital_id == destino.id
    assert registro.quantidade_de_linhas == len(convocadas) > 0
    assert arquivo.nome.startswith(f"matriculas-{destino.number}-{destino.year}-")
    assert not GeracaoDeArquivo.objects.filter(edital=origem).exists()


# ---------------------------------------------------------------------------
# Recurso
# ---------------------------------------------------------------------------


@pytest.mark.django_db(transaction=True)
def test_o_recurso_se_interpoe_no_edital_importado(
    gestor, api_client, manager_headers, process_payload, monkeypatch
):
    from contextlib import nullcontext

    from tests.integration.recursos.test_interpor import interponha, resultado_de

    guardados = {}

    def publicar(api_client, cabecalhos, payload, *, draft=None, **extras):
        return publicar_importando(nullcontext, guardados, numero="92")(
            api_client, cabecalhos, payload, draft=draft
        )

    # O cenário do marco publica por `publish_original`: aqui, pela exportação e pela importação.
    monkeypatch.setattr(divulgacao, "publish_original", publicar)
    cenario = divulgacao.montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=53,
        codigo="0253",
        janela_recursal=cabe_recurso(),
    )
    assert cenario["edital"].pk == guardados["destino"].pk
    cenario["inscricoes"] = divulgacao.pontuar(
        cenario, gestor, ["90.0000", "70.0000"], primeiro=531, sufixo="53"
    )
    cenario["ato"] = divulgacao.emitir(cenario, gestor, chave="emitir-253-recurso")
    divulgacao.publicar_o_ato(cenario, chave="publicar-253-recurso")
    inscricao = cenario["inscricoes"][1]

    peca = interponha(cenario, inscricao)

    # A janela recursal que a origem publicou vale no importado: a peça nasce, contra o
    # Resultado deste Edital, sob a versão dele.
    assert Recurso.objects.get(pk=peca.pk).inscricao_id == inscricao.id
    assert peca.resultado_atacado_id == resultado_de(cenario, inscricao).pk
    assert not Recurso.objects.filter(inscricao__edital=guardados["origem"]).exists()


# ---------------------------------------------------------------------------
# A origem já executada: nada dela atravessa
# ---------------------------------------------------------------------------


@pytest.fixture
def certame_executado(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """Uma origem com inscritos, convocados e Requerimentos enviados: o ensaio até o fim."""
    return montar_cenario_da_exportacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="253-executado",
        publicar=publicar_coletando_requerimento,
    )


def _tudo_o_que_o_arquivo_traz(dados):
    zip_ = zipfile.ZipFile(io.BytesIO(dados))
    return b"\n".join(zip_.read(nome) for nome in zip_.namelist()).decode("utf-8", "ignore")


def test_o_arquivo_do_certame_executado_nao_traz_ninguem(
    certame_executado,
    api_client,
    manager_headers,
    como_producao,  # noqa: F811
):
    origem, convocadas = certame_executado
    assert Convocacao.objects.filter(edital=origem).count() == len(convocadas) > 0
    assert RequerimentoDeMatricula.objects.filter(inscricao__edital=origem).exists()

    destino, exportado = exportar_e_importar(
        api_client, manager_headers, origem, {}, numero="93", contexto=como_producao
    )

    # Nem nome, nem CPF, nem e-mail, nem protocolo, nem identificador de inscrição (SC-8657).
    texto = _tudo_o_que_o_arquivo_traz(exportado.dados)
    for inscricao in Inscricao.objects.filter(edital=origem):
        for dado in (
            inscricao.nome,
            inscricao.cpf,
            inscricao.cpf_normalizado,
            inscricao.email,
            inscricao.protocolo,
            str(inscricao.id),
            inscricao.identity_subject,
        ):
            assert not dado or dado not in texto, dado
    # E o destino não ganha inscrição, chamada nem Requerimento.
    assert not Inscricao.objects.filter(edital=destino).exists()
    assert not Convocacao.objects.filter(edital=destino).exists()
    assert not RequerimentoDeMatricula.objects.filter(inscricao__edital=destino).exists()
    assert destino.perfis.count() == origem.perfis.count()


def test_o_edital_encerrado_se_exporta_com_o_que_vigorava(
    certame_executado,
    api_client,
    manager_headers,
    como_producao,  # noqa: F811
):
    origem, _ = certame_executado
    vigente = effective_version(edital_id=origem.id).content_hash
    Edital.objects.filter(pk=origem.pk).update(status=Edital.Status.ENCERRADO)

    destino, exportado = exportar_e_importar(
        api_client, manager_headers, origem, {}, numero="94", contexto=como_producao
    )

    assert exportado.resumo_do_conteudo == vigente
    assert destino.perfis.exists()
    assert Edital.objects.get(pk=destino.pk).status == Edital.Status.EM_ELABORACAO
