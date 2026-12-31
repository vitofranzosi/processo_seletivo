"""Quantas pessoas são precisas, hoje, para um Edital chegar a público (auditoria de 30/12/2026).

Não é teste do produto: é a reprodução pedida na segunda rodada da auditoria de governança. Usa a
concessão real (`acessos.conceder`, com a recusa de autoconcessão) e os comandos reais de submeter,
homologar e publicar. Fica em `doc/auditoria-governanca-de-acessos-2026-12-30/roteiros/`; para rodar,
copie para `backend/tests/seguranca/`.
"""

import pytest
from django.utils import timezone

from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.application import acessos
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.edital import (
    actor_headers,
    com_o_recurso_respondido,
    complete_draft,
    de_antes_da_pergunta_do_atendimento,
)
from tests.fixtures.publicacao import SIGNATORY
from tests.seguranca.apoio import pessoa

pytestmark = pytest.mark.django_db(transaction=True)

# A administração institucional só nasce pelo comando de implantação; aqui ela só designa.
INSTITUCIONAL = Actor("implantacao", "institucional", frozenset({"acesso:administrar"}))


def ator(alguem):
    """O ator que a gestão resolveria: as permissões dos papéis vigentes na unidade."""
    papeis = acessos.acesso_da_pessoa(alguem).papeis_em("cefor")
    return Actor(alguem.username, "cefor", acessos.permissoes_dos_papeis(papeis))


def conceder(quem, a, *papeis):
    de = quem if isinstance(quem, Actor) else ator(quem)
    for papel in papeis:
        acessos.conceder(
            de, pessoa=a, escopo="cefor", papel=papel, motivo="Portaria nº 1/2026", now=timezone.now()
        )


def cabecalhos(alguem, chave):
    quem = ator(alguem)
    return actor_headers(quem.subject, sorted(quem.permissions), key=f"auditoria-governanca-{chave}")


def criar(api_client, alguem, payload):
    resposta = api_client.post(
        "/api/v1/admin/processos", payload, format="json", **cabecalhos(alguem, "criar-0001")
    )
    assert resposta.status_code == 201, resposta.content
    return Edital.objects.get(processo_id=resposta.json()["id"])


def ato(api_client, alguem, edital, metodo, caminho, corpo, chave):
    edital.refresh_from_db()
    return getattr(api_client, metodo)(
        f"/api/v1/admin/editais/{edital.id}/{caminho}",
        corpo,
        format="json",
        **{**cabecalhos(alguem, chave), "HTTP_IF_MATCH": f'"{edital.revision}"'},
    )


def elaborar_e_homologar(api_client, alguem, edital):
    rascunho = com_o_recurso_respondido(complete_draft())
    for metodo, caminho, corpo in (
        ("put", "rascunho", rascunho),
        ("post", "submissoes", None),
        ("post", "homologacoes", {"reason": "Conferido"}),
    ):
        resposta = ato(api_client, alguem, edital, metodo, caminho, corpo, f"{caminho}-0001")
        assert resposta.status_code < 400, resposta.content


def publicar(api_client, alguem, edital):
    return ato(
        api_client, alguem, edital, "post", "publicacoes", {"signatory": SIGNATORY}, "publicar-0001"
    )


def test_uma_pessoa_so_nao_se_da_acesso(provedor):
    """Quem administra os acessos não concede nada a si: sozinha, não chega nem a elaborar."""
    x = pessoa("x")
    conceder(INSTITUCIONAL, x, "administrador-de-acessos")

    with pytest.raises(DomainError) as recusa:
        conceder(x, x, "gestor")

    assert recusa.value.code == acessos.AUTOCONCESSAO
    assert not ator(x).can("edital:elaborar")


def test_duas_pessoas_bastam_quando_as_duas_administram_os_acessos(
    provedor, api_client, process_payload
):
    """X e Y administram os acessos e se concedem os papéis uma à outra. Ninguém mais age.

    É o acúmulo que a `107` admite: Gestor e Administrador de acessos na mesma pessoa, por
    concessões explícitas — de outra pessoa.
    """
    x, y = pessoa("x"), pessoa("y")
    conceder(INSTITUCIONAL, x, "administrador-de-acessos")
    conceder(INSTITUCIONAL, y, "administrador-de-acessos")
    conceder(x, y, "elaborador", "homologador")
    conceder(y, x, "gestor", "publicador")

    with de_antes_da_pergunta_do_atendimento(None):
        edital = criar(api_client, x, process_payload)
        elaborar_e_homologar(api_client, y, edital)
        publicado = publicar(api_client, x, edital)

    assert publicado.status_code == 201, publicado.content
    edital.refresh_from_db()
    assert edital.status == Edital.Status.PUBLICADO


def test_com_uma_administradora_que_nao_acumula_sao_tres(provedor, api_client, process_payload):
    """X só administra os acessos. Y recebe tudo e não publica sozinha; é preciso uma terceira."""
    x, y, z = pessoa("x"), pessoa("y"), pessoa("z")
    conceder(INSTITUCIONAL, x, "administrador-de-acessos")
    conceder(x, y, "gestor", "elaborador", "homologador", "publicador")

    with de_antes_da_pergunta_do_atendimento(None):
        edital = criar(api_client, y, process_payload)
        elaborar_e_homologar(api_client, y, edital)
        sozinha = publicar(api_client, y, edital)
        assert sozinha.status_code == 403, sozinha.content
        assert sozinha.json()["code"] == "segregation_of_duties"

        conceder(x, z, "publicador")
        publicado = publicar(api_client, z, edital)

    assert publicado.status_code == 201, publicado.content


def test_quem_so_homologou_publica_o_que_outra_elaborou(provedor, api_client, process_payload):
    """A segregação compara a pessoa nos três atos: duas bastam, em qualquer divisão."""
    x, y, z = pessoa("x"), pessoa("y"), pessoa("z")
    conceder(INSTITUCIONAL, x, "administrador-de-acessos")
    conceder(x, y, "gestor", "elaborador")
    conceder(x, z, "homologador", "publicador")

    with de_antes_da_pergunta_do_atendimento(None):
        edital = criar(api_client, y, process_payload)
        rascunho = com_o_recurso_respondido(complete_draft())
        assert ato(api_client, y, edital, "put", "rascunho", rascunho, "r-1").status_code < 400
        assert ato(api_client, y, edital, "post", "submissoes", None, "s-1").status_code < 400
        homologado = ato(api_client, z, edital, "post", "homologacoes", {"reason": "OK"}, "h-1")
        assert homologado.status_code < 400, homologado.content
        publicado = publicar(api_client, z, edital)

    assert publicado.status_code == 201, publicado.content
