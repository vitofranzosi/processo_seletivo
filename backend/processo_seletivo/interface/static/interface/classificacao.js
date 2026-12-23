/* A visão do conjunto da etapa Classificação e um Perfil à vista por vez (053).

   A vista — a tabela, um cartão por vez, o campo inválido escondido, o fragmento do endereço — mora
   no `vista-do-conjunto.js`, a mesma dos Perfis (052). Aqui fica só o que a linha da Classificação lê
   do cartão do Perfil: os marcos dele, e o que o operador compara entre Perfis — a forma da ordem, o
   corte, os critérios de desempate, o recurso e de onde o marco veio.

   **A linha é o Perfil, e não o marco** (D-002 da spec). O cartão que se abre é o do Perfil, e é nele
   que se acrescenta marco; o Perfil sem marco também precisa de linha. Com mais de um marco, cada
   coluna de marco tem um valor por marco, na ordem do cartão — o 1º sobre o 1º, como a Revisão
   compara.

   **A linha lê, e não calcula** (FR-963). As frases vêm do template, em `data-resumo-*`, e são as do
   resumo de cada bloco do cartão; a origem e as pendências vêm do servidor, que é quem as sabe.

   As regras puras vêm primeiro e são exportadas para `node --test`. */
(function () {
  "use strict";

  var vista =
    typeof module === "object" && module.exports
      ? require("./vista-do-conjunto.js")
      : window.VistaDoConjunto;
  // Sem o script comum não há vista, e a etapa é a de sempre, com todos os cartões à vista.
  if (!vista) return;

  /* ── Regras ──────────────────────────────────────────────────────────────────────────────── */

  /** A forma da ordem; sob sorteio, qual sorteio o marco usa e o estado dele. */
  function ordem(dados) {
    var forma = dados.ordem || "";
    return dados.metodo ? forma + ", " + dados.metodo : forma;
  }

  /** O corte com a frase do resumo do bloco; a quantidade fixa leva a quantidade. */
  function corte(dados) {
    var frase = dados.resumo || "";
    return dados.valor === "FIXED" && dados.quantidade ? frase + " de " + dados.quantidade : frase;
  }

  /** O recurso com a frase da resposta marcada; *cabe* leva o prazo, quando há. Sem resposta, a
      frase é a do grupo — "falta responder" (209, FR-11306) —, e não uma célula vazia: o marco que
      cala não publica, e a linha tem de dizer isso antes da publicação. */
  function recurso(dados) {
    var frase = dados.resumo || "";
    if (dados.valor !== "admite" || !dados.prazo) return frase;
    return frase + ", em " + dados.prazo + (String(dados.prazo) === "1" ? " dia" : " dias");
  }

  /** Os critérios, na ordem que declaram: o sentido e o que comparam. Sem alvo, só o sentido. */
  function desempate(criterios) {
    var ordenados = (criterios || []).slice().sort(function (a, b) {
      return (parseInt(a.ordem, 10) || 0) - (parseInt(b.ordem, 10) || 0);
    });
    if (!ordenados.length) return "nenhum critério";
    return ordenados
      .map(function (criterio, i) {
        var posicao = (parseInt(criterio.ordem, 10) || i + 1) + "º ";
        return posicao + [criterio.sentido, criterio.alvo].filter(Boolean).join(" ");
      })
      .join("; ");
  }

  /** As células de uma linha, a partir do que o cartão do Perfil tem digitado. */
  function resumo(dados) {
    var marcos = dados.marcos || [];
    var celulas = {
      perfil: [dados.denominacao, dados.localidade].filter(Boolean).join(" · "),
      origem: dados.origem || "—",
    };
    if (!marcos.length) {
      celulas.marcos = "sem marco";
      return celulas;
    }
    celulas.marcos = marcos.map(function (marco) {
      return marco.codigo || "sem código";
    });
    celulas.ordem = marcos.map(ordem);
    celulas.corte = marcos.map(function (marco) {
      return corte(marco.corte || {});
    });
    celulas.desempate = marcos.map(function (marco) {
      return desempate(marco.criterios);
    });
    celulas.recurso = marcos.map(function (marco) {
      return recurso(marco.recurso || {});
    });
    return celulas;
  }

  var regras = {
    ordem: ordem,
    corte: corte,
    recurso: recurso,
    desempate: desempate,
    resumo: resumo,
  };
  if (typeof module === "object" && module.exports) module.exports = regras;

  /* ── Montagem ────────────────────────────────────────────────────────────────────────────── */

  if (typeof document === "undefined") return;
  var formulario = document.getElementById("formulario");
  var lista = document.getElementById("classificacao-perfis");
  var lugar = document.getElementById("visao-da-classificacao");
  if (!formulario || !lista || !lugar) return;

  function frase(controle) {
    if (!controle) return "";
    return controle.getAttribute("data-resumo-" + (controle.value || "nenhuma").toLowerCase()) || "";
  }

  function valor(controle) {
    return controle ? String(controle.value || "").trim() : "";
  }

  function texto(elemento) {
    return elemento ? elemento.textContent.replace(/\s+/g, " ").trim() : "";
  }

  /* O estado do sorteio do Edital, como o servidor o escreveu no resumo do bloco (207, FR-11112). */
  function estadoDoEdital() {
    return texto(document.getElementById("estado-edital-draw"));
  }

  /* Sob sorteio, o bloco do sorteio próprio existe; o marco o tem quando algum campo dele tem valor
     — a definição que a 030 escreveu (FR-430), e não uma regra desta tela. O estado que segue o nome
     é repetido do resumo do bloco: a linha não calcula impeditivo (053, FR-963). */
  function metodo(marco) {
    var bloco = marco.querySelector("[data-metodo-do-marco]");
    if (!bloco) return "";
    var proprio = [].some.call(bloco.querySelectorAll("[name]"), function (c) {
      return valor(c) !== "";
    });
    var nome = bloco.getAttribute("data-resumo-" + (proprio ? "proprio" : "comum")) || "";
    var estado = proprio
      ? texto(marco.querySelector('.resumo-do-bloco[id^="estado-"]'))
      : estadoDoEdital();
    return estado ? nome + ": " + estado : nome;
  }

  function lerMarco(marco) {
    var escolha = marco.querySelector('[name$="-appealDeclaration"]:checked');
    var grupoDoRecurso = marco.querySelector('fieldset[id$="-appealDeclaration"]');
    var tipoDoCorte = marco.querySelector('[name$="-cutTargetKind"]');
    return {
      codigo: valor(marco.querySelector('[name^="marco-"][name$="-code"]')),
      ordem: frase(marco.querySelector('[name$="-orderProduction"]')),
      metodo: metodo(marco),
      corte: {
        valor: valor(tipoDoCorte),
        resumo: frase(tipoDoCorte),
        quantidade: valor(marco.querySelector('[name$="-cutTargetCount"]')),
      },
      recurso: {
        valor: escolha ? escolha.value : "",
        resumo: escolha
          ? escolha.dataset.resumo || ""
          : (grupoDoRecurso && grupoDoRecurso.getAttribute("data-resumo-nenhuma")) || "",
        prazo: valor(marco.querySelector('[name$="-appealDurationDays"]')),
      },
      criterios: [].map.call(marco.querySelectorAll("fieldset.criterio"), function (criterio) {
        var alvo = criterio.querySelector('[name$="-target"]');
        var escolhido = alvo && alvo.value ? alvo.options[alvo.selectedIndex] : null;
        return {
          ordem: valor(criterio.querySelector('[name$="-order"]')),
          sentido: frase(criterio.querySelector('[name$="-type"]')),
          alvo: escolhido ? escolhido.textContent.trim() : "",
        };
      }),
    };
  }

  function lerCartao(cartao) {
    return {
      codigo: cartao.dataset.codigo || "",
      denominacao: cartao.dataset.denominacao || "",
      localidade: cartao.dataset.localidade || "",
      origem: cartao.dataset.origem || "",
      marcos: [].map.call(cartao.querySelectorAll("fieldset.marco"), lerMarco),
    };
  }

  var montada = vista.montar({
    formulario: formulario,
    lista: lista,
    lugar: lugar,
    item: "fieldset.perfil",
    // A notícia é a prévia ou a recusa. O aviso de "nenhuma Etapa classificatória" é permanente, e
    // não notícia de um envio: não é para ele que a tela rola.
    noticia: "#previa-da-aplicacao, .erro[role=alert]",
    legenda: function (quantos) {
      return "Classificação dos Perfis deste Edital (" + quantos + ")";
    },
    colunas: [
      ["perfil", "Perfil"],
      ["marcos", "Marcos", "sem-quebra"],
      ["ordem", "Ordem"],
      ["corte", "Corte"],
      ["desempate", "Desempate"],
      ["recurso", "Recurso"],
      ["origem", "Origem"],
      ["situacao", "Situação"],
    ],
    ler: function (cartao) {
      var dados = lerCartao(cartao);
      var complemento = dados.localidade || dados.denominacao;
      return {
        codigo: dados.codigo,
        rotulo: dados.codigo,
        titulo: complemento ? dados.codigo + " — " + complemento : dados.codigo,
        celulas: resumo(dados),
      };
    },
  });

  /* **O cartão repete o estado do sorteio do Edital** (207, FR-11132), que está fora dele e muda
     enquanto se preenche. O texto é o do servidor; aqui ele só é copiado. */
  function repetirOEstadoDoEdital() {
    [].forEach.call(lista.querySelectorAll("[data-estado-do-edital]"), function (lugarDoEstado) {
      var estado = estadoDoEdital();
      if (texto(lugarDoEstado) !== estado) lugarDoEstado.textContent = estado;
    });
    [].forEach.call(lista.querySelectorAll("[data-metodo-do-marco]"), function (bloco) {
      var aviso = bloco.closest("fieldset.marco").querySelector("[data-usa-o-do-edital]");
      if (!aviso) return;
      aviso.hidden = [].some.call(bloco.querySelectorAll("[name]"), function (c) {
        return valor(c) !== "";
      });
    });
  }
  function aoChegarALeitura() {
    repetirOEstadoDoEdital();
    montada.atualizarTodas();
  }
  // A leitura chega por trechos fora de banda, e o último evento é o do pedido.
  formulario.addEventListener("htmx:afterRequest", function (evento) {
    var caminho = (evento.detail.pathInfo || {}).requestPath || "";
    if (caminho.indexOf("/leitura-do-sorteio") !== -1) aoChegarALeitura();
  });
  /* **Pedido que falha não pode deixar a leitura antiga na tela**: ela afirma o que o Edital vai
     declarar, e passaria a afirmar o que já não está nos campos. */
  function aLeituraFalhou(evento) {
    var caminho = (evento.detail.pathInfo || {}).requestPath || "";
    if (caminho.indexOf("/leitura-do-sorteio") === -1) return;
    var prefixo = (/[?&]prefixo=([\w-]+)/.exec(caminho) || [])[1];
    var linha = document.getElementById("data-" + prefixo);
    if (linha) {
      linha.textContent =
        "Não foi possível atualizar esta leitura, e o que ela mostrava pode não valer mais. " +
        "Salve o rascunho para conferir a data.";
    }
  }
  formulario.addEventListener("htmx:responseError", aLeituraFalhou);
  formulario.addEventListener("htmx:sendError", aLeituraFalhou);
  // O cartão recomposto pelo servidor traz o estado gravado; o da tela pode já ser outro.
  formulario.addEventListener("htmx:afterSettle", repetirOEstadoDoEdital);

  /* ── As ações do bloco do sorteio (207) ────────────────────────────────────────────────────

     Todas só mexem nos campos da tela, e quem grava continua sendo o envio. Um `change` só, no
     fim, pede a leitura e marca o rascunho como alterado. */
  function campoDoSorteio(prefixo, nome) {
    return document.getElementById(prefixo + "-" + nome);
  }
  function avisarMudanca(campo) {
    campo.dispatchEvent(new Event("change", { bubbles: true }));
  }

  /* Com um Evento escolhido e nada digitado, o campo da data é um segundo lugar para a mesma
     resposta (FR-11146). Com data digitada ele fica: é ela que vale. */
  function mostrarODigitado() {
    [].forEach.call(formulario.querySelectorAll('[name$="-occurrenceEvent"]'), function (lista) {
      var campo = document.getElementById(lista.id.replace(/Event$/, "At"));
      if (campo) campo.hidden = !!lista.value && !campo.value;
    });
  }

  /* **A resposta da Caixa vale para os campos de quando foi pedida** (FR-11156). Mudou um deles,
     ela sai, e o pedido que ainda não voltou é abandonado: chegaria falando do número anterior. */
  function esquecerAConferencia(prefixo) {
    var lugar = document.getElementById("conferencia-" + prefixo);
    if (!lugar) return;
    var botao = formulario.querySelector('[hx-target="#conferencia-' + prefixo + '"]');
    if (botao && window.htmx) window.htmx.trigger(botao, "htmx:abort");
    lugar.textContent = "";
  }
  ["input", "change"].forEach(function (tipo) {
    formulario.addEventListener(tipo, function (evento) {
      var achado = /^(.+-draw)-(source|occurrence|occurrenceAt|occurrenceEvent)$/.exec(
        evento.target.name || ""
      );
      if (achado) esquecerAConferencia(achado[1]);
    });
  });

  var preenchendo = false;
  function preencher(prefixo, valores) {
    preenchendo = true;
    var ultimo = null;
    Object.keys(valores).forEach(function (nome) {
      var campo = campoDoSorteio(prefixo, nome);
      if (!campo) return;
      campo.value = valores[nome];
      ultimo = campo;
    });
    // As regras usuais trocam a fonte, e o `change` que sai é o do último campo.
    esquecerAConferencia(prefixo);
    if (ultimo) avisarMudanca(ultimo);
    preenchendo = false;
  }

  var usuais = null;
  formulario.addEventListener("click", function (evento) {
    var botao = evento.target.closest("button");
    if (!botao) return;
    var prefixo = botao.dataset.usarADataDoEvento;
    if (prefixo) {
      campoDoSorteio(prefixo, "occurrenceAt").value = "";
      var lista = campoDoSorteio(prefixo, "occurrenceEvent");
      avisarMudanca(lista);
      lista.focus();
      return;
    }
    prefixo = botao.dataset.ficarComADigitada;
    if (prefixo) {
      var escolhido = campoDoSorteio(prefixo, "occurrenceEvent");
      escolhido.value = "";
      avisarMudanca(escolhido);
      campoDoSorteio(prefixo, "occurrenceAt").focus();
      return;
    }
    prefixo = botao.dataset.usarRegrasUsuais;
    if (prefixo) {
      usuais = JSON.parse(botao.dataset.valores);
      // Só o vazio recebe a sugestão: o que alguém já escolheu não se troca por ela (FR-11151).
      var ocupado = Object.keys(usuais).some(function (nome) {
        return valor(campoDoSorteio(prefixo, nome)) !== "";
      });
      if (ocupado) return;
      preencher(prefixo, usuais);
      var aviso = document.getElementById("usuais-aplicadas-" + prefixo);
      aviso.hidden = false;
      aviso.focus();
      return;
    }
    prefixo = botao.dataset.desfazerUsuais;
    if (prefixo && usuais) {
      var vazios = {};
      Object.keys(usuais).forEach(function (nome) {
        vazios[nome] = "";
      });
      preencher(prefixo, vazios);
      document.getElementById("usuais-aplicadas-" + prefixo).hidden = true;
      document.querySelector("#ajustar-" + prefixo + ">summary").focus();
    }
  });
  /* Quem ajusta uma regra a tornou sua: "Desfazer" apagaria a escolha dela junto. */
  formulario.addEventListener("input", function (evento) {
    if (preenchendo || !evento.target.closest(".ajustar-regras")) return;
    var aviso = document.getElementById("usuais-aplicadas-edital-draw");
    if (aviso) aviso.hidden = true;
  });
  formulario.addEventListener("change", function (evento) {
    if (/-occurrenceEvent$/.test(evento.target.name || "")) mostrarODigitado();
  });
  formulario.addEventListener("htmx:afterSettle", mostrarODigitado);
  mostrarODigitado();

  /* Escolher "por sorteio" abre o sorteio do Edital, que é onde se declara (207, FR-11131). */
  formulario.addEventListener("change", function (evento) {
    if (!/-orderProduction$/.test(evento.target.name || "")) return;
    var bloco = document.getElementById("sorteio-do-edital");
    if (bloco && evento.target.value === "POR_SORTEIO") bloco.open = true;
  });

  /* **O método comum mora fora dos cartões, e a linha o lê.** A forma da ordem de um marco de
     sorteio diz se ele usa o método comum; declarar ou apagar o comum no bloco do alto muda essa
     frase em todas as linhas, e a vista só escuta o que acontece dentro da lista (FR-963; achado do
     code review do PR 230). */
  function aoMudarOMetodoComum(evento) {
    if (/^edital-draw-/.test(evento.target.name || "")) montada.atualizarTodas();
  }
  formulario.addEventListener("input", aoMudarOMetodoComum);
  formulario.addEventListener("change", aoMudarOMetodoComum);
})();
