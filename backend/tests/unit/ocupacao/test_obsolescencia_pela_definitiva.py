"""A definitiva da verificação que deixou de conferir torna a apuração obsoleta (185, FR-8708).

`estado_do_marco` passou a recusar a ordem cujo recorte depende de uma definitiva pendente ou
desatualizada. Para quem emite, é recusa; para `causas_de_obsolescencia`, que serve às telas da
ocupação e aos comandos que perguntam se a apuração ainda vale, é causa — com a frase que nomeia a
Etapa a corrigir —, e não uma página que deixa de abrir. As outras recusas continuam subindo.

As consultas da função são isoladas: o que se prende aqui é o tratamento da recusa.
"""

from types import SimpleNamespace

import pytest

from processo_seletivo.ocupacao.application import selectors
from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.shared.api.problems import DomainError

APURACAO = SimpleNamespace(
    edital=SimpleNamespace(id="edital"),
    perfil_id="perfil",
    marco_id="marco",
    lista_id=None,
    ato_id="ato",
    corte_id=None,
)


@pytest.fixture
def sem_banco(monkeypatch):
    monkeypatch.setattr(selectors, "ato_vigente", lambda **_: SimpleNamespace(id="ato"))
    monkeypatch.setattr(selectors, "geracao_vigente", lambda **_: [])
    monkeypatch.setattr(selectors, "_quadro_retificado", lambda *_, **__: False)
    monkeypatch.setattr(selectors, "_movimento_posterior", lambda *_: False)
    monkeypatch.setattr(selectors, "_registros_posteriores", lambda *_: set())


def _recusa(codigo, mensagem):
    def recusar(**_):
        raise DomainError(codigo, mensagem, 409)

    return recusar


def test_a_definitiva_desatualizada_vira_causa_e_nao_derruba_a_leitura(sem_banco, monkeypatch):
    mensagem = "Confira e corrija o resultado definitivo de Verificação PPI."
    monkeypatch.setattr(
        selectors, "estado_do_marco", _recusa("definitiva_da_etapa_desatualizada", mensagem)
    )

    causas = selectors.causas_de_obsolescencia(APURACAO)

    assert causas == [{"causa": nomes.CAUSA_ORDEM_SUCEDIDA, "descricao": mensagem}]


def test_outra_recusa_do_estado_do_marco_continua_subindo(sem_banco, monkeypatch):
    monkeypatch.setattr(selectors, "estado_do_marco", _recusa("marco_inexistente", "Não há."))

    with pytest.raises(DomainError, match="Não há"):
        selectors.causas_de_obsolescencia(APURACAO)
