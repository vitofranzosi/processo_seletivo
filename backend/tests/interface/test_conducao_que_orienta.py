"""A condução da classificação diz a situação, a ação e o que vem depois (267).

A regra que tudo aqui prende: **a tela não tem precedência própria**. A ação é a primeira do Centro,
para a mesma pessoa, e nenhuma célula diz "Falta" onde ele manda esperar.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.interface import agora_na_classificacao, andamento, conceitos
from processo_seletivo.interface import conducao_do_marco as conducao
from tests.conftest import ator_institucional
from tests.integration.resultados.test_espera_pela_verificacao import (  # noqa: F401
    ETAPAS,
    MARCO,
    PPI,
    _de_nota,
    montar,
)
from tests.interface.conftest import identificar

pytestmark = pytest.mark.django_db(transaction=True)

GESTOR = ["gestor"]
PUBLICA = ["publicador"]
OS_DOIS = ["gestor", "publicador"]


@pytest.fixture
def certame(montar):  # noqa: F811
    """Uma classificação por nota que manda à Etapa G, com a ampla e a PPI."""
    return montar([_de_nota("P", 1), _de_nota("G", 2)])


def _tela(client, c, papeis):
    identificar(client, "carlos" if "gestor" in papeis else "paula", papeis)
    resposta = client.get(reverse("interface:marco", args=[c.edital.id, MARCO]))
    assert resposta.status_code == 200
    return resposta


def _texto(resposta):
    sem_marca = re.sub(r"<[^>]+>", " ", resposta.content.decode().split("<main", 1)[1])
    return re.sub(r"\s+", " ", sem_marca)


def _primeira_do_centro(c, papeis):
    permissoes = {
        "gestor": ("processo:gerenciar_comissao", "comissao:gerir"),
        "publicador": ("resultado:publicar",),
    }
    ator = ator_institucional("carlos", *(p for papel in papeis for p in permissoes[papel]))
    (perfil,) = andamento.do_edital(c.edital, ator).perfis
    de_qual = {
        tipo: operacao
        for operacao, tipos in agora_na_classificacao.PONTOS.items()
        for tipo in tipos
    }
    return next(
        (de_qual[p.natureza] for p in perfil.providencias if p.sua and p.natureza in de_qual), None
    )


def _confere(client, c):
    """A ação da tela é a primeira do Centro, e nenhuma espera se chama "Falta"."""
    agora = None
    for papeis in (GESTOR, PUBLICA, OS_DOIS):
        agora = _tela(client, c, papeis).context["agora"]
        esperada = _primeira_do_centro(c, papeis)
        if esperada is not None:
            assert agora.acao is not None and agora.acao.operacao == esperada, papeis
        for linha in agora.linhas:
            for celula in linha["celulas"]:
                assert (celula["texto"] == "Falta") == (celula["situacao"] == andamento.PENDENTE)
    return agora


def test_em_cada_estado_a_acao_e_a_primeira_do_centro(client, seletor_ligado, certame):
    """SC-10100 e SC-10102, do começo ao fim da classificação."""
    c = certame
    assert _confere(client, c).frase == "As 2 listas estão prontas para classificar."

    c.ordenar(None)
    agora = _confere(client, c)
    assert agora.frase == "Ampla concorrência já está classificada."
    assert agora.complemento == "Falta classificar Pretos, pardos e indígenas."

    c.ordenar(PPI)
    agora = _confere(client, c)
    # Quem acumula os dois papéis: as duas cabem agora, e a primeira é a do Centro.
    assert agora.frase == "As 2 listas estão classificadas. Falta divulgar o resultado."
    assert agora.acao.titulo == "Publicar o resultado de 2 listas"
    assert [acao.titulo for acao in agora.tambem] == [
        "Definir quem avança para G, em 2 listas"
    ]
    agora = _tela(client, c, GESTOR).context["agora"]
    assert agora.frase == "As 2 listas estão classificadas. Falta definir quem avança."

    c.cortar(None, PPI)
    _confere(client, c)
    agora = _tela(client, c, GESTOR).context["agora"]
    assert agora.frase == "Quem avança está definido. Falta definir quem ocupa cada vaga."
    assert agora.complemento == "Falta o resultado de quem avançou, em G."

    c.avaliar("G", dict.fromkeys(c.inscricoes[:4], "90"))
    _confere(client, c)


def test_a_lista_a_refazer_vem_primeiro_e_leva_a_ela(client, seletor_ligado, certame):
    """US2: a nota que muda depois da classificação. A ação é caminho: refazer pede motivo."""
    from processo_seletivo.resultados.models import ResultadoEtapa
    from tests.fixtures.recursos import deferir_corrigindo

    c = certame
    c.ordenar(None, PPI)
    deferir_corrigindo(
        ResultadoEtapa.vigentes.get(inscricao=c.ppi[2], etapa_id=ETAPAS["P"]),
        versao=c.edital.versoes_consolidadas.latest("materialized_at"),
        pontuacao="99.0000",
        consequencia="HABILITADA",
    )

    agora = _confere(client, c)

    assert "precisa ser refeita" in agora.frase
    assert agora.acao.operacao == conducao.ORDENAR
    assert agora.acao.url.startswith(f"/gestao/editais/{c.edital.id}/marcos/{MARCO}")
    assert agora.acao.razao == agora_na_classificacao.MUDOU[conducao.ORDENAR]
    assert any(
        celula["texto"] == "Precisa ser refeita"
        for linha in agora.linhas
        for celula in linha["celulas"]
    )


def test_quem_publica_so_ve_o_formulario_quando_ha_o_que_divulgar(client, seletor_ligado, certame):
    """US3, FR-17106: com nada classificado, a tela diz com quem está o próximo passo."""
    c = certame
    antes = _tela(client, c, PUBLICA)
    assert 'name="natureza"' not in antes.content.decode()
    assert "Classificar as listas está com a comissão." in _texto(antes)

    c.ordenar(None, PPI)
    depois = _tela(client, c, PUBLICA)
    assert depois.context["agora"].acao.operacao == conducao.PUBLICAR
    assert depois.content.decode().count('name="natureza"') == 1


def test_antecipar_continua_possivel_com_a_razao_e_a_consequencia(client, seletor_ligado, certame):
    """FR-17105: recolhido, e só o que o comando aceitaria."""
    c = certame
    assert _tela(client, c, GESTOR).context["agora"].outras == [], (
        "sem classificação, nada a adiantar"
    )

    c.ordenar(None, PPI)
    agora = _tela(client, c, GESTOR).context["agora"]
    (vagas,) = agora.outras
    assert vagas.operacao == conducao.APURAR
    assert vagas.razao == "Falta a definição de quem avança."
    assert vagas.se_for_agora == agora_na_classificacao.SE_FOR_AGORA[conducao.APURAR]
    assert "Outras ações disponíveis" in _texto(_tela(client, c, GESTOR))


def test_quem_so_consulta_le_a_situacao_sem_botao(client, seletor_ligado, certame):
    identificar(client, "auditora", ["auditor"])
    pagina = client.get(reverse("interface:marco", args=[certame.edital.id, MARCO]))
    assert "As 2 listas estão prontas para classificar." in _texto(pagina)
    assert "/conducao/" not in pagina.content.decode()


def test_sem_a_derivacao_a_tabela_e_os_gestos_continuam(
    client, seletor_ligado, certame, monkeypatch
):
    """FR-17112: a orientação não leva a tela junto."""
    monkeypatch.setattr(andamento, "do_edital", lambda *_, **__: None)
    pagina = _tela(client, certame, OS_DOIS)
    assert pagina.context["agora"] is None
    assert "/conducao/ordenar" in pagina.content.decode()
    assert "As listas" in _texto(pagina)


@pytest.mark.parametrize(
    ("alimenta", "nome"), [("G", "Definir quem avança"), (None, "Definir até onde se chama")]
)
def test_o_nome_do_corte_e_um_so_em_toda_parte(montar, client, seletor_ligado, alimenta, nome):  # noqa: F811
    """FR-17108: no Centro, na condução, na conferência e na recusa do comando."""
    from processo_seletivo.shared.api.problems import DomainError

    c = montar([_de_nota("P", 1), _de_nota("G", 2)], alimenta=alimenta)
    c.ordenar(None, PPI)
    define = nome.removeprefix("Definir ")

    ator = ator_institucional("maria")
    (perfil,) = andamento.do_edital(c.edital, ator).perfis
    nomes = {p.nome for p in perfil.providencias if p.natureza == andamento.CORTE}
    assert nomes == {nome}
    assert nome in _texto(_tela(client, c, GESTOR))
    conferencia = client.post(
        reverse("interface:gesto-do-marco", args=[c.edital.id, MARCO, conducao.CORTAR])
    )
    assert f"{nome} em 2 listas" in _texto(conferencia)
    with pytest.raises(DomainError) as recusa:
        c.apurar(PPI)
    assert f"falta definir {define}" in recusa.value.detail
    assert conceitos.nome_do_corte(bool(alimenta)) == nome


def test_a_tela_nao_usa_os_termos_internos(client, seletor_ligado, certame):
    """UX-5601. O nome do marco é o que o Edital publica, e pode dizer o que quiser."""
    c = certame
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    texto = _texto(_tela(client, c, OS_DOIS)).lower()
    for termo in ("recorte", "obsolet", "ato vigente", "faixa", "deste marco", "do marco"):
        assert termo not in texto, termo
