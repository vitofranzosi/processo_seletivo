"""Gera marca.js a partir de marca/GPS-B-v2.svg (a logo do GPS), sem tocar no desenho.
Uso, nesta pasta do filme: python3 tools/gerar-marca.py
"""
import re
s = open('marca/GPS-B-v2.svg', encoding='utf-8').read()
caminho = re.search(r'<path fill="none"[^>]* d="([^"]+)"', s).group(1)
circ = re.search(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)"', s).groups()
g = re.search(r'<g transform="([^"]+)"><path fill="[^"]+" transform="([^"]+)" d="([^"]+)"', s).groups()
vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', s).groups()
open('marca.js', 'w', encoding='utf-8').write("""'use strict';
/* A marca do GPS: identidade visual, vers\u00e3o B, revis\u00e3o 02 (proposta para avalia\u00e7\u00e3o, de 24/12/2026).
   Gerado de marca/GPS-B-v2.svg, sem tocar no desenho: o caminho em degraus, o ponto de chegada e a
   sigla em curvas. As cores n\u00e3o v\u00eam do arquivo, que \u00e9 o de fundo claro: o estudo indica, para fundo
   escuro, #57CA73 no caminho, #FF373E no ponto e a sigla em branco (p. 4 de GPS-B-revisao-02.pdf). */
const MARCA = {
  larg: %s, alt: %s,
  caminho: '%s',
  ponto: [%s, %s, %s],
  siglaG: '%s', siglaT: '%s',
  sigla: '%s',
  verde: '#57CA73', vermelho: '#FF373E', branco: '#ffffff',
};
""" % (vb[0], vb[1], caminho, *circ, g[0], g[1], g[2]))
print(caminho, circ, g[0], g[1], len(g[2]))
