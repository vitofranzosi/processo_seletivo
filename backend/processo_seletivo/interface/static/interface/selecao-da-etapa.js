/* A seleção de inscrições que atravessa páginas e filtros (293, FR-20024).

   A aba guarda **só os identificadores** do que foi marcado, e o envio os leva junto com as caixas
   desta página. O nome de quem está na seleção vem do servidor quando a pessoa pede para ver: nome de
   candidato não fica guardado no navegador.

   **Progressivo de propósito.** Tudo aqui nasce de um `template`, que sem JavaScript não existe na
   página: as caixas desta página continuam funcionando como antes.

   **Sempre à vista** (D-007): uma seleção que continua noutra página é fácil de esquecer, e por isso a
   barra diz quantas são, quantas não estão aqui, quais são, e como limpar. */
(function () {
  /* Marcar e desmarcar quem avalia, de uma vez. */
  document.querySelectorAll("fieldset[data-todos]").forEach(function (grupo) {
    var caixas = [].slice.call(grupo.querySelectorAll('input[type="checkbox"]'));
    if (caixas.length < 3) return;
    var botao = document.createElement("button");
    botao.type = "button";
    botao.className = "acao";
    function rotular() {
      var alguma = caixas.some(function (c) { return c.checked; });
      botao.textContent = alguma ? "Desmarcar todos" : "Marcar todos";
    }
    botao.addEventListener("click", function () {
      var marcar = !caixas.some(function (c) { return c.checked; });
      caixas.forEach(function (c) { c.checked = marcar; });
      rotular();
    });
    grupo.addEventListener("change", rotular);
    grupo.appendChild(botao);
    rotular();
  });

  var raiz = document.querySelector("[data-selecao]");
  if (!raiz) return;
  var chave = "selecao:" + raiz.dataset.selecao;

  function ler() {
    try {
      var lido = JSON.parse(sessionStorage.getItem(chave) || "[]");
      return Array.isArray(lido) ? lido : [];
    } catch (erro) {
      return [];
    }
  }
  function gravar(ids) {
    try {
      if (ids.length) sessionStorage.setItem(chave, JSON.stringify(ids));
      else sessionStorage.removeItem(chave);
    } catch (erro) {
      /* Sem armazenamento, a seleção vale só para esta página, como antes. */
    }
  }

  /* Depois do ato, o que estava selecionado já foi tratado. */
  if (raiz.hasAttribute("data-selecao-feita")) gravar([]);

  var form = document.getElementById("da-selecao");
  var molde = document.getElementById("barra-da-selecao");
  if (!form || !molde) return;
  var caixas = [].slice.call(form.querySelectorAll('tbody input[name="inscricao_id"]'));
  var aqui = caixas.map(function (c) { return c.value; });
  var escolhidas = ler();

  var barra = molde.content.firstElementChild.cloneNode(true);
  /* Antes dos botões: quem chega a eles pelo teclado já ouviu quantas são, e quantas não vê. */
  form.insertBefore(barra, form.querySelector(".com-as-selecionadas"));
  var quantas = barra.querySelector("[data-quantas]");
  var ver = barra.querySelector("[data-ver]");
  var limpar = barra.querySelector("[data-limpar]");
  var relacao = barra.querySelector("[data-relacao]");
  var lista = document.getElementById("lista-da-etapa");

  var moldeDasPrimeiras = document.getElementById("primeiras-da-lista");
  var primeiras = null;
  if (moldeDasPrimeiras) {
    primeiras = moldeDasPrimeiras.content.firstElementChild.cloneNode(true);
    form.insertBefore(primeiras, form.querySelector(".tabela-rolavel"));
  }

  function foraDaqui() {
    return escolhidas.filter(function (id) { return aqui.indexOf(id) < 0; });
  }
  function dizer(frase) {
    quantas.textContent = frase;
  }
  function escrever() {
    var total = escolhidas.length;
    var longe = foraDaqui().length;
    var frase = "Nenhuma inscrição selecionada.";
    if (total) {
      frase = total === 1 ? "1 inscrição selecionada" : total + " inscrições selecionadas";
      if (longe) frase += " · " + longe + " fora desta página";
    }
    dizer(frase);
    ver.hidden = limpar.hidden = !total;
    if (!total) fechar();
  }
  /* A relação que chega atrasada, depois de limpar ou de fechar, não se desenha. */
  var vez = 0;
  function fechar() {
    vez += 1;
    relacao.hidden = true;
    relacao.textContent = "";
    ver.setAttribute("aria-expanded", "false");
    ver.textContent = "Ver selecionadas";
  }
  function marcarAsDaqui() {
    caixas.forEach(function (caixa) {
      caixa.checked = escolhidas.indexOf(caixa.value) >= 0;
    });
    /* A caixa do cabeçalho é de selecao.js, e ela se acerta pelo `change` de uma linha. */
    if (caixas.length) caixas[0].dispatchEvent(new Event("change", { bubbles: true }));
  }
  function guardar(ids) {
    escolhidas = ids.filter(function (id, i) { return ids.indexOf(id) === i; });
    gravar(escolhidas);
    escrever();
  }

  form.addEventListener("change", function (evento) {
    /* O acerto da caixa do cabeçalho, em marcarAsDaqui, não é escolha de ninguém. */
    if (!evento.isTrusted || !evento.target.closest("table")) return;
    var marcadas = caixas.filter(function (c) { return c.checked; }).map(function (c) { return c.value; });
    guardar(foraDaqui().concat(marcadas));
    if (!relacao.hidden) abrir();
  });

  limpar.addEventListener("click", function () {
    guardar([]);
    marcarAsDaqui();
    barra.focus();
  });

  function falhou() {
    dizer("Não foi possível falar com o GPS. Tente de novo.");
  }
  function pedir(url, opcoes) {
    return fetch(url, Object.assign({ credentials: "same-origin" }, opcoes)).then(function (resposta) {
      var tipo = resposta.headers.get("Content-Type") || "";
      if (!resposta.ok || tipo.indexOf("json") < 0) throw new Error(resposta.status);
      return resposta.json();
    });
  }

  function abrir() {
    var esta = (vez += 1);
    var corpo = new FormData();
    corpo.append("csrfmiddlewaretoken", form.querySelector('[name="csrfmiddlewaretoken"]').value);
    escolhidas.forEach(function (id) { corpo.append("inscricao_id", id); });
    return pedir(raiz.dataset.selecaoUrl, { method: "POST", body: corpo }).then(function (dados) {
      if (esta !== vez) return;
      var ul = document.createElement("ul");
      dados.inscricoes.forEach(function (item) {
        var li = document.createElement("li");
        var texto = document.createElement("span");
        texto.textContent = item.protocolo + " · " + item.nome +
          (item.fora ? " · fora desta Etapa: tire para poder seguir" : "");
        var tirar = document.createElement("button");
        tirar.type = "button";
        tirar.className = "acao";
        tirar.textContent = "Tirar";
        tirar.setAttribute("aria-label", "Tirar " + item.protocolo + " da seleção");
        tirar.addEventListener("click", function () {
          /* Uma relação pedida antes disto a traria de volta. */
          vez += 1;
          var vizinho = li.nextElementSibling || li.previousElementSibling;
          guardar(escolhidas.filter(function (id) { return id !== item.id; }));
          marcarAsDaqui();
          li.remove();
          (vizinho ? vizinho.querySelector("button") : barra).focus();
        });
        li.appendChild(texto);
        li.appendChild(tirar);
        ul.appendChild(li);
      });
      relacao.textContent = "";
      relacao.appendChild(ul);
      relacao.hidden = false;
      ver.setAttribute("aria-expanded", "true");
      ver.textContent = "Fechar a relação";
    }).catch(function () {
      if (esta === vez) falhou();
    });
  }
  ver.addEventListener("click", function () {
    if (relacao.hidden) abrir();
    else fechar();
  });

  if (primeiras) {
    var campo = primeiras.querySelector("input");
    var selecionar = function () {
      if (!campo.reportValidity()) return;
      var url = raiz.dataset.selecaoUrl + "?primeiras=" + encodeURIComponent(campo.value) +
        (primeiras.dataset.filtros ? "&" + primeiras.dataset.filtros : "");
      pedir(url).then(function (dados) {
        guardar(escolhidas.concat(dados.inscricoes));
        marcarAsDaqui();
        if (!relacao.hidden) abrir();
      }).catch(falhou);
    };
    primeiras.querySelector("button").addEventListener("click", selecionar);
    /* Enter no campo do número seleciona, e não envia o formulário do ato. */
    campo.addEventListener("keydown", function (evento) {
      if (evento.key !== "Enter") return;
      evento.preventDefault();
      selecionar();
    });
  }

  function tirarAsLevadas() {
    form.querySelectorAll("input[data-de-outra-pagina]").forEach(function (campo) { campo.remove(); });
  }
  form.addEventListener("submit", function () {
    tirarAsLevadas();
    foraDaqui().forEach(function (id) {
      var campo = document.createElement("input");
      campo.type = "hidden";
      campo.name = "inscricao_id";
      campo.value = id;
      campo.setAttribute("data-de-outra-pagina", "");
      form.appendChild(campo);
    });
  });
  /* A volta pelo botão do navegador traz a página como estava: a aba é que sabe o que vale. */
  window.addEventListener("pageshow", function (evento) {
    if (!evento.persisted) return;
    tirarAsLevadas();
    escolhidas = ler();
    marcarAsDaqui();
    escrever();
  });

  if (escolhidas.length && lista) lista.open = true;
  marcarAsDaqui();
  escrever();
})();
