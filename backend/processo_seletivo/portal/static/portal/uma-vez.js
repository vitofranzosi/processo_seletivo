/* O toque duplo manda um pedido só (274).

   O código de acesso vale uma vez, e confirmá-lo troca a sessão. Numa conexão lenta, o segundo toque
   fazia o navegador abandonar a resposta do primeiro, com a sessão nova dentro: a pessoa terminava
   fora da conta, com o código gasto.

   O botão não é desabilitado: quem usa leitor de tela perderia o foco. O segundo envio é que não sai.
   Ao voltar pelo navegador, a página vem do cache como estava, e volta a aceitar.

   `data-enquanto-envia` é o que a tela diz enquanto a resposta não chega (279): sem isso, o toque em
   "Enviar inscrição" parecia não ter funcionado. */
(function () {
  "use strict";
  var formularios = document.querySelectorAll("form[data-uma-vez]");

  function dizer(formulario, enviando) {
    var lugar = formulario.querySelector("[data-enquanto-envia]");
    if (lugar) lugar.textContent = enviando ? lugar.getAttribute("data-enquanto-envia") : "";
  }

  Array.prototype.forEach.call(formularios, function (formulario) {
    formulario.addEventListener("submit", function (evento) {
      if (formulario.getAttribute("aria-busy") === "true") {
        evento.preventDefault();
        return;
      }
      formulario.setAttribute("aria-busy", "true");
      dizer(formulario, true);
    });
  });
  window.addEventListener("pageshow", function () {
    Array.prototype.forEach.call(formularios, function (formulario) {
      formulario.removeAttribute("aria-busy");
      dizer(formulario, false);
    });
  });
})();
