"""O demonstrativo: os guardiões num percurso real, no C08 (203, R-011, FR-10711, FR-10712,
FR-10716).

Decidir um recurso e acompanhar a decisão — o Julgador de recursos em Minhas atividades e nos
recursos do Edital, a Presidência no Centro. **Um cenário só** é montado (dois no mesmo banco
colidem), e sobre ele roda o caso verde e cada caso que precisa reprovar.

**O que isto prova**: que a presença dos rótulos detecta a desatualização. **O que não prova**: que
a instrução ensina a tarefa certa — isso é a leitura da equipe (FR-10742, FR-10743).
"""

import dataclasses
import uuid
from types import SimpleNamespace

import pytest
from django.urls import reverse

from tests.guia import conferencia, producao
from tests.guia.atores import ATORES
from tests.guia.test_catalogo import DEMONSTRATIVOS
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

(DEMONSTRATIVO,) = DEMONSTRATIVOS


def _com_passo(tutorial, indice, **mudancas):
    passos = list(tutorial.passos)
    passos[indice] = dataclasses.replace(passos[indice], **mudancas)
    return dataclasses.replace(tutorial, passos=tuple(passos))


def test_os_guardioes_no_c08(client, cenario, settings, monkeypatch, catalogo_de_teste):
    edital = cenario("C08")

    def conferir(tutorial):
        return conferencia.nas_telas(client, tutorial, edital, identificar)

    # Fora de produção, o Centro diz se o assistente está aberto na página pública; em produção, a
    # linha não existe. É o rótulo da dependência **não declarada**, adiante.
    nao_declarada = _com_passo(DEMONSTRATIVO, 2, rotulos=("Assistente na página pública",))
    assert conferir(nao_declarada) == []

    producao.como_em_producao(settings, monkeypatch)

    # O verde: as três telas, os dois papéis, os rótulos lidos das telas — como em produção.
    assert conferir(DEMONSTRATIVO) == []

    # Um rótulo que a tela não tem mais (FR-10711, SC-4500): é a desatualização que o Guia existe
    # para não deixar passar.
    errado = _com_passo(DEMONSTRATIVO, 2, rotulos=("O que fazer agora", "Resultado e recursoss"))
    assert conferir(errado) == [
        "decidir-recurso-demonstrativo, passo 3: «Resultado e recursoss» não está na tela "
        "para Presidência no C08"
    ]

    # O passo declarado para quem não alcança a tela (FR-10712).
    sem_acesso = _com_passo(DEMONSTRATIVO, 1, papeis=("presidencia",))
    assert conferir(sem_acesso) == [
        'decidir-recurso-demonstrativo, passo 2: Presidência não alcança "interface:recursos" '
        "no C08 (resposta 403)"
    ]

    # A mesma linha, agora como em produção (FR-10716): reprova sem que o tutorial a declare.
    assert conferir(nao_declarada) == [
        "decidir-recurso-demonstrativo, passo 3: «Assistente na página pública» não está na tela "
        "para Presidência no C08"
    ]

    # A tela que pede um identificador que o Guia ainda não resolve (R-006).
    outra_tela = _com_passo(DEMONSTRATIVO, 1, tela="interface:recurso")
    assert conferir(outra_tela) == [
        'decidir-recurso-demonstrativo, passo 2: a tela "interface:recurso" pede recurso_id, '
        "que o Guia ainda não resolve no cenário"
    ]

    # O papel que nenhum ator dos cenários exerce (R-004).
    sem_ator = dataclasses.replace(DEMONSTRATIVO, papeis=("julgador", "presidencia", "auditor"))
    sem_ator = _com_passo(sem_ator, 2, papeis=("auditor",))
    assert conferir(sem_ator) == [
        "decidir-recurso-demonstrativo, passo 3: o Guia não sabe quem exerce Auditor nos cenários"
    ]

    # A ajuda contextual (FR-10730): o Centro da presidência, com o demonstrativo no catálogo, traz
    # a linha no bloco "Entenda o ato".
    identificar(client, *ATORES["presidencia"])
    centro = client.get(reverse("interface:detalhe", args=[edital.id])).content.decode()
    assert "Passo a passo no Guia do GPS:" in centro
    assert "?abrir=decidir-recurso-demonstrativo#tutorial-decidir-recurso-demonstrativo" in centro

    # O tutorial não se satisfaz sozinho (achado 1 do code review do #671): o título dele está na
    # linha do Guia, dentro do Centro, e nem por isso conta como rótulo da tela.
    pelo_proprio_titulo = _com_passo(
        DEMONSTRATIVO, 2, rotulos=("Decidir um recurso e acompanhar a decisão",)
    )
    assert conferir(pelo_proprio_titulo) == [
        "decidir-recurso-demonstrativo, passo 3: «Decidir um recurso e acompanhar a decisão» não "
        "está na tela para Presidência no C08"
    ]
    # Nem a barra, o título da página e o que está escondido: «Documentação do Sistema» está na
    # barra de toda tela, e «Recolher a barra lateral» num botão `hidden`.
    pela_moldura = _com_passo(
        DEMONSTRATIVO, 0, rotulos=("Documentação do Sistema", "Recolher a barra lateral")
    )
    assert conferir(pela_moldura) == [
        "decidir-recurso-demonstrativo, passo 1: «Documentação do Sistema» não está na tela para "
        "Julgador de recursos no C08",
        "decidir-recurso-demonstrativo, passo 1: «Recolher a barra lateral» não está na tela para "
        "Julgador de recursos no C08",
    ]

    # O aviso de demonstração não aparece como em produção (achado 5): ele fica dentro do conteúdo
    # da lista de Processos, e um rótulo poderia passar por causa dele.
    # É este caso que guarda o nome `contexto_identidade` de que `producao` depende (nit 8): o
    # status primeiro, para que um 302 ou um 403 não passe à toa (nit 7).
    lista = client.get(reverse("interface:lista"))
    assert lista.status_code == 200
    texto_da_lista = conferencia.texto_visivel(lista.content.decode())
    assert "Processos" in texto_da_lista
    assert "Ambiente de demonstração" not in texto_da_lista


def test_sem_a_substituicao_da_entrada_a_sessao_da_suite_cai(client, settings):
    """Achado C1 do analyze: a marca de produção fecha o seletor. Sem a substituição, toda tela
    respondia com a identificação, e todo tutorial reprovaria por "não alcança". Sem cenário
    montado (achado 8): a recusa vem antes de qualquer leitura do Edital."""
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    settings.AMBIENTE_DE_PRODUCAO = True
    qualquer = SimpleNamespace(id=uuid.uuid4(), processo_id=uuid.uuid4())
    falhas = conferencia.nas_telas(client, DEMONSTRATIVO, qualquer, _identificar_sem_seletor)
    assert len(falhas) == 3 and all("não alcança" in f for f in falhas), falhas


def _identificar_sem_seletor(client, subject, papeis):
    # Com a marca de produção, o seletor recusa a identificação; a conferência segue sem sessão.
    client.post(reverse("interface:identificar"), {"subject": subject, "papeis": papeis})
