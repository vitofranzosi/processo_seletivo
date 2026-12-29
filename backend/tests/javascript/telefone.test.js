/* A máscara do telefone nos dois campos que a usam: o da inscrição, exigido (206), e o do contato
   do Edital, opcional (238, UX-4101). */

const assert = require("node:assert/strict");
const path = require("node:path");
const { test } = require("node:test");

const { Elemento } = require("./dom.js");

const SCRIPT = path.join(__dirname, "../../processo_seletivo/portal/static/portal/telefone.js");

function tela(campo, { opcional }) {
  campo.setSelectionRange = function () {};
  globalThis.document = {
    getElementById: (id) => (id === "telefone" && !opcional ? campo : null),
    querySelectorAll: (seletor) => (seletor === "[data-telefone]" && opcional ? [campo] : []),
  };
  delete require.cache[require.resolve(SCRIPT)];
  require(SCRIPT);
  return function digitar(valor) {
    campo.value = valor;
    campo.disparar("input");
  };
}

test("o contato do Edital ganha a máscara, e o número colado com +55 também", () => {
  const campo = new Elemento("input");
  const digitar = tela(campo, { opcional: true });
  digitar("2731980925");
  assert.equal(campo.value, "(27) 3198-0925");
  digitar("+55 27 99999-0000");
  assert.equal(campo.value, "(27) 99999-0000");
  assert.equal(campo.validationMessage, "");
});

test("o contato vazio está certo, e o incompleto é recusado", () => {
  const campo = new Elemento("input");
  const digitar = tela(campo, { opcional: true });
  assert.equal(campo.validationMessage, "");
  digitar("2731");
  assert.match(campo.validationMessage, /Confira o telefone/);
  assert.equal(campo.getAttribute("aria-invalid"), "true");
  digitar("");
  assert.equal(campo.validationMessage, "");
  assert.equal(campo.getAttribute("aria-invalid"), null);
});

test("o da inscrição continua exigido", () => {
  const campo = new Elemento("input");
  tela(campo, { opcional: false });
  assert.match(campo.validationMessage, /Informe seu telefone/);
});
