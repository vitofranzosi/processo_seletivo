"""Do endereço e da chave ao visitante conversando, só pelo navegador (252, SC-8600).

**Nenhuma variável `ASSISTENTE_*`**: o serviço é o LiteLLM simulado, no ar em `127.0.0.1`, e quem o
configura é a Administradora, na página. É a prova automatizada do que o usuário pediu; a do serviço
do Ifes é o SC-8606, humano.
"""

import json

import pytest
from django.urls import reverse

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.ia.application import servico  # noqa: E402
from processo_seletivo.seguranca import acessos as catalogo  # noqa: E402
from tests.fixtures.corpus import publicar_do_corpus  # noqa: E402
from tests.fixtures.inferencia_corpus import fonte  # noqa: E402
from tests.fixtures.servico_de_ia import CHAVE, litellm  # noqa: E402, F401
from tests.integration.ia.conftest import cofre_do_caso  # noqa: E402, F401
from tests.seguranca.apoio import pessoa, vincular  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
INES = {"nome": "Inês Institucional", "email": "ines@ifes.edu.br"}


def _vagas(mensagens):
    total = fonte(mensagens, lugar="INF-BJN", rotulo="Vagas imediatas")
    trecho = {"natureza": "dado", "texto": "O polo tem 45 vagas.", "fontes": [total["id"]]}
    return json.dumps({"tipo": "RESPONDIDA", "trechos": [trecho]}, ensure_ascii=False)


def _sem_rolagem(pagina):
    return pagina.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


@pytest.mark.usefixtures("cofre_do_caso")
def test_da_chave_ao_visitante_conversando(jornada, api_client, settings, litellm):  # noqa: F811
    settings.ASSISTENTE_PILOTO = settings.ASSISTENTE_NA_PAGINA_DO_EDITAL = False
    assert settings.ASSISTENTE_SERVICO == ""
    edital, _ = publicar_do_corpus(api_client, "91", chave="jornada252")
    vincular(
        pessoa("ines", **INES), catalogo.ESCOPO_INSTITUCIONAL, catalogo.ADMINISTRADOR_INSTITUCIONAL
    )
    ines, visitante = jornada.pessoa(), jornada.pessoa()

    # 1 — conexão: a chave errada diz o que houve, e o campo volta vazio.
    jornada.entrar(ines, "ines", **INES)
    ines.get_by_role("link", name="Assistente do Edital").click()
    expect(ines.get_by_text("Falta conectar o GPS ao serviço de IA")).to_be_visible()
    jornada.capturar(ines, "sem-configuracao")
    ines.get_by_role("link", name="Configurar o serviço").click()
    ines.get_by_label("Endereço do serviço").fill(litellm.endereco)
    ines.get_by_label("Chave de acesso").fill("sk-errada")
    ines.get_by_role("button", name="Testar e continuar").click()
    expect(ines.get_by_text("O serviço recusou a chave.")).to_be_visible()
    expect(ines.get_by_label("Chave de acesso")).to_have_value("")
    jornada.capturar(ines, "chave-recusada")
    ines.get_by_label("Chave de acesso").fill(CHAVE)
    ines.get_by_role("button", name="Testar e continuar").click()

    # 2 — modelo.
    expect(ines.get_by_text("Conectado.")).to_be_visible()
    jornada.capturar(ines, "modelos")
    ines.get_by_role("button", name="Conferir este modelo").click()

    # 3 — a conferência anda sozinha até o fim.
    expect(ines.get_by_text("O modelo atende aos requisitos técnicos do GPS.")).to_be_visible(
        timeout=30_000
    )
    jornada.capturar(ines, "conferencia-aprovada")
    ines.set_viewport_size({"width": 375, "height": 812})
    assert _sem_rolagem(ines)
    ines.set_viewport_size({"width": 1280, "height": 900})
    ines.get_by_label("Motivo").fill("Conexão com o serviço do Ifes")
    ines.get_by_role("button", name="Usar este modelo").click()
    expect(ines.get_by_text("o assistente está desabilitado")).to_be_visible()
    jornada.capturar(ines, "pronto-e-desabilitado")
    ines.set_viewport_size({"width": 375, "height": 812})
    assert _sem_rolagem(ines)
    ines.set_viewport_size({"width": 1280, "height": 900})

    # 4 — habilita o Edital, e o visitante conversa sem entrar.
    ines.get_by_role("row").filter(has_text=f"{edital.number}/{edital.year}").get_by_role(
        "link", name="Habilitar"
    ).click()
    ines.get_by_label("Motivo").fill("Teste da visão do candidato")
    ines.get_by_role("button", name="Confirmar a habilitação").click()
    expect(
        ines.get_by_text("O assistente está atendendo os visitantes de 1 Edital")
    ).to_be_visible()
    jornada.capturar(ines, "atendendo")
    litellm.texto = _vagas
    visitante.goto(jornada.servidor.url + reverse("portal:selecao", args=[edital.id]))
    visitante.get_by_role("link", name="Dúvidas sobre este Edital").click()
    visitante.get_by_label("Sua pergunta sobre este Edital").fill("Quantas vagas tem o polo?")
    visitante.get_by_role("button", name="Enviar", exact=True).click()
    expect(visitante.get_by_text("O polo tem 45 vagas.")).to_be_visible()
    jornada.capturar(visitante, "visitante")

    # 5 — outra instalação responde: a resposta não aparece, e a página do administrador diz isso.
    litellm.instalacao = "inst-trocada"
    visitante.get_by_label("Sua pergunta sobre este Edital").fill("E as vagas reservadas?")
    visitante.get_by_role("button", name="Enviar", exact=True).click()
    expect(visitante.get_by_text("Não foi possível confirmar")).to_be_visible()
    assert servico.vigente().suspenso
    ines.get_by_role("link", name="Assistente do Edital").click()
    expect(ines.get_by_text("O assistente parou: o modelo mudou no servidor")).to_be_visible()
    jornada.capturar(ines, "suspenso")
    antes = len(litellm.conversas)
    ines.get_by_role("button", name="Conferir de novo").click()
    expect(ines.get_by_role("button", name="Usar este modelo")).to_be_visible(timeout=30_000)
    assert len(litellm.conversas) == antes + 2
