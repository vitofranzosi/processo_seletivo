"""Monta os dois arquivos do protótipo com as folhas reais do GPS embutidas. Não grava nada no produto.

Uso: python montar.py, com a `257` na árvore: a avaliação usa a folha dela. A moldura da gestão é a capturada para o protótipo do aceite em lote, de 30/12.
"""
import base64
import re
from pathlib import Path

aqui = Path(__file__).parent
doc = aqui.parent
b = doc.parent / "backend/processo_seletivo"
FONTE = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600;700&display=swap">'
BARRA = """
:root{color-scheme:light}
.barra-do-prototipo{display:flex;flex-wrap:wrap;gap:.4rem 1.1rem;align-items:center;padding:.5rem 1rem;background:#1c1c1c;color:#fff;font-size:.8125rem}
.barra-do-prototipo b{color:#ffd98a}.barra-do-prototipo a{color:#fff;margin-left:auto}
"""


def folhas(*nomes):
    return "\n".join(re.sub(r"/\*.*?\*/", "", (b / nome).read_text(), flags=re.S) for nome in nomes)


def svg(nome):
    dado = base64.b64encode((b / "shared/static/shared/marca" / nome).read_bytes()).decode()
    return f"data:image/svg+xml;base64,{dado}"


def pagina(titulo, descricao, css, corpo):
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>{titulo}</title>
<meta name="claude:search" content="{descricao}">
<meta name="viewport" content="width=device-width,initial-scale=1">
{FONTE}
<style>{css}</style></head><body>
{corpo}</body></html>"""


# ---- o painel do candidato: a folha do portal e a do painel, mais o trecho novo ----------------
NOVO_NO_PAINEL = """
@media (min-width:48rem){.barra-do-prototipo{position:relative;z-index:40}}
"""
painel = (aqui / "modelos/painel.html").read_text().replace("GPS_SVG", svg("gps.svg"))
(aqui / "painel.html").write_text(
    pagina(
        "Assistente do Edital: a pergunta ao candidato",
        "Protótipo do painel do assistente na página pública de um Edital fictício, com a pergunta "
        "'Isto esclareceu sua dúvida?' em três estados e o aviso do que fica registrado.",
        folhas(
            "shared/static/shared/tokens.css",
            "portal/static/portal/portal.css",
            "interface/static/interface/telas/prototipo-do-assistente.css",
        )
        + BARRA
        + NOVO_NO_PAINEL,
        painel,
    )
)

# ---- a página da gestão: a moldura capturada e as folhas comuns, e as regras da lista ----------
t = (doc / "auditoria-desfecho-favoravel-em-lote-2026-12-30/prototipo/casca.html").read_text()
casca = t[t.index('<div class="shell">') : t.index("<main")]
casca = re.sub(r"<script.*?</script>|<!--.*?-->|<form.*?</form>|<button.*?</button>", "", casca, flags=re.S)
casca = re.sub(r'href="/gestao/[^"]*"', 'href="#conteudo"', casca).replace(", 216 não vistas", "").replace(" popover>", ">")
casca = re.sub(
    r'<nav aria-label="Trilha de navegação".*?</nav>',
    '<nav aria-label="Trilha de navegação" class="caminho-da-secao"><abbr title="Gestão de Processos Seletivos">GPS</abbr> › '
    '<a href="#conteudo">Processos Seletivos</a> › <a href="#conteudo">PS-2027-003</a> › <a href="#conteudo">Edital 14/2027</a> › '
    '<span aria-current="page">Dúvidas dos visitantes</span></nav>',
    casca,
    flags=re.S,
)
for nome in ("gps.svg", "gps-simbolo.svg"):
    casca = re.sub(rf'src="/static/shared/marca/{nome}[^"]*"', f'src="{svg(nome)}"', casca)
NA_GESTAO = """
.filtros{display:flex;flex-wrap:wrap;gap:.4rem 1.25rem;border:0;background:none;margin:0 0 .75rem;padding:0}
.filtros label{display:inline-flex;gap:.4rem;align-items:center;margin:0;font-weight:400}
.filtros input{width:auto;margin:0}
.lista-de-perguntas{list-style:none;margin:0 0 .75rem;padding:0;background:var(--branco);border:1px solid var(--borda);border-radius:6px}
.lista-de-perguntas>li+li{border-top:1px solid var(--borda)}
.lista-de-perguntas summary{cursor:pointer;padding:.65rem 1rem;line-height:1.7}
.pergunta-feita{font-weight:600;overflow-wrap:anywhere}
.lista-de-perguntas .aberta{padding:0 1rem .75rem 2rem}
.lista-de-perguntas h3{font-size:.875rem;margin:.6rem 0 .2rem}.lista-de-perguntas .aberta p{margin:0 0 .4rem}
.marca-nao{background:var(--vermelho-fundo);color:var(--vermelho)}
.atencao:has(#f-nao-encontrada:checked) .lista-de-perguntas>li:not(.nao-encontrada),
.atencao:has(#f-nao-esclareceu:checked) .lista-de-perguntas>li:not(.nao-esclareceu){display:none}
.limites summary{cursor:pointer;font-weight:600}
.secoes-da-gestao:not(:popover-open){display:revert}
@media (max-width:40rem){.barra-lateral nav,.pessoa-identificada{display:none}}
"""
(aqui / "gestao.html").write_text(
    pagina(
        "Dúvidas dos visitantes: o uso do assistente num Edital",
        "Protótipo de uma página da gestão com o uso do assistente na página pública de um Edital fictício: "
        "contagens, tipos de resposta, perguntas que o Edital não informa e partes mais consultadas.",
        folhas(
            "shared/static/shared/tokens.css",
            *(f"interface/static/interface/gestao/{n}.css" for n in ("base", "moldura", "componentes", "formularios", "tabelas", "telas")),
        )
        + BARRA
        + NA_GESTAO,
        (aqui / "modelos/gestao.html").read_text().replace("<!--CASCA-->", casca),
    )
)
for nome in ("painel.html", "gestao.html"):
    print(nome, (aqui / nome).stat().st_size // 1024, "KB")
