/* O preenchimento assistido por CEP (029, T030).

   **Isto é melhoria, e não regra.** Com o script bloqueado, a pessoa digita município e UF à mão e
   o envio conclui igual: quem decide o código IBGE é o servidor, que o deriva da referência e
   ignora o que o formulário mandar (FR-388). Este arquivo existe para poupar digitação, nunca para
   validar endereço.

   **Nada do candidato é guardado no navegador.** Guardar os CEPs já consultados seria a otimização
   óbvia — e é exatamente o que a varredura do canal do candidato existe para impedir. Ela percorre
   todo `.js` e `.html` do portal atrás das quatro formas de armazenamento local e alcança este
   arquivo automaticamente.

   Os nomes daquelas quatro APIs não são escritos aqui de propósito: **a varredura lê o comentário**.
   A primeira redação deste bloco as citava para explicar a proibição, e foi reprovada por prometer
   em prosa o que não fazia em código — uma armadilha que este repositório já pagou antes.

   **CEP não reconhecido abre os campos e não culpa quem digitou** (UX-055, FR-390). Base ausente,
   desatualizada ou sem aquele CEP são o mesmo caso para quem preenche, e nenhum deles impede o
   envio. A mensagem diz o que fazer — preencher à mão —, e não que o CEP está errado: ele pode
   estar certo e a base é que não o conhece.

   **O que veio de um CEP sai com ele.** Rua e bairro são sugestão e não sobrescrevem o que a pessoa
   escreveu — e a primeira redação lia "campo preenchido" como "a pessoa escreveu". Quem corrigia um
   CEP digitado errado enviava a rua do CEP anterior com o município do novo, e o registro ainda
   saía marcado como conferido. Por isso o script lembra o que ele mesmo pôs em cada campo. */
(function () {
  var cep = document.getElementById("cep");
  if (!cep) {
    return;
  }

  var rota = cep.getAttribute("data-rota-do-cep");
  var token = cep.getAttribute("data-csrf");
  /* Município e UF são somente leitura **enquanto** a referência responde, e voltam a abrir quando
     ela não responde. Não é o mesmo que derivado: o código IBGE nunca é editável, em nenhum dos
     dois casos, e por isso não aparece nesta lista nem em campo nenhum. */
  var FECHAM = ["municipio", "uf"];
  var SUGERIDOS = ["logradouro", "bairro"];
  var TODOS = SUGERIDOS.concat(FECHAM);
  /* O CEP em consulta ou já respondido. Vazio depois de uma falha, para que sair do campo de novo
     tente outra vez. */
  var ultimo = "";
  /* Qual consulta está valendo. Pelo número do CEP não dá para saber: quem volta ao primeiro CEP tem
     duas consultas iguais a caminho, e a falha da antiga descartava a resposta da nova. */
  var pedido = 0;
  /* O CEP de onde veio o que está na tela, e o valor que veio dele em cada campo. O que a pessoa
     mudar depois deixa de ser igual ao guardado aqui, e passa a ser dela. */
  var aplicado = "";
  var postos = {};
  /* A frase de antes da consulta. A página que já traz o endereço nasce com outra. */
  var fraseInicial = aviso() ? aviso().getAttribute("data-antes") || aviso().textContent : "";

  function campo(nome) {
    return document.getElementById(nome);
  }

  function aviso() {
    return document.getElementById("aviso-do-cep");
  }

  function digitos(valor) {
    return (valor || "").replace(/\D/g, "");
  }

  /* Município e UF fechados se leem, e não se mostram como campo (246, UX-4175): trancados, um deles
     era igual aos campos que se escrevem. Os dois continuam na página, e voltam quando se abrem. */
  function lerOMunicipio(sim) {
    var lido = document.getElementById("municipio-do-cep");
    if (!lido) {
      return;
    }
    if (sim) {
      lido.querySelector("[data-valor]").textContent = campo("municipio").value + " – " + campo("uf").value;
    }
    lido.hidden = !sim;
    Array.prototype.forEach.call(document.querySelectorAll("[data-fecha-com-o-cep]"), function (caixa) {
      caixa.hidden = sim;
    });
  }

  function abrir() {
    FECHAM.forEach(function (nome) {
      var alvo = campo(nome);
      if (alvo) {
        alvo.removeAttribute("readonly");
        alvo.disabled = false;
      }
    });
    lerOMunicipio(false);
  }

  /* **`readonly` não existe para `<select>`**, e foi assim que a UF continuou editável enquanto o
     município travava: o atributo era escrito, o navegador o ignorava, e o teste — que modelava a
     UF como `<input>` — nunca viu. Para a lista, o que fecha é `disabled`.

     Fechar a UF com `disabled` faz o campo **não** viajar no `POST`, e isso é inofensivo aqui: com
     o CEP reconhecido, quem decide município e UF é a referência, e o servidor os deriva dela
     ignorando o que o formulário mandar. É a mesma regra que já vale para o código IBGE. */
  function fechar() {
    FECHAM.forEach(function (nome) {
      var alvo = campo(nome);
      if (!alvo) {
        return;
      }
      if (String(alvo.tagName || "").toUpperCase() === "SELECT") {
        alvo.disabled = true;
      } else {
        alvo.setAttribute("readonly", "readonly");
      }
    });
    lerOMunicipio(true);
  }

  function por(nome, valor) {
    var alvo = campo(nome);
    if (alvo) {
      alvo.value = valor;
      postos[nome] = valor;
      /* Preencher por script não avisa ninguém, e a frase da recusa ficava ao lado do município já
         preenchido (246). */
      if (window.Requerimento) {
        window.Requerimento.limpar(nome);
      }
    }
  }

  /* Tira da tela o que veio do CEP anterior, e só isso. Acontece **antes** da resposta: quem troca
     o CEP e envia em seguida, com a rede lenta, manda campo vazio — que a página acusa —, e não o
     endereço de outro lugar. */
  function retirar() {
    TODOS.forEach(function (nome) {
      var alvo = campo(nome);
      if (alvo && postos[nome] && alvo.value === postos[nome]) {
        alvo.value = "";
      }
    });
    postos = {};
    aplicado = "";
    abrir();
  }

  function enumerar(nomes) {
    var ultimoNome = nomes[nomes.length - 1];
    return nomes.length < 2 ? ultimoNome : nomes.slice(0, -1).join(", ") + " e " + ultimoNome;
  }

  function dizer(texto) {
    var caixa = aviso();
    if (caixa) {
      caixa.textContent = texto;
    }
  }

  function aplicar(numero, resposta) {
    mostrarOEndereco();
    if (!resposta.conferido) {
      retirar();
      dizer("CEP não encontrado. Preencha o endereço à mão — isso não impede o envio.");
      return;
    }
    FECHAM.forEach(function (nome) {
      if (resposta[nome]) {
        por(nome, resposta[nome]);
      }
    });
    /* Sugeridos, e não impostos: um CEP de logradouro traz o nome genérico da via, e quem mora lá
       às vezes o escreve melhor. Sobrescrever o que a pessoa digitou apagaria a correção dela uma
       tecla depois. O que ela escreveu fica, e a frase pede que confira. */
    var vieram = [];
    var mantidos = [];
    SUGERIDOS.forEach(function (nome) {
      var alvo = campo(nome);
      if (!alvo || !resposta[nome]) {
        return;
      }
      if (!alvo.value || alvo.value === resposta[nome]) {
        por(nome, resposta[nome]);
        vieram.push(nome === "logradouro" ? "a rua" : "o bairro");
      } else {
        mantidos.push(nome === "logradouro" ? "a rua" : "o bairro");
      }
    });
    aplicado = numero;
    fechar();
    /* O CEP da cidade inteira não traz a rua, e o cursor vai para ela. */
    var temRua = campo("logradouro") && campo("logradouro").value;
    var frase = temRua ? "Endereço encontrado." : "Cidade encontrada. Escreva a rua.";
    if (mantidos.length) {
      frase += " Confira " + enumerar(mantidos) + ": mantivemos o que você escreveu.";
    } else if (temRua && vieram.length) {
      /* O que foi preenchido e ainda se pode mudar (UX-055 da 029). */
      frase += " Confira " + enumerar(vieram) + ".";
    }
    dizer(frase);
    levarAoQueFalta();
  }

  /* O endereço aparece depois do CEP (246, FR-14809). Nasce recolhido só para quem não tem nada dele:
     o município que veio da inscrição, ou o que já foi respondido, fica à vista. */
  var bloco = document.querySelector("[data-endereco]");

  function recolher() {
    if (!bloco || digitos(cep.value) || document.querySelector("[data-endereco] [aria-invalid]")) {
      return;
    }
    bloco.hidden = TODOS.every(function (nome) {
      var alvo = campo(nome);
      return !alvo || !alvo.value;
    });
  }

  function mostrarOEndereco() {
    if (bloco) {
      bloco.hidden = false;
    }
  }

  /* O cursor vai ao próximo dado que só a pessoa sabe: o número da casa, ou a rua, quando o CEP é da
     cidade inteira. **Só se ela ainda está no campo**: com a rede lenta, quem já seguiu em frente
     seria puxado de volta (246). */
  function levarAoQueFalta() {
    if (document.activeElement !== cep) {
      return;
    }
    var rua = campo("logradouro");
    var alvo = rua && !rua.value ? rua : campo("numero");
    if (alvo) {
      alvo.focus();
    }
  }

  function consultar() {
    var numero = digitos(cep.value);
    if (numero.length !== 8) {
      /* CEP apagado ou pela metade não é CEP, e o município do anterior não pode continuar trancado
         sobre ele. Avançar `pedido` descarta a resposta que ainda estiver a caminho. */
      pedido += 1;
      ultimo = "";
      if (aplicado) {
        retirar();
      }
      dizer(numero ? "O CEP tem oito números." : fraseInicial);
      return;
    }
    if (numero === ultimo) {
      return;
    }
    ultimo = numero;
    pedido += 1;
    var este = pedido;
    /* Com o traço, como se escreve. */
    cep.value = numero.slice(0, 5) + "-" + numero.slice(5);
    if (numero !== aplicado) {
      retirar();
    }
    dizer("Consultando o CEP…");
    var corpo = new FormData();
    corpo.append("cep", numero);
    corpo.append("csrfmiddlewaretoken", token);
    fetch(rota, { method: "POST", body: corpo, credentials: "same-origin" })
      .then(function (resposta) {
        return resposta.json();
      })
      .then(function (resposta) {
        /* **A resposta de um CEP que já não está no campo é descartada.** Com a rede lenta, a do
           primeiro chegava depois da do segundo e trancava o município errado. */
        if (este === pedido) {
          aplicar(numero, resposta);
        }
      })
      .catch(function () {
        /* **A falha do serviço não pode travar ninguém** (FR-390). Rede fora, servidor fora,
           resposta ilegível — os três são o mesmo caso para quem preenche: os campos abrem e o
           envio segue. Um `catch` que exibisse erro técnico faria a pessoa achar que perdeu o
           formulário. */
        if (este !== pedido) {
          return;
        }
        ultimo = "";
        mostrarOEndereco();
        abrir();
        dizer("Não conseguimos consultar o CEP agora. Preencha à mão — isso não impede o envio.");
      });
  }

  /* O endereço que a página já trouxe preenchido: quem sabe o que nele veio do CEP é o servidor,
     que o marca. Sem isto, trocar o CEP de um requerimento guardado manteria a rua antiga. */
  TODOS.forEach(function (nome) {
    var alvo = campo(nome);
    if (alvo && alvo.getAttribute("data-do-cep") !== null) {
      postos[nome] = alvo.value;
      aplicado = digitos(cep.value);
    }
  });

  /* No oitavo número, sem esperar a pessoa sair do campo (246, FR-14809): quem digita o CEP olha para
     a rua logo abaixo, e ela continuava vazia. Antes do oitavo, nada: cobrar "oito números" de quem
     ainda digita o quarto é ruído. */
  cep.addEventListener("input", function () {
    if (digitos(cep.value).length === 8) {
      consultar();
    }
  });
  cep.addEventListener("blur", consultar);
  cep.addEventListener("change", consultar);

  recolher();
})();
