"""O que acontece quando algo sai do caminho: cada caso anota o que a pessoa encontra (não é teste da suíte).

Copie para `backend/tests/navegador/test_zz_cenarios.py` e rode com `SAIDA=<pasta>`.
"""

import json
import os
import re
import time
from datetime import timedelta
from pathlib import Path

import pytest
from django.core import mail
from django.utils import timezone

expect = pytest.importorskip("playwright.sync_api").expect

from processo_seletivo.identidade.models import DesafioDeAcesso  # noqa: E402
from processo_seletivo.inscricoes.models import DocumentoSubmetido, Inscricao, ValorDeFato  # noqa: E402
from processo_seletivo.portal import views  # noqa: E402
from tests.fixtures.candidato import PERFIL_DOCENTE, PERFIL_TECNICO, pdf  # noqa: E402
from tests.fixtures.edital import identificador  # noqa: E402
from tests.fixtures.jornada_de_inscricao import Pessoa, cpf  # noqa: E402
from tests.fixtures.publicacao import encerrar_inscricoes  # noqa: E402
from tests.fixtures.selecao import publicar_selecao, rascunho_aberto_com_documentos  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
SAIDA = Path(os.environ["SAIDA"])
PENDENTES = "#documentos form[data-envio]:not(details form)"
MESES, NASCIMENTO = str(identificador(950, 1)), str(identificador(950, 2))


@pytest.fixture
def anotar(request):
    linhas = []
    yield lambda o_que, achado: linhas.append([o_que, achado])
    SAIDA.mkdir(parents=True, exist_ok=True)
    nome = re.sub(r"\W+", "-", request.node.name).strip("-")
    (SAIDA / f"{nome}.json").write_text(json.dumps(linhas, ensure_ascii=False, indent=1))


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()


@pytest.fixture
def edital(raiz_de_arquivos, api_client, manager_headers, process_payload):
    rascunho = rascunho_aberto_com_documentos(timezone.now() - timedelta(seconds=1))
    rascunho["profiles"][0]["declaredFacts"] = [
        {"id": MESES, "code": "EXPERIENCIA", "label": "Experiência, em meses", "type": "INTEIRO"},
        {"id": NASCIMENTO, "code": "NASCIMENTO", "label": "Data de nascimento", "type": "DATA"},
    ]
    return publicar_selecao(api_client, manager_headers, process_payload, rascunho=rascunho)


def main(p):
    return " ".join(p.locator("main").inner_text().split())


def dito(p):
    """O que a tela diz de recusa, aviso ou notícia."""
    achados = p.locator("main [role=alert], main [role=status], main .recusa, main .aviso").all()
    textos = [" ".join(a.inner_text().split()) for a in achados if a.is_visible()]
    return list(dict.fromkeys(t for t in textos if t))


def foto(p, nome):
    SAIDA.mkdir(parents=True, exist_ok=True)
    p.screenshot(path=str(SAIDA / f"{nome}.png"), full_page=True)


@pytest.fixture
def conectada(tela, edital):
    """Uma pessoa com cadastro completo e a inscrição aberta; devolve quem abre abas dela."""
    pessoa = Pessoa(edital).ate_abrir()

    def aba(viewport=CELULAR, **opcoes):
        p = tela._nova(viewport, **opcoes)
        cookie = pessoa.client.cookies["sessionid"].value
        p.context.add_cookies([{"name": "sessionid", "value": cookie, "url": tela.servidor.url}])
        p.goto(endereco())
        return p

    def endereco():
        return f"{tela.servidor.url}/selecoes/inscricoes/{Inscricao.objects.latest('created_at').pk}/"

    aba.pessoa, aba.endereco = pessoa, endereco
    return aba


def preencher(p):
    p.locator("#telefone").fill("(27) 99999-0000")
    p.locator("#telefone").blur()
    with p.expect_navigation():
        p.locator("#modalidade input[type=radio]").first.click()
    pendentes = p.locator(PENDENTES)
    while faltam := pendentes.count():
        pendentes.first.locator("input[type=file]").set_input_files(
            {"name": "documento.pdf", "mimeType": "application/pdf", "buffer": pdf().read()}
        )
        expect(pendentes).to_have_count(faltam - 1)


def na_inscricao(p):
    """Os dados do Edital estão em "Sua inscrição" (280), e não na revisão?"""
    return p.locator("#dados-do-edital").count() > 0


def ate_a_revisao(p):
    preencher(p)
    if na_inscricao(p):
        fatos(p)
    p.get_by_role("button", name="Revisar inscrição").click()
    expect(p.get_by_role("heading", name="Revisar e enviar")).to_be_visible()


def fatos(p, meses="36", nascimento="2000-01-01"):
    if p.locator("h1").inner_text() == "Revisar e enviar" and not p.locator(f"#fato-{MESES}").count():
        return  # Desde a 280, a revisão só confere.
    p.locator(f"#fato-{MESES}").fill(meses)
    p.locator(f"#fato-{NASCIMENTO}").fill(nascimento)
    p.locator(f"#fato-{NASCIMENTO}").blur()


def valores(p):
    if not p.locator(f"#fato-{MESES}").count():
        return p.locator("section[aria-labelledby=fatos-exigidos]").inner_text().split("\n")
    return [p.locator(f"#fato-{f}").input_value() for f in (MESES, NASCIMENTO)]


def enviar(p):
    p.locator("#veracidade").check()
    p.locator("#ciencia").check()
    p.get_by_role("button", name="Enviar inscrição").click()
    p.wait_for_load_state("networkidle")


# --- os dados pedidos na revisão ---------------------------------------------------------------


def test_fatos_perdidos(conectada, anotar):
    p = conectada()
    ate_a_revisao(p)
    fatos(p)
    p.reload()
    anotar("digitou e a página recarregou", valores(p))
    fatos(p)
    p.get_by_role("link", name="Editar").first.click()
    p.get_by_role("button", name="Revisar inscrição").click()
    anotar("tocou em Editar e voltou pela revisão", valores(p))
    fatos(p)
    p.get_by_role("link", name="Editar").first.click()
    p.go_back()
    p.wait_for_load_state()
    anotar("tocou em Editar e voltou pelo botão voltar", valores(p))


@pytest.mark.parametrize(
    "caso",
    [
        ("negativo", "-5", "2000-01-01"),
        ("futuro", "36", "2040-01-01"),
        ("absurdo", "36", "0200-01-01"),
        ("outra-pessoa", "36", "1950-05-05"),
        ("enorme", "99999999999", "2000-01-01"),
        ("seiscentos-anos", "7200", "2000-01-01"),
    ],
    ids=lambda c: c[0],
)
def test_fatos_impossiveis(conectada, anotar, caso):
    nome, meses, nascimento = caso
    p = conectada()
    respostas = []
    p.on("response", lambda r: respostas.append(r.status) if r.request.method == "POST" else None)
    if na_inscricao(p):
        preencher(p)
        respostas.clear()
        fatos(p, meses, nascimento)
        p.get_by_role("button", name="Revisar inscrição").click()
        p.wait_for_load_state("networkidle")
        if p.locator("#veracidade").count():
            enviar(p)
    else:
        ate_a_revisao(p)
        respostas.clear()
        fatos(p, meses, nascimento)
        enviar(p)
    anotar("meses e nascimento digitados", [meses, nascimento, "cadastro: 2000-01-01"])
    anotar("respostas do servidor", respostas)
    anotar("onde parou", p.locator("h1").inner_text())
    anotar("a tela diz", dito(p)[:3] or main(p)[:300])
    anotar("enviadas", Inscricao.objects.filter(status="SUBMETIDA").count())
    anotar("gravado", [[str(v.valor_data), v.valor_inteiro] for v in ValorDeFato.objects.all()])
    foto(p, f"fato-{nome}")


# --- "Seus dados" ------------------------------------------------------------------------------


def chegar_ao_codigo(tela, edital, pessoa, viewport=CELULAR, perfil=PERFIL_DOCENTE):
    DesafioDeAcesso.objects.all().delete()
    p = tela._nova(viewport)
    p.goto(f"{tela.servidor.url}/selecoes/{edital.id}/")
    p.locator(f'form[action$="/vagas/{perfil}/inscrever"] button').click()
    mail.outbox.clear()
    p.get_by_label("Seu e-mail").fill(pessoa.email)
    p.get_by_role("button", name="Receber código de acesso").click()
    p.wait_for_url("**/acesso/codigo")
    return p, codigo_do_email()


def codigo_do_email():
    return re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)


def confirmar(p, codigo):
    p.get_by_label("Código de seis dígitos").fill(codigo)
    p.locator("form:has(#codigo) button").click()
    p.wait_for_load_state("networkidle")


def test_cadastro_digitado_e_recarregado(tela, edital, anotar):
    pessoa = Pessoa(edital)
    p, codigo = chegar_ao_codigo(tela, edital, pessoa)
    confirmar(p, codigo)
    p.get_by_label("Nome civil completo").fill("Maria de Oliveira Santos")
    p.get_by_label("CPF").fill(cpf(pessoa.n))
    p.get_by_label("Data de nascimento").fill("01/01/2000")
    p.reload()
    anotar(
        "nome, CPF e nascimento digitados, e a página recarregou",
        [p.locator(f"#{c}").input_value() for c in ("nome", "cpf", "data_nascimento")],
    )
    # Um erro só não pode custar o resto.
    p.get_by_label("Nome civil completo").fill("Maria de Oliveira Santos")
    p.get_by_label("CPF").fill("111.111.111-11")
    p.get_by_label("Data de nascimento").fill("01/01/2000")
    p.get_by_role("button", name="Salvar dados e continuar a inscrição").click()
    p.wait_for_load_state("networkidle")
    anotar(
        "CPF inválido: o que ficou nos campos",
        [p.locator(f"#{c}").input_value() for c in ("nome", "cpf", "data_nascimento")],
    )
    anotar("CPF inválido: o que se diz", [e.inner_text() for e in p.locator(".recusa").all()])


# --- código --------------------------------------------------------------------------------------


def test_codigo_errado_vencido_e_reenviado(tela, edital, anotar):
    pessoa = Pessoa(edital).entrar().completar_dados()
    p, codigo = chegar_ao_codigo(tela, edital, pessoa)
    errado = "000000" if codigo != "000000" else "111111"
    for n in range(1, 7):
        confirmar(p, errado)
        anotar(f"código errado, {n}ª vez", [e.inner_text() for e in p.locator("main .recusa").all()])
    DesafioDeAcesso.objects.all().delete()
    p, codigo = chegar_ao_codigo(tela, edital, pessoa)
    anotar("reenviar está desligado durante a espera", p.get_by_role("button", name="Reenviar código").is_disabled())
    for d in DesafioDeAcesso.objects.all():
        for campo in d._meta.fields:
            if campo.name in ("expira_em", "expires_at"):
                DesafioDeAcesso.objects.filter(pk=d.pk).update(
                    **{campo.name: timezone.now() - timedelta(minutes=1)}
                )
    confirmar(p, codigo)
    anotar("código vencido", [e.inner_text() for e in p.locator("main .recusa").all()] or main(p)[:300])
    # Colar com espaços, como alguns aplicativos copiam.
    DesafioDeAcesso.objects.all().delete()
    p, codigo = chegar_ao_codigo(tela, edital, pessoa)
    confirmar(p, f" {codigo[:3]} {codigo[3:]} ")
    anotar("colado com espaços", p.locator("h1").inner_text())


# --- voltar depois --------------------------------------------------------------------------------


def test_voltar_no_dia_seguinte(tela, conectada, edital, anotar):
    p = conectada()
    preencher(p)
    meu = p.url.split("#")[0]
    p.context.clear_cookies()
    DesafioDeAcesso.objects.all().delete()
    # Pelo endereço da inscrição, já sem sessão.
    p.goto(meu)
    anotar("abre o endereço da inscrição sem sessão", [p.locator("h1").inner_text(), main(p)[:500]])
    foto(p, "voltar-sem-sessao")
    p.goto(f"{tela.servidor.url}/selecoes/acesso")
    mail.outbox.clear()
    p.get_by_label("Seu e-mail").fill(conectada.pessoa.email)
    p.get_by_role("button", name="Receber código de acesso").click()
    anotar("botão do código", p.locator("form:has(#codigo) button").inner_text())
    confirmar(p, codigo_do_email())
    anotar("depois do código", [p.locator("h1").inner_text(), p.url.split("/", 3)[3]])
    anotar("telefone e documentos", [
        p.locator("#telefone").input_value() if p.locator("#telefone").count() else "não está na tela",
        DocumentoSubmetido.objects.count(),
    ])
    # Pela página da seleção, conectada: o que o cartão da vaga oferece a quem já começou.
    p.goto(f"{tela.servidor.url}/selecoes/{edital.id}/")
    anotar("na página da seleção, a vaga começada oferece", [
        b.inner_text() for b in p.locator(f"#vaga-{PERFIL_DOCENTE} a, #vaga-{PERFIL_DOCENTE} button").all()
    ])
    p.goto(f"{tela.servidor.url}/selecoes/inscricoes/")
    anotar("Minhas inscrições", main(p)[:400])


def test_link_direto_da_campanha(tela, edital, anotar):
    p = tela._nova(CELULAR)
    url = f"{tela.servidor.url}/selecoes/{edital.id}/?utm_source=whatsapp&utm_campaign=x#vaga-{PERFIL_TECNICO}"
    resposta = p.goto(url)
    anotar("link com campanha e âncora da vaga", resposta.status)
    cartao = p.locator(f"#vaga-{PERFIL_TECNICO}")
    anotar("o cartão da vaga aparece no alto da tela (em telas)", round(
        p.evaluate("e => e.getBoundingClientRect().top / innerHeight", cartao.element_handle()), 2))
    botao = cartao.get_by_role("button", name="Inscrever-se nesta vaga")
    anotar("o botão está à vista", p.evaluate(
        "e => e.getBoundingClientRect().bottom <= innerHeight", botao.element_handle()))
    anotar("prazo à vista no cartão", bool(re.search(r"\d{2}/\d{2}/\d{4}", cartao.inner_text())))
    resposta = p.goto(f"{tela.servidor.url}/selecoes/{edital.id}/vagas/{PERFIL_TECNICO}/inscrever")
    anotar("quem abre o endereço do botão (GET)", [resposta.status, p.locator("body").inner_text()[:200]])


# --- envio, prazo, abas, saída ---------------------------------------------------------------------


def test_envio_duplicado_e_lento(conectada, anotar, monkeypatch):
    p = conectada()
    ate_a_revisao(p)
    fatos(p)
    verdadeiro = views.enviar_inscricao

    def lento(*a, **k):
        time.sleep(4)
        return verdadeiro(*a, **k)

    monkeypatch.setattr(views, "enviar_inscricao", lento)
    p.locator("#veracidade").check()
    p.locator("#ciencia").check()
    botao = p.get_by_role("button", name="Enviar inscrição")
    antes = main(p)
    pedidos = []
    p.on("request", lambda r: pedidos.append(r.url) if r.method == "POST" else None)
    caixa = botao.bounding_box()
    onde = caixa["x"] + 20, caixa["y"] + 10
    mail.outbox.clear()
    p.mouse.click(*onde)
    p.wait_for_timeout(600)
    anotar("meio segundo depois de tocar em Enviar", [
        p.url.rsplit("/", 1)[1], main(p) == antes, dito(p)])
    p.mouse.click(*onde)
    p.wait_for_url("**/comprovante", timeout=20_000)
    anotar("pedidos mandados com dois toques", len(pedidos))
    anotar("inscrições enviadas e mensagens", [
        Inscricao.objects.filter(status="SUBMETIDA").count(), len(mail.outbox)])
    anotar("terminou em", p.locator("h1").inner_text())
    p.go_back()
    p.wait_for_load_state("networkidle")
    anotar("voltar depois de enviada", [p.url.split("/", 3)[3][-30:], p.locator("h1").inner_text()])


def test_sem_internet_ao_enviar(conectada, anotar):
    p = conectada()
    ate_a_revisao(p)
    fatos(p)
    p.locator("#veracidade").check()
    p.locator("#ciencia").check()
    p.context.set_offline(True)
    try:
        p.get_by_role("button", name="Enviar inscrição").click()
        p.wait_for_timeout(800)
        anotar("sem internet, a tela", p.url[:60])
    except Exception as erro:  # noqa: BLE001
        anotar("sem internet, a tela", str(erro)[:100])
    p.context.set_offline(False)
    p.go_back()
    p.wait_for_load_state("networkidle")
    anotar("voltou: o que ficou", valores(p) if p.locator(f"#fato-{MESES}").count() else p.url)
    anotar("enviadas", Inscricao.objects.filter(status="SUBMETIDA").count())


def test_prazo_encerra_no_meio(conectada, edital, api_client, anotar):
    p = conectada()
    ate_a_revisao(p)
    fatos(p)
    encerrar_inscricoes(api_client, edital, timezone.now() - timedelta(minutes=1))
    enviar(p)
    anotar("enviar depois do fim", [p.locator("h1").inner_text(), dito(p)])
    foto(p, "prazo-encerrado-revisao")
    p.goto(conectada.endereco())
    anotar("a inscrição depois do fim", dito(p))
    foto(p, "prazo-encerrado-inscricao")


def test_prazo_a_vista(conectada, anotar):
    """A pessoa sabe até quando pode, enquanto preenche?"""
    p = conectada()
    padrao = r"(at[ée] \d{2}/\d{2}|\d{2}/\d{2}/\d{4})"
    anotar("prazo escrito em Sua inscrição", re.findall(padrao, main(p)))
    ate_a_revisao(p)
    anotar("prazo escrito na revisão", re.findall(padrao, main(p).replace("01/01/2000", "")))


def test_sair_em_computador_compartilhado(conectada, tela, edital, anotar):
    p = conectada(DESKTOP)
    preencher(p)
    p.get_by_role("button", name="Sair").click()
    p.wait_for_load_state("networkidle")
    anotar("sair leva a", p.url.split("/", 3)[3])
    p.go_back()
    p.wait_for_load_state("networkidle")
    texto = p.locator("body").inner_text()
    anotar("voltar depois de sair mostra dados da pessoa", "Pessoa de Teste" in texto or "99999" in texto)


def test_duas_vagas_em_duas_abas(conectada, tela, edital, anotar):
    a = conectada()
    b = a.context.new_page()
    b.goto(f"{tela.servidor.url}/selecoes/{edital.id}/")
    b.locator(f'form[action$="/vagas/{PERFIL_TECNICO}/inscrever"] button').click()
    b.wait_for_load_state("networkidle")
    anotar("outra vaga na segunda aba", [b.locator("h1").inner_text(), b.locator("p.sub").first.inner_text()])
    preencher(a)
    a.get_by_role("button", name="Revisar inscrição").click()
    a.wait_for_load_state("networkidle")
    anotar("a primeira aba continua na dela", "Professor de Informática" in main(a))
    anotar("rascunhos", Inscricao.objects.count())


def test_sessao_que_acaba_no_meio(conectada, anotar):
    p = conectada()
    ate_a_revisao(p)
    fatos(p)
    p.context.clear_cookies()
    enviar(p)
    anotar("sessão acabou e tocou em Enviar", [p.url.split("/", 3)[3], p.locator("h1").inner_text(), main(p)[:600]])
    foto(p, "sessao-acabou")


# --- arquivos --------------------------------------------------------------------------------------


def test_arquivos_que_nao_servem(conectada, anotar):
    p = conectada()
    with p.expect_navigation():
        p.locator("#modalidade input[type=radio]").first.click()
    casos = {
        "foto JPG": ("foto.jpg", "image/jpeg", b"\xff\xd8\xff\xe0" + b"0" * 3000),
        "foto HEIC": ("IMG_0001.HEIC", "image/heic", b"\x00\x00\x00\x18ftypheic" + b"0" * 3000),
        "Word": ("curriculo.docx", "application/octet-stream", b"PK\x03\x04" + b"0" * 3000),
        "Word renomeado para pdf": ("curriculo.pdf", "application/pdf", b"PK\x03\x04" + b"0" * 3000),
        "vazio": ("vazio.pdf", "application/pdf", b""),
        "11 MB": ("grande.pdf", "application/pdf", b"%PDF-1.4\n" + b"0" * (11 * 1024 * 1024)),
        "PDF cortado": ("cortado.pdf", "application/pdf", b"%PDF-1.4\n1 0 obj"),
    }
    for nome, (arquivo, tipo, corpo) in casos.items():
        item = p.locator("#documentos li.requisito").first
        campo = item.locator("input[type=file]").first
        antes = DocumentoSubmetido.objects.count()
        campo.set_input_files({"name": arquivo, "mimeType": tipo, "buffer": corpo})
        p.wait_for_timeout(1500)
        recados = [
            " ".join(r.inner_text().split())
            for r in p.locator("#documentos .recusa, #documentos .recusa-do-envio").all()
        ]
        anotar(nome, [f"guardou: {DocumentoSubmetido.objects.count() > antes}", recados[:2]])


# --- acesso ----------------------------------------------------------------------------------------


def larguras(p):
    return p.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")


def test_letra_ampliada(tela, conectada, edital, anotar):
    """200%, como quem aumenta a página no navegador: o celular de 375 passa a ter 188 de largura útil;
    e a letra do sistema em 200%, que aumenta só o texto."""
    paginas = {"selecao": f"{tela.servidor.url}/selecoes/{edital.id}/", "inscricao": conectada.endereco()}
    for modo, viewport in (("zoom 200% (188 px)", {"width": 188, "height": 406}), ("320 px", {"width": 320, "height": 640})):
        p = conectada(viewport)
        for nome, url in paginas.items():
            p.goto(url)
            anotar(f"{modo}, {nome}: sobra de lado", larguras(p))
            foto(p, f"{re.sub(r'[^0-9a-z]+', '-', modo)}-{nome}")
    p = conectada()
    for nome, url in paginas.items():
        p.goto(url)
        cdp = p.context.new_cdp_session(p)
        cdp.send("Page.enable")
        cdp.send("Page.setFontSizes", {"fontSizes": {"standard": 32, "fixed": 26}})
        p.reload()
        anotar(f"letra do sistema 200%, {nome}: sobra de lado e corpo", [
            larguras(p), p.evaluate("getComputedStyle(document.body).fontSize")])
        foto(p, f"letra-200-{nome}")


def test_so_teclado(tela, edital, anotar):
    pessoa = Pessoa(edital)
    DesafioDeAcesso.objects.all().delete()
    p = tela._nova(DESKTOP)
    p.goto(f"{tela.servidor.url}/selecoes/{edital.id}/")

    def ir_ate(teste, limite=80):
        for n in range(1, limite):
            p.keyboard.press("Tab")
            if p.evaluate(f"(() => {{ const e = document.activeElement; return Boolean({teste}); }})()"):
                contorno = p.evaluate(
                    "(() => { const s = getComputedStyle(document.activeElement);"
                    "return s.outlineStyle !== 'none' || s.boxShadow !== 'none'; })()"
                )
                return n, contorno
        return None, None

    anotar("tabs até o primeiro Inscrever-se, e foco visível", ir_ate("e.textContent.includes('Inscrever-se nesta vaga') && e.tagName === 'BUTTON'"))
    p.keyboard.press("Enter")
    p.wait_for_url("**/acesso?**")
    mail.outbox.clear()
    p.keyboard.type(pessoa.email)
    p.keyboard.press("Enter")
    p.wait_for_url("**/acesso/codigo")
    p.keyboard.type(codigo_do_email())
    p.keyboard.press("Enter")
    p.wait_for_url("**/meus-dados")
    p.keyboard.type("Maria de Oliveira Santos")
    ir_ate("e.id === 'cpf'")
    p.keyboard.type(cpf(pessoa.n))
    anotar("do CPF à data, tabs", ir_ate("e.id === 'data_nascimento'"))
    p.keyboard.type("01012000")
    p.keyboard.press("Enter")
    p.wait_for_load_state("networkidle")
    anotar("Enter nos dados leva a", p.locator("h1").inner_text())
    anotar("tabs até o telefone", ir_ate("e.id === 'telefone'"))
    p.keyboard.type("27999990000")
    anotar("tabs até a modalidade", ir_ate("e.name === 'modalidade'"))
    with p.expect_navigation():
        p.keyboard.press("Space")
    p.wait_for_load_state("networkidle")
    anotar("tabs até o primeiro arquivo", ir_ate("e.type === 'file'"))


def test_teclado_virtual_aberto(tela, edital, anotar):
    """O teclado do celular toma cerca de metade da altura: o campo e o botão cabem no que resta?"""
    pessoa = Pessoa(edital)
    p, codigo = chegar_ao_codigo(tela, edital, pessoa)
    p.set_viewport_size({"width": 375, "height": 420})

    def cabem(campo, botao):
        p.locator(campo).focus()
        p.locator(campo).scroll_into_view_if_needed()
        return p.evaluate(
            "([c, b]) => Math.round(b.getBoundingClientRect().bottom - c.getBoundingClientRect().top)",
            [p.locator(campo).element_handle(), p.locator(botao).first.element_handle()],
        )

    anotar("código: do campo ao fim do botão, em px (cabe em 420?)", cabem("#codigo", "form:has(#codigo) button"))
    foto(p, "teclado-codigo")
    confirmar(p, codigo)
    anotar("dados: da data ao fim do botão, em px", cabem("#data_nascimento", "form:has(#cpf) button.principal"))


def test_conexao_lenta(tela, edital, anotar):
    """Peso e tempo de cada tela num 3G ruim: 400 kbps, 400 ms de latência, sem nada em cache."""
    p = tela._nova(CELULAR)
    cdp = p.context.new_cdp_session(p)
    cdp.send("Network.enable")
    total = {"bytes": 0}
    cdp.on("Network.loadingFinished", lambda e: total.__setitem__("bytes", total["bytes"] + e["encodedDataLength"]))
    cdp.send("Network.emulateNetworkConditions", {
        "offline": False, "latency": 400, "downloadThroughput": 50_000, "uploadThroughput": 50_000})

    def medir(nome, ato):
        total["bytes"] = 0
        inicio = time.monotonic()
        ato()
        p.wait_for_load_state("load")
        anotar(f"{nome}: segundos e KB", [round(time.monotonic() - inicio, 1), round(total["bytes"] / 1024)])

    pessoa = Pessoa(edital)
    medir("página da seleção", lambda: p.goto(f"{tela.servidor.url}/selecoes/{edital.id}/"))
    medir("ao e-mail", lambda: p.locator(f'form[action$="/vagas/{PERFIL_DOCENTE}/inscrever"] button').click())
    mail.outbox.clear()
    p.get_by_label("Seu e-mail").fill(pessoa.email)
    medir("ao código", lambda: p.get_by_role("button", name="Receber código de acesso").click())
    p.wait_for_url("**/acesso/codigo")
    p.get_by_label("Código de seis dígitos").fill(codigo_do_email())
    medir("aos dados", lambda: p.locator("form:has(#codigo) button").click())
    p.wait_for_url("**/meus-dados")
    p.get_by_label("Nome civil completo").fill("Maria de Oliveira Santos")
    p.get_by_label("CPF").fill(cpf(pessoa.n))
    p.get_by_label("Data de nascimento").fill("01/01/2000")
    medir("à inscrição", lambda: p.get_by_role("button", name="Salvar dados e continuar a inscrição").click())
