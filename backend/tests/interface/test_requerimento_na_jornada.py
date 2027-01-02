"""O Requerimento dentro da jornada: para onde cada ato leva, e o que a pessoa lê ao chegar (189).

**A lacuna que estes casos fecham.** Os 431 testes da `029` afirmavam o que foi gravado e nunca
para onde a pessoa foi levada — e por isso o beco da auditoria passou por todos eles. Aqui cada ato
tem o destino afirmado pelo `Location` (FR-9131), e cada estado o caminho de volta (SC-3155).

Sem JavaScript: o cliente HTTP não roda script, e todo caminho de continuidade é link ou formulário.
"""

import re
from datetime import timedelta
from unittest import mock

import pytest
from django.contrib.sessions.models import Session
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.requerimentos.application import exigencia, preencher
from processo_seletivo.requerimentos.domain import nomes
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.requerimento import (
    pronta_para_enviar,
    submeter,
    sucessor_em_rascunho_legado,
)
from tests.interface.test_portal_requerimento import entrar_como

pytestmark = pytest.mark.django_db(transaction=True)


def endereco(inscricao):
    return reverse("portal:requerimento", args=[inscricao.id])


def da_inscricao(inscricao):
    return reverse("portal:inscricao", args=[inscricao.id])


def da_convocacao(inscricao):
    return reverse("portal:convocacao", args=[inscricao.id])


def declaracao(inscricao):
    versao = preencher._conteudo(inscricao)
    return {
        "versao_exibida": str(versao.id),
        "declaracao_exibida": preencher.declaracao_publicada(versao.content),
    }


def corpo(client, url):
    resposta = client.get(url)
    assert resposta.status_code == 200, url
    return resposta.content.decode()


@pytest.fixture
def na_inscricao(client, selecao_na_inscricao, candidatos_registrados):
    """Inscrição em rascunho num Edital *na inscrição*, com quem a abriu já identificada."""
    inscricao = pronta_para_enviar(selecao_na_inscricao)
    entrar_como(client, inscricao)
    client.get(endereco(inscricao))  # abre o rascunho, como a pessoa faz ao chegar
    return inscricao


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return jornada.Montagem(gestor, api_client, manager_headers, process_payload)


class TestNaInscricaoOsDestinos:
    def test_guardar_volta_ao_cartao_da_inscricao_e_diz_que_nao_enviou(
        self, client, na_inscricao, campos_declarados
    ):
        """FR-9103: grava, volta, e a inscrição diz que o Requerimento ainda não foi enviado."""
        resposta = client.post(endereco(na_inscricao), {**campos_declarados, "guardar": "1"})

        assert resposta.status_code == 302
        assert resposta["Location"] == da_inscricao(na_inscricao) + "#requerimento"
        pagina = corpo(client, resposta["Location"])
        assert "Requerimento de Matrícula salvo. Ele ainda não foi enviado." in pagina
        assert "Continuar o requerimento" in pagina
        assert exigencia.vigente_de(na_inscricao).status == nomes.RASCUNHO

    def test_enviar_volta_a_inscricao_com_a_mensagem_e_o_proximo_passo(
        self, client, na_inscricao, campos_declarados
    ):
        """FR-9102, D-003: sem tela intermediária; a mensagem no cartão, e Revisar logo depois."""
        resposta = client.post(
            endereco(na_inscricao),
            {**campos_declarados, **declaracao(na_inscricao), "enviar": "1", "aceite": "1"},
        )

        assert resposta.status_code == 302
        assert resposta["Location"] == da_inscricao(na_inscricao) + "#requerimento"
        pagina = corpo(client, resposta["Location"])
        mensagem = "Requerimento de Matrícula enviado. Agora revise e envie a sua inscrição"
        assert mensagem in pagina
        cartao = pagina[pagina.index('id="requerimento"') :]
        assert cartao.index(mensagem) < cartao.index("Revisar inscrição"), (
            "a mensagem e o próximo passo, juntos e nessa ordem"
        )
        assert "Conferir o que você enviou" in pagina
        assert "✓</span> Enviado." not in pagina, "a mensagem já diz enviado: sem repetir"
        depois = corpo(client, da_inscricao(na_inscricao))
        assert mensagem not in depois, "lida uma vez só"
        assert "✓</span> Enviado." in depois

    def test_a_recusa_do_envio_volta_por_redirecionamento(
        self, client, na_inscricao, campos_declarados
    ):
        """FR-9104, D-005: atualizar a página da recusa não pede reenvio de formulário."""
        resposta = client.post(
            endereco(na_inscricao), {**campos_declarados, **declaracao(na_inscricao), "enviar": "1"}
        )

        assert resposta.status_code == 302
        assert resposta["Location"] == endereco(na_inscricao)
        pagina = corpo(client, endereco(na_inscricao))
        assert "Marque a caixa para aceitar a declaração." in pagina
        assert campos_declarados["nome_da_mae"] in pagina, "o que foi gravado volta à tela"

    def test_a_recusa_que_impede_gravar_devolve_o_que_foi_digitado(
        self, client, na_inscricao, campos_declarados
    ):
        """FR-9118 aplicada à revisão obsoleta: nada foi gravado, e o digitado não some."""
        resposta = client.post(
            endereco(na_inscricao),
            {
                **campos_declarados,
                "guardar": "1",
                "parte": "contato",
                "revisao": "999",
                "bairro": "Digitado Agora",
            },
        )

        assert resposta.status_code == 200
        pagina = resposta.content.decode()
        assert "O requerimento mudou em outra janela" in pagina
        assert 'value="Digitado Agora"' in pagina


class TestNaInscricaoAPagina:
    def test_o_formulario_tem_etapa_contexto_volta_e_um_contador_so(self, client, na_inscricao):
        """FR-9105, FR-9106, FR-9114, UX-1141, e um contador numerado por página (246, UX-4172)."""
        pagina = corpo(client, endereco(na_inscricao))

        assert 'aria-label="Etapas da inscrição"' in pagina
        assert "Etapa 1 de 3" in pagina
        assert f'<a href="{da_inscricao(na_inscricao)}">← Voltar à sua inscrição</a>' in pagina
        assert "Este requerimento faz parte da sua inscrição" in pagina
        cabecalho = pagina.split('class="cabeca-do-requerimento"')[1].split("</p>\n  \n")[0]
        assert "Professor de Informática" in cabecalho
        assert re.search(r"Processo Seletivo \d{4} · Edital \d+/\d{4}", cabecalho)
        assert "Salvar e sair" in pagina
        assert pagina.count('class="principal"') == 1, "uma ação principal só"
        assert "Suas respostas são salvas quando você continua." in pagina
        assert 'aria-label="Etapas do Requerimento"' not in pagina
        assert 'aria-label="Partes do Requerimento"' in pagina
        assert len(re.findall(r"Etapa \d de \d", pagina)) == 1

    def test_o_aceite_esta_no_padrao_das_declaracoes(self, client, na_inscricao, campos_declarados):
        """FR-9113: a caixa ao lado do rótulo, e não dentro de um campo de texto."""
        client.post(endereco(na_inscricao), {**campos_declarados, "guardar": "1"})
        pagina = corpo(client, endereco(na_inscricao))

        trecho = pagina[pagina.index('<p class="papel">') :]
        assert trecho.index('id="aceite"') < trecho.index('<label for="aceite">')

    def test_o_enviado_com_a_inscricao_em_rascunho_diz_que_falta_a_inscricao(
        self, client, na_inscricao, campos_declarados
    ):
        """FR-9107, UX-1144: nada de falsa conclusão."""
        client.post(
            endereco(na_inscricao),
            {**campos_declarados, **declaracao(na_inscricao), "enviar": "1", "aceite": "1"},
        )

        pagina = corpo(client, endereco(na_inscricao))

        assert "Requerimento enviado. Falta enviar a inscrição." in pagina
        assert "A sua inscrição ainda não foi enviada" in pagina
        assert (
            f'<a class="principal" href="{da_inscricao(na_inscricao)}#requerimento">'
            "Voltar à sua inscrição</a>"
        ) in pagina
        assert "houver convocação" not in pagina

    def test_depois_da_inscricao_enviada_o_caminho_vai_e_volta(
        self, client, na_inscricao, campos_declarados
    ):
        """FR-9110 e FR-9107: a inscrição enviada leva ao Requerimento, e ele volta a ela."""
        client.post(
            endereco(na_inscricao),
            {**campos_declarados, **declaracao(na_inscricao), "enviar": "1", "aceite": "1"},
        )
        submeter(na_inscricao)

        enviada = corpo(client, da_inscricao(na_inscricao))
        assert f'href="{endereco(na_inscricao)}">Conferir o que você enviou</a>' in enviada
        pagina = corpo(client, endereco(na_inscricao))
        assert f'<a class="principal" href="{da_inscricao(na_inscricao)}">Voltar à sua' in pagina
        assert "Enviado não é alterado." in pagina
        assert "Falta enviar a inscrição" not in pagina


class TestARevisao:
    def test_com_o_requerimento_pendente_nao_ha_formulario_de_envio(self, client, na_inscricao):
        """FR-9109, UX-054 da `029`: o bloqueio dito antes da tentativa, com o caminho."""
        pagina = corpo(client, reverse("portal:revisao", args=[na_inscricao.id]))

        assert "Falta enviar o Requerimento de Matrícula." in pagina
        destino = f'href="{endereco(na_inscricao)}">Preencher<'
        assert f'{destino}span class="oculto"> o Requerimento de Matrícula</span>' in pagina
        assert "Enviar inscrição" not in pagina

    def test_com_os_documentos_anexados_a_inscricao_nao_promete_o_envio(
        self, client, na_inscricao, campos_declarados
    ):
        """288: "falta revisar e enviar" mentiria enquanto falta o Requerimento."""
        promessas = ("Falta revisar e enviar.", "O envio é na próxima tela.")
        inscricao = reverse("portal:inscricao", args=[na_inscricao.id])
        pagina = corpo(client, inscricao)
        assert "Documentos completos." in pagina
        assert not [dito for dito in promessas if dito in pagina]

        client.post(
            endereco(na_inscricao),
            {**campos_declarados, **declaracao(na_inscricao), "enviar": "1", "aceite": "1"},
        )

        pagina = corpo(client, inscricao)
        assert all(dito in pagina for dito in promessas)

    def test_enviado_ele_aparece_entre_o_que_foi_entregue(
        self, client, na_inscricao, campos_declarados
    ):
        client.post(
            endereco(na_inscricao),
            {**campos_declarados, **declaracao(na_inscricao), "enviar": "1", "aceite": "1"},
        )

        pagina = corpo(client, reverse("portal:revisao", args=[na_inscricao.id]))

        assert 'id="requerimento-revisao"' in pagina
        assert "Conferir o que você enviou" in pagina
        assert "Falta enviar" not in pagina
        assert "Enviar inscrição" in pagina


class TestNaInscricaoComAsInscricoesEncerradas:
    def test_o_cartao_nao_oferece_preencher_e_o_comando_recusa(
        self, client, na_inscricao, campos_declarados
    ):
        """FR-9128, FR-9129: nem a contradição da auditoria, nem gravação fora da janela."""
        Session.objects.update(expire_date=timezone.now() + timedelta(days=400))
        depois = timezone.now() + timedelta(days=30)
        with mock.patch("django.utils.timezone.now", return_value=depois):
            pagina = corpo(client, da_inscricao(na_inscricao))
            resposta = client.post(endereco(na_inscricao), {**campos_declarados, "guardar": "1"})

        assert "As inscrições terminaram" in pagina
        assert "Preencher o requerimento" not in pagina
        assert "Continuar o requerimento" not in pagina
        assert "Você não consegue enviar a inscrição sem ele" not in pagina
        assert resposta.status_code == 200
        assert "não está recebendo inscrições" in resposta.content.decode()
        assert exigencia.vigente_de(na_inscricao).nome_da_mae != campos_declarados["nome_da_mae"]


class TestNaConvocacao:
    @pytest.fixture
    def convocada(self, client, fx):
        cenario = jornada.montar("B", fx)
        entrar_como(client, cenario.pessoa)
        client.get(endereco(cenario.pessoa))
        return cenario

    def test_o_formulario_volta_a_convocacao_e_guardar_leva_a_ela(
        self, client, convocada, campos_declarados
    ):
        """FR-9111, FR-9103, FR-9112: a volta no formulário, e o sucesso dito como sucesso."""
        pessoa = convocada.pessoa
        pagina = corpo(client, endereco(pessoa))
        assert f'<a href="{da_convocacao(pessoa)}">← Voltar à convocação</a>' in pagina
        assert "Salvar e sair" in pagina
        assert "Etapa 1 de 4" in pagina, "fora da inscrição, o contador é o do Requerimento"
        assert 'aria-label="Etapas da inscrição"' not in pagina

        resposta = client.post(endereco(pessoa), {**campos_declarados, "guardar": "1"})

        assert resposta["Location"] == da_convocacao(pessoa)
        convocacao = corpo(client, da_convocacao(pessoa))
        assert (
            '<p class="situacao aberto" role="status"><span aria-hidden="true">✓</span> '
            "Requerimento de Matrícula salvo. Ele ainda não foi enviado.</p>"
        ) in convocacao

    def test_enviar_volta_a_convocacao_que_diz_o_proximo_passo(
        self, client, convocada, campos_declarados
    ):
        """246, FR-14814: o enviado mandava "ver na convocação"; agora a pessoa chega lá."""
        pessoa = convocada.pessoa
        resposta = client.post(
            endereco(pessoa),
            {**campos_declarados, **declaracao(pessoa), "enviar": "1", "aceite": "1"},
        )

        assert resposta["Location"] == da_convocacao(pessoa)
        pagina = corpo(client, da_convocacao(pessoa))
        assert "Requerimento de Matrícula enviado." in pagina
        assert "Preencher o Requerimento de Matrícula" not in pagina
        enviado = corpo(client, endereco(pessoa))
        assert (
            f'<a class="principal" href="{da_convocacao(pessoa)}">Voltar à convocação</a>'
            in enviado
        )


class TestAAtualizacaoNaTela:
    @pytest.fixture
    def enviado(self, client, fx):
        cenario = jornada.montar("B2", fx)
        entrar_como(client, cenario.pessoa)
        return cenario

    def atualizar(self, client, pessoa, campos, *, aceite=True, **mudancas):
        dados = {
            **campos,
            **mudancas,
            **declaracao(pessoa),
            "atualizando": "1",
            "enviar": "1",
            "anterior_exibido": str(exigencia.vigente_de(pessoa).id),
        }
        if aceite:
            dados["aceite"] = "1"
        return client.post(endereco(pessoa), dados)

    def test_a_conferencia_traz_declaracao_aceite_e_cancelar(self, client, enviado):
        """FR-9115."""
        pessoa = enviado.pessoa
        pagina = corpo(client, endereco(pessoa) + "?atualizando=1")

        assert 'id="aceite"' in pagina
        assert "Enviar atualização" in pagina
        assert f'data-descarta href="{endereco(pessoa)}">Cancelar</a>' in pagina
        assert "Salvar a atualização" not in pagina

    def test_abrir_e_desistir_nao_desfaz_a_obrigacao(self, client, enviado):
        """FR-9116, SC-3152: o abandono que a auditoria viu virar pendência."""
        pessoa = enviado.pessoa
        corpo(client, endereco(pessoa) + "?atualizando=1")

        convocacao = corpo(client, da_convocacao(pessoa))
        assert "Conferir o Requerimento de Matrícula enviado" in convocacao
        assert "Preencher o Requerimento de Matrícula" not in convocacao

    def test_a_recusa_volta_com_o_que_foi_digitado(self, client, enviado, campos_declarados):
        """FR-9118: sem aceite, a conferência volta com a correção que a pessoa escreveu."""
        resposta = self.atualizar(
            client, enviado.pessoa, campos_declarados, aceite=False, bairro="Bairro Corrigido"
        )

        assert resposta.status_code == 200
        pagina = resposta.content.decode()
        assert "Marque a caixa para aceitar a declaração." in pagina
        assert 'value="Bairro Corrigido"' in pagina
        assert "Enviar atualização" in pagina

    def test_enviar_a_atualizacao_e_a_obrigacao_continua_cumprida(
        self, client, enviado, campos_declarados
    ):
        """FR-9117, FR-9120, e a volta é à convocação (246, FR-14814), que diz enviado."""
        pessoa = enviado.pessoa
        resposta = self.atualizar(client, pessoa, campos_declarados, bairro="Bairro Corrigido")

        assert resposta["Location"] == da_convocacao(pessoa)
        convocacao = corpo(client, da_convocacao(pessoa))
        assert "Atualização do Requerimento de Matrícula enviada." in convocacao
        pagina = corpo(client, endereco(pessoa))
        assert "que este corrigiu" in pagina, "o anterior continua a um clique (UX-059 da 029)"
        assert "Conferir o Requerimento de Matrícula enviado" in convocacao
        assert "Preencher o Requerimento de Matrícula" not in convocacao

    def test_o_legado_aparece_como_atualizacao_nao_enviada(self, client, enviado):
        """FR-9122: dito como o que é, com o enviado anterior a um clique."""
        pessoa = enviado.pessoa
        sucessor_em_rascunho_legado(
            exigencia.vigente_de(pessoa), enviado.convocacao, bairro="Começado"
        )

        pagina = corpo(client, endereco(pessoa))

        assert "Atualização iniciada e não enviada" in pagina
        assert "Ver o requerimento que você enviou antes" in pagina
        assert "Etapa 4 de 4" in pagina, "copiado do enviado, nada falta: abre na conferência"
        assert "Enviar requerimento" in pagina
