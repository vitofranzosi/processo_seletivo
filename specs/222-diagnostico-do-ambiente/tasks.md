# Tasks: Diagnóstico do ambiente — o núcleo de verificações

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Formato**: `[ID] [P?] [US?] descrição`. `[P]` pode correr em paralelo; `[USn]` é a história que a
tarefa serve. Os caminhos partem de `backend/`, salvo os que começam por `implantacao/`, `doc/` ou
`.github/`. `app/` é `processo_seletivo/diagnostico/`.

**Testes**: cada tarefa de teste vem **antes** da tarefa que a satisfaz, e deve falhar antes dela.

## Fase 1 — Domínio (sem banco, sem Django)

- [x] T001 [P] `app/domain/nomes.py`: as seis situações, os quatro níveis, as três criticidades, as
  três aplicabilidades, as duas origens, os quatro vereditos e as quatro situações de capacidade,
  com a grafia de `contracts/saidas.md` (FR-12408, FR-12409, FR-12445, FR-12446).
- [x] T002 [P] `tests/unit/diagnostico/test_consolidacao.py`: a tabela de pelo menos trinta
  combinações — uma crítica em falha entre trinta operacionais; crítica "não verificado"; crítica
  "não configurado"; importante em falha; só atenções; tudo "não se aplica"; a ordem das quatro
  regras (FR-12447, FR-12448, SC-6006).
- [x] T003 `app/domain/consolidacao.py`: `veredito(resultados)` e `capacidades(resultados,
  dependencias)`, puras, com a mesma regra e os dois vocabulários (FR-12447, FR-12448, FR-12450,
  FR-12452).
- [x] T004 [P] `tests/unit/diagnostico/test_tolerancias.py`: cada linha das cinco tabelas de
  "Tolerâncias e limites", no limite exato e um passo além (FR-12422, FR-12428, FR-12437,
  FR-12444).
- [x] T005 `app/domain/tolerancias.py`: rotinas, evidências, volumes (percentual e quantidade, o
  pior dos quatro) e entrada dos candidatos, como constantes e funções puras (D-003).
- [x] T006 [P] `tests/unit/diagnostico/test_evidencia.py`: cada linha da tabela de recusas de
  `contracts/evidencias-da-infraestrutura.md`, §4 — ausente, malformada, sem fuso, futura, maior
  que 4 KiB, atalho, gravável pela aplicação — e a ordem "recusa por escrita antes de ler"
  (FR-12442, SC-6007).
- [x] T007 `app/domain/evidencia.py`: leitura de `chave=valor`, as recusas e a conversão em
  situação (FR-12440 a FR-12442, FR-12444, D-008).

## Fase 2 — Fundação (bloqueia as histórias)

- [x] T010 `app/apps.py`, `app/__init__.py` e `INSTALLED_APPS` em `config/settings/base.py`, com o
  comentário da direção da dependência (D-001).
- [x] T011 `app/models.py` e `app/migrations/0001_inicial.py`: `ExecucaoDoDiagnostico` e
  `ExecucaoDeRotina`, com as restrições e o índice do data-model. **Fora** de
  `TABELAS_APPEND_ONLY`, com o comentário do porquê (FR-12453, D-006).
- [x] T012 O guardião de contagem de migrations por app acompanha a app nova e a migration de
  `identidade` da T050.
- [x] T013 [P] `tests/test_diagnostico_e_ponta.py`: nenhum arquivo fora de `app/` importa
  `processo_seletivo.diagnostico`, salvo `diagnostico.rotinas` a partir de
  `management/commands/` e a rota em `config/urls.py` (FR-12400, D-001, D-002).
- [x] T014 [P] `tests/unit/diagnostico/test_catalogo.py`: o catálogo em código confere, linha a
  linha, com as tabelas 1 e 3 de `contracts/verificacoes.md` — código, grupo, criticidade,
  aplicabilidade, contínua, validade, responsável e dependência das capacidades (FR-12406,
  FR-12449, FR-12450, D-018).
- [x] T015 `app/catalogo.py`: as vinte e seis verificações e as oito capacidades, com os dois
  textos de cada uma — o que depende e o que fazer (FR-12406, FR-12449).
- [x] T016 [P] `tests/integration/diagnostico/test_execucao.py`: uma verificação que estoura o
  tempo, uma que levanta exceção, o prazo da execução esgotado no meio, a segunda execução
  simultânea, e o banco fora do ar (FR-12411 a FR-12414, e os casos-limite "a própria verificação
  quebra", "execução simultânea" e "banco indisponível").
- [x] T017 `app/application/executar.py`: a trava consultiva, o tempo-limite cooperativo, a captura
  de exceção como "não verificado" com a classe do erro, a consolidação e a gravação da execução
  (FR-12411 a FR-12415, FR-12453, D-004, D-005, D-007).
- [x] T018 `app/application/leitura.py`: a última contínua e a última completa, o resultado mais
  recente por verificação, a validade e o veredito refeito (FR-12455, D-007), com teste do
  resultado vencido.
- [x] T019 `config/settings/base.py` e `.env.example`: `DIAGNOSTICO_EVIDENCIAS_DIR`,
  `DIAGNOSTICO_VOLUMES` e `VERSAO_ARQUIVO`, com o comentário de que nenhuma é exigida na subida.

## Fase 3 — História 1: o comando (P1)

**Meta**: quem implanta comprova o ambiente com um comando. **Teste independente**: quickstart A.

- [x] T020 [P] [US1] `tests/integration/diagnostico/test_isolamento.py`: cem execuções completas e
  o instantâneo — contagem e resumo de toda tabela do certame, e a árvore da raiz dos documentos —
  idêntico ao de antes; a caixa de saída do correio vazia (FR-12401, FR-12402, SC-6002).
- [x] T021 [P] [US1] `tests/integration/diagnostico/test_sentinelas.py`: senha do correio, senha do
  diretório, chave da aplicação, credencial do assistente, CPF, nome e e-mail plantados; zero
  ocorrência na saída legível, na estruturada, em `ExecucaoDoDiagnostico`, em `ExecucaoDeRotina` e
  nos logs, com cada verificação forçada a cada situação (FR-12403, FR-12404, SC-6003).
- [x] T022 [P] [US1] `app/sondas/ambiente.py` e teste: `versao` (com e sem o arquivo),
  `modo-do-ambiente` (recursos ligados e desligados, sem valor de segredo) e `data-e-hora`
  (FR-12416, FR-12417, FR-12420, D-011).
- [x] T023 [P] [US1] `app/sondas/banco.py` e teste: `banco` por tabela temporária desfeita,
  `estrutura`, e `registros-imutaveis` lendo privilégio **e** gatilho pelo papel de runtime da
  suíte; o caso de uma tabela com o gatilho desabilitado e o de uma com o privilégio concedido
  (FR-12418, FR-12419).
- [x] T024 [P] [US1] `app/sondas/arquivos.py` e teste: `arquivos-gravacao` em `.diagnostico/`,
  apagando sempre; `volumes` com a raiz, a área temporária e os declarados, e o caso do caminho
  ilegível (FR-12421, FR-12422).
- [x] T025 [P] [US1] `app/sondas/documentos.py` e teste: `composicao-de-documentos`, com
  `fonte.conferir()`, `pdfa.conferir()` e o documento sintético descartado — o teste confere que
  nenhuma `Publicacao` nasce (FR-12425).
- [x] T026 [US1] `documentos-integridade` em `app/sondas/documentos.py` e teste: as origens de
  documento de candidato, os três tetos, o reaproveitamento por uma hora, a amostra interrompida, o
  ausente, o divergente, e nenhum documento registrado (FR-12423, FR-12424, D-016).
- [x] T027 [P] [US1] `app/sondas/correio.py` e teste com o servidor de correio falso: 
  `correio-configuracao` e `correio-conexao` — aceita, conta recusada, sem STARTTLS, porta fechada,
  nome que não resolve; o servidor não vê `MAIL`, `RCPT` nem `DATA` (FR-12402, FR-12426, FR-12427).
- [x] T028 [P] [US1] `app/sondas/diretorio.py` e teste: `diretorio-institucional` sobre
  `verificar_endpoint`, com um, com vários endereços e sem provedor (FR-12430).
- [x] T029 [US1] `tests/integration/diagnostico/test_saidas.py`: a ordem dos blocos, a ordem dentro
  do grupo, os dois textos só fora de operacional e de "não se aplica", o aviso do processo, o
  endereço reduzido a servidor e porta, e a estruturada contra o exemplo do contrato (FR-12405,
  FR-12407, FR-12410, FR-12457, FR-12458, FR-12460).
- [x] T030 [US1] `app/application/saida.py`: a saída legível e a estruturada.
- [x] T031 [US1] `app/management/commands/diagnosticar_ambiente.py`: `--completo`, `--json` e os
  quatro códigos de saída, com teste de cada um — inclusive o do banco recém-preparado, que é "não
  comprovado" e sai com 1 (FR-12456, FR-12459, D-015).
- [x] T032 [US1] `tests/integration/diagnostico/test_cenario_da_auditoria.py`: settings de
  produção com o correio e o diretório inalcançáveis; veredito "comprometido", código 2 (SC-6001).

## Fase 4 — História 2: as rotinas (P1)

**Meta**: uma rotina parada é acusada. **Teste independente**: quickstart A, segunda parte.

- [x] T040 [P] [US2] `tests/integration/diagnostico/test_registro_de_rotina.py`: grava com
  trabalho, sem trabalho e com falha; `ultimo_sucesso_em` não muda na falha; a exceção na gravação
  é engolida e o desfecho da rotina não muda (FR-12434, FR-12435).
- [x] T041 [US2] `app/rotinas.py`: `registrar(rotina, *, iniciada_em, desfecho, resumo)`, uma
  instrução de inserir ou atualizar, fora da transação do trabalho (FR-12434, FR-12435, D-002).
- [x] T042 [P] [US2] `avisos/management/commands/despachar_avisos.py`: registra em todos os
  caminhos de saída — enviou, fila vazia, outra execução em curso, conexão que não abriu; desligado
  não registra. Teste de cada caminho (FR-12434, FR-12436).
- [x] T043 [P] [US2] `integracao_ifes_ads/management/commands/enviar_eventos_ao_ifes_ads.py`: o
  mesmo, e o guardião `tests/test_integracao_ifes_ads_e_ponta.py` continua verde (FR-12436).
- [x] T044 [P] [US2] `requerimentos/management/commands/carregar_ceps.py`: registra inclusive no
  retorno antecipado do `--se-mudou` (FR-12436).
- [x] T045 [US2] `seguranca/management/commands/limpar_registros_expirados.py` e teste: as quatro
  partes independentes, o registro que diz qual falhou, saída com erro se alguma falhou, e as
  execuções do diagnóstico com mais de 90 dias apagadas, salvo as duas mais recentes de cada
  conjunto (FR-12439, FR-12454, D-013).
- [x] T046 [US2] `app/sondas/rotinas.py` e teste: as cinco verificações de rotina e `base-de-cep`,
  com "não se aplica" para a desligada, "não verificado" para a que nunca rodou, e atenção para a
  última execução com falha (FR-12432, FR-12436 a FR-12438).
- [x] T047 [US2] `fila-dos-avisos` em `app/sondas/correio.py` e teste: pendente além do limite no
  sistema inteiro, e as contagens das últimas 24 horas, sem identificar destinatário (FR-12431).

## Fase 5 — História 3: o correio vigiado (P1)

**Meta**: o alerta não depende do correio. **Teste independente**: quickstart D, itens 2 a 4.

- [x] T050 [US3] `identidade/models.py` e a migration: `DesafioDeAcesso.envio` (FR-12429, D-012).
- [x] T051 [US3] `identidade/application/mensagem.py`: `enviar_codigo` devolve o desfecho;
  `identidade/application/desafio.py`: `registrar_envio()`; os pontos de `portal/views.py` e de
  `identidade/application/confirmacao.py` que pedem código gravam. Teste: a resposta ao candidato é
  a mesma nos dois desfechos, e a falha ao gravar não a muda (FR-12429).
- [x] T052 [US3] `app/sondas/entrada.py` e teste: os quatro números separados, cada linha da tabela
  de situações, e o pedido recusado por limite fora da conta (FR-12428).
- [x] T053 [P] [US3] `tests/integration/diagnostico/test_endereco_de_monitoramento.py`: cada linha
  da tabela de `contracts/saidas.md`, §2 — os quatro vereditos, o vencido, nenhuma execução, banco
  fora do ar; o corpo só tem as duas chaves; nenhuma verificação é executada pela consulta
  (FR-12461, FR-12462).
- [x] T054 [US3] `app/api.py` e `config/urls.py`: `GET /diagnostico`, e a linha do inventário de
  negativas se o guardião a pedir (FR-12461, FR-12462, D-010).
- [x] T055 [US3] `tests/integration/diagnostico/test_rotina_parada.py`: com a caixa de saída do
  correio falhando o tempo todo, uma rotina além da tolerância muda o endereço de monitoramento na
  execução seguinte (FR-12464, SC-6004).

## Fase 6 — História 4: as capacidades (P2)

**Meta**: a prontidão lida pelas operações do GPS. **Teste independente**: a tabela da T002.

- [x] T060 [US4] As oito capacidades na saída legível e na estruturada, com a declaração de que é
  evidência técnica; teste de que a declaração acompanha toda apresentação (FR-12449, FR-12451).
- [x] T061 [US4] `tests/integration/diagnostico/test_capacidades.py`: sem evidência de backup nem de
  restauração, "Recuperação de dados" é "não comprovada"; com o despacho em falha, "Convocação e
  notificações" é comprometida e as outras sete não mudam (FR-12450).
- [x] T062 [US4] `app/sondas/sorteio.py` e teste: `fonte-do-sorteio` sobre `consultar_ultimo`, só na
  completa; "não se aplica" sem Edital vigente que declare sorteio pela Loteria Federal; a função
  de leitura da condição (FR-12433, FR-12446, D-017).

## Fase 7 — História 5: as evidências (P2)

**Meta**: backup, restauração, certificado e verificação externa, só lidos. **Teste independente**:
gravar, apagar e adulterar o arquivo.

- [x] T070 [US5] `app/sondas/infraestrutura.py` e teste: as quatro verificações, a origem
  "fornecida pela infraestrutura", a frase do limite de cada uma, e `registrada_por` fora do
  resultado (FR-12440, FR-12441, FR-12443, FR-12444).
- [x] T071 [US5] Teste de que a app não chama processo externo, não abre conexão de rede e não lê
  fora do diretório declarado para avaliar as evidências (FR-12443).

## Fase 8 — História 6: os scripts (P2)

**Meta**: o que o manual manda instalar é código. **Teste independente**: um erro de sintaxe
reprova a suíte.

- [x] T080 [P] [US6] `tests/test_scripts_de_implantacao.py`: `bash -n` em cada arquivo de
  `implantacao/sbin/`; toda unidade de `implantacao/systemd/` chama um script que existe; todo
  temporizador tem a unidade de serviço correspondente (FR-12466).
- [x] T081 [US6] `implantacao/sbin/` e `implantacao/systemd/`: os scripts e as unidades extraídos do
  manual, sem mudança de comportamento neste passo, e `implantacao/LEIAME.md` (FR-12465).
- [x] T082 [US6] `.github/workflows/backend.yml`: `shellcheck` sobre `implantacao/sbin/` no job de
  lint (FR-12466).
- [x] T083 [US6] `ps-construir` extrai `backend/` e `implantacao/`; `ps-ativar` instala os scripts e
  as unidades da release que ativa (FR-12467).
- [x] T084 [US6] `ps-backup` grava a evidência `backup` ao concluir; `ps-verificar` grava
  `certificado` e `verificacao-externa`; `ps-registrar-restauracao`, novo. Teste: o que cada script
  grava, num diretório temporário, é lido pela T007 sem recusa (FR-12468).
- [x] T085 [US6] `ps-verificar` chama `diagnosticar_ambiente`, alerta no código 2, no 3 repetido em duas
  execuções seguidas, e no 1 quando persiste por mais de 24 horas; não há temporizador próprio da verificação contínua
  (FR-12469, D-015).
- [x] T086 [US6] A unidade da base de CEP sem o prefixo que ignora o código de saída, e a de limpeza
  chamando só `limpar_registros_expirados` (FR-12439, FR-12470).
- [x] T087 [US6] `doc/implantacao-em-producao-ubuntu.md`: §8.3 e §21 apontam para `implantacao/`;
  §10.4 troca os passos 3 e 4, os do correio, pelo comando, e mantém os do serviço do assistente — o
  guardião `tests/test_guia_configurar_verificar.py` roda os exemplos dessa seção e é emendado no
  mesmo commit; §14.4 ganha o `location` de `/diagnostico`; §17 e §21.1
  apontam o monitor externo para ele; §18.4 e §19 trazem o registro do ensaio de restauração
  (FR-12463 a FR-12465, SC-6000).
- [x] T088 [US6] Apêndice B do manual: os sete critérios do parecer e a saída do diagnóstico como
  anexo do checklist (FR-12471).

## Fase 9 — Fecho

- [x] T090 [P] `tests/performance/test_diagnostico.py`: a contínua em até 5 s e a completa em até
  30 s, com dez mil documentos registrados (SC-6005).
- [x] T091 [P] `AGENTS.md`: a armadilha nova — rotina que não grava o registro de execução aparece
  como parada —, o comando de limpeza e a pasta `implantacao/`.
- [x] T092 `specs/222-diagnostico-do-ambiente/rastreabilidade.md`: uma linha por requisito, por
  critério **e por caso-limite**, com o nome real do teste. Escrita agora, e não antes.
- [x] T093 Quickstart A e B executados, com a saída colada em `verificacao.md`.
- [x] T094 `make lint check` e a suíte inteira contra PostgreSQL, uma vez, com `DB_NAME` próprio.
- [ ] T095 **Humano**: quickstart C, num servidor de homologação, com quem implanta; as
  divergências do manual corrigidas; o resultado em `verificacao.md`, com data (SC-6008, SC-6009).
- [ ] T096 **Humano**: quickstart D, as oito quedas provocadas, no mesmo servidor (SC-6004).
- [x] T097 **Decisão do usuário**: os números de "Tolerâncias e limites" e os nomes do veredito e
  das capacidades. **Confirmados em 24/12/2026.**
- [ ] T098 **Decisão do usuário**: a dependência das capacidades — a tabela 3 de
  `contracts/verificacoes.md` —, revisada por quem conhece a operação. **A implementação seguiu a
  proposta**: a T014 confere o código contra a tabela, e mudar uma dependência é mudar as duas no
  mesmo commit.

## Dependências

- **Fase 1** não depende de nada: a T097, que a bloqueava, foi respondida. A T098 não bloqueou a
  T014: o usuário mandou seguir o fluxo, e a tabela proposta foi implementada como está.
- **Fase 2** depende da 1. T012 espera T050.
- **Fases 3, 4, 5 e 7** dependem da 2 e são independentes entre si, salvo: T047 depende de T027
  (mesmo arquivo); T055 depende de T046 e T054.
- **Fase 6** depende da 3, para as saídas.
- **Fase 8**: T080 a T083 não dependem do código da app. T084 depende de T007; T085, de T031.
- **Fase 9** depende de todas.

**MVP**: fases 1, 2 e 3. Entrega o comando, que já fecha a `L-03` para quem implanta, sem rotina,
sem endereço de monitoramento e sem evidências.

## Em paralelo

- Na fase 1: T001, T002, T004 e T006.
- Na fase 3: T020 a T025, T027 e T028 tocam arquivos diferentes.
- Na fase 4: T042, T043 e T044, um comando cada.
- A fase 8 inteira pode andar ao lado das fases 3 a 7.

## Cobertura

| Requisitos | Tarefas |
|---|---|
| FR-12400 | T013 |
| FR-12401, FR-12402 | T020, T027 |
| FR-12403, FR-12404 | T021 |
| FR-12405, FR-12407, FR-12410 | T029, T030 |
| FR-12406 | T014, T015 |
| FR-12408, FR-12409 | T001 |
| FR-12411 a FR-12415 | T016, T017 |
| FR-12416, FR-12417, FR-12420 | T022 |
| FR-12418, FR-12419 | T023 |
| FR-12421, FR-12422 | T004, T005, T024 |
| FR-12423, FR-12424 | T026 |
| FR-12425 | T025 |
| FR-12426, FR-12427 | T027 |
| FR-12428, FR-12429 | T050, T051, T052 |
| FR-12430 | T028 |
| FR-12431 | T047 |
| FR-12432 | T046 |
| FR-12433 | T062 |
| FR-12434, FR-12435 | T040, T041 |
| FR-12436 a FR-12438 | T042, T043, T044, T046 |
| FR-12439 | T045, T086 |
| FR-12440 a FR-12444 | T006, T007, T070, T071 |
| FR-12445, FR-12446 | T001, T062 |
| FR-12447, FR-12448 | T002, T003 |
| FR-12449 a FR-12452 | T003, T014, T015, T060, T061 |
| FR-12453, FR-12454, FR-12455 | T011, T017, T018, T045 |
| FR-12456 a FR-12460 | T029, T030, T031 |
| FR-12461, FR-12462 | T053, T054 |
| FR-12463, FR-12464 | T055, T087 |
| FR-12465 a FR-12467 | T080, T081, T082, T083 |
| FR-12468 a FR-12470 | T084, T085, T086 |
| FR-12471 | T088 |
| SC-6000 | T087 |
| SC-6001 | T032 |
| SC-6002 | T020 |
| SC-6003 | T021 |
| SC-6004 | T055, T096 |
| SC-6005 | T090 |
| SC-6006 | T002 |
| SC-6007 | T006 |
| SC-6008, SC-6009 | T095 |

| Caso-limite da spec | Tarefa |
|---|---|
| Ambiente de desenvolvimento | T027, T029 |
| Execução simultânea | T016 |
| A própria verificação quebra | T016 |
| Banco indisponível | T016, T031, T053 |
| Resultado vencido | T018 |
| Amostra interrompida pelo tempo | T026 |
| Nenhum documento registrado | T026 |
| Volume declarado ilegível | T024 |
| Arquivo de versão ausente | T022 |
| Rotina que falhou | T040, T046 |
| Relógio do servidor errado | T022 |
| Evidência mais nova que o relógio | T006 |
| Primeiro dia | T031, T093 |
