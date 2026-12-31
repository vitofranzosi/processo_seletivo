// Protótipo da concessão de várias responsabilidades numa operação (auditoria de 30/12/2026).
// Frente A: só a unidade, como hoje. Frente B: a mesma tela, com "onde vale".
const UNIDADE = "Centro de Referência em Formação e em Educação a Distância";
const EU = "Dora Almeida";
const HOJE = "30/12/2026";
const PROCESSOS = {
  p1: ["PS-2027-001", "Tutores a distância — Informática na Educação"],
  p2: ["PS-2027-002", "Especialização em Docência — ingresso 2027/1"],
  p3: ["PS-2027-003", "Professores formadores UAB"],
};
// Os nomes e as frases são os do catálogo real (`interface/identidade.py`).
const PAPEIS = {
  elaborador: ["Elaborador", "Redige Editais e Retificações e os envia para homologação, e escreve os comunicados do Edital.", true],
  homologador: ["Homologador", "Confere e homologa Editais e Retificações antes da publicação.", true],
  publicador: ["Publicador", "Publica Editais, Retificações, resultados e comunicados do Edital, e avisa os candidatos.", true],
  gestor: ["Gestor", "Conduz os Processos da unidade: abre e encerra, constitui comissões, consulta inscrições, suspende e retoma as inscrições de um Edital e mantém as autoridades.", false],
  julgador: ["Julgador de recursos", "Julga os recursos interpostos pelos candidatos.", true],
  formalizacao: ["Formalização", "Consulta e exporta os documentos dos aptos para formalização nos Editais em que foi designado.", false],
  exportador: ["Exportador de matrículas", "Exporta o arquivo de matrículas dos convocados.", false],
  apoio: ["Apoio ao atendimento", "Consulta o que o GPS registrou de quem escreveu pedindo ajuda, para responder ao e-mail do Edital, e registra o pedido de quem perdeu o acesso à conta.", false],
  captacao: ["Captação", "Acompanha, na central de captação, as inscrições em andamento da unidade.", false],
  comunicacao: ["Comunicação", "Gera os textos e a peça de divulgação dos Editais publicados.", false],
  auditor: ["Auditor", "Consulta a trilha de auditoria dos atos praticados.", false],
};
const GRUPOS = [
  ["Edital e publicação", ["elaborador", "homologador", "publicador"]],
  ["Recursos", ["julgador"]],
  ["Condução dos Processos", ["gestor"]],
  ["Depois da convocação", ["formalizacao", "exportador"]],
  ["Atendimento, captação e divulgação", ["apoio", "captacao", "comunicacao"]],
  ["Consulta", ["auditor"]],
];
const v = (papel, por = "a implantação", em = "02/03/2026", motivo = "Portaria nº 40/2026") => ({ papel, por, em, motivo });
const pessoas = [
  { id: "dora", nome: "Dora Almeida", email: "dora.almeida@exemplo.test", unidade: [], administra: true, processos: [], equipes: [] },
  { id: "helena", nome: "Helena Prado", email: "helena.prado@exemplo.test", unidade: [v("gestor")], processos: [], equipes: [] },
  { id: "maria", nome: "Maria Souza", email: "maria.souza@exemplo.test", unidade: [v("elaborador"), v("publicador")], processos: [], equipes: [] },
  { id: "pedro", nome: "Pedro Lima", email: "pedro.lima@exemplo.test", unidade: [v("homologador")], processos: [],
    equipes: [{ proc: "p1", funcao: "presidente", por: "Helena Prado", em: "10/12/2026" }] },
  { id: "carlos", nome: "Carlos Braga", email: "carlos.braga@exemplo.test", unidade: [v("julgador", "Dora Almeida", "14/09/2026", "Portaria nº 88/2026")],
    processos: [{ proc: "p2", ...v("homologador", "Dora Almeida", "18/12/2026", "Portaria nº 131/2026") }],
    equipes: [{ proc: "p3", funcao: "membro", etapas: "Análise de títulos, Entrevista", por: "Helena Prado", em: "15/12/2026" }],
    formalizacao: "Edital 03/2026 (designado pela presidência em 20/11/2026)" },
  { id: "joao", nome: "João da Silva", email: "joao.silva@exemplo.test", unidade: [], processos: [], equipes: [] },
  { id: "joao2", nome: "João da Silva Neto", email: "joao.neto@exemplo.test", unidade: [], processos: [], equipes: [] },
  { id: "ana", nome: "Ana Costa", email: "ana.costa@exemplo.test", unidade: [], processos: [],
    equipes: [{ proc: "p1", funcao: "membro", etapas: "Prova objetiva", por: "Pedro Lima", em: "12/12/2026" }] },
];
const historico = [
  { quando: "18/12/2026 10:02", texto: "<strong>Dora Almeida</strong> designou <strong>Carlos Braga</strong> Homologador, só no PS-2027-002.", motivo: "Portaria nº 131/2026", soB: true },
  { quando: "14/09/2026 09:15", texto: "<strong>Dora Almeida</strong> concedeu Julgador de recursos a <strong>Carlos Braga</strong>.", motivo: "Portaria nº 88/2026" },
];
const E = { modo: "A", pagina: "lista", listaPor: "pessoa", termo: "", buscou: false, alvo: null, onde: "", proc: "", marcados: new Set(), motivo: "", erro: "", feito: "" };
const app = $("#app");
const pessoa = (id) => pessoas.find((p) => p.id === id);
const nomeDe = (papel) => PAPEIS[papel][0];
const proc = (id) => PROCESSOS[id][0];
const B = () => E.modo === "B";

// O conjunto que a tela está alterando: os papéis da unidade, ou as designações de um Processo.
function atuais(p) {
  if (E.onde === "processo") return p.processos.filter((d) => d.proc === E.proc).map((d) => d.papel);
  return p.unidade.map((x) => x.papel);
}
function diferenca(p) {
  const tem = atuais(p);
  return {
    entra: [...E.marcados].filter((x) => !tem.includes(x)),
    sai: tem.filter((x) => !E.marcados.has(x)),
    fica: tem.filter((x) => E.marcados.has(x)),
  };
}
function marcas(p) {
  const itens = p.unidade.map((x) => `<li class="pt-marca">${nomeDe(x.papel)}</li>`);
  if (p.administra) itens.unshift('<li class="pt-marca">Administrador de acessos da unidade</li>');
  if (B()) p.processos.forEach((d) => itens.push(`<li class="pt-marca processo">${nomeDe(d.papel)} · só ${proc(d.proc)}</li>`));
  return itens.length ? `<ul class="pt-papeis">${itens.join("")}</ul>` : '<span class="pt-vazio">Nenhum papel</span>';
}
const cabecalhoDaPessoa = (p) => `<strong>${esc(p.nome)}</strong><span class="detalhe-da-pessoa">${esc(p.email)}</span>`;

function paginaLista() {
  trilha([["Acessos da unidade"]]);
  const comPapel = pessoas.filter((p) => p.unidade.length || p.administra || (B() && p.processos.length));
  const pelaComissao = pessoas.filter((p) => !p.unidade.length && !p.administra && p.equipes.length);
  return `<h1>Acessos da unidade</h1><p class="sub">${UNIDADE}</p>
  ${E.feito ? `<p class="sucesso" role="status">${E.feito}</p>` : ""}
  <p class="acoes-de-acesso"><a class="botao" href="#" data-acao="buscar">Conceder ou alterar acesso</a>
    <a class="botao secundario" href="#">Editais da formalização</a></p>
  <section class="quem-atua" aria-labelledby="t1"><h2 id="t1">Quem tem papel na unidade</h2>
  <div class="equipe-barra"><nav class="equipe-segmentos" aria-label="Como ver os acessos"><a href="#" data-acao="por" data-v="pessoa" ${E.listaPor === "pessoa" ? 'aria-current="true"' : ""}>Por pessoa</a><a href="#" data-acao="por" data-v="resp" ${E.listaPor === "resp" ? 'aria-current="true"' : ""}>Por responsabilidade</a></nav></div>
  ${E.listaPor === "resp" ? porResponsabilidade() : `<p class="ajuda">Uma linha por pessoa. ${B() ? "Em azul, o que vale só num Processo e termina com ele." : ""}</p>
  <div class="tabela-rolavel"><table><thead><tr><th scope="col">Pessoa</th><th scope="col">Responsabilidades</th><th scope="col"><span class="oculto">Ações</span></th></tr></thead><tbody>
  ${comPapel.map((p) => `<tr class="pt-linha-de-pessoa"><td><strong><a href="#" data-acao="ver" data-id="${p.id}">${esc(p.nome)}</a></strong><span class="detalhe-da-pessoa">${esc(p.email)}</span></td>
    <td>${marcas(p)}</td>
    <td>${p.nome === EU ? '<span class="ajuda">Ninguém altera o próprio acesso.</span>' : `<a class="acao" href="#" data-acao="editar" data-id="${p.id}" aria-label="Alterar as responsabilidades de ${esc(p.nome)}">Alterar</a>`}</td></tr>`).join("")}
  </tbody></table></div>`}</section>
  <section class="quem-atua" aria-labelledby="t2"><h2 id="t2">Quem entra pela comissão</h2>
  <ul>${pelaComissao.map((p) => `<li><a href="#" data-acao="ver" data-id="${p.id}">${esc(p.nome)}</a>: ${p.equipes.map((e) => `${proc(e.proc)}, ${e.funcao}`).join("; ")}. Vê só ${p.equipes.length > 1 ? "esses Processos" : "esse Processo"}.</li>`).join("")}</ul></section>
  <section class="historico-de-acessos" aria-labelledby="t3"><h2 id="t3">Histórico</h2><ol>
  ${historico.filter((h) => B() || !h.soB).map((h) => `<li><span class="quando">${h.quando}</span><span>${h.texto}${h.n > 1 ? ` <span class="pt-marca">${h.n} registros na trilha, uma operação</span>` : ""}</span><span class="motivo">Motivo: ${esc(h.motivo)}</span></li>`).join("")}
  </ol></section>`;
}

function porResponsabilidade() {
  // A mesma informação, lida ao contrário: para cada responsabilidade, quem a tem.
  const linha = (papel) => {
    const naUnidade = pessoas.filter((p) => p.unidade.some((x) => x.papel === papel));
    const soNoProcesso = B() ? pessoas.flatMap((p) => p.processos.filter((d) => d.papel === papel).map((d) => `${esc(p.nome)} <span class="pt-marca processo">só ${proc(d.proc)}</span>`)) : [];
    const nomes = naUnidade.map((p) => `<a href="#" data-acao="ver" data-id="${p.id}">${esc(p.nome)}</a>`);
    const vazio = !nomes.length && !soNoProcesso.length;
    return `<div><dt>${nomeDe(papel)}</dt><dd>${vazio ? '<span class="equipe-fraco">Ninguém</span>' : [...nomes, ...soNoProcesso].join(", ")}</dd><dd class="equipe-linha-acao">${naUnidade.length} na unidade</dd></div>`;
  };
  return `<p class="ajuda">Para responder "quem homologa aqui?". Para mudar, abra a pessoa.</p>${GRUPOS.map(([titulo, chaves]) => `<section class="equipe-nivel pt-resp"><h3>${titulo}</h3><dl>${chaves.map(linha).join("")}</dl></section>`).join("")}`;
}

function paginaBuscar() {
  trilha([["Acessos da unidade", "lista"], ["Conceder ou alterar"]]);
  const termo = E.termo.trim().toLowerCase();
  const achadas = E.buscou && termo.length >= 3 ? pessoas.filter((p) => p.nome !== EU && (p.nome.toLowerCase().includes(termo) || p.email.includes(termo))) : [];
  return `<h1>Conceder ou alterar acesso</h1><p class="sub">${UNIDADE}</p>
  <form class="busca-de-pessoa" role="search" data-form="buscar"><p class="campo"><label for="termo">Nome ou e-mail da pessoa</label>
    <input id="termo" type="search" value="${esc(E.termo)}" autocomplete="off" aria-describedby="aj-termo">
    <span class="ajuda" id="aj-termo">Ao menos 3 letras. Aparecem só pessoas que já entraram com a conta institucional.</span></p>
    <button type="submit" class="botao">Buscar</button></form>
  ${E.buscou ? `<section class="resultado-da-busca" aria-labelledby="res"><h2 id="res">Resultado</h2>
    ${termo.length < 3 ? '<p class="aviso" role="status">Digite ao menos 3 letras do nome ou do e-mail.</p>' : achadas.length ? `<ul>${achadas.map((p) => `<li><form data-form="escolher" data-id="${p.id}"><p class="pessoa-encontrada">${cabecalhoDaPessoa(p)}</p><div class="campo">${marcas(p)}</div>
      <button type="submit" class="acao" aria-label="Escolher ${esc(p.nome)}, ${esc(p.email)}">Escolher</button></form></li>`).join("")}</ul>` : '<p class="aviso" role="status">Ninguém encontrado. Confira a grafia, ou peça à pessoa que entre uma vez com a conta institucional.</p>'}
  </section>` : ""}
  <p><a class="acao" href="#" data-acao="lista">Voltar sem alterar</a></p>`;
}

function notaDoPapel(p, papel) {
  if (!B()) return "";
  const naUnidade = p.unidade.some((x) => x.papel === papel);
  const designado = p.processos.filter((d) => d.papel === papel).map((d) => proc(d.proc));
  if (E.onde === "processo" && naUnidade)
    return `<p class="pt-nota">Já pode, pelo papel na unidade. Marcar aqui não muda o que ${esc(p.nome.split(" ")[0])} pode: diz que é quem responde por isso neste Processo.</p>`;
  if (E.onde === "unidade" && designado.length)
    return `<p class="pt-nota">Hoje só no ${lista(designado)}. Marcar aqui estende a todos os Processos da unidade, os de agora e os futuros.</p>`;
  return "";
}

function paginaEditar() {
  const p = pessoa(E.alvo);
  trilha([["Acessos da unidade", "lista"], [p.nome]]);
  const escolheuOnde = !B() || E.onde === "unidade" || (E.onde === "processo" && E.proc);
  const tem = escolheuOnde ? atuais(p) : [];
  const d = escolheuOnde ? diferenca(p) : { entra: [], sai: [], fica: [] };
  const todos = new Set([...E.marcados]);
  const fechaACadeia = E.onde !== "processo" && ["elaborador", "homologador", "publicador"].every((x) => todos.has(x));
  const onde = B() ? `<fieldset class="pt-onde"><legend>Onde ${esc(p.nome.split(" ")[0])} vai atuar?</legend>
    <label><input type="radio" name="onde" value="unidade" ${E.onde === "unidade" ? "checked" : ""}> <span><strong>Em todos os Processos da unidade</strong><br><span class="ajuda">Os de agora e os que forem criados. Fica até alguém retirar.</span></span></label>
    <label><input type="radio" name="onde" value="processo" ${E.onde === "processo" ? "checked" : ""}> <span><strong>Só num Processo</strong><br><span class="ajuda">Não alcança os outros Processos, e termina sozinho com esse Processo.</span></span></label>
    ${E.onde === "processo" ? `<p class="campo"><label for="proc">Processo</label><select id="proc"><option value="">Escolha</option>${Object.entries(PROCESSOS).map(([id, [cod, titulo]]) => `<option value="${id}" ${E.proc === id ? "selected" : ""}>${cod} — ${esc(titulo)}</option>`).join("")}</select></p>` : ""}
    </fieldset>` : "";
  const grupos = !escolheuOnde ? '<p class="aviso" role="status">Escolha primeiro onde a pessoa vai atuar. Nada vem marcado: é essa escolha que decide o alcance.</p>'
    : GRUPOS.map(([titulo, chaves]) => {
      const linhas = chaves.map((papel) => {
        const [nome, faz, porProcesso] = PAPEIS[papel];
        if (E.onde === "processo" && !porProcesso)
          return `<div class="pt-papel fora"><span aria-hidden="true">—</span><label>${nome}</label><p class="pt-desc">Só se concede na unidade inteira.</p></div>`;
        const ja = tem.includes(papel), marcado = E.marcados.has(papel);
        const marca = ja && !marcado ? '<span class="pt-marca sai">será retirado</span>' : !ja && marcado ? '<span class="pt-marca entra">será concedido</span>' : ja ? '<span class="pt-marca">já tem</span>' : "";
        return `<div class="pt-papel"><input type="checkbox" id="c-${papel}" data-papel="${papel}" ${marcado ? "checked" : ""} aria-describedby="d-${papel}">
          <label for="c-${papel}">${nome}</label>${marca}<p class="pt-desc" id="d-${papel}">${faz}</p>${notaDoPapel(p, papel)}</div>`;
      });
      return `<fieldset class="pt-grupo"><legend>${titulo}</legend>${linhas.join("")}</fieldset>`;
    }).join("");
  const frase = [d.entra.length ? `concede ${lista(d.entra.map(nomeDe))}` : "", d.sai.length ? `retira ${lista(d.sai.map(nomeDe))}` : ""].filter(Boolean).join("; ");
  return `<h1>Responsabilidades de ${esc(p.nome)}</h1><p class="sub">${esc(p.email)} — ${UNIDADE}</p>
  ${E.erro ? `<p class="erro" role="alert"><strong>Não foi possível continuar:</strong> ${E.erro}</p>` : ""}
  ${resumoDosAcessos(p, true)}
  <form data-form="conferir">${onde}${grupos}
  ${fechaACadeia ? `<p class="aviso" role="status"><strong>${esc(p.nome.split(" ")[0])} poderá elaborar, homologar e publicar.</strong> Num mesmo Edital, quem elaborou e homologou não publica: ao menos uma segunda pessoa participa. A regra é do ato, e não muda com esta concessão.</p>` : ""}
  <div class="pt-resumo"><p role="status" aria-live="polite">${frase ? `<strong>Esta alteração</strong> ${frase}.` : "Marque o que a pessoa passa a fazer; desmarque o que deixa de fazer."}</p>
    <button type="submit" class="botao">Conferir alterações</button><a class="acao" href="#" data-acao="lista">Cancelar</a></div></form>
  <p class="ajuda">Quem não tem papel aqui continua entrando se integrar a comissão de um Processo em andamento.</p>`;
}

function resumoDosAcessos(p, curto) {
  const linhasUnidade = p.unidade.map((x) => `<li><strong>${nomeDe(x.papel)}</strong>${curto ? "" : `: ${PAPEIS[x.papel][1].toLowerCase()}`} Concedido por ${x.por} em ${x.em}. Motivo: ${esc(x.motivo)}</li>`);
  const linhasProc = B() ? p.processos.map((x) => `<li><strong>${nomeDe(x.papel)}</strong>, só no ${proc(x.proc)}. Designado por ${x.por} em ${x.em}. Motivo: ${esc(x.motivo)}. Termina com o Processo.</li>`) : [];
  const linhasEquipe = p.equipes.map((e) => `<li><strong>${proc(e.proc)}</strong>: ${e.funcao}${e.etapas ? `, avalia em ${e.etapas}` : ""}. Incluída por ${e.por} em ${e.em}.</li>`);
  if (curto && !linhasUnidade.length && !linhasProc.length && !linhasEquipe.length) return `<p class="ajuda">${esc(p.nome)} ainda não tem acesso a esta unidade.</p>`;
  const bloco = (titulo, linhas, vazio) => `<section class="quem-atua"><h2>${titulo}</h2>${linhas.length ? `<ul class="pt-lista-simples">${linhas.join("")}</ul>` : `<p class="ajuda">${vazio}</p>`}</section>`;
  return `<div class="pt-duas">${bloco("Na unidade, em todos os Processos", linhasUnidade, "Nenhum papel.")}
    ${B() ? bloco("Só em Processos", linhasProc, "Nenhuma designação.") : ""}
    ${bloco("Pelas equipes", linhasEquipe, "Não integra comissão de Processo em andamento.")}
    ${p.formalizacao && !curto ? bloco("Designações da formalização", [`<li>${p.formalizacao}</li>`], "") : ""}</div>`;
}

function paginaConferir() {
  const p = pessoa(E.alvo), d = diferenca(p), primeiro = esc(p.nome.split(" ")[0]);
  trilha([["Acessos da unidade", "lista"], [p.nome, "editar"], ["Conferir"]]);
  const alcance = E.onde === "processo" ? `Só no ${proc(E.proc)} — ${esc(PROCESSOS[E.proc][1])}` : "Todos os Processos da unidade, os de agora e os futuros";
  const item = (papel) => `<li><strong>${nomeDe(papel)}</strong>: ${PAPEIS[papel][1].toLowerCase()}</li>`;
  const outros = E.onde === "processo" ? p.unidade.map((x) => `${nomeDe(x.papel)} (na unidade)`) : (B() ? p.processos.map((x) => `${nomeDe(x.papel)} (só no ${proc(x.proc)})`) : []);
  const permanece = [...d.fica.map(nomeDe), ...outros, ...p.equipes.map((e) => `${e.funcao} da comissão do ${proc(e.proc)}`)];
  const total = d.entra.length + d.sai.length;
  return `<h1>Confira antes de gravar</h1>
  ${E.erro ? `<p class="erro" role="alert" tabindex="-1"><strong>Nada foi gravado.</strong> ${E.erro}</p>` : ""}
  <section class="consequencias"><h2>O que muda</h2><dl class="dados-do-ato">
    <dt>Pessoa</dt><dd>${cabecalhoDaPessoa(p)}</dd><dt>Unidade</dt><dd>${UNIDADE}</dd><dt>Onde vale</dt><dd>${alcance}</dd>
    ${d.entra.length ? `<dt>Passa a ter</dt><dd><ul class="pt-lista-simples">${d.entra.map(item).join("")}</ul></dd>` : ""}
    ${d.sai.length ? `<dt>Deixa de ter</dt><dd><ul class="pt-lista-simples">${d.sai.map(item).join("")}</ul></dd>` : ""}
    <dt>Continua com</dt><dd>${permanece.length ? lista(permanece) : "nada além disso"}</dd></dl></section>
  <section class="consequencias${d.sai.length ? " irreversivel" : ""}"><h2>Consequência</h2><ul>
    <li>Vale na próxima ação de ${primeiro} na gestão, mesmo com a sessão aberta.</li>
    ${E.onde === "processo" ? `<li>${primeiro} não passa a ver nem a agir nos outros Processos da unidade. A designação termina com o ${proc(E.proc)}, sem ninguém precisar retirar.</li>` : ""}
    ${d.sai.length ? `<li>O que ${primeiro} já fez com ${lista(d.sai.map(nomeDe))} continua valendo. Atos que estavam esperando por ${primeiro} ficam para quem mais tiver a responsabilidade.</li>` : ""}
    <li>${total > 1 ? `As ${total} alterações são gravadas juntas: ou todas, ou nenhuma. A trilha guarda um registro por papel, com o seu nome, a data e o mesmo motivo.` : "A alteração vai à trilha com o seu nome, a data e o motivo."}</li></ul></section>
  <form class="confirmar" data-form="confirmar"><p class="campo"><label for="motivo">Motivo <span class="obrigatorio" aria-hidden="true">*</span></label>
    <textarea id="motivo" rows="3" required aria-describedby="aj-motivo">${esc(E.motivo)}</textarea>
    <span class="ajuda" id="aj-motivo">Um só para toda a alteração. Por exemplo, o número da portaria ou do memorando.</span></p>
    <p class="salvar"><button type="submit" class="botao${d.sai.length && !d.entra.length ? " perigoso" : ""}">Confirmar ${total > 1 ? `as ${total} alterações` : "a alteração"}</button>
    <a class="acao" href="#" data-acao="editar" data-id="${p.id}">Voltar e corrigir</a> <a class="acao" href="#" data-acao="lista">Cancelar</a></p></form>`;
}

function paginaVer() {
  const p = pessoa(E.alvo), primeiro = esc(p.nome.split(" ")[0]);
  trilha([["Acessos da unidade", "lista"], [p.nome]]);
  const colunas = [["elaborador", "Elaborar"], ["homologador", "Homologar"], ["publicador", "Publicar"], ["julgador", "Julgar recursos"]];
  const celula = (pid, papel) => {
    const u = p.unidade.some((x) => x.papel === papel), d = B() && p.processos.some((x) => x.proc === pid && x.papel === papel);
    if (d) return `<span class="pt-marca responsavel">designado</span>${u ? " e pela unidade" : ""}`;
    return u ? "pela unidade" : '<span class="pt-vazio">—</span>';
  };
  const equipe = (pid) => { const e = p.equipes.find((x) => x.proc === pid); return e ? `${e.funcao}${e.etapas ? `; avalia em ${e.etapas}` : ""}` : '<span class="pt-vazio">—</span>'; };
  return `<h1>${esc(p.nome)}</h1><p class="sub">${esc(p.email)} — ${UNIDADE}</p>
  <p class="acoes-de-acesso">${p.nome === EU ? "" : `<a class="botao" href="#" data-acao="editar" data-id="${p.id}">Alterar as responsabilidades</a>`}</p>
  <h2>Por que ${primeiro} tem acesso</h2>${resumoDosAcessos(p, false)}
  <section class="quem-atua"><h2>O que ${primeiro} pode fazer, Processo a Processo</h2>
  <div class="tabela-rolavel"><table class="pt-matriz"><thead><tr><th scope="col">Processo em andamento</th>${colunas.map((c) => `<th scope="col">${c[1]}</th>`).join("")}<th scope="col">Na comissão</th></tr></thead><tbody>
  ${Object.entries(PROCESSOS).map(([pid, [cod, titulo]]) => `<tr><th scope="row">${cod}<span class="detalhe-da-pessoa">${esc(titulo)}</span></th>${colunas.map((c) => `<td>${celula(pid, c[0])}</td>`).join("")}<td>${equipe(pid)}</td></tr>`).join("")}
  </tbody></table></div>
  <p class="ajuda">"Pela unidade" vale também para os Processos que ainda vão ser criados. ${B() ? '"Designado" vale só naquele Processo, e termina com ele.' : ""} O impedimento de cada ato continua valendo: quem avaliou não julga o recurso, e ninguém conclui sozinho um Edital.</p></section>
  ${p.nome === EU ? "" : '<p><a class="acao perigoso" href="#">Suspender nesta unidade</a> <span class="ajuda">Para tudo o que está acima, de uma vez, sem retirar nada.</span></p>'}`;
}

const PAGINAS = { lista: paginaLista, buscar: paginaBuscar, editar: paginaEditar, conferir: paginaConferir, ver: paginaVer };
function desenhar(foco) {
  app.innerHTML = PAGINAS[E.pagina]();
  if (foco) { const alvo = $(foco); if (alvo) alvo.focus(); } else { window.scrollTo(0, 0); }
}
function ir(pagina, id) {
  E.pagina = pagina; E.erro = "";
  if (pagina !== "lista") E.feito = "";
  if (id) E.alvo = id;
  if (pagina === "buscar") { E.termo = ""; E.buscou = false; }
  if (pagina === "editar" && id) { E.onde = B() ? "" : "unidade"; E.proc = ""; E.motivo = ""; E.marcados = new Set(B() ? [] : atuais(pessoa(id))); }
  desenhar();
}

document.addEventListener("click", (e) => {
  const a = e.target.closest("[data-acao],[data-ir]");
  if (!a) return;
  e.preventDefault();
  const acao = a.dataset.acao || a.dataset.ir;
  if (acao === "modo") {
    E.modo = a.dataset.modo;
    document.querySelectorAll("[data-acao=modo]").forEach((x) => x.toggleAttribute("aria-current", x === a));
    return ir("lista");
  }
  if (acao === "por") { E.listaPor = a.dataset.v; return desenhar(); }
  if (acao === "editar" && !a.dataset.id) { E.pagina = "editar"; E.erro = ""; return desenhar(); }
  ir(acao, a.dataset.id);
});
document.addEventListener("change", (e) => {
  const t = e.target;
  if (t.name === "onde") { E.onde = t.value; E.proc = ""; E.marcados = new Set(t.value === "unidade" ? atuais(pessoa(E.alvo)) : []); return desenhar("input[name=onde]:checked"); }
  if (t.id === "proc") { E.proc = t.value; E.marcados = new Set(t.value ? atuais(pessoa(E.alvo)) : []); return desenhar("#proc"); }
  if (t.dataset.papel) { t.checked ? E.marcados.add(t.dataset.papel) : E.marcados.delete(t.dataset.papel); desenhar(`#c-${t.dataset.papel}`); }
});
document.addEventListener("input", (e) => { if (e.target.id === "termo") E.termo = e.target.value; if (e.target.id === "motivo") E.motivo = e.target.value; });
document.addEventListener("submit", (e) => {
  const f = e.target.dataset.form, p = pessoa(E.alvo);
  if (f === "buscar") { E.buscou = true; return desenhar("#res"); }
  if (f === "escolher") return ir("editar", e.target.dataset.id);
  if (f === "conferir") {
    if (B() && !(E.onde === "unidade" || (E.onde === "processo" && E.proc))) { E.erro = "Escolha onde a pessoa vai atuar."; return desenhar(".erro"); }
    const d = diferenca(p);
    if (!d.entra.length && !d.sai.length) { E.erro = "Nada foi alterado. Marque ou desmarque ao menos uma responsabilidade."; return desenhar(".erro"); }
    E.pagina = "conferir"; E.erro = ""; return desenhar();
  }
  if (f === "confirmar") {
    if (!E.motivo.trim()) { E.erro = "Informe o motivo — por exemplo, o número da portaria. A trilha guarda por que o acesso foi dado ou tirado."; return desenhar("#motivo"); }
    const d = diferenca(p), corrida = $("#pt-corrida");
    if (corrida.checked && d.entra.length) {
      // A conferência do servidor, sob a trava da pessoa: outra concessão chegou antes.
      const papel = d.entra[0]; corrida.checked = false;
      (E.onde === "processo" ? p.processos : p.unidade).push({ proc: E.proc, ...v(papel, "Helena Prado", HOJE, "Memorando nº 7/2026") });
      E.erro = `O acesso de ${esc(p.nome)} mudou enquanto você conferia: ${nomeDe(papel)} foi concedido agora por outra pessoa. Confira de novo o que ainda falta.`;
      return desenhar(".erro");
    }
    const destino = E.onde === "processo" ? p.processos : p.unidade;
    d.sai.forEach((papel) => destino.splice(destino.findIndex((x) => x.papel === papel && (E.onde !== "processo" || x.proc === E.proc)), 1));
    d.entra.forEach((papel) => destino.push({ proc: E.proc, ...v(papel, EU, HOJE, E.motivo.trim()) }));
    const onde = E.onde === "processo" ? `, só no ${proc(E.proc)}` : "";
    const partes = [d.entra.length ? `${E.onde === "processo" ? "designou" : "concedeu"} ${lista(d.entra.map(nomeDe))} a` : "", d.sai.length ? `retirou ${lista(d.sai.map(nomeDe))} de` : ""].filter(Boolean);
    historico.unshift({ quando: `${HOJE} 16:40`, texto: `<strong>${EU}</strong> ${partes.join(" e ")} <strong>${esc(p.nome)}</strong>${onde}.`, motivo: E.motivo.trim(), n: d.entra.length + d.sai.length, soB: E.onde === "processo" });
    E.feito = `${d.entra.length + d.sai.length > 1 ? `${d.entra.length + d.sai.length} alterações gravadas juntas` : "Alteração gravada"} para ${esc(p.nome)}. Vale na próxima ação da pessoa.`;
    E.pagina = "lista"; E.erro = ""; return desenhar();
  }
});
identificar(EU, "Administrador de acessos da unidade", "Acessos da unidade");
desenhar();
