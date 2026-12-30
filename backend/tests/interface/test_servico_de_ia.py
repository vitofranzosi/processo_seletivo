"""As páginas do serviço de IA, contra o serviço simulado (252)."""
# ruff: noqa: F811 — as fixtures vêm de outros módulos, e o pytest as pede pelo nome.

import re

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.ia.application import servico
from processo_seletivo.ia.domain import falhas
from processo_seletivo.ia.models import ChaveDoServico, EstadoDoServico
from processo_seletivo.seguranca.acessos import ADMINISTRADOR_DE_ACESSOS
from tests.fixtures.inferencia import log_do_projeto  # noqa: F401
from tests.fixtures.servico_de_ia import CHAVE, litellm  # noqa: F401
from tests.integration.ia.conftest import cofre_do_caso  # noqa: F401
from tests.interface.conftest import identificar
from tests.interface.test_habilitacao_do_assistente import (  # noqa: F401
    PAGINA,
    administradora,
    provedor,
)
from tests.seguranca.apoio import entrar, pessoa, vincular

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.usefixtures("cofre_do_caso"),
]
CONEXAO = reverse("interface:servico-de-ia-conexao")
CHAVE_NOVA = reverse("interface:servico-de-ia-chave")
LIMITES = reverse("interface:servico-de-ia-limites")


def _texto(resposta):
    return " ".join(resposta.content.decode().split())


def _conectar(cliente, simulado, chave=CHAVE):
    return cliente.post(CONEXAO, {"endereco": simulado.endereco, "chave": chave})


def _conferir(cliente, simulado, modelo="conversa-27b"):
    escolha = _conectar(cliente, simulado).url
    conferencia = cliente.post(escolha, {"modelo": modelo}).url
    for _ in range(6):
        trecho = cliente.post(f"{conferencia}/avancar", headers={"HX-Request": "true"})
        assert trecho.status_code == 200
        if "hx-trigger" not in trecho.content.decode():
            break
    return conferencia


def _configurar(cliente, simulado):
    conferencia = _conferir(cliente, simulado)
    feito = cliente.post(conferencia, {"motivo": "Conexão com o serviço do Ifes"})
    assert feito.status_code == 302
    return feito.url


def test_do_zero_ao_modelo_em_uso(administradora, litellm):
    assert "Falta conectar o GPS ao serviço de IA" in _texto(administradora.get(PAGINA))
    assert litellm.pedidos == []

    escolha = _conectar(administradora, litellm).url
    pagina = _texto(administradora.get(escolha))
    assert "Conectado." in pagina and "conversa-27b" in pagina and "32 mil tokens" in pagina
    assert "Outro modelo da chave não conversa" in pagina

    conferencia = administradora.post(escolha, {"modelo": "conversa-27b"}).url
    pagina = administradora.get(conferencia).content.decode()
    assert 'hx-trigger="load"' in pagina and "<noscript>" in pagina
    # Sem script, o mesmo botão volta à página inteira.
    assert administradora.post(f"{conferencia}/avancar").url == conferencia
    administradora.post(f"{conferencia}/avancar")
    pagina = _texto(administradora.get(conferencia))
    assert "atende aos requisitos técnicos" in pagina
    assert "O que o GPS não consegue verificar" in pagina

    sem_motivo = administradora.post(conferencia, {"motivo": " ", "confirmacao": "Fulano, 30/12"})
    assert sem_motivo.status_code == 422
    assert "Fulano, 30/12" in _texto(sem_motivo)
    assert servico.ultima() is None

    feito = administradora.post(conferencia, {"motivo": "Início", "confirmacao": "Fulano, 30/12"})
    litellm.pedidos.clear()
    pagina = _texto(administradora.get(feito.url))
    assert "Serviço de IA configurado." in pagina
    assert "o assistente está desabilitado" in pagina
    assert "Fulano, 30/12" in pagina and "Início" in pagina and "Inês Institucional" in pagina
    # Abrir a página não chama o serviço.
    assert litellm.pedidos == []


def test_cada_recusa_diz_o_que_fazer_e_a_chave_nao_volta(
    administradora,
    litellm,
    log_do_projeto,
):
    casos = [
        ({"endereco": litellm.endereco, "chave": "sk-ERRADA-252"}, "O serviço recusou a chave."),
        ({"endereco": "https://ia.exemplo.com", "chave": CHAVE}, "não é do Ifes"),
        ({"endereco": litellm.endereco, "chave": ""}, "Informe a chave de acesso"),
    ]
    for dados, frase in casos:
        resposta = administradora.post(CONEXAO, dados)
        assert resposta.status_code in (409, 422)
        pagina = _texto(resposta)
        assert frase in pagina
        assert dados["endereco"] in pagina
        if dados["chave"]:
            assert dados["chave"] not in pagina
    assert not ChaveDoServico.objects.exists()
    registro = "\n".join(log_do_projeto)
    assert CHAVE not in registro and "sk-ERRADA-252" not in registro


def test_a_chave_nao_aparece_em_pagina_nenhuma(administradora, litellm):
    _configurar(administradora, litellm)
    atual = servico.ultima()
    for endereco in (
        PAGINA,
        CONEXAO,
        CHAVE_NOVA,
        LIMITES,
        reverse("interface:servico-de-ia-modelo", args=[atual.chave_id]),
    ):
        pagina = administradora.get(endereco).content.decode()
        assert CHAVE not in pagina and atual.chave.cifrada not in pagina


def test_o_modelo_reprovado_traz_o_recado_e_nada_muda(administradora, litellm):
    litellm.obedece_ao_esquema = False
    pagina = _texto(administradora.get(_conferir(administradora, litellm)))
    assert "não pode ser usado como está" in pagina
    assert "json_schema" in pagina
    assert "Usar este modelo" not in pagina
    assert servico.ultima() is None

    administradora.post(reverse("interface:servico-de-ia-abandonar"))
    assert not ChaveDoServico.objects.filter(apagada_em__isnull=True).exists()


def test_a_falha_no_meio_para_e_continua(administradora, litellm):
    escolha = _conectar(administradora, litellm).url
    conferencia = administradora.post(escolha, {"modelo": "conversa-27b"}).url
    litellm.falha = (503, "")
    trecho = _texto(administradora.post(f"{conferencia}/avancar", headers={"HX-Request": "true"}))
    assert "A conferência parou no meio." in trecho and "Continuar a conferência" in trecho
    assert "hx-trigger" not in trecho
    litellm.falha = None
    administradora.post(f"{conferencia}/avancar")
    assert "Aprovado" in _texto(administradora.get(conferencia))


@pytest.mark.parametrize(
    ("estado", "titulo", "acao"),
    [
        ({"falha": falhas.CHAVE_RECUSADA}, "o serviço recusou a chave", CHAVE_NOVA),
        ({"falha": falhas.INDISPONIVEL}, "ficou sem resposta", None),
        (
            {"suspenso": True},
            "o modelo mudou no servidor",
            reverse("interface:servico-de-ia-conferir"),
        ),
    ],
)
def test_a_situacao_vem_antes_com_o_proximo_passo(
    administradora,
    litellm,
    estado,
    titulo,
    acao,
):
    _configurar(administradora, litellm)
    agora = timezone.now()
    EstadoDoServico.objects.update(
        falha=estado.get("falha", ""),
        falha_em=agora if "falha" in estado else None,
        suspenso_em=agora if "suspenso" in estado else None,
    )
    pagina = administradora.get(PAGINA).content.decode()
    veredito = re.search(r'<div class="veredito.*?</div>', pagina, re.S)[0]
    assert titulo in veredito
    if acao:
        assert acao in veredito


def test_a_chave_se_troca_e_os_limites_mudam_com_motivo(administradora, litellm):
    _configurar(administradora, litellm)
    recusada = administradora.post(CHAVE_NOVA, {"chave": "sk-ERRADA-252", "motivo": "Venceu"})
    assert recusada.status_code == 409
    assert "Venceu" in _texto(recusada) and "sk-ERRADA-252" not in _texto(recusada)
    trocada = administradora.post(CHAVE_NOVA, {"chave": CHAVE, "motivo": "Venceu"})
    assert "Chave substituída." in _texto(administradora.get(trocada.url))

    fora = administradora.post(LIMITES, {"espera": "500", "simultaneas": "2", "motivo": "x"})
    assert fora.status_code == 422 and "informe de 10 a 110" in _texto(fora)
    administradora.post(LIMITES, {"espera": "60", "simultaneas": "1", "motivo": "Teste"})
    assert (servico.ultima().espera, servico.ultima().simultaneas) == (60, 1)


def test_quem_nao_administra_nao_chega(client, provedor, litellm, settings):
    vincular(pessoa("bia"), "cefor", ADMINISTRADOR_DE_ACESSOS)
    entrar(client, "bia")
    enderecos = (CONEXAO, CHAVE_NOVA, LIMITES)
    assert {client.get(endereco).status_code for endereco in enderecos} == {403}
    assert _conectar(client, litellm).status_code == 403
    assert litellm.pedidos == []


def test_a_demonstracao_nao_chega(client, settings, litellm):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "ana.gestora", ["gestor"])
    assert client.get(CONEXAO).status_code == 403


def test_pagina_de_conferencia_inexistente_e_404(administradora):
    inexistente = "00000000-0000-0000-0000-000000000000"
    for rota in ("servico-de-ia-conferencia", "servico-de-ia-modelo"):
        assert (
            administradora.get(reverse(f"interface:{rota}", args=[inexistente])).status_code == 404
        )


@pytest.mark.parametrize("onde", ["listar", "gravar"])
def test_a_pagina_de_erro_da_depuracao_nao_mostra_a_chave(
    administradora, litellm, settings, monkeypatch, onde
):
    """A homologação roda com `DEBUG`: um defeito nosso não pode mostrar a chave digitada."""
    settings.DEBUG = True
    administradora.raise_request_exception = False

    def quebrar(*args, **kwargs):
        raise RuntimeError("defeito de teste")

    if onde == "listar":
        monkeypatch.setattr("processo_seletivo.ia.infrastructure.transporte.abrir", quebrar)
    else:
        monkeypatch.setattr("processo_seletivo.ia.application.configuracao.record_event", quebrar)
    resposta = _conectar(administradora, litellm)
    assert resposta.status_code == 500
    pagina = resposta.content.decode()
    assert "defeito de teste" in pagina
    assert CHAVE not in pagina
