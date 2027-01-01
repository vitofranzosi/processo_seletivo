/* O que se responde em "Sua inscrição" fica guardado ao sair do campo (275).

   O telefone só era gravado em "Revisar inscrição". Quem o digitava e ia à câmera ou aos arquivos do
   celular voltava a uma página recarregada, com o campo vazio — na mesma tela que dizia que os dados
   ficam guardados.

   Só vai o campo que mudou: uma aba antiga não devolve o que outra já trocou. A modalidade não passa
   por aqui: mudá-la pode descartar documento, e isso se confirma (`modalidade.js`). O que está pela
   metade não se guarda, e não é erro. Nada fica guardado no navegador: o computador pode ser de todos.

   Sem este script, a gravação é a de sempre, ao avançar. */
(function () {
  "use strict";
  var formulario = document.getElementById("dados-da-inscricao");
  if (!formulario || !formulario.dataset.campos || typeof fetch !== "function") return;

  var GRUPOS = {
    telefone: ["telefone"],
    grupo: ["grupo"],
    "residencia-estado": ["residencia-estado", "residencia-municipio"],
    "residencia-municipio": ["residencia-estado", "residencia-municipio"],
  };
  var mudaram = new Set();
  var ultimo = null;
  var enviando = false;
  var estado = document.createElement("span");
  estado.className = "dica estado-do-campo";
  estado.setAttribute("role", "status");

  function dizer(texto) {
    var lugar = ultimo && (ultimo.closest("fieldset") || ultimo.closest(".campo"));
    if (lugar && estado.parentNode !== lugar) lugar.appendChild(estado);
    estado.textContent = texto;
  }

  function pronto(nome) {
    return GRUPOS[nome].every(function (n) {
      var campo = formulario.elements[n];
      return !campo || !campo.checkValidity || campo.checkValidity();
    });
  }

  function corpo(nomes) {
    var todos = new FormData(formulario);
    var vai = new FormData();
    vai.append("csrfmiddlewaretoken", todos.get("csrfmiddlewaretoken"));
    nomes.forEach(function (nome) {
      GRUPOS[nome].forEach(function (n) {
        if (todos.has(n)) vai.set(n, todos.get(n));
      });
    });
    return vai;
  }

  function guardar(saindo) {
    var nomes = Array.from(mudaram).filter(pronto);
    if (!nomes.length || (enviando && !saindo)) return;
    nomes.forEach(function (nome) {
      mudaram.delete(nome);
    });
    enviando = true;
    var chegou = false;
    fetch(formulario.dataset.campos, {
      method: "POST",
      body: corpo(nomes),
      credentials: "same-origin",
      /* Trocar de aplicativo pode descartar a página: o pedido termina mesmo assim. */
      keepalive: Boolean(saindo),
    })
      .then(function (resposta) {
        chegou = true;
        if (resposta.ok) return dizer("Guardado.");
        if (resposta.status === 422) return dizer("");
        if (resposta.status === 409) {
          return resposta.json().then(function (dito) {
            dizer("Não foi guardado. " + dito.motivo);
          });
        }
        dizer("Não foi guardado: o seu acesso pode ter terminado. Recarregue a página e entre de novo.");
      })
      .catch(function () {
        nomes.forEach(function (nome) {
          mudaram.add(nome);
        });
        dizer("Ainda não foi guardado: sem internet. Guardaremos quando ela voltar.");
      })
      .finally(function () {
        enviando = false;
        /* O que mudou enquanto este pedido ia. Sem conexão, espera o `online`, e não insiste. */
        if (chegou && mudaram.size) guardar();
      });
  }

  formulario.addEventListener("input", function (evento) {
    if (!GRUPOS[evento.target.name]) return;
    mudaram.add(evento.target.name);
    ultimo = evento.target;
    if (estado.textContent) estado.textContent = "";
  });
  formulario.addEventListener("change", function (evento) {
    if (!GRUPOS[evento.target.name]) return;
    mudaram.add(evento.target.name);
    ultimo = evento.target;
    guardar();
  });
  /* Ir a outro aplicativo não tira o foco do campo, e por isso não há `change`. */
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "hidden") guardar(true);
  });
  window.addEventListener("online", function () {
    guardar();
  });
})();
