"""Mede cada variacao de efeito sonoro (out/efeitos/bruto/<som>-<n>.mp3), para a pre-escolha.

Quem monta o filme nao ouve: esta medida diz o que da para dizer sem ouvido. Quantos ataques o som
tem e quando (um toque, duas notas, tres notas, oito cartas), a altura de cada nota e se ela sobe ou
desce, onde o som comeca e quanto dura de fato, se e mais tom ou mais ruido, o pico e a cauda. Nao diz
se o som e bonito: isso e de quem ouve.

    uv run --no-project --with numpy --with librosa python tools/medir-efeitos.py   ->  out/efeitos/medidas.json
"""
import glob, json, os, subprocess
import numpy as np, librosa

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..')
SR = 48000; res = {}
for arq in sorted(glob.glob(os.path.join(RAIZ, 'out', 'efeitos', 'bruto', '*.mp3'))):
    nome = os.path.basename(arq)[:-4]
    bruto = subprocess.run(['ffmpeg', '-v', 'error', '-i', arq, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], check=True, capture_output=True).stdout
    x = np.frombuffer(bruto, dtype=np.float32).astype(float); pico = float(np.abs(x).max()) + 1e-9
    env = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, 'same'))      # envoltoria de 10 ms
    alto = np.flatnonzero(env > 0.05 * env.max())
    ini, fim = alto[0] / SR, alto[-1] / SR
    ataques = librosa.onset.onset_detect(y=x, sr=SR, hop_length=256, backtrack=False, delta=0.12, units='time')
    ataques = [float(a) for a in ataques if env[min(env.size - 1, int((a + 0.02) * SR))] > 0.12 * env.max()]
    notas = []
    for a, b in zip(ataques, ataques[1:] + [fim]):
        seg = x[int((a + 0.02) * SR):int(min(b, a + 0.4) * SR)]
        if seg.size < 2048: notas.append(None); continue
        f0 = librosa.yin(seg, fmin=70, fmax=2500, sr=SR, frame_length=2048)
        notas.append(round(float(np.median(f0)), 0))
    S = np.abs(librosa.stft(x, n_fft=2048, hop_length=512)) ** 2
    fr = librosa.fft_frequencies(sr=SR, n_fft=2048); P = S.mean(axis=1)
    res[nome] = {
        'd': round(x.size / SR, 2), 'comeca': round(ini, 2), 'acaba': round(fim, 2),
        'ataques': [round(a, 2) for a in ataques], 'notas': notas,
        'centro': round(float((fr * P).sum() / P.sum())), 'grave': round(float(10 * np.log10(P[fr < 200].sum() / P.sum() + 1e-12)), 1),
        'ruido': round(float(np.exp(np.mean(np.log(P[1:] + 1e-12))) / (np.mean(P[1:]) + 1e-12)), 3),   # 0 = tom puro, 1 = ruido
        'pico': round(pico, 2), 'cauda': round(float(20 * np.log10(env[-int(0.05 * SR):].mean() / env.max() + 1e-9)), 0),
    }
json.dump(res, open(os.path.join(RAIZ, 'out', 'efeitos', 'medidas.json'), 'w'), indent=1)
for n, r in res.items():
    print('%-7s d %.2f  som %.2f-%.2f  ataques %-34s notas %-30s centro %5d  grave %5.1f  ruido %.3f  pico %.2f  cauda %3.0f' % (
        n, r['d'], r['comeca'], r['acaba'], r['ataques'], [int(v) if v else 0 for v in r['notas']], r['centro'], r['grave'], r['ruido'], r['pico'], r['cauda']))
