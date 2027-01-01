"""A pergunta sobre onde a pessoa mora, na tela (205, US2 e US3; contrato de telas, 2 a 4)."""

import re

import pytest
from django.urls import reverse

from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.portal.views import RECUSA_DO_TELEFONE_INVALIDO
from tests.fixtures.candidato import MARIA, MODALIDADE_PPP, PERFIL_TECNICO, identificar
from tests.fixtures.residencia import (
    SERRA,
    abrir,
    com_documentos,
    lugar,
    publicar_perguntando,
    responder,
)
from tests.fixtures.selecao import DOCUMENTO_DA_MODALIDADE

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

FINALIDADE = "Ajuda o Ifes a conhecer de onde vêm os inscritos. Não interfere na classificação."
ORIGEM = "Preenchemos com o que você informou antes. Mude se for o caso."


@pytest.fixture
def selecao_que_pergunta(raiz_de_arquivos, api_client, manager_headers, process_payload):
    return publicar_perguntando(api_client, manager_headers, process_payload)


@pytest.fixture
def inscricao(selecao_que_pergunta):
    return abrir(selecao_que_pergunta)


@pytest.fixture
def titular(client):
    identificar(client, MARIA)
    return client


def _tela(client, inscricao, rota="portal:inscricao", **consulta):
    return client.get(reverse(rota, args=[inscricao.id]), consulta).content.decode()


def _enviar(client, inscricao, **campos):
    dados = {"telefone": "", "modalidade": str(inscricao.modality_id or ""), **campos}
    return client.post(reverse("portal:inscricao", args=[inscricao.id]), dados)


def _selecionada(corpo, campo):
    lista = re.search(rf'<select id="{campo}".*?</select>', corpo, re.S).group(0)
    return re.findall(r'<option value="([^"]*)" selected', lista)


def _municipio(corpo):
    return re.search(r'name="residencia-municipio" value="([^"]*)"', corpo).group(1)


def test_a_finalidade_vem_antes_dos_dois_campos(titular, inscricao):
    corpo = _tela(titular, inscricao)

    posicoes = [
        corpo.index(texto)
        for texto in (
            'id="telefone"',
            FINALIDADE,
            "Em qual estado você reside?",
            'name="residencia-estado"',
            "Em qual município?",
            'name="residencia-municipio"',
        )
    ]
    assert posicoes == sorted(posicoes)
    assert corpo.count('name="residencia-') == 2
    assert "Moro fora do Brasil" in corpo and "Prefiro não informar" in corpo
    assert ORIGEM not in corpo


def test_sem_a_pergunta_a_pagina_nao_muda(titular, inscricao_de_maria):
    corpo = _tela(titular, inscricao_de_maria)

    assert "residencia" not in corpo and "municipio" not in corpo and FINALIDADE not in corpo
    assert "Onde mora" not in _tela(titular, inscricao_de_maria, "portal:revisao")


def test_a_recusa_devolve_o_digitado_e_a_modalidade_escolhida(titular, inscricao):
    resposta = _enviar(
        titular,
        inscricao,
        telefone="(27) 99999-0000",
        modalidade=MODALIDADE_PPP,
        **{"residencia-estado": "ES", "residencia-municipio": "Belorizonte"},
    )
    corpo = resposta.content.decode()

    assert "Não encontramos esse município em Espírito Santo. Confira o nome ou o estado." in corpo
    assert _selecionada(corpo, "residencia-estado") == ["ES"]
    assert _municipio(corpo) == "Belorizonte"
    assert 'aria-invalid="true" aria-describedby="recusa-onde-mora"' in corpo
    assert f'name="modalidade" value="{MODALIDADE_PPP}" required checked' in corpo
    assert "(27) 99999-0000" in corpo
    inscricao.refresh_from_db()
    assert lugar(inscricao) == ("", "", "", ""), "a recusa não grava pela metade"


def test_as_duas_recusas_aparecem_juntas(titular, inscricao):
    corpo = _enviar(
        titular, inscricao, telefone="123", **{"residencia-estado": "ES"}
    ).content.decode()

    assert RECUSA_DO_TELEFONE_INVALIDO in corpo and "Informe o município." in corpo


@pytest.mark.parametrize("municipio", ["", "Vila Vela"])
def test_guardar_a_modalidade_nao_espera_o_municipio(titular, inscricao, municipio):
    """O seletor de modalidade se envia sozinho, com o município ainda pela metade."""
    resposta = _enviar(
        titular,
        inscricao,
        acao="guardar",
        modalidade=MODALIDADE_PPP,
        **{"residencia-estado": "ES", "residencia-municipio": municipio},
    )
    corpo = resposta.content.decode()
    inscricao.refresh_from_db()

    assert str(inscricao.modality_id) == MODALIDADE_PPP
    assert "Escolha guardada." in corpo
    assert reverse("portal:enviar-documento", args=[inscricao.id, DOCUMENTO_DA_MODALIDADE]) in corpo
    assert _selecionada(corpo, "residencia-estado") == ["ES"], "o que ela escrevia continua lá"
    assert _municipio(corpo) == municipio
    assert "data-recusa" not in corpo and "recusa-onde-mora" not in corpo
    assert lugar(inscricao) == ("", "", "", "")

    # Quem confere é o avanço, e ali a recusa continua.
    avanco = _enviar(
        titular,
        inscricao,
        modalidade=MODALIDADE_PPP,
        **{"residencia-estado": "ES", "residencia-municipio": municipio},
    )
    assert avanco.status_code == 200 and "data-recusa" in avanco.content.decode()


def test_guardar_a_modalidade_guarda_o_municipio_completo(titular, inscricao):
    resposta = _enviar(
        titular,
        inscricao,
        acao="guardar",
        modalidade=MODALIDADE_PPP,
        **{"residencia-estado": "ES", "residencia-municipio": "Serra"},
    )
    inscricao.refresh_from_db()

    assert resposta.status_code == 302
    assert lugar(inscricao) == ("MUNICIPIO", "Serra", "ES", "3205002")


def test_a_revisao_mostra_o_que_foi_respondido(titular, inscricao):
    com_documentos(responder(inscricao, SERRA))
    corpo = _tela(titular, inscricao, "portal:revisao")

    assert re.search(r"<dt>Onde mora</dt><dd>Serra/ES</dd>", corpo)
    assert "Enviar inscrição" in corpo


def test_sem_resposta_a_revisao_leva_ate_o_campo(titular, inscricao):
    com_documentos(inscricao)
    corpo = _tela(titular, inscricao, "portal:revisao")

    assert "Falta dizer em qual estado você reside." in corpo
    assert f"{reverse('portal:inscricao', args=[inscricao.id])}#onde-mora" in corpo
    assert "Falta enviar:" not in corpo, "os documentos estão todos lá"
    assert ">Enviar inscrição</button>" not in corpo
    assert 'id="onde-mora"' in _tela(titular, inscricao)


def test_o_descarte_leva_a_resposta_adiante(titular, inscricao):
    """Confirmar o descarte refaz o POST com os campos ocultos: o que não for junto se perde."""
    from processo_seletivo.inscricoes.application.rascunho import anexar_documento, gravar_dados
    from tests.fixtures.candidato import MODALIDADE_AC, pdf

    inscricao = gravar_dados(
        identidade=MARIA, inscricao=inscricao, dados={"modality_id": MODALIDADE_PPP}
    )
    anexar_documento(
        identidade=MARIA,
        inscricao=inscricao,
        requirement_id=DOCUMENTO_DA_MODALIDADE,
        arquivo=pdf(),
    )
    corpo = _enviar(
        titular,
        inscricao,
        modalidade=MODALIDADE_AC,
        **{"residencia-estado": "ES", "residencia-municipio": "Serra"},
    ).content.decode()

    assert "descarta documentos" in corpo
    ocultos = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', corpo))
    titular.post(reverse("portal:inscricao", args=[inscricao.id]), ocultos)
    inscricao.refresh_from_db()
    assert lugar(inscricao) == ("MUNICIPIO", "Serra", "ES", "3205002")


def test_a_segunda_inscricao_traz_a_resposta_e_diz_de_onde(titular, selecao_que_pergunta):
    responder(abrir(selecao_que_pergunta), SERRA)
    segunda = abrir(selecao_que_pergunta, perfil=PERFIL_TECNICO)

    corpo = _tela(titular, segunda)
    assert _selecionada(corpo, "residencia-estado") == ["ES"]
    assert _municipio(corpo) == "Serra"
    assert ORIGEM in corpo

    _enviar(titular, segunda, **{"residencia-estado": "ES", "residencia-municipio": "Serra"})
    assert ORIGEM not in _tela(titular, segunda), "gravada, a resposta já é dela"


def test_a_conferencia_mostra_e_o_comprovante_nao(titular, inscricao):
    from tests.fixtures.requerimento import submeter

    submeter(com_documentos(responder(inscricao, SERRA)))

    assert "Serra/ES" in _tela(titular, inscricao)
    comprovante = _tela(titular, inscricao, "portal:comprovante")
    assert "Onde mora" not in comprovante and "Serra/ES" not in comprovante


class TestComORequerimentoNaInscricao:
    """FR-10919, FR-10920: quem preenche o endereço no Requerimento não responde duas vezes."""

    @pytest.fixture
    def edital(self, raiz_de_arquivos, api_client, manager_headers, process_payload):
        return publicar_perguntando(api_client, manager_headers, process_payload, "AT_ENROLLMENT")

    def test_a_inscricao_nao_pergunta_nem_cobra(self, titular, edital):
        inscricao = com_documentos(abrir(edital))

        assert "residencia-estado" not in _tela(titular, inscricao)
        revisao = _tela(titular, inscricao, "portal:revisao")
        assert "Onde mora" not in revisao and "em qual estado" not in revisao

    def test_o_envio_nao_cobra_o_municipio_a_parte(self, titular, edital):
        from processo_seletivo.shared.api.problems import DomainError
        from tests.fixtures.requerimento import submeter

        with pytest.raises(DomainError) as recusa:
            submeter(com_documentos(abrir(edital)))

        assert recusa.value.code != "residence_required", "falta o requerimento, e só ele"

    def test_o_endereco_do_requerimento_diz_a_segunda_finalidade(self, titular, edital):
        corpo = _tela(titular, abrir(edital), "portal:requerimento", parte="contato")

        nota = "O município também ajuda o Ifes a conhecer de onde vêm os inscritos."
        assert corpo.index("Contato e endereço</h2>") < corpo.index(nota)
        assert corpo.index(nota) < corpo.index('id="municipio"')


def test_sem_a_escolha_o_requerimento_nao_ganha_finalidade(
    titular, raiz_de_arquivos, api_client, manager_headers, process_payload
):
    from tests.fixtures.requerimento import publicar_com_requerimento

    edital = publicar_com_requerimento(
        api_client, manager_headers, process_payload, "AT_ENROLLMENT"
    )
    corpo = _tela(titular, abrir(edital), "portal:requerimento", parte="contato")

    assert 'id="municipio"' in corpo
    assert "de onde vêm os inscritos" not in corpo
    assert Inscricao.objects.get().residencia_especie == ""
