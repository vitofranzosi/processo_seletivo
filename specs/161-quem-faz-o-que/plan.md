# Implementation Plan: Quem faz o quê

**Branch**: `claude/161-quem-faz-o-que-8b0659` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: a spec de 13/11/2026, relida contra a `main` em `2ba04624` em 21/12/2026 (a *Revisão de
21/12/2026*, na própria spec).

## Summary

Um bloco recolhido no Centro de Controle do Edital, "Quem faz o quê neste Edital", só para quem já vê
"Onde cada lista está". As linhas de trabalho são as providências que o Centro já compôs, agrupadas
pelas fases do Centro; os nomes saem de **um resolvedor de responsáveis** que lê, por Edital, as bases
que as telas dos atos aceitam: a presidência, a alocação à Etapa, a alocação à conferência, a
designação para a formalização e os vínculos vigentes dos papéis da unidade.

Duas peças, e a separação é o que a MA-2 precisa:

1. **`interface/responsaveis.py`** — o resolvedor. `ler(edital)` faz um número fixo de consultas e
   devolve as `Bases` do Edital; `bases.quem_pratica(responsavel, etapa_id=…, perfil_id=…)` diz quem
   tem a base para um papel da derivação. Não conhece o Centro, não grava, não concede (R-001).
2. **`interface/quem_faz_o_que.py`** — a composição, pura: recebe o `Centro` já composto, as `Bases`, as
   Etapas e o ator, e monta as frentes (R-002).

A derivação ganha só um dado que já calculava e não expunha: as Etapas da versão vigente, com as
inscrições que participam de cada uma quando o panorama foi lido (R-004). A contagem da Mesa por
membro sai de uma agregação nova ao lado de `pendentes_por_membro`, com a mesma regra (R-005).

## Technical Context

**Language/Version**: Python 3.12, Django 5 (o monólito de sempre).

**Primary Dependencies**: nenhuma nova.

**Storage**: PostgreSQL. **Nenhuma tabela, nenhuma migration** (Key Entities da spec).

**Testing**: pytest contra PostgreSQL (`make test-pg`), com os cenários de treinamento (C05, C08, C12,
C16, C17) e os certames das fixtures do andamento (`certame_p1`).

**Target Platform**: a gestão (`/gestao/`), página do Edital publicado ou encerrado.

**Project Type**: aplicação web, renderização no servidor, sem JavaScript (o recolhimento é
`<details>`).

**Performance Goals**: o bloco acrescenta um número **constante** de consultas ao Centro (FR-6923). O
teto medido na implementação é **7**, e o teste do orçamento o fixa (R-006).

**Constraints**: CSP sem inline (estilo na folha `telas/centro.css`); toda classe citada no template
com regra na folha; vocabulário sem "atrasad", "seu prazo", "prazo da comissão", "parado" nem "há N
dias" (SC-2293); 375 px sem rolagem horizontal (UX-723).

**Scale/Scope**: equipe inicial de 2–3 pessoas; o custo não cresce com membros, alocações, designações,
vínculos, Perfis, Etapas nem providências (SC-2294).

## Constitution Check

*GATE: antes da Fase 0 e de novo depois da Fase 1.* **Passa nas duas.**

| Princípio | Como o plano o atende |
|---|---|
| I. Linguagem ubíqua | Os atos são os da derivação, com o título que o Centro já dá (FR-6905); as bases são as palavras das telas que as criam (presidência, alocação, designação, papel). Nenhuma taxonomia de frentes: as fases do Centro (D-003). |
| II. Integridade normativa | Nada é gravado; nenhum ato publicado é tocado. A Etapa listada é a da versão vigente (caso-limite da Retificação). |
| III. Segurança, negar por padrão | O bloco não concede nem verifica permissão (FR-6922, D-009). Só quem já vê a matriz o recebe, e para os demais ele não é montado (FR-6901, FR-6924). Os predicados das bases são os das telas (FR-6916, R-003). Nenhum identificador interno na tela (UX-724). |
| IV. Regras explícitas | Quem tem a base de cada papel é decidido num lugar só, `responsaveis.quem_pratica`; a fase de cada providência continua sendo a do Centro (`centro.fase_da_providencia`). |
| V. Rastreabilidade e simplicidade | Duas funções e um parcial; nenhuma tarefa, nenhum status, nenhum motor. Cada FR tem linha na rastreabilidade. |
| VI. Jornada demonstrável | O [quickstart](quickstart.md) percorre o C08, o C12 e o C16 pela interface. |

**Releitura depois da Fase 1.** O desenho não acrescenta complexidade. Dois pontos pedem cuidado, e
estão em R-004 e R-005: o dado novo do andamento é um campo, e não uma leitura; a contagem da Mesa é
uma agregação ao lado da que já existe, e não uma cópia da regra de progressão.

## Project Structure

### Documentation (this feature)

```text
specs/161-quem-faz-o-que/
├── spec.md              # com a Revisão de 21/12/2026
├── plan.md              # este arquivo
├── research.md          # R-001 a R-010
├── data-model.md        # as estruturas de leitura (nenhuma tabela)
├── quickstart.md        # C08, C12, C16, C17 pela interface
├── contracts/
│   └── bloco.md         # o que o bloco mostra, por frente e por linha
├── rastreabilidade.md   # requisito → código → teste
└── tasks.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── avaliacoes/application/selectors.py   # + pendentes_por_membro_nas_etapas (R-005)
├── interface/
│   ├── andamento.py                      # + Andamento.etapas (R-004)
│   ├── responsaveis.py                   # NOVO: o resolvedor (R-001, R-003)
│   ├── quem_faz_o_que.py                 # NOVO: a composição do bloco (R-002)
│   ├── centro_do_edital.py               # monta o bloco só para quem vê a matriz
│   ├── templates/interface/
│   │   ├── centro_do_edital.html         # inclui o parcial depois da primeira dobra
│   │   └── _quem_faz_o_que.html          # NOVO
│   └── static/interface/telas/centro.css # as regras do bloco
backend/tests/
├── interface/test_responsaveis.py        # NOVO: o resolvedor, base a base
├── interface/test_quem_faz_o_que.py      # NOVO: a composição e a página
└── integration/treinamento/test_quem_faz_o_que_nos_cenarios.py  # + o bloco nos cenários
doc/cenarios-de-treinamento/guia-da-equipe.md   # a seção aponta para o bloco (FR-6928)
```

**Structure Decision**: o resolvedor em `interface/`, ao lado de `andamento.py`, porque lê bases de
quatro apps (comissões, formalização, segurança, avaliações) e a derivação já é a camada que os junta;
num app de domínio ele importaria os outros três. Ele não importa `centro.py` nem `views.py`.

## Complexity Tracking

Nenhuma violação a justificar.
