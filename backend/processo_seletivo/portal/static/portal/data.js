/* A data de nascimento com máscara e calendário (191, D-007).

   O campo da 180 é texto, e continua texto: sem este arquivo, a pessoa digita dia/mês/ano com a dica
   e o servidor confere (FR-9348). Com ele:

   - **A máscara** (`data-data`) põe as barras enquanto a pessoa digita só os números, e aceita quem
     digita as barras — inclusive `7/3/1998`, que o servidor aceita. Ela não é recalculada a partir
     dos dígitos, como a do telefone, porque aqui a barra digitada tem sentido: `7/` fecha o dia.
     O cursor fica depois do mesmo número de dígitos em que estava (UX-1163): recolocá-lo sempre no
     fim tornava impossível corrigir o mês sem apagar o ano.
   - **O valor colado ou preenchido pelo navegador** em `aaaa-mm-dd` vira `dd/mm/aaaa` (FR-9342).
   - **O calendário** (`data-calendario`) começa pela década, depois o ano, o mês e o dia (FR-9343).
     O seletor nativo abre no mês corrente e obriga a rolar décadas no celular — é o que a UX-1000 da
     180 recusou. Os limites vêm do servidor (`data-minima`, `data-maxima`), porque o relógio do
     aparelho pode estar errado.

   Nada é gravado no aparelho, e nada sai antes de a pessoa guardar o formulário (FR-9348). */
(function () {
  "use strict";

  var MESES = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"
  ];
  var SEMANA = ["dom", "seg", "ter", "qua", "qui", "sex", "sáb"];

  function dois(numero) {
    return (numero < 10 ? "0" : "") + numero;
  }

  function chave(ano, mes, dia) {
    return ano * 10000 + mes * 100 + dia;
  }

  function diasNoMes(ano, mes) {
    return new Date(ano, mes, 0).getDate();
  }

  function lerIso(texto) {
    var partes = /^(\d{4})-(\d{2})-(\d{2})$/.exec(texto || "");
    return partes ? { ano: +partes[1], mes: +partes[2], dia: +partes[3] } : null;
  }

  // --- Máscara ---------------------------------------------------------------------------------

  /* `1998-03-07` (o preenchimento de alguns navegadores) e `7/3/1998` completos viram `07/03/1998`. */
  function normalizar(valor) {
    var iso = /^\s*(\d{4})-(\d{1,2})-(\d{1,2})\s*$/.exec(valor);
    if (iso) {
      return dois(+iso[3]) + "/" + dois(+iso[2]) + "/" + iso[1];
    }
    var barras = /^\s*(\d{1,2})\/(\d{1,2})\/(\d{4})\s*$/.exec(valor);
    if (barras) {
      return dois(+barras[1]) + "/" + dois(+barras[2]) + "/" + barras[3];
    }
    return null;
  }

  var MAXIMOS = [2, 2, 4];

  /* Os dígitos distribuídos a partir da parte `fixas.length`: dia, mês e ano, nessa ordem. */
  function distribuir(fixas, digitos) {
    var partes = fixas.slice();
    while (digitos.length && partes.length < 3) {
      var tamanho = MAXIMOS[partes.length];
      partes.push(digitos.slice(0, tamanho));
      digitos = digitos.slice(tamanho);
    }
    return partes.join("/");
  }

  /* Três partes, separadas pelo que a pessoa digitou: dia e mês com até dois dígitos, ano com até
     quatro. As partes que cabem ficam como estão — é o que aceita `7/3/1998` e o mês apagado no meio
     de `07//1998`, que a pessoa vai redigitar. A primeira que passa do tamanho redistribui os
     dígitos dela e das seguintes: é o terceiro dígito seguido, que abre o mês, e é a barra apagada
     de `0703/1998`, que volta. Descartar o excedente perdia o mês (revisão do PR #610). */
  function mascarar(valor) {
    var partes = valor.split(/[\/.\-]/).map(function (parte) {
      return parte.replace(/\D/g, "");
    });
    for (var i = 0; i < partes.length; i += 1) {
      if (i > 2 ? partes[i].length > 0 : partes[i].length > MAXIMOS[i]) {
        var desde = Math.min(i, 2);
        return distribuir(partes.slice(0, desde), partes.slice(desde).join(""));
      }
    }
    if (partes[0] === "") {
      // A barra digitada antes de qualquer número não abre parte nenhuma.
      return distribuir([], partes.join(""));
    }
    partes = partes.slice(0, 3);
    // Uma barra no fim é a que a pessoa acabou de digitar; duas são uma a mais.
    while (partes.length > 1 && partes[partes.length - 1] === "" && partes[partes.length - 2] === "") {
      partes.pop();
    }
    return partes.join("/");
  }

  function digitosAntes(valor, posicao) {
    return valor.slice(0, posicao).replace(/\D/g, "").length;
  }

  function posicaoDepoisDe(valor, quantos) {
    if (quantos === 0) {
      return 0;
    }
    var vistos = 0;
    for (var i = 0; i < valor.length; i += 1) {
      if (/\d/.test(valor.charAt(i))) {
        vistos += 1;
        if (vistos === quantos) {
          return i + 1;
        }
      }
    }
    return valor.length;
  }

  function ligarMascara(campo) {
    campo.addEventListener("input", function () {
      var bruto = campo.value;
      var completo = normalizar(bruto);
      if (completo !== null && /-/.test(bruto)) {
        campo.value = completo;
        return;
      }
      var cursor = campo.selectionStart === null ? bruto.length : campo.selectionStart;
      var noFim = cursor === bruto.length;
      var antes = digitosAntes(bruto, cursor);
      var novo = mascarar(bruto);
      if (novo === bruto) {
        return;
      }
      campo.value = novo;
      if (document.activeElement === campo) {
        var posicao = noFim ? novo.length : posicaoDepoisDe(novo, antes);
        campo.setSelectionRange(posicao, posicao);
      }
    });
    // Ao sair do campo, a data completa ganha os zeros: `7/3/1998` vira `07/03/1998`.
    campo.addEventListener("blur", function () {
      var completo = normalizar(campo.value);
      if (completo !== null) {
        campo.value = completo;
      }
    });
  }

  // --- Calendário ------------------------------------------------------------------------------

  function elemento(tipo, classe, texto) {
    var novo = document.createElement(tipo);
    if (classe) {
      novo.className = classe;
    }
    if (texto) {
      novo.textContent = texto;
    }
    return novo;
  }

  function iconeDoCalendario() {
    var svg = "http://www.w3.org/2000/svg";
    var icone = document.createElementNS(svg, "svg");
    icone.setAttribute("viewBox", "0 0 24 24");
    icone.setAttribute("aria-hidden", "true");
    icone.setAttribute("focusable", "false");
    var quadro = document.createElementNS(svg, "rect");
    quadro.setAttribute("x", "3");
    quadro.setAttribute("y", "5");
    quadro.setAttribute("width", "18");
    quadro.setAttribute("height", "16");
    quadro.setAttribute("rx", "2");
    var tracos = document.createElementNS(svg, "path");
    tracos.setAttribute("d", "M3 10h18M8 3v4M16 3v4M7.5 14h2M11 14h2M14.5 14h2M7.5 17.5h2M11 17.5h2");
    icone.appendChild(quadro);
    icone.appendChild(tracos);
    return icone;
  }

  function botaoDaGrade(rotulo, nomeAcessivel, desabilitado, aoEscolher) {
    var botao = elemento("button", "", rotulo);
    botao.type = "button";
    if (nomeAcessivel) {
      botao.setAttribute("aria-label", nomeAcessivel);
    }
    if (desabilitado) {
      botao.disabled = true;
    } else {
      botao.addEventListener("click", aoEscolher);
    }
    return botao;
  }

  function ligarCalendario(campo) {
    var minima = lerIso(campo.getAttribute("data-minima"));
    var maxima = lerIso(campo.getAttribute("data-maxima"));
    // Sem `<dialog>` ou sem limites, fica o campo de texto: melhor que um calendário quebrado.
    if (!minima || !maxima || typeof HTMLDialogElement !== "function") {
      return;
    }
    var menor = chave(minima.ano, minima.mes, minima.dia);
    var maior = chave(maxima.ano, maxima.mes, maxima.dia);
    var focado = document.activeElement === campo;

    var envolto = elemento("span", "campo-com-calendario");
    campo.parentNode.insertBefore(envolto, campo);
    envolto.appendChild(campo);
    // O ícone dentro do campo, como o dos campos de data da gestão, e o mesmo desenho
    // (`i-calendario`): o botão com texto ao lado pesava mais que o próprio campo. O nome vai no
    // `aria-label` e no `title`, porque o ícone sozinho não diz nada a quem não o vê.
    var abrir = elemento("button", "abrir-calendario");
    abrir.type = "button";
    abrir.setAttribute("aria-haspopup", "dialog");
    abrir.setAttribute("aria-label", "Escolher no calendário");
    abrir.title = "Escolher no calendário";
    abrir.appendChild(iconeDoCalendario());
    envolto.appendChild(abrir);
    if (focado) {
      campo.focus();
    }

    var idDoTitulo = campo.id + "-titulo-do-calendario";
    var dialogo = elemento("dialog", "calendario");
    dialogo.setAttribute("aria-labelledby", idDoTitulo);
    var cabeca = elemento("div", "cabeca-do-calendario");
    var voltar = elemento("button", "voltar-no-calendario", "Voltar");
    voltar.type = "button";
    var titulo = elemento("h2");
    titulo.id = idDoTitulo;
    cabeca.appendChild(voltar);
    cabeca.appendChild(titulo);
    // A escolha feita é anunciada (UX-1162): quem usa leitor de tela sabe em que ano e mês está.
    var escolha = elemento("p", "escolha-feita");
    escolha.setAttribute("aria-live", "polite");
    var semana = elemento("div", "dias-da-semana");
    semana.setAttribute("aria-hidden", "true");
    SEMANA.forEach(function (dia) {
      semana.appendChild(elemento("span", "", dia));
    });
    var grade = elemento("div", "grade-do-calendario");
    grade.setAttribute("role", "group");
    grade.setAttribute("aria-labelledby", idDoTitulo);
    var rodape = elemento("div", "rodape-do-calendario");
    var fechar = elemento("button", "fechar-calendario", "Fechar sem escolher");
    fechar.type = "button";
    rodape.appendChild(fechar);
    dialogo.appendChild(cabeca);
    dialogo.appendChild(escolha);
    dialogo.appendChild(semana);
    dialogo.appendChild(grade);
    dialogo.appendChild(rodape);
    document.body.appendChild(dialogo);

    var estado = { passo: "decada", decada: 0, ano: 0, mes: 0, escolhida: null };

    function decadas() {
      var lista = [];
      for (var inicio = Math.floor(maxima.ano / 10) * 10; inicio + 9 >= minima.ano; inicio -= 10) {
        lista.push(inicio);
      }
      return lista;
    }

    function desenhar(focoNo) {
      grade.textContent = "";
      grade.className = "grade-do-calendario";
      semana.hidden = estado.passo !== "dia";
      voltar.hidden = estado.passo === "decada";
      var alvo = null;
      if (estado.passo === "decada") {
        titulo.textContent = "Escolha o ano";
        decadas().forEach(function (inicio) {
          var de = Math.max(inicio, minima.ano);
          var ate = Math.min(inicio + 9, maxima.ano);
          var rotulo = de === ate ? String(de) : de + "–" + ate;
          grade.appendChild(
            botaoDaGrade(rotulo, "Anos de " + de + " a " + ate, false, function () {
              estado.decada = inicio;
              avancar("ano", "Anos de " + de + " a " + ate + ".");
            })
          );
        });
      } else if (estado.passo === "ano") {
        titulo.textContent = "Escolha o ano";
        for (var ano = estado.decada; ano <= estado.decada + 9; ano += 1) {
          if (ano < minima.ano || ano > maxima.ano) {
            continue;
          }
          grade.appendChild(
            botaoDaGrade(String(ano), "", false, (function (escolhido) {
              return function () {
                estado.ano = escolhido;
                avancar("mes", "Ano " + escolhido + ".");
              };
            })(ano))
          );
        }
      } else if (estado.passo === "mes") {
        titulo.textContent = "Escolha o mês";
        MESES.forEach(function (nome, indice) {
          var mes = indice + 1;
          var fora =
            chave(estado.ano, mes, diasNoMes(estado.ano, mes)) < menor ||
            chave(estado.ano, mes, 1) > maior;
          grade.appendChild(
            botaoDaGrade(nome, nome + " de " + estado.ano, fora, function () {
              estado.mes = mes;
              avancar("dia", nome.charAt(0).toUpperCase() + nome.slice(1) + " de " + estado.ano + ".");
            })
          );
        });
      } else {
        titulo.textContent = "Escolha o dia";
        grade.className = "grade-do-calendario de-dias";
        var primeiro = new Date(estado.ano, estado.mes - 1, 1).getDay();
        for (var vazio = 0; vazio < primeiro; vazio += 1) {
          grade.appendChild(elemento("span"));
        }
        var total = diasNoMes(estado.ano, estado.mes);
        for (var dia = 1; dia <= total; dia += 1) {
          var valor = chave(estado.ano, estado.mes, dia);
          var botao = botaoDaGrade(
            String(dia),
            dia + " de " + MESES[estado.mes - 1] + " de " + estado.ano,
            valor < menor || valor > maior,
            (function (escolhido) {
              return function () {
                preencher(escolhido);
              };
            })(dia)
          );
          if (estado.escolhida === valor) {
            botao.setAttribute("aria-current", "date");
            alvo = botao;
          }
          grade.appendChild(botao);
        }
      }
      focar(alvo || focoNo);
    }

    function focar(alvo) {
      var botoes = grade.querySelectorAll("button:not([disabled])");
      (alvo && !alvo.disabled ? alvo : botoes[0] || fechar).focus();
    }

    function avancar(passo, anuncio) {
      estado.passo = passo;
      escolha.textContent = anuncio;
      desenhar(null);
    }

    function preencher(dia) {
      campo.value = dois(dia) + "/" + dois(estado.mes) + "/" + estado.ano;
      escolha.textContent = "";
      // Preencher por script não avisa ninguém: no Requerimento, é a data que mostra o responsável
      // legal a quem tem menos de 18 anos (246).
      campo.dispatchEvent(new Event("change", { bubbles: true }));
      dialogo.close("escolhida");
    }

    voltar.addEventListener("click", function () {
      var anterior = { ano: "decada", mes: "ano", dia: "mes" }[estado.passo];
      if (anterior === "ano" && !estado.decada) {
        estado.decada = Math.floor(estado.ano / 10) * 10;
      }
      estado.passo = anterior;
      escolha.textContent = "";
      desenhar(null);
    });
    fechar.addEventListener("click", function () {
      dialogo.close();
    });
    // O foco volta ao campo depois da escolha (FR-9345), e ao botão quando a pessoa desiste.
    dialogo.addEventListener("close", function () {
      (dialogo.returnValue === "escolhida" ? campo : abrir).focus();
      dialogo.returnValue = "";
    });

    // As setas andam pela grade; Enter e espaço escolhem, como em qualquer botão.
    grade.addEventListener("keydown", function (evento) {
      var passos = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -1, ArrowDown: 1 };
      if (!(evento.key in passos)) {
        return;
      }
      var colunas = estado.passo === "dia" ? 7 : 3;
      var salto = /Up|Down/.test(evento.key) ? colunas * passos[evento.key] : passos[evento.key];
      var celulas = Array.prototype.slice.call(grade.children);
      var indice = celulas.indexOf(document.activeElement) + salto;
      while (indice >= 0 && indice < celulas.length) {
        var celula = celulas[indice];
        if (celula.tagName === "BUTTON" && !celula.disabled) {
          celula.focus();
          break;
        }
        indice += salto > 0 ? 1 : -1;
      }
      evento.preventDefault();
    });

    abrir.addEventListener("click", function () {
      // Com uma data válida no campo, o calendário abre nela (FR-9344).
      var lida = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(normalizar(campo.value) || "");
      var valor = lida ? chave(+lida[3], +lida[2], +lida[1]) : null;
      var existe = lida && +lida[1] <= diasNoMes(+lida[3], +lida[2]) && +lida[2] >= 1 && +lida[2] <= 12;
      if (existe && valor >= menor && valor <= maior) {
        estado.passo = "dia";
        estado.ano = +lida[3];
        estado.mes = +lida[2];
        estado.decada = Math.floor(estado.ano / 10) * 10;
        estado.escolhida = valor;
      } else {
        estado.passo = "decada";
        estado.escolhida = null;
      }
      escolha.textContent = "";
      dialogo.showModal();
      desenhar(null);
    });
  }

  var campos = document.querySelectorAll("input[data-data]");
  for (var i = 0; i < campos.length; i += 1) {
    ligarMascara(campos[i]);
    if (campos[i].hasAttribute("data-calendario") && !campos[i].readOnly) {
      ligarCalendario(campos[i]);
    }
  }
})();
