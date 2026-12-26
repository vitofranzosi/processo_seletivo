"""Som da demonstração B: cama e piano de Apple Loops, desenho de som sintetizado e locução-guia.

**De onde vem cada coisa.** A cama ("Afloat Pad") e o piano ("Longing Piano") são Apple Loops, os
mesmos dois que o filme de 14/10 usou na frase e no encerramento; vêm com o GarageBand, em Dó menor.
Os efeitos (grave da marca, sopros, a queda do ponto, os toques do barema) são sintetizados aqui, e
caem nos instantes que as cenas declaram (out/cues-b.json). A locução é a guia do macOS.

**Ninguém ouviu esta mixagem.** Os níveis são medidos (EBU R128); se os dois loops combinam, se o
piano entra bem na marca, é escuta de quem aprova. A trilha definitiva é decisão da proposta.

Uso: uv run --no-project --with numpy python tools/audio-b.py
Saídas: out/trilha-b.wav (sem locução, sem ceder), out/voz-b.wav, out/mix-b.wav (tudo).
"""
import json
import os
import subprocess
import wave

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, '..', 'out')
SR = 48000
LOOPS = '/Library/Audio/Apple Loops/Apple/01 Hip Hop'
dados = json.load(open(os.path.join(OUT, 'cues-b.json'), encoding='utf-8'))
DUR = dados['dur']
N = int((DUR + 2) * SR)
cama = np.zeros((2, N))
efeitos = np.zeros((2, N))
voz = np.zeros((2, N))
rs = np.random.default_rng(23)


def loop(nome):
    """Decodifica um Apple Loop (.caf) para estéreo float a 48 kHz."""
    bruto = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(LOOPS, nome + '.caf'), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
                           check=True, capture_output=True).stdout
    return np.frombuffer(bruto, dtype=np.float32).reshape(-1, 2).T.astype(float)


def tempo(d):
    return np.arange(int(d * SR)) / SR


def por(buf, t, sinal, ganho=1.0, pan=0.0, entra=0.0, sai=0.0):
    i = int(round(t * SR))
    if sinal.ndim == 1:
        e, d = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        sinal = np.vstack([sinal * e, sinal * d])
    sinal = sinal.copy()
    if entra:
        k = min(sinal.shape[1], int(entra * SR)); sinal[:, :k] *= np.linspace(0, 1, k) ** 2
    if sai:
        k = min(sinal.shape[1], int(sai * SR)); sinal[:, -k:] *= np.linspace(1, 0, k) ** 2
    n = min(sinal.shape[1], N - i)
    if n > 0 and i >= 0:
        buf[:, i:i + n] += sinal[:, :n] * ganho


def nivel(x):
    return np.sqrt((x ** 2).mean()) + 1e-9


T = {c['type'] + str(c.get('n', '')): c['t'] for c in dados['cues']}
marca = next(c['t'] for c in dados['cues'] if c['type'] == 'marca')
celular = next(c['t'] for c in dados['cues'] if c['type'] == 'celular')
corte_virada = [c['t'] for c in dados['cues'] if c['type'] == 'linha'][-1]

# --- cama: o pad atravessa o trecho, emendado em si mesmo com fusão de 2 s ---
pad = loop('Afloat Pad')
pad *= 0.05 / nivel(pad)
passo = pad.shape[1] / SR - 2.0
for k in range(int(DUR / passo) + 1):
    por(cama, k * passo, pad, 1.0, entra=2.0, sai=2.0)
# --- piano: entra com a marca e volta quando o celular sobe; cala na virada ---
piano = loop('Longing Piano')
piano *= 0.06 / nivel(piano)
por(cama, marca, piano, 1.0, entra=0.05, sai=2.5)
por(cama, celular, piano[:, :int(min(piano.shape[1] / SR, DUR - celular + 0.5) * SR)], 1.0, entra=0.3, sai=2.0)


def sopro(d, f0, f1):
    t = tempo(d)
    fase = np.cumsum(2 * np.pi * (f0 * (f1 / f0) ** (t / d)) / SR)
    ar = np.convolve(rs.standard_normal(t.size), np.ones(200) / 200, 'same') * 6
    return np.sin(fase) * (0.3 + 0.7 * ar) * np.sin(np.pi * t / d) ** 2


def grave(f, d, decai):
    t = tempo(d)
    return np.sin(2 * np.pi * f * t) * np.exp(-t / decai) * np.clip(t / 0.008, 0, 1)


def sino(midi, d=1.8, decai=0.45):
    t = tempo(d)
    f = 440.0 * 2 ** ((midi - 69) / 12)
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2.01 * f * t) * np.exp(-t / 0.2)) * np.exp(-t / decai) * np.clip(t / 0.004, 0, 1)


for c in dados['cues']:
    t, tipo, n = c['t'], c['type'], c.get('n', 0)
    if tipo == 'linha':
        por(efeitos, t, sopro(1.5, 260, 620), 0.03)
    elif tipo == 'abre':
        por(efeitos, t, sino(67 if n == 0 else 63, 1.6), 0.07, pan=-0.3 if n == 0 else 0.3)      # sol para quem conduz, mi bemol para quem busca
    elif tipo == 'recolhe':
        por(efeitos, t, sopro(0.75, 500, 1400), 0.04)
    elif tipo == 'marca':
        por(efeitos, t, grave(65.4, 2.6, 0.75), 0.34)
        for j, m in enumerate([60, 67, 72]):
            por(efeitos, t + 0.015 * j, sino(m, 2.6, 0.7), 0.06, pan=-0.3 + 0.3 * j)
    elif tipo == 'corte':
        por(efeitos, t, grave(49.0, 0.9, 0.22), 0.26 if n == 0 else 0.14)
    elif tipo == 'item':
        tt = tempo(0.1)
        por(efeitos, t, np.sin(2 * np.pi * 1568 * tt) * np.exp(-tt / 0.018), 0.035, pan=0.2)
    elif tipo == 'total':
        por(efeitos, t, sino(79, 1.6), 0.07)
    elif tipo == 'frase':
        por(efeitos, t, grave(55.0 if n == 0 else 65.4, 1.4, 0.4), 0.24)
    elif tipo == 'cai':
        tt = tempo(0.5)                                             # o ponto cai: um tom que desce uma oitava
        f = 523.25 * (0.5 ** (tt / 0.32)).clip(0.5, 1)
        por(efeitos, t, np.sin(np.cumsum(2 * np.pi * f / SR)) * np.exp(-tt / 0.2), 0.10)
        por(efeitos, t + 0.3, grave(58.3, 1.2, 0.35), 0.24)
    elif tipo == 'celular':
        por(efeitos, t - 0.1, sopro(1.2, 220, 760), 0.04)
    elif tipo == 'espelho':
        por(efeitos, t, sino(75, 2.0, 0.6), 0.07, pan=-0.3)
        por(efeitos, t + 0.22, sino(79, 2.0, 0.6), 0.07, pan=0.3)

# reverberação curta nos efeitos (os loops já vêm tratados)
tr_ = tempo(1.6)
ri = rs.standard_normal((2, tr_.size)) * np.exp(-tr_ / 0.4) * np.clip(tr_ / 0.01, 0, 1)
ri /= np.sqrt((ri ** 2).sum(axis=1, keepdims=True))
molhado = np.vstack([np.fft.irfft(np.fft.rfft(efeitos[c], N + tr_.size) * np.fft.rfft(ri[c], N + tr_.size))[:N] for c in range(2)])
# a primeira medição pôs a trilha a 3,7 LU da voz: a cama desce 4,4 dB, e cede 6 dB sob a fala
base = cama * 0.6 + efeitos + 0.2 * molhado
# a cama cala por meio segundo na virada: o corte para o preto é também um corte de som
t = np.arange(N) / SR
base *= 1 - 0.75 * np.clip(1 - np.abs(t - (corte_virada + 0.15)) / 0.5, 0, 1)
base *= np.clip(t / 0.8, 0, 1) * np.clip((DUR - t) / 1.2, 0, 1)

fala = np.zeros(N)
for f in dados['falas']:
    with wave.open(os.path.join(OUT, 'voz-b', f['id'] + '.wav')) as w:
        assert w.getframerate() == SR and w.getnchannels() == 1
        s = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768
    por(voz, f['t'], s, 0.9)
    fala[max(0, int((f['t'] - 0.15) * SR)):int((f['t'] + f['d'] + 0.25) * SR)] = 1
rampa = int(0.3 * SR)
fala = np.convolve(fala, np.ones(rampa) / rampa, 'same')


def gravar(nome, x):
    x = x[:, :int(DUR * SR)]
    pico = np.abs(x).max()
    if pico > 0.97:
        x = x * 0.97 / pico
    with wave.open(os.path.join(OUT, nome), 'w') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x.T * 32767).astype('<i2').tobytes())
    print(nome, 'pico', round(float(pico), 3))


gravar('trilha-b.wav', base)
gravar('voz-b.wav', voz)
gravar('mix-b.wav', base * (1 - 0.5 * fala) + voz)
