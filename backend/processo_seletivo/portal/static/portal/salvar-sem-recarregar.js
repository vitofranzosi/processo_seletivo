/* Salvar sem perder o que está na tela (246, FR-14810 a FR-14812 e FR-14816).

   **Sem este arquivo, tudo funciona**: os botões enviam o formulário, o servidor grava e leva à página
   seguinte. O que ele acrescenta é o que o navegador não faz quando a resposta não vem: com a conexão
   caindo no meio, a página de erro tomaria o lugar das respostas, e *Voltar* não as traria de volta.

   Quatro desfechos, e em nenhum a pessoa perde o que escreveu:

   - **gravou**: vai para onde o servidor mandar;
   - **não chegou**, ou o servidor falhou: fica, diz o que houve, e tentar de novo é seguro — repetir o
     que já foi gravado não é conflito;
   - **a sessão acabou**: fica, e oferece entrar de novo noutra janela;
   - **outra janela gravou no meio**: fica, e pergunta. Nada se sobrescreve sem a pessoa dizer.

   Nada é guardado no navegador, nem por um instante. */
(function () {
  "use strict";

  var formulario = document.getElementById("formulario-do-requerimento");
  var recado = document.getElementById("recado-do-salvamento");
  if (!formulario || !recado || typeof fetch !== "function" || typeof FormData !== "function") {
    return;
  }
  var ESPERA = 30000;
  var ocupado = false;
  /* Há resposta nesta tela que ainda não foi gravada. */
  var pendente = false;

  /* A página aberta sem dizer a parte mostra a primeira em que falta algo — e, respondida ela, *Voltar*
     do navegador abriria a seguinte. Com a parte no endereço, voltar e atualizar mostram esta mesma. */
  var parte = formulario.querySelector("input[name=parte]");
  if (parte && window.history && window.history.replaceState) {
    window.history.replaceState(
      window.history.state,
      "",
      "?parte=" + parte.value + (formulario.querySelector("input[name=conferindo]") ? "&conferindo=1" : "")
    );
  }

  function mexeu() {
    pendente = true;
  }
  formulario.addEventListener("input", mexeu);
  formulario.addEventListener("change", mexeu);

  /* Sair com resposta por gravar pede confirmação, na frase do próprio navegador. Quem cancela a
     atualização já disse o que quer. */
  window.addEventListener("beforeunload", function (evento) {
    if (pendente) {
      evento.preventDefault();
      evento.returnValue = "";
    }
  });
  Array.prototype.forEach.call(document.querySelectorAll("[data-descarta]"), function (link) {
    link.addEventListener("click", function () {
      pendente = false;
    });
  });
  /* A página que o navegador guardou inteira traz a revisão de quando saiu dela: refeita, ela mostra o
     que está gravado agora, e o próximo salvamento não acusa conflito com a própria pessoa. */
  window.addEventListener("pageshow", function (evento) {
    if (evento.persisted) {
      pendente = false;
      window.location.reload();
    }
  });

  function botoes() {
    return formulario.querySelectorAll("button[type=submit]");
  }

  function ocupar(botao, sim) {
    ocupado = sim;
    Array.prototype.forEach.call(botoes(), function (cada) {
      cada.disabled = sim;
    });
    if (sim) {
      botao.setAttribute("data-rotulo", botao.textContent);
      botao.textContent = botao.name === "enviar" ? "Enviando…" : "Salvando…";
    } else if (botao.hasAttribute("data-rotulo")) {
      botao.textContent = botao.getAttribute("data-rotulo");
      botao.removeAttribute("data-rotulo");
    }
  }

  function dizer(frase, acoes) {
    recado.textContent = "";
    var linha = document.createElement("p");
    linha.textContent = frase;
    recado.appendChild(linha);
    (acoes || []).forEach(function (acao) {
      recado.appendChild(acao);
    });
    recado.hidden = false;
  }

  function botaoDoRecado(rotulo, aoClicar) {
    var botao = document.createElement("button");
    botao.type = "button";
    botao.className = "secundario";
    botao.textContent = rotulo;
    botao.addEventListener("click", aoClicar);
    return botao;
  }

  function abrir(endereco) {
    pendente = false;
    window.location.assign(endereco);
  }

  function semResposta(botao) {
    dizer(
      "Não conseguimos " + (botao.name === "enviar" ? "confirmar o envio" : "salvar") +
        ". O que está nesta tela não se perdeu: confira a internet e toque de novo em “" +
        botao.textContent.trim() + "”."
    );
  }

  function semSessao(acesso, botao) {
    var link = document.createElement("a");
    link.href = acesso;
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = "Entrar de novo, em outra janela";
    dizer(
      "Seu acesso terminou, e isto ainda não foi salvo. Entre de novo sem fechar esta página; depois, " +
        "volte aqui e toque em “" + botao.textContent.trim() + "”.",
      [link]
    );
  }

  function conflito(dados, botao) {
    var ver = botaoDoRecado("Ver o que está salvo", function () {
      pendente = false;
      window.location.reload();
    });
    if (botao.name === "enviar") {
      dizer(
        "O requerimento mudou em outra janela depois de você abrir esta, e nada foi enviado. Confira o " +
          "que está salvo antes de enviar.",
        [ver]
      );
      return;
    }
    dizer(
      "O requerimento mudou em outra janela depois de você abrir esta, e o que está aqui não foi salvo. " +
        "O que deve valer?",
      [
        ver,
        botaoDoRecado("Valer o que está nesta tela", function () {
          document.getElementById("revisao-exibida").value = dados.revisao;
          enviar(botao);
        })
      ]
    );
  }

  function recusar(dados, botao) {
    if (dados.conflito) {
      conflito(dados, botao);
    } else if (dados.ver) {
      dizer(dados.frase, [
        botaoDoRecado("Ver o requerimento", function () {
          pendente = false;
          window.location.reload();
        })
      ]);
    } else if (!dados.campo || !window.Requerimento.marcar(dados.campo, dados.frase)) {
      dizer(dados.frase);
    }
  }

  function pedir(botao) {
    var corpo = new FormData(formulario);
    corpo.append(botao.name, botao.value);
    var corte = typeof AbortController === "function" ? new AbortController() : null;
    var relogio = window.setTimeout(function () {
      if (corte) {
        corte.abort();
      }
    }, ESPERA);
    return fetch(formulario.action, {
      method: "POST",
      body: corpo,
      credentials: "same-origin",
      headers: { "X-Sem-Recarregar": "1" },
      signal: corte ? corte.signal : undefined
    })
      .then(function (resposta) {
        /* Página de erro no lugar dos dados: `json()` falha, e cai no mesmo recado da conexão. */
        return resposta.json();
      })
      .finally(function () {
        window.clearTimeout(relogio);
      });
  }

  function enviar(botao) {
    if (ocupado) {
      return;
    }
    recado.hidden = true;
    ocupar(botao, true);
    var antes = window.Requerimento.antesDeEnviar;
    Promise.resolve(antes ? antes() : true)
      .then(function (segue) {
        return segue ? pedir(botao) : null;
      })
      .then(
        function (dados) {
          if (dados && dados.ir) {
            abrir(dados.ir);
            return;
          }
          ocupar(botao, false);
          if (dados && dados.sessao === false) {
            semSessao(dados.acesso, botao);
          } else if (dados) {
            recusar(dados, botao);
          }
        },
        function () {
          ocupar(botao, false);
          semResposta(botao);
        }
      );
  }

  formulario.addEventListener("submit", function (evento) {
    var botao = evento.submitter || formulario.querySelector("button.principal");
    evento.preventDefault();
    if (window.Requerimento.podeSeguir && !window.Requerimento.podeSeguir(botao)) {
      return;
    }
    enviar(botao);
  });
  window.Requerimento.dizer = dizer;
  window.Requerimento.semSessao = semSessao;
  window.Requerimento.semResposta = semResposta;
})();
