# Implementation Plan: Minhas atividades de todas as responsabilidades

**Branch**: `claude/196-minhas-atividades-de-todas-as-responsabilidades` | **Date**: 2026-12-17 |
**Spec**: [spec.md](spec.md)

**Input**: a spec da `196`, com D-001 a D-015 e as respostas do usuário às `Q-MA-1` a `Q-MA-13`; o
[wireframe aprovado](wireframes.html) como referência (UX-1505); a [matriz de
cobertura](matriz-de-cobertura.md) e a [rastreabilidade](rastreabilidade.md).

**Implementação**: não autorizada. O usuário pediu o plano em 17/12; tarefas e implementação vêm
depois, por decisão dele. A validação com pessoas (SC-3609) ficou para ser decidida: o plano não
depende dela, mas os limiares de escala (8 linhas, ~30 atividades) estão em constantes para que ela
os troque.

## Summary

A página "Minhas atividades" da `160` passa a ler **todas as bases de responsabilidade** da pessoa,
e não só a presidência e as alocações. Ela continua uma leitura pura: não grava nada, não decide
"sua" — só junta, filtra e ordena o que a derivação do andamento (`127`) e a leitura por estado da
`104` já dizem.

O plano tem quatro peças, em quatro incrementos que fecham sozinhos:

**A. A central de trabalho, sobre as bases de hoje.** A página ganha o desenho aprovado:
- os grupos "Requerem sua ação", "Se for preciso", "Impedidas" e "Aguardando prazo";
- a linha de cinco colunas, com três arranjos pela largura da lista;
- o resumo que é filtro, e os filtros por Edital, papel e situação;
- a ordem por vencida e prazo, com a data dizendo a origem.

A derivação ganha só a origem de cada data (R-008). Nenhuma base nova ainda.

**B. Os papéis da unidade.** Entram as bases de papel sobre o que a derivação **já** emite: publicar o
resultado, decidir recursos, designar e exportar na formalização, os atos do documento (pela `104`), o
comunicado em rascunho. Junto vêm:
- o Gestor onde não há presidência ativa, com a mesma regra no Centro (R-002);
- a fusão de bases numa linha (R-007);
- o pré-filtro em lote por base (R-003, R-004);
- a Lista sem a faixa (R-014).

**C. As naturezas novas.** A derivação passa a emitir o que hoje nenhuma lista cobra:
- publicar as inscrições;
- instruir o recurso;
- alocar membros e incluir na agenda publicada;
- constituir a comissão e encerrar o Processo;
- quem resolve, onde faltava.

Entra também a matriz conferida pela suíte (R-013).

**D. Retificar como saída.** A linha do Elaborador para o impedimento que só uma Retificação resolve.
Começa por classificar as oito linhas da matriz (R-012); as que não tiverem sinal barato voltam ao
usuário com a medição (FR-9848).

**Onde está o risco.**
- **A regra do Gestor no Centro** (R-002). Ela muda a marca SUA de uma tela que as transições da `127`
  também leem. Por isso o link passa a seguir "pode praticar", separado de "é sua", e o teste de
  coerência ganha os dois casos do Gestor antes da mudança.
- **O custo dos papéis da unidade.** A Publicadora alcança todos os Editais da unidade. Sem o
  pré-filtro, a página pagaria a derivação em todos. O pré-filtro é superconjunto, e a coerência sem
  pré-filtro o prova (R-004).
- **A Retificação como saída** pode não ter pré-filtro barato para todas as linhas. O incremento D
  existe separado para isso.

## Technical Context

**Language/Version**: Python 3.13 · **Primary Dependencies**: Django; nenhuma nova

**Storage**: PostgreSQL, só leitura. Nenhuma migration, nenhuma tabela, nenhuma coluna; o `M` do
`provisionar` não muda (data-model).

**Testing**: pytest contra PostgreSQL (`make test-pg`), com os arquivos da `160` estendidos:
- funções puras em `tests/unit/interface/test_atividades.py`: fusão, ordem, vencida, grupos, filtros;
- origem das datas em `tests/unit/interface/test_andamento_*`: toda emissão com `ate` tem `origem`;
- jornadas por `Client` em `tests/interface/test_minhas_atividades.py`, uma por base;
- coerência com o Centro em `tests/interface/test_minhas_atividades_coerencia.py`: por base, e sem
  pré-filtro (R-004);
- o Centro do Gestor em `tests/interface/test_andamento_coerencia.py` (R-002);
- custo em `tests/performance/test_minhas_atividades_em_escala.py`: por base, com 1 e com 30 Editais
  (R-016), e na Lista em `tests/performance/test_trabalho_em_escala.py`;
- o registro de cobertura em `tests/interface/test_cobertura_operacional.py` (R-013);
- a faixa da Lista em `tests/interface/test_organizacao_da_lista.py`, reescrito para a linha (R-014).

**Target Platform**: `/gestao/`:
- "Minhas atividades" (`/gestao/minhas-etapas`): a página inteira;
- a Lista (`/gestao/`): a faixa vira uma linha;
- o Centro de Controle (o detalhe do Edital): a regra do Gestor e as naturezas novas.

**Performance Goals** (FR-9844 a FR-9847):
- cada base tem termo constante, que não cresce com 1 ou 30 Editais sem trabalho;
- o termo por Edital existe só para os Editais conduzidos ou candidatos do pré-filtro, com os tetos
  da `160` (24, 33 e 141 consultas por Edital);
- uma derivação por Edital por requisição, qualquer que seja o número de bases.

**Constraints**:
- sem estado entre requisições, sem script, sem estilo em linha (CSP);
- filtro inválido mostra tudo, sem 404 novo;
- nenhuma frase própria para ato da derivação.

**Scale/Scope**:
- a unidade Cefor tem ~22 Processos em andamento;
- os cenários de treinamento põem 32 atos em 16 Editais para a presidência;
- a equipe inicial é de duas ou três pessoas, acumulando papéis — o caso de custo é a pessoa com
  todas as bases.

## Constitution Check

*GATE: antes da Fase 0 e de novo depois da Fase 1.* **Passa nas duas.**

| Princípio | Como o plano o atende |
|---|---|
| I. Linguagem ubíqua | Os nomes dos atos são os da derivação; o plano não cria sinônimo. A U2 (nomes canônicos) muda na fonte, se vier (`Q-MA-6`). |
| II. Integridade normativa | Nada é gravado nem alterado; nenhum ato publicado é tocado. "Vencida" lê só datas que o Edital publicado vincula ao ato por estrutura (R-008). |
| III. Segurança, negar por padrão | A página não concede nem verifica permissão: cada link leva à tela do ato, que verifica pela porta de sempre (FR-9804). As bases leem os predicados de onde as telas os leem (FR-9801). A segregação de funções da `104` vale (FR-9802). Nenhum dado pessoal novo; a linha de CPF continua sem CPF. |
| IV. Regras explícitas | "Sua" continua decidido num lugar só (`_Leitor.e_sua`); o que muda para o Gestor muda ali, e o Centro e a página leem a mesma regra (R-002). |
| V. Rastreabilidade e simplicidade | Nenhum motor de workflow, nenhuma tarefa gravada, nenhuma tabela. A matriz vira guardião (R-013). Cada FR tem linha na rastreabilidade. |
| VI. Jornada demonstrável | Cada incremento tem cenário pela interface no [quickstart](quickstart.md). Os que dependem de cenário que não existe estão marcados como CEN-1. |

**Releitura depois da Fase 1.** O desenho não acrescenta complexidade. Os dois pontos que pediam
cuidado continuam abertos e estão no plano:
- a separação de `sua` e `pode` em `Providencia` (R-002) é um campo, e não um mecanismo;
- o registro de cobertura (R-013) é um dicionário com teste.

## Project Structure

### Documentation (this feature)

```text
specs/196-minhas-atividades-de-todas-as-responsabilidades/
├── spec.md
├── matriz-de-cobertura.md   # cópia da matriz da auditoria
├── rastreabilidade.md
├── wireframes.html          # o W1 aprovado (UX-1505)
├── plan.md                  # este arquivo
├── research.md              # R-001 a R-019
├── data-model.md
├── quickstart.md
├── contracts/telas.md
├── checklists/requirements.md
└── tasks.md                 # /speckit-tasks — ainda não
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── interface/
│   ├── atividades.py          # A, B, D: bases, fusão, grupos, ordem, resumo, filtros
│   ├── cobertura.py           # C: o registro da matriz (novo)
│   ├── andamento.py           # A: origem da data; B: Alcance (Gestor, acessos, setor); C: naturezas novas; D: saída por Retificação
│   ├── providencias.py        # A: origem; B: `pode` separado de `sua`
│   ├── trabalho.py            # B: quem iniciou (Q-MA-3)
│   ├── views.py               # A: minhas_etapas (filtros); B: lista (sem a faixa)
│   ├── templates/interface/
│   │   ├── minhas_etapas.html # A
│   │   ├── _atividade.html    # A: a linha de cinco colunas
│   │   └── lista.html         # B: a linha no lugar da faixa
│   └── static/interface/telas/minhas-etapas.css   # A: grupos, linha, três arranjos
├── coincidencias/application/selectors.py         # C: o conferente de todos os Perfis (FR-9823)
└── comissoes/application/selectors.py             # B: presidência ativa por Processo, em lote

backend/tests/
├── unit/interface/test_atividades.py
├── interface/test_minhas_atividades.py
├── interface/test_minhas_atividades_coerencia.py
├── interface/test_andamento_coerencia.py
├── interface/test_cobertura_operacional.py        # novo
├── interface/test_organizacao_da_lista.py
└── performance/test_minhas_atividades_em_escala.py

doc/cenarios-de-treinamento/guia-da-equipe.md, manual-de-operacao.md   # B (R-018)
```

**Structure Decision**: o monólito Django de sempre; tudo no app `interface`, que já é o dono da
derivação, da página e da Lista. Nenhum app novo.

## Incrementos

Cada um fecha sozinho, com a suíte verde e o quickstart do incremento percorrido.

| | O que entrega | Requisitos | Depende de |
|---|---|---|---|
| **A** | a central sobre as bases de hoje: grupos, linha, ordem, vencida, "Se for preciso", resumo, filtros, arranjos | FR-9825, FR-9830 a FR-9834, FR-9837 a FR-9841, FR-9849 a FR-9852; UX-1500 a UX-1507 | — |
| **B** | os papéis da unidade, o Gestor e o Centro, a fusão, o pré-filtro, a Lista sem a faixa, o guia da equipe | FR-9800 a FR-9809, FR-9811 a FR-9814, FR-9819 (decidir), FR-9820, FR-9822, FR-9824, FR-9826, FR-9828, FR-9829, FR-9835, FR-9836, FR-9842 a FR-9847 | A |
| **C** | as naturezas novas e a matriz conferida | FR-9810, FR-9815, FR-9818, FR-9819 (instruir), FR-9821, FR-9823, FR-9827 | B |
| **D** | retificar como saída, depois da classificação e da medição | FR-9816, FR-9817, FR-9848 | C |

**Por que nesta ordem.** A não muda quem vê o quê: é o desenho sobre o que já existe, e dá ao usuário
a página nova cedo. B é o achado da auditoria — a Publicadora —, e não precisa de natureza nova: tudo o
que ela pratica a derivação já emite. C acrescenta à derivação, o que mexe também no Centro. D tem
risco de custo, e pode voltar ao usuário.

**Fora do plano**: a MA-2 ("Aguardando outros responsáveis"), a `161`, a U2 (nomes), a OP-1 e a OP-2;
a CEN-1 (os cenários que faltam), que é dependência do quickstart, e não da suíte.

## Complexity Tracking

Nenhuma violação da Constituição a justificar.
