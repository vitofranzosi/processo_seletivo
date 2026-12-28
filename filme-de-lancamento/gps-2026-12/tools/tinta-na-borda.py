"""Procura texto atravessado pela borda de um cartão, nos quadros do arquivo renderizado.

    uv run --no-project --with pillow --with numpy python tools/tinta-na-borda.py out/auditoria-camera.json <filme.mp4 | pasta de quadros> <pasta de saída>

Para cada cartão que tools/auditar-camera.mjs listou, tira do MP4 o quadro do fim do intervalo em que
ele aparece (com a revelação, se houver, já terminada) e mede, numa faixa de 3 px logo dentro de cada
uma das quatro bordas, as corridas de pixels escuros ao longo da borda. Linha fina que cruza a borda
(o traço de um campo, a régua de uma tabela) dá corrida curta e é ignorada; letra cortada dá várias
corridas médias. Fundo escuro contínuo (a barra verde do portal, o visor de PDF) dá uma corrida longa
e é relatado à parte, porque é borda de componente, e não corte. Grava um recorte ampliado de cada
borda suspeita, para alguém olhar: a medida aponta, não julga.
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image

aud, filme, saida = sys.argv[1:4]
os.makedirs(saida, exist_ok=True)
cartoes = json.load(open(aud))['cartoes']
suspeitos = 0
for i, c in enumerate(cartoes):
    if c['ate'] - c['de'] < .25: continue
    t = max(c['de'], c['ate'] - .15)
    quadro = os.path.join(saida, 'q_%03d.png' % i)
    if os.path.isdir(filme):   # antes do render: os quadros de tools/quadros.mjs, tirados nos mesmos instantes
        t = round(t, 1); Image.open(os.path.join(filme, 'q_%06.1f.jpg' % t)).save(quadro)
    else:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.2f' % t, '-i', filme, '-frames:v', '1', quadro], check=True)
    rgb = np.asarray(Image.open(quadro).convert('RGB'), dtype=np.int16)
    # "tinta" é pixel escuro e sem cor: letra. O verde dos destaques e das barras do portal não conta.
    im = np.where((rgb.max(axis=2) < 150) & (rgb.max(axis=2) - rgb.min(axis=2) < 45), 0, 255)
    x, y, w, h = [int(round(v)) for v in c['caixa']]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, 1920), min(y + h, 1080)
    canto = 26   # os cantos são arredondados: fora da medida
    faixas = {'esquerda': im[y0 + canto:y1 - canto, x0 + 3:x0 + 6].min(axis=1), 'direita': im[y0 + canto:y1 - canto, x1 - 6:x1 - 3].min(axis=1),
              'topo': im[y0 + 3:y0 + 6, x0 + canto:x1 - canto].min(axis=0), 'base': im[y1 - 6:y1 - 3, x0 + canto:x1 - canto].min(axis=0)}
    for lado, f in faixas.items():
        if lado == 'base' and y + h > 1080: continue
        escuro = f < 140
        corridas, n = [], 0
        for e in list(escuro) + [False]:
            if e: n += 1
            elif n: corridas.append(n); n = 0
        medias = [r for r in corridas if 2 <= r <= 90]     # traços de letra; um pixel solto não conta
        longas = [r for r in corridas if r > 90]
        if medias or longas:
            suspeitos += 1
            tipo = 'fundo escuro contínuo' if longas and not medias else 'possível texto cortado'
            print('%s  %-10s %-28s %-9s %s  (corridas: %s)' % ('%d:%04.1f' % (t // 60, t % 60), c['cena'], c['cap'], lado, tipo, corridas[:12]))
            m = 40
            rec = {'esquerda': (x0 - m, y0, x0 + 4 * m, y1), 'direita': (x1 - 4 * m, y0, x1 + m, y1), 'topo': (x0, y0 - m, x1, y0 + 3 * m), 'base': (x0, y1 - 3 * m, x1, y1 + m)}[lado]
            rec = (max(rec[0], 0), max(rec[1], 0), min(rec[2], 1920), min(rec[3], 1080))
            Image.open(quadro).crop(rec).save(os.path.join(saida, 'borda_%03d_%s_%s.png' % (i, c['cena'], lado)))
    os.remove(quadro)
print('cartões medidos: %d · bordas suspeitas: %d' % (sum(1 for c in cartoes if c['ate'] - c['de'] >= .25), suspeitos))
