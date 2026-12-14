# Tasks: Autenticação institucional por LDAP direto

**Input**: artefatos de desenho em `/specs/184-autenticacao-ldap-institucional/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`,
`quickstart.md`, `seguranca.md`

**Tests**: obrigatórios pela spec. Testes de concorrência e privilégios usam PostgreSQL; protocolo e
TLS usam `slapd` descartável; a jornada demonstrável usa navegador. Credenciais institucionais reais
nunca entram no repositório, CI ou automação.

**Organization**: tarefas agrupadas por história. A implementação termina em ambiente local e de
homologação. **Não há tarefa de implantação em produção neste arquivo**: depois das provas
automatizadas haverá uma pausa obrigatória, testes guiados com o usuário e registro de aceite. Uma
implantação futura exige autorização separada e explícita.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode avançar em paralelo por usar arquivos distintos e não depender de tarefa incompleta
- **[Story]**: história da spec atendida

---

## Phase 1: Setup e dependências compartilhadas

**Purpose**: preparar a dependência nativa e os pontos de extensão sem habilitar LDAP em ambiente
algum.

- [X] T001 Adicionar e fixar `python-ldap>=3.4.8,<3.5` em `backend/pyproject.toml` e `backend/uv.lock`, conferindo hashes e transitivas
- [X] T002 Ajustar a construção reproduzível do cliente LDAP, removendo toolchain da imagem final e preservando apenas bibliotecas de runtime, em `Dockerfile`
- [X] T003 [P] Instalar os pré-requisitos nativos e o `slapd` descartável nos jobs correspondentes em `.github/workflows/backend.yml`
- [X] T004 [P] Criar os pacotes vazios do provedor e da aplicação em `backend/processo_seletivo/seguranca/provedores/__init__.py` e `backend/processo_seletivo/seguranca/application/tentativas_institucionais.py`

---

## Phase 2: Fundação de configuração, dados e proteção

**Purpose**: estabelecer as garantias que bloqueiam todas as histórias: configuração fechada,
origem confiável, reserva atômica e contrato controlado do provedor.

**CRITICAL**: nenhuma história começa antes desta fase e nenhum teste pode usar o LDAP
institucional real.

### Testes da fundação

- [X] T005 [P] Escrever a matriz de validação estrutural das variáveis, arquivos, URIs, TLS, filtro, atributo candidato/constante de produção, timeouts por etapa, deadline global de 10 segundos e limites em `backend/tests/seguranca/test_configuracao_ldap.py` e `backend/tests/test_configuracao_producao.py`
- [X] T006 [P] Escrever testes PostgreSQL do modelo, índices, privilégios, HMAC, janela, dois advisory locks ordenados e reserva concorrente em `backend/tests/integration/seguranca/test_limite_da_entrada_institucional.py` e `backend/tests/integration/test_database_permissions.py`
- [X] T007 [P] Escrever testes da origem confiável com `REMOTE_ADDR`, proxy declarado, `X-Forwarded-For` forjado e origem ausente em `backend/tests/unit/shared/test_origem.py`
- [X] T008 [P] Escrever testes do contrato dos modos `credenciais` e `redirecionamento`, das categorias fechadas e da recusa de provedor desconhecido em `backend/tests/seguranca/test_contrato_do_provedor_institucional.py`

### Implementação da fundação

- [X] T009 Extrair a origem de rede confiável para `backend/processo_seletivo/shared/origem.py` e fazer `backend/processo_seletivo/portal/views.py` reutilizá-la sem mudar o comportamento do portal
- [X] T010 Implementar leitura e validação sem acesso à rede das configurações LDAP em `backend/config/settings/base.py`, `backend/config/settings/production.py` e `backend/.env.example`, usando apenas valores sintéticos na documentação
- [X] T011 Implementar `ReservaDeTentativaInstitucional`, seus índices e os privilégios mínimos em `backend/processo_seletivo/seguranca/models.py`, `backend/processo_seletivo/seguranca/migrations/0003_reserva_de_tentativa_institucional.py` e `backend/processo_seletivo/seguranca/papeis.py`
- [X] T012 Implementar normalização, HMAC com contextos distintos, locks ordenados, janela deslizante e reserva atômica em `backend/processo_seletivo/seguranca/application/tentativas_institucionais.py`
- [X] T013 Estender o contrato institucional com modo do provedor e resultados controlados, preservando `BackendInstitucional` como único backend Django, em `backend/processo_seletivo/seguranca/autenticacao.py`

**Checkpoint**: configuração insegura fecha; reserva concorrente respeita a cota; nenhum contato LDAP
ou mudança de jornada foi introduzido.

---

## Phase 3: User Story 1 — Entrada institucional com autorização exclusivamente local (Priority: P1) — MVP local

**Goal**: autenticar pelo LDAP, resolver a pessoa e manter papéis e escopo exclusivamente nos
vínculos locais.

**Independent Test**: com um provedor controlado, uma conta válida sem vínculo chega a “Sem acesso”;
depois de uma concessão pela interface, a mesma pessoa pratica uma operação autorizada, enquanto um
grupo privilegiado do diretório sem vínculo não concede acesso.

### Testes da US1

- [X] T014 [P] [US1] Escrever testes do cliente falso para credencial válida, filtro escapado, senha/login vazios, busca única e atributos mínimos em `backend/tests/seguranca/test_cliente_ldap.py`
- [X] T015 [P] [US1] Escrever testes HTTP de GET/POST, CSRF, estado recente/expirado em 10 minutos/repetido/de outra sessão com relógio controlado e zero reserva/LDAP na recusa, rotação de sessão, destino seguro, “Sem acesso” e autorização local em `backend/tests/seguranca/test_entrada_ldap.py`
- [X] T016 [P] [US1] Escrever testes negativos provando que grupos e atributos LDAP não criam nem alteram vínculos, papéis ou unidade em `backend/tests/authorization/test_autenticacao_ldap.py`
- [X] T017 [P] [US1] Preparar a primeira jornada Playwright com provedor controlado, conta sem vínculo e concessão pela interface em `backend/tests/navegador/test_jornada_ldap.py`

### Implementação da US1

- [X] T018 [US1] Implementar configuração imutável por chamada, conexão LDAPv3 protegida, bind técnico, busca limitada e bind da pessoa em `backend/processo_seletivo/seguranca/provedores/ldap_ifes.py`
- [X] T019 [US1] Implementar GET/POST da entrada, consumo do estado, validação inicial e chamada à entrada institucional existente em `backend/processo_seletivo/interface/entrada_institucional.py`
- [X] T020 [US1] Registrar a rota e integrar a escolha institucional em `backend/processo_seletivo/interface/urls.py` e `backend/processo_seletivo/interface/identidade.py`
- [X] T021 [US1] Criar o formulário acessível sem eco de login/senha em `backend/processo_seletivo/interface/templates/interface/entrar_institucional.html` e ajustar somente regras CSP-safe em `backend/processo_seletivo/interface/static/interface/grupos/acesso.css`
- [X] T022 [US1] Integrar `ProvedorLDAPIfes` ao `BackendInstitucional`, preservando pessoa opaca, senha local inutilizável, vínculos, suspensão e prazos, em `backend/processo_seletivo/seguranca/autenticacao.py`
- [X] T023 [US1] Concluir os testes da jornada desde a entrada até “Sem acesso”, concessão local e primeira operação autorizada em `backend/tests/navegador/test_jornada_ldap.py`

**Checkpoint**: a US1 funciona localmente com provedor controlado; ainda não é candidata a
produção porque coexistência e barreiras de ambiente não foram concluídas.

---

## Phase 4: User Story 2 — Homologação testa demonstração e LDAP separadamente (Priority: P1)

**Goal**: oferecer os dois métodos na mesma página de homologação sem cruzar identidade, pessoa ou
papel.

**Independent Test**: no mesmo ambiente, concluir uma jornada pelo seletor e outra pelo LDAP; a
primeira não cria identidade institucional e a segunda não lê papel declarado na demonstração.

### Testes da US2

- [X] T024 [P] [US2] Escrever a matriz de métodos visíveis para homologação com ambos, somente seletor, somente LDAP e nenhum método em `backend/tests/seguranca/test_homologacao_ldap.py`
- [X] T025 [P] [US2] Escrever regressões de criação zero de pessoa/identidade pelo seletor e de leitura zero dos papéis da demonstração pelo LDAP em `backend/tests/seguranca/test_isolamento_dos_metodos.py`
- [X] T026 [P] [US2] Ampliar a jornada de navegador para escolher e concluir os dois métodos de forma independente em `backend/tests/navegador/test_jornada_ldap.py`

### Implementação da US2

- [X] T027 [US2] Fazer `metodos_disponiveis()` compor seletor e LDAP conforme o ambiente sem fallback em `backend/processo_seletivo/interface/identidade.py`
- [X] T028 [US2] Distinguir “Entrar com conta institucional” e “Acessar ambiente de demonstração” na página existente em `backend/processo_seletivo/interface/templates/interface/identificar.html`
- [X] T029 [US2] Preservar o fluxo redirecionado e `/retorno` para o provedor simulado, mantendo o modo de credenciais separado, em `backend/processo_seletivo/interface/views.py` e `backend/processo_seletivo/interface/entrada_institucional.py`

**Checkpoint**: homologação exercita os dois caminhos separadamente e a falha LDAP nunca muda de
método.

---

## Phase 5: User Story 3 — Produção admite somente LDAP seguro (Priority: P1)

**Goal**: fechar seletor, provedores de teste, backend local, sessão de demonstração e configuração
LDAP incompleta no boot e em cada requisição.

**Independent Test**: na matriz de produção, somente a configuração estruturalmente segura de
`ProvedorLDAPIfes` oferece entrada; todos os métodos alternativos e sessões preexistentes produzem
zero autenticações válidas.

### Testes da US3

- [X] T030 [P] [US3] Ampliar a matriz de produção para seletor, provedor vazio/de teste, backend adicional, senha local, canal claro, CA ausente e arquivo técnico inválido em `backend/tests/test_configuracao_producao.py`
- [X] T031 [P] [US3] Escrever testes da guarda por requisição para configuração alterada, LDAP removido e sessão de demonstração preexistente em `backend/tests/seguranca/test_barreira_ldap_em_execucao.py`
- [X] T032 [P] [US3] Escrever testes provando que boot, `/health` e `/readiness` não consultam LDAP e que a gestão responde 503 sem método admitido em `backend/tests/operacional/test_disponibilidade_do_ldap.py`

### Implementação da US3

- [X] T033 [US3] Restringir produção à classe exata de `ProvedorLDAPIfes`, aos backends aprovados e à configuração estrutural segura em `backend/config/settings/production.py`
- [X] T034 [US3] Aplicar a barreira por requisição e encerrar origens não admitidas sem afetar sessões institucionais válidas em `backend/processo_seletivo/interface/identidade.py`
- [X] T035 [US3] Manter a indisponibilidade da gestão sem LDAP e retirar qualquer apresentação de fallback em `backend/processo_seletivo/interface/entrada_institucional.py` e `backend/processo_seletivo/interface/templates/interface/sem_autenticacao.html`

**Checkpoint**: a matriz de produção está fechada, mas nenhuma implantação está autorizada.

---

## Phase 6: User Story 4 — Falhas seguras, limites e operação tratável (Priority: P2)

**Goal**: impedir enumeração, repetição automática, vazamento e excesso de tentativas, preservando
sessões abertas durante indisponibilidade do diretório.

**Independent Test**: respostas de conta inexistente, senha incorreta e conta impedida são
externamente equivalentes; concorrência nunca excede a cota; TLS/timeout falham em até 10 segundos;
uma sessão aberta continua operando localmente.

### Testes da US4

- [X] T036 [P] [US4] Escrever a matriz de categorias, mensagens, status 403/422/429/503, `Retry-After`, ausência de eco, nenhuma repetição de bind e deadline monotônico total de 10 segundos com todos os endpoints indisponíveis em `backend/tests/seguranca/test_falhas_da_entrada_ldap.py`
- [X] T037 [P] [US4] Ampliar os testes PostgreSQL para mesma origem, mesmo login, pares invertidos, última cota e instante exato da janela em `backend/tests/integration/seguranca/test_limite_da_entrada_institucional.py`
- [X] T038 [P] [US4] Criar fixtures e testes com `slapd` descartável para LDAPS/StartTLS, CA/hostname, solicitação exata dos quatro atributos, ACL de leitura com escrita recusada, busca única/ambígua, bind, escape, deadline compartilhado entre endpoints e `unbind` em `backend/tests/ldap/conftest.py` e `backend/tests/ldap/test_protocolo_ldap.py`
- [X] T039 [P] [US4] Escrever testes de sentinelas provando ausência de senha, segredo, login/origem brutos, DN e resposta LDAP em sessão, banco, HTML, log, auditoria e diagnóstico em `backend/tests/security/test_higiene_da_entrada_ldap.py`
- [X] T040 [P] [US4] Escrever testes dos comandos de diagnóstico e limpeza, incluindo saída sanitizada, código de falha, banco explícito, corte derivado e idempotência em `backend/tests/seguranca/test_comandos_ldap.py`
- [X] T041 [P] [US4] Escrever teste de sessão institucional aberta durante queda do LDAP, expiração, logout e suspensão local em `backend/tests/seguranca/test_sessao_com_ldap_indisponivel.py`

### Implementação da US4

- [X] T042 [US4] Fechar failover antes do bind da pessoa, timeouts, limpeza em `finally` e tradução de exceções sem `repr`/`args` em `backend/processo_seletivo/seguranca/provedores/ldap_ifes.py`
- [X] T043 [US4] Aplicar a reserva antes do LDAP e traduzir resultados para respostas neutras 422, 429 e 503 com novo estado em `backend/processo_seletivo/interface/entrada_institucional.py`
- [X] T044 [US4] Registrar somente categorias, correlação, endpoint ordinal, duração e resumos mínimos em `backend/processo_seletivo/seguranca/provedores/ldap_ifes.py` e `backend/processo_seletivo/interface/entrada_institucional.py`
- [X] T045 [US4] Implementar o diagnóstico não intrusivo por endpoint em `backend/processo_seletivo/seguranca/management/commands/verificar_ldap_institucional.py`
- [X] T046 [US4] Implementar a limpeza diária idempotente com banco explícito e corte não configurável pelo operador em `backend/processo_seletivo/seguranca/management/commands/limpar_reservas_de_entrada.py`

**Checkpoint**: falhas são seguras e diagnosticáveis, e o LDAP segue fora do readiness.

---

## Phase 7: User Story 5 — Identidade estável preserva pessoa, vínculos e autoria (Priority: P2)

**Goal**: associar exclusivamente pelo identificador estável e falhar sem gravação parcial diante de
atributo ausente, inválido ou ambíguo.

**Independent Test**: mudar login, nome e e-mail mantendo o identificador resolve a mesma pessoa e
autoria; duas primeiras entradas concorrentes criam uma associação; ausência ou duplicidade recusa
sem pessoa parcial.

### Testes da US5

- [X] T047 [P] [US5] Escrever testes de bytes opacos, Base64 URL-safe, atributo ausente/múltiplo/malformado, e-mails iguais e dados mutáveis em `backend/tests/seguranca/test_identidade_estavel_ldap.py`
- [X] T048 [P] [US5] Escrever teste PostgreSQL de duas primeiras entradas concorrentes da mesma identidade e preservação de uma pessoa/associação em `backend/tests/integration/seguranca/test_primeira_entrada_ldap.py`
- [X] T049 [P] [US5] Acrescentar ao `slapd` sintético os casos de renome, mudança de nome/e-mail e identificador constante em `backend/tests/ldap/test_protocolo_ldap.py`

### Implementação da US5

- [X] T050 [US5] Decodificar estritamente atributos mínimos e codificar os bytes do identificador sem interpretar endianess em `backend/processo_seletivo/seguranca/provedores/ldap_ifes.py`
- [X] T051 [US5] Resolver a pessoa somente por `(provedor, identificador)`, tratar a corrida existente e atualizar apenas nome/e-mail correntes em `backend/processo_seletivo/seguranca/autenticacao.py`
- [X] T052 [US5] Manter `production.py` sem consulta ao banco, fixar `objectGUID` como candidato único de produção ainda bloqueado pelo aceite guiado e fazer o comando recusar ativação incompatível com identidades existentes em `backend/processo_seletivo/seguranca/provedores/ldap_ifes.py`, `backend/processo_seletivo/seguranca/management/commands/verificar_ldap_institucional.py` e `backend/config/settings/production.py`

**Checkpoint**: identidade, vínculo e autoria permanecem estáveis sob alterações cadastrais.

---

## Phase 8: Segurança, regressão e gate de testes guiados

**Purpose**: consolidar evidências locais, preparar a homologação e parar obrigatoriamente antes de
qualquer implantação.

- [X] T053 [P] Concluir a jornada Playwright de ponta a ponta com entrada, “Sem acesso”, concessão, operação, revogação, suspensão, logout e seletor isolado em `backend/tests/navegador/test_jornada_ldap.py`
- [X] T054 [P] Cobrir teclado, foco, mensagens, CSP e largura de 375 px nos guardiões existentes e em `backend/tests/navegador/test_jornada_ldap.py`
- [X] T055 [P] Escrever o roteiro operacional sem valores reais, incluindo montagem de segredos, diagnóstico, rotação, monitor e limpeza, em `doc/ativacao-do-sso-institucional.md`
- [X] T056 Executar revisão de segurança do diff, dependências, imagem, CI, settings, migrations, privilégios, logs e testes e atualizar a decisão P0–P3 em `specs/184-autenticacao-ldap-institucional/seguranca.md`
- [X] T057 Executar os alvos de `backend/Makefile` para lint/check e os recortes em `backend/tests/ldap/`, `backend/tests/seguranca/`, `backend/tests/security/`, `backend/tests/authorization/` e `backend/tests/navegador/test_jornada_ldap.py` contra PostgreSQL, corrigindo toda regressão da feature
- [X] T058 Executar uma única suíte PostgreSQL completa sem concorrência de outra worktree e registrar resultados e pulos deliberados em `specs/184-autenticacao-ldap-institucional/evidencias.md`
- [X] T059 Construir a imagem do zero, executar `check --deploy` somente com valores sintéticos/segredos temporários e registrar a prova em `specs/184-autenticacao-ldap-institucional/evidencias.md`
- [X] T060 Preparar os casos, contas designadas, limites autorizados, dados mascarados, responsáveis, evidência institucional de leitura mínima/ausência de escrita, documentação ou declaração de unicidade/não reutilização do identificador e critérios de interrupção em `specs/184-autenticacao-ldap-institucional/validacao-guiada.md`, sem guardar credenciais nem planejar varredura, escrita ou exclusão
- [X] T061 **PAUSA OBRIGATÓRIA**: apresentar `specs/184-autenticacao-ldap-institucional/validacao-guiada.md` ao usuário e obter autorização explícita antes de iniciar qualquer teste contra o LDAP institucional; não implantar nem liberar tráfego
- [X] T062 Conferir com o usuário, antes da primeira entrada pela aplicação, a documentação/declaração de unicidade, não reutilização e menor privilégio sem varredura/escrita real; depois executar os testes guiados autorizados em homologação — seletor, LDAP, conta válida/inválida/impedida, presença e renome do identificador, limites não intrusivos, deadline com indisponibilidade, vínculo, revogação, suspensão e saída — e registrar somente evidência mascarada em `specs/184-autenticacao-ldap-institucional/evidencias.md`
- [X] T063 Registrar a decisão do teste guiado, pendências e aceite ou recusa em `specs/184-autenticacao-ldap-institucional/validacao-guiada.md`; encerrar esta lista sem implantação e, se houver aceite, exigir nova autorização e plano separado que inclua diagnóstico pré-tráfego, timer diário da limpeza e alerta de falha/crescimento antes de qualquer ação de produção

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1** inicia imediatamente e não habilita comportamento.
- **Phase 2** depende do setup e bloqueia todas as histórias.
- **US1** depende da fundação e entrega o primeiro incremento demonstrável local.
- **US2** depende do fluxo da US1 para comparar os dois métodos.
- **US3** depende da composição de métodos da US2 e fecha produção sem implantá-la.
- **US4** depende do cliente e da entrada da US1; seus testes de protocolo podem avançar depois da
  fundação em paralelo à US2/US3.
- **US5** depende da autenticação da US1; seus testes de identidade podem avançar em paralelo à US4.
- **Phase 8** depende de todas as histórias e contém uma pausa humana obrigatória entre T060 e T062.

### User Story Dependencies

```text
Setup → Fundação → US1 → US2 → US3 ─┐
                      ├────→ US4 ───┼→ segurança/regressão → preparar teste guiado → PAUSA
                      └────→ US5 ───┘                                      ↓ autorização
                                                                  teste guiado → decisão
```

US1 é o MVP local, mas não é liberável. O conjunto mínimo para considerar homologação inclui US1,
US2, US3, US4 e US5, revisão de segurança e provas automatizadas.

### Parallel Opportunities

- T003 e T004 podem avançar depois de T001; T002 depende da escolha fixada em T001.
- T005–T008 escrevem testes em arquivos distintos antes da implementação da fundação.
- T014–T017, T024–T026, T030–T032, T036–T041 e T047–T049 são grupos de testes paralelizáveis dentro
  de suas histórias.
- US4 e US5 podem avançar em paralelo depois da US1, desde que mudanças compartilhadas em
  `ldap_ifes.py` sejam integradas em sequência.
- T053–T055 podem avançar em paralelo depois da convergência funcional.

## Parallel Examples

### User Story 1

```text
T014: cliente falso e filtro
T015: contrato HTTP e sessão
T016: autorização exclusivamente local
T017: esqueleto da jornada no navegador
```

### User Story 2

```text
T024: matriz de métodos
T025: isolamento de identidades
T026: navegador com duas escolhas
```

### User Story 3

```text
T030: validação de produção
T031: guarda por requisição
T032: disponibilidade e readiness
```

### User Story 4

```text
T036: respostas e repetição
T037: concorrência PostgreSQL
T038: protocolo/TLS local
T039: sentinelas de segredo e PII
T040: comandos operacionais
T041: sessão durante indisponibilidade
```

### User Story 5

```text
T047: atributos e identificador
T048: primeira entrada concorrente
T049: renome no diretório sintético
```

## Implementation Strategy

### MVP local, não implantável

1. Completar Setup e Fundação.
2. Completar US1 com testes antes do código.
3. Parar e demonstrar localmente autenticação separada de autorização.
4. Não implantar: coexistência, barreiras e operação ainda não estão completas.

### Incremento completo para testes guiados

1. Completar US2 e provar o seletor preservado em homologação.
2. Completar US3 e provar produção fechada em testes isolados.
3. Completar US4 e US5, inclusive concorrência, protocolo, higiene e identidade.
4. Executar segurança, lint, testes direcionados, navegador, suíte PostgreSQL e build sintético.
5. Preparar `validacao-guiada.md` e **parar em T061**.
6. Somente após autorização do usuário, executar T062 e registrar T063.
7. Qualquer implantação ou liberação de tráfego pertence a uma autorização e plano posteriores.

## Notes

- Escrever os testes de cada fase antes da respectiva implementação e confirmar que falham pela
  ausência do comportamento esperado.
- Marcar `[X]` somente quando o código e as provas da tarefa tiverem passado.
- Nunca usar credencial institucional em fixture, comando versionado, CI, captura ou evidência.
- Testes externos usam uma tentativa por caso; não executam carga, força bruta, varredura, escrita
  no diretório ou bloqueio deliberado.
- Não adicionar grupo LDAP como papel, senha local, fallback ou consulta LDAP no readiness.
- Não implantar, ativar em produção nem liberar tráfego durante a execução deste `tasks.md`.
