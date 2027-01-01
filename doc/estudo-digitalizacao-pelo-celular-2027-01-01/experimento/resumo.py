"""Junta as notas dos conjuntos finais num arquivo só, com numerador e denominador. uso: resumo.py saida.json conjunto…"""

import json
import sys

import cv2
import numpy as np
from placar import H, W

INEDITOS, DIFICEIS = (
    {"moldura", "cracha", "recibo"},
    {"timbre-topo", "timbre-pe", "cartao-escuro", "papel-rosa"},
)
destino, conjuntos = sys.argv[1], sys.argv[2:]
linhas, vazias, verdade = {}, {}, {}
for c in conjuntos:
    r = {}
    for k in range(5):
        r.update(json.load(open(f"saida-{c}-chromium/r{k}.json")))
    v = json.load(open(f"{c}/verdade.json"))
    for alt, condicoes in json.load(open(f"saida-{c}-chromium/notas.json")).items():
        for cond, xs in condicoes.items():
            for x in xs:
                x |= {"cond": cond, "conjunto": c, "doc": x["n"].split("__")[0]}
                q = (np.array(v[x["n"]]["quad"]) * [W, H]).astype(np.float32)
                a = r[x["n"]][alt].get("achar") or {}
                moldura = (
                    (np.array(a["cantos"]) * [W, H]).astype(np.float32)
                    if a.get("cantos")
                    else np.array([[0, 0], [W, 0], [W, H], [0, H]], np.float32)
                )
                x["ocupa"] = min(1, cv2.contourArea(q) / cv2.contourArea(moldura))
                linhas.setdefault(alt, []).append(x)
    for n, alts in r.items():
        if n.startswith("nada"):
            for alt, o in alts.items():
                if "achar" in o:
                    vazias.setdefault(alt, []).append(bool(o["achar"]["cantos"]))


def leitura(xs):
    return [sum(x["ocr"][0] for x in xs), sum(x["ocr"][1] for x in xs)]


def bloco(alt, xs):
    o = {
        "fotos": len(xs),
        "palavras_lidas": leitura(xs),
        "kb_mediano": round(float(np.median([x["kb"] for x in xs]))),
        "ms_mediano": round(float(np.median([x["ms"] for x in xs]))),
        "folha_ocupa_mediana": round(float(np.median([x["ocupa"] for x in xs])), 2),
    }
    if not alt.startswith("A"):
        o |= {
            "recortadas": sum(x["achou"] for x in xs),
            "recorte_certo": sum(
                x["achou"] and x["iou"] > 0.9 and not x["fora"] and not x["figfora"] for x in xs
            ),
            "foto_inteira_com_aviso": sum(not x["achou"] and bool(x["duv"]) for x in xs),
            "pediu_conferir": sum(bool(x["duv"]) for x in xs),
            "perdeu_conteudo": sum(x["fora"] > 0 or x["figfora"] > 0 for x in xs),
            "perdeu_conteudo_sem_aviso": [
                x["conjunto"] + "/" + x["n"]
                for x in xs
                if (x["fora"] or x["figfora"]) and not x["duv"]
            ],
        }
    return o


saida = {}
for alt, xs in linhas.items():
    dentro = [x for x in xs if x["cond"] != "fora"]
    saida[alt] = {
        "no_quadro": bloco(alt, dentro),
        "fora_do_quadro": bloco(alt, [x for x in xs if x["cond"] == "fora"]),
        "vazias_tomadas_por_folha": [sum(vazias.get(alt, [])), len(vazias.get(alt, []))],
    }
    saida[alt]["no_quadro_sem_desfoque"] = bloco(
        alt, [x for x in dentro if x["cond"] != "desfocada"]
    )
    saida[alt]["por_grupo"] = {
        g: bloco(alt, [x for x in dentro if s(x["doc"])])
        for g, s in (
            ("comuns", lambda d: d not in INEDITOS | DIFICEIS),
            ("dificeis", DIFICEIS.__contains__),
            ("ineditos", INEDITOS.__contains__),
        )
    }
    saida[alt]["por_condicao"] = {
        c: bloco(alt, [x for x in xs if x["cond"] == c])
        for c in dict.fromkeys(x["cond"] for x in xs)
    }
    b = saida[alt]["no_quadro"]
    print(
        alt,
        {
            k: (f"{100 * i[0] / i[1]:.1f}% de {i[1]}" if k == "palavras_lidas" else i)
            for k, i in b.items()
        },
    )
    print(
        "    lidas por condição",
        {
            c: round(100 * o["palavras_lidas"][0] / o["palavras_lidas"][1], 1)
            for c, o in saida[alt]["por_condicao"].items()
        },
    )
    if alt == "B":
        print("    grupos", json.dumps(saida[alt]["por_grupo"], ensure_ascii=False))
        print("    fora", saida[alt]["fora_do_quadro"])
json.dump(saida, open(destino, "w"), ensure_ascii=False, indent=1)
