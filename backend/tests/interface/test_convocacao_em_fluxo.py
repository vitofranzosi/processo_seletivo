"""A tela da convocação como fluxo: a prévia antes do botão, o gesto, e o que deixou de pedir (050).

**O que só a tela prova é o que aparece antes do ato** (`UX-100` a `UX-104`): quem será alcançado,
com que espécie, de onde veio cada valor, e que abrir a página não pratica nada.
"""

import re
from datetime import timedelta
from html.parser import HTMLParser
from unittest import mock

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.application import fluxo
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from tests.fixtures.atendimento import pagina_da_unica
from tests.fixtures.convocacao import convocar, montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.documentos_da_convocacao import documentos_do_bolsista
from tests.fixtures.edital import PROFILE_ID
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

VENCIMENTO = (timezone.localtime() + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M")


@pytest.fixture
def cenario_da_tela(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """Duas vagas, dois titulares e uma suplente — o recorte do 77/2026."""
    return montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="interface-050",
        geral=2,
        cut=regra(surplusCount=1),
        # **O Edital pede um documento na convocação** (211): sem exigência nenhuma, o vencimento
        # não prova nada, e o gesto dos vencidos não alcança ninguém.
        documentos=documentos_do_bolsista(),
    )


def abrir(client, edital):
    return client.get(reverse("interface:convocacao", args=[edital.id, MARCO])).content.decode()


def previa(edital):
    return fluxo.previa_dos_titulares(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO)


def conferir_titulares(client, edital, assinatura, **extra):
    """A primeira etapa do gesto (140, FR-4800): a conferência, que não pratica nada."""
    dados = {"alcance": assinatura, "chave": "tela-titulares", "vencimento": VENCIMENTO, **extra}
    return client.post(reverse("interface:convocar-titulares", args=[edital.id, MARCO]), dados)


class _Formulario(HTMLParser):
    """O que o navegador enviaria do formulário da conferência: ocultos, digitados e marcados."""

    def __init__(self):
        super().__init__()
        self.campos, self._dentro, self._texto, self._lista = {}, False, None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self._dentro = "confirmar" in (a.get("class") or "").split()
        if not self._dentro:
            return
        if tag == "input" and a.get("name"):
            if a.get("type") not in ("radio", "checkbox") or "checked" in a:
                self.campos[a["name"]] = a.get("value") or ""
        elif tag == "textarea":
            self._texto = a["name"]
            self.campos[a["name"]] = ""
        elif tag == "select":
            self._lista = a["name"]
            self.campos.setdefault(a["name"], "")
        elif tag == "option" and self._lista and "selected" in a:
            self.campos[self._lista] = a.get("value") or ""

    def handle_endtag(self, tag):
        if tag == "form":
            self._dentro = False
        elif tag == "textarea":
            self._texto = None
        elif tag == "select":
            self._lista = None

    def handle_data(self, dado):
        if self._texto:
            self.campos[self._texto] += dado


def campos_da_conferencia(resposta):
    """Os campos do formulário da conferência, como o navegador os enviaria."""
    leitor = _Formulario()
    leitor.feed(resposta.content.decode())
    return leitor.campos


def postar_titulares(client, edital, assinatura, **extra):
    """O gesto inteiro: a conferência, e a confirmação nela (140, FR-4800, FR-4809).

    Sem botão de confirmar — a conferência recusou —, devolve a própria conferência.
    """
    conferencia = conferir_titulares(client, edital, assinatura, **extra)
    assert conferencia.status_code == 200
    if 'name="texto_conferido"' not in conferencia.content.decode():
        return conferencia
    return client.post(
        reverse("interface:convocar-titulares", args=[edital.id, MARCO]),
        {**campos_da_conferencia(conferencia), "etapa": "confirmar"},
    )


def postar_chamada(client, url, dados):
    """A chamada individual inteira: a conferência, e a confirmação nela (152, FR-5810, FR-5816).

    Sem botão de confirmar — a conferência recusou —, devolve a própria conferência.
    """
    conferencia = client.post(url, dados)
    if conferencia.status_code != 200 or 'name="texto_conferido"' not in (
        conferencia.content.decode()
    ):
        return conferencia
    return client.post(url, {**campos_da_conferencia(conferencia), "etapa": "confirmar"})


def test_a_previa_declara_o_alcance_antes_do_botao_e_nao_pratica_nada(
    client, seletor_ligado, cenario_da_tela
):
    """`UX-100`, `UX-101`, `UX-102`: a contagem, a espécie com a origem, e quem fica de fora."""
    edital, _, _ = cenario_da_tela
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital)

    assert "2 pessoas serão convocadas" in pagina
    assert "Conferir antes de convocar as 2" in pagina
    assert "na ordem da fila" in pagina
    assert "é suplente, e a convocação dela é individual." in pagina
    assert "derivado do Edital e dos atos desta lista" in pagina
    assert Convocacao.objects.count() == 0


def test_o_gesto_convoca_e_conta_o_que_a_comunicacao_fez(client, seletor_ligado, cenario_da_tela):
    """`UX-103`: quantas nasceram e quantas comunicações saíram — e nunca "recebida"."""
    edital, _, _ = cenario_da_tela
    identificar(client, "carlos", ["gestor"])

    resposta = postar_titulares(client, edital, previa(edital)["assinatura"])
    pagina = client.get(resposta["Location"]).content.decode()

    assert Convocacao.objects.count() == 2
    assert len(mail.outbox) == 2
    assert "2 convocações feitas" in pagina
    assert "2 mensagens de convocação enviadas" in pagina
    for proibida in ("recebida em", "recebido em", "entregue em"):
        assert proibida not in pagina.lower()


def test_a_recusa_por_alcance_mudado_mostra_o_alcance_de_agora(
    client, seletor_ligado, cenario_da_tela, gestor
):
    """`UX-104`: a recusa diz a razão, e a volta leva à prévia recalculada.

    Desde a `140` a recusa chega já na conferência (FR-4810), sem botão de confirmar.
    """
    edital, _, _ = cenario_da_tela
    assinatura = previa(edital)["assinatura"]
    convocar(edital, gestor, previa(edital)["pessoas"][0]["id"], idempotency_key="no-meio")
    identificar(client, "carlos", ["gestor"])

    resposta = postar_titulares(client, edital, assinatura)

    assert "mudou desde que a tela foi aberta" in resposta.content.decode()
    assert 'name="texto_conferido"' not in resposta.content.decode()
    assert "1 pessoa será convocada" in abrir(client, edital)
    assert Convocacao.objects.count() == 1


def test_a_chamada_individual_nao_pergunta_a_especie_e_ja_comunica(
    client, seletor_ligado, cenario_da_tela
):
    """`FR-867`, `FR-870`, `FR-871`: sem seletor de espécie, fundamento por extenso, e o envio."""
    edital, _, _ = cenario_da_tela
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital)
    assert 'name="especie"' not in pagina.split('id="regularizar"')[0]
    # O rótulo diz quem lê o fundamento desde a `125` (FR-3991).
    assert "O candidato lerá este fundamento, para vaga inicial" in pagina

    pessoa = previa(edital)["pessoas"][0]["id"]
    postar_chamada(
        client,
        reverse("interface:convocar", args=[edital.id, MARCO]),
        {"inscricao": pessoa, "vencimento": VENCIMENTO, "chave": "individual"},
    )

    convocacao = Convocacao.objects.get()
    assert convocacao.especie == nomes.VAGA_INICIAL
    assert convocacao.fundamento.startswith("Convocação para vaga inicial")
    assert len(mail.outbox) == 1


def test_o_gesto_dos_vencidos_aparece_e_registra_um_por_pessoa(
    client, seletor_ligado, cenario_da_tela, gestor
):
    """US3 na tela: a lista das vencidas, o botão com o número, e o resultado com a apuração."""
    edital, _, _ = cenario_da_tela
    fluxo.convocar_titulares(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        alcance_confirmado=previa(edital)["assinatura"],
        idempotency_key="vencidos-tela",
        vencimento=timezone.now() + timedelta(hours=1),
    )
    identificar(client, "carlos", ["gestor"])
    assert "Conferir o não atendimento" not in abrir(client, edital)

    adiante = timezone.now() + timedelta(hours=2)
    with mock.patch("django.utils.timezone.now", return_value=adiante):
        pagina = abrir(client, edital)
        url = reverse("interface:nao-atendimento-dos-vencidos", args=[edital.id, MARCO])
        assert f'<a class="acao" href="{url}">Conferir o não atendimento das 2</a>' in pagina
        # O link abre a conferência, e só o botão dela registra (211, FR-11518; 216, FR-12140).
        conferencia = client.get(url).content.decode()
        assert not DesfechoDaConvocacao.objects.exists()
        painel = conferencia.split('class="painel-do-lote"')[1].split("</form>")[0]
        dados = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', painel))
        resposta = client.post(url, {**dados, "etapa": "confirmar"})
        pagina = client.get(resposta["Location"]).content.decode()

    assert DesfechoDaConvocacao.objects.filter(especie=nomes.NAO_ATENDIMENTO).count() == 2
    assert "2 desfechos de não atendimento registrados" in pagina
    assert "A apuração seguinte deste recorte foi emitida no mesmo ato" in pagina


def test_as_comunicacoes_que_falharam_sao_reemitidas_num_gesto(
    client, seletor_ligado, cenario_da_tela, gestor
):
    """`FR-874`: a falha fica na lista das pendentes, e um botão as emite de novo."""
    edital, _, _ = cenario_da_tela
    with mock.patch(
        "processo_seletivo.convocacao.application.comunicar.EmailMultiAlternatives.send",
        side_effect=ConnectionError("smtp"),
    ):
        fluxo.convocar_titulares(
            actor=gestor,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            perfil_id=PROFILE_ID,
            marco_id=MARCO,
            alcance_confirmado=previa(edital)["assinatura"],
            idempotency_key="falhou",
        )
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital)
    assert "Enviar agora 2 mensagens de convocação" in pagina
    assinatura = fluxo.previa_das_pendentes(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO)[
        "assinatura"
    ]
    resposta = client.post(
        reverse("interface:emitir-pendentes", args=[edital.id, MARCO]),
        {"alcance": assinatura, "chave": "reemitir"},
    )
    pagina = client.get(resposta["Location"]).content.decode()

    assert len(mail.outbox) == 2
    assert "2 mensagens de convocação enviadas" in pagina
    assert "Mensagens de convocação que ainda não saíram" not in pagina


def test_o_suplente_so_e_chamado_pela_chamada_individual_com_especie_derivada(
    client, seletor_ligado, cenario_da_tela, gestor
):
    """US5: a vaga disponível é chamada uma a uma, com a espécie que a posição determina."""
    edital, _, _ = cenario_da_tela
    fluxo.convocar_titulares(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        alcance_confirmado=previa(edital)["assinatura"],
        idempotency_key="suplente",
    )
    primeira = Convocacao.objects.order_by("criado_em").first()
    from processo_seletivo.convocacao.application.desfechar import desfechar

    desfechar(
        actor=gestor,
        processo_id=edital.processo_id,
        convocacao_id=primeira.id,
        especie=nomes.DESISTENCIA_EXPRESSA,
        fundamento="Desistiu por escrito.",
        idempotency_key="suplente-desiste",
        correlation_id="teste",
    )
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital)

    assert "Há 1 vaga disponível após desistência." in pagina and "Há suplente na fila." in pagina
    assert "Convocar o próximo suplente" in pagina
    assert "para vaga disponível (próxima da fila)" in pagina
    assert "vaga que vagou" not in pagina


def test_a_confirmacao_do_desfecho_anuncia_a_apuracao_seguinte(
    client, seletor_ligado, cenario_da_tela, gestor
):
    """`FR-890`, Constituição 1.2.0 (Princípio IV): o que o desfecho materializa é dito antes."""
    edital, _, _ = cenario_da_tela
    convocar(edital, gestor, previa(edital)["pessoas"][0]["id"], idempotency_key="anuncia")
    identificar(client, "carlos", ["gestor"])

    pagina = pagina_da_unica(client, edital)

    assert "a apuração seguinte é emitida no mesmo ato, com o seu nome como autor" in pagina
