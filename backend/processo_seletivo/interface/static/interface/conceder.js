/* A resposta que não traz o quadro abre a página inteira (260, D-008).

   As escolhas de quem e onde trocam só `#conceder`. A recusa e a entrada de quem perdeu a sessão são
   outras páginas: o htmx não mostra a primeira, e trocava o quadro por nada com a segunda, que chega
   como 200. Nos dois casos o endereço pedido se abre por inteiro, como o link faria sem script, e a
   pessoa lê o motivo ou entra de novo. */
(function () {
  "use strict";

  document.addEventListener("htmx:beforeSwap", function (evento) {
    if (!evento.target.closest || !evento.target.closest("#conceder")) return;
    var resposta = evento.detail;
    if (!resposta.isError && resposta.serverResponse.indexOf('id="conceder"') !== -1) return;
    evento.preventDefault();
    window.location.assign(resposta.pathInfo.finalRequestPath);
  });
})();
