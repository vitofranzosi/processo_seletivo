"""O protótipo entregue: doze casos, hoje e proposta. Uso: final2.py <dados2.json> <pasta>"""
import sys; from proto2 import *
import urllib.request
CASOS=[("marina","Marina Prado Ferraz","Tenho várias inscrições. Em qual eu preciso fazer alguma coisa agora?"),("alice-c12","Alice Treinamento C12-01","Mandei meus documentos ontem. Estou com medo de perder minha vaga."),("bernardo-c18","Bernardo Treinamento C18-02","Está aparecendo uma mensagem amarela dizendo que falta um passo meu."),
("cecilia-c26","Cecília Treinamento C26-03","Nunca recebi e-mail de convocação. Fui convocada?"),("cecilia-c24","Cecília Treinamento C24-03","Recusaram algum documento meu? O que levo, e onde?"),("bernardo-c12","Bernardo Treinamento C12-02","Recebi o resultado da convocação e não entendi. Cabe recurso?"),
("cecilia-c16","Cecília Treinamento C16-03","Está tudo certo com a minha vaga?"),("alice-c26","Alice Treinamento C26-01","Minha vaga está garantida? E a matrícula?"),("estela-c09","Estela Treinamento C09-05","Em que posição fiquei? Fui aprovada?"),
("fernando-c08","Fernando Treinamento C08-06","Meu recurso foi recebido? Já foi analisado?"),("nadia","Nádia Quintela Barros","Deu erro quando fui enviar. Perdi a inscrição?"),("lucia","Lúcia Taveira Pinho","Cancelei sem querer. Dá para voltar?")]
a=gestao(["apoio"],"silvia.moraes"); por={v["nome"]:k for k,v in DADOS.items() if v["inscricoes"]}
def estat(h):
    h=re.sub(r"<script.*?</script>|<input[^>]*csrf[^>]*>","",h,flags=re.S); h=re.sub(r'(href|src)="/static/(?:[^"]*/)?([^"/?]+)(?:\?[^"]*)?"',r'\1="gps/\2"',h); return h
def solta(h): return re.sub(r'action="/[^"]*"','action="#"',re.sub(r'href="/[^"]*"','href="#"',re.sub(r'href="/gestao/apoio-ao-atendimento/"','href="index.html"',h)))
L=""
for arq,nome,fala in CASOS:
    c=por[nome]; r=a.get(f"{APOIO}pessoas/{c}").html
    for u in set(re.findall(r'(?:href|src)="(/static/[^"]+)"',r)):
        n=u.split("?")[0].split("/")[-1]
        if not n.endswith(".js") and not (SAIDA/"gps"/n).exists(): (SAIDA/"gps"/n).write_bytes(urllib.request.urlopen(BASE+u).read())
    (SAIDA/f"{arq}-hoje.html").write_text(solta(estat(r))); (SAIDA/f"{arq}.html").write_text(solta(pagina(r,c)))
    L+=f'<tr><td>“{E_(fala)}”</td><td><a href="{arq}-hoje.html">Hoje</a></td><td><a href="{arq}.html">Proposta</a></td></tr>'
folhas="".join(f'<link rel="stylesheet" href="gps/{n}">' for n in ("tokens.css","base.css","componentes.css","tabelas.css"))
(SAIDA/"index.html").write_text(f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>A situação no Apoio: protótipo</title>{folhas}<style>body{{max-width:62rem;margin:0 auto;padding:1.5rem}}</style></head><body><h1>A situação da pessoa no Apoio</h1><p>Protótipo da spec 247. Dados fictícios. “Hoje” já é a tela com as correções do PR 790. O bloco do portal é o HTML real dele. Nada aqui está no GPS.</p><table><thead><tr><th>A pessoa diz</th><th>Hoje</th><th>Proposta</th></tr></thead><tbody>{L}</tbody></table></body></html>')
