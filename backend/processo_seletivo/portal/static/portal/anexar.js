/* Escolher o arquivo já anexa (275).

   O botão "Anexar" era um segundo toque por documento, e o que a pessoa esquecia: ela escolhia os
   arquivos, tocava em "Revisar inscrição" e descobria ali que nada tinha sido anexado. Sem este
   script, ou sem o htmx, nada muda: o botão continua na tela e funciona.

   **Vários ao mesmo tempo.** O htmx os manda um por vez (`hx-sync`), e cada resposta troca só o item
   dela. A pessoa escolhe o segundo enquanto o primeiro sobe.

   **Ninguém sai no meio sem saber.** "Revisar inscrição" espera terminar e segue sozinho; fechar a
   página pergunta antes. Se um arquivo não subir, ele continua escolhido, com "Tentar de novo".

   O progresso, a mensagem da falha e o nome do arquivo são de `envio.js` e de `arquivo.js`. */
(function () {
  "use strict";
  var bloco = document.getElementById("documentos");
  var dados = document.getElementById("dados-da-inscricao");
  if (!window.htmx || !bloco || !dados || typeof dados.requestSubmit !== "function") return;

  var subindo = new Set();
  var esperando = [];
  var saindo = false;

  function campoDe(formulario) {
    return formulario && formulario.matches && formulario.matches("form[data-envio][hx-post]")
      ? formulario.querySelector("[data-arquivo]")
      : null;
  }

  function preparar() {
    document.querySelectorAll("#documentos form[data-envio] button[type=submit]").forEach(function (b) {
      b.hidden = true;
    });
    document.querySelectorAll("#documentos [data-com-script]").forEach(function (p) {
      p.hidden = false;
    });
  }

  document.body.addEventListener("change", function (evento) {
    var campo = campoDe(evento.target.form);
    if (campo !== evento.target || !campo.files.length) return;
    subindo.add(campo.id);
    /* Na fila ainda não há progresso a medir, mas a pessoa já escolheu: o aviso aparece agora. */
    campo.form.querySelector(".progresso").hidden = false;
    campo.form.classList.add("subindo");
    campo.form.requestSubmit();
  });

  /* Trocar o arquivo que está subindo o deixaria para trás: a resposta do primeiro leva o campo. */
  document.body.addEventListener("click", function (evento) {
    if (evento.target.matches("[data-arquivo]") && subindo.has(evento.target.id)) {
      evento.preventDefault();
    }
  });

  document.body.addEventListener("htmx:afterRequest", function (evento) {
    /* O formulário que pediu, e não `detail.elt`: a resposta já o trocou, e ele saiu da página. */
    var campo = campoDe(evento.detail.requestConfig && evento.detail.requestConfig.elt);
    if (!campo || !subindo.delete(campo.id)) return;
    campo.form.classList.remove("subindo");
    if (!evento.detail.successful) {
      var tentar = campo.form.querySelector("button[type=submit]");
      tentar.textContent = "Tentar de novo";
      tentar.hidden = false;
    }
    if (!subindo.size) setTimeout(terminar, 0);
  });

  /* "Tentar de novo" é o mesmo botão: o arquivo continua escolhido. */
  document.body.addEventListener("submit", function (evento) {
    var campo = campoDe(evento.target);
    if (campo && campo.files.length) subindo.add(campo.id);
  });

  document.body.addEventListener("htmx:afterSettle", function (evento) {
    preparar();
    /* O botão ou o campo em que a pessoa estava saiu com o item, e o foco caía no começo da página.
       Só quando ele se perdeu: quem já foi a outro campo fica onde está. */
    var item = evento.detail.elt;
    var atual = document.activeElement;
    if (item && item.matches && item.matches("li.requisito") && (!atual || atual === document.body)) {
      item.focus({ preventScroll: true });
    }
  });

  function dizer(texto) {
    document.getElementById("espera-do-anexo").textContent = texto;
  }

  function faltou() {
    return document.querySelector("#documentos .recusa, #documentos .recusa-do-envio");
  }

  function terminar() {
    var fila = esperando;
    esperando = [];
    dizer("");
    fila.forEach(function (seguir) {
      seguir();
    });
  }

  function depois(seguir) {
    if (!subindo.size) return seguir();
    dizer(
      (subindo.size === 1 ? "Terminando de anexar 1 documento." : "Terminando de anexar " + subindo.size + " documentos.") +
        " A página segue sozinha."
    );
    esperando.push(function () {
      saindo = true;
      seguir();
    });
  }

  dados.addEventListener("submit", function (evento) {
    if (!subindo.size) return;
    evento.preventDefault();
    if (esperando.length) return;
    depois(function () {
      if (faltou()) {
        saindo = false;
        dizer("Um documento não foi anexado. Veja o motivo junto dele.");
        faltou().scrollIntoView({ block: "center" });
        return;
      }
      dados.requestSubmit();
    });
  });

  window.addEventListener("beforeunload", function (evento) {
    if (subindo.size && !saindo) evento.preventDefault();
  });

  window.anexosDaInscricao = { depois: depois };
  preparar();
})();
