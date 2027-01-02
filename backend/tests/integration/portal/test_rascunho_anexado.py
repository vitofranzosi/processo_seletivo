"""No rascunho, o arquivo está anexado, e a inscrição ainda não foi enviada (211, US5).

A auditoria de 23/12/2026 leu, no rascunho completo, "Todos os 5 documentos obrigatórios foram
enviados", em verde — e, depois do prazo, a mesma frase ao lado de "Esta inscrição não foi enviada".
Quem lê a primeira fecha a página e perde o prazo. Casos RT-54 a RT-57; o RT-58 é o dos testes de
`inscricao_enviada` e da convocação, onde "enviado" continua certo.
"""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from tests.fixtures.candidato import MARIA, MODALIDADE_AC, identificar, pdf
from tests.fixtures.publicacao import encerrar_inscricoes
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

AINDA_NAO = "Inscrição ainda não enviada"


def _limpo(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def _principal(client, nome, inscricao):
    pagina = client.get(reverse(nome, args=[inscricao.id])).content.decode()
    return pagina.split("<main", 1)[1]


def _documentos(corpo):
    return corpo.split('id="documentos"')[1].split("</section>")[0]


def _resumo(corpo):
    return corpo.split('id="resumo-documentos"')[1].split("</p>")[0]


def _anexar(client, inscricao, requisito):
    return client.post(
        reverse("portal:enviar-documento", args=[inscricao.id, requisito]), {"arquivo": pdf()}
    ).content.decode()


def _nenhum_arquivo_enviado(corpo):
    texto = _limpo(corpo).lower()
    for proibida in ("foi enviado", "foram enviados", "obrigatórios enviados", "enviado em"):
        assert proibida not in texto, proibida


def test_zero_alguns_e_todos_anexados_dizem_que_a_inscricao_nao_foi_enviada(
    client, inscricao_de_maria
):
    """RT-54, RT-55: na página e no fragmento que o htmx troca."""
    identificar(client, MARIA)
    for requisito, resumo, contagem in (
        (
            None,
            "Faltam 2 documentos",
            "0 de 2 obrigatórios anexados",
        ),
        (
            DOCUMENTO_DE_TODOS,
            "Falta 1 documento",
            "1 de 2 obrigatórios anexados",
        ),
        (
            DOCUMENTO_DO_PERFIL,
            "Documentos completos.",
            "2 de 2 obrigatórios anexados",
        ),
    ):
        corpos = [_anexar(client, inscricao_de_maria, requisito)] if requisito else []
        corpos.append(_principal(client, "portal:inscricao", inscricao_de_maria))
        for corpo in corpos:
            lido = _limpo(_resumo(corpo))
            assert resumo in lido and AINDA_NAO in lido
            assert contagem in _limpo(_documentos(corpo))
            _nenhum_arquivo_enviado(_resumo(corpo) + _documentos(corpo))
            assert ">Anexar</button>" in corpo and ">Enviar</button>" not in corpo

    assert "Anexado em" in _limpo(_documentos(corpo))
    assert "O envio é na próxima tela." not in _limpo(corpo), "falta escolher como concorrer"
    type(inscricao_de_maria).objects.update(modality_id=MODALIDADE_AC)
    corpo = _principal(client, "portal:inscricao", inscricao_de_maria)
    assert "O envio é na próxima tela." in _limpo(corpo)


def test_depois_do_prazo_nada_tem_marca_de_concluido(
    client, inscricao_de_maria, selecao, api_client
):
    """RT-56, FR-11562."""
    identificar(client, MARIA)
    for requisito in (DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL):
        _anexar(client, inscricao_de_maria, requisito)
    encerrar_inscricoes(api_client, selecao, timezone.now() - timedelta(hours=1))

    for nome in ("portal:inscricao", "portal:revisao"):
        corpo = _principal(client, nome, inscricao_de_maria)
        assert "Esta inscrição não foi enviada" in _limpo(corpo)
        assert 'class="requisito completo"' not in corpo
        _nenhum_arquivo_enviado(corpo.replace("não foi enviada", ""))
    corpo = _principal(client, "portal:inscricao", inscricao_de_maria)
    assert "✓" not in _resumo(corpo) + _documentos(corpo)
    assert "Inscrição não enviada" in _resumo(corpo)
    assert AINDA_NAO not in corpo, "ainda prometeria que dá tempo"


def test_a_revisao_diz_o_que_falta_anexar(client, inscricao_de_maria):
    """RT-57."""
    identificar(client, MARIA)
    corpo = _limpo(_principal(client, "portal:revisao", inscricao_de_maria))
    assert corpo.count("Ainda não anexado.") == 2
    assert "Ainda não enviado." not in corpo
