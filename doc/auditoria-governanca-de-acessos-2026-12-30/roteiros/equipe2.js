// Protótipo da Equipe do Processo, 2ª rodada (auditoria de 30/12/2026).
// A tabela da 250 ganha a comissão e as quatro responsabilidades como colunas, ao lado das Etapas:
// uma pessoa recebe tudo numa linha, uma responsabilidade vai a várias pessoas numa coluna, e tudo
// é conferido e gravado de uma vez.
const RESP = [
  ["elaborador", "Elabora", "elaborar o Edital e as Retificações", "elaboração"],
  ["homologador", "Homologa", "homologar o Edital e as Retificações", "controle"],
  ["publicador", "Publica", "publicar o Edital, as Retificações e os resultados", "controle"],
  ["julgador", "Julga recursos", "julgar os recursos", "controle"],
];
const NOME = Object.fromEntries(RESP.map((r) => [r[0], r[1]]));
const ATORES = {
  gestor: { nome: "Helena Prado", papel: "Gestor", comissao: true, etapas: true, elaboracao: true, controle: true },
  presidente: { nome: "João da Silva", papel: "Preside a comissão", comissao: true, etapas: true, elaboracao: true, controle: false },
  acessos: { nome: "Dora Almeida", papel: "Administrador de acessos da unidade", comissao: false, etapas: false, elaboracao: true, controle: true },
};
const p = (n, email, com, resp, uni, etapas) => ({ n, email, com, resp, uni, etapas });
const CENARIOS = {
  campus: {
    unidade: "Campus Modelo (unidade fictícia)", processo: ["PS-2027-014", "Técnico em Informática — vagas remanescentes"], edital: "14/2027",
    ato: "Portaria nº 64/2027, do Diretor-Geral", etapas: ["Análise documental", "Entrevista"],
    pessoas: [
      p("João da Silva", "joao.silva@exemplo.test", "presidente", ["elaborador"], [], ["Entrevista"]),
      p("Ana Costa", "ana.costa@exemplo.test", "membro", [], [], ["Análise documental", "Entrevista"]),
      p("Lia Moura", "lia.moura@exemplo.test", "membro", [], [], ["Análise documental"]),
      p("Pedro Lima", "pedro.lima@exemplo.test", "", ["homologador"], [], []),
      p("Carlos Braga", "carlos.braga@exemplo.test", "", ["julgador"], [], []),
    ],
  },
  cefor: {
    unidade: "Centro de Referência em Formação e em Educação a Distância", processo: ["PS-2027-001", "Tutores a distância — Informática na Educação"], edital: "01/2027",
    ato: "", etapas: ["Prova objetiva", "Análise de títulos", "Entrevista"],
    pessoas: [
      p("Marta Azevedo", "marta.azevedo@exemplo.test", "presidente", [], ["homologador"], ["Entrevista"]),
      p("Júlia Campos", "julia.campos@exemplo.test", "membro", [], [], ["Prova objetiva", "Análise de títulos", "Entrevista"]),
      p("Rui Tavares", "rui.tavares@exemplo.test", "membro", [], ["homologador"], ["Prova objetiva", "Análise de títulos"]),
      p("Maria Souza", "maria.souza@exemplo.test", "", [], ["elaborador"], []),
      p("Bianca Lopes", "bianca.lopes@exemplo.test", "", [], ["elaborador"], []),
      p("Pedro Lima", "pedro.lima@exemplo.test", "", [], ["homologador"], []),
      p("Lia Moura", "lia.moura@exemplo.test", "", [], ["homologador"], []),
      p("André Paiva", "andre.paiva@exemplo.test", "", [], ["homologador"], []),
      p("Paulo Nery", "paulo.nery@exemplo.test", "", [], ["publicador"], []),
      p("Joana Freire", "joana.freire@exemplo.test", "", [], ["julgador"], []),
      p("Carlos Braga", "carlos.braga@exemplo.test", "", [], ["julgador"], []),
    ],
  },
  hibrido: {
    unidade: "Campus Modelo (unidade fictícia)", processo: ["PS-2027-021", "Professores substitutos — Matemática"], edital: "21/2027",
    ato: "Portaria nº 71/2027, do Diretor-Geral", etapas: ["Prova de desempenho didático", "Análise de títulos"],
    pessoas: [
      p("João da Silva", "joao.silva@exemplo.test", "presidente", ["elaborador"], [], []),
      p("Ana Costa", "ana.costa@exemplo.test", "membro", [], [], ["Prova de desempenho didático", "Análise de títulos"]),
      p("Carlos Braga", "carlos.braga@exemplo.test", "", ["julgador"], [], []),
      p("Pedro Lima", "pedro.lima@exemplo.test", "", [], ["homologador"], []),
      p("Maria Souza", "maria.souza@exemplo.test", "", [], ["publicador"], []),
    ],
  },
};
const OUTRAS = [["Bruno Farias", "bruno.farias@exemplo.test"], ["Clara Meireles", "clara.meireles@exemplo.test"], ["Diego Amaral", "diego.amaral@exemplo.test"], ["Diego Amaral", "diego.amaral2@exemplo.test"]];
const E = { cenario: "campus", ator: "gestor", painel: null, vista: "pessoas", feito: "", erro: "", abertaUnidade: false, ato: "" };
const copia = (x) => JSON.parse(JSON.stringify(x));
let C, BASE;
function carregar() { C = copia(CENARIOS[E.cenario]); BASE = copia(C.pessoas); E.ato = ""; }
carregar();
const app = $("#app");
const A = () => ATORES[E.ator];
const primeiro = (n) => esc(n.split(" ")[0]);
const naEquipe = (x) => x.com || x.resp.length || x.etapas.length;
const base = (x) => BASE.find((b) => b.email === x.email) || { com: "", resp: [], etapas: [], uni: x.uni };
const mudou = (x, tipo, k) => (tipo === "com" ? base(x).com !== x.com : base(x)[tipo].includes(k) !== x[tipo].includes(k));
const homonimo = (x) => C.pessoas.concat(OUTRAS.map((o) => ({ n: o[0] }))).filter((y) => y.n === x.n).length > 1;

// Quem pode mexer em quê. A recusa diz a quem pedir.
function podeMexer(tipo, k, x) {
  const a = A();
  if (x && x.n === a.nome && tipo === "resp") return "Ninguém designa a si mesmo.";
  if (tipo === "com") return a.comissao ? "" : "A comissão é de quem conduz o Processo.";
  if (tipo === "etapas") return a.etapas ? "" : "As Etapas são de quem conduz o Processo.";
  const natureza = RESP.find((r) => r[0] === k)[3];
  if (natureza === "elaboração") return a.elaboracao ? "" : "";
  return a.controle ? "" : "Quem integra a comissão não escolhe quem a controla. Peça à gestão ou à administração de acessos.";
}

function mudancas() {
  // Uma linha por pessoa, com tudo o que muda nela.
  return C.pessoas.map((x) => {
    const b = base(x), f = [];
    if (b.com !== x.com) f.push(x.com ? `passa a ${x.com === "presidente" ? "presidir a comissão" : "integrar a comissão"}` : "deixa a comissão");
    RESP.forEach(([k, nome]) => {
      if (x.resp.includes(k) && !b.resp.includes(k)) f.push(`passa a responder por: ${nome.toLowerCase()}${x.uni.includes(k) ? " (já podia, pela unidade)" : ", só neste Processo"}`);
      if (!x.resp.includes(k) && b.resp.includes(k)) f.push(`deixa de responder por: ${nome.toLowerCase()}${x.uni.includes(k) ? " (continua podendo, pela unidade)" : ""}`);
    });
    const entra = x.etapas.filter((e) => !b.etapas.includes(e)), sai = b.etapas.filter((e) => !x.etapas.includes(e));
    if (entra.length) f.push(`passa a avaliar em ${lista(entra)}`);
    if (sai.length) f.push(`deixa de avaliar em ${lista(sai)}`);
    return { x, f, n: f.length };
  }).filter((m) => m.n);
}
const total = () => mudancas().reduce((s, m) => s + m.n, 0);
const tocouControle = () => C.pessoas.some((x) => RESP.some(([k, , , nat]) => nat === "controle" && mudou(x, "resp", k)));

function avisos() {
  const a = [];
  C.pessoas.forEach((x) => {
    if (x.resp.includes("julgador") && x.etapas.length) a.push(`${esc(x.n)} julga recursos e avalia em ${lista(x.etapas)}: fica impedida nos recursos contra avaliação que fez. O impedimento é conferido recurso a recurso.`);
    if (["elaborador", "homologador", "publicador"].every((k) => x.resp.includes(k) || x.uni.includes(k))) a.push(`${esc(x.n)} pode elaborar, homologar e publicar. Num mesmo Edital, não conclui os três atos: outra pessoa participa.`);
  });
  return a;
}
function pendencias() {
  const f = [];
  if (!C.pessoas.some((x) => x.com === "presidente")) f.push(["Ninguém preside a comissão", "Sem presidência, a gestão da unidade responde pela condução."]);
  RESP.forEach(([k, nome, faz]) => { if (!C.pessoas.some((x) => x.resp.includes(k) || x.uni.includes(k))) f.push([`Ninguém pode ${faz.split(" ")[0]} neste Processo`, k === "julgador" ? "Os recursos ficariam sem decisão." : "O Edital não chega a ser publicado."]); });
  C.etapas.forEach((e) => { if (!C.pessoas.some((x) => x.etapas.includes(e))) f.push([`${e}: sem avaliador designado`, ""]); });
  return f;
}

function celulaResp(x, i, [k, nome]) {
  const recusa = podeMexer("resp", k, x), marcado = x.resp.includes(k), uni = x.uni.includes(k);
  return `<td class="marca${mudou(x, "resp", k) ? " mudou" : ""}" data-etapa="${nome}"><label data-nome="${nome}"${recusa ? ` title="${esc(recusa)}"` : ""}>
    <input type="checkbox" data-i="${i}" data-tipo="resp" data-k="${k}" ${marcado ? "checked" : ""} ${recusa ? "disabled" : ""} aria-label="${esc(x.n)} responde por: ${nome.toLowerCase()}">
    ${uni ? '<span class="pt-uni" title="Já pode, pelo papel na unidade">unidade</span>' : ""}</label></td>`;
}
function linha(x, i) {
  const rc = podeMexer("com", "", x), re = podeMexer("etapas", "", x);
  return `<tr${x.com === "presidente" ? " data-preside" : ""}><th scope="row"><a href="#" data-acao="pessoa" data-i="${i}" aria-label="Participação de ${esc(x.n)}, ${esc(x.email)}">${esc(x.n)}</a>${homonimo(x) ? ` <small class="equipe-homonimo">${esc(x.email)}</small>` : ""}
      ${x.com === "presidente" ? '<span class="situacao s-PRESIDENTE">Presidente</span>' : ""}</th>
    <td class="pt-com${mudou(x, "com") ? " mudou" : ""}"><select data-i="${i}" data-tipo="com" ${rc ? `disabled title="${esc(rc)}"` : ""} aria-label="Participação de ${esc(x.n)} na comissão">
      <option value="" ${x.com ? "" : "selected"}>Não integra</option><option value="membro" ${x.com === "membro" ? "selected" : ""}>Membro</option><option value="presidente" ${x.com === "presidente" ? "selected" : ""}>Presidente</option></select></td>
    ${RESP.map((r) => celulaResp(x, i, r)).join("")}
    ${C.etapas.map((e) => `<td class="marca${mudou(x, "etapas", e) ? " mudou" : ""}" data-etapa="${esc(e)}"><label data-nome="${esc(e)}"><input type="checkbox" data-i="${i}" data-tipo="etapas" data-k="${esc(e)}" ${x.etapas.includes(e) ? "checked" : ""} ${re || !x.com ? "disabled" : ""} ${!x.com && !re ? 'title="Só quem integra a comissão avalia."' : ""} aria-label="${esc(x.n)} avalia em ${esc(e)}"></label></td>`).join("")}</tr>`;
}

function tabela() {
  const todas = C.pessoas.map((x, i) => [x, i]);
  const equipe = todas.filter(([x]) => naEquipe(x)), unidade = todas.filter(([x]) => !naEquipe(x));
  const colunas = 2 + RESP.length + C.etapas.length;
  const cabeca = `<thead><tr><th scope="col">Pessoa</th><th scope="col">Comissão</th>
    ${RESP.map(([k, nome, , nat]) => { const quem = C.pessoas.filter((x) => x.resp.includes(k) || x.uni.includes(k)).length; return `<th scope="col" class="equipe-etapa pt-col-resp"><span>${nome}</span><small class="${quem ? "equipe-certo" : "equipe-falta"}"><span aria-hidden="true">${quem ? "✓" : "!"}</span> ${quem} ${quem === 1 ? "pode" : "podem"}</small>
      <span class="equipe-na-coluna">${podeMexer("resp", k) ? "" : `<a href="#" data-acao="varias" data-k="${k}" aria-label="Escolher várias pessoas para: ${nome.toLowerCase()}">Várias</a>`}</span></th>`; }).join("")}
    ${C.etapas.map((e) => `<th scope="col" class="equipe-etapa"><span>${esc(e)}</span><small>Etapa</small></th>`).join("")}</tr></thead>`;
  const grupo = unidade.length ? `<tr class="pt-grupo-da-unidade"><td colspan="${colunas}"><button type="button" class="pt-ligacao" data-acao="unidade" aria-expanded="${E.abertaUnidade}">${E.abertaUnidade ? "Recolher" : "Mostrar"} ${unidade.length} ${unidade.length > 1 ? "pessoas que já podem" : "pessoa que já pode"} agir aqui pelo papel na unidade</button>
    <span class="pt-tambem">Não precisam ser incluídas. Marque só se alguma for responder por este Processo.</span></td></tr>${E.abertaUnidade ? unidade.map(([x, i]) => linha(x, i)).join("") : ""}` : "";
  return `<div class="equipe-moldura" tabindex="0" role="region" aria-label="Quem faz o quê neste Processo"><table class="equipe-matriz pt-matriz2">
    <caption class="oculto">Marque a participação e as responsabilidades de cada pessoa</caption>${cabeca}<tbody>${equipe.map(([x, i]) => linha(x, i)).join("")}${grupo}</tbody></table></div>
    <p class="ajuda"><span class="pt-uni">unidade</span> a pessoa já pode, pelo papel que tem na unidade: marcar não muda o que ela pode, diz que é ela quem responde por este Processo. Caixa apagada: a mudança não é de quem está olhando; passe o cursor para ver a quem pedir.</p>`;
}

function barra() {
  const n = total();
  return `<div class="equipe-salvar pt-barra"><span data-mudancas role="status" aria-live="polite">${n ? `${n} ${n > 1 ? "mudanças" : "mudança"} por salvar` : ""}</span>
    ${n ? '<button type="button" class="botao" data-acao="conferir">Conferir atribuições</button> <button type="button" class="acao" data-acao="desfazer">Desfazer</button>' : '<span class="ajuda">Marque na tabela, ou abra uma pessoa pelo nome. Nada é gravado antes da conferência.</span>'}</div>`;
}

function painel() {
  const q = E.painel;
  if (!q) return "";
  if (q.tipo === "pessoa") {
    const x = C.pessoas[q.i], rc = podeMexer("com", "", x), re = podeMexer("etapas", "", x);
    const radio = (v, rotulo) => `<label><input type="radio" name="pcom" data-i="${q.i}" data-tipo="com" value="${v}" ${x.com === v ? "checked" : ""} ${rc ? "disabled" : ""}> ${rotulo}</label>`;
    return `<section class="pt-painel" id="painel" tabindex="-1"><h2>Participação de ${esc(x.n)}</h2><p class="sub">${esc(x.email)}</p>
      <fieldset class="pt-onde"><legend>Na comissão</legend>${radio("presidente", "Presidente")}${radio("membro", "Membro")}${radio("", "Não integra a comissão")}${rc ? `<p class="ajuda">${rc}</p>` : ""}</fieldset>
      <fieldset class="pt-grupo"><legend>Responsabilidades neste Processo</legend>${RESP.map(([k, nome, faz]) => { const r = podeMexer("resp", k, x); return `<div class="pt-papel${r ? " fora" : ""}"><input type="checkbox" id="pr-${k}" data-i="${q.i}" data-tipo="resp" data-k="${k}" ${x.resp.includes(k) ? "checked" : ""} ${r ? "disabled" : ""}>
        <label for="pr-${k}">${nome}</label>${x.uni.includes(k) ? '<span class="pt-uni">unidade</span>' : ""}<p class="pt-desc">${faz[0].toUpperCase() + faz.slice(1)} deste Processo.${x.uni.includes(k) ? " Já pode, pela unidade: marcar diz que responde por este Processo." : ""}${r ? ` ${r}` : ""}</p></div>`; }).join("")}</fieldset>
      <fieldset class="pt-grupo"><legend>Atuação nas Etapas do Edital ${C.edital}</legend>${C.etapas.map((e, j) => `<div class="pt-papel"><input type="checkbox" id="pe-${j}" data-i="${q.i}" data-tipo="etapas" data-k="${esc(e)}" ${x.etapas.includes(e) ? "checked" : ""} ${re || !x.com ? "disabled" : ""}><label for="pe-${j}">${esc(e)}</label></div>`).join("")}
        ${!x.com ? '<p class="ajuda">Só quem integra a comissão avalia.</p>' : re ? `<p class="ajuda">${re}</p>` : ""}</fieldset>
      <p class="salvar"><a class="botao" href="#" data-acao="fechar">Pronto</a> <span class="ajuda">As escolhas entram nas mudanças por salvar, com as das outras pessoas.</span></p></section>`;
  }
  if (q.tipo === "varias") {
    const [k, nome, faz] = RESP.find((r) => r[0] === q.k);
    const item = (x, i) => `<div class="pt-papel"><input type="checkbox" id="pv-${i}" data-i="${i}" data-tipo="resp" data-k="${k}" ${x.resp.includes(k) ? "checked" : ""} ${podeMexer("resp", k, x) ? "disabled" : ""}><label for="pv-${i}">${esc(x.n)}</label>${x.uni.includes(k) ? '<span class="pt-uni">unidade</span>' : ""}<p class="pt-desc">${esc(x.email)}${x.com ? ` · ${x.com} da comissão` : ""}${k === "julgador" && x.etapas.length ? ` · avalia em ${lista(x.etapas)}: impedida nos recursos contra avaliação que fez` : ""}</p></div>`;
    return `<section class="pt-painel" id="painel" tabindex="-1"><h2>Quem responde por: ${nome.toLowerCase()}</h2><p class="ajuda">Marque quantas pessoas quiser. Elas passam a ${faz} deste Processo, e só dele.</p>
      <fieldset class="pt-grupo"><legend>Pessoas</legend>${C.pessoas.map(item).join("")}</fieldset>
      <p class="salvar"><a class="botao" href="#" data-acao="fechar">Pronto</a> <a class="acao" href="#" data-acao="adicionar">Adicionar outra pessoa</a></p></section>`;
  }
  if (q.tipo === "adicionar") {
    return `<section class="pt-painel" id="painel" tabindex="-1"><h2>Adicionar pessoas</h2><p class="ajuda">Como hoje: procure, ou cole a lista de e-mails da portaria. Aqui, escolha entre as que a busca achou.</p>
      <fieldset class="pt-grupo"><legend>Achadas</legend>${OUTRAS.map((o, j) => `<div class="pt-papel"><input type="checkbox" id="pa-${j}" data-novo="${j}" ${(q.novos || []).includes(j) ? "checked" : ""}><label for="pa-${j}">${esc(o[0])}</label><p class="pt-desc">${esc(o[1])}</p></div>`).join("")}</fieldset>
      <fieldset class="pt-onde"><legend>Todas entram como</legend><label><input type="radio" name="acom" value="membro" ${q.com !== "" ? "checked" : ""}> Membro da comissão</label><label><input type="radio" name="acom" value="" ${q.com === "" ? "checked" : ""}> Sem integrar a comissão</label><p class="ajuda">A presidência e as responsabilidades se marcam depois, na tabela: ninguém vem marcado para presidir.</p></fieldset>
      <p class="salvar"><button type="button" class="botao" data-acao="incluir">Incluir na tabela</button> <a class="acao" href="#" data-acao="fechar">Cancelar</a></p></section>`;
  }
  // conferir
  const ms = mudancas(), av = avisos(), pend = pendencias(), exigeAto = tocouControle();
  return `<section class="pt-painel" id="painel" tabindex="-1"><h2>Confira antes de gravar</h2>
    ${E.erro ? `<p class="erro" role="alert">${E.erro}</p>` : ""}
    <section class="consequencias"><h3>O que muda, pessoa por pessoa</h3><dl class="dados-do-ato pt-conf">${ms.map((m) => `<dt>${esc(m.x.n)}<span class="detalhe-da-pessoa">${esc(m.x.email)}</span></dt><dd><ul class="pt-lista-simples">${m.f.map((f) => `<li>${f}</li>`).join("")}</ul></dd>`).join("")}</dl></section>
    ${av.length ? `<div class="aviso" role="status"><p><strong>Para saber antes:</strong></p><ul>${av.map((t) => `<li>${t}</li>`).join("")}</ul></div>` : ""}
    ${pend.length ? `<div class="aviso" role="status"><p><strong>Continua faltando:</strong></p><ul>${pend.map((t) => `<li>${t[0]}. ${t[1]}</li>`).join("")}</ul></div>` : ""}
    <section class="consequencias"><h3>Consequência</h3><ul><li>Tudo é gravado junto: ou todas as ${total()} mudanças, ou nenhuma. A trilha guarda um registro para cada uma.</li>
      <li>Vale na próxima ação de cada pessoa. O que é só deste Processo termina com ele, sem ninguém retirar.</li><li>Nenhuma avaliação muda de pessoa aqui: isso continua na distribuição.</li></ul></section>
    <p class="campo"><label for="ato">Portaria ou ato que designa${exigeAto ? ' <span class="obrigatorio" aria-hidden="true">*</span>' : " (opcional)"}</label><input id="ato" type="text" value="${esc(E.ato || C.ato)}" aria-describedby="aj-ato">
      <span class="ajuda" id="aj-ato">${exigeAto ? "Obrigatório quando se escolhe quem homologa, publica ou julga." : "O próprio Processo é o motivo. Informe o ato, se houver."}</span></p>
    <p class="salvar"><button type="button" class="botao" data-acao="gravar">Gravar as ${total()} mudanças</button> <a class="acao" href="#" data-acao="fechar">Voltar e corrigir</a></p></section>`;
}

function responsabilidades() {
  const quem = (k) => { const d = C.pessoas.filter((x) => x.resp.includes(k)), u = C.pessoas.filter((x) => x.uni.includes(k) && !x.resp.includes(k));
    return (d.length ? d.map((x) => `<p><span class="pt-marca responsavel">Responsável</span> ${esc(x.n)}${x.uni.includes(k) ? ' <span class="pt-tambem">também pela unidade</span>' : ' <span class="pt-tambem">só neste Processo</span>'}</p>`).join("") : "")
      + (u.length ? `<p class="pt-tambem">${d.length ? "Também podem" : "Podem"}, pelo papel na unidade: ${lista(u.map((x) => esc(x.n)))}.${d.length ? "" : " Ninguém responde por este Processo em particular."}</p>` : "")
      + (!d.length && !u.length ? '<p><span class="equipe-falta"><span aria-hidden="true">!</span> Ninguém</span></p>' : ""); };
  const pres = C.pessoas.filter((x) => x.com === "presidente").map((x) => esc(x.n));
  return `<section class="equipe-nivel pt-resp"><h2>Do Processo</h2><dl><div><dt>Presidência</dt><dd><p>${pres.length ? lista(pres) : '<span class="equipe-falta">! Ninguém</span>'}</p></dd><dd></dd></div>
    ${RESP.map(([k, nome]) => `<div><dt>${nome}</dt><dd>${quem(k)}</dd><dd class="equipe-linha-acao">${podeMexer("resp", k) ? "" : `<a href="#" data-acao="varias" data-k="${k}">Escolher pessoas</a>`}</dd></div>`).join("")}</dl></section>
    <section class="equipe-nivel"><h2>De cada Etapa do Edital ${C.edital}</h2><dl>${C.etapas.map((e) => `<div><dt>${esc(e)}</dt><dd>${lista(C.pessoas.filter((x) => x.etapas.includes(e)).map((x) => esc(x.n))) || '<span class="equipe-fraco">Ninguém designado</span>'}</dd><dd></dd></div>`).join("")}</dl></section>`;
}

function pagina() {
  trilha([["Processos Seletivos"], [C.processo[0]], ["Equipe"]]);
  const pend = pendencias(), eq = C.pessoas.filter(naEquipe);
  return `<header class="equipe-topo"><h1>Equipe do Processo</h1><p class="sub">${esc(C.processo[1])} — <span class="codigo">${C.processo[0]}</span></p>
    <p class="equipe-numeros">${eq.length} pessoas · ${C.etapas.length} Etapas · ${pend.length ? `${pend.length} ${pend.length > 1 ? "pendências" : "pendência"}` : "equipe pronta"}${C.ato ? ` · ${esc(C.ato)}` : ""}</p>
    <p class="equipe-acoes">${A().comissao ? '<a class="botao" href="#" data-acao="adicionar">Adicionar pessoas</a> <a class="botao secundario" href="#">Reaproveitar equipe</a>' : ""}</p></header>
  ${E.feito ? `<div class="sucesso" role="status"><p>${E.feito}</p></div>` : ""}
  ${pend.length ? `<ul class="equipe-prontidao">${pend.map((i) => `<li><span><span class="equipe-sinal grave" aria-hidden="true">!</span>${i[0]} <small>${i[1]}</small></span></li>`).join("")}</ul>` : ""}
  ${painel()}
  <div class="equipe-barra"><nav class="equipe-segmentos" aria-label="Como ver a equipe"><a href="#" data-acao="vista" data-v="pessoas" ${E.vista === "pessoas" ? 'aria-current="true"' : ""}>Pessoas</a><a href="#" data-acao="vista" data-v="resp" ${E.vista === "resp" ? 'aria-current="true"' : ""}>Responsabilidades</a></nav></div>
  ${E.vista === "pessoas" ? tabela() + barra() : responsabilidades() + barra()}`;
}

function desenhar(foco) {
  app.innerHTML = pagina();
  identificar(A().nome, A().papel, "Processos Seletivos");
  $(".unidade-ativa strong").textContent = C.unidade;
  const alvo = foco && $(foco);
  if (alvo) { alvo.focus({ preventScroll: foco.startsWith("[data-i") }); if (!foco.startsWith("[data-i")) alvo.scrollIntoView({ block: "nearest" }); }
}
const seletor = (t) => `[data-i="${t.dataset.i}"][data-tipo="${t.dataset.tipo}"]${t.dataset.k ? `[data-k="${t.dataset.k}"]` : ""}`;
document.addEventListener("change", (e) => {
  const t = e.target;
  if (t.dataset.novo !== undefined) { const q = E.painel; q.novos = q.novos || []; const j = +t.dataset.novo; t.checked ? q.novos.push(j) : q.novos.splice(q.novos.indexOf(j), 1); return; }
  if (t.name === "acom") { E.painel.com = t.value; return; }
  if (t.dataset.i === undefined) return;
  const x = C.pessoas[+t.dataset.i], tipo = t.dataset.tipo;
  E.feito = "";
  if (tipo === "com") {
    // Uma presidência por comissão: marcar outra pessoa tira a marca da anterior, e a tela diz.
    if (t.value === "presidente") C.pessoas.forEach((y) => { if (y !== x && y.com === "presidente") y.com = "membro"; });
    x.com = t.value; if (!x.com) x.etapas = [];
  } else { const k = t.dataset.k; t.checked ? x[tipo].push(k) : x[tipo].splice(x[tipo].indexOf(k), 1); }
  desenhar(E.painel ? null : seletor(t));
});
document.addEventListener("input", (e) => { if (e.target.id === "ato") E.ato = e.target.value; });
document.addEventListener("click", (e) => {
  const a = e.target.closest("[data-acao]");
  if (!a) return;
  e.preventDefault();
  const acao = a.dataset.acao; E.erro = "";
  if (acao === "cenario" || acao === "ator") {
    if (acao === "cenario") { E.cenario = a.dataset.v; carregar(); } else E.ator = a.dataset.v;
    a.parentElement.querySelectorAll("a").forEach((x) => x.toggleAttribute("aria-current", x === a));
    E.painel = null; E.feito = ""; E.abertaUnidade = false; return desenhar();
  }
  if (acao === "vista") { E.vista = a.dataset.v; return desenhar(); }
  if (acao === "unidade") { E.abertaUnidade = !E.abertaUnidade; return desenhar("[data-acao=unidade]"); }
  if (acao === "fechar") { E.painel = null; return desenhar(".pt-barra"); }
  if (acao === "desfazer") { C.pessoas = copia(BASE); return desenhar(".pt-barra"); }
  if (acao === "pessoa") { E.painel = { tipo: "pessoa", i: +a.dataset.i }; return desenhar("#painel"); }
  if (acao === "varias") { E.painel = { tipo: "varias", k: a.dataset.k }; E.abertaUnidade = true; return desenhar("#painel"); }
  if (acao === "adicionar") { E.painel = { tipo: "adicionar", novos: [], com: "membro" }; return desenhar("#painel"); }
  if (acao === "incluir") {
    const q = E.painel;
    (q.novos || []).forEach((j) => { if (!C.pessoas.some((x) => x.email === OUTRAS[j][1])) C.pessoas.splice(C.pessoas.filter(naEquipe).length, 0, p(OUTRAS[j][0], OUTRAS[j][1], q.com === "" ? "" : "membro", [], [], [])); });
    // Quem entra sem integrar a comissão precisa de ao menos uma responsabilidade para ficar na equipe.
    E.painel = null; E.abertaUnidade = true; return desenhar(".pt-barra");
  }
  if (acao === "conferir") { E.painel = { tipo: "conferir" }; return desenhar("#painel"); }
  if (acao === "gravar") {
    if (tocouControle() && !(E.ato || C.ato).trim()) { E.erro = "Informe a portaria ou o ato que designa quem homologa, publica ou julga. Vai à trilha, com o seu nome e a data."; return desenhar("#ato"); }
    const n = total(), quantas = mudancas().length;
    BASE = copia(C.pessoas); if (E.ato.trim()) C.ato = E.ato.trim();
    E.feito = `${n} ${n > 1 ? "mudanças gravadas juntas" : "mudança gravada"}, para ${quantas} ${quantas > 1 ? "pessoas" : "pessoa"}. Valem na próxima ação de cada uma.`; E.painel = null; return desenhar(".sucesso");
  }
});
desenhar();
