"""A escolha do grupo na tela da inscrição, e a linha "Grupo" depois (204, T032; UX-2501)."""

import re

import pytest
from django.urls import reverse

from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.portal.views import _dados_do_comprovante
from tests.fixtures.candidato import MARIA, MODALIDADE_AC, MODALIDADE_PPP, TELEFONE, identificar
from tests.fixtures.grupos import GRUPO_1, GRUPO_2, GRUPOS, publicar_selecao_com_grupos
from tests.fixtures.residencia import abrir, com_documentos
from tests.fixtures.selecao import DOCUMENTO_DA_MODALIDADE

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

PERGUNTA = "Em qual grupo você concorre?"
RECUSA = "Escolha em qual grupo você concorre."


@pytest.fixture
def titular(client):
    identificar(client, MARIA)
    return client


@pytest.fixture
def inscricao(titular, raiz_de_arquivos, api_client, manager_headers, process_payload):
    return abrir(publicar_selecao_com_grupos(api_client, manager_headers, process_payload))


def _tela(client, inscricao, rota="portal:inscricao"):
    return client.get(reverse(rota, args=[inscricao.id])).content.decode()


def _gravar(client, inscricao, **campos):
    dados = {"telefone": TELEFONE, "modalidade": MODALIDADE_AC, **campos}
    return client.post(reverse("portal:inscricao", args=[inscricao.id]), dados)


def _marcados(corpo):
    return re.findall(r'name="grupo" value="([^"]+)" required checked', corpo)


def test_os_grupos_aparecem_com_nome_e_definicao_antes_da_modalidade(titular, inscricao):
    corpo = _tela(titular, inscricao)

    lugares = [corpo.index(PERGUNTA)]
    for grupo in GRUPOS:
        assert f"<strong>{grupo['name']}</strong>" in corpo
        lugares += [corpo.index(f'value="{grupo["id"]}"'), corpo.index(grupo["definition"])]
    lugares.append(corpo.index('id="modalidade"'))
    assert lugares == sorted(lugares)
    assert _marcados(corpo) == [], "nenhum grupo nasce escolhido"


def test_seguir_sem_grupo_volta_com_a_recusa_no_campo_e_o_resto_guardado(titular, inscricao):
    resposta = _gravar(titular, inscricao, modalidade=MODALIDADE_PPP)
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert f'id="grupo-recusa" role="alert">{RECUSA}' in corpo
    assert 'aria-describedby="grupo-recusa"' in corpo
    guardada = Inscricao.objects.get(pk=inscricao.pk)
    assert (guardada.telefone, str(guardada.modality_id)) == (TELEFONE, MODALIDADE_PPP)


def test_a_escolha_segue_para_a_revisao_e_volta_marcada(titular, inscricao):
    resposta = _gravar(titular, inscricao, grupo=GRUPO_2)

    assert resposta.url == reverse("portal:revisao", args=[inscricao.id])
    assert _marcados(_tela(titular, inscricao)) == [GRUPO_2]
    assert f"<dt>Grupo</dt><dd>{GRUPOS[1]['name']}</dd>" in _tela(
        titular, inscricao, "portal:revisao"
    )


def test_trocar_a_modalidade_nao_exige_o_grupo_nem_o_perde(titular, inscricao):
    """O seletor de modalidade submete a tela sozinho: quem marcou o grupo não pode perdê-lo."""
    assert _gravar(titular, inscricao, acao="guardar").status_code == 302
    assert _gravar(titular, inscricao, acao="guardar", grupo=GRUPO_1).status_code == 302
    assert _marcados(_tela(titular, inscricao)) == [GRUPO_1]


def test_a_confirmacao_do_descarte_leva_o_grupo(titular, inscricao):
    from processo_seletivo.inscricoes.application.rascunho import anexar_documento
    from tests.fixtures.candidato import pdf

    _gravar(titular, inscricao, modalidade=MODALIDADE_PPP, grupo=GRUPO_1)
    anexar_documento(
        identidade=MARIA,
        inscricao=Inscricao.objects.get(pk=inscricao.pk),
        requirement_id=DOCUMENTO_DA_MODALIDADE,
        arquivo=pdf(),
    )
    corpo = _gravar(titular, inscricao, grupo=GRUPO_2).content.decode()

    assert "descarta documentos" in corpo
    assert f'<input type="hidden" name="grupo" value="{GRUPO_2}">' in corpo


def test_a_revisao_diz_que_falta_o_grupo_e_leva_ate_ele(titular, inscricao):
    com_documentos(inscricao)
    corpo = _tela(titular, inscricao, "portal:revisao")

    assert "Falta escolher em qual grupo você concorre." in corpo
    assert f"{reverse('portal:inscricao', args=[inscricao.id])}#grupo" in corpo


def test_o_comprovante_e_a_conferencia_mostram_o_grupo(titular, inscricao):
    com_documentos(inscricao)
    _gravar(titular, inscricao, grupo=GRUPO_1)
    resposta = titular.post(
        reverse("portal:revisao", args=[inscricao.id]), {"veracidade": "1", "ciencia": "1"}
    )
    assert resposta.status_code == 302, resposta.content.decode()

    linha = f"<dt>Grupo</dt><dd>{GRUPOS[0]['name']}</dd>"
    assert linha in _tela(titular, inscricao, "portal:comprovante")
    assert linha in _tela(titular, inscricao)
    baixado = titular.get(reverse("portal:comprovante-pdf", args=[inscricao.id]))
    from tests.unit.publicacoes.test_pdf import texto_de

    assert GRUPOS[0]["name"] in texto_de(baixado.content)


def test_sem_grupos_a_tela_e_o_comprovante_sao_os_de_antes(titular, inscricao_de_maria, rf):
    """FR-10823 e SC-4602: a linha ausente é o que mantém o resumo do comprovante."""
    corpo = _tela(titular, inscricao_de_maria)
    assert PERGUNTA not in corpo and 'name="grupo"' not in corpo

    from processo_seletivo.publicacoes.application import selectors

    versao = selectors.selecao_publica(edital_id=inscricao_de_maria.edital_id)
    dados = _dados_do_comprovante(
        rf.get("/"), com_documentos(inscricao_de_maria), versao.content, versao
    )
    assert "Grupo" not in dict(dados["campos"])
