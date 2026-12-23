# Tasks: Envio dos eventos de conversão ao ifes-ads

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/ifes-ads-eventos.md](contracts/ifes-ads-eventos.md)

**Formato**: `[ID] [P?] [US?] descrição`. `[P]` pode correr em paralelo; `[USn]` é a história que a tarefa
serve. Os caminhos partem de `backend/`, e `app/` é `processo_seletivo/integracao_ifes_ads/`.

## Fase 1 — Domínio e banco

- [x] T001 `app/apps.py`, `app/__init__.py` e `INSTALLED_APPS` em `config/settings/base.py`, com o comentário
  da ponta da leitura (D-013).
- [x] T002 `app/domain/nomes.py`: tipos de evento, tipos de origem, resultados, classes (entregue, temporária,
  definitiva), os que alertam e o motivo do sinal de alerta (D-007, D-010).
- [x] T003 `app/models.py`: as seis tabelas append-only, com as restrições do data-model, `_AppendOnly` no ORM.
- [x] T004 `app/migrations/0001_initial.py`: as tabelas e o gatilho `rejeitar_mutacao_da_integracao_ifes_ads()`
  nas seis (FR-11419).
- [x] T005 `seguranca/papeis.py`: as seis em `TABELAS_APPEND_ONLY` (91 → 97);
  `tests/seguranca/test_homologacao_preservada.py` acompanha a contagem e a fatia final.
- [x] T006 [P] `app/domain/identidade.py`: `NAMESPACE_CONVERSOES` e `id_evento` (FR-11412, D-005).
- [x] T007 [P] `app/domain/desfecho.py`: espécie → `resultado`/`motivo` do contrato, indeferimento e
  reclassificação como `outros` (FR-11411).
- [x] T008 [P] `app/domain/estado.py`: estado derivado, escada de intervalos, prazo contado da primeira
  tentativa ou da última liberação, expiração (FR-11416, D-006).
- [x] T009 [P] `app/domain/emails.py`: a lista de e-mails — principal primeiro, depois o da inscrição e os
  demais confirmados; minúsculas, sem repetição, até dez (FR-11409).

## Fase 2 — Descoberta e conteúdo (US1, US3, US4)

- [x] T010 [US1][US3][US4] `app/application/descoberta.py`: as seis antijunções de D-003, só `SELECT` nas
  origens e respeitando o marco (FR-11401, FR-11404 a FR-11407). Versão rematerializada por uma retificação
  posterior (mesmo `valid_from`, `materialized_at` maior) não gera evento: o retrato enviado é o vigente. O ato
  de encerramento ou cancelamento de Edital nunca publicado não gera evento.
- [x] T011 [US1][US3][US4] `app/application/conteudo.py`: o corpo de cada tipo pelo contrato, montado na hora
  e sem gravar (FR-11408 a FR-11410, FR-11413, D-004). Falta de dado publicado vira `ConteudoNaoMontado`.

## Fase 3 — Cliente e execução (US1, US2, US5)

- [x] T020 [US2] `app/infrastructure/cliente.py`: corpo canônico, assinatura `v1=` HMAC-SHA256, `urllib`
  com tempo limite e classificação de cada resposta da tabela do contrato (FR-11414, FR-11415, D-008).
- [x] T021 [US2] `app/application/configuracao.py`: lê a chave, o endereço, o marco e o segredo do arquivo a
  cada execução; recusa nomeando o item ausente, sem mostrar o valor (FR-11421, FR-11422).
- [x] T022 [US2][US5] `app/application/envio.py`: trava global, órfãs como `interrompida`, descoberta,
  seleção na ordem dos atos até o teto, tentativa confirmada antes da chamada, resultado depois, expiração e
  alertas (FR-11402, FR-11403, FR-11417, FR-11418, FR-11423, D-009, D-010).
- [x] T023 [US2] `app/management/commands/enviar_eventos_ao_ifes_ads.py`: código de saída só nos casos da
  FR-11423.
- [x] T024 [US2] `app/application/consultas.py`: o retorno do destino abre a espera e a sonda o percebe
  sem ato novo, com índice em `registrado_em` (SC-5202, D-014, achado na implementação).

## Fase 4 — Operação (US5)

- [x] T030 [US5] `app/application/situacao.py` e `situacao_dos_eventos_ao_ifes_ads`: totais por tipo e
  classe, pendente mais antigo, últimas falhas definitivas, sem dado pessoal (FR-11424).
- [x] T031 [US5] `app/application/liberacao.py` e `liberar_eventos_ao_ifes_ads`: por tipo ou por
  `id_evento`, com motivo e autor obrigatórios, append-only (FR-11425).
- [x] T032 `config/settings/base.py` e `production.py`: as variáveis de D-011, desligada por padrão; ligada em
  produção, exige `https://`, arquivo regular não vazio e marco com fuso (FR-11421, FR-11422).

## Fase 5 — Testes

- [x] T040 [P] `tests/unit/integracao_ifes_ads/`: identidade, desfecho, estado, e-mails, assinatura.
- [x] T041 `tests/integration/integracao_ifes_ads/servidor.py`: o servidor HTTP local falso do contrato, que
  confere a assinatura e responde o que o caso pedir.
- [x] T042 [US1][US3][US4] descoberta e conteúdo com atos reais: publicação, retificação, encerramento,
  inscrição, cancelamento, convocação, desfecho; o marco; a versão rematerializada.
- [x] T043 [US2] a execução contra o servidor falso: cada linha da tabela de respostas, tempo esgotado, sem
  conexão, órfã, teto, ordem, expiração, chave desligada, configuração incompleta.
- [x] T044 [US2] concorrência: duas execuções, uma sai pela trava (transacional, PostgreSQL).
- [x] T045 [US2] isolamento: os atos cobertos com o destino fora do ar não fazem chamada nenhuma (SC-5200).
- [x] T045a [US2] o retorno do destino e a sonda: a entrega de um evento abre a espera dos outros; sem
  registro há 15 minutos, o mais antigo é tentado antes do degrau (SC-5202, D-014).
- [x] T046 [US5] situação, liberação e alertas, inclusive o de pendência antiga uma vez por dia.
- [x] T047 valores-sentinela de CPF e e-mail ausentes das tabelas e dos logs em todos os resultados (SC-5203).
- [x] T048 `tests/test_integracao_ifes_ads_e_ponta.py`: nenhuma app importa a integração (D-013).
- [x] T049 `tests/test_configuracao_producao.py`: desligada por padrão e as exigências quando ligada.

## Fase 6 — Implantação e documentação

- [x] T050 `doc/implantacao-em-producao-ubuntu.md`: variáveis, timer `ps-ifes-ads`, troca do segredo, NTP;
  total de tabelas append-only 91 → 97.
- [x] T051 `AGENTS.md`: a contagem `M` (97 com a `210`) e a armadilha da integração (desligada por padrão,
  marco anterior à primeira publicação, segredo lido a cada execução).
- [x] T052 [rastreabilidade.md](rastreabilidade.md): FR e SC → teste.
- [ ] T053 homologação de ponta a ponta com a H17 no CEF-GPS (SC-5204), registrada em `verificacao.md`.
  **Depende da H17 entregue**; fica fora deste PR.
