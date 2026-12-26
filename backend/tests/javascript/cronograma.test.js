/* A etapa Cronograma (144): o estado de visibilidade, a ordem por início e o que a prévia diz.

   O que se afirma aqui são as **regras**, que são funções puras. A montagem (o `hidden` que o script
   tira, os cartões movidos, a tabela redesenhada a cada gesto, o foco depois do observador) depende
   de DOM e de mutação de verdade, e está em `tests/navegador/test_jornada_do_cronograma.py`. */

const assert = require("node:assert/strict");
const path = require("node:path");
const { test } = require("node:test");

const regras = require(
  path.join(__dirname, "../../processo_seletivo/interface/static/interface/cronograma.js")
);

test("exibido: campo verdadeiro, botão solto, sem marca", () => {
  assert.deepEqual(regras.estado(true), {
    valor: "true",
    pressionado: "false",
    titulo: "Exibido no PDF — ocultar",
    marcaVisivel: false,
  });
});

test("oculto: campo falso, botão pressionado, marca à vista", () => {
  assert.deepEqual(regras.estado(false), {
    valor: "false",
    pressionado: "true",
    titulo: "Oculto do PDF — exibir",
    marcaVisivel: true,
  });
});

test("o campo e o botão nunca discordam: pressionado é o contrário de exibido", () => {
  for (const exibido of [true, false]) {
    const estado = regras.estado(exibido);
    assert.equal(estado.valor === "true", estado.pressionado === "false");
    assert.equal(estado.marcaVisivel, estado.pressionado === "true");
  }
});

/* ── Ordenar por início (FR-5121 a FR-5125) ─────────────────────────────────────────────────── */

const evento = (descricao, inicio = "", outros = {}) => ({
  descricao,
  tipo: "",
  inicio,
  fim: "",
  exibido: true,
  ...outros,
});
const nomes = (lista) => lista.map((item) => item.descricao);

test("ordena do mais cedo ao mais tarde, e devolve os mesmos Eventos", () => {
  const antes = [
    evento("resultado", "2026-11-20T14:00"),
    evento("inscrições", "2026-11-03T08:00"),
    evento("prova", "2026-11-12T08:00:30"),
  ];
  const depois = regras.ordemPorInicio(antes);

  assert.deepEqual(nomes(depois), ["inscrições", "prova", "resultado"]);
  assert.deepEqual(nomes(antes), ["resultado", "inscrições", "prova"], "a entrada não muda");
  assert.equal(depois[2], antes[0], "é o mesmo Evento, e não uma cópia");
});

test("mesmo início mantém a ordem anterior, e o sem data vai ao fim na ordem em que estava", () => {
  const depois = regras.ordemPorInicio([
    evento("sem data 1"),
    evento("b", "2026-11-03T08:00"),
    evento("a", "2026-11-03T08:00"),
    evento("sem data 2"),
    evento("antes", "2026-11-01T08:00"),
  ]);

  assert.deepEqual(nomes(depois), ["antes", "b", "a", "sem data 1", "sem data 2"]);
});

test("o anúncio diz quantos mudaram, que já estavam em ordem e quem ficou sem data", () => {
  const cedo = evento("cedo", "2026-11-01T08:00");
  const tarde = evento("tarde", "2026-11-09T08:00");
  const vazio = evento("vazio");

  assert.equal(regras.anuncio([tarde, cedo], [cedo, tarde]), "2 Eventos mudaram de posição.");
  assert.equal(regras.anuncio([cedo, tarde], [cedo, tarde]), "Os Eventos já estão em ordem de início.");
  assert.equal(
    regras.anuncio([vazio, cedo], [cedo, vazio]),
    "2 Eventos mudaram de posição. 1 Evento sem data de início ficou no fim."
  );
  assert.match(
    regras.anuncio([cedo, vazio, vazio], [cedo, vazio, vazio]),
    /já estão em ordem de início\. 2 Eventos sem data de início ficaram no fim\.$/
  );
});

/* ── A prévia (FR-5130 a FR-5134, UX-394) ───────────────────────────────────────────────────── */

test("a linha da prévia: Evento, início, término e PDF, nessa ordem", () => {
  assert.deepEqual(
    regras.celulas(evento("Prova", "2026-11-12T08:00", { fim: "2026-11-14T18:30" })),
    ["Prova", "12/11/2026 08:00", "14/11/2026 18:30", "No PDF"]
  );
  assert.deepEqual(
    regras.celulas(evento("  ", "", { tipo: "Resultado final", exibido: false })),
    ["Resultado final", "sem data de início", "", "Oculto"],
    "sem descrição vale o tipo; sem término é o Evento pontual"
  );
  assert.equal(regras.celulas(evento(""))[0], "(sem descrição)");
});

test("o cabeçalho conta e concorda", () => {
  const oculto = evento("x", "", { exibido: false });

  assert.equal(regras.contagem([]), "0 eventos");
  assert.equal(regras.contagem([evento("a")]), "1 evento · 1 no PDF");
  assert.equal(regras.contagem([evento("a"), evento("b"), oculto]), "3 eventos · 2 no PDF · 1 oculto");
  assert.equal(regras.contagem([oculto, oculto]), "2 eventos · 0 no PDF · 2 ocultos");
});

test("a ressalva só aparece no Cronograma vazio e no todo oculto", () => {
  const oculto = evento("x", "", { exibido: false });

  assert.equal(regras.ressalva([]), "Nenhum Evento no Cronograma ainda.");
  assert.equal(
    regras.ressalva([oculto]),
    "Nenhum Evento sai no PDF: a seção Cronograma não será impressa."
  );
  assert.equal(regras.ressalva([oculto, evento("a")]), "");
});
