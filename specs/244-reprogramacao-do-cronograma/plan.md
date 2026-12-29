# Implementation Plan: Reprogramar o Cronograma

**Branch**: `claude/244-reprogramacao-do-cronograma` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md) · **Decisões**: [research.md](research.md)

## Summary

Uma tela na composição move todas as datas do Cronograma, mostra o resultado editável e grava. O cálculo e a gravação já existem e são chamados como estão; a tela é nova. Na segunda entrega, postergada, a Revisão lista o que o texto ainda diz da edição passada.

## Technical Context

Python 3.13, Django 5.2, PostgreSQL. Páginas renderizadas no servidor. Sem dependência, migration, permissão, papel, chave ou rotina nova.

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| **II. Imutabilidade e tempo** | Só o rascunho. Dias corridos na zona institucional, e um instante por requisição |
| **III. Segurança** | Permissão, unidade e estado antes de ler; recusa indistinguível de inexistente |
| **IV. Regras no domínio** | Cálculo, suspeita e marcas em funções puras; a gravação passa por `replace_draft`, como toda etapa |
| **V. Simplicidade e rastreabilidade** | Nenhuma tabela; o registro na trilha diz o antes e o depois |
| **VI. Demonstração** | A jornada com o 154/2025 e o 28/2026 roda no navegador |

A `028` proíbe a **conferência** de mover data. Aqui a pessoa pede, confere e grava. Sem violação.

## Project Structure

Caminhos a partir de `backend/processo_seletivo/`.

**Novos**, e só eles contêm regra ou tela:

| Onde | O quê | Decisão |
|---|---|---|
| `editais/domain/reprogramacao.py` | partida, suspeita, marcas, o que impede e o registro | D-003, D-010 |
| `interface/reprogramacao.py` | a tela: ver, calcular, gravar | D-002, D-004, D-012 |
| `interface/reprogramar.html`, `telas/reprogramacao.css` | [telas](contracts/telas.md) | |

**Existentes**, 56 linhas acrescentadas e uma trocada:

| Onde | O quê |
|---|---|
| `interface/urls.py` | uma rota |
| `interface/views.py` | o nome do ato na trilha, e nada mais |
| `interface/compor_cronograma.html` | o link e a frase no aviso |
| `interface/importacao.py`, `importar_conferencia.html` | a pergunta, e o destino quando se escolhe reprogramar |

A 1B, quando vier, acrescenta a busca no texto e a lista na Revisão (D-007, D-008).

## Riscos

| Risco | Resposta |
|---|---|
| Uma coleção esquecida na gravação se perde sem aviso | A gravação é a de sempre (D-012), e o teste compara o banco inteiro antes e depois |
| O resumo dos modelos já aplicados mudar | O cálculo não foi tocado; os testes de reconstrução da `201` passam sem alteração |
| O navegador devolver o Cronograma antigo guardado | FR-14622, com jornada no navegador |
| A 1B avisar demais e deixar de ser lida | Só o que saiu do Cronograma; prova em Editais fora da amostra antes do merge |
| Textos da interface presos por testes | Rodar as varreduras de vocabulário, folha e acessibilidade já na primeira versão da tela |

## Complexidade

1A: média-baixa. A tela, com recalcular e recusar por revisão, é mais da metade. 1B: baixa a média; o trabalho está em provar o filtro.
