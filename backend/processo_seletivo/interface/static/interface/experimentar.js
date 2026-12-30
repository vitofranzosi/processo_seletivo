/* Experimentar o assistente (253).

   **Na escolha**, mudar o Edital, a versão ou o modelo já mostra se cabe: é o mesmo envio do botão,
   que sem script continua lá.

   **Na conversa**, a pergunta vai por `fetch`, e a página que o servidor devolve fornece a bancada
   nova: o painel e a análise. A espera usa as frases do painel do candidato (UX-4601), que vêm do
   servidor. Um envio por vez. Sem script, os formulários enviam como sempre. */
(function () {
  "use strict";
  var escolhas = document.querySelector("[data-escolhas]");
  if (escolhas) {
    escolhas.querySelector("[data-sem-script]").hidden = true;
    escolhas.addEventListener("change", function () {
      escolhas.requestSubmit();
    });
  }

  var enviando = false;

  function rolar() {
    var conversa = document.getElementById("pd-conversa");
    if (conversa) conversa.scrollTop = conversa.scrollHeight;
  }

  function esperar(texto) {
    var painel = document.getElementById("pd-painel");
    var pendente = document.getElementById("pd-pendente");
    var espera = document.getElementById("pd-espera");
    var botao = document.getElementById("pd-botao-enviar");
    document.getElementById("pd-pendente-pergunta").textContent = texto || "";
    espera.textContent = painel.dataset.espera;
    pendente.hidden = false;
    if (botao) {
      botao.setAttribute("aria-disabled", "true");
      botao.textContent = "Aguardando…";
    }
    rolar();
    return window.setTimeout(function () {
      espera.textContent = painel.dataset.esperaLonga;
    }, Number(painel.dataset.segundos) * 1000);
  }

  function falhou(campo, texto) {
    var botao = document.getElementById("pd-botao-enviar");
    document.getElementById("pd-espera").textContent = "Não foi possível enviar agora. Tente de novo.";
    if (botao) {
      botao.setAttribute("aria-disabled", "false");
      botao.textContent = "Enviar";
    }
    if (campo && !campo.value) campo.value = texto;
  }

  document.addEventListener("submit", function (evento) {
    var formulario = evento.target;
    if (!formulario.closest("#bancada")) return;
    if (!formulario.hasAttribute("data-espera") && !formulario.hasAttribute("data-repetir")) return;
    evento.preventDefault();
    if (enviando) return;
    enviando = true;
    var campo = formulario.querySelector("textarea");
    var texto = campo ? campo.value : "";
    if (formulario.hasAttribute("data-repetir")) {
      texto = document.getElementById("analise-titulo").textContent;
    } else if (!campo && evento.submitter) {
      texto = evento.submitter.textContent;
    }
    var dados = new FormData(formulario, evento.submitter);
    if (campo) campo.value = "";
    var relogio = esperar(texto);
    fetch(formulario.action, { method: "POST", body: dados, credentials: "same-origin" })
      .then(function (resposta) {
        return resposta.text().then(function (html) {
          var nova = new DOMParser().parseFromString(html, "text/html").getElementById("bancada");
          if (!nova) throw new Error(String(resposta.status));
          if (formulario.hasAttribute("data-repetir") && resposta.ok) {
            // Outra conversa, com outro modelo: o alto da página também muda.
            window.location.assign(resposta.url);
            return;
          }
          document.getElementById("bancada").replaceWith(nova);
          if (resposta.ok) history.replaceState(null, "", resposta.url);
          rolar();
          document.getElementById("analise").focus({ preventScroll: true });
        });
      })
      .catch(function () {
        falhou(campo, texto);
      })
      .finally(function () {
        window.clearTimeout(relogio);
        enviando = false;
      });
  });

  rolar();
})();
