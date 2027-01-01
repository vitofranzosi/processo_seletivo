/* O trabalho pesado, fora da tela: a página não trava enquanto a foto é tratada. Daqui nada sai pela
   rede, e quem garante é a política deste arquivo (`connect-src 'none'`, em servir.py): a página baixa
   o modelo e o entrega pronto. */
import { clarear, conferir, duvidas, endireitar, ladoMaiorNaFoto, refinar } from "./motor.js";

/* Acima disso a foto só gasta memória: a página pronta tem 2200. Com 2 GB ou menos, a foto entra menor. */
const LADO_DA_FOTO = (navigator.deviceMemory || 4) <= 2 ? 2400 : 3000;
const LADO_DA_BUSCA = 1100;
const CHAVES = ["topLeft", "topRight", "bottomRight", "bottomLeft"];
let leitor = null;

async function preparar(modelo) {
  if (!leitor) {
    if (!modelo) throw new Error("sem modelo");
    const { Scanner } = await import("./bibliotecas/scanic.js");
    leitor = new Scanner({ detector: "ml", ml: { modelBytes: modelo, numThreads: 1, minScore: 0 } });
    try {
      await leitor.initialize();
    } catch (erro) {
      leitor = null;
      throw erro;
    }
  }
  return leitor;
}

function pontos(fonte, lado) {
  const e = Math.min(1, lado / Math.max(fonte.width, fonte.height));
  const tela = new OffscreenCanvas(Math.round(fonte.width * e), Math.round(fonte.height * e));
  const pincel = tela.getContext("2d", { willReadFrequently: true });
  pincel.fillStyle = "#fff";
  pincel.fillRect(0, 0, tela.width, tela.height);
  pincel.imageSmoothingQuality = "high";
  pincel.drawImage(fonte, 0, 0, tela.width, tela.height);
  const dados = pincel.getImageData(0, 0, tela.width, tela.height);
  tela.width = tela.height = 0; // a memória volta já, sem esperar o coletor
  return dados;
}

/* Navegador de antes de 2023 recusa a opção `from-image`, e já endireita a foto sem ela. */
const abrir = (foto) =>
  createImageBitmap(foto, { imageOrientation: "from-image" }).catch((erro) => {
    if (erro instanceof TypeError) return createImageBitmap(foto);
    throw erro;
  });

/* A ordem que interessa é a da foto em pé: o primeiro canto é o de cima à esquerda. */
function emOrdem(q) {
  const c = [0, 1].map((e) => q.reduce((s, p) => s + p[e], 0) / 4);
  const r = [...q].sort(
    (a, b) => Math.atan2(a[1] - c[1], a[0] - c[0]) - Math.atan2(b[1] - c[1], b[0] - c[0]),
  );
  const i = r.reduce((m, p, k) => (p[0] + p[1] < r[m][0] + r[m][1] ? k : m), 0);
  return [0, 1, 2, 3].map((k) => r[(i + k) % 4]);
}

async function achar(fonte) {
  const dados = pontos(fonte, LADO_DA_BUSCA);
  const r = await (await preparar()).scan(dados, { mode: "detect" });
  if (!r.corners || r.score < 0.5) return { cantos: null, nota: r.score || 0, duvidas: ["nada"] };
  const brutos = emOrdem(CHAVES.map((k) => [r.corners[k].x / dados.width, r.corners[k].y / dados.height]));
  const { cantos, apoios, alargado } = refinar(dados, brutos);
  const d = duvidas(cantos, apoios, r.score, brutos, alargado);
  return {
    cantos: d.includes("sem-borda") || d.includes("cortado") ? null : cantos,
    sugestao: cantos,
    brutos,
    nota: r.score,
    apoios,
    duvidas: d,
  };
}

async function jpeg(imagem, qualidade) {
  const tela = new OffscreenCanvas(imagem.width, imagem.height);
  tela
    .getContext("2d")
    .putImageData(
      imagem instanceof ImageData ? imagem : new ImageData(imagem.data, imagem.width, imagem.height),
      0,
      0,
    );
  const bytes = new Uint8Array(
    await (await tela.convertToBlob({ type: "image/jpeg", quality: qualidade })).arrayBuffer(),
  );
  tela.width = tela.height = 0;
  return bytes;
}

const acoes = {
  async preparar({ modelo }) {
    await preparar(modelo);
    return {};
  },

  /* Um quadro do vídeo: onde está a folha, se há luz, se está nítido. Recebe ImageBitmap pequeno. */
  async quadro({ imagem }) {
    const dados = pontos(imagem, 480);
    imagem.close();
    const r = await (await preparar()).scan(dados, { mode: "detect" });
    const cantos =
      r.corners && r.score > 0.5
        ? emOrdem(CHAVES.map((k) => [r.corners[k].x / dados.width, r.corners[k].y / dados.height]))
        : null;
    let medida = null;
    if (cantos) medida = conferir(endireitar(dados, cantos), 9999);
    return { cantos, nota: r.score, medida, cortado: Boolean(cantos) && duvidas(cantos, null, 1).length > 0 };
  },

  async achar({ foto }) {
    const bmp = await abrir(foto);
    try {
      return { ...(await achar(bmp)), largura: bmp.width, altura: bmp.height };
    } finally {
      bmp.close();
    }
  },

  /* A página pronta. Sem cantos, a foto inteira: é a alternativa A. */
  async pagina({ foto, cantos, claro = true, qualidade = 0.8, lado = 2200 }) {
    const bmp = await abrir(foto);
    const { width, height } = bmp;
    let pronta,
      q = null;
    try {
      pronta = pontos(bmp, cantos ? LADO_DA_FOTO : lado);
    } finally {
      bmp.close();
    }
    if (cantos) {
      pronta = endireitar(pronta, cantos);
      q = conferir(pronta, ladoMaiorNaFoto(cantos, width, height));
      if (claro) pronta = clarear(pronta);
    } else q = conferir(pronta, Infinity);
    const bytes = await jpeg(pronta, qualidade);
    return { jpeg: bytes, largura: pronta.width, altura: pronta.height, qualidade: q };
  },
};

self.onmessage = async ({ data: { id, acao, dados } }) => {
  const antes = performance.now();
  try {
    const r = await acoes[acao](dados || {});
    self.postMessage({ id, r: { ...r, ms: performance.now() - antes } }, r.jpeg ? [r.jpeg.buffer] : []);
  } catch (erro) {
    self.postMessage({ id, erro: String((erro && erro.message) || erro) });
  }
};
