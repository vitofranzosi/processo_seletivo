""" "Aguardando outros responsáveis" nos cenários de treinamento (200, T008, T011, T012).

Cada caso carrega **um** cenário pelo comando de carga (dois no mesmo banco colidem) e lê Minhas
atividades como a pessoa do guia da equipe a lê. O critério do plano de evolução é o C08 e o C04
(SC-4100, SC-4101); os nomes, o C05, o C16 e o C18 (SC-4105); e "uma vez e só uma" (SC-4102) é
conferido em todos os cenários, pela derivação do Edital lida como a presidência a lê.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import atividades as at
from processo_seletivo.interface import conceitos as cc
from processo_seletivo.interface import providencias as pr
from processo_seletivo.treinamento import catalogo
from processo_seletivo.treinamento import construcao as c
from processo_seletivo.treinamento.models import CenarioDeTreinamento
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.treinamento import carregar, retomar
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

AUTORIDADE = str(AUTORIDADE_DA_SUITE)
GRUPOS_DA_MA_1 = ("requerem", "se_preciso", "impedidas", "aguardando_prazo")
PROIBIDAS = ("vencid", "atrasad", "seu prazo", "prazo da comissão", "parado", " há ")


@pytest.fixture
def cenario(treinamento):
    treinamento.INTERFACE_SELETOR_IDENTIDADE = True

    def montar(codigo):
        saida = carregar(codigo, autoridade=AUTORIDADE)
        assert f"{codigo}  CRIADO" in saida, saida
        return retomar(CenarioDeTreinamento.objects.get(codigo=codigo), autoridade=AUTORIDADE)

    return montar


def minhas(client, subject, papeis=()):
    identificar(client, subject, list(papeis))
    resposta = client.get(reverse("interface:minhas-etapas"))
    assert resposta.status_code == 200
    return resposta.context["atividades"], resposta.content.decode()


def ator_da_pagina(client):
    """O ator da sessão, com as permissões dos papéis marcados: o mesmo com que a página derivou."""
    from processo_seletivo.interface import identidade

    resposta = client.get(reverse("interface:minhas-etapas"))
    return identidade.ator_da_sessao(resposta.wsgi_request)


def grupo_html(html):
    """O HTML do grupo, do `details` dele até o fim dele; vazio sem o grupo."""
    if 'id="com_outros"' not in html:
        return ""
    return html.split('id="com_outros"', 1)[1].split("</details>\n", 1)[0]


def texto(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def linhas_de(grupos):
    return [linha for grupo in grupos for linha in grupo.linhas]


def no_grupo(atividades, m, inicio):
    return [
        linha
        for linha in linhas_de(atividades.com_outros)
        if linha.edital.id == m.edital.id and linha.providencia.ato.startswith(inicio)
    ]


def na_ma_1(atividades, m, inicio):
    return {
        nome
        for nome in GRUPOS_DA_MA_1
        for linha in linhas_de(getattr(atividades, nome))
        if linha.edital.id == m.edital.id and linha.providencia.ato.startswith(inicio)
    }


def uma_vez_e_so_uma(atividades, m, ator):
    """SC-4102: as providências a praticar, não condicionais, do Edital conduzido — cada uma uma vez
    na página, no grupo se é de outro papel, e fora dele se é da pessoa."""
    from processo_seletivo.comissoes.domain.funcoes import Funcao
    from processo_seletivo.comissoes.models import MembroComissao

    conduz = MembroComissao.objects.filter(
        processo=m.processo, identity_subject=ator.subject, funcao=Funcao.PRESIDENTE, ativo=True
    ).exists()
    andamento = a.do_edital(m.edital, ator)
    if not conduz or andamento is None:
        # Sem condução (C03, sem comissão) ou sem andamento (C01, Edital em elaboração): o grupo
        # não lê o Edital (FR-10301, FR-10302).
        assert not [li for li in linhas_de(atividades.com_outros) if li.edital.id == m.edital.id]
        return
    itens = pr.agrupar(andamento.providencias)
    de_outros = {(i.natureza, i.ato) for i in at.de_outros(itens)}
    suas = {
        (i.natureza, i.ato)
        for i in itens
        if i.grupo == pr.SUA and not i.condicional and i.situacao in a.A_PRATICAR
    }
    grupo = [
        (linha.providencia.natureza, linha.providencia.ato)
        for linha in linhas_de(atividades.com_outros)
        if linha.edital.id == m.edital.id
    ]
    ma_1 = {
        (linha.providencia.natureza, linha.providencia.ato)
        for nome in GRUPOS_DA_MA_1
        for linha in linhas_de(getattr(atividades, nome))
        if linha.edital.id == m.edital.id
    }
    assert sorted(grupo) == sorted(de_outros), "o grupo é o complemento, uma linha por providência"
    assert not (set(grupo) & ma_1), "nenhuma linha do grupo noutro grupo (FR-10304)"
    assert not (set(grupo) & suas), "nada que é da pessoa vai ao grupo"


def vocabulario_limpo(html):
    lido = texto(grupo_html(html)).lower()
    return not any(palavra in lido for palavra in PROIBIDAS) and " até " not in lido


# --- C08: o recurso, com quem julga (SC-4100) ----------------------------------------------------


def test_c08_a_presidencia_ve_decidir_o_recurso_com_quem_julga_e_o_julgador_o_ve_como_seu(
    cenario, client
):
    m = cenario("C08")
    atividades, html = minhas(client, c.PRESIDENCIA)

    [recurso] = no_grupo(atividades, m, "Decidir 1 recurso")
    assert recurso.providencia.responsavel == a.JULGA
    assert na_ma_1(atividades, m, "Decidir 1 recurso") == set()
    grupo = texto(grupo_html(html))
    assert "Aguardando outros responsáveis" in html
    assert "Decidir 1 recurso" in grupo and "com quem julga recursos" in grupo
    # O seletor não grava vínculo: a linha diz o que leu (FR-10310, a FR-6907 da `161`).
    assert "nenhum vínculo de Julgador de recursos registrado na unidade" in grupo
    assert c.JULGAMENTO not in grupo, "quem admitiu não é quem decide: nada sai da trilha"
    # Leva ao bloco, na frente do recurso, e o título não é link de ato (FR-10312, SC-4109).
    destino = f"/gestao/editais/{m.edital.id}/?quem=1#qf-{cc.RESULTADO}"
    assert recurso.ver_no_centro == destino and f'href="{destino}"' in html
    assert '<strong class="ato-da-atividade">Decidir 1 recurso</strong>' in grupo_html(html)
    assert vocabulario_limpo(html)
    uma_vez_e_so_uma(atividades, m, ator_da_pagina(client))

    julgador, html_do_julgador = minhas(client, c.JULGAMENTO, ["julgador"])
    assert na_ma_1(julgador, m, "Decidir") == {"requerem"}
    assert not julgador.com_outros and 'id="com_outros"' not in html_do_julgador


def test_c08_o_bloco_do_centro_chega_aberto_e_tem_a_frente_da_ancora(cenario, client):
    """SC-4109, FR-10312: "Ver no Centro" chega ao bloco que a presidência vê, **aberto** pelo
    servidor, com a âncora da linha; sem o parâmetro, o Centro continua com ele fechado (161)."""
    m = cenario("C08")
    atividades, _ = minhas(client, c.PRESIDENCIA)
    [recurso] = no_grupo(atividades, m, "Decidir 1 recurso")
    caminho, ancora = recurso.ver_no_centro.split("#")
    centro = client.get(caminho).content.decode()
    assert '<details class="cartao qf-bloco" id="quem-faz-o-que" open>' in centro
    assert f'id="{ancora}"' in centro
    fechado = client.get(caminho.split("?", 1)[0]).content.decode()
    assert '<details class="cartao qf-bloco" id="quem-faz-o-que">' in fechado


def test_c08_com_o_vinculo_de_julgador_a_linha_nomeia_a_pessoa(cenario, client):
    """SC-4105, `Q-MA2-1`: o papel e o nome, pelo vínculo vigente na unidade."""
    from django.contrib.auth import get_user_model
    from django.utils import timezone

    from processo_seletivo.seguranca.models import Vinculo

    m = cenario("C08")
    pessoa = get_user_model().objects.create(
        username="pessoa-200-julgadora", first_name="Joana Julgadora", is_active=True
    )
    Vinculo.objects.create(
        pessoa=pessoa,
        escopo=m.edital.processo.institution_scope,
        papel="julgador",
        concedido_em=timezone.now(),
        concedido_por="teste-200",
        motivo="o vínculo que a demonstração não grava",
    )
    atividades, html = minhas(client, c.PRESIDENCIA)
    [recurso] = no_grupo(atividades, m, "Decidir 1 recurso")
    assert [q.nome for q in recurso.quem] == ["Joana Julgadora"]
    assert "com quem julga recursos Joana Julgadora" in texto(grupo_html(html))
    assert "pessoa-200-julgadora" not in html, "pelo nome, e não pelo identificador (UX-2003)"


def test_c08_o_recurso_decidido_sai_do_grupo_sem_que_ninguem_marque_nada(cenario, client):
    """US1, cenário 5: a página é lida de novo; nada fica marcado."""
    from processo_seletivo.recursos.models import Recurso
    from tests.fixtures.treinamento import indeferir_o_recurso_ja_admitido

    m = cenario("C08")
    atividades, _ = minhas(client, c.PRESIDENCIA)
    assert no_grupo(atividades, m, "Decidir 1 recurso")
    indeferir_o_recurso_ja_admitido(m)
    assert Recurso.objects.filter(inscricao__edital=m.edital, decisoes__isnull=False).exists()
    atividades, _ = minhas(client, c.PRESIDENCIA)
    assert not no_grupo(atividades, m, "Decidir")


# --- C04 (SIM04): o resultado, com quem publica (SC-4101, SC-4103) -------------------------------


def test_c04_com_a_ordem_emitida_a_presidencia_ve_publicar_o_resultado_com_quem_publica(
    cenario, client
):
    m = cenario("C04")
    m.emitir_ordem()
    m.emitir_ordem(c.RESERVADA)

    atividades, html = minhas(client, c.PRESIDENCIA)
    [publicar] = no_grupo(atividades, m, "Publicar o resultado")
    assert publicar.providencia.responsavel == a.PUBLICA
    grupo = texto(grupo_html(html))
    assert "com quem publica resultado" in grupo
    assert publicar.providencia.onde_por_extenso in grupo, "com o lugar"
    assert "nenhum vínculo de Publicador registrado na unidade" in grupo
    assert vocabulario_limpo(html)
    uma_vez_e_so_uma(atividades, m, ator_da_pagina(client))

    publicadora, html_da_publicadora = minhas(client, c.PUBLICACAO, ["publicador"])
    assert na_ma_1(publicadora, m, "Publicar o resultado") == {"requerem"}
    assert 'id="com_outros"' not in html_da_publicadora

    # O acúmulo (US3, SC-4103): a presidência que também publica vê o ato uma vez, como seu.
    acumula, html_de_quem_acumula = minhas(client, c.PRESIDENCIA, ["publicador"])
    assert na_ma_1(acumula, m, "Publicar o resultado") == {"requerem"}
    assert not no_grupo(acumula, m, "Publicar o resultado")
    assert "Publicar o resultado" not in texto(grupo_html(html_de_quem_acumula))


# --- Os nomes: C05, C16 e C18 (SC-4105) ----------------------------------------------------------


def test_c05_a_avaliacao_distribuida_nomeia_quem_esta_alocado(cenario, client):
    m = cenario("C05")
    atividades, html = minhas(client, c.PRESIDENCIA)
    [avaliar] = no_grupo(atividades, m, "Avaliar")
    assert avaliar.providencia.responsavel == a.AVALIA
    assert c.AVALIACAO_1 in [q.subject for q in avaliar.quem]
    assert "com os avaliadores alocados" in texto(grupo_html(html))
    assert avaliar.ver_no_centro.endswith(f"#qf-{cc.AVALIACAO}")
    assert vocabulario_limpo(html)


def test_c16_a_exportacao_nomeia_a_pessoa_designada(cenario, client):
    m = cenario("C16")
    atividades, html = minhas(client, c.PRESIDENCIA)
    [exportar] = no_grupo(atividades, m, "Exportar")
    assert exportar.providencia.responsavel == a.SETOR
    assert [q.subject for q in exportar.quem] == [c.FORMALIZACAO]
    grupo = texto(grupo_html(html))
    assert "com o setor da formalização Formalização Treinamento" in grupo
    assert c.FORMALIZACAO not in grupo, "pelo nome, e não pelo identificador (UX-2003)"


def test_c18_a_etapa_restrita_nao_repete_os_nomes_que_o_ato_ja_traz(cenario, client):
    m = cenario("C18")
    atividades, _ = minhas(client, c.PRESIDENCIA)
    com_nomes = [
        linha
        for linha in no_grupo(atividades, m, "Avaliar")
        if at.NOMES_JA_NO_ATO in linha.providencia.ato
    ]
    assert com_nomes, "a Etapa restrita escreve de quem faltam os pareceres (171)"
    assert all(linha.quem is None and not linha.falta for linha in com_nomes)


# --- Uma vez e só uma, em todos os cenários (SC-4102, SC-4106) -----------------------------------


@pytest.mark.parametrize("codigo", [cenario.codigo for cenario in catalogo.CENARIOS])
def test_em_todo_cenario_cada_providencia_aparece_uma_vez_e_o_grupo_nao_acusa(
    cenario, client, codigo
):
    m = cenario(codigo)
    atividades, html = minhas(client, c.PRESIDENCIA)
    uma_vez_e_so_uma(atividades, m, ator_da_pagina(client))
    assert vocabulario_limpo(html)
    for grupo in atividades.com_outros:
        assert not grupo.vencida


# --- O acúmulo, além do Publicador do C04 (SC-4102, SC-4103; code review do #664) ----------------


def test_c08_a_presidencia_que_tambem_julga_ve_o_recurso_uma_vez_como_seu(cenario, client):
    m = cenario("C08")
    atividades, html = minhas(client, c.PRESIDENCIA, ["julgador"])
    assert na_ma_1(atividades, m, "Decidir") == {"requerem"}
    assert not no_grupo(atividades, m, "Decidir")
    uma_vez_e_so_uma(atividades, m, ator_da_pagina(client))
    assert vocabulario_limpo(html)


def test_c16_a_presidencia_designada_para_a_formalizacao_exporta_como_sua(cenario, client):
    """A presidência com o papel Formalização na unidade e designada para o Edital: "Exportar os
    documentos" é dela, pela designação, e sai do grupo."""
    from django.contrib.auth import get_user_model
    from django.utils import timezone

    from processo_seletivo.formalizacao.domain import nomes
    from processo_seletivo.seguranca.models import Vinculo

    m = cenario("C16")
    antes, _ = minhas(client, c.PRESIDENCIA)
    assert no_grupo(antes, m, "Exportar"), "sem designação, a exportação está com o setor"

    pessoa = get_user_model().objects.create(
        username=c.PRESIDENCIA, first_name="Presidência Treinamento", is_active=True
    )
    Vinculo.objects.create(
        pessoa=pessoa,
        escopo=m.edital.processo.institution_scope,
        papel=nomes.PAPEL,
        concedido_em=timezone.now(),
        concedido_por="teste-200",
        motivo="a presidência que também formaliza",
    )
    m.designar_formalizacao(pessoa)

    atividades, html = minhas(client, c.PRESIDENCIA, ["formalizacao"])
    assert na_ma_1(atividades, m, "Exportar") == {"requerem"}
    assert not no_grupo(atividades, m, "Exportar")
    uma_vez_e_so_uma(atividades, m, ator_da_pagina(client))
    assert vocabulario_limpo(html)
