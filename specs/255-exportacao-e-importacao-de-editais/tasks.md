# Tasks: exportar e importar Editais entre instalações (255)

## Fundação

- [x] T001 Limites e contrato em `editais/exportacao/__init__.py` e `config/settings/base.py`
- [x] T002 `arquivo.py`: empacotar e abrir, com as dez conferências de `contracts/arquivo.md` (FR-15910 a FR-15914)
- [x] T003 `_copiar_anexos` e `copiar_conteudo` recebem a origem dos bytes (D-008, FR-15924)

## US1 e US5 — exportar, importar e recusar

- [x] T010 `exportar_edital`: versão vigente, anexos, origem, registro (FR-15900 a FR-15909)
- [x] T011 `conferir_edital_exportado` e `importar_edital_exportado` (FR-15920 a FR-15929)
- [x] T015 A fonte do sorteio escolhida na conferência (D-013, FR-15945)
- [x] T012 Tela de exportar e botão na página do Edital (UX-4700, UX-4701)
- [x] T013 "Partir de um arquivo" reconhece o tipo; conferência e confirmação na mesma página (UX-4702 a UX-4704, UX-4707)
- [x] T014 Faixa de origem na composição (FR-15970)

## US2 — as diferenças entre as instalações

- [x] T020 `instalacao.py`: recursos, fontes e diferenças com nível e alcance (FR-15940 a FR-15944)
- [x] T021 Bloco na conferência e no registro (UX-4705)

## US3 — o que se refaz depois de publicar

- [x] T030 Leitura do que existia, pela interface, e `refazer.py` (FR-15905, FR-15950)
- [x] T031 Lista na conferência, na composição e na página do Edital publicado (FR-15951, UX-4706)

## US4 — o que mudou desde a importação

- [x] T040 `retrato.py` e gravação no registro (FR-15960 a FR-15962)
- [x] T041 Lista na Revisão (FR-15963, UX-4709)

## Evidências e fechamento

- [x] T050 Os seis modelos do GPS, da exportação à publicação no destino (SC-8900)
- [x] T051 Certame nos dois Editais: recurso, convocação com documentos, requerimento e encerramento (SC-8901)
- [x] T052 Arquivo com dez anexos e mais de 20 MB pela interface (SC-8902); versão anterior e posterior; Retificação vigente e futura
- [x] T053 Texto do documento publicado nos dois lados (SC-8905)
- [x] T054 Jornada no navegador
- [x] T055 Manual de implantação, `AGENTS.md`, ajuda da página "Arquivo de configuração" e protótipo corrigido
- [ ] T058 Nota das Novidades e Visão do Sistema — depois do merge, como manda a curadoria
- [x] T056 `rastreabilidade.md`, `estado.md`, lint e suíte
- [ ] T057 Sessão com uma pessoa da equipe (SC-8906) — humano
