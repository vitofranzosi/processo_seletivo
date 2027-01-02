/* "Trocar vaga", em "Seus dados", leva a pessoa embora antes de salvar (288).

   Pergunta só a quem tem o que perder: algum campo mudou, ou a página voltou com uma recusa, e o que
   está nos campos ainda não foi salvo. Sem script, a frase fica à vista ao lado do link. */
(function () {
  "use strict";
  var formulario = document.querySelector("[data-por-salvar]");
  var troca = document.querySelector(".vaga-do-destino a");
  if (!formulario || !troca) return;

  function haOQuePerder() {
    if (formulario.dataset.porSalvar === "sim") return true;
    return Array.from(formulario.querySelectorAll("input:not([type=hidden])")).some(function (campo) {
      return campo.type === "checkbox"
        ? campo.checked !== campo.defaultChecked
        : campo.value !== campo.defaultValue;
    });
  }

  troca.addEventListener("click", function (evento) {
    if (haOQuePerder() && !window.confirm("O que você digitou não será salvo. Trocar de vaga?")) {
      evento.preventDefault();
    }
  });
})();
