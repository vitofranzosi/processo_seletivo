"""O término da validade na Agenda dos Editais (187, FR-8959, FR-8960, UX-1109, D-017).

O término não é Evento do cronograma: é prazo derivado da regra publicada e dos registros. A Agenda
o mostra como marco de espécie própria, no dia do término **vigente**, com a natureza dita, e lido
pela mesma derivação de toda superfície (`leituras_em_lote`).

Dois cenários. O leve publica Editais com a regra e grava o início por ato externo direto no
registro append-only — basta para o dia, o filtro, o caminho e o orçamento. O completo é o da
execução (`test_validade_em_execucao.py`): início pela definitiva e prorrogação pelo ato, para ver o
marco mudar de dia sem duplicar.
"""

import re
from datetime import date, datetime, timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.divulgacao.application import validade
from processo_seletivo.divulgacao.domain import validade as conta
from processo_seletivo.divulgacao.models import InicioDaValidade, ProrrogacaoDaValidade
from processo_seletivo.interface import agenda
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.shared.tempo import ZONA
from tests.fixtures.agenda import cronograma
from tests.fixtures.selecao import publicar_selecao, rascunho_de_selecao
from tests.integration.divulgacao.test_validade_em_execucao import (
    DOIS_ANOS_UMA_VEZ,
    _definitiva,
    _montar,
    _prorrogar,
    _registrar,
)
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

URL = reverse("interface:agenda")


@pytest.fixture
def pessoa(client, seletor_ligado):
    identificar(client, "pessoa.agenda", [])
    return client


def principal(resposta):
    assert resposta.status_code == 200
    return resposta.content.decode().split('<main id="conteudo"')[1].split("</main>")[0]


def texto(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def mes(dia):
    return {"mes": f"{dia.year:04d}-{dia.month:02d}"}


def publicar_com_regra(api_client, manager_headers, process_payload, seed, regra=DOIS_ANOS_UMA_VEZ):
    """Um Edital publicado da Agenda, com a regra de validade na versão publicada."""
    rascunho = rascunho_de_selecao(seed)
    rascunho["schedule"] = cronograma(seed)
    carga = {
        **process_payload,
        "institutionalCode": f"PS-VAL-AGENDA-{seed}",
        "title": f"Processo da validade {seed}",
        "firstEdital": {**process_payload["firstEdital"], "number": f"{seed}"},
    }
    cabecalhos = {**manager_headers, "HTTP_IDEMPOTENCY_KEY": f"agenda-187-selecao-{seed:04d}"}
    publicar_selecao(
        api_client,
        cabecalhos,
        carga,
        rascunho=rascunho,
        antes_de_submeter=lambda edital: Edital.objects.filter(pk=edital.pk).update(validade=regra),
    )
    return Edital.objects.get(processo__institutional_code=f"PS-VAL-AGENDA-{seed}")


def iniciar_por_ato_externo(edital, dia):
    """O início gravado direto no registro, por ato externo: o cenário leve não tem definitiva."""
    return InicioDaValidade.objects.create(
        edital=edital,
        versao=VersaoConsolidada.objects.filter(edital=edital).latest("valid_from"),
        fundamento="ATO_EXTERNO",
        ato_externo_identificacao="Portaria 1/2026",
        ato_externo_referencia="processo 23000.000001/2026",
        data_do_inicio=dia,
        registrado_por="teste",
        registrado_em=timezone.now(),
    )


def hoje():
    return timezone.now().astimezone(ZONA).date()


# ---- a derivação: só término determinável vira marco ---------------------------------------


EDITAL = agenda.EditalDaAgenda(id="e1", numero="58", ano=2026, processo="FIC", status="PUBLICADO")
AGORA = datetime(2027, 1, 10, 12, tzinfo=ZONA)


def _leitura(*, regra, inicio=None, ha_definitiva=False, cancelado=False, usadas=0):
    return validade.Leitura(
        situacao=conta.condicao(
            regra=regra, inicio=inicio, usadas=usadas, ha_definitiva=ha_definitiva, agora=AGORA
        ),
        registro_do_inicio=None,
        prorrogacoes=(),
        cancelado=cancelado,
    )


@pytest.mark.parametrize(
    "leitura",
    [
        pytest.param(_leitura(regra=None), id="nao-estruturada"),
        pytest.param(_leitura(regra=DOIS_ANOS_UMA_VEZ), id="aguardando-o-resultado"),
        pytest.param(_leitura(regra=DOIS_ANOS_UMA_VEZ, ha_definitiva=True), id="inicio-pendente"),
        pytest.param(
            _leitura(regra=DOIS_ANOS_UMA_VEZ, inicio=date(2026, 1, 20), cancelado=True),
            id="cancelado",
        ),
    ],
)
def test_sem_termino_determinavel_nao_ha_marco(leitura):
    assert agenda.marco_da_validade(EDITAL, leitura, AGORA) is None


def test_o_termino_vigente_e_marco_pontual_derivado_no_dia_do_termino():
    leitura = _leitura(regra=DOIS_ANOS_UMA_VEZ, inicio=date(2025, 1, 20))
    marco = agenda.marco_da_validade(EDITAL, leitura, AGORA)

    assert marco.dia == date(2027, 1, 20) == leitura.situacao.termino
    assert (marco.tipo, marco.especie, marco.derivado) == (agenda.PONTUAL, agenda.VALIDADE, True)
    assert marco.nome == "Término da validade"
    assert marco.fase == agenda.POR_VIR
    assert "não Evento do cronograma" in marco.natureza


def test_o_termino_que_passou_e_data_passada_e_nao_concluido():
    """D-006 da 101: a Agenda diz data, e não execução — como diz de todo pontual."""
    leitura = _leitura(regra=DOIS_ANOS_UMA_VEZ, inicio=date(2024, 12, 1))
    assert leitura.condicao == conta.EXPIRADA
    marco = agenda.marco_da_validade(EDITAL, leitura, AGORA)
    assert marco.fase == agenda.PASSADA
    assert marco.rotulo_da_fase == "data passada"


def test_o_edital_encerrado_mantem_o_termino():
    """Diferente do Evento (D-009 da 101): o encerramento fecha o cronograma, e não a reserva."""
    encerrado = agenda.EditalDaAgenda(
        id="e2", numero="59", ano=2026, processo="FIC", status="ENCERRADO"
    )
    leitura = _leitura(regra=DOIS_ANOS_UMA_VEZ, inicio=date(2025, 1, 20))
    assert agenda.marco_da_validade(encerrado, leitura, AGORA) is not None


# ---- a tela -------------------------------------------------------------------------------------


def test_o_termino_aparece_no_dia_com_a_natureza_e_o_caminho(
    pessoa, api_client, manager_headers, process_payload
):
    com_inicio = publicar_com_regra(api_client, manager_headers, process_payload, 71)
    sem_inicio = publicar_com_regra(api_client, manager_headers, process_payload, 72)
    iniciar_por_ato_externo(com_inicio, hoje())
    termino = conta.termino(hoje(), DOIS_ANOS_UMA_VEZ, 0)

    # O mês: a célula do dia do término nomeia o marco; a espécie própria está no filtro.
    corpo = principal(pessoa.get(URL, mes(termino)))
    assert '<option value="validade"' in corpo
    celula = f"{com_inicio.number}/{com_inicio.year} Término da validade"
    assert texto(corpo).count(celula) == 1

    # O dia consultado lista o marco, com a natureza e o caminho para a página da validade. Um
    # marco só: o Edital que aguarda o resultado não tem término determinável.
    dia = {"dia": termino.isoformat()}
    corpo = principal(pessoa.get(URL, dia))
    lido = texto(corpo)
    assert lido.count("Prazo derivado da validade do processo seletivo, e não Evento do") == 1
    caminho = reverse("interface:validade-do-processo-seletivo", args=[com_inicio.id])
    # A página da validade é da gestão da comissão e da auditoria: a pessoa sem papel vê o marco
    # e o link do Edital, mas não um link que a levaria à recusa (revisão de código).
    assert f'href="{caminho}"' not in corpo
    identificar(pessoa, "aline.auditora", ["auditor"])
    assert f'href="{caminho}"' in principal(pessoa.get(URL, dia))
    identificar(pessoa, "pessoa.agenda", [])
    filtrado = texto(principal(pessoa.get(URL, {**dia, "especie": agenda.VALIDADE})))
    assert "Prazo derivado da validade" in filtrado
    outra = texto(principal(pessoa.get(URL, {**dia, "especie": agenda.DEMAIS})))
    assert "Prazo derivado da validade" not in outra

    # O filtro por Edital: o Edital com término é opção, e o sem término também (tem Eventos).
    por_edital = texto(principal(pessoa.get(URL, {**dia, "edital": str(sem_inicio.id)})))
    assert "Prazo derivado da validade" not in por_edital


def test_as_consultas_nao_crescem_com_os_editais_com_validade(
    pessoa, api_client, manager_headers, process_payload
):
    def consultas(parametros):
        with CaptureQueriesContext(connection) as capturadas:
            assert pessoa.get(URL, parametros).status_code == 200
        return len(capturadas.captured_queries)

    visoes = ({}, {"visao": "proximos", "janela": "30"})
    # Em cada tamanho, um Edital com início e outro sem: as quatro leituras da validade correm.
    for seed in (73, 74):
        edital = publicar_com_regra(api_client, manager_headers, process_payload, seed)
        if seed % 2:
            iniciar_por_ato_externo(edital, hoje())
    com_dois = [consultas(v) for v in visoes]
    for seed in range(75, 79):
        edital = publicar_com_regra(api_client, manager_headers, process_payload, seed)
        if seed % 2:
            iniciar_por_ato_externo(edital, hoje())
    com_seis = [consultas(v) for v in visoes]
    assert com_seis == com_dois, "a validade na agenda passou a consultar por Edital"


# ---- a prorrogação muda o dia, sem duplicar ------------------------------------------------------


def test_a_prorrogacao_muda_o_dia_do_marco_e_nao_o_duplica(
    pessoa, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    edital, _ = _montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        regra=DOIS_ANOS_UMA_VEZ,
        prefixo="agenda-187",
    )
    _registrar(edital, gestor, _definitiva(edital))
    original = validade.situacao_da_validade(edital).situacao.termino

    antes = texto(principal(pessoa.get(URL, {"dia": original.isoformat()})))
    assert antes.count("Prazo derivado da validade") == 1

    _prorrogar(edital, gestor)
    ato = ProrrogacaoDaValidade.objects.get(edital=edital)
    novo = validade.situacao_da_validade(edital).situacao.termino
    assert novo == ato.termino_novo > original

    no_original = texto(principal(pessoa.get(URL, {"dia": original.isoformat()})))
    assert "Prazo derivado da validade" not in no_original
    no_novo = texto(principal(pessoa.get(URL, {"dia": novo.isoformat()})))
    assert no_novo.count("Prazo derivado da validade") == 1
    # A mesma derivação em lote dá o mesmo dia (FR-8962).
    leitura = validade.leituras_em_lote([edital])[edital.id]
    assert (
        agenda.marco_da_validade(agenda.EditalDaAgenda.de(edital), leitura, timezone.now()).dia
        == novo
    )
    assert novo - original > timedelta(days=300)
