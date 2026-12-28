/* A central de captação (232): consulta o GPS a cada poucos segundos e desenha o que voltou.

   **O total é sempre o do servidor.** A tela compara a leitura nova com a anterior só para saber o que
   dizer — chegou inscrição, passou da meta —, e nunca soma por conta própria (D-003).

   **Nada de estilo no texto**: a política de conteúdo do GPS recusa `style=""` em silêncio, e uma barra
   de progresso sem largura aparece cheia. A largura vai em `data-largura`, e o script a aplica. */

(function () {
  "use strict";

  const TRES_DIAS = 3 * 24 * 60 * 60 * 1000;
  const SELECOES_POR_PAGINA = 6;
  const OFERTAS_POR_PAGINA = 8;
  const FUSO = "America/Sao_Paulo";

  // ------------------------------------------------------------------ as regras, sem a página

  const inteiro = (n) => new Intl.NumberFormat("pt-BR").format(n);
  const plural = (n, um, varios) => `${inteiro(n)} ${n === 1 ? um : varios}`;
  const comSinal = (n) => (n > 0 ? "+" : n < 0 ? "−" : "") + inteiro(Math.abs(n));

  /** Em que ponto está a procura. O tom de alerta só vale perto do fim (FR-13423). */
  function demanda(recorte, desejadas, perto_do_fim) {
    const { vagas, elegiveis } = recorte;
    if (!vagas) return { tom: "sem-vaga", rotulo: "Não se aplica", frase: "Sem vagas imediatas", meta: 0 };
    const meta = Math.ceil(vagas * desejadas);
    const falta = (alvo) =>
      `${alvo - elegiveis === 1 ? "Falta" : "Faltam"} ${plural(alvo - elegiveis, "inscrição", "inscrições")}`;
    const progresso = Math.max(0, Math.min(100, (100 * elegiveis) / meta));
    const comum = { meta, progresso, cobertura: (100 * vagas) / meta, razao: elegiveis / vagas };
    if (elegiveis < vagas) {
      return {
        ...comum,
        tom: perto_do_fim ? "baixo" : "inicio",
        rotulo: perto_do_fim ? "Abaixo de uma por vaga" : "Em captação",
        frase: `${falta(vagas)} para uma por vaga`,
      };
    }
    if (elegiveis < meta) {
      return { ...comum, tom: "medio", rotulo: "Uma por vaga", frase: `${falta(meta)} para a meta` };
    }
    const acima = elegiveis - meta;
    return {
      ...comum,
      tom: "alto",
      rotulo: "Meta atingida",
      frase: acima ? `${plural(acima, "inscrição", "inscrições")} acima da meta` : "Meta completa",
    };
  }

  /** Uma casa, como na gestão — salvo se arredondar dissesse alcançado o que ainda não foi. */
  function textoDaRazao(razao, desejadas) {
    let valor = Math.round(razao * 10 + 1e-9) / 10;
    if ([1, desejadas].some((alvo) => razao < alvo && valor >= alvo)) valor = Math.floor(razao * 10) / 10;
    return new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 }).format(valor);
  }

  function restante(fim, agora) {
    if (!fim) return "Sem data de término";
    const ms = Math.max(0, Date.parse(fim) - agora);
    const dias = Math.floor(ms / 86400000);
    if (dias) return plural(dias, "dia", "dias");
    const horas = Math.floor(ms / 3600000);
    return horas ? plural(horas, "hora", "horas") : "Última hora";
  }

  const pertoDoFim = (selecao, agora) =>
    selecao.periodo.estado === "encerrado" ||
    (selecao.periodo.estado === "aberto" &&
      selecao.periodo.fim !== null &&
      Date.parse(selecao.periodo.fim) - agora <= TRES_DIAS);

  /** A encerrada fica por 30 dias, e não chega à televisão (233, FR-13506). */
  const acompanhadas = (retrato) =>
    retrato.selecoes.filter((s) => ["aberto", "suspenso", "encerrado"].includes(s.periodo.estado));

  /** O nome que distingue a oferta: um curso em quatro polos tem o mesmo nome nas quatro. */
  const nomeDaOferta = (o) => (o.localidade && !o.nome.includes(o.localidade) ? `${o.nome} · ${o.localidade}` : o.nome);

  /** Os recortes que têm marco: cada oferta e, havendo mais de uma, a seleção. */
  function recortesComMarco(retrato) {
    return acompanhadas(retrato).flatMap((selecao) => {
      const edital = `Edital ${selecao.numero}/${selecao.ano}`;
      const ofertas = selecao.ofertas.map((o) => ({ chave: `o:${selecao.id}:${o.id}`, recorte: o, onde: `${nomeDaOferta(o)} · ${edital}` }));
      if (ofertas.length < 2) return ofertas;
      return [...ofertas, { chave: `s:${selecao.id}`, recorte: selecao, onde: `${edital} · ${selecao.titulo}` }];
    });
  }

  function marcosDe({ chave, recorte, onde }, desejadas) {
    const { vagas, elegiveis } = recorte;
    if (!vagas) return [];
    return [
      { chave: `${chave}:vaga`, alvo: vagas, tipo: "vaga", titulo: "Uma inscrição para cada vaga!" },
      { chave: `${chave}:meta`, alvo: Math.ceil(vagas * desejadas), tipo: "meta", titulo: "Meta alcançada!" },
    ]
      .filter((marco) => elegiveis >= marco.alvo)
      .map((marco) => ({ ...marco, onde, inscricoes: elegiveis }));
  }

  const marcosAlcancados = (retrato) =>
    recortesComMarco(retrato).flatMap((r) => marcosDe(r, retrato.inscricoes_por_vaga_desejadas));

  /** O que mudou para dizer: as ofertas que subiram e os marcos que as inscrições acabaram de alcançar
      (FR-13422). A que desceu não está aqui: cancelamento corrige o número em silêncio.

      **O marco exige inscrição nova.** O Edital que volta à lista e a Retificação que reduz as vagas
      também deixam o alvo para trás, e ali não há o que comemorar. */
  function comparar(anterior, novo, comemorados) {
    const eram = new Map(recortesComMarco(anterior).map((r) => [r.chave, r.recorte]));
    const marcos = recortesComMarco(novo).flatMap((r) => {
      const era = eram.get(r.chave);
      if (!era || r.recorte.inscricoes <= era.inscricoes) return [];
      return marcosDe(r, novo.inscricoes_por_vaga_desejadas).filter((m) => era.elegiveis < m.alvo && !comemorados.has(m.chave));
    });
    const antes = new Map(
      anterior.selecoes.flatMap((s) => s.ofertas.map((o) => [`${s.id}:${o.id}`, o.inscricoes])),
    );
    const chegadas = acompanhadas(novo).flatMap((selecao) =>
      selecao.ofertas
        .filter((o) => antes.has(`${selecao.id}:${o.id}`) && o.inscricoes > antes.get(`${selecao.id}:${o.id}`))
        .map((o) => ({ selecao, oferta: o, quantas: o.inscricoes - antes.get(`${selecao.id}:${o.id}`) })),
    );
    return { chegadas, marcos };
  }

  /** As telas do rodízio, na ordem: as páginas do conjunto e, de cada aberta, ela e as ofertas. */
  function vistasDoRodizio(retrato) {
    const paginas = (n, porPagina) => [...Array(Math.max(1, Math.ceil(n / porPagina))).keys()];
    const todas = acompanhadas(retrato);
    const vistas = paginas(todas.length, SELECOES_POR_PAGINA).map((pagina) => ({ nivel: "geral", pagina }));
    for (const s of todas.filter((x) => x.periodo.estado !== "suspenso")) {
      for (const pagina of paginas(s.ofertas.length, OFERTAS_POR_PAGINA)) vistas.push({ nivel: "selecao", selecao: s.id, pagina });
      if (s.ofertas.length > 1) for (const o of s.ofertas) vistas.push({ nivel: "oferta", selecao: s.id, oferta: o.id, pagina: 0 });
    }
    return vistas;
  }

  const diaLocal = (instante) => new Intl.DateTimeFormat("en-CA", { timeZone: FUSO }).format(new Date(instante));

  /** O saldo de todo dia, da abertura até hoje: dia sem movimento repete o anterior, e não some. */
  function curvaDosDias(porDia, inicio, agora) {
    const hoje = diaLocal(agora);
    const saldos = new Map(porDia.map((p) => [p.dia, p.saldo]));
    const primeiro = [inicio ? diaLocal(inicio) : hoje, ...saldos.keys(), hoje].sort()[0];
    const pontos = [];
    let saldo = 0;
    for (let t = Date.parse(`${primeiro}T12:00:00Z`); ; t += 86400000) {
      const dia = new Date(t).toISOString().slice(0, 10);
      if (dia > hoje) break;
      saldo = saldos.get(dia) ?? saldo;
      pontos.push({ rotulo: `${dia.slice(8, 10)}/${dia.slice(5, 7)}`, valor: saldo });
    }
    return pontos;
  }

  /** Uma barra por hora de hoje, da primeira com movimento até a atual. */
  function barrasDeHoje(porHora, agora) {
    if (!porHora.length) return [];
    const atual = Number(new Intl.DateTimeFormat("pt-BR", { hour: "2-digit", hourCycle: "h23", timeZone: FUSO }).format(new Date(agora)));
    const saldos = new Map(porHora.map((p) => [p.hora, p.saldo]));
    const barras = [];
    for (let hora = Math.min(...saldos.keys()); hora <= Math.max(atual, ...saldos.keys()); hora++) {
      barras.push({ rotulo: `${hora}h`, valor: saldos.get(hora) ?? 0, parcial: hora === atual });
    }
    return barras;
  }

  const regras = {
    barrasDeHoje, comparar, curvaDosDias, demanda, marcosAlcancados, nomeDaOferta, pertoDoFim, restante, textoDaRazao, vistasDoRodizio,
  };
  if (typeof module === "object" && module.exports) {
    module.exports = regras;
    return;
  }

  // ---------------------------------------------------------------------------------- a página

  const CONSULTA = 10000;
  const LIMITE_DA_CONSULTA = 15000;
  // Depois disto sem leitura, a volta não comemora o que chegou no intervalo (FR-13421).
  const SILENCIO_NA_VOLTA = 60000;
  const RODIZIO = 15000;

  const $ = (id) => document.getElementById(id);
  const pagina = document.body.dataset;
  const conteudo = $("conteudo");

  let retrato = null;
  let ultimaLeitura = 0;
  let falhou = false;
  // Quanto o relógio do GPS está à frente do desta máquina: a televisão costuma estar errada.
  let adiantado = 0;
  let vista = { nivel: "geral", pagina: 0 };
  let grafico = "dias";
  let rodizioAte = null;
  const comemorados = new Set();
  const fila = [];

  const agora = () => Date.now() + adiantado;
  const formato = (opcoes) => new Intl.DateTimeFormat("pt-BR", { timeZone: FUSO, ...opcoes });
  const emHoras = formato({ hour: "2-digit", minute: "2-digit", second: "2-digit" });
  const emDia = formato({ day: "2-digit", month: "2-digit" });
  const emData = formato({ day: "2-digit", month: "long", year: "numeric" });

  const texto = (valor) =>
    String(valor ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

  const aSelecao = () => retrato.selecoes.find((s) => s.id === vista.selecao);
  const aOferta = () => aSelecao()?.ofertas.find((o) => o.id === vista.oferta);

  const ESTADOS = { aberto: "Inscrições abertas", suspenso: "Inscrições suspensas" };
  const estadoDe = (selecao) => ESTADOS[selecao.periodo.estado] ?? "Inscrições encerradas";

  const vagasEmTexto = (r) =>
    r.vagas ? inteiro(r.vagas) + (r.cadastro_de_reserva ? " + CR" : "") : r.cadastro_de_reserva ? "Cadastro de reserva" : "—";
  const notaDasVagas = (r) =>
    !r.vagas ? "Sem vagas imediatas" : r.cadastro_de_reserva ? "Imediatas + cadastro de reserva" : "Imediatas";

  function barra(d) {
    if (d.tom === "sem-vaga") return "";
    return `<span class="barra" aria-hidden="true"><i data-largura="${d.progresso}"></i><b data-esquerda="${d.cobertura}"></b></span>`;
  }

  function celulaDaDemanda(recorte, selecao) {
    const d = demanda(recorte, retrato.inscricoes_por_vaga_desejadas, pertoDoFim(selecao, agora()));
    return `<span class="demanda tom-${d.tom}"><strong>${d.rotulo}</strong><small>${d.frase}</small>${barra(d)}</span>`;
  }

  function numero(rotulo, valor, nota, classe = "") {
    return `<div class="numero ${classe}"><h2>${rotulo}</h2><strong>${valor}</strong><small>${nota}</small></div>`;
  }

  const paginador = (atual, total, alvo) =>
    total < 2
      ? ""
      : `<div class="paginador"><button id="${alvo}-antes" data-pagina="${atual - 1}" ${atual ? "" : "disabled"} aria-label="Página anterior">‹</button>` +
        `<span>${atual + 1} de ${total}</span>` +
        `<button id="${alvo}-depois" data-pagina="${atual + 1}" ${atual + 1 < total ? "" : "disabled"} aria-label="Próxima página">›</button></div>`;

  // --- O conjunto

  function prazoEmTexto({ periodo }) {
    if (periodo.estado === "suspenso") return "sem prazo correndo";
    // O período cancelado encerra antes da data que o Edital dizia: "encerradas em" e o futuro não se dizem.
    if (!periodo.fim || (periodo.estado === "encerrado" && Date.parse(periodo.fim) > agora())) return "";
    return `${periodo.estado === "aberto" ? "até" : "encerradas em"} ${emDia.format(new Date(periodo.fim))}`;
  }

  function linhaDaSelecao(s) {
    const aberta = s.periodo.estado === "aberto";
    const tom = demanda(s, retrato.inscricoes_por_vaga_desejadas, pertoDoFim(s, agora())).tom;
    return (
      `<button class="selecao tom-${tom}" id="selecao-${s.id}" data-selecao="${s.id}">` +
      `<span class="de-que"><small>Edital ${texto(s.numero)}/${s.ano} · ${texto(s.unidade)} · ${plural(s.ofertas.length, "oferta", "ofertas")}` +
      (aberta ? "" : ` <em class="selo">${s.periodo.estado === "suspenso" ? "Suspensas" : "Encerradas"}</em>`) +
      `</small><strong>${texto(s.titulo)}</strong></span>` +
      `<strong class="inscricoes">${inteiro(s.inscricoes)}</strong>` +
      `<strong>${comSinal(s.hoje)}</strong>` +
      `<strong class="${s.vagas ? "" : "por-extenso"}">${vagasEmTexto(s)}</strong>` +
      celulaDaDemanda(s, s) +
      `<span class="prazo ${aberta && pertoDoFim(s, agora()) ? "perto" : ""}"><strong>${aberta ? restante(s.periodo.fim, agora()) : "—"}</strong>` +
      `<small>${prazoEmTexto(s)}</small></span>` +
      `</button>`
    );
  }

  const notaDasAbertas = (t) =>
    [t.suspensas && plural(t.suspensas, "suspensa", "suspensas"), t.encerradas && plural(t.encerradas, "encerrada", "encerradas")]
      .filter(Boolean)
      .join(" · ") || "Inscrições em andamento";

  function aGeral() {
    const t = retrato.totais;
    const todas = acompanhadas(retrato);
    const paginas = Math.max(1, Math.ceil(todas.length / SELECOES_POR_PAGINA));
    vista.pagina = Math.min(vista.pagina, paginas - 1);
    const lugar = t.territorio;
    const resumo =
      `<section class="painel resumo">` +
      numero("Inscrições enviadas", inteiro(t.inscricoes), `<b>${comSinal(t.hoje)} hoje</b>`, "protagonista") +
      numero("Seleções abertas", inteiro(t.abertas), notaDasAbertas(t)) +
      numero("Vagas imediatas", inteiro(t.vagas), t.cadastro_de_reserva ? "E cadastro de reserva" : "Oferta publicada") +
      (t.selecoes_com_municipio
        ? numero(
            "Municípios alcançados",
            lugar.omitido ? "—" : inteiro(lugar.municipios_alcancados),
            `Informados em ${inteiro(t.selecoes_com_municipio)} de ${plural(t.selecoes, "seleção", "seleções")}`,
          )
        : numero("Ofertas", inteiro(todas.reduce((n, s) => n + s.ofertas.length, 0)), "Cursos, polos e turmas")) +
      `</section>`;
    const proximas = proximasAberturas();
    if (!todas.length) return resumo + `<section class="painel vazio"><h2>Nenhuma seleção recebe inscrições agora.</h2>${proximas}</section>`;
    const inicio = vista.pagina * SELECOES_POR_PAGINA;
    return (
      resumo +
      `<section class="lista"><header class="cabecalho"><span>Seleção</span><span>Inscrições</span><span>Hoje</span><span>Vagas</span>` +
      `<span>Procura</span><span>Prazo</span></header>` +
      todas.slice(inicio, inicio + SELECOES_POR_PAGINA).map(linhaDaSelecao).join("") +
      `</section>` +
      `<div class="abaixo-da-lista">${legenda()}${paginador(vista.pagina, paginas, "selecoes")}</div>${proximas}`
    );
  }

  function legenda() {
    const meta = inteiro(retrato.inscricoes_por_vaga_desejadas);
    return (
      `<p class="legenda"><span class="tom-inicio">Menos de 1 por vaga</span><span class="tom-medio">De 1 a menos de ${meta}</span>` +
      `<span class="tom-alto">${meta} ou mais por vaga</span><span class="tom-baixo">Menos de 1, nos últimos 3 dias</span></p>`
    );
  }

  /** As que ainda vão abrir, à parte e sempre (FR-13400); pelo número, para caber numa linha. */
  function proximasAberturas() {
    const futuras = retrato.selecoes
      .filter((s) => s.periodo.estado === "futuro")
      .sort((a, b) => Date.parse(a.periodo.inicio) - Date.parse(b.periodo.inicio));
    if (!futuras.length) return "";
    const ditas = futuras
      .slice(0, 4)
      .map((s) => `Edital ${texto(s.numero)}/${s.ano}, em ${emDia.format(new Date(s.periodo.inicio))}`);
    if (futuras.length > 4) ditas.push(`e mais ${inteiro(futuras.length - 4)}`);
    return `<p class="proximas"><b>Abrem em breve:</b> ${ditas.join(" · ")}</p>`;
  }

  // --- Uma seleção, ou uma oferta

  function resumoDoRecorte(selecao, recorte, daOferta) {
    const d = demanda(recorte, retrato.inscricoes_por_vaga_desejadas, pertoDoFim(selecao, agora()));
    const aberta = selecao.periodo.estado === "aberto";
    const procura =
      d.tom === "sem-vaga"
        ? numero("Procura por vaga", '<span class="por-extenso">Não se aplica</span>', "Sem vagas imediatas")
        : `<div class="numero procura tom-${d.tom}"><h2>Procura por vaga</h2><strong>${textoDaRazao(d.razao, retrato.inscricoes_por_vaga_desejadas)}</strong>` +
          `${barra(d)}<small>${d.frase}${recorte.elegiveis === recorte.inscricoes ? "" : ` · ${inteiro(recorte.elegiveis)} em ofertas com vaga imediata`}</small></div>`;
    return (
      `<section class="painel resumo">` +
      numero("Inscrições enviadas", inteiro(recorte.inscricoes), `<b>${comSinal(recorte.hoje)} hoje</b> ${daOferta ? "nesta oferta" : "neste edital"}`, "protagonista") +
      numero("Vagas", recorte.vagas ? vagasEmTexto(recorte) : `<span class="por-extenso">${vagasEmTexto(recorte)}</span>`, notaDasVagas(recorte)) +
      numero(
        "Prazo",
        `<span class="${aberta ? "" : "por-extenso"}">${aberta ? restante(selecao.periodo.fim, agora()) : estadoDe(selecao)}</span>`,
        aberta ? (selecao.periodo.fim ? `Até ${emDia.format(new Date(selecao.periodo.fim))}` : "") : "O total continua valendo",
      ) +
      procura +
      `</section>`
    );
  }

  function painelDasOfertas(selecao) {
    const paginas = Math.ceil(selecao.ofertas.length / OFERTAS_POR_PAGINA);
    vista.pagina = Math.min(vista.pagina, paginas - 1);
    const inicio = vista.pagina * OFERTAS_POR_PAGINA;
    const polos = selecao.ofertas.every((o) => o.nome.startsWith("Polo "));
    return (
      `<section class="painel ofertas"><header><h2>Inscrições por ${polos ? "polo" : "oferta"}</h2>${paginador(vista.pagina, paginas, "ofertas")}</header>` +
      `<div class="cabecalho"><span>${polos ? "Polo" : "Curso ou oferta"}</span><span>Inscrições</span><span>Vagas</span><span>Procura</span></div>` +
      selecao.ofertas
        .slice(inicio, inicio + OFERTAS_POR_PAGINA)
        .map((o) => {
          const tom = demanda(o, retrato.inscricoes_por_vaga_desejadas, pertoDoFim(selecao, agora())).tom;
          return (
            `<button class="oferta tom-${tom}" id="oferta-${o.id}" data-selecao="${selecao.id}" data-oferta="${o.id}">` +
            `<span class="de-que"><strong>${texto(o.nome)}</strong>${o.localidade ? `<small>${texto(o.localidade)}</small>` : ""}</span>` +
            `<strong class="inscricoes">${inteiro(o.inscricoes)}</strong><strong>${o.vagas ? vagasEmTexto(o) : "CR"}</strong>${celulaDaDemanda(o, selecao)}</button>`
          );
        })
        .join("") +
      `</section>`
    );
  }

  const comDistribuicao = (recorte) => recorte.territorio !== null && !recorte.territorio.omitido;

  function painelDoMapa(recorte) {
    const t = recorte.territorio;
    const maiores = t.municipios.slice(0, 6);
    const maior = maiores[0]?.inscricoes ?? 1;
    const linhas = [
      ["Outras localidades", t.outras_localidades],
      ["Fora do Brasil", t.fora_do_brasil],
      ["Prefere não informar", t.prefere_nao_informar],
      ["Não identificado", t.nao_identificado],
    ].filter(([, n]) => n);
    return (
      `<section class="painel territorio"><header><h2>De onde vêm</h2><p><strong>${inteiro(t.municipios_alcancados)}</strong> ` +
      `${t.municipios_alcancados === 1 ? "município" : "municípios"}</p></header><div class="mapa" id="lugar-do-mapa"></div><div class="lugares">` +
      (maiores.length
        ? maiores
            .map((m) => `<p><span>${texto(m.nome)}/${texto(m.uf)}</span><b>${inteiro(m.inscricoes)}</b><i class="barra"><i data-largura="${(100 * m.inscricoes) / maior}"></i></i></p>`)
            .join("")
        : "<p>Nenhum município com 5 inscrições ou mais.</p>") +
      linhas.map(([nome, n]) => `<p class="resto"><span>${nome}</span><b>${inteiro(n)}</b></p>`).join("") +
      `<small>Município com menos de 5 inscrições não é nomeado.</small></div></section>`
    );
  }

  function pintarMapa(recorte) {
    const lugar = $("lugar-do-mapa");
    if (!lugar) return;
    lugar.append($("modelo-do-mapa").content.cloneNode(true));
    for (const m of recorte.territorio.municipios) {
      const area = lugar.querySelector(`#mun-${CSS.escape(m.codigo)}`);
      if (!area) continue;
      area.classList.add(m.inscricoes >= 50 ? "faixa-4" : m.inscricoes >= 20 ? "faixa-3" : m.inscricoes >= 10 ? "faixa-2" : "faixa-1");
      area.querySelector("title").textContent = `${m.nome}: ${plural(m.inscricoes, "inscrição", "inscrições")}`;
    }
  }

  const TITULOS = { dias: "Evolução das inscrições", hoje: "Inscrições de hoje" };
  const painelDoGrafico = (modo, alternativa) =>
    `<section class="painel evolucao"><header><h2>${TITULOS[modo]}</h2>` +
    (alternativa
      ? `<div role="group" aria-label="Período do gráfico"><button id="grafico-dias" data-grafico="dias" aria-pressed="${modo === "dias"}">Desde a abertura</button>` +
        `<button id="grafico-hoje" data-grafico="hoje" aria-pressed="${modo === "hoje"}">Hoje</button></div>`
      : "") +
    `</header><div class="grafico" data-modo="${modo}"></div></section>`;

  function aSelecaoInteira(selecao) {
    if (selecao.ofertas.length === 1) return umaOferta(selecao, selecao, false);
    const ao_lado = comDistribuicao(selecao) ? painelDoMapa(selecao) : painelDoGrafico(grafico, true);
    return resumoDoRecorte(selecao, selecao, false) + `<div class="dois">${painelDasOfertas(selecao)}${ao_lado}</div>`;
  }

  /** Com mapa, os dois gráficos se alternam no mesmo lugar; sem ele, cada um tem o seu (FR-13426). */
  function umaOferta(selecao, recorte, daOferta = true) {
    const paineis = comDistribuicao(recorte)
      ? painelDoGrafico(grafico, true) + painelDoMapa(recorte)
      : painelDoGrafico("dias") + painelDoGrafico("hoje");
    return resumoDoRecorte(selecao, recorte, daOferta) + `<div class="dois">${paineis}</div>`;
  }

  // --- O gráfico, em SVG: atributo de forma não é estilo, e a política de conteúdo o aceita

  /** Passa por todo ponto e nunca sobe além de um: a curva não inventa pico nem vale. */
  function caminhoSuave(p) {
    if (p.length < 2) return "";
    const inclinacao = p.slice(1).map((b, i) => (b.y - p[i].y) / (b.x - p[i].x));
    const tangente = p.map((_, i) => {
      if (i === 0) return inclinacao[0];
      if (i === p.length - 1) return inclinacao[i - 1];
      const [a, b] = [inclinacao[i - 1], inclinacao[i]];
      return a * b <= 0 ? 0 : (2 * a * b) / (a + b);
    });
    return p.slice(1).reduce((d, b, i) => {
      const a = p[i];
      const dx = (b.x - a.x) / 3;
      return `${d}C${a.x + dx},${a.y + tangente[i] * dx} ${b.x - dx},${b.y - tangente[i + 1] * dx} ${b.x},${b.y}`;
    }, `M${p[0].x},${p[0].y}`);
  }

  function desenharGrafico(lugar, selecao, recorte) {
    const { width: w, height: h } = lugar.getBoundingClientRect();
    if (w < 80 || h < 60) return;
    const dias = lugar.dataset.modo === "dias";
    const pontos = dias ? curvaDosDias(recorte.por_dia, selecao.periodo.inicio, agora()) : barrasDeHoje(recorte.por_hora, agora());
    if (!pontos.length) {
      lugar.innerHTML = "<p>Nenhuma inscrição hoje, até agora.</p>";
      return;
    }
    const letra = Number.parseFloat(getComputedStyle(lugar).fontSize);
    const maximo = Math.max(4, ...pontos.map((p) => p.valor));
    const minimo = Math.min(0, ...pontos.map((p) => p.valor));
    const ordem = 10 ** Math.floor(Math.log10((maximo - minimo) / 4 || 1));
    const passo = Math.max(1, ordem * [1, 2, 5, 10].find((v) => v * ordem >= (maximo - minimo) / 4));
    const topo = Math.ceil((maximo * 1.08) / passo) * passo;
    const base = Math.floor(minimo / passo) * passo;
    const esquerda = letra * (inteiro(topo).length * 0.6 + 1);
    const direita = w - letra * 1.5;
    const fundo = h - letra * 2;
    const y = (v) => fundo - ((fundo - letra) * (v - base)) / (topo - base);
    let d = "";
    for (let v = base; v <= topo; v += passo) {
      d += `<line x1="${esquerda}" x2="${direita}" y1="${y(v)}" y2="${y(v)}"/><text class="eixo-y" x="${esquerda - letra * 0.6}" y="${y(v)}">${inteiro(v)}</text>`;
    }
    const cada = Math.max(1, Math.ceil(pontos.length / 7));
    // O penúltimo rótulo cai quando ficaria em cima do último, que é o que mais se procura.
    const rotulado = (i) => i === pontos.length - 1 || (i % cada === 0 && pontos.length - 1 - i >= cada);
    if (dias) {
      const largura = direita - esquerda;
      const p = pontos.map((q, i) => ({ x: pontos.length > 1 ? esquerda + (largura * i) / (pontos.length - 1) : direita, y: y(q.valor) }));
      const linha = caminhoSuave(p);
      const fim = p[p.length - 1];
      if (linha) d += `<path class="area" d="${linha}L${fim.x},${y(0)}L${p[0].x},${y(0)}Z"/><path class="linha" d="${linha}"/>`;
      d += `<circle cx="${fim.x}" cy="${fim.y}" r="${letra * 0.35}"/><text class="valor" x="${fim.x}" y="${fim.y - letra}">${inteiro(pontos[pontos.length - 1].valor)}</text>`;
      pontos.forEach((q, i) => {
        if (rotulado(i)) d += `<text class="eixo-x ${i === pontos.length - 1 ? "ultimo" : ""}" x="${p[i].x}" y="${h - letra * 0.5}">${i === pontos.length - 1 ? "Hoje" : q.rotulo}</text>`;
      });
    } else {
      const vao = (direita - esquerda) / pontos.length;
      const largura = Math.min(vao * 0.62, letra * 4);
      pontos.forEach((q, i) => {
        const x = esquerda + vao * (i + 0.5);
        if (q.valor) {
          d += `<rect class="${q.parcial ? "parcial" : ""}" x="${x - largura / 2}" width="${largura}" y="${Math.min(y(q.valor), y(0))}" height="${Math.abs(y(q.valor) - y(0))}" rx="4"/>`;
          d += `<text class="valor meio" x="${x}" y="${Math.min(y(q.valor), y(0)) - letra * 0.6}">${comSinal(q.valor)}</text>`;
        }
        if (rotulado(i)) d += `<text class="eixo-x meio" x="${x}" y="${h - letra * 0.5}">${q.parcial ? "Agora" : q.rotulo}</text>`;
      });
    }
    const resumo = dias ? `Inscrições acumuladas: ${inteiro(pontos[pontos.length - 1].valor)}` : `Inscrições de hoje: ${comSinal(recorte.hoje)}`;
    lugar.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${resumo}">${d}</svg>`;
  }

  // --- A tela inteira

  function irPara(nova, porGesto = true) {
    if (porGesto && rodizioAte !== null) alternarRodizio(false);
    vista = { pagina: 0, ...nova };
    grafico = "dias";
    desenhar();
  }

  function desenharTitulo() {
    const selecao = vista.nivel === "geral" ? null : aSelecao();
    const oferta = vista.nivel === "oferta" ? aOferta() : null;
    const edital = selecao && `Edital ${texto(selecao.numero)}/${selecao.ano}`;
    const trilha = [selecao ? '<button id="trilha-geral" data-geral>Seleções</button>' : "<span>Visão geral</span>"];
    if (selecao) trilha.push(oferta ? `<button id="trilha-selecao" data-selecao="${selecao.id}">${edital}</button>` : `<span>${edital}</span>`);
    if (oferta) trilha.push(`<span>${texto(nomeDaOferta(oferta))}</span>`);
    $("trilha").innerHTML = trilha.join(" › ");
    const titulo = (oferta && nomeDaOferta(oferta)) ?? selecao?.titulo ?? "Seleções em andamento";
    $("titulo").textContent = titulo;
    $("titulo").classList.toggle("longo", titulo.length > 70);
    $("subtitulo").textContent = oferta
      ? `${selecao.titulo} · ${estadoDe(selecao)}`
      : selecao
        ? `${selecao.unidade} · ${estadoDe(selecao)}`
        : "Cada inscrição é alguém que decidiu estudar.";
  }

  function desenharFonte() {
    const parado = falhou || !retrato;
    $("estado").classList.toggle("parado", parado);
    $("estado-texto").textContent = !retrato ? "Conectando ao GPS" : falhou ? "Sem resposta do GPS" : "Ao vivo";
    const faltam = retrato?.nao_encontrados.length ? ` · Não encontrado: ${retrato.nao_encontrados.join(", ")}` : "";
    $("fonte").textContent = retrato
      ? `Inscrições enviadas e não canceladas · última leitura do GPS às ${emHoras.format(new Date(retrato.lido_em))}${faltam}`
      : "";
  }

  function desenhar() {
    desenharFonte();
    if (!retrato) return;
    if (vista.nivel !== "geral" && !acompanhadas(retrato).some((s) => s.id === vista.selecao)) vista = { nivel: "geral", pagina: 0 };
    if (vista.nivel === "oferta" && !aOferta()) vista = { ...vista, nivel: "selecao" };
    const foco = document.activeElement?.id;
    const selecao = vista.nivel === "geral" ? null : aSelecao();
    const recorte = vista.nivel === "oferta" ? aOferta() : selecao;
    conteudo.innerHTML = !selecao ? aGeral() : vista.nivel === "oferta" ? umaOferta(selecao, recorte) : aSelecaoInteira(selecao);
    for (const el of conteudo.querySelectorAll("[data-largura]")) el.style.width = `${el.dataset.largura}%`;
    for (const el of conteudo.querySelectorAll("[data-esquerda]")) el.style.left = `${el.dataset.esquerda}%`;
    if (recorte) {
      pintarMapa(recorte);
      for (const lugar of conteudo.querySelectorAll(".grafico")) desenharGrafico(lugar, selecao, recorte);
    }
    desenharTitulo();
    if (rodizioAte !== null) $("posicao").textContent = `${ondeEstou() + 1} de ${vistasDoRodizio(retrato).length}`;
    // A consulta redesenha tudo: sem isto, quem usa o teclado perderia o lugar a cada dez segundos.
    if (foco && !document.activeElement?.id) $(foco)?.focus();
  }

  // --- As mensagens

  let sumirAviso;
  function avisar(chegadas) {
    const total = chegadas.reduce((n, c) => n + c.quantas, 0);
    const [primeira] = chegadas;
    $("aviso-titulo").textContent = total === 1 ? "Nova inscrição enviada" : `${inteiro(total)} novas inscrições enviadas`;
    $("aviso-onde").textContent =
      chegadas.length === 1
        ? `${nomeDaOferta(primeira.oferta)} · Edital ${primeira.selecao.numero}/${primeira.selecao.ano}`
        : `Em ${inteiro(chegadas.length)} ofertas`;
    $("aviso-total").textContent = inteiro(chegadas.length === 1 ? primeira.oferta.inscricoes : retrato.totais.inscricoes);
    $("aviso-de-que").textContent = chegadas.length === 1 ? "nesta oferta" : "no total";
    $("aviso").classList.add("visivel");
    clearTimeout(sumirAviso);
    sumirAviso = setTimeout(() => $("aviso").classList.remove("visivel"), 4000);
    tocar("inscricao");
  }

  let fechar;
  const comemorando = () => !$("marco").hidden;
  function comemorar() {
    clearTimeout(fechar);
    const marco = fila.shift();
    $("marco").hidden = !marco;
    if (!marco) return;
    $("aviso").classList.remove("visivel");
    $("marco").dataset.tipo = marco.tipo;
    $("marco-titulo").textContent = marco.titulo;
    $("marco-quantas").textContent = plural(marco.inscricoes, "inscrição enviada", "inscrições enviadas");
    $("marco-onde").textContent = marco.onde;
    fechar = setTimeout(comemorar, marco.tipo === "meta" ? 7000 : 5000);
    tocar(marco.tipo === "meta" ? "meta" : "inscricao");
  }

  // --- O som, que o navegador só libera depois de um gesto

  let audio = null;
  const sons = {};
  async function alternarSom() {
    const ligar = $("som").getAttribute("aria-pressed") !== "true";
    try {
      if (ligar && !audio) {
        audio = new AudioContext();
        for (const nome of ["inscricao", "meta"]) {
          const resposta = await fetch(pagina[nome === "meta" ? "somDaMeta" : "somDaInscricao"]);
          sons[nome] = await audio.decodeAudioData(await resposta.arrayBuffer());
        }
      }
      await audio?.[ligar ? "resume" : "suspend"]();
    } catch {
      audio = null;
      return;
    }
    $("som").setAttribute("aria-pressed", String(ligar));
    $("som").textContent = ligar ? "Som ligado" : "Ligar o som";
    if (ligar) tocar("inscricao");
  }

  function tocar(nome) {
    if (audio?.state !== "running" || !sons[nome]) return;
    const fonte = audio.createBufferSource();
    fonte.buffer = sons[nome];
    fonte.connect(audio.destination);
    fonte.start();
  }

  // --- O rodízio

  const mesmaVista = (a, b) => a.nivel === b.nivel && a.selecao === b.selecao && a.oferta === b.oferta && a.pagina === b.pagina;
  const ondeEstou = () => Math.max(0, vistasDoRodizio(retrato).findIndex((v) => mesmaVista(v, vista)));

  function alternarRodizio(ligar) {
    rodizioAte = ligar ? Date.now() + RODIZIO : null;
    $("rodizio").setAttribute("aria-pressed", String(ligar));
    $("rodizio").textContent = ligar ? "Parar o rodízio" : "Rodízio";
    $("posicao").hidden = !ligar;
    if (ligar && retrato) desenhar();
  }

  function avancar() {
    rodizioAte = Date.now() + RODIZIO;
    const vistas = vistasDoRodizio(retrato);
    irPara(vistas[(ondeEstou() + 1) % vistas.length], false);
  }

  // --- A consulta

  function receber(novo) {
    if (novo.versao !== pagina.versao) {
      location.reload();
      return;
    }
    const anterior = retrato;
    const emSilencio = !anterior || Date.now() - ultimaLeitura > SILENCIO_NA_VOLTA;
    adiantado = Date.parse(novo.lido_em) - Date.now();
    retrato = novo;
    ultimaLeitura = Date.now();
    falhou = false;
    const { chegadas, marcos } = emSilencio ? { chegadas: [], marcos: [] } : comparar(anterior, novo, comemorados);
    for (const marco of marcosAlcancados(novo)) comemorados.add(marco.chave);
    // Quem foi convidado para um Edital só já chega nele.
    if (!anterior && "convidado" in pagina && rodizioAte === null && acompanhadas(novo).length === 1) {
      vista = { nivel: "selecao", selecao: acompanhadas(novo)[0].id, pagina: 0 };
    }
    desenhar();
    fila.push(...marcos);
    if (marcos.length && !comemorando()) comemorar();
    else if (chegadas.length && !comemorando()) avisar(chegadas);
  }

  async function consultar() {
    // `AbortSignal.timeout` faria o mesmo, e falta no navegador de muita televisão (FR-13429).
    const limite = new AbortController();
    const desistir = setTimeout(() => limite.abort(), LIMITE_DA_CONSULTA);
    try {
      const resposta = await fetch(pagina.dados + location.search, {
        cache: "no-store",
        signal: limite.signal,
        // A tela aberta não é a pessoa trabalhando: a consulta não prolonga a sessão (FR-13446).
        headers: { "Requisicao-Automatica": "1" },
      });
      // A sessão venceu ou a chave mudou: a página sabe pedir o que falta (EC-10).
      if (resposta.status === 403) return location.reload();
      if (!resposta.ok) throw new Error(String(resposta.status));
      receber(await resposta.json());
    } catch (erro) {
      falhou = true;
      desenharFonte();
      console.warn("central: sem resposta do GPS", erro);
    } finally {
      clearTimeout(desistir);
    }
    setTimeout(consultar, CONSULTA);
  }

  document.addEventListener("click", (evento) => {
    const botao = evento.target.closest("button");
    if (!botao) return;
    const dados = botao.dataset;
    if ("geral" in dados) irPara({ nivel: "geral" });
    else if (dados.oferta) irPara({ nivel: "oferta", selecao: dados.selecao, oferta: dados.oferta });
    else if (dados.selecao) irPara({ nivel: "selecao", selecao: dados.selecao });
    else if (dados.pagina) irPara({ ...vista, pagina: Number(dados.pagina) });
    else if (dados.grafico) {
      grafico = dados.grafico;
      desenhar();
    }
  });
  $("rodizio").addEventListener("click", () => alternarRodizio(rodizioAte === null));
  $("som").addEventListener("click", alternarSom);
  $("tela-cheia").addEventListener("click", () =>
    document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen(),
  );
  $("marco-fechar").addEventListener("click", comemorar);
  new ResizeObserver(() => retrato && vista.nivel !== "geral" && desenhar()).observe(conteudo);

  function acertarRelogio() {
    $("hora").textContent = emHoras.format(new Date(agora()));
    $("data").textContent = emData.format(new Date(agora()));
  }

  acertarRelogio();
  setInterval(() => {
    acertarRelogio();
    if (rodizioAte !== null && retrato && Date.now() >= rodizioAte && !comemorando()) avancar();
  }, 1000);

  // O da TV vem do link dela (234); no endereço, serve a quem abre a central de outro jeito.
  alternarRodizio("rodizio" in pagina || new URLSearchParams(location.search).has("rodizio"));
  consultar();
})();
