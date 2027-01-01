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
    } | dict.fromkeys(agora_na_classificacao.DO_SORTEIO, conducao.ORDENAR)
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
    assert [acao.titulo for acao in agora.tambem] == ["Definir quem avança para G, em 2 listas"]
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
    ("alimenta", "nome"),
    [("G", "Definir quem avança"), (None, "Definir até quem pode ser convocado")],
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


# --- o que a revisão independente achou ----------------------------------------------------------


def _mudar_a_nota(c, pessoa, pontuacao, protocolo="REC-2026-TESTE001"):
    from processo_seletivo.resultados.models import ResultadoEtapa
    from tests.fixtures.recursos import deferir_corrigindo

    deferir_corrigindo(
        ResultadoEtapa.vigentes.get(inscricao=pessoa, etapa_id=ETAPAS["P"]),
        versao=c.edital.versoes_consolidadas.latest("materialized_at"),
        pontuacao=pontuacao,
        consequencia="HABILITADA",
        protocolo=protocolo,
    )


def test_refazer_uma_lista_nao_tira_o_gesto_das_outras(client, seletor_ligado, certame):
    """Com a ampla por refazer e a PPI sem classificação, "Classificar" sumia da tela."""
    c = certame
    c.ordenar(None)
    _mudar_a_nota(c, c.ampla[1], "99.0000")

    agora = _confere(client, c)

    titulos = [acao.titulo for acao in (agora.acao, *agora.tambem)]
    assert titulos == ["Refazer a classificação: Ampla concorrência", "Classificar 1 lista"]
    assert agora.tambem[0].quais == "Pretos, pardos e indígenas"
    assert "/conducao/ordenar" in _tela(client, c, GESTOR).content.decode()


def test_o_corte_por_refazer_nao_e_dito_como_nunca_feito(client, seletor_ligado, certame):
    """A frase dizia "Falta o corte vigente está para trás.", e que faltava definir."""
    from tests.integration.ocupacao.test_atos_antes_da_hora import _refazer

    c = certame
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    _mudar_a_nota(c, c.ampla[1], "99.0000")

    _confere(client, c)
    agora = _tela(client, c, GESTOR).context["agora"]
    # Com a classificação por refazer, o corte dela não é oferecido: o comando o recusaria.
    assert agora.frase == "Ampla concorrência: a classificação precisa ser refeita."
    assert [acao.operacao for acao in (agora.acao, *agora.tambem)] == [conducao.ORDENAR]
    # As vagas da ampla, o comando aceita definir; as da PPI passariam à ampla, e ele recusa (265).
    assert [(x.operacao, x.quais) for x in agora.outras] == [
        (conducao.APURAR, "Ampla concorrência")
    ]

    _refazer_so_a_ordem(c)
    for papeis in (GESTOR, PUBLICA):
        agora = _tela(client, c, papeis).context["agora"]
        assert agora.frase == "Ampla concorrência: quem avança precisa ser redefinido."
        assert "está para trás" not in _texto(_tela(client, c, papeis))
    _refazer(c, MARCO, None)
    assert "precisa" not in _tela(client, c, GESTOR).context["agora"].frase


def _refazer_so_a_ordem(c):
    from processo_seletivo.classificacao.application.calculo import calcular_ordem
    from processo_seletivo.classificacao.application.emissao import (
        assinatura_da_proposta,
        emitir_ordem,
    )
    from processo_seletivo.classificacao.application.selectors import ato_vigente

    proposta = calcular_ordem(edital=c.edital, **c._recorte(None))
    vigente = ato_vigente(edital=c.edital, marco_id=MARCO, lista_id=None)
    c._ato(
        emitir_ordem,
        **c._recorte(None),
        confirmacao_do_calculo=assinatura_da_proposta(proposta, ato_vigente=vigente),
        motivo="Nota corrigida",
    )


def test_sem_resultado_nenhum_nao_se_oferece_classificar_antes(montar, client, seletor_ligado):  # noqa: F811
    """A tela dizia "sai só com quem já tem resultado", e a conferência recusava todas."""
    c = montar([_de_nota("P", 1), _de_nota("G", 2)], notas=(None,) * 5)
    agora = _tela(client, c, GESTOR).context["agora"]
    assert agora.frase == "Ainda não é hora de classificar."
    assert agora.complemento == "Faltam os resultados de P."
    assert agora.outras == []


@pytest.mark.parametrize("situacao", ["ENCERRADO", "CANCELADO"])
def test_com_o_processo_terminado_a_tela_so_consulta(client, seletor_ligado, certame, situacao):
    from processo_seletivo.processos.models import ProcessoSeletivo

    ProcessoSeletivo.objects.filter(pk=certame.processo.pk).update(status=situacao)
    pagina = _tela(client, certame, OS_DOIS)
    agora = pagina.context["agora"]
    assert agora.frase == f"O Processo está {situacao.lower()}."
    assert (agora.acao, agora.outras, agora.com_outros) == (None, [], [])
    assert "/conducao/" not in pagina.content.decode()


def test_com_o_processo_terminado_quem_publica_ainda_divulga(client, seletor_ligado, certame):
    """256, FR-16005: sem prazo de recurso a abrir, o comando aceita. Os atos da comissão, não."""
    from processo_seletivo.processos.models import ProcessoSeletivo

    certame.ordenar(None, PPI)
    ProcessoSeletivo.objects.filter(pk=certame.processo.pk).update(status="ENCERRADO")

    (publicar,) = _tela(client, certame, OS_DOIS).context["agora"].outras
    assert publicar.operacao == conducao.PUBLICAR
    assert _tela(client, certame, GESTOR).context["agora"].outras == []


def test_depois_do_fim_o_resultado_refeito_nao_se_oferece():
    """Com recurso cabível, republicar abriria prazo novo, e o comando recusa (256)."""
    from types import SimpleNamespace

    from processo_seletivo.interface.agora_na_classificacao import Lista, _Leitura

    def lista(nome, situacao):
        resultado = andamento.Celula(situacao, divulgado=andamento.PRELIMINAR)
        feita = andamento.Celula(andamento.FEITO)
        celulas = {conducao.ORDENAR: feita, conducao.PUBLICAR: resultado}
        return Lista(nome, celulas, {}, nome)

    leitura = object.__new__(_Leitura)
    leitura.__dict__.update(
        marco={"appealWindow": {"admits": True}},
        gestos={conducao.PUBLICAR},
        listas=[lista("Ampla", andamento.OBSOLETO), lista("PPI", andamento.PENDENTE)],
        estado_final="encerrado",
        avanca=False,
        etapa="",
        atual=SimpleNamespace(),
    )

    publicar = leitura._publicar_depois_do_fim()
    assert (publicar.titulo, publicar.quais) == ("Publicar o resultado de 1 lista", "PPI")


def test_as_outras_acoes_sao_as_que_a_conferencia_praticaria(client, seletor_ligado, certame):
    """Em cada estado, as listas de cada ação recolhida são aceitas pela conferência do gesto."""
    c = certame
    conteudo = c.edital.versoes_consolidadas.latest("materialized_at").content
    (perfil,) = conteudo["profiles"]
    (marco,) = perfil["classificationMilestones"]
    nomes = {None: "Ampla concorrência", PPI: "Pretos, pardos e indígenas"}

    def conferir():
        for acao in _tela(client, c, GESTOR).context["agora"].outras:
            aceitas = conducao.listas_que_aceitam(c.edital, conteudo, perfil, marco, acao.operacao)
            ditas = acao.quais or " e ".join(nomes.values())
            assert aceitas and all(nome in ditas for nome in map(nomes.get, aceitas)), acao
            assert ditas.count(" e ") <= 2

    conferir()
    c.ordenar(None)
    _mudar_a_nota(c, c.ampla[1], "99.0000")
    conferir()
    c.ordenar(PPI)
    conferir()
    c.cortar(PPI)
    conferir()


def test_a_lista_vazia_que_espera_recurso_nao_se_oferece(montar, client, seletor_ligado):  # noqa: F811
    from tests.integration.ocupacao.test_atos_antes_da_hora import _recorre, _todas_eliminadas

    c = _todas_eliminadas(montar)
    _recorre(c, c.ppi[0], "X")
    c.ordenar(None)

    agora = _tela(client, c, GESTOR).context["agora"]

    assert agora.complemento == (
        "Falta classificar Pretos, pardos e indígenas. 1 inscrição desta lista ainda espera a "
        "decisão do recurso."
    )
    assert conducao.ORDENAR not in [acao.operacao for acao in agora.outras]


def test_o_sorteio_por_anular_nao_e_dito_como_por_fazer(montar, client, seletor_ligado):  # noqa: F811
    from processo_seletivo.sorteios.application.relacao import publicar_relacao

    c = montar([_de_nota("P", 1), _de_nota("G", 2)], le="P", sorteia_quem_passou_em="P", alvo=3)
    c.sortear(None, PPI)
    c._ato(publicar_relacao, **c._recorte(PPI), motivo="Extração retificada")

    agora = _tela(client, c, GESTOR).context["agora"]

    assert agora.frase == "Pretos, pardos e indígenas: o sorteio precisa ser refeito."


def test_no_sorteio_a_acao_leva_ao_sorteio_em_cada_passo(montar, client, seletor_ligado):  # noqa: F811
    """Congelar a relação é a primeira do Centro, e a tela não trazia ação nenhuma."""
    c = montar([_de_nota("P", 1), _de_nota("G", 2)], le="P", sorteia_quem_passou_em="P", alvo=3)
    agora = _confere(client, c)
    assert agora.acao.operacao == conducao.ORDENAR
    assert "/sorteio" in agora.acao.url
    for papeis in (GESTOR, PUBLICA):
        agora = _tela(client, c, papeis).context["agora"]
        ditos = [agora.frase, agora.complemento, *agora.com_outros, *(n for _, n in agora.colunas)]
        assert "classific" not in " ".join(ditos).lower()

    c.sortear(None, PPI)
    assert _confere(client, c).frase.startswith("As 2 listas estão sorteadas.")


def test_com_tudo_feito_a_tela_diz_o_proximo_lugar(montar, client, seletor_ligado):  # noqa: F811
    c = montar([_de_nota("P", 1)], alimenta=None, reversao="ON_EXHAUSTION")
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.apurar(None)
    c.apurar(PPI)

    pagina = _tela(client, c, GESTOR)
    agora = pagina.context["agora"]

    assert agora.frase == "As vagas estão definidas."
    assert agora.acao is None
    assert agora.proximo.natureza == andamento.CONVOCACAO
    assert agora.proximo.url in pagina.content.decode()
    # Este Edital diz que não cabe recurso: a tela não anuncia prazo que não existe.
    assert "recurso" not in _tela(client, c, PUBLICA).context["agora"].depois
