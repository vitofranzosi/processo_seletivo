/* O que se responde em "Sua inscrição" fica guardado ao sair do campo (275).

   O telefone só era gravado em "Revisar inscrição". Quem o digitava e ia à câmera ou aos arquivos do
   celular voltava a uma página recarregada, com o campo vazio — na mesma tela que dizia que os dados
   ficam guardados.

   Só vai o campo que mudou: uma aba antiga não devolve o que outra já trocou. A modalidade não passa
   por aqui: mudá-la pode descartar documento, e isso se confirma (`modalidade.js`). O que está pela
   metade não se guarda, e a tela diz. Nada fica guardado no navegador: o computador pode ser de todos.

   Cada pedido leva a hora em que a pessoa respondeu (`serie`). Ao trocar de aplicativo sai um pedido
   sem esperar o anterior, e sem ela o mais antigo, atrasado na rede, venceria o mais novo.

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

  /* Quem enxerga lê junto do campo; quem ouve, numa região que já estava na página — criada na hora,
     ela não é anunciada. */
  var visto = document.createElement("span");
  visto.className = "dica estado-do-campo";
  visto.setAttribute("aria-hidden", "true");
  var ouvido = document.createElement("p");
  ouvido.className = "oculto";
  ouvido.setAttribute("role", "status");
  formulario.appendChild(ouvido);

  function dizer(texto) {
    var lugar = ultimo && (ultimo.closest("fieldset") || ultimo.closest(".campo"));
    if (lugar && visto.parentNode !== lugar) lugar.appendChild(visto);
    visto.textContent = texto;
    ouvido.textContent = texto;
  }

  /* O que falta para guardar, ou vazio. Celular com um dígito a menos tem o tamanho de um fixo: não
     se guarda em silêncio um número que provavelmente está errado. Quem decide se ele vale continua
     a ser "Revisar inscrição". */
  function falta(nome) {
    if (nome === "telefone") {
      var numero = formulario.elements.telefone.value.replace(/\D/g, "");
      if (numero.length === 10 && numero.charAt(2) >= "6") {
        return "Ainda não guardado: confira se falta um número.";
      }
    }
    if (nome.indexOf("residencia") === 0) {
      /* Pelo valor, e não pela validade do campo: `municipio.js` ainda vai trocá-lo pela lista do
         estado. As respostas que não são estado ("Moro fora do Brasil") não pedem município. */
      var dito = new FormData(formulario);
      var estado = dito.get("residencia-estado") || "";
      if (!estado) return "Ainda não guardado: falta dizer o estado.";
      return estado.length === 2 && !dito.get("residencia-municipio")
        ? "Ainda não guardado: falta dizer o município."
        : "";
    }
    var inteiro = GRUPOS[nome].every(function (n) {
      var campo = formulario.elements[n];
      return !campo || !campo.checkValidity || campo.checkValidity();
    });
    return inteiro ? "" : "Ainda não guardado: o telefone está incompleto.";
  }

  function corpo(nomes) {
    var todos = new FormData(formulario);
    var vai = new FormData();
    vai.append("csrfmiddlewaretoken", todos.get("csrfmiddlewaretoken"));
    vai.append("serie", String(Date.now()));
    nomes.forEach(function (nome) {
      GRUPOS[nome].forEach(function (n) {
        if (todos.has(n)) vai.set(n, todos.get(n));
      });
    });
    return vai;
  }

  function guardou(nomes) {
    /* A recusa que o servidor pôs ao avançar já não vale para o que acabou de ser aceito. */
    var recusa = document.getElementById("telefone-recusa");
    if (recusa && nomes.indexOf("telefone") >= 0) {
      recusa.remove();
      formulario.elements.telefone.removeAttribute("aria-invalid");
    }
    dizer("Guardado.");
  }

  function guardar(saindo) {
    var nomes = Array.from(mudaram).filter(function (nome) {
      return !falta(nome);
    });
    if (!nomes.length || (enviando && !saindo)) return;
    nomes.forEach(function (nome) {
      mudaram.delete(nome);
    });
    function voltar() {
      nomes.forEach(function (nome) {
        mudaram.add(nome);
      });
    }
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
        chegou = resposta.ok;
        if (resposta.ok) return guardou(nomes);
        if (resposta.status === 409 || resposta.status === 422) {
          return resposta.json().then(function (dito) {
            dizer("Não foi guardado. " + dito.motivo);
          });
        }
        if (resposta.status >= 500) {
          voltar();
          return dizer("Ainda não foi guardado. Ao seguir, tentaremos de novo.");
        }
        dizer("Não foi guardado: o seu acesso terminou. Recarregue a página e entre de novo.");
      })
      .catch(function () {
        voltar();
        dizer("Ainda não foi guardado: sem internet. Guardaremos quando ela voltar.");
      })
      .finally(function () {
        enviando = false;
        /* O que mudou enquanto este pedido ia. Sem conexão, espera o `online`, e não insiste. */
        if (chegou && mudaram.size) guardar();
      });
  }

  function mudou(evento) {
    if (!GRUPOS[evento.target.name]) return false;
    mudaram.add(evento.target.name);
    ultimo = evento.target;
    return true;
  }

  formulario.addEventListener("input", function (evento) {
    if (mudou(evento) && visto.textContent) dizer("");
  });
  formulario.addEventListener("change", function (evento) {
    if (!mudou(evento)) return;
    dizer(falta(evento.target.name));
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
