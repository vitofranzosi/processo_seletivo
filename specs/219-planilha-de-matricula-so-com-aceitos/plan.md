# Implementation Plan: A planilha de matrícula só com quem foi aceito

**Branch**: `claude/219-planilha-aceitos-9adfab` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

## Summary

A população dos convocados passa a ser a dos aptos para formalização, lida pela mesma função. Quem ficou de fora aparece na
tela com a razão, e a contagem entra no registro da geração. Junto, a hora local no nome do arquivo e a frase sobre os
documentos.

## Technical Context

**Language/Version**: Python 3.13, Django 5.2. **Primary Dependencies**: as de hoje.

**Storage**: PostgreSQL. **Sem migration** (D-003).

**Testing**: pytest contra PostgreSQL; o arquivo gerado é aberto com `openpyxl`.

**Constraints**: a `matriculas` continua ponta; número de consultas fixo por composição; CSP sem estilo nem script embutido.

**Scale/Scope**: 100 convocados por marco. Um módulo de aplicação, o comando, um template e os testes.

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| I. Linguagem ubíqua | *aceito* é quem tem aceite ou regularização vigente, com um sentido só nos dois destinos |
| II. Integridade normativa | cada linha continua composta pela versão que a convocação citou; nada publicado muda |
| III. Segurança e auditoria | sai menos dado pessoal, só de quem a finalidade alcança; a permissão não muda; o registro guarda número, e não pessoa (FR-12266) |
| IV. Regras explícitas | a regra fica na aplicação; a tela mostra o alcance antes do download (FR-12263) |
| V. Simplicidade | um seletor reusado, sem tabela, sem coluna e sem dependência nova |
| VI. Jornada demonstrável | o percurso inteiro é pela tela, no [quickstart](quickstart.md) |

Sem violação a justificar. Reavaliado depois do desenho: o mesmo.

## Project Structure

```text
specs/219-planilha-de-matricula-so-com-aceitos/
├── spec.md, plan.md, research.md, quickstart.md, tasks.md, rastreabilidade.md, verificacao.md
└── checklists/requirements.md

backend/processo_seletivo/
├── matriculas/application/populacao.py    # aptos do marco; quem fica de fora; recusas; data local
├── matriculas/application/exportar.py     # uma leitura; contagem no registro; hora local no nome
├── matriculas/domain/nomes.py             # as razões de quem fica de fora
└── interface/templates/interface/matriculas.html   # a frase, os grupos, a ajuda, os documentos

backend/tests/
├── fixtures/matriculas.py                 # os convocados do cenário passam a ser aceitos
├── integration/matriculas/test_so_os_aceitos.py    # novo
└── os testes que dependiam da regra antiga
```

**Structure Decision**: tudo no app `matriculas` e na tela dele. A view não muda: a composição já leva quem ficou de fora.

## Sem artefatos próprios

- **data-model**: nenhuma entidade nova nem alterada; a contagem está na D-003.
- **contracts**: o contrato do arquivo é o da `031`, emendado lá.
