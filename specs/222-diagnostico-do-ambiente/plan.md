# Implementation Plan: Diagnóstico do ambiente — o núcleo de verificações

**Branch**: `claude/gps-environment-diagnostics-1eda42` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: [spec.md](spec.md), a [auditoria de 24/12/2026](../../doc/auditoria-prontidao-para-producao-2026-12-24.md)
e a [prova de conceito](../../doc/auditoria-prontidao-para-producao-2026-12-24/poc/sondas.py) anexa a ela.

## Summary

Uma app nova, `diagnostico`, que só lê as outras e que nenhum ato importa (D-001). Ela tem:

- um **catálogo** de vinte e seis verificações, em código, com criticidade, aplicabilidade e as
  capacidades que dependem de cada uma ([contracts/verificacoes.md](contracts/verificacoes.md));
- uma **consolidação** pura, que transforma situações no veredito do ambiente e na situação das oito
  capacidades, e que é o único lugar em que essa conta é feita (FR-12452);
- uma **execução** com trava, tempo-limite e registro, chamada por um comando, por uma rotina e,
  na feature seguinte, pela página;
- um **endereço de monitoramento** que lê o último registro (D-010).

Fora dela, quatro mudanças pequenas: os comandos de rotina passam a gravar o registro de execução
(D-002); o pedido de código passa a guardar o desfecho do envio (D-012); a limpeza vira um comando
(D-013); e os scripts e as unidades do manual passam a `implantacao/`, com conferência de sintaxe
(D-014).

A prova de conceito já rodou dezessete das vinte e seis verificações, em 774 ms. O que ela não
tinha é o que esta feature acrescenta: criticidade, capacidades, registro, evidências da
infraestrutura e o registro de execução das rotinas.

## Technical Context

**Language/Version**: Python 3.13, Django 5.2 (o monólito do repositório)

**Primary Dependencies**: as existentes. O correio usa a conexão do próprio Django; o diretório, a
`verificar_endpoint` da `186`; a fonte do sorteio, a `consultar_ultimo` da `116`; o espaço em disco,
`shutil` e `os.statvfs`. **Nenhuma dependência nova.**

**Storage**: PostgreSQL. Duas tabelas operacionais, fora do append-only (D-006), e um campo em
`DesafioDeAcesso`. As evidências da infraestrutura e a versão são arquivos, lidos e nunca gravados.

**Testing**: pytest contra PostgreSQL (`make test-pg`).

- A consolidação e as tolerâncias são funções puras: teste de unidade por tabela de casos.
- As verificações rodam contra um servidor de correio falso, local, como o da `073`; contra
  diretórios temporários; e contra o papel de runtime da suíte, para as duas camadas da proteção.
- O isolamento é provado por instantâneo: contagem e resumo das tabelas do certame antes e depois.
- Os scripts são conferidos por `bash -n` na suíte e por `shellcheck` no job de lint.

**Target Platform**: servidor Linux de produção, com as unidades do systemd de `implantacao/`.

**Project Type**: serviço web com comandos de operação.

**Performance Goals**: verificação contínua em até 5 s e completa em até 30 s, em 95% das execuções
(SC-6005).

**Constraints**:

- nenhuma gravação em tabela do certame (FR-12401);
- nenhuma mensagem enviada (FR-12402);
- nenhum segredo e nenhum dado pessoal em saída, registro ou log (FR-12403, FR-12404);
- tempo-limite de 5 s por verificação e de 30 s por execução (FR-12413);
- uma execução por vez (FR-12414).

**Scale/Scope**: 288 execuções contínuas por dia; 26 mil linhas em 90 dias (D-007). Vinte e seis
verificações, oito capacidades, quatro rotinas com registro, quatro evidências.

## Constitution Check

| Princípio | Como a feature cumpre |
|---|---|
| I. Linguagem ubíqua | Situação, evidência, veredito, capacidade e rotina têm definição única na spec, e os nomes do código são os da spec. Os códigos das verificações são em português |
| II. Publicação é ato imutável; nada é excluído | Nenhuma verificação toca dado normativo (FR-12401). O documento de teste não vira publicação (FR-12425). As duas tabelas novas são operacionais, e a exclusão por idade é declarada (FR-12454, D-006) |
| II. Proteção em duas camadas | A feature não acrescenta tabela append-only e passa a **conferir** as duas camadas em execução, e não só na implantação (FR-12419) |
| III. Segurança e proteção de dados | Sem segredo e sem dado pessoal (FR-12403, FR-12404), provado por valores-sentinela (SC-6003). O endereço de monitoramento responde só o veredito e é restrito no proxy (FR-12461, FR-12463) |
| III. Negar por padrão | A feature não cria rota de gestão nem permissão: a página e a permissão são da feature seguinte. O endereço novo é operacional, como o `/readiness` |
| III. Auditoria | A execução pedida por pessoa entra na trilha na feature seguinte, que é quem cria esse caminho. Aqui, a origem e o instante ficam no registro da execução (FR-12453) |
| IV. Regras explícitas no backend | Criticidade, aplicabilidade, tolerâncias e dependência das capacidades são código com teste por regra (D-003, D-018) |
| V. Simplicidade | Sem dependência nova, sem thread, sem fila, sem configuração por limiar (D-003, D-004). Um documento por execução em vez de uma tabela de resultados (D-007) |
| V. Rastreabilidade | Matriz requisito → tarefa no `tasks.md`; a `rastreabilidade.md` nasce na implementação, com o nome real dos testes |
| VI. Valor demonstrável | Cada história tem roteiro no quickstart. A primeira se demonstra sozinha, pelo comando |

**Sem violação.** Um ponto de atenção, e não de violação: a feature **apaga** registros, os de
execução com mais de 90 dias. É dado operacional, e a spec o declara; a revisão deve confirmar que
a leitura da Constituição é essa.

## Project Structure

### Documentation (this feature)

```text
specs/222-diagnostico-do-ambiente/
├── spec.md
├── plan.md
├── research.md                              # D-001 a D-020
├── data-model.md
├── quickstart.md                            # roteiros A a D
├── contracts/
│   ├── verificacoes.md                      # catálogo e capacidades
│   ├── saidas.md                            # comando e endereço de monitoramento
│   └── evidencias-da-infraestrutura.md      # formato e recusas
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── diagnostico/                             # app nova (D-001)
│   ├── apps.py
│   ├── models.py                            # ExecucaoDoDiagnostico, ExecucaoDeRotina
│   ├── migrations/0001_inicial.py
│   ├── domain/
│   │   ├── nomes.py                         # situações, níveis, criticidades, vereditos, origens
│   │   ├── consolidacao.py                  # veredito e capacidades (FR-12447 a FR-12452)
│   │   ├── tolerancias.py                   # rotinas, evidências, volumes, entrada (D-003)
│   │   └── evidencia.py                     # leitura e recusa do arquivo de evidência (D-008)
│   ├── catalogo.py                          # as 26 verificações e as 8 capacidades (D-018)
│   ├── sondas/
│   │   ├── ambiente.py                      # versao, modo-do-ambiente, data-e-hora
│   │   ├── banco.py                         # banco, estrutura, registros-imutaveis
│   │   ├── arquivos.py                      # arquivos-gravacao, volumes
│   │   ├── documentos.py                    # documentos-integridade, composicao-de-documentos
│   │   ├── correio.py                       # correio-configuracao, correio-conexao, fila-dos-avisos
│   │   ├── entrada.py                       # entrada-dos-candidatos
│   │   ├── diretorio.py                     # diretorio-institucional
│   │   ├── rotinas.py                       # as cinco rotinas e base-de-cep
│   │   ├── sorteio.py                       # fonte-do-sorteio (D-017)
│   │   └── infraestrutura.py                # as quatro evidências
│   ├── application/
│   │   ├── executar.py                      # trava, limites, registro (D-004, D-005)
│   │   ├── leitura.py                       # última contínua + última completa, validade (D-007)
│   │   └── saida.py                         # legível e estruturada (contracts/saidas.md)
│   ├── rotinas.py                           # registrar(): o único ponto que comandos importam (D-002)
│   ├── api.py                               # o endereço de monitoramento (D-010)
│   └── management/commands/diagnosticar_ambiente.py
├── avisos/management/commands/despachar_avisos.py                       # + registro de execução
├── integracao_ifes_ads/management/commands/enviar_eventos_ao_ifes_ads.py # + registro de execução
├── requerimentos/management/commands/carregar_ceps.py                   # + registro de execução
├── seguranca/management/commands/limpar_registros_expirados.py          # novo (D-013)
├── identidade/models.py                     # DesafioDeAcesso.envio (D-012)
├── identidade/migrations/                   # a migration do campo
├── identidade/application/mensagem.py       # enviar_codigo devolve o desfecho
├── identidade/application/desafio.py        # registrar_envio()
└── portal/views.py                          # os três pontos que pedem código gravam o desfecho

backend/config/urls.py                       # path("diagnostico", …)
backend/config/settings/base.py              # INSTALLED_APPS, DIAGNOSTICO_*, VERSAO_ARQUIVO
backend/.env.example

backend/tests/
├── unit/diagnostico/                        # consolidação, tolerâncias, evidência, catálogo × contrato
├── integration/diagnostico/                 # sondas, execução, isolamento, sentinelas, saídas, endereço
├── test_diagnostico_e_ponta.py              # guardião de dependência (D-001, D-002)
└── test_scripts_de_implantacao.py           # bash -n e unidade → script (D-014)

implantacao/                                 # novo, na raiz (D-014)
├── LEIAME.md
├── sbin/                                    # ps-construir, ps-manage, ps-migrar, ps-ativar, ps-backup,
│                                            # ps-verificar, ps-alerta, ps-conferir-documentos,
│                                            # ps-registrar-restauracao (novo)
└── systemd/                                 # processoseletivo.service e as unidades ps-*

doc/implantacao-em-producao-ubuntu.md        # §8.3, §10.4, §14.4, §17, §18.4, §21, Apêndice B
.github/workflows/backend.yml                # shellcheck no job de lint
AGENTS.md                                    # a armadilha nova: o registro de execução das rotinas
```

**Structure Decision**: a app tem a forma da `integracao_ifes_ads`, a vizinha mais parecida: ponta
que lê, com `domain/` puro, `application/` com a execução e um comando. As verificações ficam em
`sondas/`, uma por grupo, porque cada uma importa uma app diferente para ler, e misturá-las num
arquivo só faria um import quebrado derrubar todas. **Nenhuma app importa `diagnostico`**, com a
exceção de `diagnostico.rotinas`, que só `management/commands/` importa (D-002), e de
`config/urls.py`, que não é app.

## Fases

1. **Domínio.** Os nomes, a consolidação e as tolerâncias, com teste por tabela de casos. É a parte
   que o parecer mais mexeu, e a que não depende de nada.
2. **Fundação.** A app, os dois modelos, a migration, a execução com trava e limites, o catálogo
   conferido contra o contrato, e o guardião de dependência.
3. **História 1 — o comando.** As verificações de ambiente, de banco, de arquivos, de documentos,
   de correio e de diretório; as duas saídas; os códigos de saída; os testes de isolamento e de
   sentinela.
4. **História 2 — as rotinas.** O registro de execução nos três comandos, o comando de limpeza e as
   verificações das rotinas.
5. **História 3 — o correio vigiado.** O desfecho do envio do código, a verificação da entrada dos
   candidatos e o endereço de monitoramento.
6. **História 4 — as capacidades.** Já calculadas desde a fase 1; aqui entram na saída, com a
   declaração da FR-12451, e a verificação condicional do sorteio.
7. **História 5 — as evidências.** A leitura, as recusas e as quatro verificações.
8. **História 6 — os scripts.** `implantacao/`, a conferência de sintaxe, a gravação das
   evidências pelos scripts, a correção das duas unidades com defeito, e o manual.
9. **Fecho.** Quickstart A e B na suíte, `AGENTS.md`, `rastreabilidade.md` com o nome real dos
   testes, e a suíte inteira.

Os roteiros C e D do quickstart são validação humana, num servidor, e **não fecham com o merge**:
ficam registrados em `verificacao.md`, com data, como a `073` fez.

## Complexity Tracking

| Ponto | Por que é preciso | Alternativa mais simples, e por que não |
|---|---|---|
| Uma app nova | O isolamento da FR-12400 vira estrutura, com teste de dependência | Um módulo em `shared`: não é app, não tem modelos, e todo mundo o importa |
| Registros que se apagam | 26 mil linhas em 90 dias, de dado que o journal já guarda | Append-only: 105 mil linhas por ano por rotina de minuto, sem leitor |
| Scripts no repositório do GPS | O que não é versionado não é testado; a auditoria achou dois defeitos no texto | Deixar no manual: é o estado de hoje |

## Verificação

`cd backend && make lint check`, e `make test-pg DB_NAME=ps_222` rodando só
`tests/unit/diagnostico`, `tests/integration/diagnostico` e os dois guardiões durante a
implementação. A suíte inteira roda uma vez, no fim, ou fica com o CI. O teste de citações cobre os
identificadores novos.
