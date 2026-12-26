"""Diz onde cada frase começa dentro de uma fala gravada, pelas pausas (silêncios de 0,14 s ou mais).

    python3 tools/pausas-da-fala.py out/voz-f/n08.wav [...]

Serve para sincronizar a tela com a voz quando uma fala tem mais de uma frase.
"""
import array, sys, wave
for arq in sys.argv[1:]:
    w = wave.open(arq); sr = w.getframerate(); x = array.array('h', w.readframes(w.getnframes())); w.close()
    passo = sr // 100
    env = [max(abs(v) for v in x[i:i + passo]) / 32768 for i in range(0, len(x) - passo, passo)]
    inicios, mudo = [0.0], 0
    for i, e in enumerate(env):
        if e < 0.03: mudo += 1
        else:
            if mudo >= 14 and i > mudo: inicios.append(round(i / 100, 2))
            mudo = 0
    print(arq.split('/')[-1], round(len(x) / sr, 2), 's; frases em', inicios)
