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
        == "No Edital, veja a etapa da lista reservada."
    )


def test_o_que_e_de_todos_fica():
    texto = "Ampla concorrência: 8º lugar. Diploma, Título de eleitor, Prova e Entrevista."
    assert trocar(texto) == texto


def test_a_autorizacao_e_um_ponto_so(monkeypatch):
    monkeypatch.setattr(exposicao, "MOSTRA_O_NOME_DA_LISTA", True)
    assert exposicao.nomes_reservados(_conteudo()) == {}
