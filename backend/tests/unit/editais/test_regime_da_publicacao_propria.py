"""O regime da publicação própria no domínio (185, revisão de 11/12/2026).

Três regras sem banco: quem pode declarar a publicação própria (FR-8700), a coerência entre as
Etapas e os Eventos marcados (FR-8711, FR-8712) e o degrau 28, que lê o acervo como "Não" e "sem
vínculo" sem reescrever nada (FR-8714). E a tela de Retificação, que traduz ligar e desligar em
marcas adotadas, Eventos acrescentados e marcas retiradas, sem excluir Evento (FR-8713, D-013).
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


def periodos(**escolhas):
    """`{papel: identidade | ("novo", início, fim)}`; o papel omitido fica sem escolha."""
    resultado = []
    for papel in PAPEIS:
        escolha = escolhas.get(papel, "")
        if isinstance(escolha, tuple):
            resultado.append(forms._periodo(papel, *escolha))
        else:
            resultado.append(forms._periodo(papel, escolha, "", ""))
    return resultado


LIVRES = [
    evento(
        f"aaaaaaaa-0000-4000-8000-0000000185{20 + i}", inicio=f"2026-11-{10 + i:02d}T09:00:00-03:00"
    )
    for i in range(4)
]


def test_adotar_marca_os_eventos_escolhidos_e_nao_cria_nenhum():
    """D-009: a escolha de quem elabora vira a marca; a Etapa vai ao `replace_draft` sem a chave."""
    escolhas = {papel: item["id"] for papel, item in zip(PAPEIS, LIVRES, strict=True)}
    etapa = {**verificacao(), forms.PERIODOS_DO_RESULTADO: periodos(**escolhas)}

    etapas, cronograma, desvinculados = forms.com_eventos_da_publicacao_propria([etapa], LIVRES)

    assert forms.PERIODOS_DO_RESULTADO not in etapas[0]
    assert len(cronograma) == 4 and desvinculados == []
    assert [item["stageResult"]["role"] for item in cronograma] == list(PAPEIS)
    assert [item["description"] for item in cronograma] == [i["description"] for i in LIVRES]
    assert problemas_da_publicacao_propria(etapas, cronograma) == []
    assert etapa[forms.PERIODOS_DO_RESULTADO], "a lista recebida fica intacta, para reexibir"


def test_novo_evento_entra_antes_do_primeiro_que_comeca_depois():
    """D-014: os demais não mudam de posição entre si, inclusive a ordem manual."""
    manual = [LIVRES[3], LIVRES[0], LIVRES[2]]
    etapa = {
        **verificacao(),
        forms.PERIODOS_DO_RESULTADO: periodos(PRELIMINAR=("novo", "2026-11-11T09:00", "")),
    }

    _, cronograma, _ = forms.com_eventos_da_publicacao_propria([etapa], manual)

    novo = next(item for item in cronograma if item["stageResult"])
    # O 13/11 posto à mão no topo é o primeiro que começa depois do 11/11: o novo entra antes
    # dele, e os três continuam na ordem em que estavam.
    assert [item["id"] for item in cronograma] == [
        novo["id"],
        LIVRES[3]["id"],
        LIVRES[0]["id"],
        LIVRES[2]["id"],
    ]
    assert [item["order"] for item in cronograma] == [1, 2, 3, 4]
    assert novo["description"] == "Resultado preliminar — Verificação PPI"


@pytest.mark.parametrize(
    "etapas",
    [[{**verificacao(ownResultPublication=False)}], []],
    ids=["nao", "etapa-removida"],
)
def test_nao_ou_etapa_removida_desvinculam_e_mantem_os_eventos(etapas):
    """D-010: nenhum Evento sai; a marca sai, e a terceira coleção os nomeia."""
    livre = evento("aaaaaaaa-0000-4000-8000-000000018501")

    _, cronograma, desvinculados = forms.com_eventos_da_publicacao_propria(
        etapas, [livre, *quatro()]
    )

    assert len(cronograma) == 5
    assert all(item["stageResult"] is None for item in cronograma)
    assert desvinculados == [item["description"] for item in quatro()]


def test_o_papel_sem_escolha_fica_sem_evento_e_a_gravacao_aceita():
    """D-015: a gravação não recusa o papel vazio; a publicação, sim."""
    escolhas = {papel: item["id"] for papel, item in zip(PAPEIS[:3], LIVRES, strict=False)}
    etapa = {**verificacao(), forms.PERIODOS_DO_RESULTADO: periodos(**escolhas)}

    etapas, cronograma, _ = forms.com_eventos_da_publicacao_propria([etapa], LIVRES)

    assert "DEFINITIVA" not in {(i["stageResult"] or {}).get("role") for i in cronograma}
    assert problemas_da_publicacao_propria(etapas, cronograma, exigir_todos_os_papeis=False) == []
    assert [c for _, c, _ in problemas_da_publicacao_propria(etapas, cronograma)] == [
        "stageResult/DEFINITIVA"
    ]


def test_a_marca_no_periodo_de_inscricoes_ou_na_execucao_e_recusada_na_gravacao():
    """D-016: um Evento cumpre uma função estrutural só, por qualquer canal."""
    inscricoes = {**quatro()[0], "isRegistrationPeriod": True}
    execucao = verificacao(scheduleEventId=quatro()[1]["id"])

    problemas = problemas_da_publicacao_propria(
        [execucao], [inscricoes, *quatro()[1:]], exigir_todos_os_papeis=False
    )

    assert [campo for _, campo, _ in problemas] == [
        "stageResult/CONVOCACAO",
        "stageResult/PRELIMINAR",
    ]
    assert "período de inscrições" in problemas[0][2]
    assert "é a execução da Etapa" in problemas[1][2]


# ---- a Retificação --------------------------------------------------------------------------


def conteudo(declara=True, com_eventos=True):
    return {
        "schemaVersion": 28,
        "contactPhoneIsWhatsapp": False,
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


def test_desligar_desvincula_e_o_resumo_diz_que_os_eventos_ficam():
    """D-010, D-013: na Retificação, desligar também não exclui."""
    base = conteudo()

    alteracoes, resumo = ui.diferencas(base, enviado(base, publica=""))

    assert not [a for a in alteracoes if a["operation"] == "REMOVE"]
    marcas = [a for a in alteracoes if a["targetPath"].endswith("/stageResult")]
    assert [a["targetPath"] for a in marcas] == [
        f"/schedule/id={item['id']}/stageResult" for item in quatro()
    ]
    assert all(a["operation"] == "REPLACE" and a["newValue"] is None for a in marcas)
    assert (
        sum(
            linha["depois"] == "deixa de ser associado a uma Etapa e continua no Cronograma"
            for linha in resumo
        )
        == 4
    )


def _linha(**escolhas):
    prefixo = f"novo-{ui.PREFIXO_DOS_PERIODOS_DO_RESULTADO}-0"
    dados = {f"{prefixo}-stageId": ETAPA}
    for papel, escolha in escolhas.items():
        if isinstance(escolha, tuple):
            escolha, inicio, fim = escolha
            dados[f"{prefixo}-{papel}/startAt"] = inicio
            dados[f"{prefixo}-{papel}/endAt"] = fim
        dados[f"{prefixo}-{papel}/eventId"] = escolha
    return dados


def test_ligar_adotando_marca_os_eventos_e_nao_acrescenta_nenhum():
    """D-013: as mesmas escolhas da composição; adotar é `REPLACE` da marca."""
    base = {**conteudo(declara=False, com_eventos=False), "schedule": LIVRES}
    escolhas = {papel: item["id"] for papel, item in zip(PAPEIS, LIVRES, strict=True)}

    alteracoes, resumo = ui.diferencas(base, enviado(base, publica="1", **_linha(**escolhas)))

    assert not [a for a in alteracoes if a["operation"] == "ADD"]
    marcas = {
        a["targetPath"]: a["newValue"]
        for a in alteracoes
        if a["targetPath"].endswith("stageResult")
    }
    assert marcas == {
        f"/schedule/id={item['id']}/stageResult": {"stageId": ETAPA, "role": papel}
        for papel, item in zip(PAPEIS, LIVRES, strict=True)
    }
    assert any("passa a ser o resultado preliminar da Etapa" in linha["depois"] for linha in resumo)


def test_ligar_criando_acrescenta_no_fim_ja_marcado():
    """D-013, D-014: o criado entra no fim, porque a posição dos publicados não se retifica."""
    base = conteudo(declara=False, com_eventos=False)
    escolhas = {
        papel: ("novo", f"2026-11-{10 + i:02d}T09:00", "") for i, papel in enumerate(PAPEIS)
    }

    alteracoes, _ = ui.diferencas(base, enviado(base, publica="1", **_linha(**escolhas)))

    acrescidos = [a["newValue"] for a in alteracoes if a["operation"] == "ADD"]
    assert [item["stageResult"] for item in acrescidos] == [
        {"stageId": ETAPA, "role": papel} for papel in PAPEIS
    ]
    assert [item["order"] for item in acrescidos] == [1, 2, 3, 4]
    assert any(
        a["targetPath"] == f"/stages/id={ETAPA}/ownResultPublication" and a["newValue"] is True
        for a in alteracoes
    )


def test_trocar_o_evento_de_um_papel_desvincula_o_anterior():
    """D-013: o anterior perde a marca e fica; o escolhido a ganha."""
    base = {**conteudo(), "schedule": [*quatro(), LIVRES[0]]}

    alteracoes, _ = ui.diferencas(base, enviado(base, **_linha(RECURSO=LIVRES[0]["id"])))

    marcas = {
        a["targetPath"]: a["newValue"]
        for a in alteracoes
        if a["targetPath"].endswith("stageResult")
    }
    assert marcas == {
        f"/schedule/id={LIVRES[0]['id']}/stageResult": {"stageId": ETAPA, "role": "RECURSO"},
        f"/schedule/id={quatro()[2]['id']}/stageResult": None,
    }


def test_o_mesmo_evento_em_dois_papeis_e_recusado_na_retificacao():
    base = {**conteudo(declara=False, com_eventos=False), "schedule": LIVRES}

    with pytest.raises(ValueError, match="foi escolhido para dois papéis"):
        ui.diferencas(
            base,
            enviado(
                base,
                publica="1",
                **_linha(CONVOCACAO=LIVRES[0]["id"], PRELIMINAR=LIVRES[0]["id"]),
            ),
        )


def test_a_linha_oferece_a_etapa_admitida_e_os_eventos_em_ordem_cronologica():
    """D-013, D-016: sem inscrições e sem execução; o associado vem com o papel e a Etapa."""
    inscricoes = {**LIVRES[3], "isRegistrationPeriod": True}
    base = {**conteudo(), "schedule": [*quatro(), LIVRES[1], LIVRES[0], inscricoes]}

    opcoes = ui.opcoes_dos_periodos_do_resultado(base)

    assert opcoes["stageId"] == ((ETAPA, "Verificação PPI"),)
    assert [valor for valor, _ in opcoes["RECURSO/eventId"]] == [
        *(item["id"] for item in quatro()),
        LIVRES[0]["id"],
        LIVRES[1]["id"],
        "novo",
    ]
    rotulos = dict(opcoes["RECURSO/eventId"])
    assert rotulos[quatro()[2]["id"]].endswith(
        "(hoje: período de recurso da Etapa Verificação PPI)"
    )
    assert rotulos[LIVRES[0]["id"]].startswith("OUTRO · 10/11/2026 09:00")
    assert "(hoje:" not in rotulos[LIVRES[0]["id"]]


def test_trocar_dois_papeis_da_mesma_etapa_e_um_ato_so():
    """D-013, SC-3031: a inversão que a composição faz numa gravação, a Retificação também faz."""
    base = conteudo()
    preliminar, definitiva = quatro()[1], quatro()[3]

    alteracoes, _ = ui.diferencas(
        base, enviado(base, **_linha(PRELIMINAR=definitiva["id"], DEFINITIVA=preliminar["id"]))
    )

    marcas = {
        a["targetPath"]: a["newValue"]
        for a in alteracoes
        if a["targetPath"].endswith("stageResult")
    }
    assert marcas == {
        f"/schedule/id={definitiva['id']}/stageResult": {"stageId": ETAPA, "role": "PRELIMINAR"},
        f"/schedule/id={preliminar['id']}/stageResult": {"stageId": ETAPA, "role": "DEFINITIVA"},
    }


def _remover(base, evento):
    grupo = next(
        g for g in ui.campos_editaveis(base) if g.get("caminho") == f"/schedule/id={evento['id']}"
    )
    return {f"remover:{grupo['referencia']}": "1"}


def test_escolher_um_evento_que_o_ato_remove_e_recusado_e_nao_quebra():
    """O Evento removido no mesmo ato saía de `eventos` e ficava nas opções: era KeyError (500)."""
    base = {**conteudo(declara=False, com_eventos=False), "schedule": LIVRES}

    with pytest.raises(ValueError, match="sai do Edital nesta Retificação"):
        ui.diferencas(
            base,
            enviado(
                base,
                publica="1",
                **_remover(base, LIVRES[0]),
                **_linha(CONVOCACAO=LIVRES[0]["id"]),
            ),
        )


def test_o_evento_de_outra_etapa_e_recusado_na_retificacao():
    """D-012: uma Etapa por Evento; o rótulo já dizia o dono, e a recusa o nomeia."""
    outra = {**conteudo()["stages"][0], "id": OUTRA, "name": "Verificação PcD", "order": 2}
    base = {
        **conteudo(),
        "stages": [*conteudo()["stages"], {**outra, "ownResultPublication": False}],
    }
    prefixo = f"novo-{ui.PREFIXO_DOS_PERIODOS_DO_RESULTADO}-0"

    with pytest.raises(ValueError, match="já é o período de recurso da Etapa Verificação PPI"):
        ui.diferencas(
            base,
            enviado(
                base,
                **{f"{prefixo}-stageId": OUTRA, f"{prefixo}-RECURSO/eventId": quatro()[2]["id"]},
            ),
        )


def test_as_recusas_concordam_o_artigo_com_o_papel():
    """ "não pode ser a convocação", e não "o convocação"."""
    inscricoes = {**quatro()[0], "isRegistrationPeriod": True}

    problemas = problemas_da_publicacao_propria(
        [verificacao()], [inscricoes], exigir_todos_os_papeis=False
    )

    assert "não pode ser a convocação para a verificação de uma Etapa" in problemas[0][2]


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


def test_a_gramatica_da_retificacao_aceita_a_marca_e_continua_derivada():
    """D-013: a marca se endereça (como o `scheduleEventId` da Etapa) e o contrato não muda."""
    from processo_seletivo.editais.domain.mutabilidade import CONTRATO, Natureza
    from processo_seletivo.publicacoes.domain.changes import apply_changes

    base = {**conteudo(declara=False, com_eventos=False), "schedule": LIVRES}
    alvo = f"/schedule/id={LIVRES[0]['id']}/stageResult"
    marca = {"stageId": ETAPA, "role": "CONVOCACAO"}

    resultado, _ = apply_changes(
        base,
        [{"targetPath": alvo, "operation": "REPLACE", "newValue": marca}],
        publication_id="retificacao-de-teste",
    )

    assert resultado["schedule"][0]["stageResult"] == marca
    assert CONTRATO[("schedule", "stageResult")].natureza is Natureza.DERIVADO
