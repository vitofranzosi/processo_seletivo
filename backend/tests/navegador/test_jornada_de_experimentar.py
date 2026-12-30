"""O primeiro teste real, ensaiado: experimentar sem habilitar ninguém (253, SC-8700).

Do serviço conferido à comparação entre dois modelos, só pelo navegador, com o LiteLLM simulado. É o
roteiro que o usuário vai fazer com o do Ifes (SC-8706).
"""

import json

import pytest
from django.urls import reverse

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.duvidas.application import habilitacao  # noqa: E402
from processo_seletivo.duvidas.models import HabilitacaoDoAssistente  # noqa: E402
from processo_seletivo.seguranca import acessos as catalogo  # noqa: E402
from tests.fixtures.corpus import publicar_do_corpus  # noqa: E402
from tests.fixtures.ia_configurada import conferir, configurar  # noqa: E402
from tests.fixtures.inferencia_corpus import fonte  # noqa: E402
from tests.fixtures.servico_de_ia import litellm  # noqa: E402, F401
from tests.integration.ia.conftest import ator, cofre_do_caso  # noqa: E402, F401
from tests.seguranca.apoio import pessoa, vincular  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
INES = {"nome": "Inês Institucional", "email": "ines@ifes.edu.br"}


def _resposta(mensagens):
    """O 27b acerta a primeira e inventa um prazo na segunda; o 14b admite que não sabe."""
    pergunta = mensagens[-1]["content"]
    total = fonte(mensagens, lugar="INF-BJN", rotulo="Vagas imediatas")
    if "vagas" in pergunta:
        texto = "O polo de Bom Jesus do Norte tem 45 vagas."
        saida = ("RESPONDIDA", "dado", texto, [total["id"]])
    else:
        texto = "Você pode pedir novo prazo em até 77 dias."
        saida = ("RESPONDIDA", "explicacao", texto, [total["id"]])
    tipo, natureza, texto, fontes = saida
    trecho = {"natureza": natureza, "texto": texto, "fontes": fontes}
    return json.dumps({"tipo": tipo, "trechos": [trecho]}, ensure_ascii=False)


def _nao_informa(mensagens):
    trecho = {"natureza": "explicacao", "texto": "O Edital não informa isso.", "fontes": []}
    return json.dumps({"tipo": "NAO_INFORMA", "trechos": [trecho]}, ensure_ascii=False)


def _cabe_na_tela(pagina):
    return pagina.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


@pytest.mark.usefixtures("cofre_do_caso")
def test_experimentar_analisar_repetir_e_voltar(jornada, api_client, settings, litellm, ator):  # noqa: F811
    settings.ASSISTENTE_PILOTO = settings.ASSISTENTE_NA_PAGINA_DO_EDITAL = False
    publicar_do_corpus(api_client, "91", chave="jornada253")
    grande, _ = publicar_do_corpus(api_client, "92", chave="jornada253b")
    litellm.modelos["conversa-128"] = {"mode": "chat", "max_input_tokens": 128_000, "id": "inst-a"}
    em_uso = configurar(ator, litellm)
    conferir(ator, litellm, modelo="conversa-128", chave=em_uso.chave)
    litellm.texto = _resposta
    vincular(
        pessoa("ines", **INES), catalogo.ESCOPO_INSTITUCIONAL, catalogo.ADMINISTRADOR_INSTITUCIONAL
    )
    ines = jornada.pessoa()
    jornada.entrar(ines, "ines", **INES)
    ines.get_by_role("link", name="Assistente do Edital").click()
    ines.get_by_role("link", name="Experimentar").first.click()

    # O Edital grande não cabe no modelo em uso, e a página diz qual o atende.
    ines.get_by_label("Edital publicado").select_option(str(grande.pk))
    expect(ines.get_by_text("O Edital não cabe inteiro neste modelo.")).to_be_visible()
    expect(ines.get_by_role("link", name="conversa-128")).to_be_visible()
    jornada.capturar(ines, "nao-cabe")
    ines.get_by_role("link", name="Ver quais Editais cabem em cada modelo").click()
    expect(ines.get_by_text("Não cabe", exact=True)).to_be_visible()
    jornada.capturar(ines, "compatibilidade")
    ines.get_by_role("link", name="Voltar").click()

    # O 91 cabe: começa, pergunta e lê a análise.
    ines.get_by_label("Edital publicado").select_option(index=1)
    expect(ines.get_by_text("O Edital cabe inteiro neste modelo.")).to_be_visible()
    jornada.capturar(ines, "escolha")
    ines.get_by_role("button", name="Começar a conversa").click()
    campo = ines.get_by_label("Sua pergunta sobre este Edital")
    campo.fill("Quantas vagas tem o polo?")
    ines.get_by_role("button", name="Enviar", exact=True).click()
    expect(ines.get_by_text("Seria mostrada ao candidato")).to_be_visible()
    expect(ines.get_by_text("ainda pode estar errada")).to_be_visible()
    jornada.capturar(ines, "mostrada")

    # A segunda é barrada: o candidato leria a frase, e o texto só aparece na análise.
    ines.get_by_label("Sua pergunta sobre este Edital").fill("Perdi o prazo. Posso pedir outro?")
    ines.get_by_role("button", name="Enviar", exact=True).click()
    expect(ines.get_by_text("Barrada pelo GPS")).to_be_visible()
    painel = ines.get_by_role("group", name="O painel, como o candidato o veria")
    expect(painel.get_by_text("Não foi possível confirmar uma resposta")).to_be_visible()
    expect(painel.get_by_text("77 dias")).to_have_count(0)
    ines.get_by_text("Detalhes técnicos").click()
    jornada.capturar(ines, "barrada")
    ines.set_viewport_size({"width": 375, "height": 812})
    assert _cabe_na_tela(ines)
    ines.set_viewport_size({"width": 1280, "height": 900})

    # Repetida no outro modelo: uma chamada, conversa nova, e a comparação na análise.
    litellm.texto = _nao_informa
    antes = len(litellm.conversas)
    ines.get_by_label("Repetir no modelo").select_option(label="conversa-128")
    ines.get_by_role("button", name="Repetir a pergunta").click()
    expect(ines.get_by_text("com o conversa-128", exact=False).first).to_be_visible()
    assert len(litellm.conversas) == antes + 1
    ines.locator("details.avancado summary").first.click()
    expect(ines.get_by_text("Abrir essa conversa")).to_be_visible()
    jornada.capturar(ines, "repetida")

    # De volta às conversas: as duas estão lá, e a primeira se retoma.
    ines.get_by_role("link", name="Voltar às conversas").click()
    expect(ines.get_by_role("table", name="Suas conversas")).to_be_visible()
    jornada.capturar(ines, "historico")
    ines.get_by_role("link", name="Quantas vagas tem o polo?").last.click()
    expect(ines.get_by_role("group", name="O painel, como o candidato o veria")).to_be_visible()

    # E ninguém foi habilitado em momento nenhum.
    assert not HabilitacaoDoAssistente.objects.exists()
    assert not habilitacao.piloto_atende()
    assert reverse("interface:experimentar") in ines.content()
