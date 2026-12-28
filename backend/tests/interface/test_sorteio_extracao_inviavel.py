"""A tela do sorteio avisa antes de congelar a relação que nunca sortearia (102, FR-2658–FR-2661).

**Por que a tela, se a publicação já recusa.** A publicação recusa o Edital novo; o Edital publicado
antes desta feature, e o que uma Retificação condenou — prorrogando as inscrições, ou trazendo a
extração para o dia do fim —, chegam à tela do sorteio no estado do 72/2026. O congelamento é ato
append-only: o aviso é a última chance.

**O caminho é o real.** O Edital nasce viável e publica; a Retificação, que só adverte, o leva ao
estado. Publicar já condenado não é caminho: a publicação o recusa (cenário 1 do quickstart).
"""

import copy
import re
from datetime import datetime, time, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.tempo import ZONA
from processo_seletivo.sorteios.application.ocorrencia import observar_ocorrencia
from processo_seletivo.sorteios.application.relacao import publicar_relacao
from processo_seletivo.sorteios.application.sorteio import anular_sorteio, constituir_sorteio
from processo_seletivo.sorteios.infrastructure.fontes import Observacao
from processo_seletivo.sorteios.models import OcorrenciaDaFonte, RelacaoDeHabilitados, Sorteio
from tests.fixtures.publicacao import encerrar_inscricoes, retify
from tests.fixtures.sorteio import METODO, certame_de_sorteio, presidente
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

AVISO = "o sorteio seria recusado."
DIAGNOSTICO = "Esta relação não pode ser sorteada com a extração do Edital."
RETIFICADO = (
    "A extração já foi trocada por Retificação, mas esta relação continua presa à extração antiga."
)
# O botão de fixar desde a `142` ("Fixar os N participantes desta lista").
BOTAO = "Congelar a relação desta lista, com "


def _amanha():
    """A data pronta que o aviso e o diagnóstico dão: o dia seguinte a um congelamento hoje."""
    return (timezone.localdate(timezone.now(), ZONA) + timedelta(days=1)).strftime("%d/%m/%Y")


def _hoje(hora, minuto=0):
    return datetime.combine(timezone.localdate(timezone.now(), ZONA), time(hora, minuto), ZONA)


def _certame(gestor, api_client, manager_headers, process_payload, *, fonte="Loteria Federal"):
    """Inscrições correndo até depois de amanhã, e a extração para daqui a cinco dias: viável."""
    metodo = copy.deepcopy(METODO)
    metodo.update(
        {
            "source": fonte,
            "occurrence": "6113",
            "occurrenceAt": (timezone.now() + timedelta(days=5)).astimezone(ZONA).isoformat(),
        }
    )
    return certame_de_sorteio(
        gestor, api_client, manager_headers, process_payload, metodo=metodo, periodo_aberto=True
    )


def _retificar_a_extracao(api_client, certame, instante, *, suffix):
    conteudo = (
        VersaoConsolidada.objects.filter(edital=certame["edital"]).latest("materialized_at").content
    )
    perfil = conteudo["profiles"][0]
    marco = next(
        m for m in perfil["classificationMilestones"] if str(m["id"]) == str(certame["marco"])
    )
    retify(
        api_client,
        certame["edital"],
        [
            {
                "targetPath": (
                    f"/profiles/id={perfil['id']}/classificationMilestones/id={marco['id']}"
                    "/drawMethod/occurrenceAt"
                ),
                "operation": "REPLACE",
                "newValue": instante.isoformat(),
            }
        ],
        suffix=suffix,
    )


def _encerrado_com_a_extracao_hoje(gestor, api_client, manager_headers, process_payload, **op):
    certame = _certame(gestor, api_client, manager_headers, process_payload, **op)
    encerrar_inscricoes(api_client, certame["edital"], timezone.now() - timedelta(minutes=1))
    _retificar_a_extracao(api_client, certame, _hoje(0, 1), suffix="hoje")
    return certame


def _abrir(client, certame, papeis=()):
    identificar(client, "maria", list(papeis))
    resposta = client.get(
        reverse("interface:sorteio", args=[certame["edital"].id, certame["marco"]])
    )
    assert resposta.status_code == 200
    # O template quebra a prosa em linhas; quem lê vê espaços, e é isso que se compara.
    return " ".join(resposta.content.decode().split())


def _congelar(certame, *, chave="inviavel-relacao", motivo=""):
    publicar_relacao(
        actor=presidente(),
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        perfil_id=certame["perfil"],
        marco_id=certame["marco"],
        idempotency_key=chave,
        correlation_id="teste-102",
        motivo=motivo,
    )


# --- antes de congelar (FR-2659) ------------------------------------------------------------


def test_com_a_extracao_hoje_o_aviso_vem_antes_do_botao_e_o_botao_continua(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    certame = _encerrado_com_a_extracao_hoje(gestor, api_client, manager_headers, process_payload)

    corpo = _abrir(client, certame)

    assert f"Não congele a relação hoje: {AVISO}" in corpo
    assert "A extração do Edital (6113 de Loteria Federal)" in corpo
    assert "essa fonte publica só a data, sem o horário" in corpo
    assert f"trocando a extração por uma a partir de <strong>{_amanha()}</strong>" in corpo
    assert "Congelar não se desfaz." in corpo
    assert BOTAO in corpo, "o congelamento não é recusado por esta regra (D-005)"
    assert corpo.index(AVISO) < corpo.index(BOTAO)


def test_com_as_inscricoes_correndo_ate_o_dia_da_extracao_o_aviso_ja_aparece(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """FR-2651: agora, sozinho, seria viável; o congelamento mais cedo é o fim das inscrições."""
    certame = _certame(gestor, api_client, manager_headers, process_payload)
    versao = VersaoConsolidada.objects.filter(edital=certame["edital"]).latest("materialized_at")
    fim = datetime.fromisoformat(versao.content["schedule"][0]["endAt"]).astimezone(ZONA)
    _retificar_a_extracao(
        api_client, certame, datetime.combine(fim.date(), time(23, 59), ZONA), suffix="fim"
    )

    corpo = _abrir(client, certame)

    assert "Ainda não é possível publicar a relação." in corpo
    assert f"A extração do Edital é cedo demais: {AVISO}" in corpo
    assert "Antes do fim das inscrições," in corpo
    dia_seguinte_ao_fim = (fim.date() + timedelta(days=1)).strftime("%d/%m/%Y")
    assert f"a partir de <strong>{dia_seguinte_ao_fim}</strong>" in corpo, "a data conta do fim"


def test_a_sucessao_de_uma_relacao_que_sorteia_tambem_e_avisada(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """A relação congelada sorteia; sucedê-la hoje, com a extração retificada para hoje, não.

    **O aviso mora dentro do bloco de sucessão** desde a 126 (FR-4031, FR-4032): com todas as
    relações congeladas, ele vale só para a sucessão, e no topo dos recortes lia como a próxima
    ação. A regra é a mesma; o lugar, não.
    """
    certame = _certame(gestor, api_client, manager_headers, process_payload)
    encerrar_inscricoes(api_client, certame["edital"], timezone.now() - timedelta(minutes=1))
    _congelar(certame)
    _retificar_a_extracao(api_client, certame, _hoje(0, 1), suffix="hoje")

    corpo = _abrir(client, certame)

    assert DIAGNOSTICO not in corpo, "a relação congelada continua sorteando"
    assert "Não congele a relação hoje" not in corpo, "não há relação a congelar pela primeira vez"
    assert "Vale também para publicar relação nova" not in corpo
    bloco = corpo[corpo.index('<details class="sucessao">') :]
    assert bloco.startswith(
        '<details class="sucessao"> <summary>Suceder esta relação (exige motivo)</summary>'
    ), "recolhido: a relação vigente sorteia"
    assert "A relação nova seria congelada hoje, e o sorteio dela seria recusado." in bloco
    assert f"a partir de <strong>{_amanha()}</strong>" in bloco
    assert bloco.index("seria recusado") < bloco.index(
        "Publicar relação nova, sucedendo a atual</button>"
    )


def test_a_lista_sem_inscrito_nao_faz_o_aviso_aparecer(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """FR-4033, SC-1215: o 35 Cefor — as relações com inscrição congeladas, e a PcD vazia."""
    from tests.fixtures.sorteio import LISTA_PCD, LISTA_PPI, certame_com_cotas

    metodo = copy.deepcopy(METODO)
    metodo.update(
        {
            "source": "Loteria Federal",
            "occurrence": "6113",
            "occurrenceAt": (timezone.now() + timedelta(days=5)).astimezone(ZONA).isoformat(),
        }
    )
    certame = certame_com_cotas(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        quantos=3,
        modalidades={0: LISTA_PPI},
        metodo=metodo,
    )
    for lista in (None, LISTA_PPI):
        publicar_relacao(
            actor=presidente(),
            processo_id=certame["processo"].id,
            edital_id=certame["edital"].id,
            perfil_id=certame["perfil"],
            marco_id=certame["marco"],
            lista_id=lista,
            idempotency_key=f"inviavel-126-{lista}",
            correlation_id="teste-126",
        )
    _retificar_a_extracao(api_client, certame, _hoje(0, 1), suffix="hoje")

    corpo = _abrir(client, certame)

    recortes = corpo[corpo.index('id="titulo-recortes"') :]
    assert "Não congele a relação hoje" not in recortes
    assert recortes.count("A relação nova seria congelada hoje") == 2, "uma por relação congelada"
    assert LISTA_PCD not in [
        m for m in re.findall(r'name="lista_id" value="([^"]*)"', recortes) if m
    ], "a PcD não tem relação a publicar"


def test_com_a_extracao_depois_do_fim_nao_ha_aviso(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    certame = _certame(gestor, api_client, manager_headers, process_payload)
    encerrar_inscricoes(api_client, certame["edital"], timezone.now() - timedelta(minutes=1))

    corpo = _abrir(client, certame)

    assert AVISO not in corpo
    assert BOTAO in corpo


def test_com_a_fonte_que_publica_a_hora_nao_ha_aviso(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """D-006: a demonstração atual fica fora, e a recusa continua valendo para ela."""
    certame = _encerrado_com_a_extracao_hoje(
        gestor, api_client, manager_headers, process_payload, fonte="Fonte de demonstração"
    )

    assert AVISO not in _abrir(client, certame)


def test_com_a_ocorrencia_substituta_nao_ha_aviso(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """A substituta não tem instante publicado, e prever o dia dela seria inventar (FR-2659)."""
    certame = _encerrado_com_a_extracao_hoje(gestor, api_client, manager_headers, process_payload)

    class Indisponivel:
        def observar(self, *, fonte, referencia):
            return Observacao(indisponivel=True, evidencia=f"Concurso {referencia}: sem extração.")

    observar_ocorrencia(
        actor=presidente(),
        processo_id=certame["processo"].id,
        fonte="Loteria Federal",
        referencia="6113",
        idempotency_key="inviavel-indisponivel",
        correlation_id="teste-102",
        fonte_externa=Indisponivel(),
    )

    assert AVISO not in _abrir(client, certame)


def test_o_link_para_a_retificacao_so_aparece_para_quem_retifica(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    certame = _encerrado_com_a_extracao_hoje(gestor, api_client, manager_headers, process_payload)
    destino = reverse("interface:retificar", args=[certame["edital"].id])

    sem = _abrir(client, certame)
    com = _abrir(client, certame, ["elaborador"])

    assert "peça a quem elabora as Retificações deste Edital que o retifique" in sem
    assert f'<a href="{destino}">retifique o Edital</a>' in com


# --- a relação já congelada (FR-2660, FR-2661) ----------------------------------------------


def test_a_relacao_congelada_no_dia_da_extracao_recebe_o_diagnostico_e_a_saida(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    certame = _encerrado_com_a_extracao_hoje(gestor, api_client, manager_headers, process_payload)
    _congelar(certame)

    corpo = _abrir(client, certame)

    assert DIAGNOSTICO in corpo
    assert "Para sortear, nesta ordem:" in corpo
    assert f"por uma a partir de <strong>{_amanha()}</strong>" in corpo
    passos = [
        "trocando a extração por uma",
        "<li> Publique a relação nova, sucedendo esta",
        "<li>Observe a nova extração e realize o sorteio.",
    ]
    assert all(passo in corpo for passo in passos)
    assert [corpo.index(passo) for passo in passos] == sorted(
        corpo.index(passo) for passo in passos
    ), "a ordem é a da saída: retificar, suceder, observar"
    assert "Publicar a relação nova sem retificar antes não resolve." in corpo
    assert AVISO not in corpo, "não há recorte por congelar, e o aviso de antes não se repete"


def test_depois_de_retificado_o_metodo_falta_suceder_a_relacao(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    certame = _encerrado_com_a_extracao_hoje(gestor, api_client, manager_headers, process_payload)
    _congelar(certame)
    _retificar_a_extracao(api_client, certame, _hoje(20, 5) + timedelta(days=1), suffix="amanha")

    corpo = _abrir(client, certame)

    assert RETIFICADO in corpo
    assert "<li> Publique a relação nova, sucedendo esta" in corpo
    assert "também é cedo demais" not in corpo, "a extração nova, amanhã, serve"


def test_se_a_extracao_retificada_tambem_e_cedo_demais_a_tela_avisa_antes_de_suceder(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    certame = _encerrado_com_a_extracao_hoje(gestor, api_client, manager_headers, process_payload)
    _congelar(certame)
    _retificar_a_extracao(api_client, certame, _hoje(23, 30), suffix="ainda-hoje")

    corpo = _abrir(client, certame)

    assert RETIFICADO in corpo
    assert "também é cedo demais para uma relação congelada hoje" in corpo
    assert f"para uma extração a partir de {_amanha()}" in corpo


def test_depois_de_sucedida_a_relacao_o_diagnostico_some(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    certame = _encerrado_com_a_extracao_hoje(gestor, api_client, manager_headers, process_payload)
    _congelar(certame)
    _retificar_a_extracao(api_client, certame, _hoje(20, 5) + timedelta(days=1), suffix="amanha")
    _congelar(certame, chave="inviavel-sucessora", motivo="Extração retificada para amanhã.")

    corpo = _abrir(client, certame)

    assert DIAGNOSTICO not in corpo
    assert RETIFICADO not in corpo


def test_sem_estilo_nem_script_embutido(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """A CSP recusa os dois em silêncio (091, 092): o aviso precisa funcionar só com a folha."""
    certame = _encerrado_com_a_extracao_hoje(gestor, api_client, manager_headers, process_payload)
    _congelar(certame)

    corpo = _abrir(client, certame)

    assert DIAGNOSTICO in corpo
    assert 'style="' not in corpo
    assert "<style" not in corpo
    assert "<script>" not in corpo
    assert "onclick=" not in corpo


def test_quem_so_le_continua_vendo_o_aviso_da_sucessao_no_topo(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """Revisão da 126: sem bloco de sucessão, o aviso não teria onde aparecer para quem retifica."""
    certame = _certame(gestor, api_client, manager_headers, process_payload)
    encerrar_inscricoes(api_client, certame["edital"], timezone.now() - timedelta(minutes=1))
    _congelar(certame)
    _retificar_a_extracao(api_client, certame, _hoje(0, 1), suffix="hoje")
    identificar(client, "auditoria", ["auditor"])

    resposta = client.get(
        reverse("interface:sorteio", args=[certame["edital"].id, certame["marco"]])
    )
    corpo = " ".join(resposta.content.decode().split())

    assert resposta.status_code == 200
    assert '<details class="sucessao"' not in corpo, "quem só lê não sucede"
    assert f"Não congele a relação hoje: {AVISO}" in corpo
    assert "Vale também para publicar relação nova, sucedendo a atual" in corpo


# --- a extração trocada depois do congelamento, em qualquer fonte (FR-2661, revisão de 28/12) ----


def _retificar_o_metodo(api_client, certame, campo, valor, *, suffix):
    conteudo = (
        VersaoConsolidada.objects.filter(edital=certame["edital"]).latest("materialized_at").content
    )
    perfil = conteudo["profiles"][0]
    retify(
        api_client,
        certame["edital"],
        [
            {
                "targetPath": (
                    f"/profiles/id={perfil['id']}/classificationMilestones/id={certame['marco']}"
                    f"/drawMethod/{campo}"
                ),
                "operation": "REPLACE",
                "newValue": valor,
            }
        ],
        suffix=suffix,
    )


def _observar(certame, referencia, *, fonte="Fonte de demonstração", fonte_externa=None):
    observar_ocorrencia(
        actor=presidente(),
        processo_id=certame["processo"].id,
        fonte=fonte,
        referencia=referencia,
        idempotency_key=f"trocada-obs-{referencia}",
        correlation_id="teste-102",
        fonte_externa=fonte_externa,
    )


def _congelado_e_depois_trocado(gestor, api_client, manager_headers, process_payload, *, fonte):
    """O Edital 005/2027: a relação congelada com uma extração, e o concurso retificado depois."""
    certame = _certame(gestor, api_client, manager_headers, process_payload, fonte=fonte)
    encerrar_inscricoes(api_client, certame["edital"], timezone.now() - timedelta(minutes=1))
    _congelar(certame)
    _retificar_o_metodo(api_client, certame, "occurrence", "6128", suffix="concurso")
    return certame


@pytest.mark.parametrize("fonte", ["Fonte de demonstração", "Loteria Federal"])
def test_com_o_concurso_trocado_depois_de_congelar_a_tela_manda_suceder(
    fonte, gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """A extração da relação é viável, e mesmo assim ela não sorteia com a do Edital de hoje."""
    certame = _congelado_e_depois_trocado(
        gestor, api_client, manager_headers, process_payload, fonte=fonte
    )

    corpo = _abrir(client, certame)

    assert RETIFICADO in corpo
    assert f"com a extração 6113 de {fonte}, e o Edital declara agora a 6128 de {fonte}." in corpo
    suceder = corpo.index("<li> Publique a relação nova, sucedendo esta")
    assert suceder < corpo.index("<li>Só depois observe a nova extração e realize o sorteio.")
    assert "já foram obtidos" not in corpo
    assert "falta publicar a relação nova" in corpo
    assert "outra Retificação" not in corpo, "a extração nova serve: ninguém precisa retificar"
    assert '<details class="sucessao" open>' in corpo


def test_com_os_numeros_novos_ja_obtidos_a_saida_comeca_por_retificar_de_novo(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """Suceder agora repetiria a recusa: a relação nova nasceria depois dos números."""
    certame = _congelado_e_depois_trocado(
        gestor, api_client, manager_headers, process_payload, fonte="Fonte de demonstração"
    )
    _observar(certame, "6128")

    corpo = _abrir(client, certame)

    assert RETIFICADO in corpo
    assert "Os números da extração 6128 já foram obtidos, em " in corpo
    passos = [
        "que o retifique de novo, trocando a extração por uma que ainda não aconteceu.",
        "<li> Publique a relação nova, sucedendo esta",
        "<li>Só depois observe a nova extração e realize o sorteio.",
    ]
    assert [corpo.index(p) for p in passos] == sorted(corpo.index(p) for p in passos)
    assert "Publicar a relação nova sem retificar antes não resolve." in corpo
    execucao = corpo[corpo.index('id="titulo-execucao"') :]
    assert "a relação congelada está presa à extração antiga, e o sorteio seria" in execucao
    assert "Ver o que fazer, no cartão da lista" in execucao


def test_na_fonte_que_publica_so_a_data_a_nova_retificacao_diz_o_dia(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    certame = _congelado_e_depois_trocado(
        gestor, api_client, manager_headers, process_payload, fonte="Loteria Federal"
    )

    class DeHoje:
        def observar(self, *, fonte, referencia):
            return Observacao(material_bruto="1 2 3 4 5", ocorrida_nao_antes_de=_hoje(0))

    _observar(certame, "6128", fonte="Loteria Federal", fonte_externa=DeHoje())

    corpo = _abrir(client, certame, ["elaborador"])

    assert "Retifique o Edital de novo</a>, trocando a extração por uma a partir de" in corpo
    assert f"a partir de <strong>{_amanha()}</strong> (se a relação nova for congelada" in corpo


def test_sucedida_a_relacao_com_a_extracao_por_acontecer_o_aviso_some(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    certame = _congelado_e_depois_trocado(
        gestor, api_client, manager_headers, process_payload, fonte="Fonte de demonstração"
    )
    _congelar(certame, chave="trocada-sucessora", motivo="Concurso retificado.")

    assert RETIFICADO not in _abrir(client, certame)

    _observar(certame, "6128")

    assert RETIFICADO not in _abrir(client, certame)


def test_retificar_so_o_texto_da_semente_nao_prende_a_relacao(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """O resumo do método muda, e a extração não: a relação continua sorteando com a dela."""
    certame = _certame(
        gestor, api_client, manager_headers, process_payload, fonte="Fonte de demonstração"
    )
    encerrar_inscricoes(api_client, certame["edital"], timezone.now() - timedelta(minutes=1))
    _congelar(certame)
    _retificar_o_metodo(
        api_client, certame, "normalization/text", "Os cinco prêmios, em ordem.", suffix="texto"
    )

    assert RETIFICADO not in _abrir(client, certame)


def test_retificar_para_a_substituta_da_vez_nao_prende_a_relacao(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """A regra publicada já mandava a relação usar o 6114: declará-lo não troca a extração dela."""
    certame = _certame(
        gestor, api_client, manager_headers, process_payload, fonte="Fonte de demonstração"
    )
    encerrar_inscricoes(api_client, certame["edital"], timezone.now() - timedelta(minutes=1))
    _congelar(certame)

    class Indisponivel:
        def observar(self, *, fonte, referencia):
            return Observacao(indisponivel=True, evidencia=f"Concurso {referencia}: sem extração.")

    _observar(certame, "6113", fonte_externa=Indisponivel())
    _retificar_o_metodo(api_client, certame, "occurrence", "6114", suffix="substituta")

    assert RETIFICADO not in _abrir(client, certame)


def test_retificar_so_o_texto_nao_vira_extracao_trocada_na_relacao_inviavel(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """A relação continua inviável pela data, e é isso que a tela e o andamento dizem."""
    certame = _encerrado_com_a_extracao_hoje(gestor, api_client, manager_headers, process_payload)
    _congelar(certame)
    _retificar_o_metodo(
        api_client, certame, "normalization/text", "Os cinco prêmios, em ordem.", suffix="texto"
    )

    corpo = _abrir(client, certame)

    assert DIAGNOSTICO in corpo
    assert RETIFICADO not in corpo
    assert "a extração foi trocada por Retificação" not in corpo


def test_observada_depois_do_congelamento_a_extracao_vale_mais_que_a_data_prevista(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """O Edital errou a data do concurso, e ele aconteceu depois do congelamento: ela sorteia."""
    certame = _encerrado_com_a_extracao_hoje(gestor, api_client, manager_headers, process_payload)
    _congelar(certame)
    assert DIAGNOSTICO in _abrir(client, certame)

    class DepoisDeCongelar:
        def observar(self, *, fonte, referencia):
            return Observacao(material_bruto="1 2 3 4 5", ocorrida_nao_antes_de=timezone.now())

    _observar(certame, "6113", fonte="Loteria Federal", fonte_externa=DepoisDeCongelar())

    assert DIAGNOSTICO not in _abrir(client, certame)

    _retificar_a_extracao(api_client, certame, _hoje(20, 5) + timedelta(days=1), suffix="certa")

    corpo = _abrir(client, certame)
    assert RETIFICADO not in corpo
    assert "de novo" not in corpo[corpo.index('id="titulo-recortes"') :]


def test_com_as_inscricoes_reabertas_a_tela_nao_manda_a_um_formulario_que_nao_existe(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    certame = _congelado_e_depois_trocado(
        gestor, api_client, manager_headers, process_payload, fonte="Loteria Federal"
    )
    fim = timezone.now() + timedelta(days=3)
    encerrar_inscricoes(api_client, certame["edital"], fim, suffix="reabre")

    corpo = _abrir(client, certame)

    assert RETIFICADO in corpo
    assert "<li> Depois do fim das inscrições, publique a relação nova" in corpo
    assert "no formulário logo abaixo" not in corpo
    assert "a relação nova só pode ser publicada depois do fim das inscrições" in corpo

    class DeHoje:
        def observar(self, *, fonte, referencia):
            return Observacao(material_bruto="1 2 3 4 5", ocorrida_nao_antes_de=_hoje(0))

    _observar(certame, "6128", fonte="Loteria Federal", fonte_externa=DeHoje())
    dia = (timezone.localdate(fim, ZONA) + timedelta(days=1)).strftime("%d/%m/%Y")

    assert f"a partir de <strong>{dia}</strong> (contado do fim das inscrições)" in _abrir(
        client, certame
    )


# --- a anulação, em que suceder de novo não é saída (021, FR-054) ---------------------------------


def _sorteado(gestor, api_client, manager_headers, process_payload):
    certame = _certame(
        gestor, api_client, manager_headers, process_payload, fonte="Fonte de demonstração"
    )
    encerrar_inscricoes(api_client, certame["edital"], timezone.now() - timedelta(minutes=1))
    _congelar(certame)
    _observar(certame, "6113")
    constituir_sorteio(
        actor=presidente(),
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        relacao_id=RelacaoDeHabilitados.objects.get().id,
        ocorrencia_id=OcorrenciaDaFonte.objects.get(referencia="6113").id,
        idempotency_key="trocada-sorteio",
        correlation_id="teste-102",
    )
    return certame


def _anular(certame, referencia):
    return anular_sorteio(
        actor=presidente(),
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        sorteio_anterior_id=Sorteio.objects.get(sucessores__isnull=True).id,
        relacao_id=RelacaoDeHabilitados.objects.get(sucessoras__isnull=True).id,
        ocorrencia_id=OcorrenciaDaFonte.objects.get(referencia=referencia).id,
        motivo="Erro na relação.",
        idempotency_key=f"trocada-anular-{referencia}",
        correlation_id="teste-102",
    )


def test_na_anulacao_a_saida_e_voltar_a_extracao_da_relacao_nova(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """A terceira relação da cadeia inutilizaria a segunda: a tela diz para não a publicar."""
    certame = _sorteado(gestor, api_client, manager_headers, process_payload)
    _retificar_o_metodo(api_client, certame, "occurrence", "6128", suffix="nova")
    _congelar(certame, chave="trocada-segunda", motivo="Anulação.")
    _retificar_o_metodo(api_client, certame, "occurrence", "6200", suffix="outra")

    corpo = _abrir(client, certame)

    assert RETIFICADO not in corpo
    assert "<strong>Não publique outra relação:</strong>" in corpo
    assert "voltar a declarar a extração 6128 de Fonte de demonstração" in corpo
    assert "<li> Publique a relação nova" not in corpo
    assert '<details class="sucessao" open>' not in corpo

    _observar(certame, "6200")
    with pytest.raises(DomainError) as recusa:
        _anular(certame, "6200")
    assert recusa.value.code == "occurrence_not_declared"
    assert "a extração precisa ser a 6128 de Fonte de demonstração" in recusa.value.detail

    # A saída, percorrida: de volta à 6128, observada depois do congelamento, a anulação sai.
    _retificar_o_metodo(api_client, certame, "occurrence", "6128", suffix="volta")
    _observar(certame, "6128")
    assert "Não publique outra relação" not in _abrir(client, certame)
    assert _anular(certame, "6128")["quantidade"]


def test_na_anulacao_com_a_relacao_publicada_antes_de_retificar_a_tela_nao_inventa_saida(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    certame = _sorteado(gestor, api_client, manager_headers, process_payload)
    _congelar(certame, chave="trocada-segunda", motivo="Anulação.")
    _retificar_o_metodo(api_client, certame, "occurrence", "6128", suffix="tarde")

    corpo = _abrir(client, certame)

    assert "<strong>Não publique outra relação:</strong>" in corpo
    assert "o GPS não tem como concluir esta anulação" in corpo
