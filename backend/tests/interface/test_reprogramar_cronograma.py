"""Reprogramar o Cronograma pela tela (244, entrega 1A).

**A prova de integridade é sobre o banco inteiro** (`retrato`), e não sobre os campos que alguém
lembrou de listar: a gravação do rascunho apaga e recria as coleções, e o que ela perdesse não
apareceria em lista nenhuma. Roda nos seis modelos do GPS, no arquivo importado, no Edital
reaproveitado e no composto à mão.
"""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from django.apps import apps
from django.urls import reverse

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.models.cronograma import EventoCronograma
from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.shared.tempo import ZONA
from tests.conftest import ator_institucional
from tests.fixtures.modelos_de_edital import (
    ELABORADORA,
    aplicar,
    aplicar_referencia,
    base_rica,
    curadora,
    declarar_extracao,
    disponibilizar,
    vazio_do_cefor,
    vazio_sem_publicado,
)
from tests.importacao.conftest import criador, edital_vazio, elaborador, importar, novo_edital
from tests.interface.conftest import edital, identificar
from tests.interface.test_importacao import confirmar, enviar
from tests.interface.test_reaproveitar import destino, origem

__all__ = [
    "base_rica",
    "criador",
    "curadora",
    "destino",
    "edital",
    "edital_vazio",
    "elaborador",
    "origem",
    "vazio_do_cefor",
    "vazio_sem_publicado",
]

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("seletor_ligado")]

EXTRACOES = Path(__file__).resolve().parents[3] / "doc/biblioteca-de-modelos-2026-12-16/extracoes"
FORA_DO_RETRATO = {"sessions.Session"}


def retrato():
    """Toda linha de toda tabela, por identidade."""
    linhas = {}
    for modelo in apps.get_models():
        if modelo._meta.label in FORA_DO_RETRATO or modelo._meta.proxy or not modelo._meta.managed:
            continue
        for linha in modelo._default_manager.values():
            linhas[(modelo._meta.label, str(linha[modelo._meta.pk.attname]))] = linha
    return linhas


def diferencas(antes, depois):
    """`(campos mudados por linha, linhas novas, linhas perdidas)`."""
    mudou = {
        chave: {campo for campo in antes[chave] if antes[chave][campo] != depois[chave][campo]}
        for chave in antes.keys() & depois.keys()
        if antes[chave] != depois[chave]
    }
    return mudou, depois.keys() - antes.keys(), antes.keys() - depois.keys()


def extracao(numero):
    return (EXTRACOES / f"edital-{numero}.json").read_bytes()


def url(edital):
    return reverse("interface:reprogramar-cronograma", args=[edital.id])


def campos(html):
    """O formulário como o navegador o enviaria."""
    bloco = html.split('/reprogramar-cronograma"', 1)[1].split("</form>", 1)[0]
    enviados = {}
    for marca in re.findall(r"<input[^>]*>", bloco):
        nome = re.search(r'name="([^"]*)"', marca)
        if not nome or ('type="radio"' in marca and " checked" not in marca):
            continue
        valor = re.search(r'value="([^"]*)"', marca)
        enviados[nome[1]] = valor[1] if valor else ""
    enviados.pop("csrfmiddlewaretoken", None)
    return enviados


def calcular(client, edital, para, **extra):
    resposta = client.post(url(edital), {"acao": "calcular", "para": para, **extra})
    return resposta, campos(resposta.content.decode())


def gravar(client, edital, dados, **troca):
    return client.post(url(edital), {**dados, **troca, "acao": "gravar"})


def linhas(edital):
    return list(
        EventoCronograma.objects.filter(cronograma__edital=edital)
        .order_by("order")
        .values("id", "start_at", "end_at", "is_registration_period", "description")
    )


def abertura(edital):
    return next(e for e in linhas(edital) if e["is_registration_period"])["start_at"]


def entrar(client):
    identificar(client, "ana.elaboradora", ["elaborador"])


@pytest.fixture
def ept(client, edital_vazio, elaborador):
    """O 154/2025 importado para um Edital de 2027."""
    importar(edital_vazio, elaborador, extracao("154-2025"))
    entrar(client)
    return Edital.objects.get(pk=edital_vazio.pk)


# ---- integridade --------------------------------------------------------------------------------


def _reprogramar_e_comparar(client, edital, dias=371):
    """Reprograma e prova que só mudaram as datas, a revisão e a trilha (FR-14613, FR-14625)."""
    antes, conteudo, eventos = retrato(), edital_snapshot(edital), linhas(edital)
    partida = next((e for e in eventos if e["is_registration_period"]), None) or min(
        eventos, key=lambda e: e["start_at"]
    )
    para = partida["start_at"].astimezone(ZONA).date() + timedelta(days=dias)
    resposta, dados = calcular(client, edital, para.isoformat())
    assert resposta.status_code == 200, resposta.content
    assert diferencas(antes, retrato()) == ({}, set(), set()), "calcular não grava nada"
    resposta = gravar(client, edital, dados)
    assert resposta.status_code == 302, resposta.content

    mudou, novas, perdidas = diferencas(antes, retrato())
    assert perdidas == set()
    assert {rotulo for rotulo, _ in novas} == {"auditoria.RegistroAuditoria"}
    permitido = {
        "editais.EventoCronograma": {"start_at", "end_at"},
        # Os metadados de toda gravação do rascunho: a revisão e quem editou por último.
        "processos.Edital": {"revision", "last_edited_by"},
    }
    for (rotulo, identidade), alterados in mudou.items():
        assert alterados <= permitido.get(rotulo, set()), (rotulo, identidade, alterados)

    edital = Edital.objects.get(pk=edital.pk)
    for novo, velho in zip(linhas(edital), eventos, strict=True):
        assert novo["start_at"] - velho["start_at"] == timedelta(days=dias)
        assert (novo["end_at"] is None) == (velho["end_at"] is None)
        if velho["end_at"]:
            assert novo["end_at"] - velho["end_at"] == timedelta(days=dias)
    depois = edital_snapshot(edital)
    sem_datas = [
        [{k: v for k, v in e.items() if k not in ("startAt", "endAt")} for e in c.pop("schedule")]
        for c in (conteudo, depois)
    ]
    assert sem_datas[0] == sem_datas[1]
    assert depois == conteudo
    return edital


@pytest.mark.parametrize("chave", sorted(catalogo.atual().ofertas))
def test_no_modelo_do_gps_so_as_datas_mudam(client, vazio_sem_publicado, chave):  # noqa: F811
    aplicar_referencia(
        vazio_sem_publicado, ator_institucional(*ELABORADORA), chave=chave, ancora="2027-03-04"
    )
    entrar(client)
    _reprogramar_e_comparar(client, Edital.objects.get(pk=vazio_sem_publicado.pk))


def test_o_modelo_aplicado_continua_reconstruivel(client, vazio_sem_publicado):  # noqa: F811
    from processo_seletivo.editais.application import modelos_de_referencia as servico

    chave = sorted(catalogo.atual().ofertas)[0]
    aplicar_referencia(vazio_sem_publicado, ator_institucional(*ELABORADORA), chave=chave)
    entrar(client)
    edital = _reprogramar_e_comparar(client, Edital.objects.get(pk=vazio_sem_publicado.pk))
    evento = servico.origem_por_modelo_de_referencia(edital)
    assert servico.reconstruir(evento)[1] == evento.detalhe["resumo_aplicado"]


@pytest.mark.parametrize("arquivo", sorted(p.stem[7:] for p in EXTRACOES.glob("edital-*.json")))
def test_nas_extracoes_reais_so_as_datas_mudam(client, criador, elaborador, arquivo):  # noqa: F811
    """SC-7951 e SC-7952: as oito, e só o 28/2026 pede para conferir a partida."""
    edital = novo_edital(criador)
    importar(edital, elaborador, extracao(arquivo))
    entrar(client)
    edital = Edital.objects.get(pk=edital.pk)
    pagina = client.get(url(edital)).content.decode()
    assert ("Confira a data atual antes de calcular" in pagina) == (arquivo == "028-2026")
    if arquivo != "028-2026":
        _reprogramar_e_comparar(client, edital)


def test_no_edital_reaproveitado_so_as_datas_mudam(client, destino, origem):  # noqa: F811
    """O publicado de origem está no retrato: nada nele muda."""
    entrar(client)
    destino.refresh_from_db()
    resposta = client.post(
        reverse("interface:reaproveitar", args=[destino.id]),
        {"origem": str(origem.id), "chave_idempotencia": "reprogramar-reuso-0001"},
    )
    assert resposta.status_code == 302, resposta.content
    _reprogramar_e_comparar(client, Edital.objects.get(pk=destino.pk))


def test_no_modelo_da_instituicao_so_as_datas_mudam(client, base_rica, vazio_do_cefor, curadora):  # noqa: F811
    aplicar(
        disponibilizar(curadora, base_rica),
        vazio_do_cefor,
        ator_institucional("ana.elaboradora", "edital:elaborar"),
    )
    entrar(client)
    _reprogramar_e_comparar(client, Edital.objects.get(pk=vazio_do_cefor.pk))


def test_no_edital_composto_a_mao_so_as_datas_mudam(client, com_etapas):
    _reprogramar_e_comparar(client, com_etapas, dias=14)


# ---- a jornada ----------------------------------------------------------------------------------


@pytest.mark.usefixtures("em_dezembro_de_2026")
def test_o_edital_de_2025_vai_para_2027_com_uma_data(client, ept):
    """SC-7950: as pendências de data do Cronograma vão a zero."""
    cronograma = reverse("interface:compor-etapa", args=[ept.id, "cronograma"])
    antes = client.get(cronograma).content.decode()
    assert "13 Eventos com data que já passou" in antes and url(ept) in antes
    resposta, dados = calcular(client, ept, "2027-03-01")
    corpo = resposta.content.decode()
    assert "455 dias para a frente, 65 semanas exatas" in corpo
    assert "1 Evento pede conferência" in corpo and "termina no domingo" in corpo
    assert "O texto do Edital." in corpo
    resposta = gravar(client, ept, dados)
    assert resposta.url == f"{cronograma}?salvo=cronograma"
    depois = client.get(resposta.url).content.decode()
    assert "Rascunho salvo — Cronograma" in depois
    assert f'data-rascunho-salvo="{ept.id}:cronograma:ana.elaboradora"' in depois
    assert "com data que já passou" not in depois and "ano diferente do ano" not in depois
    assert "O período de inscrições encerrou" not in depois


def test_o_que_se_grava_e_o_que_a_previa_mostra(client, ept):
    _, dados = calcular(client, ept, "2027-03-01")
    recurso = str(linhas(ept)[4]["id"])
    assert gravar(client, ept, dados, **{f"termino-{recurso}": "2027-04-22"}).status_code == 302
    for evento in linhas(ept):
        chave = str(evento["id"])
        esperado = "2027-04-22" if chave == recurso else dados.get(f"termino-{chave}")
        assert evento["start_at"].astimezone(ZONA).date().isoformat() == dados[f"inicio-{chave}"]
        if evento["end_at"]:
            assert evento["end_at"].astimezone(ZONA).date().isoformat() == esperado


def test_o_registro_diz_o_antes_o_depois_e_o_que_foi_a_mao(client, ept):
    revisao = ept.revision
    _, dados = calcular(client, ept, "2027-03-01")
    recurso = str(linhas(ept)[4]["id"])
    gravar(client, ept, dados, **{f"termino-{recurso}": "2027-04-22"})
    registro = RegistroAuditoria.objects.get(operation="REPROGRAMAR_CRONOGRAMA")
    ept.refresh_from_db()
    assert (registro.previous_revision, ept.revision) == (revisao, revisao + 1)
    assert registro.actor_subject == "ana.elaboradora"
    assert "01/12/2025 para 01/03/2027" in registro.reason
    detalhe = registro.detalhe
    assert detalhe["partida"]["de"] == "2025-12-01" and detalhe["partida"]["para"] == "2027-03-01"
    assert detalhe["partida"]["corrigida"] is None
    assert len(detalhe["eventos"]) == 13
    [a_mao] = [e for e in detalhe["eventos"] if e["a_mao"]]
    assert a_mao["id"] == recurso and a_mao["termino"] == ["2026-01-21", "2027-04-22"]
    json.dumps(detalhe)
    identificar(client, "aud.itora", ["auditor"])
    trilha = client.get(reverse("interface:auditoria", args=[ept.id])).content.decode()
    assert "Reprogramação do Cronograma" in trilha


def test_recalcular_guarda_o_ajuste_e_a_outra_acao_o_desfaz(client, ept):
    recurso = str(linhas(ept)[4]["id"])
    campo = f"termino-{recurso}"
    _, dados = calcular(client, ept, "2027-03-01")
    dados |= {campo: "2027-04-22", "para": "2027-03-08"}
    resposta = client.post(url(ept), {**dados, "acao": "calcular"})
    novos = campos(resposta.content.decode())
    assert novos[campo] == "2027-04-22" and novos[f"inicio-{recurso}"] == "2027-04-19"
    outro = str(linhas(ept)[12]["id"])
    assert novos[f"inicio-{outro}"] == "2027-06-01"
    assert "mudada por você" in resposta.content.decode()
    resposta = client.post(url(ept), {**novos, "acao": "recalcular"})
    assert campos(resposta.content.decode())[campo] == "2027-04-28"
    assert "mudada por você" not in resposta.content.decode()


def test_mudar_a_partida_e_gravar_sem_calcular_volta_para_conferir(client, ept):
    antes = retrato()
    _, dados = calcular(client, ept, "2027-03-01")
    resposta = gravar(client, ept, dados, para="2027-03-08")
    assert resposta.status_code == 409
    assert "A data de abertura mudou depois do cálculo" in resposta.content.decode()
    assert diferencas(antes, retrato()) == ({}, set(), set())


def test_as_datas_impossiveis_nao_se_gravam(client, ept):
    antes = retrato()
    _, dados = calcular(client, ept, "2027-03-01")
    recurso = str(linhas(ept)[4]["id"])
    for valor, frase in (("2027-04-18", "antes do início"), ("", "entre 2000 e 2100")):
        resposta = gravar(client, ept, dados, **{f"termino-{recurso}": valor})
        assert resposta.status_code == 422 and frase in resposta.content.decode()
    for para in ("", "ontem", "1999-12-31", "2101-01-01"):
        resposta, _ = calcular(client, ept, para)
        assert resposta.status_code == 422 and "entre 2000 e 2100" in resposta.content.decode()
    assert diferencas(antes, retrato()) == ({}, set(), set())


def test_sem_mudar_data_nenhuma_nao_ha_o_que_gravar(client, ept):
    antes = retrato()
    _, dados = calcular(client, ept, "2025-12-01")
    assert "Nenhuma data mudou" in gravar(client, ept, dados).content.decode()
    assert diferencas(antes, retrato()) == ({}, set(), set())


def test_o_envio_adulterado_nao_derruba_a_pagina(client, ept):
    _, dados = calcular(client, ept, "2027-03-01")
    primeiro = str(linhas(ept)[0]["id"])
    segundo = str(linhas(ept)[1]["id"])
    torto = {f"atual-inicio-{primeiro}": "x", f"atual-termino-{segundo}": "x"}
    assert client.post(url(ept), {**dados, **torto, "acao": "calcular"}).status_code == 200
    dados |= {**torto, "calculada_de": "y", "origem": "corrigida"}
    assert gravar(client, ept, dados).status_code == 409
    assert abertura(ept).year == 2025


def test_a_extracao_do_sorteio_aparece_e_nao_anda(client, vazio_sem_publicado):  # noqa: F811
    aplicar_referencia(
        vazio_sem_publicado,
        ator_institucional(*ELABORADORA),
        chave="ingresso-por-sorteio-sem-reserva",
        ancora="2027-03-04",
    )
    declarar_extracao(vazio_sem_publicado)
    entrar(client)
    edital = Edital.objects.get(pk=vazio_sem_publicado.pk)
    resposta, _ = calcular(client, edital, "2027-03-11")
    assert "A extração do sorteio" in resposta.content.decode()
    _reprogramar_e_comparar(client, edital, dias=7)


# ---- a partida suspeita -------------------------------------------------------------------------


@pytest.fixture
def informatica(client, edital_vazio, elaborador):
    """O 28/2026, com o ano errado que o PDF escreve."""
    importar(edital_vazio, elaborador, extracao("028-2026"))
    entrar(client)
    return Edital.objects.get(pk=edital_vazio.pk)


def test_a_partida_suspeita_exige_resposta(client, informatica):
    resposta, _ = calcular(client, informatica, "2027-04-06")
    corpo = resposta.content.decode()
    assert resposta.status_code == 422 and "Diga se a data atual está certa" in corpo
    assert "07/04/2025" in corpo and "07/04/2026" in corpo and "Nova data</th>" not in corpo
    resposta, _ = calcular(client, informatica, "2027-04-06", origem="corrigida")
    assert resposta.status_code == 422


def test_a_partida_corrigida_leva_os_eventos_para_o_ano_certo(client, informatica):
    resposta, dados = calcular(
        client, informatica, "2027-04-06", origem="corrigida", corrigida="2026-04-07"
    )
    assert "364 dias para a frente" in resposta.content.decode()
    assert gravar(client, informatica, dados).status_code == 302
    anos = [e["start_at"].year for e in linhas(informatica)]
    # A segunda linha errada do documento é acusada na prévia, e corrigi-la é da pessoa.
    assert anos.count(2027) == 16 and "longe dos Eventos vizinhos" in resposta.content.decode()
    registro = RegistroAuditoria.objects.get(operation="REPROGRAMAR_CRONOGRAMA")
    assert registro.detalhe["partida"]["corrigida"] == "2026-04-07"
    assert registro.detalhe["partida"]["de"] == "2025-04-07"


def test_a_partida_confirmada_segue_com_ela(client, informatica):
    resposta, _ = calcular(client, informatica, "2027-04-05", origem="certa")
    assert "728 dias para a frente" in resposta.content.decode()


@pytest.fixture
def seculo_errado(ept):
    """A abertura com o século digitado errado, fora da janela que as datas novas aceitam."""
    EventoCronograma.objects.filter(cronograma__edital=ept, is_registration_period=True).update(
        start_at=datetime(1926, 4, 7, 9, tzinfo=ZONA)
    )
    return ept


def test_a_partida_fora_da_janela_nao_perde_o_ajuste(client, seculo_errado):
    """Achado da revisão: a data atual fora da janela zerava os ajustes, e gravava-se a conta."""
    recurso = str(linhas(seculo_errado)[4]["id"])
    for resposta in ({"origem": "certa"}, {"origem": "corrigida", "corrigida": "2025-12-01"}):
        pagina, dados = calcular(client, seculo_errado, "2027-03-01", **resposta)
        assert "mudada por você" not in pagina.content.decode()
        campo = f"termino-{recurso}"
        dados[campo] = (datetime.fromisoformat(dados[campo]) + timedelta(days=1)).date().isoformat()
        novos = client.post(url(seculo_errado), {**dados, "acao": "calcular"}).content.decode()
        assert novos.count("mudada por você") == 1 and campos(novos)[campo] == dados[campo]
    assert gravar(client, seculo_errado, dados).status_code == 302
    gravado = linhas(seculo_errado)[4]["end_at"].astimezone(ZONA).date().isoformat()
    assert gravado == dados[f"termino-{recurso}"]


def test_a_data_recusada_devolve_a_previa_com_os_ajustes(client, ept):
    """Achado da revisão: o 422 da nova data apagava a tabela inteira (SC-7953)."""
    _, dados = calcular(client, ept, "2027-03-01")
    campo = f"termino-{linhas(ept)[4]['id']}"
    dados[campo] = "2027-04-22"
    for acao in ("calcular", "gravar", "recalcular"):
        resposta = client.post(url(ept), {**dados, "para": "1027-03-01", "acao": acao})
        corpo = resposta.content.decode()
        assert resposta.status_code == 422 and "entre 2000 e 2100" in corpo
        assert campos(corpo)[campo] == "2027-04-22" and "mudada por você" in corpo


def test_o_evento_longe_demais_se_diz_e_nao_derruba_a_pagina(client, ept):
    """Achado da revisão: 31/12/9999, que o Cronograma aceita, dava erro 500."""
    ultimo = linhas(ept)[12]
    EventoCronograma.objects.filter(pk=ultimo["id"]).update(
        start_at=datetime(9999, 12, 30, 9, tzinfo=ZONA)
    )
    antes = retrato()
    resposta, _ = calcular(client, ept, "2027-03-01")
    corpo = resposta.content.decode()
    assert resposta.status_code == 422
    assert "«Início do curso» está em 30/12/9999" in corpo and "Nova data</th>" not in corpo
    assert diferencas(antes, retrato()) == ({}, set(), set())


# ---- concorrência, porta e saída ----------------------------------------------------------------


def _outra_pessoa_muda_um_evento(ept, posicao, dias):
    from processo_seletivo.editais.application.draft import replace_draft
    from processo_seletivo.interface import forms

    edital = Edital.objects.get(pk=ept.pk)
    eventos = forms.eventos_persistidos(edital)
    eventos[posicao]["startAt"] += timedelta(days=dias)
    replace_draft(
        actor=ator_institucional("bruno", "edital:elaborar"),
        edital_id=edital.pk,
        expected_revision=edital.revision,
        profiles=forms.perfis_persistidos(edital),
        schedule=eventos,
        stages=forms.etapas_persistidas(edital),
        sections=forms.secoes_persistidas(edital),
        document_requirements=forms.documentos_persistidos(edital),
        correlation_id="outra-pessoa",
    )


def test_o_rascunho_mudado_no_meio_recusa_e_mantem_so_os_ajustes(client, ept):
    _, dados = calcular(client, ept, "2027-03-01")
    recurso, aulas = str(linhas(ept)[4]["id"]), str(linhas(ept)[12]["id"])
    dados[f"termino-{recurso}"] = "2027-04-22"
    _outra_pessoa_muda_um_evento(ept, 12, 7)
    antes = retrato()
    resposta = gravar(client, ept, dados)
    corpo = resposta.content.decode()
    assert resposta.status_code == 409 and "O rascunho mudou enquanto você conferia" in corpo
    assert diferencas(antes, retrato()) == ({}, set(), set())
    novos = campos(corpo)
    assert novos[f"termino-{recurso}"] == "2027-04-22", "o ajuste fica"
    assert novos[f"inicio-{aulas}"] == "2027-06-01", "a mudança do colega entra na conta"
    assert corpo.count("mudada por você") == 1
    assert gravar(client, ept, novos).status_code == 302


def test_a_corrida_dentro_da_gravacao_tambem_volta(client, ept, monkeypatch):
    from processo_seletivo.interface import views
    from processo_seletivo.shared.api.problems import DomainError

    def recusar(*args, **kwargs):
        raise DomainError("stale_revision", "A revisão informada está obsoleta.", 412)

    _, dados = calcular(client, ept, "2027-03-01")
    antes = retrato()
    monkeypatch.setattr(views, "_gravar_etapa", recusar)
    resposta = gravar(client, ept, dados)
    assert resposta.status_code == 409
    assert "O rascunho mudou enquanto você conferia" in resposta.content.decode()
    assert diferencas(antes, retrato()) == ({}, set(), set())


def test_sem_o_registro_a_gravacao_se_desfaz(client, ept, monkeypatch):
    from processo_seletivo.interface import reprogramacao

    _, dados = calcular(client, ept, "2027-03-01")
    antes = retrato()

    def falhar(**kwargs):
        raise RuntimeError("a trilha não gravou")

    monkeypatch.setattr(reprogramacao, "record_event", falhar)
    with pytest.raises(RuntimeError):
        gravar(client, ept, dados)
    mudou, novas, perdidas = diferencas(antes, retrato())
    # A página de erro registra a tentativa no apoio (235); do Edital, nada ficou.
    assert (mudou, perdidas) == ({}, set())
    assert {rotulo for rotulo, _ in novas} <= {"apoio.TentativaNaoConcluida"}


def test_o_segundo_clique_nao_grava_de_novo(client, ept):
    _, dados = calcular(client, ept, "2027-03-01")
    assert gravar(client, ept, dados).status_code == 302
    antes = retrato()
    assert gravar(client, ept, dados).status_code == 409
    assert diferencas(antes, retrato()) == ({}, set(), set())


@pytest.mark.parametrize(
    "situacao", [s for s in Edital.Status.values if s != Edital.Status.EM_ELABORACAO]
)
def test_fora_da_elaboracao_a_tela_nao_existe(client, ept, situacao):
    """SC-7954: nem ver, nem gravar com uma prévia que já estava aberta."""
    _, dados = calcular(client, ept, "2027-03-01")
    Edital.objects.filter(pk=ept.pk).update(status=situacao)
    antes = retrato()
    assert client.get(url(ept)).status_code == 404
    assert gravar(client, ept, dados).status_code == 404
    assert diferencas(antes, retrato()) == ({}, set(), set())


@pytest.mark.parametrize("papel", ["homologador", "gestor", "auditor", "publicador"])
def test_quem_nao_elabora_nao_reprograma(client, ept, papel):
    _, dados = calcular(client, ept, "2027-03-01")
    identificar(client, "outra.pessoa", [papel])
    assert client.get(url(ept)).status_code in (403, 404)
    assert gravar(client, ept, dados).status_code in (403, 404)
    assert abertura(ept).year == 2025


def test_outra_unidade_e_quem_nao_entrou(client, ept):
    identificar(client, "ana.elaboradora", ["elaborador"], escopo="outra-unidade")
    assert client.get(url(ept)).status_code == 404
    client.logout()
    client.cookies.clear()
    assert client.get(url(ept)).status_code == 302


def test_o_cronograma_vazio_nao_oferece_e_a_rota_volta(client, edital_vazio):
    entrar(client)
    cronograma = reverse("interface:compor-etapa", args=[edital_vazio.id, "cronograma"])
    assert url(edital_vazio) not in client.get(cronograma).content.decode()
    assert client.get(url(edital_vazio)).url == cronograma


# ---- a importação -------------------------------------------------------------------------------


def _conferida(client, edital, numero="154-2025"):
    from tests.importacao.conftest import decisoes_completas

    dados = extracao(numero)
    return enviar(client, edital, dados, **decisoes_completas(dados))


def test_a_importacao_pergunta_e_manter_e_o_de_sempre(client, edital_vazio):
    """Quem ignora a pergunta importa como antes: "manter" vem marcado, e o destino é o mesmo."""
    entrar(client)
    conferida = _conferida(client, edital_vazio)
    corpo = conferida.content.decode()
    assert "de 01/12/2025 a 24/02/2026" in corpo and "O período de inscrições já terminou" in corpo
    assert re.search(r'value="manter" checked', corpo)
    resposta = confirmar(client, edital_vazio, conferida)
    assert resposta.url.endswith("/compor/identificacao?salvo=importacao")
    assert abertura(edital_vazio).year == 2025


def test_a_importacao_leva_a_reprogramacao_com_o_mesmo_rascunho(client, criador):  # noqa: F811
    entrar(client)
    editais = [novo_edital(criador) for _ in range(2)]
    respostas = [
        confirmar(client, edital, _conferida(client, edital), datas=escolha)
        for edital, escolha in zip(editais, ("manter", "reprogramar"), strict=True)
    ]
    assert respostas[1].url == url(editais[1])
    assert client.get(respostas[1].url).status_code == 200
    cronogramas = [
        [(e["description"], e["start_at"], e["end_at"]) for e in linhas(edital)]
        for edital in editais
    ]
    assert cronogramas[0] == cronogramas[1]


# ---- depois da reprogramação, o caminho de sempre -----------------------------------------------


def test_o_edital_reprogramado_segue_ate_a_publicacao(client, edital, api_client):
    """Submissão, homologação e publicação sobre as datas novas, sem nada de especial."""
    from tests.fixtures.publicacao import levar_a_publicacao

    gravadas = {}

    def reprogramar(rascunho):
        entrar(client)
        atual = Edital.objects.get(pk=rascunho.pk)
        antes = linhas(atual)
        _reprogramar_e_comparar(client, atual, dias=14)
        gravadas["antes"], gravadas["depois"] = antes, linhas(atual)

    levar_a_publicacao(api_client, edital, antes_de_submeter=reprogramar)
    publicado = Edital.objects.get(pk=edital.pk)
    assert publicado.status == Edital.Status.PUBLICADO
    versao = publicado.versoes_consolidadas.get()
    instantes = [datetime.fromisoformat(e["startAt"]) for e in versao.content["schedule"]]
    assert instantes == [e["start_at"] for e in gravadas["depois"]]
    assert instantes != [e["start_at"] for e in gravadas["antes"]]
    # Publicado, a tela deixa de existir para ele, e nada nele muda.
    antes = retrato()
    assert client.get(url(publicado)).status_code == 404
    assert gravar(client, publicado, {"para": "2028-01-10"}).status_code == 404
    assert diferencas(antes, retrato()) == ({}, set(), set())
