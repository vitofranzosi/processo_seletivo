/* Os dados do responsável legal aparecem a quem tem menos de 18 anos (242, FR-14451).

   **A conta daqui só mostra e esconde.** Quem decide é o servidor, no envio, pela mesma regra: entre
   a data desta página e a do cadastro, vale a que indicar menoridade. Sem este arquivo, a página já
   chega com o grupo certo para a data que se conhece, e a recusa do envio o traz se ela mudar. */
(function () {
  var grupo = document.querySelector("[data-responsavel]");
  var data = document.getElementById("data_de_nascimento");
  if (!grupo || !data) {
    return;
  }
  var emancipacao = grupo.querySelector("[data-emancipacao]");
  var emancipado = document.getElementById("emancipado");
  var dados = grupo.querySelector("[data-dados-do-responsavel]");
  var aviso = grupo.querySelector("[data-aviso-da-assinatura]");

  function idade(iso) {
    var partes = String(iso || "").split("-");
    var hoje = grupo.getAttribute("data-hoje").split("-");
    if (partes.length !== 3 || !Number(partes[0])) {
      return null;
    }
    var anos = Number(hoje[0]) - Number(partes[0]);
    var ainda = hoje[1] + hoje[2] < partes[1] + partes[2];
    return anos - (ainda ? 1 : 0);
  }

  function habilitar(caixa, sim) {
    caixa.hidden = !sim;
    Array.prototype.forEach.call(caixa.querySelectorAll("input, select"), function (controle) {
      controle.disabled = !sim;
    });
  }

  function ajustar() {
    var idades = [idade(data.value), idade(grupo.getAttribute("data-cadastro"))].filter(
      function (anos) {
        return anos !== null;
      }
    );
    var menor = idades.length ? Math.min.apply(null, idades) : null;
    var eMenor = menor !== null && menor < 18;
    grupo.hidden = !eMenor;
    habilitar(emancipacao, eMenor && menor >= 16);
    var respondePorSi = menor >= 16 && emancipado.checked;
    habilitar(dados, eMenor && !respondePorSi);
    if (aviso) {
      aviso.hidden = respondePorSi;
    }
  }

  data.addEventListener("change", ajustar);
  emancipado.addEventListener("change", ajustar);
  ajustar();
})();
