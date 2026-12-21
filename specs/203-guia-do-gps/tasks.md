# Tasks: Guia do GPS (GUIA-1)

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/](contracts/), [quickstart.md](quickstart.md).

**Testes**: pedidos. Os guardiões **são** a feature (camada 3 da GOV-1), e o demonstrativo é exigência do
usuário (plano, *Summary*). Cada história escreve os testes antes da implementação.

**Catálogo da release vazio em toda a entrega.** Nenhuma tarefa escreve tutorial em
`backend/processo_seletivo/guia/tutoriais.toml`; o demonstrativo mora em `backend/tests/guia/` e nunca
sai de lá (FR-10718). Os tutoriais de produção são o GUIA-2.

**Ordem.** As histórias seguem a prioridade da spec, com uma troca: a US2 (os guardiões, P1) vem antes da
US1 (a página, P1), porque com o catálogo vazio a página não aparece em ambiente nenhum, e os guardiões
são o que precisa existir antes do primeiro tutorial.

Caminhos: `ps/` = `backend/processo_seletivo/`; `t/` = `backend/tests/`.

## Phase 1: Setup

- [x] T001 Criar o pacote `ps/guia/` com `__init__.py` e `tutoriais.toml` só com o cabeçalho de comentário do [contrato](contracts/catalogo-do-guia.md) (sem `apps.py`, R-001)
- [x] T002 [P] Criar `t/fixtures/guia.py` com `usar_o_demonstrativo(monkeypatch)`, que troca `guia.catalogo.ARQUIVO` por `t/guia/tutoriais_de_teste.toml`, e `t/guia/__init__.py` e `t/guia/conftest.py` com a fixture `catalogo_de_teste` que a chama; a mesma fixture em `t/interface/conftest.py` (R-012, achado C3)
- [x] T003 [P] ~~Mover `AMBIENTE_MINIMO` para `t/fixtures/producao.py`~~ — *na implementação, importado de `t/test_configuracao_producao.py`, como `t/test_settings_do_kit.py` já faz com `_carregar`: nenhum arquivo movido e o teste de produção intocado (R-005)*

## Phase 2: Foundational — a leitura do catálogo

**Bloqueia todas as histórias.**

- [x] T004 Escrever `t/guia/test_catalogo.py` (parte da forma, sem banco): o arquivo da release se lê e é vazio; tutorial mínimo válido; cada obrigatório ausente; campo desconhecido, inclusive `imagem` e `captura` (FR-10709); `id` repetido e fora do formato; papel de passo fora dos papéis do tutorial; « sem »; rótulo vazio ou com algarismo; mais de dez passos; limites de R-013; a mensagem com número, `id` e campo (FR-10701, FR-10704, FR-10705, FR-10707, FR-10741)
- [x] T005 Implementar `ps/guia/catalogo.py`: `Tutorial`, `Passo` (com `rotulos` extraídos das « »), `CatalogoInvalido`, `ler(conteudo)`, `tutoriais()` com a guarda por marca de arquivo como `novidades.catalogo.notas`, e `disponiveis()` pelas configurações do ambiente (FR-10700 a FR-10709, FR-10714; data-model)
- [x] T006 Implementar em `ps/guia/catalogo.py` o vocabulário de papéis: `PAPEIS_DE_VINCULO` apontando para as constantes de `interface/responsaveis.py`, `papel_existe(chave)` e `nome_do_papel(chave)` sobre `acessos.catalogo()` e essas quatro bases (FR-10702, R-003); acrescentar a `t/guia/test_catalogo.py` o caso do papel desconhecido e o do nome mostrado

**Checkpoint**: o catálogo se lê, e o vazio passa.

## Phase 3: User Story 2 — A suíte recusa o tutorial que ensina o que a tela não tem (P1) 🎯 MVP

**Goal**: rota, papel, rótulo, cenário, âncora, spec e configuração conferidos; o demonstrativo prova que
cada guardião reprova.

**Independent Test**: `make test-pg DB_NAME=ps_203 PYTEST_ADDOPTS="tests/guia"` — o demonstrativo verde e um
vermelho esperado por guardião (quickstart §2).

### Testes da US2

- [x] T007 [P] [US2] Acrescentar a `t/guia/test_catalogo.py`, parametrizado sobre o catálogo da release **e** o demonstrativo: a rota de cada passo resolve e é `interface:` (FR-10710); papel, cenário (em `treinamento.catalogo`), âncora em `docs/visao-sistema/index.html` e spec citada existem (FR-10713); o vocabulário fora das « », com `JARGAO` e `PALAVRAS_DO_SISTEMA` importados de `t/novidades/test_catalogo.py`, e nenhum `username` `treino.*` no texto (FR-10706, R-013)
- [x] T008 [P] [US2] Escrever `t/guia/test_producao.py`: os valores de produção vêm do subprocesso; configuração declarada falsa, vazia ou inexistente em produção reprova (FR-10715); `COMUNICADOS_DO_EDITAL` e `SUSPENSAO_DAS_INSCRICOES` passam; toda exceção da lista de R-005 é uma configuração que existe e tem motivo escrito
- [x] T009 [US2] Escrever `t/guia/tutoriais_de_teste.toml` com o demonstrativo do C08 (R-011): `decidir-recurso-demonstrativo`, papéis `julgador` e `presidencia`, passos em `interface:minhas-etapas` e `interface:recursos` (Julgador) e `interface:detalhe` (Presidência). **Os rótulos se leem** das três telas renderizadas no C08 com essas identidades (um rascunho de teste que imprime o texto visível), e não se inventam
- [x] T010 [US2] Escrever `t/guia/test_demonstrativo.py`: o demonstrativo passa em todos os guardiões; nenhum `id` dele está no catálogo da release (FR-10718); e um caso por reprovação, cada um sobre uma cópia alterada em memória — rota trocada, papel inventado, rótulo com uma letra a mais, cenário inexistente, âncora inexistente, `requer_configuracao = "VERIFICACAO_POR_VIDEO"`, o passo 3 declarado para o Julgador, e um passo que cita um rótulo que só aparece com configuração desligada em produção, sem declará-la (a candidata é a peça do kit de divulgação, `KIT_DE_DIVULGACAO_PECA`, em `interface:kit-de-divulgacao`; confirmar o rótulo e o papel ao implementar, R-011) —, conferindo a linha `‹id›, passo ‹n›: ‹o que falta›` (FR-10717, SC-4500)

### Implementação da US2

- [x] T011 [US2] Implementar `t/guia/producao.py`: `valores_de_producao()` por subprocesso com o `AMBIENTE_MINIMO` de `t/fixtures/producao.py`, guardado por worker; `EXCECOES` com o motivo de cada uma (transporte e sessão, `INTERFACE_SELETOR_IDENTIDADE`, `CENARIOS_DE_TREINAMENTO`); e `como_em_producao(settings, monkeypatch)`, que põe o valor de produção em toda booleana que difere e em todo texto ou lista vazio em produção, fora das exceções — **`AMBIENTE_DE_PRODUCAO` verdadeira** —, e faz `identidade.seletor_disponivel` responder verdadeiro, a única substituição da entrada (FR-10715, FR-10716, R-005, achado C1); um caso em `t/guia/test_producao.py` prova que, sem a substituição, a sessão cai, e com ela a tela abre
- [x] T012 [US2] Implementar `t/guia/atores.py`: papel → (ator do cenário, papéis do seletor), começando por `julgador`, `presidencia`, `gestor`, `publicador`, `elaborador`, `homologador`, `formalizacao`, `alocacao-a-etapa` e `designacao`; papel sem linha reprova com "o Guia não sabe quem exerce ‹papel› nos cenários" (R-004)
- [x] T013 [US2] Implementar `t/guia/conferencia.py`: monta o cenário (`t.fixtures.treinamento.carregar`), resolve `edital_id` e `processo_id` pelo manifesto e reprova outro parâmetro com a mensagem de R-006, identifica cada papel do passo (`t.interface.conftest.identificar`), pede a tela sob `como_em_producao`, extrai o texto visível (R-007) e devolve a lista de reprovações no formato do contrato
- [x] T014 [US2] Escrever `t/guia/test_conferencia_nos_cenarios.py`: parametrizado pelos tutoriais do catálogo da release (vazio hoje: nenhum caso) e pelo demonstrativo; marca `integration`, banco transacional como os testes dos cenários; afirma lista de reprovações vazia (FR-10711, FR-10712, FR-10716)
- [x] T015 [US2] Medir o caso verde do demonstrativo (`PYTEST_WORKERS=0`, três rodadas) e escrever o tempo no [quickstart](quickstart.md) §2 (R-008) — *~11 s os dois casos do C08, ~5 s por cenário montado*

**Checkpoint**: um rótulo trocado numa tela citada reprova a suíte, nomeando o tutorial (quickstart §3).

## Phase 4: User Story 1 — A pessoa acha "como faço" pela tarefa (P1)

**Goal**: a página "Guia do GPS", com busca e filtro, e a entrada na barra só com tutorial disponível.

**Independent Test**: com `catalogo_de_teste`, abrir `/gestao/guia` como Presidência, buscar, filtrar, abrir
pelo endereço do tutorial; com o catálogo da release, a barra sem a entrada (quickstart §4).

### Testes da US1

- [x] T016 [P] [US1] Escrever `t/guia/test_pagina.py`: ordem do arquivo (FR-10708); busca sem acento nem maiúscula, todas as palavras, palavras de busca (FR-10721); filtro com os papéis declarados e a contagem; sem resultado, a frase e "Limpar a busca e o filtro"; duas identidades de papéis diferentes veem a mesma lista (FR-10722); as partes do tutorial na ordem da FR-10723, e parte ausente não aparece; "Abrir a tela" só a quem alcança a seção, e tela de Edital sem link (FR-10724); `?abrir=` abre aquele `<details>`, e `abrir` desconhecido responde 200 no topo (FR-10725); configuração desligada some da lista, da busca e do filtro (FR-10714); catálogo vazio: 200 com a frase e sem entrada na barra (FR-10720, SC-4502); `django_assert_num_queries` igual ao de uma página de moldura e nenhuma escrita (SC-4503, FR-10726)
- [x] T017 [P] [US1] Acrescentar o Guia a `t/interface/test_novidades.py::test_a_barra_conta_sem_consultar_o_banco` (a barra com o Guia, zero consultas) e ajustar `t/interface/test_shell_da_gestao.py::test_cada_item_tem_icone_decorativo_e_nome_acessivel` para usar a fixture `catalogo_de_teste` (R-010); conferir que `DESTINOS` do mesmo arquivo responde 200 com o catálogo vazio

### Implementação da US1

- [x] T018 [US1] Implementar `ps/interface/guia_do_gps.py` (view `GET`, identidade como as Novidades, `filtrar(tutoriais, q, papel)` em memória com NFKD, `?abrir=`, nada gravado) e o `path("guia", …, name="guia")` em `ps/interface/urls.py` (R-009, contrato de telas)
- [x] T019 [US1] Escrever `ps/interface/templates/interface/guia_do_gps.html` pelo [contrato](contracts/telas.md) — formulário `GET` "Procurar uma tarefa" e "Papel", `<details id="tutorial-‹id›">` por tutorial, as « » como estão — e `ps/interface/static/interface/telas/guia-do-gps.css` pelo bloco `estilo_da_pagina`, com regra para toda classe citada (UX-2400 a UX-2402)
- [x] T020 [US1] Acrescentar `Secao("Guia do GPS", "interface:guia", AJUDA, ha_tutorial_disponivel, "i-guia")` entre "Arquivo de configuração" e "Novidades" em `ps/interface/navegacao.py`, com o predicado sobre `guia.catalogo.disponiveis()`, e o símbolo `i-guia` no sprite de `ps/interface/templates/interface/base.html` (FR-10720, R-010)
- [x] T021 [US1] Conferir a página a 375, 1.280 e 1.440 px pelo navegador do painel (quickstart §4) e registrar o resultado no PR (UX-2401)

**Checkpoint**: a página funciona com o demonstrativo e some com o catálogo da release.

## Phase 5: User Story 3 — Da tela, a pessoa chega ao passo a passo (P2)

**Goal**: a linha "Passo a passo no Guia do GPS:" nos blocos recolhidos que já existem.

**Independent Test**: com `catalogo_de_teste`, o Centro do Edital do C08 traz a linha no bloco preferido;
uma tela citada sem bloco fica igual (quickstart §5).

- [x] T022 [P] [US3] Escrever `t/guia/test_ajuda_contextual.py` (*o seguimento dos `include` entrou com a T033*): a tag com até três tutoriais, na ordem do catálogo, só os disponíveis (FR-10730, FR-10714); um guardião que lê os templates de `ps/interface/templates/` e recusa tela com bloco recolhido de ajuda sem a tag, ou com a tag duas vezes, ou fora do bloco preferido da FR-10732 (FR-10731, FR-10732); e a contagem dos blocos recolhidos de ajuda presa no número de hoje (SC-4504); o guardião segue os `{% include %}`, e o parcial de bloco conta como da tela que o inclui (achado C6)
- [x] T023 [US3] Implementar `passo_a_passo` em `ps/interface/templatetags/interface_extras.py` (lê `request.resolver_match.view_name`) e o parcial `ps/interface/templates/interface/_passo_a_passo.html`; a regra `.passo-a-passo` (só espaço) na folha comum da gestão em `ps/interface/static/interface/gestao/` (UX-2403)
- [x] T024 [US3] Fazer o inventário dos templates com bloco recolhido de ajuda ("Entenda o ato", "Termos desta tela", "Como preencher estes campos", "O que este passo pede, e o que vem depois", "O que esta prévia simula, e o que não") e pôr `{% passo_a_passo %}` uma vez por tela, no bloco da preferência da FR-10732, nos templates de `ps/interface/templates/interface/` que o inventário achar (dezesseis arquivos em 21/12, um deles o parcial `_como_preencher_o_marco.html`: a tag vai dentro do bloco, no parcial, e conta uma vez para cada tela que o inclui; a tela que o inclui e tem bloco próprio fica com a tag num só, pela preferência da FR-10732)

**Checkpoint**: com o catálogo da release vazio, nenhuma tela muda de aparência.

## Phase 6: User Story 4 — Escrever um tutorial é um caminho curto e conferido (P3)

**Goal**: o guia de curadoria, com o caminho que o usuário decidiu.

**Independent Test**: uma pessoa que não o escreveu redige um tutorial de teste por ele e chega à suíte verde
(SC-4506; na primeira leva, fora desta entrega).

- [x] T025 [US4] Escrever `doc/curadoria-do-guia.md`, irmão de `doc/curadoria-das-novidades.md`: o que vira tutorial e o que não vira (nada desligado em produção, nada de tela que uma onda ainda vai mudar); o **modelo do rascunho** em texto livre para a equipe; a transcrição por quem desenvolve e os comandos dos guardiões; a leitura por quem redigiu e a de outra pessoa da equipe, com a divergência indo ao usuário; quem redigiu dito na descrição do PR; como marcar o rótulo e o que fazer com rótulo que muda com o estado ou leva número; e a seção **"O que os guardiões não provam"** — a presença dos botões detecta a desatualização; que a instrução ensina a tarefa certa, quem confere é a equipe (FR-10740, FR-10742, FR-10743)
- [x] T026 [US4] Apontar o guia de curadoria no cabeçalho de comentário de `ps/guia/tutoriais.toml` e na linha da `203` do README

## Phase 7: Polish

- [x] T027 [P] Preencher a coluna "Prova" de [rastreabilidade.md](rastreabilidade.md) com os nomes reais dos testes
- [x] T028 [P] Atualizar a linha da `203` no README (estado e faixa) e o *Status* da [spec](spec.md)
- [x] T029 `cd backend && make lint check test-pg DB_NAME=ps_203`, inteira, uma vez; e `tests/test_citacoes_de_requisito.py`, `tests/test_readme_acompanha_o_codigo.py` e `tests/novidades` verdes
- [ ] T030 Registrar na Visão do Sistema (`docs/visao-sistema/`) e nas Novidades **só depois do merge e do primeiro tutorial**: a nota sobre uma página que não aparece em ambiente nenhum anunciaria o que não existe (plano, *Operação e ajuda*)

## Phase 8: O code review do #671

- [x] T031 Recortar a conferência ao conteúdo da tela, fora da moldura, do que está escondido e da linha do Guia, em `t/guia/conferencia.py` (`_Leitor`), e provar no demonstrativo que um rótulo só da barra ou só da linha do Guia reprova (achado 1, R-007)
- [x] T032 `parametros` no passo, `Passo.e_a_tela` e `catalogo.da_tela(rota, parametros)` em `ps/guia/catalogo.py`; a tag aceita `rota=` e os parâmetros; o parcial do marco diz a página da Classificação; o caso de duas etapas da mesma rota em `t/guia/test_ajuda_contextual.py` (achado 2)
- [x] T033 Casos da âncora inexistente e da rota fora da gestão em `t/guia/test_catalogo.py`; o guardião da ajuda contextual segue os `include` (achado 3)
- [x] T034 A recusa do demonstrativo na release compara título, passos normalizados e telas, em `t/guia/test_catalogo.py` (achado 4)
- [x] T035 A substituição do seletor só na entrada, em `t/guia/producao.py` (achado 5); as chaves do ambiente mínimo presas à infraestrutura, em `t/guia/test_producao.py` (achado 6)
- [x] T036 O critério de "bloco de ajuda" escrito em `t/guia/test_ajuda_contextual.py` (achado 7); o caso do redirecionamento sem C08 (achado 8); `fullmatch` no id (achado 9)

## Phase 9: A segunda revisão do #671

- [x] T037 Reprovar o parâmetro que a rota não tem em `t/guia/conferencia.py` (`referencias`), e a recusa do demonstrativo por duas assinaturas, com telas e rótulos juntos, em `t/guia/test_catalogo.py` (achados 1 e 2)
- [x] T038 Os nits 3 a 9: `e_a_tela` sem "None"; a leitura inline e o botão escondido; `NoReverseMatch` como reprovação; o status da lista; o docstring da substituição; o passo de navegação em `doc/curadoria-do-guia.md`

## Dependencies

- Setup (T001–T003) → Foundational (T004–T006) → todas as histórias.
- **US2** (T007–T015) depende só da fundação. T009 antes de T010 e T014; T011–T013 antes de T014.
- **US1** (T016–T021) depende da fundação; usa o demonstrativo (T009) como fixture da página.
- **US3** (T022–T024) depende da fundação e do endereço do tutorial (T018).
- **US4** (T025–T026) não depende de código; T025 pode começar junto com a US2.
- T030 fica fora desta entrega.

## Parallel Example

```text
Depois da fundação:
  T007 [US2] test_catalogo (referências)    T008 [US2] test_producao    T016 [US1] test_pagina
  T025 [US4] doc/curadoria-do-guia.md
```

## Implementation Strategy

1. **MVP = Setup + Fundação + US2**: o catálogo e os guardiões, provados pelo demonstrativo. É o que precisa
   existir antes do primeiro tutorial, e é a camada 3 da GOV-1.
2. **US1**: a página e a barra; invisíveis em todo ambiente enquanto o catálogo da release estiver vazio.
3. **US3**: a linha da ajuda contextual; também invisível com o catálogo vazio.
4. **US4**: o guia de curadoria, pronto para a primeira leva do GUIA-2.

Um PR de implementação, depois de o usuário ver este plano. Nenhum tutorial de produção nesta entrega.
