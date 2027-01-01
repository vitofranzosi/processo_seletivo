import json, sys, numpy as np, cv2
from collections import defaultdict

W, H = 3024, 4032


def ordenar(
    q,
):  # o giro do documento não conta aqui: casa os cantos pelo melhor deslocamento cíclico
    return q


def avaliar(v, d, mm):
    t = np.array(v["quad"]) * [W, H]
    q = np.array(d) * [W, H]
    q = min(
        (np.roll(s, k, 0) for s in (q, q[::-1]) for k in range(4)),
        key=lambda x: np.abs(x - t).sum(),
    )
    M = cv2.getPerspectiveTransform(
        t.astype(np.float32), np.array([[0, 0], [mm[0], 0], [mm[0], mm[1]], [0, mm[1]]], np.float32)
    )
    hull = cv2.convexHull(q.astype(np.float32))
    area, _ = cv2.intersectConvexConvex(hull, t.astype(np.float32))
    iou = area / (cv2.contourArea(hull) + cv2.contourArea(t.astype(np.float32)) - area + 1e-9)
    e = cv2.perspectiveTransform(q[None].astype(np.float32), M)[0]
    alvo = np.array([[0, 0], [mm[0], 0], [mm[0], mm[1]], [0, mm[1]]])
    dentro = (
        np.array([[e[0][0], e[3][0]], [mm[0] - e[1][0], mm[0] - e[2][0]]]).max(),
        np.array([[e[0][1], e[1][1]], [mm[1] - e[2][1], mm[1] - e[3][1]]]).max(),
    )
    return iou, max(0, *dentro), np.linalg.norm(e - alvo, axis=1).max()


if __name__ == "__main__":
    for conj_motor in sys.argv[1:]:
        r = json.load(open(f"det-{conj_motor}.json"))
        conj = "-".join(conj_motor.split("-")[:2])
        v = json.load(open(f"{conj}/verdade.json"))
        t = defaultdict(list)
        neg = 0
        nn = 0
        ms = []
        for n, i in v.items():
            x = r[n]
            ms.append(x["ms"])
            if i["doc"] == "nada":
                nn += 1
                neg += bool(x["quad"] and x["valido"])
                continue
            mm = json.load(open(f"docs/{i['doc']}.json"))["mm"]
            t[i["cond"]].append(avaliar(i, x["quad"], mm) if x["quad"] else (0, 999, 999))
        tot = [a for l in t.values() for a in l]
        s = mm
        print(
            f"{conj_motor:32} IoU>.9: {sum(a[0] > 0.9 for a in tot)}/{len(tot)}  IoU>.97: {sum(a[0] > 0.97 for a in tot)}  corte>3mm: {sum(a[1] > 3 for a in tot)}  falso em vazio: {neg}/{nn}  ms mediana {np.median(ms):.0f}"
        )
        print("    ", "  ".join(f"{c}:{sum(a[0] > 0.9 for a in l)}/{len(l)}" for c, l in t.items()))
