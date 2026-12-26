# Tasks: A planilha de matrícula só com quem foi aceito

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md)

**Formato**: `[ID] [P?] [US?] descrição`. Os caminhos partem de `backend/`; `pkg` é `processo_seletivo`. Os testes vêm
antes do que provam.

## Fase 1 — O cenário

- [x] T001 Fazer `tests/fixtures/matriculas.py` registrar o aceite de cada convocado, com `aceitar=False` para quem precisa
  do estado em aberto

## Fase 2 — Quem entra e quem fica fora (US1, US2 · P1)

**Prova independente**: a planilha aberta com uma linha, no cenário de aceita, pendente e sem decisão.

- [x] T010 [US1] Escrever `tests/integration/matriculas/test_so_os_aceitos.py`: aceita, pendente e sem decisão; em aberto sem
  Requerimento; aceita sem Requerimento; aceite corrigido (FR-12260 a FR-12262; SC-5940, SC-5944)
- [x] T011 [US1] Provar, no mesmo arquivo, a igualdade com os aptos em cada caso da SC-5941 (FR-12260)
- [x] T012 [US2] Provar as três razões, a recusa sem nenhum aceito, a contagem no registro e a ausência de pessoa nele
  (FR-12263, FR-12265, FR-12266; SC-5943)
- [x] T013 [US1] [US2] Trocar `_convocados` em `pkg/matriculas/application/populacao.py` pela leitura única que devolve quem entra e
  quem fica de fora, com as razões em `pkg/matriculas/domain/nomes.py` (FR-12260 a FR-12263, FR-12267; D-001, D-002, D-006)
- [x] T014 [US2] Dizer na recusa quem ficou de fora, em `exigir_completude` (FR-12265)
- [x] T015 [US2] Levar a contagem ao registro em `pkg/matriculas/application/exportar.py` (FR-12266; D-003)
- [x] T016 [US2] Escrever a frase, os grupos por razão e a ajuda do campo em `pkg/interface/templates/interface/matriculas.html`, com
  teste em `tests/interface/test_exportacao_de_matriculas.py` (FR-12263, FR-12264; UX-3740 a UX-3742)
- [x] T017 Ajustar os testes que dependiam da regra antiga, sem perder o que cada um prova
- [x] T018 Provar que o número de consultas da composição não cresce com as convocações em aberto (plan, *Constraints*)

## Fase 3 — A hora e os documentos (US3, US4)

- [x] T020 [US3] Usar a hora institucional no nome do arquivo e no rótulo do resultado, com teste às 22:30 (FR-12268; SC-5942; D-005)
- [x] T021 [US4] Dizer na tela por onde saem os documentos, sem atalho, com teste (FR-12269)

## Fase 4 — Fechar

- [x] T030 Emendar a `031`: FR-433, FR-435, FR-447, o contrato do arquivo e o quickstart, preservando a redação anterior
- [x] T031 Escrever `rastreabilidade.md` e a linha da 219 no `README.md`
- [x] T032 `make lint check` e os diretórios tocados no PostgreSQL, com `DB_NAME` próprio
- [x] T033 Percorrer o quickstart no navegador, abrir a planilha e registrar em `verificacao.md`

## Dependências

T001 → T010 a T012 → T013 → T014 a T018. A Fase 3 é independente da 2. A Fase 4 fecha.
