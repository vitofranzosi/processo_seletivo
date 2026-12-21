"""As frentes de trabalho que os cenários exercitam — para validar "quem faz o quê" (V-8).

**O achado** (V-8 da validação do estudo "Minhas atividades", de 12/11/2026): os cenários só
usavam a presidência e a avaliação. A alocação à conferência não aparecia em nenhum, e o C08 abria
com a fila do Julgador vazia — a visão de quem cobre cada frente não tinha o que mostrar.

Cada caso carrega **um** cenário e lê o que a pessoa da frente lê, pela tela e com a identidade que
o guia da equipe manda usar: o membro alocado em "Minhas atividades", o Julgador na faixa da Lista.
A designação para a formalização já vinha do C16; aqui se prova só que ela é de alguém de fora da
comissão, que é o que a frente precisa mostrar.
"""

import pytest
from django.urls import reverse

from processo_seletivo.comissoes.domain.funcoes import Funcao
from processo_seletivo.comissoes.models import AlocacaoAConferencia, MembroComissao
from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import atividades as at
from processo_seletivo.recursos.models import Recurso
from processo_seletivo.treinamento import construcao as c
from processo_seletivo.treinamento.catalogo import RECORRENTE_DO_C08
from processo_seletivo.treinamento.models import CenarioDeTreinamento
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.treinamento import carregar, retomar
from tests.interface.conftest import identificar
from tests.interface.faixa_da_104 import faixa_de

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

AUTORIDADE = str(AUTORIDADE_DA_SUITE)


@pytest.fixture
def cenario(treinamento):
    treinamento.INTERFACE_SELETOR_IDENTIDADE = True

    def montar(codigo):
        saida = carregar(codigo, autoridade=AUTORIDADE)
        assert f"{codigo}  CRIADO" in saida, saida
        return retomar(CenarioDeTreinamento.objects.get(codigo=codigo), autoridade=AUTORIDADE)

    return montar


def _minhas_atividades(client, subject, papeis=()):
    identificar(client, subject, list(papeis))
    resposta = client.get(reverse("interface:minhas-etapas"))
    assert resposta.status_code == 200
    return resposta.context["atividades"], resposta.content.decode()


# --- C12: a conferência por alocação (115) -----------------------------------------------------


def test_c12_um_membro_que_nao_preside_esta_alocado_a_conferencia_de_todos_os_perfis(cenario):
    m = cenario("C12")
    [alocacao] = AlocacaoAConferencia.objects.filter(edital=m.edital, ativo=True)
    assert alocacao.membro.identity_subject == c.AVALIACAO_2
    assert alocacao.membro.funcao == Funcao.MEMBRO
    assert alocacao.perfil_id is None, "todos os Perfis"
    assert alocacao.criado_por == c.GESTAO


def test_c12_o_membro_alocado_ve_conferir_com_a_marca_alocacao(cenario, client):
    """A frente da conferência tem alguém que não é a presidência, e essa pessoa sabe disso."""
    m = cenario("C12")
    atividades, html = _minhas_atividades(client, c.AVALIACAO_2)

    assert atividades.para_fazer, "três convocados com documentos a conferir"
    assert {grupo.base for grupo in atividades.para_fazer} == {at.CONFERENCIA}
    assert {grupo.providencia.responsavel for grupo in atividades.para_fazer} == {a.CONFERE}
    assert all(grupo.ato.startswith("Conferir") for grupo in atividades.para_fazer)
    assert f"Edital {m.edital.number}/{m.edital.year}" in html
    assert "· pela alocação</span>" in html


def test_c12_dois_membros_de_subject_com_o_mesmo_final_tem_alocacoes_distintas(cenario):
    """A chave levava só o último caractere do subject: a segunda alocação de quem também
    termina em "2" reusava a chave com outro membro, e era recusada como `idempotency_conflict`
    (revisão do #513)."""
    from processo_seletivo.comissoes.application.comissao import adicionar_membro

    m = cenario("C12")
    outro = "treino.revisao2"
    m.membros[outro], _ = adicionar_membro(
        actor=m.ator(c.GESTAO),
        processo_id=m.processo.id,
        identity_subject=outro,
        funcao=Funcao.MEMBRO,
        idempotency_key=m.chave("v8-membro-revisao2"),
        correlation_id=m.correlacao,
    )
    alocacao = m.alocar_a_conferencia(outro)

    assert alocacao.membro.identity_subject == outro
    ativas = AlocacaoAConferencia.objects.filter(edital=m.edital, ativo=True)
    assert set(ativas.values_list("membro__identity_subject", flat=True)) == {c.AVALIACAO_2, outro}


def test_c04_dois_avaliadores_de_subject_com_o_mesmo_final_sao_alocados_as_mesmas_etapas(
    cenario, monkeypatch
):
    """O mesmo defeito, na alocação à Etapa de `constituir_comissao` (revisão do #513).

    A receita aloca sempre os dois avaliadores da equipe, e eles terminam em "1" e "2": para
    provocar a colisão, o segundo passa a terminar em "1" também. Com a chave antiga, a alocação
    dele reusava a chave do primeiro com outro membro, e a carga do C04 era recusada inteira
    (`idempotency_conflict`) — conferido revertendo a linha.
    """
    from processo_seletivo.comissoes.models import AlocacaoEtapa

    outro = "treino.revisao1"
    monkeypatch.setattr(c, "AVALIACAO_2", outro)
    m = cenario("C04")

    etapas = {m.id(etapa) for etapa in (c.ETAPA_PROVA, c.ETAPA_TITULOS, c.ETAPA_DOCUMENTAL)}
    ativas = AlocacaoEtapa.objects.filter(edital=m.edital, ativo=True)
    for subject in (c.AVALIACAO_1, outro):
        alocadas = {
            str(etapa)
            for etapa in ativas.filter(membro__identity_subject=subject).values_list(
                "etapa_id", flat=True
            )
        }
        assert alocadas == {str(etapa) for etapa in etapas}, subject


def test_c12_a_presidencia_continua_conferindo_pela_presidencia(cenario, client):
    cenario("C12")
    atividades, _ = _minhas_atividades(client, c.PRESIDENCIA)

    conferir = [g for g in atividades.para_fazer if g.providencia.responsavel == a.CONFERE]
    assert conferir and {g.base for g in conferir} == {at.PRESIDENCIA}


def test_c12_o_membro_alocado_confere_e_nao_desfecha(cenario):
    """D-010 da `115`: alocar dá a conferência, e não o desfecho."""
    from processo_seletivo.convocacao.application.desfechar import desfechar
    from processo_seletivo.convocacao.application.documentos import conferir
    from processo_seletivo.convocacao.models import Convocacao
    from processo_seletivo.shared.api.problems import DomainError

    m = cenario("C12")
    convocacao = Convocacao.objects.get(edital=m.edital, inscricao=m.inscricoes[0])
    item = m.itens(convocacao)[m.id(c.DOC_RESIDENCIA)]

    conferir(
        actor=m.ator(c.AVALIACAO_2),
        item_id=item.id,
        apresentacao_id=item.apresentacoes.get().id,
        resultado="PENDENTE",
        motivo="Comprovante sem data de emissão (exercício).",
        idempotency_key=m.chave("v8-conferir"),
        correlation_id=m.correlacao,
    )
    assert item.conferencias.get().conferido_por == c.AVALIACAO_2

    with pytest.raises(DomainError):
        desfechar(
            actor=m.ator(c.AVALIACAO_2),
            processo_id=m.processo.id,
            convocacao_id=convocacao.id,
            especie="ACEITE",
            fundamento="Exercício.",
            idempotency_key=m.chave("v8-desfechar"),
            correlation_id=m.correlacao,
        )


# --- C08: o recurso admitido, à espera do mérito (018) -----------------------------------------


def test_c08_ha_um_recurso_admitido_e_sem_decisao(cenario):
    m = cenario("C08")
    [recurso] = Recurso.objects.filter(inscricao__edital=m.edital)
    assert recurso.inscricao_id == m.inscricoes[RECORRENTE_DO_C08 - 1].id
    [juizo] = recurso.juizos.all()
    assert juizo.admitido and juizo.decidido_por == c.JULGAMENTO
    assert not recurso.decisoes.exists(), "o mérito é o exercício do Julgador"
    assert c.MARCA in recurso.fundamentacao


def test_c08_o_julgador_ve_o_recurso_na_faixa_da_lista(cenario, client):
    m = cenario("C08")
    identificar(client, "julgadora.c08", ["julgador"])
    resposta = client.get(reverse("interface:lista"))
    assert resposta.status_code == 200
    itens = [(objeto.chave, objeto.ato) for objeto in faixa_de(resposta).objetos]
    assert (("recursos", m.edital.id), "Decidir recursos (1)") in itens


def test_c08_o_candidato_08_continua_podendo_recorrer_pela_montagem_retomada(cenario):
    """O exercício do candidato não colide com o recurso já interposto: são pessoas diferentes.

    **Pela montagem retomada**, que não divulgou nada no próprio objeto: `recorrer` lia a publicação
    só do atributo que `divulgar` grava, e dava `AttributeError` (revisão do #513).
    """
    from processo_seletivo.divulgacao.models import PublicacaoResultado

    m = cenario("C08")
    assert m.resultado_divulgado is None
    recurso = m.recorrer(m.inscricoes[7], "Peço a revisão da prova (exercício)", "08")
    assert recurso.publicacao_atacada == PublicacaoResultado.objects.get(edital=m.edital)
    assert Recurso.objects.filter(inscricao__edital=m.edital).count() == 2
    assert recurso.inscricao_id == m.inscricoes[7].id


# --- C16: a designação é de quem não integra a comissão (117) ---------------------------------


def test_c16_a_designada_para_a_formalizacao_nao_integra_a_comissao(cenario):
    from processo_seletivo.formalizacao.models import DesignacaoParaFormalizacao

    m = cenario("C16")
    [designacao] = DesignacaoParaFormalizacao.objects.filter(edital=m.edital)
    assert designacao.pessoa == c.FORMALIZACAO
    comissao = set(
        MembroComissao.objects.filter(processo=m.processo).values_list(
            "identity_subject", flat=True
        )
    )
    assert comissao and c.FORMALIZACAO not in comissao


# --- O bloco "Quem faz o quê neste Edital" no Centro (161) -------------------------------------
#
# Cada caso abre o Centro do Edital do cenário com a identidade da presidência e lê o bloco: as
# bases que os cenários montam para a V-8 aparecem com nome e base, e o que está sem ninguém é dito
# (SC-2291).


def _bloco(client, m, subject=c.PRESIDENCIA, papeis=()):
    identificar(client, subject, list(papeis))
    resposta = client.get(reverse("interface:detalhe", args=[m.edital.id]))
    assert resposta.status_code == 200
    texto = resposta.content.decode()
    html = ""
    if 'id="quem-faz-o-que"' in texto:
        html = texto.split('id="quem-faz-o-que"', 1)[1].split('id="administracao"', 1)[0]
        html = html.split('id="listas-titulo"', 1)[0]
    return resposta.context["quem_faz_o_que"], html


def _frente(bloco, chave):
    return next(frente for frente in bloco.frentes if frente.fase.chave == chave)


def _vocabulario_limpo(html):
    """SC-2293: nenhuma palavra de prazo da comissão nem de "parado"."""
    texto = html.lower()
    return not any(p in texto for p in ("atrasad", "seu prazo", "prazo da comissão", "parado"))


def test_c05_o_bloco_nomeia_o_avaliador_alocado_a_etapa(cenario, client):
    m = cenario("C05")
    bloco, html = _bloco(client, m)

    alocados = {
        al.quem.subject: al.quem.texto_das_bases
        for frente in bloco.frentes
        for etapa in frente.etapas
        for al in etapa.alocados
    }
    assert alocados.get(c.AVALIACAO_1) == "alocação à Etapa"
    assert f'{c.AVALIACAO_1} <span class="qf-bases">(alocação à Etapa' in html
    assert _vocabulario_limpo(html)


def test_c12_o_bloco_nomeia_a_alocada_a_conferencia_na_frente_convocacao(cenario, client):
    """US1, Independent Test: a mesma providência de "O que fazer agora", com quem pode."""
    from processo_seletivo.interface import conceitos as cc

    m = cenario("C12")
    bloco, html = _bloco(client, m)

    convocacao = _frente(bloco, cc.CONVOCACAO)
    [conferir] = [linha for linha in convocacao.linhas if linha.item.p.responsavel == a.CONFERE]
    assert [(q.subject, q.texto_das_bases) for q in conferir.quem] == [
        (c.PRESIDENCIA, "presidência"),
        (c.AVALIACAO_2, "alocação à conferência"),
    ]
    assert [(cp.quem.subject, cp.perfis) for cp in convocacao.conferencia] == [
        (c.AVALIACAO_2, "todos os Perfis")
    ]
    assert 'Quem pode:</strong> você <span class="qf-bases">(presidência)</span>' in html
    assert _vocabulario_limpo(html)


def test_c12_quem_so_confere_abre_o_centro_sem_o_bloco(cenario, client):
    """US5: o membro alocado à conferência não vê a condução."""
    m = cenario("C12")
    bloco, html = _bloco(client, m, c.AVALIACAO_2)
    assert bloco is None and html == ""


def test_c08_o_recurso_diz_que_nenhum_julgador_tem_vinculo_e_com_o_vinculo_o_nomeia(
    cenario, client
):
    """US3, SC-2291, FR-6907: o seletor não grava vínculo; concedido, a pessoa aparece."""
    from django.contrib.auth import get_user_model
    from django.utils import timezone

    from processo_seletivo.interface import conceitos as cc
    from processo_seletivo.seguranca.models import Vinculo

    m = cenario("C08")
    bloco, html = _bloco(client, m)
    [decidir] = [
        linha
        for linha in _frente(bloco, cc.RESULTADO).linhas
        if linha.item.p.responsavel == a.JULGA
    ]
    assert decidir.sem_ninguem and decidir.conta
    assert decidir.falta == "nenhum vínculo de Julgador de recursos registrado na unidade"
    assert c.JULGAMENTO not in html, "quem admitiu não é quem decide: o bloco não lê a trilha"
    assert _vocabulario_limpo(html)

    pessoa = get_user_model().objects.create(
        username="pessoa-161-julgadora", first_name="Joana Julgadora", is_active=True
    )
    Vinculo.objects.create(
        pessoa=pessoa,
        escopo=m.edital.processo.institution_scope,
        papel="julgador",
        concedido_em=timezone.now(),
        concedido_por="teste-161",
        motivo="o vínculo que a demonstração não grava",
    )
    _, html = _bloco(client, m)
    assert 'Joana Julgadora <span class="qf-bases">(papel Julgador de recursos na unidade)' in html


def test_c08_a_espera_do_definitivo_diz_a_razao_sem_sem_ninguem(cenario, client):
    """US3, cenário 2; FR-6910: a espera não diz "quem pode" nem "sem ninguém"; com data, a origem.

    No C08 o prazo de recurso já correu, e o definitivo espera o julgamento: a linha não tem data.
    A data com a origem é provada nos testes da composição.
    """
    m = cenario("C08")
    bloco, html = _bloco(client, m)

    esperas = [
        linha for f in bloco.frentes for linha in f.linhas if linha.item.p.situacao == a.AGUARDA
    ]
    definitivo = [linha for linha in esperas if "definitivo" in linha.item.titulo]
    assert definitivo, "o resultado definitivo espera o julgamento do recurso"
    assert all(linha.quem is None and not linha.conta for linha in esperas)
    assert "Há recurso pendente de julgamento" in html, "a razão da derivação, e não frase própria"
    for linha in esperas:
        if linha.item.p.ate:
            assert f"({linha.origem_da_data})" in html


def test_c16_o_bloco_nomeia_a_designada_para_a_formalizacao(cenario, client):
    from processo_seletivo.interface import conceitos as cc

    m = cenario("C16")
    bloco, html = _bloco(client, m)

    conclusao = _frente(bloco, cc.CONCLUSAO)
    assert [(cp.quem.subject, cp.quem.texto_das_bases) for cp in conclusao.designacoes] == [
        (c.FORMALIZACAO, "designação para a formalização")
    ]
    assert "Formalização Treinamento" in html, "pelo nome, e não pelo identificador"
    assert not conclusao.designacao_conta
    assert _vocabulario_limpo(html)


def test_c17_a_frente_conclusao_diz_que_ninguem_esta_designado(cenario, client):
    """US2, cenário 2; FR-6915: conta, porque há pessoa apta à espera de quem a receba."""
    from processo_seletivo.interface import conceitos as cc

    m = cenario("C17")
    bloco, html = _bloco(client, m)

    conclusao = _frente(bloco, cc.CONCLUSAO)
    assert conclusao.designacoes == [] and conclusao.designacao_conta
    assert "ninguém designado para receber" in html
    assert bloco.sem_ninguem >= 1
    assert _vocabulario_limpo(html)
