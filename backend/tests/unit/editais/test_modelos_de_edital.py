"""O que o modelo diz sobre si, derivado do conteúdo (188, FR-9015, FR-9032, UX-1123, FR-9016).

Funções puras. O risco que estes testes cobrem é o de uma etiqueta que mente: a biblioteca promete
"Sorteio" a quem procura sorteio, e a revisão promete nomear todo contexto da oferta de origem.
"""

from processo_seletivo.editais.domain import modelos
from processo_seletivo.editais.domain.secoes import POR_CHAVE

AMPLA = "m-ampla"
TITULO = POR_CHAVE["apresentacao"].title
COTA = "m-cota"


def conteudo(**extra):
    base = {
        "profiles": [
            {
                "code": "P1",
                "name": "Técnico em Informática",
                "immediateVacancies": 40,
                "reserveType": "NONE",
                "competitionModalities": [
                    {"id": AMPLA, "code": "AC", "name": "Ampla concorrência"},
                    {
                        "id": COTA,
                        "code": "L1",
                        "name": "Escola pública",
                        "normativeRule": {"foundation": "Lei 12.711/2012"},
                    },
                ],
                "vacancyTable": [
                    {"modalityId": None, "immediateVacancies": 20},
                    {"modalityId": COTA, "immediateVacancies": 20},
                ],
                "classificationMilestones": [
                    {
                        "orderProduction": "POR_SORTEIO",
                        "appealWindow": {"admits": True, "durationDays": 2},
                    }
                ],
            }
        ],
        "schedule": [
            {"description": "Período de inscrições"},
            {"description": "Sorteio público"},
        ],
        "stages": [],
        "documentRequirements": [{"key": "rg", "moment": "AT_CALL"}],
        "sections": [
            {"key": "apresentacao", "content": "Texto do Campus Vitória"},
            {"key": "disposicoes-finais", "content": ""},
            {"key": "perfis", "content": "gerada"},
        ],
        "attachments": [{"label": "Anexo I — Autodeclaração"}],
        "coincidentCpfRule": None,
        "matriculationRequest": {"moment": "NA_CONVOCACAO"},
    }
    base.update(extra)
    return base


def chaves(lista):
    return [item.chave for item in lista]


# --- características (FR-9015) -------------------------------------------------------------------


def test_um_edital_de_sorteio_com_cotas_se_anuncia_como_tal():
    assert chaves(modelos.caracteristicas(conteudo())) == [
        "sorteio",
        "cotas",
        "recurso",
        "convocacao",
        "requerimento",
    ]


def test_a_ampla_declarada_como_modalidade_nao_e_acao_afirmativa():
    """Só a linha que aponta Modalidade reservada é cota; Modalidade sozinha não é."""
    perfil = conteudo()["profiles"][0]
    perfil["vacancyTable"] = [{"modalityId": None, "immediateVacancies": 40}]
    assert "cotas" not in chaves(modelos.caracteristicas(conteudo(profiles=[perfil])))


def test_barema_etapas_pontuacao_e_reserva():
    perfil = {
        **conteudo()["profiles"][0],
        "reserveType": "UNLIMITED",
        "vacancyTable": [],
        "classificationMilestones": [{"orderProduction": "POR_PONTUACAO"}],
    }
    etapas = [
        {"name": "Títulos", "order": 1, "criteria": [{"name": "Doutorado"}, {"name": "Mestre"}]},
        {"name": "Entrevista", "order": 2, "forma": "DECISORIA"},
    ]
    achadas = modelos.caracteristicas(conteudo(profiles=[perfil], stages=etapas))
    assert chaves(achadas)[:4] == ["pontuacao", "barema", "etapas", "reserva"]
    assert [c.rotulo for c in achadas if c.chave == "etapas"] == ["2 Etapas"]


def test_o_acervo_anterior_a_030_sorteia_pelo_metodo_declarado():
    perfil = {
        **conteudo()["profiles"][0],
        "classificationMilestones": [{"drawMethod": {"algorithm": "X"}}],
    }
    assert "sorteio" in chaves(modelos.caracteristicas(conteudo(profiles=[perfil])))


def test_conteudo_vazio_nao_inventa_caracteristica():
    assert modelos.caracteristicas({}) == []


# --- o que vem ------------------------------------------------------------------------------------


def test_o_resumo_conta_so_as_secoes_que_a_copia_leva():
    resumo = modelos.resumo_do_conteudo(conteudo())
    assert resumo == {
        "perfis": 1,
        "eventos": 2,
        "etapas": 0,
        "documentos": 1,
        "anexos": 1,
        "secoes": 1,
    }


# --- itens a revisar (FR-9032) --------------------------------------------------------------------


def test_os_itens_a_revisar_nomeiam_as_categorias_do_conteudo():
    itens = modelos.itens_a_revisar(conteudo())
    assert {item["categoria"] for item in itens} == {
        "vagas",
        "fundamentos",
        "datas",
        "textos",
        "anexos",
    }
    assert {"categoria": "vagas", "rotulo": "Técnico em Informática"} in itens
    assert [item["rotulo"] for item in itens if item["categoria"] == "textos"] == [TITULO]
    assert [item["rotulo"] for item in itens if item["categoria"] == "datas"] == [
        "Período de inscrições",
        "Sorteio público",
    ]
    assert [item["rotulo"] for item in itens if item["categoria"] == "fundamentos"] == [
        "Escola pública — Técnico em Informática"
    ]


def test_os_itens_nao_carregam_valor_normativo():
    """Só rótulos (Princípio II): nem o número de vagas nem o e-mail vão para a trilha."""
    texto = repr(modelos.itens_a_revisar(conteudo()))
    assert "40" not in texto
    assert "selecao@campus.example" not in texto
    assert "Campus Vitória" not in texto


def test_a_regra_legada_de_cpf_coincidente_nao_vira_item_de_contato():
    # 193 (FR-9505): o e-mail da regra saiu; um Edital legado copiado não pede revisão dele.
    legado = conteudo(coincidentCpfRule={"institutionalEmail": "selecao@campus.example"})
    assert "contatos" not in {item["categoria"] for item in modelos.itens_a_revisar(legado)}


def test_perfil_sem_vaga_e_secao_vazia_nao_viram_item():
    perfil = {**conteudo()["profiles"][0], "immediateVacancies": 0, "vacancyTable": []}
    itens = modelos.itens_a_revisar(conteudo(profiles=[perfil], sections=[], schedule=[]))
    assert "vagas" not in {item["categoria"] for item in itens}
    assert "textos" not in {item["categoria"] for item in itens}


def test_os_grupos_seguem_a_ordem_das_categorias_e_dizem_a_etapa():
    grupos = modelos.itens_por_categoria(modelos.itens_a_revisar(conteudo()))
    assert [grupo["chave"] for grupo in grupos] == [
        "vagas",
        "datas",
        "textos",
        "anexos",
        "fundamentos",
    ]
    assert {grupo["chave"]: grupo["etapa"] for grupo in grupos} == {
        "vagas": "perfis",
        "datas": "cronograma",
        "textos": "conteudo",
        "anexos": "anexos",
        "fundamentos": "perfis",
    }


# --- síntese (UX-1123) ----------------------------------------------------------------------------


def test_a_sintese_lista_as_etapas_pela_ordem_e_a_forma_da_classificacao():
    etapas = [
        {"name": "Entrevista", "order": 2, "forma": "DECISORIA"},
        {"name": "Títulos", "order": 1, "criteria": [{"name": "Doutorado"}]},
    ]
    sintese = modelos.sintese_das_etapas(conteudo(stages=etapas))
    assert sintese["etapas"] == [
        {"nome": "Títulos", "forma": "com nota", "criterios": 1},
        {"nome": "Entrevista", "forma": "apto ou inapto", "criterios": 0},
    ]
    assert sintese["classificacao"] == "por sorteio"


def test_declara_sorteio_pelo_marco_ou_pelo_metodo_comum():
    assert modelos.declara_sorteio(conteudo())
    sem = {**conteudo()["profiles"][0], "classificationMilestones": []}
    assert not modelos.declara_sorteio(conteudo(profiles=[sem]))
    assert modelos.declara_sorteio(conteudo(profiles=[sem], drawMethod={"algorithm": "X"}))


# --- busca (FR-9016) ------------------------------------------------------------------------------


def test_a_busca_ignora_acento_e_maiusculas():
    assert modelos.corresponde_a_busca("SELECAO", "Seleção de tutores")
    assert modelos.corresponde_a_busca("açõe", "Ações afirmativas")
    assert not modelos.corresponde_a_busca("bolsista", "Seleção de tutores")
    assert modelos.corresponde_a_busca("  ", "qualquer coisa")


def test_cada_categoria_mostra_ate_tres_e_conta_o_resto():
    """Revisão de UX do #605: trinta Eventos não viram um parágrafo."""
    eventos = [{"description": f"Evento {n}"} for n in range(1, 8)]
    grupos = modelos.itens_por_categoria(modelos.itens_a_revisar(conteudo(schedule=eventos)))
    datas = next(grupo for grupo in grupos if grupo["chave"] == "datas")
    assert datas["visiveis"] == ["Evento 1", "Evento 2", "Evento 3"]
    assert datas["restantes"] == 4
    assert len(datas["itens"]) == 7


def test_o_titulo_nao_repete_o_numero_do_edital():
    """Revisão de UX do #605: "Edital 26/2026 — Edital 26/2026 — …" vira um número só."""
    assert (
        modelos.titulo_sem_o_numero("26", 2026, "Edital 26/2026 — seleção por sorteio")
        == "seleção por sorteio"
    )
    assert modelos.titulo_sem_o_numero("26", 2026, "Seleção de tutores") == "Seleção de tutores"
    assert modelos.titulo_sem_o_numero("26", 2026, "Edital 26/2026") == "Edital 26/2026"
    # Prefixo de outro número não é o deste Edital: "Edital 2/2026" não é começo de "Edital 26/…".
    outro = "Edital 26/2026 — outro"
    assert modelos.titulo_sem_o_numero("2", 2026, outro) == outro


def test_o_modelo_da_instituicao_nao_ganha_a_categoria_dos_trechos():
    """201, FR-10437: a sétima categoria é só do modelo do GPS, e os grupos da `188` não mudam."""
    itens = modelos.itens_a_revisar(conteudo())
    assert "trechos" not in {item["categoria"] for item in itens}
    assert not any("etapa" in item for item in itens)
    grupos = modelos.itens_por_categoria(itens)
    rotulos = {chave: rotulo for chave, rotulo, _ in modelos.CATEGORIAS_A_REVISAR}
    assert [grupo["rotulo"] for grupo in grupos] == [rotulos[grupo["chave"]] for grupo in grupos]
