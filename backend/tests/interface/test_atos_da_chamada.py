"""Os atos que a comissão pratica sobre uma convocação, por papel e por estado (216, SC-5906).

**Fotografados no cartão antes de ele virar página.** `FOTOGRAFIA` foi tirada da tela da convocação
em 23/12/2026, na `main` em `c092aff5`: a página da pessoa oferece os mesmos formulários, com os
mesmos campos obrigatórios e o mesmo botão — nada a mais, nada a menos.
"""

import re
from datetime import timedelta
from html import unescape
from types import SimpleNamespace
from unittest import mock

import pytest
from django.urls import Resolver404, resolve, reverse
from django.utils import timezone

from processo_seletivo.comissoes.models import MembroComissao
from processo_seletivo.convocacao.domain import nomes
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures.corte import MARCO, regra
from tests.interface.conftest import identificar

pytestmark = pytest.mark.django_db(transaction=True)

ESTADOS = (
    "nao_comunicada",
    "em_curso",
    "em_curso_a_conferir",
    "em_curso_pronta",
    "vencida_sem_envio",
    "vencida_incompleta",
    "decidida",
)
PAPEIS = ("gestor", "alocada", "auditor")


def montar(estado, gestor, api_client, manager_headers, process_payload):
    cenario = d.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=d.documentos_do_aluno()[:3],
        prefixo=f"216-{estado}"[:20],
        geral=2,
        cut=regra(surplusCount=1),
    )
    edital = cenario[0]
    pessoa, convocacao = d.convocar_primeira(
        cenario, gestor, vencimento=timezone.now() + timedelta(days=5)
    )
    if estado != "nao_comunicada":
        d.comunicar(edital, gestor, convocacao)
    if estado in ("em_curso_a_conferir", "vencida_incompleta"):
        d.apresentar(pessoa, convocacao, d.CERTIDAO)
    if estado == "vencida_incompleta":
        d.conferir(gestor, convocacao, d.CERTIDAO, "CONFORME", chave="216-conf")
    if estado == "em_curso_pronta":
        for n, requisito in enumerate((d.CERTIDAO, d.HISTORICO)):
            d.apresentar(pessoa, convocacao, requisito)
            d.conferir(gestor, convocacao, requisito, "CONFORME", chave=f"216-conf-{n}")
    if estado == "decidida":
        d.desfechar(edital, gestor, convocacao, nomes.INDEFERIMENTO, "216-desfecho")
    return SimpleNamespace(edital=edital, pessoa=pessoa, convocacao=convocacao)


def entrar(client, papel, gestor, cenario):
    if papel == "alocada":
        from processo_seletivo.comissoes.application.alocacao import alocar_a_conferencia

        membro = MembroComissao.objects.get(
            processo_id=cenario.edital.processo_id, identity_subject="joao"
        )
        alocar_a_conferencia(
            actor=gestor,
            processo_id=cenario.edital.processo_id,
            membro_id=membro.id,
            edital_id=cenario.edital.id,
            perfil_id=cenario.convocacao.perfil_id,
            idempotency_key="216-aloca",
            correlation_id="teste-216",
        )
        identificar(client, "joao", [])
    else:
        identificar(client, "carlos" if papel == "gestor" else "alba", [papel])


def trecho_da_pessoa(client, cenario):
    url = reverse(
        "interface:convocacao-da-pessoa", args=[cenario.edital.id, MARCO, cenario.convocacao.id]
    )
    pagina = client.get(url).content.decode()
    return pagina.split(f'id="convocacao-{cenario.convocacao.id}"')[1].split("</article>")[0]


def atos(trecho):
    """`{(rota, espécie fixa, campos obrigatórios, botão)}` dos formulários, e os links de ação."""
    saida = set()
    for acao, corpo in re.findall(
        r'<form method="post" action="([^"]*)"(.*?)</form>', trecho, re.S
    ):
        try:
            rota = resolve(unescape(acao).split("?")[0]).url_name
        except Resolver404:  # pragma: no cover - a falha mostra o endereço
            rota = acao
        fixa = re.search(r'type="hidden" name="especie" value="([^"]+)"', corpo)
        obrigatorios = sorted(
            re.search(r'name="([^"]+)"', campo)[1]
            for campo in re.findall(r"<(?:input|select|textarea)[^>]*\brequired\b[^>]*>", corpo)
        )
        botoes = [
            # O ano do protocolo é o do dia em que a suíte roda: a fotografia não o guarda.
            re.sub(
                r"INS-\d{4}-", "INS-AAAA-", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", texto))
            ).strip()
            for texto in re.findall(r"<button(?![^>]*\bhidden\b)[^>]*>(.*?)</button>", corpo, re.S)
        ]
        saida.add((rota, fixa[1] if fixa else "", tuple(obrigatorios), tuple(botoes)))
    if re.search(r'href="[^"]*/documentos["?]', trecho):
        saida.add(("documentos-da-convocacao", "", (), ()))
    return saida


_ATESTAR = (
    "atestar",
    "",
    ("conclusao", "especie", "referencia_do_prazo"),
    ("Registrar atestado",),
)
_CORRIGIR = (
    "convocar",
    "",
    ("autoridade", "motivo"),
    ("Corrigir a convocação de INS-AAAA-0601, enviar a mensagem de novo e publicar a relação",),
)
_DESFECHAR = ("desfechar", "", ("especie", "fundamento"), ("Registrar desfecho",))
_INDEFERIR = ("desfechar", "INDEFERIMENTO", ("fundamento",), ("Registrar indeferimento",))
_ENVIAR = ("comunicar-convocacao", "", (), ("Enviar a mensagem de convocação",))
_REENVIAR = ("comunicar-convocacao", "", (), ("Enviar a mensagem de convocação de novo",))
_DOCUMENTOS = ("documentos-da-convocacao", "", (), ())
_EM_ABERTO = {_ATESTAR, _CORRIGIR, _DESFECHAR, _REENVIAR, _DOCUMENTOS}

FOTOGRAFIA = {
    ("nao_comunicada", "gestor"): {_ATESTAR, _CORRIGIR, _DESFECHAR, _ENVIAR, _DOCUMENTOS},
    ("em_curso", "gestor"): _EM_ABERTO,
    ("em_curso_a_conferir", "gestor"): _EM_ABERTO,
    ("em_curso_pronta", "gestor"): _EM_ABERTO,
    ("vencida_sem_envio", "gestor"): _EM_ABERTO,
    ("vencida_incompleta", "gestor"): _EM_ABERTO | {_INDEFERIR},
    ("decidida", "gestor"): {_DOCUMENTOS},
    # A alocada à conferência só confere, e a auditoria só lê (115, FR-3595, FR-3598).
    **{(estado, "alocada"): {_DOCUMENTOS} for estado in ESTADOS},
    **{(estado, "auditor"): set() for estado in ESTADOS},
}


@pytest.mark.parametrize("papel", PAPEIS)
@pytest.mark.parametrize("estado", ESTADOS)
def test_os_atos_sao_os_da_fotografia(
    client,
    seletor_ligado,
    gestor,
    api_client,
    manager_headers,
    process_payload,
    raiz_de_arquivos,
    estado,
    papel,
):
    cenario = montar(estado, gestor, api_client, manager_headers, process_payload)
    entrar(client, papel, gestor, cenario)
    agora = timezone.now() + timedelta(days=9 if estado.startswith("vencida") else 0)

    with mock.patch("django.utils.timezone.now", return_value=agora):
        achados = atos(trecho_da_pessoa(client, cenario))

    assert achados == FOTOGRAFIA[(estado, papel)]
