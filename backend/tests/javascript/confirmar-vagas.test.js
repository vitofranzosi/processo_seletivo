// A contagem do botão que confirma vagas em lote (251, FR-15512, FR-15514).
const { test } = require("node:test");
const assert = require("node:assert");
const {
  escolhidas,
  rotulo,
} = require("../../processo_seletivo/interface/static/interface/confirmar-vagas.js");

const caixa = (name, checked = true) => ({ name, checked });
const MISTAS = [caixa("encerrada"), caixa("encerrada"), caixa("encerrada", false), caixa("no_prazo")];

test("quem está no prazo só conta com a opção", () => {
  assert.strictEqual(escolhidas(MISTAS, false, false), 2);
  assert.strictEqual(escolhidas(MISTAS, true, false), 3);
});

test("com todas no prazo o botão as conta antes da ciência", () => {
  assert.strictEqual(escolhidas([caixa("no_prazo"), caixa("no_prazo")], false, true), 2);
});

test("o rótulo vai ao singular e separa o milhar", () => {
  assert.strictEqual(rotulo(1), "Confirmar 1 vaga");
  assert.strictEqual(rotulo(280), "Confirmar 280 vagas");
  assert.strictEqual(rotulo(1000), "Confirmar 1.000 vagas");
});
