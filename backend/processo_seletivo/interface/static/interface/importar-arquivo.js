/* Conferir o Edital exportado sem recarregar a página (253, D-004, UX-4557).

   O arquivo de um Edital exportado traz os anexos e pode ter dezenas de megabytes. O GPS não o
   guarda entre a conferência e a importação, e por isso o botão de importar precisa reenviá-lo.
   Se a conferência chegasse em outra página, o campo viria vazio e a pessoa escolheria o arquivo
   de novo — que é o que acontece sem este script, e funciona. Com ele, a conferência é desenhada
   dentro do mesmo formulário, e o arquivo continua escolhido.

   Só para o arquivo `.gps`. O arquivo de configuração (`.json`) segue pelo envio comum, como
   sempre: a conferência dele é outra página. O servidor é quem decide o tipo, pelo conteúdo; a
   extensão aqui só escolhe o caminho mais confortável. */
(function () {
  'use strict';

  var formulario = document.querySelector('[data-importar-arquivo]');
  if (!formulario || !window.fetch || !window.FormData) return;
  var campo = formulario.querySelector('input[type="file"]');
  var regiao = formulario.querySelector('[data-conferencia]');
  var falha = formulario.querySelector('[data-falha-do-envio]');
  if (!campo || !regiao) return;

  function eExportado() {
    var arquivo = campo.files && campo.files[0];
    return Boolean(arquivo) && /\.gps$/i.test(arquivo.name);
  }

  formulario.addEventListener('submit', function (evento) {
    var botao = evento.submitter;
    // O botão de importar tem endereço próprio: ele envia o formulário inteiro, com o arquivo.
    if (!eExportado() || (botao && botao.hasAttribute('formaction'))) return;
    evento.preventDefault();
    if (falha) falha.hidden = true;
    formulario.setAttribute('aria-busy', 'true');
    fetch(formulario.action, {
      method: 'POST',
      body: new FormData(formulario),
      headers: { 'X-Sem-Recarregar': '1' },
      credentials: 'same-origin',
    })
      .then(function (resposta) {
        if (!resposta.ok) throw new Error('recusado');
        return resposta.text();
      })
      .then(function (pedaco) {
        regiao.innerHTML = pedaco;
        var conferido = regiao.querySelector('[data-conferido]');
        if (conferido) conferido.focus();
      })
      .catch(function () {
        if (falha) falha.hidden = false;
      })
      .then(function () {
        formulario.removeAttribute('aria-busy');
      });
  });

  // Outro arquivo é outra conferência: a de antes não vale para ele.
  campo.addEventListener('change', function () {
    regiao.innerHTML = '';
    if (falha) falha.hidden = true;
  });
})();
