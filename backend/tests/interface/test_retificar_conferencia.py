"""Conferir a Retificação, voltar ao campo e saber antes de criar que ela será recusada (123).

O que o **servidor** entrega: o cartão marcado "na proposta", a âncora de cada linha do resumo e de
cada impeditivo, e a versão-base dita pelo que ela é. A busca, o foco e a contagem são do script, e
quem os prova é `tests/navegador/test_jornada_da_retificacao.py`.
"""

import re

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.interface import retificacao as retificacao_ui
from processo_seletivo.interface import versao_base
from processo_seletivo.publicacoes.application import retificacoes
from processo_seletivo.publicacoes.models_retificacao import (
    AlteracaoNormativa,
    Retificacao,
    VersaoConsolidada,
)
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.publicacao import create_retification, publish_original, retify
from tests.fixtures.snapshot import PERFIL, rascunho_com_etapas
from tests.interface.conftest import identificar
from tests.interface.test_retificar import campos

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

VAGAS = f"/profiles/id={PERFIL['A']}/immediateVacancies"


@pytest.fixture
def edital(api_client, manager_headers, process_payload):
    return publish_original(
        api_client, manager_headers, process_payload, draft=rascunho_com_etapas(), anexos=2
    )


@pytest.fixture
def base(edital):
    return VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")


@pytest.fixture
def ana(client, seletor_ligado):
    identificar(client, "ana.elaboradora", ["elaborador"])
    return client


def conferir(cliente, edital, dados):
    resposta = cliente.post(reverse("interface:retificar", args=[edital.id]), dados)
    assert resposta.status_code == 200
    return " ".join(resposta.content.decode().split())


def ancoras(base):
    """`{caminho: âncora}` do que a tela desenha, para o teste falar em caminho."""
    grupos = retificacao_ui.campos_editaveis(base.content)
    return {g["caminho"]: f"cartao-{g['referencia']}" for g in grupos} | {
        c["caminho"]: f"c-{c['referencia']}" for g in grupos for c in g["campos"]
    }


def primeira_linha_do_quadro(base):
    perfil = base.content["profiles"][0]
    return f"/profiles/id={perfil['id']}/vacancyTable/id={perfil['vacancyTable'][0]['id']}"


def na_proposta(corpo):
    return set(re.findall(r'id="(cartao-g\d+)" data-na-proposta', corpo))


def secao(corpo, identificador):
    achada = re.search(rf"<section[^>]*{identificador}.*?</section>", corpo)
    return achada.group(0) if achada else ""


# ── A proposta ────────────────────────────────────────────────────────────────────────────────


def test_a_conferencia_marca_os_cartoes_e_cada_linha_leva_ao_campo(ana, edital, base):
    evento = f"/schedule/id={base.content['schedule'][0]['id']}"
    onde = ancoras(base)

    corpo = conferir(
        ana, edital, campos(base, **{"/title": "Outro", f"{evento}/description": "Outra"})
    )

    assert na_proposta(corpo) == {onde[""], onde[evento]}
    assert "Na proposta: 2 cartões alterados" in corpo
    resumo = secao(corpo, 'aria-labelledby="resumo-titulo"')
    assert f'href="#{onde["/title"]}"' in resumo
    assert f'href="#{onde[f"{evento}/description"]}"' in resumo
    assert "/schedule/id=" not in corpo, "o HTML não contém caminho normativo"


def test_antes_de_conferir_e_na_conferencia_recusada_nada_se_marca(ana, edital, base):
    aberta = ana.get(reverse("interface:retificar", args=[edital.id])).content.decode()
    assert "Proposta ainda não conferida" in aberta
    assert "data-na-proposta" not in aberta

    recusada = conferir(ana, edital, campos(base, **{VAGAS: "três"}))
    assert "Proposta não conferida" in recusada
    assert "data-na-proposta" not in recusada


def test_acrescentar_a_linha_do_quadro_nao_marca_o_perfil(ana, edital, base):
    modalidade = base.content["profiles"][0]["competitionModalities"][0]["id"]
    nova = {
        "novo-linha-do-quadro-0-profileId": base.content["profiles"][0]["id"],
        "novo-linha-do-quadro-0-modalityId": modalidade,
        "novo-linha-do-quadro-0-immediateVacancies": "0",
    }
    corpo = conferir(ana, edital, {**campos(base), **nova})
    assert na_proposta(corpo) == set()
    assert "Na proposta: 1 acréscimo" in corpo
    assert 'href="#novas-linhas-do-quadro"' in secao(corpo, 'aria-labelledby="resumo-titulo"')


def test_a_edicao_abre_com_o_que_o_ato_ja_contem(ana, api_client, edital, base):
    """Quem corrige a devolvida é quem mais precisa da marca, e a tela dizia "nenhum campo"."""
    anexo = f"/attachments/id={base.content['attachments'][0]['id']}"
    item = create_retification(
        api_client,
        edital,
        [
            {"targetPath": "/title", "operation": "REPLACE", "newValue": "Outro título"},
            {"targetPath": anexo, "operation": "REMOVE"},
        ],
        suffix="devolvida",
        base=base,
    )
    item = Retificacao.objects.get(pk=getattr(item, "pk", item))
    endereco = reverse("interface:retificacao-editar", args=[item.id])

    corpo = " ".join(ana.get(endereco).content.decode().split())
    assert na_proposta(corpo) == {ancoras(base)[""]}
    assert "Na proposta: 1 cartão alterado, 1 remoção já declarada" in corpo
    assert " data-edicao>" in corpo

    # E a conferência olha o ato inteiro, e não só a diferença desta tela.
    vagas = ancoras(base)[VAGAS].removeprefix("c-")
    enviados = {"base": str(base.id), "revisao": str(item.revision), f"campo:{vagas}": "9"}
    corpo = " ".join(ana.post(endereco, enviados).content.decode().split())
    assert "O que impede gravar esta Retificação" in corpo
    assert "Na proposta: 2 cartões alterados, 1 remoção já declarada" in corpo
    assert '<th scope="col">No rascunho</th>' in corpo


# ── Os impeditivos ────────────────────────────────────────────────────────────────────────────


def test_o_quadro_que_nao_fecha_aparece_na_conferencia_com_a_frase_da_criacao(ana, edital, base):
    dados = campos(base, **{VAGAS: "9"})

    conferido = conferir(ana, edital, dados)

    impeditivos = secao(conferido, 'id="impeditivos"')
    linha = primeira_linha_do_quadro(base)
    assert f'href="#{ancoras(base)[linha]}"' in impeditivos
    assert conferido.index('id="impeditivos"') < conferido.index('id="resumo-titulo"')
    assert 'name="confirmar" value="1"' in conferido, "criar continua oferecido (D-004)"
    assert not Retificacao.objects.exists() and not AlteracaoNormativa.objects.exists()

    criado = conferir(ana, edital, {**dados, "justificativa": "Mais vagas", "confirmar": "1"})
    frases = re.findall(r"<li>(.*?)(?: <a |</li>)", impeditivos)
    assert f"possui erros impeditivos: {'; '.join(frases)}" in criado
    assert secao(criado, 'id="impeditivos"') == impeditivos
    assert not Retificacao.objects.exists()

    corrigido = conferir(
        ana, edital, campos(base, **{VAGAS: "9", f"{linha}/immediateVacancies": "9"})
    )
    assert 'id="impeditivos"' not in corrigido


def test_o_impeditivo_da_linha_nova_leva_a_ela(ana, edital, base):
    novo = {"novo-evento-0-type": "Resultado", "novo-evento-0-description": "Sem data"}
    corpo = conferir(ana, edital, {**campos(base), **novo})
    assert 'href="#novos-eventos"' in secao(corpo, 'id="impeditivos"')


def test_a_recusa_diz_o_item_e_o_campo_e_nunca_o_caminho(ana, edital, base):
    """225: a tela mostrava "…em /schedule/id=…/startAt", também do Evento que o ato acrescenta."""
    novo = {"novo-evento-0-type": "Resultado", "novo-evento-0-description": "Sem data"}
    dados = {**campos(base), **novo}

    conferido = secao(conferir(ana, edital, dados), 'id="impeditivos"')
    criado = conferir(ana, edital, {**dados, "justificativa": "x", "confirmar": "1"})

    for corpo in (conferido, criado):
        assert "— Resultado», campo «Início»" in corpo
        assert "em /schedule/" not in corpo


def test_criar_confere_de_novo_o_que_a_conferencia_nao_viu(ana, edital, base, monkeypatch):
    dados = campos(base, **{"/title": "Outro título"})
    assert 'id="impeditivos"' not in conferir(ana, edital, dados)

    def surgiu_no_intervalo(*_args):
        raise DomainError("etapa_com_resultado", "Um Resultado foi registrado agora.", 409)

    monkeypatch.setattr(
        retificacoes, "_recusar_corte_sobre_etapa_com_resultado", surgiu_no_intervalo
    )
    corpo = conferir(ana, edital, {**dados, "justificativa": "x", "confirmar": "1"})
    assert "Um Resultado foi registrado agora." in corpo
    assert not Retificacao.objects.exists()

    # E a recusa de uma guarda também se diz na conferência, com a frase dela.
    corpo = conferir(ana, edital, dados)
    assert "Um Resultado foi registrado agora." in secao(corpo, 'id="impeditivos"')


def test_a_ancora_de_um_caminho(base):
    grupos = retificacao_ui.campos_editaveis(base.content)
    onde = ancoras(base)
    perfil = VAGAS.rpartition("/")[0]

    def ancora(caminho):
        return retificacao_ui.ancora_do_caminho(grupos, caminho)

    assert ancora(VAGAS) == onde[VAGAS]
    assert ancora(perfil) == onde[perfil], "o Perfil, e não a primeira linha dentro dele"
    assert ancora(f"{perfil}/vacancyTable") == onde[primeira_linha_do_quadro(base)]
    assert ancora(f"{perfil}/campo-que-a-tela-nao-tem") == onde[perfil]
    assert ancora(f"{perfil}/competitionModalities/id=nova/name") == "novas-modalidades"
    assert ancora("/profiles/id=novo/vacancyTable") == "novos-perfis"
    segundo = f"/schedule/id={base.content['schedule'][1]['id']}"
    assert ancora("/schedule/1/campo") == onde[segundo], "o achado que nomeia pela posição"
    assert ancora("/schedule/99/campo") is None
    assert ancora("/campoDaRaiz") == onde[""]
    assert ancora("/priorityGroups") is None, "a coleção sem linha não leva à Identificação"


# ── A versão-base ─────────────────────────────────────────────────────────────────────────────


def _titulo(valor):
    return [{"targetPath": "/title", "operation": "REPLACE", "newValue": valor}]


def test_a_base_diz_o_que_incorpora_e_quando_vale(ana, api_client, edital, base):
    hoje = timezone.localdate().strftime("%d/%m/%Y")
    em_quinze_dias = timezone.localtime() + timezone.timedelta(days=15)
    retify(api_client, edital, _titulo("Segundo"), suffix="n2")
    retify(
        api_client,
        edital,
        _titulo("Terceiro"),
        effective_at=em_quinze_dias.isoformat(),
        suffix="n3",
    )
    futura = VersaoConsolidada.objects.filter(edital=edital).latest("valid_from")
    item = create_retification(api_client, edital, _titulo("Quarto"), suffix="n4", base=futura)
    item = Retificacao.objects.get(pk=getattr(item, "pk", item))
    incorpora = f"a Publicação original de {hoje} com as Retificações nº 2 ({hoje}) e nº 3 ({hoje})"
    ainda_nao = (
        "<strong>ainda não vigora</strong>: passa a vigorar em "
        f"{em_quinze_dias.strftime('%d/%m/%Y %H:%M')}"
    )

    tela = " ".join(
        ana.get(reverse("interface:retificar", args=[edital.id])).content.decode().split()
    )
    assert incorpora in tela
    assert em_quinze_dias.strftime("%d/%m/%Y") in tela

    identificar(ana, "carla", ["elaborador", "homologador", "publicador"])
    enderecos = [reverse("interface:retificacao-detalhe", args=[item.id])] + [
        reverse("interface:retificacao-ato", args=[item.id, ato])
        for ato in ("homologar", "devolver", "publicar")
    ]
    for endereco in enderecos:
        corpo = " ".join(ana.get(endereco).content.decode().split())
        assert f"{incorpora}, que {ainda_nao}" in corpo, endereco

    # A original, que a nº 2 sucedeu.
    sucedida = versao_base.descrever(base)
    assert not sucedida["vigora"] and not sucedida["futura"]
    assert not sucedida["retificacoes"]
