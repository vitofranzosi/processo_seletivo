/* O responsável legal no pedido de nome social (243, FR-14509).

   Aparece a quem tem menos de 18 anos e está informando ou mudando o nome social. **A conta daqui só
   mostra e esconde**: quem decide é o servidor, ao guardar, e sem este arquivo a recusa dele traz o
   grupo. Escondido, ele fica desabilitado e não viaja. */
(function () {
  var grupo = document.querySelector("[data-pedido-do-nome]");
  var social = document.getElementById("nome_social");
  var data = document.getElementById("data_nascimento");
  if (!grupo || !social || !data) {
    return;
  }

  function menor() {
    var lida = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(data.value.trim());
    if (!lida) {
      return false;
    }
    var hoje = grupo.getAttribute("data-hoje").split("-").map(Number);
    var fez = hoje[1] * 100 + hoje[2] >= Number(lida[2]) * 100 + Number(lida[1]);
    return hoje[0] - Number(lida[3]) - (fez ? 0 : 1) < 18;
  }

  function ajustar() {
    var novo = social.value.trim();
    var cabe = novo !== "" && novo !== social.getAttribute("data-guardado") && menor();
    grupo.hidden = !cabe;
    Array.prototype.forEach.call(grupo.querySelectorAll("input"), function (controle) {
      controle.disabled = !cabe;
    });
  }

  social.addEventListener("input", ajustar);
  data.addEventListener("input", ajustar);
  data.addEventListener("change", ajustar);
  ajustar();
})();
