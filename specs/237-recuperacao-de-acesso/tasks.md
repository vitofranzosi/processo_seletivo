# Tasks: Recuperação de acesso de quem perdeu o e-mail

**Input**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts](contracts/telas-e-mensagens.md)

Aprovadas pelo usuário em 28/12/2026. Caminhos relativos a `backend/`; `ps/` é `processo_seletivo/`. Em cada história, o teste vem antes e falha primeiro.

## Phase 1: Setup

- [ ] T001 Integrar a branch à `main` com o PR #768 dentro; reconferir as funções da lista final do `research.md`, os números livres das migrations e as faixas de FR e SC; ajustar o plano se algo mudou, em `specs/237-recuperacao-de-acesso/`

## Phase 2: Foundational

- [ ] T002 Criar `RecuperacaoDeAcesso` com as restrições, e `CandidateIdentity.sessoes_desde`, em `ps/identidade/models.py` e `ps/identidade/migrations/0010_recuperacao_de_acesso.py` (FR-13911, FR-13920, FR-13924)
- [ ] T003 [P] Testar as restrições no banco em `tests/integration/identidade/test_recuperacao_modelo.py`: uma em aberto por conta e por e-mail, aprovador diferente de quem pediu, um desfecho só (FR-13920, FR-13924, FR-13926)

## Phase 3: User Story 1 — Não perder o acesso (P1)

**Goal**: quem envia é convidado a ter um segundo e-mail, e quem trava lê o que fazer.
**Independent Test**: o da US1 na spec.

- [ ] T004 [P] [US1] Testar convite e orientações em `tests/contract/portal/test_segundo_email.py`: aparece com um e-mail e inscrição enviada, some com dois, não aparece sem envio, e a tela do código é idêntica com e sem conta (FR-13900 a FR-13902)
- [ ] T005 [US1] Criar `ps/portal/templates/portal/_convite_do_segundo_email.html`, incluí-lo em `comprovante.html` e `inscricoes.html` e dar a condição em `ps/portal/views.py` (FR-13900)
- [ ] T006 [P] [US1] Orientar em `ps/portal/templates/portal/acesso_codigo.html` e na lista vazia de `inscricoes.html`, com `_atendimento.html` (FR-13901, FR-13902)

**Checkpoint**: entrega valor sozinha.

## Phase 4: User Story 2 — O e-mail que saiu não vale mais (P1)

**Goal**: fechar a brecha de hoje, para quem remove e para quem se recupera.
**Independent Test**: o da US2 na spec.

- [ ] T007 [P] [US2] Testar a porta em `tests/integration/identidade/test_email_que_saiu.py`: com o e-mail removido e o CPF, por código, participação anterior e retomada, nasce conta própria; a conta sem e-mail provado continua alcançada, pelo código e pela retomada (FR-13910, SC-7302)
- [ ] T008 [US2] Filtrar `correspondencia_historica` e fazer `credencial_com_correspondencia` perguntar a ela, em `ps/identidade/application/associacao.py`; retirar de `acesso_reconciliar`, em `ps/portal/views.py`, o aviso que fica sem destinatário, e trocar os dois testes dele em `tests/acceptance/portal/test_reencontrar_participacao.py` (FR-13910, D-001)
- [ ] T009 [P] [US2] Testar sessões em `tests/integration/portal/test_sessoes_encerradas.py`: três sessões, remover por uma, as outras ficam como sem sessão, inclusive no comprovante e na convocação; a de quem removeu continua; sessão sem instante vale enquanto a conta não o tem; convite deixado aberto noutro navegador não entra depois; acréscimo de e-mail com prova de antes é recusado; remover e acrescentar ao mesmo tempo não travam um ao outro (FR-13911, SC-7302)
- [ ] T010 [US2] Guardar na sessão o instante da prova e tratar sessão velha como ausente, em `ps/portal/identidade.py` e em `_ao_acesso_sem_sessao` e `_entrar`, de `ps/portal/views.py`; em `ps/identidade/application/credenciais.py`, travar a conta primeiro em `remover`, `adicionar` e `tornar_principal`, gravar `sessoes_desde` ao remover, renovar a sessão de quem removeu com o mesmo valor, e fazer da prova argumento obrigatório de `adicionar`, que recusa a de antes; dizer a consequência em `ps/portal/templates/portal/conta_remover.html` (FR-13911, D-003)
- [ ] T011 [P] [US2] Testar destinos em `tests/integration/identidade/test_endereco_vigente.py`: removido o e-mail, cada tipo de mensagem ao candidato, novo, na fila e em nova tentativa, vai ao principal; o aviso da programação a quem avalia, sem inscrição, continua saindo; e os endereços gravados não mudam (FR-13912, FR-13913, SC-7303, EC-8)
- [ ] T012 [US2] Escrever a regra do endereço em `ps/identidade/application/endereco.py` e usá-la em `ps/inscricoes/application/confirmacao.py` e `ps/coincidencias/application/avisos.py`; ajustar a frase de `ps/portal/templates/portal/comprovante.html` e os rótulos em `apoio/pessoa.html`, `inscricao_detalhe.html` e `coincidencias/detalhe.html`, de `ps/interface/templates/interface/` (FR-13912, D-004)
- [ ] T013 [US2] Criar `TentativaDeEnvio.endereco_usado` em `ps/avisos/models.py` e `ps/avisos/migrations/0013_endereco_usado.py`; resolver o endereço ao iniciar a tentativa em `ps/avisos/application/despacho.py`; ler os dois nos três pontos da D-004, em `ps/avisos/application/selectors.py`, `ps/apoio/application/mensagens.py` e `ps/apoio/application/acesso.py` (FR-13912, FR-13913)
- [ ] T014 [P] [US2] Criar o guardião de quem lê `inscricao.email` em `tests/unit/inscricoes/test_quem_le_o_email.py` (FR-13912, SC-7303)

**Checkpoint**: a brecha está fechada, sem depender da recuperação.

## Phase 5: User Story 3 — Ana volta à conta (P1)

**Goal**: duas pessoas autorizam, e a titular entra.
**Independent Test**: o da US3 na spec. Depende das Phases 2 e 4.

- [ ] T015 [P] [US3] Testar os atos em `tests/integration/identidade/test_recuperacao.py`: o que cabe, recusas do e-mail, pessoa única, vencimento, encerramento, uma por vez, e o pedido novo sobre a aprovação vencida, da mesma conta ou do mesmo e-mail (FR-13920 a FR-13927)
- [ ] T016 [US3] Escrever `cabe`, `pedir`, `aprovar` e `encerrar` em `ps/identidade/application/recuperacao.py`, com trava, trilha e recusas (FR-13920 a FR-13927, FR-13950, FR-13951, EC-9)
- [ ] T017 [P] [US3] Testar a entrada em `tests/acceptance/portal/test_recuperar_o_acesso.py`: primeira entrada; conta vazia, com um segundo e-mail que não passa; CPF errado; convite recusado; aprovação encerrada, vencida ou refeita para outro endereço com o convite aberto; e-mail que ganhou inscrição; convite aberto noutro navegador; sessões; volta da caixa antiga antes da entrada; e nada mais mudou na conta (FR-13930 a FR-13932, SC-7301, SC-7302, SC-7304, EC-3, EC-4, EC-5, EC-6)
- [ ] T018 [US3] Escrever `efetivar` em `ps/identidade/application/recuperacao.py`, que trava a conta e depois a vazia, acha a vazia pela credencial, deixa só o e-mail aprovado e devolve o instante com que `_entrar` renova a sessão, no lugar do da prova; devolver a conta aprovada e reler a regra pelo par conta e e-mail na confirmação, em `ps/identidade/application/associacao.py`; ligar em `acesso_reconciliar`, de `ps/portal/views.py`, e na frase de `acesso_reconciliar.html` (FR-13923, FR-13930, FR-13931, D-002)
- [ ] T019 [P] [US3] Testar concorrência em `tests/integration/identidade/test_recuperacao_concorrente.py`: aprovar com encerrar, encerrar com entrar, duas entradas, e entrar com remover (FR-13926, EC-9)
- [ ] T020 [US3] Criar `recuperacao:pedir` e `recuperacao:aprovar`, com a descrição do papel Apoio, em `ps/interface/identidade.py`, e conferir a grafia em `tests/authorization/test_papel_da_recuperacao.py`; ajustar `tests/integration/apoio/test_acesso_da_consulta.py` (FR-13920)
- [ ] T021 [P] [US3] Testar a página em `tests/integration/apoio/test_recuperar.py`: quem abre, 403 e 404, cada situação, a conta vazia que leva à outra de mesmo CPF, campos preservados, envio montado à mão, os quatro instantes, os fatos antes do botão, e nenhuma conta de prazo (FR-13921, FR-13922, FR-13925, FR-13928)
- [ ] T022 [US3] Criar a página em `ps/apoio/recuperacao.py`, `ps/apoio/urls.py`, `ps/interface/templates/interface/apoio/recuperar.html` e a folha `ps/interface/static/interface/telas/apoio.css`; pôr o link em `apoio/pessoa.html`, a quem pode; classificar a rota em `tests/interface/test_continuidade_dos_atos.py` (FR-13921, FR-13922, FR-13925, FR-13928)
- [ ] T023 [P] [US3] Nomear os quatro atos em `ps/interface/views.py` e `ps/apoio/domain/frases.py`, e testar que nenhum evento traz e-mail, CPF ou telefone em `tests/integration/identidade/test_recuperacao_na_trilha.py` (FR-13950, FR-13951, SC-7305)

**Checkpoint**: o caso da Ana se completa, ainda sem os avisos. Não vai a produção sem a US4.

## Phase 6: User Story 4 — A titular fica sabendo (P1)

**Goal**: o aviso chega antes e depois, e nada se reverte por um clique.
**Independent Test**: o da US4 na spec. Depende da Phase 5.

- [ ] T024 [P] [US4] Testar os avisos em `tests/integration/identidade/test_avisos_da_recuperacao.py`: todos os e-mails, no pedido e na efetivação; endereço encoberto; sem link que altere; falha do correio sem desfazer; registro do envio; e nenhuma rota que reverta (FR-13940 a FR-13943)
- [ ] T025 [US4] Escrever os dois avisos em `ps/identidade/application/mensagem.py` e no modelo de e-mail, com o nome em `ps/apoio/domain/nomes.py`; mover o encobrimento de `ps/portal/renuncia.py` para `ps/identidade/domain/enderecos.py`; enviar depois do commit (FR-13940 a FR-13942, D-008)
- [ ] T026 [US4] Passar a dezoito situações em `tests/test_situacoes_de_mensagem.py` e na `FR-084` de `specs/010-area-do-candidato/spec.md` (FR-13940)

## Phase 7: Polish

- [ ] T027 Emendar as specs da tabela da `237`: `FR-090`, `FR-050`, `FR-053`, `FR-054` e `FR-018b` da `010`; `FR-1250` e `FR-1253` da `066`; `FR-8363` e `FR-8364` da `181`; `FR-13800`, `FR-13803` e `FR-13851` da `236`, em `specs/`
- [ ] T028 [P] Escrever a jornada em `tests/navegador/test_jornada_da_recuperacao.py`, com Ana, Lúcia e Paulo, até o documento da convocação, e as recusas do quickstart; conferir 375 px, teclado e a política de conteúdo (SC-7300)
- [ ] T029 [P] Atualizar o README, o `AGENTS.md`, `specs/237-recuperacao-de-acesso/rastreabilidade.md` e o item da validação institucional em `doc/implantacao-em-producao-ubuntu.md`
- [ ] T030 Rodar a suíte inteira, `lint` e `check`; revisar o código e a segurança; percorrer o `quickstart.md` pelas telas e guardar as capturas dos caminhos felizes e das recusas em `specs/237-recuperacao-de-acesso/capturas/`; medir a SC-7306 com duas pessoas, ou registrá-la como pendente

## Dependencies

- T001 → T002 → tudo. A US1 não depende de nenhuma outra. A US2 depende da T002. A US3 depende da US2, porque é ela que tira os e-mails antigos de uso. A US4 depende da US3.
- `[P]` marca arquivos diferentes: os testes de cada história podem ser escritos juntos.

## Implementation Strategy

US1 e US2 podem ir num primeiro PR, porque não dependem da validação institucional, e a US2 corrige um defeito de hoje. A US3 e a US4 vão juntas: recuperar sem avisar a titular não é entrega.

## Cobertura

| Requisitos | Tarefas |
|---|---|
| FR-13900 a FR-13902 | T004 a T006 |
| FR-13910, FR-13911 | T002, T007 a T010 |
| FR-13912, FR-13913 | T011 a T014 |
| FR-13920 a FR-13928 | T002, T003, T015, T016, T019 a T022 |
| FR-13930 a FR-13932 | T017, T018 |
| FR-13940 a FR-13943 | T024 a T026 |
| FR-13950, FR-13951 | T016, T018, T023 |
| SC-7300 a SC-7306 | T028; T017; T007 e T009; T011 e T014; T017; T023; T030 |
| EC-1, EC-2 e EC-7 | sem código: organização da equipe, procedimento e risco assumido |
| EC-3 a EC-6, EC-8, EC-9 | T017; T011; T019 |
