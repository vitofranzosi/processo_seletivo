"""A tela da distribuição diz em que pé a Etapa está, e o mesmo que o Centro diz (293).

**O que se prova primeiro é a igualdade**: a situação e as ações da tela saem da derivação do
Centro, e a cada momento da Etapa as duas listas são a mesma (FR-20000, SC-12900). Depois, o que a
tela não oferece — o que o comando recusaria — e o que ela não pode perder.
"""

import re
from urllib.parse import urlencode

import pytest
from django.urls import reverse

from processo_seletivo.avaliacoes.application.selectors import carga_por_avaliador
from processo_seletivo.avaliacoes.models import Atribuicao
from processo_seletivo.comissoes.application.alocacao import remover_alocacao
from processo_seletivo.comissoes.domain.etapas import conteudo_vigente, etapa_vigente
from processo_seletivo.comissoes.models import AlocacaoEtapa
from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import etapa_explicada
from processo_seletivo.interface import providencias as prov
from processo_seletivo.recursos.application.julgar import julgar
from processo_seletivo.resultados.application.consolidacao import consolidar
from processo_seletivo.resultados.application.prontidao import panorama_da_etapa
from processo_seletivo.shared.texto import dobrar
from tests.conftest import ator_institucional
from tests.fixtures.agenda_da_etapa import eliminar_na_primeira
from tests.fixtures.andamento import certame_p1
from tests.fixtures.avaliacoes_com_agenda import agenda, comissao
from tests.fixtures.comissao import alocar_em, constituir, inscrever
from tests.fixtures.corte import rascunho
from tests.fixtures.deliberacao import (
    PARECERISTAS,
    concluir_pareceres,
    distribuir_na_hetero,
    montar_colegiada,
)
from tests.fixtures.edital import corte_que_nao_governa
from tests.fixtures.mesa import concluir_como, distribuir_para, montar_banca
from tests.fixtures.publicacao import publish_original
from tests.fixtures.recursos_us4 import cenario_julgavel, julgador
from tests.fixtures.resultado import montar_tres_etapas
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def p1(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    """Três inscrições, duas com o joao, nenhuma concluída; maria preside."""
    return certame_p1(gestor, api_client, manager_headers, process_payload)


@pytest.fixture
def vazio(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    return certame_p1(gestor, api_client, manager_headers, process_payload, distribuidas=0)


def url(cenario, consulta=""):
    return (
        reverse("interface:distribuicao", args=[cenario["edital"].id, cenario["etapa"]]) + consulta
    )


def abrir(client, cenario, consulta="", quem="maria", papeis=()):
    identificar(client, quem, list(papeis))
    resposta = client.get(url(cenario, consulta))
    assert resposta.status_code == 200
    confere_com_o_centro(cenario, ator_institucional(quem, *papeis), resposta.context["situacao"])
    return resposta.content.decode(), resposta.context


def texto(corpo):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", corpo))


def confere_com_o_centro(cenario, ator, situacao):
    """A mesma lista de atos, na ordem do Centro, e a ação destacada é a primeira (SC-12900)."""
    from processo_seletivo.avaliacoes.application.selectors import resumo_da_etapa

    edital, eid = cenario["edital"], str(cenario["etapa"])
    edital.refresh_from_db()
    conteudo = conteudo_vigente(edital)
    etapa = etapa_vigente(edital, cenario["etapa"])
    panorama = panorama_da_etapa(
        edital=edital, etapa=etapa, conteudo=conteudo, exigir_periodo=False
    )
    carga = carga_por_avaliador(
        edital=edital, etapa_id=cenario["etapa"], participantes=panorama["participantes"]
    )
    minhas = [x["pendentes"] for x in carga if x["membro"].identity_subject == ator.subject]
    _, da_tela, _ = a.da_etapa(
        edital,
        ator,
        cenario["etapa"],
        conteudo=conteudo,
        panorama=panorama,
        resumo=resumo_da_etapa(edital=edital, etapa=etapa, panorama=panorama),
        minhas=sum(minhas),
    )
    do_centro = [p for p in a.do_edital(edital, ator).providencias if p.chave[:2] == ("etapa", eid)]

    def dito(lista):
        return [(p.ato, p.situacao, p.url, p.sua) for p in prov.ordenar(prov.agrupar(lista))]

    assert dito(da_tela) == dito(do_centro)
    com_destino = [p for p in prov.ordenar(prov.agrupar(do_centro)) if p.url]
    if com_destino and edital.processo.status not in ("ENCERRADO", "CANCELADO"):
        primeira, acao = com_destino[0], situacao.acao
        formas = {"Distribuir ": "distribuir", "Consolidar ": "consolidar"}
        forma = next((f for k, f in formas.items() if primeira.ato.startswith(k)), "")
        assert acao.forma == forma
        assert forma or acao.rotulo == primeira.nome


def consolidar_todas(cenario, inscricoes, chave="consolida"):
    consolidar(
        actor=ator_institucional("maria"),
        processo_id=cenario["processo"].id,
        edital_id=cenario["edital"].id,
        etapa_id=cenario["etapa"],
        inscricao_ids=[i.id for i in inscricoes],
        idempotency_key=chave,
        correlation_id="teste",
    )


# --- cada momento da Etapa (User Story 1) --------------------------------------------------------


def test_ninguem_designado_a_acao_e_designar(client, gestor, vazio):
    """O único caminho estava no meio da página, e o botão verde só levava a uma recusa."""
    alocacao = AlocacaoEtapa.objects.get(edital=vazio["edital"], etapa_id=vazio["etapa"])
    remover_alocacao(
        actor=gestor,
        processo_id=vazio["processo"].id,
        alocacao_id=alocacao.id,
        idempotency_key="sem-ninguem",
        correlation_id="teste",
    )

    corpo, contexto = abrir(client, vazio)

    assert contexto["situacao"].acao.rotulo == "Designar avaliadores"
    assert "ninguém da comissão está alocado à Etapa" in contexto["situacao"].frase
    assert 'value="propor"' not in corpo and 'value="distribuir"' not in corpo


def test_nada_distribuido_a_acao_e_distribuir(client, vazio):
    corpo, contexto = abrir(client, vazio)

    assert contexto["situacao"].frase == "Falta distribuir as 3 inscrições."
    assert contexto["situacao"].acao.rotulo == "Conferir a distribuição das 3"
    assert corpo.count('value="propor"') == 1
    # Antes da primeira distribuição, números e tabela seriam uma coluna de zeros.
    assert "Em ordem do que falta" not in corpo and "das avaliações concluídas" not in corpo


def test_parte_distribuida_diz_quantas_faltam(client, p1):
    _, contexto = abrir(client, p1)

    assert contexto["situacao"].frase == "Falta distribuir 1 das 3 inscrições."
    assert contexto["situacao"].acao.rotulo == "Conferir a distribuição da inscrição"


def test_tudo_distribuido_nada_depende_de_quem_preside(client, gestor, p1):
    """O botão de distribuir propunha "0 atribuições em 0 inscrições"."""
    distribuir_para(p1, gestor, ["joao"], p1["inscricoes"][2:], chave="resto")

    corpo, contexto = abrir(client, p1)

    assert contexto["situacao"].frase == "3 inscrições em avaliação. Nada depende de você agora."
    assert contexto["situacao"].acao is None and not contexto["situacao"].tambem
    assert 'value="propor"' not in corpo
    assert 'name="alcance" value="prontas"' not in corpo


def test_parte_avaliada_consolida_as_prontas_e_segue_distribuindo(client, p1):
    """FR-20002, FR-20010: o primeiro ato do Centro em destaque, e o outro ao alcance."""
    concluir_como(p1, "joao", p1["inscricoes"][0])

    corpo, contexto = abrir(client, p1)

    assert contexto["situacao"].acao.forma == "distribuir"
    assert [x.rotulo for x in contexto["situacao"].tambem] == [
        "Conferir e consolidar a inscrição pronta"
    ]
    assert corpo.count('name="alcance" value="prontas"') == 1
    assert contexto["numeros"] == {
        "total": 3,
        "avaliadas": 1,
        "pendentes": 2,
        "sem_avaliacao": 0,
        "parte": 33,
    }


def test_tudo_avaliado_falta_consolidar(client, gestor, p1):
    distribuir_para(p1, gestor, ["joao"], p1["inscricoes"][2:], chave="resto")
    for inscricao in p1["inscricoes"]:
        concluir_como(p1, "joao", inscricao)

    corpo, contexto = abrir(client, p1)

    assert contexto["situacao"].frase == (
        "As 3 inscrições foram avaliadas. Falta consolidar os resultados."
    )
    # A explicação continua ao lado do botão, e a marca o descreve (030, FR-422; 081, FR-1827).
    assert corpo.index("<dfn>Consolidar</dfn>") < corpo.index("Conferir e consolidar as 3</button>")
    assert 'aria-describedby="consolidar-prontas-irreversivel"' in corpo


def test_concluida_mostra_o_proximo_passo_do_edital(client, gestor, p1):
    distribuir_para(p1, gestor, ["joao"], p1["inscricoes"][2:], chave="resto")
    for inscricao in p1["inscricoes"]:
        concluir_como(p1, "joao", inscricao)
    consolidar_todas(p1, p1["inscricoes"])

    corpo, contexto = abrir(client, p1)

    assert contexto["situacao"].frase == "Etapa concluída: 3 de 3 com resultado."
    assert "Em seguida, neste Edital:" in corpo
    assert 'value="propor"' not in corpo and "Consolidar as selecionadas" not in corpo


def test_processo_encerrado_e_so_para_consulta(client, p1):
    """A tela não dizia uma palavra, e oferecia quatro botões que o GPS recusa (FR-20001)."""
    concluir_como(p1, "joao", p1["inscricoes"][0])
    type(p1["processo"]).objects.filter(pk=p1["processo"].pk).update(status="ENCERRADO")

    corpo, contexto = abrir(client, p1)

    assert contexto["situacao"].so_consulta
    assert contexto["situacao"].frase == "Processo encerrado. Esta tela é só para consulta."
    conteudo = corpo[corpo.index("<h1>") :]
    assert '<form method="post"' not in conteudo
    assert "Resultados</a>" in conteudo and "Trilha</a>" in conteudo
    consulta = reverse("interface:impedimentos", args=[p1["edital"].id, p1["etapa"]])
    assert consulta in conteudo
    for ato in ("registrar-ocorrencia", "agenda-configurar"):
        destino = reverse(f"interface:{ato}", args=[p1["edital"].id, p1["etapa"]])
        assert destino not in conteudo, ato


def test_quem_preside_e_avalia_le_o_que_espera_por_ela(client, gestor, p1):
    """ "Nada depende de você" seria falso para quem tem inscrição na própria Mesa."""
    maria = p1["membros"]["maria"]
    alocar_em(gestor, p1["processo"], maria, p1["edital"], p1["etapa"], chave="maria-avalia")
    distribuir_para(
        {**p1, "membros": {"maria": maria}}, gestor, ["maria"], p1["inscricoes"][2:], chave="dela"
    )

    _, contexto = abrir(client, p1)

    assert contexto["situacao"].frase == "1 avaliação espera por você."
    assert contexto["situacao"].acao.rotulo == "Avaliar 1 inscrição"
    assert "/minhas-etapas/" in contexto["situacao"].acao.url


def test_de_quem_saiu_as_paradas_vem_com_o_gesto(client, gestor, p1):
    """FR-20011: "0 sem avaliador suficiente" no alto, e duas que ninguém podia concluir."""
    alocacao = AlocacaoEtapa.objects.get(edital=p1["edital"], etapa_id=p1["etapa"])
    alocar_em(
        gestor, p1["processo"], p1["membros"]["maria"], p1["edital"], p1["etapa"], chave="fica"
    )
    distribuir_para(p1, gestor, ["maria"], p1["inscricoes"][2:], chave="resto")
    remover_alocacao(
        actor=gestor,
        processo_id=p1["processo"].id,
        alocacao_id=alocacao.id,
        idempotency_key="joao-saiu",
        correlation_id="teste",
    )

    corpo, contexto = abrir(client, p1)

    assert contexto["situacao"].frase == "2 inscrições estão com quem saiu desta Etapa."
    assert contexto["situacao"].acao.url.endswith("#avaliacoes-paradas")
    assert "Retirar as avaliações para distribuir de novo" in corpo


# --- quem avalia e a lista (User Stories 2 e 3) --------------------------------------------------


@pytest.fixture
def banca(gestor, api_client, manager_headers, seletor_ligado):
    """Duas avaliações por inscrição: a pendente pode estar com a outra pessoa."""
    cenario = montar_banca(gestor, api_client, manager_headers, seed=31, codigo="H31")
    cenario["inscricoes"] = inscrever(cenario["edital"], 4, primeiro=3100)
    distribuir_para(cenario, gestor, ["joao", "ana"], cenario["inscricoes"])
    for inscricao in cenario["inscricoes"][:3]:
        concluir_como(cenario, "ana", inscricao)
    concluir_como(cenario, "joao", cenario["inscricoes"][3])
    return cenario


def abrir_banca(client, banca, consulta=""):
    identificar(client, "maria", [])
    resposta = client.get(url(banca, consulta))
    return resposta.content.decode(), resposta.context


def test_quem_tem_mais_a_concluir_vem_primeiro(client, banca):
    _, contexto = abrir_banca(client, banca)

    assert [(x["nome"], x["pendentes"], x["parte"]) for x in contexto["carga"]] == [
        ("joao", 3, 25),
        ("ana", 1, 75),
    ]
    # Quem escolhe alguém procura pelo nome.
    assert [x["nome"] for x in contexto["por_nome"]] == ["ana", "joao"]


@pytest.mark.parametrize("quem", ["joao", "ana"])
def test_o_numero_pendente_abre_exatamente_as_dele(client, banca, quem):
    """FR-20005: com duas avaliações, "pendente" da inscrição não é "pendente" da pessoa."""
    corpo, contexto = abrir_banca(client, banca)
    linha = next(x for x in contexto["carga"] if x["nome"] == quem)
    caminho = re.search(rf'href="(\?avaliador={quem}&amp;pendentes=1)#inscricoes"', corpo).group(1)

    _, lista = abrir_banca(client, banca, caminho.replace("&amp;", "&"))

    esperadas = set(
        Atribuicao.objects.filter(membro__identity_subject=quem, ativo=True)
        .exclude(avaliacao__estado="CONCLUIDA")
        .values_list("inscricao_id", flat=True)
    )
    assert {x["inscricao"].id for x in lista["linhas"]} == esperadas
    assert lista["pagina"].paginator.count == linha["pendentes"]
    assert lista["lista_aberta"]


def test_a_parte_concluida_conta_avaliacoes_e_nao_inscricoes(client, banca):
    """Nenhuma inscrição tem as duas, e metade das avaliações já foi feita."""
    _, contexto = abrir_banca(client, banca)

    assert contexto["numeros"]["avaliadas"] == 0
    assert contexto["numeros"]["pendentes"] == 4
    assert contexto["numeros"]["parte"] == 50


def test_a_carga_sem_participantes_nao_consulta_a_mais(banca, django_assert_num_queries):
    """Impedimentos lê a mesma carga, e não paga a conta da Mesa."""
    with django_assert_num_queries(3):
        linhas = carga_por_avaliador(edital=banca["edital"], etapa_id=banca["etapa"])
    assert {x["membro"].identity_subject: x["pendentes"] for x in linhas} == {"joao": 3, "ana": 1}


def test_a_busca_acha_por_nome_ou_protocolo_sem_acento_nem_caixa(client, banca):
    """FR-20006: achar a 412ª inscrição abria dezesseis páginas."""
    um = banca["inscricoes"][1]
    nome = um.nome

    def achadas(procura):
        _, contexto = abrir_banca(client, banca, "?" + urlencode({"q": procura}))
        return {x["inscricao"].id for x in contexto["linhas"]}

    todas = {i.id for i in banca["inscricoes"]}
    assert um.id in achadas(nome.upper()) and um.id in achadas(dobrar(nome)[2:])
    assert achadas(f" {um.protocolo[-6:].lower()} ") == {um.id}
    assert achadas("ins-") == todas == achadas("Cândidáta")
    assert achadas("ninguém com este nome") == set()


def test_o_filtro_mostra_so_os_grupos_que_existem(client, banca):
    """FR-20003: dez contagens, quase todas zero. Os endereços antigos continuam valendo."""
    _, contexto = abrir_banca(client, banca)
    assert [rotulo for _, rotulo, *_ in contexto["grupos"]] == ["Ainda não consolidáveis"]

    for antigo, novo in (
        ("?prontidao=nao-consolidavel", "?mostrar=prontidao:nao-consolidavel"),
        ("?cobertura=sem_nenhum", "?mostrar=cobertura:sem_nenhum"),
        ("?cobertura=completa", "?mostrar=cobertura:completa"),
    ):
        _, pelo_antigo = abrir_banca(client, banca, antigo)
        _, pelo_novo = abrir_banca(client, banca, novo)
        ids = [[x["inscricao"].id for x in c["linhas"]] for c in (pelo_antigo, pelo_novo)]
        assert ids[0] == ids[1], antigo
        [escolhido] = [g for g in pelo_antigo["grupos"] if g[3]]
        assert escolhido[2] == pelo_antigo["pagina"].paginator.count, antigo


def test_a_pagina_seguinte_leva_a_pergunta_inteira(client, gestor, banca):
    inscrever(banca["edital"], 30, primeiro=3200)

    corpo, _ = abrir_banca(client, banca, "?q=ins&mostrar=cobertura:carente&pagina=1")

    seguinte = re.search(r'href="(\?pagina=2[^"#]*)', corpo).group(1)
    assert "q=ins" in seguinte and "mostrar=cobertura%3Acarente" in seguinte
    assert seguinte.count("pagina=") == 1


def test_a_lista_vem_recolhida_e_abre_para_quem_pergunta(client, banca):
    """FR-20008."""
    fechada, _ = abrir_banca(client, banca)
    aberta, _ = abrir_banca(client, banca, "?pagina=1")

    assert '<details class="outra-coisa lista-da-etapa" id="lista-da-etapa">' in fechada
    assert '<details class="outra-coisa lista-da-etapa" id="lista-da-etapa" open>' in aberta


def test_os_outros_lugares_da_etapa_continuam_ao_alcance(client, p1):
    """FR-20009 (079, FR-1785, revista)."""
    corpo, _ = abrir(client, p1)

    for rota in (
        "registrar-ocorrencia",
        "impedimentos",
        "resultados-da-etapa",
        "conclusoes-preservadas",
        "trilha-da-avaliacao",
        "agenda-configurar",
    ):
        assert reverse(f"interface:{rota}", args=[p1["edital"].id, p1["etapa"]]) in corpo, rota


# --- os envios não mudaram (FR-20030) ------------------------------------------------------------


def test_propor_e_confirmar_pela_tela_grava_o_que_o_comando_grava(client, gestor, vazio):
    """Os campos que a tela envia, e o resultado do comando com as mesmas escolhas (SC-12905)."""
    from processo_seletivo.avaliacoes.application.distribuicao import propor_rodizio

    maria = vazio["membros"]["maria"]
    alocar_em(gestor, vazio["processo"], maria, vazio["edital"], vazio["etapa"], chave="duas")
    membros = [str(vazio["membros"][n].id) for n in ("joao", "maria")]
    esperada = propor_rodizio(
        actor=ator_institucional("maria"),
        processo=vazio["processo"],
        edital_id=vazio["edital"].id,
        etapa_id=vazio["etapa"],
        membro_ids=membros,
    )
    identificar(client, "maria", [])

    proposta = client.post(url(vazio), {"acao": "propor", "membro_id": membros}).content.decode()

    assinatura = re.search(r'name="assinatura" value="([^"]+)"', proposta).group(1)
    assert assinatura == esperada["assinatura"]
    assert not Atribuicao.objects.exists(), "propor não grava"
    client.post(
        url(vazio),
        {"acao": "confirmar_rodizio", "membro_id": membros, "assinatura": assinatura},
    )
    gravadas = {
        x["membro"].identity_subject: x["atribuidas"]
        for x in carga_por_avaliador(edital=vazio["edital"], etapa_id=vazio["etapa"])
    }
    assert gravadas == {x["membro"].identity_subject: x["depois"] for x in esperada["por_pessoa"]}


def test_abrir_a_tela_nao_deriva_o_centro_inteiro(client, p1, monkeypatch):
    """FR-20012: só a Etapa concluída lê o próximo passo do Edital."""
    identificar(client, "maria", [])
    monkeypatch.setattr(a, "do_edital", lambda *_, **__: pytest.fail("derivou o Edital inteiro"))

    assert client.get(url(p1)).status_code == 200


# --- as Etapas de outra forma (Edge Cases) -------------------------------------------------------


def lida(client, cenario, etapa, quem="maria", papeis=()):
    """A tela e a igualdade com o Centro, para a Etapa de que algum ato depende."""
    cenario = {**cenario, "etapa": etapa}
    identificar(client, quem, list(papeis))
    resposta = client.get(url(cenario))
    assert resposta.status_code == 200
    if "Nenhum ato do GPS depende" not in resposta.content.decode():
        confere_com_o_centro(
            cenario, ator_institucional(quem, *papeis), resposta.context["situacao"]
        )
    return resposta.content.decode(), resposta.context


def test_com_varios_pareceres_a_tela_diz_quantos_sao(
    client, gestor, api_client, manager_headers, seletor_ligado
):
    """Três pareceres por inscrição: uma completa, uma com um, uma sem ninguém."""
    cenario = montar_colegiada(gestor, api_client, manager_headers, seed=2931)
    hetero, (uma, duas, _) = cenario["hetero"], cenario["inscricoes"]
    distribuir_na_hetero(cenario, gestor, [uma, duas], chave="duas-colegiada")
    concluir_pareceres(cenario, uma, dict.fromkeys(PARECERISTAS, "FAVORAVEL"))
    concluir_pareceres(cenario, duas, {PARECERISTAS[0]: "FAVORAVEL"})

    corpo, contexto = lida(client, cenario, hetero)

    situacao = contexto["situacao"]
    assert "Falta distribuir 1 das 3 inscrições." == situacao.frase
    assert "Cada inscrição recebe 3 avaliações." in situacao.complemento
    assert "Conferir e consolidar a inscrição pronta" in [x.rotulo for x in situacao.tambem]
    # Quatro dos nove pareceres, e uma só inscrição avaliada.
    assert (contexto["numeros"]["avaliadas"], contexto["numeros"]["parte"]) == (1, 44)
    assert "aguardando pareceres (2)" in corpo


def test_a_etapa_que_espera_a_anterior_nao_oferece_ato(
    client, gestor, api_client, manager_headers, seletor_ligado
):
    cenario = montar_tres_etapas(gestor, api_client, manager_headers, seed=2932, codigo="2932")
    inscricoes = inscrever(cenario["edital"], 2, primeiro=1)
    distribuir_para(cenario, gestor, ["joao"], inscricoes)
    concluir_como(cenario, "joao", inscricoes[0], pontuacao="40")
    consolidar_todas(cenario, inscricoes[:1])

    corpo, contexto = lida(client, cenario, cenario["segunda"])

    assert contexto["situacao"].frase == "1 inscrição aguarda o resultado da Etapa anterior."
    assert contexto["situacao"].acao is None
    assert 'value="propor"' not in corpo and 'value="distribuir"' not in corpo
    assert "Aguardando a Etapa anterior (1)" in corpo and "Eliminadas antes (1)" in corpo


def test_a_ausencia_registrada_nao_conta_como_pendente(client, gestor, p1):
    """FR-20003: consolidada sem avaliação — e, sem avaliador, não é "falta distribuir"."""
    ausente = p1["inscricoes"][2]
    eliminar_na_primeira(gestor, p1["edital"], p1["etapa"], [ausente], chave="ausente-293")

    corpo, contexto = abrir(client, p1)

    numeros = contexto["numeros"]
    assert (numeros["total"], numeros["avaliadas"], numeros["pendentes"]) == (3, 0, 2)
    assert numeros["sem_avaliacao"] == 1 and "Com resultado, sem avaliação" in corpo
    assert contexto["situacao"].frase == "2 inscrições em avaliação. Nada depende de você agora."
    pendentes = client.get(url(p1, "?pendentes=1")).context["pagina"].paginator.count
    assert pendentes == numeros["pendentes"]


def test_a_reavaliacao_determinada_e_a_acao_e_mantem_a_selecao(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    """Distribuir a outra pessoa e consolidar uma a uma continuam pela seleção (FR-20001)."""
    peca = cenario_julgavel(
        gestor, api_client, manager_headers, process_payload, seed=293, codigo="0293"
    )
    cenario = peca["cenario"]
    julgar(
        actor=julgador(),
        recurso_id=peca["recurso"].id,
        especie="REAVALIACAO_DETERMINADA",
        motivacao="Reavalie-se por avaliador diverso.",
        etapa_id=cenario["etapa"],
        assinatura_do_resultado=str(peca["superado"].id),
        idempotency_key="reavalia-293",
    )

    corpo, contexto = lida(client, cenario, cenario["etapa"], "carlos", ["gestor"])

    situacao = contexto["situacao"]
    assert situacao.frase == "1 reavaliação determinada por recurso a cumprir."
    assert situacao.acao.url.endswith("?prontidao=reavaliacao-determinada#inscricoes")
    assert contexto["escolhe_quem"] and contexto["consolida_selecao"]
    lista = client.get(situacao.acao.url.split("#")[0]).context
    assert [x["inscricao"].id for x in lista["linhas"]] == [peca["inscricao"].id]


def test_com_agenda_em_montagem_a_tela_cobra_a_agenda(
    client, gestor, edital_a, etapa_a2, seletor_ligado
):
    """FR-20009: a agenda configurada fica à vista; a que não existe, entre as outras ações."""
    identificar(client, "carlos", ["gestor"])
    inscrever(edital_a, 2)
    comissao(gestor, edital_a, etapa_a2, ["av1"])
    endereco = reverse("interface:distribuicao", args=[edital_a.id, etapa_a2])
    sem = client.get(endereco).content.decode()
    assert 'id="agenda-da-etapa-titulo"' not in sem and "Configure a agenda</a> antes" in sem

    agenda(gestor, edital_a, etapa_a2, publicar=False)
    resposta = client.get(endereco)

    assert "Agenda em montagem" in resposta.content.decode()
    assert "Configure a agenda</a> antes" not in resposta.content.decode()
    assert "Publicar a agenda" in [x.rotulo for x in resposta.context["situacao"].tambem]


def test_com_as_inscricoes_abertas_nada_se_distribui(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    from datetime import timedelta

    from django.utils import timezone

    draft, pontuada = rascunho(cut=corte_que_nao_governa())
    agora = timezone.now()
    draft["schedule"][0].update(
        isRegistrationPeriod=True,
        startAt=(agora - timedelta(days=1)).isoformat(),
        endAt=(agora + timedelta(days=10)).isoformat(),
    )
    edital = publish_original(api_client, manager_headers, process_payload, draft=draft)
    membros = constituir(
        gestor, edital.processo, [("maria", "PRESIDENTE"), ("joao", "MEMBRO")], prefixo="aberta"
    )
    alocar_em(gestor, edital.processo, membros["joao"], edital, pontuada["id"])
    inscrever(edital, 2)
    cenario = {"edital": edital, "processo": edital.processo, "etapa": pontuada["id"]}

    corpo, contexto = abrir(client, cenario)

    assert contexto["situacao"].frase == "Ainda não é possível distribuir esta Etapa."
    assert "deixaria sem avaliador quem se inscrever depois" in corpo
    assert 'value="propor"' not in corpo and 'value="distribuir"' not in corpo


def test_a_ausente_nao_vira_avaliacao_a_fazer(client, gestor, p1):
    """Com tudo avaliado e uma ausência, o Centro cobrava "Avaliar 1 inscrição distribuída"."""
    eliminar_na_primeira(gestor, p1["edital"], p1["etapa"], p1["inscricoes"][2:], chave="uma")
    for inscricao in p1["inscricoes"][:2]:
        concluir_como(p1, "joao", inscricao)

    _, contexto = abrir(client, p1)

    atos = [
        p.ato
        for p in a.do_edital(p1["edital"], ator_institucional("maria")).providencias
        if p.chave[:2] == ("etapa", str(p1["etapa"]))
    ]
    assert atos == ["Consolidar 2 inscrições prontas"]
    assert contexto["situacao"].frase == (
        "As 2 inscrições foram avaliadas. Falta consolidar os resultados."
    )
    assert contexto["numeros"]["parte"] == 100
    # O filtro não a conta como sem avaliador: ela já tem resultado.
    assert "Sem avaliador suficiente" not in [g[1] for g in contexto["grupos"]]


def test_a_parte_concluida_fecha_com_excesso_e_com_ausencia(gestor, banca):
    """Uma conclusão a mais não completa a falta de outra, e a de quem faltou não entra na conta."""
    from processo_seletivo.avaliacoes.application.selectors import resumo_da_etapa

    edital, etapa = banca["edital"], etapa_vigente(banca["edital"], banca["etapa"])
    # Duas por inscrição, e a uma que tem só a do joao vira ausência: sobram 3 de 6.
    eliminar_na_primeira(gestor, edital, banca["etapa"], banca["inscricoes"][3:], chave="falta")
    panorama = panorama_da_etapa(edital=edital, etapa=etapa)
    lido = etapa_explicada.numeros(resumo_da_etapa(edital=edital, etapa=etapa, panorama=panorama))
    assert (lido["pendentes"], lido["sem_avaliacao"], lido["parte"]) == (3, 1, 50)

    # A mesma Etapa prevendo uma: duas inscrições com duas conclusões, e uma com uma só.
    for inscricao in banca["inscricoes"][:2]:
        concluir_como(banca, "joao", inscricao)
    uma = {**etapa, "evaluationsPerRegistration": 1}
    numeros = etapa_explicada.numeros(resumo_da_etapa(edital=edital, etapa=uma))
    assert (numeros["avaliadas"], numeros["parte"]) == (4, 100)
    assert resumo_da_etapa(edital=edital, etapa=uma)["conclusoes"] == 4


def test_a_linha_do_avaliador_fecha_com_quem_deixou_de_participar(
    client, gestor, api_client, manager_headers, seletor_ligado
):
    """Eliminada na Etapa anterior depois de distribuída: recebidas 2, concluídas 1, pendentes 0."""
    cenario = montar_tres_etapas(gestor, api_client, manager_headers, seed=2933, codigo="2933")
    inscricoes = inscrever(cenario["edital"], 2, primeiro=1)
    na_terceira = {**cenario, "etapa": cenario["terceira"]}
    distribuir_para(na_terceira, gestor, ["joao"], inscricoes, chave="antes")
    eliminar_na_primeira(gestor, cenario["edital"], cenario["primeira"], inscricoes[:1])

    _, contexto = lida(client, cenario, cenario["terceira"])

    [linha] = contexto["carga"]
    assert (linha["atribuidas"], linha["concluidas"], linha["pendentes"]) == (1, 0, 1)
    # A proposta divide pela carga inteira (012, FR-107), e é ela que a escolha mostra.
    assert linha["ativas"] == 2


def test_o_filtro_alcanca_quem_saiu_da_etapa(client, gestor, p1):
    """As conclusões de quem saiu se procuram pelo nome dele, e o campo diz por quem filtra."""
    concluir_como(p1, "joao", p1["inscricoes"][0])
    alocacao = AlocacaoEtapa.objects.get(edital=p1["edital"], etapa_id=p1["etapa"])
    remover_alocacao(
        actor=gestor,
        processo_id=p1["processo"].id,
        alocacao_id=alocacao.id,
        idempotency_key="joao-saiu-2",
        correlation_id="teste",
    )

    corpo, contexto = abrir(client, p1, "?avaliador=joao")

    assert contexto["quem_filtra"] == [("joao", "joao (saiu da Etapa)", True)]
    assert '<option value="joao" selected>' in corpo
    assert contexto["pagina"].paginator.count == 2


def test_depois_de_consolidar_as_ultimas_o_proximo_passo_sai_uma_vez(client, gestor, p1):
    distribuir_para(p1, gestor, ["joao"], p1["inscricoes"][2:], chave="resto")
    for inscricao in p1["inscricoes"]:
        concluir_como(p1, "joao", inscricao)
    identificar(client, "maria", [])
    client.post(
        reverse("interface:consolidar-resultados", args=[p1["edital"].id, p1["etapa"]]),
        {
            "inscricao_id": [str(i.id) for i in p1["inscricoes"]],
            "confirmar": "1",
            "chave_idempotencia": "ultimas",
        },
    )

    corpo = client.get(url(p1)).content.decode()

    assert "Etapa concluída: 3 de 3 com resultado." in corpo
    assert corpo.count("Em seguida, neste Edital:") == 1
