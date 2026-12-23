"""Monta a comparação num arquivo só, com as imagens embutidas (abre em qualquer lugar).

Uso, na raiz: python3 doc/auditoria-operacao-da-convocacao-2026-12-23/roteiro/gerar_comparacao.py
"""

import base64
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def img(caminho, alt):
    dados = base64.b64encode((RAIZ / "capturas" / caminho).read_bytes()).decode()
    return f'<img src="data:image/jpeg;base64,{dados}" alt="{alt}">'


def par(titulo, texto, antes, depois):
    (ra, a), (rd, d) = antes, depois
    return f"""<section><h2>{titulo}</h2><p>{texto}</p><div class="par"><figure><figcaption><b>Hoje.</b> {ra}</figcaption>{img(a, 'Hoje: ' + ra)}</figure>
<figure><figcaption><b class="nova">Proposta.</b> {rd}</figcaption>{img(d, 'Proposta: ' + rd)}</figure></div></section>"""


def galeria(titulo, texto, itens, classe=""):
    return f"""<section><h2>{titulo}</h2><p>{texto}</p><div class="par {classe}">{''.join(f'<figure><figcaption>{r}</figcaption>{img(s, r)}</figure>' for r, s in itens)}</div></section>"""


CORPO = "".join([
    par("1. Convocar uma pessoa", "De 2.006 px de altura e quatro botões para uma tela só, com uma decisão e um botão.",
        ("Dois botões de convocar, com pesos trocados; o campo do item é pedido sempre.", "hoje/1-conferir-uma-1280.jpg"),
        ("O Edital já disse onde publicar: a tela só mostra. Pede a segunda entrega (o Edital declara) e o aviso por e-mail da auditoria do candidato.", "proposta/1-definido-no-edital-1280.jpg")),
    par("2. Convocar os titulares", "O mesmo desenho, com a lista de quem entra e quem fica de fora junto do resumo.",
        ("O fundamento espremido numa coluna de 160 px, ao lado de meia página vazia.", "hoje/3-conferir-titulares-1280.jpg"),
        ("Quem entra, quem fica de fora e por quê, no alto.", "proposta/5-titulares-1280.jpg")),
    par("3. Esquecer o item do Edital", "Hoje a pessoa é tirada da conferência e perde o que digitou. Na proposta, ela continua onde estava.",
        ("Volta ao começo da outra tela. A mensagem manda escolher «Fora do GPS», que não existe com esse nome.", "hoje/2-sem-o-item-1280.jpg"),
        ("A recusa aparece no campo.", "proposta/6-falta-o-item-1280.jpg")),
    galeria("4. A escolha de onde publicar", "Só aparece quando o Edital não disse. É o desenho da primeira entrega, que não muda o Edital. O aviso por e-mail nestas telas supõe a entrega B da auditoria do candidato.",
        (("<b>Primeira convocação:</b> escolhe e informa o item uma vez.", "proposta/2-primeira-vez-no-gps-1280.jpg"),
         ("<b>Convocações seguintes:</b> a resposta já vem, com quem a deu.", "proposta/4-resposta-reaproveitada-1280.jpg"),
         ("<b>Fora do GPS:</b> os campos somem, e a tela diz o que fica pendente.", "proposta/3-fora-do-gps-1280.jpg"),
         ("<b>Prazo curto demais:</b> a tela avisa antes, e não impede.", "proposta/7-prazo-curto-1280.jpg"))),
    galeria("5. No Edital e depois de confirmar", "Onde a pergunta passa a morar, e como a tela responde ao ato.",
        (("<b>Na composição:</b> uma pergunta por Edital, impressa no documento.", "proposta/9-composicao-do-edital-1280.jpg"),
         ("<b>Depois de confirmar:</b> o que aconteceu, em três linhas.", "proposta/8-depois-de-confirmar-1280.jpg"))),
    galeria("6. No celular", "375 px.",
        (("<b>Hoje</b>", "hoje/1-conferir-uma-375.jpg"), ("<b>Proposta:</b> definido no Edital", "proposta/1-definido-no-edital-375.jpg"),
         ("<b>Proposta:</b> primeira vez", "proposta/2-primeira-vez-no-gps-375.jpg")), "celular"),
])
(RAIZ / "comparacao.html").write_text(f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Convocação: hoje e proposta</title><style>
body{{margin:0;font:16px/1.5 "Open Sans","Segoe UI",system-ui,sans-serif;color:#1c1c1c;background:#eef0ee}}main{{max-width:112rem;margin:0 auto;padding:1.5rem}}
h1{{font-size:1.6rem;margin:0 0 .25rem}}h2{{font-size:1.25rem;margin:0 0 .25rem}}section{{margin:2.5rem 0}}section>p,header p{{margin:0 0 1rem;max-width:80ch;color:#444}}
.par{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.25rem;align-items:start}}.celular{{grid-template-columns:repeat(3,minmax(0,1fr));max-width:75rem}}
figure{{margin:0;background:#fff;border:1px solid #cfd6d1;border-radius:10px;overflow:hidden}}figcaption{{padding:.7rem 1rem;border-bottom:1px solid #e3e7e4;font-size:.9375rem}}b.nova{{color:#146c37}}img{{display:block;width:100%;height:auto}}
@media(max-width:60rem){{.par{{grid-template-columns:minmax(0,1fr)}}}}</style></head><body><main><header><h1>Convocar no GPS: a tela de hoje e a proposta</h1>
<p>23/12/2026. Protótipos sobre a folha de estilos real da gestão; nada foi implementado. Pessoas e Edital são fictícios. As telas «Hoje» são as do sistema, com os dados do teste trocados pelos do exemplo.</p></header>{CORPO}</main></body></html>""")
print("comparacao.html", (RAIZ / "comparacao.html").stat().st_size // 1024, "KB")
