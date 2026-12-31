"""TEMPORÁRIO: mede e fotografa as jornadas de hoje. Não vai para o repositório."""

import json
import os
from datetime import timedelta
from pathlib import Path

import pytest

expect = pytest.importorskip("playwright.sync_api").expect

from django.utils import timezone  # noqa: E402

from processo_seletivo.processos.models import Edital, ProcessoSeletivo  # noqa: E402
from processo_seletivo.seguranca import acessos as catalogo  # noqa: E402
from tests.fixtures.autoridades import registrar_unidade  # noqa: E402
from tests.seguranca.apoio import no_processo, pessoa, vincular  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
SAIDA = Path(os.environ["JORNADAS_SAIDA"])
LARGURA = int(os.environ.get("LARGURA", "1280"))
SUF = "" if LARGURA == 1280 else "-celular"
CURSOS = ("Tutores a distância", "Pós em Educação Inclusiva", "Professor formador UAB")


class Medida:
    """Conta o que a pessoa faz: cliques, páginas que carregam e campos escritos."""

    def __init__(self, nome, pagina):
        self.nome, self.pagina = nome, pagina
        self.cliques = self.paginas = self.campos = 0
        self.passos = []
        self.ligada = True
        pagina.on("domcontentloaded", self._navegou)

    def _navegou(self, _pagina):
        if self.ligada:
            self.paginas += 1

    MENU = {
        "Acessos da unidade": "/gestao/acessos",
        "Processos Seletivos": "/gestao/",
        "Minhas atividades": "/gestao/minhas-etapas",
    }

    def clicar(self, papel, nome, **k):
        if LARGURA < 700 and nome in self.MENU:
            self.pagina.goto(self.pagina.url.split("/gestao")[0] + self.MENU[nome])
            self.cliques += 1
            return
        exato = k.pop("exact", False)
        self.pagina.get_by_role(papel, name=nome, exact=exato).first.click()
        self.pagina.wait_for_load_state("networkidle")
        self.cliques += 1
        self.passos.append(f"clica {nome}")

    def marcar(self, rotulo):
        self.pagina.get_by_label(rotulo, exact=True).first.check()
        self.pagina.wait_for_load_state("networkidle")
        self.cliques += 1
        self.passos.append(f"marca {rotulo}")

    def escrever(self, rotulo, valor):
        self.pagina.get_by_label(rotulo).first.fill(valor)
        self.campos += 1
        self.passos.append(f"escreve {rotulo}")

    def foto(self, nome):
        assert self.pagina.evaluate("document.documentElement.scrollWidth") <= LARGURA, nome
        self.pagina.evaluate("window.scrollTo(0, 0)")
        self.pagina.screenshot(path=str(SAIDA / f"final-{nome}{SUF}.png"), full_page=True)

    def fechar(self):
        SAIDA.mkdir(exist_ok=True, parents=True)
        (SAIDA / f"final-{self.nome}{SUF}.json").write_text(
            json.dumps(
                {
                    "cliques": self.cliques,
                    "paginas": self.paginas,
                    "campos": self.campos,
                    "passos": self.passos,
                },
                ensure_ascii=False,
                indent=1,
            )
        )


def processo(unidade, codigo, titulo, *, quando, status="ATIVO", edital="EM_ELABORACAO"):
    novo = ProcessoSeletivo.objects.create(
        institution_scope=unidade,
        institutional_code=codigo,
        title=titulo,
        status=status,
        created_at=quando,
        created_by="fixture",
        last_changed_at=quando,
    )
    Edital.objects.create(
        processo=novo,
        institution_scope=unidade,
        number=codigo[-2:],
        year=2027,
        title=titulo,
        status=edital,
        created_at=quando,
        created_by="fixture",
    )
    return novo


@pytest.fixture
def cenario():
    for codigo, nome, sigla in (
        ("serra", "Campus Serra", "Serra"),
        ("vitoria", "Campus Vitória", "Vitória"),
        ("colatina", "Campus Colatina", "Colatina"),
    ):
        registrar_unidade(codigo, nome=nome, sigla=sigla)
    SAIDA.mkdir(exist_ok=True, parents=True)
    dora = pessoa("dora", nome="Dora Almeida", email="dora.almeida@exemplo.test")
    helena = pessoa("helena", nome="Helena Prado", email="helena.prado@exemplo.test")
    rita = pessoa("rita", nome="Rita Campos", email="rita.campos@exemplo.test")
    gil = pessoa("gil", nome="Gil Torres", email="gil.torres@exemplo.test")
    ana = pessoa("ana", nome="Ana Paula da Silva", email="ana.silva@exemplo.test")
    carlos = pessoa("carlos", nome="Carlos Braga", email="carlos.braga@exemplo.test")
    pessoa("lia", nome="Lia Moura", email="lia.moura@exemplo.test")
    vincular(dora, "cefor", catalogo.ADMINISTRADOR_DE_ACESSOS)
    vincular(helena, "cefor", "gestor")
    vincular(rita, "serra", catalogo.ADMINISTRADOR_DE_ACESSOS)
    vincular(gil, "serra", "gestor")
    return {"dora": dora, "helena": helena, "rita": rita, "gil": gil, "ana": ana, "carlos": carlos}


def entrar(jornada, quem):
    pagina = jornada.pessoa()
    pagina.set_viewport_size({"width": LARGURA, "height": 900})
    nomes = {
        "dora": "Dora Almeida",
        "helena": "Helena Prado",
        "rita": "Rita Campos",
        "gil": "Gil Torres",
        "ana": "Ana Paula da Silva",
        "carlos": "Carlos Braga",
        "lia": "Lia Moura",
    }
    emails = {**{q: "" for q in nomes}, "ana": "ana.silva@exemplo.test"}
    jornada.entrar(pagina, quem, nome=nomes[quem], email=emails[quem] or f"{quem}@exemplo.test")
    pagina.wait_for_load_state("networkidle")
    return pagina


def quem(m, termo="ana.silva", nome="Ana Paula da Silva"):
    m.pagina.get_by_label("Nome ou e-mail da pessoa").press_sequentially(termo, delay=15)
    m.campos += 1
    m.clicar("link", f"Escolher {nome}")


def dar_tres(m, foto=""):
    expect(m.pagina.get_by_role("heading", name="O que pode fazer?")).to_be_visible()
    for papel in ("Elaborador", "Homologador", "Julgador de recursos"):
        m.marcar(papel)
    if foto:
        m.foto(foto)
    m.clicar("button", "Conferir alterações")
    m.escrever("Motivo", "Portaria nº 12/2027")
    if foto:
        m.foto(foto + "-conferir")
    m.clicar("button", "Confirmar as 3 alterações")
    expect(m.pagina.get_by_text("Papéis alterados")).to_be_visible()


def test_1_na_unidade(jornada, cenario):
    m = Medida("1-unidade", entrar(jornada, "dora"))
    m.clicar("link", "Acessos da unidade")
    m.foto("1-lista")
    m.clicar("link", "Conceder ou alterar acesso")
    m.foto("1-vazia")
    quem(m)
    m.clicar("link", "Em toda a unidade")
    dar_tres(m, "1-unidade")
    m.fechar()


def _muitos(cenario):
    agora = timezone.now()
    for n in range(1, 61):
        p = processo(
            "cefor", f"PS-2027-{n:03d}", f"{CURSOS[n % 3]} {n}", quando=agora - timedelta(days=61 - n)
        )
        if n <= 38:
            no_processo(cenario["carlos"], p, "elaborador")
    return processo(
        "cefor", "PS-2027-061", "Tutores a distância 61", quando=agora, status="EM_ELABORACAO"
    )


def test_2_num_processo_recem_criado(jornada, cenario):
    _muitos(cenario)
    pagina = entrar(jornada, "dora")
    m = Medida("2-processo-novo", pagina)
    m.clicar("link", "Acessos da unidade")
    m.clicar("link", "Conceder ou alterar acesso")
    quem(m)
    m.clicar("link", "Num Processo Seletivo só")
    expect(m.pagina.locator("#sugeridos li")).to_have_count(5)
    m.foto("2-sugeridos")
    m.clicar("link", "PS-2027-061")
    dar_tres(m, "2-processo")
    m.fechar()
    pagina.goto(pagina.url.split("/gestao")[0] + "/gestao/acessos?em=processo")
    assert pagina.locator("tbody a").first.inner_text() == "PS-2027-061"
    m.foto("2-lista-de-processos")


def test_3_da_equipe(jornada, cenario):
    vincular(cenario["helena"], "cefor", catalogo.ADMINISTRADOR_DE_ACESSOS)
    alvo = _muitos(cenario)
    pagina = entrar(jornada, "helena")
    pagina.goto(pagina.url.split("/gestao")[0] + f"/gestao/processos/{alvo.pk}/equipe")
    pagina.wait_for_load_state("networkidle")
    m = Medida("3-equipe", pagina)
    m.clicar("link", "Conceder ou alterar")
    quem(m)
    dar_tres(m, "3-equipe")
    m.fechar()


def criar(m, codigo="PS-2027-062", titulo="Tutores a distância"):
    m.clicar("link", "Processos Seletivos")
    m.pagina.locator('a[href$="/processos/criar"]').first.click()
    m.pagina.wait_for_load_state("networkidle")
    m.cliques += 1
    m.passos.append("clica criar Processo")
    for campo, valor in (
        ("codigo", codigo),
        ("titulo", titulo),
        ("numero", codigo[-2:]),
        ("titulo_edital", titulo),
    ):
        m.pagina.locator(f"#{campo}").fill(valor)
        m.campos += 1
    m.escrever("E-mail de contato", "selecao@exemplo.test")
    m.pagina.get_by_role("button", name="Criar Processo e Edital").click()
    m.pagina.wait_for_load_state("networkidle")
    m.cliques += 1
    m.passos.append("envia a criação")
    expect(m.pagina.get_by_role("heading", name="O que fazer agora")).to_be_visible()


def elaborar(jornada, quem, nome):
    pagina = entrar(jornada, quem)
    m = Medida(nome, pagina)
    m.clicar("link", "Minhas atividades")
    m.foto(nome)
    m.clicar("link", "Continuar")
    assert "/compor" in pagina.url, pagina.url
    m.fechar()


def test_4_cefor_com_equipe_permanente(jornada, cenario):
    vincular(cenario["ana"], "cefor", "elaborador")
    vincular(cenario["carlos"], "cefor", "publicador")
    m = Medida("4-cefor", entrar(jornada, "helena"))
    criar(m)
    m.foto("4-depois-de-criar")
    (SAIDA / "processo.html").write_text(m.pagina.content())
    m.fechar()
    elaborar(jornada, "ana", "4-elaborador")


def test_5_campus_com_equipe_especifica(jornada, cenario):
    gil = entrar(jornada, "gil")
    m = Medida("5-gestor", gil)
    criar(m)
    m.foto("5-depois-de-criar")
    m.clicar("link", "Equipe")
    m.foto("5-equipe-vazia")
    (SAIDA / "equipe-vazia.html").write_text(gil.content())
    for termo, nome in (("lia.moura", "Lia Moura"), ("carlos.braga", "Carlos Braga")):
        gil.locator("#termo").press_sequentially(termo, delay=20)
        m.campos += 1
        gil.locator("#achadas button", has_text=nome).first.click()
        m.cliques += 1
        expect(gil.locator(".equipe-escolhidas", has_text=nome)).to_be_visible()
    gil.locator('input[name="preside"]').first.check()
    m.cliques += 1
    m.clicar("button", "Adicionar 2 pessoas")
    expect(gil.locator(".equipe-numeros")).to_be_visible()
    gil.wait_for_load_state("networkidle")
    m.foto("5-equipe-pronta")
    (SAIDA / "equipe-pronta.html").write_text(gil.content())
    texto = gil.locator(".equipe-numeros").inner_text()
    (SAIDA / "equipe-pronta.txt").write_text(texto)
    m.fechar()

    m = Medida("5-acessos", entrar(jornada, "rita"))
    m.clicar("link", "Acessos da unidade")
    m.clicar("link", "Processo seletivo específico")
    m.clicar("link", "PS-2027-062")
    for termo, nome, papel in (
        ("ana.silva", "Ana Paula da Silva", "Elaborador"),
        ("carlos.braga", "Carlos Braga", "Homologador"),
        ("lia.moura", "Lia Moura", "Publicador"),
    ):
        m.clicar("link", "Conceder neste Processo")
        quem(m, termo, nome)
        m.marcar(papel)
        m.clicar("button", "Conferir alterações")
        m.escrever("Motivo", "Portaria nº 12/2027")
        m.clicar("button", "Confirmar a alteração")
        expect(m.pagina.get_by_text("Papéis alterados")).to_be_visible()
    m.fechar()
    elaborar(jornada, "ana", "5-elaborador")


def test_6_quatro_unidades(jornada, cenario):
    agora = timezone.now()
    vincular(cenario["ana"], "cefor", "elaborador")
    for unidade, codigo, papel in (
        ("cefor", "PS-2027-017", None),
        ("cefor", "PS-2027-018", None),
        ("serra", "PS-2027-017", "homologador"),
        ("serra", "PS-2027-018", None),
        ("vitoria", "PS-2027-032", "julgador"),
        ("vitoria", "PS-2027-033", None),
        ("colatina", "PS-2027-017", None),
    ):
        p = processo(unidade, codigo, f"Seleção de {unidade}", quando=agora, edital="PUBLICADO")
        if papel:
            no_processo(cenario["ana"], p, papel)
    pagina = entrar(jornada, "ana")
    opcoes = pagina.get_by_label("Atuando em").locator("option").all_inner_texts()
    visto = {"opcoes": opcoes, "vazia": ""}
    for opcao in opcoes:
        if LARGURA < 700:
            pagina.get_by_role("button", name="Seções").click()
        pagina.get_by_label("Atuando em").select_option(label=opcao)
        pagina.get_by_role("button", name="Trocar").click()
        pagina.wait_for_load_state("networkidle")
        papel = pagina.locator(".nome-da-pessoa").inner_text()
        pagina.goto(pagina.url.split("/gestao")[0] + "/gestao/")
        pagina.wait_for_load_state("networkidle")
        pagina.screenshot(path=str(SAIDA / f"final-6-{opcao.split()[-1]}{SUF}.png"))
        assert pagina.evaluate("document.documentElement.scrollWidth") <= LARGURA
        codigos = [
            c for c in ("PS-2027-017", "PS-2027-018", "PS-2027-032", "PS-2027-033")
            if c in pagina.locator("main").inner_text()
        ]
        visto[opcao] = {"papel": papel, "processos": codigos}
    (SAIDA / "unidades.json").write_text(json.dumps(visto, ensure_ascii=False, indent=1))
