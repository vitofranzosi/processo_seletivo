/* O cartão da Etapa de modelo, ao vivo (199, FR-10113, FR-10114, R-005).

   **A confirmação acompanha a configuração.** Cada decisão crítica tem um contexto — o que, mudado,
   faz dela outra decisão (FR-10142). Quando a pessoa muda a forma, o alcance, as Modalidades ou o
   caráter, a decisão cujo contexto mudou é desmarcada e o oculto `-contexto-<campo>` esvaziado: ela
   volta a pedir resposta, em vez de herdar a de outro contexto. A resposta seguinte grava no oculto
   o contexto atual. **Quem decide de fato é o servidor** (`confirmadas_na_gravacao`): este script só
   faz a tela dizer agora o que a gravação diria depois — sem ele, a opção que ficou marcada de outro
   contexto chega com o oculto antigo e não confirma.

   As regras do contexto são as do domínio (`editais/domain/modelos_de_etapa.py`), repetidas aqui só
   no que a tela precisa; o teste de `tests/javascript/modelos-de-etapa.test.js` as prende às do
   servidor pelos mesmos exemplos.

   O resto é a tela acompanhando a pessoa: o aviso tira o item resolvido e mostra o que apareceu; o
   campo sugerido que ela editou perde a marca de sugestão; e trocar de modelo depois de digitar pede
   um segundo clique — e não um `confirm()`, que o painel do aplicativo suprime. */
(function () {
  var CRITICAS = ["eliminatory", "unfavorableOutcomeEffect", "absenceEffect"];
  var RESPOSTA = {
    eliminatory: "-eliminaResposta",
    unfavorableOutcomeEffect: "-efeitoDesfavoravel",
    absenceEffect: "-efeitoDaAusencia",
  };

  /* O estado da configuração, em dados: `{forma, restrita, codigos, eliminatoria}`. */
  function visiveis(estado) {
    var resultado = [];
    if (estado.forma === "PONTUADA") resultado.push("eliminatory");
    if (estado.restrita && estado.eliminatoria) {
      resultado.push("unfavorableOutcomeEffect", "absenceEffect");
    }
    return resultado;
  }

  function contexto(estado, campo) {
    if (campo === "eliminatory") return estado.forma;
    return estado.forma + "|R:" + estado.codigos.slice().sort().join(",");
  }

  /* O que fazer com cada decisão quando a configuração muda: `true` para desmarcar. */
  function renovar(estado, ocultos) {
    var mostrados = visiveis(estado);
    var resultado = {};
    CRITICAS.forEach(function (campo) {
      var oculto = ocultos[campo] || "";
      resultado[campo] =
        oculto !== "" && (mostrados.indexOf(campo) < 0 || oculto !== contexto(estado, campo));
    });
    return resultado;
  }

  /* As decisões pendentes: visíveis e sem resposta, ou "Sim" sem nota mínima. */
  function pendentes(estado, respondidas, notaMinima) {
    return visiveis(estado).filter(function (campo) {
      if (respondidas.indexOf(campo) < 0) return true;
      return campo === "eliminatory" && estado.eliminatoria && !notaMinima;
    });
  }

  /* O que a Etapa restrita não pode ter: classificar e ter peso decidem por todas as listas. */
  function conflitos(estado, classificatoria, peso) {
    if (!estado.restrita) return [];
    var resultado = [];
    if (classificatoria) resultado.push("classificatory");
    if (peso) resultado.push("weight");
    return resultado;
  }

  var regras = {
    visiveis: visiveis,
    contexto: contexto,
    renovar: renovar,
    pendentes: pendentes,
    conflitos: conflitos,
  };
  if (typeof module === "object" && module.exports) module.exports = regras;
  if (typeof document === "undefined") return;

  function campoDe(cartao, sufixo) {
    return [].slice.call(cartao.querySelectorAll('[name$="' + sufixo + '"]'));
  }

  function marcado(cartao, sufixo) {
    var achado = campoDe(cartao, sufixo).filter(function (campo) {
      return campo.checked;
    })[0];
    return achado ? achado.value : null;
  }

  function lerEstado(cartao) {
    var forma = marcado(cartao, "-forma") || "PONTUADA";
    var codigos = campoDe(cartao, "-modalityCodes")
      .filter(function (campo) {
        return campo.checked;
      })
      .map(function (campo) {
        return campo.value;
      });
    var decisoria = campoDe(cartao, "-eliminatoryDecisoria")[0];
    return {
      forma: forma,
      restrita: marcado(cartao, "-alcance") === "RESTRITA",
      codigos: codigos,
      eliminatoria:
        forma === "PONTUADA"
          ? marcado(cartao, "-eliminaResposta") === "SIM"
          : Boolean(decisoria && decisoria.checked),
    };
  }

  function oculto(cartao, campo) {
    return cartao.querySelector('[name$="-contexto-' + campo + '"]');
  }

  function respondidas(cartao) {
    return CRITICAS.filter(function (campo) {
      return marcado(cartao, RESPOSTA[campo]) !== null;
    });
  }

  function mostrar(elemento, visivel) {
    if (elemento) elemento.hidden = !visivel;
  }

  function atualizarAviso(cartao, estado) {
    var aviso = cartao.querySelector("[data-aviso-do-modelo]");
    if (!aviso) return;
    var nota = cartao.querySelector('[name$="-minimumScore"]');
    var falta = pendentes(estado, respondidas(cartao), nota && nota.value);
    var evento = cartao.querySelector('select[name$="-scheduleEventId"]');
    var publica = cartao.querySelector('select[name$="-publicaResultadoProprio"]');
    var papeis = [].slice.call(cartao.querySelectorAll('select[name$="-evento"]'));
    var completar = {
      scheduleEventId: Boolean(evento && !evento.value),
      modalityCodes: estado.restrita && estado.codigos.length === 0,
      ownResultPeriods:
        Boolean(publica && publica.value === "1") &&
        estado.restrita &&
        estado.forma === "DECISORIA" &&
        papeis.some(function (seletor) {
          return !seletor.value;
        }),
    };
    CRITICAS.forEach(function (campo) {
      mostrar(aviso.querySelector('[data-item="' + campo + '"]'), falta.indexOf(campo) >= 0);
    });
    Object.keys(completar).forEach(function (campo) {
      mostrar(aviso.querySelector('[data-item="' + campo + '"]'), completar[campo]);
    });
    // Respondido "Sim", o que falta é a nota mínima, e o caminho leva a ela (oportunidade 5).
    var irAEliminacao = aviso.querySelector("[data-ir-a-eliminacao]");
    if (irAEliminacao) {
      irAEliminacao.setAttribute(
        "href",
        estado.forma === "PONTUADA" && estado.eliminatoria
          ? irAEliminacao.dataset.irANota
          : irAEliminacao.dataset.irAEliminacao
      );
    }
    // A restrita não classifica nem tem peso (oportunidade 3).
    var classifica = cartao.querySelector('[name$="-classificatory"]');
    var peso = cartao.querySelector('[name$="-weight"]');
    var ajustar = conflitos(estado, Boolean(classifica && classifica.checked), peso && peso.value);
    ["classificatory", "weight"].forEach(function (campo) {
      mostrar(aviso.querySelector('[data-item="' + campo + '"]'), ajustar.indexOf(campo) >= 0);
      if (estado.restrita) tirarSugestao(campo === "weight" ? peso : classifica);
    });
    var algum = false;
    [].forEach.call(aviso.querySelectorAll("[data-grupo]"), function (grupo) {
      var itens = [].slice.call(grupo.querySelectorAll("[data-item]")).some(function (item) {
        return !item.hidden;
      });
      mostrar(grupo, itens);
      algum = algum || itens;
    });
    mostrar(aviso, algum || Boolean(aviso.querySelector("[data-trocar-modelo]")));
    marcarConfirmacoes(cartao, falta);
    marcarCompletar(cartao, completar);
  }

  /* A marca "a completar" sai do campo que a pessoa completou. */
  function marcarCompletar(cartao, completar) {
    var caixas = {
      scheduleEventId: cartao.querySelector(".evento-da-etapa"),
      modalityCodes: (function () {
        var radio = cartao.querySelector('[name$="-alcance"]');
        return radio && radio.closest("fieldset.opcoes");
      })(),
      ownResultPeriods: cartao.querySelector("fieldset.papeis-da-publicacao"),
    };
    Object.keys(caixas).forEach(function (campo) {
      var caixa = caixas[campo];
      if (!caixa || completar[campo] || !caixa.classList.contains("a-completar-do-modelo")) return;
      caixa.classList.remove("a-completar-do-modelo");
      var marca = caixa.querySelector(".marca-do-modelo");
      if (marca) marca.remove();
    });
  }

  function tirarSugestao(campo) {
    var caixa = campo && campo.closest(".sugerido-pelo-modelo");
    if (!caixa) return;
    caixa.classList.remove("sugerido-pelo-modelo");
    var marca = caixa.querySelector(".marca-do-modelo");
    if (marca) marca.remove();
  }

  /* A marca "a confirmar" acompanha o aviso: some quando a decisão foi respondida. */
  function marcarConfirmacoes(cartao, falta) {
    CRITICAS.forEach(function (campo) {
      var resposta = cartao.querySelector('[name$="' + RESPOSTA[campo] + '"]');
      var caixa = resposta && resposta.closest("fieldset.opcoes, .pergunta-elimina");
      if (!caixa) return;
      var pendente = falta.indexOf(campo) >= 0;
      caixa.classList.toggle("a-confirmar-do-modelo", pendente);
      var marca = caixa.querySelector(".marca-do-modelo");
      if (pendente && !marca) {
        marca = document.createElement("span");
        marca.className = "marca-do-modelo";
        marca.textContent = "a confirmar";
        var titulo = caixa.querySelector("legend, .pergunta");
        if (titulo) titulo.appendChild(marca);
      } else if (!pendente && marca) {
        marca.remove();
      }
    });
  }

  function aoMudar(evento) {
    var alvo = evento.target;
    var cartao = alvo && alvo.closest && alvo.closest("fieldset.etapa[data-modelo]");
    if (!cartao) return;
    cartao.dataset.alterado = "1";
    var nome = alvo.name || "";
    // A sugestão editada deixa de ser sugestão (FR-10110).
    var sugerido = alvo.closest(".sugerido-pelo-modelo");
    // O campo que mora dentro do grupo sugerido (a nota mínima, dentro de "Como esta Etapa é
    // concluída") não é o grupo: editá-lo não tira a sugestão da forma.
    var dependente = alvo.closest(".dependentes");
    if (sugerido && dependente && sugerido.contains(dependente)) sugerido = null;
    if (sugerido) {
      sugerido.classList.remove("sugerido-pelo-modelo");
      var marca = sugerido.querySelector(".marca-do-modelo");
      if (marca) marca.remove();
    }
    var estado = lerEstado(cartao);
    var desmarcar = renovar(
      estado,
      CRITICAS.reduce(function (ocultos, campo) {
        var campoOculto = oculto(cartao, campo);
        ocultos[campo] = campoOculto ? campoOculto.value : "";
        return ocultos;
      }, {})
    );
    CRITICAS.forEach(function (campo) {
      var respondendo = nome.slice(-RESPOSTA[campo].length) === RESPOSTA[campo];
      var campoOculto = oculto(cartao, campo);
      if (respondendo) {
        if (campoOculto) campoOculto.value = contexto(estado, campo);
        return;
      }
      if (!desmarcar[campo]) return;
      campoDe(cartao, RESPOSTA[campo]).forEach(function (opcao) {
        opcao.checked = false;
      });
      if (campoOculto) campoOculto.value = "";
    });
    atualizarAviso(cartao, estado);
  }

  document.addEventListener("change", aoMudar);
  document.addEventListener("input", function (evento) {
    if (evento.target && evento.target.type !== "radio" && evento.target.type !== "checkbox") {
      aoMudar(evento);
    }
  });

  // "Ir ao campo" leva o foco, e não só a rolagem (UX-1801).
  document.addEventListener("click", function (evento) {
    var link = evento.target && evento.target.closest && evento.target.closest(".ir-ao-campo");
    if (link) {
      var destino = document.getElementById((link.getAttribute("href") || "").slice(1));
      if (destino) {
        evento.preventDefault();
        destino.scrollIntoView({ block: "center" });
        destino.focus();
      }
      return;
    }
    var opcao = evento.target && evento.target.closest && evento.target.closest(".opcao-do-modelo");
    if (opcao) {
      var painel = opcao.closest("[data-acrescentar-etapa]");
      if (painel) painel.open = false;
    }
  });

  // Trocar de modelo depois de digitar pede o segundo clique (contrato §2).
  document.addEventListener("htmx:confirm", function (evento) {
    var botao = evento.target;
    if (!botao || !botao.matches || !botao.matches("[data-trocar-modelo]")) return;
    var cartao = botao.closest("fieldset.etapa");
    if (!cartao || !cartao.dataset.alterado || botao.dataset.armado) return;
    evento.preventDefault();
    [].forEach.call(cartao.querySelectorAll("[data-trocar-modelo]"), function (outro) {
      delete outro.dataset.armado;
    });
    botao.dataset.armado = "1";
    mostrar(cartao.querySelector("[data-aviso-da-troca]"), true);
  });
})();
