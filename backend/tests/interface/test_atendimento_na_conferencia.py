"""Convocar num Edital que declara: a comissão vê, e só completa (217, US5, FR-12030 a FR-12040)."""

import json
import re

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.application import selectors
from processo_seletivo.convocacao.models import Convocacao, PublicacaoDeConvocados
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import FORMA_POR_PUBLICACAO
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import forma_de_atender as a
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.corte import MARCO
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.publicacao import create_retification, publish_retification
from tests.interface.conftest import identificar
from tests.interface.test_conferencia_da_convocacao_215 import confirmar, texto, url

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def montar(
    client, settings, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)

    def _montar(declaracao, *, documentos=True, prefixo="conf-217", **extras):
        edital, _, _ = a.certame(
            fx,
            declaracao,
            prefixo=prefixo,
            forma=FORMA_POR_PUBLICACAO,
            documentos=d.documentos_do_aluno() if documentos else None,
            **extras,
        )
        identificar(client, "carlos", ["gestor"])
        return edital

    return _montar


def abrir(client, edital, declaracao=None, **extra):
    fila = selectors.contexto_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )["fila"]
    fim = declaracao.evento[1] if declaracao and declaracao.evento else None
    prazo = {"evento": a.BALCAO} if fim else {"vencimento": daqui_a_uma_semana()}
    dados = {"inscricao": str(fila[0]), "chave": "conf-217", **prazo, **extra}
    return client.post(url(edital), dados)


def daqui_a_uma_semana():
    return (timezone.localtime() + timezone.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M")


def test_lugar_e_forma_vem_do_edital_e_nada_se_pergunta(client, montar):
    """CA-10, SC-5802, SC-5809, FR-12039."""
    declaracao = a.do_balcao()
    edital = montar(declaracao)
    pagina = abrir(client, edital, declaracao)
    corrido = texto(pagina)
    assert "Definido no Edital: Seção «" in corrido
    assert "Onde o Edital manda publicar" not in corrido
    assert "Entregar os documentos pessoalmente" in corrido and a.LOCAL in corrido
    assert "Atendimento: pessoalmente. Definido no Edital." in corrido
    assert 'type="radio" id="atendimento-' not in pagina.content.decode()
    feito = confirmar(client, edital, pagina)
    assert feito.status_code == 302, texto(feito)[:800]
    assert Convocacao.objects.get().orientacao is None
    publicacao = PublicacaoDeConvocados.objects.get()
    assert re.fullmatch(
        r"Seção «[^»]+» do Edital, na versão vigente desde \d\d/\d\d/\d{4}",
        publicacao.declaracao_do_veiculo,
    )
    (grupo,) = json.loads(bytes(publicacao.conteudo_publico))["grupos"]
    assert grupo["orientacao"]["oQueFazer"] == "Entregar os documentos pessoalmente"
    assert grupo["orientacao"]["local"] == a.LOCAL, "a relação congela o texto (FR-12074)"


def test_o_complemento_se_le_antes_de_confirmar(client, montar):
    """FR-12031, FR-12040."""
    declaracao = a.do_balcao()
    edital = montar(declaracao)
    abrir(client, edital, declaracao)
    dita = {
        "orientacao_perguntada": "1",
        "orientacao_tipo": "DO_EDITAL",
        "orientacao_horario": "das 9h às 12h",
    }
    pagina = abrir(client, edital, declaracao, **dita)
    assert "Atendimento: das 9h às 12h." in texto(pagina)
    assert confirmar(client, edital, pagina).status_code == 302
    gravada = Convocacao.objects.get().orientacao
    assert (gravada.tipo, gravada.horario) == ("DO_EDITAL", "das 9h às 12h")


def test_nada_a_fazer_nao_oferece_campo_nenhum(client, montar):
    edital = montar(a.Declaracao(a.NADA), documentos=False)
    pagina = abrir(client, edital)
    assert "Atendimento: nada a fazer. Definido no Edital." in texto(pagina)
    assert "orientacao_o_que_fazer" not in pagina.content.decode()
    assert confirmar(client, edital, pagina).status_code == 302


def test_a_comissao_diz_pergunta_sem_abrir_em_erro_e_recusa_o_silencio(client, montar):
    """FR-12034, SC-5809."""
    edital = montar(a.Declaracao(a.A_COMISSAO_DIZ), documentos=False)
    pagina = abrir(client, edital)
    assert pagina.status_code == 200
    assert "O Edital deixa para a comissão dizer" in texto(pagina)
    assert "Não informar" not in texto(pagina) and "Nada a fazer" not in texto(pagina)
    calada = confirmar(client, edital, pagina)
    assert calada.status_code == 422 and not Convocacao.objects.exists()
    dita = {
        "orientacao_perguntada": "1",
        "orientacao_tipo": "PRESENCIAL",
        "orientacao_o_que_fazer": "Assinar o termo na secretaria",
    }
    pagina = abrir(client, edital, **dita)
    assert confirmar(client, edital, pagina).status_code == 302
    assert Convocacao.objects.get().orientacao.o_que_fazer == "Assinar o termo na secretaria"


def test_publicar_em_outro_endereco_convoca_e_espera_o_registro(client, montar):
    declaracao = a.Declaracao(
        a.NADA, lugar="OTHER", endereco="https://cefor.ifes.edu.br/processo-seletivo"
    )
    edital = montar(declaracao, documentos=False)
    pagina = abrir(client, edital)
    assert declaracao.endereco in texto(pagina) and "Você publica lá" in texto(pagina)
    assert confirmar(client, edital, pagina).status_code == 302
    assert Convocacao.objects.exists() and not PublicacaoDeConvocados.objects.exists()
    tela = texto(client.get(reverse("interface:convocacao", args=[edital.id, MARCO])))
    assert f"O Edital manda publicar em {declaracao.endereco}" in tela
    assert "Publicar no GPS" not in tela


def test_o_lugar_trocado_a_mao_e_recusado(client, montar):
    """Contrato dos comandos: quem confirma outro lugar viu a página de antes."""
    edital = montar(a.Declaracao(a.NADA), documentos=False)
    pagina = abrir(client, edital)
    trocado = confirmar(client, edital, pagina, veiculo="EXTERNO")
    assert trocado.status_code == 409 and not Convocacao.objects.exists()
    assert "O Edital já define onde a convocação é publicada" in texto(trocado)


def test_a_pagina_da_pessoa_diz_que_a_entrega_e_pessoal(client, montar, gestor):
    """FR-12057, CA-11: nenhum "aguardando", e nenhum "a apresentar"."""
    declaracao = a.do_balcao()
    edital = montar(declaracao)
    confirmar(client, edital, abrir(client, edital, declaracao))
    convocacao = Convocacao.objects.get()
    endereco = reverse("interface:convocacao-da-pessoa", args=[edital.id, MARCO, convocacao.id])
    da_pessoa = texto(client.get(endereco))
    assert "Entrega pessoal. O sistema não acompanha" in da_pessoa
    quadro = texto(client.get(reverse("interface:convocacao", args=[edital.id, MARCO])))
    assert "entrega fora do portal" in quadro and "ninguém devendo" not in quadro
    for tela in (da_pessoa, quadro):
        assert "Fora do portal" in tela
        assert "a apresentar" not in tela and "Aguardando documentação" not in tela
        assert "Não enviado" not in tela and "sem enviar" not in tela
    pagina = texto(
        client.get(
            reverse("interface:documentos-da-convocacao", args=[edital.id, MARCO, convocacao.id])
        )
    )
    assert "O Edital manda apresentar estes documentos pessoalmente" in pagina
    assert "Registrar a conferência" not in pagina


# --- A Retificação (US8, FR-12037, FR-12038, CA-9) ------------------------------------------------


def retificar(api_client, edital, *mudancas):
    ato = create_retification(
        api_client,
        edital,
        [
            {"targetPath": caminho, "operation": "REPLACE", "newValue": valor}
            for caminho, valor in mudancas
        ],
    )
    publish_retification(api_client, ato, suffix="217")


def test_a_retificacao_do_local_avisa_e_nao_muda_a_chamada(client, montar, api_client):
    declaracao = a.do_balcao()
    edital = montar(declaracao)
    confirmar(client, edital, abrir(client, edital, declaracao))
    retificar(api_client, edital, (f"/schedule/id={a.BALCAO}/location", "Sala 3 do bloco B"))
    resposta = client.get(reverse("interface:convocacao", args=[edital.id, MARCO]))
    tela = texto(resposta)
    assert "O Edital mudou o local ou o período de atendimento" in tela
    endereco = reverse(
        "interface:convocacao-da-pessoa", args=[edital.id, MARCO, Convocacao.objects.get().id]
    )
    assert f'<li><a href="{endereco}' in resposta.content.decode()
    assert "Para atualizar, corrija a convocação." in texto(client.get(endereco))
    assert "corrija cada uma" in tela and "como se atende" not in tela
    from processo_seletivo.convocacao.application.forma_de_atender import da_convocacao

    assert da_convocacao(Convocacao.objects.get()).orientacao.local == a.LOCAL


def test_a_forma_nova_so_vale_para_as_proximas(client, montar, api_client):
    """E2E-5."""
    from processo_seletivo.convocacao.application.forma_de_atender import da_convocacao

    declaracao = a.do_balcao(forma=a.PELO_PORTAL)
    edital = montar(declaracao)
    confirmar(client, edital, abrir(client, edital, declaracao))
    primeira = Convocacao.objects.get()
    retificar(api_client, edital, (f"/profiles/id={PROFILE_ID}/callAttendance", a.PESSOALMENTE))
    assert da_convocacao(primeira).recebe_arquivo
    tela = texto(client.get(reverse("interface:convocacao", args=[edital.id, MARCO])))
    assert "O Edital mudou como se atende" in tela
    pagina = abrir(client, edital, declaracao, chave="conf-217-2")
    assert "Atendimento: pessoalmente. Definido no Edital." in texto(pagina)
