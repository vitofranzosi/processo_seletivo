"""A destinação das vagas na página pública da seleção (155, T043, US7, FR-6337).

O certame é o das cotas da `016`, publicado com a reversão por esgotamento e com inscrições — para
que a ausência de nome e de protocolo seja prova, e não falta de candidato. Os atos entram direto no
banco, com a versão que citariam: o que se verifica aqui é a leitura pública, e o ato tem os seus
casos em `tests/integration/ocupacao/test_destinacao.py`.
"""

from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.ocupacao.application.publico import destinacoes_publicas
from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.ocupacao.models import MovimentoDeVaga, VagaNaoPreenchida
from processo_seletivo.publicacoes.application.selectors import effective_version
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.ocupacao_sorteada import LISTA_PCD, LISTA_PPI, certame_sorteado_com_quadro
from tests.fixtures.sorteio import MARCO

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

FRASE_DO_EDITAL = "essas vagas passam para a ampla concorrência do mesmo código"
MOTIVO_DO_DESFAZIMENTO = "A desistência registrada foi anulada por decisão da comissão."
FUNDAMENTO_DA_DECLARACAO = (
    "A lista PCD não teve inscrito habilitado, e o Edital não declara reversão."
)


def destinar(edital, versao, quando, *, quantidade=1):
    return MovimentoDeVaga.objects.create(
        edital=edital,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        especie=nomes.MOVIMENTO_REVERSAO,
        origem_lista_id=LISTA_PPI,
        destino_lista_id=None,
        quantidade=quantidade,
        causa="Destinação à ampla concorrência por ato próprio: 1 de 1.",
        gatilho=nomes.REVERSAO_POR_ESGOTAMENTO,
        fundamento="frase gravada (versão do Edital vigente desde …)",
        versao=versao,
        registrado_por="maria",
        registrado_em=quando,
    )


def desfazer(movimento, quando):
    return MovimentoDeVaga.objects.create(
        edital=movimento.edital,
        perfil_id=movimento.perfil_id,
        marco_id=movimento.marco_id,
        especie=nomes.MOVIMENTO_DESFAZIMENTO,
        origem_lista_id=None,
        destino_lista_id=movimento.origem_lista_id,
        quantidade=movimento.quantidade,
        causa="Desfazimento da destinação.",
        gatilho=movimento.gatilho,
        fundamento=MOTIVO_DO_DESFAZIMENTO,
        versao=movimento.versao,
        desfaz=movimento,
        registrado_por="maria",
        registrado_em=quando,
    )


def declarar(edital, versao, quando, publico=True):
    return VagaNaoPreenchida.objects.create(
        edital=edital,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        lista_id=LISTA_PCD,
        especie=nomes.NAO_PREENCHIDA_DECLARACAO,
        quantidade=1,
        fundamento=FUNDAMENTO_DA_DECLARACAO,
        fundamento_publico=publico,
        versao=versao,
        registrado_por="maria",
        registrado_em=quando,
    )


@pytest.fixture
def certame(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return certame_sorteado_com_quadro(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="pub-155",
        reversao=nomes.REVERSAO_POR_ESGOTAMENTO,
    )


@pytest.fixture
def com_atos(certame):
    edital = certame["edital"]
    versao = effective_version(edital_id=edital.id)
    agora = timezone.now()
    destinada = destinar(edital, versao, agora - timedelta(days=2))
    desfazer(destinada, agora - timedelta(days=1))
    declarar(edital, versao, agora)
    return certame


def pagina(client, certame):
    resposta = client.get(reverse("portal:selecao", args=[certame["edital"].id]))
    assert resposta.status_code == 200
    return resposta.content.decode()


def secao(corpo):
    corpo = corpo[corpo.index('aria-labelledby="destinacao-titulo"') :]
    return corpo[: corpo.index("</section>")]


def test_cada_ato_aparece_sem_login_e_sem_dado_de_candidato(client, com_atos):
    """US7, FR-6337: origem, destino, quantidade e fundamento; o desfazimento cita o desfeito."""
    from processo_seletivo.inscricoes.models import Inscricao

    lida = secao(pagina(client, com_atos))

    assert "1 vaga da lista «Pretos, pardos e indígenas (PPI)» de " in lida
    assert "foi destinada à ampla concorrência em " in lida
    assert FRASE_DO_EDITAL in lida, "o fundamento é a frase que o Edital publicou"
    assert "A destinação de " in lida and "foi desfeita em " in lida
    assert MOTIVO_DO_DESFAZIMENTO not in lida, "o motivo de quem corrige é interno"
    assert "foi declarada não preenchida em " in lida
    assert FUNDAMENTO_DA_DECLARACAO in lida
    inscricoes = list(Inscricao.objects.filter(edital=com_atos["edital"]))
    assert inscricoes
    for inscricao in inscricoes:
        assert inscricao.nome not in lida and inscricao.protocolo not in lida


def test_o_movimento_que_a_apuracao_gravou_conta_como_destinacao(client, certame, gestor):
    """FR-6316: o de antes da 155 — e o de hoje, por saldo — só tem o recorte pela apuração."""
    from processo_seletivo.ocupacao.application import selectors
    from tests.integration.ocupacao.test_concomitancia import apurar

    apurar(certame, gestor, chave="pub-155-ampla")
    vigente = selectors.apuracao_vigente(
        edital=certame["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )
    MovimentoDeVaga.objects.create(
        apuracao=vigente,
        especie=nomes.MOVIMENTO_REVERSAO,
        origem_lista_id=LISTA_PPI,
        destino_lista_id=None,
        quantidade=1,
        causa="Lista reservada esgotada com saldo: 1 de 1.",
        registrado_por="maria",
        registrado_em=timezone.now(),
    )

    lida = secao(pagina(client, certame))

    assert "foi destinada à ampla concorrência em " in lida and FRASE_DO_EDITAL in lida


def test_o_custo_nao_cresce_com_os_atos(certame):
    edital = certame["edital"]
    versao = effective_version(edital_id=edital.id)
    agora = timezone.now()
    for dias in range(4):
        destinar(edital, versao, agora - timedelta(days=dias))
        declarar(edital, versao, agora - timedelta(days=dias, hours=1))

    with CaptureQueriesContext(connection) as consultas:
        assert len(destinacoes_publicas(edital)) == 8

    assert len(consultas) == 2


def test_o_texto_escrito_sem_o_aviso_nao_vai_a_publico(client, certame):
    """As declarações anteriores à segunda entrega: só o fato, e não o que a comissão escreveu."""
    edital = certame["edital"]
    declarar(edital, effective_version(edital_id=edital.id), timezone.now(), publico=False)

    lida = secao(pagina(client, certame))

    assert "foi declarada não preenchida em " in lida
    assert FUNDAMENTO_DA_DECLARACAO not in lida


def test_sem_ato_a_secao_nao_aparece(client, certame):
    assert "destinacao-titulo" not in pagina(client, certame)


def test_o_relatorio_do_edital_diz_o_mesmo(client, com_atos, seletor_ligado):
    """FR-6338."""
    from tests.interface.conftest import identificar

    identificar(client, "carlos", ["gestor"])
    url = reverse("interface:relatorio-do-edital", args=[com_atos["edital"].id])

    corpo = client.get(url).content.decode()

    assert "Destinação das vagas reservadas" in corpo
    assert "foi destinada à ampla concorrência em " in corpo
    assert "foi declarada não preenchida em " in corpo
