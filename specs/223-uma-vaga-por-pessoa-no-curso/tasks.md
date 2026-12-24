# Tasks: Uma vaga por pessoa no curso (223)

## Fundação

- [x] T001 A leitura por outra lista, em `convocacao/application/noutra_lista.py`, e `noutraLista` no contexto do recorte
- [x] T002 [P] `antes_da_223()` e o par legado em `tests/fixtures/duas_listas.py`

## US1: a segunda chamada

- [x] T003 [US1] Testes da recusa, em `tests/integration/convocacao/test_uma_vaga_por_pessoa.py`
- [x] T004 [US1] A recusa em `verificar_chamada` e `convocar_em_sequencia`; a cópia sai de `externa.py`
- [x] T005 [US1] Duas chamadas simultâneas, em conexões separadas

## US2: a fila

- [x] T006 [US2] A parada do gesto, em `domain/alcance.py` e `fluxo.py`
- [x] T007 [US2] A frase da precedência nomeia quem está impedido
- [x] T008 [US2] A fila, o seletor, a nota e o índice da tela, com os testes em `tests/interface/test_uma_vaga_por_pessoa_na_tela.py`

## US3: o segundo aceite

- [x] T009 [US3] O predicado em `desfechos_cabiveis.py`, a guarda em `desfechar.registrar` e a nota do formulário
- [x] T010 [US3] Dois aceites simultâneos, em conexões separadas

## Fecho

- [x] T011 Emendar a FR-268 e a FR-279 da `019`, com a redação anterior preservada
- [x] T012 `AGENTS.md`: a armadilha do par de chamadas nos testes
- [x] T013 Rastreabilidade, lint, `check` e a suíte
