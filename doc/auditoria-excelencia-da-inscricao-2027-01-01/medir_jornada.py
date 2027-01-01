"""Quanto cada pessoa faz para se inscrever, contado num navegador de verdade (não é teste da suíte).

Um Edital, quatro vagas iguais, com 0, 1, 2 e 6 documentos. Quatro pessoas, no celular e no
computador. Copie para `backend/tests/navegador/test_zz_medir.py` e rode com `MEDIDA_SAIDA=<pasta>`.
`VARIANTE` só dá nome à saída: `hoje`, `proposta` (com `proposta.patch`) ou `depois`
(com a `274` e a `275`). O botão "Anexar" se toca só quando está na tela.

O tempo mínimo é o do modelo de teclas (Card, Moran e Newell): 0,28 s por tecla, 1,6 s por toque e
1,35 s por decisão. É o piso de quem conhece a tela e não lê, e não inclui a espera do código.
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

from processo_seletivo.identidade.models import DesafioDeAcesso  # noqa: E402
from processo_seletivo.inscricoes.models import Inscricao  # noqa: E402
from tests.fixtures.candidato import pdf  # noqa: E402
from tests.fixtures.edital import identificador  # noqa: E402
from tests.fixtures.jornada_de_inscricao import Pessoa  # noqa: E402
from tests.fixtures.selecao import publicar_selecao, rascunho_de_selecao  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
TECLA, TOQUE, DECISAO = 0.28, 1.6, 1.35
DOCUMENTOS = (0, 1, 2, 6)
NOMES = ["Diploma", "Histórico escolar", "Documento com foto", "Comprovante de experiência"]
NOMES += ["Currículo", "Comprovante de residência"]
PESSOAS = (
    "primeiro acesso",
    "cadastro incompleto",
    "completo, desconectada",
    "completo, conectada",
)
VARIANTE = os.getenv("VARIANTE", "hoje")


def vaga(n):
    return str(identificador(401, n))


@pytest.fixture
def edital(raiz_de_arquivos, api_client, manager_headers, process_payload):
    agora = timezone.now()
    rascunho = rascunho_de_selecao()
    perfis, exigidos = [], []
    for n, quantos in enumerate((*DOCUMENTOS, 0)):
        perfil = rascunho_de_selecao(n)["profiles"][0]
        perfil["code"] = f"VAGA-{n}"
        perfil["name"] = f"Professor de Informática {n + 1}"
        perfil["classificationMilestones"][0]["code"] = f"SORT-{n}"
        perfis.append(perfil)
        for d in range(quantos):
            exigidos.append(
                {
                    "id": identificador(900 + 10 * n + d, 0),
                    "key": f"doc-{n}-{d}",
                    "name": NOMES[d],
                    "instructions": "Arquivo legível.",
                    "profileId": perfil["id"],
                    "required": True,
                    "order": len(exigidos) + 1,
                }
            )
    rascunho["profiles"], rascunho["documentRequirements"] = perfis, exigidos
    rascunho["schedule"][0].update(
        startAt=(agora - timedelta(days=1)).isoformat(),
        endAt=(agora + timedelta(days=10)).isoformat(),
        isRegistrationPeriod=True,
    )
    return publicar_selecao(api_client, manager_headers, process_payload, rascunho=rascunho)


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()


class Mao:
    def __init__(self, pagina):
        self.pagina = pagina
        self.telas, self.acoes = [], []
        self.palavras, self.altura, self.rolagem = 0, [], 0.0
        self._vistas = set()
        self.conta = dict.fromkeys(
            ("toques", "teclas", "decisoes", "campos", "confirmacoes", "arquivos", "esperas", "trocas_de_app"), 0
        )
        pagina.on("framenavigated", self._navegou)

    def _navegou(self, quadro):
        if quadro == self.pagina.main_frame:
            caminho = re.sub(r"[0-9a-f]{8}-[0-9a-f-]{27}", "·", quadro.url.split("/", 3)[3])
            self.telas.append(caminho.split("?")[0].split("#")[0])

    def olhar(self):
        """As palavras e a altura da tela em que a pessoa está, uma vez por endereço."""
        self.pagina.wait_for_load_state()
        caminho = re.sub(r"[0-9a-f]{8}-[0-9a-f-]{27}", "·", self.pagina.url.split("/", 3)[3])
        caminho = caminho.split("?")[0].split("#")[0]
        if caminho in self._vistas:
            return
        self._vistas.add(caminho)
        texto = self.pagina.locator("main").inner_text()
        self.palavras += len(re.findall(r"\w+", texto))
        telas = self.pagina.evaluate("document.documentElement.scrollHeight / window.innerHeight")
        self.altura.append([caminho, len(re.findall(r"\w+", texto)), round(telas, 1)])

    def _rolar(self, antes):
        """Quanto a página rolou para o alvo aparecer, em telas. É o mínimo, sem procurar."""
        agora = self.pagina.evaluate("window.scrollY / window.innerHeight")
        self.rolagem += abs(agora - antes)

    def _somar(self, **quanto):
        for nome, n in quanto.items():
            self.conta[nome] += n

    def tocar(self, nome, alvo, **mais):
        self.olhar()
        antes = self.pagina.evaluate("window.scrollY / window.innerHeight")
        alvo.scroll_into_view_if_needed()
        self._rolar(antes)
        alvo.click()
        self.acoes.append(nome)
        self._somar(toques=1, decisoes=1, **mais)

    def escrever(self, alvo, texto):
        self.olhar()
        antes = self.pagina.evaluate("window.scrollY / window.innerHeight")
        alvo.scroll_into_view_if_needed()
        self._rolar(antes)
        alvo.click()
        alvo.press_sequentially(texto)
        self._somar(toques=1, decisoes=1, campos=1, teclas=len(texto))

    def resumo(self):
        c = self.conta
        piso = c["teclas"] * TECLA + c["toques"] * TOQUE + c["decisoes"] * DECISAO
        # A mesma página duas vezes, sem ser a da inscrição, a que se volta a cada documento.
        voltas = sum(self.telas.count(t) - 1 for t in set(self.telas))
        repetidas = sum(
            self.acoes.count(a) - 1 for a in set(self.acoes) if a == "Inscrever-se nesta vaga"
        )
        return {
            **c,
            "telas": len(self.telas),
            "voltas": voltas,
            "repetidas": repetidas,
            "piso_s": round(piso),
            "palavras": self.palavras,
            "rolagem": round(self.rolagem, 1),
            "altura": self.altura,
        }


def preparar(tela, edital, pessoa, quem, viewport):
    """Deixa a pessoa como ela está antes do primeiro toque. Nada daqui se conta."""
    if quem == "cadastro incompleto":
        pessoa.entrar()
    elif quem.startswith("completo"):
        # Inscreveu-se antes, noutra vaga: o telefone já é conhecido.
        previa = vaga(len(DOCUMENTOS))
        pessoa.ate_abrir(previa)
        inscricao = pessoa.inscricao(previa)
        from processo_seletivo.inscricoes.application.rascunho import gravar_dados
        from processo_seletivo.inscricoes.application.submissao import enviar_inscricao
        from processo_seletivo.portal.identidade import contrato_de
        from tests.fixtures.cancelamento import DECLARACOES

        quem_e = contrato_de(pessoa.conta)
        inscricao = gravar_dados(
            identidade=quem_e,
            inscricao=inscricao,
            dados={
                "telefone": "(27) 99999-0000",
                "modality_id": str(identificador(403, len(DOCUMENTOS))),
            },
        )
        enviar_inscricao(
            identidade=quem_e,
            inscricao=inscricao,
            declaracoes=DECLARACOES,
            idempotency_key=f"previa-{inscricao.pk}",
        )
    # O código da preparação foi há segundos, e a espera de reenvio barraria o da pessoa.
    DesafioDeAcesso.objects.all().delete()
    pagina = tela._nova(viewport)
    if quem == "completo, conectada":
        cookie = pessoa.client.cookies["sessionid"].value
        pagina.context.add_cookies(
            [{"name": "sessionid", "value": cookie, "url": tela.servidor.url}]
        )
    return pagina


def inscrever(mao, edital, pessoa, perfil, guardar=lambda nome: None):
    p = mao.pagina
    botao = p.locator(f'form[action$="/vagas/{perfil}/inscrever"] button')
    mao.tocar("Inscrever-se nesta vaga", botao)
    if "/acesso" in p.url:
        guardar("email")
        mail.outbox.clear()
        mao._somar(esperas=1, trocas_de_app=2)
        mao.escrever(p.get_by_label("Seu e-mail"), pessoa.email)
        mao.tocar("Receber código", p.get_by_role("button", name="Receber código de acesso"))
        p.wait_for_url("**/acesso/codigo")
        guardar("codigo")
        codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
        mao.escrever(p.get_by_label("Código de seis dígitos"), codigo)
        mao.tocar("Entrar", p.locator("form:has(#codigo) button"))
        p.wait_for_url(lambda url: not url.endswith("/acesso/codigo"))
    if "/meus-dados" in p.url:
        guardar("dados")
        mao.escrever(p.get_by_label("Nome civil completo"), "Maria de Oliveira Santos")
        mao.escrever(p.get_by_label("CPF"), cpf(pessoa.n))
        mao.escrever(p.get_by_label("Data de nascimento"), "01012000")
        mao.tocar(
            "Salvar e continuar",
            p.get_by_role("button", name="Salvar dados e continuar a inscrição"),
        )
    if botao.count() and botao.is_visible():
        guardar("vaga-de-novo")
        mao.tocar("Inscrever-se nesta vaga", botao)
    expect(p.get_by_role("heading", name="Sua inscrição", level=1)).to_be_visible()
    guardar("inscricao")


def cpf(n):
    from tests.fixtures.jornada_de_inscricao import cpf as gerar

    return gerar(n)


def preencher_e_enviar(mao, guardar=lambda nome: None):
    p = mao.pagina
    telefone = p.locator("#telefone")
    if not telefone.input_value():
        mao.escrever(telefone, "27999990000")
    modalidade = p.locator("#modalidade")
    if modalidade.evaluate("e => e.tagName") == "SELECT":
        with p.expect_navigation():
            modalidade.select_option(index=1)
        mao._somar(toques=2, decisoes=1, campos=1, esperas=1)
    else:
        with p.expect_navigation():
            p.locator("#modalidade input[type=radio]").first.click()
        mao._somar(toques=1, decisoes=1, campos=1, esperas=1)
    mao.olhar()
    pendentes = p.locator("#documentos form[data-envio]:not(details form)")
    n = 0
    while faltam := pendentes.count():
        formulario = pendentes.first
        formulario.locator("input[type=file]").set_input_files(
            {"name": "documento.pdf", "mimeType": "application/pdf", "buffer": pdf().read()}
        )
        # Tocar em "Escolher arquivo", abrir a pasta e tocar no arquivo.
        mao._somar(toques=3, decisoes=2, arquivos=1, esperas=1, trocas_de_app=2)
        botao = formulario.get_by_role("button", name="Anexar")
        if botao.count():
            guardar(f"escolhido-{n}")
            mao.tocar("Anexar", botao)
        expect(pendentes).to_have_count(faltam - 1)
        n += 1
        guardar(f"anexado-{n}")
    mao.tocar("Revisar inscrição", p.get_by_role("button", name="Revisar inscrição"))
    expect(p.get_by_role("heading", name="Revisar e enviar")).to_be_visible()
    guardar("revisao")
    mao.tocar("Veracidade", p.locator("#veracidade"), confirmacoes=1)
    mao.tocar("Ciência", p.locator("#ciencia"), confirmacoes=1)
    mao.tocar("Enviar inscrição", p.get_by_role("button", name="Enviar inscrição"))
    p.wait_for_url(lambda url: not url.endswith("/revisao"))
    mao.olhar()
    guardar("enviada")


@pytest.mark.parametrize("onde", ["celular", "computador"])
@pytest.mark.parametrize("quem", PESSOAS)
def test_medir(tela, edital, quem, onde):
    viewport = CELULAR if onde == "celular" else DESKTOP
    saida = Path(os.environ["MEDIDA_SAIDA"])
    linhas = []
    for n, documentos in enumerate(DOCUMENTOS):
        pessoa = Pessoa(edital)
        pagina = preparar(tela, edital, pessoa, quem, viewport)
        pagina.goto(f"{tela.servidor.url}/selecoes/{edital.id}/")
        enviadas = Inscricao.objects.filter(status="SUBMETIDA").count()

        def guardar(nome, pagina=pagina, documentos=documentos):
            if onde == "celular" and documentos == 2 and quem == "completo, desconectada":
                pasta = saida / "telas" / VARIANTE
                pasta.mkdir(parents=True, exist_ok=True)
                (pasta / f"{nome}.html").write_text(pagina.content())
                pagina.screenshot(path=str(pasta / f"{nome}.png"))

        guardar("vaga")
        mao = Mao(pagina)
        inscrever(mao, edital, pessoa, vaga(n), guardar)
        preencher_e_enviar(mao, guardar)
        assert Inscricao.objects.filter(status="SUBMETIDA").count() == enviadas + 1
        linhas.append({"quem": quem, "onde": onde, "documentos": documentos, **mao.resumo()})
    nome = f"{VARIANTE}-{PESSOAS.index(quem)}-{onde}.json"
    (saida / nome).write_text(json.dumps(linhas, ensure_ascii=False))
