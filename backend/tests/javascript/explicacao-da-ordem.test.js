/* FR-13014 — a chave que mostra a explicação da ordem. O que se afirma é a memória da escolha; quem
   esconde e mostra é a folha de estilo, e isso está na jornada do navegador. */

const assert = require("node:assert/strict");
const { test } = require("node:test");

const explicacao = require("../../processo_seletivo/interface/static/interface/explicacao-da-ordem.js");

function armazenamento(inicial = {}) {
  const dados = { ...inicial };
  return {
    dados,
    getItem: (chave) => (chave in dados ? dados[chave] : null),
    setItem: (chave, valor) => {
      dados[chave] = valor;
    },
  };
}

test("sem escolha guardada, a chave começa desligada", () => {
  assert.equal(explicacao.ler(armazenamento()), false);
  assert.equal(explicacao.ler(null), false);
  assert.equal(explicacao.ler(armazenamento({ [explicacao.CHAVE]: "outra" })), false);
});

test("a escolha volta como foi deixada", () => {
  const guardado = armazenamento();
  explicacao.gravar(guardado, true);
  assert.equal(explicacao.ler(guardado), true);
  explicacao.gravar(guardado, false);
  assert.equal(explicacao.ler(guardado), false);
});

test("navegador que recusa guardar não quebra a página", () => {
  const recusa = {
    getItem: () => {
      throw new Error("recusado");
    },
    setItem: () => {
      throw new Error("recusado");
    },
  };
  assert.doesNotThrow(() => explicacao.gravar(recusa, true));
  assert.equal(explicacao.ler(recusa), false);
});
