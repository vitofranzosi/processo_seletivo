// Quem, onde e o quê, numa página; e a página do Processo que diz quem já pode trabalhar.
const UN = {
  cefor: ["Centro de Referência em Formação e em Educação a Distância", "Cefor"],
  serra: ["Campus Serra", "Serra"],
  vitoria: ["Campus Vitória", "Vitória"],
  colatina: ["Campus Colatina", "Colatina"],
};
const PAPEL = {
  elaborador: ["Elaborador", "Redige Editais e Retificações e os envia para homologação, e escreve os comunicados do Edital.", "elaborar"],
  homologador: ["Homologador", "Confere e homologa Editais e Retificações antes da publicação.", "homologar"],
  publicador: ["Publicador", "Publica Editais, Retificações, resultados e comunicados do Edital, e avisa os candidatos.", "publicar"],
  julgador: ["Julgador de recursos", "Julga os recursos interpostos pelos candidatos.", "julgar recursos"],
  gestor: ["Gestor", "Conduz os Processos da unidade: abre e encerra, e constitui comissões."],
  formalizacao: ["Formalização", "Consulta e exporta os documentos dos aptos, nos Editais em que foi designado."],
  exportador: ["Exportador de matrículas", "Exporta o arquivo de matrículas dos convocados."],
  apoio: ["Apoio ao atendimento", "Consulta o que o GPS registrou de quem pediu ajuda."],
  comunicacao: ["Comunicação", "Gera os textos e a peça de divulgação dos Editais publicados."],
  captacao: ["Captação", "Acompanha as inscrições em andamento da unidade."],
  auditor: ["Auditor", "Consulta a trilha de auditoria."],
};
const QUATRO = ["elaborador", "homologador", "publicador", "julgador"];
const GRUPOS = [
  ["Edital e publicação", ["elaborador", "homologador", "publicador"]],
  ["Recursos", ["julgador"]],
  ["Condução dos Processos", ["gestor"]],
  ["Depois da convocação", ["formalizacao", "exportador"]],
  ["Atendimento, captação e divulgação", ["apoio", "captacao", "comunicacao"]],
  ["Consulta", ["auditor"]],
];
const GENTE = {
  dora: "Dora Almeida", helena: "Helena Prado", bia: "Bia Reis", rita: "Rita Campos", gil: "Gil Torres",
  ana: "Ana Paula da Silva", ana2: "Ana Paula de Souza", carlos: "Carlos Braga", lia: "Lia Moura", maria: "Maria Souza", pedro: "Pedro Lima",
};
const mail = (id) => GENTE[id].toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ (da |de |paula )*/g, ".") + "@exemplo.test";
const CURSOS = ["Tutores a distância", "Pós-graduação em Educação Inclusiva", "Professor formador UAB", "Especialização em Informática na Educação"];

// O mundo de cada jornada. V: [pessoa, papel, unidade, Processo ou null]. ADM: quem dá acesso, e onde.
let P, V, COM, E, D;
const ADM = { dora: "cefor", bia: "cefor", rita: "serra" };
const OLHA = {
  dora: ["cefor", "Administradora de acessos"], helena: ["cefor", "Gestora"], bia: ["cefor", "Gestora e administradora de acessos"],
  rita: ["serra", "Administradora de acessos"], gil: ["serra", "Gestor"], ana: ["cefor", "Ana Paula, que trabalha"],
};
const JORNADAS = [
  ["1. Três papéis na unidade", ["dora", "ana"], "acessos"],
  ["2. Três papéis num Processo recém-criado", ["dora", "ana"], "acessos"],
  ["3. A partir da página do Processo", ["bia", "ana"], "processo"],
  ["4. Processo no Cefor, com equipe permanente", ["helena", "ana"], "processo"],
  ["5. Processo num campus, com equipe própria", ["gil", "rita", "ana"], "processo"],
  ["6. A mesma pessoa em quatro unidades", ["ana", "dora", "rita"], "lista"],
];
function comecar(j) {
  P = {}; COM = {}; V = [["helena", "gestor", "cefor", null], ["bia", "gestor", "cefor", null], ["gil", "gestor", "serra", null]];
  const novo = (un, n, st, tit) => (P[`${un}-${n}`] = { id: `${un}-${n}`, un, cod: `PS-2027-${String(n).padStart(3, "0")}`, tit: tit || CURSOS[n % 4], st, n });
  for (let n = 1; n <= 60; n++) { novo("cefor", n, "ATIVO"); if (n <= 38) V.push(["pedro", "elaborador", "cefor", `cefor-${n}`]); }
  novo("cefor", 61, "EM_ELABORACAO", "Tutores a distância");
  for (const n of [15, 16, 17]) novo("serra", n, "ATIVO", CURSOS[n % 4]);
  novo("serra", 18, "EM_ELABORACAO", "Técnico em Informática");
  for (const n of [32, 33]) novo("vitoria", n, "ATIVO");
  novo("colatina", 17, "ATIVO");
  if (j === 3) V.push(["ana", "elaborador", "cefor", null], ["carlos", "publicador", "cefor", null]);
  if (j === 5) V.push(["ana", "elaborador", "cefor", null], ["ana", "homologador", "serra", "serra-17"], ["ana", "julgador", "vitoria", "vitoria-32"]);
  E = { j, quem: JORNADAS[j][1][0], pag: JORNADAS[j][2], un: "", proc: j === 4 ? "serra-18" : "cefor-61", ver: "u", busca: "", pagina: 1, feito: "", erro: "" };
  E.un = OLHA[E.quem][0];
}

const nome = (id) => esc(GENTE[id]);
const adm = () => ADM[E.quem] === E.un;
const gestor = () => tem(E.quem, null).includes("gestor");
const tem = (id, onde, un = E.un) => V.filter((v) => v[0] === id && v[2] === un && v[3] === onde).map((v) => v[1]);
const quemTem = (papel, p) => {
  const vistos = {};
  V.filter((v) => v[1] === papel && v[2] === p.un && (!v[3] || v[3] === p.id)).forEach((v) => { vistos[v[0]] = vistos[v[0]] || !v[3]; });
  return Object.entries(vistos).map(([id, pelaUnidade]) => ({ id, pelaUnidade }));
};
const faltam = (p) => QUATRO.slice(0, 3).filter((x) => !quemTem(x, p).length);
const adminsDe = (un) => Object.keys(ADM).filter((id) => ADM[id] === un && (id !== "bia" || E.j === 2)).map(nome);
const daUnidade = () => Object.values(P).filter((p) => p.un === E.un).sort((a, b) => b.n - a.n);
const selo = (p) => `<span class="situacao s-${p.st}">${p.st === "ATIVO" ? "Ativo" : "Em elaboração"}</span>`;
const nomes = (ps) => lista(ps.map((p) => PAPEL[p][0]));
const lig = (acao, texto, extra = "") => `<a href="#" data-acao="${acao}" ${extra}>${texto}</a>`;
const erro = () => (E.erro ? `<p class="erro" role="alert"><strong>Não foi possível continuar:</strong> ${E.erro}</p>` : "");
const feito = () => (E.feito ? `<p class="sucesso" role="status">${E.feito}</p>` : "");
const pessoaCel = (id) => `<strong>${nome(id)}</strong><span class="detalhe-da-pessoa">${mail(id)}</span>`;

// ---- Dar acesso: as três perguntas ----------------------------------------------------------------
function achados(q) {
  const t = q.trim().toLowerCase();
  if (t.length < 3) return t ? '<p class="ajuda">Escreva ao menos três letras.</p>' : "";
  const ids = Object.keys(GENTE).filter((id) => id !== E.quem && (GENTE[id].toLowerCase().includes(t) || mail(id).includes(t)));
  return ids.length
    ? `<ul class="pq-lista">${ids.map((id) => `<li><button type="button" data-acao="quem" data-id="${id}"><strong>${nome(id)}</strong> <small>${mail(id)}</small></button></li>`).join("")}</ul>`
    : '<p class="ajuda">Ninguém com esse nome entrou no GPS ainda. A pessoa precisa entrar uma vez com a conta institucional.</p>';
}
function processosAchados(q) {
  const t = q.trim().toLowerCase(), todos = daUnidade().filter((p) => `${p.cod} ${p.tit}`.toLowerCase().includes(t));
  if (!todos.length) return '<p class="ajuda">Nenhum Processo em andamento com esse código ou título.</p>';
  return `<ul class="pq-lista">${todos.slice(0, 5).map((p) => `<li><button type="button" data-acao="noproc" data-id="${p.id}"><strong>${p.cod}</strong> ${esc(p.tit)} ${selo(p)}</button></li>`).join("")}</ul>
    <p class="ajuda">${todos.length > 5 ? `Os 5 mais novos de ${todos.length}. Escreva parte do código ou do título para achar outro.` : "Do mais novo para o mais antigo."}</p>`;
}
const lugar = (o) => (o === "u" ? `Toda a unidade: ${UN[E.un][0]}` : `Só no ${P[o].cod}, ${P[o].tit}`);
function dar() {
  trilha([["Acessos da unidade", "acessos"], ["Dar ou alterar acesso"]]);
  const q1 = D.quem
    ? `<section class="pq"><div class="pq-dito"><div><h2>Quem</h2>${pessoaCel(D.quem)}</div>${lig("outroquem", "Trocar a pessoa", 'class="acao"')}</div></section>`
    : `<section class="pq"><h2><label for="q1">Quem recebe o acesso?</label></h2><p class="campo"><input id="q1" type="search" autocomplete="off" placeholder="Nome ou e-mail"></p><div id="a1" aria-live="polite"></div></section>`;
  const escolhido = D.onde && (D.onde === "u" || P[D.onde]);
  const q2 = escolhido && D.fixo
    ? `<section class="pq"><div class="pq-dito"><div><h2>Onde</h2><strong>${esc(lugar(D.onde))}</strong><span class="detalhe-da-pessoa">${UN[E.un][0]}</span></div>${lig("outroonde", "Mudar onde vale", 'class="acao"')}</div></section>`
    : `<section class="pq"><h2 id="t2">Onde pode atuar?</h2><div role="radiogroup" aria-labelledby="t2">
      <div class="pq-opcao"><input type="radio" name="onde" id="o-p" value="p" ${D.tipo === "p" ? "checked" : ""}><label for="o-p">Num Processo Seletivo só</label><p>Vale nos Editais dele, os atuais e os futuros, e termina com ele.</p></div>
      ${D.tipo === "p" ? `<div class="pq-dentro">${escolhido ? `<p class="pq-dito"><span><strong>${P[D.onde].cod}</strong> ${esc(P[D.onde].tit)}</span>${lig("outroproc", "Escolher outro", 'class="acao"')}</p>` : `<p class="campo"><label for="q2">Código ou título do Processo</label><input id="q2" type="search" autocomplete="off"></p><div id="a2" aria-live="polite">${processosAchados("")}</div>`}</div>` : ""}
      <div class="pq-opcao"><input type="radio" name="onde" id="o-u" value="u" ${D.tipo === "u" ? "checked" : ""}><label for="o-u">Em toda a unidade</label><p>${UN[E.un][0]}: todos os Processos, os atuais e os futuros.</p></div></div></section>`;
  const pronto = D.quem && escolhido;
  return `<h1>Dar ou alterar acesso</h1><p class="sub">${UN[E.un][0]}</p>${erro()}
    <form data-form="conferir">${q1}${q2}${pronto ? q3() : `<section class="pq espera"><h2>O que pode fazer? Aparece depois de escolher quem e onde.</h2></section>`}
    <p class="salvar">${pronto ? '<button class="botao">Conferir</button>' : ""} ${lig("voltar", "Cancelar", 'class="acao"')}</p></form>`;
}
function q3() {
  const o = D.onde === "u" ? null : D.onde, ja = tem(D.quem, o), daU = o ? tem(D.quem, null) : [];
  const linha = (p) => (daU.includes(p)
    ? `<div class="papel-da-pessoa"><span aria-hidden="true">✓</span><label>${PAPEL[p][0]} <span class="ja-tem">já pode, pela unidade</span></label><p>Não precisa dar aqui.</p></div>`
    : `<div class="papel-da-pessoa"><input type="checkbox" id="c-${p}" data-p="${p}" ${D.marc.has(p) ? "checked" : ""}><label for="c-${p}">${PAPEL[p][0]}${ja.includes(p) ? ' <span class="ja-tem">já tem</span>' : ""}</label><p>${PAPEL[p][1]}</p></div>`);
  const corpo = o
    ? QUATRO.map(linha).join("")
    : GRUPOS.map(([t, ps]) => `<fieldset class="grupo-de-papeis"><legend>${t}</legend>${ps.map(linha).join("")}</fieldset>`).join("");
  return `<section class="pq"><h2>O que pode fazer?</h2>${ja.length ? '<p class="ajuda">Desmarcar retira o papel.</p>' : ""}${corpo}</section>`;
}
const noLugar = () => (E.un === "cefor" ? "no Cefor" : `no ${UN[E.un][0]}`);
const dif = () => {
  const ja = tem(D.quem, D.onde === "u" ? null : D.onde);
  return { entra: [...D.marc].filter((p) => !ja.includes(p)), sai: ja.filter((p) => !D.marc.has(p)), fica: ja.filter((p) => D.marc.has(p)) };
};
function conferir() {
  trilha([["Acessos da unidade", "acessos"], ["Conferir"]]);
  const d = dif(), o = D.onde === "u" ? null : D.onde, n = d.entra.length + d.sai.length, quem = nome(D.quem);
  const onde = o ? `só no Processo <strong>${P[o].cod}</strong> (${esc(P[o].tit)}), ${noLugar()}` : `em <strong>todos os Processos</strong>, os atuais e os futuros, ${noLugar()}`;
  const papel = (ps) => `${ps.length > 1 ? "os papéis" : "o papel"} <strong>${nomes(ps)}</strong>`;
  const fora = [d.fica.length ? nomes(d.fica) : "", o && tem(D.quem, null).length ? `${nomes(tem(D.quem, null))}, em toda a unidade` : ""].filter(Boolean);
  const tres = ["elaborador", "homologador", "publicador"].every((p) => D.marc.has(p) || (o && tem(D.quem, null).includes(p)));
  return `<h1>Confira antes de gravar</h1>${erro()}<section class="consequencias">
    ${d.entra.length ? `<p class="pq-frase"><strong>${quem}</strong> passa a ter ${papel(d.entra)}, ${onde}.</p>` : ""}
    ${d.sai.length ? `<p class="pq-frase"><strong>${quem}</strong> deixa de ter ${papel(d.sai)}, ${onde}.</p>` : ""}
    <ul><li>${mail(D.quem)}</li>${fora.length ? `<li>Continua com: ${fora.join("; ")}.</li>` : ""}<li>Vale na próxima ação da pessoa, mesmo com a sessão aberta.</li>
    ${o && d.entra.length ? "<li>Termina com o Processo, sem ninguém precisar retirar.</li>" : ""}
    ${tres ? "<li>No mesmo Edital, quem o enviou e homologou não o publica: outra pessoa participa.</li>" : ""}</ul></section>
    <form class="confirmar" data-form="gravar"><p class="campo"><label for="motivo">Motivo <span class="obrigatorio" aria-hidden="true">*</span></label><textarea id="motivo" rows="2">${esc(D.motivo)}</textarea><span class="ajuda">Por exemplo, o número da portaria. Fica no histórico, com o seu nome e a data.</span></p>
    <p class="salvar"><button class="botao">Confirmar ${n > 1 ? `as ${n} alterações` : "a alteração"}</button> ${lig("corrigir", "Voltar e corrigir", 'class="acao"')}</p></form>`;
}

// ---- Acessos da unidade ---------------------------------------------------------------------------
function acessos() {
  trilha([["Acessos da unidade"]]);
  const abas = `<nav class="alcance-do-papel" aria-label="O que consultar">${[["u", "Quem tem papel na unidade"], ["p", "Por Processo"]].map(([k, t]) => `<a href="#" data-acao="ver" data-v="${k}" ${E.ver === k ? 'aria-current="true"' : ""}>${t}</a>`).join("")}</nav>`;
  let corpo;
  if (E.ver === "u") {
    const ids = [...new Set(V.filter((v) => v[2] === E.un && !v[3]).map((v) => v[0]))].sort((a, b) => GENTE[a].localeCompare(GENTE[b]));
    corpo = `<div class="tabela-rolavel"><table><thead><tr><th scope="col">Pessoa</th><th scope="col">Papéis</th><th scope="col"><span class="oculto">Ações</span></th></tr></thead><tbody>${ids.map((id) => `<tr><td>${pessoaCel(id)}</td><td>${nomes(tem(id, null))}</td><td>${lig("alterar", "Alterar", `class="acao" data-id="${id}" data-onde="u"`)}</td></tr>`).join("")}</tbody></table></div>`;
  } else {
    const t = E.busca.toLowerCase(), todos = daUnidade().filter((p) => `${p.cod} ${p.tit}`.toLowerCase().includes(t)), de = (E.pagina - 1) * 20, pag = todos.slice(de, de + 20);
    corpo = `<form class="busca-de-pessoa" data-form="buscarproc" role="search"><p class="campo"><label for="qp">Código ou título do Processo</label><input id="qp" type="search" value="${esc(E.busca)}"></p><button class="acao">Buscar</button></form>
      <p class="ajuda">${todos.length ? `${de + 1} a ${de + pag.length} de ${todos.length} em andamento, do mais novo para o mais antigo.` : "Nenhum Processo encontrado."}</p>
      <div class="tabela-rolavel"><table><thead><tr><th scope="col">Processo</th><th scope="col">Situação</th><th scope="col">Quem falta</th><th scope="col"><span class="oculto">Ações</span></th></tr></thead><tbody>
      ${pag.map((p) => `<tr><td><strong>${lig("doproc", p.cod, `data-id="${p.id}"`)}</strong><span class="detalhe-da-pessoa">${esc(p.tit)}</span></td><td>${selo(p)}</td><td>${p.st === "ATIVO" ? "—" : faltam(p).length ? `Ninguém para ${lista(faltam(p).map((x) => PAPEL[x][2]))}` : "Ninguém"}</td><td>${lig("dar", "Dar acesso", `class="acao" data-onde="${p.id}" aria-label="Dar acesso no ${p.cod}"`)}</td></tr>`).join("")}</tbody></table></div>
      <p class="salvar">${E.pagina > 1 ? lig("pagina", "Anterior", 'class="acao" data-v="-1"') : ""} ${de + 20 < todos.length ? lig("pagina", "Próxima", 'class="acao" data-v="1"') : ""}</p>`;
  }
  return `<h1>Acessos da unidade</h1><p class="sub">${UN[E.un][0]}</p>${feito()}<p class="acoes-de-acesso">${lig("dar", "Dar ou alterar acesso", 'class="botao"')}</p>${abas}${corpo}`;
}
function doproc() {
  const p = P[E.proc]; trilha([["Acessos da unidade", "acessos"], [p.cod]]);
  return `<h1>${p.cod}: ${esc(p.tit)}</h1><p class="sub">${UN[E.un][0]} ${selo(p)}</p>${feito()}${outra(p)}${quemFaz(p, false)}<p>${lig("acessos", "Voltar a Acessos da unidade", 'class="acao"')}</p>`;
}
const outra = (p) => `<p class="acoes-de-acesso">${lig("dar", E.feito ? "Dar acesso a outra pessoa neste Processo" : "Dar acesso neste Processo", `class="botao" data-onde="${p.id}"`)}</p>`;

// ---- O Processo -----------------------------------------------------------------------------------
// A mesma tabela na página do Processo, na Equipe e em Acessos: quem pode, de onde vem e quando faz falta.
function quemFaz(p, comPresidencia = true) {
  const preside = (COM[p.id] || []).filter((x) => x[1] === "Presidente").map((x) => x[0]);
  const cel = (papel) => {
    const q = quemTem(papel, p);
    return q.length ? q.map((x) => `${nome(x.id)} <span class="pq-origem">${x.pelaUnidade ? "pela unidade" : "só neste Processo"}</span>`).join("<br>") : '<span class="pq-ninguem">Ninguém</span>';
  };
  const linhas = [
    ["Elaborar o Edital", cel("elaborador"), "Agora"],
    ["Homologar", cel("homologador"), "Para publicar o Edital"],
    ["Publicar", cel("publicador"), "Para publicar o Edital"],
    ...(comPresidencia ? [["Presidir a comissão", preside.length ? preside.map(nome).join("<br>") : '<span class="pq-origem">Ainda não definida</span>', "Para avaliar as inscrições"]] : []),
    ["Julgar recursos", quemTem("julgador", p).length ? cel("julgador") : '<span class="pq-origem">Ninguém ainda</span>', "Se houver recurso"],
  ];
  const tres = [...new Set(QUATRO.slice(0, 3).flatMap((x) => quemTem(x, p).map((y) => y.id)))];
  const so = !faltam(p).length && tres.length === 1;
  return `<div class="tabela-rolavel"><table class="pq-quem"><thead><tr><th scope="col">O que se faz</th><th scope="col">Quem pode</th><th scope="col">Quando faz falta</th></tr></thead><tbody>${linhas.map((l) => `<tr><th scope="row">${l[0]}</th><td>${l[1]}</td><td>${l[2]}</td></tr>`).join("")}</tbody></table></div>
    ${so ? `<p class="aviso">Só ${nome(tres[0])} elabora, homologa e publica. Quem enviou e homologou um Edital não o publica: falta uma segunda pessoa.</p>` : ""}`;
}
function agora(p) {
  const el = quemTem("elaborador", p), f = faltam(p), quem = adm() ? "" : ` Quem dá acesso nesta unidade: <strong>${lista(adminsDe(p.un))}</strong>.`;
  const eu = el.some((x) => x.id === E.quem);
  if (eu) return `<p class="pq-agora">${lig("compor", `Elaborar o Edital ${p.n}/2027`, 'class="botao"')}</p>`;
  if (!el.length) return `<p class="pq-agora"><strong>Ninguém pode elaborar o Edital ${p.n}/2027 ainda.</strong>${quem}</p>`;
  return `<p class="pq-agora"><strong>${lista(el.map((x) => nome(x.id)))}</strong> já pode${el.length > 1 ? "m" : ""} elaborar o Edital ${p.n}/2027.${f.length ? ` Para publicar, falta quem possa ${lista(f.map((x) => PAPEL[x][2]))}.${quem}` : ""}</p>`;
}
function processo() {
  const p = P[E.proc]; trilha([["Processos Seletivos", "lista"], [p.cod]]);
  const cond = gestor(), botoes = [cond ? lig("comissao", (COM[p.id] || []).length ? "Ver a equipe" : "Montar a comissão", `class="botao${faltam(p).length && adm() ? " secundario" : ""}"`) : "", adm() ? lig("dar", "Dar acesso neste Processo", `class="botao${faltam(p).length ? "" : " secundario"}" data-onde="${p.id}"`) : ""];
  if (adm() && cond) botoes.reverse();
  return `<header class="cc-cabecalho processo-cabecalho"><h1>${esc(p.tit)}</h1><div class="processo-identificacao"><p><span class="codigo">${p.cod}</span> ${selo(p)}</p></div>${feito()}</header>
    <section class="cartao" aria-labelledby="t-agora"><h2 id="t-agora">O que fazer agora</h2>${agora(p)}</section>
    ${cond ? `<section class="cartao" aria-labelledby="t-quem"><h2 id="t-quem">Quem faz o quê</h2>${quemFaz(p)}<p class="acoes-de-acesso">${botoes.join(" ")}</p></section>` : ""}
    <section class="cartao"><h2>Editais <span class="fraco-no-titulo">(1: em elaboração)</span></h2><p><span class="codigo">${p.n}/2027</span> ${esc(p.tit)}</p></section>`;
}
function comissao() {
  const p = P[E.proc], c = COM[p.id] || [], preside = c.some((x) => x[1] === "Presidente"); trilha([["Processos Seletivos", "lista"], [p.cod, "processo"], ["Equipe"]]);
  const situacao = [`${c.length} na comissão`, preside ? "" : "falta quem presida", faltam(p).length ? `falta quem possa ${lista(faltam(p).map((x) => PAPEL[x][2]))}` : ""].filter(Boolean).join(" · ");
  return `<header class="equipe-topo"><h1>Equipe do Processo</h1><p class="sub">${esc(p.tit)} — <span class="codigo">${p.cod}</span></p><p class="equipe-numeros">${situacao}</p></header>${feito()}
    <section class="pq"><h2><label for="q1">Adicionar à comissão</label></h2><p class="campo"><input id="q1" data-comissao="1" type="search" autocomplete="off" placeholder="Nome ou e-mail"></p><div id="a1" aria-live="polite"></div></section>
    ${c.length ? `<section class="quem-atua"><h2>Comissão</h2><div class="tabela-rolavel"><table><tbody>${c.map(([id, f]) => `<tr><td>${pessoaCel(id)}</td><td><label><input type="radio" name="preside" data-id="${id}" ${f === "Presidente" ? "checked" : ""}> Preside</label></td></tr>`).join("")}</tbody></table></div></section>` : ""}
    <section class="quem-atua"><h2>Papéis no Processo</h2><p class="ajuda">Não dependem da comissão.${adm() ? "" : ` Quem dá acesso nesta unidade: ${lista(adminsDe(p.un))}.`}</p>${quemFaz(p, false)}${adm() ? lig("dar", "Dar acesso neste Processo", `class="botao" data-onde="${p.id}"`) : ""}</section>`;
}
function listaDeProcessos() {
  trilha([["Processos Seletivos"]]);
  const meus = daUnidade().filter((p) => gestor() || QUATRO.some((x) => tem(E.quem, null).includes(x) || tem(E.quem, p.id).includes(x)));
  return `<h1>Processos Seletivos</h1><p class="sub">Processos e Editais da unidade <strong>${UN[E.un][0]}</strong>.</p>
    ${meus.length ? `<div class="tabela-rolavel"><table><thead><tr><th scope="col">Processo</th><th scope="col">O que você faz</th><th scope="col">Situação</th></tr></thead><tbody>${meus.slice(0, 20).map((p) => `<tr><td><strong>${lig("abrir", p.cod, `data-id="${p.id}"`)}</strong><span class="detalhe-da-pessoa">${esc(p.tit)}</span></td><td>${nomes([...new Set([...tem(E.quem, null), ...tem(E.quem, p.id)])])}</td><td>${selo(p)}</td></tr>`).join("")}</tbody></table></div><p class="ajuda">${meus.length > 20 ? `Os 20 mais novos de ${meus.length}.` : ""}</p>` : '<p class="aviso">Nenhum Processo seu nesta unidade.</p>'}`;
}
function compor() { trilha([["Processos Seletivos", "lista"], [P[E.proc].cod, "processo"], ["Elaborar"]]); return `<h1>Elaborar o Edital ${P[E.proc].n}/2027</h1><p class="aviso">Daqui em diante, o GPS como é hoje.</p>`; }

// ---- A casca --------------------------------------------------------------------------------------
const PAG = { acessos, dar, conferir, doproc, processo, comissao, lista: listaDeProcessos, compor };
function papelNaBarra() {
  if (adm() || gestor()) return OLHA[E.quem][1];
  const daU = tem(E.quem, null), so = V.filter((v) => v[0] === E.quem && v[2] === E.un && v[3]);
  const conta = {}; so.forEach((v) => (conta[v[1]] = (conta[v[1]] || 0) + 1));
  return [...daU.map((p) => PAPEL[p][0]), ...Object.entries(conta).map(([p, n]) => `${PAPEL[p][0]} em ${n} Processo${n > 1 ? "s" : ""}`)].join(", ") || "Sem papel nesta unidade";
}
function desenhar(foco) {
  $("#app").innerHTML = PAG[E.pag]();
  identificar(GENTE[E.quem], papelNaBarra(), ["acessos", "dar", "conferir", "doproc"].includes(E.pag) ? "Acessos" : "Processos Seletivos");
  const barra = document.querySelector(".pt-unidade") || $(".pessoa-identificada").insertAdjacentElement("afterend", Object.assign(document.createElement("div"), { className: "pt-unidade" }));
  const outras = [...new Set([OLHA[E.quem][0], ...V.filter((v) => v[0] === E.quem).map((v) => v[2])])];
  barra.innerHTML = outras.length > 1 ? `<label for="un">Atuando em</label><select id="un">${outras.map((u) => `<option value="${u}" ${u === E.un ? "selected" : ""}>${UN[u][0]}</option>`).join("")}</select>` : `<p>Atuando em <strong>${UN[E.un][0]}</strong></p>`;
  $(".nome-do-produto").lastChild.textContent = ` ${UN[E.un][1]}/Ifes`;
  // "Acessos da unidade" só está no menu de quem administra acessos, como no GPS.
  document.querySelectorAll(".secoes-da-gestao nav a").forEach((a) => { if (a.textContent.trim().startsWith("Acessos")) a.hidden = !adm(); });
  $("#jornada").innerHTML = JORNADAS.map((j, i) => `<option value="${i}" ${i === E.j ? "selected" : ""}>${j[0]}</option>`).join("");
  $("#olhando").innerHTML = JORNADAS[E.j][1].map((id) => `<a href="#" data-acao="olhar" data-id="${id}" ${id === E.quem ? 'aria-current="true"' : ""}>${GENTE[id].split(" ")[0]}: ${id === "ana" ? "trabalha" : OLHA[id][1]}</a>`).join("");
  if (foco && $(foco)) $(foco).focus(); else window.scrollTo(0, 0);
}
function ir(pag, foco) { E.erro = ""; E.pag = pag; if (pag === "dar" || pag === "conferir") E.feito = ""; desenhar(foco); }
function escolher() { const pronto = D.quem && D.onde; if (pronto) D.marc = new Set(tem(D.quem, D.onde === "u" ? null : D.onde)); ir("dar", pronto ? "[data-p]" : D.quem ? "#q2" : "#q1"); }

document.addEventListener("click", (e) => {
  const secao = e.target.closest(".secoes-da-gestao nav a");
  if (secao) { const t = secao.textContent.trim(); E.feito = ""; if (t.startsWith("Acessos") && adm()) ir("acessos"); if (t.startsWith("Processos")) ir("lista"); return; }
  const a = e.target.closest("[data-acao],[data-ir]"); if (!a) return; e.preventDefault();
  const x = a.dataset.acao || a.dataset.ir, id = a.dataset.id;
  if (x === "olhar") { E.quem = id; E.un = OLHA[id][0]; if (id === "ana") E.un = P[E.proc].un; if (E.j === 5) E.un = OLHA[id][0]; E.feito = ""; return ir(E.j === 5 ? (id === "ana" ? "lista" : "acessos") : id === "ana" ? "lista" : ADM[id] && !gestor() ? "acessos" : "processo"); }
  if (x === "ver") { E.ver = a.dataset.v; E.pagina = 1; E.feito = ""; return desenhar(); }
  if (x === "pagina") { E.pagina += Number(a.dataset.v); return desenhar(); }
  if (x === "doproc") { E.proc = id; E.feito = ""; return ir("doproc"); }
  if (x === "abrir") { if (P[id].st === "ATIVO") return; E.proc = id; return ir("processo"); }
  if (x === "comissao") { E.feito = ""; return ir("comissao"); }
  if (x === "dar") { const o = a.dataset.onde || null; D = { quem: null, onde: o, fixo: !!o, tipo: o ? "p" : null, marc: new Set(), motivo: E.feito ? D.motivo : "", volta: E.pag }; return escolher(); }
  if (x === "alterar") { D = { quem: id, onde: a.dataset.onde, fixo: true, tipo: "u", motivo: "", volta: E.pag }; return escolher(); }
  if (x === "quem") { if (E.pag === "comissao") { const c = (COM[E.proc] = COM[E.proc] || []); if (!c.some((y) => y[0] === id)) c.push([id, "Membro"]); return desenhar("#q1"); } D.quem = id; return escolher(); }
  if (x === "outroquem") { D.quem = null; return escolher(); }
  if (x === "outroonde") { D.fixo = false; return desenhar(); }
  if (x === "noproc") { D.onde = id; return escolher(); }
  if (x === "outroproc") { D.onde = null; return escolher(); }
  if (x === "corrigir") return ir("dar");
  if (x === "voltar") return ir(D.volta);
  if (PAG[x]) return ir(x);
});
document.addEventListener("change", (e) => {
  const t = e.target;
  if (t.id === "jornada") { comecar(Number(t.value)); return desenhar(); }
  if (t.id === "un") { E.un = t.value; E.feito = ""; return ir(adm() && E.pag === "acessos" ? "acessos" : "lista"); }
  if (t.name === "onde") { D.tipo = t.value; D.onde = t.value === "u" ? "u" : null; return escolher(); }
  if (t.name === "preside") { COM[E.proc].forEach((c) => (c[1] = c[0] === t.dataset.id ? "Presidente" : "Membro")); return desenhar(); }
  if (t.dataset.p) t.checked ? D.marc.add(t.dataset.p) : D.marc.delete(t.dataset.p);
});
document.addEventListener("input", (e) => {
  if (e.target.id === "q1") $("#a1").innerHTML = achados(e.target.value);
  if (e.target.id === "q2") $("#a2").innerHTML = processosAchados(e.target.value);
  if (e.target.id === "motivo") D.motivo = e.target.value;
});
document.addEventListener("submit", (e) => {
  const f = e.target.dataset.form;
  if (f === "buscarproc") { E.busca = $("#qp").value.trim(); E.pagina = 1; return desenhar(); }
  const d = f ? dif() : null;
  if (f === "conferir") { if (!d.entra.length && !d.sai.length) { E.erro = "Nada mudou. Marque ou desmarque ao menos um papel."; return desenhar(); } return ir("conferir", "#motivo"); }
  if (f === "gravar") {
    if (!D.motivo.trim()) { E.erro = "Informe o motivo."; return desenhar(); }
    const o = D.onde === "u" ? null : D.onde;
    V = V.filter((v) => !(v[0] === D.quem && v[2] === E.un && v[3] === o && d.sai.includes(v[1]))).concat(d.entra.map((p) => [D.quem, p, E.un, o]));
    if (o) E.proc = o;
    ir(!o ? "acessos" : D.volta === "acessos" ? "doproc" : D.volta);
    E.feito = `Acesso de ${nome(D.quem)} gravado. Vale na próxima ação da pessoa.`; desenhar();
  }
});
document.head.insertAdjacentHTML("beforeend", "<style>.pt-unidade{margin:.5rem 1.1rem;font-size:.875rem}.pt-unidade select{width:100%}.secoes-da-gestao a[hidden]{display:none}.pt-faixa select{height:2rem;padding:0 .4rem;font-size:.875rem;width:auto}</style>");
document.querySelectorAll(".pessoa-identificada ~ *").forEach((x) => { if (/^\s*Atuando em/.test(x.textContent)) x.remove(); });
comecar(Number(new URLSearchParams(location.search).get("j") || 1) - 1);
desenhar();
