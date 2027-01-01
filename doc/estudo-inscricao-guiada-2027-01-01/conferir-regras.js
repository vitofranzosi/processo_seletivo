/* node conferir-regras.js — compara a lista de requisitos do Edital 72/2025 (p. 6) com o quadro (p. 7). */
"use strict";
var R = require("./regras.js"), E = R.EDITAIS.tecnico, ids = function (l) { return l.map(function (x) { return x.modalidade.id; }); };
var total = 0, varias = 0, fora = 0, soma = 0, ocultas = 0;
["sim", "nao"].forEach(function (renda) { ["sim", "nao"].forEach(function (pcd) {
  [["nao", "nao"], ["sim", "nao"], ["nao", "sim"]].forEach(function (cor) {
    var r = { escola: "sim", renda: renda, pcd: pcd, ppi: cor[0], quilombola: cor[1] };
    var servem = ids(R.porSituacao(E, r).sim);
    total++; soma += servem.length;
    if (servem.length > 1) varias++;
    if (servem.indexOf(R.quadroDoEdital(r)) < 0) fora++;
    if (pcd === "sim" && (cor[0] === "sim" || cor[1] === "sim")) ocultas++;
  }); }); });
console.log("perfis com escola pública:", total);
console.log("com mais de uma modalidade compatível:", varias);
console.log("média de modalidades compatíveis:", (soma / total).toFixed(1));
console.log("pessoa com deficiência e também PPI ou quilombola (a cor não é perguntada no quadro):", ocultas);
console.log("quadro aponta modalidade sem requisito:", fora);
var n = { escola: "nao", renda: "sim", pcd: "sim", ppi: "sim", quilombola: "nao" };
console.log("sem escola pública, modalidades compatíveis:", ids(R.porSituacao(E, n).sim).length);
console.log("marcas que o gestor faria neste edital:", E.modalidades.reduce(function (s, m) { return s + m.condicoes.length; }, 0));
if (total !== 12 || fora) process.exit(1);
