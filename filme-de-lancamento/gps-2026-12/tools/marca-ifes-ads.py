"""Prepara a marca animada do Ifes Ads para o fecho do filme, a partir do vídeo que o usuário entregou
(marca/Ifes-Ads.mp4, fundo branco, 1920 × 1080, 30 qps). Não veio arquivo vetorial: os quadros do
vídeo são a fonte, e nada é redesenhado.

O vídeo é de fundo claro e o filme, de fundo escuro. Cada ponto é separado do branco (a opacidade
sai de quanto ele se afasta do branco na direção da sua cor) e recebe a cor que o estudo da marca
do GPS indica para fundo escuro, já que as duas marcas são da mesma família e usam as mesmas três
cores: a tinta (#14241F) vira branco, o verde (#2F9E41) vira #57CA73 e o vermelho (#CD191E), #FF373E.
ESSA VERSÃO EM NEGATIVO É ADAPTAÇÃO DESTE FILME, e não peça do manual da marca.

Vão os quadros 0 a 62 (2,07 s): o ponto, o símbolo, a palavra. A frase "Oportunidades ao seu
alcance." entra depois disso e fica fora: no fecho, quem diz o que o Ifes Ads faz é a locução.

    uv run --no-project --with numpy --with pillow --with scipy python -I tools/marca-ifes-ads.py

Saída: marca/ifes-ads-quadros.png (uma grade de quadros) e as medidas, impressas, para marca.js.
"""
import os, subprocess, sys, tempfile
import numpy as np
from PIL import Image
from scipy import ndimage

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..')
VIDEO = os.path.join(RAIZ, 'marca', 'Ifes-Ads.mp4')
N = 63                                  # quadros 0..62
REC = (440, 370, 1900, 710)             # a região em que a animação acontece (x0, y0, x1, y1)
SOME = (1700, 1900)                     # a palavra entra por fora do quadro do vídeo: aqui ela esmaece, em vez de aparecer cortada
ESC = 0.6                               # a grade guarda 60% do tamanho: o fecho mostra menos que isso
COLS = 7
TINTA, VERDE, VERMELHO = (20, 36, 31), (47, 158, 65), (205, 25, 30)
SAIDA = [(255, 255, 255), (0x57, 0xCA, 0x73), (0xFF, 0x37, 0x3E)]
V = np.array([[255 - c for c in cor] for cor in (TINTA, VERDE, VERMELHO)], dtype=float)

tmp = tempfile.mkdtemp()
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', VIDEO, '-frames:v', str(N), os.path.join(tmp, '%03d.png')], check=True)
x0, y0, x1, y1 = REC; fw, fh = round((x1 - x0) * ESC), round((y1 - y0) * ESC)
linhas = -(-N // COLS); grade = Image.new('RGBA', (fw * COLS, fh * linhas), (0, 0, 0, 0))
for i in range(N):
    a = np.asarray(Image.open(os.path.join(tmp, f'{i + 1:03d}.png')).convert('RGB').crop(REC)).astype(float)
    v = 255 - a                                         # quanto cada ponto se afasta do branco
    forca = np.linalg.norm(v, axis=2)
    # a classe de cada ponto: pela razão verde/vermelho do afastamento (tinta ~0,93; verde ~0,47; vermelho ~4,6)
    razao = v[..., 1] / np.maximum(v[..., 0], 1e-6)
    classe = np.where(razao < 0.7, 1, np.where(razao > 1.6, 2, 0))
    classe = np.where(v[..., 0] < 1, np.where(v[..., 1] > 8, 2, 0), classe)
    # nas bordas a cor vem diluída (o vídeo guarda a cor com metade da resolução): cada ponto fraco
    # toma a classe do ponto firme mais próximo, até 6 px, para a borda do verde não virar branca
    firme = forca > 0.55 * np.linalg.norm(V, axis=1)[classe]
    if firme.any():
        dist, (iy, ix) = ndimage.distance_transform_edt(~firme, return_indices=True)
        classe = np.where((~firme) & (dist <= 6), classe[iy, ix], classe)
    alfa = np.clip(np.einsum('ijk,ijk->ij', v, V[classe]) / np.einsum('ijk,ijk->ij', V[classe], V[classe]), 0, 1)
    alfa = np.where(alfa < 0.03, 0, alfa)
    alfa = alfa * np.clip((SOME[1] - (np.arange(x1 - x0) + x0)) / (SOME[1] - SOME[0]), 0, 1)[None, :]
    rgba = np.dstack([np.array(SAIDA, dtype=float)[classe], alfa * 255]).round().astype(np.uint8)
    q = Image.fromarray(rgba, 'RGBA').resize((fw, fh), Image.LANCZOS)
    grade.paste(q, ((i % COLS) * fw, (i // COLS) * fh))
destino = os.path.join(RAIZ, 'marca', 'ifes-ads-quadros.png'); grade.save(destino, optimize=True)
# a caixa da marca pronta (símbolo e palavra), no último quadro, em px do quadro da grade
ult = np.asarray(grade.crop((((N - 1) % COLS) * fw, ((N - 1) // COLS) * fh, ((N - 1) % COLS + 1) * fw, ((N - 1) // COLS + 1) * fh)))[..., 3] > 40
ys, xs = np.where(ult)
print(f"grade {grade.size}, quadro {fw}x{fh}, {N} quadros, {COLS} colunas, {os.path.getsize(destino) // 1024} KB")
print('marca pronta no quadro:', [int(xs.min()), int(ys.min()), int(xs.max() + 1 - xs.min()), int(ys.max() + 1 - ys.min())])
