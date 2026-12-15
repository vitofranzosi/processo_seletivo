# Implementation Plan: Biblioteca institucional de Modelos de Edital

**Branch**: `claude/188-biblioteca-de-modelos-de-edital` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/188-biblioteca-de-modelos-de-edital/spec.md`

## Summary

Um registro pequeno, `ModeloDeEdital`, que aponta uma versão publicada e guarda só metadados, mais
três peças em volta dele:

1. **Curadoria**, pela permissão `modelo:curar`, no papel do Administrador institucional:
   disponibilizar a partir de Edital publicado de qualquer Unidade, editar, atualizar a versão,
   descontinuar e reativar. Cada ato vai para a trilha com o antes e o depois.
2. **Biblioteca**, para quem elabora em qualquer Unidade:
   - cartões com características derivadas do conteúdo, busca e filtro por categoria;
   - um detalhe que diz quando usar, o que vem, o que revisar e o que não vem, a síntese das
     Etapas e a origem;
   - a aplicabilidade, quando aberto da composição.
3. **Aplicação**, como quarto ponto de partida da etapa Identificação. É o reaproveitamento (`023`)
   com a versão fixada, sobre um núcleo comum extraído de `reaproveitar_edital`, com evento de
   trilha próprio, que leva os itens a revisar. O banner de origem passa a reconhecer o modelo e
   mostra os itens a revisar.

Uma tabela nova (`editais_modelodeedital`, mutável e nunca excluída, por gatilho) e uma migration.
Nenhuma regra de validação nova. Nenhuma alteração no conteúdo canônico.

## Technical Context

**Language/Version**: Python 3.13, Django (versão do `uv.lock`)

**Primary Dependencies**: Django; nada novo

**Storage**: PostgreSQL. Tabela nova `editais_modelodeedital`, com FK `PROTECT` para
`publicacoes_versaoconsolidada`. Trilha em `RegistroAuditoria`, idempotência em `IdempotencyRecord`.

**Testing**: pytest + pytest-django contra PostgreSQL (`make test-pg`):
- funções puras sem banco: características, itens a revisar, síntese, busca;
- integração: aplicação, curadoria, independência, conferência;
- autorização: negativos entre Unidades;
- interface: telas, CSP e folha.

**Target Platform**: servidor Linux (produção), macOS (desenvolvimento)

**Project Type**: monólito web Django, telas server-side

**Performance Goals**:
- a biblioteca lista dezenas de modelos com uma consulta de modelos, uma de versões e uma de
  Unidades;
- a conferência de aplicabilidade custa uma aplicação desfeita: de 70 ms a ~2 s, medido na `183` e
  na prova de conceito.

**Constraints**:
- a escrita no rascunho só por `replace_draft`;
- CSP sem estilo nem script inline;
- nada se exclui;
- o comportamento observável do `023` e da `183` não muda.

**Scale/Scope**: dezenas de modelos por instalação, sem paginação

## Constitution Check

| Princípio | Como o plano o atende |
|---|---|
| Modelos reutilizáveis como origem controlada, com independência e versão (§IV, `constitution.md:283-284`) | o modelo aponta versão imutável; o derivado recebe identidades novas; a trilha guarda a versão |
| Fonte única (Princípio II) | nenhum conteúdo normativo copiado para o modelo; o conteúdo é lido da versão publicada |
| Publicação imutável, nada excluído | o modelo nunca se exclui (gatilho mais `delete()`); a versão-base é *append-only* |
| Negar por padrão | `modelo:curar` explícita; a biblioteca exige `edital:elaborar` ou `modelo:curar`; a aplicação, `edital:elaborar` no escopo do destino |
| Uma porta para as invariantes | a aplicação usa o mesmo núcleo do `023`, e ele grava só por `replace_draft` |
| Auditoria | eventos de curadoria com antes e depois; evento de aplicação com modelo, versão e itens |
| Contratos explícitos | as rotas e os formulários estão em [contracts/telas.md](contracts/telas.md); não há API externa nova |

**Gate: aprovado.** Nenhuma violação que precise de justificativa.

**Revisão depois do desenho**: sem mudança. A única ampliação de autoridade é `modelo:curar` no
Administrador institucional (D-003), que não conduz Processo, Edital nem resultado.

## Project Structure

### Documentation (this feature)

```text
specs/188-biblioteca-de-modelos-de-edital/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/telas.md
├── checklists/requirements.md
├── rastreabilidade.md      (na implementação)
└── tasks.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── editais/
│   ├── models/modelos.py                     # ModeloDeEdital (novo)
│   ├── models/__init__.py                    # exporta
│   ├── migrations/0037_modelo_de_edital.py   # tabela, unicidade, gatilho (novo)
│   ├── domain/modelos.py                     # características, itens a revisar, síntese, busca (novo, puro)
│   └── application/
│       ├── reaproveitamento.py               # extrai o núcleo `copiar_versao` (sem mudar comportamento)
│       └── modelos.py                        # curadoria, leitura, aplicação, conferência (novo)
├── seguranca/acessos.py                      # `modelo:curar` no Administrador institucional
├── interface/
│   ├── modelos_de_edital.py                  # as telas (novo)
│   ├── urls.py                               # rotas
│   ├── navegacao.py                          # item "Modelos de Edital"
│   ├── views.py                              # quarto ponto de partida, banner, rótulos da trilha
│   ├── templates/interface/
│   │   ├── modelos_de_edital.html            # a biblioteca (novo)
│   │   ├── modelo_de_edital.html             # o detalhe (novo)
│   │   ├── modelo_de_edital_formulario.html  # disponibilizar e editar (novo)
│   │   ├── modelo_de_edital_confirmar.html   # substituição de rascunho cheio (novo)
│   │   ├── compor_identificacao.html         # quarto item
│   │   └── compor_base.html                  # banner do modelo
│   └── static/interface/telas/modelos-de-edital.css  (novo)
backend/tests/
├── unit/editais/test_modelos_de_edital.py
├── integration/editais/test_modelos_de_edital.py
├── authorization/test_modelos_de_edital.py
└── interface/test_modelos_de_edital.py
```

**Structure Decision**: o modelo mora em `editais`, porque é origem de rascunho de Edital, e a
aplicação compartilha o núcleo do `023` no mesmo pacote. As telas ficam em módulo próprio da
interface, como as da `183` e as da `110`.

## Complexity Tracking

Sem violações a justificar.
