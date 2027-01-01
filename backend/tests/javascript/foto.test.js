/* A foto que vira PDF (284): a parte sem navegador de `portal/static/portal/foto.js`.

   A foto, a câmera e a conferência são de `tests/navegador/test_jornada_da_foto.py`. */

const assert = require("node:assert/strict");
const path = require("node:path");
const { test } = require("node:test");

const f = require(path.join(__dirname, "../../processo_seletivo/portal/static/portal/foto.js"));

const bloco = (marca, corpo) => [0xff, marca, 0, corpo.length + 2, ...corpo];
const bytes = (texto) => [...Buffer.from(texto, "latin1")];
const IMAGEM = [...bloco(0xdb, [1, 2, 3]), 0xff, 0xda, 0, 2, 9, 0xff, 0xe1, 9, 0xff, 0xd9];

test("o lugar e a hora da foto não seguem com ela", () => {
  const com = new Uint8Array([
    0xff, 0xd8,
    ...bloco(0xe0, bytes("JFIF")),
    ...bloco(0xe1, bytes("Exif GPS 20 18")),
    ...bloco(0xed, bytes("Photoshop")),
    ...bloco(0xfe, bytes("comentario")),
    ...IMAGEM,
  ]);
  const sem = f.semMetadados(com);
  // Depois do começo da imagem (FFDA) nada se toca, mesmo que pareça um bloco.
  assert.deepEqual([...sem], [0xff, 0xd8, ...bloco(0xe0, bytes("JFIF")), ...IMAGEM]);
  assert.deepEqual([...f.semMetadados(sem)], [...sem]);
});

test("cada posição da tabela do PDF aponta para o objeto dela", () => {
  const jpeg = new Uint8Array([0xff, 0xd8, 1, 2, 0xff, 0xd9]);
  const pdf = f.montar([
    { jpeg, largura: 100, altura: 200, giro: 0 },
    { jpeg, largura: 200, altura: 100, giro: 90 },
  ]);
  const texto = Buffer.from(pdf).toString("latin1");
  assert.ok(texto.startsWith("%PDF-1.4"));
  assert.match(texto, /\/Count 2/);
  const tabela = Number(texto.match(/startxref\n(\d+)/)[1]);
  assert.equal(texto.slice(tabela, tabela + 4), "xref");
  const posicoes = [...texto.slice(tabela).matchAll(/^(\d{10}) 00000 n $/gm)].map((m) => Number(m[1]));
  assert.equal(posicoes.length, 8);
  posicoes.forEach((onde, i) => assert.ok(texto.startsWith(`${i + 1} 0 obj`, onde)));
  // A página deitada sai numa folha deitada, e o giro é do leitor, não da imagem.
  assert.match(texto, /MediaBox \[0 0 595\.28 841\.89\] \/Rotate 0/);
  assert.match(texto, /MediaBox \[0 0 841\.89 595\.28\] \/Rotate 90/);
  assert.doesNotMatch(texto, /CreationDate|Author|Producer/);
});

test("o arquivo leva o nome do documento, sem o que um nome de arquivo não aceita", () => {
  assert.equal(f.nomeDoPdf("Diploma de graduação"), "Diploma de graduação.pdf");
  assert.equal(f.nomeDoPdf('RG: frente/verso "novo"'), "RG frente verso novo.pdf");
  assert.equal(f.nomeDoPdf("  "), "documento.pdf");
  assert.equal(f.nomeDoPdf("x".repeat(300)).length, 84);
});

test("PDF nunca é tratado como foto", () => {
  assert.equal(f.eFoto({ type: "application/pdf", name: "foto.jpg" }), false);
  assert.equal(f.eFoto({ type: "image/heic", name: "IMG.HEIC" }), true);
  assert.equal(f.eFoto({ type: "", name: "IMG.HEIC" }), true); // o Android nem sempre diz o tipo
  assert.equal(f.eFoto({ type: "", name: "diploma.pdf" }), false);
});
