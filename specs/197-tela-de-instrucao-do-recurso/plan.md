# Implementation Plan: Tela própria de instrução do recurso

**Branch**: `claude/197-tela-de-instrucao-do-recurso` | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/197-tela-de-instrucao-do-recurso/spec.md`

## Summary

A instrução do recurso ganha duas telas próprias na gestão: a **lista dos recursos a instruir** de
um Edital e a **tela de instrução** de um recurso. As duas, e o envio do ato, entram pela **base da
gestão da comissão** (a permissão de gerir a comissão ou a presidência do Processo), que é a pergunta
que o ato da `036` já faz. A permissão de julgar sai da porta. A tela mostra só o que serve para
escolher o que anexar, e registra cada leitura na trilha, sem conteúdo. O formulário sai da tela de
julgamento, que ganha um link. Em Minhas atividades e no Centro, a linha "Instruir N recursos
admitidos" passa a levar à tela nova e volta a ser pendente para quem conduz sem julgar.

Nenhuma entidade, permissão, papel ou migration. O domínio da `036` só ganha um predicado sem
exceção (R-004) e a frase da leitura (R-005).

## Technical Context

**Language/Version**: Python 3.13, Django (o monólito do repositório)

**Primary Dependencies**: as do projeto; nenhuma nova

**Storage**: PostgreSQL; nenhuma tabela, coluna ou migration nova. Um valor novo de `operation` na
trilha (`RECURSO_INSTRUCAO_LER`)

**Testing**: pytest contra PostgreSQL (`make test-pg`), com `tests/interface/`,
`tests/integration/treinamento/` e as varreduras

**Target Platform**: a interface de gestão, renderizada no servidor, sem script

**Project Type**: aplicação web (monólito Django)

**Performance Goals**: orçamento de consultas constante nas duas telas novas: não cresce com atos,
documentos ou recursos (R-011)

**Constraints**: CSP sem `unsafe-inline`; resposta não armazenável onde há fundamentação; negar por
padrão; trilha sem conteúdo

**Scale/Scope**: duas views de leitura, uma view de envio movida, dois templates, um seletor, uma
mudança na derivação de Minhas atividades

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Como o plano o cumpre | Situação |
|---|---|---|
| I. Linguagem ubíqua | *instruir*, *anexar*, *parecer atacado*, *documento citado*; módulo e funções em português (UX-1650) | passa |
| II. Imutabilidade | o ato continua append-only; nada se exclui; a tela só acrescenta | passa |
| III. Negar por padrão | a porta é a base que o ato já exige (R-002); escopo antes da base, com 404 uniforme; nenhuma permissão nova | passa |
| III. Minimização e LGPD | a tela mostra a tabela da FR-9953; a fundamentação só a quem anexa documento; as duas decisões de acesso foram do usuário, que aceitou as recomendadas em 18/12 (`Q-INS-1`, `Q-INS-2`) | passa |
| III. Auditoria | leitura registrada com autor, instante, recurso, base e escopo, sem conteúdo (R-005) | passa |
| III. Segregação | instruir e julgar em telas e portas separadas; nenhuma abre a outra | passa |
| IV. Regras explícitas | as frases de recusa são as constantes do ato; nenhuma é reescrita (R-004) | passa |
| V. Rastreabilidade | cada FR/SC tem teste previsto abaixo; a gramática das portas e o inventário da `033` cobrem o módulo novo (R-001) | passa |
| V. Simplicidade | sem entidade, sem estado persistido, sem permissão nova | passa |
| VI. Jornada | a presidência instrui partindo de Minhas atividades, pela interface (SC-3750) | passa |

**Reavaliação depois do desenho (Phase 1):** nenhuma violação. As duas perguntas foram respondidas
pelo usuário em 18/12, nas recomendadas, que são as que o plano já seguia: nada no desenho mudou.
O R-009 registra o que mudaria se a decisão fosse revista.

## Project Structure

### Documentation (this feature)

```text
specs/197-tela-de-instrucao-do-recurso/
├── spec.md
├── plan.md              # este arquivo
├── research.md          # R-001 a R-013
├── data-model.md        # nada novo; o que se lê e o que se grava
├── contracts/
│   └── telas.md         # rotas, porta por ator, blocos das telas, envio
├── quickstart.md        # roteiro de validação pelo C08
├── tasks.md             # /speckit-tasks
└── checklists/
    └── requirements.md
```

O `tasks.md` veio depois das respostas de 18/12.

### Source Code (repository root)

```text
backend/processo_seletivo/
├── interface/
│   ├── instrucao_do_recurso.py          # NOVO: a porta, a lista, a tela e o envio (R-001 a R-003)
│   ├── templates/interface/
│   │   ├── instrucao_do_recurso.html    # NOVO
│   │   ├── recursos_a_instruir.html     # NOVO
│   │   └── recurso.html                 # o formulário sai; entra o link (R-006)
│   ├── views.py                         # sai `instruir_recurso`; `_instrucao_da_peca` perde a escolha;
│   │                                    # `OPERACOES` ganha o rótulo da leitura (R-005, R-006)
│   ├── urls.py                          # duas rotas novas; o envio aponta para o módulo novo
│   └── andamento.py                     # `_providencias_da_instrucao` (R-007)
└── recursos/application/
    ├── instruir.py                      # `razao_sem_parecer`, `motivo_da_leitura_para_instruir`,
    │                                    # `OPERACAO_DE_LEITURA` (R-004, R-005)
    └── selectors.py                     # `recursos_a_instruir` (R-008)

backend/tests/
├── interface/
│   ├── test_tela_de_instrucao.py        # NOVO: porta, conteúdo, envio, trilha, orçamento
│   ├── test_instrucao_na_peca.py        # perde os casos do formulário, ganha o do link (R-006)
│   └── test_minhas_atividades_papeis.py # a linha volta a pendente (R-007)
├── integration/treinamento/
│   └── test_centro_nos_cenarios.py      # C08 (R-007, SC-3755)
└── test_gramatica_das_portas.py         # o módulo novo em `MODULOS_DE_VIEW` (R-001)

specs/033-*/inventario-das-negativas.md   # linhas das negativas do módulo novo
docs/visao-sistema/index.html             # a seção da instrução (R-013)
doc/achado-instrucao-do-recurso-na-tela-de-julgamento.md   # o desfecho (R-013)
```

**Structure Decision**: o monólito existente. As views novas ficam num módulo próprio da
interface, ao lado dos outros módulos de tela (`avisos.py`, `relatorio.py`), e o domínio continua em
`recursos/application/`.

## Nota de 18/12, depois da implementação

O C08 mostrou um recurso contra a publicação sem nada que a presidência pudesse anexar, e a linha
pedia ação. Pela decisão do usuário (spec, *Clarifications*), a pendência passou a ser só o parecer
atacado a anexar (FR-9964), e a página do Edital ganhou a ação *Recursos a instruir* (FR-9965), a
porta para anexar por iniciativa.

- **A derivação** (`_providencias_da_instrucao`) continua numa consulta por Edital. O filtro do
  parecer com texto entra na mesma consulta: por junção, no Resultado comum; por `EXISTS`, no
  deliberado.
- **A ação do Edital** fica dentro do bloco de `acoes.py` que já lê a base da gestão. Não tem
  contagem no rótulo, e por isso não acrescenta consulta.
- **"Documento necessário" não tem sinal no GPS**, e não se inventou um. Por isso a saída B do
  usuário não dispara hoje.

## Ordem de implementação

Um incremento só, um PR. A ordem abaixo é a de dependência, e cada passo tem o seu teste antes do
código. As [tarefas](tasks.md) agrupam os mesmos passos por história, e a trilha (passo 5) fica na
última delas: quando as duas ordens divergirem, vale a das tarefas.

1. **Domínio** (R-004, R-005): `razao_sem_parecer` e a frase da leitura. Teste de unidade: as duas
   frases de ausência de parecer, e a frase da leitura sem conteúdo.
2. **Seletor** (R-008): `recursos_a_instruir`. Teste: só em curso, sem nome nem protocolo da
   inscrição, contagem de atos.
3. **Porta e telas** (R-001, R-002, R-009, R-010): a matriz de atores do contrato, os blocos da tela
   por ator e estado, a ausência de tudo da FR-9954 e da FR-9955.
4. **Envio** (R-003): o envio pela tela nova, as recusas na própria tela, a idempotência.
5. **Trilha** (R-005): um registro por abertura em curso, nenhum com desfecho, nenhum da lista,
   nenhum conteúdo.
6. **Tela de julgamento** (R-006): o formulário sai, o link entra; os casos migrados; o orçamento
   da peça conferido.
7. **Minhas atividades e Centro** (R-007).
8. **Varreduras** (R-001, R-012): gramática das portas, inventário da `033`, vocabulário,
   acessibilidade, estáticos, citações.
9. **Documentação** (R-013).
10. **Validação** pelo [quickstart](quickstart.md), no navegador, e a suíte inteira:
    `cd backend && make lint check test-pg`.

## Rastreabilidade prevista

| Requisito | Onde se prova |
|---|---|
| FR-9950, FR-9955, SC-3752 | `test_tela_de_instrucao.py`: rota própria; nenhum formulário, botão ou texto de juízo ou decisão em nenhum estado |
| FR-9951, FR-9952, SC-3751 | `test_tela_de_instrucao.py`: a matriz de atores do contrato, nas três rotas; gramática das portas |
| FR-9953, FR-9954, FR-9956, SC-3754 | `test_tela_de_instrucao.py`: o que cada ator vê; a fundamentação só a quem pode anexar documento |
| FR-9957 | `test_tela_de_instrucao.py`: decidido e inadmitido |
| FR-9958, FR-9959, SC-3753 | `test_tela_de_instrucao.py`: registro por abertura, a base, o escopo, nenhum conteúdo; o registro do ato |
| FR-9960 | `test_instrucao_na_peca.py`: o link a quem tem a base; nenhum formulário; os três estados intactos |
| FR-9961, FR-9962 | `test_minhas_atividades_papeis.py` |
| FR-9963 | `test_tela_de_instrucao.py` e o teste do seletor |
| SC-3750, SC-3755 | `test_centro_nos_cenarios.py` (C08) e o quickstart |
| FR-9964 | `test_minhas_atividades_papeis.py` (documento sem parecer mantém a linha; parecer anexado a tira) e o C08 (contra a publicação, sem linha) |
| FR-9965 | `test_tela_de_instrucao.py` (a ação na página do Edital, só a quem tem a base) |
| UX-1650 a UX-1652 | `test_tela_de_instrucao.py`: vocabulário, retorno, recusa na própria tela, trilha de navegação |

## Riscos

| Risco | Mitigação |
|---|---|
| O #643 ainda aberto quando a implementação começar | o R-007 vale nas duas versões |
| Um caso migrado de `test_instrucao_na_peca.py` some em vez de mudar de arquivo | conferir a lista de casos antes e depois; nenhum caso de formulário apagado sem o equivalente na tela nova |
| O teste de orçamento da peça muda de número | o número só pode cair; subir é regressão |
| Teste de substring quebra por frase partida no template | frases conferidas por teste ficam numa linha só, como a `036` já registrou no template da peça |

## Complexity Tracking

Sem violações a justificar.
