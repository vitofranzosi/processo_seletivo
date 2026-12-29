/* A máscara do telefone, e a recusa antes do envio.

   **O telefone é exigido para enviar a inscrição** (206). O campo vazio leva a frase do servidor,
   com o exemplo de formato, no lugar do "Preencha este campo" do navegador; e nenhuma das duas
   frases oferece mais "deixe em branco". A escolha de modalidade continua sendo guardada com o
   campo vazio: `modalidade.js` usa `form.submit()`, que não lê esta validade.

   O campo aceitava qualquer coisa: `28934` era gravado como telefone. Um número errado custa a
   vaga — a comissão liga, não encontra ninguém e conclui que a pessoa desistiu.

   A máscara é escrita enquanto a pessoa digita, e não depois: ver `(27) 99999-` aparecendo diz o
   formato esperado sem nenhuma instrução escrita. O servidor continua decidindo — `telefone_valido`
   recusa o que não tiver dez ou onze dígitos, com ou sem este arquivo — e a mensagem aqui é a
   mesma que ele devolveria.

   Apagar continua funcionando: a máscara é recalculada a partir dos dígitos, então o cursor nunca
   fica preso atrás de um parêntese que a pessoa não consegue remover.

   **Também o contato do Edital, na gestão** (238, UX-4101): o campo com `data-telefone` ganha a
   mesma máscara e a mesma recusa, mas é opcional — vazio, ele está certo. */
(function () {
  /* `+55 27 99999-0000` é como a agenda do celular e o autopreenchimento entregam um número
     brasileiro. Sem tirar o código do país, os onze primeiros dígitos viravam `(55) 27999-9900`:
     outro número, que o servidor recusava, e a pessoa redigitava o que estava certo (206).

     Só com o `+` na frente, como no servidor: 55 também é DDD, do Rio Grande do Sul, e tirar os
     dois primeiros dígitos de qualquer número comprido trocaria o telefone de quem é de lá e
     esbarrou numa tecla a mais. Quem digita não chega aqui — a máscara apaga o `+` na primeira
     tecla —; chega quem cola ou autopreenche o número inteiro de uma vez. */
  function digitos(valor) {
    var texto = (valor || "").replace(/^\s+/, "");
    var numero = texto.replace(/\D/g, "");
    if (texto.charAt(0) === "+" && numero.slice(0, 2) === "55") {
      numero = numero.slice(2);
    }
    return numero.slice(0, 11);
  }

  function mascarar(numero) {
    if (numero.length <= 2) {
      return numero.length ? "(" + numero : "";
    }
    if (numero.length <= 6) {
      return "(" + numero.slice(0, 2) + ") " + numero.slice(2);
    }
    if (numero.length <= 10) {
      return "(" + numero.slice(0, 2) + ") " + numero.slice(2, 6) + "-" + numero.slice(6);
    }
    return "(" + numero.slice(0, 2) + ") " + numero.slice(2, 7) + "-" + numero.slice(7);
  }

  function preparar(campo, opcional) {
    /* A marca de erro é do servidor até a pessoa mexer no campo. Ao carregar, este script só diz
       ao navegador o que falta; quem foi recusado — por não informar, ou por um DDD que não existe,
       que o script nem conhece — continua com a marca que o servidor pôs. Uma versão anterior
       refazia a marca ao carregar, pelo comprimento, e apagava justamente essas duas recusas (206). */
    var mexeu = false;

    function conferir() {
      var numero = digitos(campo.value);
      var vazio = numero.length === 0;
      var completo = numero.length === 10 || numero.length === 11;
      campo.setCustomValidity(
        completo || (vazio && opcional)
          ? ""
          : vazio
            ? "Informe seu telefone com DDD, como (27) 99999-0000."
            : "Confira o telefone: informe o DDD e o número, como (27) 99999-0000."
      );
      if (!mexeu) {
        return;
      }
      if (completo || (vazio && opcional)) {
        campo.removeAttribute("aria-invalid");
      } else {
        campo.setAttribute("aria-invalid", "true");
      }
    }

    campo.addEventListener("input", function () {
      var noFim = campo.selectionStart === campo.value.length;
      campo.value = mascarar(digitos(campo.value));
      if (noFim) {
        campo.setSelectionRange(campo.value.length, campo.value.length);
      }
      mexeu = true;
      conferir();
    });
    campo.addEventListener("blur", conferir);
    conferir();
  }

  var daInscricao = document.getElementById("telefone");
  if (daInscricao) {
    preparar(daInscricao, false);
  }
  Array.prototype.forEach.call(document.querySelectorAll("[data-telefone]"), function (campo) {
    preparar(campo, true);
  });
})();
