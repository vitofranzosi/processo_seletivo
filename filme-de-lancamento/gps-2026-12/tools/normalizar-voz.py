"""Iguala o volume de uma voz gerada ao nível de trabalho do filme e segura os picos com um limitador.

    python3 tools/normalizar-voz.py out/voz-kokoro/pf_dora      →  out/voz-kokoro/pf_dora/n/*.wav

O alvo (RMS de 0,21 nos trechos com fala) é o da locução-guia com que a mixagem foi equilibrada.
"""
import array, glob, json, math, os, subprocess, sys, wave
pasta = sys.argv[1]; ALVO = 0.21
tot = n = 0
arqs = sorted(glob.glob(os.path.join(pasta, '*.wav')))
for a in arqs:
    w = wave.open(a); x = array.array('h', w.readframes(w.getnframes())); w.close()
    for v in x:
        v /= 32768
        if abs(v) > 0.02: tot += v * v; n += 1
ganho = ALVO / math.sqrt(tot / n)
os.makedirs(os.path.join(pasta, 'n'), exist_ok=True); d = {}
for a in arqs:
    b = os.path.join(pasta, 'n', os.path.basename(a))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a, '-af', f'volume={ganho:.3f},alimiter=limit=0.9:attack=5:release=60:level=false', '-ar', '48000', '-ac', '1', '-c:a', 'pcm_s16le', b], check=True)
    d[os.path.basename(a)[:-4]] = round(float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', b])), 2)
json.dump(d, open(os.path.join(pasta, 'n', 'duracoes.json'), 'w'))
print(os.path.basename(pasta), 'ganho', round(ganho, 2), 'total', round(sum(d.values()), 1), 's')
