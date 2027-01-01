/* O que se faz com os pontos da foto, sem tela e sem rede: refinar as bordas, endireitar, clarear,
   conferir a qualidade. Roda no trabalhador e, igual, no teste.

   Quem acha a folha é o `scanic` (trabalhador.js). Ele olha a foto reduzida a 224 pontos: acerta qual
   é a folha, e erra a borda em alguns milímetros. Aqui cada lado é procurado de novo na foto maior.

   A regra que vale em tudo: na dúvida, sobra mesa em volta; nunca falta pedaço do documento. */

const LADO_MAIOR = 2200; // pontos no lado maior da página pronta: 188 por polegada numa folha A4
const PROPORCAO_A4 = 297 / 210;

const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const limitar = (v, a, b) => Math.min(b, Math.max(a, v));

export function cinza(imagem) {
  const { data, width, height } = imagem;
  const c = new Float32Array(width * height);
  for (let i = 0, j = 0; j < c.length; i += 4, j += 1)
    c[j] = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
  return { c, l: width, a: height };
}

function plano({ data, width, height }, k) {
  const c = new Uint8Array(width * height);
  for (let j = 0, i = k; j < c.length; j += 1, i += 4) c[j] = data[i];
  return { c, l: width, a: height };
}

function ponto(g, x, y) {
  const xi = limitar(x, 0, g.l - 1.001),
    yi = limitar(y, 0, g.a - 1.001);
  const x0 = xi | 0,
    y0 = yi | 0,
    fx = xi - x0,
    fy = yi - y0,
    k = y0 * g.l + x0;
  return (
    (g.c[k] * (1 - fx) + g.c[k + 1] * fx) * (1 - fy) + (g.c[k + g.l] * (1 - fx) + g.c[k + g.l + 1] * fx) * fy
  );
}

/* A reta que mais pontos seguem. Entre duas quase iguais, fica a de fora: a de dentro costuma ser a
   moldura impressa do diploma. Ir para dentro do que o modelo achou pode cortar texto: além de `recuo`,
   só com apoio quase total. `pontos` traz [posição ao longo do lado, desvio para fora, força]. */
function melhorReta(pontos, tolerancia, quantos, recuo) {
  const achadas = [];
  for (let i = 0; i < pontos.length; i += 1) {
    for (let j = i + 1; j < pontos.length; j += 1) {
      const [u1, v1] = pontos[i],
        [u2, v2] = pontos[j];
      if (u2 - u1 < 0.25) continue;
      const b = (v2 - v1) / (u2 - u1),
        a = v1 - b * u1;
      const colunas = new Set();
      for (const [u, v] of pontos) if (Math.abs(v - a - b * u) < tolerancia) colunas.add(u);
      const apoio = colunas.size / quantos;
      if (Math.min(a, a + b) < -recuo && apoio < 0.85) continue;
      achadas.push({ a, b, apoio });
    }
  }
  if (!achadas.length) return null;
  const teto = Math.max(...achadas.map((r) => r.apoio));
  return achadas.filter((r) => r.apoio >= teto * 0.9).sort((p, q) => q.a + q.b / 2 - (p.a + p.b / 2))[0];
}

/* Papel timbrado: faixa escura até a borda. O modelo para onde a faixa encontra o papel branco, e essa
   divisa é uma reta perfeita, com apoio total. Por isso se procura outra reta paralela mais para fora.
   Se ela acaba onde a folha acaba, é a borda de verdade; se continua mesa afora, é emenda da mesa. */
function bordaMaisFora(planos, p, t, n, comprimento, reta, diagonal) {
  const g = planos[0],
    N = 26,
    de = Math.max(5, diagonal * 0.012),
    ate = diagonal * 0.17,
    pontos = [],
    graos = [],
    perfis = [];
  const emU = (u, d) => {
    const v = reta.a + reta.b * u + d;
    return [p[0] + t[0] * u * comprimento + n[0] * v, p[1] + t[1] * u * comprimento + n[1] * v];
  };
  const dentro = ([x, y]) => x > 2 && y > 2 && x < g.l - 3 && y < g.a - 3;
  const degrau = (u, d) => {
    const a = emU(u, d - 1.5),
      b = emU(u, d + 1.5);
    let maior = 0;
    for (const c of planos) {
      // cor por cor: verde-escuro sobre madeira tem o mesmo cinza, e não a mesma cor
      let s = 0;
      for (let m = -2; m <= 2; m += 1)
        s +=
          ponto(c, a[0] + t[0] * m * 2, a[1] + t[1] * m * 2) -
          ponto(c, b[0] + t[0] * m * 2, b[1] + t[1] * m * 2);
      maior = Math.max(maior, Math.abs(s / 5));
    }
    return maior;
  };
  for (let i = 0; i < N; i += 1) {
    const u = 0.06 + (0.88 * i) / (N - 1),
      f = [];
    for (let d = de; d <= ate; d += 1) f.push(dentro(emU(u, d + 3)) ? degrau(u, d) : 0);
    perfis.push([u, f]);
    graos.push(...f.filter((v) => v > 0));
  }
  graos.sort((x, y) => x - y);
  const minimo = Math.max(3, 3 * (graos[graos.length >> 1] || 0));
  for (const [u, f] of perfis) {
    const m = [];
    for (let j = 1; j < f.length - 1; j += 1)
      if (f[j] >= minimo && f[j] >= f[j - 1] && f[j] > f[j + 1]) m.push([u, de + j, f[j]]);
    /* Cinco por coluna: a faixa costuma ter texto, e a letra clara tem degrau mais forte que a borda. */
    m.sort((a, b) => b[2] - a[2])
      .slice(0, 5)
      .forEach((x) => pontos.push(x));
  }
  const fora = melhorReta(
    pontos.sort((a, b) => a[0] - b[0]),
    Math.max(1.5, diagonal * 0.003),
    N,
    0,
  );
  if (!fora || fora.apoio < 0.7 || Math.abs(fora.b) > diagonal * 0.03) return null;
  const forcaEm = (u) => Math.max(...[-3, -2, -1, 0, 1, 2, 3].map((k) => degrau(u, fora.a + fora.b * u + k)));
  const noLado = perfis.map(([u]) => forcaEm(u)).sort((x, y) => x - y)[N >> 1];
  let segue = 0,
    olhados = 0;
  for (const u of [-0.16, -0.13, -0.1, -0.07, 1.07, 1.1, 1.13, 1.16]) {
    if (!dentro(emU(u, fora.a + fora.b * u + 4))) continue;
    olhados += 1;
    if (forcaEm(u) > noLado * 0.6) segue += 1;
  }
  return olhados >= 2 && segue / olhados > 0.5 ? null : fora;
}

/* Recebe os cantos em fração da foto e devolve os cantos refinados e o apoio de cada lado (0 a 1). */
export function refinar(imagem, cantos) {
  const g = cinza(imagem),
    planos = [0, 1, 2].map((k) => plano(imagem, k));
  const q = cantos.map(([x, y]) => [x * g.l, y * g.a]);
  const centro = [0, 1].map((e) => (q[0][e] + q[1][e] + q[2][e] + q[3][e]) / 4);
  const diagonal = Math.max(dist(q[0], q[2]), dist(q[1], q[3]));
  const alcance = Math.max(6, diagonal * 0.028),
    N = 40;
  const retas = [],
    apoios = [];
  let alargado = false;
  for (let k = 0; k < 4; k += 1) {
    const p = q[k],
      s = q[(k + 1) % 4],
      comprimento = dist(p, s) || 1;
    const t = [(s[0] - p[0]) / comprimento, (s[1] - p[1]) / comprimento];
    let n = [t[1], -t[0]];
    if ((centro[0] - p[0]) * n[0] + (centro[1] - p[1]) * n[1] > 0) n = [-n[0], -n[1]]; // para fora
    const pontos = [],
      perfis = [];
    let fora = 0;
    for (let i = 0; i < N; i += 1) {
      const u = 0.05 + (0.9 * i) / (N - 1);
      const base = [p[0] + t[0] * u * comprimento, p[1] + t[1] * u * comprimento];
      if (base[0] < 2 || base[1] < 2 || base[0] > g.l - 3 || base[1] > g.a - 3) {
        fora += 1;
        continue;
      }
      const perfil = [];
      for (let d = -alcance - 3; d <= alcance + 3; d += 1) {
        let soma = 0;
        for (let m = -2; m <= 2; m += 1)
          soma += ponto(g, base[0] + n[0] * d + t[0] * m * 2, base[1] + n[1] * d + t[1] * m * 2);
        perfil.push(soma / 5);
      }
      const forca = perfil.map((_, j) =>
        j < 2 || j > perfil.length - 3
          ? 0
          : Math.abs(perfil[j + 1] + perfil[j + 2] - perfil[j - 1] - perfil[j - 2]) / 2,
      );
      perfis.push([u, forca]);
    }
    /* O que é borda depende do ruído da própria foto: no escuro, o grão do sensor também tem degrau. */
    const graos = perfis
      .flatMap(([, f]) => f)
      .filter((v) => v > 0)
      .sort((x, y) => x - y);
    const minimo = Math.max(2.5, 3 * (graos[graos.length >> 1] || 0));
    for (const [u, forca] of perfis) {
      const maximos = [];
      for (let j = 3; j < forca.length - 3; j += 1) {
        if (forca[j] >= minimo && forca[j] >= forca[j - 1] && forca[j] > forca[j + 1])
          maximos.push([u, j - alcance - 3, forca[j]]);
      }
      maximos
        .sort((a, b) => b[2] - a[2])
        .slice(0, 3)
        .forEach((m) => {
          if (m[2] > maximos[0][2] * 0.3) pontos.push(m);
        });
    }
    const justa = Math.max(1.5, diagonal * 0.0022),
      quantos = N - fora || 1;
    let reta = melhorReta(pontos, justa, quantos, diagonal * 0.008);
    /* Folha que não está plana: a borda é um arco, e nenhuma reta justa a segue. Com folga, sim. */
    if (!reta || reta.apoio < 0.6) {
      const larga = melhorReta(pontos, justa * 3, quantos, diagonal * 0.008);
      if (larga && larga.apoio >= 0.75) reta = larga;
    }
    let a = 0,
      b = 0,
      apoio = 0;
    if (reta && reta.apoio >= 0.35) {
      ({ a, b, apoio } = reta);
      /* Papel que não está plano tem borda em arco: a reta recua até caber o arco. */
      const sobras = pontos
        .map(([u, v]) => v - a - b * u)
        .filter((r) => r > 0 && r < diagonal * 0.02)
        .sort((x, y) => x - y);
      if (sobras.length > N * 0.3) a += sobras[Math.floor(sobras.length * 0.9)];
      a += diagonal * 0.0012;
    } else a = diagonal * 0.006; // sem borda clara, fica a do modelo, com folga
    const maisFora = fora > N / 2 ? null : bordaMaisFora(planos, p, t, n, comprimento, { a, b }, diagonal);
    if (maisFora) {
      a += maisFora.a + diagonal * 0.0012;
      b += maisFora.b;
      apoio = maisFora.apoio;
      alargado = true;
    }
    apoios.push(fora > N / 2 ? 0 : apoio);
    retas.push(
      [0, 1].map((e) => {
        const u = e,
          v = a + b * u;
        return [p[0] + t[0] * u * comprimento + n[0] * v, p[1] + t[1] * u * comprimento + n[1] * v];
      }),
    );
  }
  const novos = q.map((velho, k) => {
    const [a, b] = retas[(k + 3) % 4],
      [c, d] = retas[k];
    const den = (a[0] - b[0]) * (c[1] - d[1]) - (a[1] - b[1]) * (c[0] - d[0]);
    if (Math.abs(den) < 1e-6) return velho;
    const r = a[0] * b[1] - a[1] * b[0],
      s = c[0] * d[1] - c[1] * d[0];
    const novo = [
      (r * (c[0] - d[0]) - (a[0] - b[0]) * s) / den,
      (r * (c[1] - d[1]) - (a[1] - b[1]) * s) / den,
    ];
    return dist(novo, velho) > (alargado ? diagonal * 0.3 : alcance * 2.5) ? velho : novo;
  });
  return { cantos: novos.map(([x, y]) => [x / g.l, y / g.a]), apoios, alargado };
}

/* Por que pedir à pessoa que confira o recorte. Lista vazia: dá para confiar. */
export function duvidas(cantos, apoios, nota, brutos = cantos, alargado = false) {
  const d = [];
  /* O modelo não aponta canto fora da foto: encosta na beirada. Medido: a folha inteira fica a 2% ou
     mais dela, e a que sai do quadro, a 1,2% ou menos. */
  if (brutos.some(([x, y]) => Math.min(x, y, 1 - x, 1 - y) < 0.016)) d.push("cortado");
  if (alargado || nota < 0.8) d.push("incerto");
  /* Lado sem borda que se veja na foto: o recorte é palpite. Medido: a maioria cortava texto.
     Fica a foto inteira, e o palpite vai só como ponto de partida do ajuste à mão. */
  if (apoios && apoios.some((a) => a < 0.55)) d.push("sem-borda");
  return d;
}

/* A proporção verdadeira da folha vista de lado (Zhang e He, 2007): os lados medidos na foto enganam
   quando o celular está inclinado. Sem perspectiva que baste para o cálculo, valem os lados. */
export function proporcao(q, largura, altura) {
  const lados = (dist(q[0], q[1]) + dist(q[3], q[2])) / (dist(q[0], q[3]) + dist(q[1], q[2]));
  const m = [0, 1, 3, 2].map((i) => [q[i][0] - largura / 2, q[i][1] - altura / 2, 1]);
  const vet = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const esc = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const k2 = esc(vet(m[0], m[3]), m[2]) / esc(vet(m[1], m[3]), m[2]);
  const k3 = esc(vet(m[0], m[3]), m[1]) / esc(vet(m[2], m[3]), m[1]);
  const n2 = m[1].map((v, i) => k2 * v - m[0][i]),
    n3 = m[2].map((v, i) => k3 * v - m[0][i]);
  const maior = Math.max(largura, altura);
  let f2 = Math.abs(n2[2] * n3[2]) < 1e-9 ? 0 : -(n2[0] * n3[0] + n2[1] * n3[1]) / (n2[2] * n3[2]);
  /* O foco da câmera de um celular fica entre meia e duas vezes o lado maior da foto. */
  if (!(f2 > (0.5 * maior) ** 2 && f2 < (2 * maior) ** 2)) f2 = (0.8 * maior) ** 2;
  const norma = (n) => Math.sqrt((n[0] * n[0] + n[1] * n[1]) / f2 + n[2] * n[2]);
  const r = norma(n2) / norma(n3);
  return Number.isFinite(r) && r > lados * 0.6 && r < lados * 1.7 ? r : lados;
}

function homografia(destino, origem) {
  const m = [];
  for (let i = 0; i < 4; i += 1) {
    const [x, y] = destino[i],
      [u, v] = origem[i];
    m.push([x, y, 1, 0, 0, 0, -u * x, -u * y, u], [0, 0, 0, x, y, 1, -v * x, -v * y, v]);
  }
  for (let c = 0; c < 8; c += 1) {
    let p = c;
    for (let r = c + 1; r < 8; r += 1) if (Math.abs(m[r][c]) > Math.abs(m[p][c])) p = r;
    [m[c], m[p]] = [m[p], m[c]];
    for (let r = 0; r < 8; r += 1) {
      if (r === c) continue;
      const f = m[r][c] / m[c][c];
      for (let k = c; k < 9; k += 1) m[r][k] -= f * m[c][k];
    }
  }
  return m.map((l, i) => l[8] / l[i]);
}

/* Recorta pelos quatro cantos e endireita. Nunca amplia: ponto inventado não melhora a leitura. */
export function endireitar(imagem, cantos) {
  const { data, width: L, height: A } = imagem;
  const q = cantos.map(([x, y]) => [x * L, y * A]);
  let razao = proporcao(q, L, A);
  for (const r of [PROPORCAO_A4, 1 / PROPORCAO_A4]) if (Math.abs(razao / r - 1) < 0.06) razao = r;
  const maior = Math.min(
    LADO_MAIOR,
    Math.max(dist(q[0], q[1]), dist(q[1], q[2]), dist(q[2], q[3]), dist(q[3], q[0])),
  );
  const l = Math.max(8, Math.round(razao >= 1 ? maior : maior * razao)),
    a = Math.max(8, Math.round(razao >= 1 ? maior / razao : maior));
  const h = homografia(
    [
      [0, 0],
      [l, 0],
      [l, a],
      [0, a],
    ],
    q,
  );
  const s = new Uint8ClampedArray(l * a * 4);
  for (let y = 0, o = 0; y < a; y += 1) {
    for (let x = 0; x < l; x += 1, o += 4) {
      const X = x + 0.5,
        Y = y + 0.5,
        w = h[6] * X + h[7] * Y + 1;
      const u = (h[0] * X + h[1] * Y + h[2]) / w - 0.5,
        v = (h[3] * X + h[4] * Y + h[5]) / w - 0.5;
      s[o + 3] = 255;
      if (u < -1 || v < -1 || u > L || v > A) {
        s[o] = s[o + 1] = s[o + 2] = 255;
        continue;
      }
      const x0 = u < 0 ? 0 : u >= L - 1 ? L - 2 : u | 0,
        y0 = v < 0 ? 0 : v >= A - 1 ? A - 2 : v | 0;
      const fx = limitar(u - x0, 0, 1),
        fy = limitar(v - y0, 0, 1),
        i = (y0 * L + x0) * 4,
        j = i + L * 4;
      const p = (1 - fx) * (1 - fy),
        r = fx * (1 - fy),
        t = (1 - fx) * fy,
        z = fx * fy;
      s[o] = data[i] * p + data[i + 4] * r + data[j] * t + data[j + 4] * z;
      s[o + 1] = data[i + 1] * p + data[i + 5] * r + data[j + 1] * t + data[j + 5] * z;
      s[o + 2] = data[i + 2] * p + data[i + 6] * r + data[j + 2] * t + data[j + 6] * z;
    }
  }
  return { data: s, width: l, height: a };
}

/* O claro do papel em cada pedaço da página, numa grade grossa. Vale a cor mais forte do ponto, para o
   ganho nunca estourar uma cor sozinha. `brilho` é o que há de mais claro na página inteira. */
function papel(pagina) {
  const { data, width: l, height: a } = pagina;
  const colunas = 18,
    linhas = Math.max(6, Math.round((18 * a) / l)),
    claro = new Float32Array(colunas * linhas);
  const medio = new Float32Array(colunas * linhas),
    todos = new Uint32Array(256);
  let quantos = 0;
  for (let j = 0; j < linhas; j += 1)
    for (let i = 0; i < colunas; i += 1) {
      const h = new Uint32Array(256),
        fracas = new Uint32Array(256);
      let n = 0;
      for (let y = ((j * a) / linhas) | 0; y < ((((j + 1) * a) / linhas) | 0); y += 3)
        for (let x = ((i * l) / colunas) | 0; x < ((((i + 1) * l) / colunas) | 0); x += 3) {
          const k = (y * l + x) * 4;
          const v = Math.max(data[k], data[k + 1], data[k + 2]);
          h[v] += 1;
          todos[v] += 1;
          fracas[Math.min(data[k], data[k + 1], data[k + 2])] += 1;
          n += 1;
          quantos += 1;
        }
      let soma = 0,
        v = 255,
        meio = 0;
      for (; v > 0 && soma < n * 0.2; v -= 1) soma += h[v];
      claro[j * colunas + i] = v + 1;
      for (meio = 0, soma = 0; meio < 255 && soma < n * 0.5; meio += 1) soma += fracas[meio];
      medio[j * colunas + i] = meio;
    }
  let brilho = 255;
  for (let soma = 0; brilho > 0 && soma < quantos * 0.01; brilho -= 1) soma += todos[brilho];
  const ordenado = Float32Array.from(claro).sort();
  return {
    claro,
    medio,
    colunas,
    linhas,
    brilho,
    geral: ordenado[Math.floor(ordenado.length * 0.85)],
    tipico: ordenado[ordenado.length >> 1],
  };
}

/* O que a página pronta tem de errado, do jeito que a pessoa pode resolver. */
export function conferir(pagina, ladoNaFoto) {
  const g = cinza(pagina),
    p = papel(pagina),
    avisos = [];
  let saltos = new Uint32Array(256),
    n = 0,
    minimo = 255;
  for (let y = 4; y < g.a - 4; y += 2)
    for (let x = 4; x < g.l - 4; x += 2) {
      const k = y * g.l + x,
        d = Math.max(Math.abs(g.c[k + 1] - g.c[k - 1]), Math.abs(g.c[k + g.l] - g.c[k - g.l]));
      saltos[Math.min(255, d | 0)] += 1;
      n += 1;
      if (g.c[k] < minimo) minimo = g.c[k];
    }
  let soma = 0,
    salto = 255;
  for (; salto > 0 && soma < n * 0.004; salto -= 1) soma += saltos[salto];
  const nitidez = salto / Math.max(20, p.geral - minimo);
  /* Reflexo: pedaço estourado nas três cores, com o papel bem mais escuro logo ao lado. Papel claro por igual, que a
     luz da janela estoura aos poucos, não é reflexo. */
  let estourados = 0;
  p.medio.forEach((m, k) => {
    if (m < 252) return;
    const i = k % p.colunas,
      j = (k / p.colunas) | 0;
    let perto = 0,
      escuros = 0;
    for (let y = Math.max(0, j - 3); y <= Math.min(p.linhas - 1, j + 3); y += 1)
      for (let x = Math.max(0, i - 3); x <= Math.min(p.colunas - 1, i + 3); x += 1) {
        perto += 1;
        if (p.claro[y * p.colunas + x] < 240) escuros += 1;
      }
    if (escuros > perto * 0.25) estourados += 1;
  });
  const reflexo = estourados / p.medio.length;
  if (nitidez < 0.3) avisos.push("tremida");
  if (p.brilho < 130) avisos.push("escura");
  if (reflexo > 0.008) avisos.push("reflexo");
  if (ladoNaFoto < 1250) avisos.push("longe");
  return { avisos, nitidez, claro: p.geral, reflexo, ladoNaFoto };
}

/* Clareia o papel e desfaz a sombra larga. O ganho é o mesmo nas três cores e muda devagar de um
   ponto a outro: carimbo, marca d'água, foto e assinatura sobem junto com o papel em volta, e nada
   vira preto e branco.

   Cartão escuro com letra clara não tem papel: clarear o fundo apagaria a letra. Se há na página algo
   bem mais claro que o "papel", ele não é papel, e a foto fica com as cores dela. */
export function clarear(pagina) {
  const { data, width: l, height: a } = pagina,
    p = papel(pagina),
    { colunas, linhas } = p;
  if (p.brilho > p.geral * 1.18 || (p.brilho > p.tipico * 1.18 && p.tipico > p.geral * 0.8)) return pagina;
  const ganho = new Float32Array(p.claro.length);
  p.claro.forEach((v, i) => {
    ganho[i] = limitar(238 / (v < p.geral * 0.36 ? p.geral : v), 1, 3.2);
  });
  /* Um pedaço todo escuro (a foto da identidade, uma tarja) não é sombra: segue o vizinho mais claro. */
  const menor = ganho.map((_, k) => {
    const i = k % colunas,
      j = (k / colunas) | 0;
    let m = 9;
    for (let y = Math.max(0, j - 1); y <= Math.min(linhas - 1, j + 1); y += 1)
      for (let x = Math.max(0, i - 1); x <= Math.min(colunas - 1, i + 1); x += 1)
        m = Math.min(m, ganho[y * colunas + x]);
    return m;
  });
  const liso = menor.map((_, k) => {
    const i = k % colunas,
      j = (k / colunas) | 0;
    let s = 0,
      n = 0;
    for (let y = Math.max(0, j - 1); y <= Math.min(linhas - 1, j + 1); y += 1)
      for (let x = Math.max(0, i - 1); x <= Math.min(colunas - 1, i + 1); x += 1) {
        s += menor[y * colunas + x];
        n += 1;
      }
    return s / n;
  });
  for (let y = 0, k = 0; y < a; y += 1) {
    const v = limitar(((y + 0.5) * linhas) / a - 0.5, 0, linhas - 1),
      j = Math.min(linhas - 2, v | 0),
      fy = v - j;
    for (let x = 0; x < l; x += 1, k += 4) {
      const u = limitar(((x + 0.5) * colunas) / l - 0.5, 0, colunas - 1),
        i = Math.min(colunas - 2, u | 0),
        fx = u - i,
        c = j * colunas + i;
      const f =
        (liso[c] * (1 - fx) + liso[c + 1] * fx) * (1 - fy) +
        (liso[c + colunas] * (1 - fx) + liso[c + colunas + 1] * fx) * fy;
      data[k] *= f;
      data[k + 1] *= f;
      data[k + 2] *= f;
    }
  }
  return pagina;
}

export const ladoMaiorNaFoto = (cantos, l, a) => {
  const q = cantos.map(([x, y]) => [x * l, y * a]);
  return Math.max(dist(q[0], q[1]), dist(q[1], q[2]), dist(q[2], q[3]), dist(q[3], q[0]));
};
