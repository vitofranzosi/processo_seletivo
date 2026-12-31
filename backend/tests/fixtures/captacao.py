"""Seleções abertas com várias ofertas e muita gente inscrita, para a central de captação (232).

O Edital é publicado pelo caminho de sempre, e o conteúdo vigente é o que a central lê. As
inscrições são gravadas direto, em lote: o que se prova aqui é a conta, e não o caminho do
candidato.
"""

import uuid
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from processo_seletivo.captacao import televisoes
from processo_seletivo.captacao.models import Televisao
from processo_seletivo.inscricoes.domain import residencia
from processo_seletivo.inscricoes.models import CancelamentoDaInscricao, Inscricao
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from tests.fixtures.edital import identidade_do_marco, marco_minimo
from tests.fixtures.publicacao import publish_original
from tests.fixtures.snapshot import com_cadastro
from tests.fixtures.supervisao import evento_do_periodo


def oferta(nome, vagas=40, *, reserva="UNLIMITED", localidade=""):
    identidade = str(uuid.uuid4())
    perfil = {
        "id": identidade,
        "code": nome[:20],
        "name": nome,
        "locality": localidade,
        "immediateVacancies": vagas,
        "competitionModalities": [],
        "classificationMilestones": [marco_minimo(identidade_do_marco(identidade))],
        "callForm": "PUBLICATION",
    }
    return com_cadastro(perfil, reserva)


def publicar(
    api_client,
    manager_headers,
    numero,
    ofertas,
    *,
    titulo="Seleção",
    pergunta=False,
    inicio=None,
    fim=None,
):
    agora = timezone.now()
    evento = evento_do_periodo(
        int(numero) * 10,
        inicio=inicio or agora - timedelta(days=12),
        fim=fim or agora + timedelta(days=15),
    )
    edital = publish_original(
        api_client,
        {**manager_headers, "HTTP_IDEMPOTENCY_KEY": f"captacao-processo-{numero}"},
        {
            "institutionalCode": f"PS-CAPTACAO-{numero}",
            "title": titulo,
            "firstEdital": {
                "number": numero,
                "year": 2026,
                "title": titulo,
                "contactEmail": "selecao@exemplo.test",
            },
        },
        draft={"profiles": ofertas, "schedule": [evento], "stages": []},
        antes_de_submeter=lambda e: Edital.objects.filter(pk=e.pk).update(
            solicita_municipio=pergunta
        ),
    )
    edital.refresh_from_db()
    return edital


def inscrever(edital, oferta_id, quantas, *, quando=None, onde=None, status="SUBMETIDA"):
    """`onde` é `("ES", "Serra")`, `("EXTERIOR", "")` ou `("NAO_INFORMADA", "")`."""
    agora = timezone.now()
    versao = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
    enviada = status == "SUBMETIDA"
    return Inscricao.objects.bulk_create(
        Inscricao(
            identity_subject=f"cand:{uuid.uuid4().hex}",
            edital=edital,
            profile_id=oferta_id,
            nome_civil="Candidata da Central",
            cpf="529.982.247-25",
            cpf_normalizado="52998224725",
            email="central@exemplo.br",
            created_at=agora,
            status=status,
            submitted_at=(quando or agora) if enviada else None,
            declaracoes_aceitas_em=agora if enviada else None,
            versao_aceita=versao if enviada else None,
            protocolo=f"P-{uuid.uuid4().hex[:12]}" if enviada else "",
            **(residencia.ler(*onde).colunas() if onde else {}),
        )
        for _ in range(quantas)
    )


def cancelar(inscricoes, *, quando=None):
    """O ato e o estado, na ordem que o gatilho exige."""
    for inscricao in inscricoes:
        CancelamentoDaInscricao.objects.create(
            inscricao=inscricao,
            identity_subject=inscricao.identity_subject,
            cancelada_em=quando or timezone.now(),
            versao_vigente=inscricao.versao_aceita,
            motivo="NAO_INFORMADO",
            desafio_id=uuid.uuid4(),
        )
        Inscricao.objects.filter(pk=inscricao.pk).update(
            status="CANCELADA", revision=inscricao.revision + 1
        )


CHAVE = "chavedatvdeteste2345678abc"


def criar_tv(chave=CHAVE, *, nome="TV da sala", unidade="cefor", editais=(), rodizio=False):
    """A linha que a tela grava, com uma chave que o teste conhece."""
    agora = timezone.now()
    televisao = Televisao.objects.create(
        nome=nome,
        unidade=unidade,
        rodizio=rodizio,
        resumo=televisoes.resumir(chave),
        link_de=agora,
        criada_por="gestora",
        criada_em=agora,
    )
    televisao.editais.set(editais)
    return televisao


def entrar_como_televisao(client, chave=CHAVE, **campos):
    televisao = criar_tv(chave, **campos)
    resposta = client.get(reverse("interface:central-de-captacao"), {"chave": chave})
    assert resposta.status_code == 302, resposta.content
    return televisao
