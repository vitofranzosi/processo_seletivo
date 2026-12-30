/* Atualizar o que já foi enviado: cada parte mostra o que diz, e abre para editar (246, FR-14813).

   **Nada se grava aqui.** As respostas ficam todas nesta página e viajam juntas em *Enviar
   atualização*. Ao concluir uma parte, o servidor diz como ela ficaria — com o valor de antes ao lado
   do que mudou — e o que ainda falta; a regra é a dele, e este arquivo só põe a resposta no lugar.

   Sem este arquivo, os campos ficam todos à vista, como sempre estiveram. */
(function () {
  "use strict";

  var formulario = document.querySelector("[data-atualizacao]");
  if (!formulario || typeof fetch !== "function") {
    return;
  }
  var partes = Array.prototype.slice.call(formulario.querySelectorAll("[data-parte]"));

  function de(parte, marca) {
    return parte.querySelector("[" + marca + "]");
  }

  function editar(parte, sim) {
    de(parte, "data-lida").hidden = sim;
    de(parte, "data-edicao").hidden = !sim;
    de(parte, "data-editar").hidden = sim;
  }

  function primeiroControle(parte) {
    return de(parte, "data-edicao").querySelector(
      "input:not([type=hidden]):not([disabled]), select:not([disabled]), textarea"
    );
  }

  function porNome(chave) {
    return partes.filter(function (parte) {
      return parte.getAttribute("data-parte") === chave;
    })[0];
  }

  /* Pergunta como ficaria. Resolve com `true` quando nada falta, e só então as leituras se refazem. */
  function conferir(chave, botao) {
    var corpo = new FormData(formulario);
    corpo.set("parte", chave);
    return fetch(formulario.getAttribute("data-conferir"), {
      method: "POST",
      body: corpo,
      credentials: "same-origin"
    })
      .then(function (resposta) {
        return resposta.json();
      })
      .then(function (dados) {
        if (dados.sessao === false) {
          window.Requerimento.semSessao(dados.acesso, botao);
          return false;
        }
        if (dados.frase) {
          if (!window.Requerimento.marcar(dados.campo, dados.frase)) {
            window.Requerimento.dizer(dados.frase);
          }
          return false;
        }
        var responsavel = porNome("responsavel");
        responsavel.hidden = !dados.menor;
        var falta = false;
        partes.forEach(function (parte) {
          var nome = parte.getAttribute("data-parte");
          if (dados.partes[nome] !== undefined) {
            de(parte, "data-lida").innerHTML = dados.partes[nome];
          }
          var campos = dados.faltas[nome] || [];
          if (!falta && campos.length) {
            falta = true;
            editar(parte, true);
            campos
              .slice()
              .reverse()
              .forEach(function (campo) {
                window.Requerimento.marcar(campo, "");
              });
          }
        });
        return !falta;
      });
  }

  partes.forEach(function (parte) {
    var chave = parte.getAttribute("data-parte");
    var concluir = de(parte, "data-concluir");
    concluir.hidden = false;
    editar(parte, parte.hasAttribute("data-com-erro"));
    de(parte, "data-editar").addEventListener("click", function () {
      editar(parte, true);
      var controle = primeiroControle(parte);
      if (controle) {
        controle.focus();
      }
    });
    concluir.querySelector("button").addEventListener("click", function () {
      var botao = this;
      if (window.Requerimento.podeSeguir && !window.Requerimento.podeSeguir(botao)) {
        return;
      }
      botao.disabled = true;
      conferir(chave, botao).then(
        function (completa) {
          botao.disabled = false;
          if (completa) {
            editar(parte, false);
            de(parte, "data-editar").focus();
          }
        },
        function () {
          botao.disabled = false;
          window.Requerimento.semResposta(botao);
        }
      );
    });
  });

  /* A recusa do envio pode ser de um campo cuja parte já se fechou: sem abri-la, a frase ficaria onde
     ninguém vê. */
  window.Requerimento.abrirParte = function (controle) {
    var parte = controle.closest("[data-parte]");
    if (parte) {
      parte.hidden = false;
      editar(parte, true);
    }
  };

  /* Antes de enviar, a mesma pergunta: a parte aberta com algo por responder se mostra, em vez de o
     envio voltar recusado. */
  window.Requerimento.antesDeEnviar = function () {
    return conferir("pessoais", formulario.querySelector("[name=enviar]"));
  };
})();
