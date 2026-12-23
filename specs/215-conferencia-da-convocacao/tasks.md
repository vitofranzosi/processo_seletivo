# Tasks: A conferência da convocação com uma decisão

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [contracts/telas.md](contracts/telas.md)

**Formato**: `[ID] [P?] [US?] descrição`. `[P]` pode correr em paralelo. Os caminhos partem de `backend/`.

## Fase 1 — O que a tela lê

- [x] T001 [US2] `processo_seletivo/convocacao/application/lugar.py`: `lugar_vigente` e `mudou_depois_da_resposta` (FR-11912,
  FR-11915; R-001).
- [x] T002 [US2] `tests/integration/convocacao/test_lugar_da_publicacao.py`: GPS, outro lugar, outra lista, Retificação, chamada
  externa, só mensagem, quem informou primeiro, consultas que não crescem (SC-5708).
- [x] T003 [US4] `processo_seletivo/convocacao/domain/prazo_apresentado.py`: `tempo_ate` e o limite de 48 horas, com teste de
  unidade (FR-11925, FR-11926; R-007; SC-5704).
- [x] T004 `processo_seletivo/convocacao/domain/fundamento.py` e `application/fluxo.py`: o texto novo com os nomes públicos
  (FR-11950 a FR-11952; R-009), com teste de unidade e o de que o gravado não muda (SC-5706).
- [x] T005 [US1] `application/fluxo.py`: as duas conferências devolvem motivo, posição, grupo, prazo com origem e tempo, e a versão
  (FR-11901 a FR-11903).
- [x] T006 [US2] `application/publicar.py`: a trilha diz de qual publicação o item veio (FR-11917; R-012; SC-5705).

## Fase 2 — A página (US1, US2, US3, US4)

- [x] T010 [US2] `interface/templates/interface/_quem_assina.html` e `_onde_sera_publicada.html` (FR-11910 a FR-11919; R-002, R-008).
- [x] T011 [US1] `convocacao_conferir.html`: a ordem do contrato, para uma pessoa, regularização e titulares (FR-11900 a FR-11909,
  FR-11920 a FR-11922, FR-11930 a FR-11932), com o vocabulário da UX-3501 e da UX-3502.
- [x] T012 [P] [US1] `static/interface/grupos/lugar-da-publicacao.css` e `telas/convocacao-conferir.css`, sem tocar no que a agenda usa
  (UX-3500, UX-3503, UX-3504).
- [x] T013 [US2] `interface/views.py`: lugar pelo rádio, recusas na página, versão conferida, prazo alterado na página (FR-11913,
  FR-11916, FR-11933, FR-11934; R-004 a R-006).
- [x] T014 `tests/interface/test_conferencia_da_convocacao_215.py`: US1 a US4 e os casos-limite.
- [x] T015 Os testes da `140`, da `152`, da `159` e do PR 712 passam ao contrato novo; os guardiões de botão, folha e vocabulário
  recebem os arquivos novos.
- [x] T016 `tests/navegador/test_jornada_da_conferencia_215.py`: um botão e só as regras do lugar escolhido (SC-5702, SC-5703); cabe em
  1280 × 900 (SC-5700); sem rolagem lateral (SC-5707); segunda convocação sem digitar (SC-5701); Enter não pratica; teclado, e a recusa ligada ao campo (UX-3505).

## Fase 3 — Depois do ato (US5)

- [x] T020 [US5] `interface/views.py`, `convocacao.html` e `_resultado_da_comunicacao.html`: a resposta da FR-11940 e o que falta
  (FR-11941; R-010).
- [x] T021 [US5] `convocacao.html`: as frases dos dois formulários (FR-11942).
- [x] T022 [US5] Testes das três formas e da falha parcial.

## Fase 4 — Os outros lugares (US6)

- [x] T030 [US6] `_correcao_da_convocacao.html` e a view: lugar, item, autoridade e um botão (FR-11960).
- [x] T031 [US6] `publicacao_de_convocados.html` e a view: item preenchido e autoridade (FR-11961).
- [x] T032 [US6] `_publicacao_no_gesto.html`: autoridade nas pendentes e no reenvio (FR-11962).
- [x] T033 [US6] Testes dos três.

## Fase 5 — Normas, ajuda e prova

- [x] T040 [P] Emendas em `specs/{050,120,125,140,149,152,159}`, com a redação anterior preservada.
- [x] T041 [P] `doc/cenarios-de-treinamento/guia-da-equipe.md`: o exercício de convocar.
- [x] T042 `rastreabilidade.md` e `verificacao.md`, com capturas de antes e depois.
- [x] T043 `ruff check`, `ruff format --check`, `makemigrations --check` e a suíte inteira contra PostgreSQL.
- [ ] T044 *(com pessoas)* a leitura da SC-5709 pela comissão.

## Dependências

T001, T003 e T004 antes de T005; a Fase 1 antes da 2; T010 antes de T011, T030 e T032; a Fase 2 antes da 3 e da 4. T044 depois do
merge.
