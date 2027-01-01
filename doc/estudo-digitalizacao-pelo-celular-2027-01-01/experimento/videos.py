"""Vídeos simulados para a câmera ao vivo: mesa vazia, a folha entra longe, aproxima e para, com tremor de mão."""

import json, subprocess, sys, zlib
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np
import fotos as f

L, A, FPS = 1080, 1920, 30


def um(args):
    nome, cena = args
    cv2.setNumThreads(1)
    g = np.random.default_rng(zlib.crc32(f"{nome}{cena}".encode()))
    f.W, f.H = L, A
    fundo = f.mesa(g, {"pouco-contraste": "clara", "textura": "madeira"}.get(cena, "lisa"))
    if cena in ("textura", "vazia"):
        fundo = f.objetos(g, fundo)
    d = cv2.imread(f"docs/{nome}.png").astype(np.float32)
    d = cv2.resize(
        d,
        None,
        fx=0.42 if d.shape[0] > 1700 else 0.5,
        fy=0.42 if d.shape[0] > 1700 else 0.5,
        interpolation=cv2.INTER_AREA,
    )
    h, w = d.shape[:2]
    deit = w > h
    rw, rh = (h, w) if deit else (w, h)
    base = np.array([[-rw, -rh], [rw, -rh], [rw, rh], [-rw, rh]], np.float32) / 2
    if deit:
        base = np.roll(base, -1, 0)
    cheio = min(0.76 * L / rw, 0.76 * A / rh)
    persp = g.uniform(-0.05, 0.05, (4, 2))
    giro = np.radians(g.uniform(-5, 5))
    R = np.array([[np.cos(giro), -np.sin(giro)], [np.sin(giro), np.cos(giro)]])
    saida = f"videos/{nome}__{cena}.mjpeg"
    p = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            f"{L}x{A}",
            "-r",
            "30",
            "-i",
            "-",
            "-c:v",
            "mjpeg",
            "-pix_fmt",
            "yuvj420p",
            "-q:v",
            "3",
            "-f",
            "mjpeg",
            saida,
        ],
        stdin=subprocess.PIPE,
    )
    treme = np.zeros(2)
    n = 9 * FPS
    for k in range(n):
        t = k / FPS
        quadro = fundo.copy()
        amp = 16 if cena == "mao-tremula" else 1.1
        treme = treme * 0.8 + g.normal(0, amp, 2)
        if cena != "vazia" and t > 1.2:
            a = min(1, (t - 1.2) / 2.3)
            a = a * a * (3 - 2 * a)
            esc = cheio * (0.42 + 0.58 * a)
            des = np.array([(1 - a) * 260, (1 - a) * -420])
            if cena == "fora":
                des = np.array([0.5 * L * 0.55, 0.0])
            if cena == "movendo":
                des = np.array([180 * np.sin(t * 2.6), 260 * np.cos(t * 2.1)])
                esc = cheio * 0.8
            q = ((base * esc) @ R.T * (1 + persp) + np.array([L, A]) / 2 + des + treme).astype(
                np.float32
            )
            M = cv2.getPerspectiveTransform(
                np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32), q
            )
            al = cv2.warpPerspective(np.ones((h, w), np.float32), M, (L, A))[..., None]
            quadro = (
                quadro * (1 - al)
                + cv2.warpPerspective(d, M, (L, A), borderMode=cv2.BORDER_REPLICATE) * al
            )
        quadro *= 0.28 if cena == "escura" else 0.92
        if 1.2 < t < 3.5:
            quadro = cv2.GaussianBlur(quadro.astype(np.float32), (0, 0), 2.2)
        quadro = quadro + g.standard_normal((A, L, 1), np.float32) * 4
        p.stdin.write(np.clip(quadro, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close()
    p.wait()
    return saida


if __name__ == "__main__":
    import os

    os.makedirs("videos", exist_ok=True)
    t = [
        (n, "boa")
        for n in (
            "diploma",
            "historico",
            "identidade-frente",
            "identidade-verso",
            "residencia",
            "declaracao",
            "varias-1",
            "carimbos",
        )
    ]
    t += [
        (n, c)
        for c in ("pouco-contraste", "textura")
        for n in ("historico", "identidade-frente", "diploma", "carimbos")
    ]
    t += [("historico", c) for c in ("vazia", "fora", "movendo", "escura", "mao-tremula")] + [
        ("identidade-frente", c) for c in ("vazia", "fora", "movendo", "escura", "mao-tremula")
    ]
    with ProcessPoolExecutor(9) as ex:
        print(len(list(ex.map(um, t))))
