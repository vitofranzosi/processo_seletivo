"""Monta a trilha do filme a partir da peca gerada, pelos cortes de roteiro/musica-montagem.json.

Os cortes ficam dentro de silencio da gravacao: encurtam as pausas que sairam longas, para as viradas
da musica cairem nas viradas do filme. Nada e esticado nem transposto.

    uv run --no-project --with numpy python tools/montar-musica.py   ->  out/musica/trilha-montada.wav
"""
import json, os, re, subprocess, wave
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..'); SR = 48000
m = json.load(open(os.path.join(RAIZ, 'roteiro', 'musica-montagem.json'), encoding='utf-8'))
DUR = float(re.search(r'DURACAO = ([\d.]+)', open(os.path.join(RAIZ, 'roteiro-filme.js'), encoding='utf-8').read()).group(1))
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(RAIZ, m['arquivo']), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], check=True, capture_output=True).stdout, dtype=np.float32).reshape(-1, 2).astype(float)
f = int(0.03 * SR)
def pedaco(a, b):
    y = x[int(a * SR):int(b * SR)].copy(); y[:f] *= np.linspace(0, 1, f)[:, None]; y[-f:] *= np.linspace(1, 0, f)[:, None]; return y
saida = np.zeros((int(DUR * SR), 2)); t = 0.0
for a, b in m['trechos']:
    y = pedaco(a, b); i = int(t * SR); n = min(y.shape[0], saida.shape[0] - i); saida[i:i + n] += y[:n]
    print('gravacao %6.1f-%6.1f  ->  filme %6.1f-%6.1f' % (a, b, t, t + (b - a))); t += b - a
for r in m.get('repete', []):
    y = pedaco(*r['de']); i = int(r['em'] * SR); n = min(y.shape[0], saida.shape[0] - i); saida[i:i + n] += y[:n]
    print('gravacao %6.1f-%6.1f  ->  filme %6.1f (de novo)' % (*r['de'], r['em']))
saida[-int(0.4 * SR):] *= np.linspace(1, 0, int(0.4 * SR))[:, None]
with wave.open(os.path.join(RAIZ, 'out', 'musica', 'trilha-montada.wav'), 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(saida, -1, 1) * 32767).astype('<i2').tobytes())
