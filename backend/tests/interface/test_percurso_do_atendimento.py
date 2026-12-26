"""O atendimento da convocação de ponta a ponta, da publicação ao resultado (214: E2E-1, 3 e 8).

As partes têm teste próprio — o aviso, a página em cada situação, os gestos. O que se prova aqui é
que elas se encaixam: o endereço que a mensagem leva abre a página certa, a página muda quando o
prazo vence e quando a comissão decide, e o portal e a gestão não discordam sobre a mesma chamada.
"""

import re
from datetime import timedelta
from unittest import mock
from urllib.parse import urlsplit

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.avisos.application.despacho import despachar
from processo_seletivo.convocacao.application.resposta import resposta_da
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain.orientacao import PRESENCIAL, Orientacao
from processo_seletivo.convocacao.models import Convocacao, PublicacaoDeConvocados
from processo_seletivo.identidade.application.associacao import criar_identidade_com
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.documentos_da_convocacao import desfechar
from tests.integration.avisos.test_aviso_da_convocacao import (  # noqa: F401
    corrigir,
    montar,
    titulares,
)
from tests.interface.test_portal_atendimento import abrir, fx, texto  # noqa: F401

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def abrir_pelo_email(client, convocacao):
    """O link da mensagem, o código e a página: sem digitar endereço nenhum."""
    pessoa = convocacao.inscricao
    registro = criar_identidade_com(pessoa.email, pessoa.email)
    registro.subject = pessoa.identity_subject
    registro.save(update_fields=["subject"])
    [mensagem] = [m for m in mail.outbox if m.to == [pessoa.email]]
    [link] = re.findall(r"https?://\S+/convocacao\b", mensagem.body)
    acesso = client.get(urlsplit(link).path)
    client.get(acesso["Location"])
    client.post(reverse("portal:acesso"), {"email": pessoa.email})
    codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    resposta = client.post(reverse("portal:acesso-codigo"), {"codigo": codigo}, follow=True)
    assert resposta.request["PATH_INFO"] == urlsplit(link).path
    return pagina_de(resposta)


def pagina_de(resposta):
    assert resposta.status_code == 200
    return re.search(r"<main[^>]*>(.*)</main>", resposta.content.decode(), re.S).group(1)


def reler(client, convocacao):
    rota = reverse("portal:convocacao", args=[convocacao.inscricao_id])
    return texto(pagina_de(client.get(rota)))


def test_da_publicacao_ao_proximo_passo_sem_orientacao(client, montar, gestor):  # noqa: F811
    """E2E-1: o aviso, o código, a página, o vencimento e o aceite."""
    edital = montar()
    titulares(edital, gestor)
    despachar()
    convocacao = Convocacao.objects.first()

    aberta = texto(abrir_pelo_email(client, convocacao))
    with mock.patch("django.utils.timezone.now", return_value=timezone.now() + timedelta(days=9)):
        vencida = reler(client, convocacao)
    desfechar(edital, gestor, convocacao, nomes.ACEITE, "aceite-e2e-1")
    aceita = reler(client, convocacao)

    assert "Seu próximo passo Perguntar à equipe de seleção como atender" in aberta
    assert "Ver o Edital publicado" in aberta
    assert "O prazo desta convocação terminou" in vencida
    assert "Seu próximo passo" not in vencida and "Aguardar o resultado" in vencida
    assert "Resultado registrado: Vaga aceita" in aceita and "O que vem depois" in aceita


def test_so_o_requerimento_do_email_ao_nada_a_fazer(client, montar, gestor):  # noqa: F811
    """E2E-3: a mensagem leva à página, e a página ao Requerimento."""
    edital = montar(publicar=jornada.publicar_com_requerimento)
    titulares(edital, gestor)
    despachar()
    convocacao = Convocacao.objects.first()

    aberta = abrir_pelo_email(client, convocacao)
    destino = reverse("portal:requerimento", args=[convocacao.inscricao_id])
    assert f'href="{destino}"' in aberta
    assert client.get(destino).status_code == 200
    jornada.enviar_requerimento(convocacao.inscricao)
    enviada = reler(client, convocacao)
    assert "Aguardar a análise da comissão" in enviada
    assert "Preencher o Requerimento de Matrícula" not in enviada


@pytest.mark.parametrize("letra", ["A", "B", "B2", "C1", "C2", "D", "E", "F", "H"])
def test_o_portal_e_a_gestao_leem_a_mesma_resposta(client, fx, letra):  # noqa: F811
    """FR-11807: o que falta para a pessoa é o que falta para a comissão."""
    cenario = jornada.montar(letra, fx)
    resposta = resposta_da(cenario.convocacao)
    pagina = texto(abrir(client, cenario, "convocacao"))
    rota = reverse("portal:convocacao", args=[cenario.pessoa.id])
    obrigacoes = client.get(rota).context["obrigacoes"]

    documentos = [t.texto for t in obrigacoes.tarefas if not t.requerimento] if obrigacoes else []
    faltam = [lido.nome for lido in resposta.por_apresentar + resposta.desconformes]
    assert sorted(documentos) == sorted(faltam)
    pede_o_requerimento = "Preencher o Requerimento de Matrícula" in pagina
    assert pede_o_requerimento == resposta.requerimento.falta_na_chamada


def test_a_correcao_do_local_chega_no_aviso_e_na_relacao(client, montar, gestor):  # noqa: F811
    """E2E-8, a parte do local: o aviso antigo não sai, e a relação nova diz o que ela corrige."""
    edital = montar(geral=1)
    titulares(edital, gestor, orientacao=Orientacao(tipo=PRESENCIAL, local="Sala 12"))
    raiz = Convocacao.objects.get()
    corrigir(
        edital,
        gestor,
        raiz,
        vencimento=raiz.vencimento,
        orientacao=Orientacao(tipo=PRESENCIAL, local="Sala 20"),
    )
    despachar()

    [mensagem] = mail.outbox
    assert "Onde: Sala 20" in mensagem.body and "Onde: Sala 12" not in mensagem.body
    antiga, nova = PublicacaoDeConvocados.objects.order_by("numero")
    da_antiga, da_nova = (
        texto(pagina_de(client.get(reverse("portal:convocados", args=[ato.id]))))
        for ato in (antiga, nova)
    )
    assert "Onde Sala 12" in da_antiga
    assert "Corrigida depois, na 2ª publicação de convocados" in da_antiga
    assert "Onde Sala 20" in da_nova
    assert "Corrige a convocação divulgada na 1ª publicação" in da_nova
