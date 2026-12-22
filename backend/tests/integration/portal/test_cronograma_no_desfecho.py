"""O Cronograma de um Edital que acabou não diz que algo está acontecendo.

**A regressão.** Com o Edital cancelado no meio do período de inscrições, a página pública dizia no
cabeçalho *"Edital cancelado em 16/12/2026. Não recebe inscrições."* e, na seção Cronograma da
mesma página, marcava o período com *"Acontecendo agora"*. As duas leituras tinham regras
diferentes: o cabeçalho conhecia o desfecho, e `leitura.cronograma` só as datas e o status do
Evento. O acompanhamento chamava a mesma função, e herdava o mesmo defeito (achado de 16/12/2026,
reproduzido pela interface num `seed_demo`).

**A forma é a decisão do produto, de 16/12**: o que estava em curso ou por vir perde a marca de fase
e uma frase acima da lista diz o desfecho. O concluído mantém o ✓ — aquilo aconteceu —, e a data de
todos continua à vista, porque é o que o Edital publicou.

Os atos são praticados pelo command da finalização, como a tela da gestão os pratica.
"""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.inscricoes.application.rascunho import anexar_documento, gravar_dados
from processo_seletivo.inscricoes.application.submissao import enviar_inscricao
from processo_seletivo.processos.application.finalizacao import cancel_edital
from processo_seletivo.processos.models import AtoAdministrativo
from processo_seletivo.seguranca.domain import Actor
from tests.fixtures.candidato import MARIA, MODALIDADE_AC, TELEFONE, identificar, pdf
from tests.fixtures.encerramento import encerrar_antes_da_113
from tests.fixtures.selecao import (
    DOCUMENTO_DE_TODOS,
    DOCUMENTO_DO_PERFIL,
    identificador,
    publicar_selecao,
    rascunho_de_selecao,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

GESTORA = Actor(
    "gestora.cronograma",
    "cefor",
    frozenset({"edital:encerrar", "edital:cancelar"}),
)
MOTIVO = "Motivo interno que o público não lê."
FRASE = "As datas abaixo são as publicadas; o que estava em curso ou por vir não se realiza."
# O encerrado não diz que o pendente não se realiza: o Evento pode ter acontecido antes da data
# publicada — o resultado antecipado, e o Edital encerrado em seguida (revisão de 16/12/2026).
FRASE_DO_ENCERRADO = "As datas abaixo são as publicadas."


def rascunho_com_tres_eventos(agora):
    """Um Evento concluído, o período em curso e uma prova por vir — o cenário do achado."""
    rascunho = rascunho_de_selecao()
    rascunho["schedule"] = [
        {
            "id": identificador(491, 0),
            "type": "Divulgação",
            "description": "Reunião de apresentação",
            "startAt": (agora - timedelta(days=20)).isoformat(),
            "endAt": (agora - timedelta(days=19)).isoformat(),
            "order": 0,
        },
        {
            "id": identificador(492, 0),
            "type": "Inscrições",
            "description": "Período de inscrições",
            "startAt": (agora - timedelta(days=2)).isoformat(),
            "endAt": (agora + timedelta(days=10)).isoformat(),
            "order": 1,
            "isRegistrationPeriod": True,
        },
        {
            "id": identificador(493, 0),
            "type": "Prova",
            "description": "Prova de desempenho didático",
            "startAt": (agora + timedelta(days=20)).isoformat(),
            "endAt": (agora + timedelta(days=21)).isoformat(),
            "order": 2,
        },
    ]
    return rascunho


def publicar(api_client, manager_headers, process_payload):
    return publicar_selecao(
        api_client,
        manager_headers,
        process_payload,
        rascunho=rascunho_com_tres_eventos(timezone.now()),
    )


def cancelar(edital):
    edital.refresh_from_db()
    cancel_edital(
        actor=GESTORA,
        edital_id=edital.id,
        expected_revision=edital.revision,
        reason=MOTIVO,
        idempotency_key=f"cancelar-{edital.id}",
        correlation_id="cronograma-no-desfecho",
    )


def encerrar(edital):
    edital.refresh_from_db()
    # Encerrado como antes da `113`: com o período em curso, o estado que a regra nova impede de
    # nascer e que continua existindo nos Editais encerrados antes dela — é a inferência do achado.
    encerrar_antes_da_113(
        actor=GESTORA,
        edital_id=edital.id,
        expected_revision=edital.revision,
        reason=MOTIVO,
        idempotency_key=f"encerrar-{edital.id}",
        correlation_id="cronograma-no-desfecho",
    )


def data_do_ato(edital, operacao):
    ato = AtoAdministrativo.objects.get(aggregate_id=edital.id, operation=operacao)
    return timezone.localtime(ato.occurred_at).strftime("%d/%m/%Y")


def cronograma_publico(client, edital):
    corpo = client.get(reverse("portal:selecao", args=[edital.id])).content.decode()
    inicio = corpo.index('<aside class="cronograma-da-selecao"')
    return corpo[inicio : corpo.index("</aside>", inicio)]


def linhas(trecho):
    return re.findall(r'<li class="marco[^"]*".*?</li>', trecho, flags=re.S)


def linha(trecho, nome):
    (encontrada,) = [item for item in linhas(trecho) if nome in item]
    return encontrada


def afirmar_sem_fase_em_curso(trecho):
    """O critério do achado: nenhuma linha do Cronograma leva a marca "Acontecendo agora"."""
    assert linhas(trecho), "o teste pressupõe Cronograma renderizado"
    for item in linhas(trecho):
        assert "Acontecendo agora" not in item, item
        assert 'aria-current="step"' not in item, item
        assert 'class="marco em_curso"' not in item, item
        assert 'class="marco futuro"' not in item, item


# --- A página pública ------------------------------------------------------------------------


def test_antes_do_cancelamento_o_periodo_esta_acontecendo(
    client, api_client, manager_headers, process_payload
):
    """O ponto de partida do achado, para que a regressão abaixo não passe no vazio."""
    edital = publicar(api_client, manager_headers, process_payload)

    trecho = cronograma_publico(client, edital)

    assert "Acontecendo agora" in linha(trecho, "Período de inscrições")
    assert FRASE not in trecho


def test_cancelado_no_meio_do_periodo_nenhuma_linha_diz_acontecendo_agora(
    client, api_client, manager_headers, process_payload
):
    edital = publicar(api_client, manager_headers, process_payload)
    cancelar(edital)

    trecho = cronograma_publico(client, edital)

    afirmar_sem_fase_em_curso(trecho)
    assert 'class="marco interrompido"' in linha(trecho, "Período de inscrições")
    assert 'class="marco interrompido"' in linha(trecho, "Prova de desempenho didático")


def test_cancelado_diz_o_desfecho_acima_da_lista_com_a_data_do_ato(
    client, api_client, manager_headers, process_payload
):
    edital = publicar(api_client, manager_headers, process_payload)
    cancelar(edital)

    trecho = cronograma_publico(client, edital)
    frase = re.sub(r"\s+", " ", trecho)

    assert f"Edital cancelado em {data_do_ato(edital, 'CANCELAR')}. {FRASE}" in frase
    assert trecho.index(FRASE) < trecho.index('<ul class="linha-do-tempo processo">')


def test_cancelado_mantem_as_datas_publicadas_e_o_concluido(
    client, api_client, manager_headers, process_payload
):
    """As datas não mudam (Princípio II), e o que aconteceu continua dito como acontecido."""
    edital = publicar(api_client, manager_headers, process_payload)
    antes = [re.sub(r"\s+", " ", item) for item in linhas(cronograma_publico(client, edital))]
    cancelar(edital)

    depois = [re.sub(r"\s+", " ", item) for item in linhas(cronograma_publico(client, edital))]

    datas = [re.search(r'<span class="quando">(.*?)</span>', item).group(1) for item in antes]
    assert datas == [
        re.search(r'<span class="quando">(.*?)</span>', item).group(1) for item in depois
    ]
    concluido = next(item for item in depois if "Reunião de apresentação" in item)
    assert 'class="marco concluido"' in concluido
    assert "✓" in concluido


def test_encerrado_com_evento_pendente_tambem_nao_diz_acontecendo_agora(
    client, api_client, manager_headers, process_payload
):
    """A inferência do achado, conferida: o encerrado tem a mesma regra, e a frase diz encerrado."""
    edital = publicar(api_client, manager_headers, process_payload)
    encerrar(edital)

    trecho = cronograma_publico(client, edital)

    afirmar_sem_fase_em_curso(trecho)
    frase = re.sub(r"\s+", " ", trecho)
    assert f"Edital encerrado em {data_do_ato(edital, 'ENCERRAR')}. {FRASE_DO_ENCERRADO}" in frase
    assert "não se realiza" not in frase


# --- O acompanhamento ------------------------------------------------------------------------


@pytest.fixture
def enviada(inscricao_de_maria):
    inscricao = gravar_dados(
        identidade=MARIA,
        inscricao=inscricao_de_maria,
        dados={"modality_id": MODALIDADE_AC, "telefone": TELEFONE},
    )
    for requisito, nome in ((DOCUMENTO_DE_TODOS, "rg.pdf"), (DOCUMENTO_DO_PERFIL, "d.pdf")):
        anexar_documento(
            identidade=MARIA, inscricao=inscricao, requirement_id=requisito, arquivo=pdf(nome)
        )
    inscricao.refresh_from_db()
    return enviar_inscricao(
        identidade=MARIA,
        inscricao=inscricao,
        declaracoes={"veracidade": True, "ciencia": True},
        idempotency_key="envio-cronograma-no-desfecho",
    )


def cronograma_do_acompanhamento(client, inscricao):
    identificar(client, MARIA)
    corpo = client.get(reverse("portal:acompanhamento", args=[inscricao.id])).content.decode()
    inicio = corpo.index("<h2>Cronograma do processo</h2>")
    return corpo[inicio : corpo.index("</ul>", inicio)]


def test_acompanhamento_antes_do_cancelamento_mostra_o_periodo_em_curso(client, enviada):
    trecho = cronograma_do_acompanhamento(client, enviada)

    assert "Acontecendo agora" in linha(trecho, "Período de inscrições")
    assert FRASE not in trecho


def test_acompanhamento_de_edital_cancelado_nao_diz_acontecendo_agora(client, enviada, selecao):
    cancelar(selecao)

    trecho = cronograma_do_acompanhamento(client, enviada)

    afirmar_sem_fase_em_curso(trecho)
    assert 'class="marco interrompido"' in linha(trecho, "Período de inscrições")
    assert f"Edital cancelado em {data_do_ato(selecao, 'CANCELAR')}. {FRASE}" in re.sub(
        r"\s+", " ", trecho
    )
