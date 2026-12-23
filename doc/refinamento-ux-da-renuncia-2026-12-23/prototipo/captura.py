"""Laboratório de captura do refinamento da renúncia. Não é teste do produto: fotografa as telas reais.

RENUNCIA_UX_SAIDA=<pasta>   onde gravar
RENUNCIA_UX_PROTOTIPO=<pasta>  templates/ e css da proposta para a gestão; vazio fotografa o código como está
"""
import copy
import os
import re
from datetime import datetime, timedelta
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")

from django.core import mail  # noqa: E402
from django.db.models.signals import pre_save  # noqa: E402
from django.urls import reverse  # noqa: E402
from django.utils import timezone  # noqa: E402

from processo_seletivo.convocacao.domain import nomes  # noqa: E402
from processo_seletivo.convocacao.models import Convocacao, RenunciaAVaga  # noqa: E402
from processo_seletivo.inscricoes.models import Inscricao  # noqa: E402
from tests.fixtures.duas_listas import montar_duas_listas  # noqa: E402
from tests.fixtures.renuncia import registrar_a_renuncia, renuncia_de, tornar_sem_efeito  # noqa: E402
from tests.fixtures.sorteio import LISTA_PPI, MARCO  # noqa: E402
from tests.navegador import test_jornada_da_renuncia as base  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
SAIDA = Path(os.environ.get("RENUNCIA_UX_SAIDA", "/tmp/ux"))
PROTO = os.environ.get("RENUNCIA_UX_PROTOTIPO", "")
NOMES = ["Ana Clara Ribeiro", "Bruno Tavares", "Marina Lopes Duarte", "Diego Nunes", "Elisa Prado",
         "Fábio Moreira", "Gisele Antunes"]
CURSO = "Curso Técnico Subsequente em Multimeios Didáticos"
LARGURAS = ((1280, 900, "d"), (375, 812, "m"))


def _nome_real(sender, instance, **_):
    if (instance.nome or "").startswith("Candidata "):
        n = int(instance.nome.split()[-1]) - 701
        instance.nome = NOMES[n % len(NOMES)]


@pytest.fixture
def cen(request, settings, gestor, api_client, manager_headers, process_payload, monkeypatch):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    settings.PORTAL_ATENDIMENTO = "selecao@exemplo.test"
    if PROTO:
        t = copy.deepcopy(settings.TEMPLATES)
        t[0]["DIRS"] = [Path(PROTO) / "templates", *t[0]["DIRS"]]
        settings.TEMPLATES = t
        # O nome da pessoa na conferência é o único dado que a tela de hoje não recebe.
        from processo_seletivo.interface import alcance_da_desistencia as alc
        da_renuncia = alc.da_renuncia
        monkeypatch.setattr(alc, "da_renuncia", lambda r: {**da_renuncia(r), "pessoa": r.inscricao.nome})
    from tests.fixtures import ocupacao_sorteada as os_

    original = os_.rascunho_sorteado_com_quadro

    def rascunho(**k):
        from tests.fixtures.documentos_da_convocacao import documentos_do_aluno

        r = original(**k)
        r["profiles"][0]["name"] = CURSO
        if "aceite" not in request.node.name:
            r["documentRequirements"] = [d for d in documentos_do_aluno() if d["moment"] == "AT_CALL"]
        return r

    monkeypatch.setattr(os_, "rascunho_sorteado_com_quadro", rascunho)
    process_payload["title"] = "Vagas Remanescentes do TMD"
    process_payload["firstEdital"] = {"number": "003", "year": 2027, "title": "Vagas Remanescentes do TMD"}
    pre_save.connect(_nome_real, sender=Inscricao)
    m = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    # O sorteio muda a cada execução; a pessoa do retrato, não: o antes e o depois mostram a mesma.
    from tests.fixtures.comissao import sem_imutabilidade_da_enviada
    with sem_imutabilidade_da_enviada():
        outras = iter(n for n in NOMES if n != "Marina Lopes Duarte")
        for i, ins in enumerate(m.certame["inscricoes"]):
            dela = str(ins.pk) == str(m.pessoa)
            Inscricao.objects.filter(pk=ins.pk).update(
                nome="Marina Lopes Duarte" if dela else next(outras),
                email="marina.duarte@exemplo.test" if dela else ins.email)
    m.vagar_a_ampla()
    venc = timezone.localtime() + timedelta(days=6)
    venc = venc.replace(hour=23, minute=59, second=0, microsecond=0)
    a = m.chamar(None, m.pessoa, chave="na-ampla", justifica_precedencia=True, vencimento=venc)
    b = m.chamar(LISTA_PPI, m.pessoa, chave="na-ppi", vencimento=venc)
    m.publicar(a, b)
    yield m
    pre_save.disconnect(_nome_real, sender=Inscricao)


def _vestir(pagina):
    """A folha da proposta entra no fim da folha do sistema, pelo mesmo endereço: a CSP continua valendo."""
    if not PROTO:
        return pagina
    raiz = Path(base.__file__).resolve().parents[2] / "processo_seletivo/interface/static/interface/telas"
    corpo = (raiz / "convocacao.css").read_text() + "\n" + (Path(PROTO) / "convocacao.css").read_text()
    pagina.route(
        re.compile(r"/convocacao(\.[0-9a-f]+)?\.css"),
        lambda route, _pedido: route.fulfill(status=200, content_type="text/css; charset=utf-8", body=corpo),
    )
    return pagina


class Foto:
    def __init__(self, navegador, servidor, cen):
        self.n, self.s, self.c, self.p, self.g = navegador, servidor, cen, {}, {}

    def pessoa(self, t, l, a):
        if t not in self.p:
            self.p[t] = _vestir(base._da_pessoa(self.n, self.s, self.c, largura=l, altura=a))
        return self.p[t]

    def comissao(self, t, l, a):
        if t not in self.g:
            self.g[t] = _vestir(base._da_comissao(self.n, self.s, largura=l, altura=a))
        return self.g[t]

    def portal(self, nome, rotulo, preparar=None):
        for l, a, t in LARGURAS:
            p = self.pessoa(t, l, a)
            url = self.s.url + (reverse("portal:inscricoes") if nome == "inscricoes"
                                else reverse(f"portal:{nome}", args=[self.c.pessoa]))
            r = p.goto(url)
            assert r.status == 200, (nome, r.status)
            if preparar:
                preparar(p)
            self.salvar(p, f"{rotulo}-{t}")

    def salvar(self, p, rotulo, alvo=None):
        if rotulo.startswith("p") and PROTO:
            base._anuncia_o_que_e(p)
            antes = p.viewport_size
            p.set_viewport_size({"width": 320, "height": 640})
            base._cabe_na_largura(p)
            p.set_viewport_size(antes)
        SAIDA.mkdir(parents=True, exist_ok=True)
        rol, vis = p.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        assert rol <= vis, (rotulo, rol, vis)
        assert p.evaluate("window.__violacoes") == [], rotulo
        if alvo:  # a barra fixa do celular cobriria o cartão numa janela baixa
            p.set_viewport_size({"width": p.viewport_size["width"], "height": 7000})
        (p.locator(alvo) if alvo else p).screenshot(path=str(SAIDA / f"{rotulo}.png"), **({} if alvo else {"full_page": True}))
        if rotulo[:3] in ("p01", "p02", "p03"):
            medidas = p.evaluate("""() => [...document.querySelectorAll('main a, main button')]
              .filter(e => /desistir|renunciar|receber o código|Confirmar minha/i.test(e.textContent))
              .map(e => { const r = e.getBoundingClientRect();
                return e.textContent.trim() + ' | topo ' + Math.round(r.top + scrollY) + ' | altura ' + Math.round(r.height) })""")
            with open(SAIDA / "medidas.txt", "a") as arq:
                arq.write(rotulo + "\n  " + "\n  ".join(medidas) + "\n")
        (SAIDA / f"{rotulo}.txt").write_text(p.locator(alvo or "main").first.inner_text())

    def gestao(self, rotulo, *, lista=LISTA_PPI, alvo=None, antes=None):
        for l, a, t in LARGURAS:
            g = self.comissao(t, l, a)
            g.set_viewport_size({"width": l, "height": a})
            destino = reverse("interface:convocacao", args=[self.c.edital.id, MARCO])
            g.goto(f"{self.s.url}{destino}?lista={lista}")
            if antes:
                antes(g)
            self.salvar(g, f"{rotulo}-{t}", alvo)


def _ate_a_confirmacao(p):
    p.get_by_text("Não vou ocupar esta vaga").click()
    p.get_by_role("link", name="Desistir desta vaga").click()
    p.locator("form button[type=submit]").last.click()
    p.wait_for_url("**/confirmar")


def _confirmar(p, codigo):
    p.get_by_label("Código recebido por e-mail").fill(codigo)
    p.get_by_role("checkbox").check()
    p.get_by_role("button", name="Confirmar minha renúncia à vaga").click()


def _cartao():
    return "article.chamada:has(.passo-da-chamada)"


def test_caminho(navegador, live_server, cen, django_db_blocker):
    f = Foto(navegador, live_server, cen)
    f.portal("convocacao", "p01-convocacao")
    f.portal("convocacao", "p18-oferta-aberta", preparar=lambda p: p.get_by_text("Não vou ocupar esta vaga").click())
    f.portal("renunciar-a-vaga", "p02-consequencias")
    d = f.pessoa("d", 1280, 900)
    d.goto(live_server.url + reverse("portal:convocacao", args=[cen.pessoa]))
    _ate_a_confirmacao(d)
    f.salvar(d, "p03-confirmar-d")
    codigo_html = mail.outbox[-1]
    (SAIDA / "e01-codigo.txt").write_text(codigo_html.subject + "\n\n" + codigo_html.body)
    _confirmar(d, "000000")
    f.salvar(d, "p04-erro-d")
    m = f.pessoa("m", 375, 812)
    from tests.fixtures.renuncia import assinatura_de
    codigo = base._codigo()
    from processo_seletivo.identidade.models import DesafioDeAcesso
    DesafioDeAcesso.objects.update(criado_em=timezone.now() - timedelta(minutes=2))
    m.goto(live_server.url + reverse("portal:convocacao", args=[cen.pessoa]))
    _ate_a_confirmacao(m)
    f.salvar(m, "p03-confirmar-m")
    _confirmar(m, "000000")
    f.salvar(m, "p04-erro-m")
    d.goto(live_server.url + reverse("portal:confirmar-renuncia", args=[cen.pessoa]))
    _confirmar(d, base._codigo())
    d.wait_for_url("**/renuncia")
    f.salvar(d, "p05-a-espera-d")
    recibo = mail.outbox[-1]
    (SAIDA / "e02-recibo.txt").write_text(recibo.subject + "\n\n" + recibo.body)
    for corpo, tipo in recibo.alternatives:
        (SAIDA / "e02-recibo.html").write_text(corpo)
    for l, a, t in LARGURAS:
        cont = navegador.new_page(viewport={"width": 700 if t == "d" else 375, "height": 700})
        cont.set_content((SAIDA / "e02-recibo.html").read_text())
        cont.screenshot(path=str(SAIDA / f"e02-recibo-{t}.png"), full_page=True)
    ato = RenunciaAVaga.objects.get()
    with d.expect_download() as baixado:
        d.get_by_role("link", name="Baixar o comprovante").click()
    baixado.value.save_as(str(SAIDA / "c01-comprovante.pdf"))
    # no celular, sem a marca do recibo: é o que lê quem volta depois, noutro aparelho
    m.goto(live_server.url + reverse("portal:renuncia", args=[cen.pessoa]))
    f.salvar(m, "p05-a-espera-m")
    f.portal("convocacao", "p06-convocacao-depois")
    f.portal("acompanhamento", "p07-acompanhamento")
    f.portal("inscricoes", "p08-minhas-inscricoes")

    f.gestao("g01-cartao", alvo=_cartao())
    f.gestao("g00-tela")
    f.gestao("g02-sem-efeito-aberto", alvo=_cartao(),
             antes=lambda g: g.locator(".outras-acoes summary").first.click())
    def conferir(g):
        g.locator(_cartao()).locator("form button.botao").first.click()
        g.wait_for_selector("#conferir-o-texto")
    f.gestao("g03-conferencia", alvo="#conferir-o-texto", antes=conferir)
    for l, a, t in LARGURAS:
        g = base._pagina(navegador, live_server, lambda c: base.identificar_na_gestao(c, "maria", ["gestor"]), largura=l, altura=a)
        g.goto(live_server.url + reverse("interface:minhas-etapas"))
        f.salvar(g, f"g04-minhas-atividades-{t}")
    g = f.comissao("d", 1280, 900)
    registrar_a_renuncia(cen.gestor, ato)
    f.gestao("g05-cartao-registrado", alvo=_cartao())
    for l, a, t in LARGURAS:
        g = f.comissao(t, l, a)
        g.goto(live_server.url + reverse("interface:convocacao-historico", args=[cen.edital.id, MARCO]) + f"?lista={LISTA_PPI}")
        f.salvar(g, f"g06-historico-{t}")
    f.portal("renuncia", "p09-registrada")
    f.portal("convocacao", "p10-convocacao-registrada")
    f.portal("acompanhamento", "p11-acompanhamento-registrada")


def test_excecoes(navegador, live_server, cen, monkeypatch):
    f = Foto(navegador, live_server, cen)
    from processo_seletivo.convocacao.application import renuncia as nucleo
    original = nucleo.dominio.e_menor
    monkeypatch.setattr(nucleo.dominio, "e_menor", lambda n, dia: True)
    f.portal("convocacao", "p12-menor")
    monkeypatch.setattr(nucleo.dominio, "e_menor", original)
    ato = renuncia_de(cen.pessoa)
    tornar_sem_efeito(cen.gestor, ato, motivo="A pessoa informou, em 23/12/2026, que não fez este pedido, e o acesso partiu de um aparelho que ela não reconhece.")
    f.portal("renuncia", "p13-sem-efeito")
    f.portal("convocacao", "p14-convocacao-de-volta")
    renuncia_de(cen.pessoa, chave="outra")
    from tests.fixtures.jornada_do_convocado import encerrar_o_processo
    encerrar_o_processo(cen.edital)
    f.portal("renuncia", "p15-sem-registro")


def test_aceite(navegador, live_server, cen):
    f = Foto(navegador, live_server, cen)
    aceita = Convocacao.objects.get(inscricao_id=cen.pessoa, lista_id=LISTA_PPI)
    cen.desfechar(aceita.id, nomes.ACEITE, chave="aceite", fundamento="Documentos conferidos.")
    f.portal("convocacao", "p16-convocacao-aceita")
    f.portal("renunciar-a-vaga", "p17-consequencias-aceite")
