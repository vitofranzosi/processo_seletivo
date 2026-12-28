"""Trilha, efeitos e locução-guia da demonstração, sintetizados e mixados com numpy.

A trilha é de autoria própria (síntese aditiva): não usa amostra, loop nem obra de terceiros, e por
isso não depende de licença. Os efeitos caem nos instantes que as cenas declaram (out/cues.json) e
a locução-guia (out/voz/*.wav, `say -v Luciana`) abaixa a música enquanto fala.

Uso: uv run --no-project --with numpy python tools/audio.py
Saídas: out/musica.wav (trilha + efeitos), out/voz.wav (só a locução), out/mix.wav (tudo).

Ninguém ouviu esta mixagem: os níveis foram conferidos por medição (EBU R128), e a escuta é de
quem aprova a proposta.
"""
import json
import os
import wave

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, '..', 'out')
SR = 48000
dados = json.load(open(os.path.join(OUT, 'cues-a.json'), encoding='utf-8'))
DUR = dados['dur']
N = int((DUR + 2) * SR)
musica = np.zeros((2, N))
efeitos = np.zeros((2, N))
voz = np.zeros((2, N))


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def tempo(d):
    return np.arange(int(d * SR)) / SR


def por(buf, t, sinal, ganho=1.0, pan=0.0):
    i = int(round(t * SR))
    if sinal.ndim == 1:
        e, d = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        sinal = np.vstack([sinal * e, sinal * d])
    n = min(sinal.shape[1], N - i)
    if n > 0 and i >= 0:
        buf[:, i:i + n] += sinal[:, :n] * ganho


def envelope(d, ataque, soltura):
    t = tempo(d)
    return np.clip(t / ataque, 0, 1) * np.clip((d - t) / soltura, 0, 1)


# --- cama harmônica: quatro acordes de 4 s em Dó maior, vozes de seno com leve desafinação ---
ACORDES = [[48, 55, 64, 71, 74], [45, 52, 60, 67, 71], [41, 53, 60, 64, 69], [43, 55, 59, 62, 69]]   # Cmaj9, Am9, Fmaj7, G6/9
COMPASSO = 4.0
for k in range(int(DUR / COMPASSO) + 1):
    notas, d = ACORDES[k % 4], COMPASSO + 1.6
    t = tempo(d)
    env = envelope(d, 1.4, 1.6)
    for j, m in enumerate(notas):
        f = hz(m)
        som = sum(np.sin(2 * np.pi * f * (1 + des) * t + j) for des in (-0.0025, 0.0, 0.0025)) / 3
        som += 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 2.5)
        tremolo = 1 + 0.12 * np.sin(2 * np.pi * 0.23 * t + j)
        por(musica, k * COMPASSO, som * env * tremolo, 0.045 if j else 0.07, pan=(-0.5 + j * 0.25))

# --- pulso leve a partir da entrada das telas: arpejo em colcheias, bem atrás ---
T_PAINEL = next(c['t'] for c in dados['cues'] if c['type'] == 'painel')
passo = 0.5
for i in range(int((DUR - 1.2 - T_PAINEL) / passo)):
    t0 = T_PAINEL + 0.5 + i * passo
    ac = ACORDES[int(t0 / COMPASSO) % 4]
    m = ac[[1, 2, 3, 2][i % 4]] + 12
    t = tempo(0.45)
    por(musica, t0, np.sin(2 * np.pi * hz(m) * t) * np.exp(-t / 0.11), 0.05, pan=0.3 * (-1) ** i)

# --- efeitos ---
PENTA = [72, 74, 76, 79, 81, 84]          # cada marco da rota sobe um grau: o caminho "anda"


def sino(m, d=1.6):
    t = tempo(d)
    f = hz(m)
    return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2.01 * f * t) * np.exp(-t / 0.25)) * np.exp(-t / 0.42) * np.clip(t / 0.004, 0, 1)


def sopro(d, f0, f1, rs):
    """ruído filtrado que varre de f0 a f1: abertura, recolhimento e entrada do painel"""
    n = int(d * SR)
    ruido = rs.standard_normal(n)
    t = tempo(d)
    f = f0 * (f1 / f0) ** (t / d)
    fase = np.cumsum(2 * np.pi * f / SR)
    # ressonador simples: o ruído modula uma portadora que varre, o que dá "ar" sem chiado largo
    som = np.sin(fase) * (0.35 + 0.65 * np.convolve(ruido, np.ones(240) / 240, 'same') * 6)
    return som * np.sin(np.pi * t / d) ** 2


rs = np.random.default_rng(11)
n_marco = 0
for c in dados['cues']:
    t, tipo = c['t'], c['type']
    if tipo == 'marco':
        por(efeitos, t, sino(PENTA[min(n_marco, 5)]), 0.11, pan=-0.6 + 0.24 * n_marco)
        n_marco += 1
    elif tipo == 'abre':
        por(efeitos, t, sopro(1.3, 300, 900, rs), 0.035)
    elif tipo == 'recolhe':
        por(efeitos, t, sopro(1.6, 900, 260, rs), 0.035)
    elif tipo == 'marca':
        tt = tempo(2.4)
        por(efeitos, t, np.sin(2 * np.pi * 65.4 * tt) * np.exp(-tt / 0.7) * np.clip(tt / 0.01, 0, 1), 0.30)
        for j, m in enumerate([60, 67, 72, 76]):
            por(efeitos, t + 0.02 * j, sino(m, 2.4), 0.05, pan=-0.4 + 0.27 * j)
    elif tipo == 'painel':
        por(efeitos, t - 0.25, sopro(1.1, 240, 700, rs), 0.04)
    elif tipo == 'dito':
        tt = tempo(0.12)
        por(efeitos, t, np.sin(2 * np.pi * 1760 * tt) * np.exp(-tt / 0.02), 0.03)

# --- reverberação curta comum a trilha e efeitos: ruído com decaimento exponencial ---
tr_ = tempo(1.8)
ri = rs.standard_normal((2, tr_.size)) * np.exp(-tr_ / 0.45) * np.clip(tr_ / 0.01, 0, 1)
ri /= np.sqrt((ri ** 2).sum(axis=1, keepdims=True))
seco = musica * 0.8 + efeitos
molhado = np.vstack([np.fft.irfft(np.fft.rfft(seco[c], N + tr_.size) * np.fft.rfft(ri[c], N + tr_.size))[:N] for c in range(2)])
# a primeira medição deu −32,7 LUFS para a trilha, 16 LU abaixo da voz: some num auditório. +5 dB.
base = (seco + 0.22 * molhado) * 1.8

# --- locução-guia, e a música que cede enquanto ela fala ---
fala_ativa = np.zeros(N)
for f in dados['falas']:
    caminho = os.path.join(OUT, 'voz', f['id'] + '.wav')
    with wave.open(caminho) as w:
        assert w.getframerate() == SR and w.getnchannels() == 1
        s = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768
    por(voz, f['t'], s, 0.9)
    a, b = int((f['t'] - 0.15) * SR), int((f['t'] + f['d'] + 0.25) * SR)
    fala_ativa[max(0, a):b] = 1
rampa = int(0.3 * SR)
fala_ativa = np.convolve(fala_ativa, np.ones(rampa) / rampa, 'same')
base *= 1 - 0.5 * fala_ativa                       # −6 dB sob a voz

# fades de início e fim
t = np.arange(N) / SR
base *= np.clip(t / 0.8, 0, 1) * np.clip((DUR - t) / 1.2, 0, 1)


def gravar(nome, x):
    x = x[:, :int(DUR * SR)]
    pico = np.abs(x).max()
    if pico > 0.97:
        x = x * 0.97 / pico
    with wave.open(os.path.join(OUT, nome), 'w') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x.T * 32767).astype('<i2').tobytes())
    print(nome, 'pico', round(float(pico), 3))


gravar('musica-a.wav', base)
gravar('voz-a.wav', voz)
gravar('mix-a.wav', base + voz)
