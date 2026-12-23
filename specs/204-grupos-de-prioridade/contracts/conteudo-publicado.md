# Contrato: o conteúdo publicado com grupos (degrau 31)

*`SCHEMA_VERSION` 30 → 31. Cada chave nova tem a ausência que é verdade sobre o acervo publicado
antes da `204`; `elevar` só acrescenta chave que falta.*

## Raiz

```json
"priorityGroups": [
  {"id": "<uuid>", "position": 1, "name": "Grupo 1",
   "definition": "Professores efetivos do Ifes, lotados no campus ofertante do curso"},
  {"id": "<uuid>", "position": 2, "name": "Grupo 2",
   "definition": "Professores efetivos do Ifes, lotados em outros campi"},
  {"id": "<uuid>", "position": 3, "name": "Grupo 3",
   "definition": "Professores externos ao quadro efetivo do Ifes"}
]
```

Ausência: `[]` (Edital sem grupos). Ordenada por `position`; nenhuma outra chave.

## Marco (`milestones[]`)

```json
"groupPriority": true
```

Ausência: `false`. `true` só num Edital com `priorityGroups` não vazio; no marco terminal de um Edital
com grupos, obrigatório (impeditivo `terminal_milestone_without_group_priority`). No marco que governa
Etapa, a ausência só adverte (`intermediate_milestone_without_group_priority`).

## Etapa (`stages[]`)

```json
"provesPriorityGroup": true
```

Ausência: `false`. No máximo uma Etapa por Edital.

## Ordem (`AtoDeOrdenacao.universo`)

```json
"participantGroups": {"<inscricao_id>": "<grupo_id>"}
```

Só num marco com `groupPriority`. Ato sem a chave compara igual a ato de Edital sem grupos.

## Posição (`PosicaoNaOrdem`) e resultado publicado

A posição grava `grupo_id`. O resultado publicado (`divulgacao/domain/conteudo.py`, `compor`) leva,
por linha, o nome do grupo, e a saída se divide por grupo, na ordem dos grupos. Ato sem grupo: a saída
de hoje, sem a coluna.

## Inscrição

`Inscricao.grupo_id` é o `id` de um grupo do conteúdo publicado vigente no envio. O comprovante leva o
par `("Grupo", <nome>)`; vazio para quem se inscreveu antes, e o renderizador o pula.
