# Tasks: Configurar o sorteio sem erro de preenchimento

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
[contracts/leitura-do-sorteio.md](contracts/leitura-do-sorteio.md)

**Testes**: antes do código de cada fase, na camada que prova o requisito.

## Phase 1: Proteções

- [x] T001 Congelar os rótulos do documento na redação 1 e o texto da vigente, em `backend/tests/unit/publicacoes/test_documento_nao_segue_os_nomes_da_tela.py` (FR-11143, SC-4904)
- [x] T002 Extrair `fim_das_inscricoes()` e `limite_inviavel()` de `_extracao_inviavel` em `editais/domain/validation.py`, sem mudar achado nenhum; os testes da `102` provam (FR-11111, R-003)

## Phase 2: Os nomes (US5)

- [x] T003 [US5] Teste da fonte única e dos nomes antigos ausentes, em `backend/tests/interface/test_nomes_do_sorteio.py` (FR-11140, FR-11141, SC-4903)
- [x] T004 [US5] Criar `editais/domain/nomes_do_sorteio.py` com os doze nomes e os rótulos das opções (R-001)
- [x] T005 [US5] Retificação, "O que mudou" e assistente de dúvidas leem a tabela: `interface/retificacao.py`, `publicacoes/domain/alteracoes.py`, `duvidas/domain/respostas.py`, `interface/views.py`
- [x] T006 [US5] Revisão e mensagem de caractere sem grafia leem a tabela: `interface/revisao.py`, `editais/domain/validation.py` (R-002)
- [x] T007 [US5] "Extração" no lugar de "ocorrência" na condução: `sorteio.html`, `sorteios/`, `interface/andamento.py`, `interface/views.py` (FR-11142)

## Phase 3: As mensagens (US4)

- [x] T008 [US4] Teste de cada recusa: nome do campo, de qual sorteio fala, nenhum identificador, em `backend/tests/unit/editais/test_recusas_do_sorteio_na_lingua_da_tela.py` (FR-11115 a FR-11118, SC-4902)
- [x] T009 [US4] Teste de que aceitação, código, severidade e ordem não mudam, no mesmo arquivo (FR-11119, SC-4905)
- [x] T010 [US4] Reescrever as frases em `editais/domain/perfis.py`, e dizer de qual sorteio falam em `perfis.py`, `validation.py` e `editais/application/draft.py`
- [x] T011 [US4] Só a Etapa que habilita no sorteio próprio: recusa que explica e diz como voltar (FR-11117)

## Phase 4: A leitura (US1, US2, US3, US6)

- [x] T012 [US1] Teste da data que vale, da origem e do Evento ignorado, em `backend/tests/unit/interface/test_leitura_do_sorteio.py` (FR-11100 a FR-11103, FR-11105, SC-4900)
- [x] T013 [US2] Teste dos cinco estados e da precedência, no mesmo arquivo (FR-11110, FR-11111)
- [x] T014 [US3] Teste do texto igual ao do documento e do que falta (FR-11126, FR-11128)
- [x] T015 [US6] Teste do caminho e da janela: três dias, um minuto, sem período, inviável, fonte com horário (FR-11121 a FR-11125)
- [x] T016 [US1] Criar `interface/leitura_do_sorteio.py`
- [x] T017 [US1] Teste do fragmento: conteúdo, porta, prefixo, nada gravado e nenhuma consulta à Caixa, em `backend/tests/interface/test_leitura_do_sorteio_na_composicao.py` (FR-11107, FR-11114, UX-2801)
- [x] T018 [US1] Fragmento e rota em `interface/views.py` e `interface/urls.py`

## Phase 5: O bloco do Edital (US1, US2, US3, US6)

- [x] T019 [US1] Teste da página: ordem das partes, ajuda, linha, estado, frase, caminho, nada consultado, no arquivo de T017 (FR-11104, FR-11110, FR-11113, FR-11129 a FR-11131, FR-11134, UX-2800, UX-2805)
- [x] T020 [US1] `_campos_do_sorteio.html` e `_leitura_do_sorteio.html`; `compor_classificacao.html` passa a usá-los
- [x] T021 [US3] `grupos/mapa-do-certame.css`, partilhada com a Revisão, e `telas/compor-classificacao.css` (UX-2802, UX-2804)
- [x] T022 [US4] "Como preencher": um item por campo, com a frase da ajuda (FR-11133), e sem número de exemplo (FR-11120)

## Phase 6: O cartão, a tabela e a simulação (US2, US3)

- [x] T023 [US2] Teste do cartão: usa o do Edital com a data, sem ajuda visível, campos só para quem abre, frase do corte (FR-11106, FR-11127, FR-11132, UX-2800)
- [x] T024 [US2] `_marco.html` com os mesmos parciais e a frase do corte
- [x] T025 [US2] `classificacao.js`: a ordem lê o estado; os cartões repetem a extração do Edital; teste em `backend/tests/javascript/classificacao.test.js` (FR-11112)
- [x] T026 [US2] Simulação: lista de quantidade zero sugerida com dez (FR-11135)

## Phase 7: A Revisão (US5, US6)

- [x] T027 [US6] Janela de cada sorteio na Revisão, em `interface/revisao.py`, com teste em `backend/tests/unit/interface/test_revisao.py` (FR-11123)

## Phase 8: Fechamento

- [x] T028 `make lint check` e a suíte inteira contra PostgreSQL
- [x] T029 Percorrer o quickstart no navegador, a 375 px e 1280 px, por teclado e em somente leitura; registrar em `verificacao.md` (SC-4900, SC-4901, SC-4906, UX-2803)
- [x] T030 `rastreabilidade.md` com cada requisito e a prova dele
## Phase 9: O refinamento (pedido pelo usuário antes do PR)

- [x] T033 [US1] Ajuda em frase e resto, com teste do que fica à vista (FR-11145)
- [x] T034 [US1] As duas saídas para duas datas, e "cedo demais" junto da data, com teste (FR-11146, FR-11147)
- [x] T035 [US3] Regras em lista, prévia recolhida e caminho compacto (FR-11126, FR-11130, UX-2806)
- [x] T036 [US3] Regras usuais: constante, comparação com os modelos, oferta, uso e desfazer (FR-11150 a FR-11153)
- [x] T038 [US1] O último concurso pelo número em branco, a conferência sem fonte e a resposta que sai quando o campo muda (FR-11154 a FR-11156)
- [x] T039 [US1] O dia da semana na opção do Evento (FR-11157)
- [x] T037 Comparação das três versões, nos dois cenários e nas duas larguras (SC-4909)

## Phase 10: Depois do merge

- [ ] T031 Visão do Sistema e nota das Novidades, depois do merge, em PR próprio
- [ ] T032 Teste com ao menos três pessoas e leitor de tela (SC-4907, SC-4908), feito pela equipe

## Dependencies

T001 e T002 antes de tudo. T004 antes de T005 a T011 e de T016. T016 antes de T018 a T027. T031 e T032 ficam para depois do merge.

## Implementation Strategy

As fases 2 e 3 já entregam valor sozinhas, mas a FR-11140 pede os nomes em todas as telas na mesma entrega: sai um PR só.
