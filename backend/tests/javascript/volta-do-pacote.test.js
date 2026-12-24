/* A volta à lista depois do pacote da formalização (218, FR-12225).

   O script não sabe do download: sabe do cookie que chega com ele. O que se prova é que ele só
   reconhece o da própria vez, volta à origem com o identificador e não sai do lugar sem o sinal. */
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const SCRIPT = path.join(
  __dirname,
  "../../processo_seletivo/interface/static/interface/volta-do-pacote.js"
);

function montar(volta) {
  const espera = [];
  const destinos = [];
  let enviar = null;
  const campos = [];
  const formulario = {
    getAttribute: () => volta,
    querySelector: () => campos[0] || null,
    appendChild: (campo) => campos.push(campo),
    addEventListener: (_, ouvinte) => (enviar = ouvinte),
  };
  const document = {
    cookie: "",
    createElement: () => ({}),
    querySelectorAll: () => [formulario],
  };
  const window = {
    setTimeout: (funcao) => espera.push(funcao),
    location: { assign: (url) => destinos.push(url) },
  };
  vm.runInNewContext(fs.readFileSync(SCRIPT, "utf8"), { document, window, Date, Math });
  return {
    document,
    destinos,
    campos,
    enviar: () => enviar(),
    passar: () => espera.splice(0).forEach((funcao) => funcao()),
  };
}

test("sem o cookie, a página não sai do lugar", () => {
  const tela = montar("/lista");
  tela.enviar();
  for (let i = 0; i < 5; i += 1) tela.passar();
  assert.deepEqual(tela.destinos, []);
});

test("o cookie da própria vez leva de volta, com o identificador do pacote", () => {
  const tela = montar("/lista?perfil=p1#relacao");
  tela.enviar();
  tela.document.cookie = `outro=1; gps_pacote=${tela.campos[0].value}.abc-123`;
  tela.passar();
  tela.passar();
  assert.deepEqual(tela.destinos, ["/lista?perfil=p1&pacote=abc-123"]);
});

test("o cookie de outra aba não é reconhecido", () => {
  const tela = montar("/lista");
  tela.enviar();
  tela.document.cookie = "gps_pacote=outravez.abc-123";
  for (let i = 0; i < 5; i += 1) tela.passar();
  assert.deepEqual(tela.destinos, []);
});

test("o segundo envio usa outra vez, no mesmo campo", () => {
  const tela = montar("/lista");
  tela.enviar();
  const primeira = tela.campos[0].value;
  tela.enviar();
  assert.equal(tela.campos.length, 1);
  assert.notEqual(tela.campos[0].value, primeira);
});
