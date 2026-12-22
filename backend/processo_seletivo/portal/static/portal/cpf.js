/* A máscara do CPF, e a recusa ao sair do campo (`data-cpf`).

   A 009 tinha as duas coisas (T132), e a 010 as perdeu sem querer: o script morreu junto com a tela
   de identificação, e o campo renasceu em "Seus dados" sem ele. O servidor continua decidindo —
   `cpf_valido` recusa o mesmo, com ou sem este arquivo —, e as mensagens daqui são as dele.

   - **Os pontos e o traço** aparecem enquanto a pessoa digita. O cursor fica depois do mesmo número
     de dígitos em que estava: levá-lo ao fim impedia corrigir um dígito no meio.
   - **O dígito a mais fica à vista**, e é recusado ao sair. Cortá-lo em onze, como a 009 fazia,
     trocava em silêncio o número de quem acrescentasse um dígito no meio.
   - **`data-cpf="exigir"`** segura também o envio. É da tela que confirma participação anterior,
     onde cada envio gasta uma tentativa, e um CPF malformado a gastaria à toa. Em "Seus dados" o
     envio segue: o servidor responde os três campos de uma vez. */
(function () {
  "use strict";

  function digitos(valor) {
    return valor.replace(/[^0-9]/g, "");
  }

  function mascarar(numero) {
    var escrito = numero.slice(0, 3);
    if (numero.length > 3) {
      escrito += "." + numero.slice(3, 6);
    }
    if (numero.length > 6) {
      escrito += "." + numero.slice(6, 9);
    }
    if (numero.length > 9) {
      escrito += "-" + numero.slice(9);
    }
    return escrito;
  }

  function posicaoDepoisDe(valor, quantos) {
    var posicao = 0;
    for (var vistos = 0; vistos < quantos && posicao < valor.length; posicao += 1) {
      if (/[0-9]/.test(valor.charAt(posicao))) {
        vistos += 1;
      }
    }
    return posicao;
  }

  /* O cálculo de `inscricoes/domain/pessoais.cpf_valido`. */
  function valido(numero) {
    if (/^(\d)\1{10}$/.test(numero)) {
      return false;
    }
    for (var tamanho = 9; tamanho <= 10; tamanho += 1) {
      var soma = 0;
      for (var i = 0; i < tamanho; i += 1) {
        soma += Number(numero.charAt(i)) * (tamanho + 1 - i);
      }
      if (((soma * 10) % 11) % 10 !== Number(numero.charAt(tamanho))) {
        return false;
      }
    }
    return true;
  }

  function recusaDe(valor) {
    var numero = digitos(valor);
    if (numero.length !== 11) {
      return "Informe um CPF com 11 dígitos.";
    }
    return valido(numero) ? "" : "Estes números não formam um CPF válido. Confira o que digitou.";
  }

  function ligar(campo) {
    var idDaRecusa = "erro-" + campo.id;
    var clicandoAbaixo = false;

    function limpar() {
      var recusa = document.getElementById(idDaRecusa);
      if (recusa) {
        recusa.remove();
      }
      campo.removeAttribute("aria-invalid");
      campo.removeAttribute("aria-describedby");
    }

    function mostrar(mensagem) {
      limpar();
      var recusa = document.createElement("span");
      recusa.className = "recusa";
      recusa.id = idDaRecusa;
      recusa.setAttribute("role", "alert");
      recusa.textContent = mensagem;
      campo.insertAdjacentElement("afterend", recusa);
      campo.setAttribute("aria-invalid", "true");
      campo.setAttribute("aria-describedby", idDaRecusa);
    }

    campo.addEventListener("input", function (evento) {
      var bruto = campo.value;
      var cursor = campo.selectionStart === null ? bruto.length : campo.selectionStart;
      var novo = mascarar(digitos(bruto));
      if (novo !== bruto) {
        campo.value = novo;
        if (document.activeElement === campo) {
          var posicao = posicaoDepoisDe(novo, digitos(bruto.slice(0, cursor)).length);
          // A tecla Delete sobre o ponto: ele volta, e o cursor passa dele em vez de ficar preso.
          if (evento.inputType === "deleteContentForward" && /[.\-]/.test(novo.charAt(posicao))) {
            posicao += 1;
          }
          campo.setSelectionRange(posicao, posicao);
        }
      }
      // A recusa, inclusive a do servidor, é do número anterior.
      limpar();
    });

    /* Quem sai do campo clicando num botão, num link ou num rótulo não recebe a recusa aqui: ela
       empurraria o alvo para baixo entre apertar e soltar, e o clique se perderia. O envio responde
       no lugar. */
    document.addEventListener("pointerdown", function (evento) {
      clicandoAbaixo = Boolean(evento.target.closest("button, a, label"));
    }, true);
    campo.addEventListener("focus", function () {
      clicandoAbaixo = false;
    });
    campo.addEventListener("blur", function () {
      // Trocou de aba ou de aplicativo, talvez para conferir o número: o campo continua sendo dela.
      if (document.activeElement === campo) {
        return;
      }
      var recusa = campo.value && !clicandoAbaixo ? recusaDe(campo.value) : "";
      if (recusa) {
        mostrar(recusa);
      }
    });

    if (campo.getAttribute("data-cpf") === "exigir") {
      campo.form.addEventListener("submit", function (evento) {
        var recusa = recusaDe(campo.value);
        if (recusa) {
          evento.preventDefault();
          mostrar(recusa);
          campo.focus();
        }
      });
    }
  }

  document.querySelectorAll("input[data-cpf]").forEach(ligar);
})();
