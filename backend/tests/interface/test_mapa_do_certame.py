"""O mapa do certame na Revisão (199, US4, FR-10126 a FR-10135, FR-10144, FR-10146).

Os três cenários do protótipo da COMP-1 (corte para a entrevista, verificação com três listas,
sorteio com reserva), montados como conteúdo, e o mapa lido deles. **O protótipo não foi gerado pelo
GPS**: onde o mapa difere dele, quem manda é a `jornada()` (SC-3905), e a divergência está dita no
teste.
"""

import pytest
from django.urls import reverse

from processo_seletivo.editais.domain import modelos_de_etapa
from processo_seletivo.interface import mapa_do_certame
from processo_seletivo.interface.mapa_do_certame import CORTE, ELIMINA, MOVE

PERFIL = "aaaaaaaa-0000-4000-8000-000000199201"
E1, E2, E3 = (f"aaaaaaaa-0000-4000-8000-00000019921{i}" for i in range(1, 4))
M1, M2 = (f"aaaaaaaa-0000-4000-8000-00000019922{i}" for i in range(1, 3))
EV = "aaaaaaaa-0000-4000-8000-0000001992{:02d}"


def _evento(numero, inicio, fim=None, **extras):
    return {
        "id": EV.format(numero),
        "type": extras.pop("type", "Avaliação"),
        "description": extras.pop("description", f"Evento {numero}"),
        "startAt": f"{inicio}T08:00:00-03:00",
        "endAt": f"{fim}T18:00:00-03:00" if fim else None,
        "order": numero,
        "isRegistrationPeriod": False,
        "shownInPdf": True,
        "stageResult": None,
        **extras,
    }


def _etapa(identidade, nome, ordem, forma, **extras):
    return {
        "id": identidade,
        "name": nome,
        "order": ordem,
        "forma": forma,
        "eliminatory": False,
        "classificatory": False,
        "minimumScore": None,
        "maximumScore": None,
        "weight": None,
        "modalityCodes": None,
        "unfavorableOutcomeEffect": None,
        "absenceEffect": None,
        "ownResultPublication": False,
        "evaluationsPerRegistration": None,
        "criteria": [],
        "rotuloFavoravel": None,
        "rotuloDesfavoravel": None,
        "scheduleEventId": None,
        **extras,
    }


def _analise_documental():
    return _etapa(
        E1,
        "Análise documental",
        1,
        "DECISORIA",
        eliminatory=True,
        rotuloFavoravel="Deferido",
        rotuloDesfavoravel="Indeferido",
        scheduleEventId=EV.format(2),
    )


def _titulos(ordem=2):
    return _etapa(
        E2,
        "Prova de Títulos",
        ordem,
        "PONTUADA",
        classificatory=True,
        weight="1",
        maximumScore="58",
        scheduleEventId=EV.format(2),
    )


def _marco(identidade, nome, etapas, regra=None, dias=3, **extras):
    return {
        "id": identidade,
        "code": nome[:3].upper(),
        "name": nome,
        "orderProduction": "POR_PONTUACAO",
        "stages": etapas,
        "operation": "SOMA_PONDERADA",
        "normalization": "NENHUMA",
        "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
        "tiebreakers": [],
        "cutRule": regra,
        "appealWindow": {"admits": True, "durationDays": dias, "unit": "DIAS_CORRIDOS"},
        **extras,
    }


def _conteudo(etapas, marcos, eventos, modalidades=()):
    return {
        "stages": etapas,
        "schedule": [
            _evento(
                1,
                "2027-01-05",
                "2027-01-19",
                type="INSCRICAO",
                description="Período de inscrições",
                isRegistrationPeriod=True,
            ),
            *eventos,
        ],
        "profiles": [
            {
                "id": PERFIL,
                "code": "ASP",
                "name": "Assistente Pedagógico",
                "competitionModalities": list(modalidades),
                "classificationMilestones": marcos,
                "callForm": "PUBLICATION",
                "immediateVacancies": 2,
            }
        ],
    }


def _ler(conteudo, pendencias=(), registros=None):
    return mapa_do_certame.mapa(conteudo, list(pendencias), registros or {}, lambda item: "/x")


def _sequencia(mapa):
    return [(ponto.tipo, ponto.titulo) for ponto in mapa["perfis"][0]["pontos"]]


# --- corte para a entrevista ----------------------------------------------------------------


def _corte_e_entrevista():
    entrevista = _etapa(
        E3,
        "Entrevista",
        3,
        "PONTUADA",
        eliminatory=True,
        classificatory=True,
        minimumScore="60",
        maximumScore="100",
        weight="2",
        scheduleEventId=EV.format(3),
    )
    regra_m1 = {
        "targetKind": "FIXED",
        "targetCount": 6,
        "surplusCount": 0,
        "tieOutcome": "ADMITS_SURPLUS",
        "governedStage": E3,
        "continuation": "NONE",
    }
    return _conteudo(
        [_analise_documental(), _titulos(), entrevista],
        [
            _marco(M1, "Classificação para a entrevista", [E2], regra_m1, dias=2),
            _marco(M2, "Classificação final", [E2, E3]),
        ],
        [_evento(2, "2027-01-22", "2027-01-27"), _evento(3, "2027-02-02")],
    )


def test_a_sequencia_e_a_da_jornada():
    """FR-10127: Inscrição, as Etapas e os marcos na ordem da `jornada()`, a Condução no fim."""
    assert _sequencia(_ler(_corte_e_entrevista())) == [
        ("inscricao", "Período de inscrições"),
        ("etapa", "Análise documental"),
        ("etapa", "Prova de Títulos"),
        ("marco", "Classificação para a entrevista"),
        ("etapa", "Entrevista"),
        ("marco", "Classificação final"),
        ("conducao", "Convocação para as vagas"),
    ]


def test_as_colunas_dizem_a_configuracao():
    """FR-10128 a FR-10131: participa, prossegue, passagem, sem regra própria."""
    pontos = {p.titulo: p for p in _ler(_corte_e_entrevista())["perfis"][0]["pontos"]}
    documental = pontos["Análise documental"]
    assert documental.participa == "todas as inscrições enviadas."
    assert documental.prossegue[0] == "«Deferido»: segue no processo."
    assert documental.passagem == ELIMINA
    titulos = pontos["Prova de Títulos"]
    assert titulos.prossegue == ["todos — a Etapa não elimina"]
    assert titulos.passagem == ""
    entrevista = pontos["Entrevista"]
    assert entrevista.participa.startswith(
        "só quem está na faixa de “Classificação para a entrevista”"
    )
    assert entrevista.prossegue[0] == "quem tirar 60 ou mais."
    assert entrevista.passagem == ELIMINA
    corte = pontos["Classificação para a entrevista"]
    assert corte.passagem == CORTE
    assert "seguem para «Entrevista»" in corte.prossegue[0]
    assert corte.resumo == ["ordem pela nota final · corta · alimenta «Entrevista»"]
    assert corte.frases_do_documento, "as frases do marco são as do documento, recolhidas"


def test_as_publicacoes_dizem_quando_sem_inventar_data():
    """FR-10132: o resultado do marco e a relação das inscrições não têm data no rascunho."""
    pontos = _ler(_corte_e_entrevista())["perfis"][0]["pontos"]
    inscricao = pontos[0].publicacoes[0]
    assert inscricao["tipo"] == "inscricoes"
    assert "até 19/01/2027" in inscricao["quando"]
    marco = next(p for p in pontos if p.titulo == "Classificação para a entrevista")
    assert [(pub["tipo"], pub["quando"]) for pub in marco.publicacoes] == [
        ("resultado_classificatorio", mapa_do_certame.NO_ATO),
        ("recurso", "2 (dois) dias corridos, contados da divulgação do resultado"),
    ]
    assert pontos[-1].publicacoes[0]["tipo"] == "convocacao_vagas"


def test_os_avisos_caem_no_ponto_e_a_conferencia_do_recurso_nos_marcos():
    """FR-10133, R-012: as pendências que já existem, postas pelo caminho."""
    pendencias = [
        {
            "mensagem": "Escolha o Evento.",
            "campo": f"/stages/id={E3}/scheduleEventId",
            "codigo": "stage_without_schedule_event",
            "severidade": "aviso",
            "corrigivel": True,
            "rotulo_etapa": "Etapas de Avaliação",
        },
        {
            "mensagem": "Prazos de recurso a conferir.",
            "campo": "schedule",
            "codigo": "appeal_schedule_review",
            "severidade": "aviso",
            "corrigivel": True,
            "rotulo_etapa": "Cronograma",
        },
        {"mensagem": "Sem ponto.", "campo": "profiles", "codigo": "x", "severidade": "erro"},
    ]
    pontos = {p.titulo: p for p in _ler(_corte_e_entrevista(), pendencias)["perfis"][0]["pontos"]}
    assert [a["mensagem"] for a in pontos["Entrevista"].avisos] == ["Escolha o Evento."]
    assert [a["mensagem"] for a in pontos["Classificação final"].avisos] == [
        "Prazos de recurso a conferir."
    ]
    assert pontos["Entrevista"].avisos[0]["url"] == "/x"
    assert not any("Sem ponto." in a["mensagem"] for p in pontos.values() for a in p.avisos)


# --- a verificação com publicações próprias -------------------------------------------------


def _verificacao(efeito="RESERVE_REMOVAL", ausencia="ELIMINATION"):
    verificacao = _etapa(
        E3,
        "Verificação da autodeclaração",
        3,
        "DECISORIA",
        eliminatory=True,
        rotuloFavoravel="Deferido",
        rotuloDesfavoravel="Indeferido",
        modalityCodes=["PP"],
        unfavorableOutcomeEffect=efeito,
        absenceEffect=ausencia,
        ownResultPublication=True,
        evaluationsPerRegistration=3,
        scheduleEventId=EV.format(4),
    )
    papeis = [
        _evento(5, "2027-02-01", stageResult={"stageId": E3, "role": "CONVOCACAO"}),
        _evento(6, "2027-02-08", stageResult={"stageId": E3, "role": "PRELIMINAR"}),
        _evento(7, "2027-02-09", stageResult={"stageId": E3, "role": "RECURSO"}),
        _evento(8, "2027-02-12", stageResult={"stageId": E3, "role": "DEFINITIVA"}),
    ]
    regra = {
        "targetKind": "FROM_VACANCY_TABLE",
        "targetCount": None,
        "surplusCount": 2,
        "tieOutcome": "ADMITS_SURPLUS",
        "governedStage": "NONE",
        "continuation": "NONE",
    }
    return _conteudo(
        [_analise_documental(), _titulos(), verificacao],
        [_marco(M1, "Classificação final", [E2], regra)],
        [_evento(2, "2027-01-22", "2027-01-27"), _evento(4, "2027-02-03", "2027-02-05"), *papeis],
        modalidades=[{"id": "m1", "code": "AC"}, {"id": "m2", "code": "PP"}],
    )


def test_a_verificacao_move_entre_listas_e_traz_as_quatro_publicacoes_proprias():
    """FR-10131, FR-10132, FR-10146.

    Divergência com o protótipo (SC-3905): no protótipo, a verificação vinha antes do marco. A
    `jornada()` põe o marco depois da última Etapa que ele enumera — a Prova de Títulos —, e a
    verificação, que ele não enumera, depois dele. O mapa segue a `jornada()`.
    """
    pontos = _ler(_verificacao())["perfis"][0]["pontos"]
    assert [p.titulo for p in pontos][3:5] == [
        "Classificação final",
        "Verificação da autodeclaração",
    ]
    verificacao = pontos[4]
    assert verificacao.passagem == MOVE
    assert "só quem concorre por PP" in verificacao.participa
    assert any("passa a concorrer só na ampla" in frase for frase in verificacao.prossegue)
    assert "Quem não comparece: sai do processo seletivo." in verificacao.prossegue
    assert [(p["tipo"], p["quando"]) for p in verificacao.publicacoes] == [
        ("convocacao_etapa", "01/02/2027"),
        ("resultado_etapa", "08/02/2027"),
        ("recurso", "09/02/2027"),
        ("resultado_etapa", "12/02/2027"),
    ]


def test_o_efeito_pendente_aparece_a_confirmar_e_nunca_como_o_padrao():
    """FR-10144: o rascunho guarda o efeito padrão por falta de resposta, e o mapa não o repete."""
    registros = {E3: {"modelo": "heteroidentificacao", "confirmadas": {}}}
    pontos = _ler(_verificacao(efeito=None, ausencia=None), registros=registros)["perfis"][0][
        "pontos"
    ]
    verificacao = next(p for p in pontos if p.titulo == "Verificação da autodeclaração")
    assert verificacao.a_confirmar == [
        modelos_de_etapa.ROTULO_DA_DECISAO["unfavorableOutcomeEffect"],
        modelos_de_etapa.ROTULO_DA_DECISAO["absenceEffect"],
    ]
    assert not any("deixa de concorrer" in frase for frase in verificacao.prossegue)
    assert verificacao.passagem == ""


def test_a_pendencia_da_decisao_nao_se_repete_como_aviso_no_ponto():
    """FR-10144: no ponto, ela já é *a confirmar*; em "O que falta para submeter" ela continua."""
    pendencia = {
        "mensagem": "Confirme.",
        "campo": f"/stages/id={E3}/unfavorableOutcomeEffect",
        "codigo": modelos_de_etapa.DECISAO_A_CONFIRMAR,
        "severidade": "erro",
        "corrigivel": True,
    }
    pontos = _ler(
        _verificacao(efeito=None, ausencia=None),
        [pendencia],
        {E3: {"modelo": "heteroidentificacao", "confirmadas": {}}},
    )["perfis"][0]["pontos"]
    verificacao = next(p for p in pontos if p.titulo == "Verificação da autodeclaração")
    assert verificacao.avisos == []
    assert verificacao.a_confirmar


def test_o_efeito_nulo_e_lido_como_o_gps_o_le_elimina():
    """Code review do #657: o nulo da Etapa restrita e eliminatória é *elimina* para o motor (164),
    e não retirada da reserva. É a Etapa que vem da API do rascunho ou do acervo reaproveitado."""
    pontos = _ler(_verificacao(efeito=None, ausencia=None))["perfis"][0]["pontos"]
    verificacao = next(p for p in pontos if p.titulo == "Verificação da autodeclaração")
    assert verificacao.passagem == ELIMINA
    assert "«Indeferido»: sai do processo seletivo." in verificacao.prossegue
    assert "Quem não comparece: sai do processo seletivo." in verificacao.prossegue
    assert not any("deixa de concorrer" in frase for frase in verificacao.prossegue)


def test_a_ausencia_sem_declaracao_segue_o_desfavoravel():
    """FR-7004 da 164, pela função do domínio: sem o explícito, o mesmo efeito do desfavorável."""
    pontos = _ler(_verificacao(efeito="RESERVE_REMOVAL", ausencia=None))["perfis"][0]["pontos"]
    verificacao = next(p for p in pontos if p.titulo == "Verificação da autodeclaração")
    assert verificacao.passagem == MOVE
    assert any(
        frase.startswith("Quem não comparece: deixa de concorrer")
        for frase in verificacao.prossegue
    )


# --- sorteio, e Perfil sem marco ------------------------------------------------------------


def test_o_sorteio_sem_etapa_entra_no_comeco():
    from tests.fixtures.edital import marco_minimo

    sorteio = marco_minimo(M1, nome="Sorteio público")
    conteudo = _conteudo([], [sorteio], [])
    assert _sequencia(_ler(conteudo)) == [
        ("inscricao", "Período de inscrições"),
        ("marco", "Sorteio público"),
        ("conducao", "Convocação para as vagas"),
    ]


def _resumo_do_unico_marco(conteudo):
    (ponto,) = [p for p in _ler(conteudo)["perfis"][0]["pontos"] if p.tipo == "marco"]
    return ponto.resumo


def test_o_marco_que_usa_o_metodo_comum_do_edital_diz_ordem_por_sorteio():
    """O marco dos modelos do GPS por sorteio: a forma está nele, e o método, no Edital (FR-429)."""
    from tests.fixtures.edital import DRAW_METHOD, marco_minimo

    sorteio = {**marco_minimo(M1, nome="Sorteio eletrônico"), "drawMethod": None}
    conteudo = {**_conteudo([], [sorteio], []), "drawMethod": dict(DRAW_METHOD)}
    assert _resumo_do_unico_marco(conteudo)[0].startswith("ordem por sorteio · corta")


def test_a_forma_declarada_basta_enquanto_o_metodo_falta():
    """O rascunho que já diz sortear, e ainda não tem método, não ordena pela nota (FR-414)."""
    from tests.fixtures.edital import marco_minimo

    sorteio = {**marco_minimo(M1), "drawMethod": None}
    assert _resumo_do_unico_marco(_conteudo([], [sorteio], []))[0].startswith("ordem por sorteio")


def test_o_marco_por_pontuacao_nao_vira_sorteio_pelo_metodo_comum():
    """No Edital que mistura os dois, o método comum não muda o marco que declara pontuação."""
    from tests.fixtures.edital import DRAW_METHOD

    marco = _marco(M1, "Classificação final", [E1])
    conteudo = {
        **_conteudo([_analise_documental()], [marco], []),
        "drawMethod": dict(DRAW_METHOD),
    }
    assert _resumo_do_unico_marco(conteudo) == ["ordem pela nota final"]


@pytest.mark.parametrize(
    "chave",
    [
        "chamada-publica-por-sorteio",
        "ingresso-por-sorteio-com-reserva",
        "ingresso-por-sorteio-sem-reserva",
    ],
)
def test_os_modelos_do_gps_por_sorteio_dizem_ordem_por_sorteio(chave):
    """Os três modelos em que o achado de 22/12/2026 apareceu, lidos do arquivo da entrega."""
    from processo_seletivo.editais.referencia import catalogo

    perfis = _ler(catalogo.do_pacote().oferta(chave).conteudo)["perfis"]
    marcos = [ponto for perfil in perfis for ponto in perfil["pontos"] if ponto.tipo == "marco"]
    assert marcos
    assert {ponto.resumo[0].split(" · ")[0] for ponto in marcos} == {"ordem por sorteio"}


def test_perfil_sem_marco_diz_o_que_falta_e_nao_some():
    """FR-10134."""
    conteudo = _conteudo([_analise_documental()], [], [])
    pontos = _ler(conteudo)["perfis"][0]["pontos"]
    assert [p.titulo for p in pontos] == [
        "Período de inscrições",
        "Análise documental",
        "A classificação ainda não foi declarada",
        "Convocação para as vagas",
    ]


# --- na Revisão -----------------------------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.integration
def test_a_revisao_abre_com_o_mapa_acima_do_que_falta(client, seletor_ligado, edital):
    """FR-10126, FR-10133: o mapa vem antes; "O que falta para submeter" continua inteiro."""
    from tests.interface.conftest import compor_rascunho, identificar
    from tests.interface.test_compor import eventos, perfis

    identificar(client, "ana.elaboradora", ["elaborador"])
    compor_rascunho(client, edital, perfis(), eventos())
    corpo = client.get(reverse("interface:compor-etapa", args=[edital.id, "revisao"])).content
    corpo = corpo.decode()
    assert "Como este Edital vai andar" in corpo
    assert corpo.index("Como este Edital vai andar") < corpo.index("O que falta para submeter")
    assert "Perfil TEC-ADM" in corpo
    assert "Relação das inscrições" in corpo
    # Oportunidade 1: a contagem do que impede, no alto, com o caminho até a lista; e o Perfil num
    # bloco recolhível, aberto o primeiro.
    mapa = corpo[corpo.index('id="mapa-titulo"') : corpo.index('id="revisao-titulo"')]
    assert 'class="resumo-das-pendencias"' in mapa
    assert 'href="#revisao-titulo"' in mapa
    assert '<details class="perfil-do-mapa" open>' in mapa


@pytest.mark.django_db
@pytest.mark.integration
def test_a_classificatoria_fora_dos_marcos_aparece_no_ponto_e_no_que_falta(
    client, seletor_ligado, api_client, manager_headers, process_payload
):
    """FR-10148: a advertência sai de onde as advertências saem, e o mapa a põe no ponto (D-009).

    A Prova didática do rascunho é classificatória, e o único marco sorteia sem enumerá-la — o caso
    do 76/2027 no teste visual de 21/12.
    """
    from tests.fixtures.comissao import rascunho_com_etapas
    from tests.interface.conftest import identificar
    from tests.interface.test_perfil_sem_corte import _criar, _gravar, _revisao

    edital = _gravar(
        api_client,
        _criar(api_client, manager_headers, process_payload),
        rascunho_com_etapas(),
    )
    identificar(client, "ana.elaboradora", ["elaborador"])
    corpo = _revisao(client, edital)
    aviso = "é classificatória, e nenhum marco a enumera"
    mapa = corpo[corpo.index('id="mapa-titulo"') : corpo.index('id="revisao-titulo"')]
    falta = corpo[corpo.index('id="revisao-titulo"') :]
    assert mapa.count(aviso) == 1
    # No ponto da Prova didática, e não no do marco.
    ponto = mapa[: mapa.index(aviso)]
    assert ponto.rindex("Prova didática") > ponto.rindex('class="ponto-do-mapa')
    assert falta.count(aviso) == 1
