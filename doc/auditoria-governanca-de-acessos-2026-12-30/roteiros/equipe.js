// Protótipo das responsabilidades por Processo, na vista "Responsabilidades" da Equipe (250).
// Mostra a mesma página em três realidades de unidade, e separa quem PODE de quem RESPONDE.
const RESP = {
  elaborador: { nome: "Elaboração do Edital", verbo: "elaborar", faz: "redigir o Edital e as Retificações deste Processo", quem: "equipe" },
  homologador: { nome: "Homologação", verbo: "homologar", faz: "conferir e homologar o Edital e as Retificações deste Processo", quem: "acessos" },
  publicador: { nome: "Publicação", verbo: "publicar", faz: "publicar o Edital, as Retificações e os resultados deste Processo", quem: "acessos" },
  julgador: { nome: "Julgamento de recursos", verbo: "julgar recursos", faz: "julgar os recursos deste Processo", quem: "acessos" },
};
const ATORES = { gestor: ["Helena Prado", "Gestor", "Processos Seletivos"], acessos: ["Dora Almeida", "Administrador de acessos da unidade", "Processos Seletivos"] };
const CENARIOS = {
  cefor: {
    unidade: "Cefor", processo: ["PS-2027-001", "Tutores a distância — Informática na Educação"], edital: "01/2027", presidencia: "Marta Azevedo",
    daUnidade: { elaborador: ["Maria Souza", "Bianca Lopes"], homologador: ["Pedro Lima", "Rui Tavares", "Lia Moura", "André Paiva", "Marta Azevedo"], publicador: ["Paulo Nery"], julgador: ["Joana Freire", "Carlos Braga"] },
    designados: {},
    etapas: [["Prova objetiva", ["Júlia Campos", "Rui Tavares"]], ["Análise de títulos", ["Júlia Campos", "Rui Tavares"]], ["Entrevista", ["Marta Azevedo", "Júlia Campos"]]],
  },
  campus: {
    unidade: "Campus Modelo", processo: ["PS-2027-014", "Técnico em Informática — vagas remanescentes"], edital: "14/2027", presidencia: "João da Silva",
    daUnidade: { elaborador: [], homologador: [], publicador: [], julgador: [] },
    designados: { elaborador: ["João da Silva"], homologador: ["Pedro Lima"], julgador: ["Carlos Braga"] },
    etapas: [["Análise documental", ["Ana Costa", "Lia Moura"]], ["Entrevista", ["Ana Costa", "João da Silva"]]],
  },
  hibrido: {
    unidade: "Campus Modelo", processo: ["PS-2027-021", "Professores substitutos — Matemática"], edital: "21/2027", presidencia: "João da Silva",
    daUnidade: { elaborador: [], homologador: ["Pedro Lima"], publicador: ["Maria Souza"], julgador: [] },
    designados: { elaborador: ["João da Silva"], julgador: ["Carlos Braga"] },
    etapas: [["Prova de desempenho didático", ["Ana Costa", "Lia Moura"]], ["Análise de títulos", ["Ana Costa"]]],
  },
};
const E = { cenario: "cefor", ator: "gestor", painel: null, feito: "", erro: "" };
let C = JSON.parse(JSON.stringify(CENARIOS.cefor));
const app = $("#app");
const eu = () => ATORES[E.ator][0];
const equipe = () => [...new Set([C.presidencia, ...C.etapas.flatMap((e) => e[1])])];
const primeiro = (nome) => esc(nome.split(" ")[0]);
const resumir = (nomes, teto = 3) => (nomes.length <= teto ? lista(nomes.map(esc)) : `${nomes.slice(0, teto).map(esc).join(", ")} e mais ${nomes.length - teto}`);
const podeDesignar = (chave) => E.ator === "acessos" || RESP[chave].quem === "equipe";
const etapasDe = (nome) => C.etapas.filter((e) => e[1].includes(nome)).map((e) => e[0]);

// Por que a pessoa alcança este Processo: toda origem, com o que termina cada uma.
function origens(nome) {
  const o = [];
  Object.keys(RESP).forEach((k) => {
    if ((C.designados[k] || []).includes(nome)) o.push(`<strong>${RESP[k].nome}</strong>: designação só neste Processo. Termina com o Processo, ou quando for retirada aqui.`);
    if (C.daUnidade[k].includes(nome)) o.push(`<strong>${RESP[k].nome}</strong>: papel na unidade, em todos os Processos. Só a administração de acessos retira.`);
  });
  if (C.presidencia === nome) o.push("<strong>Presidência</strong> da comissão deste Processo.");
  const et = etapasDe(nome);
  if (et.length) o.push(`<strong>Avalia</strong> em ${lista(et)}.`);
  return o;
}
function pendencias() {
  return Object.keys(RESP).filter((k) => !(C.designados[k] || []).length && !C.daUnidade[k].length)
    .map((k) => ({ k, texto: `Ninguém pode ${RESP[k].verbo} neste Processo`, detalhe: k === "julgador" ? "Sem isso, os recursos ficam sem decisão." : "Sem isso, o Edital não chega a ser publicado." }));
}

function linha(k) {
  const r = RESP[k], des = C.designados[k] || [], uni = C.daUnidade[k].filter((n) => !des.includes(n));
  let quem;
  if (des.length) {
    quem = des.map((n) => `<p><span class="pt-marca responsavel">Responsável</span> ${esc(n)} <button type="button" class="pt-ligacao" data-acao="porque" data-n="${esc(n)}" aria-label="Por que ${esc(n)} tem acesso">por quê?</button>
      ${podeDesignar(k) ? `<button type="button" class="pt-ligacao" data-acao="retirar" data-k="${k}" data-n="${esc(n)}" aria-label="Retirar ${esc(n)} de ${r.nome}">retirar</button>` : ""}</p>`).join("");
    if (uni.length) quem += `<p class="pt-tambem">Também ${uni.length > 1 ? "podem" : "pode"}, pelo papel na unidade: ${resumir(uni)}.</p>`;
  } else if (uni.length === 1) {
    quem = `<p>${esc(uni[0])} <span class="pt-tambem">pelo papel na unidade</span> <button type="button" class="pt-ligacao" data-acao="porque" data-n="${esc(uni[0])}">por quê?</button></p>`;
  } else if (uni.length) {
    quem = `<p>${resumir(uni, 5)} <span class="pt-tambem">pelo papel na unidade</span></p><p class="pt-tambem">Qualquer uma das ${uni.length} pode ${r.verbo}. Ninguém responde por este Processo em particular.</p>`;
  } else {
    quem = `<p><span class="equipe-falta"><span aria-hidden="true">!</span> Ninguém pode ${r.verbo} neste Processo</span></p>`;
  }
  const acao = podeDesignar(k) ? `<a href="#" data-acao="designar" data-k="${k}" aria-label="Designar: ${r.nome}">${des.length ? "Designar mais alguém" : uni.length > 1 ? "Definir quem responde" : "Designar"}</a>`
    : `<span class="pt-tambem">Quem designa é a administração de acessos: Dora Almeida</span>`;
  return `<div><dt>${r.nome}</dt><dd>${quem}</dd><dd class="equipe-linha-acao">${acao}</dd></div>`;
}

function painel() {
  const p = E.painel;
  if (!p) return "";
  if (p.tipo === "porque") {
    return `<section class="pt-painel" id="painel" tabindex="-1"><h2>Por que ${esc(p.n)} tem acesso a este Processo</h2><ul class="pt-lista-simples">${origens(p.n).map((o) => `<li>${o}</li>`).join("")}</ul>
      <p class="ajuda">Cada linha vale por si: retirar uma não mexe nas outras. A suspensão na unidade para todas de uma vez.</p><p><a class="acao" href="#" data-acao="fechar">Fechar</a></p></section>`;
  }
  const r = RESP[p.k];
  if (p.tipo === "retirar") {
    const resto = origens(p.n).filter((o) => !(o.includes(r.nome) && o.includes("só neste Processo")));
    const outros = [...(C.designados[p.k] || []).filter((n) => n !== p.n), ...C.daUnidade[p.k].filter((n) => n !== p.n)];
    return `<section class="pt-painel" id="painel" tabindex="-1"><h2>Retirar ${esc(p.n)} de ${r.nome}</h2>
      <section class="consequencias irreversivel"><h3>O que acontece</h3><ul>
        <li>${primeiro(p.n)} deixa de ${r.verbo} neste Processo na próxima ação, mesmo com a sessão aberta. O que já fez continua valendo.</li>
        <li>${outros.length ? `${resumir(outros)} ${outros.length > 1 ? "continuam podendo" : "continua podendo"} ${r.verbo} aqui.` : `<strong>Ninguém mais pode ${r.verbo} neste Processo.</strong> Designe outra pessoa antes ou logo depois.`}</li></ul></section>
      <section class="consequencias"><h3>O que ${primeiro(p.n)} mantém</h3>${resto.length ? `<ul>${resto.map((o) => `<li>${o}</li>`).join("")}</ul>` : `<p>Nada neste Processo. ${primeiro(p.n)} deixa de vê-lo, a menos que tenha papel na unidade.</p>`}</section>
      <p class="salvar"><button type="button" class="botao perigoso" data-acao="confirmar-retirada">Retirar a designação</button> <a class="acao" href="#" data-acao="fechar">Cancelar</a></p></section>`;
  }
  // designar
  const jaDesignados = C.designados[p.k] || [];
  const daEquipe = equipe().filter((n) => !jaDesignados.includes(n));
  const daUnidade = C.daUnidade[p.k].filter((n) => !jaDesignados.includes(n) && !daEquipe.includes(n));
  const outras = ["Pedro Lima", "Carlos Braga", "Maria Souza", "Bianca Lopes"].filter((n) => !jaDesignados.includes(n) && !daEquipe.includes(n) && !daUnidade.includes(n));
  const n = p.n || "";
  let nota = "";
  if (n) {
    const frases = [];
    if (n === eu()) frases.push("<strong>Ninguém designa a si mesmo.</strong> Peça a outra pessoa que possa designar.");
    else if (C.daUnidade[p.k].includes(n)) frases.push(`${primeiro(n)} já pode ${r.verbo}, pelo papel na unidade. Designar aqui <strong>não muda o que ${primeiro(n)} pode</strong>: diz a todos que é quem responde por isso neste Processo, e a atividade passa a aparecer como dela.`);
    else frases.push(`${primeiro(n)} passa a ${r.faz}. <strong>Não vê nem age nos outros Processos da unidade.</strong> Termina sozinho com este Processo.`);
    if (p.k === "julgador" && etapasDe(n).length) frases.push(`${primeiro(n)} avalia em ${lista(etapasDe(n))}: não poderá julgar recurso contra avaliação que fez. O impedimento é conferido recurso a recurso.`);
    if (p.k === "homologador" && (C.designados.elaborador || []).includes(n)) frases.push(`${primeiro(n)} também elabora o Edital. Pode homologar o que redigiu, mas então outra pessoa terá de publicar.`);
    nota = `<div class="aviso" role="status">${frases.map((f) => `<p>${f}</p>`).join("")}</div>`;
  }
  const opcoes = (rotulo, nomes) => (nomes.length ? `<optgroup label="${rotulo}">${nomes.map((x) => `<option ${x === n ? "selected" : ""}>${esc(x)}</option>`).join("")}</optgroup>` : "");
  return `<section class="pt-painel" id="painel" tabindex="-1"><h2>Designar para ${r.nome.toLowerCase()}</h2>
    <p class="ajuda">Só neste Processo: ${C.processo[0]}. Para valer em todos os Processos da unidade, o caminho é Acessos da unidade.</p>
    ${E.erro ? `<p class="erro" role="alert">${E.erro}</p>` : ""}
    <p class="campo"><label for="quem">Pessoa</label><select id="quem"><option value="">Escolha</option>${opcoes("Da equipe deste Processo", daEquipe)}${opcoes(`Já ${daUnidade.length > 1 ? "podem" : "pode"} pela unidade`, daUnidade)}${opcoes("Outras pessoas da unidade", outras)}</select>
      <span class="ajuda">Homônimos aparecem com o e-mail. Quem nunca entrou no GPS precisa entrar uma vez antes.</span></p>
    ${nota}
    <p class="campo"><label for="ato">Portaria ou ato que designa${E.ator === "acessos" ? ' <span class="obrigatorio" aria-hidden="true">*</span>' : " (opcional)"}</label><input id="ato" type="text" value="${esc(p.ato || "")}"></p>
    <p class="salvar"><button type="button" class="botao" data-acao="confirmar-designacao">Designar</button> <a class="acao" href="#" data-acao="fechar">Cancelar</a></p></section>`;
}

function atividades() {
  // A mesma atividade, vista pela pessoa designada e por quem só tem o papel na unidade.
  const k = "homologador", des = C.designados[k] || [], uni = C.daUnidade[k].filter((n) => !des.includes(n));
  const cartao = (nome, grupo, marca, extra) => `<div class="pt-cartao"><h3>${esc(nome)} vê em Minhas atividades</h3><p class="ajuda">${grupo}</p>
    <p><strong>Homologar o Edital ${C.edital}</strong> ${marca}</p><p class="pt-tambem">${extra}</p></div>`;
  const cartoes = [];
  if (des.length) {
    cartoes.push(cartao(des[0], "Requerem sua ação", '<span class="pt-marca responsavel">designada a você neste Processo</span>', `iniciado por ${esc((C.designados.elaborador || C.daUnidade.elaborador)[0] || "—")} · desde 28/12`));
    if (uni.length) cartoes.push(cartao(uni[0], "Se for preciso", '<span class="pt-marca">como Homologador</span>', `Responsável: ${esc(des[0])}. Você pode homologar se for preciso${uni.length > 1 ? `, como mais ${uni.length - 1}` : ""}.`));
  } else if (uni.length) {
    cartoes.push(cartao(uni[0], "Requerem sua ação", '<span class="pt-marca">como Homologador</span>', uni.length > 1 ? `Disponível a você e a mais ${uni.length - 1} ${uni.length > 2 ? "pessoas" : "pessoa"}. Ninguém foi designado.` : "Só você pode homologar nesta unidade."));
  } else {
    return '<p class="aviso" role="status">Ninguém vê a homologação deste Edital em Minhas atividades: não há quem possa homologar. Quem conduz o Processo vê a pendência.</p>';
  }
  return `<div class="pt-atividades">${cartoes.join("")}</div>`;
}

function pagina() {
  trilha([["Processos Seletivos"], [C.processo[0]], ["Equipe"]]);
  const pend = pendencias(), eq = equipe();
  const designadas = [...new Set(Object.values(C.designados).flat())], unidade = [...new Set(Object.values(C.daUnidade).flat())];
  return `<header class="equipe-topo"><h1>Equipe do Processo</h1><p class="sub">${esc(C.processo[1])} — <span class="codigo">${C.processo[0]}</span></p>
    <p class="equipe-numeros">${eq.length} pessoas · ${C.etapas.length} Etapas · ${pend.length ? `${pend.length} ${pend.length > 1 ? "pendências" : "pendência"}` : "equipe pronta"}</p>
    <p class="equipe-acoes"><a class="botao" href="#">Adicionar pessoas</a> <a class="botao secundario" href="#">Reaproveitar equipe</a></p></header>
  ${E.feito ? `<div class="sucesso" role="status"><p>${E.feito}</p></div>` : ""}
  ${pend.length ? `<ul class="equipe-prontidao">${pend.map((i) => `<li><span><span class="equipe-sinal grave" aria-hidden="true">!</span>${i.texto} <small>${i.detalhe}</small></span>${podeDesignar(i.k) ? `<a class="acao" href="#" data-acao="designar" data-k="${i.k}">Designar</a>` : '<small>Peça à administração de acessos: Dora Almeida</small>'}</li>`).join("")}</ul>` : ""}
  ${painel()}
  <div class="equipe-barra"><nav class="equipe-segmentos" aria-label="Como ver a equipe"><a href="#">Pessoas</a><a href="#" aria-current="true">Responsabilidades</a></nav></div>
  <section class="equipe-nivel pt-resp"><h2>Do Processo</h2><p class="ajuda">Vale para todos os Editais deste Processo. <span class="pt-marca responsavel">Responsável</span> é quem foi designado aqui; os demais nomes podem agir pelo papel que têm na unidade.</p>
    <dl><div><dt>Presidência</dt><dd><p>${esc(C.presidencia)} <button type="button" class="pt-ligacao" data-acao="porque" data-n="${esc(C.presidencia)}">por quê?</button></p></dd><dd class="equipe-linha-acao"><a href="#">Alterar a presidência</a></dd></div>
    ${Object.keys(RESP).map(linha).join("")}</dl></section>
  <section class="equipe-nivel"><h2>De cada Etapa do Edital ${C.edital}</h2><p class="ajuda">Quem avalia. Não muda nesta proposta.</p>
    <dl>${C.etapas.map((e) => `<div><dt>${esc(e[0])}</dt><dd>${lista(e[1].map(esc))}</dd><dd class="equipe-linha-acao"><a href="#">Designar avaliadores</a></dd></div>`).join("")}</dl></section>
  <details class="papeis-concediveis"><summary>Quem pode trabalhar neste Processo (${new Set([...eq, ...designadas, ...unidade]).size} pessoas)</summary><dl>
    <dt>Designadas só para este Processo (${designadas.length})</dt><dd>${designadas.length ? lista(designadas.map(esc)) : "Ninguém."} ${designadas.length ? "Perdem o acesso quando o Processo terminar." : ""}</dd>
    <dt>Comissão (${eq.length})</dt><dd>${lista(eq.map(esc))}. Veem só este Processo, enquanto ele durar.</dd>
    <dt>Pelo papel na unidade (${unidade.length})</dt><dd>${unidade.length ? `${lista(unidade.map(esc))}. Alcançam todos os Processos da unidade; quem muda isso é a administração de acessos.` : "Ninguém tem papel de Edital, publicação ou recursos nesta unidade."}</dd></dl></details>
  <section class="quem-atua"><h2>Como a homologação aparece para cada pessoa</h2><p class="ajuda">Poder e responder são coisas diferentes. A designação no Processo é o que diz quem responde; nada mais é gravado.</p>${atividades()}</section>`;
}

function desenhar(foco) {
  app.innerHTML = pagina();
  identificar(...ATORES[E.ator]);
  $(".unidade-ativa strong").textContent = C.unidade === "Cefor" ? "Centro de Referência em Formação e em Educação a Distância" : "Campus Modelo (unidade fictícia)";
  const alvo = foco && $(foco);
  if (alvo) { alvo.focus(); alvo.scrollIntoView({ block: "nearest" }); }
}
document.addEventListener("click", (e) => {
  const a = e.target.closest("[data-acao]");
  if (!a) return;
  e.preventDefault();
  const acao = a.dataset.acao;
  E.erro = "";
  if (acao === "cenario" || acao === "ator") {
    if (acao === "cenario") { E.cenario = a.dataset.v; C = JSON.parse(JSON.stringify(CENARIOS[E.cenario])); } else E.ator = a.dataset.v;
    a.parentElement.querySelectorAll("a").forEach((x) => x.toggleAttribute("aria-current", x === a));
    E.painel = null; E.feito = ""; return desenhar();
  }
  if (acao === "fechar") { E.painel = null; return desenhar(); }
  if (acao === "porque") { E.painel = { tipo: "porque", n: a.dataset.n }; E.feito = ""; return desenhar("#painel"); }
  if (acao === "designar") { E.painel = { tipo: "designar", k: a.dataset.k }; E.feito = ""; return desenhar("#painel"); }
  if (acao === "retirar") { E.painel = { tipo: "retirar", k: a.dataset.k, n: a.dataset.n }; E.feito = ""; return desenhar("#painel"); }
  const p = E.painel, r = p && RESP[p.k];
  if (acao === "confirmar-retirada") {
    C.designados[p.k] = C.designados[p.k].filter((n) => n !== p.n);
    E.feito = `${esc(p.n)} não responde mais por ${r.nome.toLowerCase()} neste Processo. Vale na próxima ação da pessoa.`; E.painel = null; return desenhar(".sucesso");
  }
  if (acao === "confirmar-designacao") {
    if (!p.n) { E.erro = "Escolha a pessoa."; return desenhar("#quem"); }
    if (p.n === eu()) { E.erro = "Ninguém designa a si mesmo. Peça a outra pessoa que possa designar."; return desenhar("#quem"); }
    if (E.ator === "acessos" && !(p.ato || "").trim()) { E.erro = "Informe a portaria ou o ato que designa. Vai à trilha, com o seu nome e a data."; return desenhar("#ato"); }
    (C.designados[p.k] = C.designados[p.k] || []).push(p.n);
    E.feito = `${esc(p.n)} responde por ${r.nome.toLowerCase()} neste Processo. Vale na próxima ação da pessoa, e termina com o Processo.`; E.painel = null; return desenhar(".sucesso");
  }
});
document.addEventListener("change", (e) => { if (e.target.id === "quem") { E.painel.n = e.target.value; E.erro = ""; desenhar("#quem"); } });
document.addEventListener("input", (e) => { if (e.target.id === "ato") E.painel.ato = e.target.value; });
desenhar();
