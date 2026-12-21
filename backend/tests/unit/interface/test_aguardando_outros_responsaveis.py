"""As funções puras e a linha de "Aguardando outros responsáveis" (200, T004, T009).

**Sem banco**: as providências são montadas como a derivação as emitiria, e as bases do Edital
como o resolvedor da `161` as devolveria. O que se prende aqui é que o grupo só filtra a marca da
derivação (D-001), que os nomes saem de `Bases.quem_pratica` e a ausência, da frase da `161`
(FR-10309, FR-10310), que a linha leva à frente do bloco no Centro (FR-10312), e o que a linha
nunca diz (FR-10314, FR-10315, SC-4106).
"""

import re
import uuid
from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from django.template.loader import render_to_string

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import atividades as at
from processo_seletivo.interface import conceitos as c
from processo_seletivo.interface import providencias as p
from processo_seletivo.interface import responsaveis as r

BRT = ZoneInfo("America/Sao_Paulo")
AGORA = datetime(2026, 12, 21, 10, tzinfo=BRT)
ETAPA = str(uuid.uuid4())


def edital(numero="SIM08"):
    return SimpleNamespace(id=uuid.uuid4(), number=numero, year=2026)


def prov(ato, *, natureza=a.RECURSO, responsavel=a.JULGA, sua=False, chave=None, **extra):
    return p.Providencia(
        natureza=natureza,
        chave=chave or (natureza, ato),
        onde="Recursos",
        lugar="Recursos",
        ato=ato,
        situacao=extra.pop("situacao", a.PENDENTE),
        responsavel=responsavel,
        sua=sua,
        **extra,
    )


def pessoa(subject, nome=""):
    return r.Pessoa(subject, nome or subject)


def linhas(itens, bases=None, ed=None):
    return at.linhas_com_outros(
        itens, ed or edital(), at.PRESIDENCIA, set(), bases=bases or r.Bases(), agora=AGORA
    )


# --- quais providências (FR-10303, FR-10305, D-001) -----------------------------------------


def test_o_grupo_e_so_o_que_a_derivacao_marca_de_outro_papel_e_nao_condicional():
    itens = [
        prov("Decidir 1 recurso"),
        prov("Publicar o resultado", natureza=a.RESULTADO, responsavel=a.PUBLICA),
        prov("Emitir a ordem", natureza=a.ORDEM, responsavel=a.CONDUZ, sua=True),
        prov("Publicar o definitivo", responsavel=a.PUBLICA, situacao=a.AGUARDA),
        prov("Publicar o preliminar", responsavel=a.PUBLICA, situacao=a.IMPEDIDO),
        prov("Retificar, se for preciso", responsavel=a.RETIFICA, condicional=True),
    ]
    assert [item.grupo for item in itens[:2]] == [p.DE_OUTRO, p.DE_OUTRO]
    assert [item.ato for item in at.de_outros(itens)] == [
        "Decidir 1 recurso",
        "Publicar o resultado",
    ]


def test_a_linha_leva_ao_centro_do_edital_na_frente_do_bloco():
    ed = edital()
    [recurso, avaliar] = linhas(
        [
            prov("Decidir 1 recurso"),
            prov(
                "Avaliar 8 inscrições distribuídas",
                natureza=a.AVALIAR,
                responsavel=a.AVALIA,
                chave=("etapa", ETAPA),
            ),
        ],
        ed=ed,
    )
    assert recurso.ver_no_centro == f"/gestao/editais/{ed.id}/?quem=1#qf-{c.RESULTADO}"
    assert avaliar.ver_no_centro == f"/gestao/editais/{ed.id}/?quem=1#qf-{c.AVALIACAO}"
    assert avaliar.fase == c.NOMES[c.AVALIACAO]
    assert recurso.bases == (at.PRESIDENCIA,), "o filtro por papel põe o grupo na condução"


# --- quem tem a mão (FR-10309, FR-10310, FR-10311) -------------------------------------------


def test_os_nomes_saem_do_resolvedor_e_a_ausencia_da_frase_da_161():
    bases = r.Bases(
        presidentes=[pessoa("treino.presidencia")],
        alocados={ETAPA: [(pessoa("treino.avaliacao1", "Avaliação Um"), 1)]},
        por_papel={a.PUBLICA: [pessoa("ana", "Ana Publicadora")], a.JULGA: []},
    )
    [recurso, resultado, avaliar] = linhas(
        [
            prov("Decidir 1 recurso"),
            prov("Publicar o resultado", natureza=a.RESULTADO, responsavel=a.PUBLICA),
            prov(
                "Avaliar 8 inscrições distribuídas",
                natureza=a.AVALIAR,
                responsavel=a.AVALIA,
                chave=("etapa", ETAPA),
            ),
        ],
        bases,
    )
    assert recurso.quem == []
    assert recurso.falta == "nenhum vínculo de Julgador de recursos registrado na unidade"
    assert [(q.nome, q.texto_das_bases) for q in resultado.quem] == [
        ("Ana Publicadora", "papel Publicador na unidade")
    ]
    assert [q.nome for q in avaliar.quem] == ["Avaliação Um"]
    assert not resultado.falta and not avaliar.falta


def test_o_ato_que_ja_traz_os_nomes_nao_os_repete_e_o_papel_sem_base_nao_nomeia():
    """Na Etapa restrita, a derivação escreve de quem faltam os pareceres (171): a linha não os
    repete. "Quem age na Retificação" não tem base no resolvedor: só o papel."""
    bases = r.Bases(alocados={ETAPA: [(pessoa("treino.avaliacao1"), 1)]})
    [restrita, retificacao] = linhas(
        [
            prov(
                "Avaliar 3 inscrições distribuídas; faltam 3 pareceres: treino.avaliacao1 3",
                natureza=a.AVALIAR,
                responsavel=a.AVALIA,
                chave=("etapa", ETAPA),
            ),
            prov("Homologar a Retificação", natureza="retificacao", responsavel=a.RETIFICACAO),
        ],
        bases,
    )
    assert restrita.quem is None and not restrita.falta
    assert retificacao.quem is None and not retificacao.falta


def test_a_etapa_sem_alocado_diz_a_ausencia_da_etapa():
    [avaliar] = linhas(
        [
            prov(
                "Avaliar 2 inscrições distribuídas",
                natureza=a.AVALIAR,
                responsavel=a.AVALIA,
                chave=("etapa", ETAPA),
            )
        ]
    )
    assert avaliar.quem == [] and avaliar.falta == "nenhum membro alocado a esta Etapa"


# --- a linha renderizada (UX-2000 a UX-2003, FR-10312 a FR-10315) ---------------------------


def html_do_grupo(linhas_, ator_subject=""):
    grupo = at.Grupo(linhas_)
    return render_to_string(
        "interface/_atividade_com_outros.html", {"grupo": grupo, "ator_subject": ator_subject}
    )


def texto(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def test_a_linha_diz_com_quem_e_leva_ao_centro_sem_ser_link_de_ato():
    bases = r.Bases(por_papel={a.JULGA: []})
    [recurso] = linhas([prov("Decidir 1 recurso")], bases)
    html = html_do_grupo([recurso])

    assert "Com outro papel" in texto(html)
    assert '<strong class="ato-da-atividade">Decidir 1 recurso</strong>' in html
    assert "com quem julga recursos" in texto(html)
    assert "! nenhum vínculo de Julgador de recursos registrado na unidade" in texto(html)
    assert re.findall(r'href="([^"]+)"', html) == [recurso.ver_no_centro]
    assert 'class="botao' not in html, "nenhum botão de ato (FR-10312)"


def test_os_nomes_vem_pelo_nome_e_quem_le_e_voce():
    bases = r.Bases(
        alocados={
            ETAPA: [(pessoa("treino.presidencia", "Presidência"), 1), (pessoa("b", "Beatriz"), 2)]
        }
    )
    [avaliar] = linhas(
        [
            prov(
                "Avaliar 4 inscrições distribuídas",
                natureza=a.AVALIAR,
                responsavel=a.AVALIA,
                chave=("etapa", ETAPA),
            )
        ],
        bases,
    )
    lido = texto(html_do_grupo([avaliar], ator_subject="treino.presidencia"))
    assert "com os avaliadores alocados você; Beatriz" in lido


def test_a_data_passada_se_diz_no_passado_e_nunca_como_vencida_nem_ate():
    fim = datetime(2026, 12, 15, 23, 59, tzinfo=BRT)
    avaliar = prov(
        "Avaliar 8 inscrições distribuídas",
        natureza=a.AVALIAR,
        responsavel=a.AVALIA,
        chave=("etapa", ETAPA),
        ate=fim,
        origem=a.ORIGEM_PERIODO_DA_ETAPA,
    )
    [passada] = linhas([avaliar])
    assert passada.passou and not passada.vencida
    lido = texto(html_do_grupo([passada])).lower()
    assert "terminou em 15/12 período da etapa, no cronograma" in lido
    for proibida in ("vencid", "até ", "atrasad", "seu prazo", "prazo da comissão", "parado"):
        assert proibida not in lido, proibida

    [futura] = at.linhas_com_outros(
        [avaliar],
        edital(),
        at.PRESIDENCIA,
        set(),
        bases=r.Bases(),
        agora=datetime(2026, 12, 1, tzinfo=BRT),
    )
    assert "termina em 15/12" in texto(html_do_grupo([futura]))


def test_o_mesmo_ato_em_dois_editais_e_uma_linha_com_quem_em_cada_um():
    um, dois = edital("SIM08"), edital("SIM12")
    bases = r.Bases(por_papel={a.JULGA: [pessoa("j", "Joana")]})
    linhas_ = [
        *at.linhas_com_outros(
            [prov("Decidir recursos")], um, at.PRESIDENCIA, set(), bases=bases, agora=AGORA
        ),
        *at.linhas_com_outros(
            [prov("Decidir recursos")], dois, at.PRESIDENCIA, set(), bases=r.Bases(), agora=AGORA
        ),
    ]
    [grupo] = at.agrupar_entre_editais(linhas_)
    assert grupo.quantos_editais == 2
    lido = texto(html_do_grupo(grupo.linhas))
    assert "2 Editais" in lido
    assert "Edital SIM08/2026" in lido and "Joana" in lido
    assert "Edital SIM12/2026" in lido and "nenhum vínculo de Julgador de recursos" in lido
    assert lido.count("Ver no Centro") == 2


# --- O grupo não muda a MA-1 (code review do #664) ------------------------------------------


def _linha_propria(ed, base=at.ALOCACAO):
    item = prov(
        "Avaliar 2 inscrições",
        natureza=a.AVALIAR,
        responsavel=a.AVALIA,
        sua=True,
        chave=("etapa", ETAPA, a.AVALIAR),
    )
    return at.Linha(item, ed, (base,), c.NOMES[c.AVALIACAO], 0)


def test_a_base_unica_e_o_titulo_sao_so_do_trabalho_da_pessoa():
    """A presidência com uma linha própria pela alocação e linhas no grupo: a MA-1 diz "pela
    alocação" como dizia, sem a pílula, e o resumo não aparece por causa do grupo."""
    um, dois = edital("SIM05"), edital("SIM08")
    atividades = at.Atividades(
        requerem=[at.Grupo([_linha_propria(um)])],
        com_outros=at.agrupar_entre_editais(linhas([prov("Decidir 1 recurso")], ed=dois)),
        preside=True,
    )
    assert atividades.bases == [at.ALOCACAO]
    assert atividades.base_unica == at.ALOCACAO
    assert atividades.base_no_titulo == "pela alocação"
    assert not atividades.mostra_resumo
    assert atividades.bases_com_outros == [at.PRESIDENCIA]


def test_o_seletor_diz_so_com_outros_responsaveis_e_nao_so_em_espera_nem_zero_atos():
    um, dois = edital("SIM05"), edital("SIM08")
    atividades = at.Atividades(
        requerem=[at.Grupo([_linha_propria(um)])],
        com_outros=at.agrupar_entre_editais(linhas([prov("Decidir 1 recurso")], ed=dois)),
        preside=True,
    )
    _, _, editais, papeis, resumo = at.filtrar(atividades)
    por_edital = {o.texto: (o.atos, o.so_com_outros, o.com_outros) for o in editais}
    assert por_edital == {"Edital SIM05/2026": (1, False, 0), "Edital SIM08/2026": (0, True, 1)}
    por_papel = {o.valor: (o.atos, o.so_com_outros) for o in papeis}
    assert por_papel == {at.ALOCACAO.chave: (1, False), at.PRESIDENCIA.chave: (0, True)}
    assert resumo.com_outros == 1

    filtradas, *_ = at.filtrar(atividades, papel=at.PRESIDENCIA.chave)
    assert not filtradas.requerem and filtradas.com_outros, "o grupo é da base da condução"


def test_o_limiar_de_agrupar_por_edital_nao_conta_o_grupo():
    ed = edital()
    com_outros = [
        at.Grupo(linhas([prov(f"Decidir recurso {n}", chave=(a.RECURSO, str(n)))], ed=ed))
        for n in range(at.AGRUPAR_POR_EDITAL_A_PARTIR_DE)
    ]
    atividades = at.Atividades(com_outros=com_outros, preside=True)
    assert atividades.quantas_com_outros == at.AGRUPAR_POR_EDITAL_A_PARTIR_DE
    assert not at.pode_agrupar_por_edital(atividades)
