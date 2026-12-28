"""Escreve o plano de composicao da trilha do filme (roteiro/musica-plano.json), com a duracao de cada
trecho tirada da linha do tempo (a tabela M de cenas-filme.js e o inicio das falas).

O gerador de musica do ElevenLabs aceita um plano com trechos de 3 a 120 s e cumpre a duracao de cada
um; assim as viradas da musica caem nas viradas do filme sem emenda. A peca sai em Mi bemol maior: e o
tom relativo de Do menor, para o qual os efeitos ja foram afinados (roteiro/efeitos-eleven.json).

    python3 tools/musica-plano.py
"""
import json, os, re
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..')
ler = lambda p: open(os.path.join(RAIZ, p), encoding='utf-8').read()
rot = ler('roteiro-filme.js'); c = ler('cenas-filme.js'); a = c.index('const M = {')
M = {k: float(v) for k, v in re.findall(r"(\w+): (\d*\.?\d+)", c[a:c.index('};', a)])}
F = {i: float(t) for i, t in re.findall(r"id: '([a-z]\d+)', t: ([\d.]+)", rot)}
DUR = float(re.search(r'DURACAO = ([\d.]+)', rot).group(1))
T = [  # (nome, comeco, o que a musica faz ali, o que nao faz)
    ('Opening', 0, ['one long soft piano note', 'three gentle rising notes', 'very sparse', 'expectant', 'lots of space'], ['pulse', 'rhythm']),
    ('Setup', M['modelos'], ['light steady pulse of soft mallets enters', 'felt piano chords moving gently', 'fluid and easy', 'does not build'], ['crescendo']),
    ('Check', M['mural'], ['pulse continues', 'one suspended chord that resolves at the end', 'attentive'], ['crescendo']),
    ('Published', M['publicado'], ['pulse stops', 'one low sustained string chord', 'weight and calm', 'still'], ['pulse', 'melody']),
    ('Candidate', M['virada'], ['starts with half a second of silence', 'returns brighter and lighter', 'piano in the high register', 'welcoming'], ['low heavy notes']),
    ('Operation', M['volta'], ['firmer working pulse of soft mallets', 'steady and purposeful', 'no build until the last bars', 'breathes out at the end'], ['crescendo', 'drama']),
    ('Following', M['desce'], ['pulse drops out', 'solo intimate felt piano', 'close and quiet', 'waiting'], ['pulse', 'strings']),
    ('The place', F['g27'], ['gentle swell of strings and piano', 'resolves warmly on the tonic chord in the middle of the section', 'quiet joy and relief'], ['fanfare', 'cymbals']),
    ('Purpose', M['fecho'], ['slow simple piano theme with soft strings', 'sincere', 'ends in a short silence'], ['pulse']),
    ('Signature', M['assinatura'], ['three rising piano notes', 'one final warm chord that rings out and fades to silence'], ['pulse', 'new ideas']),
]
plano = {
    'positive_global_styles': ['instrumental underscore for an institutional film about public education', 'E flat major', 'around 96 BPM',
                               'warm felt piano', 'soft sustained strings', 'light pulse of soft mallets', 'calm, confident, human, elegant', 'sits quietly under a narrator'],
    'negative_global_styles': ['vocals', 'drums', 'drum kit', 'electric guitar', 'synth arpeggio', 'lead melody competing with speech', 'epic trailer', 'cinematic hits', 'EDM', 'busy arrangement'],
    'sections': [],
}
for (nome, ini, pos, neg), prox in zip(T, [t[1] for t in T[1:]] + [DUR]):
    plano['sections'].append({'section_name': nome, 'positive_local_styles': pos, 'negative_local_styles': neg, 'duration_ms': int(round((prox - ini) * 1000)), 'lines': []})
assert all(3000 <= s['duration_ms'] <= 120000 for s in plano['sections'])
json.dump({'nota': 'Plano de composicao da trilha do filme (versao 12, %.2f s). Gerado por tools/musica-plano.py; as duracoes somam a do filme.' % DUR, 'plano': plano},
          open(os.path.join(RAIZ, 'roteiro', 'musica-plano.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
mm = lambda t: '%d:%04.1f' % (int(t) // 60, t % 60)
t = 0
for s in plano['sections']:
    print('%-10s %s  %5.1f s' % (s['section_name'], mm(t), s['duration_ms'] / 1000)); t += s['duration_ms'] / 1000
print('total %.2f s (filme: %.2f)' % (t, DUR))
