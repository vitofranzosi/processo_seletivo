"""As telas de hoje, na `main` com a Entrega A da 214, com o texto dos modelos de Edital reais.

Copie para backend/tests/navegador/test_zz_proximo_passo.py, rode com ESTUDO_SAIDA=<pasta> e apague.

O certame é o cenário comum da convocação; o que muda por caso são as seções "convocacao" e "matricula",
copiadas do modelo de referência. O modelo da chamada pública, de ponta a ponta, está em
doc/modelos-e-o-atendimento-da-convocacao-2026-12-23/reproduzir_modelo_presencial.py.
"""
import json
import os
from datetime import timedelta
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")

from processo_seletivo.editais import referencia
from processo_seletivo.editais.domain import secoes
from processo_seletivo.editais.models import SecaoEdital
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.navegador.test_jornada_da_convocacao_121 import CELULAR, DESKTOP, fx, tela  # noqa: F401

pytestmark = pytest.mark.django_db(transaction=True)
SAIDA = Path(os.environ.get("ESTUDO_SAIDA", "/tmp/estudo"))
MODELOS = Path(referencia.__file__).parent / "modelos"


def textos(modelo):
    arquivo = sorted((MODELOS / modelo).glob("v*.json"))[-1]
    conteudo = json.loads(arquivo.read_text())["conteudo"]
    return {
        s["key"]: s["content"] for s in conteudo["sections"] if s["key"] in ("convocacao", "matricula")
    }


def publicar_com(textos_das_secoes):
    from tests.fixtures.publicacao import publish_original

    def publicar(api_client, manager_headers, process_payload, *, draft=None):
        def redigir(edital):
            for chave, texto in textos_das_secoes.items():
                SecaoEdital.objects.update_or_create(
                    edital=edital,
                    key=chave,
                    defaults={"id": secoes.identidade(edital.id, chave), "content": texto or ""},
                )

        return publish_original(
            api_client, manager_headers, process_payload, draft=draft, antes_de_submeter=redigir
        )

    return publicar


def fotografar(tela, inscricao, caso):
    base = f"{tela.servidor.url}/selecoes/inscricoes/{inscricao.id}"
    SAIDA.mkdir(parents=True, exist_ok=True)
    for rotulo, viewport in (("1280", DESKTOP), ("375", CELULAR)):
        pagina = tela.candidato(inscricao, viewport)
        for qual in ("convocacao", "acompanhamento"):
            assert pagina.goto(f"{base}/{qual}").status == 200
            pagina.screenshot(path=str(SAIDA / f"{caso}-{qual}-{rotulo}.png"), full_page=True)
            if rotulo == "1280":
                (SAIDA / f"{caso}-{qual}.html").write_text(pagina.content())
                (SAIDA / f"{caso}-{qual}.txt").write_text(pagina.locator("main").inner_text())


@pytest.mark.parametrize(
    "caso,modelo",
    [
        ("titulos", "ingresso-por-titulos-com-reserva"),
        ("sorteio", "ingresso-por-sorteio-sem-reserva"),
        ("bolsista", "bolsista-por-carta-e-entrevista"),
    ],
)
def test_modelo(tela, fx, caso, modelo):
    c = montar_cenario_da_convocacao(
        fx.gestor, fx.api_client, fx.manager_headers, fx.process_payload,
        prefixo=f"pp-{caso}", publicar=publicar_com(textos(modelo)),
    )
    pessoa, _ = jornada.convocar(c, fx.gestor, letra=caso, vencimento_em=timedelta(days=5))
    fotografar(tela, pessoa, caso)


@pytest.mark.parametrize("letra", ["B", "B2", "F"])
def test_pelo_gps(tela, fx, letra):
    cenario = jornada.montar(letra, fx)
    with cenario.relogio():
        fotografar(tela, cenario.pessoa, letra)
