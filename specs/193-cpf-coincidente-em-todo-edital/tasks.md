# Tasks: CPF coincidente em todo Edital, sem configuração

**Input**: [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/participacao-e-envio.md](contracts/participacao-e-envio.md)

Caminhos relativos a `backend/processo_seletivo/` salvo indicação. `[P]` = arquivo diferente, sem
dependência de tarefa aberta.

## Phase 1: Fundação — a porta e o estado sem a regra

- [x] T001 `coincidencias/domain/estados.py`: sai `DEFINITIVO` e o sinal `revisao_encerrada`;
  decisão que cobre o universo é `DECIDIDO`; `ENCERRADOS = {DECIDIDO, DISSOLVIDO}` (T-006)
- [x] T002 `coincidencias/application/participacao.py`: sem condição da regra; sem
  `_fim_da_revisao`; revisão pendente = `REVISAO` recebida depois da decisão; efeitos comparados só
  pelo teto; `periodo_encerrado` na aferição; `PERIODO_ABERTO` em `exigir_estavel`;
  `efeitos_para_identidade` sem prazo e canal (FR-9530, FR-9531, FR-9540)
- [x] T003 `coincidencias/application/revisao.py`: sem tempestividade nem admissão tardia; view e
  template que passavam `admitir_tardia` (FR-9531)
- [x] T004 `coincidencias/application/selectors.py`: sem `_fim_da_revisao` e sem "em espera";
  `interface/atividades.py` e `interface/templates/interface/coincidencias/fila.html` acompanham
  (FR-9533)

## Phase 2: US1 — Edital sem configuração (P1)

- [x] T010 [US1] Remover `coincidencias/application/regra.py`, deixar o modelo `RegraDeCpfCoincidente`
  sem leitor e criar `coincidencias/migrations/0003_regra_de_cpf_coincidente_sem_leitor.py` (T-002)
- [x] T011 [US1] `interface/templates/interface/compor_inscricao.html`, `interface/forms.py`,
  `interface/views.py`: sai a seção, o formulário, o comando e a âncora; fica o rótulo da trilha
  (FR-9501)
- [x] T012 [P] [US1] `editais/domain/validation.py`: sai a coerência da regra e o `Campo` dela
  (FR-9502)
- [x] T013 [P] [US1] `publicacoes/application/publish_edital.py`: `coincidentCpfRule: None`
  (FR-9503)
- [x] T014 [P] [US1] `editais/application/draft.py`, `editais/application/reaproveitamento.py`,
  `editais/domain/reaproveitamento.py`: sem preservar, remapear ou recriar a regra (FR-9505)
- [x] T015 [P] [US1] `interface/revisao.py`, `interface/retificacao.py`, `editais/domain/modelos.py`:
  sem conferência, campos e contato da regra (FR-9503, FR-9505)
- [x] T016 [US1] `coincidencias/application/casos.py`: detecção sem condição; solicitação aponta o
  Evento das inscrições (FR-9510)
- [x] T017 [US1] `classificacao/application/calculo.py` e `resultados/application/prontidao.py`:
  aferição sem condição; medir orçamentos (T-003)
- [x] T018 [US1] `inscricoes/application/submissao.py`: teto volta a valer no envio (T-004)
- [x] T019 [US1] Testes: `tests/unit/editais/test_regra_de_cpf_coincidente.py` e
  `tests/interface/test_compor_regra_de_cpf.py` saem; guarda de ausência da seção e da validação;
  publicação grava `null`; Edital sem nada configurado abre caso

## Phase 3: US2 — Envio até o fim das inscrições (P1)

- [x] T020 [US2] `coincidencias/application/evidencias.py`: prazo pelo período vigente; envio só com
  período `ABERTO`; texto fixo (FR-9520 a FR-9523, FR-9525)
- [x] T021 [US2] `coincidencias/application/instrucao.py`: complementação só com período aberto
  (FR-9524)
- [x] T022 [US2] Testes: envio no período, recusa depois (tela e requisição direta), período
  cancelado, prorrogação por Retificação move o prazo, complementação recusada

## Phase 4: US3 — Decisão vale na hora, trava pelo período (P1)

- [x] T030 [US3] `interface/andamento.py`: `PERIODO_ABERTO` como espera, sem link da fila (UX-1302)
- [x] T031 [US3] `sorteios/application/relacao.py`: período conferido antes da porta
- [x] T032 [US3] `portal/templates/portal/acompanhamento.html`: sem prazo e canal de revisão
- [x] T033 [US3] Testes: decisão libera na hora; revisão registrada reabre; período aberto recusa
  sem caso; recusa diz qual condição falta

## Phase 5: US4 — Editais já publicados (P2)

- [x] T040 [US4] Comando `coincidencias/management/commands/abrir_casos_de_cpf_coincidente.py`, com
  parâmetro na detecção para não avisar o candidato com período encerrado (FR-9511, T-010)
- [x] T041 [US4] Testes: Edital com a regra antiga e decisão sem fim de revisão não pende; comando
  abre caso de coincidência antiga e é idempotente

## Phase 6: Comunicação, guarda e documentação

- [x] T050 [P] `coincidencias/application/notificacoes.py` e `avisos.py`: sem e-mail institucional e
  sem canal (FR-9550 a FR-9552)
- [x] T051 [P] Remover `eliminar_evidencias_de_cpf_coincidente` e
  `tests/integration/coincidencias/test_eliminacao_de_evidencias.py` (FR-9560, FR-9561)
- [x] T052 [P] `preparar_validacao_cpf_coincidente.py` sem declarar a regra (FR-9572)
- [x] T053 `tests/builders/coincidencias.py` e testes da `182`, `190` e `191` que montam a regra
- [x] T054 [P] `doc/guia-tratamento-de-cpf-coincidente-2026-12-02.md` (FR-9570)
- [x] T055 [P] `README.md`: linhas da `182` e da `193` (FR-9570)
- [x] T056 [P] `docs/visao-sistema/index.html` e `CHANGELOG-2026-12.md` (FR-9570)
- [x] T057 [P] `novidades/novidades.toml`: nota pela curadoria (FR-9570), com `prs = [625]`, depois
  do merge do #625 em 17/12. O exemplo ganhou o fim das inscrições antes da decisão. Rascunho:
  - `id = "cpf-coincidente-em-todo-edital"`, `categoria = "melhoria"`, `relevancia = "relevante"`,
    `documentacao = "pg-coincidencias-cpf"`, `specs = ["193"]`;
  - título: "CPF repetido: nada a configurar no Edital";
  - resumo: "Todo Edital trata inscrições com o mesmo CPF, sem seção na composição e sem Eventos
    no cronograma. O candidato envia o documento até o fim das inscrições, e as etapas seguem assim
    que o período termina e os casos estão decididos.";
  - exemplo: "Você publica o Edital 40/2026 sem passar por nenhuma tela de CPF. Duas inscrições com
    o mesmo CPF chegam, a comissão decide na quinta, e o sorteio de segunda já pode ser preparado."
- [x] T058 [P] Emendas na spec da `182` (FR-9571)

## Phase 7: Verificação

- [x] T060 `ruff check` e `ruff format --check`; `manage.py check`; `makemigrations --check`
- [x] T061 Testes dos diretórios tocados contra PostgreSQL; `tests/test_citacoes_de_requisito.py`

## Dependências

Phase 1 antes de todas. T010 antes de T011, T014 e T053. T016 antes de T040. Documentação (T054 a
T058) depois do código, para descrever o que foi feito.

## Notas da implementação

- **FR-9505, importação de configuração:** o formato da `183` nunca teve campo da regra
  (`esquema.json`, `additionalProperties: false`), e nenhum arquivo válido a traz; não há o que
  ignorar. Modelo de Edital e reaproveitamento gravam `coincidentCpfRule: null`.
- **Contrato de mutabilidade:** as entradas `coincidentCpfRule/*` ficam, para a Retificação das
  versões publicadas pela `182`, que aplica alterações sobre o conteúdo publicado e não toca a regra.
  Os dois textos passaram a não retificáveis (FR-9504). O guardião do contrato declara a regra legada
  no Edital máximo.
- **Itens a revisar dos Modelos de Edital:** a categoria *contatos* fica, sem item novo, para as
  trilhas já gravadas continuarem agrupadas.
- **Orçamento da fila:** +2 consultas fixas por Edital, para ler a versão vigente que dá o fim do
  período (`tests/interface/coincidencias/test_fila.py`).
- **Panorama da Etapa na tela da distribuição:** `participacao_detalhada` e `panorama_da_etapa`
  ganham `exigir_periodo`, falso só na tela da distribuição, que já anuncia a espera do período com
  aviso próprio (`tests/interface/test_avisos_antes_da_tentativa.py`). Os demais leitores seguem a
  porta inteira; o andamento converte a recusa do período em espera.
- **Retificáveis:** o contrato passa de 104 para 102 campos retificáveis
  (`tests/interface/test_campos_vem_do_contrato.py`).

### Revisão de código do #625

- **Leitores não esperam o período.** A agenda da Etapa (configurar, simular, montar, conferir, a
  agenda na distribuição e o cancelamento individual) e o universo do aviso da Etapa leem a
  participação com `exigir_periodo=False`: não são atos da FR-8451, e caíam na página de erro enquanto
  as inscrições corriam. O caso pendente continua recusando.
- **O recurso não espera o período.** `interpor` passa `exigir_periodo=False`: o recurso parte de
  Resultado publicado e tem prazo correndo; uma Retificação que reabrisse as inscrições o faria
  vencer. O caso pendente continua recusando.
- **Período cancelado sem prazo.** `prazo_do_envio` devolve `None` no cancelado: o término publicado
  ainda está no futuro, e a tela dizia que o prazo "terminou em" uma data que não chegou.
- **Pedido de revisão sob a regra da `182`.** A decisão tomada sob uma versão com a regra guarda o
  prazo de revisão publicado: o pedido recebido depois do fim do Evento de revisão não reabre o caso,
  como já não suspendia na `182`. Sem isso, o deploy reabriria casos que liberavam Editais em curso.
  O Evento de revisão sem término (o defeito do #620) não é prazo, e a decisão sem a regra não tem
  limite (FR-9531).
- **Fila e porta conferem o mesmo.** O estado do caso compara também o teto da norma, como a porta:
  a Retificação do teto deixa o caso *Em análise*, em vez de *Decidido* fora de "Minhas atividades".
- **A porta lê só id e CPF** do recorte, e não o objeto inteiro de cada inscrição.
- **A tabela da regra fica (T-002 emendada).** Pelo "nada é excluído" do AGENTS.md, a migration
  deixou de apagar as linhas; as duas chaves para `EventoCronograma` passam a `SET_NULL`, e o Evento
  que um rascunho apontou pode sair do Cronograma.
