# Implementation Plan: O instante do sorteio por data e hora, e não por RFC 3339

**Branch**: `claude/sorteio-data-ux-d4face` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/202-instante-do-sorteio-por-seletor/spec.md`

## Summary

O campo "Quando a ocorrência acontece" do método do sorteio, nas duas telas da composição, passa de
texto livre em RFC 3339 a `datetime-local`. A conversão do valor digitado ao fuso institucional mora
num ajudante só da interface, que a gravação e a conferência na Caixa chamam. Um campo oculto
carrega o valor gravado, e o ajudante o devolve intacto quando o minuto mostrado não mudou (D-001).
O gravado continua RFC 3339 com fuso: nada muda no domínio, no documento publicado nem no PDF, salvo
as três frases de recusa do instante, reescritas no domínio sem identificador técnico nem formato
(R-003).

## Technical Context

**Language/Version**: Python 3.13, Django (o monólito de sempre)

**Primary Dependencies**: htmx, já carregado pela gestão; nada novo

**Storage**: PostgreSQL; nenhuma tabela, coluna ou migration

**Testing**: pytest contra PostgreSQL (`make test-pg`); casos de unidade para o ajudante e de interface
para as duas telas e o fragmento da conferência

**Target Platform**: navegador da gestão (desktop e 375 px)

**Project Type**: aplicação web monolítica

**Performance Goals**: nenhuma consulta a mais por página nem por gravação

**Constraints**: CSP sem `unsafe-inline` — nenhum script nem estilo no template; os campos de data e
hora já têm regra na folha comum (`gestao/formularios.css`)

**Scale/Scope**: dois templates, um módulo de formulário, uma view de fragmento e três frases do
domínio

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Como esta feature o atende |
|---|---|
| I. Linguagem ubíqua | A tela e a recusa falam "Quando a ocorrência acontece", o rótulo que a pessoa vê; o identificador técnico sai da frase (FR-10509). |
| II. Imutabilidade e temporalidade | Nada publicado muda. O instante continua com fuso explícito; a tela deixa de pedi-lo, mas o gravado o traz (FR-10502). Gravar sem tocar não reescreve o valor (D-001). |
| III. Segurança e auditoria | Sem permissão nova. O campo oculto é dado do formulário como os outros: forjá-lo produz no máximo um instante que a validação de domínio de sempre confere (R-002). |
| IV. Regras explícitas | A validação de domínio (legível e com fuso) continua a única regra do formato (FR-10510). |
| V. Simplicidade | Um ajudante, sem JavaScript, sem entidade, sem chave de configuração. |
| VI. Completude de jornada | A conferência na Caixa entra no escopo, para que a troca do campo não a quebre (D-003 da spec). |

Resultado: passa, sem exceção a justificar. Reavaliado depois do desenho: continua passando.

## Project Structure

### Documentation (this feature)

```text
specs/202-instante-do-sorteio-por-seletor/
├── spec.md
├── plan.md              # este arquivo
├── research.md          # R-001 a R-005
├── data-model.md        # nenhuma entidade; o valor e as suas três formas
├── quickstart.md        # roteiro de verificação
├── contracts/
│   └── campo-do-instante.md   # nomes, valores e precedência dos campos do formulário
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── interface/
│   ├── forms.py                                   # instante_do_sorteio(); _metodo_de_sorteio; _metodo_para_exibicao
│   ├── views.py                                   # fragmento_conferir_referencia: instante efetivo
│   └── templates/interface/
│       ├── _marco.html                            # método próprio do marco
│       └── compor_classificacao.html              # método comum
└── editais/domain/perfis.py                       # três frases de recusa do instante

backend/tests/
├── unit/interface/test_instante_do_sorteio.py     # novo: o ajudante
├── interface/test_instante_do_sorteio_na_composicao.py  # novo: telas, gravação e conferência
└── unit/editais/test_metodo_sem_a_extracao.py     # continua passando (a frase mantém o trecho)
```

**Structure Decision**: tudo na camada de interface, menos as frases de recusa, que são do domínio e
servem a todos os caminhos (R-003).

## Complexity Tracking

Nenhuma violação a justificar.
