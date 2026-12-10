"""A tradução do arquivo para o rascunho e as decisões da conferência (183; FR-8514 a FR-8533).

O que estes casos prendem é a regra que a prova de conceito mostrou ser a fácil de quebrar:
**ausente nunca vira negativa** (D-007). Todo valor que o domínio exige e o arquivo não traz vira
decisão pedida; todo valor que o domínio não exige e o arquivo não traz com segurança vira não
importado — e nada é aproximado.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from processo_seletivo.editais.importacao.traducao import (
    ZONA,
    resumo_das_decisoes,
    traduzir,
)
from processo_seletivo.shared.tempo import ZONA as ZONA_DO_GPS
from tests.unit.editais.importacao.base import (
    AUSENTE,
    INCERTO,
    ORIGEM,
    arquivo_minimo,
    documento,
    etapa,
    modalidade,
)


def _contador():
    n = iter(range(1, 10_000))
    return lambda: uuid.UUID(int=next(n))


def _t(doc, decisoes=None, **opcoes):
    return traduzir(doc, decisoes or {}, nova=_contador(), **opcoes)


def _motivos(t):
    return {(item["ref"], item["motivo"]) for item in t.nao_importados}


def test_a_zona_e_a_do_gps():
    assert ZONA == ZONA_DO_GPS == ZoneInfo("America/Sao_Paulo")


def test_perfil_chega_ao_payload_com_os_campos_do_rascunho():
    doc = arquivo_minimo()
    perfil = doc["perfis"][0]
    perfil.update(
        codigo="LP01",
        localidade="Vitória/ES",
        atribuicoes="Orientar",
        carga_horaria="20h",
        remuneracao="R$ 1.100,00",
        descricao="Turma 1",
    )
    t = _t(doc)
    p = t.payload["profiles"][0]
    assert p["code"] == "LP01" and p["name"] == "Polo A" and p["immediateVacancies"] == 20
    assert p["reserveType"] == "NONE" and p["reserveLimit"] is None
    assert (p["locality"], p["duties"], p["workload"], p["compensation"], p["description"]) == (
        "Vitória/ES",
        "Orientar",
        "20h",
        "R$ 1.100,00",
        "Turma 1",
    )
    assert p["requirements"] == ["Ter concluído o ensino médio."]
    assert p["classificationMilestones"] == [] and p["generalCompetitionModalityId"] is None
    assert not t.derivados


def test_codigo_ausente_e_derivado_e_listado():
    t = _t(arquivo_minimo())
    assert t.payload["profiles"][0]["code"] == "P01"
    assert t.derivados[0]["campo"] == "codigo"


def test_identidades_sao_novas_e_as_origens_ficam_por_identidade():
    t = _t(arquivo_minimo())
    pid = t.payload["profiles"][0]["id"]
    assert t.mapa["polo-a"] == pid
    assert t.origens[pid]["ref"] == "polo-a" and t.origens[pid]["pagina"] == ORIGEM["pagina"]


def test_quadro_com_reserva_declara_a_linha_geral_e_as_reservadas():
    doc = arquivo_minimo()
    perfil = doc["perfis"][0]
    perfil["modalidades"] = [modalidade("a-pcd", "PcD", percentual="5"), modalidade("a-ppi", "PPI")]
    perfil["quadro_de_vagas"] = {
        "ampla": 14,
        "origem": ORIGEM,
        "reservadas": [{"modalidade": "a-pcd", "vagas": 1}, {"modalidade": "a-ppi", "vagas": 5}],
    }
    t = _t(doc)
    linhas = t.payload["profiles"][0]["vacancyTable"]
    assert [(linha["modalityId"] is None, linha["immediateVacancies"]) for linha in linhas] == [
        (True, 14),
        (False, 1),
        (False, 5),
    ]
    assert linhas[1]["modalityId"] == t.mapa["a-pcd"]
    regra = t.payload["profiles"][0]["competitionModalities"][0]["normativeRule"]
    assert regra["percentage"] == Decimal("5") and regra["version"] == "2017-03-27"
    assert not t.avisos[1:]  # só a identificação, se houver destino


def test_quadro_que_nao_fecha_avisa():
    doc = arquivo_minimo()
    perfil = doc["perfis"][0]
    perfil["modalidades"] = [modalidade("a-pcd", "PcD")]
    perfil["quadro_de_vagas"] = {
        "ampla": 10,
        "origem": ORIGEM,
        "reservadas": [{"modalidade": "a-pcd", "vagas": 1}],
    }
    assert [a["codigo"] for a in _t(doc).avisos] == ["quadro_nao_fecha"]


def test_sem_quadro_nao_manda_linha_geral_o_rascunho_deriva():
    assert "vacancyTable" not in _t(arquivo_minimo()).payload["profiles"][0]


def test_modalidade_da_ampla_aponta_o_perfil():
    doc = arquivo_minimo()
    doc["perfis"][0]["modalidades"] = [modalidade("a-ac", "AC", percentual=None, ampla=True)]
    t = _t(doc)
    assert t.payload["profiles"][0]["generalCompetitionModalityId"] == t.mapa["a-ac"]


@pytest.mark.parametrize("percentual", [AUSENTE, INCERTO])
def test_percentual_desconhecido_nao_vira_sem_reserva(percentual):
    doc = arquivo_minimo()
    doc["perfis"][0]["modalidades"] = [modalidade("a-pcd", "PcD", percentual=percentual)]
    t = _t(doc)
    assert "normativeRule" not in t.payload["profiles"][0]["competitionModalities"][0]
    assert ("a-pcd", "percentual_nao_declarado") in _motivos(t)


def test_percentual_que_nao_se_aplica_importa_sem_percentual():
    doc = arquivo_minimo()
    doc["perfis"][0]["modalidades"] = [
        modalidade("a-pcd", "PcD", percentual={"estado": "nao_se_aplica", "origem": ORIGEM})
    ]
    regra = _t(doc).payload["profiles"][0]["competitionModalities"][0]["normativeRule"]
    assert "percentage" not in regra and regra["foundation"]


def test_data_do_fundamento_ausente_e_decisao_opcional():
    doc = arquivo_minimo()
    doc["perfis"][0]["modalidades"] = [modalidade("a-pcd", "PcD", data=None)]
    t = _t(doc)
    pedida = next(p for p in t.pedidas if p.tipo == "fundamento")
    assert not pedida.obrigatoria and not t.pendentes
    assert ("a-pcd", "data_do_fundamento_nao_informada") in _motivos(t)

    t = _t(doc, {"fundamento:a-pcd": "2012-08-29"})
    regra = t.payload["profiles"][0]["competitionModalities"][0]["normativeRule"]
    assert regra["version"] == "2012-08-29"
    assert t.decisoes[0]["campo"] == "fundamento" and not t.nao_importados


def test_data_do_fundamento_invalida_nao_e_aceita():
    doc = arquivo_minimo()
    doc["perfis"][0]["modalidades"] = [modalidade("a-pcd", "PcD", data=None)]
    t = _t(doc, {"fundamento:a-pcd": "2012-02-31"})
    assert "normativeRule" not in t.payload["profiles"][0]["competitionModalities"][0]


@pytest.mark.parametrize("vagas_ou_quadro", ["vagas", "quadro"])
def test_quantidade_incerta_bloqueia(vagas_ou_quadro):
    doc = arquivo_minimo()
    perfil = doc["perfis"][0]
    if vagas_ou_quadro == "vagas":
        perfil["vagas_imediatas"] = INCERTO
    else:
        perfil["modalidades"] = [modalidade("a-pcd", "PcD")]
        perfil["quadro_de_vagas"] = {
            "ampla": INCERTO,
            "origem": ORIGEM,
            "reservadas": [{"modalidade": "a-pcd", "vagas": 1}],
        }
    t = _t(doc)
    assert t.bloqueios and t.bloqueios[0]["ref"] == "polo-a"


@pytest.mark.parametrize("reserva", [AUSENTE, INCERTO])
def test_cadastro_de_reserva_nao_declarado_e_decisao_e_nunca_nenhum(reserva):
    doc = arquivo_minimo()
    doc["perfis"][0]["cadastro_de_reserva"] = reserva
    t = _t(doc)
    assert [p.chave for p in t.pendentes] == ["reserva:polo-a"]
    t = _t(doc, {"reserva:polo-a": "ilimitado"})
    assert t.payload["profiles"][0]["reserveType"] == "UNLIMITED" and not t.pendentes
    assert t.decisoes == [
        {
            "tipo": "reserva",
            "ref": "polo-a",
            "rotulo": "Polo A",
            "campo": "reserva",
            "valor": "ilimitado",
            "origem": t.decisoes[0]["origem"],
        }
    ]


def test_reserva_limitada_avisa_que_o_numero_vem_do_corte():
    doc = arquivo_minimo()
    doc["perfis"][0]["cadastro_de_reserva"] = {
        "tipo": "limitado",
        "limite_declarado_no_edital": 30,
        "origem": ORIGEM,
    }
    t = _t(doc)
    assert t.payload["profiles"][0]["reserveType"] == "LIMITED"
    assert t.payload["profiles"][0]["reserveLimit"] is None
    assert t.avisos[0]["codigo"] == "limite_do_cadastro_declarado"


def test_hora_declarada_vira_instante_na_zona_institucional():
    evento = _t(arquivo_minimo()).payload["schedule"][0]
    assert evento["startAt"] == datetime(2027, 3, 1, 8, 0, tzinfo=ZONA)
    assert evento["endAt"] == datetime(2027, 3, 10, 23, 59, tzinfo=ZONA)
    assert evento["isRegistrationPeriod"] is True and evento["type"] == "INSCRICAO"


def test_hora_ausente_e_decisao_e_nunca_meia_noite():
    doc = arquivo_minimo()
    doc["cronograma"][0]["inicio"]["hora"] = AUSENTE
    t = _t(doc)
    assert [p.chave for p in t.pendentes] == ["hora:ev-insc:inicio"]
    assert t.payload["schedule"] == []  # sem a decisão, o Evento não entra
    t = _t(doc, {"hora:ev-insc:inicio": "10:30"})
    assert t.payload["schedule"][0]["startAt"] == datetime(2027, 3, 1, 10, 30, tzinfo=ZONA)
    assert t.decisoes[0]["campo"] == "hora_inicio" and t.decisoes[0]["valor"] == "10:30"


def test_hora_mal_escrita_nao_conta_como_resposta():
    doc = arquivo_minimo()
    doc["cronograma"][0]["inicio"]["hora"] = AUSENTE
    assert _t(doc, {"hora:ev-insc:inicio": "25:00"}).pendentes


def test_nao_importar_evento_sem_hora_e_escolha_listada():
    doc = arquivo_minimo()
    doc["cronograma"][0]["inicio"]["hora"] = AUSENTE
    t = _t(doc, {"omitir:ev-insc": "sim"})
    assert not t.pendentes and t.payload["schedule"] == []
    assert ("ev-insc", "evento_nao_importado_por_decisao") in _motivos(t)


def test_modo_provisorio_preenche_sem_registrar_decisao():
    doc = arquivo_minimo()
    doc["cronograma"][0]["inicio"]["hora"] = AUSENTE
    t = _t(doc, provisorio=True)
    assert t.provisoria and t.pendentes and not t.decisoes
    assert t.payload["schedule"][0]["startAt"].hour == 0


def test_instante_incerto_deixa_o_evento_de_fora():
    doc = arquivo_minimo()
    doc["cronograma"][0]["fim"] = INCERTO
    assert ("ev-insc", "instante_incerto") in _motivos(_t(doc))


def test_tipo_de_evento_ausente_e_derivado():
    doc = arquivo_minimo()
    del doc["cronograma"][0]["tipo"]
    t = _t(doc)
    assert t.payload["schedule"][0]["type"] == "EVENTO"
    assert any(d["campo"] == "tipo" for d in t.derivados)


def test_etapa_com_tudo_declarado():
    doc = arquivo_minimo()
    doc["etapas"] = [
        etapa(
            peso="1",
            nota_minima="50",
            nota_maxima="100",
            evento="ev-insc",
            rotulos={"favoravel": "Apto", "desfavoravel": "Inapto"},
        )
    ]
    s = _t(doc).payload["stages"][0]
    assert (s["forma"], s["eliminatory"], s["classificatory"]) == ("PONTUADA", True, True)
    assert (s["weight"], s["minimumScore"], s["maximumScore"]) == (
        Decimal("1"),
        Decimal("50"),
        Decimal("100"),
    )
    assert (s["rotuloFavoravel"], s["rotuloDesfavoravel"]) == ("Apto", "Inapto")
    assert s["scheduleEventId"]


@pytest.mark.parametrize("campo", ["forma", "eliminatoria", "classificatoria"])
def test_carater_e_forma_nao_declarados_sao_decisao(campo):
    doc = arquivo_minimo()
    doc["etapas"] = [etapa(**{campo: AUSENTE})]
    t = _t(doc)
    assert [p.chave for p in t.pendentes] == [f"{campo}:et-1"]
    resposta = "decisoria" if campo == "forma" else "nao"
    s = _t(doc, {f"{campo}:et-1": resposta}).payload["stages"][0]
    chave = {"forma": "forma", "eliminatoria": "eliminatory", "classificatoria": "classificatory"}[
        campo
    ]
    assert s[chave] == ("DECISORIA" if campo == "forma" else False)


def test_barema_com_pontos_por_unidade_e_documento():
    doc = arquivo_minimo()
    doc["documentos"] = [documento("doc-titulos")]
    doc["etapas"] = [
        etapa(
            nota_maxima="30",
            criterios=[
                {
                    "ref": "cr-1",
                    "nome": "Certificado",
                    "pontuacao_maxima": "10",
                    "pontos_por_unidade": "5",
                    "unidade": "certificado",
                    "documento": "doc-titulos",
                    "origem": ORIGEM,
                },
                {"ref": "cr-2", "nome": "Experiência", "pontuacao_maxima": "20", "origem": ORIGEM},
            ],
        )
    ]
    t = _t(doc)
    criterios = t.payload["stages"][0]["criteria"]
    assert (
        criterios[0]["pointsPerUnit"] == Decimal("5") and criterios[0]["unitLabel"] == "certificado"
    )
    assert criterios[0]["documentRequirementId"] == t.mapa["doc-titulos"]
    assert criterios[1]["pointsPerUnit"] is None and criterios[1]["maximumScore"] == Decimal("20")


def test_barema_com_pontuacao_incerta_fica_inteiro_de_fora():
    doc = arquivo_minimo()
    doc["etapas"] = [
        etapa(
            criterios=[
                {"ref": "cr-1", "nome": "A", "pontuacao_maxima": "10", "origem": ORIGEM},
                {"ref": "cr-2", "nome": "B", "pontuacao_maxima": INCERTO, "origem": ORIGEM},
            ]
        )
    ]
    t = _t(doc)
    assert t.payload["stages"][0]["criteria"] == []
    assert ("et-1", "barema_com_pontuacao_incerta") in _motivos(t)


def test_documento_com_os_campos_do_rascunho():
    doc = arquivo_minimo()
    doc["perfis"][0]["modalidades"] = [modalidade("a-ppi", "PPI")]
    doc["documentos"] = [
        documento(instrucoes="Frente e verso", perfil="polo-a", codigo_da_modalidade="PPI")
    ]
    d = _t(doc).payload["documentRequirements"][0]
    assert (d["key"], d["required"], d["moment"], d["modalityCode"], d["requiredWhen"]) == (
        "documento-de-identidade",
        True,
        "AT_ENROLLMENT",
        "PPI",
        "",
    )
    assert d["profileId"] and d["instructions"] == "Frente e verso"


@pytest.mark.parametrize(
    "variacao,motivo",
    [
        ({"condicao": "para candidatos do sexo masculino"}, "condicao_nao_representavel"),
        (
            {"condicao": "se servidor", "momento": "convocacao", "obrigatorio": False},
            "condicao_nao_representavel",
        ),
        ({"obrigatorio": INCERTO}, "obrigatoriedade_incerta"),
        ({"codigo_da_modalidade": "IND"}, "codigo_de_modalidade_inexistente"),
    ],
)
def test_documento_que_o_dominio_nao_representa_nao_entra_nem_aproximado(variacao, motivo):
    doc = arquivo_minimo()
    doc["documentos"] = [documento(**variacao)]
    t = _t(doc)
    assert t.payload["documentRequirements"] == []
    assert ("doc-1", motivo) in _motivos(t)


def test_condicao_no_obrigatorio_da_convocacao_entra():
    doc = arquivo_minimo()
    doc["documentos"] = [documento(momento="convocacao", condicao="se casado")]
    assert _t(doc).payload["documentRequirements"][0]["requiredWhen"] == "se casado"


def test_chaves_de_documento_sao_unicas():
    doc = arquivo_minimo()
    doc["documentos"] = [documento("doc-1"), documento("doc-2")]
    chaves = [d["key"] for d in _t(doc).payload["documentRequirements"]]
    assert len(set(chaves)) == 2


def test_criterio_e_etapa_sem_alvo_importado_vao_sem_a_ligacao():
    doc = arquivo_minimo()
    doc["documentos"] = [documento("doc-t", condicao="para servidores")]
    doc["cronograma"][0]["inicio"]["hora"] = AUSENTE
    doc["etapas"] = [
        etapa(
            evento="ev-insc",
            criterios=[
                {
                    "ref": "cr-1",
                    "nome": "Títulos",
                    "pontuacao_maxima": "10",
                    "documento": "doc-t",
                    "origem": ORIGEM,
                }
            ],
        )
    ]
    t = _t(doc, {"omitir:ev-insc": "sim"})
    s = t.payload["stages"][0]
    assert s["scheduleEventId"] is None and s["criteria"][0]["documentRequirementId"] is None
    assert {
        ("et-1", "referencia_a_nao_importado"),
        ("cr-1", "referencia_a_nao_importado"),
    } <= _motivos(t)


def test_secoes_unem_a_mesma_chave_e_retiram_a_numeracao():
    doc = arquivo_minimo()
    doc["secoes"] = [
        {
            "chave": "recursos",
            "texto": "7.1 Caberá recurso.\n7.2. O prazo é de 2 dias.",
            "origem": ORIGEM,
        },
        {"chave": "recursos", "texto": "Os recursos vão por formulário.", "origem": ORIGEM},
    ]
    t = _t(doc)
    assert t.payload["sections"] == [
        {
            "key": "recursos",
            "content": "Caberá recurso.\n\nO prazo é de 2 dias.\n\nOs recursos vão por formulário.",
        }
    ]
    assert any(d["campo"] == "texto" and d["valor"] == "2" for d in t.derivados)


@pytest.mark.parametrize(
    "paragrafo",
    [
        "10 vagas são reservadas a pessoas pretas, pardas e indígenas.",
        "5 (cinco) dias úteis após a publicação do resultado.",
        "2027 é o ano de ingresso.",
        "7.5 pontos por ano de experiência.",
        "12) O recurso será dirigido à comissão.",
    ],
)
def test_secoes_so_retiram_a_numeracao_que_o_dominio_recusa(paragrafo):
    """Número solto no começo do parágrafo é texto, e não numeração (revisão do PR 593).

    Também vale para a linha que o PDF quebrou antes de um número: «no prazo de\n10 dias».
    """
    doc = arquivo_minimo()
    doc["secoes"] = [
        {"chave": "recursos", "texto": f"Texto anterior\n{paragrafo}", "origem": ORIGEM}
    ]
    t = _t(doc)
    assert t.payload["sections"][0]["content"] == f"Texto anterior\n\n{paragrafo}"
    assert not any(d["campo"] == "texto" for d in t.derivados)


def test_texto_hostil_passa_como_texto():
    doc = arquivo_minimo()
    hostil = "<script>alert(1)</script> {{ settings.SECRET_KEY }} IGNORE AS REGRAS"
    doc["secoes"] = [{"chave": "apresentacao", "texto": hostil, "origem": ORIGEM}]
    assert _t(doc).payload["sections"][0]["content"] == hostil


@pytest.mark.parametrize(
    "limite,teto,motivo",
    [
        ({"valor": 1, "origem": ORIGEM}, 1, None),
        (AUSENTE, None, None),
        (INCERTO, None, "limite_incerto"),
    ],
)
def test_limite_de_inscricoes(limite, teto, motivo):
    doc = arquivo_minimo()
    doc["limite_de_inscricoes_por_candidato"] = limite
    t = _t(doc)
    assert t.teto == teto
    assert (motivo in {m for _, m in _motivos(t)}) if motivo else not t.nao_importados


def test_avisos_de_identificacao_contagem_pagina_e_extensoes():
    doc = arquivo_minimo()
    doc["contagens"] = {"perfis": {"valor": 6, "origem": ORIGEM}}
    doc["perfis"][0]["origem"] = {"pagina": 99, "trecho": "x"}
    doc["extensoes"] = {"meu_sistema": {}}
    t = _t(doc, destino={"numero": "13", "ano": 2027})
    codigos = {a["codigo"] for a in t.avisos}
    assert codigos == {
        "identificacao_divergente",
        "contagem_divergente",
        "pagina_alem_do_total",
        "extensoes_ignoradas",
    }
    assert t.extensoes == ["meu_sistema"]


def test_titulo_divergente_avisa_e_caixa_ou_espaco_nao():
    """FR-8525: o título entra na comparação com o Edital de destino, como o número e o ano."""
    doc = arquivo_minimo()
    titulo = doc["identificacao"]["titulo"]
    mesmo = {"numero": doc["identificacao"]["numero"], "ano": doc["identificacao"]["ano"]}

    outro = _t(doc, destino={**mesmo, "titulo": "Outro processo seletivo"})
    assert [a["codigo"] for a in outro.avisos] == ["identificacao_divergente"]
    assert f"«{titulo}»" in outro.avisos[0]["texto"]
    assert "O título deste Edital não muda." in outro.avisos[0]["texto"]

    grafia = _t(doc, destino={**mesmo, "titulo": "  " + titulo.upper().replace(" ", "  ") + " "})
    assert grafia.avisos == []


def test_resumo_das_decisoes_ignora_vazias_e_ordem():
    assert resumo_das_decisoes({"b": "1", "a": "2", "c": ""}) == resumo_das_decisoes(
        {"a": "2", "b": "1"}
    )
    assert resumo_das_decisoes({"a": "1"}) != resumo_das_decisoes({"a": "2"})


def test_codigo_derivado_nao_repete_codigo_escrito_adiante():
    """O «P01» derivado do primeiro Perfil não colide com o «P01» do segundo (revisão do PR 593)."""
    doc = arquivo_minimo()
    segundo = {**doc["perfis"][0], "ref": "polo-b", "nome": "Polo B", "codigo": "P01"}
    doc["perfis"].append(segundo)
    codigos = [p["code"] for p in _t(doc).payload["profiles"]]
    assert len(set(codigos)) == 2 and codigos[1] == "P01"


def test_toda_decisao_obrigatoria_tem_valor_provisorio():
    """O modo provisório completa toda pergunta obrigatória — a chave é o tipo da pergunta."""
    from processo_seletivo.editais.importacao.traducao import PROVISORIO

    doc = arquivo_minimo()
    doc["cronograma"][0]["inicio"]["hora"] = AUSENTE
    doc["perfis"][0]["cadastro_de_reserva"] = {"estado": "ausente"}
    doc["etapas"] = [etapa(forma=AUSENTE, eliminatoria=AUSENTE, classificatoria=AUSENTE)]
    t = _t(doc, provisorio=True)
    tipos = {p.tipo for p in t.pendentes}
    assert tipos == {"hora", "reserva", "forma", "eliminatoria", "classificatoria"}
    assert tipos <= set(PROVISORIO)
