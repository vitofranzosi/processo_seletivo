"""A prova da 266 pelas telas: 26 pessoas fictícias, cada uma no próprio navegador.

O roteiro é o da auditoria de 31/12/2026. Lá a medição era simulada por fora; aqui é a do produto, e
o que ela conta se compara com o que o roteiro mandou cada pessoa fazer. Como rodar: .
"""

import json
import os
import re
from datetime import timedelta
from pathlib import Path
from unittest import mock

import pytest
from django.core import mail
from django.utils import timezone

from processo_seletivo.jornada_de_inscricao.fechamento import fechar_as_paradas
from processo_seletivo.jornada_de_inscricao.leitura import numeros, retomadas
from processo_seletivo.jornada_de_inscricao.models import JornadaDeInscricao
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


@pytest.fixture
def ambiente(settings, selecao):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DEFAULT_FROM_EMAIL = "nao-responda@exemplo.test"
    relogio = Relogio()
    with mock.patch("django.utils.timezone.now", relogio):
        yield relogio, selecao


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


def test_a_jornada(ambiente, navegador, live_server):
    relogio, edital = ambiente
    pessoas = []

    def nova(nome, tela=CELULAR):
        relogio.andar(minutes=20)
        pessoa = Pessoa(navegador, live_server, edital, nome, len(pessoas) + 1, tela=tela)
        pessoas.append(pessoa)
        return pessoa

    percorrer(relogio, nova)
    verdade = tuple(sum(e >= etapa for e in VERDADE.values()) for etapa in range(6))
    lido = numeros(edital.pk)
    saida = {
        "etapas": ETAPAS, "verdade": verdade, "medido": lido.chegaram,
        "dispensadas": lido.dispensadas, "canceladas": lido.canceladas, "refeitas": lido.refeitas,
        "ativas": lido.ativas, "medidas": [lido.medidas, lido.abertas],
        "por_comeco": {c or "não se identificou": [g.iniciadas, g.enviadas]
                       for c, g in lido.por_comeco.items()},
        "retomadas": retomadas(edital.pk),
    }
    # Quim recomeçou noutro aparelho antes do e-mail: a única conta a mais, e só no clique.
    assert lido.chegaram == (verdade[0] + 1, *verdade[1:])
    relogio.andar(days=45)
    saida["linhas_fechadas"] = fechar_as_paradas()
    assert not JornadaDeInscricao.objects.filter(fechada=False).exists()
    depois = numeros(edital.pk)
    assert (depois.chegaram, depois.dispensadas) == (lido.chegaram, lido.dispensadas)
    saida["depois_de_fechar"] = depois.chegaram
    for pessoa in pessoas:
        pessoa.fechar()
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / "jornada.json").write_text(
        json.dumps(saida, ensure_ascii=False, indent=2), encoding="utf-8")
