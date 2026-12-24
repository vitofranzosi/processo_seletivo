"""Gera ../prototipos/index.html: hoje e proposta, lado a lado. Uso: python3 gerar_comparacao.py"""

from pathlib import Path

SAIDA = Path(__file__).resolve().parents[1] / "prototipos" / "index.html"
PARES = (
    ("Entrega pessoal", "Modelo «chamada pública por sorteio». Hoje a página manda enviar 11 arquivos pelo portal; o Edital manda comparecer.", "presencial", "1-entrega-pessoal"),
    ("Nada a fazer", "Modelo «ingresso por títulos»; o de sorteio sem reserva é igual. Hoje a página manda procurar no Edital uma obrigação que não existe.", "titulos", "2-nada-a-fazer"),
    ("Só o Requerimento, pelo GPS", "O GPS já sabe tudo: mudam o título, os passos e o que acontece depois.", "B", "3-requerimento"),
    ("Documentos pelo GPS, um a corrigir", "O mesmo caso, com os cartões de envio de hoje.", "F", "4-documentos-pelo-gps"),
    ("Matrícula em outro sistema", "Caso hipotético: nenhum dos seis modelos o tem. A comissão escreve ao convocar.", None, "5-outro-sistema"),
    ("O Edital remete à convocação", "Modelo «bolsista»: «o bolsista receberá as orientações». Com a orientação escrita ao convocar.", "bolsista", "6-a-comissao-escreve"),
    ("Parte da pessoa feita", "O Requerimento chegou.", "B2", "7-parte-feita"),
    ("Prazo encerrado, entrega pessoal", "Sem dizer que a pessoa deixou de atender: o GPS não sabe.", None, "8-prazo-encerrado"),
    ("Informação insuficiente", "Ninguém disse como atender. A página admite e diz com quem falar.", "bolsista", "9-sem-informacao"),
    ("Suplente, depois do período do Cronograma", "Da spec 217: o local vem do Edital; o horário, da comissão.", None, "13-suplente"),
    ("Recebimento registrado", "Da 217, opcional: a confirmação que faltava.", None, "14-recebido"),
    ("Um documento faltando", "Da 217: a pessoa lê o que levar e por quê.", None, "15-falta-levar"),
    ("Chamada para regularizar", "O mesmo Edital diz «nada a fazer» aos demais. Aqui, a comissão diz o quê.", None, "16-regularizacao"),
    ("Só um documento condicional", "Quem não está no caso sabe que não precisa fazer nada.", None, "17-se-for-o-seu-caso"),
    ("Acompanhamento", "O mesmo próximo passo, na outra tela.", "titulos-acomp", "10-acompanhamento"),
    ("E-mail da convocação", "Entrega B da 214, ainda sem código. Hoje, por publicação, nenhum e-mail sai sozinho.", None, "11-email"),
    ("Elaboração do Edital", "A pergunta nova, no bloco que já existe na etapa Perfis.", None, "12-elaboracao"),
    ("Registrar recebimento", "Um gesto só, com tudo marcado. Ninguém é cobrado por não usá-lo.", None, "18-registrar-recebimento"),
)


def figura(rotulo, src, alvo, largura):
    return f'<figure><figcaption>{rotulo}</figcaption><a href="{alvo}"><img loading="lazy" src="{src}" alt="{rotulo}, a {largura} pixels"></a></figure>'


def par(hoje, novo, w):
    a = figura("Hoje", f"../capturas/hoje/{hoje}-{w}.jpg", f"../capturas/hoje/{hoje}-{w}.jpg", w) if hoje else '<p class="sem">Sem captura equivalente hoje.</p>'
    return a + figura("Proposta", f"../capturas/proposta/{novo}-{w}.jpg", f"{novo}.html", w)


secoes = "".join(
    f'<section><h2>{t}</h2><p>{d}</p><div class="par">{par(h, n, 1280)}</div><details><summary>No celular</summary><div class="par celular">{par(h, n, 375)}</div></details></section>'
    for t, d, h, n in PARES
)
SAIDA.write_text(f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>O próximo passo do convocado: hoje e proposta</title><style>
body{{margin:0;font-family:system-ui,sans-serif;color:#1c1c1c;background:#f8f8f8;line-height:1.55}}
main{{max-width:100rem;margin:0 auto;padding:1.5rem 1rem}}h1{{font-size:1.5rem;margin:0 0 .25rem}}
h2{{font-size:1.15rem;margin:0 0 .15rem}}p{{margin:0 0 .75rem;max-width:70ch}}a{{color:#146c37}}
section{{border-top:1px solid #d4d4d4;padding:1.5rem 0}}.sem{{color:#555}}
.par{{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,24rem),1fr));align-items:start}}
.celular{{grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),22rem))}}
figure{{margin:0}}figcaption{{font-weight:600;margin:0 0 .35rem}}img{{width:100%;height:auto;border:1px solid #d4d4d4;background:#fff}}
summary{{cursor:pointer;padding:.75rem 0;color:#146c37;font-weight:600}}</style></head><body><main>
<h1>O próximo passo do convocado: hoje e proposta</h1>
<p>De 23/12/2026. «Hoje» é a tela real da main, com a Entrega A da 214 e o texto dos modelos de Edital. A proposta usa a folha real do portal. Contatos e pessoas são fictícios. O curso aparece como «Perfil» em parte das telas de hoje porque é o nome do cenário de teste.</p>
{secoes}</main></body></html>""")
