# Tasks: Renúncia à vaga pela área do candidato

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md) e
[contracts/](contracts/)

**Tests**: pedidos pela Constituição (princípio V). O teste de cada regra se escreve antes da regra.

Caminhos de código sob `backend/processo_seletivo/`, e de teste sob `backend/tests/`. `[P]` = pode andar em paralelo, em arquivo
próprio. Antes de criar um teste, conferir se o arquivo já existe.

**Aprovada pelo usuário em 22/12/2026**, para os quatro PRs em sequência.

---

## Fase 0: Preparação

- [x] T001 Atualizar a branch com a `main`, conferir numeração de migrations, a contagem de tabelas protegidas e se a `156`, a 206 ou a
  207 mexeram nos mesmos arquivos
- [x] T052 A chave `RENUNCIA_A_VAGA` em `config/settings/{base,production}.py`, a recusa de subir sem `RENUNCIA_A_VAGA_VALIDACAO`, e os
  testes: configuração de produção, desistência com a chave desligada e gestos ausentes (FR-11280, FR-11281, FR-11282, FR-11283,
  SC-5010)

---

## PR 1 — O alcance entre as listas (US1)

- [x] T002 [US1] Coluna `alcance`, `CHECK`, índice e migration em `ocupacao/models.py` e `ocupacao/domain/nomes.py`; linhas antigas
  `RECORTE` (FR-11200, FR-11207)
- [x] T003 [P] [US1] Testes da conta em `unit/ocupacao/`: exclusão em todas as listas; quem desistiu da ampla não volta à
  reservada; convocação nas duas listas; exclusão antiga na reservada; empate, eliminação na Etapa e duas reservas; e o ensaio
  sorteado da D-003, com semente fixa: ninguém além da pessoa muda (FR-11201, FR-11202, SC-5008)
- [x] T004 [US1] `efeitos_do_recorte` devolve também os efeitos `PERFIL` do Perfil, em `ocupacao/application/efeitos.py`, e
  `ocupantes_da_ampla` os ignora, em `ocupacao/application/selectors.py`; teste da emissão, da destinação e do esgotamento da
  reserva na vaga não preenchida (FR-11201, D-004)
- [x] T005 [US1] Porta do efeito em `_registros_posteriores` pelo recorte ou pelo alcance, sem consulta a mais; testes em
  `integration/ocupacao/test_obsolescencia.py`, com o número de consultas e com apuração anterior à feature (FR-11208)
- [x] T006 [US1] `DESISTENCIA_EXPRESSA` grava `PERFIL`; as outras espécies seguem `RECORTE`: `convocacao/domain/nomes.py` e
  `convocacao/application/desfechar.py` (FR-11200, FR-11206)
- [x] T007 [US1] Quem tem efeito `PERFIL` conta como encerrado no contexto do recorte, em `convocacao/application/selectors.py`:
  fila, regularizáveis e próxima pessoa (FR-11201)
- [x] T008 [US1] O registro encerra todas as convocações da inscrição no Perfil, uma a uma, na mesma transação (FR-11203); nenhuma outra
  inscrição muda (FR-11204)
- [x] T009 [US1] Apurações das listas alcançadas no mesmo ato, nos dois sentidos, sem mover vaga (FR-11208)
- [x] T010 [US1] Recusa `desistencia_no_perfil` em todos os caminhos de convocar: individual, lotes, regularização, sequência e chamada
  externa da `184`, inclusive na escolha de pessoa em `interface/views_da_sequencia.py` (FR-11205); aviso da desistência anterior à regra (FR-11207)
- [x] T011 [US1] Prévia do alcance no formulário do desfecho, em `interface/views.py` e `interface/templates/interface/convocacao.html`,
  com a ciência do aceite em outra lista (FR-11209)
- [x] T012 [US1] `convocacao/management/commands/inventariar_desistencias.py`, só de leitura, e o teste dele (FR-11207)
- [x] T013 [US1] Rever `test_a_desistencia_na_ampla_reapura_a_reservada_no_mesmo_ato`, com o porquê; casos novos em
  `integration/convocacao/test_alcance_da_desistencia.py` para os sete cenários da US1, SC-5000, SC-5001 e SC-5008
- [x] T014 [US1] Emendas na `016` (FR-263) e na `019` (FR-275 e FR-279), com a redação anterior preservada, e a ajuda no formulário e na conferência.
  A nota das Novidades sai depois dos merges (T053)

**Checkpoint**: a desistência registrada hoje pela comissão já vale para o curso inteiro. PR próprio.

---

## PR 2 — A desistência depois do aceite, na gestão (US5)

- [x] T015 [P] [US5] Leitura da passagem, pela `117` e pela `031`, em `formalizacao/application/saida_da_pessoa.py`, sem importar
  `matriculas`, com testes das duas perguntas da D-014 (FR-11212, FR-11262)
- [x] T016 [US5] Desistência que sucede inclusão, com motivo derivado, ciência da passagem e recusa em Processo final, em
  `convocacao/application/desfechar.py` (FR-11261, FR-11262, FR-11264)
- [x] T017 [US5] Formulário "Registrar desistência depois do aceite" no cartão, rota, permissão e conferência; ajuda do fundamento também no
  formulário comum: `interface/{urls,views}.py` e `interface/templates/interface/_desistencia_apos_aceite.html` (FR-11260, FR-11261,
  FR-11272)
- [x] T018 [US5] Testes: aceite legível no histórico, ocupação, conjunto a formalizar e as **duas** populações do arquivo de matrícula, com a mudança em
  `matriculas/application/populacao.py` e a emenda na `031` (FR-11263), em
  `integration/convocacao/test_desistencia_apos_aceite.py`

**Checkpoint**: a comissão registra a carta de quem já tinha aceitado. PR próprio.

---

## PR 3 — A renúncia pelo portal, o registro e a exceção (US2, US3, US4)

### Fundação

- [x] T019 Extrair o mecanismo de confirmação para `identidade/application/confirmacao.py` e o envio a toda credencial para
  `identidade/application/mensagem.py`; `inscricoes/application/cancelamento.py` passa a usá-los. **A suíte da `190` passa sem
  mudar** (FR-11224, SC-5005)
- [x] T020 Finalidade `RENUNCIAR_A_VAGA` e migration em `identidade/models.py` (FR-11222)
- [x] T021 Modelos `RenunciaAVaga` e `RenunciaSemEfeito`, coluna `renuncia` do desfecho, migration com gatilhos, `seguranca/papeis.py` e os
  guardiões de contagem (91) no código e nos documentos (FR-11230)
- [x] T022 [P] Testes de imutabilidade por modelo, gatilho e privilégio, em `unit/convocacao/test_append_only.py` e
  `integration/test_database_permissions.py` (FR-11230)
- [x] T023 Situação e admissão puras em `convocacao/domain/renuncia.py`, com testes de cada motivo e da ordem deles; leituras por conjunto
  em `convocacao/application/renuncia.py` (FR-11210, FR-11211, FR-11214)

### US2 — a pessoa renuncia

- [x] T024 [US2] Comando `renunciar` e `pedir_codigo`: titularidade, travas, assinatura, declaração, código, idempotência e trilha
  (FR-11222, FR-11223, FR-11226, FR-11227, FR-11228, FR-11230, FR-11270)
- [x] T025 [US2] Testes transacionais: dois cliques, duas abas, renúncia contra desfecho, contra correção e contra convocação nova;
  recusa que não gasta tentativa (FR-11226, FR-11227, SC-5002), em `integration/convocacao/test_renuncia.py`
- [x] T026 [US2] Envios encerrados em `convocacao/application/documentos.py` e no Requerimento da chamada, que passa a travar a
  Inscrição em `requerimentos/application/preencher.py`, com teste da corrida; pendência da `134` em
  `avisos/application/pendencias.py` (FR-11233)
- [x] T027 [P] [US2] Comprovante em `inscricoes/infrastructure/comprovante_pdf.py`, código em `inscricoes/domain/autenticidade.py` e
  exemplar em `pdfa/exemplares.py` (FR-11240, FR-11241, SC-5009)
- [x] T028 [P] [US2] Recibo em `inscricoes/application/mensagem.py`, com modelos `.txt` e `.html`; falha não desfaz o ato (FR-11242,
  FR-11244)
- [x] T029 [US2] Telas em `portal/renuncia.py`, `portal/urls.py` e templates, com o texto do contrato (FR-11215, FR-11216, FR-11220,
  FR-11221, FR-11225, FR-11228, FR-11231, UX-2900 a UX-2903, UX-2905)
- [x] T030 [US2] Situação na página da convocação, em "Minhas inscrições" e no acompanhamento: `portal/{desfecho,situacao,obrigacoes}.py`
  (FR-11235)
- [x] T031 [US2] Regras em `portal/static/portal/portal.css`; inventário de negativas da `033`; vocabulários; orçamento de consultas

### US3 — a comissão registra

- [x] T032 [US3] Comando `registrar_renuncia` sobre o caminho de T008 e T016, com fundamento derivado e a trilha (FR-11232, FR-11251,
  FR-11252, FR-11258, FR-11270)
- [x] T033 [US3] Recusa `renuncia_aguardando_registro` em desfecho, correção, convocação e chamadas; fora dos lotes, com contagem; e em
  `convocacao/application/{comunicar,publicar}.py`, `avisos/application/destinatarios.py` e `interface/relatorio_do_edital.py`
  (FR-11234)
- [x] T034 [US3] Passo do cartão, formulário do registro e histórico: `interface/{conducao_da_convocacao,views,urls}.py` e
  `interface/templates/interface/{convocacao,_renuncia_registrar,convocacao_historico}.html` (FR-11250, FR-11251, FR-11271, UX-2904)
- [x] T035 [US3] "O que fazer agora", Minhas atividades, matriz de cobertura e aviso ao encerrar: `interface/{andamento,cobertura,encerramento}.py`
  (FR-11253, FR-11254)
- [x] T036 [US3] Quem tem renúncia à espera fica fora de pacote e de arquivo de matrícula: `formalizacao/application/{conjunto,exportar}.py` e
  `matriculas/application/{populacao,exportar}.py`, com a nova conferência sob trava antes de gravar (FR-11236, D-015)
- [x] T037 [US3] Testes dos seis cenários, SC-5003, SC-5004, das publicações inalteradas (FR-11273), da situação encerrada sem registro e da
  renúncia na trilha do Edital: `auditoria/selectors.py` e os rótulos em `interface/views.py` (FR-11235, FR-11270)

### US4 — a exceção

- [x] T038 [US4] Comando `tornar_sem_efeito`, com hipótese e motivo, e recusa depois do registro, com a trilha (FR-11255, FR-11256, FR-11257,
  FR-11270)
- [x] T039 [US4] Formulário da decisão, com o lembrete do prazo: `interface/templates/interface/_renuncia_sem_efeito.html` (FR-11255, FR-11256,
  FR-11257, FR-11272)
- [x] T040 [US4] Aviso à pessoa e a situação "sem efeito" no portal (FR-11235, FR-11243, FR-11244)
- [x] T041 [US4] Testes dos cinco cenários, da corrida entre registrar e tornar sem efeito, e da nova renúncia depois da decisão

### Fechamento do PR

- [x] T042 Emendas na `010` (FR-084), `029` (FR-373), `050` (FR-878), `115` (FR-3578), `134` (FR-4606) e `178` (FR-8150);
  `test_situacoes_de_mensagem.py` com dez situações no código, e onze na norma (FR-11245)
- [x] T043 Jornada no navegador, em `navegador/test_jornada_da_renuncia.py`: teclado, sem script, 375 px (UX-2903, SC-5007)
- [x] T044 Guia do GPS, "Entenda o ato" e a Visão do Sistema. O Guia proíbe tutorial de função desligada em produção: os três
  textos estão em [`rascunho-dos-tutoriais.md`](rascunho-dos-tutoriais.md) e entram com a liberação. "Entenda o ato" não mudou,
  pela mesma razão: o texto é estático e descreveria em produção o que ela não oferece

**Checkpoint**: a pessoa em convocação aberta renuncia, e a comissão registra ou trata a exceção. PR próprio.

---

## PR 4 — A renúncia de quem já aceitou (US6)

- [x] T045 [US6] Admissão com inclusão até a passagem, e a orientação depois dela (FR-11212, FR-11213)
- [x] T046 [US6] Textos de vaga já aceita nas consequências, e as convocações nomeadas quando há mais de uma (FR-11221)
- [x] T047 [US6] Testes dos três cenários e da corrida entre renunciar e gerar pacote (FR-11236)

---

## Refinamento de UI/UX (23/12/2026)

### Portal

- [x] T054 Emendas: UX-2900 e UX-2906 a UX-2910, os contratos das telas e das mensagens, D-024 e D-025
- [x] T055 A oferta: a alternativa na frase da consequência e o bloco recolhido (UX-2900, UX-2906)
- [x] T056 As consequências e a confirmação: aviso de quem já aceitou, listas sem repetição, reenvio do código junto do campo e dito
  (UX-2910)
- [x] T057 A renúncia numa composição só, na página dela e na da convocação, com o andamento e o recibo que não saiu (UX-2907,
  UX-2908, UX-2910)
- [x] T058 O acompanhamento e as duas mensagens com os mesmos nomes (UX-2909)
- [x] T059 Testes das mudanças e a jornada no navegador, com 320 e 375 px, teclado e sem script (UX-2903, SC-5007)

### Gestão, depois do merge da spec 211

- [x] T060 O cartão: o passo com a ação, "Conferir e registrar a renúncia", "Tornar a renúncia sem efeito", o envio de documentos
  encerrado pela renúncia, e "Renúncia registrada" na situação, com o nome do desfecho nos dados
- [x] T061 A conferência: o nome da pessoa no título, o que não se desfaz no começo, os efeitos em linhas com rótulo, e a prévia com a
  palavra que o portal usa
- [x] T062 Emendar as seções 5 e 6 do contrato das telas e o rascunho dos tutoriais

*(26/12/2026: feitas na página da pessoa, que substituiu o cartão pela `216`. O nome no título da conferência já vinha
do acréscimo de 23/12 à FR-3994 da `125`.)*

---

## Validação

O usuário manteve T049 e T050 como **critérios de validação da entrega** do refinamento (23/12/2026). Enquanto estiverem abertas, a
entrega não está validada; elas pedem gente e, como antes, não seguram merge.

- [ ] T048 `make lint check test-pg`, veraPDF no CI, e o [quickstart](quickstart.md) completo num banco descartável
- [ ] T049 Leitor de tela nas telas novas, por pessoa (SC-5007), **sobre a versão refinada em 23/12/2026** (T055 a T058)
- [ ] T050 Teste de compreensão com cinco pessoas (SC-5006), sobre a mesma versão, com duas perguntas a mais, sem ajuda: onde a pessoa
  desistiria da vaga; e, na tela final, se ainda falta algo dela e o que falta à comissão
- [ ] T053 Nota das Novidades, com `requer_configuracao = "RENUNCIA_A_VAGA"`, **depois** de os quatro PRs estarem na `main`: é a regra da
  [curadoria](../../doc/curadoria-das-novidades.md)
- [ ] T051 Na implantação: `inventariar_desistencias` e o provisionamento com 91 tabelas

As perguntas PN-1 a PN-7 são levadas pelo usuário e não bloqueiam tarefa. As marcadas com ● na spec antecedem o primeiro uso em
Edital real.

---

## Dependências

```text
T001 → PR 1 → PR 2 → PR 3 → PR 4
PR 3: T019–T023 → US2 (T024–T031) → US3 (T032–T037) → US4 (T038–T041) → T042–T044
```

- O PR 1 e o PR 2 servem à comissão mesmo que o resto não saia.
- T026, T027 e T028 andam em paralelo depois de T024. T040 depende de T028.
- T049 e T050 pedem gente e não seguram merge.
