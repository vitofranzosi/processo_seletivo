import json, sys, re, numpy as np, cv2
from pathlib import Path
from collections import defaultdict, Counter
from placar import avaliar, W, H

p = Path(sys.argv[1])
v = json.load(open(Path(sys.argv[2]) / "verdade.json"))
ver = "-v" in sys.argv
r = {}
[r.update(json.load(open(f))) for f in p.glob("r*.json")]
ocr = json.load(open(p / "ocr.json")) if (p / "ocr.json").exists() else {}
norm = lambda s: re.sub(r"[^0-9a-záéíóúâêôãõç]", "", s.lower())
docs = {f.stem: json.load(open(f)) for f in Path("docs").glob("*.json")}


def leitura(doc, linhas):
    lidas = Counter(norm(w) for l in linhas for w in l.split())
    alvo = [norm(w[0]) for w in docs[doc]["palavras"]]
    alvo = [a for a in alvo if len(a) > 1]
    ok = 0
    for a in alvo:
        if lidas[a] > 0:
            lidas[a] -= 1
            ok += 1
    return ok, len(alvo)


def cortadas(i, cantos, figuras=False):
    """Palavras do documento que estavam na foto e ficaram fora do recorte."""
    d = docs[i["doc"]]
    t = (np.array(i["quad"]) * [W, H]).astype(np.float32)
    M = cv2.getPerspectiveTransform(np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32), t)
    poly = (np.array(cantos) * [W, H]).astype(np.float32)
    n = fora = 0
    for w, x, y, l, a in d["figuras" if figuras else "palavras"]:
        dy = i.get("flecha", 0) * np.sin(np.pi * (x + l / 2))
        c = cv2.perspectiveTransform(
            np.array(
                [[[x, y + dy], [x + l, y + dy], [x + l, y + a * 0.8 + dy], [x, y + a * 0.8 + dy]]],
                np.float32,
            ),
            M,
        )[0]
        if (c < 0).any() or (c > [W, H]).any():
            n += 0
            continue
        n += 1
        fora += any(
            cv2.pointPolygonTest(poly.reshape(-1, 1, 2), (float(a_), float(b_)), True) < -2
            for a_, b_ in c
        )
    return fora, n


tab = defaultdict(lambda: defaultdict(list))
neg = defaultdict(list)
for n, i in v.items():
    for alt, o in r[n].items():
        a = o.get("achar")
        if i["doc"] == "nada":
            if a:
                neg[alt].append(bool(a["cantos"]))
            continue
        x = {"n": n}
        if a:
            mm = docs[i["doc"]]["mm"]
            x["achou"] = bool(a["cantos"])
            x["duv"] = a["duvidas"]
            x["inteira"] = bool(a.get("sugestao") and not a["cantos"])
            if a["cantos"]:
                x["iou"], x["corte"], x["canto"] = avaliar(i, a["cantos"], mm)
                x["fora"], x["np"] = cortadas(i, a["cantos"])
                x["figfora"], _ = cortadas(i, a["cantos"], True)
            else:
                x["iou"] = 0
                x["corte"] = 0
                x["canto"] = 999
                x["fora"] = x["np"] = x["figfora"] = 0
        if "pagina" in o:
            x["q"] = o["pagina"]["qualidade"]
            x["ms"] = (a["ms"] if a else 0) + o["pagina"]["ms"]
            x["dim"] = (o["pagina"]["largura"], o["pagina"]["altura"])
            x["kb"] = (p / f"{n}@{alt}.jpg").stat().st_size / 1000
        for s in ("", "-crua"):
            k = f"{n}@{alt}{s}"
            if k in ocr:
                x["ocr" + s] = leitura(i["doc"], ocr[k])
        tab[alt][i["cond"]].append(x)
json.dump(tab, open(p / "notas.json", "w"), default=float)
pc = (
    lambda l, k="ocr": 100
    * sum(x[k][0] for x in l if k in x)
    / max(1, sum(x[k][1] for x in l if k in x))
)
for alt, t in tab.items():
    todos = [x for l in t.values() for x in l]
    print(
        "==",
        alt,
        "OCR geral %.1f%%" % pc(todos),
        ("| cru %.1f%%" % pc(todos, "ocr-crua") if alt == "B" else ""),
        "| KB mediano %.0f" % np.median([x["kb"] for x in todos if "kb" in x]),
        "| ms mediano %.0f" % np.median([x["ms"] for x in todos if "ms" in x]),
        "| vazio tomado por folha",
        sum(neg[alt]),
        "/",
        len(neg[alt]),
    )
    for c, l in t.items():
        s = f"  {c:16} OCR {pc(l):5.1f}"
        if alt[0] != "A":
            bom = [
                x
                for x in l
                if x["achou"] and x["iou"] > 0.9 and x["fora"] == 0 and x["figfora"] == 0
            ]
            ruim = [x for x in l if x not in bom and x["achou"]]
            s += f" | recortou {sum(x['achou'] for x in l)}/{len(l)} certo {len(bom)} inteira {sum(not x['achou'] for x in l)} | com palavra cortada {sum(x['fora'] > 0 for x in l)} | com figura cortada {sum(x['figfora'] > 0 for x in l)} | corte>3mm {sum(x['corte'] > 3 for x in l)} | pediu conferir {sum(bool(x['duv']) for x in l)} | ruim calado {sum(not x['duv'] for x in ruim)} | avisos {dict(Counter(a for x in l if x.get('q') for a in x['q']['avisos']))}"
        print(s)
        if ver and alt == "B":
            for x in l:
                if x["fora"] or x["figfora"] or x["corte"] > 3:
                    print(
                        "      ",
                        x["n"],
                        "corte %.1f iou %.3f fora %d" % (x["corte"], x["iou"], x["fora"]),
                        x["duv"],
                        [round(a, 2) for a in r[x["n"]][alt]["achar"].get("apoios", [])],
                    )
