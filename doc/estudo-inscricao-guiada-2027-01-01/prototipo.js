/* Protótipo do estudo de 01/01/2027. As respostas vivem só na variável `estado` desta página. */
(function () {
  "use strict";
  var R = window.REGRAS, C = R.CONDICOES;
  var LIMITE = 1621; /* valor do Edital 46/2026; no produto viria do edital */
  var PESSOAS = {
    nenhuma: { nome: "Nenhuma: eu respondo", r: {} },
    marina: { nome: "Marina: escola pública, renda até 1 salário, parda", r: { escola: "sim", renda: "sim", pcd: "nao", ppi: "sim", quilombola: "nao" } },
    davi: { nome: "Davi: escola pública, pessoa com deficiência e preto", r: { escola: "sim", renda: "nao", pcd: "sim", ppi: "sim", quilombola: "nao" } },
    lucia: { nome: "Lúcia: não sabe a renda da família", r: { escola: "sim", renda: "naosei", pcd: "nao", ppi: "nao", quilombola: "nao" } },
    renato: { nome: "Renato: estudou com bolsa em escola particular", r: { escola: "nao", renda: "sim", pcd: "nao", ppi: "sim", quilombola: "nao" } }
  };
  var estado = { tela: "atual", edital: "pos", pessoa: "nenhuma", escolha: null, fase: "escolher", passo: 0, r: {}, recusa: "" };
  var alvo = document.getElementById("tela");

  function e(t) { return String(t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function ed() { return R.EDITAIS[estado.edital]; }
  function cap(t) { return t.charAt(0).toUpperCase() + t.slice(1); }
  function lista(partes) { return partes.length < 2 ? partes.join("") : partes.slice(0, -1).join(", ") + " e " + partes[partes.length - 1]; }
  function achar(id) { return ed().modalidades.filter(function (m) { return m.id === id; })[0]; }
  function vagas(n) { return n === 1 ? "1 vaga" : n + " vagas"; }
  function documentos(m) { return m ? m.condicoes.map(function (c) { return C[c].documento; }) : []; }
  function nomeDaEscolha() {
    if (estado.escolha === "ampla") return "Ampla concorrência";
    var m = achar(estado.escolha);
    return m ? (estado.tela === "atual" ? nomeDeHoje(m) : m.nome + " (" + m.sigla + ")") : "";
  }
  /* Hoje a tela mostra só a denominação que o gestor digitou, sem explicação. */
  function nomeDeHoje(m) { return estado.edital === "tecnico" ? "Ação Afirmativa – " + m.sigla : m.nome; }

  function cabeca(titulo) {
    return "<h1>" + titulo + "</h1><p class=sub>" + e(ed().titulo) + " · Edital " + ed().numero + "<br><strong>" + e(ed().perfil) + "</strong></p>";
  }

  function painelDeDocumentos() {
    var m = achar(estado.escolha), pede = ["Documento de identidade", estado.edital === "pos" ? "Diploma de graduação" : "Histórico escolar do ensino médio"].concat(documentos(m));
    return "<section class=painel><h2>Documentos</h2><p class=ajuda>" +
      (estado.escolha ? "O que você vai enviar nesta inscrição:" : "A lista se completa quando você escolher como concorrer.") +
      "</p><ul class=documentos>" + pede.map(function (d) { return "<li>" + e(d) + "</li>"; }).join("") + "</ul></section>";
  }

  function avancar() {
    return (estado.recusa ? "<p class=recusa role=alert>" + estado.recusa + "</p>" : "") +
      "<div class=acoes><button class=principal data-faz=revisar>Revisar inscrição</button></div>";
  }

  function telaAtual() {
    var E = ed();
    if (!E.modalidades.length) return semReserva();
    var livre = !E.ampla.declarada;
    return "<section class=painel><h2>Concorrência</h2><p class=ajuda>Escolha como você concorre nesta vaga. A escolha decide quais documentos serão pedidos a você.</p>" +
      "<label for=mod>Modalidade" + (livre ? "" : " <span class=obrigatorio>*</span>") + "</label><select class=campo id=mod>" +
      (livre ? "" : "<option value=''>Selecione a modalidade</option>") + "<option value=ampla" + (estado.escolha === "ampla" ? " selected" : "") + ">Ampla concorrência</option>" +
      E.modalidades.map(function (m) { return "<option value=" + m.id + (estado.escolha === m.id ? " selected" : "") + ">" + e(nomeDeHoje(m)) + "</option>"; }).join("") +
      "</select></section>" + painelDeDocumentos();
  }

  function semReserva() {
    return "<p class=nota>Este edital não tem reserva de vagas. Por isso a tela não pergunta nada sobre o assunto.</p>" + painelDeDocumentos();
  }

  /* Com oito reservas, o que é comum a todas (escola) e ao grupo (renda) é dito uma vez, e o cartão fica com a diferença. */
  var CURTOS = { ppi: "Pessoas pretas, pardas e indígenas", quilombola: "Pessoas quilombolas", pcd: "Pessoas com deficiência" };
  function cartao(m) {
    if (estado.edital === "tecnico") {
      var c = m.condicoes[m.condicoes.length - 1];
      return "<label class=opcao><input type=radio name=conc value=" + m.id + (estado.escolha === m.id ? " checked" : "") + "><span class=texto><strong>" +
        (CURTOS[c] || "Sem outra condição") + "</strong> <span class=sigla>" + m.sigla + " no edital · " + vagas(m.vagas) + "</span></span></label>";
    }
    return "<label class=opcao><input type=radio name=conc value=" + m.id + (estado.escolha === m.id ? " checked" : "") + "><span class=texto><strong>" +
      e(m.nome) + "</strong> <span class=sigla>" + m.sigla + " no edital</span><span class=detalhe>" +
      "É preciso " + e(lista(m.condicoes.map(function (c) { return C[c].pede; }))) + ". " + vagas(m.vagas) + ".</span></span></label>";
  }

  function notaDaAmpla() {
    return "<p class=nota><strong>Quem escolhe uma vaga reservada também concorre às vagas da ampla concorrência.</strong> Está no " + ed().ampla.item + " do edital.</p>";
  }

  function escolhas(comAjuda) {
    var E = ed(), grupos = estado.edital === "tecnico" ?
      [["Com renda de até 1 salário mínimo por pessoa", 0, 4], ["Com qualquer renda", 4, 8]] : [["", 0, E.modalidades.length]];
    return "<section class=painel><h2 id=h-conc tabindex=-1>Como você quer concorrer?</h2>" + notaDaAmpla() +
      (comAjuda ? "<p>Já sabe? Escolha abaixo. Não sabe qual serve para você?</p><p><button class=secundaria data-faz=comecar>Responder " + E.perguntas.length + " perguntas e ver as opções</button></p>" : "") +
      "<fieldset><legend>Escolha uma opção <span class=obrigatorio>*</span></legend>" +
      (estado.edital === "tecnico" ? "<p class=ajuda>Todas as vagas reservadas pedem que você tenha feito todo o ensino fundamental em escola pública. Escola particular não conta, mesmo com bolsa.</p>" : "") +
      grupos.map(function (g) { return (g[0] ? "<h3>" + g[0] + "</h3>" : "") + E.modalidades.slice(g[1], g[2]).map(cartao).join(""); }).join("") +
      (estado.edital === "tecnico" ? "<h3>Sem reserva</h3>" : "") +
      "<label class=opcao><input type=radio name=conc value=ampla" + (estado.escolha === "ampla" ? " checked" : "") + "><span class=texto><strong>Ampla concorrência</strong><span class=detalhe>Para quem não atende às condições acima ou prefere não usar a reserva. Nenhum documento a mais. " + vagas(E.ampla.vagas) + ".</span></span></label></fieldset>" +
      "<details><summary>O que acontece depois, se eu escolher uma vaga reservada?</summary><p>Você envia os documentos dessa reserva. A comissão confere. Pessoas pretas e pardas podem ser chamadas para uma entrevista de verificação, e <strong>faltar a ela pode tirar você da reserva ou da seleção</strong>, conforme o edital.</p></details></section>";
  }

  var PERGUNTAS = {
    escola: { texto: "Você fez todo o ensino fundamental, do 1º ao 9º ano, em escola pública?", ajuda: "Escola particular não conta, mesmo com bolsa. EJA e certificação em escola pública contam.", porque: "Todas as reservas deste edital exigem isso (item 2)." },
    renda: { texto: "A renda da sua família é de até R$ 1.621,00 por pessoa?", ajuda: "Some o que todos da casa recebem por mês, sem descontos, e divida pelo número de pessoas da casa.", porque: "Quatro das oito reservas têm limite de renda. As outras quatro não têm (item 2.1)." },
    pcd: { texto: "Você é pessoa com deficiência?", ajuda: "Inclui autismo e visão monocular. Será pedido um laudo médico.", porque: "O edital reserva vagas para pessoas com deficiência." },
    cor: { texto: "Como você se declara?", ajuda: "Marque tudo o que vale para você.", porque: "O edital reserva vagas por cor, etnia ou pertencimento. A declaração é sua." }
  };

  function opcaoDe(tipo, nome, valor, rotulo, marcado) {
    return "<label class=opcao><input type=" + tipo + " name=" + nome + " value=" + valor + (marcado ? " checked" : "") + "><span class=texto>" + rotulo + "</span></label>";
  }

  function telaPergunta() {
    var E = ed(), q = E.perguntas[estado.passo], P = PERGUNTAS[q], r = estado.r, corpo;
    if (q === "cor") {
      var temQ = E.modalidades.some(function (m) { return m.condicoes.indexOf("quilombola") >= 0; });
      corpo = opcaoDe("checkbox", "cor", "ppi", "Pessoa preta, parda ou indígena", r.ppi === "sim") +
        (temQ ? opcaoDe("checkbox", "cor", "quilombola", "Pessoa quilombola", r.quilombola === "sim") : "") +
        opcaoDe("checkbox", "cor", "nenhuma", "Nenhuma dessas", r.ppi === "nao" && (!temQ || r.quilombola === "nao")) +
        opcaoDe("checkbox", "cor", "naosei", "Não sei ou prefiro não responder", r.ppi === "naosei");
    } else {
      corpo = opcaoDe("radio", "resp", "sim", "Sim", r[q] === "sim") + opcaoDe("radio", "resp", "nao", "Não", r[q] === "nao") +
        opcaoDe("radio", "resp", "naosei", q === "pcd" ? "Não sei ou prefiro não responder" : "Não sei", r[q] === "naosei");
    }
    return "<section class=painel><p class=passo>Pergunta " + (estado.passo + 1) + " de " + E.perguntas.length + "</p><fieldset><legend><h2 id=h-perg tabindex=-1>" + P.texto + "</h2></legend><p class=ajuda>" + P.ajuda + "</p>" + corpo + "</fieldset>" +
      (q === "renda" ? calculadora() : "") + "<details><summary>Por que esta pergunta?</summary><p>" + P.porque + "</p></details>" +
      (estado.recusa ? "<p class=recusa role=alert>" + estado.recusa + "</p>" : "") +
      "<div class=acoes><button class=principal data-faz=proxima>Continuar</button><button class=secundaria data-faz=voltar>Voltar</button><button class=link data-faz=pular>Pular e escolher direto</button></div>" +
      "<p class=ajuda>Suas respostas ficam só nesta página. Não são enviadas nem guardadas.</p></section>";
  }

  function calculadora() {
    return "<details><summary>Me ajude a calcular</summary><div class=conta><label>Quanto entra por mês na casa, somando todos, sem descontos (R$)<input class=campo id=c-total inputmode=decimal placeholder='3.200,00'></label>" +
      "<label>Quantas pessoas moram na casa, com você<input class=campo id=c-pessoas inputmode=numeric placeholder=4></label><button class=secundaria data-faz=calcular>Calcular</button><p id=c-saida role=status></p></div>" +
      "<p class=ajuda>Use a média dos três meses antes da inscrição. Não entram Bolsa Família, 13º, férias nem auxílio-alimentação. A comissão refaz a conta com os documentos.</p></details>";
  }

  function blocoDeResultado(x, botao) {
    var m = x.modalidade;
    return "<article class=resultado><h4>" + e(m.nome) + " <span class=sigla>" + m.sigla + "</span></h4>" +
      (x.conta.falta.length ? "<p><strong>Falta confirmar:</strong> " + e(lista(x.conta.falta.map(function (c) { return C[c].pede; }))) + ".</p>" : "<p>Você respondeu que atende ao que o edital pede: " + e(lista(m.condicoes.map(function (c) { return C[c].pede; }))) + ".</p>") +
      "<details><summary>Documentos e item do edital</summary><ul>" + documentos(m).map(function (d) { return "<li>" + e(d) + "</li>"; }).join("") + "</ul><p>" + vagas(m.vagas) + ". Regra no " + m.item + ".</p></details>" +
      (botao ? "<button class=secundaria data-escolhe=" + m.id + ">Escolher esta<span style='position:absolute;clip-path:inset(50%)'>: " + e(m.nome) + "</span></button>" : "") + "</article>";
  }

  function telaResultado() {
    var E = ed(), S = R.porSituacao(E, estado.r), rot = { sim: "Sim", nao: "Não", naosei: "Não sei" };
    var h = "<section class=painel><h2 id=h-res tabindex=-1>" + (S.sim.length ? (S.sim.length === 1 ? "Uma reserva pode servir para você" : S.sim.length + " reservas podem servir para você") : S.falta.length ? "Falta confirmar uma informação" : "Pelas suas respostas, nenhuma reserva deste edital serve") + "</h2>" +
      "<p class='nota atencao'>Isto é uma orientação. <strong>Quem confirma o direito é a comissão</strong>, com os seus documentos. A escolha é sua.</p>";
    if (S.sim.length) h += (S.sim.length > 1 ? "<p>Você só pode escolher uma. Elas estão na ordem do edital, e não da melhor para a pior.</p>" : "") + S.sim.map(function (x) { return blocoDeResultado(x, true); }).join("");
    if (S.falta.length) h += "<h3>Podem servir, se você confirmar</h3>" + S.falta.map(function (x) { return blocoDeResultado(x, true); }).join("");
    h += "<h3>Sempre disponível</h3><article class=resultado><h4>Ampla concorrência</h4><p>" + (S.sim.length || S.falta.length ? "Se você escolher uma vaga reservada, já concorre aqui também." : "Não pede documento a mais.") + "</p><button class=secundaria data-escolhe=ampla>Escolher a ampla concorrência</button></article>";
    if (S.nao.length) h += "<details><summary>" + (S.nao.length === 1 ? "Ver a reserva que não combina" : "Ver as " + S.nao.length + " reservas que não combinam") + " com as suas respostas</summary><ul class=documentos>" + S.nao.map(function (x) { return "<li><strong>" + e(x.modalidade.nome) + "</strong> (" + x.modalidade.sigla + "): o edital pede " + e(lista(x.conta.nao.map(function (c) { return C[c].pede; }))) + ".</li>"; }).join("") + "</ul><p>Acha que há engano? Você pode voltar e escolher qualquer uma.</p></details>";
    h += "<details open><summary>Suas respostas</summary><ul class=respostas>" + E.perguntas.slice(0, ultimoPasso() + 1).map(function (q, i) {
      var v = q === "cor" ? cor() : rot[estado.r[q]];
      return "<li><span>" + PERGUNTAS[q].texto + " <strong>" + v + "</strong></span><button class=link data-vai=" + i + ">Mudar<span style='position:absolute;clip-path:inset(50%)'> a resposta " + (i + 1) + "</span></button></li>";
    }).join("") + "</ul></details><div class=acoes><button class=link data-faz=pular>Voltar à lista completa</button></div></section>";
    return h;
  }
  function cor() {
    var t = []; if (estado.r.ppi === "sim") t.push("Pessoa preta, parda ou indígena"); if (estado.r.quilombola === "sim") t.push("Pessoa quilombola");
    return t.length ? lista(t) : estado.r.ppi === "naosei" ? "Não sei ou prefiro não responder" : "Nenhuma dessas";
  }
  /* Sem escola pública, nenhuma reserva do curso técnico serve, e perguntar o resto seria pedir dado à toa. */
  function ultimoPasso() { return estado.edital === "tecnico" && estado.r.escola === "nao" ? 0 : ed().perguntas.length - 1; }

  function telaRevisao() {
    var E = ed(), m = achar(estado.escolha), temReserva = E.modalidades.length > 0;
    var aviso = estado.tela !== "atual" && temReserva ? (estado.escolha === "ampla" ? "<p class=ajuda>Você não vai concorrer às vagas reservadas deste edital.</p>" : "<p class=ajuda>Você concorre a esta reserva e também à ampla concorrência.</p>") : "";
    return cabeca("Revisar e enviar") + "<section class=painel><h2 id=h-rev tabindex=-1>Oportunidade</h2><dl><dt>Perfil</dt><dd>" + e(E.perfil) + "</dd>" +
      (temReserva ? "<dt>Concorrência</dt><dd>" + e(nomeDaEscolha()) + aviso + "</dd>" : "") + "</dl><button class=link data-faz=editar>Editar</button></section>" +
      (m ? "<section class=painel><h2>Documentos desta reserva</h2><ul class=documentos>" + documentos(m).map(function (d) { return "<li>" + e(d) + "</li>"; }).join("") + "</ul></section>" : "") +
      "<p class=ajuda>O protótipo para aqui. O envio continua como é hoje.</p>";
  }

  function desenhar(foco) {
    var h;
    if (estado.fase === "revisao") h = telaRevisao();
    else if (estado.fase === "pergunta") h = cabeca("Sua inscrição") + telaPergunta();
    else if (estado.fase === "resultado") h = cabeca("Sua inscrição") + telaResultado();
    else h = cabeca("Sua inscrição") + (estado.tela === "atual" || !ed().modalidades.length ? telaAtual() : escolhas(estado.tela === "guiada") + painelDeDocumentos()) + avancar();
    alvo.innerHTML = h;
    if (foco) { var t = alvo.querySelector("[tabindex='-1']"); if (t) t.focus({ preventScroll: true }); window.scrollTo(0, alvo.offsetTop - 8); }
    history.replaceState(null, "", "#tela=" + estado.tela + "&edital=" + estado.edital + "&pessoa=" + estado.pessoa);
  }

  function recomecar() {
    estado.fase = "escolher"; estado.passo = 0; estado.recusa = "";
    estado.r = Object.assign({}, PESSOAS[estado.pessoa].r);
    /* A diferença que o estudo discute: hoje, quando o edital só declara as cotas, a ampla já vem marcada. */
    estado.escolha = !ed().modalidades.length || (estado.tela === "atual" && !ed().ampla.declarada) ? "ampla" : null;
  }

  function lerPergunta() {
    var q = ed().perguntas[estado.passo];
    if (q === "cor") {
      var v = [].map.call(alvo.querySelectorAll("[name=cor]:checked"), function (x) { return x.value; });
      if (!v.length) return false;
      ["ppi", "quilombola"].forEach(function (c) { estado.r[c] = v.indexOf(c) >= 0 ? "sim" : v.indexOf("naosei") >= 0 ? "naosei" : "nao"; });
      return true;
    }
    var m = alvo.querySelector("[name=resp]:checked");
    if (!m) return false;
    estado.r[q] = m.value; return true;
  }

  function calcular() {
    var n = parseFloat(document.getElementById("c-total").value.replace(/\./g, "").replace(",", ".")), p = parseInt(document.getElementById("c-pessoas").value, 10);
    var s = document.getElementById("c-saida");
    if (!(n >= 0) || !(p > 0)) { s.textContent = "Preencha os dois campos com números."; return; }
    var v = n / p;
    s.innerHTML = "Dá <strong>" + v.toLocaleString("pt-BR", { style: "currency", currency: "BRL" }) + "</strong> por pessoa, " + (v <= LIMITE ? "dentro do limite" : "acima do limite") + " do edital. Marque a resposta acima.";
  }

  alvo.addEventListener("click", function (ev) {
    var b = ev.target.closest("button"); if (!b) return;
    estado.recusa = "";
    if (b.dataset.escolhe) { estado.escolha = b.dataset.escolhe; estado.fase = "escolher"; return desenhar(true); }
    if (b.dataset.vai) { estado.passo = +b.dataset.vai; estado.fase = "pergunta"; return desenhar(true); }
    switch (b.dataset.faz) {
      case "calcular": return calcular();
      case "comecar": estado.fase = "pergunta"; estado.passo = 0; break;
      case "pular": estado.fase = "escolher"; break;
      case "editar": estado.fase = "escolher"; break;
      case "voltar": if (estado.passo) estado.passo--; else estado.fase = "escolher"; break;
      case "proxima":
        if (!lerPergunta()) { estado.recusa = "Escolha uma resposta. Se não souber, marque “Não sei”."; return desenhar(false); }
        if (estado.passo >= ultimoPasso()) estado.fase = "resultado"; else estado.passo++; break;
      case "revisar":
        if (!estado.escolha) { estado.recusa = "Escolha como você concorre nesta vaga."; return desenhar(false); }
        estado.fase = "revisao"; break;
    }
    desenhar(true);
  });
  alvo.addEventListener("change", function (ev) {
    var x = ev.target;
    if (x.id === "mod") { estado.escolha = x.value || null; desenhar(false); document.getElementById("mod").focus(); }
    if (x.name === "conc") { estado.escolha = x.value; estado.recusa = ""; desenhar(false); alvo.querySelector("[name=conc][value=" + x.value + "]").focus(); }
    if (x.name === "cor" && x.checked) {
      var so = x.value === "nenhuma" || x.value === "naosei";
      [].forEach.call(alvo.querySelectorAll("[name=cor]"), function (o) { if (o !== x && (so || o.value === "nenhuma" || o.value === "naosei")) o.checked = false; });
    }
  });

  var ct = document.getElementById("c-tela"), ce = document.getElementById("c-edital"), cp = document.getElementById("c-pessoa");
  Object.keys(R.EDITAIS).forEach(function (k) { ce.add(new Option(R.EDITAIS[k].rotulo, k)); });
  Object.keys(PESSOAS).forEach(function (k) { cp.add(new Option(PESSOAS[k].nome, k)); });
  new URLSearchParams(location.hash.slice(1)).forEach(function (v, k) {
    if ((k === "tela" && ["atual", "minima", "guiada"].indexOf(v) >= 0) || (k === "edital" && R.EDITAIS[v]) || (k === "pessoa" && PESSOAS[v])) estado[k] = v;
  });
  ct.value = estado.tela; ce.value = estado.edital; cp.value = estado.pessoa;
  [[ct, "tela"], [ce, "edital"], [cp, "pessoa"]].forEach(function (par) {
    par[0].addEventListener("change", function () { estado[par[1]] = par[0].value; recomecar(); desenhar(false); });
  });
  recomecar(); desenhar(false);
})();
