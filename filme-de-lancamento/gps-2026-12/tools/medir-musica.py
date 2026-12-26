"""Mede a trilha gerada contra o plano (roteiro/musica-plano.json): quem monta o filme nao ouve.

Para cada trecho do plano: o volume, quantos ataques por segundo (ha pulso ou nao), o brilho. E, da
peca inteira: a duracao, o tom mais provavel, o andamento e onde ha silencio. Diz se a forma pedida
aconteceu nos tempos do filme; nao diz se a musica e boa.

    uv run --no-project --with numpy --with librosa python tools/medir-musica.py out/musica/trilha.mp3
"""
import json, os, subprocess, sys
import numpy as np, librosa

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..')
SR = 22050; arq = sys.argv[1]
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', arq, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], check=True, capture_output=True).stdout, dtype=np.float32).astype(float)
plano = json.load(open(os.path.join(RAIZ, 'roteiro', 'musica-plano.json'), encoding='utf-8'))['plano']['sections']
mm = lambda t: '%d:%04.1f' % (int(t) // 60, t % 60)
db = lambda v: 20 * np.log10(np.sqrt(np.mean(v ** 2)) + 1e-9)
print('duracao %.2f s; pico %.2f; volume medio %.1f dB' % (x.size / SR, np.abs(x).max(), db(x)))
tempo, _ = librosa.beat.beat_track(y=x, sr=SR); print('andamento estimado: %.0f bpm' % float(np.atleast_1d(tempo)[0]))
cr = librosa.feature.chroma_cqt(y=x, sr=SR).mean(axis=1)
MAIOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]); MENOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
NOMES = ['Dó', 'Dó#', 'Ré', 'Mi b', 'Mi', 'Fá', 'Fá#', 'Sol', 'Lá b', 'Lá', 'Si b', 'Si']
tons = sorted([(np.corrcoef(np.roll(p, k), cr)[0, 1], NOMES[k] + m) for k in range(12) for p, m in ((MAIOR, ' maior'), (MENOR, ' menor'))], reverse=True)
print('tom mais provavel: ' + ', '.join('%s (%.2f)' % (n, c) for c, n in tons[:3]))
at = librosa.onset.onset_detect(y=x, sr=SR, units='time')
print('\n%-10s %-7s %6s %9s %10s %8s' % ('trecho', 'comeca', 'dura', 'volume dB', 'ataques/s', 'brilho'))
t = 0
for s in plano:
    d = s['duration_ms'] / 1000; v = x[int(t * SR):int((t + d) * SR)]
    cen = float(librosa.feature.spectral_centroid(y=v, sr=SR).mean()) if v.size > 2048 else 0
    print('%-10s %-7s %5.1fs %9.1f %10.2f %8.0f' % (s['section_name'], mm(t), d, db(v), np.sum((at >= t) & (at < t + d)) / d, cen)); t += d
env = np.array([db(x[i:i + SR // 10]) for i in range(0, x.size - SR // 10, SR // 20)]); quieto = env < env.max() - 38
print('\nsilencios (38 dB abaixo do pico, 0,2 s ou mais):')
i = 0
while i < quieto.size:
    if quieto[i]:
        j = i
        while j < quieto.size and quieto[j]: j += 1
        if (j - i) * 0.05 >= 0.2: print('  %s a %s' % (mm(i * 0.05), mm(j * 0.05)))
        i = j
    else: i += 1
print('\nvolume a cada 5 s (dB): ' + ' '.join('%.0f' % db(x[i:i + 5 * SR]) for i in range(0, x.size - SR, 5 * SR)))
