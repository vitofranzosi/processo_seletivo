"""Monta a audicao dos efeitos: um video em que cada som toca nas suas variacoes, com o nome na tela.

Quem aprova ouve um som de cada vez, sabendo qual e, para que serve e qual variacao esta no filme.

    uv run --no-project --with numpy --with pillow python tools/audicao-efeitos.py   ->  out/efeitos/audicao-dos-efeitos.mp4
"""
import json, os, subprocess, textwrap, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..')
SR = 48000; W, H = 1280, 720; PAUSA = 0.9
d = json.load(open(os.path.join(RAIZ, 'roteiro', 'efeitos-eleven.json'), encoding='utf-8'))
cues = json.load(open(os.path.join(RAIZ, 'out', 'efeitos-cues.json'), encoding='utf-8'))['entradas']
tmp = os.path.join(RAIZ, 'out', 'efeitos', 'audicao'); os.makedirs(tmp, exist_ok=True)
fonte = lambda t, negrito=False: ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', t, index=1 if negrito else 0)
mm = lambda t: '%d:%02d' % (int(t) // 60, int(t) % 60)
audio = []; lista = []
for codigo, s in d['sons'].items():
    quando = sorted({mm(c['t']) for c in cues if c['som'] == codigo})
    for n in (1, 2, 3):
        arq = os.path.join(RAIZ, 'out', 'efeitos', 'bruto', '%s-%d.mp3' % (codigo, n))
        if not os.path.exists(arq): continue
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', arq, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], check=True, capture_output=True).stdout, dtype=np.float32).reshape(-1, 2)
        x = x / max(1e-6, np.abs(x).max()) * 0.5                 # todas no mesmo pico, para comparar o timbre e nao o volume
        x = np.vstack([np.zeros((int(0.35 * SR), 2)), x, np.zeros((int(PAUSA * SR), 2))]); audio.append(x)
        im = Image.new('RGB', (W, H), (8, 18, 14)); g = ImageDraw.Draw(im)
        g.text((80, 90), codigo, font=fonte(40, True), fill=(87, 202, 115))
        g.text((80, 150), s['nome'], font=fonte(84, True), fill=(255, 255, 255))
        g.text((80, 270), s['para'], font=fonte(34), fill=(200, 210, 205))
        g.text((80, 330), 'entra %d vez%s no filme: %s' % (len([c for c in cues if c['som'] == codigo]), '' if len([c for c in cues if c['som'] == codigo]) == 1 else 'es', ', '.join(quando[:9]) + (' …' if len(quando) > 9 else '')), font=fonte(26), fill=(140, 155, 148))
        for k in (1, 2, 3):
            x0 = 80 + (k - 1) * 250; atual = k == n; usado = d['em_uso'][codigo]['arquivo'] == '%s-%d' % (codigo, k)
            g.rounded_rectangle([x0, 470, x0 + 220, 590], 16, fill=(87, 202, 115) if atual else (24, 40, 33), outline=(87, 202, 115) if usado else None, width=4)
            g.text((x0 + 24, 488), 'variação %d' % k, font=fonte(30, True), fill=(8, 18, 14) if atual else (150, 165, 158))
            if usado: g.text((x0 + 24, 540), 'no filme', font=fonte(24), fill=(8, 18, 14) if atual else (87, 202, 115))
        u = d['em_uso'][codigo]
        frase = 'no filme: ' + u['arquivo'] + (' (afinada %+g semitons)' % u['tom'] if u.get('tom') else '') + ' — ' + u['porque']
        for i, linha in enumerate(textwrap.wrap(frase, 104)[:3]): g.text((80, 622 + 28 * i), linha, font=fonte(22), fill=(140, 155, 148))
        img = os.path.join(tmp, '%s-%d.png' % (codigo, n)); im.save(img)
        lista.append("file '%s'\nduration %.3f" % (img, x.shape[0] / SR))
som = np.vstack(audio)
with wave.open(os.path.join(tmp, 'audicao.wav'), 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((som * 32767).astype('<i2').tobytes())
open(os.path.join(tmp, 'lista.txt'), 'w').write('\n'.join(lista) + '\n' + lista[-1].split('\n')[0] + '\n')
saida = os.path.join(RAIZ, 'out', 'efeitos', 'audicao-dos-efeitos.mp4')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', os.path.join(tmp, 'lista.txt'), '-i', os.path.join(tmp, 'audicao.wav'), '-vf', 'fps=10,format=yuv420p',
                '-c:v', 'libx264', '-crf', '24', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', saida], check=True)
print(saida, round(som.shape[0] / SR, 1), 's')
