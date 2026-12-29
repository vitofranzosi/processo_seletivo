/* O campo que só cabe a quem deu certa resposta aparece quando ela é dada (242, FR-14421).

   **Sem este arquivo, tudo aparece**, cada campo com a dica que diz a quem se dirige, e o comando
   descarta o que não couber. É por isso que quem esconde é o script, e não o servidor: um campo que
   nascesse escondido deixaria a pessoa sem script sem ter onde responder.

   **Escondido, o campo fica também desabilitado.** Assim ele não viaja no envio e não recebe o foco
   de quem avança com ENTER (`requerimento.js`). O que a pessoa já tinha digitado continua ali, para
   o caso de ela voltar atrás na resposta.

   A dica some com o script, porque deixou de ter o que explicar: o campo só está na tela de quem
   precisa dele. */
(function () {
  function cada(lista, faca) {
    Array.prototype.forEach.call(lista, faca);
  }

  function atende(caixa, resposta) {
    if (!resposta) {
      return caixa.hasAttribute("data-sem-resposta");
    }
    return (caixa.getAttribute("data-valores") || "").split(" ").indexOf(resposta) !== -1;
  }

  function ajustar(caixa) {
    var origem = document.getElementById(caixa.getAttribute("data-mostrar-se"));
    if (!origem) {
      return;
    }
    var cabe = atende(caixa, origem.value);
    caixa.hidden = !cabe;
    cada(caixa.querySelectorAll("input, select, textarea"), function (controle) {
      controle.disabled = !cabe;
    });
  }

  var caixas = document.querySelectorAll("[data-mostrar-se]");
  cada(caixas, function (caixa) {
    var origem = document.getElementById(caixa.getAttribute("data-mostrar-se"));
    if (!origem) {
      return;
    }
    cada(caixa.querySelectorAll(".dica"), function (dica) {
      dica.hidden = true;
    });
    ajustar(caixa);
    origem.addEventListener("change", function () {
      ajustar(caixa);
    });
  });
})();
