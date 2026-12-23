# Tasks: O quadro do atendimento à convocação

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/telas.md](contracts/telas.md), [contracts/enderecos.md](contracts/enderecos.md)

**Formato**: `[ID] [P?] [US?] descrição`. `[P]` pode correr em paralelo. Os caminhos partem de `backend/`; `pkg` é
`processo_seletivo`. Os testes são exigidos pela Constituição (V) e vêm antes do que provam.

## Fase 1 — A rede de segurança

- [x] T001 Fotografar, antes de mudar, os atos do cartão: `tests/interface/test_atos_da_chamada.py` enumera, por papel e
  estado da convocação, os formulários (ação, campos obrigatórios, botão) que a tela oferece (SC-5906)
- [x] T002 [P] Montar as pessoas em cada situação do data-model em `tests/fixtures/atendimento.py`, sobre
  `tests/fixtures/documentos_da_convocacao.py`: renúncia, decidida, não comunicada, sem envio, parcial, pendente, pronta, em curso

## Fase 2 — O que as histórias compartilham

- [x] T010 [P] Escrever `tests/unit/convocacao/test_atendimento.py`: uma linha por condição do data-model, na ordem, com
  exatamente um grupo e um passo (FR-12100, FR-12101; SC-5900)
- [x] T011 Criar `pkg/convocacao/domain/atendimento.py` com `classificar`, e fazer `pkg/convocacao/domain/alcance.py`
  perguntar a ela quem o lote alcança (FR-12101, FR-12102; R-001, R-002)
- [x] T012 [P] Escrever `tests/unit/interface/test_quadro_da_convocacao.py`: ler e escrever a consulta do endereço, valor
  inválido ignorado com aviso, página além da última, vizinhas e próxima fixada (FR-12103, FR-12119, FR-12121; R-004)
- [x] T013 Criar `pkg/interface/quadro_da_convocacao.py`: `Consulta`, contagens, filtro por grupo, passo e pendência, página,
  vizinhas e endereço (FR-12100, FR-12103, FR-12104, FR-12119, FR-12121 a FR-12124)
- [x] T014 Extrair de `convocacao` em `pkg/interface/views.py` a leitura anotada do recorte, para a tela e a página da pessoa,
  sem mudar o que a tela mostra (FR-12171; R-003)

## Fase 3 — Trabalhar uma pessoa por vez (US3, P1) · PR 1

**Prova independente**: da relação filtrada à pessoa, o ato, a próxima e a volta, com tudo o que o cartão oferecia.

- [x] T020 [US3] Escrever `tests/interface/test_pagina_da_pessoa_convocada.py`: porta por papel, sucedida que redireciona, fora do
  alcance 404, vizinhas, próxima depois do ato nas duas ordens, última da relação, volta, endereço forjado que não se segue
  (FR-12130 a FR-12135)
- [x] T021 [P] [US3] Criar os sinais em `pkg/interface/quadro_da_convocacao.py` e
  `pkg/interface/templates/interface/_sinal_do_item.html`, com teste de unidade por situação (FR-12113, FR-12114; UX-3700; R-006)
- [x] T022 [US3] Mover o cartão para `pkg/interface/templates/interface/_atos_da_convocacao.html` e criar
  `convocacao_pessoa.html`, na ordem do contrato (FR-12130, FR-12131)
- [x] T023 [US3] Criar a view e a rota da pessoa em `pkg/interface/views.py` e `pkg/interface/urls.py` (FR-12130, FR-12132, FR-12135)
- [x] T024 [US3] Levar a relação nos formulários e devolver os atos à página da pessoa: desfecho, indeferimento, atestado,
  comunicação, correção e renúncia, em `pkg/interface/views.py` (FR-12132, FR-12133; R-004)
- [x] T025 [US3] Fazer `convocacao_documentos.html`, `_situacao_dos_documentos.html` e `pkg/interface/conducao_da_convocacao.py`
  seguirem a relação e levarem à página da pessoa (FR-12134)
- [x] T026 [US3] Trocar os cartões de `pkg/interface/templates/interface/convocacao.html` pelos grupos, passos e uma relação
  simples com página, em `_quadro_do_atendimento.html` (FR-12100, FR-12104, FR-12110, FR-12117 a FR-12119)
- [x] T027 [P] [US3] Criar `pkg/interface/static/interface/telas/quadro-do-atendimento.css` e levar as regras do cartão à página da
  pessoa (UX-3701)
- [x] T028 [US3] Fazer T001 comparar a fotografia com a página da pessoa: nada a mais, nada a menos (SC-5906)

## Fase 4 — Chegar ao lugar certo (US4, P1) · PR 1

**Prova independente**: toda providência e toda linha do índice mostra o número que anunciou.

- [x] T030 [US4] Escrever `tests/interface/test_destinos_da_convocacao.py`: por providência e por linha do índice, as pessoas do destino
  são as contadas; uma só abre a página dela; duas listas juntadas (FR-12150, FR-12151; SC-5905; R-011)
- [x] T031 [US4] Fazer `pkg/interface/andamento.py` contar pela classificação e levar à consulta, e
  `pkg/interface/providencias.py` levar a linha juntada à primeira lista (FR-12150)
- [x] T032 [US4] Fazer o índice de `pkg/interface/conducao_da_convocacao.py` contar e levar do mesmo modo (FR-12151)
- [x] T033 [US4] Manter grupo e passo na navegação entre listas, em `pkg/interface/views.py` (FR-12150)
- [x] T034 [US4] Manter as três âncoras de seção no quadro, e provar que nenhum link usa `chamada-N` nem `convocacao-<id>`
  (FR-12152, FR-12153; R-012)

## Fase 5 — Consultar sem poder agir (US5, P2) · PR 1

**Prova independente**: a mesma convocação com três papéis.

- [x] T040 [US5] Provar, em `tests/interface/test_quadro_do_atendimento.py`, contagens iguais e nenhuma ação ou link recusado para a
  alocação e a auditoria, e nenhum CPF, contato, nota ou motivo no quadro (FR-12160 a FR-12162)

## Fase 6 — Ver quem enviou o quê (US1, P1) · PR 2

**Prova independente**: quem não enviou o histórico, em um acionamento, igual à página dos documentos.

- [x] T050 [P] [US1] Ampliar `tests/unit/interface/test_quadro_da_convocacao.py`: colunas por chave entre versões, limite de sete,
  contagens do cabeçalho, filtros de entrega, falta, pendência, Requerimento e busca (FR-12111, FR-12112, FR-12115, FR-12120; R-005)
- [x] T051 [US1] Acrescentar colunas, contagens e filtros a `pkg/interface/quadro_da_convocacao.py` (FR-12111, FR-12112,
  FR-12115, FR-12120, FR-12122)
- [x] T052 [US1] Criar `_matriz_do_atendimento.html`, `_o_que_falta.html` e `_sem_nenhum_envio.html` em
  `pkg/interface/templates/interface/` (FR-12111, FR-12112, FR-12116; UX-3702)
- [x] T053 [US1] Ampliar `tests/interface/test_quadro_do_atendimento.py` com os cenários da US1 e os casos-limite: facultativo, sob
  condição, aproveitado, não exigido, não se aplica, lista incompleta, nada pedido, só o Requerimento, filtro vencido
- [x] T054 [P] [US1] Escrever em `tests/unit/ocupacao/` e mudar em `pkg/ocupacao/domain/destinacao.py` e
  `pkg/interface/destinacao_da_vaga.py` a razão da vaga com pessoas chamadas, com o link nas três telas (FR-12154, FR-12155;
  SC-5911; R-009)

## Fase 7 — No celular (US6, P2) · PR 2

**Prova independente**: 1280, 768, 375 e 320 px sem rolagem lateral.

- [x] T060 [US6] Escrever a versão estreita e o cabeçalho fixo em `telas/quadro-do-atendimento.css` (UX-3704, UX-3705; R-007)
- [x] T061 [US6] Escrever `tests/navegador/test_jornada_do_quadro.py`: quatro larguras com 1, 5, 7 e 11 itens, teclado, filtro pelo
  cabeçalho, da pessoa à próxima (SC-5901, SC-5902, SC-5904; FR-12172)

## Fase 8 — Conferir o lote (US2, P1) · PR 3

**Prova independente**: 15 e 100 pessoas, com o botão à vista até o fim; um desfecho por pessoa.

- [x] T070 [US2] Escrever `tests/interface/test_conferencia_do_lote.py`: abrir não grava nem guarda nome, comum e variando,
  Requerimento começado, texto mudado, alcance mudado, chave repetida, Processo encerrado, quem não conduz (FR-12140 a FR-12149)
- [x] T071 [US2] Fazer `nao_atendimento_dos_vencidos_view` em `pkg/interface/views.py` ler e registrar no próprio endereço, na ordem
  da R-008 (FR-12140, FR-12146 a FR-12148)
- [x] T072 [US2] Criar `nao_atendimento_conferir.html` e `telas/nao-atendimento-conferir.css`: resumo, lista inteira e painel
  (FR-12141 a FR-12145, FR-12149; UX-3703, UX-3706)
- [x] T073 [US2] Tirar a seção do lote de `convocacao.html` e o ramo do lote de `pkg/interface/conferencia_do_texto.py` e
  `_conferir_o_texto.html` (FR-12140; SC-5908)
- [x] T074 [US2] Provar em `tests/navegador/test_jornada_do_quadro.py` a altura da lista e o botão à vista com 15, 50 e 100 (SC-5903)

## Fase 9 — Normas, medidas e prova

- [x] T080 Ampliar `tests/performance/test_convocacao.py`: quadro, pessoa e conferência com 3 e 100 (FR-12171; SC-5907)
- [x] T081 Passar ao contrato novo os testes que liam o cartão, e incluir os templates novos nas listas literais dos guardiões de
  vocabulário, botões e folha
- [x] T082 [P] Emendar `specs/{050,115,139,143,155,211}`, com a redação anterior preservada
- [x] T083 [P] Atualizar em `doc/cenarios-de-treinamento/` os roteiros que citam o cartão ou o lote
- [x] T084 Escrever `specs/216-quadro-do-atendimento/rastreabilidade.md`, com uma linha por requisito e por caso-limite
- [ ] T085 Conferir que nenhum comando, migration, trilha ou texto gravado mudou (FR-12170) e rodar `ruff check`, `ruff format --check`, `makemigrations --check` e a suíte contra PostgreSQL
- [x] T086 Percorrer o quickstart no cenário dos 100 e registrar medidas e capturas em
  `specs/216-quadro-do-atendimento/verificacao.md`
- [ ] T087 *(com pessoas)* SC-5909 e SC-5910

Depois do merge, em PR de documentação: a Visão do Sistema e a nota das Novidades.

## Dependências

- T001 antes de tudo o que muda template. T010 e T011 antes de T013; T013 e T014 antes da Fase 3.
- US3 antes de US4 (o destino de uma pessoa só é a página dela) e de US5. US1 e US6 depois da Fase 3. US2 depende só da Fase 2.
- T081 anda junto de cada fase, para a suíte ficar verde; a Fase 9 confere que nada ficou.

## Em paralelo

- T002, T010 e T012. Na US3, T021 e T027. Na US1, T050 e T054. Na Fase 9, T082 e T083.

## Estratégia

O mínimo útil são as Fases 1 a 5 (PR 1): a tela encurta e nenhum link se perde. As Fases 6 e 7 são o PR 2; a 8, o PR 3. A Fase 9
se reparte: cada PR leva os testes, as emendas e a rastreabilidade do que entregou.
