"""Monta o protótipo num arquivo só: a moldura e as folhas reais do GPS, mais o modelo ao lado.

Uso: python montar.py <casca.html capturada da tela de convocação>. Não grava nada no produto.
"""
import base64, re, sys
from pathlib import Path

aqui = Path(__file__).parent
b = aqui.parents[2] / "backend/processo_seletivo"
folhas = ["shared/static/shared/tokens.css"] + [f"interface/static/interface/gestao/{n}.css" for n in
    ("base", "moldura", "componentes", "formularios", "tabelas", "telas")] + [f"interface/static/interface/{n}.css" for n in
    ("grupos/conducao-do-recorte", "telas/convocacao", "telas/quadro-do-atendimento", "telas/nao-atendimento-conferir")]
css = "\n".join(re.sub(r"/\*.*?\*/", "", (b / f).read_text(), flags=re.S) for f in folhas)
t = Path(sys.argv[1]).read_text()
casca = t[t.index('<div class="shell">'):t.index("<main")]
casca = re.sub(r"<script.*?</script>|<!--.*?-->|<form.*?</form>|<button.*?</button>", "", casca, flags=re.S)
casca = re.sub(r'href="/gestao/[^"]*"', 'href="#quadro"', casca).replace(", 216 não vistas", "").replace(" popover>", ">")
for nome in ("gps.svg", "gps-simbolo.svg"):
    dado = base64.b64encode((b / "shared/static/shared/marca" / nome).read_bytes()).decode()
    casca = re.sub(rf'src="/static/shared/marca/{nome}[^"]*"', f'src="data:image/svg+xml;base64,{dado}"', casca)
extra = """
:root{color-scheme:light}
.barra-do-prototipo{display:flex;flex-wrap:wrap;gap:.4rem 1.1rem;align-items:center;padding:.5rem 1rem;background:#1c1c1c;color:#fff;font-size:.8125rem}
.barra-do-prototipo label{display:inline-flex;gap:.4rem;align-items:center;margin:0;font-weight:400;color:#fff}
.barra-do-prototipo select{width:auto;padding:.2rem .4rem;font-size:.8125rem;min-height:0}
.barra-do-prototipo .acao{background:#fff}.barra-do-prototipo b{color:#ffd98a}
.grupos-do-quadro.seis{grid-template-columns:repeat(6,minmax(0,1fr))}
.painel-do-lote.favoravel{border-top-color:var(--verde)}
.prontas .numero{width:2.75rem}.prontas input[type=checkbox]{width:1.15rem;height:1.15rem;margin:0;vertical-align:middle}
.busca{max-width:24rem}.busca input{width:100%}
.nao-se-aplica{margin:0 0 1rem;padding:.7rem 1.1rem;background:var(--branco);border:1px solid var(--borda);border-radius:6px;font-size:.875rem}
.nao-se-aplica summary{cursor:pointer;font-weight:600;color:var(--verde-texto)}
.painel-do-lote .opcao{margin:.55rem 0}.titulo-da-relacao+p{margin-top:0}
.secoes-da-gestao:not(:popover-open){display:revert}
@media (max-width:80rem){.grupos-do-quadro.seis{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media (max-width:40rem){.grupos-do-quadro.seis{grid-template-columns:1fr}.barra-lateral nav,.pessoa-identificada{display:none}}
"""
pagina = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Confirmar vagas em conjunto</title>
<meta name="claude:search" content="Protótipo navegável de uma tela administrativa para confirmar, num só ato, as vagas de quem já teve todos os documentos conferidos. Mostra o quadro por grupos, a conferência com lista e painel, a recusa por mudança concorrente e o resultado, com 5 a 1.000 pessoas fictícias.">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600;700&display=swap">
<style>{css}{extra}</style></head><body>
{(aqui / "modelo.html").read_text().replace("<!--CASCA-->", casca)}</body></html>"""
(aqui.parent / "prototipo.html").write_text(pagina)
print(len(pagina) // 1024, "KB")
