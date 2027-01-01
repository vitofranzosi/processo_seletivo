/* Protótipo do estudo de 01/01/2027. Nada daqui é código do produto.
 *
 * A "regra" inteira é esta: cada modalidade lista as condições que o edital exige, e a pessoa diz se
 * atende a cada uma. Não há peso, pontuação, prioridade nem conta entre modalidades. */
(function (raiz) {
  "use strict";

  var CONDICOES = {
    escola: {
      pede: "ter feito todo o ensino fundamental em escola pública",
      documento: "Histórico escolar do ensino fundamental"
    },
    renda: {
      pede: "ter renda de até 1 salário mínimo por pessoa da família",
      documento: "Folha resumo do CadÚnico ou, se não tiver, formulário e comprovantes de renda da família"
    },
    ppi: {
      pede: "se declarar pessoa preta, parda ou indígena",
      documento: "Autodeclaração assinada. Pessoa indígena envia também a declaração da comunidade"
    },
    quilombola: {
      pede: "se declarar pessoa quilombola",
      documento: "Declaração de pertencimento quilombola"
    },
    pcd: {
      pede: "ser pessoa com deficiência",
      documento: "Laudo médico com o código da deficiência (CID)"
    }
  };

  function cota(id, sigla, nome, condicoes, item, vagas) {
    return { id: id, sigla: sigla, nome: nome, condicoes: condicoes, item: item, vagas: vagas };
  }

  var EDITAIS = {
    pos: {
      rotulo: "Pós-graduação com duas reservas",
      titulo: "Especialização em Educação Digital", numero: "901/2026", perfil: "Polo Vila Nova",
      ampla: { vagas: 28, item: "item 4.3.1", declarada: false },
      perguntas: ["cor", "pcd"],
      modalidades: [
        cota("pcd", "PcD", "Pessoas com deficiência", ["pcd"], "item 4.2.2", 2),
        cota("ppi", "PPI", "Pessoas pretas, pardas e indígenas", ["ppi"], "item 4.2.1", 10)
      ]
    },
    tecnico: {
      rotulo: "Curso técnico com oito reservas",
      titulo: "Curso Técnico em Edificações", numero: "902/2026", perfil: "Edificações, noite",
      ampla: { vagas: 20, item: "item 2.3", declarada: true },
      perguntas: ["escola", "renda", "pcd", "cor"],
      modalidades: [
        cota("a1ppi", "AA1-PPI", "Escola pública, renda até 1 salário, pessoas pretas, pardas e indígenas", ["escola", "renda", "ppi"], "item 2.3", 6),
        cota("a1q", "AA1-Q", "Escola pública, renda até 1 salário, pessoas quilombolas", ["escola", "renda", "quilombola"], "item 2.3", 1),
        cota("a1pcd", "AA1-PCD", "Escola pública, renda até 1 salário, pessoas com deficiência", ["escola", "renda", "pcd"], "item 2.3", 1),
        cota("a1ep", "AA1-EP", "Escola pública e renda até 1 salário", ["escola", "renda"], "item 2.3", 2),
        cota("a2ppi", "AA2-PPI", "Escola pública, pessoas pretas, pardas e indígenas", ["escola", "ppi"], "item 2.3", 6),
        cota("a2q", "AA2-Q", "Escola pública, pessoas quilombolas", ["escola", "quilombola"], "item 2.3", 1),
        cota("a2pcd", "AA2-PCD", "Escola pública, pessoas com deficiência", ["escola", "pcd"], "item 2.3", 1),
        cota("a2ep", "AA2-EP", "Escola pública", ["escola"], "item 2.3", 2)
      ]
    },
    livre: {
      rotulo: "Curso sem reserva de vagas",
      titulo: "Formação em Acessibilidade", numero: "903/2026", perfil: "Público em geral",
      ampla: { vagas: 60, item: "item 3", declarada: false }, perguntas: [], modalidades: []
    }
  };

  /* respostas: { escola, renda, pcd, ppi, quilombola }, cada uma "sim", "nao" ou "naosei". */
  function avaliar(modalidade, respostas) {
    var falta = [], nao = [], sim = [];
    modalidade.condicoes.forEach(function (c) {
      var r = respostas[c];
      (r === "sim" ? sim : r === "nao" ? nao : falta).push(c);
    });
    return { situacao: nao.length ? "nao" : falta.length ? "falta" : "sim", sim: sim, nao: nao, falta: falta };
  }

  function porSituacao(edital, respostas) {
    var saida = { sim: [], falta: [], nao: [] };
    edital.modalidades.forEach(function (m) {
      var a = avaliar(m, respostas);
      saida[a.situacao].push({ modalidade: m, conta: a });
    });
    return saida;
  }

  /* O quadro do Edital 72/2025, p. 7, tal como desenhado: uma resposta só, com a deficiência antes da cor. */
  function quadroDoEdital(respostas) {
    if (respostas.escola !== "sim") return "ac";
    var base = respostas.renda === "sim" ? "a1" : "a2";
    if (respostas.pcd === "sim") return base + "pcd";
    if (respostas.ppi === "sim") return base + "ppi";
    if (respostas.quilombola === "sim") return base + "q";
    return base + "ep";
  }

  raiz.REGRAS = { CONDICOES: CONDICOES, EDITAIS: EDITAIS, avaliar: avaliar, porSituacao: porSituacao, quadroDoEdital: quadroDoEdital };
  if (typeof module !== "undefined") module.exports = raiz.REGRAS;
})(typeof window === "undefined" ? globalThis : window);
