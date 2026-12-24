"""Quem foi aceito numa lista e chamado também por outra do mesmo curso (estudo de 24/12/2026).

**Isto é um retrato, e não a regra que se quer.** A FR-3669 da `117` olha só a chamada mais recente
do Edital, e por isso quem foi aceito na lista chamada primeiro some do pacote, embora continue
ocupando a vaga. As alternativas estão em `doc/estudo-aptidao-por-lista-2026-12-24.md`. Decidida
a regra, mudam aqui as asserções sobre `aptas`. As de vaga ficam: são o fato que a decisão pesa.

**O par não nasce mais pelo comando desde a `223`**, que recusa a segunda chamada e o segundo
aceite. O que já foi gravado antes dela continua assim, e é esse acervo que os casos montam.
"""

from unittest.mock import patch

import pytest

from processo_seletivo.convocacao.application import noutra_lista
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.formalizacao.application import conjunto
from tests.fixtures.duas_listas import antes_da_223, montar_duas_listas
from tests.fixtures.sorteio import LISTA_PPI

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

AMPLA = None


@pytest.fixture
def curso(gestor, api_client, manager_headers, process_payload):
    """A titular da ampla desistiu: há vaga lá, e `pessoa` é a titular da PPI."""
    montado = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    montado.vagar_a_ampla()
    return montado


def chamar(curso, *listas):
    """`{lista: ato}`, com as chamadas praticadas e publicadas nesta ordem."""
    with antes_da_223():
        atos = {
            lista: curso.chamar(lista, curso.pessoa, chave=f"apt-{n}", justifica_precedencia=True)
            for n, lista in enumerate(listas)
        }
    curso.publicar(*atos.values())
    return atos


def aptas(curso):
    return {pessoa.inscricao_id for pessoa in conjunto.aptos(curso.edital, definicao=None)}


@pytest.mark.parametrize("a_outra", ["em aberto", nomes.INDEFERIMENTO])
@pytest.mark.parametrize(
    ("primeira", "segunda", "aceita"),
    [
        (AMPLA, LISTA_PPI, AMPLA),
        (AMPLA, LISTA_PPI, LISTA_PPI),
        (LISTA_PPI, AMPLA, LISTA_PPI),
        (LISTA_PPI, AMPLA, AMPLA),
    ],
)
def test_a_vaga_continua_ocupada_e_a_aptidao_segue_a_ultima_chamada(
    curso, primeira, segunda, aceita, a_outra
):
    atos = chamar(curso, primeira, segunda)
    curso.desfechar(atos[aceita]["id"], nomes.ACEITE, chave="apt-aceite")
    outra = segunda if aceita == primeira else primeira
    if a_outra != "em aberto":
        curso.desfechar(atos[outra]["id"], a_outra, chave="apt-outra")

    assert curso.pessoa in curso.ocupando(aceita)
    assert curso.pessoa not in curso.ocupando(outra)
    assert curso.vigente(aceita).ocupadas == 1 and curso.causas(aceita) == []
    assert (curso.pessoa in aptas(curso)) is (aceita == segunda)


def test_a_chamada_para_a_ampla_tira_do_pacote_quem_ja_tinha_aceitado_a_reserva(curso):
    """Ninguém decidiu nada sobre ela: basta a comissão chamá-la pela segunda lista."""
    na_ppi = chamar(curso, LISTA_PPI)[LISTA_PPI]
    curso.desfechar(na_ppi["id"], nomes.ACEITE, chave="apt-aceite")
    assert curso.pessoa in aptas(curso)

    with antes_da_223():
        curso.chamar(AMPLA, curso.pessoa, chave="apt-depois", justifica_precedencia=True)

    assert curso.pessoa in curso.ocupando(LISTA_PPI)
    assert curso.pessoa not in aptas(curso)


def test_a_desistencia_do_curso_tira_a_vaga_e_a_aptidao(curso):
    """O desfecho que alcança as duas listas (208): aqui o pacote e a vaga já concordam."""
    atos = chamar(curso, LISTA_PPI, AMPLA)
    curso.desfechar(atos[AMPLA]["id"], nomes.ACEITE, chave="apt-aceite")
    curso.desfechar(
        atos[LISTA_PPI]["id"],
        nomes.DESISTENCIA_EXPRESSA,
        chave="apt-desiste",
        ciencia_do_aceite=True,
    )

    assert curso.pessoa not in curso.ocupando(AMPLA) | curso.ocupando(LISTA_PPI)
    assert curso.pessoa not in aptas(curso)


def test_com_a_renuncia_desligada_a_desistencia_so_vale_na_lista_dela(curso, settings):
    """FR-11282 da `208`, o padrão de produção: a vaga aceita na outra lista continua ocupada."""
    settings.RENUNCIA_A_VAGA = False
    atos = chamar(curso, LISTA_PPI, AMPLA)
    curso.desfechar(atos[LISTA_PPI]["id"], nomes.ACEITE, chave="apt-aceite")
    curso.desfechar(atos[AMPLA]["id"], nomes.DESISTENCIA_EXPRESSA, chave="apt-desiste")

    assert curso.pessoa in curso.ocupando(LISTA_PPI)
    assert curso.pessoa not in aptas(curso)


def test_aceita_nas_duas_ela_ocupa_as_duas_vagas_e_vai_uma_vez(curso):
    atos = chamar(curso, LISTA_PPI, AMPLA)
    # O segundo aceite também é recusado desde a `223`, e `antes_da_223` só suspende a chamada.
    with patch.object(noutra_lista, "do_aceite", lambda *_, **__: None):
        for lista, ato in atos.items():
            curso.desfechar(ato["id"], nomes.ACEITE, chave=f"apt-aceite-{lista}")

    assert curso.pessoa in curso.ocupando(AMPLA) & curso.ocupando(LISTA_PPI)
    [pessoa] = [p for p in conjunto.aptos(curso.edital, definicao=None)]
    assert pessoa.convocacao_id == atos[AMPLA]["id"]
