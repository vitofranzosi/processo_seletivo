"""O link com que uma TV abre a central: quem cria, o que alcança e quando deixa de valer (234)."""

import logging
import re
from datetime import timedelta

import pytest
from django.contrib.sessions.models import Session
from django.core import mail
from django.db import connection
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.captacao import acesso, televisoes
from processo_seletivo.captacao.models import Televisao
from processo_seletivo.comissoes.models import Funcao
from processo_seletivo.interface.identidade import PAPEIS
from tests.conftest import ator_institucional
from tests.fixtures.captacao import criar_tv, entrar_como_televisao, oferta, publicar
from tests.fixtures.comissao import constituir
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CENTRAL = reverse("interface:central-de-captacao")
DADOS = reverse("interface:central-de-captacao-dados")
TVS = reverse("interface:central-de-captacao-tvs")
LINK = re.compile(r'id="endereco-da-tv">([^<]+)</code>')


@pytest.fixture(autouse=True)
def _seletor(seletor_ligado):
    """Sem o seletor de identidade, a gestão devolve 503 antes de qualquer autorização."""


def _pessoa(quem, papeis, **campos):
    pessoa = Client()
    identificar(pessoa, quem, papeis, **campos)
    return pessoa


@pytest.fixture
def gestor():
    return _pessoa("gestora", ["gestor"])


@pytest.fixture
def editais(api_client, manager_headers):
    return {
        numero: publicar(api_client, manager_headers, numero, [oferta(f"Oferta {numero}")])
        for numero in ("28", "58")
    }


def _criar(pessoa, nome="TV da direção", **campos):
    return pessoa.post(TVS, {"nome": nome, **campos})


def _link(resposta):
    assert resposta.status_code == 200, resposta.content.decode()
    return LINK.search(resposta.content.decode())[1]


def _ligar(link):
    """A TV: outro navegador, sem sessão da gestão."""
    tv = Client()
    entrada = tv.get(link)
    assert entrada.status_code == 302, entrada.content.decode()
    return tv


def _numeros(tv):
    resposta = tv.get(DADOS)
    assert resposta.status_code == 200
    return [s["numero"] for s in resposta.json()["selecoes"]]


def _rota(nome, tv):
    return reverse(f"interface:central-de-captacao-tv-{nome}", args=[tv.pk])


def _gerar_outro(pessoa, tv, link_de=None):
    return pessoa.post(_rota("gerar-outro", tv), {"link_de": (link_de or tv.link_de).isoformat()})


# --- Quem cria ------------------------------------------------------------------------------------


def test_so_o_gestor_tem_a_permissao():
    """FR-13600. A grafia é escrita nos dois lados, e nada no código os liga."""
    com_ela = {papel for papel, (_, lista) in PAPEIS.items() if televisoes.PERMISSAO in lista}
    assert com_ela == {"gestor"}


@pytest.mark.parametrize("papel", ["captacao", "elaborador", "auditor"])
def test_sem_a_permissao_nem_se_ve_nem_se_cria_nem_se_retira(papel):
    """FR-13600, FR-13613."""
    tv = criar_tv()
    pessoa = _pessoa("alguem", [papel])

    recusa = pessoa.get(TVS)
    assert recusa.status_code == 403
    assert "mostrar a central de captação numa TV" in recusa.content.decode()
    assert _criar(pessoa).status_code == 403
    assert _gerar_outro(pessoa, tv).status_code == 403
    assert pessoa.post(_rota("retirar", tv)).status_code == 403
    assert list(televisoes.em_vigor()) == [tv]
    if papel == "captacao":
        assert TVS not in pessoa.get(CENTRAL).content.decode()


def test_sem_login_a_tela_leva_a_entrada(client):
    tv = criar_tv()
    assert client.get(TVS).status_code == 302
    assert client.post(TVS, {"nome": "x"}).status_code == 302
    assert _gerar_outro(client, tv).status_code == 302
    assert client.post(_rota("retirar", tv)).status_code == 302
    assert Televisao.objects.get() == tv and tv.retirada_em is None


def test_a_central_leva_o_gestor_a_tela_e_desligada_ela_nao_existe(gestor, settings):
    """FR-13613."""
    tv = criar_tv()
    assert f'<a href="{TVS}">Mostrar numa TV</a>' in gestor.get(CENTRAL).content.decode()

    settings.CENTRAL_DE_CAPTACAO = False
    assert gestor.get(TVS).status_code == 404
    assert _criar(gestor).status_code == 404
    assert _gerar_outro(gestor, tv).status_code == 404
    assert gestor.post(_rota("retirar", tv)).status_code == 404


# --- Do link à TV ---------------------------------------------------------------------------------


def test_do_link_a_tv_com_os_editais_e_o_rodizio_escolhidos(gestor, editais):
    """FR-13604, FR-13605, FR-13607."""
    resposta = _criar(gestor, edital=[str(editais["58"].pk)], rodizio="1")
    assert "no-store" in resposta["Cache-Control"]
    link = _link(resposta)
    assert link.startswith(f"http://testserver{CENTRAL}?chave=")

    tv = _ligar(link)

    assert _numeros(tv) == ["58"]
    assert " data-rodizio" in tv.get(CENTRAL).content.decode()
    corpo = gestor.get(TVS).content.decode()
    assert "Edital 58/2026</td>" not in corpo and "Edital 58/2026<span" in corpo


def test_sem_escolher_a_tv_mostra_tambem_o_que_abrir_depois(
    gestor, editais, api_client, manager_headers
):
    """FR-13604."""
    tv = _ligar(_link(_criar(gestor)))
    assert _numeros(tv) == ["28", "58"]
    assert " data-rodizio" not in tv.get(CENTRAL).content.decode()

    publicar(api_client, manager_headers, "91", [oferta("Nova")])

    assert _numeros(tv) == ["28", "58", "91"]


def test_a_tela_so_oferece_os_editais_da_unidade_e_recusa_o_de_outra(editais):
    """FR-13601, FR-13604."""
    de_fora = _pessoa("de-fora", ["gestor"], escopo="outra-unidade")
    assert "28/2026" not in de_fora.get(TVS).content.decode()

    recusa = _criar(de_fora, edital=[str(editais["28"].pk)])

    assert recusa.status_code == 409
    assert Televisao.objects.count() == 0
    assert _numeros(_ligar(_link(_criar(de_fora)))) == []


def test_cada_unidade_so_alcanca_as_tvs_dela(gestor):
    """FR-13602."""
    tv = criar_tv(nome="TV da recepção")
    de_fora = _pessoa("de-fora", ["gestor"], escopo="outra-unidade")

    assert "TV da recepção" in gestor.get(TVS).content.decode()
    assert "TV da recepção" not in de_fora.get(TVS).content.decode()
    assert _gerar_outro(de_fora, tv).status_code == 404
    assert de_fora.post(_rota("retirar", tv)).status_code == 404
    assert televisoes.em_vigor().filter(resumo=tv.resumo).exists()


@pytest.mark.parametrize("nome", ["", "   ", "x" * 81])
def test_a_tv_sem_nome_que_sirva_e_recusada_e_o_formulario_fica(gestor, editais, nome):
    """FR-13603."""
    escolhido = str(editais["58"].pk)
    resposta = _criar(gestor, nome, edital=[escolhido])

    assert resposta.status_code == 422
    corpo = resposta.content.decode()
    assert "Dê um nome à TV" in corpo and "endereco-da-tv" not in corpo
    assert f'value="{escolhido}" checked' in corpo
    assert Televisao.objects.count() == 0


def test_recarregar_a_pagina_do_link_nao_cria_outra_tv_nem_o_mostra(gestor):
    """EC-1, FR-13603: o navegador repete o envio."""
    chave = _link(_criar(gestor, "TV da  direção ")).partition("chave=")[2]

    repetido = _criar(gestor)

    assert repetido.status_code == 409
    assert "gere outro" in repetido.content.decode()
    for corpo in (repetido.content.decode(), gestor.get(TVS).content.decode()):
        assert chave not in corpo
    assert Televisao.objects.count() == 1


# --- O segredo ------------------------------------------------------------------------------------


def test_a_chave_nao_fica_no_banco_na_sessao_no_log_nem_na_trilha(gestor, caplog):
    """FR-13605, FR-13612."""
    with caplog.at_level(logging.DEBUG):
        primeira = _link(_criar(gestor)).partition("chave=")[2]
        tv = _ligar(f"{CENTRAL}?chave={primeira}")
        tv.get(DADOS)
        segunda = _link(_gerar_outro(gestor, Televisao.objects.get())).partition("chave=")[2]
        recusa = tv.get(CENTRAL, {"chave": primeira})
        gestor.post(_rota("retirar", Televisao.objects.get()))

    assert recusa.status_code == 403
    assert primeira not in recusa.content.decode()
    assert re.fullmatch(f"[{televisoes.ALFABETO}]{{26}}", primeira) and primeira != segunda
    with connection.cursor() as cursor:
        cursor.execute("SELECT * FROM captacao_televisao")
        linhas = str(cursor.fetchall())
        cursor.execute("SELECT * FROM auditoria_registroauditoria")
        trilha = str(cursor.fetchall())
    sessoes = str([s.get_decoded() for s in Session.objects.all()])
    resumo = Televisao.objects.get().resumo
    assert resumo in linhas and resumo not in trilha
    for chave in (primeira, segunda):
        for onde in (linhas, trilha, sessoes, caplog.text):
            assert chave not in onde


def test_os_tres_atos_vao_a_trilha_da_unidade_com_o_nome_do_aparelho(gestor):
    """FR-13612."""
    _criar(gestor)
    tv = Televisao.objects.get()
    _gerar_outro(gestor, tv)
    gestor.post(_rota("retirar", tv))

    atos = RegistroAuditoria.objects.filter(operation__startswith="televisao.")
    assert [(a.operation, a.permission) for a in atos.order_by("occurred_at")] == [
        (f"televisao.{ato}", televisoes.PERMISSAO) for ato in ("criar", "trocar", "retirar")
    ]
    assert {str(a.detalhe) for a in atos} == {"{'nome': 'TV da direção'}"}
    pagina = _pessoa("auditora", ["auditor"]).get(reverse("interface:trilha-da-unidade"))
    corpo = pagina.content.decode()
    assert "TV da direção" in corpo
    for rotulo in ("Criação do link", "Troca do link", "Retirada do link"):
        assert rotulo in corpo


# --- Retirar e gerar outro ------------------------------------------------------------------------


def test_retirar_tira_uma_tv_e_deixa_as_outras(gestor, editais):
    """FR-13608, EC-2."""
    link = _link(_criar(gestor))
    direcao, recepcao = _ligar(link), Client()
    entrar_como_televisao(recepcao, nome="TV da recepção")
    tv = Televisao.objects.get(nome="TV da direção")

    assert gestor.post(_rota("retirar", tv)).status_code == 302

    assert direcao.get(DADOS).status_code == 403
    assert _numeros(recepcao) == ["28", "58"]
    recusa = Client().get(link)
    assert recusa.status_code == 403
    assert "Peça outro ao Gestor da unidade" in recusa.content.decode()
    tv.refresh_from_db()
    assert tv.retirada_por == "gestora" and tv.retirada_em is not None
    corpo = gestor.get(TVS).content.decode()
    assert "Links retirados" in corpo and "TV da direção" in corpo
    assert gestor.post(_rota("retirar", tv)).status_code == 404
    _link(_criar(gestor))  # o nome volta a servir


def test_gerar_outro_mata_o_anterior_e_guarda_as_escolhas(gestor, editais):
    """FR-13606."""
    antiga = _ligar(_link(_criar(gestor, edital=[str(editais["28"].pk)], rodizio="1")))
    _numeros(antiga)
    tv = Televisao.objects.get()
    assert tv.consultou_em is not None

    novo = _link(_gerar_outro(gestor, tv))

    assert antiga.get(DADOS).status_code == 403
    assert "Ainda não abriu este link" in gestor.get(TVS).content.decode()
    ligada = _ligar(novo)
    assert _numeros(ligada) == ["28"]
    assert " data-rodizio" in ligada.get(CENTRAL).content.decode()


def test_o_segundo_clique_em_gerar_outro_nao_mata_o_link_ja_copiado(gestor):
    """EC-7: o formulário diz qual link substitui."""
    tv = criar_tv()
    formulario = re.search(r'name="link_de" value="([^"]+)"', gestor.get(TVS).content.decode())[1]
    novo = _link(gestor.post(_rota("gerar-outro", tv), {"link_de": formulario}))

    repetido = gestor.post(_rota("gerar-outro", tv), {"link_de": formulario})

    assert repetido.status_code == 409
    assert "já tinha sido trocado" in repetido.content.decode()
    assert _ligar(novo).get(DADOS).status_code == 200
    assert gestor.post(_rota("gerar-outro", tv), {"link_de": "ontem"}).status_code == 409
    assert gestor.get(_rota("gerar-outro", tv))["Location"] == TVS


def test_a_consulta_com_o_link_antigo_nao_conta_para_o_novo(gestor):
    """FR-13606: a TV consultava no instante da troca."""
    lida_antes = criar_tv()
    _link(_gerar_outro(gestor, lida_antes))

    televisoes.registrar_consulta(lida_antes, timezone.now())

    assert Televisao.objects.get().consultou_em is None


def test_o_navegador_que_abriu_uma_tv_mostra_a_pessoa_os_editais_dela(gestor, editais):
    """EC-8: por convite e pela presidência, e a TV continua para quem não é ninguém ali."""
    link = _link(_criar(gestor, edital=[str(editais["58"].pk)]))
    navegador = _ligar(link)
    assert _numeros(navegador) == ["58"]

    acompanhar = reverse("interface:central-de-captacao-quem-acompanha", args=[editais["28"].pk])
    gestor.post(acompanhar, {"nome": "Coordenação", "email": "coordenacao@exemplo.br"})
    convite = re.search(r"https?://[^/\s]+(/\S*convite/\S+)", mail.outbox[-1].body)[1]
    pedido = navegador.post(convite)
    codigo = re.search(r"\b\d{6}\b", mail.outbox[-1].body)[0]
    navegador.post(pedido["Location"], {"codigo": codigo})

    assert _numeros(navegador) == ["28"]
    assert "Acesso pessoal de Coordenação" in navegador.get(CENTRAL).content.decode()
    navegador.post(reverse("interface:central-de-captacao-sair"))
    assert _numeros(navegador) == ["58"], "quem saiu foi a pessoa, e não a TV"

    constituir(
        ator_institucional("gestora", "comissao:gerir"),
        editais["28"].processo,
        [("paula", Funcao.PRESIDENTE)],
    )
    identificar(navegador, "paula", ["elaborador"])
    assert _numeros(navegador) == ["28"]


# --- A última consulta ----------------------------------------------------------------------------


def test_a_ultima_consulta_se_registra_uma_vez_por_minuto_e_so_a_da_tv(gestor, client, editais):
    """FR-13610."""
    tv = entrar_como_televisao(client)
    outra = criar_tv("outrachavedetv234567899abc", nome="Outra")
    _numeros(client)
    tv.refresh_from_db()
    primeira = tv.consultou_em
    assert primeira is not None

    _numeros(client)
    tv.refresh_from_db()
    assert tv.consultou_em == primeira

    Televisao.objects.filter(pk=tv.pk).update(consultou_em=primeira - timedelta(minutes=2))
    _numeros(client)
    tv.refresh_from_db()
    assert tv.consultou_em >= primeira
    outra.refresh_from_db()
    assert outra.consultou_em is None

    antes = Televisao.objects.get(pk=tv.pk).consultou_em
    gestor.get(DADOS)
    assert Televisao.objects.get(pk=tv.pk).consultou_em == antes


def test_quem_criou_o_link_continua_vendo_como_pessoa_no_proprio_navegador(gestor, editais):
    """EC-4."""
    link = _link(_criar(gestor, edital=[str(editais["58"].pk)]))

    entrada = gestor.get(link)

    assert entrada.status_code == 302 and "chave" not in entrada["Location"]
    assert acesso.COOKIE not in entrada.cookies, "saindo da gestão, a central não fica aberta"
    assert "Voltar à gestão" in gestor.get(CENTRAL).content.decode()
    assert _numeros(gestor) == ["28", "58"]
    assert Televisao.objects.get().consultou_em is None


def test_a_tela_diz_que_tv_e_um_aparelho_e_onde_ela_pode_ficar(gestor):
    """FR-13611."""
    corpo = gestor.get(TVS).content.decode()

    assert "TV é um aparelho na parede da sala, e não uma pessoa" in corpo
    assert "Só em lugar de acesso restrito à equipe" in corpo
    assert "sem login" in _criar(gestor).content.decode()


def test_a_instrucao_nao_manda_favoritar_depois_de_abrir(gestor):
    """FR-13611: aberta a página, a chave já saiu do endereço."""
    corpo = _criar(gestor).content.decode()

    assert "este endereço inteiro como página inicial" in corpo
    assert "Não favorite a página depois de aberta" in corpo


def test_o_edital_escolhido_que_encerrou_sai_da_tela_sem_virar_nao_encontrado(gestor, editais):
    """EC-3."""
    tv = _ligar(_link(_criar(gestor, edital=[str(editais["28"].pk)])))
    type(editais["28"]).objects.filter(pk=editais["28"].pk).update(status="ENCERRADO")

    retrato = tv.get(DADOS).json()

    assert (retrato["selecoes"], retrato["nao_encontrados"]) == ([], [])
