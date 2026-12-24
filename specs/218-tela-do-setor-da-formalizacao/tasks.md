# Tasks: A tela do setor da formalização

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/telas.md](contracts/telas.md)

**Formato**: `[ID] [P?] [US?] descrição`. `[P]` pode correr em paralelo. Os caminhos partem de `backend/`; `pkg` é
`processo_seletivo`. Os testes são exigidos pela Constituição (V).

## Fase 1 — O que as histórias compartilham

- [ ] T001 Escrever `tests/unit/formalizacao/test_situacao.py`: uma pessoa em cada situação, a razão da volta, as razões da saída,
  o alcance por Perfil (FR-12200 a FR-12206; SC-5920)
- [ ] T002 Criar `pkg/formalizacao/application/situacao.py` (FR-12200 a FR-12206; R-001 a R-003)
- [ ] T003 Fazer `pkg/formalizacao/application/passagem.py` ler a situação e contar *a exportar* por Perfil (FR-12207)
- [ ] T004 [P] `convocada_em` e a localidade em `pkg/formalizacao/application/conjunto.py` e `definir.py` (FR-12250, FR-12251)
- [ ] T005 [P] A frase do resultado no singular em `pkg/formalizacao/application/exportar.py` (FR-12256)

## Fase 2 — Quem saiu e o que é novo (US1, US2; P1)

- [ ] T010 [US2] Escrever `tests/unit/interface/test_quadro_da_formalizacao.py`: grupo aberto, colunas, limite de sete, sinais,
  vizinhas (FR-12210 a FR-12213, FR-12233)
- [ ] T011 [US2] Criar `pkg/interface/quadro_da_formalizacao.py` (FR-12210 a FR-12214)
- [ ] T012 [US1] [US2] Escrever `tests/interface/test_quadro_do_setor.py`: grupos, aviso, botões, busca fora do endereço, aviso
  de ninguém marcado, histórico por Perfil, confirmação (B, C; SC-5921)
- [ ] T013 [US2] Refazer `formalizacao_edital.html` e criar `_formalizacao_relacao.html`; a folha `telas/formalizacao.css` (B;
  UX-3720 a UX-3723)
- [ ] T014 [US1] Criar `_formalizacao_saidas.html` (FR-12204, FR-12208; UX-3721)
- [ ] T015 [US2] Resolver `alcance=grupo` e o envio vazio em `pkg/interface/views_formalizacao.py` (FR-12216 a FR-12218)
- [ ] T016 [US4] Refazer o histórico por Perfil em `pkg/interface/views_formalizacao.py` e `_formalizacao_historico.html`
  (FR-12219, FR-12220)
- [ ] T017 [US2] A volta depois do pacote: cookie, `volta-do-pacote.js` com `tests/javascript/volta-do-pacote.test.js`, e
  `_formalizacao_confirmacao.html` (C; R-007)

## Fase 3 — A pessoa (US3; P2)

- [ ] T020 [US3] Escrever `tests/interface/test_pagina_da_pessoa_do_setor.py`: porta, conteúdo, vizinhas, volta, arquivo no painel
  (D)
- [ ] T021 [US3] Criar a view, a rota e `formalizacao_pessoa.html`, com o leitor da `157` (FR-12230 a FR-12234)
- [ ] T022 [US3] `painel=1` e a moldura na entrega do arquivo (FR-12232; R-006)

## Fase 4 — O contexto (US6; P2)

- [ ] T030 [US6] A presidência, o Edital publicado, o encerrado e o Requerimento, na página do setor e na da definição (FR-12251,
  FR-12252, FR-12254)
- [ ] T031 [US6] Os textos de quem não tem designação e os plurais (FR-12255, FR-12256)

## Fase 5 — A atividade de cada um (US1, US4; P1)

- [ ] T040 [US4] Escrever `tests/interface/test_atividades_do_setor.py`: a contagem por designação, a linha de quem saiu e os 60
  dias, a lista de Editais, a entrada (E; SC-5921, SC-5925)
- [ ] T041 [US4] Partir a providência de exportar e emitir a de quem saiu em `pkg/interface/andamento.py` (FR-12240 a FR-12242)
- [ ] T042 [US4] As contagens na lista de Editais (FR-12243)
- [ ] T043 [US4] O destino da entrada nas três portas (FR-12244; R-005)
- [ ] T044 [US6] A fase Conclusão em curso em `pkg/interface/centro.py` e `conceitos.py` (FR-12253)

## Fase 6 — O gesto único (US5; P2)

- [ ] T050 [US5] Escrever `tests/interface/test_definir_e_designar.py`: as duas ou nenhuma, só a definição, o atalho, quem não pode
  as duas (F)
- [ ] T051 [US5] Criar `pkg/formalizacao/application/disponibilizar.py` e ligá-lo à definição (FR-12245 a FR-12247)
- [ ] T052 [US5] O atalho e o formulário em `formalizacao_definicao.html` (FR-12248, FR-12249)

## Fase 7 — Fechamento

- [ ] T060 As listas literais dos guardiões: folha, vocabulário e plural (FR-12257)
- [ ] T061 [P] O número de consultas com 5 e com 45 pessoas (FR-12259; SC-5928)
- [ ] T062 Rever a jornada no navegador: a altura com 40 pessoas, o leitor, a volta, as larguras (SC-5922 a SC-5924, SC-5927)
- [ ] T063 Rever as specs `117`, `136`, `153` e `196`, com a redação anterior preservada
- [ ] T064 Percorrer o [quickstart](quickstart.md) num banco próprio, com capturas, e escrever `verificacao.md`
- [ ] T065 `rastreabilidade.md` e a linha do `README.md`
