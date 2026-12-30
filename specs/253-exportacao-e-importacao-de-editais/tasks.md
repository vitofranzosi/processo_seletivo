# Tasks: exportar e importar Editais entre instalações (253)

## Fundação

- [x] T001 Limites e contrato em `editais/exportacao/__init__.py` e `config/settings/base.py`
- [x] T002 `arquivo.py`: empacotar e abrir, com as dez conferências de `contracts/arquivo.md` (FR-15710 a FR-15714)
- [x] T003 `_copiar_anexos` e `copiar_conteudo` recebem a origem dos bytes (D-008, FR-15724)

## US1 e US5 — exportar, importar e recusar

- [x] T010 `exportar_edital`: versão vigente, anexos, origem, registro (FR-15700 a FR-15709)
- [x] T011 `conferir_edital_exportado` e `importar_edital_exportado` (FR-15720 a FR-15729)
- [x] T015 A fonte do sorteio escolhida na conferência (D-013, FR-15745)
- [x] T012 Tela de exportar e botão na página do Edital (UX-4550, UX-4551)
- [x] T013 "Partir de um arquivo" reconhece o tipo; conferência e confirmação na mesma página (UX-4552 a UX-4554, UX-4557)
- [x] T014 Faixa de origem na composição (FR-15770)

## US2 — as diferenças entre as instalações

- [x] T020 `instalacao.py`: recursos, fontes e diferenças com nível e alcance (FR-15740 a FR-15744)
- [x] T021 Bloco na conferência e no registro (UX-4555)

## US3 — o que se refaz depois de publicar

- [x] T030 Leitura do que existia, pela interface, e `refazer.py` (FR-15705, FR-15750)
- [x] T031 Lista na conferência, na composição e na página do Edital publicado (FR-15751, UX-4556)

## US4 — o que mudou desde a importação

- [x] T040 `retrato.py` e gravação no registro (FR-15760 a FR-15762)
- [x] T041 Lista na Revisão (FR-15763, UX-4559)

## Evidências e fechamento

- [x] T050 Os seis modelos do GPS, da exportação à publicação no destino (SC-8650)
- [x] T051 Certame nos dois Editais: recurso, convocação com documentos, requerimento e encerramento (SC-8651)
- [x] T052 Arquivo com dez anexos e mais de 20 MB pela interface (SC-8652); versão anterior e posterior; Retificação vigente e futura
- [x] T053 Texto do documento publicado nos dois lados (SC-8655)
- [x] T054 Jornada no navegador
- [x] T055 Manual de implantação, `AGENTS.md`, ajuda da página "Arquivo de configuração" e protótipo corrigido
- [ ] T058 Nota das Novidades e Visão do Sistema — depois do merge, como manda a curadoria
- [x] T056 `rastreabilidade.md`, `estado.md`, lint e suíte
- [ ] T057 Sessão com uma pessoa da equipe (SC-8656) — humano
