/* Equipe do Processo (250). **Melhoria progressiva**: sem este arquivo a página inteira funciona, por
   envio comum. Aqui estão a mudança por salvar, que se conta, se desfaz e se protege; as setas entre
   as células; o destaque da coluna; e a linha que se abre no celular. */
(function () {
  "use strict";
  document.documentElement.classList.add("com-script");
  var matriz = document.getElementById("matriz-da-equipe");
  if (!matriz) return;
  var caixas = [].slice.call(matriz.querySelectorAll(".marca input"));
  var barra = document.getElementById("salvar-equipe");
  var contagem = barra && barra.querySelector("[data-mudancas]");
  var desfazer = barra && barra.querySelector("[data-desfazer]");
  var saindoPeloSalvar = false;

  function mudadas() {
    return caixas.filter(function (caixa) { return caixa.checked !== caixa.defaultChecked; });
  }

  function daColuna(botao) {
    return caixas.filter(function (c) { return c.value.indexOf(botao.value + ":") === 0; });
  }

  // Marcar a coluna é para quem avalia: quem preside se marca à mão, como na inclusão em lote.
  function deQuemAvalia(coluna) {
    return coluna.filter(function (c) { return !c.closest("tr").hasAttribute("data-preside"); });
  }

  function falta(botao) {
    return deQuemAvalia(daColuna(botao)).some(function (c) { return !c.checked; });
  }

  function contar() {
    [].forEach.call(matriz.querySelectorAll("[data-coluna]"), function (botao) {
      var nome = botao.getAttribute("data-coluna");
      var marca = falta(botao);
      botao.textContent = marca ? "Marcar" : "Limpar";
      botao.setAttribute("aria-label", marca
        ? "Marcar todas em " + nome + ", menos quem preside"
        : "Limpar: desmarcar todas em " + nome);
    });
    caixas.forEach(function (caixa) {
      caixa.closest(".marca").classList.toggle("mudou", caixa.checked !== caixa.defaultChecked);
    });
    if (!barra) return;
    var quantas = mudadas().length;
    barra.classList.toggle("com-mudancas", quantas > 0);
    contagem.textContent = quantas
      ? quantas + (quantas === 1 ? " mudança por salvar" : " mudanças por salvar") : "";
    desfazer.hidden = !quantas;
  }

  matriz.addEventListener("change", contar);
  // O `reset` devolve cada caixa ao que veio do servidor, e só depois do evento.
  matriz.addEventListener("reset", function () { window.setTimeout(contar, 0); });
  matriz.addEventListener("submit", function () { saindoPeloSalvar = true; });
  // Trocar de Edital, de vista, abrir um painel ou fechar a aba: tudo é sair desta página.
  window.addEventListener("beforeunload", function (evento) {
    if (saindoPeloSalvar || !mudadas().length) return;
    evento.preventDefault();
    evento.returnValue = "";
  });
  // Voltando pelo histórico, o navegador pode devolver as caixas marcadas.
  window.addEventListener("pageshow", function () { saindoPeloSalvar = false; contar(); });

  // O botão da coluna só marca: quem grava é o Salvar, com o resto. Sem script, ele envia.
  [].forEach.call(matriz.querySelectorAll("[data-coluna]"), function (botao) {
    botao.addEventListener("click", function (evento) {
      evento.preventDefault();
      var marcar = falta(botao);
      (marcar ? deQuemAvalia(daColuna(botao)) : daColuna(botao)).forEach(function (c) {
        c.checked = marcar;
      });
      contar();
    });
  });

  var linhas = [].slice.call(matriz.querySelectorAll("tbody tr"));
  matriz.addEventListener("keydown", function (evento) {
    var passo = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] }[evento.key];
    var celula = evento.target.closest && evento.target.closest(".marca");
    if (!passo || !celula) return;
    var linha = celula.parentNode;
    var coluna = [].indexOf.call(linha.children, celula) + passo[1];
    var alvo = linhas[linhas.indexOf(linha) + passo[0]];
    var caixa = alvo && alvo.children[coluna] && alvo.children[coluna].querySelector("input");
    if (!caixa) return;
    evento.preventDefault();
    caixa.focus();
  });

  function destacar(evento) {
    var celula = evento.target.closest && evento.target.closest(".marca");
    var coluna = celula ? [].indexOf.call(celula.parentNode.children, celula) : -1;
    [].forEach.call(matriz.querySelectorAll("tr"), function (linha) {
      [].forEach.call(linha.children, function (item, indice) {
        item.classList.toggle("na-coluna", indice === coluna);
      });
    });
  }
  matriz.addEventListener("mouseover", destacar);
  matriz.addEventListener("focusin", destacar);

  linhas.forEach(function (linha) {
    var nome = linha.querySelector("[data-pessoa]");
    if (!nome || !linha.querySelector(".marca")) return;
    [].forEach.call(linha.querySelectorAll(".marca[data-etapa]"), function (celula) {
      var rotulo = celula.querySelector("label");
      if (rotulo) rotulo.setAttribute("data-nome", celula.getAttribute("data-etapa"));
    });
    var botao = document.createElement("button");
    botao.type = "button";
    botao.className = "acao equipe-abrir";
    botao.setAttribute("aria-expanded", "false");
    botao.setAttribute("aria-label", "Ver a atuação de " + nome.textContent);
    botao.textContent = "Ver";
    botao.addEventListener("click", function () {
      var aberta = linha.classList.toggle("aberta");
      botao.setAttribute("aria-expanded", String(aberta));
      botao.textContent = aberta ? "Fechar" : "Ver";
    });
    // Dentro de uma célula, para a linha da tabela continuar tendo só células.
    linha.querySelector(".equipe-linha-acao").appendChild(botao);
  });
  contar();
})();
