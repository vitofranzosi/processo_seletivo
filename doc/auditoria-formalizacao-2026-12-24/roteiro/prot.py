from drv import *
import base64
OUT=S/"proto"; R=lambda n:base64.b64encode((OUT/n).read_bytes()).decode()
css="""
.faixa-prototipo{margin:0 0 1rem;padding:.4rem .75rem;border:2px dashed #7a4b00;background:#fff6e0;color:#5a3700;font-size:.8125rem;font-weight:600}
@media(min-width:40.01rem){.g3{grid-template-columns:repeat(3,minmax(0,1fr))!important}}
.relacao .marca{width:2rem;text-align:center}.relacao .curso th{background:var(--cinza-fundo);font-size:.8125rem}
.barra-de-exportar{display:flex;flex-wrap:wrap;gap:.6rem 1rem;align-items:center;margin:.9rem 0}
.barra-de-exportar .nota{margin:0}
.saidas{border:1px solid var(--borda);border-left:4px solid var(--amarelo);background:var(--branco);border-radius:4px;padding:.75rem 1rem;margin:1rem 0}
.saidas h2{font-size:1.0625rem}.saidas p{margin:.35rem 0}.sinal-facultativo i{border-color:var(--borda)}
.duas{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:1.25rem;align-items:start}
.cartao-p{border:1px solid var(--borda);border-radius:6px;background:var(--branco);padding:.75rem 1rem;margin:0 0 1rem}
.cartao-p h2{font-size:1rem;margin:0 0 .5rem}
.lista-doc{list-style:none;margin:0;padding:0}.lista-doc li{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:.5rem;align-items:center;padding:.4rem 0;border-top:1px solid var(--fundo)}
.lista-doc li.aberto{background:var(--verde-claro);margin:0 -.5rem;padding:.4rem .5rem}.lista-doc small{display:block;color:var(--texto-fraco)}
.leitor{border:1px solid var(--borda);background:#525659;padding:1rem;text-align:center}.leitor img{max-width:100%;height:28rem;object-fit:contain;object-position:top;background:#fff}
.leitor-barra{display:flex;justify-content:space-between;gap:1rem;font-size:.875rem;padding:.5rem .75rem;border:1px solid var(--borda);border-bottom:0;background:var(--branco)}
.pares{display:grid;grid-template-columns:auto 1fr;gap:.2rem 1rem;margin:0;font-size:.875rem}.pares dt{color:var(--texto-fraco)}.pares dd{margin:0}
.selo-evolucao{display:inline-block;border:1px dashed #7a4b00;color:#7a4b00;border-radius:3px;font-size:.75rem;padding:0 .35rem;margin-left:.4rem;font-weight:600}
.arvores{display:grid;grid-template-columns:1fr 1fr;gap:1.25rem}.arvores pre{font:13px/1.55 ui-monospace,Menlo,monospace;background:var(--branco);border:1px solid var(--borda);border-radius:6px;padding:1rem;margin:.4rem 0;white-space:pre-wrap;overflow-wrap:anywhere}
.passo-n{display:flex;gap:.6rem;align-items:baseline;margin:1.1rem 0 .35rem}.passo-n b{color:var(--verde-texto)}
.linha-atividade{display:grid;grid-template-columns:7rem 1fr auto;gap:1rem;align-items:center;padding:.75rem 1rem;border:1px solid var(--borda);border-top:0;background:var(--branco)}.linha-atividade.p{border-top:2px solid #111}
.linha-atividade small{display:block;color:var(--texto-fraco)}
"""
FX=lambda t:f'<p class="faixa-prototipo">PROTÓTIPO — proposta ainda não implementada. {t}</p>'
OKS='<span class="sinal sinal-conforme"><i>✓</i>Conforme</span>'; SEM='<span class="sinal sinal-enviado"><i>↑</i>Sem conferência</span>'; FAC='<span class="sinal sinal-facultativo"><i></i>Não apresentado</span>'
REQ='<span class="sinal sinal-enviado"><i>↑</i>Enviado</span>'
def linha(n,pr,conv,cert,mar=False,ult=""):
    cs="".join(f'<td class="item-da-matriz{" nao-falta" if x in (OKS,REQ) else ""}"><span class="so-no-estreito">{k}</span>{x}</td>' for k,x in zip(("Identificação","CPF","Histórico","Residência","Certidão","Requerimento"),(SEM,OKS,OKS,OKS,OKS if cert else FAC,REQ)))
    return f'<tr><td class="marca"><input type="checkbox" {"checked" if mar else ""} aria-label="Marcar {n}"></td><th scope="row"><a href="#">{n}</a><span class="protocolo">{pr}</span></th><td><span class="so-no-estreito">Convocada em </span>{conv}</td>{cs}<td><a class="acao" href="#">Abrir</a></td></tr>'
CAB='<div class="moldura-do-quadro"><table class="relacao matriz-do-atendimento"><thead><tr><th class="marca"><input type="checkbox" aria-label="Marcar todas"></th><th>Pessoa</th><th>Convocada em</th><th>Identificação</th><th>CPF</th><th>Histórico e certificado</th><th>Residência</th><th>Certidão</th><th>Requerimento de Matrícula</th><th></th></tr></thead><tbody>'
curso=lambda c,n,l:f'<tr class="curso"><th colspan="10">{c} · {l} — {n}</th></tr>'
def topo(a,b,c,frase_a,frase_b):
    g=lambda q,t,f,cur=False:f'<li><a href="#" {"aria-current=true" if cur else ""} {"class=grupo-vazio" if not q else ""}><strong>{q}</strong> <span class="titulo-do-grupo">{t}</span> <span class="frase-do-grupo">{f}</span></a></li>'
    return f'''<h1>Documentos para formalização</h1><p class="sub">Edital SIM77/2026 — Cursos técnicos subsequentes — ingresso 2027/1 · <a href="#">Ver o Edital publicado</a></p>
<p>Aqui estão as pessoas que aceitaram a vaga e tiveram os documentos conferidos pela comissão. Sobre a análise de alguém, fale com a presidência: <strong>treino.presidencia</strong>.</p>
<ul class="grupos-do-quadro g3">{g(a,"A exportar",frase_a,True)}{g(b,"Já exportadas",frase_b)}{g(c,"Deixaram de ser aptas","depois de já exportadas")}</ul>'''
FIL='<form class="filtros-do-quadro"><p class="campo"><label>Nome ou protocolo</label><input type="search"></p><p class="campo"><label>Perfil</label><select><option>Todos os Perfis</option></select></p><p class="acoes"><button type="button" class="acao">Filtrar</button></p></form>'
HIST='<details class="mais-faltas"><summary>Histórico de exportações ({})</summary></details>'
INF="Técnico em Informática para Internet — Noturno"; LOG="Técnico em Logística — Vespertino"
P1=FX("Mesmos dados da tela atual: primeira exportação, 4 pessoas. A coluna do Requerimento depende de decisão.")+topo(4,0,0,"nenhuma saiu ainda em pacote","nenhum pacote gerado")+FIL+'<div class="barra-de-exportar"><button type="button" class="botao">Conferir e baixar as 4 pessoas a exportar</button><button type="button" class="botao secundario">Só as marcadas</button><p class="nota">17 arquivos e 4 Requerimentos. Antes de baixar, o GPS confere cada arquivo e diz se algum falhou.</p></div>'+CAB+curso(INF,"2 pessoas","Campus Serra")+linha("Alice Treinamento C77-01","INS-2026-MNBV2ZHS","24/12/2026",1)+linha("Bernardo Treinamento C77-02","INS-2026-9RR5829H","24/12/2026",0)+curso(LOG,"2 pessoas","Campus Cariacica")+linha("Heitor Treinamento C77-08","INS-2026-5M3K3T58","24/12/2026",0)+linha("Isadora Treinamento C77-09","INS-2026-4RQ5DSMP","24/12/2026",0)+'</tbody></table></div>'+HIST.format(0)
P1b=FX("Mesmos dados da tela atual: depois de uma nova convocação e de uma desistência. A coluna do Requerimento depende de decisão.")+topo(1,3,1,"nova desde o último pacote","último pacote em 24/12/2026, 07:47")+'''<section class="saidas"><h2>1 pessoa deixou de ser apta depois da exportação</h2><p><strong>Alice Treinamento C77-01</strong> <span class="protocolo" style="display:inline">INS-2026-MNBV2ZHS</span> — desistência registrada em 24/12/2026. Os documentos dela saíram no pacote de 24/12/2026, 07:47, baixado por Renata Registro Acadêmico.</p><p class="nota">Se o vínculo já foi formalizado, ele precisa ser revisto no sistema do setor.</p></section>'''+FIL+'<div class="barra-de-exportar"><button type="button" class="botao">Conferir e baixar a 1 pessoa a exportar</button><button type="button" class="botao secundario">Só as marcadas</button><p class="nota">4 arquivos e 1 Requerimento.</p></div>'+CAB+curso(INF,"1 pessoa","Campus Serra")+linha("Fernando Treinamento C77-06","INS-2026-5K8WX2B2","24/12/2026",0)+'</tbody></table></div>'+HIST.format(3)
d=lambda n,m,s,ab=0:f'<li {"class=aberto" if ab else ""}><span>{n}<small>{m}</small></span>{s}<a class="acao" href="#">{"Aberto" if ab else "Ver"}</a></li>'
P2=FX("Reúne documentos, Requerimento e visualização, como a conferência da comissão já faz.")+f'''<nav class="pessoas-do-recorte"><span class="posicao">Pessoa 2 de 4</span><a href="#">← Alice</a><a href="#">Heitor →</a><a href="#">Voltar à lista</a></nav>
<h1>Bernardo Treinamento C77-02</h1><p class="sub">INS-2026-9RR5829H · {INF} · Campus Serra · convocado em 24/12/2026 · aceite em 24/12/2026</p>
<div class="duas"><div><section class="cartao-p"><h2>Documentos</h2><ul class="lista-doc">{d("Documento de identificação com foto","enviado na inscrição, sem conferência da comissão",SEM)}{d("CPF","conferido em 24/12/2026",OKS)}{d("Histórico escolar e certificado do ensino médio","conferido em 24/12/2026 · 2ª versão enviada, a que a comissão conferiu",OKS,1)}{d("Comprovante de residência","conferido em 24/12/2026",OKS)}<li><span>Certidão de nascimento ou casamento<small>facultativo</small></span>{FAC}<span></span></li></ul></section>
<section class="cartao-p"><h2>Requerimento de Matrícula <span class="selo-evolucao">exige decisão</span></h2><dl class="pares"><dt>Enviado em</dt><dd>24/12/2026, 07:39</dd><dt>Nascimento</dt><dd>20/05/1995 · Cariacica/ES</dd><dt>Filiação</dt><dd>Mãe Fictícia · Pai Fictício</dd><dt>Endereço</dt><dd>Rua Fictícia, 30, Centro, Vitória/ES</dd></dl><p><a href="#">Ver o Requerimento inteiro</a></p></section>
<div class="barra-de-exportar"><button type="button" class="botao">Baixar tudo de Bernardo</button><a href="#">Avisar a comissão de um impedimento</a><span class="selo-evolucao">exige decisão</span></div></div>
<div><div class="leitor-barra"><strong>Histórico escolar e certificado do ensino médio</strong><a href="#">Baixar</a></div><div class="leitor"><img alt="Primeira página do documento" src="data:image/png;base64,PDFIMG"></div></div></div>'''
P3=FX("A entrada do setor, com os mesmos dados.")+f'''<h1>Minhas atividades</h1><p class="sub">O que depende de você nos Editais em que foi designado.</p><h2 style="margin:1rem 0 .5rem">Requerem sua ação <span style="font-weight:400;color:var(--texto-fraco)">· 2 em 1 Edital · pela designação</span></h2>
<div class="linha-atividade p"><span class="sinal-conforme" style="font-size:.8125rem;font-weight:600">● Agora</span><span><a href="#"><strong>Exportar os documentos de 1 pessoa nova</strong></a><small><strong>Edital SIM77/2026</strong> · {INF} · já exportadas: 3 de 4</small></span><a class="botao" href="#">Exportar</a></div>
<div class="linha-atividade"><span class="sinal-pendente" style="font-size:.8125rem">● Agora</span><span><a href="#"><strong>Ver 1 pessoa que deixou de ser apta depois de exportada</strong></a><small><strong>Edital SIM77/2026</strong> · {INF} · desistência em 24/12/2026</small></span><a class="botao secundario" href="#">Ver</a></div>'''
ck=lambda n,m,c=1:f'<p class="opcao"><input type="checkbox" {"checked" if c else ""}> <label>{n} <span class="nenhuma">({m})</span></label></p>'
P4=FX("Uma tela, um motivo e um gesto, no lugar de dois formulários.")+f'''<h1>Documentos para a formalização</h1><p class="sub">Edital SIM77/2026 — Cursos técnicos subsequentes — ingresso 2027/1</p><p>Diga o que o setor recebe e quem recebe. <strong>4 pessoas aptas</strong> esperam por isso.</p>
<div class="passo-n"><b>1</b><h2>O que o setor recebe</h2></div><p><a class="acao" href="#">Marcar os pedidos na convocação, menos os de reserva</a></p><div class="definicao-da-formalizacao"><fieldset class="opcoes"><legend class="oculto">Documentos</legend>{ck("CPF","pedido na convocação")}{ck("Histórico escolar e certificado do ensino médio","pedido na convocação")}{ck("Comprovante de residência","pedido na convocação")}{ck("Certidão de nascimento ou casamento","pedido na convocação, facultativo")}{ck("Autodeclaração étnico-racial","pedido na convocação, só de quem concorre pela reserva",0)}{ck("Documento de identificação com foto","pedido na inscrição, sem conferência da comissão")}
<p class="opcao"><input type="checkbox" checked> <label>Requerimento de Matrícula <span class="nenhuma">(o que cada pessoa declarou)</span></label><span class="selo-evolucao">exige decisão</span></p></fieldset>
<div class="passo-n"><b>2</b><h2>Quem recebe</h2></div><p class="campo"><label>Pessoa do setor</label><select><option>Renata Registro Acadêmico</option></select></p><p class="campo"><label>Perfis</label><select><option>Todos os Perfis deste Edital</option></select></p><p><a href="#">Dividir entre mais de uma pessoa</a></p>
<div class="passo-n"><b>3</b><h2>Motivo</h2></div><p class="campo"><label>Vale para os documentos e para a pessoa <span class="opcional">(obrigatório; fica no histórico)</span></label><textarea rows="2">Matrícula dos cursos técnicos de 2027/1, a cargo do Registro Acadêmico.</textarea></p><p class="acoes"><button type="button" class="botao">Disponibilizar ao setor</button></p></div><p class="nota">Depois de gravar, cada parte pode ser mudada em separado. {HIST.format(0).replace("Histórico de exportações (0)","Histórico")}</p>'''
P5=FX("À esquerda, o pacote real baixado do GPS nesta auditoria. À direita, a proposta.")+'''<h1>O pacote por dentro</h1><div class="arvores"><div><h2>Hoje — arquivo real</h2><pre>formalizacao-SIM77-2026-20261224-0746.zip
├─ INS-2026-4RQ5DSMP Isadora Treinamento C77-09/
│   ├─ cpf.pdf
│   ├─ historico.pdf
│   ├─ identificacao.pdf
│   └─ residencia.pdf
├─ INS-2026-5M3K3T58 Heitor Treinamento C77-08/
├─ INS-2026-9RR5829H Bernardo Treinamento C77-02/
├─ INS-2026-MNBV2ZHS Alice Treinamento C77-01/
└─ manifesto.csv</pre><ul><li>As pastas ficam na ordem do protocolo, que é aleatório.</li><li>Os dois cursos vêm misturados.</li><li>Fora da pasta, <code>historico.pdf</code> não diz de quem é.</li><li>O Requerimento não vem.</li></ul></div><div><h2>Proposta</h2><pre>formalizacao-SIM77-2026-20261224-0746.zip
├─ Técnico em Informática para Internet — Noturno/
│   ├─ Alice Treinamento C77-01 (INS-2026-MNBV2ZHS)/
│   │   ├─ Alice Treinamento C77-01 - CPF.pdf
│   │   ├─ Alice Treinamento C77-01 - Histórico….pdf
│   │   └─ Alice Treinamento C77-01 - Requerim….pdf*
│   └─ Bernardo Treinamento C77-02 (INS-2026-9RR5829H)/
├─ Técnico em Logística — Vespertino/
│   ├─ Heitor Treinamento C77-08 (INS-2026-5M3K3T58)/
│   └─ Isadora Treinamento C77-09 (INS-2026-4RQ5DSMP)/
├─ Relação de pessoas e documentos.csv
└─ Conferência técnica.csv</pre><ul><li>Perfil, depois pessoa em ordem alfabética.</li><li>O arquivo se identifica sozinho.</li><li>A relação serve para trabalhar; o SHA-256 vai para um arquivo à parte.</li><li>* o Requerimento depende de decisão.</li></ul></div></div>'''.replace("2pessoas...","20261224-0746")
def inline(p):
    return p.evaluate("""()=>{let c='';for(const s of document.styleSheets){try{for(const r of s.cssRules)c+=r.cssText+'\\n'}catch(e){}}const d=document.documentElement.cloneNode(true);d.querySelectorAll('link[rel=stylesheet],script,style').forEach(e=>e.remove());const st=document.createElement('style');st.textContent=c;d.querySelector('head').append(st);return '<!DOCTYPE html>'+d.outerHTML}""")
def f(s):
    b=s.inst("Bia"); est=b.context.storage_state()
    pr=s.demo("treino.presidencia").context.storage_state()
    for n,html,st,u,sel in (("P1-primeira-entrega",P1,est,FORM,"Formalização"),("P1b-segunda-leva",P1b,est,FORM,"Formalização"),("P2-pessoa",P2,est,FORM,"Formalização"),("P3-atividades",P3,est,B+"/gestao/minhas-etapas","Minhas atividades"),("P4-entrega-ao-setor",P4,pr,ED.rstrip("/")+"/formalizacao","Processos"),("P5-pacote",P5,est,FORM,"")):
        for w,h in ((1280,800),(375,800)):
            if w==375 and n in("P5-pacote","P3-atividades"): continue
            c=s.br.new_context(viewport=dict(width=w,height=h),storage_state=st,locale="pt-BR",bypass_csp=True); p=c.new_page(); p.goto(u)
            for f_ in ("quadro-do-atendimento","convocacao-documentos","formalizacao"): p.add_style_tag(url=f"{B}/static/interface/telas/{f_}.css")
            p.add_style_tag(content=css+("@media(max-width:60rem){.duas,.arvores{grid-template-columns:1fr}.relacao .marca{float:left}.relacao .curso th{display:block}}"))
            p.evaluate("""h=>{document.querySelector('main').innerHTML=h;document.body.innerHTML=document.body.innerHTML.replaceAll('Bia Bolsas','Renata Registro Acadêmico').replaceAll('>BB<','>RR<')}""",html.replace("PDFIMG",R("pdf.png"))); p.wait_for_timeout(250)
            p.screenshot(path=str(OUT/f"{n}-{w}.png"),full_page=True); m=p.evaluate("[document.documentElement.scrollHeight,document.documentElement.scrollWidth-innerWidth]"); print(n,w,m)
            if w==1280: (OUT/f"{n}.html").write_text(inline(p))
            if n.startswith("P1-") and w==1280:
                p.evaluate("""()=>{const t=document.querySelector('.relacao tbody'),r=[...t.querySelectorAll('tr:not(.curso)')];for(let i=0;i<36;i++)t.append(r[i%4].cloneNode(true))}"""); print("  40 pessoas:",p.evaluate("document.documentElement.scrollHeight"))
            c.close()
rodar(f)
