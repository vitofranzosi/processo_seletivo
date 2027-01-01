"""Os caminhos difíceis da tela, em Chromium ou WebKit. uso: jornada.py chromium|webkit"""

import os
import json, subprocess, sys, re, io, time
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright, expect

nav = sys.argv[1]
U = "http://localhost:8790/"
ok = []
F = Path("fotos-a").resolve()


def ate(pg, expr):
    for _ in range(200):
        if pg.evaluate(expr):
            return
        pg.wait_for_timeout(100)
    raise SystemExit("não aconteceu: " + expr)


def passo(n, v, extra=""):
    ok.append(bool(v))
    print("ok  " if v else "FALHOU", n, extra)


def exif(src, orient):
    im = Image.open(src)
    im = im.transpose({6: Image.Transpose.ROTATE_90, 3: Image.Transpose.ROTATE_180}[orient])
    e = Image.Exif()
    e[0x0112] = orient
    e[0x8825] = {1: "S", 2: (20.0, 18.0, 0.0)}
    p = Path(f"exif{orient}-{nav}.jpg")
    im.save(p, quality=92, exif=e)
    return p.resolve()


with sync_playwright() as p:
    b = (
        p.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        if nav == "chromium"
        else p.webkit.launch()
    )
    cx = b.new_context(
        viewport={"width": 375, "height": 740},
        device_scale_factor=2,
        has_touch=True,
        **({"is_mobile": True}),
        accept_downloads=True,
    )

    def nova(modo):
        pg = cx.new_page()
        pg.erros = []
        pg.pedidos = []
        pg.set_default_timeout(20000)
        pg.on("console", lambda c: pg.erros.append(c.text) if c.type == "error" else None)
        pg.on("pageerror", lambda e: pg.erros.append(str(e)))
        pg.on("request", lambda r: pg.pedidos.append((r.method, r.url)))
        pg.goto(U)
        pg.check(f"[name=modo][value={modo}]")
        return pg

    def foto(pg, arq):
        with pg.expect_file_chooser() as fc:
            pg.click("#digitalizar") if pg.is_visible("#digitalizar") else pg.click(
                "#mais"
            ) if pg.is_visible("#mais") else pg.click("#de-novo")
        fc.value.set_files(str(arq))
        pg.wait_for_selector("[data-tela=conferir]:not([hidden])")

    def baixar(pg, nome):
        d = pg.evaluate(
            "async () => { const r = await new Promise((ok, no) => { const x = new XMLHttpRequest(); ok(null) }); return null }"
        )
        return d

    # B: frente, verso, girar, reordenar, trocar, PDF
    pg = nova("B")
    foto(pg, F / "identidade-frente__boa.jpg")
    passo(
        "B acha a folha e não duvida",
        pg.locator("#alertas p").count() == 0,
        str(pg.locator("#alertas p").all_text_contents()),
    )
    passo("sem dúvida, a foto original não aparece", pg.is_hidden("#origem"))
    a = pg.evaluate("[pagina.width, pagina.height]")
    pg.click("#girar")
    ate(pg, f"pagina.width === {a[1]}")
    passo("girar", True)
    pg.click("#aceitar")
    foto(pg, F / "identidade-verso__textura.jpg")
    pg.click("#aceitar")
    foto(pg, F / "historico__sombra.jpg")
    pg.click("#aceitar")
    expect(pg.locator("#titulo-paginas")).to_have_text("3 páginas")
    pg.click("[aria-label='Subir: página 3']")
    pg.click("[aria-label='Excluir: página 3']")
    expect(pg.locator("#titulo-paginas")).to_have_text("2 páginas")
    pg.evaluate(
        "() => { const o = URL.createObjectURL; URL.createObjectURL = b => { window.ultimo = b; return o.call(URL, b) } }"
    )
    pg.click("#concluir")
    pg.wait_for_selector("[data-tela=pronto]:not([hidden])")
    dados = bytes(pg.evaluate("async () => Array.from(new Uint8Array(await ultimo.arrayBuffer()))"))
    Path(f"j-{nav}.pdf").write_bytes(dados)
    i = subprocess.run(["pdfinfo", f"j-{nav}.pdf"], capture_output=True, text=True)
    passo(
        "PDF com 2 páginas, sem aviso do poppler",
        "Pages:           2" in i.stdout and not i.stderr,
        i.stderr,
    )
    passo("PDF sem metadado da foto", not re.search(rb"Exif|GPS|CreationDate|Author", dados))
    passo("PDF começa com %PDF-", dados[:5] == b"%PDF-", f"{len(dados) / 1e6:.2f} MB")
    ext = {x for m, x in pg.pedidos if not x.startswith((U, "blob:"))}
    passo(
        "nenhum pedido para fora e nenhum envio",
        not ext and all(m == "GET" for m, _ in pg.pedidos),
        str(ext),
    )
    passo("nenhuma violação da política", not pg.erros, str(pg.erros[:3]))
    pg.click("#anexar")
    passo("anexar só avisa", pg.is_visible("#anexado"))
    passo("sem rolagem de lado a 375", pg.evaluate("document.documentElement.scrollWidth <= 375"))
    m = json.loads(pg.text_content("#medidas"))
    print("    medidas", json.dumps(m["fotos"], ensure_ascii=False)[:600])
    # orientação do EXIF
    for o in (6, 3):
        pg = nova("B")
        foto(pg, exif(F / "historico__boa.jpg", o))
        w, h = pg.evaluate("[pagina.width, pagina.height]")
        passo(
            f"EXIF {o}: página em pé e sem dúvida",
            h > w and pg.locator("#alertas p").count() == 0,
            f"{w}x{h} {pg.locator('#alertas p').all_text_contents()}",
        )
        pg.locator("#pagina").screenshot(path=f"exif{o}-{nav}.png")
    # papel timbrado: o recorte foi até a borda de fora, e a pessoa confere na foto marcada
    pg = nova("B")
    foto(pg, F / "timbre-topo__sombra.jpg")
    passo(
        "na dúvida, a foto marcada aparece",
        pg.is_visible("#origem"),
        str(pg.locator("#alertas p").all_text_contents()),
    )
    luz = pg.evaluate("""() => { const c = document.getElementById('foto-marcada'), p = c.getContext('2d'), v = (x, y) => { const d = p.getImageData(x * c.width, y * c.height, 1, 1).data; return d[0] + d[1] + d[2] };
      return [v(.5, .5), v(.02, .02), v(.98, .98), v(.02, .98), v(.98, .02)] }""")
    passo(
        "foto marcada: a folha clara, e a mesa escurecida nos quatro cantos",
        luz[0] > 300 and max(luz[1:]) < 250,
        str(luz),
    )
    # dúvida e recorte à mão
    pg = nova("B")
    foto(pg, F / "varias-1__fora.jpg")
    passo(
        "documento fora do quadro pede conferência",
        pg.locator("#alertas p").count() > 0,
        str(pg.locator("#alertas p").all_text_contents()),
    )
    pg.click("#ajustar")
    pg.wait_for_selector("[data-tela=ajuste]:not([hidden])")
    c = pg.locator(".canto").nth(2)
    c.focus()
    x0 = c.evaluate("e => e.style.left")
    pg.keyboard.press("ArrowLeft")
    pg.keyboard.press("ArrowLeft")
    passo("canto anda pela seta", c.evaluate("e => e.style.left") != x0)
    bx = pg.locator(".canto").nth(0).bounding_box()
    pg.mouse.move(bx["x"] + 24, bx["y"] + 24)
    pg.mouse.down()
    pg.mouse.move(bx["x"] + 50, bx["y"] + 60, steps=4)
    passo("lupa aparece ao arrastar", pg.is_visible("#lupa"))
    pg.screenshot(path=f"ajuste-{nav}.png")
    pg.mouse.up()
    pg.click("#recortar")
    pg.wait_for_selector("[data-tela=conferir]:not([hidden])")
    pg.click("#ajustar")
    pg.click("#sem-recorte")
    pg.wait_for_selector("[data-tela=conferir]:not([hidden])")
    passo("recortar à mão e foto inteira", True)
    pg.click("#ampliar")
    pg.wait_for_selector("#lente canvas")
    passo("ampliar", True)
    pg.keyboard.press("Escape")
    # sem folha, arquivo que não é imagem, sem modelo, A, PNG
    pg = nova("B")
    foto(pg, F / "nada__textura.jpg")
    passo(
        "sem folha: avisa e mostra a foto inteira",
        "Não achei" in " ".join(pg.locator("#alertas p").all_text_contents()),
    )
    pg = nova("B")
    Path("ruim.jpg").write_bytes(b"nao e imagem")
    with pg.expect_file_chooser() as fc:
        pg.click("#digitalizar")
    fc.value.set_files("ruim.jpg")
    ate(pg, "recado.textContent.length > 0")
    passo(
        "arquivo estragado volta com explicação",
        "não conseguiu abrir" in pg.text_content("#recado"),
    )
    pg = nova("B")
    pg.route("**/doccornernet_lean.bin", lambda r: r.abort())
    foto(pg, F / "historico__boa.jpg")
    passo(
        "sem o modelo (rede caiu): segue com ajuste à mão",
        "não carregou" in " ".join(pg.locator("#alertas p").all_text_contents())
        and pg.is_visible("#ajustar"),
    )
    pg = nova("A")
    foto(pg, F / "historico__boa.jpg")
    passo("A: foto simples, sem baixar modelo", not any("bibliotecas" in u for _, u in pg.pedidos))
    png = Path(f"x-{nav}.png")
    Image.open(F / "declaracao__boa.jpg").resize((1512, 2016)).save(png)
    pg = nova("B")
    foto(pg, png.resolve())
    passo("PNG", pg.locator("#alertas p").count() == 0)
    # PDF direto
    pg = nova("B")
    pg.set_input_files("#pdf", f"j-{nav}.pdf")
    passo(
        "PDF segue como está, sem baixar nada",
        "sem nenhuma mudança" in pg.inner_text("main")
        and not any("bibliotecas" in u or "trabalhador" in u for _, u in pg.pedidos),
    )
    pg.set_input_files("#pdf", "ruim.jpg")
    passo("imagem no campo de PDF ensina o caminho", "não é um PDF" in pg.text_content("#recado"))
    # câmera indisponível
    pg = nova("C")
    pg.click("#digitalizar")
    ate(pg, "recado.textContent.length > 0")
    passo(
        "câmera recusada ou ausente: explica e oferece foto",
        pg.is_visible("#digitalizar") and pg.is_checked("[value=B]"),
        pg.text_content("#recado"),
    )
    # corridas que a revisão independente achou: pintura lenta, cancelar, toque duplo, erro com páginas prontas
    LENTO = "() => { const c = createImageBitmap; window.createImageBitmap = async (...a) => { await new Promise((r) => setTimeout(r, 900)); return c(...a) } }"
    pg = nova("B")
    foto(pg, F / "historico__boa.jpg")
    pg.dblclick("#aceitar")
    pg.wait_for_timeout(300)
    passo("toque duplo em aceitar dá uma página", pg.text_content("#titulo-paginas") == "1 página")
    with pg.expect_file_chooser() as fc:
        pg.click("#mais")
    fc.value.set_files("ruim.jpg")
    ate(pg, "document.querySelector('[data-tela=paginas] .recusa').textContent.length > 0")
    passo(
        "foto ruim com página pronta: o recado vem na lista, e a página fica",
        pg.is_visible("#lista li") and pg.is_visible("#concluir"),
    )
    foto(pg, F / "declaracao__boa.jpg")
    pg.click("#aceitar")
    pg.wait_for_selector("#lista li:nth-child(2)")
    pg.evaluate(LENTO)
    pg.click("#concluir")
    passo("ao concluir, a lista sai da frente na hora", pg.is_hidden("#lista"))
    pg.wait_for_selector("[data-tela=pronto]:not([hidden])")
    pg = nova("B")
    pg.evaluate(LENTO)
    with pg.expect_file_chooser() as fc:
        pg.click("#digitalizar")
    fc.value.set_files(str(F / "historico__boa.jpg"))
    pg.wait_for_timeout(400)
    pg.click("[data-tela=espera] button")
    pg.wait_for_timeout(3000)
    passo(
        "cancelar no meio não traz a tela de volta",
        pg.is_visible("#digitalizar") and pg.is_hidden("#aceitar") and not pg.erros,
        str(pg.erros[:2]),
    )
    print(nav, b.version, f"{sum(ok)}/{len(ok)}")
    b.close()
