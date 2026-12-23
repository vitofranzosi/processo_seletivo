"""Gera ../prototipos/index.html: hoje e proposta, lado a lado. Uso: python3 gerar_comparacao.py"""

from pathlib import Path

SAIDA = Path(__file__).resolve().parents[1] / "prototipos" / "index.html"
PARES = (
    ("Atendimento fora do GPS", "O caso mais comum nos modelos do GPS. Hoje, o único botão é desistir.", "pub-aberta-convocacao", "1-externo"),
    ("Fora do GPS, com orientação escrita ao convocar", "Depende da Entrega C: quando, onde e o que levar.", "pub-aberta-convocacao", "2-externo-com-orientacao"),
    ("Só o Requerimento de Matrícula", "Hoje o botão vem depois da frase genérica.", "B-convocacao", "3-requerimento"),
    ("Documentos, com um a corrigir", "A página que já conduz. Muda pouco: a mesma ordem das outras e os passos.", "F-convocacao", "4-documentos"),
    ("Parte da pessoa feita", "Hoje, com o Requerimento enviado, a página ainda manda seguir o Edital.", "B2-convocacao", "5-atendido"),
    ("Prazo expirado", "Hoje a página diz que o prazo acabou e, abaixo, manda seguir as instruções.", "pub-vencida-convocacao", "6-prazo-encerrado"),
    ("Resultado: vaga aceita", "O próximo passo é o que a spec 156 já especifica.", "pub-aceite-convocacao", "7-resultado"),
)
secoes = "".join(
    f"""<section><h2>{t}</h2><p>{d}</p>
<div class="par">{"".join(f'<figure><figcaption>{r} · {w} px</figcaption><a href="{alvo}"><img loading="lazy" src="../capturas/{pasta}/{nome}-{w}.jpg" alt="{t}: {r.lower()}, a {w} pixels"></a></figure>' for r, pasta, nome, w, alvo in (("Hoje", "hoje", hoje, 1280, f"../capturas/hoje/{hoje}-1280.jpg"), ("Proposta", "proposta", novo, 1280, f"{novo}.html")))}</div>
<details><summary>No celular</summary><div class="par celular">{"".join(f'<figure><figcaption>{r} · 375 px</figcaption><img loading="lazy" src="../capturas/{pasta}/{nome}-375.jpg" alt="{t}: {r.lower()}, a 375 pixels"></figure>' for r, pasta, nome in (("Hoje", "hoje", hoje), ("Proposta", "proposta", novo)))}</div></details></section>"""
    for t, d, hoje, novo in PARES
)
SAIDA.write_text(f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Atendimento à convocação: hoje e proposta</title><style>
body{{margin:0;font-family:system-ui,sans-serif;color:#1c1c1c;background:#f8f8f8;line-height:1.55}}
main{{max-width:100rem;margin:0 auto;padding:1.5rem 1rem}}h1{{font-size:1.5rem;margin:0 0 .25rem}}
h2{{font-size:1.15rem;margin:0 0 .15rem}}p{{margin:0 0 .75rem;max-width:70ch}}a{{color:#146c37}}
section{{border-top:1px solid #d4d4d4;padding:1.5rem 0}}
.par{{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,24rem),1fr));align-items:start}}
.celular{{grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),22rem))}}
figure{{margin:0}}figcaption{{font-weight:600;margin:0 0 .35rem}}img{{width:100%;height:auto;border:1px solid #d4d4d4;background:#fff}}
summary{{cursor:pointer;padding:.75rem 0;color:#146c37;font-weight:600}}</style></head><body><main>
<h1>Atendimento à convocação: hoje e proposta</h1>
<p>Protótipos de 23/12/2026, com a folha real do portal e dados fictícios. Clique numa proposta para abrir a página. O curso aparece como “Perfil” nas telas de hoje porque é o nome do cenário de teste.</p>
{secoes}
<section><h2>Acompanhamento e e-mails</h2><p>O topo do acompanhamento passa a dizer a mesma frase da convocação. O e-mail é o da convocação por publicação, que hoje não sai sozinho.</p>
<div class="par">{"".join(f'<figure><figcaption>{r}</figcaption><a href="{alvo}"><img loading="lazy" src="../capturas/{src}" alt="{r}"></a></figure>' for r, src, alvo in (("Acompanhamento, hoje", "hoje/pub-aberta-acompanhamento-1280.jpg", "../capturas/hoje/pub-aberta-acompanhamento-1280.jpg"), ("Acompanhamento, proposta", "proposta/8-acompanhamento-1280.jpg", "8-acompanhamento.html"), ("E-mail, proposta", "proposta/9-email-externo-1280.jpg", "9-email-externo.html"), ("E-mail de correção, proposta", "proposta/10-email-correcao-1280.jpg", "10-email-correcao.html")))}</div></section>
</main></body></html>""")
