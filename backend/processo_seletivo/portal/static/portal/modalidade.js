/* Guardar a escolha de modalidade na hora.
 *
 * A escolha decide quais documentos são pedidos, e antes ela só era gravada ao avançar: quem
 * escolhia a modalidade reservada continuava vendo a lista antiga e o aviso de "todos enviados",
 * e descobria o terceiro documento na revisão — quando já se considerava pronta. Quem saía e
 * voltava reencontrava o campo em branco.
 *
 * Submete o formulário que já existe, com `acao=guardar`; o servidor grava e devolve a página
 * recarregada, no mesmo ponto. Sem JavaScript, nada disso acontece e nada quebra: a escolha é
 * gravada ao clicar em "Revisar inscrição", como sempre foi.
 *
 * **Com as setas, só ao sair do grupo** (276). Num grupo de opções, cada seta já marca a seguinte:
 * guardar a cada uma recarregaria a página no meio do caminho, e quem usa o teclado nunca chegaria à
 * terceira opção.
 */
(function () {
  "use strict";
  var grupo = document.querySelector("fieldset[data-guardar]");
  if (!grupo || !grupo.form) return;

  var aoAbrir = marcada();
  var guardada = aoAbrir;
  var pelasSetas = false;
  var emCurso = false; // espera os arquivos que estão subindo
  var apertando = null;

  function marcada() {
    var opcao = grupo.querySelector("input[name=modalidade]:checked");
    return opcao ? opcao.value : null;
  }

  function liberar() {
    emCurso = false;
  }

  function desistir() {
    Array.prototype.forEach.call(grupo.querySelectorAll("input[name=modalidade]"), function (opcao) {
      opcao.checked = opcao.value === guardada;
    });
    liberar();
  }

  function enviar() {
    var acao = document.createElement("input");
    acao.type = "hidden";
    acao.name = "acao";
    acao.value = "guardar";
    grupo.form.appendChild(acao);
    /* A âncora vai no pedido: a resposta volta a este ponto também quando não redireciona. */
    var destino = grupo.form.getAttribute("action");
    grupo.form.action = window.location.pathname + "#concorrencia";
    grupo.form.submit();
    acao.remove();
    if (destino === null) grupo.form.removeAttribute("action");
    else grupo.form.setAttribute("action", destino);
    /* Quem corrige a escolha antes de a página voltar manda outra, e a última vale. */
    guardada = marcada();
    liberar();
  }

  function guardar() {
    if (emCurso || marcada() === null || marcada() === guardada) return;
    emCurso = true;
    // A página vai recarregar, e interromperia o arquivo que ainda está subindo (275).
    if (window.anexosDaInscricao) window.anexosDaInscricao.antesDeRecarregar(enviar, desistir, liberar);
    else enviar();
  }

  grupo.addEventListener("keydown", function (evento) {
    pelasSetas = evento.key.indexOf("Arrow") === 0;
    apertando = null;
    if (evento.key === " ") setTimeout(guardar, 0);
  });
  grupo.addEventListener("pointerdown", function () {
    pelasSetas = false;
  });
  grupo.addEventListener("change", function () {
    if (!pelasSetas) guardar();
  });
  /* Sair das opções, ainda que para o link do Edital, que fica dentro do grupo. */
  grupo.addEventListener("focusout", function (evento) {
    /* Recarregar entre apertar e soltar o botão perdia o clique, e "Revisar" grava a escolha. */
    if (apertando) return;
    if (!evento.relatedTarget || evento.relatedTarget.name !== "modalidade") guardar();
  });
  document.addEventListener("pointerdown", function (evento) {
    var botao = evento.target.closest && evento.target.closest("button");
    apertando = botao && botao.type === "submit" && botao.form === grupo.form ? botao : null;
  }, true);
  window.addEventListener("pageshow", function (evento) {
    liberar();
    if (evento.persisted) guardada = aoAbrir; // Voltou pelo navegador, sem recarregar.
  });
  /* A volta depois de guardar: quem usa o teclado continua na opção escolhida, e a opção diz que a
     escolha foi guardada. No `load`, porque o navegador trata a âncora depois deste script. Com a
     âncora no endereço o navegador ignora o `autofocus`, e a recusa de um campo ficava fora da
     tela: por isso ela vem antes, e a âncora sai do endereço depois de cumprida. */
  window.addEventListener("load", function () {
    if (window.location.hash !== "#concorrencia") return;
    window.history.replaceState(null, "", window.location.pathname + window.location.search);
    if (document.activeElement && document.activeElement !== document.body) return;
    var recusado = grupo.form.querySelector("[autofocus]");
    var escolhida = grupo.querySelector("input[name=modalidade]:checked");
    if (recusado) recusado.focus();
    else if (escolhida) escolhida.focus({ preventScroll: true });
  });
})();
