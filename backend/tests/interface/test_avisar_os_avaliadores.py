"""Avisar quem avalia, pela agenda publicada (179, FR-8222, FR-8227, FR-8228, UX-974, UX-975)."""

import re

import pytest
from django.core import mail
from django.urls import reverse

from processo_seletivo.avisos.application.despacho import despachar
from processo_seletivo.avisos.domain import nomes
from processo_seletivo.avisos.models import Aviso
from processo_seletivo.interface.views import OPERACOES
from tests.fixtures.avaliacoes_com_agenda import agenda, atribuir, comissao, conta, por_sessao
from tests.fixtures.comissao import inscrever
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("relogio_da_agenda_179")]


@pytest.fixture
def cena(client, seletor_ligado, gestor, edital_a, etapa_a2):
    """A Ana avalia a Banca 01 e tem e-mail; o Bruno, a Banca 02, e não tem conta."""
    identificar(client, "carlos", ["gestor"])
    inscrever(edital_a, 4)
    agenda(gestor, edital_a, etapa_a2, quantas_bancas=2)
    membros = comissao(gestor, edital_a, etapa_a2, ["ana", "bruno"])
    banca1, banca2 = (v for _, v in sorted(por_sessao(edital_a, etapa_a2).items()))
    atribuir(gestor, edital_a, etapa_a2, [membros["ana"]], banca1, chave="a")
    atribuir(gestor, edital_a, etapa_a2, [membros["bruno"]], banca2, chave="b")
    conta("ana")
    return client


@pytest.fixture
def rota(edital_a, etapa_a2):
    return lambda nome: reverse(f"interface:{nome}", args=[edital_a.id, etapa_a2])


def secao(corpo):
    return corpo.split('id="avaliadores-titulo"')[1].split("</section>")[0]


def campo(corpo, nome):
    return re.search(rf'name="{nome}" value="([^"]*)"', corpo).group(1)


def confirmar(cliente, rota):
    tela = cliente.get(rota("agenda-avisar-avaliadores")).content.decode()
    return cliente.post(
        rota("agenda-avisar-avaliadores"),
        {n: campo(tela, n) for n in ("assinatura", "chave_idempotencia")},
        follow=True,
    )


def test_a_secao_diz_quem_falta_avisar_e_quem_fica_fora(cena, rota):
    texto = secao(cena.get(rota("agenda-publicada")).content.decode())
    assert "1 pronta para receber o aviso · 1 fora do aviso." in texto
    assert ">Avisar quem avalia (1)</a>" in texto
    assert "<details open>" in texto, "há o que resolver"
    assert "<strong>bruno</strong> — Sem e-mail no GPS" in texto


def test_a_confirmacao_mostra_tudo_e_nao_grava(cena, rota):
    tela = cena.get(rota("agenda-avisar-avaliadores"))
    corpo = tela.content.decode()
    assert tela["Cache-Control"].startswith("no-store") or "private" in tela["Cache-Control"]
    assert ">1 recebe</h2>" in corpo and ">1 fica fora</h2>" in corpo
    assert "Assunto:</strong> Sua programação de entrevistas: " in corpo
    assert "Olá, Ana Lima." in corpo
    assert f"http://testserver{rota('minha-etapa')}" in corpo
    assert not Aviso.objects.filter(origem=nomes.PROGRAMACAO).exists()


def test_confirmar_poe_na_fila_e_o_botao_some(cena, rota):
    corpo = confirmar(cena, rota).content.decode()
    assert "1 aviso posto na fila, para quem avalia." in corpo
    assert "1 com aviso na fila · 1 fora do aviso." in secao(corpo)
    assert "Avisar quem avalia (" not in corpo
    despachar()
    assert [m.to for m in mail.outbox if "programação" in m.subject] == [["ana@exemplo.test"]]
    texto = secao(cena.get(rota("agenda-publicada")).content.decode())
    assert "Aviso enviado em 22/11 às 12:00." in texto


def test_sem_ninguem_a_avisar_a_confirmacao_volta_a_agenda(cena, rota):
    confirmar(cena, rota)
    assert cena.get(rota("agenda-avisar-avaliadores")).status_code == 302


def test_a_tela_velha_e_recusada_e_volta_com_o_alcance_de_agora(cena, rota):
    velha = cena.get(rota("agenda-avisar-avaliadores")).content.decode()
    conta("bruno")
    resposta = cena.post(
        rota("agenda-avisar-avaliadores"),
        {n: campo(velha, n) for n in ("assinatura", "chave_idempotencia")},
    )
    assert resposta.status_code == 409
    corpo = resposta.content.decode()
    assert "Quem recebe o aviso mudou" in corpo and "Confirmar e avisar 2" in corpo
    assert not Aviso.objects.filter(origem=nomes.PROGRAMACAO).exists()


def test_so_as_mudancas_mudam_o_rotulo(cena, rota, gestor, edital_a, etapa_a2):
    from processo_seletivo.avaliacoes.models import Atribuicao

    confirmar(cena, rota)
    despachar()
    Atribuicao.objects.filter(membro__identity_subject="ana").order_by("id").last().delete()
    texto = secao(cena.get(rota("agenda-publicada")).content.decode())
    assert "1 com mudança depois do aviso" in texto
    assert ">Avisar as mudanças (1)</a>" in texto
    assert "A programação mudou depois do aviso de 22/11." in texto


def test_quem_ficou_sem_entrevista_entra_nas_mudancas_com_o_texto_dela(
    cena, rota, gestor, edital_a, etapa_a2
):
    """227, FR-12920: a confirmação mostra os dois textos, e a agenda, o botão das mudanças."""
    from django.utils import timezone

    from processo_seletivo.avaliacoes.models import Atribuicao

    confirmar(cena, rota)
    despachar()
    da_ana = Atribuicao.objects.filter(membro__identity_subject="ana", ativo=True)
    inscricoes = [a.inscricao for a in da_ana.select_related("inscricao")]
    da_ana.update(ativo=False, inativado_em=timezone.now(), inativado_por="teste")
    texto = secao(cena.get(rota("agenda-publicada")).content.decode())
    assert ">Avisar as mudanças (1)</a>" in texto
    assert "Não tem mais entrevista nesta Etapa, e o aviso de 22/11 dizia que tinha." in texto

    membros = comissao(gestor, edital_a, etapa_a2, ["zeca"], prefixo="zeca")
    atribuir(gestor, edital_a, etapa_a2, [membros["zeca"]], inscricoes, chave="z")
    conta("zeca")
    corpo = cena.get(rota("agenda-avisar-avaliadores")).content.decode()
    assert "A mensagem de ana</h2>" in corpo and "A mensagem de zeca</h2>" in corpo
    assert "Você não tem mais entrevistas na etapa" in corpo
    assert "Sua programação de entrevistas na etapa" in corpo
    assert "avaliador" not in re.sub(r"<[^>]+>", " ", corpo)


def test_o_que_nao_saiu_tem_o_reenvio_na_mesma_secao(cena, rota, correio_falso):
    correio_falso(aceita_o_destinatario=False)
    confirmar(cena, rota)
    despachar()
    texto = secao(cena.get(rota("agenda-publicada")).content.decode())
    assert "não saiu: falha." in texto
    dados = {n: campo(texto, n) for n in ("de_quem_avalia", "aviso", "chave_idempotencia")}
    corpo = cena.post(rota("agenda-reenviar"), dados, follow=True).content.decode()
    assert "Aviso de ana posto de novo na fila." in corpo
    servidor = correio_falso()
    despachar()
    assert ["ana@exemplo.test"] in [m["para"] for m in servidor.mensagens]


def test_com_os_avisos_desligados_a_secao_diz_e_nao_oferece(cena, rota, settings):
    settings.AVISOS_AOS_CANDIDATOS = False
    texto = secao(cena.get(rota("agenda-publicada")).content.decode())
    assert "está desligado, como os demais desta instalação" in texto
    assert "Avisar quem avalia (" not in texto
    assert cena.get(rota("agenda-avisar-avaliadores")).status_code == 302


def test_quem_nao_gere_a_comissao_nao_chega_ao_gesto(cena, rota, client):
    identificar(client, "estranho", ["publicador"])
    assert client.get(rota("agenda-avisar-avaliadores")).status_code in (403, 404)
    assert client.post(rota("agenda-avisar-avaliadores")).status_code in (403, 404)


def test_as_telas_dos_avisos_mostram_o_membro(cena, rota, edital_a):
    """A lista e a página do aviso da 066, com destinatário que não é inscrição."""
    confirmar(cena, rota)
    aviso = Aviso.objects.get(origem=nomes.PROGRAMACAO)
    lista = cena.get(reverse("interface:avisos-do-edital", args=[edital_a.id])).content.decode()
    assert "Programação de quem avalia" in lista
    pagina = cena.get(reverse("interface:aviso", args=[aviso.id])).content.decode()
    assert "<td>ana</td>" in pagina and "nome_do_candidato" not in pagina
    assert "Interromper o envio" in pagina and "Tentar de novo" not in pagina
    reenvio = reverse("interface:aviso-reenviar", args=[aviso.id]) + "?motivo=REENVIO_DE_FALHAS"
    assert "se reenvia pela agenda publicada" in cena.get(reenvio, follow=True).content.decode()


def test_a_trilha_tem_o_nome_dos_dois_atos():
    from processo_seletivo.avaliacoes.application import aviso_da_programacao as app

    assert OPERACOES[app.OPERACAO_AVISAR] == "Aviso da programação a quem avalia"
    assert app.OPERACAO_REENVIAR in OPERACOES
