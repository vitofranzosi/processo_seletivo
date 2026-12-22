# Implementation Plan: Operação do Edital publicado — continuidade e ações por intenção

**Branch**: `claude/198-operacao-continuidade-e-intencao` | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/198-continuidade-e-acoes-por-intencao/spec.md`

## Summary

Dois incrementos sobre o que já existe, sem entidade, migration, permissão, rota de ato ou regra de
disponibilidade novas.

**A — continuidade (OP-1).** Toda resposta de ato da gestão sobre um Edital passa a dizer o que foi
gravado, o que vem em seguida, quem age e como voltar. O "Em seguida" é o Centro recortado
(`em_aberto.do_edital`, da U1), num parcial só (`_em_seguida.html`) extraído do retorno da decisão de
recurso; as telas do marco mantêm o bloco da `127`/`139`, e duas que ainda não o têm o ganham. A
publicação do resultado da Etapa deixa de levar ao portal. A trilha das telas da Etapa passa pelo
Edital. Um inventário das 129 rotas que aceitam `POST` na gestão, conferido pela suíte a partir do
resolvedor de URLs, prende a forma de retorno de cada uma: das 69 que são atos sobre um Edital, 31 já
respondiam como a regra pede, e 38 mudam.

**B — intenção (OP-2).** No Centro, abaixo de "O que fazer agora", o cartão "Precisa fazer outra
coisa?" reparte o conjunto de ações que a página já calcula (a `104`) em cinco intenções, com o nome da
intenção e o do GPS. O que não existe, está desligado, é incompatível com o estado ou está desabilitado
não aparece. A linha que a pessoa não pode praticar aparece só a quem conduz, com o papel (`Q-OP-1`). Em
18/12, **B só entraria em implementação depois da validação** (`Q-OP-3`) e do merge de A; em 21/12 o
usuário o adiantou, e a validação olha o cartão no sistema (FR-10025), com o PR em rascunho.

## Technical Context

**Language/Version**: Python 3.13, Django (o monólito do repositório)

**Primary Dependencies**: as do projeto; nenhuma nova

**Storage**: PostgreSQL; nada novo. A frase do ato continua vindo da sessão ou da consulta (`?ato=`,
`?feito=`, `?julgado=`), como hoje (R-001)

**Testing**: pytest contra PostgreSQL (`make test-pg`); `tests/interface/`,
`tests/integration/treinamento/` e as varreduras (`test_citacoes_de_requisito.py`,
`test_readme_acompanha_o_codigo.py`, acessibilidade, vocabulário, folha estática)

**Target Platform**: a interface de gestão, renderizada no servidor; htmx onde já existe (conferência
de documento, agenda)

**Project Type**: aplicação web (monólito Django)

**Performance Goals**: o cartão de B não acrescenta consulta ao Centro (lê o conjunto já calculado);
o "Em seguida" de A custa uma derivação do andamento por resposta de ato, só quando houve ato, e esse
custo é preso por teste numa rota de cada grupo (SC-3806)

**Constraints**: CSP sem `unsafe-inline` (UX-1703); negar por padrão — nenhum link a ato que a pessoa
não alcança; a regra do usuário (nada inexistente, desligado ou incompatível); nenhum estado gravado

**Scale/Scope**: A — um parcial, um auxiliar de leitura, 38 rotas de ato (a maior parte, um `include`
e uma chave de contexto), três trilhas, um guardião. B — uma função de repartição, um parcial, uma
regra de estilo, uma frase da nota de cobertura

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Como o plano o cumpre | Situação |
|---|---|---|
| I. Linguagem ubíqua | a intenção com o nome do GPS ao lado (FR-10021); nomes de papel do andamento, e não de permissão (R-009); código em português | passa |
| II. Imutabilidade | nada é gravado nem alterado; a Retificação continua sendo o único caminho de mudar o publicado, e o cartão o diz | passa |
| III. Negar por padrão | link só ao que a `104` oferece à pessoa; a tela do ato continua autorizando; a linha de quem não pode é texto, sem link, e só a quem conduz (`Q-OP-1`) | passa |
| III. LGPD | nenhum dado pessoal novo na tela: o "Em seguida" é o que o Centro já mostra à mesma pessoa | passa |
| IV. Regras explícitas | uma regra de retorno escrita (D-003) e um inventário conferido; a disponibilidade tem uma fonte só (D-005) | passa |
| V. Rastreabilidade | cada FR/SC com o teste previsto abaixo; o guardião do inventário pega a rota nova | passa |
| V. Simplicidade | sem motor de fluxo, sem tabela de transições, sem parâmetro de origem (R-002, R-004); um parcial novo, e o do marco intocado | passa |
| VI. Jornada | a jornada inteira do C05, do C22 e do C13 continua sem sair da gestão nem perder o Edital | passa |

**Reavaliação depois do desenho (Phase 1):** nenhuma violação. Duas atenções, sem violação: (1) a
FR-4741 da `136` (o gesto excepcional fora do lugar da próxima ação) é respeitada pela D-006 e posta à
prova na validação; (2) o custo de A é uma derivação por resposta de ato, a mesma que o Centro paga.

## Operação e ajuda

A seção que a governança de 17/12 pede (FR-10026), em detalhe no R-013:

- **Responsabilidade nova:** nenhuma. **Pendência nova em Minhas atividades:** nenhuma.
- **Fluxo alterado:** o retorno de 38 rotas de ato; o lugar de cinco ações no Centro (B).
- **Ajuda contextual:** "Entenda o ato" na publicação do resultado da Etapa; a nota de cobertura de
  Minhas atividades nomeia o cartão (FR-10024).
- **Tutoriais (onda 5):** os da operação ficam mais curtos — o último passo vira "leia o Em seguida".
  Nenhum é escrito aqui: o Guia vem depois.

## Project Structure

### Documentation (this feature)

```text
specs/198-continuidade-e-acoes-por-intencao/
├── spec.md
├── plan.md                        # este arquivo
├── research.md                    # R-001 a R-015
├── data-model.md                  # nada novo; o que se lê
├── contracts/
│   ├── inventario-dos-atos.md     # as rotas de ato e a forma de retorno de cada uma
│   └── telas.md                   # o bloco "Em seguida", o cartão por intenção, as trilhas
├── quickstart.md                  # roteiro de verificação nos cenários
├── validacao-com-a-equipe.md      # o que validar, com quem e com qual cenário
└── checklists/requirements.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/interface/
├── em_aberto.py                   # A: o limite de três e o "e mais N" (R-002); nada na derivação
├── continuidade.py                # A: novo — `em_seguida(request, edital, ator, naturezas)`, o callable
│                                  #    lido só depois de um ato, como `_proximo_nesta_lista`
├── views.py                       # A: as rotas da Distribuição, do recurso, da validade, do marco
├── resultados_da_etapa.py         # A: responder na gestão (R-005)
├── agenda_da_etapa.py, avisos.py, views_formalizacao.py, inscricoes_publicadas.py, verificacao.py
│                                  # A: a chave do "Em seguida" no contexto da resposta
├── acoes.py                       # B: `por_intencao(conjunto, …)`, ao lado de `hierarquia`
├── centro_do_edital.py            # B: a repartição no contexto
├── atividades.py                  # B: a frase da nota de cobertura (FR-10024)
├── templates/interface/
│   ├── _em_seguida.html           # A: novo; extraído de `recurso.html`
│   ├── _por_intencao.html         # B: novo
│   ├── distribuicao.html, ocorrencia.html, impedimentos.html, conclusoes.html,
│   │   encaminhar_ao_vivo.html, resultados.html      # A: trilha com o Edital e o bloco
│   ├── resultados_da_etapa.html   # A: trilha, "Entenda o ato", retorno
│   ├── recurso.html               # A: usa o parcial
│   ├── marco.html, publicacoes_do_marco.html          # A: o bloco do marco (FR-10027)
│   └── centro_do_edital.html      # B: o cartão
└── static/interface/telas/centro.css                  # B: a regra do cartão

backend/processo_seletivo/coincidencias/interface/     # A: o bloco na resposta do detalhe

backend/tests/interface/
├── test_continuidade_dos_atos.py  # A: o inventário e o guardião (R-012)
├── test_em_seguida.py             # A: o parcial, o recorte, o limite, o vazio
└── test_acoes_por_intencao.py     # B: a repartição, a regra do usuário, quem pode
backend/tests/integration/treinamento/
└── test_continuidade_nos_cenarios.py   # A e B: C05, C22, C13 (A); C02, C13, C14 (B)
```

**Structure Decision**: monólito existente. Um módulo novo pequeno (`continuidade.py`) para não pôr
mais uma função em `views.py`, que passa de catorze mil linhas; o resto são mudanças locais.

## Como o incremento A se faz

1. **O parcial.** `_em_seguida.html` recebe `retorno` com `feito` (a frase), `itens` (até três
   `ProvidenciaAberta`), `mais` (quantos sobraram), `centro` (URL) e `lista` (rótulo e URL, opcional).
   As classes são as da `139` (UX-1700). `recurso.html` passa a incluí-lo; a saída dele não muda
   (teste de regressão do retorno do julgamento, que já existe).
2. **A leitura.** `continuidade.em_seguida(edital, ator, *, naturezas=None)` devolve um callable, como
   `_proximo_nesta_lista`: a derivação só roda se o modelo o ler, e o modelo só o lê dentro do bloco
   de sucesso. `em_aberto.do_edital` ganha só o corte em três; o resto já existe.
3. **As rotas, pela ordem do inventário.** Primeiro as que o plano de 17/12 nomeia: Distribuição e
   consolidação (sete rotas, com a trilha), a publicação do resultado da Etapa, o recurso (admitir,
   instruir; julgar passa ao parcial), a cadeia da Retificação. Depois: o bloco do marco nas duas telas
   do marco; a agenda; os avisos; a formalização; a validade; as publicações das inscrições; as
   coincidências; as rotas em série (a volta).
4. **O guardião.** `test_continuidade_dos_atos.py`: (a) percorre o resolvedor do namespace `interface`
   (molde: `_descer` de `test_superficies_da_semente.py`), filtra as rotas com Edital no padrão e
   `POST` na view, e exige linha no inventário; (b) para cada rota *bloco* e *série*, o modelo da
   resposta inclui `_em_seguida.html` ou a volta; (c) nenhuma rota do inventário tem
   `redirect("portal:…")` no código da view. As provas com banco ficam em uma rota por forma, nos
   cenários (quickstart).

**Dependências de A.** O #649 (tela própria de instrução, `197`) entrou na `main` em 18/12: a rota
`recurso-instruir` é a da tela própria. O #647 e o #648 não tocam o que A usa (a publicação das
inscrições recebe o "Em seguida" sem recorte, R-002).

## Como o incremento B se faz (adiantado em 21/12; a validação vem depois, no sistema)

1. `acoes.por_intencao(conjunto, *, comunicados, avisos, conduz)` devolve as cinco intenções, cada
   uma com as linhas praticáveis (a `Acao` da `104`, sem motivo) e, se `conduz` (`Q-OP-1`), as
   não praticáveis com o papel (tabela fixa, R-009). A ação com `motivo` não entra (FR-10018).
2. `_por_intencao.html` no Centro, dentro da coluna de "O que fazer agora", depois dela (R-011).
   Encerrar e cancelar por último, em peso fraco (UX-1702).
3. As ações (`Q-OP-2`) que foram para o cartão saem de "Ações e consultas do Edital" e de
   "Interromper o Edital"; o cartão recolhido deixa de existir se ficar vazio.
4. A nota de cobertura de Minhas atividades nomeia o cartão (FR-10024).

## Testes previstos por requisito

| Requisito | Prova |
|---|---|
| FR-10000, FR-10011, SC-3801 | guardião (c); C22: a resposta da publicação é da gestão, com o link do portal |
| FR-10001 | casos por forma: a frase nomeia o ato (`recurso-admitir`, `recurso-instruir`, `retificacao-ato`) |
| FR-10002, FR-10003, FR-10004 | `test_em_seguida.py`: link no que é da pessoa, papel no que não é, data e origem no que espera, impedida com quem resolve; recorte; três e "mais N"; vazio |
| FR-10005, FR-10028 | guardião (b); casos: volta ao Centro e à lista; resposta htmx da conferência |
| FR-10006, FR-10027 | regressão do bloco do marco nas seis telas; o bloco nas publicações do marco e no marco |
| FR-10007 | regressão: as cinco rotas *Centro* continuam com a frase no alto |
| FR-10008, FR-10009, FR-10010, SC-3802 | guardião (a) e o controle de que o detector enxerga (uma rota fictícia) |
| FR-10012, FR-10013, SC-3800 | C05: trilha com o Edital; consolidar responde com o bloco |
| FR-10014 | C13: cada passo da Retificação diz o seguinte e o papel |
| FR-10015 | a decisão de recurso usa o parcial, e a saída é a de antes |
| FR-10016 a FR-10023, SC-3805 | `test_acoes_por_intencao.py`, por cenário e papel: C02 (Gestor, Elaborador), C13 (Elaborador, presidência), C14 (Gestor), com a chave dos comunicados e a da suspensão ligadas e desligadas |
| FR-10024 | a frase da nota de cobertura |
| FR-10025, SC-3803, SC-3804 | a validação ([validacao-com-a-equipe.md](validacao-com-a-equipe.md)) |
| FR-10026 | esta seção "Operação e ajuda" |
| UX-1700 a UX-1703 | acessibilidade e folha estática (classe com regra); 375 px sem rolagem horizontal; nenhum inline |
| SC-3806 | orçamento de consultas: o Centro igual com e sem o cartão; a resposta com o bloco, uma rota por grupo |

## Complexity Tracking

Nenhuma violação a justificar. O que foi recusado por excesso está no research: motor de fluxo e
tabela de transições (R-002), parâmetro de origem (R-004), bloco único com dois modos (R-003), prova
com banco de todas as rotas (R-012), resolvedor de pessoas (R-009).

## Perguntas ao usuário

Nenhuma. As três (`Q-OP-1` a `Q-OP-3`) foram respondidas em 18/12, todas na recomendada, e o plano já
as seguia. O que resta ao usuário é o resultado da validação de B.
