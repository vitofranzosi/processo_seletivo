"""O tipo "data de nascimento do cadastro", na elaboração e na publicação (281)."""

import pytest

from processo_seletivo.classificacao.domain.cenarios_da_previa import _valor_do_fato
from processo_seletivo.editais.api.serializers import DeclaredFactSerializer
from processo_seletivo.editais.domain import fatos
from processo_seletivo.editais.domain.perfis import ProfileValidationError, validate_declared_facts
from processo_seletivo.editais.domain.validation import (
    ATO_DE_PUBLICACAO,
    Severity,
    _coerencia_dos_fatos,
    _nascimento_pedido_a_mao,
)


def fato(tipo, nome="Data de nascimento", codigo="NASC"):
    return {"id": codigo, "code": codigo, "label": nome, "type": tipo}


def conteudo(*exigidos):
    return {"profiles": [{"id": "p", "code": "P01", "declaredFacts": list(exigidos)}]}


def test_o_tipo_novo_passa_pela_elaboracao_e_pela_publicacao():
    validate_declared_facts([fato("NASCIMENTO")])
    enviado = {**fato("NASCIMENTO"), "id": "00000000-0000-0000-0000-000000000281"}
    assert DeclaredFactSerializer(data=enviado).is_valid()
    assert not DeclaredFactSerializer(data={**enviado, "type": "OUTRO"}).is_valid()
    assert _coerencia_dos_fatos(conteudo(fato("NASCIMENTO"))) == []


def test_duas_datas_de_nascimento_no_mesmo_perfil_sao_recusadas():
    dois = [fato("NASCIMENTO"), fato("NASCIMENTO", codigo="NASC2")]

    with pytest.raises(ProfileValidationError, match="uma vez no Perfil"):
        validate_declared_facts(dois)
    (achado,) = _coerencia_dos_fatos(conteudo(*dois))
    assert achado.code == "declared_fact_birth_duplicated"
    assert achado.severity == Severity.BLOCKING_ERROR


@pytest.mark.parametrize(
    ("exigido", "avisa"),
    [
        (fato("DATA"), True),
        (fato("DATA", "Data da conclusão do curso"), False),
        (fato("NASCIMENTO"), False),
        (fato("INTEIRO", "Ano de nascimento"), False),
    ],
    ids=["pedida à mão", "outra data", "do cadastro", "número"],
)
def test_so_a_data_de_nascimento_pedida_a_mao_recebe_aviso(exigido, avisa):
    achados = _nascimento_pedido_a_mao(conteudo(exigido), ato=ATO_DE_PUBLICACAO)

    assert bool(achados) is avisa
    assert all(achado.severity == Severity.WARNING for achado in achados), "avisa, e não impede"


def test_a_previa_da_classificacao_trata_como_data():
    assert _valor_do_fato(fato("NASCIMENTO"), 0, 1) == _valor_do_fato(fato("DATA"), 0, 1)


def test_todo_tipo_tem_nome_em_palavras():
    assert set(fatos.NOMES) == set(fatos.TIPOS)
