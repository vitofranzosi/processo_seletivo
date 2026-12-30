"""O tom do selo diz o que a situação significa para a pessoa (UX-155 da 063, emendada).

"Indeferido na convocação" saía em verde, com sinal de visto: a cor dizia só que o registro era
definitivo. A tabela é fechada, e situação nova sem tom reprova aqui.
"""

import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from processo_seletivo.convocacao.domain import nomes as convocacao_nomes
from processo_seletivo.portal import atendimento, situacao, situacao_da_renuncia
from tests.unit.portal.test_atendimento import ler
from tests.unit.portal.test_situacao_da_inscricao import (
    EM_CURSO,
    calcular,
    cartao,
    convocacao,
    desfecho,
    eliminada,
)

PORTAL = Path(situacao.__file__).parent


def do_desfecho(especie):
    return calcular(convocacao=convocacao(), desfecho=desfecho(especie))


def test_toda_situacao_tem_tom():
    codigos = {
        *situacao.ROTULOS,
        *(f"DESFECHO_{especie}" for especie in situacao.DESFECHOS),
        *(
            situacao_da_renuncia.RenunciaNaTela(SimpleNamespace(), estado).codigo
            for estado in ("AGUARDANDO", situacao_da_renuncia.dominio.REGISTRADA)
        ),
    }
    assert codigos == set(situacao.TOM)


@pytest.mark.parametrize(
    ("especie", "tom", "icone"),
    [
        (convocacao_nomes.ACEITE, situacao.FAVORAVEL, "confirmado"),
        (convocacao_nomes.REGULARIZACAO, situacao.FAVORAVEL, "confirmado"),
        (convocacao_nomes.INDEFERIMENTO, situacao.CONTRARIA, "contrario"),
        (convocacao_nomes.NAO_ATENDIMENTO, situacao.CONTRARIA, "contrario"),
        (convocacao_nomes.INERCIA, situacao.CONTRARIA, "contrario"),
        (convocacao_nomes.DESISTENCIA_EXPRESSA, situacao.NEUTRA, "encerrado"),
        (convocacao_nomes.RECLASSIFICACAO, situacao.NEUTRA, "encerrado"),
    ],
)
def test_o_desfecho_da_convocacao(especie, tom, icone):
    resultado = do_desfecho(especie)
    assert (resultado.tom, resultado.icone) == (tom, icone)


def test_a_eliminacao_nao_e_favoravel():
    resultado = calcular(resultados_das_etapas=[eliminada()])
    assert (resultado.tom, resultado.icone) == (situacao.CONTRARIA, "contrario")


def test_o_que_espera_e_andamento_e_deixa_de_ser_quando_nada_mais_vem():
    assert calcular(cartoes=[cartao()]).tom == situacao.ANDAMENTO
    parado = calcular(cartoes=[cartao()], processo_final=True)
    assert parado.codigo == situacao.AGUARDANDO_CHAMADA
    assert (parado.tom, parado.icone) == (situacao.NEUTRA, "encerrado")


@pytest.mark.parametrize(
    ("da_pagina", "tom"),
    [
        (atendimento.TAREFA_NO_GPS, situacao.PEDE_ACAO),
        (atendimento.ORIENTADA, situacao.PEDE_ACAO),
        (atendimento.PARTE_FEITA, situacao.ANDAMENTO),
        (atendimento.VENCIDA, situacao.ANDAMENTO),
    ],
)
def test_a_convocacao_so_pede_acao_quando_a_vez_e_da_pessoa(da_pagina, tom):
    resultado = calcular(
        convocacao=convocacao(),
        estado=EM_CURSO,
        atendimento=atendimento.Atendimento(situacao=da_pagina, acao=atendimento.Elo("a", "b")),
    )
    assert resultado.codigo == situacao.CONVOCADO
    assert (resultado.tom, resultado.icone) == (tom, "relogio")


def test_o_visto_e_so_do_favoravel():
    assert [tom for tom, icone in situacao.ICONE_DO_TOM.items() if icone == "confirmado"] == [
        situacao.FAVORAVEL
    ]


def test_cada_tom_tem_regra_na_folha_e_cada_icone_tem_desenho():
    folha = (PORTAL.parent / "shared/static/shared/situacao.css").read_text(encoding="utf-8")
    for tom in set(situacao.TOM.values()):
        assert re.search(rf"\.rotulo-da-situacao\.tom-{tom}\{{", folha), tom
    icones = (PORTAL / "templates/portal/_icone.html").read_text(encoding="utf-8")
    for icone in ("relogio", "encerrado", *situacao.ICONE_DO_TOM.values()):
        assert f'nome == "{icone}"' in icones, icone


@pytest.mark.parametrize(
    ("especie", "marca"),
    [
        (convocacao_nomes.ACEITE, "agora"),
        (convocacao_nomes.INDEFERIMENTO, "agora encerrado"),
    ],
)
def test_o_passo_do_resultado_so_e_verde_para_quem_foi_incluido(especie, marca):
    passo = ler(especie=especie).passos[-1]
    assert (passo.nome, passo.marca, passo.atual) == ("Resultado da convocação", marca, True)
