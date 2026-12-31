// Protótipo da constituição e da abertura do Processo (auditoria de 30/12/2026, 2ª rodada).
// A portaria já existe, fora do GPS. Quem conduz a unidade cadastra o Processo, registra o ato,
// monta a equipe com as responsabilidades e entrega o primeiro Edital a quem vai elaborar.
const RESP = [["elaborador", "Elabora"], ["homologador", "Homologa"], ["publicador", "Publica"], ["julgador", "Julga recursos"]];
const EU = "Helena Prado";
const CONHECIDAS = {
  "joao.silva@exemplo.test": "João da Silva", "ana.costa@exemplo.test": "Ana Costa", "lia.moura@exemplo.test": "Lia Moura",
  "pedro.lima@exemplo.test": "Pedro Lima", "carlos.braga@exemplo.test": "Carlos Braga",
};
// Quem já pode, pelo papel na unidade: não precisa ser incluído.
const DA_UNIDADE = { publicador: ["Maria Souza"] };
const ATOS = [["a1", "Portaria nº 12/2027 — comissão de seleção de bolsistas", "já usada em 3 Processos"], ["a2", "Portaria nº 40/2027 — comissão de processos seletivos de ingresso", "já usada em 1 Processo"]];
const E = {
  passo: 1, erro: "",
  titulo: "Técnico em Informática — vagas remanescentes", codigo: "PS-2027-014",
  edital: { numero: "14", ano: "2027", titulo: "Vagas remanescentes 2027/2", email: "selecao.modelo@exemplo.test" },
  ato: { modo: "novo", numero: "Portaria nº 64/2027", data: "2027-03-10", quem: "Diretor-Geral do Campus Modelo", link: "", existente: "a1" },
  colado: "joao.silva@exemplo.test\nana.costa@exemplo.test\nlia.moura@exemplo.test\npedro.lima@exemplo.test\ncarlos.braga@exemplo.test\nrita.nova@exemplo.test",
  pessoas: [], fora: [], lida: false,
};
const app = $("#app");
const PASSOS = ["O Processo e o ato", "A equipe", "Conferir", "Pronto"];
const primeiro = (n) => esc(n.split(" ")[0]);
const textoDoAto = () => (E.ato.modo === "novo" ? `${E.ato.numero}, de ${E.ato.data.split("-").reverse().join("/")}, ${E.ato.quem}` : E.ato.modo === "existente" ? ATOS.find((a) => a[0] === E.ato.existente)[1] : "");

function pendencias() {
  const f = [];
  if (!E.pessoas.some((x) => x.com === "presidente")) f.push("Ninguém preside a comissão. Sem presidência, a gestão da unidade responde pela condução.");
  RESP.forEach(([k, nome]) => { if (!E.pessoas.some((x) => x.resp.includes(k)) && !(DA_UNIDADE[k] || []).length) f.push(`Ninguém ${nome.toLowerCase()} neste Processo.`); });
  return f;
}
const campo = (id, rotulo, valor, extra = "") => `<p class="campo"><label for="${id}">${rotulo}</label><input id="${id}" type="text" value="${esc(valor)}" ${extra}></p>`;

function passo1() {
  const a = E.ato;
  return `<form class="pt-form" data-form="p1"><h2>O Processo Seletivo</h2>
    ${campo("titulo", "Título", E.titulo)}${campo("codigo", "Código institucional", E.codigo)}
    <h2>O primeiro Edital</h2><p class="ajuda">O Processo nasce com o primeiro Edital, em rascunho, como hoje. O título se corrige durante a elaboração; o número, hoje, não. A proposta é permitir enquanto o Edital estiver em rascunho.</p>
    <div class="campos">${campo("enum", "Número", E.edital.numero)}${campo("eano", "Ano", E.edital.ano)}</div>${campo("etitulo", "Título do Edital", E.edital.titulo)}${campo("eemail", "E-mail de contato", E.edital.email)}
    <fieldset class="pt-onde"><legend>Ato que constitui a comissão</legend>
      <label><input type="radio" name="modo" value="novo" ${a.modo === "novo" ? "checked" : ""}> <span><strong>Registrar o ato</strong><br><span class="ajuda">A portaria, o memorando ou a ordem de serviço. O GPS guarda a referência, e não gere portarias.</span></span></label>
      ${a.modo === "novo" ? `<div class="campos">${campo("anum", "Identificação", a.numero)}<p class="campo"><label for="adata">Data</label><input id="adata" type="date" value="${a.data}"></p></div>${campo("aquem", "Quem assina", a.quem)}${campo("alink", "Endereço do documento (opcional)", a.link, 'placeholder="https://"')}` : ""}
      <label><input type="radio" name="modo" value="existente" ${a.modo === "existente" ? "checked" : ""}> <span><strong>Usar um ato já registrado nesta unidade</strong><br><span class="ajuda">Para a portaria que vale para vários Processos.</span></span></label>
      ${a.modo === "existente" ? `<p class="campo"><label for="aex">Ato</label><select id="aex">${ATOS.map((x) => `<option value="${x[0]}" ${a.existente === x[0] ? "selected" : ""}>${x[1]} (${x[2]})</option>`).join("")}</select></p>` : ""}
      <label><input type="radio" name="modo" value="nenhum" ${a.modo === "nenhum" ? "checked" : ""}> <span><strong>Sem ato por enquanto</strong><br><span class="ajuda">Pode ser registrado depois, na página da equipe. Escolher quem homologa, publica ou julga vai pedir um.</span></span></label>
    </fieldset>
    <p class="salvar"><button type="submit" class="botao">Continuar: a equipe</button></p></form>`;
}

function passo2() {
  const colunas = `<th scope="col">Pessoa</th><th scope="col">Comissão</th>${RESP.map(([k, nome]) => { const n = E.pessoas.filter((x) => x.resp.includes(k)).length + (DA_UNIDADE[k] || []).length; return `<th scope="col" class="equipe-etapa pt-col-resp"><span>${nome}</span><small class="${n ? "equipe-certo" : "equipe-falta"}"><span aria-hidden="true">${n ? "✓" : "!"}</span> ${n} ${n === 1 ? "pode" : "podem"}</small></th>`; }).join("")}`;
  const linhas = E.pessoas.map((x, i) => `<tr><th scope="row">${esc(x.n)}<small class="equipe-homonimo">${esc(x.email)}</small>${x.com === "presidente" ? ' <span class="situacao s-PRESIDENTE">Presidente</span>' : ""}</th>
    <td class="pt-com"><select data-i="${i}" data-tipo="com" aria-label="Participação de ${esc(x.n)} na comissão"><option value="" ${x.com ? "" : "selected"}>Não integra</option><option value="membro" ${x.com === "membro" ? "selected" : ""}>Membro</option><option value="presidente" ${x.com === "presidente" ? "selected" : ""}>Presidente</option></select></td>
    ${RESP.map(([k, nome]) => `<td class="marca"><label><input type="checkbox" data-i="${i}" data-tipo="resp" data-k="${k}" ${x.resp.includes(k) ? "checked" : ""} aria-label="${esc(x.n)}: ${nome.toLowerCase()}"></label></td>`).join("")}</tr>`).join("");
  const unidade = Object.entries(DA_UNIDADE).map(([k, nomes]) => `${RESP.find((r) => r[0] === k)[1]}: ${lista(nomes.map(esc))}`);
  const pend = pendencias();
  return `<h2>A equipe do ${esc(E.codigo)}</h2>
    <form class="pt-form" data-form="ler"><p class="campo"><label for="colado">Cole os e-mails da portaria, um por linha</label><textarea id="colado" rows="5">${esc(E.colado)}</textarea>
      <span class="ajuda">Entram só pessoas que já entraram no GPS com a conta institucional.</span></p><button type="submit" class="acao">Ler a lista</button></form>
    ${E.erro ? `<p class="erro" role="alert">${E.erro}</p>` : ""}
    ${E.lida ? `${E.fora.length ? `<div class="aviso" role="status"><p><strong>Ficou de fora:</strong></p><ul>${E.fora.map((f) => `<li>${esc(f)}: nunca entrou no GPS. Peça que entre uma vez com a conta institucional, e inclua depois, na página da equipe.</li>`).join("")}</ul></div>` : ""}
      <p class="ajuda">Marque quem preside e o que cada pessoa faz. Ninguém vem marcado para presidir. As Etapas aparecem quando o Edital for publicado.</p>
      <div class="equipe-moldura" tabindex="0" role="region" aria-label="Quem faz o quê"><table class="equipe-matriz pt-matriz2"><thead><tr>${colunas}</tr></thead><tbody>${linhas}</tbody></table></div>
      ${unidade.length ? `<p class="ajuda"><strong>Já podem, pelo papel na unidade, sem precisar entrar aqui:</strong> ${unidade.join("; ")}.</p>` : ""}
      ${pend.length ? `<ul class="equipe-prontidao">${pend.map((t) => `<li><span><span class="equipe-sinal" aria-hidden="true">!</span>${t}</span></li>`).join("")}</ul>` : ""}
      <p class="salvar"><button type="button" class="botao" data-acao="ir" data-v="3">Conferir</button> <a class="acao" href="#" data-acao="ir" data-v="1">Voltar</a></p>` : `<p class="salvar"><a class="acao" href="#" data-acao="ir" data-v="1">Voltar</a></p>`}`;
}

function frasesDe(x) {
  const f = [];
  if (x.com) f.push(x.com === "presidente" ? "preside a comissão" : "integra a comissão");
  RESP.forEach(([k, nome]) => { if (x.resp.includes(k)) f.push(nome.toLowerCase()); });
  return f.length ? lista(f) : "sem participação marcada: não entra";
}
function passo3() {
  const pend = pendencias(), ato = textoDoAto(), controle = E.pessoas.some((x) => ["homologador", "publicador", "julgador"].some((k) => x.resp.includes(k)));
  const semAto = controle && !ato;
  return `<h2>Confira antes de criar</h2>
    <section class="consequencias"><dl class="dados-do-ato pt-conf"><dt>Processo</dt><dd><strong>${esc(E.codigo)}</strong> — ${esc(E.titulo)}</dd>
      <dt>Primeiro Edital</dt><dd>${esc(E.edital.numero)}/${esc(E.edital.ano)}, em rascunho</dd><dt>Ato</dt><dd>${ato ? esc(ato) : "Nenhum registrado"}</dd>
      ${E.pessoas.filter((x) => x.com || x.resp.length).map((x) => `<dt>${esc(x.n)}<span class="detalhe-da-pessoa">${esc(x.email)}</span></dt><dd>${frasesDe(x)}</dd>`).join("")}</dl></section>
    ${semAto ? '<p class="erro" role="alert"><strong>Falta o ato.</strong> Escolher quem homologa, publica ou julga pede a portaria ou o ato que designa. Volte ao primeiro passo e registre.</p>' : ""}
    ${pend.length ? `<div class="aviso" role="status"><p><strong>Vai ficar faltando, e pode ser resolvido depois:</strong></p><ul>${pend.map((t) => `<li>${t}</li>`).join("")}</ul></div>` : ""}
    <section class="consequencias"><h3>Consequência</h3><ul><li>O Processo, o Edital em rascunho e a equipe são gravados juntos: ou tudo, ou nada.</li>
      <li>Cada pessoa entra no GPS vendo só este Processo, e perde o que é só dele quando ele terminar.</li><li>Quem já tem papel na unidade continua podendo agir aqui, sem ser incluído.</li></ul></section>
    <p class="salvar">${semAto ? "" : '<button type="button" class="botao" data-acao="criar">Criar o Processo e gravar a equipe</button> '}<a class="acao" href="#" data-acao="ir" data-v="2">Voltar e corrigir</a></p>`;
}

function passo4() {
  const cartao = (x) => {
    let grupo = "Nada a fazer agora", linha1 = "Vê o Processo e a equipe.";
    if (x.resp.includes("elaborador")) { grupo = "Requerem sua ação"; linha1 = `<strong>Elaborar o Edital ${esc(E.edital.numero)}/${esc(E.edital.ano)}</strong> <span class="pt-marca responsavel">designada a você neste Processo</span>`; }
    else if (x.resp.includes("homologador")) linha1 = "A homologação aparece quando o Edital for enviado para revisão.";
    else if (x.resp.includes("julgador")) linha1 = "Os recursos aparecem quando forem interpostos.";
    else if (x.com) linha1 = "As Etapas em que vai avaliar chegam depois da publicação do Edital.";
    return `<div class="pt-cartao"><h3>${esc(x.n)}</h3><p class="ajuda">${grupo}</p><p>${linha1}</p><p class="pt-tambem">${frasesDe(x)}</p></div>`;
  };
  return `<div class="sucesso" role="status"><p>Processo ${esc(E.codigo)} criado, com o Edital ${esc(E.edital.numero)}/${esc(E.edital.ano)} em rascunho e ${E.pessoas.filter((x) => x.com || x.resp.length).length} pessoas na equipe.</p></div>
    <h2>O que cada pessoa encontra ao entrar</h2><div class="pt-atividades">${E.pessoas.filter((x) => x.com || x.resp.length).map(cartao).join("")}</div>
    <section class="quem-atua"><h2>Depois</h2><ul class="pt-lista-simples">
      <li><strong>A composição mudou?</strong> A página da equipe recebe a mudança e o ato novo. A história guarda os dois: ${esc(textoDoAto() || "o ato da constituição")} e a portaria que substituiu o membro.</li>
      <li><strong>O Processo terminou?</strong> O que é só dele deixa de valer, sem ninguém retirar. A exceção é quem julga: enquanto houver recurso sem decisão, continua julgando.</li>
      <li><strong>O mesmo ato vale para outro Processo?</strong> Ao criar o próximo, escolha "usar um ato já registrado".</li></ul></section>
    <p><a class="acao" href="#" data-acao="ir" data-v="1">Recomeçar</a></p>`;
}

function pagina() {
  trilha([["Processos Seletivos"], ["Novo Processo"]]);
  const jornada = [["A direção constitui a comissão, por portaria", "fora do GPS"], ["Quem conduz a unidade cadastra o Processo, com o primeiro Edital em rascunho", "passo 1"], ["Registra o ato, se houver", "passo 1"], ["Monta a equipe", "passo 2"], ["Diz quem elabora, homologa, publica e julga", "passo 2"],
    ["Quem elabora redige o Edital; outra pessoa homologa; publica-se", "já existe"], ["Com o Edital publicado, as Etapas aparecem e a presidência designa quem avalia", "já existe, na Equipe"], ["O Processo é encerrado, e o que era só dele deixa de valer", "já existe para a comissão"]];
  return `<h1>Novo Processo Seletivo</h1><p class="sub">Campus Modelo (unidade fictícia)</p>
    <ol class="pt-passos">${PASSOS.map((t, i) => `<li ${i + 1 === E.passo ? 'aria-current="step"' : ""} class="${i + 1 < E.passo ? "feito" : ""}">${t}</li>`).join("")}</ol>
    <details class="papeis-concediveis"><summary>A jornada inteira, e onde cada parte acontece</summary><ol class="pt-jornada">${jornada.map((j) => `<li>${j[0]} <span class="pt-marca">${j[1]}</span></li>`).join("")}</ol></details>
    ${[passo1, passo2, passo3, passo4][E.passo - 1]()}`;
}
function desenhar(foco) {
  app.innerHTML = pagina();
  const alvo = foco && $(foco);
  if (alvo) alvo.focus({ preventScroll: true }); else window.scrollTo(0, 0);
}
const LIGA = { titulo: (v) => (E.titulo = v), codigo: (v) => (E.codigo = v), enum: (v) => (E.edital.numero = v), eano: (v) => (E.edital.ano = v), etitulo: (v) => (E.edital.titulo = v), eemail: (v) => (E.edital.email = v),
  anum: (v) => (E.ato.numero = v), adata: (v) => (E.ato.data = v), aquem: (v) => (E.ato.quem = v), alink: (v) => (E.ato.link = v), colado: (v) => (E.colado = v) };
document.addEventListener("input", (e) => { if (LIGA[e.target.id]) LIGA[e.target.id](e.target.value); });
document.addEventListener("change", (e) => {
  const t = e.target;
  if (t.name === "modo") { E.ato.modo = t.value; return desenhar("input[name=modo]:checked"); }
  if (t.id === "aex") { E.ato.existente = t.value; return; }
  if (t.dataset.i === undefined) return;
  const x = E.pessoas[+t.dataset.i];
  if (t.dataset.tipo === "com") { if (t.value === "presidente") E.pessoas.forEach((y) => { if (y !== x && y.com === "presidente") y.com = "membro"; }); x.com = t.value; }
  else { const k = t.dataset.k; t.checked ? x.resp.push(k) : x.resp.splice(x.resp.indexOf(k), 1); }
  desenhar(`[data-i="${t.dataset.i}"][data-tipo="${t.dataset.tipo}"]${t.dataset.k ? `[data-k="${t.dataset.k}"]` : ""}`);
});
document.addEventListener("submit", (e) => {
  const f = e.target.dataset.form; E.erro = "";
  if (f === "p1") { if (!E.titulo.trim() || !E.codigo.trim()) return; E.passo = 2; return desenhar(); }
  if (f === "ler") {
    const emails = [...new Set(E.colado.split(/[\s,;]+/).map((x) => x.trim().toLowerCase()).filter(Boolean))];
    E.fora = emails.filter((m) => !CONHECIDAS[m]);
    const antes = E.pessoas;
    E.pessoas = emails.filter((m) => CONHECIDAS[m]).map((m) => antes.find((x) => x.email === m) || { n: CONHECIDAS[m], email: m, com: "membro", resp: [] });
    E.lida = true; return desenhar(".equipe-moldura");
  }
});
document.addEventListener("click", (e) => {
  const a = e.target.closest("[data-acao]");
  if (!a) return;
  e.preventDefault();
  if (a.dataset.acao === "ir") { E.passo = +a.dataset.v; E.erro = ""; return desenhar(); }
  if (a.dataset.acao === "criar") { E.passo = 4; return desenhar(); }
});
identificar(EU, "Gestor", "Processos Seletivos");
$(".unidade-ativa strong").textContent = "Campus Modelo (unidade fictícia)";
desenhar();
