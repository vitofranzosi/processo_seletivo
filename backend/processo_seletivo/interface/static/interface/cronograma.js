/* A etapa Cronograma (144): a visibilidade de cada Evento no PDF, a ordem por início e a prévia.

   **O dado é o campo oculto `evento-N-shownInPdf`, e o olho só o alterna** (D-007). A visibilidade
   viaja com o formulário como qualquer campo: é gravada com a etapa, reexibida na recusa e guardada
   pelo rascunho local. Nenhum pedido sai daqui.

   **Alterar `value` por código não emite evento**, e por isso a alternância despacha `change` no
   campo: sem isso, o rascunho local não perceberia a mudança e a pessoa a perderia ao fechar a aba
   — o defeito que o rascunho existe para evitar.

   O botão sai do servidor com `hidden` e é este script que o revela: sem ele, o olho não faria nada,
   e botão inerte é pior do que botão ausente. A linha acrescentada pelo HTMX também nasce com ele
   escondido, e a mutação da lista o revela. O mesmo vale para o botão de ordenar e para a prévia.

   **Ordenar só move os cartões** (D-005): quem escreve o campo `order` é o `ordenacao.js`, pela
   mesma mutação que ele já observa nas setas. **A prévia só lê o formulário** (D-006): não valida,
   não pede nada ao servidor e não guarda estado; a cada mudança é desenhada de novo. */
(function () {
  "use strict";

  /* O que o cartão diz em cada estado. Uma tabela só, lida pela montagem e pelo teste: o nome do
     botão é constante ("Ocultar do PDF") e o estado mora em `aria-pressed`, que é como um botão de
     alternância se anuncia; o `title` o diz em palavras a quem passa o mouse (UX-390). */
  function estado(exibido) {
    return {
      valor: exibido ? "true" : "false",
      pressionado: exibido ? "false" : "true",
      titulo: exibido ? "Exibido no PDF — ocultar" : "Oculto do PDF — exibir",
      marcaVisivel: !exibido,
    };
  }

  /* A sequência crescente por início, estável, com os sem início ao fim (FR-5121 a FR-5123). O valor
     do campo é `AAAA-MM-DDTHH:MM`, e por isso compara como texto. */
  function ordemPorInicio(itens) {
    return itens
      .map(function (item, posicao) {
        return { item: item, posicao: posicao };
      })
      .sort(function (a, b) {
        var x = a.item.inicio;
        var y = b.item.inicio;
        if (!x !== !y) return x ? -1 : 1;
        if (x !== y) return x < y ? -1 : 1;
        return a.posicao - b.posicao;
      })
      .map(function (par) {
        return par.item;
      });
  }

  /* O que se diz depois de ordenar (FR-5125): quantos mudaram de lugar, ou que nada havia a mudar, e
     por que há Evento no fim fora da cronologia. */
  function anuncio(antes, depois) {
    var mudaram = depois.filter(function (item, posicao) {
      return item !== antes[posicao];
    }).length;
    var semInicio = depois.filter(function (item) {
      return !item.inicio;
    }).length;
    var frase = mudaram
      ? mudaram + " Eventos mudaram de posição."
      : "Os Eventos já estão em ordem de início.";
    if (semInicio === 1) frase += " 1 Evento sem data de início ficou no fim.";
    if (semInicio > 1) frase += " " + semInicio + " Eventos sem data de início ficaram no fim.";
    return frase;
  }

  /* Sem `Date`: o campo já está no horário de Brasília, e passar pelo fuso do navegador mudaria a
     hora de quem elabora em outro. */
  function instante(valor) {
    var partes = /^(\d+)-(\d\d)-(\d\d)T(\d\d:\d\d)/.exec(valor || "");
    return partes ? partes[3] + "/" + partes[2] + "/" + partes[1] + " " + partes[4] : "";
  }

  /* As quatro células da linha, na ordem das colunas (FR-5130). O nome é a descrição, ou o tipo
     quando ela está vazia, como o PDF imprime. */
  function celulas(evento) {
    return [
      evento.descricao.trim() || evento.tipo.trim() || "(sem descrição)",
      instante(evento.inicio) || "sem data de início",
      instante(evento.fim),
      evento.exibido ? "No PDF" : "Oculto",
    ];
  }

  function contagem(eventos) {
    var ocultos = eventos.filter(function (evento) {
      return !evento.exibido;
    }).length;
    var partes = [eventos.length + (eventos.length === 1 ? " evento" : " eventos")];
    if (eventos.length) partes.push(eventos.length - ocultos + " no PDF");
    if (ocultos) partes.push(ocultos + (ocultos === 1 ? " oculto" : " ocultos"));
    return partes.join(" · ");
  }

  /* O que falta dizer além das linhas: nada cadastrado, ou nada que se imprima (FR-5133). */
  function ressalva(eventos) {
    if (!eventos.length) return "Nenhum Evento no Cronograma ainda.";
    var algum = eventos.some(function (evento) {
      return evento.exibido;
    });
    return algum ? "" : "Nenhum Evento sai no PDF: a seção Cronograma não será impressa.";
  }

  var regras = {
    estado: estado,
    ordemPorInicio: ordemPorInicio,
    anuncio: anuncio,
    celulas: celulas,
    contagem: contagem,
    ressalva: ressalva,
  };
  if (typeof module === "object" && module.exports) module.exports = regras;

  /* ── Montagem ────────────────────────────────────────────────────────────────────────────── */

  if (typeof document === "undefined") return;
  var formulario = document.getElementById("formulario");
  var lista = document.getElementById("eventos");
  if (!formulario || !lista) return;

  function revelar(raiz) {
    [].forEach.call(raiz.querySelectorAll("[data-visibilidade-no-pdf]"), function (botao) {
      botao.hidden = false;
    });
  }

  function aplicar(cartao, exibido) {
    var novo = estado(exibido);
    var campo = cartao.querySelector("[data-campo-visibilidade-no-pdf]");
    var botao = cartao.querySelector("[data-visibilidade-no-pdf]");
    var marca = cartao.querySelector("[data-marca-pdf]");
    if (campo) campo.value = novo.valor;
    if (botao) {
      botao.setAttribute("aria-pressed", novo.pressionado);
      botao.title = novo.titulo;
    }
    if (marca) marca.hidden = !novo.marcaVisivel;
    cartao.classList.toggle("oculto-do-pdf", !exibido);
    if (campo) campo.dispatchEvent(new Event("change", { bubbles: true }));
  }

  lista.addEventListener("click", function (evento) {
    var botao = evento.target.closest("[data-visibilidade-no-pdf]");
    if (!botao || !lista.contains(botao)) return;
    var cartao = botao.closest("fieldset");
    var campo = cartao && cartao.querySelector("[data-campo-visibilidade-no-pdf]");
    if (!campo) return;
    aplicar(cartao, campo.value === "false");
  });

  /* ── A prévia e a ordenação ──────────────────────────────────────────────────────────────── */

  function eventos() {
    return [].map.call(lista.querySelectorAll("fieldset.evento"), function (cartao) {
      function valor(sufixo) {
        var campo = cartao.querySelector('[name$="-' + sufixo + '"]');
        return campo ? campo.value : "";
      }
      return {
        cartao: cartao,
        tipo: valor("type"),
        descricao: valor("description"),
        inicio: valor("startAt"),
        fim: valor("endAt"),
        exibido: valor("shownInPdf") !== "false",
      };
    });
  }

  var previa = document.querySelector("[data-previa-do-cronograma]");
  var ordenar = document.querySelector("[data-ordenar-por-inicio]");
  var resultado = document.querySelector("[data-anuncio-da-ordem]");

  function desenhar() {
    var atuais = eventos();
    if (ordenar) ordenar.disabled = atuais.length < 2;
    if (!previa) return;
    previa.querySelector("[data-contagem]").textContent = contagem(atuais);
    var aviso = previa.querySelector("[data-ressalva]");
    aviso.textContent = ressalva(atuais);
    aviso.hidden = !aviso.textContent;
    previa.querySelector("table").hidden = !atuais.length;
    var linhas = atuais.map(function (evento) {
      var linha = document.createElement("tr");
      if (!evento.exibido) linha.className = "fora-do-pdf";
      celulas(evento).forEach(function (texto, coluna) {
        var celula = document.createElement(coluna ? "td" : "th");
        if (!coluna) celula.scope = "row";
        // `textContent`, e nunca HTML: é o digitado que se mostra.
        celula.textContent = texto;
        linha.append(celula);
      });
      return linha;
    });
    previa.querySelector("tbody").replaceChildren.apply(previa.querySelector("tbody"), linhas);
  }

  /* O resultado vale para a ordem que se acabou de ver: mudado um campo ou movido um cartão, "já
     estão em ordem" pode ter deixado de ser verdade, e a frase sai. */
  function esquecerOResultado() {
    if (resultado) resultado.textContent = "";
  }

  if (ordenar) {
    ordenar.addEventListener("click", function () {
      var antes = eventos();
      var depois = ordemPorInicio(antes);
      depois.forEach(function (evento) {
        lista.append(evento.cartao);
      });
      resultado.textContent = anuncio(antes, depois);
      // O Safari não foca o botão clicado, e o foco perdido iria parar num cartão (FR-5125).
      ordenar.focus();
    });
    ordenar.hidden = false;
  }
  lista.addEventListener("click", esquecerOResultado);
  ["input", "change"].forEach(function (tipo) {
    formulario.addEventListener(tipo, function () {
      esquecerOResultado();
      desenhar();
    });
  });

  revelar(lista);
  if (previa) previa.hidden = false;
  desenhar();
  if (typeof MutationObserver === "function") {
    // Acrescentar, remover, mover pela seta e ordenar são todos mutação da lista: um ouvinte só.
    new MutationObserver(function (registros) {
      registros.forEach(function (registro) {
        [].forEach.call(registro.addedNodes, function (no) {
          if (no.nodeType === Node.ELEMENT_NODE) revelar(no);
        });
      });
      desenhar();
    }).observe(lista, { childList: true });
  }
})();
