/* Escolher o arquivo já anexa (275).

   O botão "Anexar" era um segundo toque por documento, e o que a pessoa esquecia: ela escolhia os
   arquivos, tocava em "Revisar inscrição" e descobria ali que nada tinha sido anexado. Sem este
   script, ou sem o htmx, nada muda: o botão continua na tela e funciona.

   **A fila é daqui, e não do htmx.** A resposta do servidor traz o bloco inteiro de documentos, para
   a lista e a contagem nunca se contradizerem, e troca todos os campos da tela. Um arquivo escolhido
   noutro documento se perderia ali, e um pedido na fila do htmx morreria com o formulário dele, sem
   avisar. Por isso o arquivo escolhido fica guardado aqui, vai um por vez, e o que espera ou falhou é
   redesenhado depois de cada troca.

   **Ninguém sai no meio sem saber.** "Revisar inscrição" espera terminar e segue sozinho; se algo não
   foi anexado, fica e diz; fechar a página pergunta antes.

   O percentual e o texto da falha de rede são de `envio.js`. */
(function () {
  "use strict";
  var dados = document.getElementById("dados-da-inscricao");
  if (!window.htmx || !dados || !document.getElementById("documentos")) return;
  if (typeof dados.requestSubmit !== "function") return;
  try {
    new DataTransfer();
  } catch (_) {
    return; // Navegador antigo: sem como devolver o arquivo ao campo, fica o botão.
  }

  /* A recusa do servidor, com o passo a passo para quem mandou foto, e a falha da rede. */
  /* Sem um byte a mais por este tempo, a conexão pendurou: melhor dizer do que esperar calado. */
  var SEM_SINAL = 60000;
  var RECADOS = ".recusa, .recusa-do-envio, .como-converter";
  var fila = []; // {id, arquivo}, na ordem em que foram escolhidos
  var atual = null; // o que está subindo; `{}` quando é uma remoção
  var problemas = new Map(); // id do campo → {arquivo, recados}; sem arquivo, não há o que repetir
  var esperando = null;
  var saindo = false;
  var avisada = false;
  var antesDaTroca = null; // painéis abertos e lugar do foco, para devolvê-los depois dela
  var vigia = null;
  var ouvida = null;

  function campo(id) {
    return document.getElementById(id);
  }

  function item(id) {
    var c = campo(id);
    return c ? c.closest("li.requisito") : null;
  }

  function doBloco(formulario) {
    return Boolean(formulario && formulario.closest && formulario.closest("#documentos"));
  }

  function dizer(texto) {
    document.getElementById("espera-do-anexo").textContent = texto;
  }

  /* --- A tela, a partir do que se sabe aqui ---------------------------------------------------- */

  function desenhar() {
    document.querySelectorAll("#documentos [data-com-script]").forEach(function (p) {
      p.hidden = false;
    });
    document.querySelectorAll("#documentos form[data-envio]").forEach(function (formulario) {
      var c = formulario.querySelector("[data-arquivo]");
      /* No próprio campo, e não na página: com a janela de escolher aberta, o bloco pode ser trocado,
         e o campo que recebe o arquivo já não está nela. */
      if (!c.dataset.anexa) {
        c.dataset.anexa = "1";
        c.addEventListener("change", escolheu);
      }
      var naFila = fila.find(function (f) {
        return f.id === c.id;
      });
      var subindo = atual && atual.id === c.id && !atual.trocado;
      var problema = problemas.get(c.id);
      var botao = formulario.querySelector(".acao"); // e não o primeiro: há também "Tirar foto"
      var deNovo = Boolean(problema && problema.arquivo && !naFila && !subindo);
      botao.hidden = !deNovo;
      botao.type = deNovo ? "button" : "submit";
      if (deNovo) {
        botao.textContent = "Tentar de novo";
        botao.classList.add("pronta");
      }
      formulario.querySelector(".progresso").hidden = !(naFila || subindo);
      var mostrado = naFila || (subindo && atual) || (deNovo && problema);
      if (mostrado) {
        var nome = formulario.querySelector("[data-nome-do-arquivo]");
        nome.textContent = mostrado.arquivo.name;
        nome.classList.add("escolhido");
        var guardado = formulario.closest("details");
        if (guardado) guardado.open = true;
      }
      var li = formulario.closest("li.requisito");
      var recado = li.querySelector(".recusa, .recusa-do-envio");
      if (!problema) {
        li.querySelectorAll("[data-daqui]").forEach(function (r) {
          r.remove();
        });
      }
      if (problema && !recado) {
        problema.recados.forEach(function (r) {
          var copia = r.cloneNode(true);
          copia.dataset.daqui = "1";
          copia.removeAttribute("role"); // Já foi anunciado quando aconteceu.
          li.appendChild(copia);
        });
      }
    });
    /* Remover no meio de um envio mudaria o que está subindo. */
    document
      .querySelectorAll("#documentos form:not([data-envio]) button")
      .forEach(function (botao) {
        botao.disabled = Boolean(atual || fila.length);
      });
  }

  /* --- A fila --------------------------------------------------------------------------------- */

  /* A mesma escolha chega pelo campo e pela página: a segunda não conta. */
  function escolheu(evento) {
    if (evento === ouvida) return;
    ouvida = evento;
    var c = evento.target;
    var arquivo = c.files[0];
    if (!arquivo) return;
    c.value = ""; // Com ele no campo, escolher o mesmo de novo não avisaria.
    if (!campo(c.id)) return;
    /* A foto vira PDF antes de entrar na fila, e é `foto.js` que a devolve (284). */
    if (window.fotoDoDocumento && window.fotoDoDocumento.receber(c.id, arquivo)) return;
    enfileirar(c.id, arquivo);
  }

  function enfileirar(id, arquivo) {
    problemas.delete(id);
    var li = item(id);
    li.querySelectorAll(RECADOS).forEach(function (r) {
      r.remove();
    });
    var mesmo = fila.find(function (f) {
      return f.id === id;
    });
    if (mesmo) mesmo.arquivo = arquivo;
    else fila.push({ id: id, arquivo: arquivo });
    avisada = false;
    dizer(esperando ? daEspera() : "");
    desenhar();
    proximo();
  }

  function vigiar() {
    clearTimeout(vigia);
    vigia = setTimeout(function () {
      if (atual && atual.formulario) window.htmx.trigger(atual.formulario, "htmx:abort");
    }, SEM_SINAL);
  }

  function proximo() {
    if (atual) return;
    if (!fila.length) return terminar();
    atual = fila.shift();
    var c = campo(atual.id);
    if (!c) {
      atual = null; // O documento deixou de ser pedido.
      return proximo();
    }
    var levar = new DataTransfer();
    levar.items.add(atual.arquivo);
    c.files = levar.files;
    desenhar();
    window.htmx.process(c.form);
    atual.formulario = c.form;
    vigiar();
    c.form.requestSubmit();
  }

  function acabou() {
    var feito = atual;
    atual = null;
    clearTimeout(vigia);
    var outro = fila.some(function (f) {
      return feito && f.id === feito.id;
    });
    if (feito && feito.id) {
      problemas.delete(feito.id);
      var li = item(feito.id);
      if (campo(feito.id)) campo(feito.id).value = "";
      var recado = li && li.querySelector(".recusa, .recusa-do-envio");
      /* Com outro arquivo já escolhido para o mesmo documento, é dele que se vai falar. */
      if (recado && !outro) {
        /* A recusa do servidor ("é uma imagem") não se resolve mandando o mesmo arquivo de novo. */
        problemas.set(feito.id, {
          arquivo: recado.classList.contains("recusa-do-envio") ? feito.arquivo : null,
          recados: Array.from(li.querySelectorAll(RECADOS)),
        });
      }
    }
    problemas.forEach(function (_, id) {
      if (!campo(id)) problemas.delete(id); // Deixou de ser pedido.
    });
    desenhar();
    var voltou = devolver();
    /* O campo em que a pessoa estava saiu com a troca, e o foco caía no começo da página. Só quando
       ele se perdeu: quem já foi a outro lugar fica onde está. */
    var onde = document.activeElement;
    var alvo = feito && feito.id ? item(feito.id) : document.getElementById(feito && feito.li);
    if (!voltou && alvo && (!onde || onde === document.body)) alvo.focus({ preventScroll: true });
    proximo();
  }

  /* A troca fecha os painéis e tira o foco de quem estava noutro documento. */
  function devolver() {
    var antes = antesDaTroca;
    antesDaTroca = null;
    if (!antes) return false;
    antes.abertos.forEach(function (id) {
      var painel = document.querySelector("#" + CSS.escape(id) + " details.envio-de-novo");
      if (painel) painel.open = true;
    });
    var foco = antes.foco && document.querySelector("#" + CSS.escape(antes.foco) + " summary");
    if (!foco || document.activeElement !== document.body) return false;
    foco.focus({ preventScroll: true });
    return true;
  }
  document.body.addEventListener("htmx:beforeSwap", function (evento) {
    if (!atual || !evento.detail.target || evento.detail.target.id !== "documentos") return;
    var doAtual = atual.id ? item(atual.id) && item(atual.id).id : atual.li;
    var abertos = [];
    document.querySelectorAll("#documentos details.envio-de-novo[open]").forEach(function (painel) {
      var id = painel.closest("li").id;
      if (id !== doAtual) abertos.push(id);
    });
    var onde = document.activeElement && document.activeElement.closest("#documentos li.requisito");
    antesDaTroca = {
      abertos: abertos,
      foco: onde && onde.id !== doAtual && !document.activeElement.id ? onde.id : "",
    };
  });
  /* Recém-trocado, o campo ainda não tem o ouvinte dele. */
  document.body.addEventListener("change", function (evento) {
    if (evento.target.matches && evento.target.matches("#documentos [data-arquivo]")) escolheu(evento);
  });
  document.body.addEventListener("htmx:xhr:progress", function () {
    if (atual) vigiar();
  });

  document.body.addEventListener("htmx:beforeRequest", function (evento) {
    var formulario = evento.detail.elt;
    if (!doBloco(formulario) || atual) return;
    atual = { li: formulario.closest("li.requisito").id, formulario: formulario };
    vigiar();
    desenhar();
  });
  document.body.addEventListener("htmx:afterRequest", function (evento) {
    /* O formulário que pediu, e não `detail.elt`: a resposta já o trocou por outro. */
    var pediu = evento.detail.requestConfig && evento.detail.requestConfig.elt;
    if (!atual || !pediu || !pediu.matches("form[hx-post]")) return;
    /* Com a troca, espera ela assentar: antes disso o htmx ainda não conhece os campos novos. */
    if (!evento.detail.successful) setTimeout(acabou, 0);
  });
  /* A lista nova já está na página: o que acabou de chegar não se desenha mais como "anexando". */
  document.body.addEventListener("htmx:afterSwap", function (evento) {
    if (atual && evento.detail.target && evento.detail.target.id === "documentos") atual.trocado = true;
  });
  document.body.addEventListener("htmx:afterSettle", function (evento) {
    if (atual && evento.detail.elt && evento.detail.elt.id === "documentos") acabou();
  });

  /* --- Os gestos ------------------------------------------------------------------------------ */

  document.body.addEventListener("click", function (evento) {
    var botao = evento.target.closest && evento.target.closest("#documentos form[data-envio] .acao");
    if (!botao || botao.type !== "button") return;
    var id = botao.form.querySelector("[data-arquivo]").id;
    var problema = problemas.get(id);
    if (problema && problema.arquivo) enfileirar(id, problema.arquivo);
  });

  /* --- Quem quer sair da página ---------------------------------------------------------------- */

  function quantos() {
    return fila.length + (atual ? 1 : 0);
  }

  function terminar() {
    var pedido = esperando;
    esperando = null;
    if (!pedido) return;
    dizer("");
    pedido.seguir();
  }

  /* Uma coisa por vez, e a última pedida vale: quem trocou a modalidade e tocou em "Revisar" quer
     revisar, e a revisão grava a modalidade também. */
  function depois(seguir, trocada, desistir) {
    if (!quantos()) return seguir();
    if (esperando && esperando.trocada) esperando.trocada();
    esperando = { seguir: seguir, trocada: trocada, desistir: desistir };
    dizer(daEspera());
  }

  function daEspera() {
    var anexando = fila.length + (atual && atual.id ? 1 : 0);
    var feito = anexando
      ? "Terminando de anexar " + anexando + (anexando === 1 ? " documento." : " documentos.")
      : "Terminando de remover um documento.";
    return feito + " A página segue sozinha.";
  }

  function revisar() {
    if (problemas.size && !avisada) {
      /* O aviso não prende ninguém: o documento pode ser facultativo. */
      avisada = true;
      var primeiro = item(problemas.keys().next().value);
      dizer(
        (problemas.size === 1 ? "Um documento não foi anexado." : problemas.size + " documentos não foram anexados.") +
          " Veja o motivo junto dele, ou toque de novo em “Revisar inscrição” para seguir sem ele."
      );
      if (primeiro) {
        primeiro.scrollIntoView({ block: "center" });
        primeiro.focus({ preventScroll: true });
      }
      return;
    }
    /* Um campo apagado durante a espera: o navegador não enviaria, e a página se daria por saída. */
    if (!dados.reportValidity()) return;
    saindo = true;
    dados.requestSubmit();
  }

  dados.addEventListener("submit", function (evento) {
    if (saindo) return;
    if (!quantos() && !(problemas.size && !avisada)) return;
    evento.preventDefault();
    depois(revisar);
  });

  window.addEventListener("beforeunload", function (evento) {
    /* O que falhou também conta: o PDF montado de uma foto só existe aqui (284). */
    var falhou = Array.from(problemas.values()).some(function (p) {
      return p.arquivo;
    });
    if ((quantos() || falhou) && !saindo) evento.preventDefault();
  });
  window.addEventListener("pageshow", function () {
    saindo = false;
  });

  window.anexosDaInscricao = {
    /* O PDF montado no aparelho entra na fila como qualquer outro. */
    anexar: function (id, arquivo) {
      if (!item(id)) return false;
      enfileirar(id, arquivo);
      return true;
    },
    /* A página vai recarregar: espera o que sobe, e pergunta antes de perder o que falhou. `trocada`
       avisa que outro gesto tomou o lugar deste. */
    antesDeRecarregar: function (seguir, desistir, trocada) {
      depois(function () {
        var nomes = [];
        problemas.forEach(function (problema) {
          if (problema.arquivo) nomes.push(problema.arquivo.name);
        });
        if (
          nomes.length &&
          !window.confirm(
            "Ainda não foi anexado: " + nomes.join(", ") +
              ". Se continuar, será preciso escolher de novo. Continuar?"
          )
        ) {
          return desistir();
        }
        saindo = true;
        seguir();
      }, trocada, desistir);
    },
    /* Começar uma foto é ficar (284): a página que ia seguir sozinha levaria a conferência junto. */
    ficar: function () {
      var pedido = esperando;
      esperando = null;
      if (!pedido) return;
      dizer("");
      if (!pedido.desistir) return;
      pedido.desistir();
      dizer("A modalidade não mudou. Escolha de novo depois de anexar a foto.");
    },
  };
  desenhar();
  /* Na conexão lenta a página aparece, e aceita arquivo, antes de este script chegar. O que já foi
     escolhido não avisa de novo, e o botão acabou de sair da tela. Depois do htmx, que só fica pronto
     com a página inteira lida. */
  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("#documentos [data-arquivo]").forEach(function (c) {
      escolheu({ target: c });
    });
  });
})();
