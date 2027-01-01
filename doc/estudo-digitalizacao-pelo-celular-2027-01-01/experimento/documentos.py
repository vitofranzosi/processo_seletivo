"""Documentos fictícios: desenha cada um em HTML e guarda a folha em 300 ppp e a caixa de cada palavra."""

import os
import json, sys
from pathlib import Path
import segno
from playwright.sync_api import sync_playwright

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
LOREM = (
    "Declaro para os devidos fins que as informações prestadas neste documento fictício são apenas um exemplo "
    "de texto corrido criado para medir a leitura depois da fotografia sem qualquer relação com pessoa real"
).split()
qr = segno.make("DOCUMENTO-FICTICIO-GPS-TESTE-0042", error="m").svg_inline(omitsize=True)


def corrido(n, k=0):
    return " ".join(LOREM[(i + k) % len(LOREM)] for i in range(n))


CSS = """*{box-sizing:border-box;margin:0}body{background:#fff}#f{position:relative;overflow:hidden;color:#161616}
.a4{width:210mm;height:297mm;padding:18mm;font:11pt/1.45 'Times New Roman',serif;background:#fdfdfb}
.rec{width:80mm;height:190mm;padding:5mm;font:8.5pt/1.5 Menlo,monospace;background:#fbfbf8}
.a4d{width:297mm;height:210mm;padding:16mm;font:13pt/1.5 Georgia,serif;background:#fbf7ea}
.id{width:85.6mm;height:54mm;padding:3mm;font:6.2pt/1.3 Arial,sans-serif;background:linear-gradient(120deg,#d9ecd9,#f3f1d3 50%,#d5e4ee);border-radius:2.5mm}
h1{font-size:17pt;text-align:center;margin-bottom:5mm}table{width:100%;border-collapse:collapse}td,th{border:.2mm solid #555;padding:.7mm 1.5mm;text-align:left}
.pe{position:absolute;bottom:6mm;left:8mm;right:8mm;font:7pt Arial;display:flex;justify-content:space-between}
.ass{font:26pt 'Snell Roundhand',cursive;color:#1f3a93}.car{position:absolute;border:.8mm solid;border-radius:50%;width:34mm;height:34mm;display:flex;align-items:center;justify-content:center;text-align:center;font:bold 7.5pt Arial;transform:rotate(-14deg);opacity:.72}
.qr svg{display:block;width:100%}.a4d .pe{bottom:9.5mm;left:10mm;right:10mm}.marca{position:absolute;left:0;right:0;top:42%;text-align:center;font:bold 60pt Arial;color:#000;opacity:.055;transform:rotate(-25deg)}
.foto{position:absolute;background:radial-gradient(circle at 50% 38%,#a9745a 0 24%,transparent 25%),radial-gradient(ellipse at 50% 100%,#27415f 0 46%,transparent 47%),#b9c6cf}"""


def pe(x):
    return f'<div class="pe"><span>Registro {x}-7</span><span>Folha 042 Livro 17</span><span>Autenticidade FICT{x}</span></div>'


hist = "".join(
    f"<tr><td>{['Cálculo Diferencial', 'Álgebra Linear', 'Física Experimental', 'Química Geral', 'Estatística Aplicada', 'Banco de Dados', 'Redes de Computadores', 'Engenharia de Software', 'Metodologia Científica', 'Gestão de Projetos'][i % 10]} {i // 10 + 1}</td><td>{2018 + i // 12}/{i % 2 + 1}</td><td>{30 + 5 * (i % 7)}h</td><td>{(61 + i * 7 % 39) / 10:.1f}".replace(
        ".", ","
    )
    + f"</td><td>Aprovado</td></tr>"
    for i in range(46)
)
D = {
    "identidade-frente": (
        "id",
        f'<b style="font-size:7.5pt">REPÚBLICA FICTÍCIA DO EXEMPLO</b><br>CARTEIRA DE IDENTIDADE DE TESTE<div class="foto" style="left:4mm;top:13mm;width:21mm;height:28mm"></div><div style="position:absolute;left:28mm;top:13mm">NOME<br><b>MARIA EXEMPLO DA SILVA</b><br>FILIAÇÃO<br><b>JOANA EXEMPLO / PEDRO MODELO</b><br>NASCIMENTO <b>31/02/1990</b><br>NATURALIDADE <b>CIDADE INVENTADA</b><br>REGISTRO <b>00.000.000-0</b><br>CPF <b>000.000.000-00</b></div><div class="ass" style="position:absolute;left:28mm;bottom:2mm;font-size:14pt">Maria Exemplo</div><div style="position:absolute;right:3mm;bottom:2mm">VIA 01</div>',
    ),
    "identidade-verso": (
        "id",
        f'<b>VÁLIDA SOMENTE PARA TESTE</b><br>ÓRGÃO EMISSOR <b>SSP FICTÍCIA</b><br>EXPEDIÇÃO <b>30/02/2020</b><br>DOCUMENTO DE ORIGEM<br><b>CERTIDÃO 123456 LIVRO 9 FOLHA 8</b><br>OBSERVAÇÃO <b>SEM VALOR LEGAL</b><div style="position:absolute;right:4mm;top:9mm;width:24mm" class="qr">{qr}</div><div style="position:absolute;left:3mm;bottom:2mm">ASSINATURA DO DIRETOR <span class="ass" style="font-size:12pt">P. Modelo</span></div>',
    ),
    "diploma": (
        "a4d",
        f'<div style="position:absolute;inset:7mm;border:1mm double #7a5c1e"></div><div class="marca">EXEMPLO</div><h1 style="font-size:26pt;margin-top:8mm">Diploma Fictício</h1><p style="text-align:center">O Instituto Inventado confere a<br><b style="font-size:20pt">Maria Exemplo da Silva</b><br>o título de Tecnóloga em Sistemas de Exemplo, tendo em vista a conclusão do curso em 30 de fevereiro de 2022, para que possa gozar de todos os direitos fictícios.</p><p style="margin-top:16mm;text-align:center"><span class="ass">Pedro Modelo</span><br>Reitor Inventado</p><div class="car" style="color:#8c1d1d;right:30mm;bottom:28mm">INSTITUTO INVENTADO<br>SELO 0042</div>{pe(1001)}',
    ),
    "historico": (
        "a4",
        f'<h1>Histórico Escolar de Teste</h1><p style="font-size:8pt">Estudante Maria Exemplo da Silva, matrícula 20180042</p><table style="font:7pt/1.25 Arial">{hist}</table>{pe(2002)}',
    ),
    "residencia": (
        "a4",
        f'<div style="background:#0c5c9c;color:#fff;padding:4mm;font:bold 15pt Arial">ENERGIA INVENTADA S.A.</div><p style="margin:5mm 0">MARIA EXEMPLO DA SILVA<br>RUA DAS AMOSTRAS 42 APTO 7<br>BAIRRO MODELO CIDADE INVENTADA 00000-000</p><table><tr><th>Vencimento</th><th>Total</th><th>Consumo</th></tr><tr><td>10/13/2026</td><td>R$ 123,45</td><td>187 kWh</td></tr></table><p style="font:6.5pt/1.4 Arial;margin-top:8mm">{corrido(230)}</p><div style="position:absolute;right:16mm;bottom:22mm;width:30mm" class="qr">{qr}</div><div style="position:absolute;left:18mm;bottom:28mm;width:90mm;height:13mm;background:repeating-linear-gradient(90deg,#111 0 .4mm,#fff .4mm 1mm,#111 1mm 1.7mm,#fff 1.7mm 2mm)"></div>{pe(3003)}',
    ),
    "declaracao": (
        "a4",
        f'<h1>Declaração de Teste</h1><p style="text-align:justify">{corrido(75)}</p><p style="margin-top:12mm">Cidade Inventada, 30 de fevereiro de 2026.</p><p style="margin-top:22mm;text-align:center"><span class="ass">Maria Exemplo da Silva</span><br>_______________________________<br>Maria Exemplo da Silva</p>{pe(4004)}',
    ),
    "varias-1": ("a4", f"<h1>Comprovante de Experiência 1</h1><p>{corrido(330)}</p>{pe(5005)}"),
    "varias-2": (
        "a4",
        f'<h1>Comprovante de Experiência 2</h1><p style="font-size:9pt">{corrido(430, 9)}</p>{pe(5006)}',
    ),
    "varias-3": ("a4", f"<h1>Comprovante de Experiência 3</h1><p>{corrido(90, 4)}</p>{pe(5007)}"),
    "carimbos": (
        "a4",
        f'<div class="marca">CÓPIA</div><h1>Certidão com Carimbos</h1><p>{corrido(150)}</p><div class="car" style="color:#6a1b9a;left:30mm;bottom:60mm">CARTÓRIO MODELO<br>CONFERE 7788</div><div class="car" style="color:#1565c0;left:85mm;bottom:80mm;border-radius:2mm;height:20mm">RECEBIDO<br>28/02/2026</div><div style="position:absolute;right:22mm;bottom:50mm;font:20pt \'Snell Roundhand\';color:#b71c1c">visto 15</div>{pe(6006)}',
    ),
}
BRANCO = "color:#fff;-webkit-print-color-adjust:exact"
# Difíceis: a faixa escura que vai até a borda e o cartão escuro, que a revisão independente apontou.
D |= {
    "timbre-topo": (
        "a4",
        f'<div style="position:absolute;left:0;right:0;top:0;height:22mm;background:#14275a;{BRANCO};padding:6mm 18mm;font:bold 13pt Arial">INSTITUTO INVENTADO REGISTRO 0042</div><h1 style="margin-top:14mm">Atestado de Teste</h1><p>{corrido(160, 3)}</p>{pe(7007)}',
    ),
    "timbre-pe": (
        "a4",
        f'<h1>Ofício de Teste</h1><p>{corrido(140, 6)}</p><p style="margin-top:16mm;text-align:center"><span class="ass">Pedro Modelo</span></p><div style="position:absolute;left:0;right:0;bottom:0;height:26mm;background:#0d4a2b;{BRANCO};padding:7mm 18mm;font:9pt Arial">RUA DAS AMOSTRAS 42 CIDADE INVENTADA<br>PROTOCOLO 998877 CONTATO 0000-0000</div>',
    ),
    "cartao-escuro": (
        "id",
        f'<div style="position:absolute;inset:0;background:#1d3f8f;{BRANCO};padding:5mm;font:8pt Arial"><b style="font-size:11pt">CARTÃO INVENTADO</b><br><br>MARIA EXEMPLO DA SILVA<br>MATRÍCULA 20180042<br>VALIDADE 30/02/2030<br>CURSO SISTEMAS DE EXEMPLO</div>',
    ),
    "papel-rosa": (
        "a4",
        f'<div style="position:absolute;inset:0;background:#f6c9cf"></div><div style="position:relative"><h1>Requerimento em Papel Colorido</h1><p>{corrido(170, 2)}</p></div>{pe(8008)}',
    ),
}
# Inéditos: só entram na medição final. Nenhum limiar foi ajustado olhando para eles.
D |= {
    "moldura": (
        "a4d",
        f'<div style="position:absolute;inset:0;border:8mm solid #6b1420"></div><div style="position:relative;padding:6mm"><h1 style="font-size:24pt">Certificado Emoldurado</h1><p style="text-align:center">Certificamos que <b>Maria Exemplo da Silva</b> concluiu o curso inventado de quarenta horas em 30 de fevereiro de 2025.</p><p style="margin-top:20mm;text-align:center"><span class="ass">Joana Modelo</span><br>Coordenadora Inventada</p></div>',
    ),
    "cracha": (
        "id",
        f'<div style="position:absolute;inset:0;background:linear-gradient(#0b5a2a 0 62%,#f4f4f4 62%);{BRANCO};padding:4mm;font:7.5pt Arial">ÓRGÃO INVENTADO<br><b style="font-size:10pt">PEDRO MODELO</b><br>SETOR DE AMOSTRAS<br>REGISTRO 1122<div class="foto" style="right:5mm;top:5mm;width:20mm;height:26mm"></div><div style="position:absolute;left:4mm;bottom:5mm;color:#111">ACESSO PERMITIDO SALA 15</div></div>',
    ),
    "recibo": (
        "rec",
        f'<div style="text-align:center"><b>MERCADO INVENTADO</b><br>CUPOM FICTÍCIO 4455</div><br>{"".join(f"ITEM DE TESTE {i:02d} ........ {i * 3 + 2},50<br>" for i in range(1, 24))}<br><b>TOTAL 874,50</b><div style="width:30mm;margin:6mm auto" class="qr">{qr}</div>',
    ),
}
CAIXAS = """() => { const f = document.getElementById('f'), b = f.getBoundingClientRect(), r = [];
 const w = document.createTreeWalker(f, NodeFilter.SHOW_TEXT); let n;
 while (n = w.nextNode()) { if (n.parentElement.closest('svg,style,.ass,.car,.marca')) continue; const re = /\\S+/g; let m;
  while (m = re.exec(n.data)) { const g = document.createRange(); g.setStart(n, m.index); g.setEnd(n, m.index + m[0].length); const c = g.getBoundingClientRect();
   r.push([m[0], (c.x-b.x)/b.width, (c.y-b.y)/b.height, c.width/b.width, c.height/b.height]); } }
 const figuras = [...f.querySelectorAll('.ass,.car,.foto,.qr')].map(e => { const c = e.getBoundingClientRect(); return [e.className, (c.x-b.x)/b.width, (c.y-b.y)/b.height, c.width/b.width, c.height/b.height] });
 return {figuras, palavras: r, mm: [b.width*25.4/96, b.height*25.4/96]}; }"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
    pg300 = b.new_page(device_scale_factor=300 / 96, viewport={"width": 1200, "height": 1200})
    pg720 = b.new_page(device_scale_factor=720 / 96, viewport={"width": 1200, "height": 1200})
    for nome, (classe, corpo) in D.items():
        pg = pg720 if classe == "id" else pg300
        pg.set_content(
            f"<meta charset=utf-8><style>{CSS}</style><div id=f class={classe}>{corpo}</div>"
        )
        pg.locator("#f").screenshot(path=OUT / f"{nome}.png")
        (OUT / f"{nome}.json").write_text(json.dumps(pg.evaluate(CAIXAS), ensure_ascii=False))
    b.close()
