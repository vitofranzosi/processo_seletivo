"""O nome da lista reservada não chega a quem atende, até a instituição autorizar (FR-14923)."""

from processo_seletivo.apoio.domain import exposicao

PPI = "Pessoas pretas, pardas e indígenas"
CONTEUDO = {
    "profiles": [
        {
            "competitionModalities": [
                {"id": "ac", "code": "AC", "name": "Ampla concorrência"},
                {"id": "ppi", "code": "PPI", "name": PPI},
                {"id": "pcd", "code": "PCD", "name": "Pessoas com deficiência"},
            ]
        }
    ],
    "documentRequirements": [
        {"id": "1", "name": "Diploma", "modalityId": None},
        {"id": "2", "name": "Laudo", "modalityId": "pcd"},
        {"id": "3", "name": "Título de eleitor", "modalityId": "ac"},
    ],
}


def _conteudo():
    from processo_seletivo.editais.domain import alcance

    etapas = [
        {"id": "e1", "name": "Prova"},
        {"id": "e2", "name": "Verificação da autodeclaração", alcance.CHAVE: ["PPI"]},
        {"id": "e3", "name": "Entrevista", alcance.CHAVE: ["PPI", "AC"]},
    ]
    return CONTEUDO | {"stages": etapas}


def trocar(texto):
    return exposicao.sem_os_nomes(texto, exposicao.nomes_reservados(_conteudo()))


def test_o_nome_da_lista_do_documento_e_da_etapa_saem():
    assert trocar(f"{PPI}: 2º lugar.") == "lista reservada: 2º lugar."
    assert trocar("Pela lista pessoas com deficiência.") == "Pela lista reservada."
    assert trocar("Falta: Laudo.") == "Falta: documento da lista reservada."
    assert (
        trocar("No Edital, veja a etapa Verificação da autodeclaração.")
        == "No Edital, veja a etapa reservada."
    )


def test_o_que_e_de_todos_fica():
    texto = "Ampla concorrência: 8º lugar. Diploma, Título de eleitor, Prova e Entrevista."
    assert trocar(texto) == texto


def test_a_autorizacao_e_um_ponto_so(monkeypatch):
    monkeypatch.setattr(exposicao, "MOSTRA_O_NOME_DA_LISTA", True)
    assert exposicao.nomes_reservados(_conteudo()) == {}


def test_a_frase_nao_fica_quebrada():
    """ "Pela reserva lista reservada" e "discordar de a da lista": quem atendeu achou defeito."""
    etapa = "Verificação da autodeclaração"
    assert trocar(f"Se você discordar de {etapa}.") == "Se você discordar de Etapa reservada."
    assert trocar(f"passa também por esta etapa: {etapa}.").endswith("esta etapa: Etapa reservada.")
    assert trocar(f"deixa de concorrer pela reserva {PPI}") == "deixa de concorrer pela reserva"


def test_o_documento_recortado_pelo_codigo_tambem_sai():
    """Os modelos de referência recortam por `modalityCode`, com o id nulo (044)."""
    laudo = {"id": "9", "name": "Laudo com CID", "modalityId": None, "modalityCode": "PCD"}
    conteudo = CONTEUDO | {"documentRequirements": [laudo]}
    assert exposicao.nomes_reservados(conteudo)["Laudo com CID"] == exposicao.DOCUMENTO
    assert exposicao.documento_reservado(laudo, conteudo)


def test_o_nome_pedido_a_todos_nao_se_troca():
    conteudo = CONTEUDO | {
        "documentRequirements": [
            {"id": "1", "name": "RG", "modalityId": None},
            {"id": "2", "name": "RG", "modalityId": "pcd"},
        ]
    }
    assert "RG" not in exposicao.nomes_reservados(conteudo)


def test_a_ampla_e_a_que_o_perfil_aponta_e_nao_a_do_nome():
    perfil = {
        "generalCompetitionModalityId": "ac",
        "competitionModalities": [
            {"id": "ac", "code": "AC", "name": "Ampla Concorrência (AC)"},
            {"id": "ppi", "code": "PPI", "name": PPI},
        ],
    }
    assert exposicao.listas_reservadas({"profiles": [perfil]}) == {"ppi"}
