"""A página "Dúvidas dos visitantes", na gestão do Edital (258)."""

import re
import uuid
from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.comissoes.models import Funcao, MembroComissao
from processo_seletivo.duvidas.application import uso
from processo_seletivo.duvidas.domain.estruturas import NAO_INFORMA, RESPONDIDA
from processo_seletivo.duvidas.domain.estruturas_do_piloto import (
    ESTADOS_MOSTRADOS,
    INDISPONIVEL,
    ORIGENS,
    PAGINA,
    RESPONDIDA_E_CONFERIDA,
    RESPOSTA_DA_SUGESTAO,
    TIPOS,
)
from processo_seletivo.duvidas.models import TrocaDoPiloto
from processo_seletivo.interface.duvidas_dos_visitantes import NOME_DO_TIPO, POR_PAGINA
from tests.fixtures.corpus import publicar_do_corpus
from tests.interface.conftest import identificar

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.skipif(connection.vendor != "postgresql", reason="a soma é SQL do PostgreSQL"),
]

FONTE = {
    "id": "F1",
    "natureza": "Texto do Edital",
    "lugar": "Seção “Recursos”",
    "ato": "",
    "conteudo": "Cabe recurso em dois dias.",
}


@pytest.fixture
def edital(api_client, seletor_ligado):
    return publicar_do_corpus(api_client, "91", chave="duvidas91")[0]


def _troca(edital, pergunta, *, ha=timedelta(hours=1), origem=PAGINA, **campos):
    dados = {
        "estado": RESPONDIDA_E_CONFERIDA,
        "tipo": RESPONDIDA,
        "trechos": [{"natureza": "explicacao", "texto": "Cabe, em dois dias.", "fontes": ["F1"]}],
        "fontes_citadas": [FONTE],
        **campos,
    }
    quando = timezone.now() - ha
    troca = TrocaDoPiloto.objects.create(
        conversa=uuid.uuid4(),
        ordem=1,
        edital=edital,
        instante=quando,
        origem=origem,
        pergunta=pergunta,
        servico="litellm",
        modelo_configurado="m",
        versao_das_instrucoes="1",
        **dados,
    )
    TrocaDoPiloto.objects.filter(pk=troca.pk).update(criada_em=quando)
    return troca


def _url(edital, consulta=""):
    return reverse("interface:duvidas-dos-visitantes", args=[edital.id]) + consulta


def _abrir(client, edital, consulta=""):
    resposta = client.get(_url(edital, consulta))
    assert resposta.status_code == 200
    return re.sub(r"\s+", " ", resposta.content.decode())


def _perguntas(corpo):
    return re.findall(r'<span class="pergunta-feita">([^<]*)</span>', corpo)


def _gestor(client):
    identificar(client, "gestora", ["gestor"])


def _povoar(edital):
    _troca(edital, "Tem limite de idade?", ha=timedelta(hours=4), tipo=NAO_INFORMA)
    _troca(edital, "Vale o Enem?", ha=timedelta(hours=3), tipo=NAO_INFORMA, esclareceu=False)
    _troca(edital, "Cabe recurso?", ha=timedelta(hours=2), esclareceu=False)
    _troca(edital, "Até quando?", ha=timedelta(hours=1), esclareceu=True)
    _troca(edital, "Quantas vagas?", estado=RESPOSTA_DA_SUGESTAO, fontes_citadas=[], trechos=[])
    _troca(edital, "Caiu?", estado=INDISPONIVEL, tipo="", fontes_citadas=None, trechos=None)


def test_a_lista_traz_cada_pergunta_uma_vez_e_os_filtros_a_repartem(client, edital):
    _povoar(edital)
    _gestor(client)

    atencao = _abrir(client, edital)
    assert _perguntas(atencao) == ["Cabe recurso?", "Vale o Enem?", "Tem limite de idade?"]
    quantidades = re.findall(r'<span class="quantidade-do-filtro">(\d+)</span>', atencao)
    assert quantidades == ["3", "2", "2", "6"]
    assert re.search(r'mostrar=atencao#perguntas-titulo" aria-current="page"', atencao)

    nao_encontrada = _abrir(client, edital, "?mostrar=nao-encontrada")
    assert _perguntas(nao_encontrada) == ["Vale o Enem?", "Tem limite de idade?"]
    nao_esclareceu = _abrir(client, edital, "?mostrar=nao-esclareceu")
    assert _perguntas(nao_esclareceu) == ["Cabe recurso?", "Vale o Enem?"]
    # O padrão, com valor desconhecido e página que não existe (FR-16225).
    assert _perguntas(_abrir(client, edital, "?mostrar=x&pagina=99")) == _perguntas(atencao)
    assert _perguntas(_abrir(client, edital, "?pagina=abc")) == _perguntas(atencao)


def test_a_resposta_com_trecho_que_nao_esclareceu_abre_com_a_resposta_e_a_fonte(client, edital):
    _povoar(edital)
    _gestor(client)

    corpo = _abrir(client, edital, "?mostrar=nao-esclareceu")

    aberta = corpo[corpo.index("Cabe recurso?") : corpo.index("Vale o Enem?")]
    assert "Respondida com o Edital" in aberta and "Não esclareceu" in aberta
    assert "Cabe, em dois dias." in aberta
    assert "Seção “Recursos”" in aberta and "Cabe recurso em dois dias." in aberta


def test_o_resumo_e_a_tabela_fecham_entre_si(client, edital):
    _povoar(edital)
    _gestor(client)

    corpo = _abrir(client, edital)

    resumo = corpo[corpo.index('<ul class="resumo"') : corpo.index("perguntas-titulo")]
    for frase in (
        "<strong>6</strong> conversas",
        "<strong>6</strong> perguntas: 5 escritas e 1 sugerida",
        "<strong>5</strong> respostas mostradas",
        "<strong>1</strong> sem resposta",
        "<strong>33%</strong> das avaliações dizem que esclareceu: 1 de 3",
        "<strong>60%</strong> das respostas foram avaliadas: 3 de 5",
    ):
        assert frase in resumo
    tabela = corpo[corpo.index("tipos-titulo") : corpo.index("partes-titulo")]
    linhas = re.findall(r'<th scope="row">([^<]*)</th>((?:<td class="numero">[^<]*</td>)+)', tabela)
    numeros = {nome: re.findall(r">([^<]*)</td>", celulas) for nome, celulas in linhas}
    assert numeros["Respondida com o Edital"] == ["3", "1", "1", "1"]
    assert numeros["Informação não encontrada pelo assistente"] == ["2", "0", "1", "1"]
    assert sum(int(celulas[0]) for celulas in numeros.values()) == 6


def test_so_a_pagina_publica_conta(client, edital):
    for origem in ORIGENS:
        _troca(edital, f"De {origem}", origem=origem, tipo=NAO_INFORMA)
    _gestor(client)

    corpo = _abrir(client, edital)

    assert _perguntas(corpo) == [f"De {PAGINA}"]
    assert "<strong>1</strong> pergunta: 1 escrita" in corpo


def test_com_as_perguntas_ja_fora_os_numeros_continuam_e_a_pagina_diz(client, edital):
    _troca(edital, "Vale o Enem?", ha=timedelta(days=100), tipo=NAO_INFORMA, esclareceu=False)
    uso.apagar_vencidas()
    _gestor(client)

    corpo = _abrir(client, edital)

    assert _perguntas(corpo) == []
    assert "já passaram dos 90 dias e não estão mais disponíveis" in corpo
    assert "<strong>1</strong> conversa</li>" in corpo
    assert "<strong>0%</strong> das avaliações dizem que esclareceu: 0 de 1" in corpo
    assert "Seção “Recursos”" in corpo
    assert 'aria-label="Filtrar as perguntas"' not in corpo


def test_os_outros_vazios_dizem_qual_e_a_razao(client, edital):
    _gestor(client)
    ninguem = _abrir(client, edital)
    assert "Ninguém perguntou nada ao assistente" in ninguem
    assert "<table" not in ninguem and 'class="resumo"' not in ninguem

    _troca(edital, "Até quando?")
    nenhuma = _abrir(client, edital)
    assert "nenhuma resposta veio sem a informação" in nenhuma
    assert "ficaram sem resposta" not in nenhuma
    assert _perguntas(_abrir(client, edital, "?mostrar=todas")) == ["Até quando?"]
    assert "<strong>Nenhuma</strong> avaliação dos visitantes" in nenhuma

    _troca(edital, "Vale o Enem?", tipo=NAO_INFORMA)
    vazio = _abrir(client, edital, "?mostrar=nao-esclareceu")
    assert "Nenhuma pergunta ainda disponível está neste filtro." in vazio
    assert 'aria-label="Filtrar as perguntas"' in vazio


def test_com_o_servico_fora_do_ar_a_pagina_nao_diz_que_achou_tudo(client, edital):
    for n in range(3):
        _troca(edital, f"Caiu {n}", estado=INDISPONIVEL, tipo="", fontes_citadas=None, trechos=None)
    _gestor(client)

    corpo = _abrir(client, edital)

    assert "encontrou a informação" not in corpo
    assert 'As que ficaram sem resposta estão em "Todas as perguntas".' in corpo
    assert "Sem resposta, por falha ou recusa" in corpo


def test_a_pagina_diz_os_dois_periodos_e_nao_afirma_que_falta_no_edital(client, edital):
    _povoar(edital)
    _gestor(client)
    corpo = _abrir(client, edital)
    assert (
        "As perguntas ficam disponíveis para consulta por até 90 dias. Os indicadores incluem todo "
        "o período de utilização do assistente neste Edital." in corpo
    )
    assert "O assistente pode não ter encontrado o que está no Edital" in corpo
    assert "O Edital não informa" not in corpo


def test_resposta_barrada_nao_mostra_o_texto_que_ninguem_leu(client, edital):
    _troca(
        edital,
        "Pergunta barrada",
        estado="NAO_PASSOU_NA_CONFERENCIA",
        tipo=NAO_INFORMA,
        trechos=[{"natureza": "explicacao", "texto": "inventado", "fontes": []}],
    )
    _gestor(client)
    corpo = _abrir(client, edital)
    assert "inventado" not in corpo and "Pergunta barrada" not in corpo
    assert "<strong>1</strong> sem resposta" in corpo

    # Em "Todas", a pergunta aparece com o que o candidato leu, e sem o que o GPS barrou.
    todas = _abrir(client, edital, "?mostrar=todas")
    assert _perguntas(todas) == ["Pergunta barrada"]
    assert "Não foi possível confirmar uma resposta nas fontes deste Edital." in todas
    assert "inventado" not in todas
    assert "Informação não encontrada pelo assistente" not in todas


def test_todas_traz_o_universo_inclusive_o_que_esclareceu_e_o_que_falhou(client, edital):
    _povoar(edital)
    _gestor(client)

    corpo = _abrir(client, edital, "?mostrar=todas")

    assert sorted(_perguntas(corpo)) == sorted(
        [
            "Tem limite de idade?",
            "Vale o Enem?",
            "Cabe recurso?",
            "Até quando?",
            "Quantas vagas?",
            "Caiu?",
        ]
    )
    esclarecida = corpo[corpo.index("Até quando?") : corpo.index("Cabe recurso?")]
    assert "situacao esclareceu" in esclarecida and "Cabe, em dois dias." in esclarecida
    caiu = corpo[corpo.index("Caiu?") :]
    assert "Sem resposta" in caiu[: caiu.index("</summary>")]
    assert "O assistente não conseguiu responder agora." in caiu
    # O aviso de conferir o Edital é da lista do que merece atenção.
    assert "O assistente pode não ter encontrado o que está no Edital" not in corpo


def test_a_versao_anterior_se_diz_da_resposta_e_nao_da_falha(client, edital):
    antiga = {"versao": uuid.uuid4()}
    falha = {"estado": INDISPONIVEL, "tipo": "", "trechos": None, "fontes_citadas": None}
    _troca(edital, "Respondida antes", ha=timedelta(hours=1), **antiga)
    _troca(edital, "Falhou antes", ha=timedelta(hours=2), **antiga, **falha)
    _gestor(client)

    corpo = _abrir(client, edital, "?mostrar=todas")

    aviso = "Respondida sobre uma versão anterior deste Edital."
    assert aviso in corpo[corpo.index("Respondida antes") : corpo.index("Falhou antes")]
    assert aviso not in corpo[corpo.index("Falhou antes") :]


def test_pergunta_vazia_ou_longa_demais_nao_quebra_a_lista(client, edital, settings):
    settings.ASSISTENTE_PERGUNTA_MAXIMA = 20
    recusada = {"estado": "PERGUNTA_RECUSADA", "tipo": "", "trechos": None, "fontes_citadas": None}
    _troca(edital, "x" * 5000, ha=timedelta(hours=1), **recusada)
    _troca(edital, "", ha=timedelta(hours=2), **recusada)
    _gestor(client)

    corpo = _abrir(client, edital, "?mostrar=todas")

    assert _perguntas(corpo) == ["x" * 20 + "…", "(pergunta vazia)"]


@pytest.mark.parametrize(
    ("parte", "todo", "esperado"),
    [
        (0, 0, ""),
        (0, 7, "0%"),
        (7, 7, "100%"),
        (1, 3, "33%"),
        (999, 1000, "mais de 99%"),
        (1, 1000, "menos de 1%"),
    ],
)
def test_o_percentual_nao_arredonda_as_pontas(parte, todo, esperado):
    assert uso.percentual(parte, todo) == esperado


def test_o_texto_de_quem_perguntou_sai_escapado(client, edital):
    _troca(edital, "<script>alert(1)</script>", tipo=NAO_INFORMA)
    _gestor(client)
    corpo = _abrir(client, edital)
    assert "<script>alert(1)" not in corpo and "&lt;script&gt;alert(1)" in corpo


def test_pagina_de_vinte_em_vinte_e_o_filtro_continua(client, edital):
    for n in range(POR_PAGINA + 1):
        _troca(edital, f"Pergunta {n}", ha=timedelta(minutes=n), tipo=NAO_INFORMA)
    _gestor(client)

    primeira = _abrir(client, edital, "?mostrar=nao-encontrada")
    assert len(_perguntas(primeira)) == POR_PAGINA
    seguinte = re.search(r'href="(\?pagina=2[^"]*)"', primeira).group(1).replace("&amp;", "&")
    assert "mostrar=nao-encontrada" in seguinte
    assert _perguntas(_abrir(client, edital, seguinte)) == [f"Pergunta {POR_PAGINA}"]


def test_as_consultas_nao_crescem_com_as_perguntas(client, edital):
    _gestor(client)
    _troca(edital, "Uma", tipo=NAO_INFORMA)
    _abrir(client, edital)
    with CaptureQueriesContext(connection) as uma:
        _abrir(client, edital)
    for n in range(15):
        _troca(edital, f"Outra {n}", tipo=NAO_INFORMA, esclareceu=False)
    with CaptureQueriesContext(connection) as muitas:
        _abrir(client, edital)
    assert len(muitas) == len(uma)


# ---- quem lê ---------------------------------------------------------------------------------


def _link(client, edital):
    corpo = client.get(reverse("interface:detalhe", args=[edital.id])).content.decode()
    return _url(edital) in corpo


@pytest.mark.parametrize("papeis", [["publicador"], ["avaliador"], ["auditor"], ["elaborador"]])
def test_quem_nao_gere_a_comissao_nao_le_nem_ve_o_link(client, edital, papeis):
    _povoar(edital)
    identificar(client, "outra-pessoa", papeis)

    resposta = client.get(_url(edital))

    assert resposta.status_code in (403, 404)
    assert "Vale o Enem?" not in resposta.content.decode()
    assert not _link(client, edital)


def test_o_gestor_e_a_presidencia_leem_e_o_membro_comum_nao(client, edital):
    _povoar(edital)
    _gestor(client)
    assert _link(client, edital)
    assert _perguntas(_abrir(client, edital))

    for pessoa, funcao, le in (
        ("preside", Funcao.PRESIDENTE, True),
        ("avalia", Funcao.MEMBRO, False),
    ):
        MembroComissao.objects.create(
            processo=edital.processo,
            identity_subject=pessoa,
            display_label=pessoa,
            funcao=funcao,
            criado_em=timezone.now(),
        )
        identificar(client, pessoa, ["avaliador"])
        assert (client.get(_url(edital)).status_code == 200) is le
        assert _link(client, edital) is le


def test_edital_de_outra_unidade_e_404_e_so_se_le(client, edital):
    identificar(client, "gestora", ["gestor"], escopo="OUTRA")
    assert client.get(_url(edital)).status_code == 404
    _gestor(client)
    assert client.post(_url(edital)).status_code == 405
    inexistente = reverse("interface:duvidas-dos-visitantes", args=[uuid.uuid4()])
    assert client.get(inexistente).status_code == 404


def test_todo_tipo_de_resposta_tem_nome_na_gestao():
    assert set(NOME_DO_TIPO) == set(TIPOS)
    assert ESTADOS_MOSTRADOS
