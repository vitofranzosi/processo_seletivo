import { spawn } from "node:child_process"; import fs from "node:fs";
// Roda a inscrição inteira no Firefox instalado, com perfil temporário (WebDriver BiDi, sem baixar nada).
// `PASTA=<pasta> node percorrer_no_firefox.mjs`, com `servidor_descartavel.py` no ar na mesma pasta e um
// PDF fictício em `<pasta>/ffexemplo.pdf`. Dados fictícios.
const S=process.env.PASTA, URL0=fs.readFileSync(S+"/servidor.txt","utf8").trim();
fs.mkdirSync(S+"/ffperfil",{recursive:true});
const ff=spawn("/Applications/Firefox.app/Contents/MacOS/firefox",["--headless","--no-remote","--profile",S+"/ffperfil","--remote-debugging-port=9333"],{stdio:"ignore"});
const esperar=ms=>new Promise(r=>setTimeout(r,ms));
let ws; for(let i=0;i<40;i++){ try{ ws=new WebSocket("ws://127.0.0.1:9333/session"); await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j}); break;}catch{ await esperar(500)} }
let n=0; const p=new Map(); ws.onmessage=e=>{const m=JSON.parse(e.data); if(m.id&&p.has(m.id)){const [r,j]=p.get(m.id);p.delete(m.id); m.type==="error"?j(new Error(m.error+": "+m.message)):r(m.result)} else if(m.method==="log.entryAdded"&&m.params.level==="error") console.log("CONSOLE",m.params.text.slice(0,160)) };
const c=(method,params={})=>new Promise((r,j)=>{const id=++n;p.set(id,[r,j]);ws.send(JSON.stringify({id,method,params}))});
let ctx; const js=async(x)=>{const r=await c("script.evaluate",{expression:`(async()=>{${x}})()`,target:{context:ctx},awaitPromise:true,resultOwnership:"none",userActivation:true}); if(r.type==="exception") throw new Error(r.exceptionDetails.text); return r.result.value};
const no=async sel=>{const r=await c("script.evaluate",{expression:`document.querySelector(${JSON.stringify(sel)})`,target:{context:ctx},awaitPromise:false,resultOwnership:"root"}); return {sharedId:r.result.sharedId}};
const ate=async(x,t=15000)=>{const f=Date.now()+t; while(Date.now()<f){ try{ if(await js("return "+x)) return true}catch{} await esperar(150)} throw new Error("não aconteceu: "+x)};
const tocar=async sel=>{await js(`document.querySelector(${JSON.stringify(sel)}).scrollIntoView({block:'center'})`); await esperar(150); await c("input.performActions",{context:ctx,actions:[{type:"pointer",id:"m",actions:[{type:"pointerMove",x:0,y:0,origin:{type:"element",element:await no(sel)}},{type:"pointerDown",button:0},{type:"pointerUp",button:0}]}]})};
const teclar=async t=>c("input.performActions",{context:ctx,actions:[{type:"key",id:"k",actions:[...t].flatMap(k=>[{type:"keyDown",value:k},{type:"keyUp",value:k}])}]});
const foto=async nome=>{const r=await c("browsingContext.captureScreenshot",{context:ctx});fs.writeFileSync(`${S}/ffcap/${nome}.png`,Buffer.from(r.data,"base64"))};
const ok=(x,d="")=>console.log("OK",x,d);
fs.mkdirSync(S+"/ffcap",{recursive:true});
try{
 await c("session.new",{capabilities:{}}); await c("session.subscribe",{events:["log.entryAdded"]});
 ctx=(await c("browsingContext.create",{type:"tab"})).context; await c("browsingContext.setViewport",{context:ctx,viewport:{width:375,height:812}});
 await c("browsingContext.navigate",{context:ctx,url:URL0,wait:"complete"});
 ok("navegador",await js("return navigator.userAgent")); ok("seleção, sobra de lado",await js("return document.documentElement.scrollWidth-innerWidth"));
 await tocar(".perfil button"); await ate("document.querySelector('#email')"); await teclar("joana@exemplo.test"); await tocar("form:has(#email) button"); await ate("document.querySelector('#codigo')");
 await esperar(900); const cod=[...fs.readFileSync(S+"/mensagens.txt","utf8").matchAll(/^ +(\d{6})/gm)].pop()[1];
 await teclar(cod); await tocar("form:has(#codigo) button"); await ate("document.querySelector('#nome')"); ok("código e entrada");
 await tocar("#nome"); await teclar("Joana Ficticia Lima"); await tocar("#cpf"); await teclar("10020093080"); await tocar("#data_nascimento"); await teclar("07031998"); ok("máscaras",await js("return document.querySelector('#cpf').value+' '+document.querySelector('#data_nascimento').value"));
 await tocar("form:has(#nome) button.principal"); await ate("document.querySelector('#telefone')");
 // falta tudo: o botão leva ao primeiro campo
 await tocar(".barra-de-acao button"); await esperar(400); ok("faltando: foco em",await js("return document.activeElement.name+' visível='+(()=>{const r=document.activeElement.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()"));
 await teclar("27988887777"); await tocar("input[name^=fato-]:not([type=hidden])"); await teclar("30"); await js("document.activeElement.blur()");
 await ate("[...document.querySelectorAll('.estado-do-campo')].filter(e=>e.textContent==='Guardado.').length===2"); ok("gravado ao sair do campo");
 await tocar(".barra-de-acao button"); await esperar(400); ok("faltando só a concorrência: foco em",await js("return document.activeElement.name+' visível='+(()=>{const r=document.activeElement.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()")); await foto("falta-concorrencia");
 await c("browsingContext.reload",{context:ctx,wait:"complete"}); ok("depois de recarregar",await js("return document.querySelector('#telefone').value+' / '+document.querySelector('input[name^=fato-]:not([type=hidden])').value"));
 await tocar("input[name=modalidade]"); await esperar(1500); await ate("document.querySelector('input[name=modalidade]:checked')"); ok("concorrência guardada",await js("return document.querySelector('#escolha-guardada').textContent.trim()"));
 for(let i=0;i<2;i++){ const f=S+"/ffarq.pdf"; fs.copyFileSync(S+"/ffexemplo.pdf",f); await c("input.setFiles",{context:ctx,element:await no("#documentos form[data-envio]:not(details form) input[type=file]"),files:[f]}); await ate(`document.querySelectorAll('#documentos .requisito .arquivo').length>=${i+1}`);} ok("dois arquivos anexados",await js("return document.querySelector('.contagem').textContent.replace(/\\s+/g,' ').trim()"));
 await tocar(".barra-de-acao button"); await ate("document.querySelector('#veracidade')"); ok("revisão sem campo",await js("return document.querySelectorAll('input[type=text],input[type=number],input[type=date]').length")); await tocar("#veracidade"); await tocar("#ciencia"); await tocar("form[data-uma-vez] button.principal"); await ate("document.querySelector('.envio-concluido')");
 ok("conclusão",await js("const b=document.querySelectorAll('.acoes-da-tela a')[1].getBoundingClientRect().bottom;return document.querySelector('h1').textContent.trim()+' | 2º botão termina em '+Math.round(b)+' de '+innerHeight+' | recolhido='+!document.querySelector('.comprovante-completo').open+' | lado='+(document.documentElement.scrollWidth-innerWidth)")); await foto("conclusao");
 const pr=await c("browsingContext.print",{context:ctx}); fs.writeFileSync(S+"/ffcap/impressao.pdf",Buffer.from(pr.data,"base64")); ok("impresso"); await esperar(300); ok("depois de imprimir, recolhido",await js("return !document.querySelector('.comprovante-completo').open"));
 await c("browsingContext.setViewport",{context:ctx,viewport:{width:190,height:430}}); await esperar(300); ok("a 190 px, sobra",await js("return document.documentElement.scrollWidth-innerWidth"));
}catch(e){console.log("FALHOU",e.message); try{await foto("falha"); console.log(await js("return location.pathname+' '+document.querySelector('main').innerText.slice(0,600)"))}catch{}}
ff.kill(); process.exit(0);
