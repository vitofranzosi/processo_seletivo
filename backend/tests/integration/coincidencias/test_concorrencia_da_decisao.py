import threading
from dataclasses import replace

import pytest
from django.db import connection, connections

from processo_seletivo.coincidencias.application import decisao
from processo_seletivo.coincidencias.models import ConclusaoDaIdentidade
from processo_seletivo.shared.api.problems import DomainError
from tests.builders.coincidencias import acrescentar_inscricao, conclusao_da_outra
from tests.conftest import ator_institucional

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]
Compatibilidade = ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao


def test_evidencia_nova_torna_previa_obsoleta(caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    ator = ator_institucional("presidente", "comissao:gerir")
    previa = decisao.preparar(
        ator=ator,
        caso=cenario.caso,
        conclusoes={
            **conclusao_da_outra(cenario),
            cenario.inscricao.identity_subject: {
                "grupo_de_pessoa": 1,
                "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
                "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
            },
        },
    )
    type(cenario.caso).objects.filter(pk=cenario.caso.pk).update(revisao=cenario.caso.revisao + 1)

    with pytest.raises(DomainError) as erro:
        decisao.confirmar(
            ator=ator,
            caso=cenario.caso,
            previa=previa,
            fundamentacao="Fundamento suficiente.",
        )
    assert erro.value.code == "case_preview_outdated"
    assert not cenario.caso.decisoes.exists()


def test_confirmacao_nao_aceita_conclusoes_trocadas_depois_da_previa(caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    segunda = acrescentar_inscricao(cenario)
    ator = ator_institucional("presidente", "comissao:gerir")
    fundamento = "Consulta cadastral e documentos conferidos."
    comuns = {
        **conclusao_da_outra(cenario),
        cenario.inscricao.identity_subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
        },
        segunda.identity_subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
        },
    }
    conferida = decisao.preparar(
        ator=ator,
        caso=cenario.caso,
        conclusoes=comuns,
        fundamentacao=fundamento,
    )
    trocadas = {
        **comuns,
        segunda.identity_subject: {
            **comuns[segunda.identity_subject],
            "grupo_de_pessoa": 2,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONTESTADO,
            "compatibilidade_da_identificacao": Compatibilidade.INCOMPATIVEL,
        },
    }
    recalculada = decisao.preparar(
        ator=ator,
        caso=cenario.caso,
        conclusoes=trocadas,
        fundamentacao=fundamento,
    )
    adulterada = replace(recalculada, assinatura=conferida.assinatura)

    with pytest.raises(DomainError) as erro:
        decisao.confirmar(
            ator=ator,
            caso=cenario.caso,
            previa=adulterada,
            fundamentacao=fundamento,
        )

    assert erro.value.code == "case_preview_outdated"
    assert not cenario.caso.decisoes.exists()


@pytest.mark.skipif(connection.vendor != "postgresql", reason="corrida exige PostgreSQL")
def test_duas_confirmacoes_concorrentes_produzem_um_unico_ato(caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    ator = ator_institucional("presidente", "comissao:gerir")
    previa = decisao.preparar(
        ator=ator,
        caso=cenario.caso,
        conclusoes={
            **conclusao_da_outra(cenario),
            cenario.inscricao.identity_subject: {
                "grupo_de_pessoa": 1,
                "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
                "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
            },
        },
    )
    barreira = threading.Barrier(2, timeout=10)
    ids = []
    erros = []

    def confirmar():
        try:
            barreira.wait()
            ato = decisao.confirmar(
                ator=ator,
                caso=cenario.caso,
                previa=previa,
                fundamentacao="Fundamento suficiente.",
            )
            ids.append(ato.id)
        except Exception as erro:  # a lista torna qualquer falha visível na asserção
            erros.append(erro)
        finally:
            connections.close_all()

    fios = [threading.Thread(target=confirmar) for _ in range(2)]
    for fio in fios:
        fio.start()
    for fio in fios:
        fio.join(timeout=30)

    assert not erros, erros
    assert len(ids) == 2
    assert len(set(ids)) == 1
