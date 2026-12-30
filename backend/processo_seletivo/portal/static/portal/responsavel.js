/* Os dados do responsável legal aparecem a quem tem menos de 18 anos (242, FR-14451).

   **A conta daqui só mostra e esconde.** Quem decide é o servidor, pela mesma regra: entre a data da
   página e a do cadastro, vale a que indicar menoridade. Desde a `246` o responsável é uma parte
   própria, que o servidor só abre a quem é menor; na atualização, em que tudo está na mesma página, a
   data que muda mostra ou esconde a parte dele. */
(function () {
  var grupo = document.querySelector("[data-responsavel]");
  if (!grupo) {
    return;
  }
  var data = document.getElementById("data_de_nascimento");
  var parte = grupo.closest("[data-parte]");
  var emancipacao = grupo.querySelector("[data-emancipacao]");
  var emancipado = document.getElementById("emancipado");
  var dados = grupo.querySelector("[data-dados-do-responsavel]");
  var aviso = grupo.querySelector("[data-aviso-da-assinatura]");

  /* A data da tela é dia/mês/ano desde a `246`; a do cadastro chega em ISO. */
  function emPartes(texto) {
    var valor = String(texto || "").trim();
    var barras = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(valor);
    if (barras) {
      return [barras[3], ("0" + barras[2]).slice(-2), ("0" + barras[1]).slice(-2)];
    }
    return valor.split("-");
  }

  function idade(texto) {
    var partes = emPartes(texto);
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
    var idades = [
      idade(data ? data.value : grupo.getAttribute("data-nascimento")),
      idade(grupo.getAttribute("data-cadastro"))
    ].filter(function (anos) {
      return anos !== null;
    });
    var menor = idades.length ? Math.min.apply(null, idades) : null;
    var eMenor = menor !== null && menor < 18;
    if (parte) {
      parte.hidden = !eMenor;
    }
    habilitar(emancipacao, eMenor && menor >= 16);
    var respondePorSi = menor >= 16 && emancipado.checked;
    habilitar(dados, eMenor && !respondePorSi);
    if (aviso) {
      aviso.hidden = respondePorSi;
    }
  }

  if (data) {
    /* `input` também: a máscara reescreve o campo enquanto a pessoa digita, e o navegador deixa de
       avisar a mudança ao sair dele. */
    data.addEventListener("input", ajustar);
    data.addEventListener("change", ajustar);
  }
  emancipado.addEventListener("change", ajustar);
  ajustar();
})();
