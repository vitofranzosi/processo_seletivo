/* O que se responde em "Sua inscrição" fica guardado ao sair do campo (275).

   O telefone só era gravado em "Revisar inscrição". Quem o digitava e ia à câmera ou aos arquivos do
   celular voltava a uma página recarregada, com o campo vazio — na mesma tela que dizia que os dados
   ficam guardados.

   Só vai o campo que mudou: uma aba antiga não devolve o que outra já trocou. A modalidade não passa
   por aqui: mudá-la pode descartar documento, e isso se confirma (`modalidade.js`). O que está pela
   metade não se guarda, e a tela diz. Nada fica guardado no navegador: o computador pode ser de todos.

   **Um pedido atrasado não vence o mais novo.** Cada um leva os valores que esta tela sabe poderem
   estar guardados (`antes-…`). Se o servidor encontra outro, é porque já respondeu a algo mais novo.

   Sem este script, a gravação é a de sempre, ao avançar. */
(function () {
  "use strict";
  var formulario = document.getElementById("dados-da-inscricao");
  if (!formulario || !formulario.dataset.campos || typeof fetch !== "function") return;

  var DE_NOVO_EM = 5000;
  var NOMES = ["telefone", "grupo", "residencia"];
  /* Os dados que o Edital exige, um por um: cada Edital tem os seus (280). */
  Array.prototype.forEach.call(formulario.elements, function (campo) {
    if (campo.name.indexOf("fato-") === 0) NOMES.push(campo.name);
  });
  var mudaram = new Set();
  var podem = {}; // por nome, o que pode estar guardado no servidor
  var lugares = {};
  var noAr = 0;
  var relogio = null;

  function nomeDe(campo) {
    return campo.name.indexOf("residencia-") === 0 ? "residencia" : campo.name;
  }

  function valores(nome) {
    var todos = new FormData(formulario);
    return nome === "residencia"
      ? [todos.get("residencia-estado") || "", todos.get("residencia-municipio") || ""]
      : [todos.get(nome) || ""];
  }

  /* O que veio do servidor, e não o que já está na tela: na conexão lenta a pessoa responde antes de
     este script chegar. */
  function mudouAntes(campo) {
    if (campo.type === "radio") return campo.checked !== campo.defaultChecked;
    if (!campo.options) return campo.value !== campo.defaultValue;
    var era = Array.from(campo.options).findIndex(function (opcao) {
      return opcao.defaultSelected;
    });
    return campo.selectedIndex !== Math.max(era, 0);
  }

  function doServidor(nome) {
    /* Campo de texto, número ou data: o telefone e os dados do Edital (280). */
    if (nome !== "grupo") return formulario.elements[nome].defaultValue;
    var marcado = formulario.querySelector("[name=" + nome + "][checked]");
    return marcado ? marcado.value : "";
  }

  /* O aviso tem lugar reservado: inserido na hora, empurrava a página entre apertar e soltar o mouse,
     e o clique em "Revisar inscrição" se perdia. */
  NOMES.forEach(function (nome) {
    var campo = formulario.querySelector(
      nome === "residencia" ? "#residencia-municipio, #residencia-estado" : "[name=" + nome + "]"
    );
    if (!campo) return;
    if (nome !== "residencia") podem[nome] = [doServidor(nome)];
    var lugar = document.createElement("span");
    lugar.className = "dica estado-do-campo";
    lugar.setAttribute("aria-hidden", "true");
    var onde = nome === "residencia" ? document.getElementById("onde-mora") : null;
    (onde || campo.closest("fieldset") || campo.closest(".campo")).appendChild(lugar);
    lugares[nome] = lugar;
  });
  /* Quem ouve, numa região que já estava na página: criada na hora, ela não é anunciada. */
  var ouvido = document.createElement("p");
  ouvido.className = "oculto";
  ouvido.setAttribute("role", "status");
  formulario.appendChild(ouvido);

  function dizer(nome, texto) {
    if (lugares[nome].textContent === texto) return;
    lugares[nome].textContent = texto;
    if (texto) ouvido.textContent = texto;
  }

  /* O que falta para guardar, ou vazio. Celular com um dígito a menos tem o tamanho de um fixo: não
     se guarda em silêncio um número que provavelmente está errado. Quem decide se ele vale continua
     a ser "Revisar inscrição". */
  function falta(nome) {
    var dito = valores(nome);
    if (nome === "telefone") {
      var numero = dito[0].replace(/\D/g, "");
      if (!numero) return "Ainda não guardado: o telefone está vazio.";
      if (numero.length < 10) return "Ainda não guardado: o telefone está incompleto.";
      if (numero.length === 10 && numero.charAt(2) >= "6") {
        return "Ainda não guardado: confira se falta um número.";
      }
    }
    if (nome === "residencia") {
      if (!dito[0]) return "Ainda não guardado: falta dizer o estado.";
      /* As respostas que não são estado ("Moro fora do Brasil") não pedem município. */
      if (dito[0].length === 2 && !dito[1]) return "Ainda não guardado: falta dizer o município.";
    }
    if (nome.indexOf("fato-") === 0) {
      var campo = formulario.elements[nome];
      if (!campo.validity.valid) {
        /* `badInput` antes do vazio: a data pela metade e o número com letras também chegam vazios. */
        return campo.validity.badInput || dito[0]
          ? "Ainda não guardado: confira o que você escreveu."
          : "Ainda não guardado: falta preencher.";
      }
    }
    return "";
  }

  function corpo(vao) {
    var vai = new FormData();
    vai.append("csrfmiddlewaretoken", new FormData(formulario).get("csrfmiddlewaretoken"));
    vao.forEach(function (nome) {
      var dito = valores(nome);
      if (nome === "residencia") {
        vai.set("residencia-estado", dito[0]);
        vai.set("residencia-municipio", dito[1]);
        return;
      }
      vai.set(nome, dito[0]);
      podem[nome].forEach(function (valor) {
        vai.append("antes-" + nome, valor);
      });
      if (podem[nome].indexOf(dito[0]) < 0) podem[nome].push(dito[0]);
    });
    return vai;
  }

  function guardou(nome, valor, superado) {
    if (valores(nome).join("|") !== valor) return; // Já mudou de novo: quem responde é o pedido seguinte.
    if (superado !== undefined) {
      /* Outra aba respondeu antes. Vale o que a pessoa acabou de dizer nesta. */
      podem[nome] = [superado];
      mudaram.add(nome);
      return;
    }
    podem[nome] = [valores(nome)[0]];
    /* "Revisar inscrição" só grava o que difere disto: outra aba pode ter mudado o resto. */
    var partida = formulario.elements["antes-" + nome];
    if (partida) partida.value = podem[nome][0];
    /* A recusa que o servidor pôs ao avançar já não vale para o que acabou de ser aceito. */
    var deFato = nome.indexOf("fato-") === 0;
    var recusa =
      (deFato || nome === "telefone") &&
      document.getElementById(deFato ? "recusa-" + nome.slice(5) : "telefone-recusa");
    if (recusa) {
      recusa.remove();
      formulario.elements[nome].removeAttribute("aria-invalid");
    }
    if (!falta(nome)) dizer(nome, "Guardado.");
  }

  function guardar(saindo) {
    clearTimeout(relogio);
    var vao = Array.from(mudaram).filter(function (nome) {
      /* Onde mora não leva o que havia antes: não sai com outro pedido no ar. */
      return !falta(nome) && !(noAr && nome === "residencia");
    });
    if (!vao.length || (noAr && !saindo)) return;
    var ditos = {};
    vao.forEach(function (nome) {
      mudaram.delete(nome);
      ditos[nome] = valores(nome).join("|");
    });
    function tentarDeNovo(texto) {
      vao.forEach(function (nome) {
        mudaram.add(nome);
        dizer(nome, texto);
      });
      /* O `online` só avisa de quem ficou sem rede nenhuma; sinal ruim não o dispara. */
      relogio = setTimeout(guardar, DE_NOVO_EM);
    }
    function recusar(texto) {
      vao.forEach(function (nome) {
        dizer(nome, texto);
      });
    }
    var deuCerto = false;
    noAr += 1;
    fetch(formulario.dataset.campos, {
      method: "POST",
      body: corpo(vao),
      credentials: "same-origin",
      /* Trocar de aplicativo pode descartar a página: o pedido termina mesmo assim. */
      keepalive: Boolean(saindo),
    })
      .then(function (resposta) {
        if (resposta.ok) {
          deuCerto = true;
          return resposta.json().then(function (dito) {
            var superados = dito.superados || {};
            vao.forEach(function (nome) {
              guardou(nome, ditos[nome], superados[nome === "grupo" ? "grupo_id" : nome]);
            });
          });
        }
        if (resposta.status === 409 || resposta.status === 422) {
          return resposta.json().then(function (dito) {
            recusar("Não foi guardado. " + dito.motivo);
          });
        }
        if (resposta.status >= 500) {
          return tentarDeNovo("Ainda não foi guardado. Vamos tentar de novo.");
        }
        recusar("Não foi guardado: o seu acesso terminou. Recarregue a página e entre de novo.");
      })
      .catch(function () {
        tentarDeNovo("Ainda não foi guardado: sem internet. Guardaremos quando ela voltar.");
      })
      .finally(function () {
        noAr -= 1;
        if (deuCerto && mudaram.size) guardar();
      });
  }

  function mudou(evento) {
    var nome = evento.target.name && nomeDe(evento.target);
    if (!lugares[nome]) return "";
    mudaram.add(nome);
    return nome;
  }

  formulario.addEventListener("input", function (evento) {
    var nome = mudou(evento);
    if (nome) dizer(nome, "");
  });
  formulario.addEventListener("change", function (evento) {
    var nome = mudou(evento);
    if (!nome) return;
    dizer(nome, falta(nome));
    guardar();
  });
  /* Ir a outro aplicativo não tira o foco do campo, e por isso não há `change`. */
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "hidden") guardar(true);
  });
  window.addEventListener("online", function () {
    guardar();
  });

  Array.from(formulario.elements).forEach(function (campo) {
    var nome = campo.name && nomeDe(campo);
    if (!lugares[nome] || !mudouAntes(campo)) return;
    mudaram.add(nome);
    /* Quem ainda está no campo não terminou: o aviso vem ao sair dele. */
    if (document.activeElement !== campo) dizer(nome, falta(nome));
  });
  guardar();
})();
