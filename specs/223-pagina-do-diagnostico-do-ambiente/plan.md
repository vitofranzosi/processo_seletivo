# Implementation Plan: Diagnóstico do ambiente — a página do Administrador institucional

**Branch**: `claude/busy-curie-e9a367` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: [spec.md](spec.md), o
[parecer de 24/12/2026](../../doc/decisao-diagnostico-do-ambiente-2026-12-24.md), a
[`222`](../222-diagnostico-do-ambiente/spec.md) e o
[protótipo revisto](../../doc/auditoria-prontidao-para-producao-2026-12-24/prototipo/diagnostico-do-ambiente.html).

**Este plano não foi executado.** A proposta é apresentada ao usuário antes de qualquer código, e
depende da `222`, que também espera aprovação.

## Summary

Uma página da gestão, na app `interface`, que lê a leitura consolidada da app `diagnostico` da
`222` e a mostra em palavras de quem decide: o veredito com o que pesa, as oito capacidades, o
detalhe por grupo, os cinco degraus da comunicação, as evidências da infraestrutura e um histórico
curto. Ela acrescenta três gestos de pessoa, cada um com trilha:

- **pedir a verificação completa**, a mesma do comando, com origem "pessoa" e intervalo mínimo;
- **enviar a mensagem de teste** à própria caixa institucional, com confirmação, limite e validade,
  e depois informar o recebimento;
- **baixar o relatório** em PDF/A.

O que há de novo no banco é uma tabela operacional, `MensagemDeTeste`, e uma permissão,
`ambiente:diagnosticar`, no papel Administrador institucional. Fora do código, a `FR-084` da `010`
é revisada para admitir a décima terceira situação de mensagem — e isso já está escrito, com esta
spec.

A regra continua num lugar só. A página não refaz veredito, não filtra criticidade e não decide
situação de verificação: escreve o que a consolidação devolve (D-003). A única situação que esta
feature calcula é a dos degraus três e quatro, que não são do catálogo (D-004).

## Technical Context

**Language/Version**: Python 3.13, Django 5.2 (o monólito do repositório)

**Primary Dependencies**: as existentes, e a app `diagnostico` da `222`. O envio usa a conexão de
correio do próprio Django; o relatório, `interface/diagramacao.py`; a trilha, `auditoria`.
**Nenhuma dependência nova.**

**Storage**: PostgreSQL. Uma tabela operacional, fora do append-only (D-016). Nenhum arquivo: o
relatório não é guardado (D-011).

**Testing**: pytest contra PostgreSQL (`make test-pg`).

- A situação dos degraus é função pura: teste de unidade por tabela de casos.
- A autorização é provada no caso de uso, sem tela, com a matriz de papéis, como nas páginas
  vizinhas.
- A mensagem de teste roda contra o servidor de correio falso que a `222` usa para a conexão.
- O "só lê" é provado por instantâneo: contagem de execuções, de mensagens, de eventos de trilha e
  das tabelas do certame, antes e depois de cem aberturas.
- A tela, a 375 px e a jornada inteira rodam no navegador, com o grupo `navegador`.
- O relatório tem teste de composição e entra no lote de PDF/A, que o validador confere no CI.

**Target Platform**: a gestão do GPS, no navegador, de 375 px para cima.

**Project Type**: serviço web com interface renderizada no servidor.

**Performance Goals**: a página abre com a leitura de duas execuções, uma mensagem e a consulta do
histórico; a verificação pedida responde em até 35 segundos em 95% dos casos (SC-6108).

**Constraints**:

- abrir a página não executa, não envia e não grava (FR-12506);
- nenhuma conta refeita fora da `222` (FR-12507);
- a mensagem só vai a quem pediu (FR-12537), no máximo três por hora (FR-12540);
- nenhum segredo e nenhum dado de candidato em saída alguma (FR-12563);
- estilo só em arquivo, e nenhum script (UX-3811, D-009);
- a 375 px, sem rolagem horizontal da página (UX-3810).

**Scale/Scope**: uma ou duas pessoas com o papel. Uma página, uma confirmação, cinco rotas, um
relatório, quatro operações novas na trilha.

## Constitution Check

| Princípio | Como a feature cumpre |
|---|---|
| I. Linguagem ubíqua | As palavras são as da `222`, sem sinônimo. As seis situações, os quatro vereditos e as oito capacidades aparecem com o mesmo nome na tela, no relatório e no comando (SC-6102) |
| II. Publicação é ato imutável; nada é excluído | Nenhuma operação toca dado normativo (FR-12562). O relatório diz que não é ato do certame. A tabela nova é operacional, e a exclusão por idade é declarada (FR-12560, D-016) |
| II. Proteção em duas camadas | Nenhuma tabela append-only nova. Os eventos vão para a trilha, que já tem as duas camadas |
| III. Negar por padrão | Permissão distinta, conferida com o escopo no caso de uso, e a demonstração recusada antes de qualquer leitura (FR-12500 a FR-12505). A ampliação do papel pede autorização expressa (FR-12501) |
| III. Segurança e proteção de dados | Segredo só como presença; endereço só como servidor e porta; a mensagem não leva link nem dado de ninguém; o registro não guarda o endereço de destino (FR-12508, FR-12543, FR-12550, FR-12563) |
| III. Auditoria | Todo gesto com efeito grava evento, com autor: verificação pedida, mensagem, recebimento e relatório (FR-12529, FR-12545, FR-12548, FR-12555) |
| IV. Regras explícitas no backend | A recusa é do caso de uso, e a tela é a segunda barreira. O limite e o intervalo são contados no banco, sob trava (D-008). A situação dos degraus é função pura, com teste por caso |
| V. Simplicidade | Sem fila, sem script, sem dependência, sem variável de ambiente. A verificação roda dentro do pedido (D-009) |
| V. Rastreabilidade | Matriz requisito → tarefa no `tasks.md`; a `rastreabilidade.md` nasce na implementação, com o nome real dos testes |
| VI. Valor demonstrável | Cada história tem passo no roteiro B do quickstart, e o roteiro C é a validação com quem exerce o papel |

**Sem violação.** Dois pontos de atenção:

- **A `FR-084` da `010` foi revisada**, e não contornada. A revisão está escrita e datada, com a
  redação anterior preservada, e o guardião das situações muda no commit do código que envia
  (D-017).
- **A app `diagnostico` passa a ter um módulo que envia mensagem.** A `222` proíbe que uma
  *verificação* envie. O módulo é separado, e um teste recusa que o catálogo, as sondas e a
  execução o importem (D-005).

## Project Structure

### Documentation (this feature)

```text
specs/223-pagina-do-diagnostico-do-ambiente/
├── spec.md
├── plan.md
├── research.md                      # D-001 a D-019
├── data-model.md
├── quickstart.md                    # roteiros A a D
├── contracts/
│   ├── tela.md                      # rotas, recusas e a página, bloco a bloco
│   ├── mensagem-de-teste.md         # confirmação, envio, texto, desfecho, recebimento
│   └── relatorio.md                 # geração, conteúdo e o que nunca entra
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── seguranca/
│   ├── acessos.py                                   # + "ambiente:diagnosticar" no papel (D-002)
│   └── management/commands/limpar_registros_expirados.py   # + a parte das mensagens (D-016)
├── diagnostico/                                     # a app da 222
│   ├── models.py                                    # + MensagemDeTeste
│   ├── migrations/                                  # + a migration da tabela
│   ├── domain/
│   │   ├── consolidacao.py                          # + o que pesa, se a 222 não o devolver (D-003)
│   │   ├── degraus.py                               # a situação dos degraus três e quatro, pura
│   │   └── limites.py                               # intervalo, limite, validade e tempo-limite
│   └── application/
│       ├── acesso.py                                # exigir_permissao: permissão e escopo (D-002)
│       ├── pagina.py                                # ler(ator): leitura, degraus e histórico
│       ├── verificacao_pedida.py                    # pedir(ator): intervalo, execução, trilha
│       ├── mensagem_de_teste.py                     # o único módulo que envia (D-005, D-006)
│       ├── historico.py                             # as três fontes, em vinte linhas (D-012)
│       └── relatorio.py                             # emitir(ator, compor): emissão, resumo, trilha
├── interface/
│   ├── diagnostico_do_ambiente.py                   # as cinco rotas (contracts/tela.md)
│   ├── diagnostico_do_ambiente_pdf.py               # a composição (D-010)
│   ├── navegacao.py                                 # + o item, depois de "Assistente do Edital"
│   ├── urls.py
│   ├── templates/interface/
│   │   ├── diagnostico_do_ambiente.html
│   │   └── diagnostico_do_ambiente_mensagem.html
│   └── static/interface/telas/diagnostico_do_ambiente.css   # (D-014)
└── novidades/novidades.toml                         # a nota, para quem tem a permissão (D-018)

backend/tests/
├── authorization/test_diagnosticar_ambiente.py      # a matriz de papéis, sem tela
├── unit/diagnostico/test_degraus.py
├── unit/diagnostico/test_o_que_pesa.py
├── unit/interface/test_diagramacao_do_diagnostico.py
├── integration/diagnostico/
│   ├── test_pagina_so_le.py
│   ├── test_verificacao_pedida.py
│   ├── test_mensagem_de_teste.py
│   ├── test_historico.py
│   ├── test_relatorio_do_diagnostico.py
│   └── test_sentinelas_da_pagina.py
├── interface/test_diagnostico_do_ambiente.py        # a tela, bloco a bloco, e as recusas
├── navegador/test_jornada_do_diagnostico.py         # a jornada, a 1440 px e a 375 px
├── pdfa/exemplares.py                               # + o exemplar do relatório
├── test_situacoes_de_mensagem.py                    # + a décima terceira (D-017)
└── test_diagnostico_e_ponta.py                      # + os módulos da página na lista (D-001)

specs/010-area-do-candidato/spec.md                  # a FR-084 revisada — feito com esta spec
doc/implantacao-em-producao-ubuntu.md                # a pós-implantação passa pela página
AGENTS.md                                            # as armadilhas novas
README.md                                            # a linha da spec — feito com esta spec
```

**Structure Decision**: a tela fica em `interface`, e a regra em `diagnostico/application/`, como
"Assistente do Edital" fica em `interface` e a regra em `duvidas/application/` (D-001). A direção
da dependência é uma só: `interface` importa `diagnostico`, e `diagnostico` não importa
`interface`. Por isso o caso de uso do relatório recebe a função que compõe, em vez de chamá-la: a
emissão, o resumo e a trilha são dele, e o desenho é da interface.

## Fases

1. **Encaixe na `222`.** O que pesa no veredito e em cada capacidade, devolvido pela consolidação;
   a origem "pessoa" e o autor na execução; os módulos da página na lista do guardião de
   dependência. É pequeno, e é o que impede a página de refazer conta.
2. **Fundação.** A permissão, o caso de uso de acesso, a recusa da demonstração, o item da barra, a
   rota vazia e a matriz de autorização. A história 2 fecha aqui.
3. **História 1 — a leitura.** A página inteira, sem gesto: veredito, identificação, capacidades,
   detalhe por grupo, degraus um, dois e cinco, infraestrutura, o que não verifica. O teste do "só
   lê" e o dos valores-sentinela.
4. **História 3 — verificar tudo agora.** O intervalo, a execução com autor, a trilha e as três
   recusas.
5. **História 4 — a mensagem de teste.** A tabela, os degraus três e quatro, a confirmação, o
   envio, o limite, o recebimento, e o guardião da `FR-084`.
6. **História 5 — o relatório.** A composição, a emissão, a trilha e o exemplar do lote.
7. **História 6 — o histórico.**
8. **Fecho.** A limpeza das mensagens antigas, a jornada no navegador, a nota das Novidades, o
   manual de implantação, o `AGENTS.md`, a `rastreabilidade.md` e a suíte inteira.

O roteiro C do quickstart é validação humana, num servidor de homologação, e **não fecha com o
merge**: fica registrado em `verificacao.md`, com data.

## Complexity Tracking

| Ponto | Por que é preciso | Alternativa mais simples, e por que não |
|---|---|---|
| Uma tabela para a mensagem de teste | O limite é contado no banco, a validade e o recebimento são estado, e o histórico os lê | Só eventos na trilha: a trilha não é consultada por regra de negócio, e não se atualiza |
| A situação dos degraus três e quatro calculada aqui | Não são verificações do catálogo (D-004) | Entrar no catálogo da `222`: é a alternativa (b) da `Q-PAG-1`, que é do usuário |
| O caso de uso do relatório recebe a função que compõe | Mantém uma direção só de dependência | `diagnostico` importar `interface`: fecharia um ciclo entre a regra e a tela |
| O guardião de dependência da `222` ganha entradas | A página é ponta de entrada, como o comando | Deixar a lista aberta a `interface`: qualquer tela passaria a poder ler o diagnóstico |

## Riscos

| Risco | O que acontece | Como se reduz |
|---|---|---|
| A `222` muda antes de ser implementada | os nomes do veredito e das situações, ou o catálogo, mudam | esta feature não repete nenhum deles: lê. O que cita é por nome de coisa, e a tabela de casos é a da `222` |
| A resposta da `Q-PAG-1` é (b) | os degraus três e quatro passam ao catálogo | D-004 diz o que muda: a tabela dos degraus vai ao contrato da `222`, e um requisito cai |
| A mensagem institucional cai no lixo eletrônico | o quarto degrau fica em atenção em toda instalação | é achado legítimo, para o setor de correio; o roteiro C o registra |
| O pedido de 30 segundos encontra um proxy com limite menor | a página dá erro, e a execução termina sozinha | o manual já fixa 130 s no proxy; o roteiro C mede; a execução fica registrada e aparece ao recarregar |
| A contagem do lote de PDF/A conflita no merge | o texto que diz "dezesseis" fica errado | D-010: o número se acerta no merge, e não na spec |
| A página vira o único lugar onde se olha | a falsa sensação de segurança que a auditoria temia | a seção "o que esta página não verifica", a declaração das capacidades e o alerta, que continua sendo do monitor externo |

## Verificação

`cd backend && make lint check`, e `make test-pg DB_NAME=ps_223` rodando só os diretórios do
quickstart A durante a implementação. A suíte inteira roda uma vez, no fim, ou fica com o CI. O
teste de citações cobre os identificadores novos, e o do `README.md`, a linha da spec.
