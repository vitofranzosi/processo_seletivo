"""Corta a narracao gerada no ElevenLabs em uma gravacao por fala.

Os blocos (out/voz-eleven/blocos/B01.mp3 ...) trazem varias falas seguidas; roteiro/voz-eleven.json diz
onde cada fala comeca e termina dentro do bloco, pelos tempos por palavra do servico, que sao
aproximados (grade de uns 80 ms). Por isso o corte entre duas falas e refinado aqui: fica no ponto
mais silencioso entre o fim de uma e o comeco da outra. Depois cada fala perde o silencio das pontas.

    uv run --no-project --with numpy python tools/voz-eleven.py

Saida: out/voz-eleven/falas/<id>.wav (mono, 48 kHz) e out/voz-eleven/tempos.json, com a duracao de
cada fala e o instante das palavras-chave contado do inicio da gravacao dela (para a tela acender
no tempo da voz).
"""
import json, os, subprocess, wave
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..')
SR = 48000
dados = json.load(open(os.path.join(RAIZ, 'roteiro', 'voz-eleven.json'), encoding='utf-8'))
saida = os.path.join(RAIZ, 'out', 'voz-eleven', 'falas'); os.makedirs(saida, exist_ok=True)
tempos = {}


def rms(x, i, n):
    return float(np.sqrt(np.mean(x[max(0, i):i + n] ** 2) + 1e-12))


for nome, bloco in dados['blocos'].items():
    bruto = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(RAIZ, 'out', 'voz-eleven', 'blocos', nome + '.mp3'), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                           check=True, capture_output=True).stdout
    x = np.frombuffer(bruto, dtype=np.float32).astype(float); pico = np.abs(x).max()
    falas = list(bloco['falas'].items()); cortes = [0]
    for (_, (_, fim)), (_, (ini, _)) in zip(falas, falas[1:]):
        a, b = int((fim - 0.25) * SR), int((ini + 0.2) * SR); jan = int(0.08 * SR); passo = int(0.01 * SR)
        melhor = min(range(a, max(a + 1, b - jan), passo), key=lambda i: rms(x, i, jan))
        cortes.append(melhor + jan // 2)
        nivel = 20 * np.log10(rms(x, melhor, jan) / pico)
        if nivel > -32: print('  ! %s: corte depois de %s sem silencio (%.0f dB)' % (nome, falas[len(cortes) - 2][0], nivel))
    cortes.append(x.size)
    for k, (fid, (ini, fim)) in enumerate(falas):
        y = x[cortes[k]:cortes[k + 1]]
        alto = np.flatnonzero(np.abs(y) > 0.02 * pico)
        i0 = max(0, alto[0] - int(0.03 * SR)); i1 = min(y.size, alto[-1] + int(0.15 * SR))
        y = y[i0:i1].copy()
        e, s = int(0.008 * SR), int(0.04 * SR)
        y[:e] *= np.linspace(0, 1, e); y[-s:] *= np.linspace(1, 0, s)
        with wave.open(os.path.join(saida, fid + '.wav'), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
        t0 = (cortes[k] + i0) / SR     # onde a gravacao da fala comeca, no bloco
        tempos[fid] = {'bloco': nome, 'inicio_no_bloco': round(t0, 3), 'd': round(y.size / SR, 2),
                       'ancoras': {p: round(t - t0, 2) for p, t in dados['ancoras'].get(fid, {}).items()}}
json.dump(tempos, open(os.path.join(RAIZ, 'out', 'voz-eleven', 'tempos.json'), 'w'), ensure_ascii=False, indent=1)
print(len(tempos), 'falas; total', round(sum(t['d'] for t in tempos.values()), 1), 's')
