"""Junta o modelo, os dados fictícios, as medidas e as capturas num arquivo só, que abre sem servidor."""
import base64, json, pathlib
AQUI = pathlib.Path(__file__).parent
CAPTURAS = AQUI.parent / "capturas"
NOMES = {"hoje": "hoje-lote", "hojeInd": "hoje-individuais", "loteA": "A-lote", "loteB": "B-lote",
         "quadroB": "B-quadro", "quadroC": "C-quadro", "onzeA": "A-quadro-11", "onzeB": "B-quadro-11"}
imagens = {k: "data:image/png;base64," + base64.b64encode((CAPTURAS / f"{v}.png").read_bytes()).decode()
           for k, v in NOMES.items() if (CAPTURAS / f"{v}.png").exists()}
medidas = AQUI / "medidas.json"
html = (AQUI / "modelo.html").read_text()
html = html.replace("/*DADOS*/null", (AQUI / "dados.json").read_text())
html = html.replace("/*IMAGENS*/{}", json.dumps(imagens))
html = html.replace("/*MEDIDAS*/null", medidas.read_text() if medidas.exists() else "null")
(AQUI.parent / "prototipo.html").write_text(html)
print(len(html) // 1024, "KB")
