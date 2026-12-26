"""Põe uma locução no filme: copia as 27 falas para out/voz-f/ e acerta as durações no roteiro.

    python3 tools/usar-voz.py out/voz-kokoro/pf_dora/n      # uma das vozes abertas
    python3 tools/usar-voz.py out/voz-guia                  # volta à guia do macOS
    python3 tools/usar-voz.py <pasta da gravação>           # a voz definitiva (f01.wav … f27.wav, mono, 48 kHz)

A guia fica guardada em out/voz-guia/ na primeira troca. Depois: cues → audio-filme → render.
"""
import os, re, shutil, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..')
origem = sys.argv[1]; destino = os.path.join(RAIZ, 'out', 'voz-f'); guia = os.path.join(RAIZ, 'out', 'voz-guia')
if os.path.isdir(destino) and not os.path.isdir(guia):
    shutil.copytree(destino, guia)
os.makedirs(destino, exist_ok=True)
roteiro = os.path.join(RAIZ, 'roteiro-filme.js'); texto = open(roteiro, encoding='utf-8').read()
falas = re.findall(r"id: '([a-z]\d+)', t: ([\d.]+), d: ([\d.]+)", texto)
for i, (fid, t, d) in enumerate(falas):
    arq = os.path.join(origem, fid + '.wav')
    if os.path.abspath(origem) != os.path.abspath(destino):
        shutil.copyfile(arq, os.path.join(destino, fid + '.wav'))
    nova = round(float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', arq])), 2)
    prox = float(falas[i + 1][1]) if i + 1 < len(falas) else float(re.search(r'DURACAO = ([\d.]+)', texto).group(1))
    if float(t) + nova + 0.15 > prox:
        print(f"  ! {fid} ({nova} s) invade a fala seguinte, que começa em {prox}: ajuste os tempos em roteiro-filme.js")
    texto = texto.replace(f"id: '{fid}', t: {t}, d: {d}", f"id: '{fid}', t: {t}, d: {nova}")
open(roteiro, 'w', encoding='utf-8').write(texto)
print('locução em uso:', origem)
