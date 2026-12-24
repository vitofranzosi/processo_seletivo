/* A volta à lista depois que o pacote da formalização começa a ser baixado (218, FR-12225, D-007).

   **A resposta do download é o arquivo, e a página não fica sabendo.** O navegador não sai dela nem
   dispara evento nenhum, e quem baixava continuava lendo "a exportar" até recarregar. O servidor
   manda, junto dos cabeçalhos do arquivo, um cookie com a vez que este script enviou; quando ele
   aparece, o pacote foi gerado e começou a chegar, e a página volta à origem, atualizada.

   **A vez separa duas abas**: cada uma só reconhece o cookie da própria. O valor é a vez e o
   identificador do pacote, sem dado pessoal, e dura um minuto.

   **Recusa não chega aqui**: ela é uma página, e o navegador já saiu desta. Sem script, nada disto
   acontece, e a frase ao lado do botão diz como voltar (FR-12227). */
(function () {
  "use strict";

  var COOKIE = "gps_pacote";
  var INTERVALO = 400;
  // A verificação vale 15 minutos; um pacote que não veio até lá não vem mais.
  var TENTATIVAS = (15 * 60 * 1000) / INTERVALO;
  // O tempo de o navegador assumir o download antes de a página mudar.
  var FOLGA = 800;

  function pacoteDaVez(vez) {
    var prefixo = COOKIE + "=" + vez + ".";
    var achado = document.cookie.split("; ").filter(function (par) {
      return par.indexOf(prefixo) === 0;
    })[0];
    return achado ? achado.slice(prefixo.length) : "";
  }

  function esperar(formulario, vez, tentativa) {
    var pacote = pacoteDaVez(vez);
    if (pacote) {
      var volta = formulario.getAttribute("data-volta-do-pacote").split("#")[0];
      window.setTimeout(function () {
        window.location.assign(
          volta + (volta.indexOf("?") >= 0 ? "&" : "?") + "pacote=" + encodeURIComponent(pacote)
        );
      }, FOLGA);
      return;
    }
    if (tentativa >= TENTATIVAS) return;
    window.setTimeout(function () {
      esperar(formulario, vez, tentativa + 1);
    }, INTERVALO);
  }

  [].slice.call(document.querySelectorAll("form[data-volta-do-pacote]")).forEach(function (form) {
    form.addEventListener("submit", function () {
      var vez = Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
      var campo = form.querySelector("input[name=vez]");
      if (!campo) {
        campo = document.createElement("input");
        campo.type = "hidden";
        campo.name = "vez";
        form.appendChild(campo);
      }
      campo.value = vez;
      esperar(form, vez, 0);
    });
  });
})();
