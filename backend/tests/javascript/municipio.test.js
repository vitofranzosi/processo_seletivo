/* O seletor de município conforme o estado, executado de verdade (205, FR-10915, R-006).

   O que se prende é o efeito: quando a lista é pedida, o que o seletor oferece, o que some e o que
   passa a ser obrigatório. E a falha — sem a lista, o campo de texto continua valendo. */

const assert = require("node:assert/strict");
const path = require("node:path");
const { test } = require("node:test");

const { Elemento, carregar, montar } = require("./dom.js");

const SCRIPT = path.join(__dirname, "../../processo_seletivo/portal/static/portal/municipio.js");

const LISTA = {
  estados: [
    { uf: "ES", nome: "Espírito Santo", municipios: [["3205002", "Serra"], ["3205309", "Vitória"]] },
    { uf: "MG", nome: "Minas Gerais", municipios: [["3106200", "Belo Horizonte"]] },
  ],
};

function tela({ estado = "", municipio = "", falhas = 0 } = {}) {
  const porId = {
    "residencia-estado": new Elemento("select"),
    "residencia-municipio": new Elemento("input", { "data-municipios": "/static/municipios.json" }),
    "campo-do-municipio": new Elemento("p"),
  };
  porId["residencia-estado"].value = estado;
  porId["residencia-municipio"].value = municipio;
  const pedidos = [];
  let restantes = falhas;
  globalThis.fetch = function (rota) {
    pedidos.push(rota);
    if (restantes > 0) {
      restantes -= 1;
      return Promise.reject(new Error("rede fora"));
    }
    return Promise.resolve({ json: () => Promise.resolve(LISTA) });
  };
  montar({ formulario: new Elemento("form"), porId });
  /* Trocar um campo pelo outro é o que este script faz, e o shim não sabe fazer. */
  let campo = porId["residencia-municipio"];
  const preparar = (elemento) => {
    elemento.replaceWith = (outro) => {
      campo = outro;
    };
    elemento.replaceChildren = (...nos) => {
      elemento.filhos = nos;
    };
    return elemento;
  };
  preparar(campo);
  globalThis.document.createElement = (tag) => preparar(new Elemento(tag));
  const janela = new Elemento("window");
  globalThis.window = janela;
  carregar(SCRIPT);
  return {
    estado: porId["residencia-estado"],
    bloco: porId["campo-do-municipio"],
    janela,
    campo: () => campo,
    opcoes: () => campo.filhos.map((opcao) => opcao.textContent),
    pedidos,
  };
}

const assentar = () => new Promise((resolver) => setImmediate(resolver));

async function escolher(t, sigla) {
  t.estado.value = sigla;
  t.estado.disparar("change");
  await assentar();
}

const DO_ES = ["Selecione o município", "Serra", "Vitória"];

test("sem estado, o seletor fica fechado, diz por quê e nada é baixado", async () => {
  const t = tela();
  await assentar();
  assert.equal(t.campo().tagName, "select");
  assert.equal(t.campo().disabled, true);
  assert.equal(t.campo().required, false);
  assert.deepEqual(t.opcoes(), ["Escolha o estado primeiro"]);
  assert.equal(t.pedidos.length, 0);
});

test("o seletor segue o estado, e a lista vem uma vez só", async () => {
  const t = tela();
  t.estado.value = "ES";
  t.estado.disparar("change");
  assert.deepEqual(t.opcoes(), ["Carregando os municípios…"]);
  assert.equal(t.campo().disabled, true);
  await assentar();
  assert.deepEqual(t.opcoes(), DO_ES);
  assert.equal(t.campo().disabled, false);
  assert.equal(t.campo().required, true);
  t.campo().value = "Serra";
  await escolher(t, "MG");
  assert.deepEqual(t.opcoes(), ["Selecione o município", "Belo Horizonte"]);
  assert.equal(t.campo().value, "", "o município de outro estado não vale neste");
  assert.deepEqual(t.pedidos, ["/static/municipios.json"], "o estado não viaja no endereço");
});

test("trocar de estado com a lista a caminho mostra só o último", async () => {
  const t = tela();
  t.estado.value = "MG";
  t.estado.disparar("change");
  await escolher(t, "ES");
  assert.deepEqual(t.opcoes(), DO_ES);
});

test("a página já respondida abre com o município escolhido, com ou sem acento", async () => {
  const t = tela({ estado: "ES", municipio: "vitoria" });
  assert.equal(t.campo().tagName, "input", "o texto vale até a lista chegar");
  await assentar();
  assert.equal(t.campo().tagName, "select");
  assert.equal(t.campo().value, "Vitória");
});

test("o que foi digitado e não está na lista não se perde, até a troca de estado", async () => {
  const t = tela({ estado: "ES", municipio: "Vila Vela" });
  await assentar();
  assert.equal(t.campo().tagName, "input");
  assert.equal(t.campo().value, "Vila Vela");
  await escolher(t, "MG");
  assert.equal(t.campo().tagName, "select");
});

for (const opcao of ["EXTERIOR", "NAO_INFORMADA"]) {
  test(`${opcao} esconde o município e não o exige`, async () => {
    const t = tela({ estado: "ES", municipio: "Serra" });
    await assentar();
    assert.equal(t.campo().required, true);
    await escolher(t, opcao);
    assert.equal(t.bloco.hidden, true);
    assert.equal(t.campo().required, false);
    assert.equal(t.campo().value, "");
    await escolher(t, "ES");
    assert.equal(t.bloco.hidden, false);
    assert.equal(t.campo().required, true);
  });
}

test("sem a lista, o campo de texto volta, e a próxima troca tenta de novo", async () => {
  const t = tela({ falhas: 1 });
  await escolher(t, "ES");
  assert.equal(t.campo().tagName, "input");
  assert.equal(t.campo().required, true);
  await escolher(t, "MG");
  assert.deepEqual(t.opcoes(), ["Selecione o município", "Belo Horizonte"]);
});

test("o estado que o navegador repõe ao voltar também traz a lista", async () => {
  const t = tela();
  t.estado.value = "ES";
  t.janela.disparar("pageshow");
  await assentar();
  assert.deepEqual(t.opcoes(), DO_ES);
});
