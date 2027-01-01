"""A inscrição inteira em cada modelo do GPS, com as telas e o texto de cada passo (não é teste da suíte).

Copie para `backend/tests/navegador/test_zz_modelos.py` e rode com `SAIDA=<pasta>`.
"""

import json
import os
import re
from datetime import timedelta
from pathlib import Path

import pytest
from django.core import mail
from django.utils import timezone

expect = pytest.importorskip("playwright.sync_api").expect

from processo_seletivo.inscricoes.models import Inscricao  # noqa: E402
from processo_seletivo.processos.models import Edital  # noqa: E402
from tests.conftest import ator_institucional  # noqa: E402
from tests.fixtures.candidato import pdf  # noqa: E402
from tests.fixtures.jornada_de_inscricao import Pessoa, cpf  # noqa: E402
from tests.fixtures.modelos_de_edital import ELABORADORA, aplicar_referencia  # noqa: E402
from tests.fixtures.modelos_de_edital import vazio_sem_publicado  # noqa: F401,E402
from tests.fixtures.publicacao import levar_a_publicacao  # noqa: E402
from tests.fixtures.sorteio import METODO  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
SAIDA = Path(os.environ["SAIDA"])
MODELOS = [
    "chamada-publica-por-sorteio",
    "ingresso-por-sorteio-sem-reserva",
    "ingresso-por-sorteio-com-reserva",
    "ingresso-por-titulos-com-reserva",
    "cadastro-de-reserva-por-titulos-com-reserva-de-vagas",
    "bolsista-por-carta-e-entrevista",
]


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()


def sorteavel(edital):
    """O método que se pode sortear, como nos testes dos modelos: a extração real é ato da equipe."""
    edital.refresh_from_db()
    if edital.metodo_de_sorteio_comum:
        Edital.objects.filter(pk=edital.pk).update(metodo_de_sorteio_comum=METODO)


@pytest.mark.parametrize("onde", ["celular", "computador"])
@pytest.mark.parametrize("chave", MODELOS)
def test_percorrer(tela, vazio_sem_publicado, api_client, raiz_de_arquivos, chave, onde):  # noqa: F811
    aplicar_referencia(
        vazio_sem_publicado,
        ator_institucional(*ELABORADORA),
        chave=chave,
        ancora=timezone.localdate() - timedelta(days=1),
    )
    edital = levar_a_publicacao(
        api_client, vazio_sem_publicado, regravar_rascunho=False, antes_de_submeter=sorteavel
    )
    pasta = SAIDA / chave / onde
    pasta.mkdir(parents=True, exist_ok=True)
    p = tela._nova(CELULAR if onde == "celular" else DESKTOP)
    passos = []

    def ver(nome):
        p.wait_for_load_state("networkidle")
        texto = p.locator("main").inner_text()
        passos.append(
            {
                "tela": nome,
                "palavras": len(re.findall(r"\w+", texto)),
                "alturas": p.evaluate("document.documentElement.scrollHeight / window.innerHeight"),
                "lado": p.evaluate(
                    "document.documentElement.scrollWidth - document.documentElement.clientWidth"
                ),
            }
        )
        p.screenshot(path=str(pasta / f"{len(passos):02d}-{nome}.png"), full_page=True)
        (pasta / f"{len(passos):02d}-{nome}.txt").write_text(texto)
        (pasta / f"{nome}.html").write_text(p.content())

    p.goto(f"{tela.servidor.url}/selecoes/")
    ver("vitrine")
    p.goto(f"{tela.servidor.url}/selecoes/{edital.id}/")
    ver("selecao")
    botao = p.get_by_role("button", name="Inscrever-se nesta vaga").first
    passos[-1]["botao_a"] = p.evaluate(
        "e => e.getBoundingClientRect().top / window.innerHeight", botao.element_handle()
    )
    passos[-1]["vagas"] = p.get_by_role("button", name="Inscrever-se nesta vaga").count()
    botao.click()
    ver("email")
    pessoa = Pessoa(edital)
    mail.outbox.clear()
    p.get_by_label("Seu e-mail").fill(pessoa.email)
    p.get_by_role("button", name="Receber código de acesso").click()
    p.wait_for_url("**/acesso/codigo")
    ver("codigo")
    (pasta / "mensagem-do-codigo.txt").write_text(
        mail.outbox[-1].subject + "\n\n" + mail.outbox[-1].body
    )
    codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    p.get_by_label("Código de seis dígitos").fill(codigo)
    p.locator("form:has(#codigo) button").click()
    p.wait_for_url("**/meus-dados")
    ver("dados")
    p.get_by_label("Nome civil completo").fill("Maria de Oliveira Santos")
    p.get_by_label("CPF").fill(cpf(pessoa.n))
    p.get_by_label("Data de nascimento").fill("01/01/2000")
    p.get_by_role("button", name="Salvar dados e continuar a inscrição").click()
    expect(p.get_by_role("heading", name="Sua inscrição", level=1)).to_be_visible()
    ver("inscricao")
    p.locator("#telefone").fill("(27) 99999-0000")
    p.locator("#telefone").blur()
    opcoes = p.locator("#modalidade input[type=radio]")
    if opcoes.count():
        with p.expect_navigation():
            opcoes.last.click()
        ver("inscricao-com-reserva")
    for radio in p.locator("input[name=grupo]").all()[:1]:
        radio.click()
    for estado in p.locator("#residencia-estado").all():
        passos.append({"tela": "pede onde mora"})
    # Os dados que o Edital exige: na inscrição desde a 280, e antes dela na revisão, logo abaixo.
    for f in p.locator("[id^=fato-][name^=fato-]").all():
        f.fill("2000-01-01" if f.get_attribute("type") == "date" else "24")
        f.blur()
    pendentes = p.locator("#documentos form[data-envio]:not(details form)")
    passos.append({"tela": "documentos pedidos", "quantos": pendentes.count()})
    while faltam := pendentes.count():
        pendentes.first.locator("input[type=file]").set_input_files(
            {"name": "documento.pdf", "mimeType": "application/pdf", "buffer": pdf().read()}
        )
        expect(pendentes).to_have_count(faltam - 1)
    ver("inscricao-completa")
    p.get_by_role("button", name="Revisar inscrição").click()
    p.wait_for_load_state("networkidle")
    ver("revisao")
    fatos = p.locator("[id^=fato-][name^=fato-]")
    passos[-1]["pedidos_na_revisao"] = [
        p.locator(f"label[for='{f.get_attribute('id')}']").inner_text() for f in fatos.all()
    ]
    for f in fatos.all():
        f.fill("2000-01-01" if f.get_attribute("type") == "date" else "24")
    if p.get_by_role("button", name="Enviar inscrição").count():
        p.locator("#veracidade").check()
        p.locator("#ciencia").check()
        p.get_by_role("button", name="Enviar inscrição").click()
        p.wait_for_url(lambda url: not url.endswith("/revisao"))
        ver("comprovante")
        assert Inscricao.objects.filter(status="SUBMETIDA").count() == 1
        confirmacao = [m for m in mail.outbox if "nscri" in m.subject]
        if confirmacao:
            (pasta / "mensagem-da-confirmacao.txt").write_text(
                confirmacao[-1].subject + "\n\n" + confirmacao[-1].body
            )
        p.goto(f"{tela.servidor.url}/selecoes/inscricoes/")
        ver("minhas-inscricoes")
        p.locator("a.principal").first.click()
        ver("acompanhamento")
    (pasta / "passos.json").write_text(json.dumps(passos, ensure_ascii=False, indent=1))
