"""O cenário comum do apoio: Maria com a inscrição pronta, os registros e o log (235)."""

import pytest

from processo_seletivo.apoio.models import EnvioDeMensagem, TentativaNaoConcluida
from processo_seletivo.inscricoes.application.rascunho import anexar_documento, gravar_dados
from tests.fixtures.candidato import MARIA, MODALIDADE_AC, TELEFONE, identificar, pdf
from tests.fixtures.correio_falso import correio_falso  # noqa: F401
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL
from tests.integration.diagnostico.conftest import logs  # noqa: F401


@pytest.fixture
def maria(client, inscricao_de_maria):
    """Maria na sessão, com o rascunho sem documento nenhum."""
    identificar(client, MARIA)
    return gravar_dados(
        identidade=MARIA,
        inscricao=inscricao_de_maria,
        dados={"modality_id": MODALIDADE_AC, "telefone": TELEFONE},
    )


@pytest.fixture
def pronta(maria):
    """O rascunho com tudo o que falta para enviar."""
    for requisito, nome in ((DOCUMENTO_DE_TODOS, "rg.pdf"), (DOCUMENTO_DO_PERFIL, "diploma.pdf")):
        anexar_documento(
            identidade=MARIA, inscricao=maria, requirement_id=requisito, arquivo=pdf(nome)
        )
    maria.refresh_from_db()
    return maria


@pytest.fixture
def tentativas():
    return lambda **filtro: list(
        TentativaNaoConcluida.objects.filter(**filtro).order_by("ocorrida_em", "id")
    )


@pytest.fixture
def envios():
    return lambda **filtro: list(
        EnvioDeMensagem.objects.filter(**filtro).order_by("iniciado_em", "id")
    )


@pytest.fixture
def equipe(settings):
    """`equipe("apoio")`: um navegador da gestão com aquele papel, e o `ator` dele (236)."""
    from django.test import Client

    from processo_seletivo.interface.identidade import ESCOPO_PADRAO, permissoes_de
    from processo_seletivo.seguranca.domain import Actor
    from tests.interface.conftest import identificar as entrar

    settings.INTERFACE_SELETOR_IDENTIDADE = True

    def abrir(*papeis, escopo=None, subject="silvia.apoio"):
        navegador = Client()
        entrar(navegador, subject, list(papeis), escopo=escopo)
        navegador.ator = Actor(subject, escopo or ESCOPO_PADRAO, permissoes_de(papeis))
        return navegador

    return abrir


@pytest.fixture
def cartao_de():
    """O cartão de uma `DaInscricao`, como a página o monta (247)."""
    from django.utils import timezone

    from processo_seletivo.apoio.application import cartao
    from processo_seletivo.publicacoes.application.selectors import versoes_vigentes

    def montar(situacao, agora=None):
        edital = situacao.inscricao.edital_id
        versoes = versoes_vigentes(edital_ids=[edital])
        (montado,) = cartao.ler([situacao], versoes, agora=agora or timezone.now())
        return montado

    return montar
