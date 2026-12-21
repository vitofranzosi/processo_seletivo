"""A composição do bloco "Quem faz o quê", pura (161, R-002).

Sem banco: o `Centro` e as `Bases` são montados à mão, para provar o que nenhum certame das fixtures
tem junto — a espera com data e origem, o impedimento com quem resolve, a Etapa governada na frente
Vagas e as fases vazias numa linha só.
"""

from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from django.template.loader import render_to_string

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import centro as ce
from processo_seletivo.interface import conceitos as c
from processo_seletivo.interface import quem_faz_o_que as qf
from processo_seletivo.interface import responsaveis as r
from processo_seletivo.interface.providencias import Providencia

ATE = datetime(2027, 3, 15, 12, tzinfo=ZoneInfo("America/Sao_Paulo"))


def _item(chave_da_fase, titulo, **campos):
    p = Providencia(
        natureza=campos.pop("natureza", a.RESULTADO), chave=(), onde="Cefor", ato=titulo, **campos
    )
    return ce.ItemDeProvidencia(p, chave_da_fase, None, titulo)


def _centro(providencias):
    fases = []
    for chave in c.CHAVES:
        fase = ce.Macrofase(chave, c.EM_CURSO)
        fase.providencias = [i for i in providencias if i.fase_chave == chave]
        fases.append(fase)
    return SimpleNamespace(fases=fases, passagem=None)


def _governada(eid):
    ponto = a.Ponto(a.ETAPA, "Heteroidentificação", a.GRUPO_DA_GOVERNADA, etapa={"id": eid})
    return SimpleNamespace(perfil={"id": "p1", "name": "Perfil"}, nome="Perfil", pontos=[ponto])


def _bases():
    return r.Bases(presidentes=[r.Pessoa("maria", "Maria")])


def test_a_espera_diz_a_data_com_a_origem_e_nao_quem_pode():
    """FR-6910 (R-5 da revisão de 21/12): a data vem com a frase da origem da `196`."""
    espera = _item(
        c.RESULTADO,
        "Publicar o resultado definitivo",
        situacao=a.AGUARDA,
        responsavel=a.PUBLICA,
        razao="aguarda o prazo de recurso",
        ate=ATE,
        origem=a.ORIGEM_PRAZO_RECURSAL,
    )
    bloco = qf.compor(_centro([espera]), _bases(), etapas=[], perfis=[])
    [linha] = bloco.frentes[0].linhas

    assert linha.quem is None and not linha.conta
    html = render_to_string(
        "interface/_quem_faz_o_que.html", {"quem_faz_o_que": bloco, "ator_subject": "maria"}
    )
    assert "Aguarda até 15/03/2027</span>" in html
    assert "Aguarda o prazo de recurso." in html
    assert "(prazo de recurso aberto pela publicação)" in html
    assert "Quem pode" not in html.split("Publicar o resultado definitivo", 1)[1].split("</li>")[0]


def test_o_impedimento_diz_quem_resolve_pela_derivacao():
    impedida = _item(
        c.CLASSIFICACAO,
        "Congelar a relação",
        natureza=a.RELACAO,
        situacao=a.IMPEDIDO,
        responsavel=a.CONDUZ,
        razao="a extração já passou",
        quem_resolve=a.RETIFICA,
    )
    bloco = qf.compor(_centro([impedida]), _bases(), etapas=[], perfis=[])
    html = render_to_string(
        "interface/_quem_faz_o_que.html", {"quem_faz_o_que": bloco, "ator_subject": "x"}
    )
    assert "Quem resolve: quem elabora Retificações." in html
    assert bloco.sem_ninguem == 0


def test_a_etapa_governada_fica_na_frente_vagas_e_as_vazias_numa_linha_so():
    """FR-6903, FR-6904: a regra de Etapa governada do Centro; nenhuma frente em silêncio."""
    etapas = [
        a.EtapaDoEdital("e-gov", "Heteroidentificação", frozenset()),
        a.EtapaDoEdital("e-prova", "Prova", frozenset()),
    ]
    bloco = qf.compor(_centro([]), _bases(), etapas=etapas, perfis=[_governada("e-gov")])

    por_fase = {f.fase.chave: [e.nome for e in f.etapas] for f in bloco.frentes}
    assert por_fase == {c.AVALIACAO: ["Prova"], c.VAGAS: ["Heteroidentificação"]}
    assert c.NOMES[c.RESULTADO] in bloco.sem_frente
    html = render_to_string(
        "interface/_quem_faz_o_que.html", {"quem_faz_o_que": bloco, "ator_subject": "maria"}
    )
    assert "Sem trabalho em aberto e sem base designada:" in html


def test_a_conferencia_sem_alocado_nao_conta():
    """D-008: a presidência confere."""
    conferir = _item(
        c.CONVOCACAO,
        "Conferir os documentos de 2 convocações",
        natureza=a.CONFERIR,
        situacao=a.PENDENTE,
        responsavel=a.CONFERE,
    )
    bloco = qf.compor(_centro([conferir]), _bases(), etapas=[], perfis=[])
    convocacao = next(f for f in bloco.frentes if f.fase.chave == c.CONVOCACAO)

    assert convocacao.conferencia == []
    assert [q.subject for q in convocacao.linhas[0].quem] == ["maria"]
    assert bloco.sem_ninguem == 0


def test_a_conferencia_sem_ninguem_leva_a_tela_que_aloca():
    """FR-6909, R-010 (code review do #660): sem presidência e sem alocado, a linha e a base da
    conferência levam a Alocação, a quem pode alocar."""
    conferir = _item(
        c.CONVOCACAO,
        "Conferir os documentos de 2 convocações",
        natureza=a.CONFERIR,
        situacao=a.PENDENTE,
        responsavel=a.CONFERE,
    )
    bloco = qf.compor(
        _centro([conferir]), r.Bases(), etapas=[], perfis=[], urls={"alocacoes": "/alocar"}
    )
    convocacao = next(f for f in bloco.frentes if f.fase.chave == c.CONVOCACAO)

    [linha] = convocacao.linhas
    assert linha.sem_ninguem and linha.url_da_base == "/alocar"
    assert convocacao.url_da_conferencia == "/alocar"
    html = render_to_string(
        "interface/_quem_faz_o_que.html", {"quem_faz_o_que": bloco, "ator_subject": "x"}
    )
    assert '<a href="/alocar#conferencia-titulo">Alocar à conferência</a>' in html
    assert "a presidência confere" not in html, "não há presidência"
    assert "só ela registra o desfecho" not in html


def test_com_o_processo_encerrado_a_falta_de_presidencia_nao_e_alerta():
    """Caso-limite da spec (code review do #660): a comissão não pratica mais nada."""
    bloco = qf.compor(_centro([]), r.Bases(), etapas=[], perfis=[], ativo=False)
    html = render_to_string(
        "interface/_quem_faz_o_que.html", {"quem_faz_o_que": bloco, "ator_subject": "x"}
    )
    assert "Comissão sem presidência" not in html
    assert qf.NOTA_SEM_PRESIDENCIA not in html
    assert qf.PROCESSO_ENCERRADO in html
    assert bloco.sem_ninguem == 0


def test_com_o_processo_encerrado_a_conferencia_nao_oferece_alocar():
    """Code review do #660: o comando de alocar recusaria; a frase fica neutra."""
    conferir = _item(
        c.CONVOCACAO,
        "Conferir os documentos de 2 convocações",
        natureza=a.CONFERIR,
        situacao=a.PENDENTE,
        responsavel=a.CONFERE,
    )
    bloco = qf.compor(
        _centro([conferir]), _bases(), etapas=[], perfis=[], ativo=False, urls={"alocacoes": "/a"}
    )
    convocacao = next(f for f in bloco.frentes if f.fase.chave == c.CONVOCACAO)
    assert convocacao.url_da_conferencia == ""
    html = render_to_string(
        "interface/_quem_faz_o_que.html", {"quem_faz_o_que": bloco, "ator_subject": "x"}
    )
    assert "Alocar à conferência" not in html
    assert "Ninguém está alocado à conferência." in html
    assert "a presidência confere" not in html


def test_sem_presidencia_o_desfecho_nao_nomeia_a_presidencia():
    """Code review do #660: com alocados e sem presidência, a frase não a nomeia (D-011)."""
    conferir = _item(
        c.CONVOCACAO,
        "Conferir os documentos de 2 convocações",
        natureza=a.CONFERIR,
        situacao=a.PENDENTE,
        responsavel=a.CONFERE,
    )
    bases = r.Bases(conferencia=[(r.Pessoa("ana", "Ana"), None)])
    bloco = qf.compor(_centro([conferir]), bases, etapas=[], perfis=[])
    html = render_to_string(
        "interface/_quem_faz_o_que.html", {"quem_faz_o_que": bloco, "ator_subject": "x"}
    )
    assert "continua com quem conduz a comissão — quem tem a permissão de gestão." in html
    assert "A presidência também confere" not in html
