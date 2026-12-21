/* O cartão da Etapa de modelo ao vivo (199, FR-10113, FR-10114, R-005).

   O que se afirma aqui são as **regras** do contexto, as mesmas do domínio
   (`editais/domain/modelos_de_etapa.py`, prendido em `tests/unit/editais/test_modelos_de_etapa.py`)
   pelos mesmos exemplos: quais decisões a configuração mostra, qual o contexto de cada uma, quando
   uma resposta de outro contexto é desmarcada, e o que fica pendente. A montagem na página (o aviso,
   as marcas, o segundo clique da troca) não existe no shim, e foi verificada no navegador, pelo
   roteiro do quickstart. */

const assert = require("node:assert/strict");
const path = require("node:path");
const { test } = require("node:test");

const regras = require(
  path.join(__dirname, "../../processo_seletivo/interface/static/interface/modelos-de-etapa.js")
);

const estado = (forma, codigos, eliminatoria) => ({
  forma,
  restrita: codigos !== null,
  codigos: codigos || [],
  eliminatoria,
});

test("a pontuada mostra o Elimina?; a restrita eliminatória, os dois efeitos", () => {
  assert.deepEqual(regras.visiveis(estado("PONTUADA", null, false)), ["eliminatory"]);
  assert.deepEqual(regras.visiveis(estado("DECISORIA", null, true)), []);
  assert.deepEqual(regras.visiveis(estado("DECISORIA", ["PP"], true)), [
    "unfavorableOutcomeEffect",
    "absenceEffect",
  ]);
  assert.deepEqual(regras.visiveis(estado("PONTUADA", ["PP"], false)), ["eliminatory"]);
});

test("o contexto é o do servidor: a forma, e as Modalidades em ordem", () => {
  assert.equal(regras.contexto(estado("PONTUADA", null, false), "eliminatory"), "PONTUADA");
  assert.equal(
    regras.contexto(estado("DECISORIA", ["PP", "PCD"], true), "absenceEffect"),
    "DECISORIA|R:PCD,PP"
  );
});

test("mudar as Modalidades desmarca os efeitos; mudar nada não desmarca", () => {
  const ocultos = {
    eliminatory: "",
    unfavorableOutcomeEffect: "DECISORIA|R:PP",
    absenceEffect: "DECISORIA|R:PP",
  };
  assert.deepEqual(regras.renovar(estado("DECISORIA", ["PP"], true), ocultos), {
    eliminatory: false,
    unfavorableOutcomeEffect: false,
    absenceEffect: false,
  });
  assert.deepEqual(regras.renovar(estado("DECISORIA", ["PCD"], true), ocultos), {
    eliminatory: false,
    unfavorableOutcomeEffect: true,
    absenceEffect: true,
  });
});

test("a decisão que some com a configuração é desmarcada (D-005)", () => {
  const ocultos = { eliminatory: "PONTUADA", unfavorableOutcomeEffect: "", absenceEffect: "" };
  assert.equal(regras.renovar(estado("DECISORIA", null, true), ocultos).eliminatory, true);
});

test("pendente: visível sem resposta, ou Sim sem nota mínima", () => {
  const pontuada = estado("PONTUADA", null, true);
  assert.deepEqual(regras.pendentes(pontuada, [], ""), ["eliminatory"]);
  assert.deepEqual(regras.pendentes(pontuada, ["eliminatory"], ""), ["eliminatory"]);
  assert.deepEqual(regras.pendentes(pontuada, ["eliminatory"], "60"), []);
  assert.deepEqual(regras.pendentes(estado("PONTUADA", null, false), ["eliminatory"], ""), []);
});

test("a restrita não classifica nem tem peso (oportunidade 3)", () => {
  assert.deepEqual(regras.conflitos(estado("PONTUADA", ["PP"], false), true, "1"), [
    "classificatory",
    "weight",
  ]);
  assert.deepEqual(regras.conflitos(estado("PONTUADA", null, false), true, "1"), []);
  assert.deepEqual(regras.conflitos(estado("PONTUADA", ["PP"], false), false, ""), []);
});
