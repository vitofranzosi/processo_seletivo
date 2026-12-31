/* A cidade onde nasceu, escolhida na lista do estado (246, FR-14808).

   **Isto é melhoria, e não regra**, como `municipio.js` na inscrição: o servidor manda um campo de
   texto, que funciona sozinho. Com o script, quem nasceu no Brasil escolhe numa lista com as cidades
   daquele estado; quem nasceu fora continua escrevendo.

   **O que já estava escrito e não consta da lista fica como está.** O texto livre existiu até a `246`, e
   trocá-lo por um seletor vazio apagaria a resposta da pessoa.

   **O cursor não se move.** Quem escolhe o estado pelo teclado digita o nome dele, e cada letra já é uma
   mudança: levar o cursor à cidade partia a palavra ao meio. */
(function () {
  "use strict";

  var texto = document.querySelector("[data-municipios][data-estado]");
  var estado = texto && document.getElementById(texto.getAttribute("data-estado"));
  var nacionalidade = document.getElementById("nacionalidade");
  if (!texto || !estado || typeof fetch !== "function") {
    return;
  }

  var seletor = document.createElement("select");
  ["id", "name", "aria-describedby", "aria-invalid", "autofocus"].forEach(function (nome) {
    if (texto.hasAttribute(nome)) {
      seletor.setAttribute(nome, texto.getAttribute(nome));
    }
  });
  var atual = texto;
  var pedido = null;
  var respondendoA = "";

  function normalizado(nome) {
    return nome.normalize("NFKD").toLowerCase().replace(/[^a-z0-9]/g, "");
  }

  function usar(campo) {
    if (atual !== campo) {
      var comFoco = document.activeElement === atual;
      atual.replaceWith(campo);
      atual = campo;
      if (comFoco) {
        campo.focus();
      }
    }
  }

  function opcao(rotulo, valor) {
    var nova = document.createElement("option");
    nova.value = valor;
    nova.textContent = rotulo;
    return nova;
  }

  function fechado(frase) {
    seletor.replaceChildren(opcao(frase, ""));
    seletor.disabled = true;
    usar(seletor);
  }

  function lista() {
    if (!pedido) {
      pedido = fetch(texto.getAttribute("data-municipios"))
        .then(function (resposta) {
          return resposta.json();
        })
        .catch(function (falha) {
          pedido = null;
          throw falha;
        });
    }
    return pedido;
  }

  function oferecer(sigla) {
    respondendoA = sigla;
    lista()
      .then(function (dados) {
        if (respondendoA !== sigla) {
          return;
        }
        var nomes = dados.estados
          .filter(function (item) {
            return item.uf === sigla;
          })[0]
          .municipios.map(function (item) {
            return item[1];
          });
        var escrito = normalizado(texto.value);
        var escolhido = nomes.filter(function (nome) {
          return normalizado(nome) === escrito;
        })[0];
        if (escrito && !escolhido) {
          usar(texto);
          return;
        }
        seletor.replaceChildren.apply(
          seletor,
          [opcao("Selecione", "")].concat(
            nomes.map(function (nome) {
              return opcao(nome, nome);
            })
          )
        );
        seletor.disabled = false;
        seletor.value = escolhido || "";
        usar(seletor);
      })
      .catch(function () {
        if (respondendoA === sigla) {
          usar(texto);
        }
      });
  }

  function ajustar() {
    if (estado.disabled) {
      /* Nasceu fora do Brasil: não há lista de cidades do mundo. */
      respondendoA = "";
      usar(texto);
    } else if (estado.value) {
      oferecer(estado.value);
    } else if (texto.value) {
      usar(texto);
    } else {
      fechado("Escolha antes o estado");
    }
  }

  /* A lista vem quando a pessoa chega ao estado, e não quando o escolhe: quem usa o teclado sai dele
     logo em seguida, e a cidade, ainda fechada, ficava para trás. */
  estado.addEventListener("focus", function () {
    lista().catch(function () {});
  });
  estado.addEventListener("change", function () {
    texto.value = "";
    if (estado.value && atual === seletor && seletor.disabled) {
      fechado("Buscando as cidades…");
    }
    ajustar();
  });
  if (nacionalidade) {
    /* Depois de `condicionais.js`, que é quem fecha o estado: ele se registra antes. */
    nacionalidade.addEventListener("change", function () {
      if (estado.disabled !== (atual === texto && !respondendoA)) {
        texto.value = "";
      }
      ajustar();
    });
  }
  ajustar();
})();
