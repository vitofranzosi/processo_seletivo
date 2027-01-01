"""Prova da auditoria da jornada de inscrição (31/12/2026): 26 pessoas fictícias, pelas telas.

Cada pessoa usa um navegador próprio sobre o servidor da suíte, num banco que o pytest cria e apaga.
O relógio anda por deslocamento, para que "voltou dois dias depois" seja verdade no banco.

Três leituras do mesmo percurso, comparadas no fim:
  VERDADE    o que o roteiro mandou cada pessoa fazer;
  HOJE       o que o relatório do Edital mostra, e o que se reconstrói com o que já se grava;
  PROPOSTA   uma linha por jornada, simulada aqui por fora: nada do produto foi alterado.

Como rodar está no LEIA-ME desta pasta.
"""

import json
import os
import re
import uuid
from datetime import timedelta
from pathlib import Path
from unittest import mock

import pytest
from django.core import mail
from django.db import connection, transaction
from django.utils import timezone

from processo_seletivo.apoio.models import TentativaNaoConcluida
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.models import CandidateEmail, CandidateIdentity, DesafioDeAcesso
from processo_seletivo.inscricoes.models import DocumentoSubmetido, Inscricao
from processo_seletivo.interface import relatorio_do_edital
from processo_seletivo.portal import urls as rotas_do_portal
from processo_seletivo.portal import views
from tests.fixtures.candidato import PERFIL_DOCENTE, PERFIL_TECNICO

pytestmark = pytest.mark.django_db(transaction=True)

SAIDA = Path(os.environ["PROVA_SAIDA"])
ETAPAS = ["clicou", "informou o e-mail", "confirmou o código", "completou os dados",
          "abriu a inscrição", "enviou"]
CLICOU, EMAIL, CODIGO, DADOS, ABRIU, ENVIOU = range(6)
DOC, TEC = str(PERFIL_DOCENTE), str(PERFIL_TECNICO)
NOMES = {DOC: "Professor (2 documentos)", TEC: "Técnico (1 documento)"}
VERDADE = {}  # (pessoa, perfil) -> etapa mais longe
MARCAS = {}  # pessoa -> marcas do roteiro
CELULAR = {"width": 390, "height": 844}
MESA = {"width": 1280, "height": 900}


class Relogio:
    def __init__(self):
        self.real = timezone.now
        self.desvio = timedelta()

    def __call__(self):
        return self.real() + self.desvio

    def andar(self, **quanto):
        self.desvio += timedelta(**quanto)


# --- A medição proposta, simulada -----------------------------------------------------------------

CHAVE = "poc_jornadas"


def criar_a_tabela():
    with connection.cursor() as c:
        c.execute(
            """CREATE TABLE IF NOT EXISTS poc_jornada (
                 id uuid PRIMARY KEY, edital_id uuid NOT NULL, perfil_id uuid NOT NULL,
                 iniciada_em timestamptz NOT NULL, pessoa varchar(255) NOT NULL DEFAULT '',
                 pedido_id uuid NULL, parou_em smallint NULL)"""
        )


def _gravar(sql, valores):
    """Nunca levanta e nunca espera: 100 ms de trava, e desiste."""
    try:
        with transaction.atomic(), connection.cursor() as c:
            c.execute("SET LOCAL lock_timeout = '100ms'")
            c.execute(sql, valores)
        return True
    except Exception:  # noqa: BLE001
        return False


def medindo(view):
    def inscrever(request, edital_id, profile_id):
        if request.method == "POST":
            guardadas = request.session.get(CHAVE, {})
            vaga = f"{edital_id}:{profile_id}"
            conta = views.identidade_do_candidato.identidade_autenticada(request)
            pessoa = conta.subject if conta else ""
            if vaga not in guardadas:
                jornada = str(uuid.uuid4())
                if _gravar(
                    "INSERT INTO poc_jornada (id, edital_id, perfil_id, iniciada_em, pessoa)"
                    " VALUES (%s,%s,%s,%s,%s)",
                    [jornada, str(edital_id), str(profile_id), timezone.now(), pessoa],
                ):
                    request.session[CHAVE] = {**guardadas, vaga: jornada}
            elif pessoa:
                _gravar("UPDATE poc_jornada SET pessoa=%s WHERE id=%s AND pessoa=''",
                        [pessoa, guardadas[vaga]])
        return view(request, edital_id, profile_id)

    return inscrever


def medindo_o_pedido(guardar):
    def _guardar_o_pedido(request, recibo, *, reenvio):
        destino = request.session.get(views.CHAVE_DO_DESTINO, "")
        rota = views._rota_do_destino(destino) if destino else None
        if recibo.desafio_id and rota and rota.view_name == "portal:inscrever":
            vaga = f"{rota.kwargs['edital_id']}:{rota.kwargs['profile_id']}"
            jornada = request.session.get(CHAVE, {}).get(vaga)
            if jornada:
                _gravar("UPDATE poc_jornada SET pedido_id=%s WHERE id=%s",
                        [str(recibo.desafio_id), jornada])
        return guardar(request, recibo, reenvio=reenvio)

    return _guardar_o_pedido


@pytest.fixture
def ambiente(settings, selecao, monkeypatch):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DEFAULT_FROM_EMAIL = "nao-responda@exemplo.test"
    criar_a_tabela()
    rota = next(r for r in rotas_do_portal.urlpatterns if r.name == "inscrever")
    monkeypatch.setattr(rota, "callback", medindo(rota.callback))
    monkeypatch.setattr(views, "_guardar_o_pedido", medindo_o_pedido(views._guardar_o_pedido))
    relogio = Relogio()
    with mock.patch("django.utils.timezone.now", relogio):
        yield relogio, selecao
    with connection.cursor() as c:
        c.execute("DROP TABLE poc_jornada")


# --- As pessoas -----------------------------------------------------------------------------------


class Pessoa:
    def __init__(self, navegador, servidor, edital, nome, n, *, tela=CELULAR):
        self.navegador, self.url, self.edital = navegador, servidor.url, edital
        self.nome, self.n = nome, n
        self.email = f"{nome.lower()}@exemplo.test"
        self.contextos = []
        self.aparelho(tela)

    def aparelho(self, tela):
        contexto = self.navegador.new_context(viewport=tela)
        self.contextos.append(contexto)
        self.p = contexto.new_page()
        self.p.set_default_timeout(3000)
        return self

    def fechar(self):
        for c in self.contextos:
            c.close()

    def chegou(self, perfil, etapa):
        chave = (self.nome, perfil)
        VERDADE[chave] = max(VERDADE.get(chave, -1), etapa)

    def marca(self, *marcas):
        MARCAS.setdefault(self.nome, []).extend(marcas)
        return self

    def botao(self, nome):
        self.p.get_by_role("button", name=nome).first.click()
        self.p.wait_for_load_state()

    def clicar_na_vaga(self, perfil, *, contar=True):
        self.p.goto(f"{self.url}/selecoes/{self.edital.id}/")
        self.p.locator(f'form[action$="/vagas/{perfil}/inscrever"] button').click()
        self.p.wait_for_load_state()
        if contar:
            self.chegou(perfil, CLICOU)
        return self

    def informar_email(self, perfil, email=None):
        mail.outbox.clear()
        self.p.get_by_label("Seu e-mail").fill(email or self.email)
        self.botao("Receber código de acesso")
        if perfil and "codigo" in self.p.url:
            self.chegou(perfil, EMAIL)
        return self

    def codigo(self):
        return re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)

    def confirmar(self, perfil, codigo=None):
        self.p.get_by_label("Código de seis dígitos").fill(codigo or self.codigo())
        self.botao("Entrar")
        if perfil and codigo is None:
            self.chegou(perfil, CODIGO)
        return self

    def dados(self, perfil, cpf=None):
        self.p.get_by_label("Nome civil completo").fill(f"{self.nome} de Teste")
        self.p.get_by_label("CPF").fill(cpf or cpf_de(self.n))
        self.p.get_by_label("Data de nascimento").fill("01/01/2000")
        self.botao("Continuar")
        if perfil and "meus-dados" not in self.p.url:
            self.chegou(perfil, DADOS)
        return self

    def abrir(self, perfil):
        """O segundo clique: depois do cadastro, a pessoa volta à vaga e clica de novo."""
        self.p.locator(f'form[action$="/vagas/{perfil}/inscrever"] button').click()
        self.p.wait_for_load_state()
        assert "/inscricoes/" in self.p.url, self.p.url
        self.chegou(perfil, ABRIU)
        self.inscricao_url = self.p.url
        return self

    def ate_abrir(self, perfil):
        self.clicar_na_vaga(perfil).informar_email(perfil).confirmar(perfil).dados(perfil)
        return self.abrir(perfil)

    def anexar(self, quantos=2, arquivo=None):
        """Os que faltam, um a um: o formulário do já anexado fica dentro do "Substituir"."""
        faltam = self.p.locator("form[data-envio]:not(details form)")
        for _ in range(quantos):
            antes = faltam.count()
            faltam.first.locator('input[type="file"]').set_input_files(
                arquivo or {"name": "doc.pdf", "mimeType": "application/pdf",
                            "buffer": b"%PDF-1.4\nconteudo"})
            with self.p.expect_response(lambda r: "/documentos/" in r.url):
                faltam.first.get_by_role("button", name="Anexar").click()
            self.p.wait_for_function(
                "n => document.querySelectorAll('form[data-envio]:not(details form)').length === n",
                arg=antes if arquivo else antes - 1)
        return self

    def preencher(self, *, telefone="(27) 99999-0000", revisar=True):
        seletor = self.p.locator("select#modalidade")
        if seletor.count() and seletor.input_value() == "":
            seletor.select_option(label="Ampla concorrência")
            self.p.wait_for_timeout(400)
            self.p.wait_for_load_state()
        self.p.get_by_label("Telefone").fill(telefone)
        if revisar:
            self.botao("Revisar inscrição")
        return self

    def enviar(self, perfil):
        self.p.locator("#veracidade").check()
        self.p.locator("#ciencia").check()
        self.botao("Enviar inscrição")
        assert "comprovante" in self.p.url, self.p.locator("main").inner_text()[:800]
        self.chegou(perfil, ENVIOU)
        return self

    def completar(self, perfil):
        return self.anexar(2 if perfil == DOC else 1).preencher().enviar(perfil)

    def cancelar(self):
        inscricao = re.search(r"/inscricoes/([0-9a-f-]{36})/", self.p.url).group(1)
        self.p.goto(f"{self.url}/selecoes/inscricoes/{inscricao}/cancelar")
        mail.outbox.clear()
        self.botao("Continuar para confirmar")
        self.p.locator('input[name="codigo"]').fill(self.codigo())
        self.p.locator('input[name="ciente"]').check()
        self.p.locator('main form button[type="submit"].perigo, main form button[type="submit"]'
                       ).first.click()
        self.p.wait_for_load_state()
        assert self.p.url.endswith("/cancelada"), self.p.url
        return self.marca("cancelou")


def cpf_de(n):
    base = [int(d) for d in f"{100200300 + n * 7:09d}"]
    for peso in (10, 11):
        soma = sum(d * (peso - i) for i, d in enumerate(base))
        base.append((soma * 10) % 11 % 10)
    d = "".join(map(str, base))
    return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"


def percorrer(relogio, nova):
    """O roteiro. Cada bloco é uma pessoa; o relógio anda entre elas para não esbarrar no limite."""
    nova("Ana").clicar_na_vaga(DOC).marca("fechou na tela do e-mail")
    p = nova("Bia")
    for _ in range(3):
        p.clicar_na_vaga(DOC)
    p.marca("clicou 3 vezes")
    nova("Caio").clicar_na_vaga(DOC).informar_email(DOC, "caio@exemplo").marca("e-mail malformado")
    nova("Davi").clicar_na_vaga(DOC).informar_email(DOC).marca("nunca digitou o código")
    p = nova("Eva").clicar_na_vaga(DOC).informar_email(DOC, "eva@exemplo-errado.test")
    p.p.goto(f"{p.url}/selecoes/acesso")
    p.informar_email(DOC).confirmar(DOC).dados(DOC).abrir(DOC).completar(DOC).marca(
        "errou o e-mail e corrigiu")
    p = nova("Fabio").clicar_na_vaga(DOC).informar_email(DOC)
    certo = p.codigo()
    for i in range(5):
        p.confirmar(DOC, f"{(int(certo) + i + 1) % 1000000:06d}")
    p.marca("errou o código 5 vezes")
    nova("Gabi").clicar_na_vaga(DOC).informar_email(DOC).confirmar(DOC).marca("parou em Seus dados")
    nova("Hugo").clicar_na_vaga(DOC).informar_email(DOC).confirmar(DOC).dados(
        DOC, "111.111.111-11").marca("CPF recusado em Seus dados")
    nova("Iris").clicar_na_vaga(DOC).informar_email(DOC).confirmar(DOC).dados(DOC).marca(
        "não deu o segundo clique")
    nova("Jonas").ate_abrir(DOC).marca("abriu e não preencheu")
    nova("Katia").ate_abrir(DOC).preencher().marca("preencheu, sem documento")
    nova("Leo").ate_abrir(DOC).anexar(1).preencher().marca("um documento de dois")
    p = nova("Mia").ate_abrir(DOC).anexar(2).preencher().marca("pronta, na revisão")
    nova("Nina").ate_abrir(DOC).completar(DOC).marca("direto até o fim")

    # Interrompe, volta dois dias depois noutro aparelho e conclui.
    p = nova("Otto").ate_abrir(DOC).anexar(1)
    relogio.andar(days=2)
    p.aparelho(MESA)
    p.p.goto(f"{p.url}/selecoes/acesso")
    p.informar_email(None).confirmar(None)
    p.p.goto(p.inscricao_url)
    p.anexar(1).preencher().enviar(DOC).marca("voltou 2 dias depois, noutro aparelho")

    # Interrompe no e-mail, volta no dia seguinte noutro aparelho e conclui.
    p = nova("Pia").clicar_na_vaga(DOC).informar_email(DOC)
    relogio.andar(days=1)
    p.aparelho(MESA)
    p.ate_abrir(DOC).completar(DOC).marca("dois aparelhos, antes e depois do código")

    # Interrompe antes do e-mail; o segundo aparelho não tem como ser ligado ao primeiro.
    p = nova("Quim").clicar_na_vaga(TEC)
    p.aparelho(MESA)
    p.ate_abrir(TEC).completar(TEC).marca("dois aparelhos, o primeiro antes do e-mail")

    p = nova("Rui").ate_abrir(DOC).completar(DOC).cancelar()
    p.clicar_na_vaga(DOC)
    p.completar(DOC).marca("refez")
    nova("Sol").ate_abrir(TEC).completar(TEC).cancelar().marca("não refez")

    # Já tinha conta completa: entra antes e o clique já abre a inscrição.
    p = nova("Tom", tela=MESA)
    p.p.goto(f"{p.url}/selecoes/acesso")
    p.informar_email(None).confirmar(None)
    p.p.goto(f"{p.url}/selecoes/meus-dados")
    p.dados(None)
    p.clicar_na_vaga(TEC).chegou(TEC, ABRIU)
    p.completar(TEC).marca("já autenticado, cadastro completo")

    p = nova("Uli").ate_abrir(DOC).completar(DOC)
    p.clicar_na_vaga(TEC).chegou(TEC, ABRIU)
    p.marca("duas vagas: uma enviada, outra aberta")

    p = nova("Vera").ate_abrir(TEC)
    p.anexar(1, arquivo={"name": "foto.pdf", "mimeType": "application/pdf",
                         "buffer": b"\xff\xd8\xff\xe0" + b"0" * 64})
    p.completar(TEC).marca("arquivo recusado, depois certo")

    # Entrou por "Entrar", sem vaga; clica já autenticada e para em Seus dados.
    p = nova("Yara")
    p.p.goto(f"{p.url}/selecoes/acesso")
    p.informar_email(None).confirmar(None)
    p.clicar_na_vaga(TEC).chegou(TEC, CODIGO)
    p.marca("autenticada sem cadastro; parou em Seus dados")

    p = nova("Wal").ate_abrir(TEC).anexar(1).preencher(telefone="123")
    p.marca("telefone recusado")

    # Entrou, olhou, e nunca clicou em vaga: não é jornada.
    p = nova("Xena")
    p.p.goto(f"{p.url}/selecoes/acesso")
    p.informar_email(None).confirmar(None).marca("entrou sem escolher vaga")

    relogio.andar(days=1)
    nova("Zeca").ate_abrir(TEC).anexar(1).marca("começou há minutos: em andamento")


# --- As leituras ----------------------------------------------------------------------------------


def sql(texto, valores=()):
    with connection.cursor() as c:
        c.execute(texto, valores)
        return c.fetchall()


def cumulativo(por_jornada, perfis=(DOC, TEC)):
    return [sum(1 for (_, perfil), e in por_jornada.items() if e >= etapa and perfil in perfis)
            for etapa in range(6)]


def ler_a_proposta(edital):
    """Pessoa quando dá para saber; a sessão, quando não. A inscrição sempre entra."""
    de_quem = {str(i.pk): i for i in CandidateIdentity.objects.all()}
    por_email = {c.email_canonico: de_quem[str(c.identidade_id)]
                 for c in CandidateEmail.objects.all()}
    pedidos = {str(d.pk): d for d in DesafioDeAcesso.objects.all()}
    contas = {i.subject: i for i in de_quem.values()}
    lido = {}
    for jid, perfil, pessoa, pedido in sql(
        "SELECT id, perfil_id, pessoa, pedido_id FROM poc_jornada WHERE edital_id=%s",
        [str(edital.id)],
    ):
        desafio = pedidos.get(str(pedido)) if pedido else None
        conta = contas.get(pessoa) or (por_email.get(desafio.email_canonico) if desafio else None)
        etapa = CLICOU
        if desafio:
            etapa = EMAIL
        if conta and (pessoa or desafio.consumido_em):
            etapa = CODIGO
        if etapa == CODIGO and conta.nome_civil and conta.cpf_normalizado and conta.data_nascimento:
            etapa = DADOS
        quem = conta.subject if conta else (desafio.email_canonico if desafio else f"sessao:{jid}")
        chave = (quem, str(perfil))
        lido[chave] = max(lido.get(chave, -1), etapa)
    for i in Inscricao.objects.filter(edital=edital):
        etapa = ABRIU if i.status == Inscricao.Status.RASCUNHO else ENVIOU
        chave = (i.identity_subject, str(i.profile_id))
        lido[chave] = max(lido.get(chave, -1), etapa)
    return lido


def fechar(edital):
    """Tira da tabela tudo o que liga a alguém; fica só onde parou quem não abriu a inscrição.

    Quem abriu sai: a inscrição já a conta, e não tem prazo. Duas linhas da mesma pessoa viram uma.
    """
    lido = ler_a_proposta(edital)
    com_inscricao = set(ler_o_que_ja_existe(edital))
    parados = [(perfil, etapa) for (quem, perfil), etapa in lido.items()
               if (quem, perfil) not in com_inscricao]
    with transaction.atomic(), connection.cursor() as c:
        c.execute("DELETE FROM poc_jornada WHERE edital_id=%s", [str(edital.id)])
        for perfil, etapa in parados:
            c.execute("INSERT INTO poc_jornada (id, edital_id, perfil_id, iniciada_em, parou_em)"
                      " VALUES (%s,%s,%s,date_trunc('day', now()),%s)",
                      [str(uuid.uuid4()), str(edital.id), perfil, etapa])
    return len(parados)


def ler_a_fechada(edital):
    lido = dict(ler_o_que_ja_existe(edital))
    for jid, perfil, etapa in sql(
        "SELECT id, perfil_id, parou_em FROM poc_jornada WHERE edital_id=%s", [str(edital.id)]
    ):
        lido[(f"fechada:{jid}", str(perfil))] = etapa
    return lido


def ler_o_que_ja_existe(edital):
    """O melhor que se reconstrói sem gravar nada de novo: só a partir da inscrição aberta."""
    lido = {}
    for i in Inscricao.objects.filter(edital=edital):
        etapa = ABRIU if i.status == Inscricao.Status.RASCUNHO else ENVIOU
        chave = (i.identity_subject, str(i.profile_id))
        lido[chave] = max(lido.get(chave, -1), etapa)
    return lido


def rastros():
    """O que cada pessoa deixou em cada tabela — e se dá para dizer a vaga."""
    linhas = []
    for nome in dict.fromkeys(n for n, _ in list(VERDADE) + [("Xena", "")]):
        email = f"{nome.lower()}@exemplo.test"
        pedidos = DesafioDeAcesso.objects.filter(email_canonico__startswith=nome.lower())
        cred = CandidateEmail.objects.filter(email_canonico=email).select_related("identidade")
        conta = cred[0].identidade if cred else None
        sujeito = conta.subject if conta else "-"
        minhas = Inscricao.objects.filter(identity_subject=sujeito)
        tentativas = TentativaNaoConcluida.objects.filter(pessoa=sujeito) | \
            TentativaNaoConcluida.objects.filter(endereco__startswith=nome.lower())
        linhas.append({
            "pessoa": nome, "roteiro": "; ".join(MARCAS.get(nome, [])),
            "verdade": {NOMES[p]: ETAPAS[e] for (n, p), e in VERDADE.items() if n == nome},
            "pedidos_de_codigo": pedidos.count(),
            "codigos_errados": sum(max(0, d.tentativas_codigo - bool(d.consumido_em))
                                   for d in pedidos),
            "codigo_usado": any(d.consumido_em for d in pedidos),
            "conta": bool(conta), "cadastro_completo": bool(conta and conta.cpf_normalizado),
            "inscricoes": [f"{i.status} r{i.revision} docs="
                           f"{DocumentoSubmetido.objects.filter(inscricao=i).count()}"
                           for i in minhas],
            "trilha": [r.operation for r in RegistroAuditoria.objects.filter(
                actor_subject=sujeito).order_by("occurred_at")],
            "tentativas_nao_concluidas": [f"{t.ato}:{t.motivo}" for t in tentativas],
        })
    return linhas


def sessoes_com_vaga():
    from django.contrib.sessions.models import Session

    achadas = []
    for s in Session.objects.all():
        d = s.get_decoded()
        if "/inscrever" in d.get(views.CHAVE_DO_DESTINO, ""):
            achadas.append({"email_digitado": d.get(views.CHAVE_DO_ENDERECO, ""),
                            "vence": s.expire_date.isoformat()})
    return achadas


def relatorio_de_hoje(edital):
    class Enderecos:
        def __getattr__(self, _):
            return lambda *a, **k: "/"

    lido = relatorio_do_edital.ler(edital, agora=timezone.now(), enderecos=Enderecos())
    return {i.rotulo: (str(i.numero.valor) if hasattr(i, "numero") else str(i))
            for i in lido.indicadores[:3]} | {"bases": [i.base for i in lido.indicadores[:3]]}


def custo_da_escrita():
    """Quanto a gravação custa, sozinha e com a tabela travada por outra conexão."""
    import statistics
    import time

    import psycopg

    def uma():
        t = time.perf_counter()
        ok = _gravar("INSERT INTO poc_jornada (id, edital_id, perfil_id, iniciada_em)"
                     " VALUES (%s,%s,%s,now())", [str(uuid.uuid4())] + [str(uuid.uuid4())] * 2)
        return (time.perf_counter() - t) * 1000, ok

    livres = sorted(uma()[0] for _ in range(500))
    with psycopg.connect(dbname=connection.settings_dict["NAME"],
                         user=connection.settings_dict["USER"] or None,
                         host=connection.settings_dict["HOST"] or None,
                         port=connection.settings_dict["PORT"] or None) as outra:
        outra.execute("LOCK TABLE poc_jornada IN ACCESS EXCLUSIVE MODE")
        presa, gravou = uma()
        outra.rollback()
    return {"mediana_ms": round(statistics.median(livres), 2), "p99_ms": round(livres[494], 2),
            "com_a_tabela_travada_ms": round(presa, 1), "gravou_travada": gravou}


def test_a_jornada(ambiente, navegador, live_server):
    relogio, edital = ambiente
    pessoas = []

    def nova(nome, tela=CELULAR):
        relogio.andar(minutes=20)
        pessoa = Pessoa(navegador, live_server, edital, nome, len(pessoas) + 1, tela=tela)
        pessoas.append(pessoa)
        return pessoa

    try:
        percorrer(relogio, nova)
    except Exception:
        ultima = pessoas[-1]
        print("PAROU EM", ultima.nome, ultima.p.url, ultima.p.locator("main").inner_text()[:1500])
        raise
    saida = {"etapas": ETAPAS}
    for rotulo, perfis in (("total", (DOC, TEC)), ("docente", (DOC,)), ("tecnico", (TEC,))):
        saida[rotulo] = {
            "verdade": cumulativo(VERDADE, perfis),
            "o_que_ja_existe": cumulativo(ler_o_que_ja_existe(edital), perfis),
            "proposta": cumulativo(ler_a_proposta(edital), perfis),
        }
    saida["pessoas"] = len({n for n, _ in VERDADE})
    saida["jornadas_verdade"] = len(VERDADE)
    saida["linhas_na_tabela"] = sql("SELECT count(*) FROM poc_jornada")[0][0]
    saida["cliques_reais"] = "3 da Bia contam uma jornada"
    saida["relatorio_de_hoje"] = relatorio_de_hoje(edital)
    saida["situacoes"] = dict(sql(
        "SELECT status, count(*) FROM inscricoes_inscricao GROUP BY 1"))
    saida["pedidos_de_codigo"] = sql(
        "SELECT count(*), count(DISTINCT email_canonico), count(consumido_em) FROM "
        "identidade_desafiodeacesso WHERE finalidade='ENTRAR'")[0]
    saida["contas_sem_inscricao"] = CandidateIdentity.objects.exclude(
        subject__in=Inscricao.objects.values("identity_subject")).count()
    saida["sessoes_com_a_vaga_guardada"] = sessoes_com_vaga()
    saida["rastros"] = rastros()
    # A retomada: a maior pausa entre dois atos da mesma inscrição, lida da trilha.
    pausas = {}
    for i in Inscricao.objects.filter(edital=edital):
        quando = list(RegistroAuditoria.objects.filter(aggregate_id=i.pk).order_by("occurred_at")
                      .values_list("occurred_at", flat=True))
        maior = max((b - a for a, b in zip(quando, quando[1:], strict=False)), default=timedelta())
        if maior >= timedelta(hours=12):
            pausas[i.nome] = (round(maior.total_seconds() / 3600, 1), i.status)
    saida["retomadas_pela_trilha"] = pausas
    # Passado o prazo, o que era "em andamento" vira "não concluída".
    from processo_seletivo.inscricoes.domain.periodo import periodo_de_inscricoes
    from processo_seletivo.publicacoes.application import selectors

    conteudo = selectors.selecao_publica(edital_id=edital.id).content
    saida["periodo_na_medicao"] = periodo_de_inscricoes(
        conteudo, timezone.now(), suspensao=None).estado
    relogio.andar(days=12)
    saida["periodo_depois"] = periodo_de_inscricoes(conteudo, timezone.now(), suspensao=None).estado
    # A limpeza diária, 70 dias depois: o que sobra do que veio antes da inscrição.
    from django.core.management import call_command

    from processo_seletivo.apoio.application.retencao import apagar_tentativas_vencidas
    from processo_seletivo.identidade.application.desafio import esvaziar_terminais, limpar_terminais

    antes = DesafioDeAcesso.objects.count()
    relogio.andar(days=40)
    copia = sql("SELECT id, edital_id, perfil_id, iniciada_em, pessoa, pedido_id FROM poc_jornada")
    fechadas = fechar(edital)
    guardadas = sql("SELECT id, edital_id, perfil_id, iniciada_em, parou_em FROM poc_jornada")
    relogio.andar(days=30)
    call_command("clearsessions")
    esvaziar_terminais()
    limpar_terminais()
    apagar_tentativas_vencidas()
    # As duas formas, lidas sobre o mesmo banco já limpo: sem fechar, e fechada antes da limpeza.
    with connection.cursor() as c:
        c.execute("DELETE FROM poc_jornada")
        c.executemany("INSERT INTO poc_jornada (id, edital_id, perfil_id, iniciada_em, pessoa,"
                      " pedido_id) VALUES (%s,%s,%s,%s,%s,%s)", copia)
        sem_fechar = cumulativo(ler_a_proposta(edital))
        c.execute("DELETE FROM poc_jornada")
        c.executemany("INSERT INTO poc_jornada (id, edital_id, perfil_id, iniciada_em, parou_em)"
                      " VALUES (%s,%s,%s,%s,%s)", guardadas)
    saida["apos_70_dias"] = {
        "pedidos_antes": antes, "pedidos_depois": DesafioDeAcesso.objects.count(),
        "enderecos_que_restam": sorted(set(DesafioDeAcesso.objects.values_list(
            "email_canonico", flat=True))),
        "sessoes_com_vaga": len(sessoes_com_vaga()),
        "proposta_sem_fechar": sem_fechar,
        "linhas_depois_de_fechar": fechadas,
        "proposta_fechada_no_prazo": cumulativo(ler_a_fechada(edital)),
    }
    saida["custo"] = custo_da_escrita()
    for pessoa in pessoas:
        pessoa.fechar()
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / "resultado.json").write_text(
        json.dumps(saida, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
