"""O convite para acompanhar as inscrições de um Edital (233)."""

import logging
import re
from datetime import timedelta

import pytest
from django.core import mail
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.captacao import acesso, convites, leitura, mensagem
from processo_seletivo.captacao.models import ConviteParaAcompanhar
from processo_seletivo.comissoes.models import Funcao
from processo_seletivo.identidade.models import DesafioDeAcesso
from processo_seletivo.interface.relatorio_trilha import posteriores
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application import atendimento
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.shared.observability import JsonFormatter
from tests.conftest import ator_institucional
from tests.fixtures.captacao import entrar_como_televisao, inscrever, oferta, publicar
from tests.fixtures.comissao import constituir
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CENTRAL = reverse("interface:central-de-captacao")
DADOS = reverse("interface:central-de-captacao-dados")
EMAIL = "coordenacao@programa.es.gov.br"


@pytest.fixture(autouse=True)
def _seletor(seletor_ligado):
    """Sem o seletor de identidade, a gestão devolve 503 antes de qualquer autorização."""


@pytest.fixture
def gestor():
    pessoa = Client()
    identificar(pessoa, "gestora", ["gestor"])
    return pessoa


@pytest.fixture
def editais(api_client, manager_headers):
    return {
        numero: publicar(api_client, manager_headers, numero, [oferta(f"Oferta {numero}")])
        for numero in ("28", "58", "91")
    }


def _tela(edital):
    return reverse("interface:central-de-captacao-quem-acompanha", args=[edital.pk])


def _convidar(pessoa, edital, email=EMAIL, nome="Coordenação da UnAC"):
    return pessoa.post(_tela(edital), {"nome": nome, "email": email})


def _link():
    return re.search(r"https?://[^/\s]+(/\S*convite/\S+)", mail.outbox[-1].body)[1]


def _codigo():
    return re.search(r"\b\d{6}\b", mail.outbox[-1].body)[0]


def _entrar(convidado, link):
    pedido = convidado.post(link)
    assert pedido.status_code == 302, pedido.content.decode()
    return convidado.post(pedido["Location"], {"codigo": _codigo()})


def _numeros(pessoa, **consulta):
    resposta = pessoa.get(DADOS, consulta)
    assert resposta.status_code == 200, resposta.content
    return [s["numero"] for s in resposta.json()["selecoes"]]


@pytest.fixture
def encerrado_ha(monkeypatch):
    """O fim das inscrições passou há tanto tempo. A versão publicada é imutável: troca-se o que se
    lê dela, nos dois módulos que leem o Cronograma."""
    real = convites.cronogramas_vigentes

    def aplicar(edital, ha):
        def lido(*, edital_ids, at):
            cronogramas = real(edital_ids=edital_ids, at=at)
            for evento in cronogramas.get(edital.pk, []):
                if evento.get("isRegistrationPeriod"):
                    evento["endAt"] = (timezone.now() - ha).isoformat()
            return cronogramas

        for modulo in (convites, leitura):
            monkeypatch.setattr(modulo, "cronogramas_vigentes", lido)

    return aplicar


# --- Do convite ao painel -------------------------------------------------------------------------


def test_do_convite_ao_painel(gestor, editais, client):
    """FR-13502, FR-13503, FR-13504: só o Edital do convite, e só com o código."""
    resposta = _convidar(gestor, editais["28"])
    assert resposta.status_code == 302
    assert f"Convite enviado para {EMAIL}" in gestor.get(_tela(editais["28"])).content.decode()
    assert mail.outbox[-1].to == [EMAIL]
    assert "28/2026" in mail.outbox[-1].subject
    contato = atendimento.contato_vigente(editais["28"].pk).email
    assert contato and mail.outbox[-1].reply_to == [contato], "a dúvida vai ao contato do Edital"
    link = _link()

    pagina = client.get(link)
    assert pagina.status_code == 200
    assert "c•••@programa.es.gov.br" in pagina.content.decode()
    assert EMAIL not in pagina.content.decode()
    assert len(mail.outbox) == 1, "abrir o link não envia o código"
    assert client.get(DADOS).status_code == 403

    entrada = _entrar(client, link)

    assert (entrada.status_code, entrada["Location"]) == (302, CENTRAL)
    assert mail.outbox[-1].to == [EMAIL]
    assert "não repasse este código" in mail.outbox[-1].body
    assert _numeros(client) == ["28"]
    assert _numeros(client, editais="58/2026", unidade="cefor") == []
    painel = client.get(CENTRAL).content.decode()
    assert "Acesso pessoal de Coordenação da UnAC" in painel
    assert "Voltar à gestão" not in painel
    assert client.get(reverse("interface:lista")).status_code == 302, "não entra na gestão"
    assert ConviteParaAcompanhar.objects.get().entrou_em is not None


def test_o_mesmo_email_acompanha_varios_editais_num_painel_so(gestor, editais, client):
    """FR-13501: um código basta, e o convite que chega depois aparece sozinho."""
    _convidar(gestor, editais["28"])
    _entrar(client, _link())
    assert _numeros(client) == ["28"]

    _convidar(gestor, editais["58"], email=EMAIL.upper())

    assert _numeros(client) == ["28", "58"]
    assert client.get(_link())["Location"] == CENTRAL, "o segundo link não pede outro código"


def test_o_link_encaminhado_nao_abre_e_o_codigo_vai_ao_convidado(gestor, editais, client):
    """FR-13504."""
    _convidar(gestor, editais["28"])
    link = _link()
    _entrar(client, link)

    outra = Client()
    assert outra.get(DADOS).status_code == 403
    assert outra.get(link).status_code == 200


def test_o_codigo_errado_diz_quantas_restam_e_o_esgotado_nao_vale(gestor, editais, client):
    _convidar(gestor, editais["28"])
    pedido = client.post(_link())["Location"]
    certo = _codigo()
    errado = f"{(int(certo) + 1) % 1_000_000:06d}"

    assert "seis dígitos" in client.post(pedido, {"codigo": "12"}).content.decode()
    assert "restantes: 4" in client.post(pedido, {"codigo": errado}).content.decode()
    for _ in range(4):
        client.post(pedido, {"codigo": errado})
    recusa = client.post(pedido, {"codigo": certo}).content.decode()
    assert "não vale mais" in recusa
    assert client.get(DADOS).status_code == 403


def test_o_codigo_de_um_email_nao_entra_por_outro(gestor, editais, client):
    _convidar(gestor, editais["28"])
    client.post(_link())
    codigo = _codigo()
    _convidar(gestor, editais["58"], email="outra@exemplo.br")

    client.post(f"{_link()}/codigo", {"codigo": codigo})

    assert client.get(DADOS).status_code == 403


def test_o_codigo_vale_pelo_link_de_qualquer_convite_do_mesmo_email(gestor, editais, client):
    """FR-13501: os dois links abertos no mesmo minuto, e um código só."""
    _convidar(gestor, editais["28"])
    primeiro = _link()
    _convidar(gestor, editais["58"])
    segundo = _link()
    client.post(primeiro)
    codigo = _codigo()

    pedido = client.post(segundo)

    assert client.post(pedido["Location"], {"codigo": codigo})["Location"] == CENTRAL
    assert _numeros(client) == ["28", "58"]


def _correio_que_falha(monkeypatch):
    def entregar(*, para, mensagem, contato=""):
        raise OSError(f"recusado: {para}")

    monkeypatch.setattr("processo_seletivo.identidade.application.mensagem.entregar", entregar)


def test_a_tela_nao_diz_que_enviou_o_codigo_que_nao_saiu(gestor, editais, client, monkeypatch):
    """EC-7: nem na primeira vez, nem no clique seguinte, dentro do minuto de espera."""
    _convidar(gestor, editais["28"])
    link = _link()
    _correio_que_falha(monkeypatch)

    assert "não saiu" in client.post(link).content.decode()
    outra_vez = client.post(link)

    assert outra_vez.status_code == 200
    assert "Não enviamos outro código agora" in outra_vez.content.decode()


def test_o_codigo_que_nao_sai_nao_leva_o_email_ao_log(gestor, editais, client, monkeypatch):
    """FR-13509: a resposta do servidor de correio repete o destinatário."""
    _convidar(gestor, editais["28"])
    link = _link()
    _correio_que_falha(monkeypatch)
    linhas = []
    registro = logging.getLogger("processo_seletivo.identidade")
    leitor = logging.Handler()
    leitor.emit = lambda evento: linhas.append(JsonFormatter().format(evento))
    registro.addHandler(leitor)
    try:
        client.post(link)
    finally:
        registro.removeHandler(leitor)

    assert any("OSError" in linha for linha in linhas)
    assert EMAIL not in "".join(linhas)


def test_o_codigo_ja_usado_nao_e_anunciado_de_novo(gestor, editais, client):
    """EC-7: entrou no celular e, no mesmo minuto, tenta no computador."""
    _convidar(gestor, editais["28"])
    link = _link()
    _entrar(client, link)

    assert "Não enviamos outro código agora" in Client().post(link).content.decode()


def test_retirado_e_reconvidado_o_aparelho_antigo_pede_outro_codigo(gestor, editais, client):
    """FR-13505: retira-se e convida-se de novo para deixar de fora quem ficou com o código."""
    _convidar(gestor, editais["28"])
    _convidar(gestor, editais["58"])
    _entrar(client, _link())
    convite = ConviteParaAcompanhar.objects.get(edital=editais["28"])
    gestor.post(
        reverse(
            "interface:central-de-captacao-convite-retirar", args=[editais["28"].pk, convite.pk]
        )
    )
    _convidar(gestor, editais["28"])
    novo = _link()

    assert _numeros(client) == ["58"]
    assert "Enviar o código" in client.get(novo).content.decode()

    DesafioDeAcesso.objects.update(criado_em=timezone.now() - timedelta(minutes=2))
    _entrar(client, novo)
    assert _numeros(client) == ["28", "58"]


def test_depois_de_sete_dias_o_codigo_e_pedido_de_novo(gestor, editais, client, monkeypatch):
    """FR-13504."""
    _convidar(gestor, editais["28"])
    link = _link()
    _entrar(client, link)

    monkeypatch.setattr(acesso, "VALIDADE_DO_CODIGO", timedelta(0))

    assert client.get(DADOS).status_code == 403
    assert client.get(CENTRAL)["Location"] == link
    assert "Enviar o código" in client.get(link).content.decode()


def test_sair_esquece_o_aparelho(gestor, editais, client):
    """FR-13508."""
    _convidar(gestor, editais["28"])
    link = _link()
    _entrar(client, link)

    saida = client.post(reverse("interface:central-de-captacao-sair"))

    assert saida["Location"] == link
    assert client.get(DADOS).status_code == 403


def test_muitos_pedidos_de_codigo_sao_recusados_com_o_prazo(gestor, editais, client, monkeypatch):
    from processo_seletivo.identidade.application import desafio

    monkeypatch.setattr(desafio, "LIMITE_POR_ENDERECO", 1)
    _convidar(gestor, editais["28"])
    link = _link()
    client.post(link)

    assert "muitos códigos" in client.post(link).content.decode()


# --- Retirar e vencer -----------------------------------------------------------------------------


def test_retirar_vale_na_consulta_seguinte_e_so_naquele_edital(gestor, editais, client):
    """FR-13505."""
    _convidar(gestor, editais["28"])
    link = _link()
    _convidar(gestor, editais["58"])
    _entrar(client, link)
    convite = ConviteParaAcompanhar.objects.get(edital=editais["28"])

    gestor.post(
        reverse(
            "interface:central-de-captacao-convite-retirar", args=[editais["28"].pk, convite.pk]
        )
    )
    assert _numeros(client) == ["58"]
    tela = gestor.get(_tela(editais["28"])).content.decode()
    assert "Acessos retirados" in tela and "Ninguém foi convidado" in tela

    outro = ConviteParaAcompanhar.objects.get(edital=editais["58"])
    gestor.post(
        reverse("interface:central-de-captacao-convite-retirar", args=[editais["58"].pk, outro.pk])
    )
    assert client.get(DADOS).status_code == 403
    assert "Este acesso terminou" in client.get(CENTRAL, follow=True).content.decode()
    assert len(mail.outbox) == 3
    client.post(link)
    assert len(mail.outbox) == 3, "a quem perdeu o acesso não se manda código"

    assert _convidar(gestor, editais["28"]).status_code == 302, "retirado, pode ser convidado"


def test_a_encerrada_continua_por_trinta_dias_menos_na_televisao(
    gestor, editais, client, encerrado_ha
):
    """FR-13506."""
    _convidar(gestor, editais["28"])
    link = _link()
    perfil = VersaoConsolidada.objects.get(edital=editais["28"]).content["profiles"][0]["id"]
    inscrever(editais["28"], perfil, 7)
    _entrar(client, link)

    encerrado_ha(editais["28"], timedelta(days=29))
    retrato = client.get(DADOS).json()
    assert [s["periodo"]["estado"] for s in retrato["selecoes"]] == ["encerrado"]
    totais = retrato["totais"]
    assert (totais["inscricoes"], totais["abertas"], totais["encerradas"]) == (7, 0, 1)
    televisao = Client()
    entrar_como_televisao(televisao)
    assert _numeros(gestor) == ["58", "91", "28"], "ao gestor também, depois das abertas"
    assert _numeros(televisao) == ["58", "91"]
    da_unidade = gestor.get(DADOS).json()["totais"]
    assert (da_unidade["abertas"], da_unidade["encerradas"]) == (2, 1)
    assert da_unidade["inscricoes"] == 7, "o total é o do que está na tela"

    encerrado_ha(editais["28"], timedelta(days=31))
    assert client.get(DADOS).status_code == 403
    assert _numeros(gestor) == ["58", "91"]
    assert "Este acesso terminou" in client.get(link).content.decode()
    tela = gestor.get(_tela(editais["28"]))
    assert "Tiveram acesso" in tela.content.decode()
    assert _convidar(gestor, editais["28"], email="tarde@exemplo.br").status_code == 409


def test_o_edital_encerrado_sai_do_painel(gestor, editais, client):
    """EC-4: o ato de encerrar o Edital, e não o fim das inscrições."""
    _convidar(gestor, editais["28"])
    _convidar(gestor, editais["58"])
    _entrar(client, _link())
    editais["28"].refresh_from_db()

    Edital.objects.filter(pk=editais["28"].pk).update(
        status=Edital.Status.ENCERRADO, revision=editais["28"].revision + 1
    )

    assert _numeros(client) == ["58"]


def test_quem_tambem_e_da_gestao_ve_a_soma(gestor, editais, client):
    """EC-5: a unidade de um lado, o convite do outro."""
    _convidar(gestor, editais["28"])
    link = _link()
    identificar(client, "diretora", ["captacao"], escopo="outra-unidade")
    assert _numeros(client) == []

    _entrar(client, link)

    assert _numeros(client) == ["28"]
    assert "Voltar à gestão" in client.get(CENTRAL).content.decode()


# --- Quem convida ---------------------------------------------------------------------------------


@pytest.mark.parametrize("papel", ["elaborador", "publicador", "auditor", "captacao"])
def test_so_convida_quem_gere_a_comissao(editais, papel):
    """FR-13500."""
    pessoa = Client()
    identificar(pessoa, f"alguem-{papel}", [papel])
    assert pessoa.get(_tela(editais["28"])).status_code == 403
    assert _convidar(pessoa, editais["28"]).status_code == 403
    assert not ConviteParaAcompanhar.objects.exists() and mail.outbox == []


def test_a_presidencia_convida_e_acompanha_so_os_editais_dela(editais):
    """FR-13500, FR-13507: sem a permissão e sem convite."""
    constituir(
        ator_institucional("gestora", "comissao:gerir"),
        editais["28"].processo,
        [("paula", Funcao.PRESIDENTE), ("marcos", Funcao.MEMBRO)],
    )
    paula, marcos = Client(), Client()
    identificar(paula, "paula", ["elaborador"])
    identificar(marcos, "marcos", ["elaborador"])

    assert _numeros(paula) == ["28"]
    assert "Voltar à gestão" in paula.get(CENTRAL).content.decode()
    assert _convidar(paula, editais["28"]).status_code == 302
    assert _convidar(paula, editais["58"]).status_code == 403
    assert marcos.get(DADOS).status_code == 403
    assert marcos.get(CENTRAL).status_code == 403


def test_de_outra_unidade_o_edital_nao_existe(editais):
    pessoa = Client()
    identificar(pessoa, "gestora", ["gestor"], escopo="outra-unidade")
    assert pessoa.get(_tela(editais["28"])).status_code == 404


def test_sem_login_a_tela_de_quem_convida_leva_a_entrada(client, editais):
    assert client.get(_tela(editais["28"]))["Location"].startswith(reverse("interface:identificar"))


@pytest.mark.parametrize(
    "nome, email, status, frase",
    [
        ("", EMAIL, 422, "Informe o nome"),
        ("Ana", "sem-arroba", 422, "e-mail válido"),
        ("Ana", "ana@exemplo.br\nBcc: x@exemplo.br", 422, "e-mail válido"),
    ],
)
def test_o_formulario_recusado_diz_por_que_e_guarda_o_digitado(
    gestor, editais, nome, email, status, frase
):
    resposta = _convidar(gestor, editais["28"], email=email, nome=nome)
    assert resposta.status_code == status
    assert frase in resposta.content.decode()
    assert mail.outbox == []


def test_o_mesmo_email_nao_e_convidado_duas_vezes_no_mesmo_edital(gestor, editais):
    _convidar(gestor, editais["28"])
    repetido = _convidar(gestor, editais["28"], email=f" {EMAIL.upper()} ")
    assert repetido.status_code == 409
    assert "já tem acesso" in repetido.content.decode()
    assert len(mail.outbox) == 1


def test_o_email_que_nao_sai_nao_desfaz_o_convite_e_pode_ser_reenviado(
    gestor, editais, monkeypatch, caplog
):
    """FR-13503."""
    real = mensagem.EmailMultiAlternatives.send

    def falhar(self, **_):
        raise OSError(f"recusado: {EMAIL}")

    monkeypatch.setattr(mensagem.EmailMultiAlternatives, "send", falhar)
    _convidar(gestor, editais["28"])
    tela = gestor.get(_tela(editais["28"])).content.decode()
    assert "O e-mail não saiu" in tela
    assert EMAIL not in caplog.text

    monkeypatch.setattr(mensagem.EmailMultiAlternatives, "send", real)
    convite = ConviteParaAcompanhar.objects.get()
    gestor.post(
        reverse(
            "interface:central-de-captacao-convite-reenviar", args=[editais["28"].pk, convite.pk]
        )
    )
    assert mail.outbox[-1].to == [EMAIL]
    convite.refresh_from_db()
    assert convite.enviado_em is not None


def test_a_trilha_diz_quem_convidou_e_nao_leva_nome_nem_email(gestor, editais):
    """FR-13509."""
    _convidar(gestor, editais["28"])
    convite = ConviteParaAcompanhar.objects.get()
    gestor.post(
        reverse(
            "interface:central-de-captacao-convite-retirar", args=[editais["28"].pk, convite.pk]
        )
    )
    atos = RegistroAuditoria.objects.filter(operation__startswith="acompanhamento.").order_by("pk")
    assert {a.operation for a in atos} == {"acompanhamento.convidar", "acompanhamento.retirar"}
    for ato in atos:
        assert (ato.actor_subject, ato.aggregate_id) == ("gestora", editais["28"].pk)
        assert ato.detalhe == {"convite": str(convite.pk)}
    auditor = Client()
    identificar(auditor, "auditor", ["auditor"])
    tela = auditor.get(reverse("interface:auditoria", args=[editais["28"].pk])).content.decode()
    assert "Convite para acompanhar as inscrições" in tela
    assert "Retirada de acesso ao acompanhamento das inscrições" in tela
    # Acesso a um painel não é registro do certame: o relatório do Edital não o conta (099).
    desde = min(ato.occurred_at for ato in atos) - timedelta(milliseconds=1)
    assert posteriores(editais["28"], desde, timezone.now()) == []


def test_o_centro_do_edital_leva_ao_convite_quem_convida(gestor, editais, settings):
    """FR-13500, e nada com a central desligada (FR-13510)."""
    detalhe = reverse("interface:detalhe", args=[editais["28"].pk])
    assert _tela(editais["28"]) in gestor.get(detalhe).content.decode()
    auditor = Client()
    identificar(auditor, "auditor", ["auditor"])
    assert _tela(editais["28"]) not in auditor.get(detalhe).content.decode()

    settings.CENTRAL_DE_CAPTACAO = False
    assert _tela(editais["28"]) not in gestor.get(detalhe).content.decode()
    for rota in (
        _tela(editais["28"]),
        reverse("interface:central-de-captacao-convite", args=[editais["28"].pk]),
    ):
        assert gestor.get(rota).status_code == 404


def test_o_convite_que_nao_existe_e_404(client):
    inexistente = "00000000-0000-4000-8000-000000000000"
    for rota in ("central-de-captacao-convite", "central-de-captacao-convite-codigo"):
        assert client.get(reverse(f"interface:{rota}", args=[inexistente])).status_code == 404
