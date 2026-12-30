"""Monta `index.html`, o protótipo num arquivo só: moldura real da gestão, folhas reais e datas
das extrações reais. Uso: python3 montar.py <pasta com shell.html e css.json colhidos do GPS>."""
import json
import re
import sys
from base64 import b64encode
from datetime import date, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
COLHIDO = Path(sys.argv[1])
EXTRACOES = RAIZ / "doc/biblioteca-de-modelos-2026-12-16/extracoes"
MARCA = RAIZ / "backend/processo_seletivo/shared/static/shared/marca"


def eventos(nome, dias=0):
    saida = []
    for e in json.loads((EXTRACOES / nome).read_text())["cronograma"]:
        if "data" not in e["inicio"]:
            continue
        def ler(v, padrao):
            if not v:
                return None, None
            hora = v["hora"] if isinstance(v["hora"], str) else padrao
            return (date.fromisoformat(v["data"]) + timedelta(dias)).isoformat(), hora
        ini, hi = ler(e["inicio"], "08:00")
        fim, hf = ler(e.get("fim"), "23:59")
        saida.append({"d": e["descricao"], "ini": ini, "hi": hi, "fim": fim, "hf": hf,
                      "insc": e["periodo_de_inscricao"]})
    return saida


DOC12 = "Edital 12/2027 — Especialização em Docência para a Educação Profissional e Tecnológica – oferta 2027"
CASOS = {
    "154": {"edital": DOC12, "arquivo": "edital-154-2025.json", "eventos": eventos("edital-154-2025.json"),
            "origem": "154/2025 — Curso de Pós-Graduação Especialização em Docência para a EPT (28 páginas)",
            "resumo": "O documento traz 13 Eventos, de 01/12/2025 a 24/02/2026. <strong>O período de inscrições já terminou.</strong>",
            "textos": "A seção Apresentação diz «com ingresso em <strong>fevereiro de 2026</strong>». Corrija na etapa Conteúdo."},
    "028": {"edital": "Edital 13/2027 — Especialização em Informática na Educação – oferta 2027",
            "arquivo": "edital-028-2026.json", "eventos": eventos("edital-028-2026.json"),
            "origem": "28/2026 — Pós-Graduação em Informática na Educação (24 páginas)",
            "resumo": "O documento traz 17 Eventos com data, de 07/04/2025 a 03/09/2026. <strong>O período de inscrições já terminou.</strong> «Início das aulas» ficou de fora: a data está incerta no documento.",
            "textos": "A seção Apresentação diz «com ingresso no <strong>segundo semestre de 2026</strong>». Corrija na etapa Conteúdo."},
    "adiar": {"edital": DOC12, "arquivo": "", "origem": "", "resumo": "", "eventos": eventos("edital-154-2025.json", 455),
              "textos": "O GPS não altera texto. Confira a etapa Conteúdo se alguma seção cita data."},
}
casca = (COLHIDO / "shell.html").read_text()
css = json.loads((COLHIDO / "css.json").read_text())
corpo = casca[casca.index("<body"):casca.index('<main')]
corpo = re.sub(r"<script.*?</script>", "", corpo, flags=re.S)
corpo = re.sub(r"<form.*?</form>", "", corpo, flags=re.S)
corpo = re.sub(r"<!--.*?-->", "", corpo, flags=re.S)
corpo = re.sub(r'href="/[^"]*"', 'href="#"', corpo)
corpo = corpo.replace('<span aria-current="page">Compor</span>', '<span aria-current="page">Cronograma</span>')
for arquivo in ("gps.svg", "gps-simbolo.svg"):
    dado = "data:image/svg+xml;base64," + b64encode((MARCA / arquivo).read_bytes()).decode()
    corpo = re.sub(r'src="[^"]*/%s[^"]*"' % re.escape(arquivo), f'src="{dado}"', corpo)
pagina = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Protótipo — Reprogramar o Cronograma</title>
<style>{chr(10).join(css.values())}
{(AQUI / 'prototipo.css').read_text()}</style></head>
{corpo}<main id="conteudo" tabindex="-1">
{(AQUI / 'telas.html').read_text()}
</main></div></div>
<script>const CASOS={json.dumps(CASOS, ensure_ascii=False)};
{(AQUI / 'prototipo.js').read_text()}</script></body></html>"""
(AQUI / "index.html").write_text(pagina)
print(len(pagina), "bytes")
