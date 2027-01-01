"""As funções puras de "Minhas atividades" (160, T003; 196, T004): filtrar, fundir, agrupar,
ordenar, vencer e recortar.

**Sem banco**: as providências são montadas à mão, como a derivação as emitiria. O que se prende
aqui é que a página não decide "sua" — só filtra pela base e pelas famílias que cobre —, que o ato
com número nunca se junta, que só a data estrutural ordena e vence (D-011, D-012), e que o mesmo
ato sobre o mesmo objeto é uma linha, com as bases juntas (D-007).
"""

import uuid
from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import atividades as at
from processo_seletivo.interface import conceitos as c
from processo_seletivo.interface.providencias import Providencia

BRT = ZoneInfo("America/Sao_Paulo")


def edital(numero, ano=2026):
    return SimpleNamespace(id=uuid.uuid4(), number=str(numero), year=ano)


def prov(ato, *, natureza=a.ORDEM, situacao=a.PENDENTE, responsavel=a.CONDUZ, sua=True, **extra):
    return Providencia(
        natureza=natureza,
        chave=(natureza, ato),
        onde="Cefor",
        ato=ato,
        situacao=situacao,
        responsavel=responsavel,
        sua=sua,
        url="/gestao/x" if sua else "",
        lugar="Cefor",
        **extra,
    )


def linha(item, ed, *, base=at.PRESIDENCIA, indice=0, vencida=False):
    bases = base if isinstance(base, tuple) else (base,)
    return at.Linha(item, ed, bases, c.NOMES[c.CLASSIFICACAO], indice, vencida)


# --- o filtro da base (R-003) ---------------------------------------------------------------


def test_a_presidencia_fica_com_a_conducao_a_conferencia_e_a_formalizacao():
    """A formalização entrou na `196` (FR-9820), revendo a 7ª decisão do estudo."""
    itens = [
        prov("Emitir a ordem"),
        prov("Conferir os documentos de 1 convocação", natureza=a.CONFERIR, responsavel=a.CONFERE),
        prov("Publicar o resultado preliminar", natureza=a.RESULTADO, responsavel=a.PUBLICA),
        prov("Decidir 2 recursos", natureza=a.RECURSO, responsavel=a.JULGA),
        prov("Definir os documentos", natureza=a.FORMALIZACAO, responsavel=a.CONDUZ),
        prov("Avaliar 3 inscrições", natureza=a.AVALIAR, responsavel=a.AVALIA),
        prov("Emitir o corte", natureza=a.CORTE, sua=False),
    ]
    atos = [item.ato for item in at.da_presidencia(itens)]
    assert atos == [
        "Emitir a ordem",
        "Conferir os documentos de 1 convocação",
        "Definir os documentos",
    ]


def test_a_conferencia_por_alocacao_fica_so_com_o_perfil_alocado():
    perfil_a, perfil_b = str(uuid.uuid4()), str(uuid.uuid4())
    itens = [
        prov("Conferir A", natureza=a.CONFERIR, responsavel=a.CONFERE, perfil_id=perfil_a),
        prov("Conferir B", natureza=a.CONFERIR, responsavel=a.CONFERE, perfil_id=perfil_b),
        # Ao Gestor a derivação diz "sua" a condução inteira; a alocação não a alcança.
        prov("Emitir a ordem", perfil_id=perfil_a),
    ]
    assert [i.ato for i in at.da_conferencia(itens, {perfil_a})] == ["Conferir A"]
    assert [i.ato for i in at.da_conferencia(itens, None)] == ["Conferir A", "Conferir B"]


def test_a_espera_entra_qualquer_que_seja_o_papel_seguinte_menos_a_formalizacao():
    itens = [
        prov(
            "Publicar o resultado definitivo",
            natureza=a.RESULTADO,
            situacao=a.AGUARDA,
            responsavel=a.PUBLICA,
            sua=False,
            razao="O prazo de recurso aberto pela publicação corre até 17/11/2026",
        ),
        prov("Congelar a relação", situacao=a.IMPEDIDO, sua=False, quem_resolve=a.RETIFICA),
        prov("Exportar", natureza=a.FORMALIZACAO, situacao=a.AGUARDA, sua=False),
        prov("Emitir a ordem"),
    ]
    atos = [item.ato for item in at.esperas(itens)]
    assert atos == ["Publicar o resultado definitivo", "Congelar a relação"]


# --- o agrupamento entre Editais (R-006) ----------------------------------------------------


def test_o_mesmo_ato_sem_numero_junta_entre_editais():
    um, dois, tres = edital(1), edital(2), edital(3)
    vazia = prov(a.ATO_DA_ORDEM_VAZIA, lista_vazia=True)
    grupos = at.agrupar_entre_editais(
        [
            linha(vazia, um),
            linha(prov("Emitir o corte", natureza=a.CORTE), dois),
            linha(vazia, tres),
        ]
    )
    assert [(g.ato, g.quantos_editais) for g in grupos] == [
        (a.ATO_DA_ORDEM_VAZIA, 2),
        # O nome do ato, e não o termo do GPS (U2): o grupo mostra o que o Centro mostra.
        ("Definir até quem pode ser convocado", 1),
    ]
    assert [e.number for e in grupos[0].editais] == ["1", "3"]


def test_o_ato_com_numero_nunca_junta_nem_com_o_mesmo_numero():
    um, dois = edital(1), edital(2)
    convocar = prov("Convocar 3 titulares", natureza=a.CONVOCACAO)
    grupos = at.agrupar_entre_editais([linha(convocar, um), linha(convocar, dois)])
    assert [g.quantos_editais for g in grupos] == [1, 1]


def test_a_lista_vazia_nao_junta_com_a_lista_com_inscritos():
    um, dois = edital(1), edital(2)
    grupos = at.agrupar_entre_editais(
        [linha(prov("Emitir a ordem"), um), linha(prov("Emitir a ordem", lista_vazia=True), dois)]
    )
    assert len(grupos) == 2


def test_as_esperas_juntam_pela_razao_inteira_com_a_data():
    um, dois, tres = edital(1), edital(2), edital(3)

    def espera(data):
        return prov(
            "Publicar o resultado definitivo",
            natureza=a.RESULTADO,
            situacao=a.AGUARDA,
            responsavel=a.PUBLICA,
            sua=False,
            razao=f"O prazo de recurso aberto pela publicação corre até {data}",
        )

    grupos = at.agrupar_entre_editais(
        [
            linha(espera("17/11/2026"), um),
            linha(espera("17/11/2026"), dois),
            linha(espera("20/11/2026"), tres),
        ],
        espera=True,
    )
    assert [g.quantos_editais for g in grupos] == [2, 1]


# --- a ordem (R-007) ------------------------------------------------------------------------


def test_o_obsoleto_vem_primeiro_depois_o_edital_mais_antigo_e_a_data_nao_ordena():
    antigo, novo = edital(5, 2025), edital(1, 2026)
    cedo = datetime(2026, 11, 13, tzinfo=BRT)
    linhas = [
        linha(prov("Convocar 2 titulares", natureza=a.CONVOCACAO, ate=cedo), novo, indice=0),
        linha(prov("Emitir o corte", natureza=a.CORTE), antigo, indice=1),
        linha(prov("Emitir a ordem"), antigo, indice=0),
        linha(prov("Emitir a ordem sucessora", situacao=a.OBSOLETO), novo, indice=3),
    ]
    atos = [item.providencia.ato for item in at.ordenar(linhas)]
    assert atos == [
        "Emitir a ordem sucessora",
        "Emitir a ordem",
        "Emitir o corte",
        "Convocar 2 titulares",
    ]


# --- a avaliação pela carga (R-005) ----------------------------------------------------------


def test_a_avaliacao_sai_da_carga_com_a_frase_do_andamento_e_o_numero_da_mesa():
    ed = edital(7)
    etapa = uuid.uuid4()
    atribuicoes = [
        {"edital": ed, "etapa_id": etapa, "nome": "Prova objetiva"},
        {"edital": ed, "etapa_id": uuid.uuid4(), "nome": "Entrevista"},
    ]
    carga = {(ed.id, str(etapa)): {"pendentes": 5, "concluidas": 0, "total": 5}}
    linhas = at.linhas_de_avaliacao(atribuicoes, carga)
    assert len(linhas) == 1
    item = linhas[0].providencia
    assert item.ato == a.ato_de_avaliar(5) == "Avaliar 5 inscrições"
    assert item.url == f"/gestao/minhas-etapas/{ed.id}/{etapa}"
    assert linhas[0].base == at.ALOCACAO
    assert linhas[0].fase == c.NOMES[c.AVALIACAO]


# --- a marca só quando distingue (FR-6885) e o filtro por Edital (FR-6886) ------------------------


def test_com_uma_base_so_a_marca_vai_para_o_titulo():
    um = edital(1)
    so_presidencia = at.Atividades(requerem=at.agrupar_entre_editais([linha(prov("Emitir"), um)]))
    assert so_presidencia.base_unica == at.PRESIDENCIA
    assert so_presidencia.base_no_titulo == "pela presidência"

    misturada = at.Atividades(
        requerem=at.agrupar_entre_editais(
            [linha(prov("Emitir"), um), linha(prov("Conferir"), um, base=at.ALOCACAO)]
        )
    )
    assert misturada.base_unica is None
    assert misturada.base_no_titulo == ""


def atividades_em_dois_editais():
    um, dois = edital(1), edital(2)
    vazia = prov(a.ATO_DA_ORDEM_VAZIA, lista_vazia=True)
    espera = prov("Publicar", situacao=a.AGUARDA, sua=False, razao="até 17/11/2026")
    return (
        at.Atividades(
            requerem=at.agrupar_entre_editais(
                [
                    linha(vazia, um),
                    linha(vazia, dois),
                    linha(prov("Emitir o corte", natureza=a.CORTE), dois),
                ]
            ),
            aguardando_prazo=at.agrupar_entre_editais(
                [linha(espera, um, base=at.SEM_BASE)], espera=True
            ),
        ),
        um,
        dois,
    )


def test_o_filtro_mostra_so_o_edital_escolhido_e_o_grupo_so_com_ele():
    atividades, um, dois = atividades_em_dois_editais()
    filtrada, filtro, opcoes, _, resumo = at.filtrar(atividades, str(dois.id))

    assert filtro.edital == str(dois.id)
    assert [(o.texto, o.atos) for o in opcoes] == [("Edital 1/2026", 1), ("Edital 2/2026", 2)]
    assert [(g.ato, g.quantos_editais) for g in filtrada.requerem] == [
        (a.ATO_DA_ORDEM_VAZIA, 1),
        ("Definir até quem pode ser convocado", 1),
    ]
    assert filtrada.aguardando_prazo == []
    # O resumo é o de antes do filtro (FR-9850).
    assert (resumo.requerem, resumo.aguardando) == (3, 1)


def test_valor_invalido_ou_de_edital_alheio_mostra_tudo():
    atividades, _, _ = atividades_em_dois_editais()
    for valor in ("", None, "nao-e-uuid", str(uuid.uuid4())):
        filtrada, filtro, opcoes, _, _ = at.filtrar(
            atividades, valor, papel="inexistente", situacao="tudo", agrupar="x"
        )
        assert filtrada is atividades
        assert (filtro.edital, filtro.papel, filtro.situacao, filtro.agrupar) == ("", "", "", "")
        assert len(opcoes) == 2


def test_o_edital_mais_antigo_vem_primeiro_em_ordem_natural():
    """Revisão do #511: em ordem de texto, o 10/2026 vinha antes do 9/2026."""
    nove, dez, sim5, sim12 = edital("9"), edital("10"), edital("SIM05"), edital("SIM12")
    linhas = [linha(prov(f"Ato {e.number}"), e) for e in (sim12, dez, sim5, nove)]
    assert [li.edital.number for li in at.ordenar(linhas)] == ["9", "10", "SIM05", "SIM12"]


# --- a central de trabalho (196, T004) --------------------------------------------------------

AGORA = datetime(2026, 12, 17, 12, tzinfo=BRT)


def com_prazo(ato, dia, *, origem=a.ORIGEM_PERIODO_DA_ETAPA, **extra):
    return prov(ato, ate=datetime(2026, 12, dia, 23, tzinfo=BRT), origem=origem, **extra)


def test_so_a_data_estrutural_vence_e_so_na_situacao_a_praticar():
    """FR-9849, D-011: o período da Etapa e a publicação própria vencem; o resto, nunca."""
    um = edital(1)
    linhas = at.marcar_vencidas(
        [
            linha(com_prazo("Avaliar 3 inscrições", 15, natureza=a.AVALIAR), um),
            linha(
                com_prazo(
                    "Publicar o resultado preliminar de X", 10, origem=a.ORIGEM_PUBLICACAO_PROPRIA
                ),
                um,
            ),
            linha(com_prazo("Convocar", 10, origem=a.ORIGEM_PRAZO_DO_CANDIDATO), um),
            linha(com_prazo("Observar", 10, origem=a.ORIGEM_EXTRACAO), um),
            linha(com_prazo("Avaliar 2 inscrições", 24, natureza=a.AVALIAR), um),
            linha(com_prazo("Esperar", 10, situacao=a.AGUARDA, sua=False), um),
        ],
        AGORA,
    )
    assert [li.vencida for li in linhas] == [True, True, False, False, False, False]
    # A data de outra origem nem ordena: não é prazo de quem age (a decisão 007 da `160`).
    assert [li.prazo is not None for li in linhas] == [True, True, False, False, True, True]


def test_a_ordem_e_vencida_prazo_mais_proximo_e_so_entao_o_edital_mais_antigo():
    """FR-9833, D-012: a antiguidade do Edital é desempate; o *Obsoleto* antes do *Pendente*."""
    antigo, novo = edital(1, 2025), edital(9, 2026)
    linhas = at.marcar_vencidas(
        [
            linha(prov("Emitir a ordem"), antigo, indice=0),
            linha(prov("Emitir a sucessora", situacao=a.OBSOLETO), novo, indice=1),
            linha(com_prazo("Avaliar 5", 24, natureza=a.AVALIAR), novo, indice=2),
            linha(com_prazo("Avaliar 4", 20, natureza=a.AVALIAR), novo, indice=3),
            linha(com_prazo("Avaliar 3", 15, natureza=a.AVALIAR), novo, indice=4),
            linha(prov("Desde", desde=datetime(2026, 1, 1, tzinfo=BRT)), novo, indice=5),
        ],
        AGORA,
    )
    assert [li.providencia.ato for li in at.ordenar(linhas)] == [
        "Avaliar 3",
        "Avaliar 4",
        "Avaliar 5",
        "Emitir a sucessora",
        "Emitir a ordem",
        "Desde",
    ]


def test_o_mesmo_ato_sobre_o_mesmo_objeto_e_uma_linha_com_as_bases_juntas():
    """FR-9811, FR-9813, D-007: as atribuídas antes das disponíveis ao papel."""
    um = edital(1)
    item = prov("Publicar o resultado", natureza=a.RESULTADO)
    fundidas = at.fundir(
        [
            linha(item, um, base=at.GESTAO),
            linha(prov("Emitir o corte", natureza=a.CORTE), um),
            linha(item, um, base=at.PRESIDENCIA),
        ]
    )
    assert [li.providencia.ato for li in fundidas] == ["Publicar o resultado", "Emitir o corte"]
    assert fundidas[0].bases == (at.PRESIDENCIA, at.GESTAO)
    # Bases diferentes não se juntam no grupo entre Editais (FR-9834).
    dois = edital(2)
    grupos = at.agrupar_entre_editais(
        [linha(item, um, base=at.PRESIDENCIA), linha(item, dois, base=at.GESTAO)]
    )
    assert len(grupos) == 2


def test_a_decisao_condicional_fica_fora_da_contagem_e_o_impedido_fora_das_esperas():
    """FR-9825, FR-9830, FR-9832."""
    um = edital(1)
    atividades = at.Atividades(
        requerem=at.agrupar_entre_editais([linha(prov("Emitir a ordem"), um)]),
        se_preciso=at.agrupar_entre_editais(
            [linha(prov("Convocar a próxima pessoa da fila", condicional=True), um)]
        ),
        impedidas=at.agrupar_entre_editais(
            [linha(prov("Congelar", situacao=a.IMPEDIDO, sua=False), um)], espera=True
        ),
    )
    assert atividades.quantos_atos == 1
    assert atividades.quantas_se_preciso == 1
    assert len(atividades.para_fazer) == 2
    assert [g.situacao for g in atividades.em_espera] == [a.IMPEDIDO]
    _, _, _, _, resumo = at.filtrar(atividades)
    assert (resumo.requerem, resumo.impedidas, resumo.aguardando) == (1, 1, 0)


def test_o_resumo_e_os_filtros_so_aparecem_quando_ajudam():
    """FR-9850: mais de 5 linhas, ou mais de uma base."""
    um = edital(1)
    tres = at.Atividades(
        requerem=at.agrupar_entre_editais([linha(prov(f"Ato {n} x"), um) for n in "abc"])
    )
    assert not tres.mostra_resumo
    seis = at.Atividades(
        requerem=[at.Grupo([linha(prov(f"Ato {n}"), edital(n))]) for n in range(6)]
    )
    assert seis.mostra_resumo
    duas_bases = at.Atividades(
        requerem=at.agrupar_entre_editais(
            [
                linha(prov("Emitir"), um),
                linha(prov("Avaliar", natureza=a.AVALIAR), um, base=at.ALOCACAO),
            ]
        )
    )
    assert duas_bases.mostra_resumo


def test_o_filtro_de_papel_e_de_situacao_recortam_sem_mudar_o_resumo():
    """FR-9841, FR-9851."""
    um = edital(1)
    atividades = at.Atividades(
        requerem=at.agrupar_entre_editais(
            [
                linha(prov("Emitir"), um),
                linha(prov("Avaliar", natureza=a.AVALIAR), um, base=at.ALOCACAO),
            ]
        ),
        aguardando_prazo=at.agrupar_entre_editais(
            [linha(prov("Esperar", situacao=a.AGUARDA, sua=False), um, base=at.SEM_BASE)],
            espera=True,
        ),
    )
    so_alocacao, filtro, _, papeis, resumo = at.filtrar(atividades, papel=at.ALOCACAO.chave)
    assert filtro.papel == at.ALOCACAO.chave
    assert [o.valor for o in papeis] == [at.PRESIDENCIA.chave, at.ALOCACAO.chave]
    assert [g.ato for g in so_alocacao.requerem] == ["Avaliar"]
    assert so_alocacao.aguardando_prazo == []
    assert resumo.requerem == 2

    so_espera, filtro, _, _, _ = at.filtrar(atividades, situacao=at.AGUARDANDO)
    assert so_espera.requerem == [] and len(so_espera.aguardando_prazo) == 1
    assert "situacao=aguardando" in filtro.url()


def test_o_grupo_longo_mostra_oito_e_o_link_dos_outros():
    """FR-9852."""
    grupos = [at.Grupo([linha(prov(f"Ato {n}"), edital(n))]) for n in range(11)]
    atividades = at.Atividades(requerem=grupos)
    secoes = at.secoes(atividades, at.Filtro())
    assert len(secoes[at.REQUEREM].grupos) == at.LINHAS_POR_GRUPO
    assert secoes[at.REQUEREM].mais == 3
    assert "mostrar=requerem" in secoes[at.REQUEREM].url_do_mais
    aberta = at.secoes(atividades, at.Filtro(mostrar=at.REQUEREM))
    assert len(aberta[at.REQUEREM].grupos) == 11 and aberta[at.REQUEREM].mais == 0


def test_o_verbo_do_botao_e_o_da_frase_do_ato():
    """UX-1506: o verbo da tela de destino; sem verbo, "Abrir", e nunca um verbo inventado."""
    assert at.verbo_do_ato("Publicar o resultado") == "Publicar"
    assert at.verbo_do_ato("Conferir os documentos de 3 convocações") == "Conferir"
    assert at.verbo_do_ato("A validade termina em 20/12/2026. Prorrogue") == "Abrir"
