/* As regras da central de captação (232): o tom da procura, o que se diz de uma leitura para a outra e
   as telas do rodízio. O desenho, a consulta e o som são do navegador
   (`tests/navegador/test_central_de_captacao.py`). */

const assert = require("node:assert/strict");
const path = require("node:path");
const { test } = require("node:test");

const regras = require(
  path.join(__dirname, "../../processo_seletivo/captacao/static/captacao/central.js"),
);

const oferta = (id, inscricoes, vagas = 40) => ({
  id, nome: `Polo ${id}`, inscricoes, vagas, elegiveis: vagas ? inscricoes : 0,
});

function selecao(id, ofertas, estado = "aberto") {
  const soma = (campo) => ofertas.reduce((n, o) => n + o[campo], 0);
  return {
    id, numero: id, ano: 2027, titulo: `Seleção ${id}`, ofertas,
    periodo: { estado, inicio: "2027-04-01T00:00:00-03:00", fim: "2027-04-30T23:59:00-03:00" },
    inscricoes: soma("inscricoes"), vagas: soma("vagas"), elegiveis: soma("elegiveis"),
  };
}

const retrato = (...selecoes) => ({ inscricoes_por_vaga_desejadas: 4, selecoes });

test("abaixo de uma por vaga, o alerta só vale perto do fim (FR-13423)", () => {
  const recorte = { vagas: 40, elegiveis: 39 };
  assert.equal(regras.demanda(recorte, 4, false).tom, "inicio");
  assert.equal(regras.demanda(recorte, 4, true).tom, "baixo");
  assert.equal(regras.demanda(recorte, 4, false).frase, "Falta 1 inscrição para uma por vaga");
});

test("uma por vaga e a meta mudam o tom no número exato", () => {
  assert.equal(regras.demanda({ vagas: 40, elegiveis: 40 }, 4).tom, "medio");
  assert.equal(regras.demanda({ vagas: 40, elegiveis: 159 }, 4).tom, "medio");
  assert.equal(regras.demanda({ vagas: 40, elegiveis: 160 }, 4).tom, "alto");
});

test("sem vaga imediata não há razão, meta nem marco (EC-2)", () => {
  assert.equal(regras.demanda({ vagas: 0, elegiveis: 0 }, 4).rotulo, "Não se aplica");
  assert.deepEqual(regras.marcosAlcancados(retrato(selecao("1", [oferta("a", 500, 0)]))), []);
});

test("a razão nunca se arredonda para um alvo que não foi alcançado", () => {
  assert.equal(regras.textoDaRazao(2.25, 4), "2,3");
  assert.equal(regras.textoDaRazao(39 / 40, 4), "0,9");
  assert.equal(regras.textoDaRazao(3.97, 4), "3,9");
  assert.equal(regras.textoDaRazao(4, 4), "4");
});

test("a leitura nova diz só o que subiu; o cancelamento é silencioso", () => {
  const antes = retrato(selecao("1", [oferta("a", 10), oferta("b", 20)]));
  const depois = retrato(selecao("1", [oferta("a", 13), oferta("b", 19)]));
  const { chegadas, marcos } = regras.comparar(antes, depois, new Set());
  assert.deepEqual(chegadas.map((c) => [c.oferta.id, c.quantas]), [["a", 3]]);
  assert.deepEqual(marcos, []);
});

test("a seleção que entrou agora na lista não vira uma onda de inscrições novas", () => {
  const { chegadas } = regras.comparar(retrato(), retrato(selecao("1", [oferta("a", 300)])), new Set());
  assert.deepEqual(chegadas, []);
});

test("o marco é comemorado uma vez, mesmo perdido e alcançado de novo (EC-8)", () => {
  const com = (n) => retrato(selecao("1", [oferta("a", n)]));
  const comemorados = new Set();
  const primeiro = regras.comparar(com(39), com(40), comemorados).marcos;
  assert.deepEqual(primeiro.map((m) => m.tipo), ["vaga"]);
  primeiro.forEach((m) => comemorados.add(m.chave));
  assert.deepEqual(regras.comparar(com(39), com(41), comemorados).marcos, []);
});

test("sem inscrição nova não há marco: nem o Edital que volta, nem as vagas que diminuem", () => {
  const cheia = selecao("1", [oferta("a", 300), oferta("b", 300)]);
  assert.deepEqual(regras.comparar(retrato(), retrato(cheia), new Set()).marcos, []);
  const antes = retrato(selecao("1", [oferta("a", 30, 40)]));
  const reduzidas = retrato(selecao("1", [oferta("a", 30, 7)]));
  assert.deepEqual(regras.comparar(antes, reduzidas, new Set()).marcos, []);
  // Só reserva até a Retificação: as inscrições antigas passam a disputar vaga, e ninguém chegou.
  const soReserva = retrato(selecao("1", [oferta("a", 30, 0)]));
  assert.deepEqual(regras.comparar(soReserva, reduzidas, new Set()).marcos, []);
});

test("a localidade distingue as ofertas de mesmo nome, e não se repete", () => {
  assert.equal(regras.nomeDaOferta({ nome: "Especialização", localidade: "Polo Piúma" }), "Especialização · Polo Piúma");
  assert.equal(regras.nomeDaOferta({ nome: "Polo Piúma", localidade: "Piúma" }), "Polo Piúma");
  assert.equal(regras.nomeDaOferta({ nome: "Polo Piúma", localidade: "" }), "Polo Piúma");
  const com = (n) => retrato(selecao("1", [{ ...oferta("a", n), nome: "Curso", localidade: "Vitória" }]));
  assert.equal(regras.comparar(com(39), com(40), new Set()).marcos[0].onde, "Curso · Vitória · Edital 1/2027");
});

test("com várias ofertas, a seleção tem os marcos dela; com uma, não se repetem", () => {
  const varias = regras.marcosAlcancados(retrato(selecao("1", [oferta("a", 80), oferta("b", 0)])));
  assert.deepEqual(varias.map((m) => m.chave), ["o:1:a:vaga", "s:1:vaga"]);
  assert.equal(regras.marcosAlcancados(retrato(selecao("1", [oferta("a", 40)]))).length, 1);
});

test("o rodízio passa pela visão geral e por toda oferta das abertas", () => {
  const nove = [..."abcdefghi"].map((id) => oferta(id, 1));
  const vistas = regras.vistasDoRodizio(
    retrato(selecao("1", nove), selecao("2", [oferta("x", 1)]), selecao("3", [oferta("y", 1)], "suspenso")),
  );
  const contar = (nivel, id) => vistas.filter((v) => v.nivel === nivel && (!id || v.selecao === id)).length;
  assert.equal(contar("geral"), 1);
  assert.equal(contar("selecao", "1"), 2, "nove ofertas são duas páginas");
  assert.equal(contar("oferta", "1"), 9);
  assert.equal(contar("selecao", "2"), 1);
  assert.equal(contar("oferta", "2"), 0, "a oferta única já é a página da seleção");
  assert.equal(contar("selecao", "3"), 0, "a suspensa fica só na visão geral");
});

test("a encerrada entra no rodízio, sem prazo a cumprir, e diz que faltou procura (233)", () => {
  const encerrada = selecao("1", [oferta("a", 7)], "encerrado");
  assert.deepEqual(regras.vistasDoRodizio(retrato(encerrada)).map((v) => v.nivel), ["geral", "selecao"]);
  assert.equal(regras.pertoDoFim(encerrada, Date.parse("2027-05-20T00:00:00-03:00")), true);
});

test("a curva repete o saldo do dia sem movimento", () => {
  const agora = Date.parse("2027-04-05T10:00:00-03:00");
  const curva = regras.curvaDosDias([{ dia: "2027-04-02", saldo: 5 }, { dia: "2027-04-04", saldo: 8 }], "2027-04-01T00:00:00-03:00", agora);
  assert.deepEqual(curva.map((p) => p.valor), [0, 5, 5, 8, 8]);
  assert.equal(curva.at(-1).rotulo, "05/04");
});

test("as barras de hoje vão da primeira hora com movimento até a atual", () => {
  const agora = Date.parse("2027-04-05T11:20:00-03:00");
  const barras = regras.barrasDeHoje([{ hora: 8, saldo: 3 }, { hora: 10, saldo: -1 }], agora);
  assert.deepEqual(barras.map((b) => b.valor), [3, 0, -1, 0]);
  assert.deepEqual(barras.map((b) => b.parcial), [false, false, false, true]);
  assert.deepEqual(regras.barrasDeHoje([], agora), []);
});

test("o prazo se diz em dias, em horas e na última hora", () => {
  const agora = Date.parse("2027-04-05T10:00:00-03:00");
  assert.equal(regras.restante("2027-04-07T10:00:00-03:00", agora), "2 dias");
  assert.equal(regras.restante("2027-04-06T09:00:00-03:00", agora), "23 horas");
  assert.equal(regras.restante("2027-04-05T10:30:00-03:00", agora), "Última hora");
  assert.equal(regras.restante(null, agora), "Sem data de término");
});
