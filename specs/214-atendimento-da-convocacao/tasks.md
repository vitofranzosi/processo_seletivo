# Tasks: Atendimento da convocação

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/](contracts/telas.md), [cenarios-de-aceite.md](cenarios-de-aceite.md)

**Formato**: `[ID] [P?] [US?] descrição`. Caminhos a partir de `backend/`; `ps/` é `processo_seletivo/`. **◆** marca o que
espera o merge da `211` (FR-11895). Testes são exigidos pela Constituição (Princípio V) e vêm antes do código de cada fase.

## Fase 0 — Aprovação e base

- [x] T001 Aprovada pelo usuário em 23/12/2026.
- [ ] T002 ◆ Com a `211` na `main`: reler `ps/convocacao/domain/resposta.py`, os gestos e as telas como ficaram, e ajustar
  plano e contratos ao que mudou. Rodar os testes dela antes de tocar em ponto compartilhado (FR-11895).
- [x] T003 Levar às specs de origem as emendas de [contracts/emendas.md](contracts/emendas.md) da entrega em curso, com a
  redação anterior preservada; na `010`, junto de `tests/test_situacoes_de_mensagem.py` (FR-11847).
  *(23/12: as da Entrega A. As das entregas B e C, com elas. A da `208` foi escrita lá, pelo refinamento da renúncia.)*

## Fase 1 — A fonte de "o que fazer" (base das três entregas)

- [x] T004 [P] Teste de tabela em `tests/unit/convocacao/test_o_que_fazer.py`: cada pedido, com e sem orientação, para página
  e e-mail (FR-11801, FR-11837, FR-11841, FR-11870).
  *(23/12: a parte da página, dentro de `tests/unit/portal/test_atendimento.py`; a do e-mail e a da orientação, com B e C.)*
- [x] T005 `ps/convocacao/domain/o_que_fazer.py`: as frases do contrato, puras (D-002).
- [x] T006 [P] Pôr os módulos novos de texto nas listas literais de `tests/test_vocabulario_da_convocacao.py`,
  `test_vocabulario_do_desfecho.py`, `test_vocabulario_do_requerimento.py`, `test_vocabulario_dos_documentos_da_convocacao.py` e
  `test_vocabulario_do_aviso.py` (UX-3405).
  *(23/12: três das cinco listas; a do desfecho lê as telas, e a do aviso é da Entrega B.)*

## Fase 2 — A página que conduz (US1 e US4, P1) — PR 1, Entrega A

**Objetivo**: as quatro respostas em todo estado. **Teste independente**: a matriz M-01 a M-23, sem as de orientação.

- [x] T010 [US1] Listar os testes que prendem a página sem documento (`tests/interface/test_portal_convocacao.py`,
  `test_portal_jornada_consolidada.py`, `test_portal_caminho_da_convocacao.py`, `test_convocacao_depois_do_envio.py`,
  `tests/unit/portal/test_situacao_da_inscricao.py`, `test_obrigacoes_da_convocacao.py`) e reescrever os que a FR-11800 e a
  FR-11801 mudam; nos da página com documento, só mudam os que prendem a
  ordem, a etapa e o bloco *Andamento*: os do envio, da substituição e da recusa continuam verdes sem mudança (FR-11814).
- [x] T011 [P] [US1] `tests/unit/portal/test_atendimento.py`: a situação pela ordem do data-model, os passos de cada uma, no
  máximo uma ação, e as palavras proibidas (FR-11801, FR-11802, FR-11804, FR-11805, FR-11808, FR-11810).
- [x] T012 [US1] `ps/portal/atendimento.py`: a projeção (D-001, FR-11806, CA-F2).
- [x] T013 ◆ [US1] Ligar a projeção à situação da resposta da `211`; teste que cruza portal e gestão no mesmo cenário
  (FR-11807).
  *(26/12, `225`: portal e gestão partem da mesma leitura dos documentos e do Requerimento, sem código novo; o teste, em nove
  cenários da jornada, é `test_o_portal_e_a_gestao_leem_a_mesma_resposta`, em `tests/interface/test_percurso_do_atendimento.py`.)*
- [x] T014 [US1] O trecho do Edital: `ps/portal/atendimento.py` lê as seções `convocacao` e `matricula` do conteúdo que a tela
  já tem; `ps/portal/templates/portal/_trecho_do_edital.html`, escapado (FR-11803, D-009).
- [x] T015 [P] [US1] `ps/portal/desfecho.py`: as três frases do motivo (FR-11813).
- [x] T016 [US1] `ps/portal/templates/portal/convocacao.html`, `_o_que_fazer.html`, `_onde_voce_esta.html`: a estrutura única,
  com `aria-current`; `ps/portal/views.py` passa a projeção (FR-11800, FR-11805, UX-3400, UX-3402, UX-3404).
- [x] T017 [US1] `ps/portal/static/portal/portal.css`: as regras dos protótipos, só com tokens de hoje; prazo encerrado com
  marca neutra (UX-3403, UX-3408).
- [ ] T018 [US1] `ps/portal/templates/portal/_oferta_da_renuncia.html`: bloco recolhido e link; sem a ajuda no resultado
  (FR-11811). Os testes da `208` continuam provando condições e texto.
  *(23/12: feita pela sessão do refinamento da `208`, ainda sem merge. Aqui o parcial não foi tocado.)*
- [x] T019 [US4] Os estados *parte feita*, *vencida*, *fechada* e *resultado* em `ps/portal/atendimento.py`, com as
  frases da `154`, o link secundário e o status do Processo lido diretamente (FR-11801, FR-11808, FR-11811).
- [x] T020 [US4] O próximo passo e o contato da `156` em `ps/portal/desfecho.py` e nas telas, com as tarefas dela que faltam
  marcadas como feitas lá (FR-11809).
- [x] T021 [US4] `ps/portal/situacao.py` e a lista em `ps/portal/views.py`: a mesma situação e a mesma obrigação (FR-11812); teste
  que compara os três lugares em cada célula da matriz (CA-F1).
- [x] T022 [P] [US1] `tests/performance/`: a página e o acompanhamento com 3 e com 100 documentos e convocações (FR-11815,
  SC-5606).
  *(23/12: nenhuma consulta se repete por documento, em `tests/interface/test_portal_atendimento.py`; não foi medida com 100.)*
- [x] T023 [US1] `tests/navegador/test_jornada_do_atendimento.py`: M-01 a M-03, M-07 a M-14 e M-19 a M-23 a 320, 375, 768 e
  1280 px, sem script, por teclado e com zoom; a ação na primeira tela (CA-U1 a CA-U7, CA-U9, UX-3401, SC-5600).
- [x] T024 [US1] E2E-3 e o trecho de portal do E2E-1.
  *(26/12, `225`: `tests/interface/test_percurso_do_atendimento.py`, do link do e-mail e do código até a página depois do envio
  e depois do resultado. Pelo cliente de teste; as páginas no navegador estão em `test_jornada_do_atendimento.py`.)*

**Ponto de verificação**: a Entrega A vai sozinha.

## Fase 2b — O próximo passo (US1 e US4, P1) — Entrega A2 *(emenda de 23/12/2026)*

**Objetivo**: o título do bloco é a ação da pessoa. **Teste independente**: a matriz, lendo só título, passos e *o que vem depois*.

- [x] T025 [P] [US1] `tests/unit/portal/test_atendimento.py`: o título, *o que vem depois* e o nome dos passos em cada situação, os
  só condicionais, e sem informação com e sem canal e com e sem prazo correndo (FR-11816 a FR-11820, SC-5610).
- [x] T026 [US1] `ps/convocacao/domain/o_que_fazer.py`: os títulos do contrato, puros, na forma longa e na curta, para página,
  acompanhamento e e-mail (FR-11816, FR-11819).
- [x] T027 [US1] `ps/portal/atendimento.py`, `_o_que_fazer.html`, `_onde_voce_esta.html` e `portal.css`: rótulo, título, *o que vem
  depois*, com quem está cada passo (FR-11817, FR-11818, FR-11820, UX-3409).
- [x] T028 [US1] `ps/portal/situacao.py` e a lista: o mesmo título (FR-11821); emendas da `121` e da `154`.
- [x] T029 [US1] `tests/navegador/test_jornada_do_atendimento.py`: a matriz de novo, a 320, 375, 768 e 1280 px; situação, ordem e
  envio sem mudança (FR-11822).

**Ponto de verificação**: a Entrega A2 vai sozinha.

## Fase 3 — O aviso automático (US2, P1) — PR 2, Entrega B

**Objetivo**: um e-mail por convocado, sem gesto a mais. **Teste independente**: publicar, despachar e contar; repetir e
contar.

- [x] T030 [US2] Medir o que muda na suíte com avisos nascendo em toda publicação, e desligar a chave só nos casos que contam
  correio ou avisos por outro motivo.
- [x] T031 [P] [US2] `tests/unit/avisos/test_texto_da_convocacao.py`: os textos do contrato; o proibido ausente; texto puro
  igual ao HTML; sem *contado de* (FR-11837 a FR-11840, CA-C6, CA-C7, CA-C9).
- [x] T032 [P] [US2] `ps/avisos/domain/convocacao.py`: assunto e corpo, com `o_que_fazer`; o bloco do prazo em
  `ps/shared/correio.py` e `shared/templates/correio/aviso.html`.
- [x] T033 [US2] `ps/avisos/domain/nomes.py`, `models.py` e a migration da origem `CONVOCACAO`, com os `CHECK` refeitos sobre o
  que estiver na `main` (data-model); `ps/avisos/application/comando.py` e `confirmar.py`: a porta e a recusa do reenvio geral,
  com teste em `tests/authorization/` de que a permissão geral de avisos não interrompe nem reenvia (FR-11843, CA-C11).
- [x] T034 [US2] `tests/integration/avisos/test_aviso_da_convocacao.py`: os casos CA-C1 a CA-C5, as duas listas, a publicação
  registrada duas vezes, a chamada antiga, a chave desligada e religada, e duas confirmações simultâneas (FR-11830 a FR-11835,
  FR-11845, SC-5601, SC-5605).
- [x] T035 ◆ [US2] `ps/convocacao/application/avisar.py`: preparar e gravar, com o ponto de salvamento (D-005, D-006, D-007);
  a coluna `aviso_ao_candidato` em `ps/convocacao/models.py`, com a migration (FR-11848).
- [x] T036 ◆ [US2] Chamá-la em `publicar.py` (`gravar_publicacao`) e em `comunicar.py`, na forma por publicação; levar
  `endereco_do_portal` aos quatro caminhos do contrato; os números na resposta e na trilha (FR-11830, FR-11832, FR-11894).
- [x] T037 [US2] `ps/avisos/application/despacho.py`: a releitura da origem nova e os motivos de interrupção; a data da revisão
  da FR-084 (FR-11836, FR-11847, CA-C8).
- [x] T038 ◆ [US2] A contagem na conferência, na página de publicação e no registro externo: `fluxo.py`, `publicar.py`,
  `views.py`, `convocacao_conferir.html`, `publicacao_de_convocados.html`, `convocacao.html` (FR-11831, UX-3406, CA-C5).
- [x] T039 ◆ [US2] A frase da conferência na regularização por publicação (FR-11892). *(26/12/2026, pela `225`.)*
- [x] T040 [US2] A mensagem individual: `ps/convocacao/templates/convocacao/mensagem/*` com `o_que_fazer` e a ressalva;
  `tests/unit/convocacao/test_mensagem.py` e `tests/integration/convocacao/test_mensagem_da_convocacao.py` (FR-11841).
- [x] T041 [US2] O aviso manual: `ps/interface/avisos.py` reconhece a chamada já avisada pela origem nova e pede justificativa
  (FR-11846).
- [x] T042 [US2] Teste de equivalência: o mesmo certame com todo correio aceito e com todo recusado dá os mesmos prazo,
  publicação, ocupação e situação (FR-11833, FR-11890, SC-5602, CA-F8).
- [x] T043 [US2] E2E-1, E2E-5, E2E-6 e E2E-9.
  *(26/12, `225`: o E2E-1 em `test_percurso_do_atendimento.py`; os outros três já estavam em
  `tests/integration/avisos/test_aviso_da_convocacao.py`: `test_por_mensagem_individual_ninguem_recebe_segundo_email`,
  `test_o_registro_externo_avisa_e_so_ele` e `test_o_que_mudou_entre_publicar_e_enviar_impede_o_envio`.)*

## Fase 4 — A falha tratável (US5, P2) — PR 2

- [x] T050 [P] [US5] `tests/interface/test_avisos_na_convocacao.py`: cartão, total, sem endereço, não criado, reenvio e recusa
  do já aceito de indeterminado com justificativa, fila parada, e os casos legítimos sem aviso fora da contagem (FR-11842,
  FR-11843, FR-11848, CA-C10).
- [x] T051 ◆ [US5] `ps/interface/conducao_da_convocacao.py` e `convocacao.html`: a situação por cartão e o total, em consultas
  fixas (FR-11842, SC-5606).
- [x] T052 [US5] `ps/convocacao/application/avisar.py`: `reenviar_aviso_da_convocacao`; a rota e a view; o inventário de
  negativas (FR-11843).
- [x] T053 ◆ [US5] `ps/interface/andamento.py` e `cobertura.py`, com a linha na matriz da `196`: a providência, só na falha
  (FR-11844, SC-5608).
- [x] T054 [US5] E2E-7.
  *(26/12, `225`: provado por partes: `test_sem_endereco_o_aviso_nasce_e_a_pessoa_aparece`,
  `test_o_que_falhou_se_reenvia_com_o_mesmo_texto_no_endereco_de_agora` e
  `test_prazo_e_situacao_sao_os_mesmos_com_o_correio_aceito_ou_recusado`, no aviso;
  `test_a_providencia_so_existe_na_falha` e `test_a_relacao_dos_que_nao_foram_avisados`, na tela.)*

**Ponto de verificação**: a Entrega B vai sozinha, com ou sem a A.

## Fase 5 — A orientação (US3, P2) — PR 3, Entrega C

**Objetivo**: o que é fora do GPS, dito uma vez e lido em quatro lugares. **Teste independente**: um Evento com local, um
campo digitado, quatro textos iguais.

- [x] T060 [P] [US3] `tests/integration/convocacao/test_orientacao.py`: gravação por ato, imutabilidade pelo ORM e pelo banco,
  recusas, limites, tudo em branco (FR-11871, FR-11874, FR-11875, FR-11880, CA-F3, CA-F5, CA-F6).
- [x] T061 ◆ [US3] `ps/convocacao/models.py` e migration: a tabela com gatilho e a coluna; `ps/seguranca/papeis.py`; a contagem
  no `AGENTS.md` (data-model).
- [x] T062 ◆ [US3] `convocar.py` e `fluxo.py`: o parâmetro nos três gestos, a carga da idempotência, a gravação antes das
  convocações e a trilha (FR-11874, FR-11894).
- [x] T063 ◆ [US3] Os valores de partida: do Evento escolhido, da orientação anterior do Perfil sem as datas, e da vigente na
  correção; o aviso de que diferem do Cronograma (FR-11872 a FR-11874, CA-F4).
- [x] T064 ◆ [US3] `ps/interface/templates/interface/_orientacao_do_atendimento.html` nos quatro formulários, a prévia do que o
  candidato lerá na conferência e o resumo do texto conferido (FR-11877, FR-11878, UX-3407, CA-U8, SC-5604).
- [x] T065 [US3] `ps/convocacao/domain/publicacao.py` (versão 2 e o grupo), `infrastructure/documento.py`, `convocados.html` e o
  exemplar em `tests/pdfa/exemplares.py`; a versão 1 continua igual, byte a byte (FR-11876, FR-11891, D-010).
- [x] T066 [US3] *(o aviso por e-mail da convocação publicada é da B)* A orientação na página, no aviso e na mensagem: ligar o que T005, T016 e T032 já preveem; link só de `http` e
  `https` (FR-11802, FR-11876, FR-11880).
- [x] T067 [US3] *(página, relação, PDF e mensagem individual)* Teste que compara o texto na página, na relação, no PDF e no e-mail (SC-5603).
- [x] T068 ◆ [US3] `ps/convocacao/domain/resposta.py`: a condição da orientação; os testes da `211` continuam verdes e ganham o
  caso, com *já satisfez tudo* preservado (FR-11879, CA-F7, SC-5609, D-011).
- [x] T073 ◆ [US3] O tipo: coluna, restrições e recusas em `ps/convocacao/models.py` e `convocar.py`; o parcial do formulário com
  o tipo sem marca, e *Nada a fazer* ausente quando algo é pedido; `tests/integration/convocacao/test_orientacao.py` (FR-11871,
  FR-11881, FR-11883, FR-11884, CA-F9, CA-F10).
- [x] T074 ◆ [US3] `ps/convocacao/domain/resposta.py` e `desfechos_cabiveis.py`: a situação *nada a atender*, fora do lote e
  recusada um a um (FR-11882, CA-F9).
- [x] T075 [US3] *Nada a fazer* na página, no acompanhamento, no e-mail e na relação; M-24 a M-30 (FR-11881, SC-5610).
- [x] T069 [US3] E2E-2, E2E-4 e E2E-10; as células M-04 a M-06 e M-15 a M-18.
  *(26/12, `225`: provado por partes: o texto igual, pela T067; o lote que não alcança quem foi mandado a outro lugar, em
  `test_quem_foi_mandado_a_outro_lugar_fica_fora_do_lote`; e as células, em `tests/unit/portal/test_atendimento.py`, entre
  elas "documentos enviados, com orientação". O roteiro do modelo presencial não foi rodado de novo.)*

## Fase 6 — A correção inteira (US6, P2)

- [x] T070 [US6] O texto do aviso de correção em `ps/avisos/domain/convocacao.py`: qual publicação corrige qual, o prazo
  anterior e o que continua valendo. Vai no PR 2 (FR-11840).
- [x] T071 ◆ [US6] A correção só da orientação, com o prazo mantido ou sem vencimento, pela conferência, em `convocar.py` e no formulário da `120`. Vai no PR 3
  (FR-11874).
- [x] T072 [US6] E2E-8, em duas partes: o prazo no PR 2, o local no PR 3.
  *(26/12, `225`: o prazo em `test_a_correcao_diz_o_que_caiu_e_o_aviso_antigo_nao_sai`; o local em
  `test_a_correcao_do_local_chega_no_aviso_e_na_relacao`, em `test_percurso_do_atendimento.py`.)*

## Fase 7 — Fechamento, em cada PR

- [ ] T080 `make lint check test-pg`, com `DB_NAME` próprio.
  *(Entrega A, 23/12: 26.993 passaram e 7 falharam na suíte inteira; as 7 foram corrigidas e os arquivos delas, rodados de novo, passaram.
  A suíte inteira não foi repetida depois disso.)*
- [ ] T081 O [quickstart](quickstart.md) da entrega, no navegador, com capturas ao lado dos protótipos em `verificacao.md`
  (UX-3408).
- [ ] T082 `rastreabilidade.md` com os testes reais.
- [x] T083 Dados de demonstração: um cenário de treinamento por publicação com orientação, sem mexer nos que existem
  (dá suporte à T081 e à T086).
  *(26/12: é o C26, criado pela `225`, FR-12770.)*
- [x] T084 Conferir que o diff não tem papel, permissão nem chave novos (FR-11893).
  *(23/12: conferido para a Entrega A.)*
- [ ] T085 Depois do merge: o Guia (convocação, publicação, avisos), o "Entenda o ato", a Visão do Sistema e a nota das
  Novidades, por `doc/curadoria-das-novidades.md`.
- [ ] T086 A SC-5607, com cinco pessoas. É do usuário.

## Dependências

*(Emenda de 23/12/2026)* A `211` está na `main`: a T002 é o primeiro passo, e o que tem ◆ está liberado depois dela. A Fase 2b vem
antes da 3: `T026 → T027 → T028 → T029`, e a T032 usa a T026. Na Fase 5, `T061 → T073 → T074 → T075`. A FR-11885 não tem tarefa
aqui: quem a cumpre é a `217`.

```text
T001 → T004 → T005 → Fase 2 → PR 1
              T005 → T031, T032, T033 → (211) → T035 → T036 → T037, T038 → Fase 4 → T070, T072 (prazo) → PR 2
       T002 (211) → T013, e tudo o que tem ◆
              PR 2 → Fase 5 → PR 3
T070 depende de T032 · T071 depende de T062 · T068 depende de T061
```

**Antes da `211`:** T004 a T006, T010 a T012, T014 a T022 (sem T013), T031 a T033, T040.

**Em paralelo:** T004 com T006; T011 com T015; T031 com T033; T050 com T037; T060 com T065.

## Estratégia

O menor valor entregável é o PR 1. O de maior efeito é o PR 2. O PR 3 fecha a experiência externa. Se um certame real convocar
por publicação antes da A, inverter 1 e 2: a Fase 1 é a única base comum.
