/* Orientação dentro de uma Retificação longa.

   Um Edital institucional publicado rende sessenta linhas editáveis — Perfis com Modalidades,
   Marcos e Critérios, um Cronograma de doze Eventos, Etapas, Documentos, Anexos e as Seções do
   texto. A tela mostrava todas de uma vez, sem sumário, sem busca e sem qualquer distinção entre
   o campo que alguém acabou de alterar e os outros noventa. Quem retifica **um** prazo rolava a
   página inteira para achá-lo, e depois rolava de novo para conferir se tinha mexido no certo.

   Quatro coisas, e nada além:

   1. **O que mudou nesta tela fica marcado** «alterada», campo a campo e linha a linha, comparando
      com o valor que o servidor entregou. Não é validação e não bloqueia nada: é a memória que o
      formulário não tinha. O que o ato já contém é outra marca, «na proposta», e vem do servidor:
      ela sobrevive à conferência, e esta não (123).
   2. **A contagem** aparece na barra de ações, que acompanha a rolagem, ao lado do que o servidor
      diz da proposta. "3 campos alterados" é a resposta à pergunta que se faz antes de enviar.
   3. **A busca por campo** e um "só o que eu alterei". Buscar só pelo nome do cartão obrigava a
      saber que as vagas por lista moram numa "Linha do quadro" (123).
   4. **O caminho até o campo**, da busca, da linha do resumo e do impeditivo.

   **O filtro nasce aqui, e não no template.** Sem script ele não filtraria nada, e um controle
   que existe no HTML e só funciona com JavaScript é pior que a ausência dele, porque promete. O
   sumário do topo é o contrário: são âncoras comuns, funcionam sem script, e por isso ficam no
   HTML.

   Filtrar **esconde**, e não remove: o campo escondido continua no formulário e continua sendo
   enviado. Esconder o que se envia mudaria a Retificação por causa de uma busca, que seria a
   pior coisa que uma lupa poderia fazer. */
(function () {
  /* Um caractere casa com quase tudo; e, acima de vinte e cinco itens, refinar é mais rápido do que
     ler (123, D-002). */
  var MINIMO = 2;
  var TETO = 25;

  function normalizar(texto) {
    return (texto || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/\s+/g, " ")
      .trim()
      .toLowerCase();
  }

  /** O que a busca acha: `[{cartao, campo}]`, em que `campo` nulo é o cartão achado pelo nome.

      `cartoes`: `[{contexto, campos: [{rotulo, valor}]}]`. O campo entra quando todas as palavras
      estão nele ou no contexto **e** ao menos uma está nele: sem isso, o nome de um Marco listaria
      os vinte e dois campos dele. O cartão entra uma vez, quando nenhum campo dele entrou. */
  function buscar(termo, cartoes) {
    var palavras = normalizar(termo).split(" ");
    var achados = [];
    cartoes.forEach(function (cartao) {
      var contexto = normalizar(cartao.contexto);
      var antes = achados.length;
      cartao.campos.forEach(function (campo) {
        var proprio = normalizar(campo.rotulo + " " + campo.valor);
        var no = function (palavra) { return proprio.indexOf(palavra) >= 0; };
        var em = function (palavra) { return no(palavra) || contexto.indexOf(palavra) >= 0; };
        if (palavras.every(em) && palavras.some(no)) achados.push({ cartao: cartao, campo: campo });
      });
      var peloNome = palavras.every(function (palavra) { return contexto.indexOf(palavra) >= 0; });
      if (achados.length === antes && peloNome) achados.push({ cartao: cartao, campo: null });
    });
    return achados;
  }

  if (typeof module === "object" && module.exports) module.exports = { buscar: buscar };
  if (typeof document === "undefined") return;

  var form = document.getElementById("formulario-da-retificacao");
  if (!form) return;

  var IGNORADOS = ["hidden", "submit", "button", "reset"];
  /* A justificativa e a vigência descrevem o **ato**, e não o conteúdo do Edital. Contá-las como
     "campo alterado" faria a contagem dizer 1 quando nada do Edital mudou — e é justamente esse
     o caso que o servidor recusa com "nenhum campo foi alterado". */
  var FORA_DA_CONTA = ["justificativa", "vigencia"];

  function editaveis(raiz) {
    return [].filter.call(raiz.querySelectorAll("input, select, textarea"), function (campo) {
      if (IGNORADOS.indexOf(campo.type) >= 0) return false;
      return FORA_DA_CONTA.indexOf(campo.name) < 0;
    });
  }

  /* Mudou em relação ao que o servidor entregou — e não em relação ao que estava aqui há um
     segundo. O ponto de comparação é o `default*` do DOM, que guarda o valor declarado no HTML e
     não acompanha a digitação. Depois de um envio o servidor reexibe o que foi digitado, e o
     digitado passa a **ser** o declarado: as marcas somem, e é o correto — a partir dali quem diz
     o que o ato contém é a marca «na proposta», que veio do servidor. */
  function alterado(campo) {
    if (campo.type === "checkbox" || campo.type === "radio") {
      return campo.checked !== campo.defaultChecked;
    }
    if (campo.type === "file") return campo.files && campo.files.length > 0;
    if (campo.tagName === "SELECT") {
      return [].some.call(campo.options, function (opcao) {
        return opcao.selected !== opcao.defaultSelected;
      });
    }
    return campo.value !== campo.defaultValue;
  }

  function marcar(elemento, ligado) {
    if (ligado) elemento.setAttribute("data-alterado", "");
    else elemento.removeAttribute("data-alterado");
  }

  /* A palavra ao lado da borda verde. Cor sozinha não informa quem não a distingue (WCAG 1.4.1),
     e "alterada" na legenda é o que o leitor de tela anuncia ao entrar na linha. */
  function selo(linha, ligado) {
    var legenda = linha.querySelector(":scope > legend");
    if (!legenda) return;
    var atual = legenda.querySelector(".alterada");
    if (ligado && !atual) {
      var marca = document.createElement("span");
      marca.className = "alterada";
      marca.textContent = "alterada";
      legenda.appendChild(marca);
    } else if (!ligado && atual) {
      atual.remove();
    }
  }

  var contagem = document.createElement("span");
  contagem.className = "contagem";
  /* `polite`: a contagem muda a cada tecla digitada, e `assertive` interromperia a leitura do
     próprio campo que se está preenchendo. */
  contagem.setAttribute("aria-live", "polite");
  var barra = form.querySelector(".barra-de-acoes");
  if (barra) barra.appendChild(contagem);

  var filtro = null;
  var somenteAlteradas = null;
  var achados = null;
  var resultados = null;

  function recontar() {
    var total = 0;
    editaveis(form).forEach(function (campo) {
      var mudou = alterado(campo);
      if (mudou) total += 1;
      var celula = campo.closest(".campo") || campo.closest(".remover-linha");
      if (celula) marcar(celula, mudou);
    });

    [].forEach.call(form.querySelectorAll("fieldset.linha"), function (linha) {
      var mudou = editaveis(linha).some(alterado);
      marcar(linha, mudou);
      selo(linha, mudou);
    });

    /* Depois de uma conferência a contagem recomeça do zero, e a frase diz desde quando se conta:
       "Nenhum campo alterado ainda" ao lado de "Criar Retificação (14 Alterações)" dizia o contrário
       do botão, e ao lado de "Na proposta: 2 cartões alterados", o contrário da edição. O que o ato
       leva está na outra frase da barra, que veio do servidor. */
    var desde = "";
    if (form.getAttribute("data-conferido") !== null) desde = " desde a última conferência";
    else if (form.getAttribute("data-edicao") !== null) desde = " nesta edição";
    if (total === 0) {
      contagem.textContent = desde ? "Nenhuma alteração nova" + desde : "Nenhum campo alterado ainda";
    } else {
      contagem.innerHTML = "<strong>" + total + "</strong> " +
        (total === 1 ? "campo alterado" : "campos alterados") + desde;
    }
    /* O recorte acompanha a contagem: com "só o que eu alterei" ligado, a linha que acabou de
       mudar precisa aparecer; e a linha recém-acrescentada por HTMX precisa reabrir a seção que
       o filtro havia fechado — sem isto ela nascia dentro de uma seção escondida. */
    aplicar();
    return total;
  }

  /* ── O filtro ──────────────────────────────────────────────────────────────────────────────
     Duas perguntas, e as duas se respondem sobre a mesma lista: "onde está o campo das vagas" e
     "o que foi que eu mexi". */
  function montarFiltro() {
    var linhas = form.querySelectorAll("fieldset.linha[data-linha]");
    // Abaixo de uma dúzia de linhas a página inteira cabe na tela, e a lupa seria mais um
    // controle a ler antes de chegar ao que se veio fazer.
    if (linhas.length < 12) return;

    var caixa = document.createElement("div");
    caixa.className = "filtro-da-retificacao";

    var rotulo = document.createElement("label");
    rotulo.htmlFor = "filtro-da-retificacao";
    rotulo.textContent = "Encontrar";

    filtro = document.createElement("input");
    filtro.type = "search";
    filtro.id = "filtro-da-retificacao";
    filtro.placeholder = "vagas, remuneração, término…";
    /* Fora do formulário do POST não dá — ele é filho dele —, mas fora do **envio** dá: sem
       `name`, o campo não vira dado da Retificação. E `Enter` numa busca não pode disparar o
       envio do formulário, que é o que o navegador faz com um `input` solto: ele leva ao primeiro
       resultado. */
    filtro.addEventListener("keydown", function (evento) {
      if (evento.key !== "Enter") return;
      evento.preventDefault();
      var primeiro = resultados.querySelector("a");
      if (primeiro) primeiro.focus();
    });

    var marca = document.createElement("span");
    marca.className = "marca";
    somenteAlteradas = document.createElement("input");
    somenteAlteradas.type = "checkbox";
    somenteAlteradas.id = "so-alteradas";
    var rotuloMarca = document.createElement("label");
    rotuloMarca.htmlFor = somenteAlteradas.id;
    rotuloMarca.textContent = "Só o que eu alterei";
    marca.appendChild(somenteAlteradas);
    marca.appendChild(rotuloMarca);

    achados = document.createElement("span");
    achados.className = "achados";
    achados.setAttribute("aria-live", "polite");

    resultados = document.createElement("ol");
    resultados.className = "resultados-da-busca";
    resultados.hidden = true;

    caixa.appendChild(rotulo);
    caixa.appendChild(filtro);
    caixa.appendChild(marca);
    caixa.appendChild(achados);
    caixa.appendChild(resultados);
    form.parentNode.insertBefore(caixa, form);

    filtro.addEventListener("input", aplicar);
    somenteAlteradas.addEventListener("change", aplicar);
  }

  function texto(elemento) {
    return elemento ? elemento.textContent.replace(/\s+/g, " ").trim() : "";
  }

  function valorAtual(controle) {
    if (controle.type === "file") return "";
    if (controle.tagName === "SELECT") return texto(controle.selectedOptions[0]);
    if (controle.type === "datetime-local" && controle.value) {
      return new Date(controle.value).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
    }
    return controle.value;
  }

  /* Só o valor curto e nominal: dentro do texto de uma Seção, "candidato" devolveria dezenas de
     campos, e número, data e Sim/Não casam com quase tudo. Esses se acham pelo rótulo (D-002). */
  function valorBuscavel(controle) {
    var simOuNao = controle.tagName === "SELECT" && texto(controle).trim() === "Sim Não";
    var nominal = controle.type === "text" || controle.tagName === "SELECT";
    return nominal && !simOuNao ? valorAtual(controle) : "";
  }

  /* Lidos a cada busca, e não ao abrir: o valor que se procura é o que está na tela agora. */
  function cartoesDaTela(linhas) {
    return linhas.map(function (linha) {
      var secao = texto(linha.closest(".secao-da-retificacao").querySelector("h2"));
      var legenda = linha.querySelector(":scope > legend");
      var nome = (texto(legenda.querySelector(".categoria")) + " " + texto(legenda.querySelector(".nome"))).trim();
      return {
        linha: linha,
        onde: secao + " › " + nome,
        contexto: secao + " " + nome + " " + linha.getAttribute("data-nome"),
        campos: editaveis(linha)
          .filter(function (controle) { return controle.closest(".campo"); })
          .map(function (controle) {
            return {
              controle: controle,
              rotulo: texto(controle.closest(".campo").querySelector("label")),
              valor: valorBuscavel(controle),
            };
          }),
      };
    });
  }

  function trecho(classe, conteudo) {
    var elemento = document.createElement("span");
    elemento.className = classe;
    elemento.textContent = conteudo;
    return elemento;
  }

  function listar(encontrados) {
    resultados.textContent = "";
    encontrados.slice(0, TETO).forEach(function (achado) {
      var item = document.createElement("li");
      var link = document.createElement("a");
      link.className = "ir-ao-campo";
      link.href = "#" + (achado.campo ? achado.campo.controle.id : achado.cartao.linha.id);
      link.appendChild(trecho("rotulo", achado.campo ? achado.campo.rotulo : "Ir ao cartão"));
      var valor = achado.campo ? valorAtual(achado.campo.controle) : "";
      if (valor) {
        link.appendChild(trecho("valor", valor.length > 80 ? valor.slice(0, 79) + "…" : valor));
      }
      link.appendChild(trecho("onde", achado.cartao.onde));
      item.appendChild(link);
      resultados.appendChild(item);
    });
    resultados.hidden = !encontrados.length;
  }

  function aplicar() {
    if (!filtro) return;
    var so = somenteAlteradas.checked;
    var linhas = [].slice.call(form.querySelectorAll("fieldset.linha[data-linha]"));
    // Nos dois estados: o que mudou agora e o que a proposta já contém (123).
    var candidatas = linhas.filter(function (linha) {
      return !so || linha.hasAttribute("data-alterado") || linha.hasAttribute("data-na-proposta");
    });
    var buscando = filtro.value.trim().length >= MINIMO;
    var encontrados = buscando ? buscar(filtro.value, cartoesDaTela(candidatas)) : [];
    var visiveis = !buscando
      ? candidatas
      : encontrados.map(function (achado) { return achado.cartao.linha; });

    linhas.forEach(function (linha) {
      /* A linha onde está o cursor nunca some. Com "só o que eu alterei" ligado, apagar de volta
         o valor original deixava de "ser alteração" no meio da digitação, e o campo desaparecia
         de baixo do cursor de quem estava corrigindo — o filtro é para reencontrar trabalho, e
         não para tirá-lo da frente enquanto ele acontece. */
      linha.hidden = visiveis.indexOf(linha) < 0 && !linha.contains(document.activeElement);
    });

    /* A seção sem nenhuma linha visível desaparece com o título. Sobrando, ela anunciaria
       "Cronograma" seguido de nada — e "Cronograma" é justamente o que se procurava.

       `#sobre-a-retificacao` nunca some: a justificativa é obrigatória, e esconder um campo
       obrigatório faz o navegador recusar o envio apontando para algo que ninguém vê. */
    [].forEach.call(form.querySelectorAll(".secao-da-retificacao"), function (secao) {
      if (secao.id === "sobre-a-retificacao") return;
      var alguma = secao.querySelector("fieldset.linha[data-linha]:not([hidden])");
      // Uma linha acrescentada agora não tem `data-linha` e não é filtrável: ela é trabalho em
      // curso, e escondê-la por causa de uma busca perderia o que se está preenchendo de vista.
      var nova = secao.querySelector("fieldset.linha:not([data-linha])");
      secao.hidden = !alguma && !nova;
    });

    listar(encontrados);
    // Vazio quando não há recorte: dizer "24 linhas" sobre a lista inteira não informa nada.
    var quantos = buscando ? encontrados.length : visiveis.length;
    if (!buscando && !so) achados.textContent = "";
    else if (quantos === 0) achados.textContent = "Nada corresponde";
    else if (quantos > TETO && buscando) {
      achados.textContent = "Os primeiros " + TETO + " de " + quantos + " resultados: refine a busca";
    } else if (buscando) achados.textContent = quantos + (quantos === 1 ? " resultado" : " resultados");
    else achados.textContent = quantos + (quantos === 1 ? " linha" : " linhas");
  }

  /* ── O caminho até o campo ─────────────────────────────────────────────────────────────────
     Os links são âncoras comuns e funcionam sem script. Aqui se acrescenta o que a âncora não faz:
     mostrar o cartão que o filtro escondeu, e pôr o foco num controle quando o alvo é o cartão. */
  document.addEventListener("click", function (evento) {
    var link = evento.target.closest("a.ir-ao-campo");
    var alvo = link && document.getElementById(link.getAttribute("href").slice(1));
    if (!alvo) return;
    evento.preventDefault();
    for (var no = alvo; no; no = no.parentElement) no.hidden = false;
    alvo.scrollIntoView({ block: "center" });
    var controle = alvo.id.indexOf("c-") === 0 ? alvo : editaveis(alvo)[0];
    if (controle) controle.focus({ preventScroll: true });
  });

  form.addEventListener("input", recontar);
  form.addEventListener("change", recontar);
  /* Linha acrescentada por HTMX entra depois da contagem inicial, e os campos dela nascem sem
     marca. `htmx:afterSwap` é o momento em que ela já está no documento. */
  document.body.addEventListener("htmx:afterSwap", recontar);

  montarFiltro();
  recontar();
})();
