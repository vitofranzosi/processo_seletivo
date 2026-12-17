# Tasks: Comunicados do Edital

**Input**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: exigidos. O Princípio V pede cobertura específica de publicação, autorização e concorrência.
Rodar contra PostgreSQL, com o banco `ps_192` (`make test-pg DB_NAME=ps_192`), o diretório que a tarefa
toca, e a suíte inteira só no fim, sozinha no cluster.

**Escopo**: incremento A (US1, US3 em parte, US5, US6), incremento B (US2 e o resto da US3), incremento
C (US4). A **Phase 7b** (exceção do Processo encerrado) está liberada: a G-1 foi aprovada em 16/12. Caminhos
relativos a `backend/`.

**Antes de começar**: medir de novo o `M` (`len(TABELAS_APPEND_ONLY)`), o lote PDF/A
(`len(EXEMPLARES)`) e a faixa de identificadores, e conferir se o achado do PDF/A da `185` e da `187` já
entrou na `main` (plano, *Coordenação*).

## Phase 1: Setup

- [X] T001 Ambiente isolado. Rodar `uv sync --extra dev --extra navegador`. Criar o `.env` da worktree
  com `DB_NAME=ps_192` e `POSTGRES_DB=ps_192`. Rodar `make preparar DB_NAME=ps_192`.
- [X] T002 App `comunicados`. Criar `processo_seletivo/comunicados/{__init__,apps}.py` e os pacotes
  `domain/`, `application/` e `infrastructure/`. Acrescentar o app a `INSTALLED_APPS` em
  `config/settings/base.py`. Referência: T-001.
- [X] T003 Chave `COMUNICADOS_DO_EDITAL`: `true` em `config/settings/base.py`, e
  `_booleano(..., "false")` em `config/settings/production.py`. Acrescentar o caso do padrão desligado
  em `tests/test_configuracao_producao.py`. Referências: FR-9481, T-011.

## Phase 2: Foundational

- [X] T004 (FR-9400, FR-9405: nenhum campo de Perfil) Modelos `RascunhoDeComunicado` e `Comunicado` em `processo_seletivo/comunicados/models.py`,
  com as constraints do data-model. O `Comunicado` é append-only no ORM: `save` e `delete` recusam.
  Referências: FR-9435, FR-9436, FR-9445.
- [X] T005 Migration `processo_seletivo/comunicados/migrations/0001_comunicados.py`:
  - as duas tabelas;
  - o gatilho append-only de `comunicados_comunicado`, no molde da migration da `187`;
  - por `RunSQL`, `UNIQUE (edital_id, id)` e a FK composta do alvo (T-002).

  Ajustar a contagem por app no guardião das migrations (`tests/migrations/test_migrations.py`).
- [X] T006 `comunicados_comunicado` em `TABELAS_APPEND_ONLY`, em `processo_seletivo/seguranca/papeis.py`.
  Ajustar as contagens dos testes de migrations e de permissões. Referências: FR-9477, T-018.
- [X] T007 [P] Testes de append-only em `tests/integration/comunicados/test_append_only.py`:
  - `save` recusa;
  - `UPDATE` pelo papel de execução falha por privilégio;
  - o gatilho recusa como superusuário;
  - a FK composta recusa alvo de outro Edital.

  Referências: FR-9435, FR-9445, SC-3204.
- [X] T008 Capacidades `comunicado:elaborar` (Elaborador) e `comunicado:publicar` (Publicador) em
  `processo_seletivo/interface/identidade.py`, e as frases do Elaborador e do Publicador em
  `DESCRICOES`. Criar o teste de grafia `tests/authorization/test_papel_do_comunicado.py`. Referências:
  FR-9410, FR-9411, T-003.
- [X] T009 Guardião de estado `aceita_comunicado` em `processo_seletivo/comunicados/domain/estado.py`,
  aceitando Edital `PUBLICADO` ou `ENCERRADO` com Processo `ATIVO`, e recusando cancelado. O Processo
  encerrado entra na Phase 7b, com os seus testes. Referências: FR-9431, FR-9433, T-004.
- [X] T010 [P] Testes do guardião de estado em `tests/unit/comunicados/test_estado.py`: cada combinação
  de estado do Edital e do Processo, com o código de recusa, **exceto o Processo encerrado**, que a T045
  cobre junto com a exceção da T044. Assim nenhum teste fixa uma recusa que a Phase 7b inverte.
  Referência: SC-3202.
- [X] T011 Invólucro `comando_de_comunicado` em `processo_seletivo/comunicados/application/comando.py`:
  - trava do Processo no escopo;
  - capacidade, ou presidência pelo vínculo (`membro_ativo` com função `PRESIDENTE`). **Não** usar
    `pode_gerir_comissao` nem `base_do_aviso`, que aceitam também o Gestor (T-003);
  - `aceita_comunicado`;
  - a chave;
  - `reserve`.

  Referências: FR-9410 a FR-9414, FR-9434, T-005. Conferir se o vínculo da presidência continua valendo com o
  Processo encerrado; a T045 cobre o caso.
- [X] T012 Texto em `processo_seletivo/comunicados/domain/texto.py`:
  - `blocos(texto)`;
  - `enderecos(texto)`, com os padrões importados do compositor;
  - `problemas(titulo, texto, motivo)`, com limites, vazio e caractere sem grafia, cada um com campo e
    linha. O CPF entra na US5.

  Referências: FR-9418, FR-9419, FR-9423, FR-9454, T-007, T-008.
- [X] T013 [P] Testes do texto em `tests/unit/comunicados/test_texto.py`:
  - parágrafos por linha em branco;
  - itens com "•" e "-";
  - marcação escrita sai como texto;
  - endereços web e e-mail;
  - `javascript:` não é endereço;
  - limites;
  - `≥` apontado com a linha.

## Phase 3: User Story 1 — escrever, conferir e publicar, e o candidato ler (P1) 🎯 MVP

**Goal**: a jornada do cenário 1 do quickstart. **Independent Test**: publicar e ler sem mudar nenhum
estado (SC-3200, SC-3202).

### Composição e PDF

- [X] T014 [US1] `render_documento(..., com_links=False)` em
  `processo_seletivo/publicacoes/infrastructure/pdf.py`. O laço das anotações do ramo com navegação vira
  função comum, e o ramo sem navegação a chama quando `com_links=True`. Os bytes de quem não pede não
  mudam. Referências: FR-9422, T-010, D-004.
- [X] T015 [P] [US1] Testes do link na família em `tests/unit/publicacoes/test_links_sem_navegacao.py`:
  - com `com_links=True`: `/URI`, `mailto:`, `/F 4`, e o endereço partido sem link;
  - sem a opção: os bytes do documento da prorrogação são idênticos aos de antes.
- [X] T016 [US1] Documento em `processo_seletivo/comunicados/infrastructure/documento.py`:
  - `conteudo_do_comunicado(...)`, o JSON canônico do data-model;
  - `render_comunicado_pdf(conteudo, previa=False)`, com timbre, identificação, título, blocos (um
    `escrever` por parágrafo e `_item` por item), frase do caráter informativo, autoridade e
    integridade, nesta ordem, `estrito=True` e `com_links=True`;
  - a prévia, com `marca="PRÉVIA"` e a linha "Prévia — sem valor de publicação".

  Referências: FR-9424, FR-9426, FR-9427, FR-9429.
- [X] T017 [P] [US1] Testes do documento em `tests/unit/comunicados/test_documento.py`:
  - é determinístico;
  - tem a frase fixa;
  - não contém "assinad";
  - os itens têm o marcador;
  - os endereços dos links saem como as palavras de "endereços sem link";
  - 6.000 caracteres compostos em menos de 1 s (a meta do plano).

### Comandos

- [X] T018 [US1] Rascunhos em `processo_seletivo/comunicados/application/rascunhos.py`:
  `criar_rascunho`, `gravar_rascunho` (revisão por `UPDATE` condicionado, com os avisos de `problemas()`)
  e `descartar_rascunho`, com os eventos de trilha. Referências: FR-9416 a FR-9420, FR-9453, FR-9457,
  `contracts/atos.md`.
- [X] T019 [US1] Prévia e publicação em `processo_seletivo/comunicados/application/publicar.py`:
  - `assinatura_da_previa` (T-006);
  - `previa(...)`;
  - `publicar(...)`, na sequência de `contracts/atos.md` (conteúdo, autoridade, número, assinatura,
    declaração, composição, gravação, trilha);
  - o `IntegrityError` vira 409.

  Referências: FR-9425, FR-9428 a FR-9436, FR-9450 a FR-9452, FR-9455, FR-9456, FR-9464, FR-9475.
- [X] T020 [US1] Leituras em `processo_seletivo/comunicados/application/leitura.py`:
  - `publicos_do_edital` (o seletor único, T-019);
  - `documento_publico`;
  - `do_centro`;
  - `da_gestao`;
  - `detalhe`.
- [X] T021 [P] [US1] Testes de integração em `tests/integration/comunicados/test_publicar.py`:
  - publicar com Edital `PUBLICADO` e `ENCERRADO` com Processo ativo;
  - a recusa com Edital cancelado;
  - prévia desatualizada (texto, número, data);
  - declaração ausente;
  - autoridade inabilitada;
  - falha de composição sem gravação nem trilha;
  - a trilha sem o texto;
  - o retrato de estado antes e depois idêntico (Edital, Processo, período, Cronograma, inscrições,
    resultados, convocações, validade, avisos).

  Referências: FR-9401, SC-3202.
- [X] T022 [P] [US1] Testes de concorrência em `tests/integration/comunicados/test_concorrencia.py`
  (`transaction=True`):
  - 100 pares de publicação, com números distintos e consecutivos;
  - repetição pela chave;
  - gravação concorrente do rascunho, com o texto preservado.

  Referências: FR-9450, FR-9451, FR-9453, SC-3203.

### Gestão

- [X] T023 [US1] A página do rascunho, onde se escreve, confere e publica (R1, UX-1206):
  - as views em `processo_seletivo/interface/comunicados.py` e as rotas em
    `processo_seletivo/interface/urls.py`. Um POST com `acao=previa` grava e mostra a prévia; um com
    `acao=publicar` confere a assinatura e publica;
  - o template `interface/templates/interface/comunicado_rascunho.html`, conforme `contracts/telas.md`
    §3, com a variação de cada combinação de permissões, a orientação curta com os caminhos recolhidos
    (UX-1201) e o botão de publicar desabilitado depois de mudança no texto (`comunicados.js`, com o
    servidor como garantia);
  - a prévia em PDF com `no-store`.

  Referências: FR-9404 (orientação e declaração), FR-9413, FR-9415, FR-9422, UX-1201 a UX-1204, UX-1206, UX-1208, UX-1210.
- [X] T024 [US1] Cartão "Documentos publicados" em `processo_seletivo/interface/views.py` (contexto do
  Centro) e `interface/templates/interface/centro_do_edital.html`, conforme `contracts/telas.md` §1. No
  cartão "Ações e consultas do Edital", "Comunicados do Edital" ao lado de "Avisos aos candidatos", os
  dois com o canal (R2); a linha "Conteúdo imutável" sem mudança. Referências: FR-9466, UX-1200,
  UX-1211, T-023.
- [X] T025 [US1] Folha `interface/static/interface/telas/comunicados.css` e o contador progressivo
  `comunicados.js`, pelo bloco `estilo_da_pagina`, sem inline. Toda classe citada nos templates tem
  regra. Referência: T-020.
- [X] T026 [US1] Linhas das recusas 404 novas em
  `../specs/033-navegacao-por-capacidade/inventario-das-negativas.md` e o módulo em
  `MODULOS_DE_VIEW` de `tests/test_gramatica_das_portas.py`. Referência: FR-9414.

### Portal

- [X] T027 [US1] Página pública:
  - as rotas `portal:comunicado` e `portal:comunicado-documento` em `processo_seletivo/portal/urls.py`;
  - as views em `processo_seletivo/portal/views.py`, pelo seletor único;
  - o template `portal/templates/portal/comunicado.html`;
  - o filtro de blocos com autoescape e links `http`, `https` e `mailto` com
    `rel="noopener noreferrer"`.

  Conforme `contracts/telas.md` §9. Referências: FR-9416, FR-9421, FR-9471, UX-1209, D-007.
- [X] T028 [US1] Lista "Edital e documentos":
  - o comunicado entra em `portal/templates/portal/_documentos_do_edital.html`;
  - a condição da seção em `selecao.html` passa a considerar comunicado (a emenda à FR-133 da `024`);
  - o contexto em `portal/views.py` (`selecao`), com uma consulta a mais;
  - as regras em `portal/static/portal/portal.css`.

  Referências: FR-9470, FR-9472, FR-9479.
- [X] T029 [P] [US1] Testes do portal em `tests/portal/test_comunicados_publicos.py`:
  - a lista e a ordem;
  - a seção com um ato normativo;
  - a página;
  - os links seguros;
  - o PDF pelos bytes gravados com ETag;
  - 404 para número inexistente e id de rascunho;
  - o orçamento de consultas constante em 1, 5 e 30 comunicados;
  - o cabeçalho e o Cronograma inalterados;
  - a página continua com o Edital cancelado;
  - nem a lista nem a página mostram quem publicou, só a autoridade (FR-9465).
- [X] T030 [P] [US1] Testes de interface em `tests/interface/test_comunicados_gestao.py` e
  `test_comunicados_permissoes.py`:
  - as cinco combinações de permissão, na tela e no servidor;
  - o Gestor (`comissao:gerir`) sem papel Elaborador nem Publicador e sem presidência: não elabora nem
    publica, e recebe a recusa do inventário (FR-9411);
  - a chave desligada;
  - o orçamento do Centro.

  Referências: SC-3210, FR-9481.

## Phase 4: User Story 2 — tornar sem efeito, com ou sem substituto (P1)

**Goal**: o cenário 2 do quickstart. **Independent Test**: o nº 1 mantém bytes e endereço, e a marca
aparece em todas as superfícies (SC-3204).

- [X] T031 [US2] Situação derivada em `processo_seletivo/comunicados/domain/situacao.py` e no seletor
  único: o ato que torna sem efeito por junção à esquerda, sem consulta por item. Referências: FR-9444,
  FR-9447.
- [X] T032 [US2] Os atos do sem efeito, conforme `contracts/atos.md`:
  - `preparar_substituto` e `desligar_do_alvo` em `processo_seletivo/comunicados/application/rascunhos.py`;
  - `previa_do_sem_efeito` e `publicar_sem_efeito` em `publicar.py`, **sem rascunho**, com o texto
    gerado e só com a capacidade de publicar;
  - `publicar` passa a gravar o alvo e o motivo, e a recusar `comunicado_ja_sem_efeito` e
    `alvo_so_sem_efeito`;
  - o documento do substituto ganha a frase "torna sem efeito o Comunicado nº N, de …, motivo" antes do
    texto.

  Referências: FR-9440, FR-9441, FR-9442, FR-9443, FR-9446, FR-9449, FR-9458.
- [X] T033 [US2] Telas:
  - `interface/templates/interface/comunicado_sem_efeito.html` (`contracts/telas.md` §7);
  - o detalhe `comunicado_detalhe.html` (§6);
  - a marca na lista da gestão, no cartão, na lista pública e na página pública (§8, §9).

  Referências: FR-9448, FR-9468, UX-1205, UX-1207.
- [X] T034 [P] [US2] Testes em `tests/integration/comunicados/test_sem_efeito.py`:
  - o substituto só marca na publicação;
  - os bytes e o resumo iguais antes e depois;
  - 100 pares concorrentes sobre o mesmo alvo, com exatamente um por par;
  - o só sem efeito não é alvo;
  - o substituto tornado sem efeito não restabelece;
  - o rascunho órfão de alvo é recusado e continua disponível; `desligar_do_alvo` o faz publicável como
    comunicado comum (FR-9458);
  - quem só publica faz o "Só tornar sem efeito" do começo ao fim, e nenhum rascunho fica gravado.

  Referências: SC-3203, SC-3204.

## Phase 5: User Story 3 — ver e acompanhar na gestão (P2)

**Goal**: a página dos comunicados, o relatório e o histórico. **Independent Test**: o cenário 3 do
quickstart, e o relatório com publicado e sem efeito.

- [X] T035 [US3] Página "Comunicados do Edital":
  - `interface/templates/interface/comunicados.html` (`contracts/telas.md` §2);
  - os rascunhos concorrentes com autor e instante;
  - o estado vazio de cada permissão;
  - as tabelas como cartões no estreito.

  Referência: FR-9467.
- [X] T036 [US3] Relatório do Edital:
  - `_documentos_dos_comunicados` em `processo_seletivo/interface/relatorio_do_edital.py`, e a junção;
  - o PDF do relatório, em `relatorio_pdf.py`.

  Referências: FR-9469, T-022.
- [X] T037 [US3] Histórico e trilha:
  - os rótulos em `processo_seletivo/interface/views.py` (Histórico do Edital) e em
    `processo_seletivo/interface/relatorio_trilha.py`;
  - os agregados na união de `processo_seletivo/auditoria/selectors.py`.

  Referências: FR-9469, FR-9475, T-013.
- [X] T038 [P] [US3] Testes:
  - página, cartão com 30 comunicados e relatório (página e PDF) em
    `tests/interface/test_comunicados_gestao.py`;
  - o Histórico, com os rótulos e sem o texto, em `tests/interface/test_historico_do_comunicado.py`.

## Phase 6: User Story 5 — proteção contra CPF (P2)

**Goal**: o cenário 5 do quickstart. **Independent Test**: SC-3205.

- [X] T039 [US5] `cpfs(texto)` em `processo_seletivo/comunicados/domain/texto.py`, com
  `cpf_valido` e `mascarar_cpf` de `inscricoes/domain/pessoais.py`, e o problema `comunicado_com_cpf` em
  `problemas()`: aviso ao guardar e na prévia, recusa na publicação. Referências: FR-9461, FR-9462,
  T-009, D-005.
- [X] T040 [US5] Orientação sobre dados pessoais na elaboração e o texto de cada aviso. Referências:
  FR-9460, FR-9463, UX-1210.
- [X] T041 [P] [US5] Teste em `tests/unit/comunicados/test_cpf.py`, parametrizado com semente fixa:
  - 1.000 válidos, todos apontados;
  - 1.000 com dígito errado, nenhum apontado;
  - nem CNPJ, nem telefone pontuado, nem data, nem onze dígitos repetidos, nem pedaço de sequência
    maior;
  - o aviso nunca contém o número inteiro.

  Referência: SC-3205.

## Phase 7: User Story 4 — depois do encerramento (P2)

**Goal**: o cenário 4 do quickstart. **Independent Test**: Edital encerrado aceita; cancelado recusa.

- [X] T042 [US4] Interface com o Edital `ENCERRADO`: o cartão e as telas aparecem. Com o Edital
  cancelado, só o descarte de rascunho, e nenhuma ação de publicar. Referências: FR-9431, FR-9433,
  FR-9457.
- [X] T043 [P] [US4] Testes:
  - em `tests/integration/comunicados/test_publicar.py`: encerrar e cancelar com rascunho aberto não
    são impedidos (FR-9459), e o Edital encerrado continua encerrado depois de publicar;
  - em `tests/interface/test_comunicados_gestao.py`: as telas no Edital cancelado.

### Phase 7b: a exceção do Processo encerrado (G-1, aprovada em 16/12/2026)

- [X] T044 [US4] Aceitar Processo `ENCERRADO` com Edital `ENCERRADO` em `aceita_comunicado`
  (`processo_seletivo/comunicados/domain/estado.py`), com o comentário que cita a G-1. Gravar
  `processo_encerrado=true` no ato e na trilha, e a linha "Publicado com o Processo encerrado" no
  detalhe. O cartão e as telas aparecem também com o Processo encerrado. Conferir que o vínculo da
  presidência continua valendo depois do encerramento; se não, só os papéis autorizam. Referência:
  FR-9432.
- [X] T045 [P] [US4] Testes em `tests/unit/comunicados/test_estado.py`, mais um de integração em
  `tests/integration/comunicados/test_publicar.py`:
  - publicar e tornar sem efeito com o Processo encerrado são aceitos, e o Processo e o Edital continuam
    encerrados;
  - o Processo cancelado continua recusado;
  - a exceção não alcança nenhum outro ato: uma Retificação, uma prorrogação e um aviso continuam
    recusados com o Processo encerrado;
  - `ensure_processo_accepts_changes` não mudou.

## Phase 8: User Story 6 — o comunicado não vaza (P3)

**Goal**: o cenário 6 do quickstart. **Independent Test**: SC-3207, SC-3208.

- [X] T046 [P] [US6] Guardião de leitores em `tests/test_dependencia_do_comunicado.py`, no molde de
  `test_dependencia_da_convocacao.py`: a lista permitida da T-014, a prova de alcance e as entradas que
  existem. Referências: FR-9402, SC-3208.
- [X] T047 [P] [US6] Testes de exclusão em `tests/integration/comunicados/test_nao_viaja.py`:
  - reaproveitar, aplicar modelo e importar a partir de Edital com comunicado e rascunho dão zero de
    cada;
  - o arquivo de importação com a chave `comunicados` é recusado.

  Referências: FR-9473, SC-3207.
- [X] T048 [P] [US6] Assistente: um caso em `tests/unit/duvidas/test_importacoes.py` de que
  `processo_seletivo.duvidas` não importa os comunicados. Referência: FR-9474.
- [X] T049 [P] [US6] Aviso: um teste de que publicar e tornar sem efeito não criam aviso nem mensagem na
  fila de despacho. Fica em `tests/integration/comunicados/test_publicar.py`. Referência: FR-9403.

## Phase 9: Polish & Cross-Cutting

- [X] T050 PDF/A, no lote que estiver na `main` no rebase:
  - `Exemplar("comunicado", …)` em `tests/pdfa/exemplares.py` e `EXERCITA["comunicado"]` em
    `tests/unit/publicacoes/test_conformidade_pdfa.py`;
  - as contagens e o nome do teste dos tipos;
  - `tests/pdfa/test_exemplares.py`;
  - o comentário do job `pdfa` em `../.github/workflows/backend.yml`;
  - a emenda textual à FR-8150 em `../specs/178-documentos-em-pdfa/spec.md`.

  Referências: FR-9476, SC-3206, T-017.
- [X] T051 [P] Vocabulário em `tests/test_vocabulario_do_comunicado.py`, com a lista literal dos
  templates novos. Referências: UX-1205, T-021.
- [X] T052 [P] Jornada no navegador em `tests/navegador/test_jornada_do_comunicado.py`: o cenário 1 e o
  cenário 2 inteiros, mais o celular a 375 px sem rolagem horizontal. Referências: SC-3200, SC-3209.
- [X] T053 Documentação:
  - em `../AGENTS.md`: o `M` medido (T-018), o lote PDF/A medido e a chave `COMUNICADOS_DO_EDITAL`
    desligada em produção, com o porquê;
  - a nota das Novidades **não** entra aqui: entra com a liberação (T056);
  - em `../README.md`: a linha da `192` atualizada.

  Referência: FR-9477.
- [X] T054 Matriz `../specs/192-comunicados-do-edital/rastreabilidade.md`, com cada FR, SC e UX e o
  teste correspondente. Rodar `tests/test_citacoes_de_requisito.py`.
- [X] T055 Verificação final: `make lint check` (os dois passos do lint) e `make test-pg DB_NAME=ps_192`,
  sozinho no cluster. Percorrer o quickstart pela interface, com cronômetro no cenário 1 (SC-3201).
- [X] T056 Registro das condições de liberação: um `doc/` que diga o estado de L-1 e L-2, e que a chave
  continua desligada em produção até ele dizer que estão cumpridas. Na liberação, e só nela, a nota em
  `processo_seletivo/novidades/novidades.toml`, segundo `../doc/curadoria-das-novidades.md`. Referências:
  FR-9478, FR-9480.
- [X] T057 Auditoria de UI/UX no navegador, em
  `../specs/192-comunicados-do-edital/auditoria-de-ui.md`, no molde da da `187`. Percorrer o quickstart
  pelo navegador do app a 1280 × 900 e a 375 × 812, com cada combinação de permissões, e registrar:
  - os passos;
  - os achados, com gravidade e correção;
  - o que continua bom;
  - o que não foi verificado.

  Conferir em especial:
  - a página única (o botão de publicar desabilitado depois de mudar o texto);
  - a orientação recolhida;
  - o par aviso × comunicado no Centro;
  - a marca "Sem efeito";
  - a página pública sem rolagem horizontal;
  - o console sem violação de CSP.

  Corrigir antes do PR o que for de gravidade alta. Referências: SC-3209, UX-1200 a UX-1211.

## Dependencies & Execution Order

- **Setup (T001–T003)** → **Foundational (T004–T013)** → as histórias.
- **US1 (T014–T030)** é o MVP. A US2 depende da US1 (`publicar`, telas e seletor). A US3 depende da US1,
  e a parte do sem efeito, da US2. A US5 só depende de T012 e T019. A US4 depende da US1, e a Phase 7b
  da T009. A US6 pode correr junto da US1 depois de T004.
- **Polish**: T050 depois de T016; T052 depois da US2; T057 depois da US2 e da US3, antes da T055; T054
  e T055 no fim; T056 antes de qualquer
  pedido de liberação em produção.

### Paralelo

- Na Foundational: T007, T010 e T013 em paralelo, depois dos modelos e do texto.
- Na US1: T015 e T017 junto de T018 a T020; T021, T022, T029 e T030 depois das telas.
- A US5 (T039 a T041) e a US6 (T046 a T049) em paralelo com a US2.

## Implementation Strategy

1. **MVP = US1**: publicar e ler, com a chave, os guardiões e o PDF/A. Demonstrável sozinho.
2. **US2**: a correção, que o produto exige antes de qualquer uso real.
3. **US3, US5 e US6**: as superfícies, o CPF e as exclusões.
4. **US4**: o Edital encerrado entra junto da US1, nas mesmas regras; a Phase 7b, a exceção aprovada
   da G-1, logo depois.
5. **Um PR**, com um commit por fase, como na `187`. O merge é do usuário. A chave fica desligada em
   produção até L-1 e L-2.
