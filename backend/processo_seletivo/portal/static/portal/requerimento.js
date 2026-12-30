/* ENTER avança para o campo seguinte, e não envia o formulário (029).

   **O que acontecia sem este arquivo.** Num formulário com dois botões de envio, o navegador trata
   ENTER como clique no **primeiro** deles — que aqui é `Guardar e continuar depois`. Quem apertasse
   ENTER no quinto campo, por reflexo de quem preenche formulário, era levado embora da tela no meio
   do preenchimento. Não perdia o que digitou, porque guardar grava; perdia o lugar, a rolagem e a
   linha de raciocínio, e voltava sem saber por quê.

   **Por que avançar, e não apenas impedir.** Impedir seria corrigir o defeito e deixar a tecla
   morta — e num formulário de vinte campos ENTER é o que a mão faz. Avançar é o que quem preenche
   espera, e é o comportamento que planilha, caixa eletrônico e formulário de balcão ensinaram.

   **O que NÃO é tocado.** A área de texto, onde ENTER é quebra de linha e não navegação. A caixa
   de aceite, onde ENTER é o gesto de marcar. E os botões, onde ENTER é o clique — quem chega ao
   `Enviar requerimento` pelo teclado precisa poder acioná-lo assim.

   **O TAB continua sendo o TAB.** Este arquivo não reordena nada e não escreve `tabindex`: a ordem
   de foco é a ordem do documento, que é a ordem visual. Quem navega por leitor de tela encontra
   exatamente o que encontraria sem o script — e é por isso que a página funciona com ele bloqueado.
*/
(function () {
  var formulario = document.getElementById("formulario-do-requerimento");
  if (!formulario) {
    return;
  }

  /* O que ENTER faz, por tipo de controle. Três respostas, e nenhuma delas é "enviar".

     `passa`   — a tecla é do navegador: quebra linha na área de texto, aciona o botão.
     `avanca`  — vai para o campo seguinte, que é o caso dos vinte campos.
     `segura`  — não faz nada, e principalmente **não envia**.

     `segura` existe para a caixa de aceite. Ela é o último controle antes dos botões, e é onde a
     cadeia de ENTER termina: deixar a tecla passar ali faria o navegador acionar o primeiro botão
     de envio — que é `Guardar e continuar depois` — e a pessoa seria levada embora no gesto
     seguinte ao de ler a declaração. Aceitar é ato deliberado (`UX-056`): quem chegou aqui lê,
     marca com a barra de espaço, e vai ao botão pelo TAB. */
  function oQueEnterFaz(elemento) {
    if (!elemento || elemento.disabled || elemento.readOnly) {
      return "passa";
    }
    var etiqueta = nomeDe(elemento);
    if (etiqueta === "TEXTAREA" || etiqueta === "BUTTON") {
      return "passa";
    }
    if (etiqueta === "INPUT" && elemento.type === "submit") {
      return "passa";
    }
    if (etiqueta === "INPUT" && elemento.type === "checkbox") {
      return "segura";
    }
    return etiqueta === "INPUT" || etiqueta === "SELECT" ? "avanca" : "passa";
  }

  /* **`form.elements` traz o `<fieldset>` junto dos controles**, e é a armadilha deste arquivo: a
     primeira redação passava o foco para a caixa do grupo, que não o aceita, e a cadeia parava no
     último campo de cada seção — ENTER funcionava dentro de *Sobre você* e morria ao chegar em
     *Filiação*. A lista abaixo é de controles, e não de "o que a coleção do formulário devolve". */
  var CONTROLES = ["INPUT", "SELECT", "TEXTAREA", "BUTTON"];

  /* **`tagName` normalizado, e a razão não é preciosismo.** O DOM devolve o nome em maiúsculas para
     elemento HTML; o shim que executa estes scripts fora do navegador devolve em minúsculas. Um
     script que compara com literal maiúsculo funciona no navegador e **passa reto** no teste — que
     é a pior das duas falhas, porque ela aprova calada. */
  function nomeDe(elemento) {
    return String(elemento.tagName || "").toUpperCase();
  }

  /* O bloco fechado (246, FR-14808) guarda campos que ninguém vê: ENTER passa por ele. */
  function estaRecolhido(elemento) {
    for (var pai = elemento.parentNode; pai; pai = pai.parentNode) {
      if (nomeDe(pai) === "DETAILS" && !pai.open) {
        return true;
      }
    }
    return false;
  }

  function focaveis() {
    return Array.prototype.filter.call(formulario.elements, function (elemento) {
      if (CONTROLES.indexOf(nomeDe(elemento)) === -1) {
        return false;
      }
      if (elemento.type === "hidden" || elemento.disabled || estaRecolhido(elemento)) {
        return false;
      }
      /* Campo escondido por qualquer razão não recebe foco: mandar o foco para o que não se vê é
         pior do que não mover — a pessoa digita e não vê onde. */
      return elemento.offsetParent !== null || nomeDe(elemento) === "SELECT";
    });
  }

  formulario.addEventListener("keydown", function (evento) {
    if (evento.key !== "Enter" || evento.shiftKey || evento.ctrlKey || evento.metaKey) {
      return;
    }
    var acao = oQueEnterFaz(evento.target);
    if (acao === "passa") {
      return;
    }
    /* Prevenido nos dois casos restantes: é isto que impede o envio acidental, e é a metade da
       correção que importa mais do que o avanço. */
    evento.preventDefault();
    if (acao === "segura") {
      return;
    }
    var lista = focaveis();
    var posicao = lista.indexOf(evento.target);
    /* As opções de uma pergunta são um campo só: ENTER sai dela, e não anda de faixa em faixa. */
    var seguinte = lista.slice(posicao + 1).filter(function (elemento) {
      return evento.target.type !== "radio" || elemento.name !== evento.target.name;
    })[0];
    if (!seguinte) {
      return;
    }
    seguinte.focus();
    /* O cursor no fim do que já estava escrito, e não selecionando tudo: quem avança para um campo
       pré-preenchido quer **conferir** e corrigir a ponta, não apagar com a primeira tecla. */
    if (typeof seguinte.setSelectionRange === "function" && seguinte.type === "text") {
      var fim = seguinte.value.length;
      try {
        seguinte.setSelectionRange(fim, fim);
      } catch (erro) {
        /* Alguns tipos de campo recusam seleção; mover o foco já é o essencial. */
      }
    }
  });

  // --- A falta e a recusa, no campo -------------------------------------------------------------

  function doCampo(nome) {
    return document.getElementById("erro-" + nome);
  }

  function controles(nome) {
    return Array.prototype.filter.call(formulario.elements, function (elemento) {
      return elemento.name === nome && elemento.type !== "hidden";
    });
  }

  /* Quantas ainda faltam, ao lado do botão: quem está respondendo vê o número cair (246, FR-14806). */
  function recontar() {
    var linha = document.querySelector("[data-quantas]");
    if (!linha) {
      return;
    }
    /* Só o que está à vista: declarar-se emancipada esconde o responsável, e ele deixa de faltar. */
    var quantas = Array.prototype.filter.call(formulario.querySelectorAll(".falta"), function (marca) {
      return marca.offsetParent !== null;
    }).length;
    linha.parentNode.hidden = !quantas;
    linha.textContent = quantas === 1 ? "Falta 1 resposta." : "Faltam " + quantas + " respostas.";
  }

  /* A frase pode já ter saído — o `cpf.js` tira a dele enquanto a pessoa digita —, e a borda do campo
     sai junto do mesmo jeito. */
  function limpar(nome) {
    var frase = doCampo(nome);
    var marcados = controles(nome).filter(function (controle) {
      return frase || controle.closest(".campo.com-erro");
    });
    if (frase) {
      frase.remove();
    }
    marcados.forEach(function (controle) {
      controle.removeAttribute("aria-invalid");
      var descrito = (controle.getAttribute("aria-describedby") || "").split(" ").filter(function (id) {
        return id && id !== "erro-" + nome;
      });
      if (descrito.length) {
        controle.setAttribute("aria-describedby", descrito.join(" "));
      } else {
        controle.removeAttribute("aria-describedby");
      }
      var caixa = controle.closest(".campo");
      if (caixa) {
        caixa.classList.remove("com-erro");
      }
    });
    recontar();
  }

  /* A marca é do que estava no campo: mexeu, ela sai. Se ainda faltar, o próximo salvamento a traz de
     volta — quem decide é o servidor. */
  function mexeram(evento) {
    if (evento.target && evento.target.name) {
      limpar(evento.target.name);
    }
  }
  formulario.addEventListener("input", mexeram);
  formulario.addEventListener("change", mexeram);

  /* Marca o campo e leva o cursor a ele. Sem frase, é o que ficou em branco: a palavra "Falta" ao lado
     do rótulo. Devolve `false` se o campo não está nesta página. */
  function marcar(nome, frase) {
    var primeiro = controles(nome)[0];
    if (!primeiro) {
      return false;
    }
    limpar(nome);
    var caixa = primeiro.closest(".campo") || primeiro.parentNode;
    var marca = document.createElement("span");
    marca.id = "erro-" + nome;
    marca.className = frase ? "recusa" : "falta";
    marca.textContent = frase || "Falta";
    if (frase) {
      /* Embaixo do controle — que pode estar dentro do contorno do calendário (`data.js`), e aí o
         vizinho dele não é filho da caixa. */
      var envolto = primeiro;
      while (envolto.parentNode !== caixa) {
        envolto = envolto.parentNode;
      }
      caixa.insertBefore(marca, envolto.nextSibling);
    } else {
      caixa.querySelector("label, legend").appendChild(marca);
    }
    caixa.classList.add("com-erro");
    controles(nome).forEach(function (controle) {
      controle.setAttribute("aria-invalid", "true");
      var descrito = (controle.getAttribute("aria-describedby") || "").split(" ").filter(Boolean);
      if (descrito.indexOf(marca.id) === -1) {
        controle.setAttribute("aria-describedby", [marca.id].concat(descrito).join(" "));
      }
    });
    if (window.Requerimento.abrirParte) {
      window.Requerimento.abrirParte(primeiro);
    }
    var recolhido = primeiro.closest("details:not([open])");
    if (recolhido) {
      recolhido.open = true;
    }
    primeiro.focus();
    return true;
  }
  window.Requerimento = { limpar: limpar, marcar: marcar };

  // --- O atendimento: o texto só para quem marca que precisa (246, D-005) -----------------------

  var precisa = document.getElementById("precisa-de-atendimento");
  var texto = document.getElementById("necessidade_especifica");
  if (precisa && texto) {
    var linhaDoTexto = document.querySelector("[data-texto-do-atendimento]");
    var guardado = texto.value;
    document.querySelector("[data-pergunta-do-atendimento]").hidden = false;
    /* Com a caixa à vista, opcional é marcá-la: marcada, o texto é pedido. */
    var opcional = linhaDoTexto.querySelector(".opcional");
    if (opcional) {
      opcional.hidden = true;
    }
    linhaDoTexto.hidden = !precisa.checked;
    precisa.addEventListener("change", function () {
      if (precisa.checked) {
        texto.value = guardado;
      } else {
        /* Vazio, e não desabilitado: o campo precisa viajar para apagar o que estava gravado. */
        guardado = texto.value;
        texto.value = "";
        limpar(texto.name);
      }
      linhaDoTexto.hidden = !precisa.checked;
      if (precisa.checked) {
        texto.focus();
      }
    });
    /* Só o script sabe que a caixa está marcada: para o servidor, atendimento em branco é não precisar.
       *Continuar* com ela marcada e nada escrito perderia o pedido em silêncio. */
    window.Requerimento.podeSeguir = function (botao) {
      if (!precisa.checked || texto.value.trim() || /^(voltar|guardar)$/.test(botao.name)) {
        return true;
      }
      if (!texto.offsetParent) {
        return true;
      }
      return !marcar(texto.name, "Conte do que você precisa, ou desmarque a opção acima.");
    };
  }
})();
