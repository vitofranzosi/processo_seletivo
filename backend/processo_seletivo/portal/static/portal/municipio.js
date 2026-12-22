/* A lista de municípios do estado escolhido, e o campo que some quando não há município (205).

   **Isto é melhoria, e não regra**, como o CEP do Requerimento. O servidor manda um campo de texto,
   que funciona sozinho: com o script bloqueado ou a lista fora do ar, a pessoa digita o nome e o
   servidor o confere na mesma lista. Com o script, o campo dá lugar a um seletor que só tem os
   municípios daquele estado — nada a digitar, e nada a errar.

   **Os dois trocam de lugar na página, e nunca convivem**: têm o mesmo `id` e o mesmo `name`, e com
   os dois presentes o envio levaria duas respostas.

   **A lista vem inteira, e só quando há estado escolhido.** Pedir ao servidor os municípios de um
   estado poria a resposta da pessoa no endereço da consulta. */
(function () {
  var estado = document.getElementById("residencia-estado");
  var texto = document.getElementById("residencia-municipio");
  var bloco = document.getElementById("campo-do-municipio");
  if (!estado || !texto || !bloco) {
    return;
  }

  var SEM_MUNICIPIO = ["EXTERIOR", "NAO_INFORMADA"];
  var seletor = document.createElement("select");
  seletor.id = "residencia-municipio";
  seletor.name = "residencia-municipio";
  seletor.setAttribute("autocomplete", "off");
  ["aria-invalid", "aria-describedby"].forEach(function (nome) {
    if (texto.getAttribute(nome)) {
      seletor.setAttribute(nome, texto.getAttribute(nome));
    }
  });

  var atual = texto;
  var pedido = null;
  /* O estado a que o campo responde agora: diz se a lista que chegou ainda é a que se espera. */
  var respondendoA = estado.value;

  function semMunicipio() {
    return SEM_MUNICIPIO.indexOf(estado.value) >= 0;
  }

  /* Como `normalizado`, em `shared/municipios.py`: só letras e números, sem acento nem caixa. */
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
    atual.required = Boolean(estado.value) && !semMunicipio();
  }

  function opcao(rotulo, valor) {
    var nova = document.createElement("option");
    nova.value = valor;
    nova.textContent = rotulo;
    return nova;
  }

  /* O seletor sem o que escolher ainda: fechado, e dizendo por quê. */
  function fechado(frase) {
    seletor.replaceChildren(opcao(frase, ""));
    seletor.value = "";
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
          /* Esquecer a falha é o que permite tentar de novo na próxima troca de estado. */
          pedido = null;
          throw falha;
        });
    }
    return pedido;
  }

  function oferecer(sigla) {
    lista()
      .then(function (dados) {
        /* A pessoa pode ter trocado de estado enquanto a lista vinha. */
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
        var escrito = atual === texto ? normalizado(texto.value) : "";
        var escolhido = nomes.filter(function (nome) {
          return normalizado(nome) === escrito;
        })[0];
        /* Escrito e fora da lista: trocar agora apagaria o que a pessoa digitou, e a recusa que a
           página mostra falaria de um nome que sumiu. O seletor vem quando ela trocar o estado. */
        if (escrito && !escolhido) {
          return;
        }
        seletor.replaceChildren.apply(
          seletor,
          [opcao("Selecione o município", "")].concat(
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

  function trocarDeEstado() {
    respondendoA = estado.value;
    /* O município de outro estado não vale neste, e a recusa que se lia era sobre ele. */
    texto.value = "";
    [texto, seletor].forEach(function (campo) {
      campo.removeAttribute("aria-invalid");
      campo.removeAttribute("aria-describedby");
    });
    var recusa = document.getElementById("recusa-onde-mora");
    if (recusa) {
      recusa.remove();
    }
    bloco.hidden = semMunicipio();
    if (!estado.value || semMunicipio()) {
      fechado("Escolha o estado primeiro");
      return;
    }
    fechado("Carregando os municípios…");
    oferecer(respondendoA);
  }

  estado.addEventListener("change", trocarDeEstado);
  /* Ao voltar de outra página, o navegador pode repor o estado depois deste script, sem `change`. */
  window.addEventListener("pageshow", function () {
    if (estado.value !== respondendoA) {
      trocarDeEstado();
    }
  });

  bloco.hidden = semMunicipio();
  if (semMunicipio() || (!estado.value && !texto.value)) {
    fechado("Escolha o estado primeiro");
  } else {
    /* O campo de texto segue valendo até a lista chegar. */
    usar(texto);
    if (estado.value) {
      oferecer(estado.value);
    }
  }
})();
