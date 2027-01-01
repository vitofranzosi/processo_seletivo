"""O menor esforço que as telas pedem hoje, contado num navegador de verdade (não é teste da suíte).

Percorre a inscrição como quatro pessoas e conta toques, teclas e arquivos. O tempo mínimo sai do
modelo de teclas (KLM, Card, Moran e Newell, 1980): 0,28 s por tecla, 1,6 s por toque (levar a mão,
apontar e apertar) e 1,35 s de decisão em cada ato. É o piso de quem já conhece a tela, não erra e
não lê nada. Copie para `backend/tests/navegador/` e rode com `ESFORCO_SAIDA=<arquivo>`.
"""

import json
import os
import re
import time

import pytest
from django.core import mail

expect = pytest.importorskip("playwright.sync_api").expect

from processo_seletivo.inscricoes.models import Inscricao  # noqa: E402
from tests.fixtures.candidato import PERFIL_DOCENTE, PERFIL_TECNICO, pdf  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
TECLA, TOQUE, DECISAO = 0.28, 1.6, 1.35


class Mao:
    def __init__(self, pagina):
        self.pagina, self.toques, self.teclas, self.atos, self.arquivos = pagina, 0, 0, 0, 0

    def tocar(self, alvo):
        alvo.click()
        self.toques += 1
        self.atos += 1

    def escrever(self, alvo, texto):
        alvo.click()
        alvo.press_sequentially(texto)
        self.toques += 1
        self.teclas += len(texto)
        self.atos += 1

    def anexar(self, alvo):
        arquivo = pdf()
        alvo.set_input_files(
            {"name": "documento.pdf", "mimeType": "application/pdf", "buffer": arquivo.read()}
        )
        self.arquivos += 1
        # Abrir o seletor, escolher o arquivo e confirmar.
        self.toques += 3
        self.atos += 2

    def piso(self):
        return self.teclas * TECLA + self.toques * TOQUE + self.atos * DECISAO


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()


def identificar(mao):
    p = mao.pagina
    mail.outbox.clear()
    mao.escrever(p.get_by_label("Seu e-mail"), "maria.oliveira@exemplo.test")
    mao.tocar(p.get_by_role("button", name="Receber código de acesso"))
    p.wait_for_url("**/acesso/codigo")
    codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    mao.escrever(p.get_by_label("Código de seis dígitos"), codigo)
    mao.tocar(p.get_by_role("button", name="Entrar"))


def completar(mao):
    p = mao.pagina
    mao.escrever(p.get_by_label("Nome civil completo"), "Maria de Oliveira Santos")
    mao.escrever(p.get_by_label("CPF"), "12345678909")
    mao.escrever(p.get_by_label("Data de nascimento"), "01012000")
    mao.tocar(p.get_by_role("button", name="Salvar dados e continuar a inscrição"))


def preencher_e_enviar(mao):
    p = mao.pagina
    expect(p.get_by_role("heading", name="Sua inscrição", level=1)).to_be_visible()
    telefone = p.locator("#telefone")
    if telefone.count():
        mao.escrever(telefone, "27999990000")
    modalidade = p.locator("#modalidade")
    if modalidade.count():
        mao.tocar(modalidade)
        modalidade.select_option(index=1)
        mao.toques += 1
    pendentes = p.locator("#documentos form[data-envio]:not(details form)")
    while faltam := pendentes.count():
        mao.anexar(pendentes.first.locator("input[type=file]"))
        mao.tocar(pendentes.first.get_by_role("button", name="Anexar"))
        expect(pendentes).to_have_count(faltam - 1)
    mao.tocar(p.get_by_role("button", name="Revisar inscrição"))
    for fato in p.locator('input[id^="fato-"]').all():
        mao.escrever(fato, "01012000")
    mao.tocar(p.locator("#veracidade"))
    mao.tocar(p.locator("#ciencia"))
    mao.tocar(p.get_by_role("button", name="Enviar inscrição"))
    p.wait_for_url("**/comprovante*")


def test_esforco(tela, selecao):
    linhas = []
    pagina = tela._nova(CELULAR)
    casos = [
        ("Nova, sem conta", PERFIL_DOCENTE, True, True),
        ("Já conectada, cadastro completo", PERFIL_TECNICO, False, False),
    ]
    for nome, perfil, entra, completa in casos:
        mao = Mao(pagina)
        pagina.goto(f"{tela.servidor.url}/selecoes/{selecao.id}/")
        inicio = time.monotonic()
        mao.tocar(pagina.locator(f'form[action$="/vagas/{perfil}/inscrever"] button'))
        if entra:
            identificar(mao)
        if completa:
            completar(mao)
        preencher_e_enviar(mao)
        linhas.append(
            {
                "quem": nome,
                "documentos": mao.arquivos,
                "toques": mao.toques,
                "teclas": mao.teclas,
                "atos": mao.atos,
                "piso_s": round(mao.piso()),
                "robo_s": round(time.monotonic() - inicio, 1),
            }
        )
    assert Inscricao.objects.filter(status="SUBMETIDA").count() == len(casos)
    with open(os.environ["ESFORCO_SAIDA"], "w") as saida:
        json.dump(linhas, saida, ensure_ascii=False, indent=1)
