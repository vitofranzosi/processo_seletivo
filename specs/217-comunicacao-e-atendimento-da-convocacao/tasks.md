# Tasks: Comunicação e atendimento da convocação

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/](contracts/telas.md), [cenarios-de-aceite.md](cenarios-de-aceite.md)

**Formato**: `[ID] [P?] [US?] descrição`. Caminhos a partir de `backend/`; `ps/` é `processo_seletivo/`. Testes vêm antes do código de
cada fase (Princípio V).

> **Implementada em 23/12/2026, à espera do merge.** Os nomes finais dos testes estão na [rastreabilidade](rastreabilidade.md), e os
> desvios do desenho, na [verificação](verificacao.md). Continuam abertas a T071 e a T085, que são de gente, e a T084, dos guias.

## Fase 0 — Aprovação e base

- [x] T001 Aprovada pelo usuário em 23/12/2026. As três *Perguntas abertas* continuam sem resposta.
- [x] T002 Com a `214` A2, B e C na `main`: reler `ps/convocacao/domain/o_que_fazer.py`, `ps/portal/atendimento.py` e a orientação como
  ficaram, e ajustar plano e contratos.
- [x] T003 Levar as [emendas](contracts/emendas.md) às specs de origem, com a redação anterior preservada.

## Fase 1 — O conteúdo (base) — PR 1

- [x] T010 `tests/fixtures/`: os construtores de Edital declaram lugar e atendimento; um modo *em silêncio* publica o acervo sem eles
  (`publicacao.py`, `legado.py`, `snapshot.py`). A suíte da convocação continua verde antes de qualquer regra. A verificação dos
  modelos lançados (`tests/integration/editais/test_modelos_de_referencia.py`) passa a declarar as respostas do derivado, como já
  declara a extração: a versão lançada não as tem e não se edita.
- [x] T016 `ps/treinamento/construcao.py` e `ps/processos/management/commands/seed_demo.py`: declarar as respostas nos Editais que já
  existem ali. Sem isto, a demonstração e os cenários param de publicar no PR 1 (FR-12082, em parte).
- [x] T011 [P] `tests/contract/test_elevacao_degrau_32.py`, `test_forma_publicada.py`, `test_mutabilidade.py`: os campos, a elevação
  para `null`, a classificação (FR-12000, FR-12023, FR-12024).
- [x] T012 `ps/shared/canonical.py`, `ps/publicacoes/domain/elevacao.py`, `ps/editais/domain/mutabilidade.py`,
  `ps/publicacoes/application/publish_edital.py`: o degrau 32 (D-010).
- [x] T013 `ps/processos/models.py`, `ps/editais/models/perfis.py`, migrations, `ps/editais/application/{draft,reaproveitamento}.py`,
  `ps/editais/api/serializers.py`: gravar, reabrir, duplicar e reaproveitar as respostas e o apontamento do Evento (FR-12002,
  FR-12004, FR-12006). Atualizar a contagem de migrations por app.
- [x] T014 [P] `tests/unit/convocacao/test_atendimento.py`: a tabela inteira da forma efetiva, com origem de cada campo, prazo do
  Evento e outro prazo, regularização, acervo e correção (FR-12033, FR-12035, FR-12037, FR-12070).
- [x] T015 `ps/convocacao/domain/forma_de_atender.py` (D-006).

## Fase 2 — Declarar e impedir (US3, US4) — PR 1

- [x] T020 [P] [US4] `tests/unit/editais/test_atendimento_da_convocacao.py`: cada achado do [contrato](contracts/conteudo.md), no caso
  certo e só nele; Perfil que não corta; Modalidade; publicação e Retificação (FR-12010 a FR-12017, CA-1).
- [x] T021 [US4] `ps/editais/domain/validation.py`: os oito achados.
- [x] T022 [P] [US8] `tests/integration/publicacoes/test_documento_do_atendimento.py`: cada frase; Perfis que variam; **o acervo byte a
  byte igual** (FR-12020 a FR-12022, CA-2, SC-5804).
- [x] T023 [US1] `ps/publicacoes/domain/vocabulario_da_regra.py`, `ps/publicacoes/infrastructure/{pdf,apresentacao}.py`: as frases e a
  dos documentos (D-011). Exemplar novo em `tests/pdfa/exemplares.py`.
- [x] T024 [US3] `ps/interface/forms.py`, `compor_perfis.html`, `_perfil.html`: as perguntas, a consequência junto da opção, os campos
  dependentes sem script e a frase *A pessoa convocada lerá* (FR-12003, FR-12008, UX-3600, UX-3601, UX-3605).
- [x] T025 [US3] `ps/editais/domain/aplicacao.py`, `ps/publicacoes/domain/aplicacao.py`, `ps/interface/{aplicacao,origens}.py`: aplicar a
  todos, com a conferência do alcance (FR-12007, SC-5803).
- [x] T026 [US3] `ps/interface/{revisao,mapa_do_certame}.py`: as respostas e a prévia ao lado do texto das seções (FR-12008).
- [x] T027 [US8] `ps/interface/{retificacao,aplicacao_na_retificacao}.py`, `ps/publicacoes/domain/alteracoes.py`: retificar as três
  respostas e o Evento (FR-12023).
- [x] T028 [P] `ps/duvidas/domain/{cobertura,fontes,respostas}.py`: respostas e cobertura do esquema 32 (FR-12025).
- [x] T029 [P] Teste de que nenhum caminho deduz resposta do texto: seção que diz *comparecer* e nenhuma declaração dá *não declarado*
  em composição, importação, portal e dúvidas (FR-12001, FR-12003).

## Fase 3 — Convocar (US5) — PR 1

- [x] T030 [P] [US5] `tests/integration/convocacao/test_atendimento_no_ato.py`: herança, recusas do [contrato](contracts/comandos.md),
  suplente com outro prazo, regularização, acervo, correção e versão mudada (FR-12030 a FR-12037, CA-10).
- [x] T031 [US5] `ps/convocacao/models.py` e migration (`DO_EDITAL`); `ps/convocacao/application/{convocar,fluxo}.py`: herdar, recusar,
  assinar (FR-12030 a FR-12037).
- [x] T032 [US5] `ps/convocacao/application/{lugar,publicar}.py`: o Edital responde primeiro; a declaração escrita pelo sistema
  (FR-12039, D-012).
- [x] T033 [US5] `convocacao_conferir.html`, o parcial da orientação, a correção e a página de publicação: o que vem do Edital, sem
  campo; origem por palavra (FR-12030, FR-12032, FR-12040, UX-3602, SC-5802, SC-5809).
- [x] T034 [US8] `ps/interface/conducao_da_convocacao.py`: o aviso de chamadas que mostram o dado anterior a uma Retificação
  (FR-12038, CA-9).

## Fase 4 — Atender (US1, US2) — PR 1

- [x] T040 [P] [US1] `tests/unit/convocacao/test_resposta.py`, `tests/integration/convocacao/test_desfecho_por_forma.py`: lote, um a um,
  aceite e regularização em cada forma, com e sem Requerimento (FR-12053 a FR-12056, CA-4, CA-5).
- [x] T041 [P] [US1] `tests/integration/convocacao/test_leitores_da_lista.py`: o mesmo Edital presencial em todos os leitores da lista;
  nenhum diz *falta enviar*; o aproveitado se confere como hoje (FR-12057, FR-12058, CA-11, CA-14).
- [x] T042 [US1] `ps/convocacao/application/documentos.py`: a lista gravada igual; `apresentar` e `conferir` recusam o que não se envia
  (FR-12050, FR-12051, CA-3).
- [x] T043 [US1] `ps/convocacao/domain/{resposta,desfechos_cabiveis}.py`, `ps/convocacao/application/{resposta,desfechar}.py`: a D-008
  (FR-12053 a FR-12055, SC-5805).
- [x] T044 [US1] `ps/portal/obrigacoes.py`: só o que se envia é tarefa; a lista do que levar, com condicionais e aproveitados
  (FR-12052).
- [x] T045 [US1] `ps/convocacao/domain/o_que_fazer.py`, `ps/portal/{atendimento,situacao,views}.py` e templates: título, campos, lista e
  passos por forma; o aviso do horário e o passo antes do início (FR-12005, FR-12070, FR-12071, FR-12075).
- [x] T046 [US2] *Nada a fazer* em todos os lugares: página, acompanhamento, lista, e-mail e relação (FR-12072, FR-12073, CA-12).
- [x] T047 [US1] `ps/avisos/` (o texto da `214`), `ps/avisos/application/pendencias.py`, `ps/formalizacao/application/conjunto.py`,
  `ps/interface/andamento.py`, `_situacao_dos_documentos.html`: a forma certa em cada um (FR-12057).
- [x] T048 [US1] `ps/convocacao/domain/publicacao.py` e o PDF da relação: *Como atender* congelado (FR-12074).
- [x] T049 [US1] `tests/navegador/test_jornada_do_atendimento_217.py`: P-01 a P-18, menos P-08 e P-09, a 320, 375, 768 e 1280 px, sem
  script e por teclado; o texto igual na página, no e-mail e na relação (SC-5800, SC-5808, UX-3605, UX-3606).
- [x] T050 Consultas com 3 e com 100 convocados (SC-5811). E2E-2 a E2E-7.

**Ponto de verificação**: o PR 1 fecha a contradição. A suíte inteira, e o acervo sem mudança.

## Fase 5 — O recebimento (US6) — PR 2

- [x] T060 [P] [US6] `tests/integration/convocacao/test_recebimento.py`: tudo, parcial, condicional dispensado, correção, depois do
  prazo, recusas, trilha, duplo clique e concorrência com o desfecho; as quatro combinações da restrição direto no banco (FR-12060,
  FR-12062 a FR-12064, CA-6, CA-8).
- [x] T061 [US6] `ps/convocacao/models.py` e migration; `ps/convocacao/domain/documentos.py`: a marca, as restrições e o estado do item.
- [x] T062 [US6] `ps/convocacao/application/recebimento.py`, rota e view; `tests/authorization/`: quem confere pode, e só ele; o
  inventário de negativas (FR-12060, FR-12091).
- [x] T063 [US6] O cartão e o formulário na gestão: tudo marcado, condicionais à parte (UX-3603, SC-5810).
- [x] T064 [US6] O portal: recebido, com pendência e passos; P-08 e P-09; o motivo fora do e-mail, da relação e da trilha (FR-12065,
  FR-12067, UX-3604, CA-13).
- [x] T065 [US6] `ps/convocacao/domain/resposta.py`: o registro é resposta (FR-12066). Teste de que nada cobra o registro (FR-12061,
  CA-7).
- [x] T066 [US6] E2E-1.

## Fase 6 — Os modelos (US7) — PR 3

- [x] T070 [US7] Gerar as seis versões por `scripts/gerar_modelo_de_referencia.py` num banco descartável, com o
  [mapa](contracts/modelos.md), e a prévia do antes e depois para a revisão.
- [x] T071 [US7] **De uma pessoa**: a revisão de domínio de cada versão, registrada em
  `doc/revisao-de-dominio-dos-modelos-de-referencia/` (FR-12081). Bloqueia a T072.
  *(26/12/2026, `225`: os PRs foram mergeados, que era a aprovação que a T072 dizia esperar.)*
- [x] T072 [US7] `ps/editais/referencia/catalogo.py` e os arquivos: registrar as versões como atuais (FR-12080).
  Entram como proposta: a aprovação da T071 é o merge deste PR, como no modelo do bolsista na `209`.
- [x] T073 [US7] Teste que deriva os seis, publica, convoca e compara a página com o mapa; a versão anterior intacta (SC-5806,
  SC-5807).
- [x] T074 [P] [US7] `ps/treinamento/construcao.py`: um cenário novo de entrega pessoal e um de *nada a fazer* (FR-12082).

## Fase 7 — Fechamento, em cada PR

- [x] T080 `make lint check test-pg DB_NAME=…`.
- [x] T081 O [quickstart](quickstart.md) no navegador, com capturas em `verificacao.md`, ao lado dos protótipos.
- [x] T082 `rastreabilidade.md` com os testes reais; o diff sem papel, permissão nem chave novos, e nada gravado alterado (FR-12090 a
  FR-12092).
- [x] T083 `AGENTS.md`: o degrau, o modo *em silêncio* das fixtures e as armadilhas.
- [ ] T084 Depois do merge: os guias, o *Como preencher*, a Visão do Sistema e a nota das Novidades.
- [ ] T085 **Do usuário**: o teste com cinco pessoas (SC-5801).

## Dependências

```text
T001 → T002 → T010 → T011 → T012 → T013 → T016 → T015 (T014 antes)
T015 → Fase 2 → Fase 3 → Fase 4 → PR 1 → Fase 5 → PR 2
                                  PR 1 → Fase 6 → PR 3 (T071 é de gente)
T021 depende de T010 e T016 · T023 de T012 · T031 de T015 · T043 de T015 · T045 de T044
```

**Em paralelo:** T011 com T014; T020 com T022; T028 com T026; T040 com T041; Fase 5 com T070.

## Estratégia

O menor valor entregável é o PR 1 inteiro. Se a revisão dos modelos demorar, ela não segura nada: quem elabora responde as
perguntas à mão.
