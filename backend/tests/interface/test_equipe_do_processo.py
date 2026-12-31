"""A página Equipe do Processo (250): adicionar, a matriz, passar a presidência, substituir,
a prontidão, as responsabilidades e o reaproveitamento.

Reúne o que `test_comissao.py` e `test_alocacoes.py` provavam das duas telas que ela substituiu.
"""

import html
import re
from uuid import uuid4

import pytest
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.avaliacoes.models import Atribuicao, Avaliacao, Impedimento
from processo_seletivo.comissoes.domain.etapas import etapas_vigentes
from processo_seletivo.comissoes.models import (
    AlocacaoAConferencia,
    AlocacaoEtapa,
    Funcao,
    MembroComissao,
)
from processo_seletivo.interface import equipe
from processo_seletivo.processos.models import ProcessoSeletivo
from processo_seletivo.seguranca.models import SuspensaoNaUnidade
from tests.fixtures.andamento import certame_p1
from tests.fixtures.comissao import alocar_em, constituir, publicar_processo_com_etapas
from tests.fixtures.mesa import concluir_como
from tests.interface.conftest import identificar
from tests.interface.folha import folha_da_pagina
from tests.seguranca.apoio import pessoa

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def p1(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    return certame_p1(gestor, api_client, manager_headers, process_payload)


@pytest.fixture
def carlos(client, seletor_ligado):
    identificar(client, "carlos", ["gestor"])
    return client


def url(processo, **q):
    return equipe.endereco(processo, **q)


def texto(resposta):
    corpo = resposta.content.decode()
    corpo = corpo.split("<main", 1)[-1]
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", corpo)).split())


def enviar(client, processo, *, htmx=False, **dados):
    cabecalhos = {"HTTP_HX_REQUEST": "true"} if htmx else {}
    return client.post(url(processo), dados, **cabecalhos)


def ativos(processo):
    return {
        m.identity_subject: m.funcao
        for m in MembroComissao.objects.filter(processo=processo, ativo=True)
    }


def ana_e_bia():
    return (
        pessoa("prov-ana", nome="Ana Costa", email="ana.costa@ifes.edu.br"),
        pessoa("prov-bia", nome="Bia Reis", email="bia.reis@ifes.edu.br"),
    )


# --- a página --------------------------------------------------------------------------------


@pytest.mark.parametrize("antigo", ["comissao", "alocacoes"])
def test_os_enderecos_antigos_levam_a_equipe(carlos, processo_a, antigo):
    """FR-15300, com a busca que o endereço trazia."""
    resposta = carlos.get(f"/gestao/processos/{processo_a.id}/{antigo}?q=ana")
    assert resposta.status_code == 302 and resposta.url == url(processo_a, q="ana")


def test_sem_ninguem_a_pagina_abre_pronta_para_a_primeira_pessoa(carlos, processo_a):
    corpo = carlos.get(url(processo_a)).content.decode()
    assert 'id="termo"' in corpo and "autofocus" in corpo
    assert "equipe-matriz" not in corpo and "O que falta" not in corpo


def test_o_homonimo_traz_o_email_em_toda_parte(carlos, processo_a, gestor):
    """FR-15302: na linha, na escolha de quem preside e na conferência de saída."""
    um = pessoa("prov-1", nome="Maria Souza", email="maria.souza@ifes.edu.br")
    outra = pessoa("prov-2", nome="Maria Souza", email="maria.csouza@ifes.edu.br")
    bia = pessoa("prov-3", nome="Bia Reis", email="bia@ifes.edu.br")
    constituir(
        gestor,
        processo_a,
        [(um.username, Funcao.MEMBRO), (outra.username, Funcao.MEMBRO)],
    )
    constituir(gestor, processo_a, [(bia.username, Funcao.MEMBRO)], prefixo="bia-homonimo-1")

    pagina = carlos.get(url(processo_a))
    for email in ("maria.souza@ifes.edu.br", "maria.csouza@ifes.edu.br"):
        assert email in texto(pagina)
        assert f"Maria Souza ({email})" in texto(carlos.get(url(processo_a, painel="presidencia")))
    assert "bia@ifes.edu.br" not in texto(pagina), "quem não repete o nome não precisa do e-mail"
    membro = MembroComissao.objects.get(identity_subject=um.username)
    saida = enviar(carlos, processo_a, acao="remover", membro_id=membro.id)
    assert "Maria Souza (maria.souza@ifes.edu.br)" in texto(saida)


def test_o_processo_encerrado_so_se_le(carlos, gestor, processo_a, comissao_de_a, edital_a):
    ProcessoSeletivo.objects.filter(pk=processo_a.id).update(status="ENCERRADO")
    corpo = carlos.get(url(processo_a, painel="adicionar")).content.decode()
    assert "A equipe fica aqui para consulta" in corpo and "maria" in corpo
    assert "Salvar alterações" not in corpo and "painel-da-equipe" not in corpo
    assert corpo.count("disabled") >= corpo.count('name="celula"') > 0


def test_o_edital_do_endereco_so_vale_se_for_deste_processo(
    carlos, processo_a, processo_b, edital_a
):
    """O de outro Processo, ou inventado, não muda o que se mostra."""
    esperado = edital_a.id
    for pedido in (processo_b.editais.get().id, uuid4(), "nada"):
        assert carlos.get(url(processo_a, edital=pedido)).context["escolhido"].id == esperado


# --- a busca ---------------------------------------------------------------------------------


def test_a_busca_devolve_so_nome_e_email_e_guarda_o_termo_fora_do_endereco(carlos, processo_a):
    ana, _ = ana_e_bia()
    resposta = enviar(
        carlos, processo_a, acao="adicionar", passo="procurar", termo="ana", htmx=True
    )
    corpo = resposta.content.decode()
    assert resposta.status_code == 200 and "<html" not in corpo
    assert "Ana Costa" in corpo and "ana.costa@ifes.edu.br" in corpo and "Bia" not in corpo
    assert "prov-ana" not in texto(resposta), "o identificador do provedor não se mostra"
    assert f'value="{ana.username},Ana Costa"' in corpo


def test_a_busca_pede_tres_letras_e_para_em_dez(carlos, processo_a):
    for i in range(12):
        pessoa(f"prov-{i}", nome=f"Carla {chr(65 + i)}", email=f"carla{i}@ifes.edu.br")
    curta = enviar(carlos, processo_a, acao="adicionar", passo="procurar", termo="ca", htmx=True)
    assert "ao menos três letras" in texto(curta) and "Carla" not in texto(curta)
    cheia = enviar(carlos, processo_a, acao="adicionar", passo="procurar", termo="carla", htmx=True)
    assert cheia.content.decode().count('name="mais"') == 10 and "Há mais pessoas" in texto(cheia)


def test_quem_nao_gere_nem_preside_nao_procura(client, seletor_ligado, processo_a, comissao_de_a):
    """FR-15303: a porta é conferida antes da consulta, na tela e no caso de uso."""
    from processo_seletivo.seguranca.application.acessos import procurar_para_a_comissao
    from processo_seletivo.seguranca.domain import Actor
    from processo_seletivo.shared.api.problems import DomainError

    ana_e_bia()
    identificar(client, "joao", [])
    resposta = enviar(client, processo_a, acao="adicionar", passo="procurar", termo="ana")
    assert resposta.status_code in (403, 404) and "Ana Costa" not in resposta.content.decode()
    with pytest.raises(DomainError):
        procurar_para_a_comissao(Actor("joao", "cefor", frozenset()), processo_a, "ana")
    identificar(client, "maria", [])
    resposta = enviar(client, processo_a, acao="adicionar", passo="procurar", termo="ana")
    assert "Ana Costa" in texto(resposta), "quem preside monta a equipe dela"


# --- adicionar -------------------------------------------------------------------------------


def test_ninguem_vem_marcado_para_presidir(carlos, processo_a):
    """FR-15305: nem a primeira, nem a única."""
    ana, _ = ana_e_bia()
    corpo = enviar(
        carlos, processo_a, acao="adicionar", mais=f"{ana.username},Ana Costa"
    ).content.decode()
    [radio] = re.findall(r'<input type="radio" name="preside"[^>]*>', corpo)
    assert "checked" not in radio and "Escolha quem preside" in corpo


def test_montar_a_equipe_e_um_ato_so(carlos, processo_a, edital_a, etapa_a1, etapa_a2):
    """SC-8400: pessoas, presidência e Etapas numa confirmação, e o endereço diz o que se fez."""
    ana, bia = ana_e_bia()
    resposta = enviar(
        carlos,
        processo_a,
        htmx=True,
        acao="adicionar",
        passo="confirmar",
        escolhida=[f"{ana.username},Ana Costa", f"{bia.username},Bia Reis"],
        preside=ana.username,
        etapa=[f"{edital_a.id}:{etapa_a1}", f"{edital_a.id}:{etapa_a2}"],
        chave_idempotencia=uuid4().hex,
    )
    assert resposta.status_code == 204 and resposta["HX-Redirect"].startswith(url(processo_a))
    assert ativos(processo_a) == {ana.username: "PRESIDENTE", bia.username: "MEMBRO"}
    de_quem = set(AlocacaoEtapa.objects.values_list("membro__identity_subject", "etapa_id"))
    assert {(s, str(e)) for s, e in de_quem} == {(bia.username, etapa_a1), (bia.username, etapa_a2)}
    assert "2 pessoas na equipe: Ana Costa, Bia Reis." in texto(carlos.get(url(processo_a)))


def test_o_que_falha_no_meio_nao_deixa_metade(carlos, processo_a, edital_a, etapa_a1):
    """FR-15306: sem presidência a alocação é recusada, e as pessoas também não entram."""
    ana, _ = ana_e_bia()
    resposta = enviar(
        carlos,
        processo_a,
        acao="adicionar",
        passo="confirmar",
        escolhida=f"{ana.username},Ana Costa",
        etapa=f"{edital_a.id}:{etapa_a1}",
    )
    assert "Não foi possível concluir" in texto(resposta) and "Ana Costa" in texto(resposta)
    assert ativos(processo_a) == {}


def test_a_lista_colada_resolve_cada_um_e_junta_o_repetido(carlos, processo_a):
    """O e-mail e o identificador do provedor são da mesma conta: uma pessoa, uma linha."""
    ana, _ = ana_e_bia()
    corpo = enviar(
        carlos,
        processo_a,
        acao="adicionar",
        passo="colar",
        colada="Ana.Costa@ifes.edu.br, Ana C.\nprov-ana\njoao.silva",
    ).content.decode()
    escolhidas = [html.unescape(v) for v in re.findall(r'name="escolhida" value="([^"]*)"', corpo)]
    assert escolhidas == [f"{ana.username},Ana C.", "joao.silva,"]


def test_quem_esta_suspenso_fica_de_fora_e_os_demais_entram(carlos, processo_a):
    """FR-15307."""
    ana, bia = ana_e_bia()
    SuspensaoNaUnidade.objects.create(
        pessoa=bia,
        escopo=processo_a.institution_scope,
        suspensa_em=timezone.now(),
        suspensa_por="teste",
        motivo="m",
    )
    resposta = enviar(
        carlos,
        processo_a,
        acao="adicionar",
        passo="confirmar",
        escolhida=[f"{ana.username},Ana Costa", f"{bia.username},Bia Reis"],
    )
    assert ativos(processo_a) == {ana.username: "MEMBRO"}
    assert "Bia Reis não entra: está com o acesso suspenso nesta unidade." in texto(
        carlos.get(resposta.url)
    )


def test_o_segundo_envio_da_mesma_chave_nao_inclui_de_novo(carlos, processo_a):
    chave = uuid4().hex
    for _ in range(2):
        enviar(
            carlos,
            processo_a,
            acao="adicionar",
            passo="confirmar",
            escolhida="joao.silva",
            chave_idempotencia=chave,
        )
    assert MembroComissao.objects.count() == 1


# --- a matriz --------------------------------------------------------------------------------


def test_a_matriz_mostra_quem_atua_e_quantos_o_edital_pede(
    carlos, gestor, processo_a, edital_a, comissao_de_a, etapa_a1, etapa_a2
):
    alocar_em(gestor, processo_a, comissao_de_a["joao"], edital_a, etapa_a1)
    pagina = carlos.get(url(processo_a))
    corpo = pagina.content.decode()

    assert corpo.count('name="celula"') == 4  # duas pessoas × duas Etapas
    marcada = f'value="{edital_a.id}:{etapa_a1}:{comissao_de_a["joao"].id}"'
    vazia = f'value="{edital_a.id}:{etapa_a2}:{comissao_de_a["joao"].id}"'
    assert "checked" in corpo.split(marcada)[1].split(">")[0]
    assert "checked" not in corpo.split(vazia)[1].split(">")[0]
    assert 'aria-label="joao em Análise documental"' in corpo
    colunas = {c["nome"]: (c["aptas"], c["faltam"]) for c in pagina.context["colunas"]}
    assert colunas == {"Análise documental": (1, 0), "Prova didática": (0, 1)}
    assert "Prova didática: sem avaliador designado" in texto(pagina)


def test_a_celula_inteira_e_o_alvo_da_marca(carlos, processo_a, edital_a, comissao_de_a):
    corpo = carlos.get(url(processo_a)).content.decode()
    celula = corpo.split('<td class="marca"')[1].split("</td>")[0]
    assert celula.index("<label>") < celula.index('type="checkbox"')
    css = folha_da_pagina(carlos, url(processo_a))
    assert "min-height:2.75rem" in css.split(".equipe-matriz .marca label{")[1].split("}")[0]
    assert "position:sticky" in css.split(".equipe-matriz tbody th{")[1].split("}")[0]


def _matriz(edital, etapas, membros, marcadas, **mais):
    return {
        "acao": "distribuir",
        "edital": str(edital.id),
        "escopo_membro": [str(m.id) for m in membros],
        "escopo_etapa": [f"{edital.id}:{e}" for e in etapas],
        "celula": [f"{edital.id}:{e}:{m.id}" for e, m in marcadas],
        "chave_idempotencia": uuid4().hex,
        **mais,
    }


def test_salvar_a_matriz_cria_e_remove_no_mesmo_ato(
    carlos, gestor, processo_a, edital_a, comissao_de_a, etapa_a1, etapa_a2
):
    maria, joao = comissao_de_a["maria"], comissao_de_a["joao"]
    alocar_em(gestor, processo_a, joao, edital_a, etapa_a1)
    resposta = carlos.post(
        url(processo_a),
        _matriz(
            edital_a, [etapa_a1, etapa_a2], [maria, joao], [(etapa_a2, joao), (etapa_a1, maria)]
        ),
        follow=True,
    )
    ativas = {(str(a.etapa_id), a.membro_id) for a in AlocacaoEtapa.objects.filter(ativo=True)}
    assert ativas == {(etapa_a2, joao.id), (etapa_a1, maria.id)}
    assert "Alterações salvas." in texto(resposta)


def test_a_busca_nao_apaga_quem_ficou_fora_da_tela(
    carlos, gestor, processo_a, edital_a, comissao_de_a, etapa_a1
):
    """A armadilha da matriz filtrada: sem escopo declarado, salvar removeria os escondidos."""
    maria, joao = comissao_de_a["maria"], comissao_de_a["joao"]
    alocar_em(gestor, processo_a, maria, edital_a, etapa_a1)
    alocar_em(gestor, processo_a, joao, edital_a, etapa_a1)
    filtrada = carlos.get(url(processo_a, q="joao"))
    assert "Salvar altera só quem está na tabela" in texto(filtrada)
    assert [linha["membro"].id for linha in filtrada.context["linhas"]] == [joao.id]

    carlos.post(url(processo_a), _matriz(edital_a, [etapa_a1], [joao], [], q="joao"))

    assert set(AlocacaoEtapa.objects.filter(ativo=True).values_list("membro_id", flat=True)) == {
        maria.id
    }


def test_a_coluna_inteira_e_um_clique_e_o_inverso_tambem(
    carlos, processo_a, edital_a, comissao_de_a, etapa_a1
):
    """Sem script, o botão da coluna envia; com ele, só marca. Vale para todas menos quem preside,
    como na inclusão em lote; quem preside e já estava marcada continua."""
    membros = list(comissao_de_a.values())
    coluna = f"{edital_a.id}:{etapa_a1}"
    assert f'name="coluna_todos" value="{coluna}"' in carlos.get(url(processo_a)).content.decode()
    carlos.post(url(processo_a), _matriz(edital_a, [etapa_a1], membros, [], coluna_todos=coluna))
    maria, joao = comissao_de_a["maria"], comissao_de_a["joao"]
    da_etapa = AlocacaoEtapa.objects.filter(ativo=True, etapa_id=etapa_a1)
    assert [a.membro_id for a in da_etapa] == [joao.id]
    assert f'name="coluna_nenhum" value="{coluna}"' in carlos.get(url(processo_a)).content.decode()
    marcadas = [(etapa_a1, maria), (etapa_a1, joao)]
    com_maria = _matriz(edital_a, [etapa_a1], membros, [(etapa_a1, maria)], coluna_todos=coluna)
    carlos.post(url(processo_a), com_maria)
    assert {a.membro_id for a in da_etapa.all()} == {maria.id, joao.id}
    carlos.post(
        url(processo_a), _matriz(edital_a, [etapa_a1], membros, marcadas, coluna_nenhum=coluna)
    )
    assert not AlocacaoEtapa.objects.filter(ativo=True, etapa_id=etapa_a1).exists()


def test_sem_presidencia_ninguem_e_designado(carlos, gestor, processo_a, edital_a):
    constituir(gestor, processo_a, [("joao", "MEMBRO")])
    corpo = carlos.get(url(processo_a)).content.decode()
    assert "Falta escolher quem preside" in corpo and "Salvar alterações" not in corpo
    assert corpo.count("disabled") == corpo.count('name="celula"') == 2


def test_o_edital_nao_publicado_diz_o_que_espera(
    carlos, api_client, manager_headers, processo_a, comissao_de_a
):
    api_client.post(
        f"/api/v1/admin/processos/{processo_a.id}/editais",
        {"number": "88", "year": 2026, "contactEmail": "s@exemplo.test", "title": "Em elaboração"},
        format="json",
        **{**manager_headers, "HTTP_IDEMPOTENCY_KEY": "interface-edital-88-0001"},
    )
    assert "As Etapas do Edital 88/2026 aparecem aqui quando ele for publicado" in texto(
        carlos.get(url(processo_a))
    )


def test_quem_esta_sem_atribuicao_se_acha_num_clique(
    carlos, gestor, processo_a, edital_a, comissao_de_a, etapa_a1
):
    """A pergunta de quem monta uma banca grande: quem falta pôr em alguma Etapa."""
    pagina = carlos.get(url(processo_a))
    assert "1 sem atribuição definida" in texto(pagina), "quem preside não conta"
    filtrada = carlos.get(url(processo_a, sem=1))
    assert [linha["membro"].id for linha in filtrada.context["linhas"]] == [
        comissao_de_a["joao"].id
    ]
    assert "Salvar altera só quem está na tabela" in texto(filtrada)


# --- a conferência dos documentos ------------------------------------------------------------


@pytest.fixture
def pede_documento(edital_a, monkeypatch):
    """O conteúdo vigente pede documento na convocação, e a linha do Edital não — como fica depois
    de uma Retificação que o acrescenta."""
    from processo_seletivo.comissoes.application import selectors
    from processo_seletivo.editais.domain.documentos import NA_CONVOCACAO

    real = selectors.conteudo_vigente

    def com_documento(edital, **quando):
        pedido = [{"id": str(uuid4()), "title": "Certidão", "moment": NA_CONVOCACAO}]
        return {**real(edital, **quando), "documentRequirements": pedido}

    monkeypatch.setattr(selectors, "conteudo_vigente", com_documento)


def test_a_coluna_da_conferencia_designa_e_retira(
    carlos, processo_a, edital_a, comissao_de_a, etapa_a1, pede_documento
):
    maria, joao = comissao_de_a["maria"], comissao_de_a["joao"]
    assert 'name="escopo_conferencia"' in carlos.get(url(processo_a)).content.decode()
    escopo = {
        "escopo_conferencia": str(edital_a.id),
        "confere_no_escopo": [str(maria.id), str(joao.id)],
    }
    carlos.post(
        url(processo_a),
        _matriz(edital_a, [etapa_a1], [maria, joao], [], confere=str(joao.id), **escopo),
    )
    assert [a.membro_id for a in AlocacaoAConferencia.objects.filter(ativo=True)] == [joao.id]
    carlos.post(url(processo_a), _matriz(edital_a, [etapa_a1], [maria, joao], [], **escopo))
    assert not AlocacaoAConferencia.objects.filter(ativo=True).exists()


def test_quem_confere_um_perfil_nao_e_alterado_pela_coluna(
    carlos, processo_a, edital_a, comissao_de_a, etapa_a1, pede_documento
):
    """EC-2: a caixa não existe para ela, e salvar não a tira."""
    joao = comissao_de_a["joao"]
    AlocacaoAConferencia.objects.create(
        membro=joao,
        edital=edital_a,
        perfil_id=uuid4(),
        criado_em=timezone.now(),
        criado_por="teste",
        unidade_de_atuacao="cefor",
    )
    corpo = carlos.get(url(processo_a)).content.decode()
    assert f'name="confere" value="{joao.id}"' not in corpo and "1 Perfil" in corpo
    assert f'name="confere_no_escopo" value="{joao.id}"' not in corpo


# --- passar a presidência --------------------------------------------------------------------


@pytest.mark.parametrize("atual, funcao", [("membro", "MEMBRO"), ("junto", "PRESIDENTE")])
def test_passar_a_presidencia_nao_tira_ninguem(carlos, processo_a, comissao_de_a, atual, funcao):
    """FR-15313."""
    painel = texto(carlos.get(url(processo_a, painel="presidencia")))
    assert "Continua como membro" in painel and "Ninguém sai da equipe" in painel
    resposta = enviar(
        carlos,
        processo_a,
        acao="presidencia",
        membro_id=str(comissao_de_a["joao"].id),
        atual=atual,
    )
    assert "joao preside a comissão." in texto(carlos.get(resposta.url))
    assert ativos(processo_a) == {"joao": "PRESIDENTE", "maria": funcao}


def test_presidir_sem_escolher_ninguem_e_recusado(carlos, processo_a, comissao_de_a):
    resposta = enviar(carlos, processo_a, acao="presidencia", atual="membro")
    assert "Escolha quem passa a presidir" in texto(resposta)
    assert ativos(processo_a) == {"maria": "PRESIDENTE", "joao": "MEMBRO"}


# --- substituir ------------------------------------------------------------------------------


def _alocacao(membro):
    return str(AlocacaoEtapa.objects.get(membro=membro, ativo=True).id)


def _substituir(client, p1, *, entra="rita", passo="confirmar", nome="joao", **mais):
    joao = p1["membros"][nome]
    return enviar(
        client,
        p1["processo"],
        acao="substituir",
        membro_id=str(joao.id),
        entra=entra,
        passo=passo,
        chave_idempotencia=uuid4().hex,
        **{"alocacao": _alocacao(joao), "destino": "sai", **mais},
    )


def test_o_painel_diz_o_que_acontece_antes(client, p1):
    """FR-15317."""
    concluir_como(p1, "joao", p1["inscricoes"][0])
    identificar(client, "maria", [])
    painel = texto(_substituir(client, p1, passo="atualizar"))
    assert "1 avaliação pendente passa a rita" in painel
    assert "O que joao já concluiu continua valendo (1)." in painel
    assert "joao perde o acesso a este Processo na próxima ação." in painel
    assert ativos(p1["processo"])["joao"] == "MEMBRO", "nada foi gravado"


def test_quem_assume_recebe_as_pendentes_e_a_concluida_fica(client, p1):
    """SC-8401 e SC-8405: nada parado, a concluída intacta, e a pessoa vê o trabalho dela."""
    concluir_como(p1, "joao", p1["inscricoes"][0])
    antes = Avaliacao.objects.filter(estado=Avaliacao.Estado.CONCLUIDA).values().get()
    identificar(client, "maria", [])

    resposta = _substituir(client, p1)

    tela = texto(client.get(resposta.url))
    assert "rita assumiu as atribuições de joao. 1 avaliação pendente passou a rita." in tela
    assert ativos(p1["processo"]) == {"maria": "PRESIDENTE", "rita": "MEMBRO"}
    pendentes = Atribuicao.objects.filter(ativo=True).exclude(
        avaliacao__estado=Avaliacao.Estado.CONCLUIDA
    )
    assert [(a.membro.identity_subject, a.inscricao_id) for a in pendentes] == [
        ("rita", p1["inscricoes"][1].id)
    ]
    assert Avaliacao.objects.filter(pk=antes["id"]).values().get() == antes
    assert "parada" not in tela
    identificar(client, "rita", [])
    assert "Prova didática" in texto(client.get(reverse("interface:minhas-etapas")))


def test_o_impedimento_de_quem_assume_deixa_sem_avaliador_e_diz_qual(client, p1):
    """FR-15315: ninguém recebe por cima da regra."""
    impedida = p1["inscricoes"][0]
    Impedimento.objects.create(
        inscricao=impedida,
        identity_subject="rita",
        motivo="Parentesco.",
        criado_em=timezone.now(),
        criado_por="teste",
    )
    identificar(client, "maria", [])
    resposta = _substituir(client, p1)
    tela = texto(client.get(resposta.url))
    assert "1 avaliação pendente passou a rita." in tela
    assert "Ficou de fora: 1 sem avaliador" in tela and impedida.protocolo in tela
    assert not Atribuicao.objects.filter(inscricao=impedida, ativo=True).exists()


def test_quem_fica_mantem_o_que_nao_passou(client, p1):
    """FR-15314: a atribuição não marcada continua com quem estava."""
    identificar(client, "maria", [])
    joao = p1["membros"]["joao"]
    resposta = enviar(
        client,
        p1["processo"],
        acao="substituir",
        passo="confirmar",
        membro_id=str(joao.id),
        entra="rita",
        destino="fica",
    )
    assert resposta.status_code == 302
    assert ativos(p1["processo"])["joao"] == "MEMBRO"
    assert Atribuicao.objects.filter(ativo=True, membro=joao).count() == 2
    assert AlocacaoEtapa.objects.get(ativo=True).membro_id == joao.id


def test_substituir_a_presidencia_passa_a_presidencia(client, p1):
    identificar(client, "carlos", ["gestor"])
    resposta = enviar(
        client,
        p1["processo"],
        acao="substituir",
        passo="confirmar",
        membro_id=str(p1["membros"]["maria"].id),
        entra="rita",
        presidencia="1",
        destino="sai",
    )
    assert resposta.status_code == 302
    assert ativos(p1["processo"]) == {"rita": "PRESIDENTE", "joao": "MEMBRO"}


def test_a_unica_presidencia_nao_sai_sem_passar_o_cargo(client, p1):
    """E o trabalho não se move: a recusa vem antes."""
    identificar(client, "carlos", ["gestor"])
    resposta = enviar(
        client,
        p1["processo"],
        acao="substituir",
        passo="confirmar",
        membro_id=str(p1["membros"]["maria"].id),
        entra="rita",
        destino="sai",
    )
    assert "Não foi possível concluir" in texto(resposta)
    assert ativos(p1["processo"]) == {"maria": "PRESIDENTE", "joao": "MEMBRO"}


# --- a prontidão -----------------------------------------------------------------------------


def test_sem_pendencia_a_equipe_mostra_so_os_numeros(client, gestor, p1):
    joao = p1["membros"]["joao"]
    for etapa_id in etapas_vigentes(p1["edital"]):
        if str(etapa_id) != str(p1["etapa"]):
            alocar_em(gestor, p1["processo"], joao, p1["edital"], etapa_id, chave=f"e-{etapa_id}")
    identificar(client, "maria", [])
    pagina = client.get(url(p1["processo"]))
    assert pagina.context["pendencias"] == [] and "2 pessoas · 3 Etapas" in texto(pagina)
    # "Pronta" dizia mais do que se conferia: ninguém ali olhava os papéis (260, FR-16407).
    assert "pronta" not in texto(pagina)


def test_o_suspenso_nao_conta_como_apto_e_o_trabalho_dele_aparece(client, p1):
    """FR-15319 e FR-15321."""
    ana, _ = ana_e_bia()
    MembroComissao.objects.filter(pk=p1["membros"]["joao"].pk).update(identity_subject=ana.username)
    SuspensaoNaUnidade.objects.create(
        pessoa=ana,
        escopo=p1["processo"].institution_scope,
        suspensa_em=timezone.now(),
        suspensa_por="teste",
        motivo="m",
    )
    identificar(client, "maria", [])
    tela = texto(client.get(url(p1["processo"])))
    assert "Prova didática: falta 1 pessoa apta" in tela
    assert "Ana Costa: com o acesso suspenso nesta unidade Tem 2 avaliações pendentes." in tela


def test_a_inscricao_que_ninguem_pode_avaliar_aparece(client, p1):
    """FR-15318: a Etapa tem gente, e uma inscrição não tem quem a avalie."""
    Impedimento.objects.create(
        inscricao=p1["inscricoes"][0],
        identity_subject="joao",
        motivo="Parentesco.",
        criado_em=timezone.now(),
        criado_por="teste",
    )
    identificar(client, "maria", [])
    assert "Prova didática: 1 inscrição sem avaliador possível, por impedimento" in texto(
        client.get(url(p1["processo"]))
    )


def test_a_avaliacao_parada_leva_a_redistribuicao(client, gestor, p1):
    AlocacaoEtapa.objects.update(ativo=False, inativado_em=timezone.now(), inativado_por="teste")
    identificar(client, "maria", [])
    [parada, *_] = client.get(url(p1["processo"])).context["pendencias"]
    assert parada.texto == "2 avaliações paradas em Prova didática"
    assert parada.acao == "Redistribuir avaliações"
    assert parada.url.endswith("#avaliacoes-paradas")


# --- por responsabilidade --------------------------------------------------------------------


def test_as_responsabilidades_separam_os_quatro_niveis(client, p1):
    """FR-15322: e quem não pode mudar lê quem pode."""
    identificar(client, "maria", [])
    pagina = client.get(url(p1["processo"], ver="responsabilidades"))
    titulos = [n["titulo"] for n in pagina.context["niveis"]]
    assert titulos[0] == "Do Processo" and titulos[-1] == "Da unidade" and len(titulos) == 4
    tela = texto(pagina)
    assert "Presidência maria" in tela and "Prova didática joao" in tela
    assert "Publicação de resultados" in tela and "administração de acessos" in tela


def test_a_formalizacao_so_se_designa_por_quem_pode(client, p1):
    """A gestora não designa, e a página não lhe oferece o botão."""
    destino = reverse("interface:formalizacao-definicao", args=[p1["edital"].id])
    identificar(client, "carlos", ["gestor"])
    da_gestora = client.get(url(p1["processo"], ver="responsabilidades")).content.decode()
    assert destino not in da_gestora
    identificar(client, "maria", [])
    assert destino in client.get(url(p1["processo"], ver="responsabilidades")).content.decode()


# --- reaproveitar ----------------------------------------------------------------------------


@pytest.fixture
def processo_b(api_client, manager_headers, processo_a):
    """Outro Processo da unidade, com as mesmas Etapas de nome."""
    return publicar_processo_com_etapas(
        api_client,
        {**manager_headers, "HTTP_IDEMPOTENCY_KEY": "reaproveitar-250-0001"},
        {
            "institutionalCode": "PS-2026-002",
            "title": "Segundo Processo",
            "firstEdital": {
                "number": "2",
                "year": 2026,
                "contactEmail": "selecao@exemplo.test",
                "title": "Segundo Edital",
            },
        },
        seed=2,
    ).processo


@pytest.fixture
def equipe_de_a(gestor, processo_a, edital_a, etapa_a1):
    ana, bia = ana_e_bia()
    membros = constituir(
        gestor, processo_a, [(ana.username, Funcao.PRESIDENTE), (bia.username, Funcao.MEMBRO)]
    )
    alocar_em(gestor, processo_a, membros[bia.username], edital_a, etapa_a1)
    return membros


def test_reaproveitar_mostra_e_so_traz_o_que_existe_aqui(
    carlos, equipe_de_a, processo_a, processo_b
):
    """FR-15324 e FR-15325: a presidência não vem marcada, e a Etapa casa pelo nome."""
    assert "Rever a equipe" in texto(carlos.get(url(processo_b, painel="reaproveitar")))
    pagina = carlos.get(url(processo_b, painel="reaproveitar", de=processo_a.id))
    corpo = pagina.content.decode()
    assert "Ana Costa" in corpo and "Bia Reis" in corpo
    assert "checked" not in re.search(r'<input type="radio" name="preside"[^>]*>', corpo).group()
    assert "Não vêm avaliações" in corpo and not ativos(processo_b)
    pessoas = {p["membro"].nome: p for p in pagina.context["p"]["pessoas"]}
    ana, bia = pessoas["Ana Costa"], pessoas["Bia Reis"]

    enviar(
        carlos,
        processo_b,
        acao="reaproveitar",
        passo="confirmar",
        de=str(processo_a.id),
        traz=[str(ana["membro"].id), str(bia["membro"].id)],
        preside=str(ana["membro"].id),
        funcao=[f"{bia['membro'].id}:{e['nome']}" for e in bia["etapas"]],
    )
    assert ativos(processo_b) == {
        ana["membro"].identity_subject: "PRESIDENTE",
        bia["membro"].identity_subject: "MEMBRO",
    }
    trazidas = AlocacaoEtapa.objects.filter(ativo=True, membro__processo=processo_b)
    assert trazidas.count() == sum(len(e["chaves"]) for e in bia["etapas"])
    assert ativos(processo_a) != {}, "a origem não muda"


def test_quem_foi_suspenso_no_meio_nao_vem(carlos, equipe_de_a, processo_a, processo_b):
    """FR-15325: vale a situação da confirmação, e não a da tela."""
    [bia] = [m for m in equipe_de_a.values() if m.funcao == Funcao.MEMBRO]
    from django.contrib.auth import get_user_model

    SuspensaoNaUnidade.objects.create(
        pessoa=get_user_model().objects.get(username=bia.identity_subject),
        escopo=processo_b.institution_scope,
        suspensa_em=timezone.now(),
        suspensa_por="teste",
        motivo="m",
    )
    resposta = enviar(
        carlos,
        processo_b,
        acao="reaproveitar",
        passo="confirmar",
        de=str(processo_a.id),
        traz=str(bia.id),
    )
    assert "Escolha ao menos uma pessoa" in texto(resposta) and ativos(processo_b) == {}


def test_quem_so_preside_nao_ve_os_outros_processos(
    client, gestor, equipe_de_a, processo_a, processo_b, seletor_ligado
):
    constituir(gestor, processo_b, [("maria", Funcao.PRESIDENTE)], prefixo="b-reaproveitar-01")
    identificar(client, "maria", [])
    pagina = client.get(url(processo_b, painel="reaproveitar", de=processo_a.id))
    assert pagina.context["p"]["origens"] == [] and "Ana Costa" not in texto(pagina)


# --- o custo ---------------------------------------------------------------------------------


def test_a_leitura_nao_cresce_com_a_equipe(client, gestor, p1):
    """SC-8403."""
    from django.db import connection

    identificar(client, "maria", [])
    client.get(url(p1["processo"]))
    with CaptureQueriesContext(connection) as poucas:
        client.get(url(p1["processo"]))
    for i in range(3):
        novos = constituir(
            gestor,
            p1["processo"],
            [(f"pessoa.{i}{j}", Funcao.MEMBRO) for j in range(5)],
            prefixo=f"cresce-250-{i}-0000",
        )
        for j, membro in enumerate(novos.values()):
            alocar_em(
                gestor, p1["processo"], membro, p1["edital"], p1["etapa"], chave=f"cr-{i}-{j}"
            )
    with CaptureQueriesContext(connection) as muitas:
        client.get(url(p1["processo"]))
    assert len(muitas) <= len(poucas) + 1


# --- quem já estava --------------------------------------------------------------------------


def test_quem_assume_pode_ja_atuar_na_etapa_e_ja_presidir(client, gestor, p1):
    """O caso comum: a colega da mesma Etapa assume, e a presidência já era dela também."""
    rita = constituir(gestor, p1["processo"], [("rita", Funcao.PRESIDENTE)], prefixo="ja-250-000")[
        "rita"
    ]
    alocar_em(gestor, p1["processo"], rita, p1["edital"], p1["etapa"])
    identificar(client, "maria", [])
    assert _substituir(client, p1).status_code == 302
    assert Atribuicao.objects.filter(ativo=True, membro=rita).count() == 2
    resposta = enviar(
        client,
        p1["processo"],
        acao="substituir",
        passo="confirmar",
        membro_id=str(p1["membros"]["maria"].id),
        entra="rita",
        presidencia="1",
        destino="fica",
    )
    assert resposta.status_code == 302, texto(resposta)[:400]
    assert ativos(p1["processo"]) == {"rita": "PRESIDENTE", "maria": "MEMBRO"}


def test_adicionar_quem_ja_esta_na_equipe_so_acrescenta_as_etapas(client, gestor, p1):
    identificar(client, "maria", [])
    vigentes = [f"{p1['edital'].id}:{e}" for e in etapas_vigentes(p1["edital"])]
    resposta = enviar(
        client,
        p1["processo"],
        acao="adicionar",
        passo="confirmar",
        escolhida=["joao", "rita", "maria"],
        etapa=vigentes,
    )
    assert resposta.status_code == 302, texto(resposta)[:400]
    por_pessoa = AlocacaoEtapa.objects.filter(ativo=True).values_list(
        "membro__identity_subject", flat=True
    )
    # E quem já preside, colada na mesma lista, não vira avaliadora de tudo.
    assert sorted(por_pessoa) == ["joao"] * len(vigentes) + ["rita"] * len(vigentes)


def test_promover_quem_ja_preside_no_painel_de_adicionar(client, p1):
    identificar(client, "carlos", ["gestor"])
    resposta = enviar(
        client,
        p1["processo"],
        acao="adicionar",
        passo="confirmar",
        escolhida=["maria", "rita"],
        preside="maria",
    )
    assert resposta.status_code == 302, texto(resposta)[:400]
    assert ativos(p1["processo"]) == {"maria": "PRESIDENTE", "joao": "MEMBRO", "rita": "MEMBRO"}


# --- os achados da revisão de código -----------------------------------------------------------


def test_substituir_uma_das_presidencias_nao_mexe_na_outra(client, gestor, p1):
    constituir(gestor, p1["processo"], [("paula", Funcao.PRESIDENTE)], prefixo="co-250-0000")
    identificar(client, "carlos", ["gestor"])
    enviar(
        client,
        p1["processo"],
        acao="substituir",
        passo="confirmar",
        membro_id=str(p1["membros"]["maria"].id),
        entra="rita",
        presidencia="1",
        destino="fica",
    )
    assert ativos(p1["processo"]) == {
        "maria": "MEMBRO",
        "joao": "MEMBRO",
        "paula": "PRESIDENTE",
        "rita": "PRESIDENTE",
    }


@pytest.mark.parametrize("destino", ["sai", "fica"])
def test_quem_so_preside_passa_tudo_a_outra_pessoa(client, gestor, p1, destino):
    """Rebaixada no começo, ela perdia a base no meio do próprio ato."""
    maria = p1["membros"]["maria"]
    alocar_em(gestor, p1["processo"], maria, p1["edital"], p1["etapa"])
    identificar(client, "maria", [])
    resposta = enviar(
        client,
        p1["processo"],
        acao="substituir",
        passo="confirmar",
        membro_id=str(maria.id),
        entra="rita",
        presidencia="1",
        alocacao=_alocacao(maria),
        destino=destino,
    )
    assert resposta.status_code == 302
    assert "Você não conduz mais aquele Processo." in texto(client.get(resposta.url))
    esperado = {"rita": "PRESIDENTE", "joao": "MEMBRO"}
    assert ativos(p1["processo"]) == esperado | ({"maria": "MEMBRO"} if destino == "fica" else {})


def test_duas_presidencias_passam_o_cargo_por_uma_delas(client, gestor, p1):
    constituir(gestor, p1["processo"], [("paula", Funcao.PRESIDENTE)], prefixo="duas-250-000")
    identificar(client, "maria", [])
    resposta = enviar(
        client,
        p1["processo"],
        acao="presidencia",
        membro_id=str(p1["membros"]["joao"].id),
        atual="membro",
    )
    assert resposta.status_code == 302
    assert ativos(p1["processo"]) == {"maria": "MEMBRO", "paula": "MEMBRO", "joao": "PRESIDENTE"}


def test_uma_das_presidencias_volta_a_ser_membro_e_a_ultima_nao(client, gestor, p1):
    paula = constituir(gestor, p1["processo"], [("paula", Funcao.PRESIDENTE)], prefixo="dx-250-00")[
        "paula"
    ]
    identificar(client, "carlos", ["gestor"])
    painel = client.get(url(p1["processo"], pessoa=paula.id))
    assert "Deixar a presidência" in texto(painel)
    enviar(client, p1["processo"], acao="deixar_presidencia", membro_id=str(paula.id))
    assert ativos(p1["processo"])["paula"] == "MEMBRO"

    maria = str(p1["membros"]["maria"].id)
    assert "É a única presidência" in texto(client.get(url(p1["processo"], pessoa=maria)))
    recusa = enviar(client, p1["processo"], acao="deixar_presidencia", membro_id=maria)
    assert "É a única presidência" in texto(recusa)
    assert ativos(p1["processo"])["maria"] == "PRESIDENTE"


def test_a_inscricao_que_nao_espera_mais_nao_trava_a_troca(client, p1):
    """Cancelada depois de distribuída: a distribuição recusaria o pedido inteiro por ela."""
    from processo_seletivo.inscricoes.models import Inscricao
    from tests.fixtures.comissao import sem_imutabilidade_da_enviada

    cancelada, outra = p1["inscricoes"][:2]
    with sem_imutabilidade_da_enviada():
        Inscricao.objects.filter(pk=cancelada.pk).update(status=Inscricao.Status.CANCELADA)
    identificar(client, "maria", [])
    painel = texto(_substituir(client, p1, passo="atualizar"))
    assert "1 avaliação pendente passa a rita" in painel
    resposta = _substituir(client, p1)
    assert "1 avaliação pendente passou a rita." in texto(client.get(resposta.url))
    assert [a.inscricao_id for a in Atribuicao.objects.filter(ativo=True)] == [outra.id]


def test_a_previa_diz_o_que_a_regra_vai_recusar(client, p1):
    Impedimento.objects.create(
        inscricao=p1["inscricoes"][0],
        identity_subject="rita",
        motivo="Parentesco.",
        criado_em=timezone.now(),
        criado_por="teste",
    )
    identificar(client, "maria", [])
    painel = texto(_substituir(client, p1, passo="atualizar"))
    assert "1 avaliação pendente passa a rita" in painel
    assert "1 avaliação pendente fica sem avaliador : rita já avalia essa inscrição" in painel


def test_a_conferencia_sai_de_quem_a_passou_a_quem_ja_conferia(client, gestor, p1):
    rita = constituir(gestor, p1["processo"], [("rita", Funcao.MEMBRO)], prefixo="conf-250-000")[
        "rita"
    ]
    joao = p1["membros"]["joao"]
    dele, _ = [
        AlocacaoAConferencia.objects.create(
            membro=membro,
            edital=p1["edital"],
            criado_em=timezone.now(),
            criado_por="teste",
            unidade_de_atuacao="cefor",
        )
        for membro in (joao, rita)
    ]
    identificar(client, "maria", [])
    enviar(
        client,
        p1["processo"],
        acao="substituir",
        passo="confirmar",
        membro_id=str(joao.id),
        entra="rita",
        conferencia=str(dele.id),
        destino="fica",
    )
    ativas = AlocacaoAConferencia.objects.filter(ativo=True)
    assert [a.membro_id for a in ativas] == [rita.id]


def test_no_edital_sem_etapas_a_conferencia_se_salva(
    carlos, processo_a, edital_a, comissao_de_a, pede_documento, monkeypatch
):
    from processo_seletivo.comissoes.application import selectors

    com_documento = selectors.conteudo_vigente
    monkeypatch.setattr(
        selectors, "conteudo_vigente", lambda e, **q: {**com_documento(e, **q), "stages": []}
    )
    joao = comissao_de_a["joao"]
    assert "Salvar alterações" in texto(carlos.get(url(processo_a)))
    resposta = enviar(
        carlos,
        processo_a,
        acao="distribuir",
        escopo_membro=[str(joao.id)],
        escopo_conferencia=str(edital_a.id),
        confere_no_escopo=str(joao.id),
        confere=str(joao.id),
    )
    assert resposta.status_code == 302
    assert AlocacaoAConferencia.objects.get(ativo=True).membro_id == joao.id


def test_a_recusa_com_htmx_devolve_so_o_painel(carlos, processo_a, edital_a, etapa_a1):
    """A página inteira entraria dentro do painel."""
    resposta = enviar(
        carlos,
        processo_a,
        htmx=True,
        acao="adicionar",
        passo="confirmar",
        escolhida="joao.silva",
        etapa=f"{edital_a.id}:{etapa_a1}",
    )
    corpo = resposta.content.decode()
    assert resposta.status_code == 200 and "<html" not in corpo and "<h1>" not in corpo
    assert corpo.lstrip().startswith('<section id="painel-da-equipe"')
    assert "Não foi possível concluir" in corpo and "presidente" in corpo
    assert 'value="joao.silva,"' in corpo, "e o que foi escolhido continua lá"


@pytest.mark.parametrize("acao", ["remover", "substituir"])
def test_o_segundo_clique_nao_vira_pagina_nao_encontrada(client, p1, acao):
    identificar(client, "maria", [])
    dados = {"acao": acao, "membro_id": str(p1["membros"]["joao"].id), "entra": "rita"}
    dados |= {"confirmado": "1", "passo": "confirmar", "chave_idempotencia": uuid4().hex}
    for _ in range(2):
        resposta = enviar(client, p1["processo"], **dados)
        assert resposta.status_code == 302
    assert "joao não está mais na equipe." in texto(client.get(resposta.url))


def test_varios_emails_na_mesma_linha_sao_varias_pessoas(carlos, processo_a):
    """Como o programa de correio copia: os outros viravam o nome da primeira."""
    ana, bia = ana_e_bia()
    corpo = enviar(
        carlos,
        processo_a,
        acao="adicionar",
        passo="colar",
        colada="Ana Costa <ana.costa@ifes.edu.br>; bia.reis@ifes.edu.br, joao@ifes.edu.br",
    ).content.decode()
    escolhidas = [html.unescape(v) for v in re.findall(r'name="escolhida" value="([^"]*)"', corpo)]
    assert escolhidas == [
        f"{ana.username},Ana Costa",
        f"{bia.username},Bia Reis",
        "joao@ifes.edu.br,",
    ]


def test_o_centro_leva_a_tabela_do_edital_dele(client, gestor, p1):
    AlocacaoEtapa.objects.update(ativo=False, inativado_em=timezone.now(), inativado_por="teste")
    Atribuicao.objects.update(ativo=False, inativado_em=timezone.now(), inativado_por="teste")
    identificar(client, "maria", [])
    centro = client.get(reverse("interface:detalhe", args=[p1["edital"].id])).content.decode()
    assert "Designar avaliadores" in centro
    assert url(p1["processo"], edital=p1["edital"].id) in centro


def test_o_painel_mostra_as_opcoes_e_abre_so_a_escolhida(client, p1):
    """Quem quer remover não atravessa o formulário de substituir."""
    identificar(client, "maria", [])
    joao = p1["membros"]["joao"]
    fechado = client.get(url(p1["processo"], pessoa=joao.id)).content.decode()
    assert '<details class="equipe-opcao"><summary><span>Substituir' in fechado
    assert "Alterar a presidência" in fechado and "Remover da equipe" in fechado
    aberto = client.get(url(p1["processo"], pessoa=joao.id, ato="substituir")).content.decode()
    assert '<details class="equipe-opcao" open>' in aberto
    # No meio da escolha, o painel que volta continua aberto.
    assert (
        '<details class="equipe-opcao" open>'
        in _substituir(client, p1, passo="atualizar").content.decode()
    )


def test_a_conferencia_aparece_uma_vez_nas_responsabilidades(
    carlos, processo_a, edital_a, comissao_de_a, monkeypatch
):
    from processo_seletivo.editais.domain.documentos import NA_CONVOCACAO
    from processo_seletivo.interface import views_da_equipe

    real = views_da_equipe.effective_version

    class Versao:
        def __init__(self, conteudo):
            self.content = conteudo

    def com_documento(**quando):
        pedido = [{"id": str(uuid4()), "title": "Certidão", "moment": NA_CONVOCACAO}]
        return Versao({**real(**quando).content, "documentRequirements": pedido})

    monkeypatch.setattr(views_da_equipe, "effective_version", com_documento)
    tela = texto(carlos.get(url(processo_a, ver="responsabilidades")))
    assert tela.count("Conferência dos documentos da convocação") == 1
    assert "A presidência sempre confere." in tela and "Designar para a conferência" in tela
