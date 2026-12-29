# Implementation Plan: Reprogramar o Cronograma

**Branch**: `claude/244-reprogramacao-do-cronograma` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md) · **Decisões**: [research.md](research.md)

## Summary

Uma tela na composição move todas as datas do Cronograma, mostra o resultado editável e grava. O cálculo, a gravação com registro e a retomada já existem; a tela é nova. Na segunda entrega, a Revisão lista o que o texto ainda diz da edição passada.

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

| Onde | O quê | Entrega | Decisão |
|---|---|---|---|
| `editais/domain/deslocamento.py` (novo) | mover, partida, suspeita, marcas, comparação do ajuste | 1A | D-003, D-004, D-010 |
| `editais/domain/referencia.py` | importa o que saiu dali | 1A | D-010 |
| `editais/application/aplicacao.py` | recebe o nome da operação | 1A | D-006 |
| `interface/reprogramacao.py` (novo) | a tela: ver, calcular, gravar, cancelar, retomar | 1A | D-002, D-005 |
| `interface/urls.py` | uma rota, com ações no formulário | 1A | |
| `interface/reprogramar.html`, `telas/reprogramacao.css` (novos) | [telas](contracts/telas.md) | 1A | |
| `interface/compor_cronograma.html` | botão, aviso e ajuda | 1A | |
| `interface/importacao.py`, `importar_conferencia.html`, `editais/application/importacao.py` | a pergunta, a escolha no registro e o destino | 1A | D-001 |
| `interface/views.py` | nome do ato na trilha; escolha pendente no Cronograma; a lista na Revisão | 1A, 1B | |
| `editais/domain/texto_da_edicao.py` (novo) | achar os trechos | 1B | D-007 |
| `editais/application/texto_da_edicao.py` (novo) | ler os registros, marcar conferido | 1B | D-008 |

A gravação monta o conteúdo como `_gravar_etapa` (`interface/views.py`): as coleções persistidas inteiras, com só as datas trocadas. Essa montagem hoje está dentro da função; sai para uma auxiliar que as duas usam, para que nenhuma coleção seja esquecida.

## Riscos

| Risco | Resposta |
|---|---|
| Uma coleção esquecida na gravação se perde sem aviso | Uma montagem só, e o teste compara o rascunho inteiro antes e depois |
| O resumo dos modelos já aplicados mudar | Testes de reconstrução da `201` sem alteração |
| O navegador devolver o Cronograma antigo guardado | FR-14622, com jornada no navegador |
| A 1B avisar demais e deixar de ser lida | Só o que saiu do Cronograma; prova em Editais fora da amostra antes do merge |
| Textos da interface presos por testes | Rodar as varreduras de vocabulário, folha e acessibilidade já na primeira versão da tela |

## Complexidade

1A: média-baixa. A tela, com recalcular, retomar e recusar por revisão, é mais da metade. 1B: baixa a média; o trabalho está em provar o filtro.
