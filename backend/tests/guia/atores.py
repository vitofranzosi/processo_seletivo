"""Quem exerce cada papel do Guia nos cenários de treinamento (203, R-004).

**Não é vocabulário do produto**: é a ponte da suíte entre o papel que o tutorial declara (R-003) e
os atores que o gerador de cenários cria (`treinamento/construcao.py`). A identificação é pelo
seletor de demonstração, como nos testes dos cenários (`test_centro_nos_cenarios.PAPEIS`). Papel
sem linha aqui reprova a conferência dizendo isso; a primeira leva acrescenta a linha que precisar.
"""

from processo_seletivo.treinamento import construcao as k

#: papel → (o `username` do ator no cenário, os papéis da unidade que o seletor marca).
ATORES = {
    "presidencia": (k.PRESIDENCIA, []),
    "alocacao-a-etapa": (k.AVALIACAO_1, []),
    "designacao": (k.FORMALIZACAO, ["formalizacao"]),
    "julgador": (k.JULGAMENTO, ["julgador"]),
    "gestor": (k.GESTAO, ["gestor"]),
    "publicador": (k.PUBLICACAO, ["publicador"]),
    "elaborador": (k.ELABORACAO, ["elaborador"]),
    "homologador": (k.HOMOLOGACAO, ["homologador"]),
    "formalizacao": (k.FORMALIZACAO, ["formalizacao"]),
    "comunicacao": (k.GESTAO, ["comunicacao"]),
}
