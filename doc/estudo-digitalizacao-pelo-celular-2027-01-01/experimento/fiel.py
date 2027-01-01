"""O que o recorte e o clareamento fazem com carimbo, marca d'água, assinatura, foto e QR."""

import cv2, json, numpy as np, glob, sys
from placar import W, H

p, conj = sys.argv[1:3]
v = json.load(open(conj + "/verdade.json"))
r = {}
[r.update(json.load(open(f))) for f in glob.glob(p + "/r*.json")]


def na_pagina(doc, n, alt, img):
    a = r[n][alt]["achar"]
    if not a["cantos"]:
        return None
    h, w = img.shape[:2]
    ref = cv2.imread(f"docs/{doc}.png")
    k = 1400 / max(ref.shape[:2])
    ref = cv2.resize(ref, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    rh, rw = ref.shape[:2]
    t = (np.array(v[n]["quad"]) * [W, H]).astype(np.float32)
    q = (np.array(a["cantos"]) * [W, H]).astype(np.float32)
    M = cv2.getPerspectiveTransform(
        q, np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32)
    ) @ cv2.getPerspectiveTransform(np.array([[0, 0], [rw, 0], [rw, rh], [0, rh]], np.float32), t)
    return ref, cv2.warpPerspective(img, M, (rw, rh), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_AREA)


CONDS = ["boa", "escura", "sombra", "inclinada", "pouco-contraste", "textura", "distante"]
out = {}
lab = lambda i: cv2.cvtColor(i.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
for c in CONDS:
    for suf in ("-crua", ""):
        L = {}
        n = f"carimbos__{c}"
        x = na_pagina("carimbos", n, "B", cv2.imread(f"{p}/{n}@B{suf}.jpg"))
        if x:
            ref, pg = x
            R, G = lab(ref), lab(pg)
            croma = lambda z: np.hypot(z[..., 1], z[..., 2])
            papel = R[..., 0] > 98
            m = cv2.erode((croma(R) > 25).astype(np.uint8), np.ones((2, 2))) > 0
            L["carimbo: cor (croma)"] = np.median(croma(G - np.median(G[papel], 0))[m])
            marca = (R[..., 0] > 92) & (R[..., 0] < 96.5) & (croma(R) < 4)
            marca = cv2.erode(marca.astype(np.uint8), np.ones((7, 7))) > 0
            perto = cv2.erode(papel.astype(np.uint8), np.ones((9, 9))).astype(bool) & (
                cv2.dilate(marca.astype(np.uint8), np.ones((61, 61))) > 0
            )
            L["marca d'água: contraste"] = np.median(G[..., 0][perto]) - np.median(G[..., 0][marca])
            L["papel: claro (L)"] = np.median(G[..., 0][papel])
        for k, a in L.items():
            out.setdefault(k, {}).setdefault("clareada" if not suf else "crua", []).append(
                round(float(a), 1)
            )
print("condições", CONDS)
for k, a in out.items():
    print(k, a)
d = cv2.QRCodeDetector()
qr = {}
for alt in ("A", "B-crua", "B", "C1080", "C1440", "C2160"):
    for doc in ("residencia", "identidade-verso"):
        ok = [
            c
            for c in [
                f.split("__")[1].split("@")[0] for f in sorted(glob.glob(f"{p}/{doc}__*@{alt}.jpg"))
            ]
            if d.detectAndDecode(cv2.imread(f"{p}/{doc}__{c}@{alt}.jpg"))[0].startswith("DOCUMENTO")
        ]
        qr[alt] = qr.get(alt, 0) + len(ok)
print("QR lido, de 24:", qr)
