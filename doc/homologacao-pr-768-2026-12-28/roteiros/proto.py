"""Protótipo comparativo: a página real do PR, e a mesma página com a proposta aplicada por cima (só no navegador)."""
from foto import *
CSS="""
.nesta-pagina{display:flex;gap:.25rem 1.25rem;flex-wrap:wrap;margin:0 0 1.75rem}
.mensagens-enviadas summary{grid-template-columns:1rem 9.5rem minmax(0,1fr) minmax(0,1.2fr)}
.mensagens-enviadas summary::before{content:'▸';color:var(--texto-fraco)} .mensagens-enviadas details[open]>summary::before{content:'▾'}
.encerradas{background:var(--branco);border:1px solid var(--borda);border-radius:6px;padding:.8rem 1.1rem}
.encerradas>summary{cursor:pointer;font-weight:600}.encerradas ul{list-style:none;margin:.6rem 0 0;padding:0}.encerradas li{padding:.5rem 0;border-top:1px solid var(--borda)}
.encerradas li span{color:var(--texto-fraco);font-size:.9375rem;display:block}
@media (max-width:48rem){.mensagens-enviadas summary{grid-template-columns:1rem minmax(0,1fr)}.mensagens-enviadas summary>*{grid-column:2}.mensagens-enviadas summary::before{grid-row:1}}
"""
PESSOA="""()=>{const q=s=>document.querySelector(s), qa=s=>[...document.querySelectorAll(s)];
 const cards=qa('.inscricao-no-apoio'), vivas=cards.filter(c=>c.querySelector('.pode')), mortas=cards.filter(c=>!c.querySelector('.pode'));
 const d=document.createElement('details'); d.className='encerradas';
 d.innerHTML='<summary>'+mortas.length+' inscrições sem nada que ela possa fazer agora</summary><ul>'+mortas.map(c=>'<li><strong>'+c.querySelector('h3').innerText+'</strong><span>'+c.querySelector('p').innerText+'</span></li>').join('')+'</ul>';
 mortas.forEach(c=>c.remove()); q('#titulo-inscricoes').parentNode.append(d);
 const li=qa('.mensagens-enviadas li'); li.slice(10).forEach(x=>x.remove()); const p=document.createElement('p'); p.innerHTML='<a href="#">Ver as 82 mensagens</a>'; q('.mensagens-enviadas').after(p);
 q('.frases-do-resumo').innerHTML='<li>Entrou no portal pela última vez em 28/12/2026 às 21h37.</li><li>Tem 12 inscrições nesta unidade, todas enviadas; em 1 ainda há o que fazer.</li><li>55 tentativas de enviar a inscrição não se concluíram. A mais recente: Edital SIM08/2026, em 28/12/2026 às 16h37.</li><li>7 mensagens não saíram. A mais recente: mudança no acesso à conta, em 24/12/2026 às 18h37.</li>';
 const n=document.createElement('nav'); n.className='nesta-pagina'; n.setAttribute('aria-label','Nesta página'); n.innerHTML='<a href="#titulo-acesso">Acesso</a><a href="#titulo-inscricoes">Inscrições (12)</a><a href="#titulo-mensagens">Mensagens (82)</a><a href="#titulo-linha">Linha do tempo</a>'; q('.onde-esta').before(n);}"""
END="""()=>{const q=s=>document.querySelector(s);
 q('.frases-do-resumo').innerHTML='<li><strong>O servidor de correio recusou este endereço em definitivo</strong> (resposta 550), em 28/12/2026 às 21h30. O código não saiu, e pedir outro para o mesmo endereço não resolve.</li>';
 q('.resposta-sugerida').open=true; q('.resposta-sugerida blockquote').innerHTML='Olá.<br><br>O GPS tentou enviar o código de acesso, e o servidor de correio recusou o endereço osvaldo.leite@exemplo.test. Em geral, isso quer dizer que o endereço foi digitado com erro ou que a caixa deixou de existir.<br><br>Confira o endereço, letra por letra, e peça um novo código com o certo.';}"""
nid=sql("select id from identidade_candidateidentity where nome like 'Valentina Escala%'")[0][0]; oid=sql("select id from identidade_desafiodeacesso where email_canonico='osvaldo.leite@exemplo.test'")[0][0]
with sync_playwright() as pw:
    nav=pw.chromium.launch()
    for L in (375,1440):
        c,_=contexto(nav,["gestor"],"gustavo.nogueira",L); pg=c.new_page(); c.add_init_script("") 
        for n,u,js in (("20-pessoa-escala",f"pessoas/{nid}",PESSOA),("21-endereco-recusado",f"enderecos/{oid}",END)):
            pg.goto(BASE+APOIO+u)
            if n[:2]=="21": pg.evaluate("document.querySelector('.resposta-sugerida').open=true")
            h0=pg.evaluate("[document.documentElement.scrollHeight, Math.round(document.querySelector('#titulo-linha').getBoundingClientRect().top+scrollY)]")
            pg.screenshot(path=str(S/"cap"/f"{n}-antes-{L}.png"),full_page=True)
            pg.evaluate("css=>{const s=new CSSStyleSheet();s.replaceSync(css);document.adoptedStyleSheets=[...document.adoptedStyleSheets,s]}",CSS); pg.evaluate(js)
            h1=pg.evaluate("[document.documentElement.scrollHeight, Math.round(document.querySelector('#titulo-linha').getBoundingClientRect().top+scrollY), document.documentElement.scrollWidth>innerWidth]")
            pg.screenshot(path=str(S/"cap"/f"{n}-proposta-{L}.png"),full_page=True); print(L,n,"antes [altura, linha]",h0,"proposta",h1)
    nav.close()
