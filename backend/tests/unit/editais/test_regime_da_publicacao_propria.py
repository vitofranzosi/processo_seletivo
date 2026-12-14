"""O regime da publicação própria no domínio (185, revisão de 11/12/2026).

Três regras sem banco: quem pode declarar a publicação própria (FR-8700), a coerência entre as
Etapas e os Eventos marcados (FR-8711, FR-8712) e o degrau 28, que lê o acervo como "Não" e "sem
vínculo" sem reescrever nada (FR-8714). E a tela de Retificação, que traduz ligar e desligar em
Eventos acrescentados e removidos (FR-8713, D-002).
"""

import pytest

from processo_seletivo.editais.domain.etapas import (
    admite_publicacao_propria,
    problemas_da_publicacao_propria,
    vinculos_do_resultado,
)
from processo_seletivo.interface import forms
from processo_seletivo.interface import retificacao as ui
from processo_seletivo.publicacoes.domain.elevacao import elevar_etapa, elevar_evento

pytestmark = [pytest.mark.contract]

ETAPA = "aaaaaaaa-0000-4000-8000-000000018501"
OUTRA = "aaaaaaaa-0000-4000-8000-000000018502"
ETAPA_PCD_FORA = "aaaaaaaa-0000-4000-8000-000000018503"
PAPEIS = ("CONVOCACAO", "PRELIMINAR", "RECURSO", "DEFINITIVA")


def verificacao(**extras):
    return {
        "id": ETAPA,
        "name": "Verificação PPI",
        "forma": "DECISORIA",
        "modalityCodes": ["PPI"],
        "ownResultPublication": True,
        **extras,
    }


def evento(identidade, papel=None, etapa=ETAPA, inicio="2026-11-10T09:00:00-03:00", fim=None):
    return {
        "id": identidade,
        "type": "OUTRO",
        "description": f"Evento {identidade[-2:]}",
        "startAt": inicio,
        "endAt": fim,
        "order": int(identidade[-2:]),
        "status": "PLANEJADO",
        "location": "",
        "isRegistrationPeriod": False,
        "shownInPdf": True,
        "stageResult": {"stageId": etapa, "role": papel} if papel else None,
    }


def quatro(etapa=ETAPA):
    return [
        evento(f"aaaaaaaa-0000-4000-8000-0000000185{10 + i}", papel, etapa)
        for i, papel in enumerate(PAPEIS)
    ]


@pytest.mark.parametrize(
    ("etapa", "admite"),
    [
        (verificacao(), True),
        (verificacao(forma="PONTUADA"), False),
        (verificacao(modalityCodes=None), False),
        (verificacao(modalityCodes=[]), False),
    ],
    ids=["decisoria-restrita", "pontuada", "todas-as-inscricoes", "alcance-vazio"],
)
def test_so_a_etapa_decisoria_restrita_admite_a_publicacao_propria(etapa, admite):
    """FR-8700: uma regra só, para a tela, a gravação e a publicação (D-004)."""
    assert admite_publicacao_propria(etapa) is admite


def test_os_quatro_eventos_vinculados_fecham_a_coerencia():
    assert problemas_da_publicacao_propria([verificacao()], quatro()) == []


def test_o_papel_que_falta_e_recusado_no_campo_dele():
    """FR-8711: a recusa se ancora no período que falta, e não na Etapa inteira."""
    sem_recurso = [item for item in quatro() if item["stageResult"]["role"] != "RECURSO"]

    problemas = problemas_da_publicacao_propria([verificacao()], sem_recurso)

    assert [(etapa, campo) for etapa, campo, _ in problemas] == [(ETAPA, "stageResult/RECURSO")]
    assert "«Período de recurso»" in problemas[0][2]


def test_o_papel_repetido_e_recusado():
    """FR-8711: dois períodos de recurso deixariam o prazo à escolha de quem lê."""
    repetido = [*quatro(), evento("aaaaaaaa-0000-4000-8000-000000018599", "RECURSO")]

    campos = [campo for _, campo, _ in problemas_da_publicacao_propria([verificacao()], repetido)]

    assert campos == ["stageResult/RECURSO"]


@pytest.mark.parametrize(
    "etapas",
    [[verificacao(ownResultPublication=False)], [verificacao(id=OUTRA)]],
    ids=["etapa-com-nao", "etapa-inexistente"],
)
def test_a_marca_orfa_e_recusada(etapas):
    """FR-8712: Evento vinculado a Etapa com Não, ou que não existe, não pertence a nada."""
    problemas = problemas_da_publicacao_propria(etapas, quatro()[:1])

    assert any("não a declara" in mensagem for _, _, mensagem in problemas)


def test_a_marca_torta_e_recusada_e_nao_lida_pela_metade():
    torto = [{**quatro()[0], "stageResult": {"stageId": ETAPA, "role": "OUTRO"}}]

    problemas = problemas_da_publicacao_propria([], torto)

    assert [campo for _, campo, _ in problemas] == ["stageResult"]


def test_a_revisao_le_os_periodos_dos_eventos_vinculados():
    """FR-8701: o "quando" sai do Evento, na zona institucional."""
    eventos = quatro()
    eventos[2] = {**eventos[2], "endAt": "2026-11-12T18:00:00-03:00"}

    linhas = dict(vinculos_do_resultado(verificacao(), {"schedule": eventos}))

    assert linhas["Período de recurso"] == "10/11/2026 09:00 a 12/11/2026 18:00"
    assert list(linhas) == [
        "Convocação para a verificação",
        "Resultado preliminar",
        "Período de recurso",
        "Resultado definitivo",
    ]
    assert vinculos_do_resultado(verificacao(ownResultPublication=False), {"schedule": []}) == []


def test_o_degrau_28_le_o_acervo_como_nao_e_sem_vinculo():
    """FR-8714: a ausência no conteúdo anterior é Não e nenhum vínculo — e quem tem, fica."""
    assert elevar_etapa({"id": ETAPA}, de=27)["ownResultPublication"] is False
    assert elevar_evento({"id": ETAPA}, de=27)["stageResult"] is None
    declarada = verificacao()
    assert elevar_etapa(declarada, de=27)["ownResultPublication"] is True


# ---- a gravação da etapa Etapas -------------------------------------------------------------


def periodos(**datas):
    return [forms._periodo(papel, *datas.get(papel, ("2026-11-10T09:00", ""))) for papel in PAPEIS]


def test_a_gravacao_cria_os_eventos_com_a_marca_e_tira_os_periodos_da_etapa():
    """D-002: o GPS vincula; a Etapa vai ao `replace_draft` sem a chave de tela."""
    livre = evento("aaaaaaaa-0000-4000-8000-000000018501")
    etapa = {**verificacao(), forms.PERIODOS_DO_RESULTADO: periodos()}

    etapas, cronograma = forms.com_eventos_da_publicacao_propria([etapa], [livre])

    assert forms.PERIODOS_DO_RESULTADO not in etapas[0]
    marcados = [item for item in cronograma if item["stageResult"]]
    assert [item["stageResult"]["role"] for item in marcados] == list(PAPEIS)
    assert marcados[0]["description"] == "Convocação para a verificação — Verificação PPI"
    assert [item["order"] for item in cronograma] == [1, 2, 3, 4, 5]
    assert etapa[forms.PERIODOS_DO_RESULTADO], "a lista recebida fica intacta, para reexibir"


def test_a_gravacao_reaproveita_o_evento_e_so_troca_as_datas():
    existentes = [{**item, "location": "Sala 3", "description": "Ajustada"} for item in quatro()]
    etapa = {
        **verificacao(),
        forms.PERIODOS_DO_RESULTADO: periodos(RECURSO=("2026-11-11T09:00", "2026-11-13T18:00")),
    }

    _, cronograma = forms.com_eventos_da_publicacao_propria([etapa], existentes)

    recurso = next(item for item in cronograma if item["stageResult"]["role"] == "RECURSO")
    assert recurso["id"] == existentes[2]["id"]
    assert (recurso["location"], recurso["description"]) == ("Sala 3", "Ajustada")
    assert recurso["endAt"].isoformat().startswith("2026-11-13T18:00")


@pytest.mark.parametrize(
    "etapas",
    [[{**verificacao(ownResultPublication=False)}], []],
    ids=["nao", "etapa-removida"],
)
def test_nao_ou_etapa_removida_levam_os_eventos_dela(etapas):
    livre = evento("aaaaaaaa-0000-4000-8000-000000018501")

    _, cronograma = forms.com_eventos_da_publicacao_propria(etapas, [livre, *quatro()])

    assert [item["id"] for item in cronograma] == [livre["id"]]


def test_o_periodo_sem_inicio_nao_vira_evento():
    etapa = {**verificacao(), forms.PERIODOS_DO_RESULTADO: periodos(RECURSO=("", ""))}

    _, cronograma = forms.com_eventos_da_publicacao_propria([etapa], [])

    assert "RECURSO" not in {item["stageResult"]["role"] for item in cronograma}


# ---- a Retificação --------------------------------------------------------------------------


def conteudo(declara=True, com_eventos=True):
    return {
        "schemaVersion": 28,
        "profiles": [],
        "schedule": quatro() if com_eventos else [],
        "sections": [],
        "attachments": [],
        "documentRequirements": [],
        "stages": [
            {
                **verificacao(ownResultPublication=declara),
                "order": 1,
                "weight": None,
                "eliminatory": True,
                "classificatory": False,
                "minimumScore": None,
                "evaluationsPerRegistration": 1,
                "maximumScore": None,
                "rotuloFavoravel": "Confirmada",
                "rotuloDesfavoravel": "Não confirmada",
                "scheduleEventId": None,
                "criteria": [],
                "unfavorableOutcomeEffect": "RESERVE_REMOVAL",
                "absenceEffect": None,
                "deliberationRule": None,
                "videoOption": False,
            }
        ],
    }


def enviado(base, publica=None, **extras):
    dados = {}
    for grupo in ui.campos_editaveis(base):
        for campo in grupo["campos"]:
            dados[f"campo:{campo['referencia']}"] = campo["valor"]
            if campo["chave"] == "ownResultPublication" and publica is not None:
                dados[f"campo:{campo['referencia']}"] = publica
    dados.update(extras)
    return dados


def test_a_tela_nao_oferece_mais_o_vinculo_escolhido_a_mao():
    """FR-8711: a Etapa só oferece Sim ou Não; os Eventos não se apontam."""
    etapa = next(g for g in ui.campos_editaveis(conteudo()) if g["tipo"] == "Etapa")

    chaves = [campo["chave"] for campo in etapa["campos"]]
    assert "ownResultPublication" in chaves
    assert not any("ownResultSchedule" in chave for chave in chaves)


def test_nada_alterado_nada_emitido():
    """O acervo elevado não produz alteração espúria da declaração (degrau 28)."""
    base = conteudo()

    assert ui.diferencas(base, enviado(base)) == ([], [])


def test_desligar_remove_os_eventos_vinculados_e_o_resumo_os_lista():
    base = conteudo()

    alteracoes, resumo = ui.diferencas(base, enviado(base, publica=""))

    removidos = [a["targetPath"] for a in alteracoes if a["operation"] == "REMOVE"]
    assert removidos == [f"/schedule/id={item['id']}" for item in quatro()]
    assert sum(linha["depois"] == "removido com a publicação própria da Etapa" for linha in resumo)
    assert len(resumo) >= 5


def test_ligar_com_os_periodos_acrescenta_os_quatro_eventos_vinculados():
    base = conteudo(declara=False, com_eventos=False)
    prefixo = f"novo-{ui.PREFIXO_DOS_PERIODOS_DO_RESULTADO}-0"
    datas = {
        f"{prefixo}-{papel}/startAt": f"2026-11-{10 + i:02d}T09:00"
        for i, papel in enumerate(PAPEIS)
    }

    alteracoes, _ = ui.diferencas(
        base,
        enviado(base, publica="1", **{f"{prefixo}-stageId": ETAPA, **datas}),
    )

    acrescidos = [a["newValue"] for a in alteracoes if a["operation"] == "ADD"]
    assert [item["stageResult"] for item in acrescidos] == [
        {"stageId": ETAPA, "role": papel} for papel in PAPEIS
    ]
    assert [item["order"] for item in acrescidos] == [1, 2, 3, 4]
    assert any(
        a["targetPath"] == f"/stages/id={ETAPA}/ownResultPublication" and a["newValue"] is True
        for a in alteracoes
    )


def test_a_linha_dos_periodos_so_oferece_etapa_admitida_e_sem_eventos():
    assert ui.opcoes_dos_periodos_do_resultado(conteudo())["stageId"] == ()
    assert ui.opcoes_dos_periodos_do_resultado(conteudo(com_eventos=False))["stageId"] == (
        (ETAPA, "Verificação PPI"),
    )


# ---- o reaproveitamento ---------------------------------------------------------------------


def test_o_reaproveitamento_leva_o_vinculo_para_a_etapa_do_destino():
    """O Edital reaproveitado nasce com a marca apontando a Etapa nova, e não a da origem."""
    from processo_seletivo.editais.domain.reaproveitamento import mapa_de_identidades, remapear

    origem = conteudo()
    mapa = mapa_de_identidades(origem)

    destino = remapear(origem, mapa)

    nova_etapa = destino["stages"][0]["id"]
    assert nova_etapa == mapa[ETAPA]
    assert {item["stageResult"]["stageId"] for item in destino["schedule"]} == {nova_etapa}
    assert problemas_da_publicacao_propria(destino["stages"], destino["schedule"]) == []


# ---- os ajustes do teste pela tela (11/12/2026) ---------------------------------------------


def test_a_retificacao_so_oferece_a_publicacao_propria_onde_ela_cabe():
    """FR-8700, D-004: a Etapa pontuada não ganha o campo; a que já declara, sim, para desligar."""
    base = conteudo()
    pontuada = {
        **base["stages"][0],
        "id": OUTRA,
        "name": "Prova",
        "forma": "PONTUADA",
        "ownResultPublication": False,
    }
    declarada_fora = {**base["stages"][0], "id": ETAPA_PCD_FORA, "modalityCodes": None}
    base["stages"] += [pontuada, declarada_fora]

    por_identidade = {
        grupo["caminho"].removeprefix("/stages/id="): [c["chave"] for c in grupo["campos"]]
        for grupo in ui.campos_editaveis(base)
        if grupo["tipo"] == "Etapa"
    }
    assert "ownResultPublication" in por_identidade[ETAPA]
    assert "ownResultPublication" not in por_identidade[OUTRA]
    assert "ownResultPublication" in por_identidade[ETAPA_PCD_FORA]


def test_a_peca_que_chega_antes_da_abertura_nao_se_diz_dentro_do_prazo():
    from datetime import datetime, timedelta
    from types import SimpleNamespace
    from zoneinfo import ZoneInfo

    from processo_seletivo.recursos.application import selectors

    abre = datetime(2026, 12, 11, 11, 38, tzinfo=ZoneInfo("America/Sao_Paulo"))
    fecha = abre + timedelta(minutes=20)

    def peca(quando):
        return SimpleNamespace(interposto_em=quando, janela_abriu_em=abre, janela_fecha_em=fecha)

    assert selectors._tempestividade(peca(abre - timedelta(minutes=30))) == selectors.ANTES
    assert selectors.TEMPESTIVIDADES[selectors.ANTES] == "Antes da abertura do prazo"
    assert selectors._tempestividade(peca(abre)) == selectors.DENTRO
    assert selectors._tempestividade(peca(fecha + timedelta(seconds=1))) == selectors.FORA


def test_o_resultado_corrigido_diz_que_quem_fixou_foi_o_recurso(monkeypatch):
    """O sucessor herdava "a avaliação concluiu", e o candidato lia que a banca o confirmara."""
    from types import SimpleNamespace

    from processo_seletivo.recursos.application import julgar
    from processo_seletivo.recursos.models import DecisaoRecurso

    monkeypatch.setattr(julgar, "_vigente_do_par", lambda *_: SimpleNamespace(forma="DECISORIA"))
    monkeypatch.setattr(
        julgar, "derivar", lambda **_: ("HABILITADA", "a avaliação concluiu Confirmada", None)
    )
    _, motivo, _ = julgar._conclusao(
        None, None, DecisaoRecurso.Especie.CORRECAO_FIXADA, ETAPA, None, "FAVORAVEL"
    )
    assert motivo == "a decisão do recurso fixou Confirmada"

    monkeypatch.setattr(julgar, "derivar", lambda **_: ("HABILITADA", "pontuação igual", None))
    _, motivo, _ = julgar._conclusao(
        None, None, DecisaoRecurso.Especie.CORRECAO_FIXADA, ETAPA, None, None
    )
    assert motivo == "pontuação igual"


def test_na_retificacao_o_evento_vinculado_diz_a_etapa_e_nao_se_remove_sozinho():
    """FR-8712: na Retificação, o Evento da publicação própria nomeia a Etapa e não oferece remover.

    PPI e PcD tinham dois cartões "Convocação para a verificação" iguais, e "Remover do Edital"
    levava a uma recusa na conferência. O Evento comum continua removível.
    """
    from processo_seletivo.interface.retificacao import campos_editaveis

    conteudo = {
        "stages": [{"id": "e-ppi", "name": "Heteroidentificação PPI"}],
        "schedule": [
            {"id": "ev-1", "order": 1, "type": "INSCRICAO"},
            {
                "id": "ev-2",
                "order": 2,
                "type": "OUTRO",
                "stageResult": {"stageId": "e-ppi", "role": "CONVOCACAO"},
            },
        ],
    }
    eventos = {
        grupo["caminho"]: grupo
        for grupo in campos_editaveis(conteudo)
        if grupo["caminho"].startswith("/schedule/")
    }

    assert eventos["/schedule/id=ev-1"]["removivel"] is True
    vinculado = eventos["/schedule/id=ev-2"]
    assert vinculado["removivel"] is False
    assert vinculado["nome"] == "2 — OUTRO — Heteroidentificação PPI"
