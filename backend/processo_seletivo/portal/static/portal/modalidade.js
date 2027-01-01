/* Guardar a escolha de modalidade na hora.
 *
 * A escolha decide quais documentos são pedidos, e antes ela só era gravada ao avançar: quem
 * escolhia a modalidade reservada continuava vendo a lista antiga e o aviso de "todos enviados",
 * e descobria o terceiro documento na revisão — quando já se considerava pronto. Quem saía e
 * voltava reencontrava o campo em branco.
 *
 * Submete o formulário que já existe, com `acao=guardar`; o servidor grava e devolve a página
 * recarregada. Sem JavaScript, nada disso acontece e nada quebra: a escolha é gravada ao clicar
 * em "Revisar inscrição", como sempre foi.
 */
(function () {
  "use strict";
  var campo = document.querySelector("select[data-guardar]");
  if (!campo || !campo.form) return;
  var guardada = campo.value;

  campo.addEventListener("change", function () {
    // O vazio só é resposta quando é a ampla concorrência, e aí o campo não é `required`; nos
    // demais é o convite a escolher, e guardá-lo seria pedir ao servidor uma recusa.
    if (!campo.value && campo.required) return;
    function guardar() {
      var acao = document.createElement("input");
      acao.type = "hidden";
      acao.name = "acao";
      acao.value = "guardar";
      campo.form.appendChild(acao);
      campo.form.submit();
    }
    // A página vai recarregar, e interromperia o arquivo que ainda está subindo (275).
    if (!window.anexosDaInscricao) return guardar();
    window.anexosDaInscricao.antesDeRecarregar(guardar, function () {
      campo.value = guardada;
    });
  });
})();
