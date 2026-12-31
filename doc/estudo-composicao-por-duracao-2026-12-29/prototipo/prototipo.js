const DIA=864e5,SEM=["domingo","segunda","terça","quarta","quinta","sexta","sábado"],$=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const n=d=>Date.parse(d+"T00:00:00Z")/DIA,iso=x=>new Date(x*DIA).toISOString().slice(0,10),ds=d=>SEM[new Date(d+"T00:00:00Z").getUTCDay()],br=d=>d.split("-").reverse().join("/");
const esc=t=>String(t).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/"/g,"&quot;"),pl=(q,a,b)=>`${q} ${q===1?a:b}`;
/* ---- B: a regra inteira. Quem anda: o que começa a partir da ponta que mudou. ---- */
let cen,orig,ev,pilha;
function mudar(i,ponta,novo){const e=ev[i],velho=e[ponta],d=n(novo)-n(velho);if(!d)return;pilha.push(JSON.stringify(ev));
  const corte=n(velho),leva=$("#acompanha").checked,naLista=e.pos;
  if(ponta==="ini"&&e.fim)e.fim=iso(n(e.fim)+d);e[ponta]=novo;e.mexido=true;
  if(leva)ev.forEach((o,j)=>{if(j===i||o.fixa)return;const s=n(o.ini);
    const depois=ponta==="fim"?s>=corte:(s>corte||(s===corte&&o.pos>naLista));
    if(depois){o.ini=iso(s+d);if(o.fim)o.fim=iso(n(o.fim)+d)}});
  desenharB()}
function alertas(i){const e=ev[i],m=[];for(const[q,v]of[["começa",e.ini],["termina",e.fim]])if(v&&[0,6].includes(new Date(v+"T00:00Z").getUTCDay())&&v!==orig[i][q==="começa"?"ini":"fim"])m.push(`${q} no ${ds(v)}`);
  if(e.fim&&e.fim<e.ini)m.push("termina antes de começar");
  ev.forEach((o,j)=>{if(j===i)return;const eAntes=n(orig[i].fim||orig[i].ini),oAntes=n(orig[j].ini);
    if(o.fixa&&eAntes<=oAntes&&n(e.fim||e.ini)>n(o.ini))m.push(`passa de «${o.d}», que tem data fixa`)});return m}
function desenharB(){const mud=ev.filter((e,i)=>e.ini!==orig[i].ini||e.fim!==orig[i].fim).length,al=ev.filter((e,i)=>alertas(i).length).length,ult=ev.reduce((a,e)=>Math.max(a,n(e.fim||e.ini)),0),ulo=orig.reduce((a,e)=>Math.max(a,n(e.fim||e.ini)),0);
  $("#sintese").className="situacao-da-importacao "+(al?"s-decisoes":mud?"s-pronto":"");
  $("#sintese").innerHTML=mud?`<p><strong>${pl(mud,"Evento muda","Eventos mudam")} de data, com ${pl(pilha.length,"mudança sua","mudanças suas")}.</strong> O processo termina em ${br(iso(ult))}${ult===ulo?", como antes":`, ${pl(Math.abs(ult-ulo),"dia","dias")} ${ult>ulo?"depois":"antes"}`}. ${al?`${pl(al,"Evento pede","Eventos pedem")} conferência.`:""}</p>`:"<p>Nada mudou ainda.</p>";
  $("#tb").innerHTML=ev.map((e,i)=>{const o=orig[i],mov=e.ini!==o.ini||e.fim!==o.fim;let v="";
    if(i){const fimAnt=Math.max(...ev.slice(0,i).filter(x=>n(x.fim||x.ini)<=n(e.ini)).map(x=>n(x.fim||x.ini)));if(isFinite(fimAnt)&&n(e.ini)-fimAnt>1)v=`<span class="vao">${pl(n(e.ini)-fimAnt-1,"dia livre","dias livres")} antes, sem Evento</span>`}
    return `<tr class="${e.mexido?"mexido":mov?"levado":""}"><th scope="row">${esc(e.d)}${v}<label class="fixa"><input type="checkbox" data-f="${i}"${e.fixa?" checked":""}> Data fixa</label></th>
    <td data-r="Início"><input type="date" value="${e.ini}" data-i="${i}" data-p="ini" aria-label="Início de ${esc(e.d)}"><span class="dia">${ds(e.ini)}</span></td>
    <td data-r="Término">${e.fim?`<input type="date" value="${e.fim}" data-i="${i}" data-p="fim" aria-label="Término de ${esc(e.d)}"><span class="dia">${ds(e.fim)}</span>`:"—"}</td>
    <td data-r="Dura">${e.fim?`<input type="number" min="1" max="365" value="${n(e.fim)-n(e.ini)+1}" data-dur="${i}" aria-label="Quantos dias dura ${esc(e.d)}"> dias`:"1 dia"}</td>
    <td>${mov?`<span class="antes-era">era ${br(o.ini)}${o.fim?` a ${br(o.fim)}`:""}</span><br>`:""}${alertas(i).map(m=>`<span class="marca-da-data">${esc(m)}</span>`).join("")}</td></tr>`}).join("");
  $$("#tb [data-p]").forEach(x=>x.onchange=()=>x.value&&mudar(+x.dataset.i,x.dataset.p,x.value));
  $$("#tb [data-dur]").forEach(x=>x.onchange=()=>{const e=ev[x.dataset.dur];if(+x.value>0)mudar(+x.dataset.dur,"fim",iso(n(e.ini)+ +x.value-1))});
  $$("#tb [data-f]").forEach(x=>x.onchange=()=>{ev[x.dataset.f].fixa=x.checked;desenharB()});$("#desfazer").disabled=!pilha.length}
function abrirB(id){cen=CENARIOS[id];orig=cen.eventos.map((e,i)=>({...e,pos:i}));ev=orig.map(e=>({...e,fixa:(cen.fixos||[]).includes(e.pos)}));pilha=[];$("#historia").innerHTML=cen.historia;desenharB()}
$("#desfazer").onclick=()=>{ev=JSON.parse(pilha.pop());desenharB()};$("#gravar-b").onclick=()=>alert("No produto, isto gravaria o rascunho pela mesma tela da reprogramação.");
/* ---- A ---- */
let at=[["Inscrições",15,"depois",true],["Análise documental",5,"depois",false],["Resultado preliminar",1,"depois",true],["Recursos",2,"depois",true],["Análise dos recursos",3,"depois",false],["Resultado definitivo",1,"depois",true],["Matrícula",5,"depois",true]].map(([d,q,c,p])=>({d,q,c,p}));
function desenharA(){let prox=n($("#ini-a").value),ant=prox;$("#ta").innerHTML=at.map((a,i)=>{const s=a.c==="junto"&&i?ant:prox,f=s+a.q-1;ant=s;prox=Math.max(prox,f+1);
  return `<tr><th scope="row"><input type="text" value="${esc(a.d)}" data-i="${i}" data-k="d" aria-label="Nome da atividade"></th><td data-r="Dias"><input type="number" min="1" value="${a.q}" data-i="${i}" data-k="q" aria-label="Dias de ${esc(a.d)}"></td>
  <td data-r="Começa">${i?`<select data-i="${i}" data-k="c" aria-label="Quando começa ${esc(a.d)}"><option value="depois"${a.c==="depois"?" selected":""}>depois da anterior</option><option value="junto"${a.c==="junto"?" selected":""}>junto com a anterior</option></select>`:"no começo"}</td>
  <td data-r="Sai no Edital"><input type="checkbox" data-i="${i}" data-k="p" aria-label="${esc(a.d)} sai no Edital"${a.p?" checked":""}></td><td>${br(iso(s))} (${ds(iso(s))})${a.q>1?` a ${br(iso(f))} (${ds(iso(f))})`:""}</td></tr>`}).join("");
  $$("#ta [data-k]").forEach(x=>x.onchange=()=>{const a=at[x.dataset.i],k=x.dataset.k;a[k]=k==="p"?x.checked:k==="q"?Math.max(1,+x.value):x.value;desenharA()});
  $("#falta-a").innerHTML=`<li>São ${at.length} atividades digitadas uma a uma. O Edital 154/2025 tem 13 Eventos, e o 114/2026, 18.</li><li>As ligações com as Etapas, a marca do período de inscrições, as horas e os locais ainda seriam preenchidos depois.</li><li>Um modelo do GPS já traz tudo isso pronto, com durações de um Edital real.</li>`}
$("#ini-a").onchange=()=>$("#ini-a").value&&desenharA();$("#mais-a").onclick=()=>{at.push({d:"Nova atividade",q:1,c:"depois",p:true});desenharA()};
/* ---- C: cada Evento guarda de quem depende, o lado e a distância. ---- */
let dc;
function abrirC(){const e=CENARIOS.ept154.eventos;dc=e.map((x,i)=>{if(!i)return{...x,de:-1,lado:"ini",dist:0,q:1};let j=i-1;const fj=n(e[j].fim||e[j].ini);const l=n(x.ini)>=fj&&e[j].fim?"fim":"ini";return{...x,de:j,lado:l,dist:n(x.ini)-n(l==="fim"?e[j].fim:e[j].ini),q:x.fim?n(x.fim)-n(x.ini)+1:1}});desenharC()}
function desenharC(){const p=[];let erro="";const calc=(i,v)=>{if(p[i])return p[i];if(v.includes(i)){erro="Há um círculo: um Evento depende dele mesmo por meio de outros. Nenhuma data pode ser calculada.";return p[i]=[n(dc[i].ini),n(dc[i].ini)]}const a=dc[i];const b=a.de<0?null:calc(a.de,[...v,i]);const s=b?b[a.lado==="fim"?1:0]+a.dist:n(a.ini);return p[i]=[s,s+a.q-1]};dc.forEach((_,i)=>calc(i,[]));
  $("#custo-c").innerHTML=erro?`<strong>${erro}</strong>`:`Para 13 Eventos, são <strong>12 dependências com 3 respostas cada uma</strong>. O arquivo extraído do PDF não traz nenhuma: as daqui foram supostas pela ordem, e alguém teria de confirmar todas.`;
  $("#tc").innerHTML=dc.map((e,i)=>`<tr><th scope="row">${i+1}. ${esc(e.d)}</th><td data-r="Começa">${i?`<input type="number" value="${e.dist}" data-i="${i}" data-k="dist" aria-label="Distância em dias"> dias depois do <select data-i="${i}" data-k="lado" aria-label="Lado"><option value="ini"${e.lado==="ini"?" selected":""}>início</option><option value="fim"${e.lado==="fim"?" selected":""}>término</option></select>`:"data de partida"}</td>
  <td data-r="De">${i?`<select data-i="${i}" data-k="de" aria-label="De qual Evento depende">${dc.map((o,j)=>j===i?"":`<option value="${j}"${j===e.de?" selected":""}>${j+1}. ${esc(o.d.slice(0,40))}</option>`).join("")}</select>`:"—"}</td><td data-r="Dura"><input type="number" min="1" value="${e.q}" data-i="${i}" data-k="q" aria-label="Duração em dias"></td><td>${br(iso(p[i][0]))}${e.q>1?` a ${br(iso(p[i][1]))}`:""}</td></tr>`).join("");
  $$("#tc [data-k]").forEach(x=>x.onchange=()=>{dc[x.dataset.i][x.dataset.k]=x.dataset.k==="lado"?x.value:+x.value;desenharC()})}
function tela(){const h=["a","b","c"].includes(location.hash.slice(1))?location.hash.slice(1):"b";$$("[data-tela]").forEach(x=>x.hidden=x.dataset.tela!==h);$$(".passos-do-prototipo a").forEach(a=>a.toggleAttribute("aria-current",a.hash==="#"+h));scrollTo(0,0)}
$("#cenario").innerHTML=Object.entries(CENARIOS).map(([k,c])=>`<option value="${k}">${c.nome}</option>`).join("");$("#cenario").onchange=e=>abrirB(e.target.value);
onhashchange=tela;abrirB(Object.keys(CENARIOS)[0]);desenharA();abrirC();tela();
