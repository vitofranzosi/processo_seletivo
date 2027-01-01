/* O protótipo: as telas da digitalização. Nada é enviado, e nenhuma imagem passa por endereço `blob:`
   dentro da página, que a política do portal recusa: tudo é desenhado em `canvas`. */
import { abrirCamera, ERROS } from "./camera.js";
import { montarPdf } from "./pdf.js";

const em = (id) => document.getElementById(id);
const mb = (n) =>
  (n / 1e6).toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + " MB";
const MANDADO = 30000,
  LIMITE = 10 * 1024 * 1024; // o limite do portal (`009`, FR-046)
let paginas = [],
  atual = null,
  trocando = null,
  camera = null,
  ligado = null,
  vez = 0,
  endereco = null;
const medidas = {
  navegador: navigator.userAgent,
  memoriaGB: navigator.deviceMemory || null,
  nucleos: navigator.hardwareConcurrency,
  seguro: isSecureContext,
  fotos: [],
};

/* --- O trabalhador ----------------------------------------------------------------------------- */
function trabalhar(acao, dados, levar = []) {
  if (!ligado) {
    const w = new Worker(new URL("./trabalhador.js", import.meta.url), { type: "module" });
    ligado = { w, n: 0, espera: new Map() };
    const este = ligado;
    w.onmessage = ({ data }) => {
      const e = este.espera.get(data.id);
      if (!e) return;
      este.espera.delete(data.id);
      clearTimeout(e.prazo);
      data.erro ? e.nao(new Error(data.erro)) : e.sim(data.r);
    };
    w.onerror = () => desligar(new Error("o navegador não abriu o trabalhador"));
  }
  const t = ligado;
  return new Promise((sim, nao) => {
    const id = ++t.n;
    t.espera.set(id, { sim, nao, prazo: setTimeout(() => desligar(new Error("demorou demais")), MANDADO) });
    t.w.postMessage({ id, acao, dados }, levar);
  });
}
function desligar(erro) {
  if (!ligado) return;
  const t = ligado;
  ligado = null;
  t.w.terminate();
  t.espera.forEach((e) => {
    clearTimeout(e.prazo);
    e.nao(erro);
  });
}

/* O modelo desce uma vez, e só para quem vai digitalizar. */
let descendo = null;
async function comModelo() {
  if (ligado && ligado.pronto) return;
  if (!descendo)
    descendo = (async () => {
      const r = await fetch("bibliotecas/doccornernet_lean.bin");
      if (!r.ok) throw new Error("o modelo não chegou");
      const modelo = await r.arrayBuffer(),
        p = await trabalhar("preparar", { modelo }, [modelo]);
      ligado.pronto = true;
      medidas.preparoMs = Math.round(p.ms);
    })().finally(() => {
      descendo = null;
    });
  return descendo;
}

/* --- As telas ---------------------------------------------------------------------------------- */
function mostrar(nome) {
  document.querySelectorAll("[data-tela]").forEach((s) => {
    s.hidden = s.dataset.tela !== nome;
  });
  scrollTo(0, 0);
  const t = document.querySelector(`[data-tela="${nome}"] h1[tabindex]`);
  if (t) t.focus({ preventScroll: true });
}
const voltar = () => {
  vez += 1;
  atual = null;
  mostrar(paginas.length ? "paginas" : "documento");
};
const esperar = (texto) => {
  em("espera").textContent = texto;
  mostrar("espera");
  return ++vez;
};
/* O recado aparece onde a pessoa estava: com páginas prontas, na lista delas, e não no começo. */
const calar = () =>
  document.querySelectorAll(".recusa").forEach((p) => {
    p.textContent = "";
  });
const recusar = (texto) => {
  voltar();
  document.querySelector("[data-tela]:not([hidden]) .recusa").textContent = texto;
};
const abrirImagem = (b) =>
  createImageBitmap(b, { imageOrientation: "from-image" }).catch((e) => {
    if (e instanceof TypeError) return createImageBitmap(b);
    throw e;
  });
const modo = () => document.querySelector("[name=modo]:checked").value;

async function pintar(tela, fonte, maior, giro = 0) {
  const b = await abrirImagem(fonte instanceof Blob ? fonte : new Blob([fonte], { type: "image/jpeg" }));
  const e = Math.min(1, maior / Math.max(b.width, b.height)),
    l = Math.round(b.width * e),
    a = Math.round(b.height * e),
    deitar = giro % 180;
  tela.width = deitar ? a : l;
  tela.height = deitar ? l : a;
  const p = tela.getContext("2d");
  p.imageSmoothingQuality = "high";
  p.translate(tela.width / 2, tela.height / 2);
  p.rotate((giro * Math.PI) / 180);
  p.drawImage(b, -l / 2, -a / 2, l, a);
  p.setTransform(1, 0, 0, 1, 0, 0); // quem desenhar por cima conta do canto, e não do meio
  b.close();
  return tela;
}

const pintarPagina = (tela, pagina, maior) => pintar(tela, pagina.jpeg, maior, pagina.giro);

/* --- Da foto à página -------------------------------------------------------------------------- */
const AVISOS = {
  cortado: "Parte do documento parece ter ficado fora da foto. Fotografe de novo, com a folha inteira.",
  nada: "Não achei as bordas do documento. Confira se ele está inteiro, ou ajuste o recorte.",
  incerto: "Confira se nenhum pedaço do documento ficou de fora.",
  "sem-borda":
    "Uma borda do documento não aparece, e por isso a foto ficou inteira. Veja se a folha está toda na foto. Uma mesa mais escura ajuda.",
  modelo: "O recorte automático não carregou. Ajuste o recorte, ou use a foto inteira.",
  tremida: "A foto parece tremida. Apoie o braço e fotografe de novo.",
  escura: "A foto ficou escura. Um lugar mais claro ajuda.",
  reflexo: "Há um reflexo sobre o documento. Veja se ele esconde alguma parte.",
  longe: "A foto foi tirada de longe. Aproxime para a letra pequena ficar legível.",
  definicao:
    "A câmera ao vivo deste celular tem pouca definição. Se a letra pequena não estiver legível, toque em “Fotografar de novo”: desta vez abre a câmera do aparelho.",
};
function abrirFoto() {
  calar();
  if (modo() === "C") return abrirAoVivo();
  em("foto").value = "";
  em("foto").click();
}

async function abrirAoVivo() {
  const minha = ++vez;
  em("camera").hidden = false;
  fundoParado(true);
  em("orientacao").textContent = "Libere a câmera para fotografar o documento.";
  em("cancelar-camera").focus();
  comModelo().catch((e) => {
    medidas.semModelo = e.message;
  });
  try {
    await abrirCamera({
      aoAbrir: (c) => {
        if (vez === minha) camera = c;
        else c.fechar();
      },
      video: em("video"),
      marca: em("marca"),
      trabalhar,
      medidas,
      dizer: (t) => {
        em("orientacao").textContent = t;
      },
      aoFotografar: (foto, origem) => {
        fecharCamera();
        receber(foto, origem);
      },
    });
  } catch (erro) {
    if (vez === minha) {
      fecharCamera();
      medidas.erroDaCamera = erro.name;
      recusar(ERROS[erro.name] || "A câmera não abriu. Use uma foto ou um PDF.");
      oferecerFoto();
    }
  }
}
function fecharCamera() {
  if (camera) camera.fechar();
  camera = null;
  em("camera").hidden = true;
  fundoParado(false);
}
/* Com a câmera aberta, o Tab e o leitor de tela não alcançam o que está atrás dela. */
const fundoParado = (sim) => {
  document.querySelector("main").inert = sim;
};
const oferecerFoto = () => {
  document.querySelector("[name=modo][value=B]").checked = true;
};

async function receber(foto, origem = {}) {
  const minha = esperar("Preparando a página…"),
    antes = performance.now(),
    qual = origem.captura ? "C" : modo();
  atual = { foto, cantos: null, duvidas: [], origem };
  try {
    if (qual !== "A") {
      try {
        await comModelo();
        const a = await trabalhar("achar", { foto });
        if (vez !== minha) return;
        Object.assign(atual, {
          cantos: a.cantos,
          sugestao: a.sugestao,
          duvidas: a.duvidas,
          acharMs: a.ms,
          dim: `${a.largura}x${a.altura}`,
        });
      } catch (e) {
        medidas.semModelo = e.message;
        atual.duvidas = ["modelo"];
      }
    }
    if (vez !== minha) return;
    if (!(await refazer(minha, qual === "A"))) return;
    medidas.fotos.push({
      modo: qual,
      ...origem,
      foto: atual.dim,
      fotoMB: +(foto.size / 1e6).toFixed(1),
      paginaMB: +(atual.pagina.jpeg.length / 1e6).toFixed(2),
      pagina: `${atual.pagina.largura}x${atual.pagina.altura}`,
      acharMs: Math.round(atual.acharMs || 0),
      totalMs: Math.round(performance.now() - antes),
      avisos: achados(),
      mostrados: atual.mostrados,
    });
  } catch (erro) {
    if (vez === minha) {
      medidas.erroDaFoto = erro.message;
      recusar("Este aparelho não conseguiu abrir a foto. Tente outra, ou escolha um PDF.");
    }
  }
}
async function refazer(minha = esperar("Recortando…"), simples = false) {
  const p = await trabalhar("pagina", { foto: atual.foto, cantos: atual.cantos });
  if (vez !== minha) return false;
  atual.pagina = p;
  atual.simples = simples;
  return conferirPagina(minha);
}
/* Do mais grave ao menos: a tela mostra dois, e o que se perde não pode ser o que mais importa. */
const ORDEM = ["modelo", "cortado", "nada", "tremida", "sem-borda", "reflexo", "incerto", "escura", "longe"];
const achados = () => {
  const a = new Set([...atual.duvidas, ...((atual.pagina.qualidade || {}).avisos || [])]);
  return ORDEM.filter((x) => a.has(x));
};
async function conferirPagina(minha) {
  const doVideo = /^vídeo/.test(atual.origem.captura || "");
  const avisos = atual.simples
    ? []
    : achados()
        .map((a) => (a === "longe" && doVideo ? "definicao" : a))
        .slice(0, 2);
  if (avisos.includes("definicao")) oferecerFoto();
  atual.mostrados = avisos;
  em("alertas").replaceChildren(
    ...avisos.map((a) => {
      const p = document.createElement("p");
      p.className = "alerta";
      p.textContent = AVISOS[a];
      return p;
    }),
  );
  em("ajustar").hidden = atual.simples;
  /* A foto com o recorte marcado, ao lado da página: é onde se vê se um pedaço ficou de fora. */
  em("origem").hidden = atual.simples || !atual.cantos;
  if (!em("origem").hidden) {
    const c = await pintar(em("foto-marcada"), atual.foto, 700),
      p = c.getContext("2d");
    p.beginPath();
    p.rect(0, 0, c.width, c.height);
    atual.cantos.forEach(([x, y], i) => p[i ? "lineTo" : "moveTo"](x * c.width, y * c.height));
    p.closePath();
    p.fillStyle = "rgba(0,0,0,.55)";
    p.fill("evenodd");
    p.lineWidth = 6;
    p.strokeStyle = "#22c55e";
    p.beginPath();
    atual.cantos.forEach(([x, y], i) => p[i ? "lineTo" : "moveTo"](x * c.width, y * c.height));
    p.closePath();
    p.stroke();
  }
  await pintarPagina(em("pagina"), atual.pagina, 1400);
  if (vez !== minha) return false;
  mostrar("conferir");
  return true;
}

/* --- O recorte à mão --------------------------------------------------------------------------- */
let pontas = [],
  inteira = null;
async function abrirAjuste() {
  await pintar(em("foto-inteira"), atual.foto, 1600);
  inteira = em("foto-inteira");
  pontas = (
    atual.cantos ||
    atual.sugestao || [
      [0.06, 0.06],
      [0.94, 0.06],
      [0.94, 0.94],
      [0.06, 0.94],
    ]
  ).map((c) => c.map((v) => Math.min(1, Math.max(0, v))));
  mostrar("ajuste");
  desenharPontas();
}
const cantosDaTela = () => [...document.querySelectorAll(".canto")];
function desenharPontas() {
  cantosDaTela().forEach((b, i) => {
    b.style.left = pontas[i][0] * 100 + "%";
    b.style.top = pontas[i][1] * 100 + "%";
  });
  document
    .querySelector("#contorno polygon")
    .setAttribute("points", pontas.map((p) => p.map((v) => v * 100).join(",")).join(" "));
}
function ampliarPonta(i) {
  const l = em("lupa"),
    p = l.getContext("2d"),
    lado = 120 / 2.5;
  l.hidden = false;
  l.className = pontas[i][0] < 0.5 ? "direita" : "esquerda";
  p.fillStyle = "#000";
  p.fillRect(0, 0, 120, 120);
  p.drawImage(
    inteira,
    pontas[i][0] * inteira.width - lado / 2,
    pontas[i][1] * inteira.height - lado / 2,
    lado,
    lado,
    0,
    0,
    120,
    120,
  );
  p.strokeStyle = "#15803d";
  p.lineWidth = 2;
  p.beginPath();
  p.moveTo(60, 40);
  p.lineTo(60, 80);
  p.moveTo(40, 60);
  p.lineTo(80, 60);
  p.stroke();
}
/* Cantos cruzados não fazem uma folha. */
const convexo = (q) => {
  const s = q.map((p, i) => {
    const a = q[(i + 1) % 4],
      b = q[(i + 2) % 4];
    return (a[0] - p[0]) * (b[1] - a[1]) - (a[1] - p[1]) * (b[0] - a[0]);
  });
  return s.every((v) => v > 0.002);
};
function mover(i, x, y) {
  const novo = pontas.map((p, k) =>
    k === i ? [Math.min(1, Math.max(0, x)), Math.min(1, Math.max(0, y))] : p,
  );
  if (convexo(novo)) {
    pontas = novo;
    desenharPontas();
  }
  ampliarPonta(i);
}
const lerPonta = (i) => {
  em("onde").textContent =
    `Canto a ${Math.round(pontas[i][0] * 100)}% da esquerda e ${Math.round(pontas[i][1] * 100)}% do alto.`;
};
cantosDaTela().forEach((b, i) => {
  b.addEventListener("pointerdown", (e) => {
    b.setPointerCapture(e.pointerId);
    ampliarPonta(i);
  });
  b.addEventListener("pointermove", (e) => {
    if (!b.hasPointerCapture(e.pointerId)) return;
    const r = inteira.getBoundingClientRect();
    mover(i, (e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height);
  });
  ["pointerup", "pointercancel", "blur"].forEach((n) =>
    b.addEventListener(n, () => {
      em("lupa").hidden = true;
    }),
  );
  b.addEventListener("keydown", (e) => {
    const s = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (!s) return;
    e.preventDefault();
    const k = e.shiftKey ? 0.03 : 0.005;
    mover(i, pontas[i][0] + s[0] * k, pontas[i][1] + s[1] * k);
    lerPonta(i);
  });
});

/* --- As páginas e o PDF ------------------------------------------------------------------------ */
async function listar() {
  em("titulo-paginas").textContent = paginas.length === 1 ? "1 página" : `${paginas.length} páginas`;
  mostrar("paginas"); // antes das miniaturas: um segundo toque não pode cair na tela que já passou
  const itens = await Promise.all(
    paginas.map(async (p, i) => {
      const li = document.createElement("li"),
        c = await pintarPagina(document.createElement("canvas"), p.pagina, 300),
        d = document.createElement("div"),
        t = document.createElement("strong");
      c.setAttribute("role", "img");
      c.setAttribute("aria-label", `Página ${i + 1}`);
      t.textContent = `Página ${i + 1}`;
      d.append(t, document.createElement("br"));
      const botao = (texto, acao) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "de-texto";
        b.textContent = texto;
        b.setAttribute("aria-label", `${texto}: página ${i + 1}`);
        b.onclick = acao;
        d.append(b);
      };
      if (i)
        botao("Subir", () => {
          paginas.splice(i - 1, 0, paginas.splice(i, 1)[0]);
          listar();
        });
      botao("Trocar", () => {
        trocando = i;
        abrirFoto();
      });
      botao("Excluir", () => {
        paginas.splice(i, 1);
        paginas.length ? listar() : voltar();
      });
      li.append(c, d);
      return li;
    }),
  );
  em("lista").replaceChildren(...itens);
}
async function concluir() {
  const minha = esperar("Montando o PDF…"); // antes de tudo: a lista não muda enquanto o PDF se monta
  const pdf = montarPdf(paginas.map((p) => p.pagina)),
    fotos = paginas.reduce((s, p) => s + p.foto.size, 0);
  if (endereco) URL.revokeObjectURL(endereco);
  endereco = URL.createObjectURL(new File([pdf], "documento.pdf", { type: "application/pdf" }));
  em("abrir").href = endereco;
  em("resumo").textContent =
    `${paginas.length === 1 ? "1 página" : paginas.length + " páginas"}, ${mb(pdf.size)}. ${paginas.length === 1 ? "A foto tinha" : "As fotos tinham"} ${mb(fotos)}.`;
  em("previa").replaceChildren(
    ...(await Promise.all(
      paginas.map((p) => pintarPagina(document.createElement("canvas"), p.pagina, 1400)),
    )),
  );
  const par = async (fonte, texto, giro) => {
    const f = document.createElement("figure"),
      l = document.createElement("figcaption");
    l.textContent = texto;
    f.append(l, await pintar(document.createElement("canvas"), fonte, 900, giro));
    return f;
  };
  em("comparar").replaceChildren(
    ...(
      await Promise.all(
        paginas.map(async (p, i) => [
          await par(p.foto, `Foto ${i + 1}`),
          await par(p.pagina.jpeg, `Página ${i + 1}`, p.pagina.giro),
        ]),
      )
    ).flat(),
  );
  medidas.pdfMB = +(pdf.size / 1e6).toFixed(2);
  em("medidas").textContent = JSON.stringify(medidas, null, 1);
  em("anexado").hidden = true;
  em("grande").hidden = pdf.size <= LIMITE;
  em("anexar").disabled = pdf.size > LIMITE;
  if (vez === minha) mostrar("pronto");
}
function recomecar() {
  paginas = [];
  trocando = null;
  if (endereco) URL.revokeObjectURL(endereco);
  endereco = null;
  medidas.fotos = [];
  ["previa", "comparar", "lista"].forEach((i) => em(i).replaceChildren());
  voltar();
}

/* --- Os gestos --------------------------------------------------------------------------------- */
em("digitalizar").onclick = () => {
  trocando = null;
  abrirFoto();
};
em("mais").onclick = () => {
  trocando = null;
  abrirFoto();
};
em("de-novo").onclick = abrirFoto;
["foto", "galeria"].forEach((i) =>
  em(i).addEventListener("change", (e) => {
    const f = e.target.files[0];
    if (f) {
      calar();
      receber(f);
    }
  }),
);
em("pdf").addEventListener("change", (e) => {
  const f = e.target.files[0];
  if (!f) return;
  e.target.value = "";
  em("recado").textContent =
    f.type === "application/pdf" || /\.pdf$/i.test(f.name)
      ? ""
      : "Este arquivo não é um PDF. Toque em “Digitalizar documento” para usar uma foto.";
  if (!em("recado").textContent) {
    const p = document.createElement("p");
    p.className = "feito";
    p.textContent = `${f.name} (${mb(f.size)}) seguiria como está, sem nenhuma mudança.`;
    em("recado").before(p);
    setTimeout(() => p.remove(), 8000);
  }
});
em("aceitar").onclick = () => {
  if (!atual || !atual.pagina) return;
  if (trocando === null) paginas.push(atual);
  else paginas[trocando] = atual;
  trocando = null;
  atual = null;
  listar();
};
em("girar").onclick = () => {
  if (!atual) return;
  atual.pagina.giro = ((atual.pagina.giro || 0) + 90) % 360;
  pintarPagina(em("pagina"), atual.pagina, 1400);
};
em("ajustar").onclick = abrirAjuste;
em("recortar").onclick = () => {
  atual.cantos = pontas;
  atual.duvidas = atual.duvidas.filter((d) => d === "cortado");
  atual.aMao = true;
  refazer().catch(() => recusar("Não foi possível recortar. Tente outra foto."));
};
em("sem-recorte").onclick = () => {
  atual.cantos = null;
  atual.duvidas = atual.duvidas.filter((d) => d === "cortado");
  refazer().catch(() => recusar("Não foi possível abrir a foto. Tente outra."));
};
em("concluir").onclick = () =>
  concluir().catch(() => recusar("Não foi possível montar o PDF. Tente com menos páginas."));
em("anexar").onclick = () => {
  em("anexado").hidden = false;
};
em("recomecar").onclick = recomecar;
em("copiar").onclick = async () => {
  await navigator.clipboard.writeText(em("medidas").textContent);
  em("copiar").textContent = "Copiado";
};
em("ampliar").onclick = async () => {
  const c = await pintarPagina(document.createElement("canvas"), atual.pagina, 2600);
  document.querySelector("#lente .rolar").replaceChildren(c);
  em("lente").showModal();
};
em("lente").addEventListener("close", () => document.querySelector("#lente .rolar").replaceChildren());
em("disparar").onclick = () => camera && camera.fotografar();
em("cancelar-camera").onclick = () => {
  fecharCamera();
  voltar();
  (paginas.length ? em("mais") : em("digitalizar")).focus();
};
em("outra-camera").onclick = () => {
  vez += 1;
  fecharCamera();
  em("galeria").value = "";
  em("galeria").click();
};
em("camera").addEventListener("keydown", (e) => {
  if (e.key === "Escape") em("cancelar-camera").click();
});
document.querySelectorAll("[data-ir]").forEach((b) => {
  b.onclick = () => (b.dataset.ir === "voltar" ? voltar() : mostrar(b.dataset.ir));
});
/* Saiu da página ou trocou de aplicativo: a câmera desliga, e as páginas já feitas ficam. */
document.addEventListener("visibilitychange", () => {
  if (document.hidden && !em("camera").hidden) {
    fecharCamera();
    recusar(
      "A câmera foi desligada porque você saiu desta tela. Toque em “Digitalizar documento” para continuar.",
    );
  }
});
addEventListener("pagehide", fecharCamera);
addEventListener("beforeunload", (e) => {
  if (paginas.length || atual) e.preventDefault();
});
if (!("OffscreenCanvas" in window) || !("createImageBitmap" in window)) {
  em("digitalizar").hidden = true;
  em("recado").textContent = "Este navegador não digitaliza. Escolha um PDF.";
}
