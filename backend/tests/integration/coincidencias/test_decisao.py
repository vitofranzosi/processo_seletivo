from dataclasses import replace
from datetime import date, timedelta
from uuid import uuid4

import pytest
from django.utils import timezone

from processo_seletivo.coincidencias.application import decisao
from processo_seletivo.coincidencias.models import (
    ConclusaoDaIdentidade,
    DecisaoDeCpfCoincidente,
    EfeitoDaInscricao,
)
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.shared.api.problems import DomainError
from tests.builders.coincidencias import conclusao_da_outra
from tests.conftest import ator_institucional
from tests.fixtures.candidato import PERFIL_DOCENTE, PERFIL_TECNICO

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def _outra_inscricao(cenario, *, subject, protocolo, perfil, segundos):
    primeira = cenario.inscricao
    return Inscricao.objects.create(
        identity_subject=subject,
        edital=primeira.edital,
        profile_id=perfil,
        status=Inscricao.Status.SUBMETIDA,
        nome_civil=subject,
        cpf="123.456.789-09",
        cpf_normalizado=cenario.caso.cpf_normalizado,
        data_nascimento=date(1991, 1, 1),
        email=f"{subject}@example.test",
        versao_reconhecida=primeira.versao_aceita,
        versao_aceita=primeira.versao_aceita,
        declaracoes_aceitas_em=primeira.submitted_at + timedelta(seconds=segundos),
        submitted_at=primeira.submitted_at + timedelta(seconds=segundos),
        protocolo=protocolo,
        created_at=timezone.now(),
    )


def test_mesma_pessoa_preserva_ultima_e_identificacao_incompativel_fica_sem_efeito(
    caso_de_cpf_da_maria,
):
    cenario = caso_de_cpf_da_maria
    segunda = _outra_inscricao(
        cenario,
        subject="cand:segunda",
        protocolo="INS-2026-SEGUNDA",
        perfil=PERFIL_DOCENTE,
        segundos=1,
    )
    terceira = _outra_inscricao(
        cenario,
        subject="cand:terceira",
        protocolo="INS-2026-TERCEIRA",
        perfil=PERFIL_TECNICO,
        segundos=2,
    )
    ator = ator_institucional("presidente", "comissao:gerir")
    previa = decisao.preparar(
        ator=ator,
        caso=cenario.caso,
        conclusoes={
            **conclusao_da_outra(cenario),
            cenario.inscricao.identity_subject: {
                "grupo_de_pessoa": 1,
                "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
                "compatibilidade_da_identificacao": (
                    ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.COMPATIVEL
                ),
            },
            segunda.identity_subject: {
                "grupo_de_pessoa": 1,
                "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
                "compatibilidade_da_identificacao": (
                    ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.COMPATIVEL
                ),
            },
            terceira.identity_subject: {
                "grupo_de_pessoa": 2,
                "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONTESTADO,
                "compatibilidade_da_identificacao": (
                    ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.INCOMPATIVEL
                ),
            },
        },
    )

    ato = decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=previa,
        fundamentacao="Consulta cadastral e documentos conferidos pela comissão.",
    )

    assert ato.natureza == DecisaoDeCpfCoincidente.Natureza.ORIGINARIA
    efetivas = set(
        ato.efeitos.filter(efeito=EfeitoDaInscricao.Efeito.EFETIVA).values_list(
            "inscricao_id", flat=True
        )
    )
    assert efetivas == {segunda.id}
    substituida = ato.efeitos.get(inscricao=cenario.inscricao)
    assert substituida.substituida_por_id == segunda.id
    assert (
        ato.efeitos.get(inscricao=segunda).razao == EfeitoDaInscricao.Razao.MAIS_RECENTE_NO_PERFIL
    )
    sem_efeito = ato.efeitos.get(inscricao=terceira)
    assert sem_efeito.efeito == (EfeitoDaInscricao.Efeito.SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL)
    assert sem_efeito.razao == EfeitoDaInscricao.Razao.IDENTIFICACAO_INCOMPATIVEL
    # Uma por identidade do universo: as três do teste e a outra pessoa do caso.
    assert ato.conclusoes.count() == 4


def test_decisao_exige_conclusao_para_todas_as_identidades(caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    _outra_inscricao(
        cenario,
        subject="cand:segunda",
        protocolo="INS-2026-SEGUNDA",
        perfil=PERFIL_DOCENTE,
        segundos=1,
    )
    ator = ator_institucional("presidente", "comissao:gerir")

    with pytest.raises(Exception, match="Informe grupo"):
        decisao.preparar(
            ator=ator,
            caso=cenario.caso,
            conclusoes={
                **conclusao_da_outra(cenario),
                cenario.inscricao.identity_subject: {
                    "grupo_de_pessoa": 1,
                    "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
                    "compatibilidade_da_identificacao": (
                        ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.COMPATIVEL
                    ),
                },
            },
        )


def test_repeticao_da_confirmacao_devolve_o_mesmo_ato(caso_de_cpf_da_maria):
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
                "compatibilidade_da_identificacao": (
                    ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.COMPATIVEL
                ),
            },
        },
    )
    primeira = decisao.confirmar(
        ator=ator, caso=cenario.caso, previa=previa, fundamentacao="Fundamento suficiente."
    )
    segunda = decisao.confirmar(
        ator=ator, caso=cenario.caso, previa=previa, fundamentacao="Fundamento suficiente."
    )

    assert primeira.id == segunda.id


def test_evidencias_selecionadas_fazem_parte_da_assinatura_da_previa(caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    ator = ator_institucional("presidente", "comissao:gerir")
    fundamento = "Fundamento suficiente para o teste."
    previa = decisao.preparar(
        ator=ator,
        caso=cenario.caso,
        conclusoes={
            **conclusao_da_outra(cenario),
            cenario.inscricao.identity_subject: {
                "grupo_de_pessoa": 1,
                "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
                "compatibilidade_da_identificacao": (
                    ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.COMPATIVEL
                ),
            },
        },
        fundamentacao=fundamento,
        documento_ids=[uuid4()],
    )
    adulterada = replace(previa, selecoes_de_evidencia=(f"documento:{uuid4()}",))

    with pytest.raises(DomainError, match="prévia mudou"):
        decisao.confirmar(
            ator=ator,
            caso=cenario.caso,
            previa=adulterada,
            fundamentacao=fundamento,
        )


def test_decisao_recusa_mais_de_um_grupo_compativel(caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    segunda = _outra_inscricao(
        cenario,
        subject="cand:segunda",
        protocolo="INS-2026-SEGUNDA",
        perfil=PERFIL_DOCENTE,
        segundos=1,
    )
    conclusao = {
        "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
        "compatibilidade_da_identificacao": (
            ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.COMPATIVEL
        ),
    }

    with pytest.raises(DomainError, match="Somente um grupo"):
        decisao.preparar(
            ator=ator_institucional("presidente", "comissao:gerir"),
            caso=cenario.caso,
            conclusoes={
                **conclusao_da_outra(cenario),
                cenario.inscricao.identity_subject: {"grupo_de_pessoa": 1, **conclusao},
                segunda.identity_subject: {"grupo_de_pessoa": 2, **conclusao},
            },
        )


@pytest.mark.parametrize(
    ("situacao", "compatibilidade"),
    [
        (
            ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.INCOMPATIVEL,
        ),
        (
            ConclusaoDaIdentidade.SituacaoDoCpf.INFORMADO_INCORRETAMENTE,
            ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.COMPATIVEL,
        ),
        (
            ConclusaoDaIdentidade.SituacaoDoCpf.POSSIVEL_USO_INDEVIDO,
            ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.COMPATIVEL,
        ),
    ],
)
def test_decisao_recusa_situacao_e_compatibilidade_contraditorias(
    caso_de_cpf_da_maria, situacao, compatibilidade
):
    cenario = caso_de_cpf_da_maria

    with pytest.raises(DomainError, match="contradiz"):
        decisao.preparar(
            ator=ator_institucional("presidente", "comissao:gerir"),
            caso=cenario.caso,
            conclusoes={
                **conclusao_da_outra(cenario),
                cenario.inscricao.identity_subject: {
                    "grupo_de_pessoa": 1,
                    "situacao_do_cpf": situacao,
                    "compatibilidade_da_identificacao": compatibilidade,
                },
            },
        )
