/* O comprovante completo começa recolhido, e se abre ao imprimir (282).

   No HTML ele vem aberto: sem este script, a prova está à vista e a impressão sai inteira. Recolhido na
   hora de imprimir, o navegador levaria ao papel só o título. */
(function () {
  "use strict";
  var blocos = document.querySelectorAll("details[data-recolher]");
  var reabertos = [];

  Array.prototype.forEach.call(blocos, function (bloco) {
    /* Quem chega por uma âncora de dentro dele não a encontra fechada. */
    var alvo = window.location.hash && document.getElementById(window.location.hash.slice(1));
    if (!alvo || !bloco.contains(alvo)) bloco.open = false;
  });
  window.addEventListener("beforeprint", function () {
    reabertos = Array.prototype.filter.call(blocos, function (bloco) {
      return !bloco.open;
    });
    reabertos.forEach(function (bloco) {
      bloco.open = true;
    });
  });
  window.addEventListener("afterprint", function () {
    reabertos.forEach(function (bloco) {
      bloco.open = false;
    });
    reabertos = [];
  });
})();
