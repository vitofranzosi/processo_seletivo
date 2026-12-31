"""Percorre o protótipo de dar acesso, mede as jornadas e grava as capturas. `uv run python`, de `backend/`."""

import json
import pathlib

from playwright.sync_api import sync_playwright

A = pathlib.Path(__file__).parent.parent
TRES = ("Elaborador", "Homologador", "Julgador de recursos")


class Jornada:
    def __init__(self, pagina, numero):
        self.g, self.n = pagina, numero
        self.cliques = self.telas = self.campos = 0
        pagina.goto((A / "prototipo-dar-acesso.html").as_uri() + f"?j={numero}")

    def clicar(self, papel, nome, tela=False):
        self.g.get_by_role(papel, name=nome).first.click()
        self.cliques += 1
        self.telas += tela

    def marcar(self, rotulo):
        self.g.get_by_label(rotulo).first.click()
        self.cliques += 1

    def escrever(self, alvo, texto):
        self.g.locator(alvo).fill(texto)
        self.campos += 1

    def foto(self, nome):
        self.g.screenshot(path=str(A / "capturas" / f"d-{nome}.png"), full_page=True)

    def olhar(self, nome):  # troca de pessoa: não conta, porque é outra pessoa no seu computador
        self.g.locator("#olhando a", has_text=nome).click()

    def dar(self, termo, nome, papeis, motivo="Portaria nº 12/2027", foto=""):
        self.escrever("#q1", termo)
        self.clicar("button", nome)
        self.gravar(papeis, motivo, foto)

    def gravar(self, papeis, motivo, foto=""):
        for papel in papeis:
            self.marcar(papel)
        if foto:
            self.foto(foto)
        self.clicar("button", "Conferir", tela=True)
        if motivo:
            self.escrever("#motivo", motivo)
        if foto:
            self.foto(foto + "-conferir")
        self.clicar("button", "Confirmar", tela=True)
        assert "gravado" in self.g.locator("main").inner_text()

    def medida(self):
        return {"cliques": self.cliques, "paginas": self.telas, "campos": self.campos}


with sync_playwright() as p:
    b = p.chromium.launch()
    g = b.new_page(viewport={"width": 1280, "height": 900})
    g.set_default_timeout(4000)
    erros = []
    g.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
    g.on("pageerror", lambda e: erros.append(str(e)))
    saida = {}

    j = Jornada(g, 1)
    j.clicar("link", "Dar ou alterar acesso", tela=True)
    j.foto("1-vazia")
    j.escrever("#q1", "ana paula")
    j.foto("1-homonimas")
    j.clicar("button", "Ana Paula da Silva")
    j.marcar("Em toda a unidade")
    j.gravar(TRES, "Portaria nº 12/2027", "1-unidade")
    saida["1"] = j.medida()

    j = Jornada(g, 2)
    j.clicar("link", "Dar ou alterar acesso", tela=True)
    j.escrever("#q1", "ana.silva")
    j.clicar("button", "Ana Paula da Silva")
    j.marcar("Num Processo Seletivo só")
    j.foto("2-escolher-o-processo")
    j.clicar("button", "PS-2027-061")
    j.gravar(TRES, "Portaria nº 12/2027", "2-processo")
    j.foto("2-gravado")
    saida["2"] = j.medida()
    assert "Ana Paula da Silva" in g.locator("main").inner_text()
    g.get_by_role("link", name="Acessos da unidade", exact=True).first.click()
    g.get_by_role("link", name="Por Processo").click()
    assert g.locator("tbody a").first.inner_text() == "PS-2027-061"
    j.foto("2-por-processo")

    j = Jornada(g, 3)
    j.foto("3-processo")
    j.clicar("link", "Dar acesso neste Processo", tela=True)
    j.dar("ana.silva", "Ana Paula da Silva", TRES, foto="3-dar")
    saida["3"] = j.medida()
    j.foto("3-depois")

    j = Jornada(g, 4)
    j.foto("4-processo-criado")
    saida["4-gestora"] = j.medida()
    j.olhar("Ana")
    j.cliques = 0
    j.clicar("link", "PS-2027-061")
    j.clicar("link", "Elaborar o Edital")
    saida["4-elaborador"] = j.medida()

    j = Jornada(g, 5)
    j.foto("5-processo-criado")
    j.clicar("link", "Montar a comissão", tela=True)
    for termo, nome in (("lia.moura", "Lia Moura"), ("carlos.braga", "Carlos Braga")):
        j.escrever("#q1", termo)
        j.clicar("button", nome)
    j.g.locator('input[name="preside"]').first.click()
    j.cliques += 1
    j.foto("5-comissao")
    saida["5-gestor"] = j.medida()
    j.olhar("Rita")
    j.cliques = j.telas = j.campos = 0
    j.clicar("link", "Por Processo", tela=True)
    j.foto("5-acessos-da-serra")
    j.clicar("link", "Dar acesso no PS-2027-018", tela=True)
    # Quem administra Serra só tem Serra a oferecer.
    assert "Cefor" not in g.locator("main form").inner_text()
    j.dar("ana.silva", "Ana Paula da Silva", ["Elaborador"])
    j.foto("5-mais-uma")
    for termo, nome, papel in (("carlos.braga", "Carlos Braga", "Homologador"), ("lia.moura", "Lia Moura", "Publicador")):
        j.clicar("link", "Dar acesso a outra pessoa", tela=True)
        j.dar(termo, nome, [papel], motivo="")
    j.foto("5-tudo-dado")
    saida["5-acessos"] = j.medida()
    j.olhar("Gil")
    j.foto("5-gestor-depois")

    j = Jornada(g, 6)
    visto = {}
    opcoes = g.locator("#un option").all_inner_texts()
    for opcao in opcoes:
        g.locator("#un").select_option(label=opcao)
        visto[opcao] = [g.locator(".nome-da-pessoa span").inner_text(), g.locator("tbody a").all_inner_texts()[:3]]
        j.foto("6-" + opcao.split()[-1].lower())
    assert "Campus Colatina" not in opcoes and len(opcoes) == 3
    assert visto["Campus Serra"][1] == ["PS-2027-017"] and visto["Campus Vitória"][1] == ["PS-2027-032"]

    g.set_viewport_size({"width": 375, "height": 800})
    for n in range(1, 7):
        g.goto((A / "prototipo-dar-acesso.html").as_uri() + f"?j={n}")
        assert g.evaluate("document.documentElement.scrollWidth") <= 375, n
    g.goto((A / "prototipo-dar-acesso.html").as_uri() + "?j=3")
    g.screenshot(path=str(A / "capturas" / "d-7-celular.png"), full_page=True)
    print(json.dumps(saida, indent=1), visto, "erros", erros)
    b.close()
