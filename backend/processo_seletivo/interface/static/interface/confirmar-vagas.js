/* A contagem da confirmação de vagas em lote (251, FR-15514) e a busca na relação.

   **O ato não depende daqui.** Sem script, o botão diz "Confirmar as vagas marcadas", e o servidor lê
   as mesmas caixas. O que este arquivo faz é dizer, antes do clique, quantas vagas ele confirma.

   As caixas de quem ainda está no prazo só contam com a opção que as inclui. Quando todas estão no
   prazo, a opção é uma ciência exigida, e o botão já as conta: "Confirmar 0 vagas" não diria nada. */
(function () {
  function escolhidas(caixas, incluir, todasNoPrazo) {
    return caixas.filter(function (caixa) {
      return caixa.checked && (caixa.name !== "no_prazo" || incluir || todasNoPrazo);
    }).length;
  }

  function rotulo(quantas) {
    return "Confirmar " + quantas.toLocaleString("pt-BR") + (quantas === 1 ? " vaga" : " vagas");
  }

  function ligar(raiz) {
    var caixas = Array.prototype.slice.call(
      raiz.querySelectorAll("input[name=encerrada], input[name=no_prazo]")
    );
    var incluir = raiz.querySelector("#incluir-no-prazo");
    var botao = raiz.querySelector("[data-botao]");
    var situacao = raiz.querySelector("[data-situacao]");
    var campo = raiz.querySelector("[data-busca]");
    var todas = botao.hasAttribute("data-todas-no-prazo");

    // A ciência dos não aplicáveis só se exige se alguém que os tem foi escolhido, como no servidor.
    var ciencia = raiz.querySelector("#ciencia-dos-inaplicaveis");

    function contar() {
      if (ciencia) {
        ciencia.required = caixas.some(function (caixa) {
          return caixa.checked && caixa.hasAttribute("data-inaplicavel");
        });
      }
      var quantas = escolhidas(caixas, incluir && incluir.checked, todas);
      botao.textContent = rotulo(quantas);
      botao.disabled = quantas === 0;
      situacao.textContent = quantas ? "" : "Nenhuma pessoa marcada.";
    }

    raiz.addEventListener("change", contar);
    // A volta do navegador restaura as caixas depois do carregamento.
    window.addEventListener("pageshow", contar);
    contar();

    campo.hidden = false;
    campo.querySelector("input").addEventListener("input", function (evento) {
      var procurado = evento.target.value.trim().toLocaleLowerCase("pt-BR");
      caixas.forEach(function (caixa) {
        var linha = caixa.closest("tr");
        var quem = linha.querySelector("th").textContent.toLocaleLowerCase("pt-BR");
        linha.hidden = quem.indexOf(procurado) < 0;
      });
    });
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { escolhidas: escolhidas, rotulo: rotulo };
  } else {
    var raiz = document.querySelector("[data-confirmar-vagas]");
    if (raiz) ligar(raiz);
  }
})();
