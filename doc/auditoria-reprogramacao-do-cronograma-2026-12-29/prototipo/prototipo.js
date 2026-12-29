const HOJE="2026-12-29",DIA=864e5,SEM=["domingo","segunda","terça","quarta","quinta","sexta","sábado"];
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const n=d=>Date.parse(d+"T00:00:00Z")/DIA,iso=x=>new Date(x*DIA).toISOString().slice(0,10),ds=d=>SEM[new Date(d+"T00:00:00Z").getUTCDay()];
const br=d=>d.split("-").reverse().join("/"),esc=t=>t.replace(/&/g,"&amp;").replace(/</g,"&lt;");
let caso,atual,novas,gravado;
const insc=()=>atual.find(e=>e.insc);
// A abertura das inscrições muito longe do Evento anterior ou posterior no próprio original.
function foraDeOrdem(i){return i>0&&n(atual[i].ini)<n(atual[i-1].ini)-31}
function abrir(id){caso=CASOS[id];atual=caso.eventos.map(e=>({...e}));novas=null;gravado=null;
  $$("[data-edital]").forEach(x=>x.textContent=caso.edital);$$("[data-numero]").forEach(x=>x.textContent=caso.edital.split(" — ")[0]);
  $$("[data-titulo]").forEach(x=>x.textContent=caso.edital.split(" — ")[1]);$("[data-arquivo]").textContent=caso.arquivo;$("[data-origem]").textContent=caso.origem;
  $("[data-resumo-das-datas]").innerHTML=caso.resumo;$("#ancora").value="";$("#resultado").hidden=true;$("#textos").innerHTML=caso.textos;prepararCampo()}
function prepararCampo(){const a=insc();$("#ajuda-ancora").textContent=`Hoje está em ${br(a.ini)} (${ds(a.ini)}). Todas as datas andam o mesmo número de dias; horas e intervalos não mudam. Escolha ${/o$/.test(ds(a.ini))?"um":"uma"} ${ds(a.ini)} para manter os dias da semana.`;
  const i=atual.indexOf(a),s=$("#suspeita");s.hidden=!foraDeOrdem(i);
  if(!s.hidden)s.innerHTML=`<strong>Confira esta data antes.</strong> No documento, as inscrições abrem em ${br(a.ini)} e o Edital sai em ${br(atual[0].ini)}, ${n(atual[0].ini)-n(a.ini)} dias depois. Se foi erro de digitação, corrija: <input type="date" id="corrigir" value="${atual[0].ini}" aria-label="Data correta da abertura no documento"> <button type="button" class="botao secundario" id="corrigir-agora">Corrigir a data de origem</button>`;
  const b=$("#corrigir-agora");if(b)b.onclick=()=>{a.ini=$("#corrigir").value;prepararCampo();$("#resultado").hidden=true}}
function calcular(){const d=n($("#ancora").value)-n(insc().ini);novas=atual.map(e=>({...e,ini:iso(n(e.ini)+d),fim:e.fim?iso(n(e.fim)+d):null,mex:false}));novas.dias=d;desenhar();$("#resultado").hidden=false}
function marcas(e,i){const m=[];if(e.ini<HOJE)m.push("antes de hoje");for(const[q,v]of[["começa",e.ini],["termina",e.fim]])if(v&&[0,6].includes(new Date(v+"T00:00Z").getUTCDay()))m.push(`${q} no ${ds(v)}`);
  if(e.fim&&e.fim<e.ini)m.push("termina antes de começar");if(i&&n(e.ini)<n(novas[i-1].ini)-31)m.push("muito antes do Evento anterior");if(e.ini.slice(0,4)!=="2027")m.push("fora de 2027");return m}
function desenhar(){const t=$(".comparacao tbody");t.innerHTML=novas.map((e,i)=>{const o=atual[i],c=(k,h,r)=>`<p class="nova-data"><input type="date" data-i="${i}" data-k="${k}" value="${e[k]}" aria-label="${r} de ${esc(e.d)}"${e.mex?' class="mudada"':""}><span>${ds(e[k])}, ${h}</span></p>`;
  return `<tr><th scope="row">${esc(e.d)}</th><td data-r="Data atual">${br(o.ini)} (${ds(o.ini)})${o.fim?` até ${br(o.fim)} (${ds(o.fim)})`:""}</td><td class="nova">${c("ini",e.hi,"Novo início")}${e.fim?c("fim",e.hf,"Novo término"):""}</td><td>${marcas(e,i).map(m=>`<span class="marca-da-data">${m}</span>`).join("")}${e.mex?'<span class="marca-da-data" style="border-color:var(--azul)">mudada por você</span>':""}</td></tr>`}).join("");
  t.querySelectorAll("input").forEach(x=>x.onchange=()=>{const e=novas[x.dataset.i];if(x.value){e[x.dataset.k]=x.value;e.mex=true}desenhar()});
  const q=novas.filter((e,i)=>marcas(e,i).length).length,d=Math.abs(novas.dias),s=$("#sintese");
  s.className="situacao-da-importacao "+(q?"s-decisoes":"s-pronto");
  s.innerHTML=`<strong>${novas.length} Eventos andam ${d} dias ${novas.dias<0?"para trás":"para a frente"}${d%7===0?`, ${d/7} semanas exatas: os dias da semana se mantêm`:": os dias da semana mudam"}.</strong> ${q?`${q} ${q>1?"pedem":"pede"} conferência.`:"Nenhum cai em sábado, domingo ou antes de hoje."}`}
function olhada(){$("#contagem").textContent=`${atual.length} eventos`;$("#olhada").innerHTML=atual.map(e=>`<tr><td>${esc(e.d)}</td><td>${br(e.ini)} ${e.hi}</td><td>${e.fim?br(e.fim)+" "+e.hf:""}</td></tr>`).join("");
  const v=atual.filter(e=>(e.fim||e.ini)<HOJE).length;
  $("#recado").innerHTML=gravado?`<p class="reprogramado" role="status"><strong>Cronograma reprogramado.</strong> As inscrições abrem em ${br(insc().ini)}. Todas as datas continuam editáveis nos cartões abaixo.</p>`:v?`<p class="aviso" role="status">${v} de ${atual.length} Eventos têm data que já passou. Se este Edital é uma nova edição, <a href="#reprogramar">reprograme o Cronograma</a> de uma vez.</p>`:""}
function tela(){const h=location.hash.slice(1)||"importar",alvo=h==="importar"&&!caso.arquivo?"cronograma":h;$$("[data-tela]").forEach(x=>x.hidden=x.dataset.tela!==alvo);
  $$(".passos-do-prototipo a").forEach(a=>{a.toggleAttribute("aria-current",a.hash==="#"+alvo);a.hidden=a.hash==="#importar"&&!caso.arquivo});if(alvo==="cronograma")olhada();if(alvo==="reprogramar")prepararCampo();scrollTo(0,0)}
$("#calcular").onsubmit=e=>{e.preventDefault();calcular()};
$("#gravar").onclick=()=>{atual=novas.map(e=>({...e}));gravado=true;$("#resultado").hidden=true;$("#ancora").value="";location.hash="cronograma"};
$$("[name=datas]").forEach(r=>r.onchange=()=>$("#importar-agora").textContent=$("#d-rep").checked?"Importar e reprogramar as datas":"Importar para o rascunho");
$("#importar-agora").onclick=()=>location.hash=$("#d-rep").checked?"reprogramar":"cronograma";
$("#caso").onchange=e=>{abrir(e.target.value);location.hash=caso.arquivo?"importar":"cronograma";tela()};
onhashchange=tela;abrir("154");tela();
