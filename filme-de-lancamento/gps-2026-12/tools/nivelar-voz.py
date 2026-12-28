"""Aproxima o volume percebido das falas umas das outras, sem achatar a interpretacao.

A sintese entrega cada fala num nivel: na versao 11 iam de -18 a -25 LUFS entre as falas comuns, e
normalizar-voz.py so aplica um ganho unico a todas. Aqui cada fala anda 75% do caminho ate a mediana,
com teto de 4 dB para cima ou para baixo: a diferenca que sobra e a da interpretacao (uma fala mais
contida continua um pouco mais baixa), e nao a do acaso da geracao. O ganho e um so por fala, entao
a dinamica dentro dela nao muda.

    uv run --no-project --with numpy --with pyloudnorm python tools/nivelar-voz.py out/voz-eleven/falas/n
    ->  out/voz-eleven/falas/n/nv/<id>.wav  e  nv/niveis.json (antes, ganho e depois de cada fala)
"""
import glob, json, os, sys, wave
import numpy as np, pyloudnorm

pasta = sys.argv[1]; PARTE = 0.75; TETO = 4.0
saida = os.path.join(pasta, 'nv'); os.makedirs(saida, exist_ok=True)


def ler(a):
    with wave.open(a) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768, w.getframerate()


def lufs(x, sr):
    # fala curta: o medidor pede ao menos um bloco de 400 ms
    return float(pyloudnorm.Meter(sr, block_size=0.4).integrated_loudness(np.pad(x, (0, max(0, int(0.5 * sr) - x.size)))))


falas = {os.path.basename(a)[:-4]: ler(a) for a in sorted(glob.glob(os.path.join(pasta, '*.wav')))}
antes = {f: lufs(x, sr) for f, (x, sr) in falas.items()}
alvo = float(np.median(list(antes.values()))); niveis = {}
for f, (x, sr) in falas.items():
    g = float(np.clip(PARTE * (alvo - antes[f]), -TETO, TETO))
    y = x * 10 ** (g / 20)
    # pico acima de 0,9 so acontece em fala que subiu: joelho suave em vez de corte
    alto = np.abs(y) > 0.8
    y[alto] = np.sign(y[alto]) * (0.8 + 0.15 * np.tanh((np.abs(y[alto]) - 0.8) / 0.15))
    with wave.open(os.path.join(saida, f + '.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((y * 32767).astype(np.int16).tobytes())
    niveis[f] = {'antes': round(antes[f], 1), 'ganho': round(g, 1), 'depois': round(lufs(y, sr), 1)}
json.dump({'alvo': round(alvo, 1), 'falas': niveis}, open(os.path.join(saida, 'niveis.json'), 'w'), indent=1)
a = [n['antes'] for n in niveis.values()]; d = [n['depois'] for n in niveis.values()]
print('alvo %.1f LUFS; antes de %.1f a %.1f (%.1f LU); depois de %.1f a %.1f (%.1f LU)' % (alvo, min(a), max(a), max(a) - min(a), min(d), max(d), max(d) - min(d)))
print('maiores ganhos:', ', '.join('%s %+.1f' % (f, n['ganho']) for f, n in sorted(niveis.items(), key=lambda p: -abs(p[1]['ganho']))[:8]))
