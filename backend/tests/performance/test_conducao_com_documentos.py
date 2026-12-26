"""O custo da condução quando as convocações pedem documentos (115, FR-3607).

**A condução é a tela que a comissão abre dez vezes por dia**, e a `115` acrescentou a cada linha o
estado documental, a contagem dos itens e o caminho até a página dos documentos. Uma consulta por
linha não aparece com cinco convocações — aparece no 28/2026, com 85. O que se prende aqui é a mesma
propriedade de `test_convocacao.py`: a curva é plana, e o custo é do recorte, não da linha.

**O cenário tem tudo o que a leitura percorre**: a lista gravada em cada chamada, arquivo
apresentado, conferência pendente e chamada corrigida por sucessora — a sucessora é o que faz
`raizes_das` perguntar ao banco, e uma cadeia subida elo a elo seria uma consulta por correção.
"""

import re

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.application.documentos import gravar_lista_da_chamada
from processo_seletivo.convocacao.models import ComunicacaoEmitida, Convocacao
from processo_seletivo.publicacoes.application.selectors import effective_version
from tests.fixtures import documentos_da_convocacao as cenarios
from tests.fixtures.corte import MARCO
from tests.fixtures.documentos_da_convocacao import CERTIDAO, HISTORICO
from tests.fixtures.edital import identificador
from tests.fixtures.ocupacao import MODALIDADE_PPI
from tests.interface.conftest import identificar
from tests.performance.test_convocacao import semear

#: Os três passos que o cenário produz, como o quadro os conta (216).
ROTULOS = ("Aguardando correção", "Conferir documentos", "Aguardando documentos")

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def edital(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    edital, _, _ = cenarios.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=cenarios.documentos_do_aluno(),
        prefixo="perf-115",
    )
    return edital


def com_documentos(edital, gestor, inscricoes):
    """A lista de cada chamada semeada, e trabalho documental em todas as formas que a tela lê.

    **A lista pelo serviço, e não por `bulk_create`**: é ela que decide os itens aplicáveis, e
    gravá-la à mão mediria um cenário que o sistema não produz.
    """
    versao = effective_version(edital_id=edital.id)
    for inscricao in inscricoes:
        # A posição vem do protocolo, e não do laço: as duas levas de `semear` continuam a mesma
        # repartição, e a contagem dos rótulos no fim é a do recorte inteiro.
        posicao = int(inscricao.protocolo.rsplit("P", 1)[1])
        convocacao = Convocacao.objects.get(inscricao=inscricao)
        # Comunicada: sem isso o prazo não corre, e o quadro não abre os documentos dela (216).
        ComunicacaoEmitida.objects.create(
            convocacao=convocacao,
            forma="INDIVIDUAL_MESSAGE",
            enviado_em=timezone.now(),
            resultado="ENVIADA",
        )
        gravar_lista_da_chamada(convocacao, versao=versao)
        # Um terço com pendência, um terço para conferir, e um terço sem nada enviado.
        if posicao % 3 == 0:
            cenarios.apresentar(
                inscricao, convocacao, CERTIDAO, corpo=f"certidao {posicao}".encode()
            )
            cenarios.conferir(
                gestor, convocacao, CERTIDAO, "CONFORME", chave=f"perf-115-conforme-{posicao}"
            )
            cenarios.apresentar(
                inscricao, convocacao, HISTORICO, corpo=f"historico {posicao}".encode()
            )
            cenarios.conferir(
                gestor,
                convocacao,
                HISTORICO,
                "PENDENTE",
                chave=f"perf-115-pendente-{posicao}",
                motivo="Falta a última página.",
            )
        elif posicao % 3 == 1:
            cenarios.apresentar(
                inscricao, convocacao, CERTIDAO, corpo=f"certidao {posicao}".encode()
            )
        if posicao % 5 == 0:
            Convocacao.objects.create(
                edital=convocacao.edital,
                perfil_id=convocacao.perfil_id,
                marco_id=convocacao.marco_id,
                lista_id=convocacao.lista_id,
                inscricao=inscricao,
                especie=convocacao.especie,
                fundamento=convocacao.fundamento,
                apuracao=convocacao.apuracao,
                ato_de_ordenacao_id=convocacao.ato_de_ordenacao_id,
                corte_id=convocacao.corte_id,
                versao=convocacao.versao,
                criado_por="medicao",
                criado_em=timezone.now(),
                convocacao_anterior=convocacao,
                motivo_da_sucessao="Corrigida para a medição.",
            )


def consultas_da_conducao(client, edital, **parametros):
    caminho = reverse("interface:convocacao", args=[edital.id, MARCO])
    with CaptureQueriesContext(connection) as capturadas:
        resposta = client.get(caminho, parametros)
    assert resposta.status_code == 200
    return len(capturadas), resposta.content.decode()


@pytest.mark.parametrize("ordem", ["", "documentos"])
def test_a_conducao_nao_consulta_por_convocacao_com_documentos(edital, gestor, client, ordem):
    """5 e 45 convocações com documentos custam o mesmo, nas duas ordens da tela.

    **A folga de duas consultas é a de `test_convocacao.py`**, pela mesma razão: o cache de
    permissões e a sessão variam entre a primeira e a segunda leitura sem que o desenho mude. Uma
    consulta por linha faria a segunda medição custar dezenas a mais.
    """
    identificar(client, "carlos", ["gestor"])
    com_documentos(edital, gestor, semear(edital, 5))
    poucas, corpo = consultas_da_conducao(client, edital, ordem=ordem)
    assert "item-da-matriz" in corpo

    com_documentos(edital, gestor, semear(edital, 40, desde=5))
    muitas, corpo = consultas_da_conducao(client, edital, ordem=ordem)

    # 45 convocações, 15 em cada terço; as corrigidas, três de cada, não foram comunicadas de novo
    # e estão em *prazo não iniciado*.
    passos = corpo.split('class="passos-do-quadro"')[1].split("</ul>")[0]
    contados = dict(re.findall(r">([^<>]+) <strong>(\d+)</strong>", passos))
    assert contados == dict.fromkeys(ROTULOS, "12")
    assert muitas <= poucas + 2, (
        f"a condução passou de {poucas} para {muitas} consultas ao ir de 5 para 45 convocações "
        "com documentos: há uma consulta por linha em algum ponto"
    )


# --- com documento condicional (131, SC-1377) ----------------------------------------------------

ALISTAMENTO = identificador(1377, 0)
DA_RESERVA = [identificador(1377, numero) for numero in range(1, 7)]


def condicional(requisito, ordem, **extra):
    return {
        "id": requisito,
        "key": f"condicional-{ordem}",
        "name": f"Documento condicional {ordem}",
        "instructions": "",
        "required": True,
        "order": ordem,
        "moment": "AT_CALL",
        "requiredWhen": f"para quem se enquadra na condição {ordem}",
        **extra,
    }


@pytest.fixture
def edital_condicional(
    db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, settings
):
    """Um condicional para todos e seis só da reserva: a mesma tela, com 3 itens ou com 9."""
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    edital, _, _ = cenarios.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=[
            *cenarios.documentos_do_aluno()[:3],
            condicional(ALISTAMENTO, 4),
            *(
                condicional(requisito, ordem, modalityId=MODALIDADE_PPI)
                for ordem, requisito in enumerate(DA_RESERVA, start=5)
            ),
        ],
        prefixo="perf-131",
        ppi=0,
        modalidades={0: MODALIDADE_PPI},
    )
    return edital


def com_condicional(edital, gestor, inscricoes):
    """A lista de cada chamada, e o condicional afastado com o fato em metade delas."""
    versao = effective_version(edital_id=edital.id)
    for posicao, inscricao in enumerate(inscricoes):
        convocacao = Convocacao.objects.get(inscricao=inscricao)
        gravar_lista_da_chamada(convocacao, versao=versao)
        if posicao % 2 == 0:
            afastar(gestor, convocacao, ALISTAMENTO)


def afastar(gestor, convocacao, requisito):
    cenarios.conferir(
        gestor,
        convocacao,
        requisito,
        "NAO_SE_APLICA",
        chave=f"perf-131-{convocacao.id}-{requisito}",
        motivo="Não se enquadra, conforme a ficha.",
    )


def test_a_conducao_com_condicional_nao_consulta_por_convocacao(edital_condicional, gestor, client):
    """SC-1377: a condição sai do conteúdo da versão, e não de uma leitura por linha."""
    edital = edital_condicional
    identificar(client, "carlos", ["gestor"])
    com_condicional(edital, gestor, semear(edital, 4))
    poucas, _ = consultas_da_conducao(client, edital)

    com_condicional(edital, gestor, semear(edital, 20, desde=4))
    muitas, _ = consultas_da_conducao(client, edital)

    assert muitas <= poucas + 2, f"de {poucas} para {muitas} consultas, de 4 para 24 convocações"


def test_a_pagina_dos_documentos_com_condicional_nao_consulta_por_item(
    edital_condicional, gestor, client
):
    """SC-1377: 3 itens e 9 itens custam o mesmo, com o "não se aplica" registrado em todos os que o
    admitem."""
    edital = edital_condicional
    identificar(client, "carlos", ["gestor"])
    ampla, reserva = semear(edital, 2)
    type(reserva).objects.filter(pk=reserva.pk).update(modality_id=MODALIDADE_PPI)
    medidas = {}
    for inscricao, condicionais in ((ampla, []), (reserva, DA_RESERVA)):
        convocacao = Convocacao.objects.get(inscricao_id=inscricao.pk)
        gravar_lista_da_chamada(convocacao, versao=effective_version(edital_id=edital.id))
        for requisito in (ALISTAMENTO, *condicionais):
            afastar(gestor, convocacao, requisito)
        caminho = reverse(
            "interface:documentos-da-convocacao", args=[edital.id, MARCO, convocacao.id]
        )
        client.get(caminho)
        with CaptureQueriesContext(connection) as capturadas:
            resposta = client.get(caminho)
        assert resposta.status_code == 200
        cartoes = resposta.content.decode().count('class="recorte documento-da-convocacao"')
        assert cartoes == 3 + len(condicionais), "a certidão, o histórico e os condicionais"
        medidas[len(condicionais)] = len(capturadas)

    assert medidas[6] <= medidas[0] + 2, medidas
