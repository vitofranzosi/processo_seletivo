/* A contagem do que já foi alterado, na tela de Retificação.

   Um Edital publicado rende dezenas de linhas editáveis e vários metros de rolagem, e nada na
   tela distinguia o campo que alguém acabou de mudar dos outros noventa: o resumo "antes e
   depois" só existe depois de um envio. Quem alterava uma data no primeiro cartão e seguia
   rolando não tinha como reencontrá-la, nem como responder "quantas coisas eu mexi?" antes de
   enviar.

   O que se afirma aqui é a **regra**, e não o desenho:

   - o ponto de comparação é o valor que o servidor entregou, e não o que estava no campo há um
     segundo — desfazer a edição desmarca;
   - a justificativa e a vigência descrevem o **ato**, e não o conteúdo do Edital, e não entram
     na conta: contá-las faria a tela anunciar "1 campo alterado" no exato caso que o servidor
     recusa com "nenhum campo foi alterado".

   E a regra da busca por campo (123), que é função pura. O que estes testes NÃO provam: a montagem
   do filtro, a lista e o foco. Exercitá-los pede um DOM de verdade, e quem os prova é a jornada em
   `tests/navegador/test_jornada_da_retificacao.py`. */

const assert = require("node:assert/strict");
const path = require("node:path");
const { test } = require("node:test");

const { Elemento, carregar, montar } = require("./dom.js");

const SCRIPT = path.join(
  __dirname,
  "../../processo_seletivo/interface/static/interface/retificacao.js"
);

/** Um campo como o template o renderiza: dentro de um `p.campo`, dentro de um `fieldset.linha`. */
function campo(nome, valor, { tipo = "text" } = {}) {
  const celula = new Elemento("p");
  celula.classes = ["campo"];
  const controle = new Elemento("input", { name: nome, value: valor, type: tipo });
  controle.defaultValue = valor;
  controle.parentNode = celula;
  celula.filhos.push(controle);
  return { celula, controle };
}

/** Uma linha do conteúdo vigente, com legenda e campos. */
function linhaEditavel(rotulo, campos) {
  const linha = new Elemento("fieldset");
  linha.classes = ["linha"];
  linha.atributos["data-linha"] = "";
  linha.atributos["data-nome"] = rotulo;
  const legenda = new Elemento("legend");
  legenda.textContent = rotulo;
  legenda.parentNode = linha;
  linha.filhos.push(legenda);
  campos.forEach(({ celula, controle }) => {
    celula.parentNode = linha;
    controle.parentNode = celula;
    linha.filhos.push(celula);
  });
  return linha;
}

/** O formulário da tela: as linhas e a barra de ações que recebe a contagem. */
function formularioDaRetificacao(linhas) {
  const form = new Elemento("form");
  const barra = new Elemento("p");
  barra.classes = ["navegacao-etapa", "barra-de-acoes"];
  barra.parentNode = form;

  form.ouvintes = {};
  form.filhos = linhas.concat([barra]);
  form.filhos.forEach((filho) => {
    filho.parentNode = form;
  });

  /* Busca em profundidade, que é o que o script faz sobre o documento real. O shim comum é raso
     de propósito — os outros scripts só olham a própria linha —, e aqui a mesma consulta precisa
     descer do formulário até o `input` dentro do `p.campo` dentro do `fieldset`. */
  const descendentes = (no) =>
    (no.filhos || []).flatMap((filho) => [filho].concat(descendentes(filho)));

  const casa = (no, seletor) => {
    if (seletor === "input, select, textarea") {
      return ["input", "select", "textarea"].includes(no.tagName);
    }
    if (seletor === ".campo") return (no.classes || []).includes("campo");
    if (seletor === ".remover-linha") return (no.classes || []).includes("remover-linha");
    if (seletor === ".barra-de-acoes") return (no.classes || []).includes("barra-de-acoes");
    if (seletor === ".alterada") return (no.classes || []).includes("alterada");
    if (seletor === "fieldset.linha") {
      return no.tagName === "fieldset" && (no.classes || []).includes("linha");
    }
    // Nem seção nem linha acrescentada existem neste formulário mínimo.
    return false;
  };

  form.querySelectorAll = (seletor) => descendentes(form).filter((no) => casa(no, seletor));
  form.querySelector = (seletor) => form.querySelectorAll(seletor)[0] || null;
  form.addEventListener = (tipo, ouvinte) => {
    (form.ouvintes[tipo] = form.ouvintes[tipo] || []).push(ouvinte);
  };
  form.digitar = () => (form.ouvintes.input || []).forEach((ouvinte) => ouvinte({ type: "input" }));

  linhas.forEach((linha) => {
    linha.querySelectorAll = (seletor) => descendentes(linha).filter((no) => casa(no, seletor));
    const legenda = linha.filhos.find((filho) => filho.tagName === "legend");
    legenda.querySelector = (seletor) =>
      (legenda.filhos || []).find((filho) => casa(filho, seletor)) || null;
    legenda.appendChild = (no) => {
      no.parentNode = legenda;
      legenda.filhos.push(no);
      return no;
    };
  });

  return form;
}

/** Prepara o script contra um formulário com um campo de conteúdo e a justificativa do ato. */
function montarTela() {
  const titulo = campo("campo:g1c1", "Edital 51/2026");
  const justificativa = campo("justificativa", "");
  const linha = linhaEditavel("Evento 1 — Inscrições", [titulo]);
  const ato = linhaEditavel("O ato", [justificativa]);
  delete ato.atributos["data-linha"];

  const form = formularioDaRetificacao([linha, ato]);
  const barra = form.querySelector(".barra-de-acoes");
  barra.appendChild = (no) => {
    no.parentNode = barra;
    barra.filhos.push(no);
    return no;
  };
  barra.filhos = [];

  montar({ formulario: form });
  carregar(SCRIPT);
  return { form, linha, titulo, justificativa, contagem: barra.filhos[0] };
}

test("sem tocar em nada, a tela não anuncia alteração nenhuma", () => {
  const { contagem, linha } = montarTela();

  assert.equal(contagem.textContent, "Nenhum campo alterado ainda");
  assert.equal(linha.getAttribute("data-alterado"), null);
});

/** A contagem de uma tela que o servidor entregou com `atributo` no formulário. */
function contagemCom(atributo) {
  const titulo = campo("campo:g1c1", "Edital 51/2026");
  const form = formularioDaRetificacao([linhaEditavel("Evento 1 — Inscrições", [titulo])]);
  form.setAttribute(atributo, "");
  const barra = form.querySelector(".barra-de-acoes");
  barra.filhos = [];
  barra.appendChild = (no) => {
    no.parentNode = barra;
    barra.filhos.push(no);
    return no;
  };

  montar({ formulario: form });
  carregar(SCRIPT);

  return barra.filhos[0].textContent;
}

test("a contagem diz desde quando conta, e não que nada mudou", () => {
  assert.equal(
    contagemCom("data-conferido"),
    "Nenhuma alteração nova desde a última conferência"
  );
  // A edição abre com o que o ato já contém: "nenhum campo alterado" o desmentiria (123).
  assert.equal(contagemCom("data-edicao"), "Nenhuma alteração nova nesta edição");
});

test("o campo alterado marca a si e à linha em que ele está", () => {
  const { form, linha, titulo, contagem } = montarTela();

  titulo.controle.value = "Edital 51/2026 — retificado";
  form.digitar();

  assert.match(contagem.innerHTML, /1<\/strong> campo alterado/);
  assert.equal(linha.getAttribute("data-alterado"), "");
  assert.equal(titulo.celula.getAttribute("data-alterado"), "");
  // Cor não informa sozinha: a legenda diz em palavras o que a borda diz em verde (WCAG 1.4.1).
  assert.ok(linha.filhos[0].querySelector(".alterada"), "a legenda precisa dizer que mudou");
});

test("desfazer a edição desmarca — a comparação é com o que o servidor entregou", () => {
  const { form, linha, titulo, contagem } = montarTela();

  titulo.controle.value = "outra coisa";
  form.digitar();
  titulo.controle.value = titulo.controle.defaultValue;
  form.digitar();

  assert.equal(contagem.textContent, "Nenhum campo alterado ainda");
  assert.equal(linha.getAttribute("data-alterado"), null);
  assert.equal(linha.filhos[0].querySelector(".alterada"), null);
});

test("a justificativa do ato não conta como conteúdo alterado do Edital", () => {
  const { form, justificativa, contagem } = montarTela();

  justificativa.controle.value = "Correção da data de inscrição";
  form.digitar();

  /* O servidor recusa o envio que só traz justificativa com "nenhum campo foi alterado". Contar
     a justificativa faria a tela anunciar "1 campo alterado" e prometer o que a recusa desmente. */
  assert.equal(contagem.textContent, "Nenhum campo alterado ainda");
});

/* ── A busca por campo (123, FR-3917) ─────────────────────────────────────────────────────── */

const { buscar } = require(SCRIPT);

const PERFIL = {
  contexto: "Perfis de Vaga Perfil DOC-INFO",
  campos: [
    { rotulo: "Vagas imediatas", valor: "" },
    { rotulo: "Remuneração", valor: "R$ 4.000,00" },
    { rotulo: "Localidade", valor: "Vitória" },
  ],
};
const LINHA_DO_QUADRO = {
  contexto: "Perfis de Vaga Linha do quadro de vagas PPP — DOC-INFO",
  campos: [
    { rotulo: "Lista de concorrência", valor: "PPP" },
    { rotulo: "Vagas imediatas", valor: "" },
  ],
};
const EVENTO = {
  contexto: "Cronograma Evento Inscrições",
  campos: [{ rotulo: "Término", valor: "" }],
};
const TELA = [PERFIL, LINHA_DO_QUADRO, EVENTO];

const rotulos = (termo) =>
  buscar(termo, TELA).map(({ cartao, campo }) => [TELA.indexOf(cartao), campo && campo.rotulo]);

test("a busca acha o campo pelo rótulo, sem distinguir caixa nem acento", () => {
  assert.deepEqual(rotulos("REMUNERACAO"), [[0, "Remuneração"]]);
});

test("o campo que só está num cartão de nome parecido não entra", () => {
  // «vagas» está no nome da linha do quadro: a «Lista de concorrência» dela não é resposta.
  assert.deepEqual(rotulos("vagas"), [[0, "Vagas imediatas"], [1, "Vagas imediatas"]]);
});

test("a busca acha pelo valor que o campo oferece", () => {
  assert.deepEqual(rotulos("vitoria"), [[0, "Localidade"]]);
});

test("várias palavras se repartem entre o campo e o lugar dele", () => {
  assert.deepEqual(rotulos("término inscrições"), [[2, "Término"]]);
  assert.deepEqual(rotulos("inscrições vagas"), []);
});

test("o termo que só está no nome do cartão dá o cartão, uma vez", () => {
  assert.deepEqual(rotulos("doc-info"), [[0, null], [1, null]]);
});
