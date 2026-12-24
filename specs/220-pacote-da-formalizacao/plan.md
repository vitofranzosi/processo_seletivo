# Implementation Plan: A organização do pacote da formalização

**Branch**: `claude/220-pacote-da-formalizacao-14f91c` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

## Summary

Mudam os nomes e os dois índices do ZIP. O módulo puro `caminhos.py` passa a montar Perfil, pessoa e arquivo dentro de um
orçamento de caminho; `pacote.py` grava dois CSV em vez de um; `exportar.py` liga os dois. Leitura, conferência de hash,
trava, comprovante, registro e trilha ficam como estão.

## Technical Context

**Language/Version**: Python 3.13, Django 5.2. **Dependencies**: nenhuma nova. **Storage**: sem migration.

**Testing**: pytest contra PostgreSQL. Os testes da `117` se atualizam; nenhum sai.

**Constraints**: a `218` trabalha ao mesmo tempo nas telas e no resto de `exportar.py`. A mudança ali se limita a
`_ler_pessoa`, aos índices, a `COLUNAS`, ao nome do pacote e às linhas de `_ler` e `_montar` que os ligam.

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| I. Linguagem ubíqua | *Perfil* e *documento* são os termos do Edital; *manifesto*, que não era termo de ninguém do setor, sai |
| II. Integridade normativa | nada publicado nem gravado muda |
| III. Segurança e auditoria | nomes só de valores do sistema (FR-12284, FR-12290); fórmula neutralizada (FR-12298); sem CPF nem contato (FR-12299); o SHA-256 continua conferível (FR-12297) |
| IV. Regras explícitas | cada limite tem conta escrita (D-003) |
| V. Simplicidade | sem dependência, sem tabela, sem abstração para a `221` (D-006) |
| VI. Jornada demonstrável | um pacote real, gerado e aberto ([quickstart](quickstart.md)) |

Sem violação. **Reavaliado depois do desenho: o mesmo.**

## Source Code

```text
backend/processo_seletivo/
├── formalizacao/domain/caminhos.py          # Perfil, pessoa e arquivo; orçamento; nome do pacote
├── formalizacao/infrastructure/pacote.py    # `indice` com ponto e vírgula; dois arquivos na raiz
├── formalizacao/application/exportar.py     # pastas dos Perfis, relação e conferência técnica
└── interface/views_formalizacao.py          # a linha do nome do download avulso
backend/tests/
├── unit/formalizacao/test_caminhos.py
├── integration/formalizacao/apoio.py, test_exportacao.py
└── navegador/test_jornada_da_formalizacao.py
```

## Desenho

### O orçamento do caminho (FR-12282, FR-12285, FR-12291, FR-12292)

| Parte | Limite | Quem cede |
|---|---|---|
| Perfil | 50 | o meio do nome |
| `‹Nome› (‹protocolo›)` | 60 | o fim do nome; o protocolo, nunca |
| `‹Nome› - ‹documento›.pdf` | o que sobra de 160, até 80 | o documento, até 20 caracteres; depois, o nome |

O nome cede por último no arquivo porque é ele que diz de quem é; o documento inteiro está na relação. O sufixo de colisão
entra **dentro** do limite, como na `117`.

### As pastas dos Perfis (FR-12281, FR-12283)

`pastas_dos_perfis(perfis, da_raiz)` devolve `{perfil_id: pasta}` a partir de `perfis_do_edital`, que já lê todas as
versões publicadas numa consulta por requisição. Com um Perfil, a pasta é vazia e `caminho` a omite. É calculada uma vez por
pacote e entregue a `_ler_pessoa`.

### Os dois índices (FR-12294 a FR-12299)

As duas tabelas saem da mesma lista ordenada de pessoas. A relação é uma matriz (D-007): `_colunas_da_relacao` junta os
documentos que se aplicam a alguém, pelo nome, e `_celulas` dá a cada pessoa o que dizer em cada um. O ✓ depende de o
documento ter caminho no pacote, e não da situação: assim nenhuma célula o mostra para arquivo que ficou de fora. A ordem da
relação ignora acento
(FR-12296): o seletor da `117` ordena por caixa, e *Álvaro* cairia depois de *Zélia*. O seletor e a página são da `218` e
não mudam aqui.

### Onde a `221` entra (FR-12302)

`arquivos_da_pessoa` recebe pares *(identificador, nome do documento)*; `Pacote.acrescentar` recebe caminho, conteúdo, data
e tamanho; as linhas da conferência e as colunas da relação saem de `pessoa.documentos`. Um PDF gerado entra com um par, um arquivo em memória e uma
linha. A data da entrada precisa vir do dado, e não do relógio, para manter a FR-12301.

## Riscos

| Risco | Contenção |
|---|---|
| Conflito com a `218` em `exportar.py` | mudança restrita às funções reservadas; `frase_do_resultado` intocada |
| O setor preferir outro formato | os nomes saem de um módulo só, puro e testado (P-1) |
| Caminho longo no OneDrive institucional | registrado na D-003; 160 cobre *Downloads* |

## Complexity Tracking

Nenhuma violação.
