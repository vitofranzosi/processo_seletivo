"""As **duas** respostas sobre o recurso do marco, como quem elabora as dá (209, FR-11300).

Este arquivo fixava três estados — declarada, negada e não declarada —, e o terceiro era o padrão da
tela. O achado de 22/12/2026 mostrou o que ele fazia: quem lia "Não declarar nada sobre recurso"
entendia "não haverá recurso", e o sistema aceitava recurso sem prazo, com o documento calado.

```text
cabe       o candidato recorre pelo sistema dentro do prazo, e o Edital publica o prazo
não cabe   o sistema não recebe recurso contra aquele resultado, e o Edital publica que não cabe
```

**Nenhuma vem marcada**, e a ausência só existe no rascunho: é "ainda não respondido", a etapa a
lista como pendência, e a publicação a recusa. O que a `018` fixou e continua valendo é a outra
metade — a negativa chega ao conteúdo como negativa (FR-113), e volta marcada ao reabrir.
"""

import re

import pytest
from django.urls import reverse

from tests.interface.test_compor import PERFIL
from tests.interface.test_compor_classificacao import marco_form

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CAMPO = f"marco-{PERFIL}-0-appealDeclaration"
PRAZO = f"marco-{PERFIL}-0-appealDurationDays"


def _etapa(client, edital):
    return client.get(
        reverse("interface:compor-etapa", args=[edital.id, "classificacao"])
    ).content.decode()


def _salvar(client, edital, **alteracoes):
    resposta = client.post(
        reverse("interface:compor-etapa", args=[edital.id, "classificacao"]),
        marco_form(**alteracoes),
    )
    assert resposta.status_code == 302, resposta.content
    edital.refresh_from_db()
    return edital.perfis.first().marcos.first()


def _radio(corpo, valor):
    return corpo.split(f'name="{CAMPO}" value="{valor}"')[1].split(">")[0]


def _pergunta(corpo):
    """O grupo da pergunta, do `<fieldset>` ao fim dele."""
    return re.search(
        rf'<fieldset class="opcoes" id="marco-{PERFIL}-0-appealDeclaration".*?</fieldset>',
        corpo,
        re.DOTALL,
    ).group(0)


# ---------------------------------------------------------------------------
# A pergunta (FR-11300 a FR-11304, UX-3000 a UX-3002)
# ---------------------------------------------------------------------------


def test_a_tela_oferece_duas_respostas_e_a_terceira_saiu(client, com_etapas):
    """FR-11300: exatamente duas. "Não declarar nada" era a terceira, e o padrão."""
    _salvar(client, com_etapas)

    pergunta = _pergunta(_etapa(client, com_etapas))

    assert re.findall(r'type="radio"[^>]*value="(\w+)"', pergunta) == ["admite", "nao_admite"]
    assert "nao_declarada" not in pergunta
    assert "Não declarar" not in pergunta


def test_nenhuma_resposta_vem_marcada_no_marco_que_ainda_nao_respondeu(client, com_etapas):
    """FR-11301: sem padrão — quem decide é quem elabora, e a forma de seleção não antecipa."""
    _salvar(client, com_etapas)

    corpo = _etapa(client, com_etapas)

    assert "checked" not in _radio(corpo, "admite")
    assert "checked" not in _radio(corpo, "nao_admite")


def test_a_pergunta_esta_a_vista_e_marcada_como_obrigatoria(client, com_etapas):
    """FR-11302: fora de bloco recolhido — era um `<details>` fechado, com "nada declarado"."""
    _salvar(client, com_etapas)

    corpo = _etapa(client, com_etapas)
    pergunta = _pergunta(corpo)
    antes = corpo.split(pergunta)[0]

    # O último `<details>` aberto antes da pergunta já fechou: ela não mora dentro de nenhum.
    assert antes.rfind("<details") < antes.rfind("</details>")
    assert "Cabe recurso contra o resultado deste marco?" in pergunta
    assert 'class="obrigatorio"' in pergunta.split("</legend>")[0]
    # O rascunho pela metade se grava: quem cobra é a publicação, e não o navegador.
    assert "required" not in pergunta


def test_cada_resposta_diz_a_consequencia_em_linguagem_simples(client, com_etapas):
    """FR-11303, SC-5103, UX-3000: o que o candidato pode fazer e o que o Edital publica."""
    _salvar(client, com_etapas)

    pergunta = _pergunta(_etapa(client, com_etapas))
    cabe, nao_cabe = re.findall(r"<label[^>]*appealDeclaration-\w+\"[^>]*>(.*?)</label>", pergunta)

    assert "o candidato recorre pelo sistema dentro do prazo" in cabe
    assert "o Edital publica esse prazo" in cabe
    assert "o sistema não recebe recurso contra este resultado" in nao_cabe
    assert "o Edital publica que não cabe" in nao_cabe
    for jargao in ("janela recursal", "por esta via", "tempestividade", "admissibilidade"):
        assert jargao not in pergunta.lower()


def test_o_cartao_nao_ganha_texto_de_ajuda_visivel(client, com_etapas):
    """UX-3001: a explicação que não cabe no rótulo mora no "Como preencher" da etapa."""
    _salvar(client, com_etapas)

    corpo = _etapa(client, com_etapas)

    assert 'class="ajuda"' not in _pergunta(corpo)
    ajuda = corpo.split('<details class="como-preencher">')[1].split("</details>")[0]
    assert "Cabe recurso contra o resultado" in ajuda
    assert "o Edital não publica sem a resposta" in ajuda
    # A ajuda explicava a diferença entre calar e negar, com o vocabulário de quem julga.
    assert "silêncio" not in ajuda and "tempestividade" not in ajuda


def test_o_prazo_mora_sob_a_resposta_que_o_pede_e_a_unidade_nao_e_pergunta(client, com_etapas):
    """FR-11304, UX-3002: dias corridos, sem lista de uma opção; a unidade continua viajando."""
    _salvar(client, com_etapas)

    pergunta = _pergunta(_etapa(client, com_etapas))
    dependentes = pergunta.split('class="campos dependentes so-admite"')[1].split("</div>")[0]

    assert "Prazo, em dias corridos, contados da divulgação do resultado" in dependentes
    assert f'name="{PRAZO}"' in dependentes
    assert "<select" not in pergunta
    assert f'type="hidden" name="marco-{PERFIL}-0-appealUnit" value="DIAS_CORRIDOS"' in pergunta


# ---------------------------------------------------------------------------
# A gravação (FR-11301, FR-11305, FR-11308)
# ---------------------------------------------------------------------------


def test_a_declaracao_positiva_carrega_o_prazo(client, com_etapas):
    marco = _salvar(client, com_etapas, **{CAMPO: "admite", PRAZO: "5"})

    assert marco.janela_recursal == {
        "admits": True,
        "durationDays": 5,
        "unit": "DIAS_CORRIDOS",
    }


def test_a_negativa_e_declarada_e_nao_confundida_com_a_falta_de_resposta(client, com_etapas):
    """FR-113: `admits` falso é norma publicada, e precisa chegar ao conteúdo como falso."""
    marco = _salvar(client, com_etapas, **{CAMPO: "nao_admite"})

    assert marco.janela_recursal is not None, "a negativa é declaração, não ausência"
    assert marco.janela_recursal["admits"] is False


def test_a_negativa_nao_grava_o_prazo_digitado_antes_da_troca(client, com_etapas):
    """FR-11308: o campo some sob "não cabe", e o que ficou digitado nele não vira norma."""
    marco = _salvar(client, com_etapas, **{CAMPO: "nao_admite", PRAZO: "5"})

    assert marco.janela_recursal["durationDays"] is None


@pytest.mark.parametrize("enviado", [None, "", "nao_declarada", "qualquer-coisa"])
def test_sem_resposta_o_rascunho_grava_e_o_marco_fica_sem_resposta(client, com_etapas, enviado):
    """FR-11305, FR-11308: o rascunho pela metade se grava; valor desconhecido não é resposta.

    `nao_declarada` é o valor da opção que saiu: o envio de uma tela antiga, ou o forjado, não
    ressuscita o estado — e muito menos vira "não cabe", que seria a tela inventando norma.
    """
    alteracoes = {} if enviado is None else {CAMPO: enviado}

    marco = _salvar(client, com_etapas, **alteracoes)

    assert not marco.janela_recursal


def test_o_marco_sem_resposta_e_pendencia_da_etapa_com_o_nome_dele(client, com_etapas):
    """FR-11305, UX-3003: a etapa diz o que falta, onde e por quê — antes da recusa."""
    _salvar(client, com_etapas)

    corpo = _etapa(client, com_etapas)
    pendencias = corpo.split('class="pendencias"')[1].split("</div>")[0]

    assert "O marco FINAL, do Perfil" in pendencias
    assert "não diz se cabe recurso contra o resultado" in pendencias
    assert "sem a resposta, o Edital não publica" in pendencias
    assert "appealWindow" not in pendencias


def test_a_pendencia_leva_a_pergunta_daquele_marco_na_etapa_e_na_revisao(client, com_etapas):
    """FR-11310: o impeditivo aponta a pergunta, e não o topo da etapa.

    A Classificação mostra um Perfil por vez, e "Ir para Classificação" parava no título: num
    Edital de sete Perfis, a pessoa abria cartão por cartão atrás do marco que calou. A âncora é
    a legenda da pergunta, pela identidade do marco. Achado da revisão do PR da `209`.
    """
    from tests.interface.test_compor_classificacao import MARCO

    _salvar(client, com_etapas)
    ancora = f"#recurso-do-marco-{MARCO}"

    etapa = _etapa(client, com_etapas)
    assert f'<legend id="recurso-do-marco-{MARCO}">' in _pergunta(etapa)
    pendencias = etapa.split('class="pendencias"')[1].split("</div>")[0]
    assert f'<a href="{ancora}" class="acao">Ir para a pergunta</a>' in pendencias

    revisao = client.get(
        reverse("interface:compor-etapa", args=[com_etapas.id, "revisao"])
    ).content.decode()
    destino = reverse("interface:compor-etapa", args=[com_etapas.id, "classificacao"])
    assert f'href="{destino}{ancora}"' in revisao


def test_respondida_a_pergunta_a_pendencia_some(client, com_etapas):
    _salvar(client, com_etapas, **{CAMPO: "nao_admite"})

    assert "não diz se cabe recurso" not in _etapa(client, com_etapas)


# ---------------------------------------------------------------------------
# A reexibição (FR-11301)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "resposta, extra", [("admite", {PRAZO: "2"}), ("nao_admite", {})], ids=["cabe", "nao-cabe"]
)
def test_a_resposta_gravada_volta_marcada_ao_reabrir(client, com_etapas, resposta, extra):
    """Reexibir errado apagaria a norma no próximo salvamento."""
    _salvar(client, com_etapas, **{CAMPO: resposta, **extra})

    corpo = _etapa(client, com_etapas)
    outra = "nao_admite" if resposta == "admite" else "admite"

    assert "checked" in _radio(corpo, resposta)
    assert "checked" not in _radio(corpo, outra)
    if resposta == "admite":
        assert re.search(rf'name="{PRAZO}"\s+value="2"', corpo)


def test_a_falta_de_resposta_volta_como_falta_e_nunca_como_negativa(client, com_etapas):
    """Reexibir `{}` como negativa gravaria, no salvamento seguinte, norma que ninguém escreveu."""
    _salvar(client, com_etapas)

    marco = _salvar(client, com_etapas)

    assert not marco.janela_recursal


def test_a_visao_do_conjunto_recebe_a_frase_de_cada_resposta(client, com_etapas):
    """FR-11306: a linha lê as frases do cartão — "cabe", "não cabe" e "falta responder"."""
    _salvar(client, com_etapas)

    pergunta = _pergunta(_etapa(client, com_etapas))

    assert 'data-resumo-nenhuma="falta responder"' in pergunta
    assert 'value="admite" data-resumo="cabe"' in pergunta
    assert 'data-resumo="não cabe"' in pergunta
