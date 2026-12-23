"""A resposta de onde publicar, lida do último ato do Edital (215, FR-11912, FR-11915, FR-11917)."""

from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application import fluxo, selectors
from processo_seletivo.convocacao.application.lugar import (
    EXTERNO,
    GPS,
    lugar_vigente,
    mudou_depois_da_resposta,
)
from processo_seletivo.convocacao.models import Convocacao, RegistroDeChamadaExterna
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    FORMA_POR_MENSAGEM_INDIVIDUAL,
    FORMA_POR_PUBLICACAO,
)
from tests.fixtures.autoridades import AUTORIDADE_DO_RESULTADO
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.publicacao import create_retification, publish_retification

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def montar(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    def _montar(forma=FORMA_POR_PUBLICACAO):
        edital, _, _ = montar_cenario_da_convocacao(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            prefixo="lugar-215",
            forma=forma,
            geral=2,
            cut=regra(surplusCount=1),
        )
        return edital

    return _montar


def convocar_a_proxima(edital, gestor, chave, *, veiculo=GPS, item="item 7.2", **extra):
    fila = selectors.contexto_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )["fila"]
    resultado = fluxo.convocar_e_comunicar(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        inscricao_id=fila[0],
        idempotency_key=chave,
        correlation_id="teste-215",
        vencimento=timezone.now() + timedelta(days=5),
        veiculo=veiculo,
        autoridade=str(AUTORIDADE_DO_RESULTADO) if veiculo == GPS else None,
        declaracao_do_veiculo=item if veiculo == GPS else "",
        **extra,
    )
    return Convocacao.objects.get(id=resultado["convocacao"]["id"])


def ler(edital):
    return lugar_vigente(edital=edital, versao=effective_version(edital_id=edital.id))


def mudou(edital):
    return mudou_depois_da_resposta(edital=edital, versao=effective_version(edital_id=edital.id))


def test_sem_convocacao_nao_ha_resposta_nem_presuncao(montar):
    edital = montar()

    assert ler(edital) is None and mudou(edital) is False


def test_a_do_gps_traz_o_item_e_quem_o_informou_primeiro(montar, gestor):
    """Reaproveitar não troca o nome nem a data: vale quem digitou, na primeira."""
    edital = montar()
    primeira = convocar_a_proxima(edital, gestor, "215-1")
    convocar_a_proxima(edital, gestor, "215-2")

    vigente = ler(edital)

    assert (vigente.lugar, vigente.item, vigente.numero) == (GPS, "item 7.2", 1)
    assert vigente.informado_por == gestor.subject
    assert vigente.informado_em == primeira.criado_em


def test_vale_a_do_ato_mais_recente(montar, gestor):
    """Duas respostas no mesmo Edital: a última, inclusive a de fora do GPS (D-002)."""
    edital = montar()
    convocar_a_proxima(edital, gestor, "215-gps")
    fora = convocar_a_proxima(edital, gestor, "215-fora", veiculo=EXTERNO)

    vigente = ler(edital)

    assert (vigente.lugar, vigente.item, vigente.numero) == (EXTERNO, "", None)
    assert vigente.informado_em == fora.criado_em


def test_a_retificacao_faz_a_pergunta_voltar(montar, gestor, api_client):
    """FR-11915: a resposta era de outra versão, e o sistema não sabe o que mudou."""
    edital = montar()
    convocar_a_proxima(edital, gestor, "215-antes")

    publish_retification(
        api_client,
        create_retification(
            api_client,
            edital,
            suffix="lugar-215",
            changes=[
                {
                    "targetPath": "/description",
                    "operation": "REPLACE",
                    "newValue": "Texto retificado.",
                }
            ],
        ),
        suffix="lugar-215",
    )

    assert ler(edital) is None and mudou(edital) is True


def test_a_chamada_externa_registrada_depois_nao_e_resposta(montar, gestor):
    """A da `184` foi feita fora do sistema: ninguém respondeu à pergunta."""
    edital = montar()
    convocacao = convocar_a_proxima(edital, gestor, "215-ext", veiculo=EXTERNO)
    RegistroDeChamadaExterna.objects.create(
        convocacao=convocacao,
        ato_em=convocacao.criado_em,
        documento="Ofício 3",
        registrado_por="teste",
        registrado_em=convocacao.criado_em,
    )

    assert ler(edital) is None and mudou(edital) is False


def test_por_mensagem_nao_houve_pergunta(montar, gestor):
    edital = montar(FORMA_POR_MENSAGEM_INDIVIDUAL)
    convocar_a_proxima(edital, gestor, "215-msg", veiculo="")

    assert ler(edital) is None and mudou(edital) is False


def test_a_leitura_nao_cresce_com_as_convocacoes(montar, gestor):
    """SC-5708: três consultas no máximo, com uma ou com duas convocações."""
    edital = montar()
    versao = effective_version(edital_id=edital.id)
    contagens = []
    for chave in ("215-a", "215-b"):
        convocar_a_proxima(edital, gestor, chave)
        with CaptureQueriesContext(connection) as consultas:
            lugar_vigente(edital=edital, versao=versao)
        contagens.append(len(consultas))

    assert contagens[0] == contagens[1] <= 3


def test_a_trilha_diz_de_qual_publicacao_o_item_veio(montar, gestor):
    """FR-11917, SC-5705: a segunda cita a primeira, que tem quem digitou."""
    edital = montar()
    convocar_a_proxima(edital, gestor, "215-t1")
    convocar_a_proxima(edital, gestor, "215-t2")

    razoes = list(
        RegistroAuditoria.objects.filter(operation="CONVOCACAO_PUBLICAR_CONVOCADOS")
        .order_by("occurred_at")
        .values_list("reason", flat=True)
    )

    assert razoes[0].endswith("Veículo declarado: item 7.2.")
    assert razoes[1].endswith("Veículo declarado: item 7.2, como na 1ª publicação de convocados.")
