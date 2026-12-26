"""Mede a duração de cada fala gravada (out/voz-f/<id>.wav) e diz o que mudar em roteiro-filme.js.

Uso, depois de trocar a locução-guia pela gravação definitiva (WAV mono, 48 kHz, um arquivo por fala):
    python3 tools/medir-voz.py
A fala começa no `t` do roteiro; se a nova duração invadir a fala seguinte, o roteiro avisa aqui.
"""
import json, os, re, subprocess
AQUI = os.path.dirname(os.path.abspath(__file__))
roteiro = open(os.path.join(AQUI, '..', 'roteiro-filme.js'), encoding='utf-8').read()
falas = re.findall(r"id: '([a-z]\d+)', t: ([\d.]+), d: ([\d.]+)", roteiro)
for i, (fid, t, d) in enumerate(falas):
    arq = os.path.join(AQUI, '..', 'out', 'voz-f', fid + '.wav')
    nova = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', arq]))
    prox = float(falas[i + 1][1]) if i + 1 < len(falas) else float(re.search(r'DURACAO = ([\d.]+)', roteiro).group(1))
    aviso = '  <-- invade a fala seguinte' if float(t) + nova + 0.2 > prox else ('  (mudou)' if abs(nova - float(d)) > 0.05 else '')
    print(f"{fid}  t={t:>6}  d: {d} -> {nova:.2f}{aviso}")
