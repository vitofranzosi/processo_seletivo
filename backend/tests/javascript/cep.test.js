/* O preenchimento assistido por CEP, executado de verdade (029, T030).

   O que se prende aqui é **o efeito**, e não a presença da mensagem no fonte: qual campo fecha,
   qual abre, o que é sugerido sem sobrescrever, e o que acontece quando a base não responde.

   **O caso que mais importa é a falha.** A `FR-390` diz que indisponibilidade, ausência do CEP na
   base ou resposta incompleta não impedem preenchimento, envio, inscrição nem matrícula. Um
   script que travasse o formulário numa dessas transformaria serviço auxiliar em porta de
   entrada — e o teste da falha é o único que prova que ele não faz isso. */

const assert = require("node:assert/strict");
const path = require("node:path");
const { test } = require("node:test");

const { Elemento, carregar, montar } = require("./dom.js");

const SCRIPT = path.join(__dirname, "../../processo_seletivo/portal/static/portal/cep.js");

const CAMPOS = [
  "cep", "logradouro", "numero", "bairro", "municipio", "uf", "aviso-do-cep",
];

/* **A UF é um `<select>`, e modelá-la como `<input>` escondeu um defeito.** `readonly` não existe
   para lista: o atributo era escrito, o navegador o ignorava, e a UF seguia editável enquanto o
   município travava. Um shim que não reproduz o tipo do controle aprova o que o navegador recusa. */
function tagDe(nome) {
  if (nome === "aviso-do-cep") return "span";
  return nome === "uf" ? "select" : "input";
}

function tela({ valores = {}, resposta = null, falha = false } = {}) {
  const porId = {};
  CAMPOS.forEach(function (nome) {
    const elemento = new Elemento(tagDe(nome));
    elemento.value = valores[nome] || "";
    porId[nome] = elemento;
  });
  porId.cep.setAttribute("data-rota-do-cep", "/selecoes/requerimento/cep");
  porId.cep.setAttribute("data-csrf", "token-de-teste");
  globalThis.FormData = class {
    constructor() {
      this.itens = {};
    }
    append(chave, valor) {
      this.itens[chave] = valor;
    }
  };
  globalThis.__enviados = [];
  globalThis.fetch = function (rota, opcoes) {
    globalThis.__enviados.push({ rota, corpo: opcoes.body.itens });
    if (falha) {
      return Promise.reject(new Error("rede fora"));
    }
    return Promise.resolve({ json: () => Promise.resolve(resposta) });
  };
  montar({ formulario: new Elemento("form"), porId });
  carregar(SCRIPT);
  return porId;
}

async function digitar(porId, valor) {
  porId.cep.value = valor;
  porId.cep.disparar("blur");
  // Duas voltas de microtarefa: a promessa do `fetch` e a do `json()`.
  await Promise.resolve();
  await Promise.resolve();
  await Promise.resolve();
}

test("CEP reconhecido preenche município e UF e os fecha", async () => {
  const porId = tela({
    resposta: { conferido: true, municipio: "Vitória", uf: "ES", logradouro: "Rua X", bairro: "B" },
  });

  await digitar(porId, "29040-860");

  assert.equal(porId.municipio.value, "Vitória");
  assert.equal(porId.uf.value, "ES");
  assert.equal(porId.municipio.getAttribute("readonly"), "readonly");
  assert.equal(porId.uf.disabled, true, "`readonly` não fecha um `<select>`: o que fecha é `disabled`");
  assert.match(porId["aviso-do-cep"].textContent, /Endereço encontrado/);
});

test("o CEP vai no corpo, e nunca no endereço", async () => {
  const porId = tela({ resposta: { conferido: true, municipio: "Vitória", uf: "ES" } });

  await digitar(porId, "29040-860");

  const envio = globalThis.__enviados[0];
  assert.equal(envio.rota, "/selecoes/requerimento/cep");
  assert.ok(!envio.rota.includes("29040860"), "endereço em URL viaja para log e histórico");
  assert.equal(envio.corpo.cep, "29040860");
});

test("logradouro e bairro são sugeridos, e não sobrescrevem o que a pessoa digitou", async () => {
  const porId = tela({
    valores: { logradouro: "Rua que eu escrevi melhor" },
    resposta: { conferido: true, municipio: "Vitória", uf: "ES", logradouro: "Rua X", bairro: "B" },
  });

  await digitar(porId, "29040860");

  assert.equal(porId.logradouro.value, "Rua que eu escrevi melhor");
  assert.equal(porId.bairro.value, "B", "o que estava vazio recebe a sugestão");
});

test("CEP desconhecido abre os campos e não culpa quem digitou", async () => {
  const porId = tela({ valores: { municipio: "Serra" }, resposta: { conferido: false } });
  porId.municipio.setAttribute("readonly", "readonly");
  porId.uf.disabled = true;

  await digitar(porId, "29040860");

  assert.equal(porId.municipio.getAttribute("readonly"), null);
  assert.equal(porId.uf.disabled, false, "a lista volta a abrir quando a referência não responde");
  assert.equal(porId.municipio.value, "Serra", "o que a pessoa digitou fica");
  assert.match(porId["aviso-do-cep"].textContent, /não impede o envio/);
  assert.ok(
    !/inválido|incorreto|errado/i.test(porId["aviso-do-cep"].textContent),
    "o CEP pode estar certo e a base é que não o conhece"
  );
});

test("serviço fora abre os campos e o formulário continua utilizável", async () => {
  const porId = tela({ falha: true });
  porId.municipio.setAttribute("readonly", "readonly");

  await digitar(porId, "29040860");

  assert.equal(porId.municipio.getAttribute("readonly"), null);
  assert.match(porId["aviso-do-cep"].textContent, /à mão/);
});

test("CEP incompleto não consulta nada", async () => {
  const porId = tela({ resposta: { conferido: true } });

  await digitar(porId, "2904");

  assert.deepEqual(globalThis.__enviados, []);
});

test("o mesmo CEP não é consultado duas vezes", async () => {
  const porId = tela({ resposta: { conferido: true, municipio: "Vitória", uf: "ES" } });

  await digitar(porId, "29040860");
  await digitar(porId, "29040-860");

  assert.equal(globalThis.__enviados.length, 1);
});

/* **A troca de CEP, que nenhum caso acima exercia** — e era onde estava o defeito: a rua do CEP
   anterior ficava com o município do novo, e o requerimento era enviado assim. */

const VITORIA = {
  conferido: true,
  municipio: "Vitória",
  uf: "ES",
  logradouro: "Rua Barão de Mauá",
  bairro: "Jucutuquara",
};
const VILA_VELHA = {
  conferido: true,
  municipio: "Vila Velha",
  uf: "ES",
  logradouro: "Avenida Champagnat",
  bairro: "Centro de Vila Velha",
};
const ALEGRE = { conferido: true, municipio: "Alegre", uf: "ES", logradouro: "", bairro: "" };
const POR_CEP = { 29040860: VITORIA, 29100010: VILA_VELHA, 29500000: ALEGRE };

/** A tela com uma resposta por CEP. `gravados` são os campos que o servidor marcou como do CEP. */
function telaPorCep({ valores = {}, gravados = [] } = {}) {
  const porId = tela({ valores });
  gravados.forEach(function (nome) {
    porId[nome].setAttribute("data-do-cep", "");
  });
  globalThis.fetch = function (rota, opcoes) {
    const cep = opcoes.body.itens.cep;
    globalThis.__enviados.push({ rota, corpo: opcoes.body.itens });
    return Promise.resolve({ json: () => Promise.resolve(POR_CEP[cep] || { conferido: false }) });
  };
  // De novo, porque a marca do servidor é lida quando o script roda.
  porId.cep.ouvintes = {};
  carregar(SCRIPT);
  return porId;
}

function endereco(porId) {
  return ["logradouro", "bairro", "municipio", "uf"].map((nome) => porId[nome].value);
}

test("trocar o CEP troca também a rua e o bairro que vieram dele", async () => {
  const porId = telaPorCep();

  await digitar(porId, "29040-860");
  await digitar(porId, "29100-010");

  assert.deepEqual(endereco(porId), [
    "Avenida Champagnat",
    "Centro de Vila Velha",
    "Vila Velha",
    "ES",
  ]);
  assert.equal(
    porId["aviso-do-cep"].textContent,
    "Endereço encontrado. Confira a rua e o bairro.",
    "UX-055: a tela diz que preencheu"
  );
});

test("CEP sem rua tira a rua do CEP anterior", async () => {
  const porId = telaPorCep();

  await digitar(porId, "29040-860");
  await digitar(porId, "29500-000");

  assert.deepEqual(endereco(porId), ["", "", "Alegre", "ES"]);
  assert.equal(porId["aviso-do-cep"].textContent, "Cidade encontrada. Escreva a rua.");
});

test("o que a pessoa corrigiu fica na troca, e a tela pede que confira", async () => {
  const porId = telaPorCep();

  await digitar(porId, "29040-860");
  porId.logradouro.value = "Rua Barão de Mauá, fundos";
  await digitar(porId, "29100-010");

  assert.equal(porId.logradouro.value, "Rua Barão de Mauá, fundos");
  assert.equal(porId.bairro.value, "Centro de Vila Velha");
  assert.match(porId["aviso-do-cep"].textContent, /Confira a rua: mantivemos o que você escreveu/);
});

test("CEP desconhecido não fica com o endereço do anterior", async () => {
  const porId = telaPorCep();

  await digitar(porId, "29040-860");
  await digitar(porId, "99999-999");

  assert.deepEqual(endereco(porId), ["", "", "", ""]);
  assert.equal(porId.municipio.getAttribute("readonly"), null);
  assert.equal(porId.uf.disabled, false);
});

test("CEP apagado pela metade abre os campos e tira o que veio dele", async () => {
  const porId = telaPorCep();

  await digitar(porId, "29040-860");
  await digitar(porId, "2910");

  assert.deepEqual(endereco(porId), ["", "", "", ""]);
  assert.equal(porId.municipio.getAttribute("readonly"), null);
  assert.equal(porId.uf.disabled, false);
  assert.match(porId["aviso-do-cep"].textContent, /oito números/);

  await digitar(porId, "29040-860");
  assert.equal(porId.municipio.value, "Vitória", "voltar ao mesmo CEP consulta de novo");
});

test("o endereço gravado que veio do CEP também sai na troca", async () => {
  const porId = telaPorCep({
    valores: {
      cep: "29040860",
      logradouro: "Rua Barão de Mauá",
      bairro: "Bairro que eu escrevi",
      municipio: "Vitória",
      uf: "ES",
    },
    gravados: ["logradouro", "municipio", "uf"],
  });

  await digitar(porId, "29100-010");

  assert.deepEqual(endereco(porId), [
    "Avenida Champagnat",
    "Bairro que eu escrevi",
    "Vila Velha",
    "ES",
  ]);
});

test("depois da falha, sair do campo com o mesmo CEP tenta de novo", async () => {
  const porId = telaPorCep();
  const queResponde = globalThis.fetch;
  globalThis.fetch = () => Promise.reject(new Error("rede fora"));
  await digitar(porId, "29040-860");
  assert.match(porId["aviso-do-cep"].textContent, /Não conseguimos consultar/);

  globalThis.fetch = queResponde;
  await digitar(porId, "29040-860");

  assert.equal(porId.municipio.value, "Vitória");
});

test("a resposta atrasada do CEP anterior é descartada", async () => {
  const porId = telaPorCep();
  const presas = {};
  globalThis.fetch = function (rota, opcoes) {
    return new Promise(function (resolver) {
      presas[opcoes.body.itens.cep] = (corpo) =>
        resolver({ json: () => Promise.resolve(corpo) });
    });
  };
  const assentar = () => new Promise((resolver) => setImmediate(resolver));

  await digitar(porId, "29040-860");
  await digitar(porId, "29100-010");
  presas[29100010](VILA_VELHA);
  await assentar();
  presas[29040860](VITORIA);
  await assentar();

  assert.equal(porId.municipio.value, "Vila Velha");
  assert.equal(porId.logradouro.value, "Avenida Champagnat");
});

test("enviar antes da resposta não leva a rua do CEP anterior", async () => {
  const porId = telaPorCep();
  await digitar(porId, "29040-860");

  globalThis.fetch = () => new Promise(function () {});
  await digitar(porId, "29100-010");

  assert.deepEqual(endereco(porId), ["", "", "", ""]);
  assert.equal(porId.uf.disabled, false, "aberta, a UF viaja vazia, e não some do envio");
});

test("a falha de uma consulta antiga não descarta a resposta nova do mesmo CEP", async () => {
  const porId = telaPorCep();
  const pedidos = [];
  globalThis.fetch = () =>
    new Promise((resolver, rejeitar) => pedidos.push({ resolver, rejeitar }));
  const assentar = () => new Promise((resolver) => setImmediate(resolver));

  await digitar(porId, "29040-860");
  await digitar(porId, "29100-010");
  await digitar(porId, "29040-860");
  pedidos[0].rejeitar(new Error("rede fora"));
  await assentar();
  pedidos[2].resolver({ json: () => Promise.resolve(VITORIA) });
  await assentar();

  assert.equal(porId.municipio.value, "Vitória");
  assert.match(porId["aviso-do-cep"].textContent, /Endereço encontrado/);
});

test("CEP com nove números é acusado, e não cortado", async () => {
  const porId = telaPorCep();

  await digitar(porId, "29040-8601");

  assert.deepEqual(globalThis.__enviados, [], "o servidor não guarda o que não é CEP");
  assert.match(porId["aviso-do-cep"].textContent, /oito números/);
});

/* --- 246: no oitavo número, e para onde vai o cursor ------------------------------------------ */

async function teclar(porId, valor) {
  porId.cep.focus();
  porId.cep.value = valor;
  porId.cep.disparar("input");
  for (let i = 0; i < 3; i += 1) await Promise.resolve();
}

const RESPOSTA = { conferido: true, municipio: "Vitória", uf: "ES", logradouro: "Rua X", bairro: "B" };

test("o oitavo número consulta sem sair do campo, e o cursor vai ao número da casa", async () => {
  const porId = tela({ resposta: RESPOSTA });

  await teclar(porId, "2904086");
  assert.equal(globalThis.__enviados.length, 0, "antes do oitavo, nada, nem cobrança");
  assert.equal(porId["aviso-do-cep"].textContent, "");
  await teclar(porId, "29040-860");

  assert.equal(porId.logradouro.value, "Rua X");
  assert.equal(globalThis.__documento.activeElement, porId.numero);
  porId.cep.disparar("blur");
  assert.equal(globalThis.__enviados.length, 1, "sair do campo não consulta de novo");
});

test("CEP sem rua leva à rua, e o não encontrado não tira o cursor do lugar", async () => {
  const semRua = tela({ resposta: { ...RESPOSTA, logradouro: "" } });
  await teclar(semRua, "29185000");
  assert.equal(globalThis.__documento.activeElement, semRua.logradouro);

  const desconhecido = tela({ resposta: { conferido: false } });
  await teclar(desconhecido, "29000001");
  assert.equal(globalThis.__documento.activeElement, desconhecido.cep);
});

test("quem já seguiu em frente não é puxado de volta", async () => {
  const porId = tela({ resposta: RESPOSTA });
  porId.cep.focus();
  porId.cep.value = "29040860";
  porId.cep.disparar("input");
  porId.bairro.focus();
  for (let i = 0; i < 3; i += 1) await Promise.resolve();
  assert.equal(globalThis.__documento.activeElement, porId.bairro);
});
