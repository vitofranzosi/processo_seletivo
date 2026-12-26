"""Gera a locução do filme com o Kokoro (modelo aberto, pesos Apache 2.0; kokoro-onnx, MIT), nas
três vozes de português do Brasil que ele traz: pf_dora (feminina), pm_alex e pm_santa (masculinas).

Os arquivos do modelo ficam fora do git, em out/modelos/kokoro/ (baixados em 24/12/2026 do
repositório do kokoro-onnx, com autorização do usuário):
    kokoro-v1.0.onnx   325 532 387 bytes  sha256 7d5df8ec…36a6c5
    voices-v1.0.bin     28 214 398 bytes  sha256 bca610b8…1fbf7d

Uso (a partir da pasta do filme):
    uv run --no-project --with kokoro-onnx --with soundfile --with numpy python -I tools/voz-kokoro.py \
        out/modelos/kokoro roteiro/locucao-filme.json out/voz-kokoro [velocidade]

Saída: out/voz-kokoro/<voz>/<id>.wav (mono, 48 kHz) e duracoes.json em cada pasta.
Ninguém ouviu o resultado: quem escolhe a voz é quem escuta.
"""
import json
import os
import sys

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

modelos, roteiro, saida = sys.argv[1:4]
velocidade = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
VOZES = ('pf_dora', 'pm_alex', 'pm_santa')
kokoro = Kokoro(os.path.join(modelos, 'kokoro-v1.0.onnx'), os.path.join(modelos, 'voices-v1.0.bin'))
falas = json.load(open(roteiro, encoding='utf-8'))['falas']
for voz in VOZES:
    pasta = os.path.join(saida, voz)
    os.makedirs(pasta, exist_ok=True)
    duracoes = {}
    for f in falas:
        # `partes` grava cada frase à parte e as junta com `pausa` segundos entre elas: numa enumeração
        # ("Diferentes públicos. Diferentes critérios. …") o modelo emenda as frases, e a pausa some
        pedacos = []
        for trecho in f.get('partes') or [f.get('fala', f['texto'])]:
            amostras, taxa = kokoro.create(trecho, voice=voz, speed=velocidade * f.get('velocidade', 1.0), lang='pt-br')
            amostras = np.asarray(amostras, dtype=np.float64)
            # corta o silêncio das pontas (o modelo deixa até meio segundo)
            ativo = np.flatnonzero(np.abs(amostras) > 0.01)
            if ativo.size:
                amostras = amostras[max(0, ativo[0] - int(0.03 * taxa)):ativo[-1] + int(0.12 * taxa)]
            if pedacos:
                pedacos.append(np.zeros(int(f.get('pausa', 0.3) * taxa)))
            pedacos.append(amostras)
        amostras = np.concatenate(pedacos)   # daqui em diante, reamostra para 48 kHz
        n = int(round(amostras.size * 48000 / taxa))
        em48 = np.interp(np.linspace(0, amostras.size - 1, n), np.arange(amostras.size), amostras)
        sf.write(os.path.join(pasta, f['id'] + '.wav'), em48, 48000, subtype='PCM_16')
        duracoes[f['id']] = round(n / 48000, 2)
    json.dump(duracoes, open(os.path.join(pasta, 'duracoes.json'), 'w'))
    print(voz, 'total', round(sum(duracoes.values()), 1), 's', 'pico', round(float(max(np.abs(em48).max(), 0)), 2))
