"""A conferência mostra o que se vai confirmar (270).

Dois atos que não se desfazem eram confirmados sobre contagens. O que se prova aqui é que a tela
mostra **o que será gravado** e **o que o público lerá**, e não uma segunda versão disso: a ordem é
comparada com a do ato, e a tabela da prévia, célula a célula, com a da página pública.
"""

import html
import re
from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.classificacao.models import AtoDeOrdenacao
from processo_seletivo.divulgacao.models import PublicacaoResultado
from processo_seletivo.interface import conducao_do_marco, conteudo_da_conferencia
from tests.fixtures.autoridades import AUTORIDADE_DO_RESULTADO
from tests.fixtures.corte import MARCO
from tests.fixtures.divulgacao import emitir, montar_ato_publicavel, montar_marco, pontuar
from tests.fixtures.edital import cabe_recurso
from tests.fixtures.recortes import MODALIDADE_PPI, emitir_recorte, montar_cenario_7_1_2
from tests.interface.conftest import identificar
from tests.interface.test_conducao_do_marco import confirmar
from tests.interface.test_porque_da_ordem import texto, trio  # noqa: F401
from tests.interface.test_publicar_sorteio_por_lista import sorteadas  # noqa: F401

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def quatro(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    """Três listas e gente entremeada nas reservas; a última pessoa ainda sem resultado."""
    edital, _, inscricoes = montar_cenario_7_1_2(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="conferencia-270",
        emitir_a_ordem=False,
    )
    return edital, inscricoes


def conferir(client, edital, marco, operacao, **dados):
    resposta = client.post(
        reverse("interface:gesto-do-marco", args=[edital.id, marco, operacao]), dados
    )
    assert resposta.status_code == 200, resposta.headers.get("Location")
    return resposta


def conferir_publicacao(client, edital, marco=MARCO, natureza="PRELIMINAR"):
    identificar(client, "paula.publicadora", ["publicador"])
    return conferir(
        client,
        edital,
        marco,
        "publicar",
        natureza=natureza,
        autoridade=str(AUTORIDADE_DO_RESULTADO),
    )


def presidir(client):
    identificar(client, "carlos", ["gestor"])


def tabelas_publicas(corpo):
    """Cada tabela de resultado, como linhas de células: o que a pessoa lê, sem a marcação."""
    return [
        [
            [texto(celula) for celula in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", linha, re.S)]
            for linha in re.findall(r"<tr[^>]*>(.*?)</tr>", tabela, re.S)
        ]
        for tabela in re.findall(r'<table class="resultado".*?</table>', corpo, re.S)
    ]


def das_paginas_publicas(client, edital, natureza, listas):
    saida = []
    for lista in listas:
        publicacao = PublicacaoResultado.objects.get(
            edital=edital, natureza=natureza, lista_id=lista
        )
        corpo = client.get(reverse("portal:resultado", args=[publicacao.id])).content.decode()
        saida += tabelas_publicas(corpo)
    return saida


# --- Classificar (FR-17400 a FR-17403) ------------------------------------------------------------


def test_a_ordem_gravada_e_a_que_a_conferencia_mostrou(client, quatro):
    """SC-10400, pessoa a pessoa, em cada lista."""
    edital, _ = quatro
    presidir(client)

    resposta = conferir(client, edital, MARCO, "ordenar")
    corpo = resposta.content.decode()
    mostradas = {
        lista["campo"]: [(p["posicao"], p["protocolo"], p["nome"]) for p in lista["posicoes"]]
        for lista in resposta.context["conteudo"]["listas"]
    }
    for lista in mostradas.values():
        for _, protocolo, nome in lista:
            assert html.escape(nome) in corpo and protocolo in corpo
    confirmar(client, edital, "ordenar", corpo)

    gravadas = {
        conducao_do_marco.lista_para_o_formulario(ato.lista_id): [
            (p.posicao, p.inscricao.protocolo, p.inscricao.nome)
            for p in ato.posicoes.filter(posicao__isnull=False).order_by(
                "posicao", "inscricao__protocolo"
            )
        ]
        for ato in AtoDeOrdenacao.objects.filter(edital=edital)
    }
    assert mostradas == gravadas
    assert len(mostradas) == 3 and all(mostradas.values())


def test_o_botao_vem_depois_das_pessoas_e_e_um_so(client, quatro):
    """FR-17407, SC-10404."""
    edital, inscricoes = quatro
    presidir(client)

    corpo = conferir(client, edital, MARCO, "ordenar").content.decode()

    botao = corpo.index("Classificar 3 listas</button>")
    assert corpo.rindex(html.escape(inscricoes[0].nome)) < botao
    assert corpo.index("Ao classificar") < botao
    assert corpo.count('class="confirmar"') == 1


def test_a_modalidade_sai_com_o_nome_dela(client, quatro):
    """A tabela vem da mesma proposta, e a proposta do gesto não trazia o nome."""
    edital, _ = quatro
    presidir(client)

    assert "fora da versão vigente" not in texto(conferir(client, edital, MARCO, "ordenar"))


def test_quem_fica_de_fora_e_nomeado_com_o_motivo(client, seletor_ligado, trio):  # noqa: F811
    """FR-17402: quem ninguém avaliou está sem posição, e é dito pelo nome."""
    presidir(client)
    resposta = conferir(client, trio["edital"], trio["marco"], "ordenar")

    lista = resposta.context["conteudo"]["listas"][0]
    assert lista["quantas_de_fora"] == 1
    grupo = lista["de_fora"][0]
    assert [p["nome"] for p in grupo["pessoas"]] == [trio["inscricoes"][-1].nome]
    assert grupo["motivo"] in texto(resposta)


def test_a_razao_de_cada_posicao_e_a_da_tela_da_lista(client, seletor_ligado, trio):  # noqa: F811
    """FR-17401: o mesmo motivo, da mesma leitura, e a mesma chave."""
    presidir(client)
    na_lista = client.get(
        reverse("interface:ordenacao", args=[trio["edital"].id, trio["marco"]])
    ).content.decode()
    na_conferencia = conferir(client, trio["edital"], trio["marco"], "ordenar").content.decode()

    def razoes(corpo):
        return [texto(r) for r in re.findall(r'<td class="razao.*?</td>', corpo, re.S)]

    assert razoes(na_lista) == razoes(na_conferencia) != []
    assert "data-explicar-a-ordem" in na_conferencia


def test_a_lista_que_nao_sera_praticada_vem_antes_com_o_motivo(client, quatro, gestor, monkeypatch):
    """FR-17403."""
    from processo_seletivo.shared.api.problems import DomainError

    edital, _ = quatro
    emitir_recorte(edital, gestor, chave="270-ja-tem")
    original = conducao_do_marco.calcular_ordem

    def recusa_o_ppi(**kwargs):
        if kwargs.get("lista_id") == MODALIDADE_PPI:
            raise DomainError("empate", "Há empate a julgar antes de ordenar.", 409)
        return original(**kwargs)

    monkeypatch.setattr(conducao_do_marco, "calcular_ordem", recusa_o_ppi)
    presidir(client)

    corpo = conferir(client, edital, MARCO, "ordenar").content.decode()

    conteudo = corpo.index("Serão classificadas (1)")
    assert corpo.index("Não podem ser classificadas agora (1)") < conteudo
    assert corpo.index("Há empate a julgar") < conteudo
    assert corpo.index("Ficam de fora (1)") < conteudo
    assert corpo.index("Já está classificada") < conteudo


def test_os_identificadores_nao_se_repetem(client, quatro):
    """A mesma pessoa está na ampla e na reservada, e o detalhe dela tem um `id` em cada uma."""
    edital, _ = quatro
    presidir(client)
    corpo = conferir(client, edital, MARCO, "ordenar").content.decode()

    ids = re.findall(r'\bid="([^"]+)"', corpo)
    assert len(ids) == len(set(ids))


def test_poucas_pessoas_vem_abertas_e_muitas_so_na_primeira(client, quatro, monkeypatch):
    """UX-5900."""
    edital, _ = quatro
    presidir(client)
    abertas = [
        lista["aberta"]
        for lista in conferir(client, edital, MARCO, "ordenar").context["conteudo"]["listas"]
    ]
    assert abertas == [True, True, True]

    monkeypatch.setattr(conteudo_da_conferencia, "POUCAS", 3)
    abertas = [
        lista["aberta"]
        for lista in conferir(client, edital, MARCO, "ordenar").context["conteudo"]["listas"]
    ]
    assert abertas == [True, False, False]


# --- Publicar (FR-17404 a FR-17406) ---------------------------------------------------------------


@pytest.mark.parametrize("natureza", ["PRELIMINAR", "DEFINITIVA"])
def test_a_previa_e_a_pagina_publica_celula_a_celula(client, quatro, natureza):
    """SC-10401."""
    edital, _ = quatro
    presidir(client)
    confirmar(
        client,
        edital,
        "ordenar",
        conferir(client, edital, MARCO, "ordenar").content.decode(),
    )
    corpo = conferir_publicacao(client, edital, natureza=natureza).content.decode()
    previstas = tabelas_publicas(corpo)
    confirmar(client, edital, "publicar", corpo)

    listas = [
        lista_id
        for lista_id, _ in conducao_do_marco.recortes_do_marco(
            *conducao_do_marco.marco_publicado(edital, MARCO)[:2]
        )
    ]
    assert len(previstas) == 3
    assert previstas == das_paginas_publicas(client, edital, natureza, listas)


def test_a_previa_de_uma_lista_so_tambem(client, seletor_ligado, com_recurso):
    """FR-17409: a mesma tabela, antes das escolhas e do botão."""
    identificar(client, "paula.publicadora", ["publicador"])
    corpo = client.get(
        reverse(
            "interface:previa-de-publicacao",
            args=[com_recurso["edital"].id, com_recurso["marco"], com_recurso["ato"].id],
        )
    ).content.decode()
    previstas = tabelas_publicas(corpo)

    tabela = corpo.index('<table class="resultado"')
    assert tabela < corpo.index('name="natureza"') < corpo.index("O que acontece ao confirmar")
    assert corpo.index("O que acontece ao confirmar") < corpo.index("Publicar este resultado")
    _publicar(client, com_recurso)
    assert previstas == das_paginas_publicas(client, com_recurso["edital"], "PRELIMINAR", [None])


def test_no_sorteio_a_previa_traz_a_proveniencia_e_nao_ha_coluna_de_nota(client, sorteadas):  # noqa: F811
    """A prévia desenhava uma coluna de pontuação vazia, que o público não vê."""
    certame, sorteios = sorteadas
    sorteio = sorteios[None]
    corpo = conferir_publicacao(client, certame["edital"], sorteio.marco_id).content.decode()
    previstas = tabelas_publicas(corpo)

    assert len(previstas) == 3
    assert all("Pontuação" not in tabela[0] for tabela in previstas)
    assert corpo.count("Esta ordem foi produzida por sorteio público") == 3
    client.post(
        reverse(
            "interface:gesto-do-marco",
            args=[certame["edital"].id, sorteio.marco_id, "publicar"],
        ),
        _campos(corpo),
    )
    publicas = das_paginas_publicas(client, certame["edital"], "PRELIMINAR", list(sorteios))
    assert sorted(previstas) == sorted(publicas)


def _campos(corpo):
    formulario = re.search(r'class="confirmar">(.*?)</form>', corpo, re.S).group(1)
    campos = {}
    for nome, valor in re.findall(r'name="([^"]+)" value="([^"]*)"', formulario):
        campos.setdefault(nome, []).append(html.unescape(valor))
    return campos


@pytest.fixture
def com_recurso(gestor, api_client, manager_headers, process_payload):
    """Um resultado que admite recurso em cinco dias, com uma pessoa sem posição."""
    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=70,
        codigo="0270",
        janela_recursal=cabe_recurso(5),
    )
    cenario["inscricoes"] = pontuar(
        cenario, gestor, ["90.0000", "70.0000", None], primeiro=271, sufixo="70"
    )
    cenario["ato"] = emitir(cenario, gestor, chave="emitir-270")
    return cenario


def _publicar(client, cenario, natureza="PRELIMINAR"):
    corpo = conferir_publicacao(
        client, cenario["edital"], cenario["marco"], natureza
    ).content.decode()
    client.post(
        reverse(
            "interface:gesto-do-marco", args=[cenario["edital"].id, cenario["marco"], "publicar"]
        ),
        _campos(corpo),
    )
    return PublicacaoResultado.objects.get(ato=cenario["ato"], natureza=natureza)


def test_quem_nao_vai_a_pagina_publica_e_contado_sem_nome(client, seletor_ligado, com_recurso):
    """FR-17405: o Publicador não passa a ler a situação de cada um."""
    sem_posicao = com_recurso["ato"].posicoes.get(posicao__isnull=True)
    lido = texto(conferir_publicacao(client, com_recurso["edital"], com_recurso["marco"]))

    assert "Não aparece na página pública: 1 pessoa sem posição." in lido
    assert sem_posicao.motivo.rstrip(".") in lido
    assert sem_posicao.inscricao.nome not in lido
    assert sem_posicao.inscricao.protocolo not in lido


def test_o_prazo_dito_antes_e_o_que_a_publicacao_abre(client, seletor_ligado, com_recurso):
    """FR-17406: a conta é a da interposição, e não outra."""
    from processo_seletivo.recursos.application.selectors import janela_da_publicacao_divulgada

    lido = texto(conferir_publicacao(client, com_recurso["edital"], com_recurso["marco"]))
    publicacao = _publicar(client, com_recurso)

    _, fecha = janela_da_publicacao_divulgada(publicacao)
    quando = timezone.localtime(fecha).strftime("%d/%m/%Y, às %Hh%M")
    assert f"O prazo de recurso começa agora e termina em {quando}." in lido


def test_o_definitivo_do_mesmo_resultado_nao_promete_prazo_novo(
    client, seletor_ligado, com_recurso
):
    from tests.fixtures.divulgacao import envelhecer_a_publicacao

    publicacao = _publicar(client, com_recurso)
    envelhecer_a_publicacao(publicacao, 10)
    resposta = conferir_publicacao(
        client, com_recurso["edital"], com_recurso["marco"], "DEFINITIVA"
    )

    lido = texto(resposta)
    assert "Não abre prazo de recurso novo" in lido and "terminou em" in lido
    assert "começa agora" not in lido
    assert "substitui o resultado preliminar de" in lido


def test_o_edital_que_nega_o_recurso_e_dito_e_o_que_cala_nao(client, quatro, monkeypatch):
    """225, FR-12754: o silêncio não é negativa."""
    edital, _ = quatro
    presidir(client)
    confirmar(
        client, edital, "ordenar", conferir(client, edital, MARCO, "ordenar").content.decode()
    )
    lido = texto(conferir_publicacao(client, edital))
    assert lido.count("Não cabe recurso contra este resultado") == 1, "igual em todas, uma vez"

    monkeypatch.setattr(conteudo_da_conferencia, "prazo_ao_publicar", lambda *a, **k: None)
    assert "recurso" not in texto(
        re.search(
            r'id="ao-confirmar".*?</section>',
            conferir_publicacao(client, edital).content.decode(),
            re.S,
        ).group(0)
    )


# --- O custo (FR-17410, SC-10403) -----------------------------------------------------------------


def test_a_tela_da_classificacao_nao_compoe_o_conteudo(client, quatro, monkeypatch):
    edital, _ = quatro

    def nao_era_para_chamar(*args, **kwargs):
        raise AssertionError("o conteúdo só se compõe na conferência")

    monkeypatch.setattr(conteudo_da_conferencia, "da_classificacao", nao_era_para_chamar)
    monkeypatch.setattr(conteudo_da_conferencia, "da_publicacao", nao_era_para_chamar)
    identificar(client, "rui.tudo", ["gestor", "publicador"])

    assert client.get(reverse("interface:marco", args=[edital.id, MARCO])).status_code == 200


def test_as_consultas_nao_crescem_com_as_pessoas(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    consultas = []
    for indice, quantas in enumerate((4, 12)):
        cenario = montar_ato_publicavel(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            seed=271 + indice,
            codigo=f"027{indice + 1}",
            pontuacoes=tuple(f"{90 - i}.0000" for i in range(quantas)),
            primeiro=2710 + 100 * indice,
        )
        conferir_publicacao(client, cenario["edital"], cenario["marco"])
        with CaptureQueriesContext(
            connection,
        ) as captura:
            conferir_publicacao(client, cenario["edital"], cenario["marco"])
        consultas.append(len(captura))
    assert consultas[0] == consultas[1]


def test_o_prazo_conta_do_instante_da_publicacao():
    """A frase só diz "começa agora" porque o instante é o da leitura: a virada do dia a muda."""
    frase = conteudo_da_conferencia._frase_do_prazo
    agora = timezone.now()
    assert "termina em" in frase(("divulgado_antes", agora + timedelta(days=1)), agora)
    assert "terminou em" in frase(("divulgado_antes", agora - timedelta(days=1)), agora)
    assert frase(None, agora) == ""
