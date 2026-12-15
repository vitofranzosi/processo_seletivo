import pytest
from django.utils import timezone

from processo_seletivo.coincidencias.application import decisao, revisao
from processo_seletivo.coincidencias.application.instrucao import registrar_manifestacao
from processo_seletivo.coincidencias.models import ConclusaoDaIdentidade, ManifestacaoDoCaso
from processo_seletivo.shared.api.problems import DomainError
from tests.builders.coincidencias import acrescentar_inscricao, conclusao_da_outra, encerrar_regra
from tests.conftest import ator_institucional

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]
Compatibilidade = ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao


def test_revisao_tardia_exige_admissao_e_motivo_explicitos(caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    segunda = acrescentar_inscricao(cenario)
    encerrar_regra(cenario)
    ator = ator_institucional("presidente", "comissao:gerir")
    conclusoes_distintas = {
        **conclusao_da_outra(cenario),
        cenario.inscricao.identity_subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
        },
        segunda.identity_subject: {
            "grupo_de_pessoa": 2,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONTESTADO,
            "compatibilidade_da_identificacao": Compatibilidade.INCOMPATIVEL,
        },
    }
    decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=decisao.preparar(ator=ator, caso=cenario.caso, conclusoes=conclusoes_distintas),
        fundamentacao="Consulta cadastral concluída.",
    )
    cenario.caso.refresh_from_db()
    pedido = registrar_manifestacao(
        ator=ator,
        caso=cenario.caso,
        identity_subject=cenario.inscricao.identity_subject,
        natureza=ManifestacaoDoCaso.Natureza.REVISAO,
        resumo_do_contato="Pedido tardio recebido pelo canal publicado.",
        recebida_em=timezone.now(),
    )
    cenario.caso.refresh_from_db()
    conclusoes_iguais = {
        identidade: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
        }
        for identidade in conclusoes_distintas
    }
    previa = decisao.preparar(ator=ator, caso=cenario.caso, conclusoes=conclusoes_iguais)

    with pytest.raises(DomainError) as sem_admissao:
        revisao.confirmar(
            ator=ator,
            caso=cenario.caso,
            manifestacao=pedido,
            previa=previa,
            fundamentacao="Pedido fora do prazo.",
        )
    assert sem_admissao.value.code == "late_review_without_suspensive_effect"

    sucessora = revisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        manifestacao=pedido,
        previa=previa,
        fundamentacao="Admissão tardia excepcional motivada pela prova recebida.",
        admitir_tardia=True,
    )

    assert sucessora.antecessora_id is not None
    assert sucessora.evidencias_consideradas.get().manifestacao_id == pedido.id
