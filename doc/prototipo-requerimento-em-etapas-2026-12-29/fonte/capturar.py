"""Percorre os protótipos num navegador de verdade, fotografa e mede.

    backend/.venv/bin/python doc/prototipo-requerimento-em-etapas-2026-12-29/fonte/capturar.py

`-dobra` é o que se vê sem rolar; `-inteira`, a página toda (celular e notebook).
"""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parents[1]
URL = (AQUI / "prototipo.html").as_uri() + "?limpo=1"
TELAS = {"celular": (375, 812), "notebook": (1366, 768), "monitor": (2560, 1440)}
MEDE = """() => {
  const vis = e => e.getBoundingClientRect().height > 0 && (!e.closest('details') || e.closest('details').open);
  const cs = [...document.querySelectorAll('main :is(input,select,textarea)')].filter(vis);
  const grupos = new Set(cs.map(e => e.type === 'radio' ? e.name : e.id));
  const b = document.querySelector('[data-continuar],[data-enviar]');
  const y = e => Math.round(e.getBoundingClientRect().top + scrollY);
  return {altura: document.documentElement.scrollHeight, telas: +(document.documentElement.scrollHeight / innerHeight).toFixed(1),
    campos: grupos.size, primeiro_campo: cs.length ? y(cs[0]) : null, botao: b ? y(b) : null,
    palavras: document.querySelector('main').innerText.split(/\\s+/).length, vermelhos: document.querySelectorAll('.falta,.campo .recusa').length,
    lateral: document.documentElement.scrollWidth > innerWidth}; }"""
medidas, erros = {}, []


def foto(p, tela, nome):
    medidas.setdefault(nome, {})[tela] = p.evaluate(MEDE)
    if tela == "celular" and "-coluna-" in nome:
        return  # no celular os dois arranjos são a mesma página
    p.screenshot(path=AQUI / "capturas" / f"{nome}-{tela}-dobra.jpg", type="jpeg", quality=82)
    if tela != "monitor":
        p.screenshot(path=AQUI / "capturas" / f"{nome}-{tela}-inteira.jpg", type="jpeg", quality=82, full_page=True)


def pessoais(p):
    p.select_option("#nacionalidade", "BRASIL")
    p.select_option("#uf_natal", "ES")
    p.select_option("#cidade_natal", "Vitória")
    p.locator("#sexo").check()
    p.select_option("#civil", "S")
    p.select_option("#cor", "Parda")


def endereco(p):
    p.locator("#cep").press_sequentially("29040860")
    assert p.evaluate("document.activeElement.id") == "numero"
    p.fill("#numero", "30")


with sync_playwright() as pw:
    navegador = pw.chromium.launch()
    for tela, (largura, altura) in TELAS.items():
        p = navegador.new_page(viewport={"width": largura, "height": altura})
        p.set_default_timeout(5000)
        p.on("pageerror", lambda e: erros.append(str(e)))
        clicar = lambda n: p.get_by_role("button", name=n, exact=True).click()  # noqa: E731
        for arranjo in ("padrao", "coluna"):
            p.goto(f"{URL}&largura={arranjo}")
            foto(p, tela, f"etapas-{arranjo}-1-pessoais")
            clicar("Continuar")
            foto(p, tela, f"etapas-{arranjo}-1-pessoais-com-faltas")
            pessoais(p)
            clicar("Continuar")
            foto(p, tela, f"etapas-{arranjo}-2-contato")
            endereco(p)
            foto(p, tela, f"etapas-{arranjo}-2-contato-depois-do-cep")
            clicar("Continuar")
            foto(p, tela, f"etapas-{arranjo}-3-renda")
            p.locator("#calculadora summary").click()
            p.fill("#c-pessoas", "4")
            p.locator("#c-soma").press_sequentially("400000")
            foto(p, tela, f"etapas-{arranjo}-3-renda-com-a-conta")
            clicar("Usar esta faixa")
            p.locator("#atendimento").check()
            p.fill("#atendimento_texto", "Intérprete de Libras nas aulas ao vivo.")
            foto(p, tela, f"etapas-{arranjo}-3-renda-com-atendimento")
            clicar("Continuar")
            foto(p, tela, f"etapas-{arranjo}-4-revisao")
            p.locator("#aceite").check()
            clicar("Enviar requerimento")
            foto(p, tela, f"etapas-{arranjo}-5-enviado")
        for cenario in ("inscricao", "estrangeiro"):
            p.goto(f"{URL}&cenario={cenario}")
            foto(p, tela, f"caso-{cenario}")
        p.goto(f"{URL}&cenario=retomada")
        foto(p, tela, "caso-retomada-1-chegada")
        clicar("Continuar")
        foto(p, tela, "caso-retomada-2-de-volta")
        p.goto(f"{URL}&cenario=menor")
        pessoais(p)
        clicar("Continuar")
        foto(p, tela, "caso-menor-1-responsavel")
        p.fill("#resp_nome", "Helena Prado Nunes")
        p.select_option("#resp_vinculo", "Mãe")
        p.locator("#resp_cpf").press_sequentially("39053344705")
        p.locator("#resp_telefone").press_sequentially("27988880000")
        clicar("Continuar")
        endereco(p)
        clicar("Continuar")
        p.select_option("#renda", index=2)
        clicar("Continuar")
        p.locator("#aceite").check()
        clicar("Enviar requerimento")
        foto(p, tela, "caso-menor-2-enviado")
        p.goto(f"{URL}&cenario=atualizacao")
        foto(p, tela, "caso-atualizacao-1-chegada")
        p.get_by_role("button", name="Editar contato e endereço").click()
        foto(p, tela, "caso-atualizacao-2-editando")
        p.fill("#numero", "45")
        clicar("Concluir a mudança")
        foto(p, tela, "caso-atualizacao-3-alterado")
        p.goto(f"{URL}&versao=unica")
        foto(p, tela, "unica-1-aberta")
        clicar("Enviar requerimento")
        foto(p, tela, "unica-2-com-faltas")
        pessoais(p)
        endereco(p)
        p.select_option("#renda", index=2)
        p.locator("#aceite").check()
        foto(p, tela, "unica-3-preenchida")
        clicar("Enviar requerimento")
        assert "foi enviado" in p.inner_text("main")
        p.close()
(AQUI / "medidas.json").write_text(json.dumps(medidas, ensure_ascii=False, indent=1))
print("erros de script:", erros)
for nome, m in medidas.items():
    c, n = m["celular"], m["notebook"]
    print(f"{nome:44} cel {c['telas']} telas, {c['campos']:2} campos, 1º em {c['primeiro_campo']}, botão {c['botao']} | note {n['telas']}, 1º {n['primeiro_campo']}, botão {n['botao']} | {c['palavras']} palavras, {c['vermelhos']} faltas{' LATERAL' if any(x['lateral'] for x in m.values()) else ''}")
