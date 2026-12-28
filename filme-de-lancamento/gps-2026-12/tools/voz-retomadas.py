"""Corta as retomadas da narracao (roteiro/voz-eleven-retomadas.json) em uma gravacao por fala.

Uma retomada e um trecho gerado de novo no ElevenLabs para trocar falas de um bloco ja usado; cada
texto tem dois takes (out/voz-eleven/retomadas/A1.mp3, A2.mp3 ...). O corte e o de voz-eleven.py: no
ponto mais silencioso entre o fim de uma fala e o comeco da seguinte, e sem o silencio das pontas.

    uv run --no-project --with numpy python tools/voz-retomadas.py            # corta todos os takes
    uv run --no-project --with numpy python tools/voz-retomadas.py --usar     # e poe em out/voz-eleven/falas as de em_uso

Saida: out/voz-eleven/retomadas/<take>/<id>.wav e tempos.json ao lado (duracao e palavras-chave de cada
fala, contadas do inicio da gravacao dela). Com --usar, as falas de em_uso substituem as de
out/voz-eleven/falas e as entradas delas em out/voz-eleven/tempos.json; depois, normalizar-voz e nivelar-voz.
"""
import json, os, shutil, subprocess, sys, wave
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..')
SR = 48000
dados = json.load(open(os.path.join(RAIZ, 'roteiro', 'voz-eleven-retomadas.json'), encoding='utf-8'))
pasta = os.path.join(RAIZ, 'out', 'voz-eleven', 'retomadas')
tempos = {}


def rms(x, i, n):
    return float(np.sqrt(np.mean(x[max(0, i):i + n] ** 2) + 1e-12))


for nome, take in dados['takes'].items():
    bruto = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(pasta, nome + '.mp3'), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                           check=True, capture_output=True).stdout
    x = np.frombuffer(bruto, dtype=np.float32).astype(float); pico = np.abs(x).max()
    falas = list(take['falas'].items()); cortes = [0]
    for (_, (_, fim)), (_, (ini, _)) in zip(falas, falas[1:]):
        a, b = int((fim - 0.25) * SR), int((ini + 0.2) * SR); jan = int(0.08 * SR); passo = int(0.01 * SR)
        melhor = min(range(a, max(a + 1, b - jan), passo), key=lambda i: rms(x, i, jan))
        cortes.append(melhor + jan // 2)
        nivel = 20 * np.log10(rms(x, melhor, jan) / pico)
        if nivel > -32: print('  ! %s: corte depois de %s sem silencio (%.0f dB)' % (nome, falas[len(cortes) - 2][0], nivel))
    cortes.append(x.size)
    os.makedirs(os.path.join(pasta, nome), exist_ok=True); tempos[nome] = {}
    for k, (fid, (ini, fim)) in enumerate(falas):
        y = x[cortes[k]:cortes[k + 1]]
        alto = np.flatnonzero(np.abs(y) > 0.02 * pico)
        i0 = max(0, alto[0] - int(0.03 * SR)); i1 = min(y.size, alto[-1] + int(0.15 * SR))
        y = y[i0:i1].copy()
        e, s = int(0.008 * SR), int(0.04 * SR)
        y[:e] *= np.linspace(0, 1, e); y[-s:] *= np.linspace(1, 0, s)
        with wave.open(os.path.join(pasta, nome, fid + '.wav'), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
        t0 = (cortes[k] + i0) / SR
        tempos[nome][fid] = {'bloco': nome, 'inicio_no_bloco': round(t0, 3), 'd': round(y.size / SR, 2),
                             'ancoras': {p: round(t - t0, 2) for p, t in take.get('ancoras', {}).get(fid, {}).items()}}
json.dump(tempos, open(os.path.join(pasta, 'tempos.json'), 'w'), ensure_ascii=False, indent=1)
print(len(tempos), 'takes cortados')

if '--usar' in sys.argv:
    geral = os.path.join(RAIZ, 'out', 'voz-eleven', 'tempos.json'); t = json.load(open(geral, encoding='utf-8'))
    for fid, nome in dados['em_uso'].items():
        shutil.copyfile(os.path.join(pasta, nome, fid + '.wav'), os.path.join(RAIZ, 'out', 'voz-eleven', 'falas', fid + '.wav'))
        t[fid] = tempos[nome][fid]
    json.dump(t, open(geral, 'w'), ensure_ascii=False, indent=1)
    print('em uso:', ', '.join('%s (%s)' % p for p in dados['em_uso'].items()))
