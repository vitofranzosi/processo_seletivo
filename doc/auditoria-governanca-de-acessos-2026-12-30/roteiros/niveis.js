// Um catálogo de papéis e dois alcances: a unidade ou um Processo. A mesma tela concede nos dois.
const U = "Centro de Referência em Formação e em Educação a Distância";
const PROC = { p1: ["PS-2027-001", "Tutores a distância"], p2: ["PS-2027-002", "Especialização em Docência"] };
// [nome, o que permite, vale também num Processo?]
const PAPEL = {
  elaborador: ["Elaborador", "Redige Editais e Retificações e os envia para homologação, e escreve os comunicados do Edital.", 1],
  homologador: ["Homologador", "Confere e homologa Editais e Retificações antes da publicação.", 1],
  publicador: ["Publicador", "Publica Editais, Retificações, resultados e comunicados do Edital, e avisa os candidatos.", 1],
  julgador: ["Julgador de recursos", "Julga os recursos interpostos pelos candidatos.", 1],
  gestor: ["Gestor", "Conduz os Processos da unidade: abre e encerra, e constitui comissões.", 0],
  formalizacao: ["Formalização", "Consulta e exporta os documentos dos aptos, nos Editais em que foi designado.", 0],
  exportador: ["Exportador de matrículas", "Exporta o arquivo de matrículas dos convocados.", 0],
  apoio: ["Apoio ao atendimento", "Consulta o que o GPS registrou de quem pediu ajuda.", 0],
  auditor: ["Auditor", "Consulta a trilha de auditoria.", 0],
};
const GRUPOS = [["Edital e publicação", ["elaborador", "homologador", "publicador"]], ["Recursos", ["julgador"]], ["Condução dos Processos", ["gestor"]], ["Outros", ["formalizacao", "exportador", "apoio", "auditor"]]];
const PESSOAS = { dora: "Dora Almeida", helena: "Helena Prado", maria: "Maria Souza", joao: "João da Silva", pedro: "Pedro Lima", ana: "Ana Costa", carlos: "Carlos Braga", lia: "Lia Moura" };
const mail = (id) => PESSOAS[id].toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ (da |de )?/g, ".") + "@exemplo.test";
let V = [["maria", "elaborador", "u"], ["maria", "publicador", "u"], ["joao", "homologador", "u"], ["pedro", "julgador", "u"], ["helena", "gestor", "u"], ["ana", "elaborador", "p1"], ["carlos", "homologador", "p1"], ["carlos", "publicador", "p1"]];
const COMISSAO = { p1: [["lia", "Presidente"], ["ana", "Membro"]], p2: [["pedro", "Presidente"]] };
const ETAPAS = { p1: [["Análise documental", ["ana", "lia"]], ["Entrevista", ["lia"]]], p2: [["Prova escrita", ["pedro"]]] };
const E = { ator: "acessos", pag: "acessos", onde: "u", quem: "", marcados: new Set(), motivo: "", erro: "", feito: "", busca: false, volta: "acessos" };
const pode = () => E.ator === "acessos";
const nome = (id) => esc(PESSOAS[id]), prim = (id) => nome(id).split(" ")[0];
const tem = (id, onde) => V.filter((v) => v[0] === id && v[2] === onde).map((v) => v[1]);
const rot = (ps) => ps.map((p) => PAPEL[p][0]).join(", ");
const lugar = (o) => (o === "u" ? "Toda a unidade" : `${PROC[o][0]} — ${PROC[o][1]}`);
const link = (acao, texto, extra = "") => `<a href="#" data-acao="${acao}" ${extra}>${texto}</a>`;
const pessoaCel = (id) => `<strong>${link("ver", nome(id), `data-id="${id}"`)}</strong><span class="detalhe-da-pessoa">${mail(id)}</span>`;

// A tabela é a mesma na unidade e no Processo; no Processo, quem vem da unidade aparece com a origem.
function tabela(onde) {
  const linhas = [];
  Object.keys(PESSOAS).forEach((id) => {
    const aqui = tem(id, onde);
    if (aqui.length) linhas.push([id, aqui, onde]);
    const daU = onde === "u" ? [] : tem(id, "u").filter((p) => PAPEL[p][2]);
    if (daU.length) linhas.push([id, daU, "u"]);
  });
  linhas.sort((a, b) => (a[2] === "u") - (b[2] === "u"));
  return `<div class="tabela-rolavel"><table><thead><tr><th scope="col">Pessoa</th><th scope="col">Papéis</th>${onde === "u" ? "" : '<th scope="col">De onde vem</th>'}<th scope="col"><span class="oculto">Ações</span></th></tr></thead><tbody>
  ${linhas.map(([id, ps, o]) => `<tr><td>${pessoaCel(id)}</td><td>${rot(ps)}</td>${onde === "u" ? "" : `<td>${o === "u" ? '<span class="pt-marca">Unidade</span>' : '<span class="pt-marca responsavel">Só este Processo</span>'}</td>`}
    <td>${pode() && o === onde ? link("papeis", "Alterar", `class="acao" data-id="${id}" aria-label="Alterar os papéis de ${nome(id)}"`) : ""}</td></tr>`).join("")}</tbody></table></div>`;
}
const erro = () => (E.erro ? `<p class="erro" role="alert"><strong>Não foi possível continuar:</strong> ${E.erro}</p>` : "");
const feito = () => (E.feito ? `<p class="sucesso" role="status">${E.feito}</p>` : "");

function acessos() {
  trilha([["Acessos"]]);
  const abas = [["u", "Toda a unidade"], ...Object.entries(PROC).map(([k, v]) => [k, v[0]])];
  return `<h1>Acessos</h1><p class="sub">${U}</p>${feito()}
    <div class="equipe-barra"><nav class="equipe-segmentos" aria-label="Onde o papel vale">${abas.map(([k, t]) => `<a href="#" data-acao="onde" data-v="${k}" ${E.onde === k ? 'aria-current="true"' : ""}>${t}</a>`).join("")}</nav></div>
    <p>${E.onde === "u" ? "Estes papéis valem em <strong>todos os Processos</strong> da unidade, os de agora e os futuros." : `Papéis em <strong>${esc(lugar(E.onde))}</strong>. O que é só deste Processo vale em todos os Editais dele e termina com ele.`}</p>
    <p class="acoes-de-acesso">${link("buscar", E.onde === "u" ? "Conceder na unidade" : "Conceder só neste Processo", 'class="botao"')}</p>
    <section class="quem-atua">${tabela(E.onde)}</section>`;
}
function buscar() {
  trilha([["Acessos", "acessos"], ["Conceder"]]);
  return `<h1>Conceder acesso</h1><p class="sub">${esc(lugar(E.onde))}</p>
    <form class="busca-de-pessoa" data-form="buscar" role="search"><p class="campo"><label for="termo">Nome ou e-mail da pessoa</label><input id="termo" type="search" value="${E.busca ? esc(E.termo) : ""}"><span class="ajuda">Ao menos 3 letras. Experimente "lia", "ana" ou "maria".</span></p><button class="botao">Buscar</button></form>
    ${E.busca ? `<section class="resultado-da-busca"><h2>Resultado</h2><ul>${Object.keys(PESSOAS).filter((id) => id !== "dora" && PESSOAS[id].toLowerCase().includes(E.termo.toLowerCase())).map((id) => `<li><div class="achada"><p class="pessoa-encontrada"><strong>${nome(id)}</strong><span class="detalhe-da-pessoa">${mail(id)}</span></p>${link("papeis", "Escolher", `class="acao" data-id="${id}"`)}</div></li>`).join("") || "<li>Ninguém encontrado.</li>"}</ul></section>` : ""}
    <p>${link("voltar", "Voltar", 'class="acao"')}</p>`;
}
function papeis() {
  const id = E.quem, daU = E.onde === "u" ? [] : tem(id, "u"), ja = tem(id, E.onde);
  trilha([["Acessos", "acessos"], [`Papéis de ${PESSOAS[id]}`]]);
  const linha = (p) => {
    if (E.onde !== "u" && !PAPEL[p][2]) return "";
    if (daU.includes(p)) return `<div class="papel-da-pessoa"><span aria-hidden="true">✓</span><label>${PAPEL[p][0]} <span class="ja-tem">já pode, pela unidade</span></label><p>Não precisa conceder aqui.</p></div>`;
    return `<div class="papel-da-pessoa"><input type="checkbox" id="c-${p}" data-p="${p}" ${E.marcados.has(p) ? "checked" : ""}><label for="c-${p}">${PAPEL[p][0]}${ja.includes(p) ? ' <span class="ja-tem">já tem</span>' : ""}</label><p>${PAPEL[p][1]}</p></div>`;
  };
  return `<h1>Papéis de ${nome(id)}</h1><p class="sub">${mail(id)}</p>${erro()}
    <p class="aviso"><strong>Onde vale:</strong> ${E.onde === "u" ? "em <strong>todos os Processos</strong> da unidade, os de agora e os futuros." : `<strong>só em ${esc(lugar(E.onde))}</strong>, em todos os Editais dele. ${prim(id)} não passa a ver os outros Processos.`}</p>
    <form data-form="conferir">${GRUPOS.map(([t, ps]) => { const l = ps.map(linha).join(""); return l ? `<fieldset class="grupo-de-papeis"><legend>${t}</legend>${l}</fieldset>` : ""; }).join("")}
    ${E.onde === "u" ? "" : '<p class="ajuda">Gestor, Formalização, Apoio e os demais papéis só se concedem na unidade.</p>'}
    <p class="salvar"><button class="botao">Conferir alterações</button> ${link("voltar", "Cancelar", 'class="acao"')}</p></form>`;
}
const dif = () => { const ja = tem(E.quem, E.onde); return { entra: [...E.marcados].filter((p) => !ja.includes(p)), sai: ja.filter((p) => !E.marcados.has(p)), fica: ja.filter((p) => E.marcados.has(p)) }; };
function conferir() {
  const id = E.quem, d = dif(), n = d.entra.length + d.sai.length;
  trilha([["Acessos", "acessos"], ["Conferir"]]);
  const outros = ["u", ...Object.keys(PROC)].filter((o) => o !== E.onde && tem(id, o).length).map((o) => `${rot(tem(id, o))} (${o === "u" ? "na unidade" : `só no ${PROC[o][0]}`})`);
  const com = Object.entries(COMISSAO).flatMap(([o, l]) => l.filter((x) => x[0] === id).map((x) => `${x[1].toLowerCase()} da comissão do ${PROC[o][0]}`));
  return `<h1>Confira antes de gravar</h1>${erro()}<section class="consequencias"><h2>O que muda</h2><dl class="dados-do-ato"><dt>Pessoa</dt><dd><strong>${nome(id)}</strong></dd><dt>Onde vale</dt><dd><strong>${esc(lugar(E.onde))}</strong></dd>
    ${d.entra.length ? `<dt>Passa a ter</dt><dd>${rot(d.entra)}</dd>` : ""}${d.sai.length ? `<dt>Deixa de ter</dt><dd>${rot(d.sai)}</dd>` : ""}<dt>Continua com</dt><dd>${[d.fica.length ? rot(d.fica) : "", ...outros, ...com].filter(Boolean).join("; ") || "Nada além disso"}</dd></dl></section>
    <section class="consequencias"><h2>Consequência</h2><ul><li>Vale na próxima ação de ${prim(id)}, mesmo com a sessão aberta.</li>${E.onde === "u" ? "" : `<li>Termina com o Processo, sem ninguém precisar retirar.</li>`}
    ${E.onde === "u" ? Object.keys(PROC).filter((o) => tem(id, o).some((p) => d.entra.includes(p))).map((o) => `<li>O que ${prim(id)} já tem só no ${PROC[o][0]} continua registrado lá.</li>`).join("") : ""}<li>O histórico guarda cada papel, com o alcance, o seu nome e o motivo.</li></ul></section>
    <form class="confirmar" data-form="gravar"><p class="campo"><label for="motivo">Motivo *</label><textarea id="motivo" rows="2">${esc(E.motivo)}</textarea></p><p class="salvar"><button class="botao">Confirmar ${n > 1 ? `as ${n} alterações` : "a alteração"}</button> ${link("corrigir", "Voltar e corrigir", 'class="acao"')}</p></form>`;
}
function ver() {
  const id = E.quem; trilha([["Acessos", "acessos"], [PESSOAS[id]]]);
  const linhas = ["u", ...Object.keys(PROC)].filter((o) => tem(id, o).length).map((o) => `<tr><th scope="row">${esc(lugar(o))}</th><td>${rot(tem(id, o))}</td><td>${o === "u" ? "Até alguém retirar" : "Com o Processo"}</td></tr>`);
  const com = Object.entries(COMISSAO).flatMap(([o, l]) => l.filter((x) => x[0] === id).map((x) => `<li>${PROC[o][0]}: ${x[1].toLowerCase()}</li>`));
  return `<h1>${nome(id)}</h1><p class="sub">${mail(id)}</p><h2>Papéis</h2>${linhas.length ? `<div class="tabela-rolavel"><table><thead><tr><th scope="col">Onde vale</th><th scope="col">Papéis</th><th scope="col">Termina</th></tr></thead><tbody>${linhas.join("")}</tbody></table></div>` : '<p class="ajuda">Nenhum papel.</p>'}
    <h2>Comissões</h2>${com.length ? `<ul>${com.join("")}</ul>` : '<p class="ajuda">Não integra comissão.</p>'}<p>${link("voltar", "Voltar", 'class="acao"')}</p>`;
}
function processo() {
  const o = E.onde === "u" ? "p1" : E.onde; E.onde = o; trilha([["Processos Seletivos"], [PROC[o][0]], ["Equipe"]]);
  return `<header class="equipe-topo"><h1>Equipe do Processo</h1><p class="sub">${esc(PROC[o][1])} — <span class="codigo">${PROC[o][0]}</span></p></header>${feito()}
    <section class="quem-atua"><h2>Comissão</h2><p class="ajuda">Quem preside e quem integra. Como hoje.</p><ul>${COMISSAO[o].map(([id, f]) => `<li>${link("ver", nome(id), `data-id="${id}"`)}, ${f.toLowerCase()}</li>`).join("")}</ul></section>
    <section class="quem-atua"><h2>Papéis</h2><p class="ajuda">O que cada pessoa pode fazer nos Editais deste Processo. Não é preciso integrar a comissão.</p>${tabela(o)}
      <p>${pode() ? link("buscar", "Conceder só neste Processo", 'class="botao"') : "Para conceder ou alterar, peça à administração de acessos: Dora Almeida."}</p></section>
    <section class="quem-atua"><h2>Avaliações</h2><p class="ajuda">Quem avalia em cada Etapa. Como hoje.</p><ul>${ETAPAS[o].map(([e, q]) => `<li>${e}: ${q.map(nome).join(", ")}</li>`).join("")}</ul></section>`;
}
const PAG = { acessos, buscar, papeis, conferir, ver, processo };
function desenhar() {
  $("#app").innerHTML = PAG[E.pag]();
  identificar(pode() ? "Dora Almeida" : "Helena Prado", pode() ? "Administrador de acessos da unidade" : "Gestor", E.volta === "processo" ? "Processos Seletivos" : "Acessos");
  window.scrollTo(0, 0);
}
function ir(p) { E.pag = p; E.erro = ""; if (p !== "acessos" && p !== "processo") E.feito = ""; desenhar(); }
document.addEventListener("click", (e) => {
  const secao = e.target.closest(".secoes-da-gestao nav a");
  if (secao) { const t = secao.textContent.trim(); if (t.startsWith("Acessos") && pode()) { E.volta = "acessos"; ir("acessos"); } if (t.startsWith("Processos")) { E.volta = "processo"; ir("processo"); } return; }
  const a = e.target.closest("[data-acao],[data-ir]"); if (!a) return; e.preventDefault();
  const x = a.dataset.acao || a.dataset.ir;
  if (x === "ator") { E.ator = a.dataset.v; a.parentElement.querySelectorAll("a").forEach((y) => y.toggleAttribute("aria-current", y === a)); E.volta = pode() ? "acessos" : "processo"; E.feito = ""; return ir(E.volta); }
  if (x === "onde") { E.onde = a.dataset.v; E.feito = ""; return desenhar(); }
  if (x === "buscar") { E.busca = false; return ir("buscar"); }
  if (x === "papeis") { E.quem = a.dataset.id; E.marcados = new Set(tem(E.quem, E.onde)); E.motivo = ""; return ir("papeis"); }
  if (x === "ver") { E.quem = a.dataset.id; return ir("ver"); }
  if (x === "corrigir") return ir("papeis");
  if (x === "voltar" || x === "acessos") return ir(E.volta);
});
document.addEventListener("change", (e) => { const p = e.target.dataset.p; if (p) e.target.checked ? E.marcados.add(p) : E.marcados.delete(p); });
document.addEventListener("input", (e) => { if (e.target.id === "motivo") E.motivo = e.target.value; });
document.addEventListener("submit", (e) => {
  const f = e.target.dataset.form;
  if (f === "buscar") { E.termo = $("#termo").value.trim(); E.busca = E.termo.length >= 3; return desenhar(); }
  const d = dif();
  if (f === "conferir") { if (!d.entra.length && !d.sai.length) { E.erro = "Nada mudou. Marque ou desmarque ao menos um papel."; return desenhar(); } return ir("conferir"); }
  if (f === "gravar") {
    if (!E.motivo.trim()) { E.erro = "Informe o motivo."; return desenhar(); }
    V = V.filter((v) => !(v[0] === E.quem && v[2] === E.onde && d.sai.includes(v[1]))).concat(d.entra.map((p) => [E.quem, p, E.onde]));
    E.feito = `Papéis de ${nome(E.quem)} alterados ${E.onde === "u" ? "na unidade" : `só no ${PROC[E.onde][0]}`}.`; return ir(E.volta);
  }
});
desenhar();
