"""Monta relatorio-visual.html, num arquivo só, a partir das capturas e dos textos abaixo."""
import base64, html, pathlib, re
AQUI = pathlib.Path(__file__).resolve().parent.parent
MD = AQUI.with_suffix(".md")
def img(n):
    return "data:image/jpeg;base64," + base64.b64encode((AQUI/"capturas"/f"{n}.jpg").read_bytes()).decode()
def md(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t); t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t); return re.sub(r"\[(.+?)\]\((.+?)\)", lambda m: f'<a href="{m[2]}">{m[1]}</a>' if m[2].startswith("http") else m[1], t)
def tabela(arquivo, titulo, classe=""):
    linhas, dentro = [], False
    for l in arquivo.read_text(encoding="utf8").splitlines():
        if l.startswith("#"): dentro = l.lstrip("# ").startswith(titulo)
        elif dentro and l.startswith("|"): linhas.append([c.strip() for c in l.strip("|").split("|")])
    cab, corpo = linhas[0], [l for l in linhas[2:] if not set("".join(l)) <= set("-: ") and l != linhas[0]]
    h = "".join(f"<th scope=col>{md(c)}</th>" for c in cab)
    b = "".join("<tr>" + "".join(f'<td data-r="{html.escape(cab[i])}">{md(c)}</td>' for i, c in enumerate(l)) + "</tr>" for l in corpo)
    return f'<div class="rola"><table class="{classe}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'
COMPARA = {
 "Comissão e equipe": [
  ("entrada","A entrada de quem conduz","A presidência entrava numa lista de comissões. Não havia nenhum ato, nem ligação com o Edital.","A mesma pessoa vê 35 atos, com prazo, Edital e botão. O que está parado diz quem resolve.","A página ficou mais longa (de 900 para 1.445 px) e muito mais útil.","melhor"),
  ("avaliador","A entrada de quem avalia","Uma lista de 4.155 px, com tudo o que já estava concluído.","Três linhas, com o que falta avaliar. O concluído fica recolhido.","Altura 71% menor.","melhor"),
  ("corte","Definir até onde se chama","Um botão, um clique, ato irreversível.","O mesmo cálculo e uma conferência antes: quem progride e quem fica fora.","Um clique a mais, de propósito.","melhor"),
  ("convocar","Conferir antes de convocar os titulares","Os nomes numa caixa vermelha de erro, o e-mail inteiro no meio e o botão no fim de 2.233 px.","Quem, vaga, motivo e prazo no alto. O e-mail fica recolhido. Consequência e botão juntos.","Altura 49% menor, e a relação sai publicada no mesmo ato.","melhor"),
  ("chamar","Chamar o próximo da fila","Não havia conferência: esta já é a tela de depois. O e-mail saiu com prazo de dois minutos, sem alerta.","A conferência avisa: “Prazo de 1 minuto. Confira se é isso que o Edital manda”.","O erro de digitação que tiraria a vaga de alguém aparece antes.","melhor"),
  ("conferir","Conferir um documento","O arquivo abria noutra aba. A página recarregava a cada registro.","O arquivo fica ao lado. O registro não recarrega, e o aviso ao candidato sai dali.","Falta a ordem das pessoas: a numeração não segue a da tela anterior (AC-05).","melhor"),
  ("vaga-reaberta","A vaga que reabriu","O alto da página manda chamar a próxima; o quadro diz “Nenhum ato a praticar”.","“1 vaga a ocupar”, com o nome da próxima pessoa.","A contradição sumiu.","melhor"),
  ("nao-atendimento","Registrar o não atendimento em lote","O botão gravava na hora, para todas as convocações vencidas.","Só entra quem nada enviou, e uma conferência vem antes.","O lote deixou de punir quem cumpriu e esperava a comissão.","melhor"),
  ("formalizacao","Entregar ao setor da formalização","A presidência não podia designar ninguém: dependia de outro acesso.","Define os documentos e designa a pessoa na mesma página.","O fim da jornada deixou de precisar de atalho.","melhor"),
  ("encerrar","Encerrar o Edital","“Nenhuma pendência registrada no GPS”, com uma vaga aberta e duas pessoas aptas sem encaminhamento.","Cinco providências em aberto, cada uma com quem resolve.","O gestor decide sabendo o que fica.","melhor"),
  ("centro","O Centro do Edital","Mapa, ações e listas em 2.807 px.","O mesmo, com quem faz o quê, comunicados e outras ações: 3.485 px.","Mais completo e 24% mais longo, com meia coluna em branco (AC-10).","misto")],
 "Candidato": [
  ("portal-convocacao","A convocação no celular","“Você foi convocado!”, um botão de enviar por documento e o fundamento em jargão.","Por que foi chamada, o que fazer, onde está. Um botão envia tudo.","De 5 gestos para 3, sem perder a escolha de um arquivo.","melhor"),
  ("portal-enviado","Depois de enviar os documentos","Confirmação legível. O título continua “Você foi convocado!”.","O título muda e diz “Nada a fazer agora”. Mas **a confirmação ficou ilegível**: a lista sai letra a letra.","Regressão de 15/11, em qualquer largura de tela (AC-01).","pior"),
  ("portal-pendencia","Um documento para corrigir","Motivo e novo envio, dentro de uma página longa.","O mesmo motivo, com o que fazer em destaque e o andamento ao lado.","Altura 12% menor.","melhor"),
  ("portal-vencida","Prazo vencido","Diz o que ficou sem envio.","Diz o mesmo, e com quem está agora.","A lista de inscrições ainda diz “Convocação aberta” (AC-07).","melhor"),
  ("portal-aceita","Vaga aceita","“Os próximos passos são os que o Edital indica.”","Resultado em destaque, com o andamento completo.","O que vem depois continua sendo “consulte o Edital”, e nenhum e-mail sai (AC-06).","misto"),
  ("pagina-publica","A página pública do Edital","Não dizia nada sobre convocados.","Mostra cada relação publicada, com prazo e documento.","O público acompanha sem pedir à comissão.","melhor")]}
SO = [("renuncia","Renunciar à vaga: antes de confirmar","Diz o que muda e o que não muda. Nada é gravado aqui."),("renuncia-feita","Renúncia confirmada","Protocolo, comprovante e recibo por e-mail. **Desligada em produção.**"),("setor","A área do setor da formalização","Só as pessoas aptas e só os documentos definidos."),("conferente","Quem só confere documentos","Vê o ato dele, e pelo que responde.")]
PASSOS = [("Comissão",[("Corte","ok",""),("Habilitação","ok",""),("Vagas","ok","Cota vazia: 5 atos"),("Convocação","ok","Escala: PR 719"),("Conferência","meio","Ordem das pessoas"),("Desfecho","ruim","Sem o nome"),("Formalização","ok",""),("Encerramento","ok","")]),
 ("Candidato",[("—","vazio",""),("—","vazio",""),("—","vazio",""),("Recebe","ok","Sem e-mail se for por publicação"),("Envia","ruim","Confirmação ilegível"),("Lê o resultado","meio","Sem e-mail"),("O que vem depois","meio","“Consulte o Edital”"),("—","vazio","")])]
def fig(n,rot,alt): return f'<figure><figcaption>{rot}</figcaption><button type=button class=amplia aria-label="Ampliar: {html.escape(alt)}"><img src="{img(n)}" alt="{html.escape(alt)}"></button></figure>'
SEL={"melhor":"Melhorou","misto":"Ganho com ressalva","pior":"Regressão"}
comp=""
for g,l in COMPARA.items():
    comp+=f"<h3>{g}</h3>"
    for k,t,a,d,o,s in l:
        cel=" celular" if k=="portal-convocacao" else ""
        comp+=f'<article class="par{cel}" id="{k}"><header><h4>{t}</h4><span class="selo {s}">{SEL[s]}</span></header><div class=lado>{fig(k+"-antes","11/11/2026",t+", em 11/11")}{fig(k+"-agora","23/12/2026",t+", hoje")}<p class=a>{md(a)}</p><p class=d>{md(d)}</p></div><p class=obs>{md(o)}</p></article>'
so="".join(f'<article class=um><h4>{t}</h4>{fig(k,"23/12/2026",t)}<p>{md(p)}</p></article>' for k,t,p in SO)
mapa="".join(f'<div class=faixa><h4>{q}</h4><ol>'+"".join(f'<li class={c}><b>{n if c!="vazio" else ""}</b><small>{o}</small></li>' for n,c,o in ps)+"</ol></div>" for q,ps in PASSOS)
SEC=[("resposta","Resposta"),("mapa","Mapa"),("comparacoes","Antes e depois"),("evolucao","Evolução"),("achados","Achados"),("cenarios","Cenários"),("entregas","Entregas"),("roadmap","Roadmap")]
CSS=(AQUI/"roteiro"/"relatorio.css").read_text(encoding="utf8")
pag=f"""<!doctype html><html lang=pt-BR><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Fase final do certame no GPS: antes e depois</title><style>{CSS}</style>
<a class=pular href="#resposta">Ir ao conteúdo</a><nav aria-label=Seções><strong>Fase final no GPS</strong>{"".join(f'<a href="#{i}">{t}</a>' for i,t in SEC)}</nav><main>
<section id=resposta><p class=sobre>Auditoria consolidada · 23/12/2026 · <code>main</code> em c092aff5</p><h1>O GPS está mais simples de operar na fase final. Há quatro pontos a resolver antes de um certame real.</h1>
<p class=lide>O mesmo certame fictício foi conduzido até o encerramento em duas versões do sistema, a de 11/11 e a de hoje, com os mesmos dados. Todas as telas abaixo são capturas dessa execução.</p>
<div class=duas><div><h2>Concluído</h2><ul><li>Saber o que fazer, em qualquer papel</li><li>Conferir antes de convocar</li><li>Conferir documentos com o arquivo ao lado</li><li>Não atendimento só para quem nada enviou</li><li>Entrega ao setor da formalização</li><li>Encerrar sabendo o que fica em aberto</li></ul></div>
<div class=falta><h2>Antes da produção</h2><ol><li><a href="#portal-enviado">A confirmação do envio está ilegível</a> no portal (corrigida em 23/12, falta o merge)</li><li><a href="#sem-nome">A conferência do desfecho não diz o nome</a> da pessoa (corrigida em 23/12, falta o merge)</li><li>Quem entrega em papel não pode ser aceito, no modelo de chamada pública</li><li>As duas frentes abertas na tela da convocação conflitam, e cinco de sete PRs estão com a CI vermelha</li></ol><p>Depois delas: lembrete do prazo, e-mail do desfecho e validação com pessoas.</p></div></div></section>
<section id=mapa><h2>Mapa da jornada</h2><p>Cada coluna é um momento. A cor diz como ele está hoje.</p><div class=mapa>{mapa}</div><p class=legenda><span class=ok>Funciona bem</span><span class=meio>Funciona, com ressalva</span><span class=ruim>Corrigir antes da produção</span></p></section>
<section id=comparacoes><h2>Antes e depois, tela a tela</h2><p>À esquerda, 11/11. À direita, hoje. Clique para ampliar.</p>{comp}<h3>O que não existia</h3><div class=grade>{so}</div></section>
<section id=evolucao><h2>Evolução por dimensão</h2>{tabela(MD,"3.","evo")}</section>
<section id=achados><h2>Achados na versão atual</h2><div class="duas provas"><article class=um id=ilegivel><h4>AC-01 · A confirmação do envio, no celular</h4>{fig("achado-confirmacao-celular","23/12/2026","Confirmação do envio com a lista de documentos escrita letra a letra")}</article><article class=um id=sem-nome><h4>AC-02 · A conferência do indeferimento</h4>{fig("achado-desfecho-sem-nome","23/12/2026","Conferência do indeferimento sem o nome da pessoa")}<p>O quadro diz “será mostrado a 1 pessoa”. Quem é, em que prazo está e o que muda na vaga não aparecem.</p></article></div>{tabela(MD,"4.")}</section>
<section id=cenarios><h2>Cenários</h2>{tabela(AQUI/"matriz-de-cenarios.md","1.")}<h3>Passos e decisões</h3>{tabela(AQUI/"matriz-de-cenarios.md","2.")}</section>
<section id=entregas><h2>Entregas</h2><h3>Na <code>main</code></h3>{tabela(AQUI/"inventario.md","1.")}<h3>Em PR aberto</h3>{tabela(AQUI/"inventario.md","2.")}<h3>Só especificado</h3>{tabela(AQUI/"inventario.md","3.")}</section>
<section id=roadmap><h2>Roadmap residual</h2><h3>Antes de qualquer certame real</h3>{tabela(AQUI/"roadmap-residual.md","1.")}<h3>Junto do piloto</h3>{tabela(AQUI/"roadmap-residual.md","2.")}<h3>Depois do piloto</h3>{tabela(AQUI/"roadmap-residual.md","3.")}</section>
<footer><p>Não verificado: correio real, leitor de tela, uso por pessoas da comissão e as telas dos PRs abertos. Nomes, CPFs e documentos são fictícios.</p></footer></main>
<dialog id=lupa aria-label="Captura ampliada"><button type=button>Fechar</button><p></p><img alt=""></dialog>
<script>const l=document.getElementById('lupa');document.querySelectorAll('.amplia').forEach(b=>b.onclick=()=>{{const i=b.querySelector('img');l.querySelector('img').src=i.src;l.querySelector('img').alt=i.alt;l.querySelector('p').textContent=i.alt;l.showModal();l.scrollTop=0}});l.querySelector('button').onclick=()=>l.close();l.onclick=e=>{{if(e.target===l)l.close()}};
const n=[...document.querySelectorAll('nav a')];new IntersectionObserver(x=>x.forEach(e=>{{if(e.isIntersecting)n.forEach(a=>a.toggleAttribute('aria-current',a.hash==='#'+e.target.id))}}),{{rootMargin:'-20% 0px -70% 0px'}}).constructor;const o=new IntersectionObserver(x=>x.forEach(e=>{{if(e.isIntersecting)n.forEach(a=>a.toggleAttribute('aria-current',a.hash==='#'+e.target.id))}}),{{rootMargin:'-20% 0px -70% 0px'}});document.querySelectorAll('main>section').forEach(s=>o.observe(s));</script></html>"""
pag=pag.replace("new IntersectionObserver(x=>x.forEach(e=>{if(e.isIntersecting)n.forEach(a=>a.toggleAttribute('aria-current',a.hash==='#'+e.target.id))}),{rootMargin:'-20% 0px -70% 0px'}).constructor;","")
(AQUI/"relatorio-visual.html").write_text(pag,encoding="utf8"); print(len(pag)//1024,"KB")
