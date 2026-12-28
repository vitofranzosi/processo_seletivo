"""Monta a faixa de efeitos do filme com os sons gerados (ROTEIRO-DE-SOM.md, secao 6).

Cada entrada da tabela "Onde cada som entra" vira um arquivo posto no instante dela, do lado e com a
forca que a tabela diz. Os instantes saem das mesmas contas que as cenas fazem (a tabela M de
cenas-filme.js, o inicio de cada fala e o tempo das palavras-chave em out/voz-eleven/tempos.json):
se a linha do tempo mudar, a faixa acompanha.

    uv run --no-project --with numpy python tools/efeitos-filme.py
    ->  out/efeitos-f.wav (estereo, 48 kHz, sem a musica e sem a voz) e out/efeitos-cues.json (as 60 entradas)

Que variacao de cada som entra esta em roteiro/efeitos-eleven.json (em_uso). Depois:
    EFEITOS=1 SUFIXO=e uv run --no-project --with numpy --with pyloudnorm python tools/audio-filme.py
"""
import json, os, re, subprocess, wave
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..')
SR = 48000
ler = lambda p: open(os.path.join(RAIZ, p), encoding='utf-8').read()
T = json.loads(ler('out/voz-eleven/tempos.json'))
rot = ler('roteiro-filme.js')
F = {i: float(t) for i, t in re.findall(r"id: '([a-z]\d+)', t: ([\d.]+)", rot)}
DUR = float(re.search(r'DURACAO = ([\d.]+)', rot).group(1))
c = ler('cenas-filme.js'); a = c.index('const M = {')
M = {k: float(v) for k, v in re.findall(r"(\w+): (\d*\.?\d+)", c[a:c.index('};', a)])}
A = lambda f, k: T[f]['ancoras'][k]
D10 = round(F['n10'] - F['n08'], 2)
uso = json.loads(ler('roteiro/efeitos-eleven.json'))['em_uso']

ESQ, DIR, CEN = -0.45, 0.45, 0.0          # a comissao a esquerda, quem se candidata a direita, como na imagem
FRACA, MEDIA, FORTE = 0.10, 0.20, 0.42    # pico de cada entrada; a voz tem pico perto de 0,6
# o pico nao diz o volume de um som sustentado: medido contra a voz e a musica (RMS na janela de cada
# entrada), o fio e a confirmacao de madeira sobravam, e a escrita, as cartas e a assinatura sumiam
AJUSTE = {'E09': .45, 'E12b': .7, 'E02': .8, 'E16': .86, 'E17': 2.0, 'E07': 1.8, 'E14': 1.6, 'E10b': 1.4}
tGps = F['g29'] + A('g29', 'ate') + .15 - 2.1
vaga = F['g27'] + A('g27', 'vaga')
# (som, instantes, lado, forca, opcoes). `tom`: semitons de cada entrada, nas enumeracoes; `d`: duracao, nos continuos
E = [
    ('E01', [M['marca'] + .4], CEN, MEDIA, {}),
    ('E02', [M['marca'] + 1.65], CEN, MEDIA, {}),
    ('E05', [F['n06'] - .12], CEN, FRACA, {}),
    ('E05', [F['g01'] - .02], CEN, FRACA, {}),
    ('E04', [F['n08'] + A('n08', 'fic') - .02, F['n08'] + A('n08', 'especializacoes') - .03, F['n08'] + A('n08', 'especializacoes') + .22,
             F['n08'] + D10 + A('n10', 'remanescentes'), F['n08'] + D10 + A('n10', 'tutores'), F['n08'] + D10 + A('n10', 'bolsistas')], ESQ, FRACA, {'tom': [0, 2, 4, 5, 7, 9]}),
    ('E04', [M['listas'], M['listas'] + .12, M['listas'] + .24], ESQ, FRACA, {'tom': [0, 2, 4]}),
    ('E04', [F['g03'] + A('g03', 'pcd') - .05, F['g03'] + A('g03', 'ppi') - .05], ESQ, FRACA, {'tom': [2, 4]}),
    ('E04', [M['barema'] + .35, M['barema'] + 1.45], ESQ, FRACA, {'tom': [0, 2]}),
    ('E04', [F['g07'] + A('g07', 'so') + .15], ESQ, FRACA, {}),
    ('E14', [M['mural'] + .1], CEN, FRACA, {}),
    ('E06', [M['confere'] + .4], ESQ, MEDIA, {}),
    ('E07', [M['edital']], CEN, FRACA * .55, {'d': M['publicado'] - M['edital'] - 1.2}),
    # o carimbo e o trinco (0,4 s depois) caem antes do "P" de "Publicado", para nao brigar com a consoante
    ('E08', [F['g12'] - .45], CEN, FORTE, {}),
    ('E05', [F['r02'] + A('r02', 'seguranca') - .08, F['r02'] + A('r02', 'transparencia') - .05, F['r02'] + A('r02', 'credibilidade') - .05], CEN, MEDIA * .8, {}),
    ('E09', [M['cai'] + .75], (ESQ, DIR), MEDIA, {}),
    ('E10a', [M['cai'] + 1.45], DIR, MEDIA, {}),
    ('E13', [M['iaResposta']], DIR, FRACA, {}),
    ('E12a', [M['comprovante'] + .6], DIR, MEDIA, {}),
    ('E09', [M['sobe'] + .7], (DIR, ESQ), MEDIA, {}),
    ('E10b', [M['sobe'] + 1.4], ESQ, MEDIA, {}),
    ('E05', [F['n04'] - .12], CEN, FRACA, {}),
    ('E15', [F['g13'] + A('g13', 'abrem') + .03, F['g13'] + A('g13', 'fecham') + .05], CEN, MEDIA, {}),
    ('E14', [M['chegam'] + .15], ESQ, FRACA, {}),
    ('E04', [F['g14'] + 2.4], ESQ, FRACA, {}),
    ('E04', [M['fichaBarema'] + 1.8], ESQ, FRACA, {'tom': [4]}),
    ('E05', [F['g15'] - .12, F['g16'] - .12], CEN, FRACA, {}),
    ('E14', [M['agendaMontada'] + .2], ESQ, FRACA, {}),
    ('E11', [M['confirma'] - .3], ESQ, MEDIA, {}),
    ('E11', [M['ordemFeita'] - .3], ESQ, MEDIA, {}),
    ('E12b', [M['ordemFeita']], ESQ, MEDIA, {}),
    ('E14', [M['ordemFeita'] + .45], ESQ, FRACA * .7, {}),
    ('E07', [M['resultado']], CEN, FRACA * .55, {'d': M['noAr'] - M['resultado']}),
    ('E08', [M['noAr']], CEN, MEDIA, {}),            # o segundo selo, mais leve que o primeiro
    ('E11', [M['convConfere'] - .3], ESQ, MEDIA, {}),
    ('E11', [M['proximo'] - .3], ESQ, MEDIA, {}),
    ('E12b', [M['proximo']], ESQ, MEDIA, {}),
    ('E05', [F['n09'] - .12], CEN, FRACA, {}),
    ('E09', [M['cai3'] + .75], (ESQ, DIR), MEDIA, {}),
    ('E10a', [M['cai3'] + 1.45], DIR, MEDIA, {}),
    ('E09', [M['espelho'] + .05], (DIR, ESQ), FRACA, {}),
    ('E10b', [M['espelho'] + .7], ESQ, FRACA, {}),
    ('E10a', [F['c08'] + A('c08', 'tela')], DIR, MEDIA, {}),
    # as notas sobem em 0,3 s, sob o fim da palavra; o acorde pousa logo depois dela
    ('E16', [vaga + .3], CEN, FORTE, {}),
    ('E05', [F['g28'] - .12], CEN, FRACA, {}),
    ('E03', [F['g29'] + .05], (CEN, ESQ), MEDIA, {}),
    ('E01', [tGps + .4], DIR, MEDIA, {}),
    ('E02', [F['g29'] + A('g29', 'ate') + .15], DIR, MEDIA, {}),
    ('E17', [M['assinatura'] - .1], (DIR, CEN), MEDIA, {}),
]


def som(codigo):
    """A variacao escolhida, estereo, sem o silencio do comeco e com o pico em 1."""
    arq = os.path.join(RAIZ, 'out', 'efeitos', 'bruto', uso[codigo]['arquivo'] + '.mp3')
    bruto = subprocess.run(['ffmpeg', '-v', 'error', '-i', arq, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], check=True, capture_output=True).stdout
    x = np.frombuffer(bruto, dtype=np.float32).reshape(-1, 2).T.astype(float)
    env = np.sqrt(np.convolve((x ** 2).mean(axis=0), np.ones(240) / 240, 'same'))
    alto = np.flatnonzero(env > 0.03 * env.max())
    x = x[:, max(0, alto[0] - int(0.004 * SR)):min(x.shape[1], alto[-1] + int(0.12 * SR))]
    return afinar(x / np.abs(x).max(), uso[codigo].get('tom', 0))


def afinar(x, tom):
    """Reamostrar sobe ou desce a nota (e encurta ou alonga um pouco, o que nestes sons nao importa)."""
    if not tom: return x
    n = int(x.shape[1] / 2 ** (tom / 12)); i = np.linspace(0, x.shape[1] - 1, n)
    return np.vstack([np.interp(i, np.arange(x.shape[1]), x[ch]) for ch in range(2)])


N = int((DUR + 2) * SR); faixa = np.zeros((2, N)); sons = {}; cues = []
for codigo, tempos, lado, forca, op in E:
    if codigo not in sons: sons[codigo] = som(codigo)
    for k, t in enumerate(tempos):
        x = sons[codigo]
        tom = op.get('tom', [0] * len(tempos))[k]
        x = afinar(x, tom)       # nas enumeracoes, a mesma batida sobe um degrau a cada item
        if 'd' in op:
            x = x[:, :int(op['d'] * SR)].copy(); e = int(0.35 * SR)
            x[:, :e] *= np.linspace(0, 1, e); x[:, -e:] *= np.linspace(1, 0, e)
        else:
            x = x.copy(); s = min(x.shape[1], int(0.06 * SR)); x[:, -s:] *= np.linspace(1, 0, s)
        m = x.mean(axis=0)       # os sons vem quase mono: o lado e dado aqui, por lei de potencia constante
        p = np.linspace(lado[0], lado[1], m.size) if isinstance(lado, tuple) else np.full(m.size, lado)
        y = np.vstack([m * np.cos((p + 1) * np.pi / 4), m * np.sin((p + 1) * np.pi / 4)]) * forca * AJUSTE.get(codigo, 1) * np.sqrt(2)
        i = int(round(t * SR)); n = min(y.shape[1], N - i)
        faixa[:, i:i + n] += y[:, :n]
        cues.append({'t': round(t, 2), 'som': codigo, 'arquivo': uso[codigo]['arquivo'], 'd': round(y.shape[1] / SR, 2), 'pico': round(forca, 3), 'ganho': round(forca * AJUSTE.get(codigo, 1), 3),
                     'lado': list(lado) if isinstance(lado, tuple) else lado, **({'tom': tom} if tom else {})})
cues.sort(key=lambda q: q['t'])
with wave.open(os.path.join(RAIZ, 'out', 'efeitos-f.wav'), 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(faixa[:, :int(DUR * SR)], -1, 1).T * 32767).astype('<i2').tobytes())
json.dump({'dur': DUR, 'entradas': cues}, open(os.path.join(RAIZ, 'out', 'efeitos-cues.json'), 'w'), ensure_ascii=False, indent=1)
print(len(cues), 'entradas;', len(sons), 'sons; pico da faixa', round(float(np.abs(faixa).max()), 3))
# duas entradas a menos de 0,25 s uma da outra so valem em enumeracao (o mesmo som em serie)
for p, q in zip(cues, cues[1:]):
    if q['t'] - p['t'] < 0.25 and p['som'] != q['som']: print('  ! %s e %s a %.2f s um do outro, em %.2f' % (p['som'], q['som'], q['t'] - p['t'], p['t']))
