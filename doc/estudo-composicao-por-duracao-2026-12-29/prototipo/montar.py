"""Monta `index.html`, o protótipo da composição por duração, num arquivo só.

Reaproveita a moldura e as folhas embutidas no protótipo da auditoria de 29/12, para não depender de
servidor. Uso: python3 montar.py"""
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(AQUI.parent / "scripts"))
from cronogramas import C  # noqa: E402

NOMES = {"PUB": "Publicação do Edital", "INS": "Inscrição com envio de documentos", "LISTA": "Relação de quem entregou os documentos",
         "PRELIM": "Resultado preliminar da Prova de Títulos", "RECURSO": "Recursos da Prova de Títulos", "RES_REC": "Resultado dos recursos",
         "CONV_V": "Convocação para as entrevistas de verificação", "ENTREV": "Entrevistas de verificação da autodeclaração",
         "PRELIM_V": "Resultado preliminar das entrevistas", "RECURSO_V": "Recursos das entrevistas", "RES_V": "Resultado dos recursos das entrevistas",
         "FINAL": "Resultado final e homologação"}


def extraidos(nome, dias=0):
    dados = json.loads((RAIZ / "doc/biblioteca-de-modelos-2026-12-16/extracoes" / nome).read_text())
    mover = lambda v: (date.fromisoformat(v["data"]) + timedelta(dias)).isoformat() if v else None  # noqa: E731
    return [{"d": e["descricao"], "ini": mover(e["inicio"]), "fim": mover(e.get("fim"))} for e in dados["cronograma"]]


EPT = extraidos("edital-154-2025.json", 455)
CENARIOS = {
    "ept154": {"nome": "Encurtar as inscrições (154/2025, levado para 2027)", "eventos": EPT,
            "historia": "As inscrições duraram 42 dias porque atravessaram o Natal. Em março, a comissão quer 30. Mude <strong>42 para 30</strong> em «Dura»."},
    "tads89": {"nome": "Atraso no meio do processo (89/2026, caso real)",
           "eventos": [{"d": NOMES[p], "ini": i.isoformat(), "fim": f.isoformat() if f else None} for p, i, f in C["89/2026 (antes)"]],
           "historia": "Em 04/12/2026 este Edital foi retificado: as entrevistas passaram de 07/12 para <strong>14/12</strong>. Mude o início delas. Na vida real, a equipe também encurtou o fim em dois dias."},
    "fixa": {"nome": "Conflito com data fixa (154/2025)", "eventos": EPT, "fixos": [12],
             "historia": "O início do curso é do calendário acadêmico e está com «Data fixa». Aumente as inscrições de <strong>42 para 50</strong> dias."},
    "fic58": {"nome": "Eventos simultâneos (58/2026)", "eventos": extraidos("edital-058-2026.json"),
           "historia": "Três coisas acontecem em 29/06 e duas em 01/07, e as turmas começam em datas diferentes. Aumente as inscrições de <strong>17 para 24</strong> dias e veja quem anda."},
}
base = (RAIZ / "doc/auditoria-reprogramacao-do-cronograma-2026-12-29/prototipo/index.html").read_text()
estilo = re.search(r"<style>(.*?)</style>", base, re.S)[1]
moldura = base[base.index("<body"):base.index("<main")]
pagina = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Protótipo — Cronograma por duração</title>
<style>{estilo}
{(AQUI / 'prototipo.css').read_text()}</style></head>
{moldura}<main id="conteudo" tabindex="-1">
{(AQUI / 'telas.html').read_text()}
</main></div></div>
<script>const CENARIOS={json.dumps(CENARIOS, ensure_ascii=False)};
{(AQUI / 'prototipo.js').read_text()}</script></body></html>"""
(AQUI / "index.html").write_text(pagina)
print(len(pagina), "bytes")
