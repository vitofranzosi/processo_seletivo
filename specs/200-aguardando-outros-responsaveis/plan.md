# Implementation Plan: O que eu conduzo e está com outra pessoa

**Branch**: `claude/200-implementacao-ma-2` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: a spec de 21/12/2026 (#659), relida contra a `main` em `4595bd04`, com a `161` mergeada
(#660). A releitura está em [research.md](research.md), R-001.

## Summary

O quarto grupo de Minhas atividades, **"Aguardando outros responsáveis"**, para quem responde pela
condução de um Edital. Nada é derivado de novo: as linhas são as providências que a página **já
deriva** para a presidência e para o Gestor sem presidência ativa, as que a derivação marca como de
outro papel (`providencias.DE_OUTRO`) e não condicionais (R-002). Os nomes saem do resolvedor da
`161` (`responsaveis.ler` e `Bases.quem_pratica`), chamado como está, uma vez por Edital com linha
no grupo (R-003); a ausência usa a frase do bloco da `161` (R-004). Cada linha leva ao Centro do
Edital, na âncora da frente do bloco "Quem faz o quê" (R-005).

Três peças:

1. **`interface/atividades.py`** — `de_outros(itens)` (o filtro, puro), `linhas_com_outros(…)` (a
   linha com quem tem a mão, pura sobre as `Bases`), o campo `com_outros` de `Atividades`, o resumo, o
   filtro de situação e a seção.
2. **`templates/interface/minhas_etapas.html`** e um parcial novo, `_atividade_com_outros.html` — a
   linha da UX-2000, sem botão de ato.
3. **`interface/quem_faz_o_que.py`** — só torna públicas as duas funções que a linha usa e que já
   existem lá: a frase da ausência (`frase_da_falta`) e a Etapa da chave (`etapa_da`). Nenhuma regra
   muda (R-004).

## Technical Context

**Language/Version**: Python 3.12, Django 5.

**Primary Dependencies**: nenhuma nova.

**Storage**: PostgreSQL. **Nenhuma tabela, nenhuma migration** (Key Entities da spec).

**Testing**: pytest contra PostgreSQL (`make test-pg DB_NAME=ps_200`), com os cenários de treinamento
C04, C05, C08, C16 e C18 e o certame das fixtures do andamento (`certame_s1`).

**Target Platform**: a gestão (`/gestao/`), página "Minhas atividades".

**Project Type**: aplicação web, renderização no servidor; o grupo recolhe por `<details>`, sem script.

**Performance Goals**: o grupo acrescenta **só** a leitura do resolvedor, **uma por Edital conduzido
com linha no grupo**, de no máximo **6** consultas (o teto declarado por `responsaveis.ler`, R-006 da
`161`). Quem não conduz, e quem conduz sem linha no grupo, paga o mesmo de antes. Medido e preso em
`tests/performance/test_minhas_atividades_em_escala.py` (R-006 desta).

**Constraints**: CSP sem inline (estilo em `telas/minhas-etapas.css`); toda classe citada com regra
na folha; vocabulário sem "atrasad", "seu prazo", "prazo da comissão", "parado", "há N dias" nem
"Vencida" no grupo (SC-4106); 375 px e 1024 px sem rolagem horizontal (UX-2002).

**Scale/Scope**: equipe inicial de 2–3 pessoas acumulando papéis; o grupo vale sobretudo pelo
recurso, pelo resultado, pela avaliação distribuída e pela exportação do setor.

## Constitution Check

*GATE: antes da Fase 0 e de novo depois da Fase 1.* **Passa nas duas.**

| Princípio | Como o plano o atende |
|---|---|
| I. Linguagem ubíqua | O ato é a frase da derivação; o papel é o texto de `andamento.PAPEIS`, que o Centro já escreve (FR-10308, D-002). Nenhuma frente, categoria ou nome de papel novo. |
| II. Integridade normativa | Nada é gravado (FR-10319); nenhum ato publicado é tocado. |
| III. Segurança, negar por padrão | O grupo não concede nem verifica permissão: lê o que a derivação já marcou para a pessoa. Só quem responde pela condução o recebe (FR-10301), e o link leva ao Centro, que tem a porta dele. A linha não tem link de ato (FR-10312, FR-10313). |
| IV. Regras explícitas | "Sua" continua decidido num lugar só (`_Leitor.e_sua` e o predicado da passagem); quem tem a base, em `responsaveis.quem_pratica`; a frase da ausência, em `quem_faz_o_que`. O grupo é o complemento, e não segunda regra (D-001). |
| V. Rastreabilidade e simplicidade | Duas funções puras, um campo, um parcial; nenhum motor, nenhum status. Cada FR tem linha em [rastreabilidade.md](rastreabilidade.md). |
| VI. Jornada demonstrável | O [quickstart](quickstart.md) percorre o C08 e o C04 (SIM04) pela interface. |

**Releitura depois da Fase 1.** O desenho não acrescenta complexidade. Os dois pontos de cuidado
estão em R-003 (o custo é linear nos Editais com linha, e não constante; a spec permite as duas
formas e manda fixar no plano) e em R-007 (o número do resumo conta como os outros números, e a spec
dizia o contrário por uma leitura errada do código; corrigida na D-008).

## Operação e ajuda (FR-10325)

- **O que muda em Minhas atividades.** Quem conduz passa a ver, no fim da página, o grupo
  "Aguardando outros responsáveis", recolhido quando há o que fazer; o resumo ganha "N com outros
  responsáveis", que também é filtro. Nada muda para quem não conduz.
- **O que muda na nota de cobertura.** "O que está com outra pessoa" deixa de ser apontado como fora
  da página; passam a ser ditos como fora os atos de antes da publicação (com a Lista de Processos) e
  a carga de cada pessoa (com o bloco "Quem faz o quê" de cada Edital) — FR-10318.
- **O guia da equipe** ganha a linha do grupo na tabela de Minhas atividades e o que a presidência vê
  no exercício do C08 (FR-10324).
- **O que os tutoriais da operação (onda 5) passam a poder descrever**: "como saber o que está parado
  noutra mão, em todos os Editais que você conduz", com o C08 e o SIM04, e o caminho até o bloco
  "Quem faz o quê".

## Project Structure

### Documentation (this feature)

```text
specs/200-aguardando-outros-responsaveis/
├── spec.md              # + a revisão da implementação (D-005 revista, D-008)
├── plan.md              # este arquivo
├── research.md          # R-001 a R-008
├── data-model.md        # as estruturas de leitura (nenhuma tabela)
├── quickstart.md        # C08 e C04 pela interface
├── contracts/
│   └── grupo.md         # o que a linha mostra, coluna a coluna
├── rastreabilidade.md   # requisito → código → teste
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/interface/
├── atividades.py                          # de_outros, linhas_com_outros, Atividades.com_outros,
│                                          # resumo, filtro, seção, nota de cobertura
├── quem_faz_o_que.py                      # frase_da_falta e etapa_da, públicas (R-004)
├── views.py                               # nada novo: o contexto já leva `secoes` e `resumo`
├── templates/interface/
│   ├── minhas_etapas.html                 # o grupo, o número no resumo
│   └── _atividade_com_outros.html         # NOVO: a linha da UX-2000
└── static/interface/telas/minhas-etapas.css  # as regras do grupo
backend/tests/
├── unit/interface/test_aguardando_outros_responsaveis.py        # NOVO: as funções puras
├── interface/test_aguardando_outros_responsaveis.py             # NOVO: a página, o Gestor, nada gravado
├── integration/treinamento/test_aguardando_outros_nos_cenarios.py  # NOVO: C04, C05, C08, C16, C18
└── performance/test_minhas_atividades_em_escala.py              # + o custo do grupo
doc/cenarios-de-treinamento/guia-da-equipe.md                     # FR-10324
```

**Structure Decision**: tudo em `atividades.py`, ao lado das outras bases da página: o grupo é mais
uma leitura do mesmo andamento, e um módulo próprio teria de reimportar a leitura dos Editais. O
resolvedor fica onde a `161` o pôs, e `atividades.py` só o chama.

## Complexity Tracking

Nenhuma violação a justificar.
