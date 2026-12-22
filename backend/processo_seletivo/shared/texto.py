"""O texto que se compara e o nome que se publica — os dois sem alterar o que está gravado.

A dobra serve à comparação de exibição: acento e caixa deixam de distinguir.

**Por que num módulo compartilhado.** A dobra já existia duas vezes na árvore, com finalidades
diferentes: `comissoes` a usa para ordenar nomes, e `sorteios/domain/normalizacao.py` para produzir
material canônico de sorteio. Uma terceira cópia era o risco real — o comentário da `comissoes`
registra que **duas** implementações no mesmo arquivo já foram o defeito.

**O que não vem para cá.** A normalização do sorteio fica onde está. Lá ela é regra auditável, com
forma canônica própria e prova pública dependendo dela; unificá-la com uma dobra de exibição
confundiria dois propósitos e mexeria em código cuja saída é verificável por terceiros.
"""

import unicodedata


def dobrar(texto: str) -> str:
    """`"Informática"` e `"informatica"` viram a mesma coisa.

    Ignora acento porque procurar por "informatica" e não achar "Informática" parece defeito de
    busca, não escolha de sistema — e quem digita no celular quase nunca acentua.
    """
    sem_acento = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in sem_acento if not unicodedata.combining(c)).casefold()


def nome_na_publicacao(nome: str | None) -> str:
    """`"joão  de souza"` vira `"JOÃO DE SOUZA"` — o nome da pessoa como o ato público o escreve.

    Padrão institucional, e não opção do Edital: cada pessoa digita o próprio nome de um jeito, e a
    lista saía com todos os jeitos misturados. O acento fica, e o espaço repetido vira um só.

    **Quem chama é a composição do conteúdo do ato, e não a página nem o PDF.** O conteúdo é
    gravado com o resumo, e os dois o leem: transformar na leitura mudaria a página de um ato já
    publicado, ao lado de um PDF que continua como saiu. O cadastro e a inscrição não mudam.

    **A relação de habilitados do sorteio é o caso à parte** (021, R-015): ela não grava o texto, e
    a página, a transmissão e o resumo o recompõem da inscrição. Os três passam por aqui, e mudar
    esta função depois da produção faria toda relação já publicada deixar de conferir.
    """
    return unicodedata.normalize("NFC", " ".join((nome or "").split())).upper()
