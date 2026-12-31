// O que os dois protótipos compartilham: escapar texto, a trilha do topo e a pessoa identificada.
const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const $ = (s, raiz = document) => raiz.querySelector(s);
const lista = (itens) =>
  itens.length < 2 ? itens.join("") : itens.slice(0, -1).join(", ") + " e " + itens[itens.length - 1];

function trilha(partes) {
  const nav = $(".caminho-da-secao");
  nav.innerHTML =
    '<abbr title="Gestão de Processos Seletivos">GPS</abbr> › ' +
    partes
      .map((p, i) =>
        i === partes.length - 1
          ? `<span aria-current="page">${esc(p[0])}</span>`
          : `<a href="#" data-ir="${esc(p[1] || "")}">${esc(p[0])}</a>`,
      )
      .join(" › ");
}

function identificar(nome, papel, secao) {
  const iniciais = nome.split(" ").map((p) => p[0]).slice(0, 2).join("");
  $(".pessoa-identificada .iniciais").textContent = iniciais;
  $(".pessoa-identificada .nome-da-pessoa").innerHTML = `<strong>${esc(nome)}</strong><span>${esc(papel)}</span>`;
  document.querySelectorAll(".secoes-da-gestao nav a").forEach((a) => {
    const atual = a.textContent.trim().startsWith(secao);
    if (atual) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
}

// Nenhum link da casca leva a lugar nenhum: o protótipo é um arquivo só.
document.addEventListener("click", (e) => {
  const a = e.target.closest("a[href='#']");
  if (a && !a.dataset.ir && !a.dataset.acao) e.preventDefault();
});
document.addEventListener("submit", (e) => e.preventDefault());
