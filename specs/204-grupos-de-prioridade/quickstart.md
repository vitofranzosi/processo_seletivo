# Quickstart: Grupos de prioridade

*Como provar que a feature funciona. Os detalhes estão em `data-model.md` e `contracts/`.*

## Pré-requisitos

- O ambiente do README e do CLAUDE.md: PostgreSQL, `.env` na worktree, `make preparar`.
- Um banco próprio por worktree: `make test-pg DB_NAME=ps_204`.
- Para a demonstração: `INTERFACE_SELETOR_IDENTIDADE=true` e o coletor de correio (o código de acesso
  do portal).

## 1. A suíte

```bash
cd backend && make lint check
```

```bash
cd backend && make test-pg DB_NAME=ps_204 PYTEST_ADDOPTS="tests/unit/classificacao tests/integration/classificacao tests/integration/grupos tests/contract/test_elevacao_degrau_31.py tests/contract/test_mutabilidade.py"
```

A suíte inteira, uma vez, antes do PR (sozinha no cluster — ver o CLAUDE.md).

## 2. O cenário do 14/2026 (SC-4600)

Pela interface, sem shell:

1. Compor um Edital com um Perfil de 1 vaga, Prova de Títulos e Entrevista; na etapa Classificação,
   declarar três grupos (efetivos do campus, de outros campi, externos); o marco dos títulos com alvo
   fixo 10, governando a Entrevista, sem continuação, **com prioridade por grupo**; o marco final com
   prioridade (a publicação recusa sem ela — FR-10831). Marcar a Prova de Títulos como a Etapa da
   comprovação. Publicar.
2. Inscrever 6 candidatos no Grupo 1, 3 no Grupo 2 e 20 no Grupo 3 (o helper de cenário da suíte faz o
   volume; um ou dois pelo portal provam a escolha e o comprovante — SC-4602).
3. Lançar as notas dos títulos com o melhor do Grupo 3 acima de todos do Grupo 1; consolidar; emitir o
   corte.
4. **Esperado:** convocados os 6 do Grupo 1, os 3 do Grupo 2 e o 1º do Grupo 3; o motivo de cada um
   diz "pela prioridade" ou "para completar"; a lista publicada sai em três partes.

## 3. A vaga (Q-GP-3)

No mesmo Edital, lançar a Entrevista com o do Grupo 1 com nota final 62 e o do Grupo 3 com 95;
consolidar; emitir a ordem final e convocar a vaga. **Esperado:** é convocado o do Grupo 1, e o
fundamento diz o grupo.

## 4. A reserva primeiro (SC-4606)

Um Edital com três grupos e listas AC e PPIQ, com a sequência de convocação da `184` (1ª AC, 2ª PPIQ).
Na posição PPIQ, um do Grupo 1 na ampla (80) e um do Grupo 2 na PPIQ (90), nenhum PPIQ do Grupo 1.
**Esperado:** convocado o do Grupo 2 na PPIQ; o fundamento cita a posição e a ordem dos grupos.

## 5. A comprovação (Q-GP-5)

Na consolidação da Prova de Títulos, registrar para uma candidata do Grupo 1 o Grupo 2 como
comprovado, com motivo. **Esperado:** a ordem dos títulos fica obsoleta; a nova a põe no Grupo 2; o
corte emitido antes é acusado como obsoleto; ela recorre, o recurso é provido, e o Grupo 1 volta.

## 6. Nada muda sem grupos (SC-4601)

As suítes da `014`, `015`, `016`, `017`, `094`, `148`, `163`, `164` e `184` passam sem alteração de
asserção; um Edital publicado antes da `204` eleva para o esquema 31 com `priorityGroups: []`.
