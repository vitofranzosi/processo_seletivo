"""Os seis modelos do GPS, da exportação à publicação no destino (255, SC-8900, SC-8905).

Cada modelo é aplicado, publicado, exportado, importado noutro Edital e publicado de novo. O que se
confere, e são perguntas diferentes:

- **estrutural**: o que o destino tem é o que a origem publicou, salvo o que a cópia não aplica, e
  nenhuma identidade da origem chega ao destino;
- **funcional**: a Classificação e as Etapas do importado têm o efeito que a cláusula do modelo
  declara, pelas mesmas verificações da `201` — a prévia da classificação e a simulação do sorteio;
- **o documento**: o texto que o destino publica é o da origem, descontados o cabeçalho, a
  identificação, o contato, a extração do sorteio e a assinatura.

E a conversão de versão: o arquivo de um modelo gravado num esquema anterior entra convertido, e o
que entra é o que o GPS aplica hoje daquele mesmo modelo.
"""

import re
import shutil
import subprocess
from datetime import timedelta

import pytest
from django.utils import timezone

from processo_seletivo.editais.application import exportacao as servico
from processo_seletivo.editais.exportacao import arquivo, instalacao, refazer
from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.publicacoes.models import Publicacao
from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_sha256
from tests.conftest import ator_institucional
from tests.fixtures.modelos_de_edital import (
    ELABORADORA,
    _criar_edital,
    aplicar_referencia,
    declarar_extracao,
)
from tests.fixtures.publicacao import levar_a_publicacao
from tests.integration.editais.test_exportacao import NAO_SE_APLICA, comparar
from tests.integration.editais.test_modelos_de_referencia import (
    verificar_classificacao,
    verificar_etapas,
    verificar_impedimentos,
)

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]

MODELOS = sorted(catalogo.do_pacote().ofertas)
pdftotext = pytest.mark.skipif(
    shutil.which("pdftotext") is None, reason="pdftotext (poppler) não está instalado"
)


@pytest.fixture(params=MODELOS)
def oferta(request):
    return catalogo.atual().oferta(request.param)


@pytest.fixture
def elaboradora():
    return ator_institucional(*ELABORADORA)


def _ensaiado(oferta, vazio, elaboradora, api_client):
    """O Edital da origem: o modelo aplicado, com a extração declarada, e publicado."""
    aplicar_referencia(
        vazio,
        elaboradora,
        chave=oferta.modelo.chave,
        ancora=timezone.localdate() + timedelta(days=20),
    )
    return levar_a_publicacao(
        api_client, vazio, regravar_rascunho=False, antes_de_submeter=declarar_extracao
    )


def _importado(api_client, elaboradora, dados):
    destino = _criar_edital(api_client, "cefor", "PS-2027-253", "253", "253-destino-dos-modelos")
    return servico.importar_edital_exportado(
        actor=elaboradora,
        edital_id=destino.id,
        expected_revision=destino.revision,
        dados=dados,
        nome_do_arquivo="modelo.gps",
        idempotency_key="253-importar-o-modelo",
    )


def test_o_modelo_exportado_e_importado_e_o_mesmo_edital(
    oferta, vazio_sem_publicado, elaboradora, api_client
):
    origem = _ensaiado(oferta, vazio_sem_publicado, elaboradora, api_client)
    exportado = servico.exportar_edital(actor=elaboradora, edital_id=origem.id)

    destino = _importado(api_client, elaboradora, exportado.dados)

    # Estrutural (SC-8900).
    da_origem = elevar(effective_version(edital_id=origem.id).content)
    mapa, diferencas = comparar(da_origem, edital_snapshot(destino))
    inesperadas = [d for d in diferencas if d.rsplit("/", 1)[-1].split("[")[0] not in NAO_SE_APLICA]
    assert inesperadas == [], f"{oferta.modelo.chave}: {inesperadas[:5]}"
    assert mapa and not set(mapa) & set(mapa.values())
    # Funcional: o efeito que a cláusula declara, no importado, e o que ele ainda cobra.
    verificar_classificacao(oferta, destino)
    verificar_etapas(oferta, destino)
    verificar_impedimentos(oferta, destino)
    # E o importado publica, com a extração deste certame.
    publicado = levar_a_publicacao(
        api_client,
        destino,
        regravar_rascunho=False,
        antes_de_submeter=declarar_extracao,
        chave="253-publicar-o-modelo",
    )
    assert publicado.status == "PUBLICADO"
    assert canonical_sha256(
        {
            chave: valor
            for chave, valor in effective_version(edital_id=publicado.id).content.items()
            if chave == "schemaVersion"
        }
    ) == canonical_sha256({"schemaVersion": SCHEMA_VERSION})


def _texto(pdf: bytes, tmp_path, nome) -> list:
    caminho = tmp_path / f"{nome}.pdf"
    caminho.write_bytes(pdf)
    saida = subprocess.run(
        ["pdftotext", "-layout", str(caminho), "-"], capture_output=True, check=True
    ).stdout.decode("utf-8", "ignore")
    return [re.sub(r"\s+", " ", linha).strip() for linha in saida.splitlines() if linha.strip()]


def _documento(edital):
    publicacao = Publicacao.objects.filter(edital=edital).order_by("publication_order").first()
    return bytes(publicacao.documento.bytes)


#: O que o documento do destino diz diferente, por regra: a identificação e o Processo, o contato,
#: e o que a página tem de seu — paginação, data e o resumo do conteúdo, que leva as identidades.
PROPRIO_DE_CADA_EDITAL = re.compile(
    r"SHA-256|EDITAL N|Edital \d+/20\d\d|Processo |PS-20|selecao@|@exemplo|"
    r"Página \d+|página \d+ de|"
    r"Publicad[oa] em|Vitória \(ES\), \d|Código de|conferência|concurso \d|Concurso \d|"
    r"\d{2}/\d{2}/20\d\d",
    re.I,
)


@pdftotext
def test_o_documento_publicado_no_destino_tem_o_texto_da_origem(
    oferta, vazio_sem_publicado, elaboradora, api_client, tmp_path
):
    origem = _ensaiado(oferta, vazio_sem_publicado, elaboradora, api_client)
    exportado = servico.exportar_edital(actor=elaboradora, edital_id=origem.id)
    destino = levar_a_publicacao(
        api_client,
        _importado(api_client, elaboradora, exportado.dados),
        regravar_rascunho=False,
        antes_de_submeter=declarar_extracao,
        chave="253-publicar-o-modelo",
    )

    da_origem = _texto(_documento(origem), tmp_path, "origem")
    do_destino = _texto(_documento(destino), tmp_path, "destino")

    def comum(linhas):
        return [linha for linha in linhas if not PROPRIO_DE_CADA_EDITAL.search(linha)]

    # O corpo do Edital — seções, quadros, Etapas, Classificação — linha a linha (SC-8905).
    assert len(comum(da_origem)) > 100
    assert comum(do_destino) == comum(da_origem)


def _de_versao_anterior(oferta):
    """O arquivo que uma instalação mais antiga exportaria: o conteúdo do modelo como gravado."""
    conteudo = oferta.arquivo["conteudo"]
    return arquivo.empacotar(
        conteudo=conteudo,
        resumo_do_conteudo=canonical_sha256(conteudo),
        origem={"edital": "1/2026", "titulo": oferta.modelo.nome, "situacao": "PUBLICADO"},
        instalacao=instalacao.desta_instalacao(),
        depois_de_publicar=refazer.vazio(),
        anexos=[],
    )


def test_o_arquivo_de_versao_anterior_entra_convertido(oferta, vazio_sem_publicado, elaboradora):
    if oferta.arquivo["conteudo"]["schemaVersion"] >= SCHEMA_VERSION:
        pytest.skip("o modelo já está gravado na versão vigente do conteúdo")
    dados = _de_versao_anterior(oferta)

    conferencia = servico.conferir_edital_exportado(
        actor=elaboradora,
        edital_id=vazio_sem_publicado.id,
        expected_revision=vazio_sem_publicado.revision,
        dados=dados,
    )
    assert conferencia.recusa is None and conferencia.convertido is True  # FR-15912

    importado = servico.importar_edital_exportado(
        actor=elaboradora,
        edital_id=vazio_sem_publicado.id,
        expected_revision=vazio_sem_publicado.revision,
        dados=dados,
        idempotency_key="253-importar-versao-anterior",
    )

    # O que entra é o conteúdo antigo elevado: o mesmo que o GPS aplica daquele modelo hoje.
    _, diferencas = comparar(elevar(oferta.arquivo["conteudo"]), edital_snapshot(importado))
    inesperadas = [d for d in diferencas if d.rsplit("/", 1)[-1].split("[")[0] not in NAO_SE_APLICA]
    assert inesperadas == []
    registro = servico.importacao_do_exportado(importado)
    assert registro.detalhe["versao_do_conteudo"] == {
        "do_arquivo": oferta.arquivo["conteudo"]["schemaVersion"],
        "aplicada": SCHEMA_VERSION,
    }
    verificar_classificacao(oferta, importado)
