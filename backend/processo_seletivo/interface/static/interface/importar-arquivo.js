/* Conferir o Edital exportado sem recarregar a página (255, D-004, UX-4707).

   O arquivo de um Edital exportado traz os anexos e pode ter dezenas de megabytes. O GPS não o
   guarda entre a conferência e a importação, e por isso o botão de importar precisa reenviá-lo.
   Se a conferência chegasse em outra página, o campo viria vazio e a pessoa escolheria o arquivo
   de novo — que é o que acontece sem este script, e funciona. Com ele, a conferência é desenhada
   dentro do mesmo formulário, e o arquivo continua escolhido.

   Só para o arquivo `.gps`. O arquivo de configuração (`.json`) segue pelo envio comum, como
   sempre: a conferência dele é outra página. O servidor é quem decide o tipo, pelo conteúdo; a
   extensão aqui só escolhe o caminho mais confortável.

   Três cuidados, da revisão de código. **O pedaço se reconhece pelo cabeçalho**, e não pelo 200: a
   página do rascunho que deixou de estar vazio, a de um redirecionamento e a conferência da `183`
   não são o pedaço, e nesses casos o formulário segue pelo envio comum, que mostra o que o servidor
   respondeu. **O botão clicado é guardado no clique**, porque o `submitter` do evento não existe
   em navegador antigo, e sem ele importar viraria conferir de novo. **A conferência que veio com a
   página fica** quando a pessoa escolhe o arquivo: é o que a página pede que ela faça para
   importar, e o servidor recusa o arquivo que não for o conferido. */
(function () {
  'use strict';

  var formulario = document.querySelector('[data-importar-arquivo]');
  if (!formulario || !window.fetch || !window.FormData) return;
  var campo = formulario.querySelector('input[type="file"]');
  var regiao = formulario.querySelector('[data-conferencia]');
  var falha = formulario.querySelector('[data-falha-do-envio]');
  var grande = formulario.querySelector('[data-grande-demais]');
  var clicado = null;
  if (!campo || !regiao) return;

  function calar() {
    if (falha) falha.hidden = true;
    if (grande) grande.hidden = true;
  }

  formulario.addEventListener('click', function (evento) {
    var alvo = evento.target;
    clicado = alvo && alvo.closest ? alvo.closest('button, input[type="submit"]') : null;
  });

  function eExportado() {
    var arquivo = campo.files && campo.files[0];
    return Boolean(arquivo) && /\.gps$/i.test(arquivo.name);
  }

  formulario.addEventListener('submit', function (evento) {
    var botao = evento.submitter || clicado;
    clicado = null;
    // O botão de importar tem endereço próprio: ele envia o formulário inteiro, com o arquivo.
    if (!eExportado() || (botao && botao.hasAttribute('formaction'))) return;
    evento.preventDefault();
    calar();
    formulario.setAttribute('aria-busy', 'true');
    fetch(formulario.action, {
      method: 'POST',
      body: new FormData(formulario),
      headers: { 'X-Sem-Recarregar': '1' },
      credentials: 'same-origin',
    })
      .then(function (resposta) {
        if (resposta.headers.get('X-Conferencia-Do-Exportado') === '1') {
          return resposta.text().then(function (pedaco) {
            regiao.innerHTML = pedaco;
            regiao.removeAttribute('data-do-servidor');
            var conferido = regiao.querySelector('[data-conferido]');
            if (conferido) conferido.focus();
          });
        }
        // O proxy recusou pelo tamanho, antes de o GPS ver o arquivo: reenviar não adianta.
        if (resposta.status === 413) {
          if (grande) grande.hidden = false;
          return undefined;
        }
        // Qualquer outra resposta é uma página, e quem a mostra é o envio comum do formulário.
        // `submit()` não dispara este ouvinte de novo.
        formulario.submit();
        return undefined;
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
    calar();
    if (regiao.hasAttribute('data-do-servidor')) return;
    regiao.innerHTML = '';
  });
})();
