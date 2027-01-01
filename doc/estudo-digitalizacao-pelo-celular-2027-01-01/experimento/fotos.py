"""Simula fotografias de celular dos documentos fictícios, com os cantos verdadeiros anotados.

uso: fotos.py <docs> <saida> <semente> [doc,doc,…]. Cada semente muda fundo, ângulo, posição, luz e ruído."""

import json, sys, zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import cv2, numpy as np

W, H, F = 3024, 4032, 3100.0
CONDICOES = [
    "boa",
    "escura",
    "sombra",
    "reflexo",
    "inclinada",
    "pouco-contraste",
    "textura",
    "fora",
    "desfocada",
    "distante",
    "borda-invisivel",
    "curva",
]


def ruido(g, w, h, celulas, oitavas=4):
    s = np.zeros((h, w), np.float32)
    a = 1.0
    for o in range(oitavas):
        n = celulas * 2**o
        m = g.random((max(2, n * h // w) + 2, n + 2)).astype(np.float32)
        s += a * cv2.resize(m, (w, h), interpolation=cv2.INTER_CUBIC)
        a *= 0.5
    return (s - s.min()) / (np.ptp(s) + 1e-6)


def mesa(g, tipo):
    w, h = W // 2, H // 2
    if tipo == "clara":
        b = (
            np.full((h, w, 3), g.uniform(205, 228), np.float32)
            + (ruido(g, w, h, 5)[..., None] - 0.5) * 14
        )
        b *= np.array([0.97, 0.99, 1.0])
    elif tipo == "branca":
        b = np.full((h, w, 3), 243, np.float32) + (ruido(g, w, h, 4)[..., None] - 0.5) * 8
    elif tipo == "madeira":
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        d = ruido(g, w, h, 3) * 60
        v = 0.5 + 0.5 * np.sin((x * 0.11 + d + y * 0.004))
        v = 0.6 * v + 0.4 * ruido(g, w, h, 90, 2)
        b = np.array([48, 84, 128]) * (0.65 + 0.6 * v[..., None])
        b[:, (np.arange(w) // (w // 4) * (w // 4) == np.arange(w))] *= 0.35
    elif tipo == "granito":
        v = ruido(g, w, h, 160, 3)
        b = np.repeat((40 + 190 * (v**1.6))[..., None], 3, 2)
    else:
        c = g.uniform(45, 115, 3)
        b = np.ones((h, w, 3), np.float32) * c * (0.85 + 0.3 * ruido(g, w, h, 6)[..., None])
    b = cv2.resize(b.astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    return np.clip(b, 0, 255)


def objetos(g, b):
    """Outro papel, caneta e caderno: o que confunde quem procura um retângulo."""
    for cor, tam in (((225, 228, 230), (1100, 800)), ((60, 40, 150), (900, 1200))):
        c = (
            g.choice([g.uniform(-0.05, 0.12), g.uniform(0.88, 1.05)]) * W,
            g.uniform(0.05, 0.95) * H,
        )
        cv2.fillConvexPoly(
            b, cv2.boxPoints((c, tam, g.uniform(0, 90))).astype(np.int32), cor, cv2.LINE_AA
        )
    p = np.array([g.uniform(0.1, 0.9) * W, g.uniform(0.0, 0.08) * H])
    a = g.uniform(0, 3.1)
    cv2.line(
        b,
        tuple(p.astype(int)),
        tuple((p + 900 * np.array([np.cos(a), np.sin(a)])).astype(int)),
        (30, 30, 35),
        42,
        cv2.LINE_AA,
    )
    return b


def pose(g, mm, cond):
    """Os quatro cantos na foto: a folha vista por uma câmera de celular, com o giro da mão."""
    incl = {"inclinada": (24, 36), "curva": (6, 14)}.get(cond, (1, 9))
    ocupa = {"distante": (0.34, 0.45)}.get(cond, (0.78, 0.9))
    t = np.radians(g.uniform(*incl))
    fi = g.uniform(0, 2 * np.pi)
    rx, ry = t * np.sin(fi), t * np.cos(fi)
    rz = np.radians(g.uniform(-7, 7))
    deit = mm[0] > mm[1] and g.random() < 0.35
    if deit:
        rz += np.pi / 2
    R = cv2.Rodrigues(np.array([rx, ry, 0]))[0] @ cv2.Rodrigues(np.array([0, 0, rz]))[0]
    q = np.array([[-mm[0], -mm[1]], [mm[0], -mm[1]], [mm[0], mm[1]], [-mm[0], mm[1]]], float) / 2
    p = np.c_[q, np.zeros(4)] @ R.T
    lo, hi = 50, 5000
    alvo = g.uniform(*ocupa)
    for _ in range(40):
        z = (lo + hi) / 2
        s = F * p[:, :2] / (p[:, 2:] + z)
        e = np.ptp(s, 0)
        if max(e[0] / W, e[1] / H) > alvo:
            lo = z
        else:
            hi = z
    s -= (s.max(0) + s.min(0)) / 2
    folga = (np.array([W, H]) - np.ptp(s, 0)) / 2
    desl = g.uniform(-0.7, 0.7, 2) * folga
    if cond == "fora":
        e = g.integers(0, 2)
        desl[e] = g.choice([-1, 1]) * (folga[e] + np.ptp(s, 0)[e] * g.uniform(0.06, 0.14))
    return (s + np.array([W, H]) / 2 + desl).astype(np.float32)


def fotografar(args):
    pasta, saida, nome, cond, semente = args
    g = np.random.default_rng(zlib.crc32(f"{nome}|{cond}|{semente}".encode()))
    negativo = nome == "nada"
    tipo = {
        "pouco-contraste": "clara",
        "borda-invisivel": "branca",
        "textura": g.choice(["madeira", "granito"]),
    }.get(cond, g.choice(["lisa", "madeira", "lisa"]))
    b = mesa(g, tipo)
    if cond == "textura" or negativo:
        b = objetos(g, b)
    info = {"doc": nome, "cond": cond, "mesa": str(tipo)}
    if not negativo:
        d = cv2.imread(f"{pasta}/{nome}.png").astype(np.float32)
        mm = json.loads(Path(f"{pasta}/{nome}.json").read_text())["mm"]
        q = pose(g, mm, cond)
        h, w = d.shape[:2]
        lado = max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3]))
        k = min(1, 1.15 * lado / w)
        if k < 1:
            d = cv2.resize(d, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
            h, w = d.shape[:2]
        M = cv2.getPerspectiveTransform(np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32), q)
        if cond == "curva":
            amp = g.uniform(0.012, 0.028) * h
            x = np.arange(w) / w
            dy = (amp * np.sin(np.pi * x)).astype(np.float32)
            yy, xx = np.mgrid[0 : h + int(amp) + 2, 0:w].astype(np.float32)
            masc = cv2.remap(np.ones((h, w), np.float32), xx, yy - dy[None], cv2.INTER_LINEAR)
            d = cv2.remap(d, xx, yy - dy[None], cv2.INTER_LINEAR)
            d *= (1 - 0.12 * np.cos(np.pi * x))[None, :, None].astype(np.float32)
            info["flecha"] = float(amp / h)
        else:
            masc = np.ones((h, w), np.float32)
        al = cv2.warpPerspective(masc, M, (W, H), flags=cv2.INTER_LINEAR)
        fo = cv2.warpPerspective(
            d, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
        )
        sb = cv2.resize(al, (W // 8, H // 8))
        sb = cv2.GaussianBlur(np.roll(sb, (3, 2), (0, 1)), (0, 0), 3)
        sb = cv2.resize(sb, (W, H))
        forca = 0.10 if cond == "borda-invisivel" else 0.38
        b *= 1 - forca * (sb * (1 - al))[..., None]
        b = b * (1 - al[..., None]) + fo * al[..., None]
        info["quad"] = (q / [W, H]).tolist()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = g.uniform(0, 2 * np.pi)
    luz = 1 + 0.12 * ((xx / W - 0.5) * np.cos(a) + (yy / H - 0.5) * np.sin(a)) * 2
    ganho, sigma = 0.93, 3.0
    cor = np.array([g.uniform(0.9, 1), 0.98, 1.0])
    if cond == "escura":
        ganho, sigma, cor = g.uniform(0.24, 0.34), 8.0, np.array([0.68, 0.88, 1.0])
    b *= (luz * ganho)[..., None] * cor
    if cond == "sombra":
        p = np.array([g.uniform(0.3, 0.7) * W, g.uniform(0.3, 0.7) * H])
        n = np.array([np.cos(a), np.sin(a)])
        d_ = (xx - p[0]) * n[0] + (yy - p[1]) * n[1]
        b *= (1 - 0.55 / (1 + np.exp(-d_ / 55)))[..., None]
    if cond == "reflexo":
        c = q.mean(0) + g.uniform(-0.25, 0.25, 2) * np.ptp(q, 0)
        r = g.uniform(0.10, 0.16) * W
        m = np.exp(-((((xx - c[0]) / (1.5 * r)) ** 2 + ((yy - c[1]) / r) ** 2) ** 1.5))
        b += (m * 235)[..., None]
    b = np.clip(b, 0, 255).astype(np.float32)
    if cond == "desfocada":
        if g.random() < 0.5:
            b = cv2.GaussianBlur(b, (0, 0), g.uniform(6, 10))
        else:
            n = int(g.uniform(28, 48))
            k = np.zeros((n, n), np.float32)
            cv2.line(k, (0, n // 2), (n - 1, n // 2), 1, 1)
            k = cv2.warpAffine(
                k, cv2.getRotationMatrix2D((n / 2, n / 2), g.uniform(0, 180), 1), (n, n)
            )
            b = cv2.filter2D(b, -1, k / k.sum())
    else:
        b = cv2.GaussianBlur(b, (0, 0), 0.9)
    r = (
        g.standard_normal((H, W, 1), np.float32) * sigma
        + g.standard_normal((H, W, 3), np.float32) * sigma * 0.4
    )
    b = np.clip(b + r, 0, 255).astype(np.uint8)
    arq = f"{nome}__{cond}"
    cv2.imwrite(f"{saida}/{arq}.jpg", b, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return arq, info


if __name__ == "__main__":
    docs, saida, sem = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    saida.mkdir(parents=True, exist_ok=True)
    nomes = sorted(
        p.stem
        for p in Path(docs).glob("*.json")
        if len(sys.argv) < 5 or p.stem in sys.argv[4].split(",")
    )
    tarefas = [(docs, str(saida), n, c, sem) for n in nomes for c in CONDICOES]
    tarefas += [
        (docs, str(saida), "nada", c, f"{sem}-{i}")
        for i, c in enumerate(
            [
                "boa",
                "escura",
                "sombra",
                "pouco-contraste",
                "textura",
                "distante",
                "borda-invisivel",
                "desfocada",
            ]
        )
    ]
    cv2.setNumThreads(1)
    with ProcessPoolExecutor(8) as ex:
        r = dict(ex.map(fotografar, tarefas))
    (saida / "verdade.json").write_text(json.dumps(r, indent=0))
    print(len(r))
