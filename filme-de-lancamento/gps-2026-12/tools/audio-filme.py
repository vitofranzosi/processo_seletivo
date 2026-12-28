"""Som do FILME (3:00): cama e piano de Apple Loops, pulso e desenho de som sintetizados, locução-guia.

**De onde vem cada coisa.** A cama ("Afloat Pad") e o piano ("Longing Piano") são Apple Loops, os
mesmos dois que o filme de 14/10 usou na frase e no encerramento; vêm com o GarageBand, em Dó menor.
Os efeitos (grave da marca, sopros, a queda do ponto, os toques do barema) são sintetizados aqui, e
caem nos instantes que as cenas declaram (out/cues-f.json). A locução é a guia do macOS.

**Ninguém ouviu esta mixagem.** Os níveis são medidos (EBU R128); se os dois loops combinam, se o
piano entra bem na marca, é escuta de quem aprova. A trilha definitiva é decisão da proposta.

Uso: uv run --no-project --with numpy --with pyloudnorm python tools/audio-filme.py
Saídas: out/trilha-f.wav (sem locução, sem ceder), out/voz-f.wav, out/mix-f.wav (tudo).
"""
import json
import os
import subprocess
import wave

import numpy as np
import pyloudnorm

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, '..', 'out')
# VOZ=<pasta com f01.wav…> e SUFIXO=<nome> montam a mesma trilha com outra locução (teste de vozes)
VOZ = os.environ.get('VOZ', os.path.join(OUT, 'voz-f'))
SUFIXO = os.environ.get('SUFIXO', 'f')
SR = 48000
LOOPS = '/Library/Audio/Apple Loops/Apple/01 Hip Hop'
dados = json.load(open(os.path.join(OUT, 'cues-f.json'), encoding='utf-8'))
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


pianos = [(c['t'], c.get('d')) for c in dados['cues'] if c['type'] == 'piano']
crescem = [(c['t'], c['d']) for c in dados['cues'] if c['type'] == 'cresce']
pulsos = [(c['t'], c['d']) for c in dados['cues'] if c['type'] == 'pulso']
silencios = [c['t'] for c in dados['cues'] if c['type'] == 'silencio']

# --- cama: o pad atravessa o trecho, emendado em si mesmo com fusão de 2 s ---
pad = loop('Afloat Pad')
pad *= 0.05 / nivel(pad)
passo = pad.shape[1] / SR - 2.0
for k in range(int(DUR / passo) + 1):
    por(cama, k * passo, pad, 1.0, entra=2.0, sai=2.0)
# --- piano: entra com a marca e volta quando o celular sobe; cala na virada ---
piano = loop('Longing Piano')
piano *= 0.06 / nivel(piano)
# `d` encurta a entrada: a seguinte começa quando esta acaba de sair, e as duas não se cruzam
for tp, dp in pianos:
    limite = min(piano.shape[1] / SR, DUR - tp - 0.3, (dp + 1.2) if dp else 1e9)
    por(cama, tp, piano[:, :int(max(0.5, limite) * SR)], 1.0, entra=0.08, sai=2.5 if not dp else 1.6)

# --- pulso: arpejo de Dó menor com sétima, em colcheias, bem atrás — dá andamento aos trechos de produto
ARP = [60, 63, 67, 70, 67, 63]
for inicio, d in pulsos:
    for i in range(int(d / 0.375)):
        tt = tempo(0.34)
        f = 440.0 * 2 ** ((ARP[i % 6] + (12 if i % 12 >= 6 else 0) - 69) / 12)
        borda = min(1.0, i * 0.375 / 2.0, (d - i * 0.375) / 2.0)          # entra e sai em dois segundos
        por(cama, inicio + i * 0.375, np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.09), 0.035 * max(0.0, borda), pan=0.35 * (-1) ** i)


# MUSICA=<arquivo>: a trilha composta para o filme entra no lugar da cama, do piano e do pulso acima.
# Desde a versão 13 ela é o padrão (a peça montada por tools/montar-musica.py); MUSICA= vazio volta à antiga.
# Ela começa no zero e entra no volume que a trilha antiga tinha, medido: assim a relação com a voz
# e com os efeitos, que já foi acertada, não muda só porque o arquivo veio mais alto ou mais baixo
MUSICA = os.environ.get('MUSICA', os.path.join(OUT, 'musica', 'trilha-montada.wav'))
if MUSICA:
    med = pyloudnorm.Meter(SR)
    antiga = med.integrated_loudness(cama[:, :int(DUR * SR)].T)
    bruto = subprocess.run(['ffmpeg', '-v', 'error', '-i', MUSICA, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], check=True, capture_output=True).stdout
    m = np.frombuffer(bruto, dtype=np.float32).reshape(-1, 2).T.astype(float)[:, :int(DUR * SR)]
    m = m * 10 ** ((antiga - med.integrated_loudness(m.T)) / 20)
    cama = np.zeros((2, N)); cama[:, :m.shape[1]] = m
    # a peça traz a própria forma (os silêncios e o fecho): as marcas que a trilha antiga recebia das cenas saem
    crescem = []; silencios = []; pianos = []; pulsos = []
    print('música: %s, %.1f s, posta a %.1f LUFS (o nível da trilha antiga)' % (os.path.basename(MUSICA), m.shape[1] / SR, antiga))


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
        # sol para quem conduz, mi bemol para quem busca; no fecho (n = 2), as duas notas juntas e o dó
        for m in ([67], [63], [60, 63, 67])[n]:
            por(efeitos, t, sino(m, 1.8), 0.07, pan={67: -0.3, 63: 0.3}.get(m, 0.0))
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
    elif tipo == 'passo':
        por(efeitos, t, sopro(1.1, 300, 900), 0.035)
        por(efeitos, t + 1.1, sino(67, 1.6), 0.07)
    elif tipo == 'celular':
        por(efeitos, t - 0.1, sopro(1.2, 220, 760), 0.04)
    elif tipo == 'espelho':
        por(efeitos, t, sino(75, 2.0, 0.6), 0.07, pan=-0.3)
        por(efeitos, t + 0.22, sino(79, 2.0, 0.6), 0.07, pan=0.3)

# No lugar dos efeitos sintetizados acima entram os gerados e montados por tools/efeitos-filme.py
# (out/efeitos-f.wav), já com o lado e a força de cada entrada. Também é o padrão desde a versão 13;
# EFEITOS= vazio volta aos sintetizados
EFEITOS = bool(os.environ.get('EFEITOS', '1'))
if EFEITOS:
    with wave.open(os.path.join(OUT, 'efeitos-f.wav')) as w:
        assert w.getframerate() == SR and w.getnchannels() == 2
        fx = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float).reshape(-1, 2).T / 32768
    efeitos = np.zeros((2, N)); efeitos[:, :fx.shape[1]] = fx
    # os dois sons que o público deve lembrar (o selo e a vaga) tocam sozinhos: a música abre espaço
    silencios += [e['t'] + 0.15 for e in json.load(open(os.path.join(OUT, 'efeitos-cues.json'), encoding='utf-8'))['entradas'] if e['pico'] >= 0.4]

# reverberação curta nos efeitos (os loops já vêm tratados)
tr_ = tempo(1.6)
ri = rs.standard_normal((2, tr_.size)) * np.exp(-tr_ / 0.4) * np.clip(tr_ / 0.01, 0, 1)
ri /= np.sqrt((ri ** 2).sum(axis=1, keepdims=True))
molhado = np.vstack([np.fft.irfft(np.fft.rfft(efeitos[c], N + tr_.size) * np.fft.rfft(ri[c], N + tr_.size))[:N] for c in range(2)])
# a primeira medição pôs a trilha a 3,7 LU da voz: a cama desce 4,4 dB, e cede 6 dB sob a fala
# no filme a fala ocupa um terço do tempo: a música sobe 3 dB nos trechos sem voz e cede 8 dB sob ela
if EFEITOS:
    # a força de cada entrada já foi decidida na montagem; a sala é a mesma para todas, e curta.
    # Os efeitos não cedem sob a fala: são baixos por construção, e os fortes caem fora dela
    base = cama * 0.6 * 1.4
    fxs = efeitos + 0.10 * molhado
else:
    base = (cama * 0.6 + efeitos + 0.2 * molhado) * 1.4
    fxs = np.zeros((2, N))
# a música cala por meio segundo na virada e antes da assinatura: o corte é também de som
t = np.arange(N) / SR
for ts in silencios:
    base *= 1 - 0.8 * np.clip(1 - np.abs(t - ts) / 0.5, 0, 1)
# o fecho cresce pouco: 2 dB, do instante marcado até o fim do trecho, e fica
for tc, dc in crescem:
    base *= 1 + 0.26 * np.clip((t - tc) / dc, 0, 1)
base *= np.clip(t / 0.8, 0, 1) * np.clip((DUR - 0.6 - t) / 3.4, 0, 1)

# a música fica ao menos PISO LU abaixo de cada fala. Na versão 11 ela chegava a 7 LU de algumas
# (onde a cama cresce, no fecho, e sob as falas mais contidas): ali cede até 4 dB além dos 8 de sempre
PISO = 10.0
medidor = pyloudnorm.Meter(SR, block_size=0.4)
fala = np.zeros(N)
fundo = np.zeros(N)      # quanto a música cede em cada instante (0,6 = 8 dB)
for f in dados['falas']:
    with wave.open(os.path.join(VOZ, f['id'] + '.wav')) as w:
        assert w.getframerate() == SR and w.getnchannels() == 1
        s = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768
    por(voz, f['t'], s, 0.9)
    # a música cede pelo tempo que a fala gravada dura, e não pelo que o roteiro supõe
    a, b = max(0, int((f['t'] - 0.15) * SR)), int((f['t'] + s.size / SR + 0.25) * SR)
    fala[a:b] = 1
    i, j = int(f['t'] * SR), int(f['t'] * SR) + max(s.size, SR)
    sobra = medidor.integrated_loudness(voz[:, i:j].T) - medidor.integrated_loudness((base[:, i:j] * 0.4).T)
    a_mais = float(np.clip(PISO - sobra, 0, 4))
    fundo[a:b] = np.maximum(fundo[a:b], 1 - 0.4 * 10 ** (-a_mais / 20))
    if a_mais > 0.05:
        print('  %s: a música cede mais %.1f dB (estava a %.1f LU da voz)' % (f['id'], a_mais, sobra))
rampa = int(0.3 * SR)
fala = np.convolve(fundo, np.ones(rampa) / rampa, 'same')


def gravar(nome, x):
    x = x[:, :int(DUR * SR)]
    pico = np.abs(x).max()
    if pico > 0.97:
        x = x * 0.97 / pico
    with wave.open(os.path.join(OUT, nome), 'w') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x.T * 32767).astype('<i2').tobytes())
    print(nome, 'pico', round(float(pico), 3))


gravar(f'trilha-{SUFIXO}.wav', base + fxs)
gravar(f'voz-{SUFIXO}.wav', voz)
gravar(f'mix-{SUFIXO}.wav', base * (1 - fala) + fxs + voz)
