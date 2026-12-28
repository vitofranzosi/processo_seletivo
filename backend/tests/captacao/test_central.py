"""O que a central de captação lê, conta e deixa de dizer (232)."""

import json
import re
import uuid
from datetime import timedelta
from pathlib import Path

import pytest
from django.contrib.staticfiles import finders
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.captacao import leitura
from processo_seletivo.interface import visao_geral
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from tests.fixtures.captacao import (
    cancelar,
    entrar_como_televisao,
    inscrever,
    oferta,
    publicar,
)
from tests.fixtures.publicacao import encerrar_inscricoes, retify
from tests.fixtures.suspensao import suspender

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture(autouse=True)
def televisao(client):
    """Todo caso daqui lê como uma TV da unidade; quem entra é `test_acesso`."""
    return entrar_como_televisao(client)


@pytest.fixture
def ler(client):
    def _ler(editais="", **parametros):
        if editais:
            parametros["editais"] = editais
        resposta = client.get(reverse("interface:central-de-captacao-dados"), parametros)
        assert resposta.status_code == 200
        return resposta.json()

    return _ler


@pytest.fixture
def novo(api_client, manager_headers):
    return lambda numero, ofertas, **campos: publicar(
        api_client, manager_headers, numero, ofertas, **campos
    )


def _um(retrato, edital):
    return next(s for s in retrato["selecoes"] if s["id"] == str(edital.pk))


# --- O que entra e como se conta ------------------------------------------------------------------


def test_conta_as_enviadas_menos_as_canceladas_e_nunca_o_rascunho(ler, novo):
    """FR-13402, D-005."""
    a, b = oferta("Polo Iúna"), oferta("Polo Piúma")
    edital = novo("10", [a, b])
    ontem = timezone.now() - timedelta(days=1)
    inscrever(edital, a["id"], 7, quando=ontem)
    cancelar(inscrever(edital, a["id"], 2, quando=ontem))
    inscrever(edital, b["id"], 3)
    inscrever(edital, b["id"], 4, status="RASCUNHO")

    selecao = _um(ler(), edital)

    assert (selecao["inscricoes"], selecao["hoje"]) == (10, 1)
    assert [o["inscricoes"] for o in selecao["ofertas"]] == [7, 3]
    assert [p["saldo"] for p in selecao["por_dia"]] == [9, 10]
    assert sum(h["saldo"] for h in selecao["por_hora"]) == selecao["hoje"]


def test_os_totais_sao_os_da_visao_geral(ler, novo):
    """SC-7001, FR-13404: a razão deixa de fora quem se inscreveu no cadastro de reserva."""
    com_vaga, so_reserva = oferta("Polo A", 2), oferta("Polo B", 0)
    edital = novo("11", [com_vaga, so_reserva])
    inscrever(edital, com_vaga["id"], 5)
    inscrever(edital, so_reserva["id"], 6)

    retrato = ler()
    contagem = visao_geral.contagens_por_edital([edital])[edital.pk]
    conteudo = VersaoConsolidada.objects.get(edital=edital).content
    linha = visao_geral.linha_do_edital(edital, conteudo, contagem, timezone.now(), suspensao=None)

    selecao = _um(retrato, edital)
    assert selecao["inscricoes"] == linha.submetidas.valor == 11
    assert selecao["vagas"] == linha.vagas.valor == 2
    assert round(selecao["elegiveis"] / selecao["vagas"], 1) == float(linha.razao.valor) == 2.5
    assert selecao["ofertas"][1]["elegiveis"] == 0
    for campo in ("inscricoes", "vagas", "elegiveis"):
        assert retrato["totais"][campo] == selecao[campo]


def test_entram_as_abertas_e_as_suspensas_e_a_futura_fica_a_parte(ler, novo, api_client):
    """FR-13400, FR-13403: o encerramento por Retificação é lido da versão vigente."""
    agora = timezone.now()
    aberta = novo("12", [oferta("A")])
    suspensa = novo("13", [oferta("B")])
    encerrada = novo("14", [oferta("C")])
    futura = novo(
        "15", [oferta("D")], inicio=agora + timedelta(days=3), fim=agora + timedelta(days=9)
    )
    inscrever(suspensa, suspensa.versoes_consolidadas.get().content["profiles"][0]["id"], 6)
    suspender(suspensa)
    encerrar_inscricoes(api_client, encerrada, agora - timedelta(hours=1))

    retrato = ler()

    estados = {s["id"]: s["periodo"]["estado"] for s in retrato["selecoes"]}
    assert estados == {
        str(aberta.pk): "aberto",
        str(suspensa.pk): "suspenso",
        str(futura.pk): "futuro",
    }
    totais = retrato["totais"]
    assert (totais["selecoes"], totais["abertas"], totais["suspensas"]) == (2, 1, 1)
    assert (totais["inscricoes"], totais["vagas"]) == (6, 80), "a futura não soma vagas"


def test_a_oferta_retirada_conta_no_edital_e_em_nenhuma_oferta(ler, novo):
    """EC-5."""
    fica = oferta("Fica")
    edital = novo("16", [fica])
    inscrever(edital, fica["id"], 2)
    inscrever(edital, oferta("Saiu")["id"], 3)

    selecao = _um(ler(), edital)

    assert selecao["inscricoes"] == 5
    assert [o["inscricoes"] for o in selecao["ofertas"]] == [2]


def test_o_endereco_escolhe_os_editais_e_diz_o_que_nao_achou(ler, novo):
    """FR-13401, EC-6."""
    novo("17", [oferta("A")])
    escolhido = novo("18", [oferta("B")])

    retrato = ler("018/2026, 99/2026,sem-ano")

    assert [s["id"] for s in retrato["selecoes"]] == [str(escolhido.pk)]
    assert retrato["nao_encontrados"] == ["sem-ano", "99/2026"]


def test_a_tv_so_ve_a_unidade_do_link_e_o_endereco_nao_a_amplia(ler, novo, televisao):
    """234, FR-13601; e o número do Edital só é único dentro da unidade (FR-13401)."""
    do_cefor = novo("28", [oferta("A")])
    # Gravado direto: publicar pela outra unidade pediria autoridade e papéis dela, e o que se
    # prova é a leitura.
    agora = timezone.now()
    de_quem = {"institution_scope": "serra", "created_at": agora, "created_by": "teste"}
    processo = ProcessoSeletivo.objects.create(
        institutional_code="PS-SERRA", title="Serra", last_changed_at=agora, **de_quem
    )
    da_serra = Edital.objects.create(
        processo=processo,
        number="28",
        year=2026,
        title="Serra",
        status=Edital.Status.PUBLICADO,
        last_edited_by="teste",
        **de_quem,
    )
    versao = VersaoConsolidada.objects.get(edital=do_cefor)
    versao.pk, versao.edital, versao._state.adding = uuid.uuid4(), da_serra, True
    versao.save()

    for pedido in ({}, {"editais": "28/2026"}, {"unidade": "serra"}):
        so_cefor = ler(**pedido)
        assert [s["id"] for s in so_cefor["selecoes"]] == [str(do_cefor.pk)]
        assert so_cefor["totais"]["vagas"] == 40

    outro = novo("29", [oferta("B")])
    televisao.editais.set([outro])
    assert [s["numero"] for s in ler()["selecoes"]] == ["29"]
    assert ler("28/2026")["selecoes"] == [], "o endereço restringe, e não amplia"


def test_sem_alcance_nenhum_nada_se_le(novo):
    """234, D-003: negar por padrão. Até a 233, sem unidade nem Edital valiam todos."""
    novo("28", [oferta("A")])

    assert leitura.ler(agora=timezone.now())["selecoes"] == []


def test_o_conteudo_do_edital_encerrado_nao_e_lido(ler, novo, api_client, monkeypatch):
    """Ele continua publicado por meses, e a consulta se repete a cada dez segundos (SC-7002)."""
    aberto = novo("41", [oferta("A")])
    encerrado = novo("42", [oferta("B")])
    encerrar_inscricoes(api_client, encerrado, timezone.now() - timedelta(hours=1))
    lidos = []
    original = leitura.versoes_vigentes
    monkeypatch.setattr(
        leitura,
        "versoes_vigentes",
        lambda *, edital_ids, at: lidos.extend(edital_ids)
        or original(edital_ids=edital_ids, at=at),
    )

    assert [s["id"] for s in ler()["selecoes"]] == [str(aberto.pk)]
    assert lidos == [aberto.pk]


def test_a_prorrogacao_aparece_na_leitura_seguinte(ler, novo, api_client):
    """EC-4."""
    edital = novo("19", [oferta("A")])
    antes = _um(ler(), edital)["periodo"]["fim"]
    evento = edital.versoes_consolidadas.get().content["schedule"][0]
    novo_fim = timezone.now() + timedelta(days=40)
    retify(
        api_client,
        edital,
        [
            {
                "targetPath": f"/schedule/id={evento['id']}/endAt",
                "operation": "REPLACE",
                "newValue": novo_fim.isoformat(),
            }
        ],
    )

    depois = _um(ler(), edital)["periodo"]["fim"]
    assert depois > antes
    assert depois[:10] == timezone.localtime(novo_fim).date().isoformat()


def test_o_numero_de_consultas_nao_cresce(client, novo):
    """FR-13406."""

    def consultas():
        with CaptureQueriesContext(connection) as capturadas:
            client.get(reverse("interface:central-de-captacao-dados"))
        return len(capturadas)

    # A primeira consulta da TV grava o instante dela (234); as do minuto seguinte, não.
    consultas()
    a = oferta("A")
    inscrever(novo("20", [a], pergunta=True), a["id"], 6, onde=("ES", "Serra"))
    com_um = consultas()
    ofertas = [oferta(f"Oferta {n}") for n in range(8)]
    maior = novo("21", ofertas, pergunta=True)
    for cada in ofertas:
        inscrever(maior, cada["id"], 12, onde=("ES", "Vitória"))

    assert consultas() == com_um


# --- O que não sai -------------------------------------------------------------------------------


def test_nenhum_dado_de_pessoa_nem_instante_de_envio_sai(client, novo):
    """FR-13410."""
    a = oferta("Polo Iúna")
    edital = novo("22", [a], pergunta=True)
    # Na hora de agora, e não horas atrás: de madrugada, aquelas seriam de ontem.
    quando = timezone.now().replace(minute=37, second=41, microsecond=0)
    pessoas = inscrever(edital, a["id"], 6, quando=quando, onde=("ES", "Iúna"))

    retrato = client.get(reverse("interface:central-de-captacao-dados")).json()
    selecao = _um(retrato, edital)
    assert selecao["por_hora"] == [{"hora": timezone.localtime(quando).hour, "saldo": 6}]
    # O resumo do script e os instantes do próprio Edital trazem qualquer algarismo, por acaso.
    for campo in ("versao", "lido_em"):
        retrato.pop(campo)
    selecao.pop("periodo")
    corpo = json.dumps(retrato, ensure_ascii=False)

    for proibido in ("Candidata", "529.982", "52998224725", "central@", "cand:", ":37:41"):
        assert proibido not in corpo, proibido
    for pessoa in pessoas:
        assert str(pessoa.pk) not in corpo and pessoa.protocolo not in corpo


def test_a_localidade_pequena_sai_somada_e_sem_nome(ler, novo):
    """FR-13411."""
    a = oferta("Polo Iúna")
    edital = novo("23", [a], pergunta=True)
    inscrever(edital, a["id"], 6, onde=("ES", "Iúna"))
    inscrever(edital, a["id"], 2, onde=("ES", "Viana"))
    inscrever(edital, a["id"], 5, onde=("MG", "Aimorés"))
    inscrever(edital, a["id"], 1, onde=("EXTERIOR", ""))
    inscrever(edital, a["id"], 3, onde=("NAO_INFORMADA", ""))

    retrato = ler()

    esperado = {
        "omitido": False,
        "municipios_alcancados": 3,
        "alcancados_no_es": 2,
        "municipios": [
            {"codigo": "3203007", "nome": "Iúna", "uf": "ES", "inscricoes": 6},
            {"codigo": "3101102", "nome": "Aimorés", "uf": "MG", "inscricoes": 5},
        ],
        "outras_localidades": 2,
        "fora_do_brasil": 1,
        "prefere_nao_informar": 3,
        "nao_identificado": 0,
    }
    selecao = _um(retrato, edital)
    assert selecao["territorio"] == selecao["ofertas"][0]["territorio"] == esperado
    assert retrato["totais"]["territorio"] == esperado
    assert "Viana" not in json.dumps(retrato, ensure_ascii=False)


def test_a_oferta_pequena_nao_se_deduz_das_outras(ler, novo):
    """FR-13411, com a omissão complementar da `100` (FR-2587)."""
    pequena, menor, maior = oferta("Pequena"), oferta("Menor"), oferta("Maior")
    edital = novo("24", [pequena, menor, maior], pergunta=True)
    for cada, quantas in ((pequena, 3), (menor, 7), (maior, 20)):
        inscrever(edital, cada["id"], quantas, onde=("ES", "Serra"))

    selecao = _um(ler(), edital)

    omitidas = {o["nome"]: o["territorio"]["omitido"] for o in selecao["ofertas"]}
    assert omitidas == {"Pequena": True, "Menor": True, "Maior": False}
    assert selecao["territorio"]["municipios"][0]["inscricoes"] == 30


def test_o_edital_pequeno_nao_entra_na_distribuicao_do_conjunto(ler, novo):
    a, b = oferta("A"), oferta("B")
    inscrever(novo("25", [a], pergunta=True), a["id"], 8, onde=("ES", "Serra"))
    pequeno = novo("26", [b], pergunta=True)
    inscrever(pequeno, b["id"], 3, onde=("ES", "Serra"))

    retrato = ler()

    assert _um(retrato, pequeno)["territorio"] == {"omitido": True}
    assert retrato["totais"]["territorio"]["municipios"][0]["inscricoes"] == 8
    assert retrato["totais"]["inscricoes"] == 11


def test_sem_a_pergunta_nao_ha_territorio(ler, novo):
    """FR-13426."""
    a = oferta("A")
    edital = novo("27", [a])
    inscrever(edital, a["id"], 9)

    retrato = ler()

    assert _um(retrato, edital)["territorio"] is None
    assert retrato["totais"]["territorio"] is None
    assert retrato["totais"]["selecoes_com_municipio"] == 0


# --- As rotas -------------------------------------------------------------------------------------


@pytest.mark.parametrize("rota", ["central-de-captacao", "central-de-captacao-dados"])
def test_desligada_a_central_nao_existe(client, settings, rota):
    """FR-13413."""
    settings.CENTRAL_DE_CAPTACAO = False
    assert client.get(reverse(f"interface:{rota}")).status_code == 404


@pytest.mark.parametrize("rota", ["central-de-captacao", "central-de-captacao-dados"])
def test_so_se_le(client, rota):
    """FR-13414."""
    assert client.post(reverse(f"interface:{rota}")).status_code == 405


def test_a_pagina_nao_traz_estilo_nem_script_no_documento(client):
    """FR-13427."""
    resposta = client.get(reverse("interface:central-de-captacao"))
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert "style-src 'self'" in resposta["Content-Security-Policy"]
    assert not re.search(r"<style|\sstyle=|\son\w+=|<script(?![^>]*\ssrc=)", corpo)


def test_a_pagina_e_os_dados_dizem_a_mesma_versao(client):
    """EC-9: diferentes, a televisão se recarregaria a cada consulta."""
    corpo = client.get(reverse("interface:central-de-captacao")).content.decode()
    dados = client.get(reverse("interface:central-de-captacao-dados"))

    assert f'data-versao="{dados.json()["versao"]}"' in corpo
    assert dados["Cache-Control"] == "no-store"
    assert dados.json()["selecoes"] == []


def _sem_comentarios(estatico):
    texto = Path(finders.find(estatico)).read_text(encoding="utf-8")
    return re.sub(r"/\*.*?\*/|^\s*//.*?$", "", texto, flags=re.S | re.M)


def test_o_script_nao_escreve_estilo_no_texto():
    """A política recusa `style=""` em silêncio, e a barra de progresso sai cheia (FR-13427)."""
    assert "style=" not in _sem_comentarios("captacao/central.js")


def test_o_navegador_da_televisao_pode_ser_de_alguns_anos_atras():
    """FR-13429. O navegador da suíte é o de hoje, e não acusaria nenhum destes."""
    script = _sem_comentarios("captacao/central.js")
    for recente in ("AbortSignal.timeout", ".at(", ".findLast(", "structuredClone", ".toSorted("):
        assert recente not in script, recente
    folha = _sem_comentarios("captacao/central.css")
    for altura in re.finditer(r"(\S+): 100dvh;", folha):
        assert f"{altura[1]}: 100vh;" in folha[: altura.start()], "falta a altura sem `dvh`"
    for recente in ("dvw", "@layer", "@container", ":has(", "color-mix("):
        assert recente not in folha, recente
