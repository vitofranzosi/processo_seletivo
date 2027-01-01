/* A câmera ao vivo (alternativa C): abre a de trás, pergunta ao trabalhador onde está a folha, orienta
   e fotografa quando a folha está inteira, grande e parada.

   Uma foto por vez: ao fotografar, a câmera desliga. Não há segunda captura sem outro toque da pessoa. */

const PARADA_POR = 700,
  LEITURAS = 4,
  FOLGA = 0.014,
  ESPERA_DA_FOTO = 4000;
export const FRASES = {
  procurando: "Aponte para o documento inteiro.",
  longe: "Aproxime um pouco.",
  cortado: "Mostre o documento inteiro.",
  escura: "Procure um lugar mais claro.",
  reflexo: "Evite o reflexo.",
  parado: "Mantenha o celular parado.",
  manual: "Não achei a folha. Toque no botão para fotografar.",
};

/* Decide o que dizer e se já dá para fotografar. Sem câmera e sem tela, para o teste. */
export function criarOrientador() {
  let ultimas = [],
    inicio = null;
  return function orientar({ cantos, cortado, medida, proporcaoDaTela }, agora) {
    if (inicio === null) inicio = agora;
    if (!cantos) {
      ultimas = [];
      return { frase: agora - inicio > 12000 ? "manual" : "procurando", capturar: false };
    }
    const d = (a, b) => Math.hypot((a[0] - b[0]) * proporcaoDaTela, a[1] - b[1]);
    const maior = Math.max(
      d(cantos[0], cantos[1]),
      d(cantos[1], cantos[2]),
      d(cantos[2], cantos[3]),
      d(cantos[3], cantos[0]),
    );
    const avisos = medida ? medida.avisos : [];
    const frase = cortado
      ? "cortado"
      : maior < 0.55 * Math.max(1, proporcaoDaTela) && !ocupaALargura(cantos)
        ? "longe"
        : avisos.includes("escura")
          ? "escura"
          : avisos.includes("reflexo")
            ? "reflexo"
            : "parado";
    if (frase !== "parado") {
      ultimas = [];
      return { frase, capturar: false };
    }
    if (ultimas.length && cantos.some((c, i) => d(c, ultimas[0].cantos[i]) > FOLGA)) ultimas = [];
    ultimas.push({ cantos, agora });
    return { frase, capturar: ultimas.length >= LEITURAS && agora - ultimas[0].agora >= PARADA_POR };
  };
}
const ocupaALargura = (c) => Math.max(...c.map((p) => p[0])) - Math.min(...c.map((p) => p[0])) > 0.68;

const prazo = (promessa, ms) =>
  Promise.race([promessa, new Promise((_, nao) => setTimeout(() => nao(new Error("demorou")), ms))]);

export const ERROS = {
  NotAllowedError: "A câmera não foi liberada. Você ainda pode tirar uma foto ou escolher um PDF.",
  NotFoundError: "Não achamos câmera neste aparelho. Escolha uma foto ou um PDF.",
  NotReadableError: "A câmera está em uso por outro aplicativo. Feche-o e tente de novo, ou use uma foto.",
};

export async function abrirCamera({ video, marca, trabalhar, dizer, aoFotografar, medidas, aoAbrir }) {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia)
    throw Object.assign(new Error(), { name: "NotFoundError" });
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: false,
    video: { facingMode: { ideal: "environment" }, width: { ideal: 2560 }, height: { ideal: 1920 } },
  });
  let aberta = true,
    fotografando = false;
  const fechar = () => {
    aberta = false;
    stream.getTracks().forEach((t) => t.stop());
    if (video.srcObject === stream) {
      video.srcObject = null;
      marca.width = marca.width;
    }
  };
  /* Quem abriu recebe já o jeito de desligar: a permissão pode chegar depois do cancelar. */
  aoAbrir({ fechar, fotografar: () => fotografar(false) });
  if (!aberta) return;
  video.srcObject = stream;
  try {
    await prazo(video.play(), 8000);
  } catch (erro) {
    fechar();
    throw erro;
  }
  const inicio = performance.now(),
    orientar = criarOrientador(),
    tempos = [];
  let frase = "",
    trocada = 0;
  medidas.video = `${video.videoWidth}x${video.videoHeight}`;

  const falar = (qual, agora) => {
    if (qual !== frase && agora - trocada > 900) {
      frase = qual;
      trocada = agora;
      dizer(FRASES[qual]);
    }
  };
  function desenhar(cantos, pronta) {
    const l = (marca.width = marca.clientWidth),
      a = (marca.height = marca.clientHeight);
    if (!cantos) return;
    const e = Math.min(l / video.videoWidth, a / video.videoHeight),
      w = video.videoWidth * e,
      h = video.videoHeight * e,
      p = marca.getContext("2d");
    p.beginPath();
    cantos.forEach(([x, y], i) => p[i ? "lineTo" : "moveTo"]((l - w) / 2 + x * w, (a - h) / 2 + y * h));
    p.closePath();
    p.fillStyle = pronta ? "rgba(34,197,94,.28)" : "rgba(255,255,255,.14)";
    p.fill();
    p.lineWidth = 4;
    p.strokeStyle = pronta ? "#22c55e" : "#fff";
    p.stroke();
  }

  async function fotografar(automatica) {
    if (fotografando || !aberta) return;
    fotografando = true;
    dizer("Fotografando…");
    const quadro = document.createElement("canvas");
    quadro.width = video.videoWidth;
    quadro.height = video.videoHeight;
    quadro.getContext("2d").drawImage(video, 0, 0);
    let foto = null;
    const origem = {
      automatica,
      segundos: +((performance.now() - inicio) / 1000).toFixed(1),
      leituraMs: tempos.length ? Math.round(tempos.sort((a, b) => a - b)[tempos.length >> 1]) : null,
    };
    /* A foto do sensor tem mais pontos que o vídeo. Onde o navegador não a dá, ou demora, vale o quadro. */
    if ("ImageCapture" in window)
      try {
        const c = new ImageCapture(stream.getVideoTracks()[0]),
          pode = await prazo(c.getPhotoCapabilities(), 1500);
        const b = await prazo(
            c.takePhoto({ imageWidth: pode.imageWidth.max, imageHeight: pode.imageHeight.max }),
            ESPERA_DA_FOTO,
          ),
          m = await createImageBitmap(b);
        if (m.width * m.height > quadro.width * quadro.height * 1.2) {
          foto = b;
          origem.captura = `sensor ${m.width}x${m.height}`;
        }
        m.close();
      } catch (erro) {
        origem.semSensor = erro.name + ": " + erro.message;
      }
    if (!foto) {
      foto = await new Promise((r) => quadro.toBlob(r, "image/jpeg", 0.95));
      origem.captura = `vídeo ${quadro.width}x${quadro.height}`;
    }
    const aindaQuer = aberta;
    fechar();
    quadro.width = 0;
    if (aindaQuer) aoFotografar(foto, origem);
  }

  (async function olhar() {
    while (aberta && !fotografando) {
      const antes = performance.now();
      try {
        const e = Math.min(1, 480 / Math.max(video.videoWidth, video.videoHeight));
        const imagem = await createImageBitmap(video, {
          resizeWidth: Math.round(video.videoWidth * e),
          resizeHeight: Math.round(video.videoHeight * e),
        });
        const r = await trabalhar("quadro", { imagem }, [imagem]);
        if (!aberta || fotografando) return;
        const agora = performance.now(),
          o = orientar({ ...r, proporcaoDaTela: video.videoWidth / video.videoHeight }, agora);
        tempos.push(agora - antes);
        falar(o.frase, agora);
        desenhar(r.cantos, o.frase === "parado");
        if (o.capturar) return fotografar(true);
      } catch (erro) {
        medidas.erroDoVideo = String(erro.message || erro);
        falar("manual", performance.now());
        await new Promise((r) => setTimeout(r, 1000));
      }
      /* Respira o mesmo tanto que trabalhou: no celular lento a tela não trava nem esquenta. */
      await new Promise((r) => setTimeout(r, Math.min(400, Math.max(60, performance.now() - antes))));
    }
  })();
  dizer(FRASES.procurando);
}
