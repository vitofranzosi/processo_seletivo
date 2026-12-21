---

description: "Tarefas da continuidade depois do ato (A) e das ações por intenção (B)"
---

# Tasks: Operação do Edital publicado — continuidade e ações por intenção

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/inventario-dos-atos.md](contracts/inventario-dos-atos.md),
[contracts/telas.md](contracts/telas.md), [quickstart.md](quickstart.md)

**Testes**: entram, e vêm antes do código de cada fase: o plano prevê um teste por requisito, e o
pedido de 18/12 exige testes que reprovem o comportamento de hoje, o guardião do inventário incluído.

**Dois incrementos, dois PRs.** As fases 1 a 6 são o **incremento A** (continuidade, OP-1), que segue
já. A fase 7 é o **incremento B** (ações por intenção, OP-2), que em 18/12 **só começaria depois da
validação com a equipe** (`Q-OP-3`) e do merge de A; em 21/12 o usuário o adiantou (FR-10025), e a
validação olha o cartão no sistema.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode correr em paralelo (arquivos diferentes, sem dependência pendente)
- **[Story]**: US1 a US4, as histórias da spec

Caminhos relativos à raiz do repositório. `backend/processo_seletivo/` abreviado como `ps/`, e
`ps/interface/templates/interface/` como `tpl/`.

---

## Phase 1: Setup

- [X] T001 Partir da `main` atual (com o #649) e trazer a pasta `specs/198-*` do #651; conferir se o #647 e o #648 entraram e se tocam `ps/interface/andamento.py` ou `ps/interface/em_aberto.py` (o plano diz que não precisam); um `DB_NAME` próprio para a suíte

---

## Phase 2: Foundational — o bloco, a leitura e o guardião (bloqueia US1 a US3)

**Objetivo**: o parcial "Em seguida", a leitura que o alimenta e o inventário conferido pela suíte.

- [X] T002 [P] Testes do "Em seguida" em `backend/tests/interface/test_em_seguida.py`: link só no que é da pessoa, o papel no que não é, "aguarda até" e "impedida"; recorte por natureza; no máximo três e "E mais N no Centro"; "Nada mais em aberto…" sem passo inventado; a volta ao Centro e à lista; a leitura não roda quando o modelo não a lê (FR-10002 a FR-10005)
- [X] T003 [P] Guardião em `backend/tests/interface/test_continuidade_dos_atos.py`: o inventário (rota → forma, e motivo para `fora`) espelhando [contracts/inventario-dos-atos.md](contracts/inventario-dos-atos.md); (a) toda rota do namespace `interface` cuja view aceita `POST` está no inventário, achada pelo resolvedor (molde `_descer` de `backend/tests/integration/sorteios/test_superficies_da_semente.py`) e pela leitura do decorador da view; (b) toda rota *bloco* ou *série* tem, no modelo da resposta, o parcial ou a volta; (c) nenhuma view do inventário redireciona para `portal:`; e um controle de que o detector enxerga uma rota fictícia (FR-10008 a FR-10010, SC-3802). **Reprova hoje** nas 40 rotas que mudam
- [X] T004 ~~Em `ps/interface/em_aberto.py`~~ O corte em três e o "mais N" ficaram em `ps/interface/continuidade.py` (`LIMITE`), e `em_aberto.py` não mudou (R-002)
- [X] T005 Criar `ps/interface/continuidade.py` com `em_seguida(edital, ator, *, naturezas=None, lista=None)`, que devolve um callable (como `views._proximo_nesta_lista`) e, lido, o retorno do data-model (`itens`, `mais`, `centro`, `lista`); e `frente` para a frase do vazio com recorte (FR-10003, FR-10004)
- [X] T006 Criar `tpl/_em_seguida.html` a partir do bloco de `tpl/recurso.html` (linhas 19 e 20), com as classes da `139` (`proximo-nesta-lista`, `retorno-ao-centro`) e a linha "E mais N no Centro" (UX-1700); a regra de estilo, se faltar, em `ps/interface/static/interface/gestao/` (a folha comum já tem as duas classes)
- [X] T007 Em `tpl/recurso.html` e no retorno do julgamento (`ps/interface/views.py`, `_retorno_do_julgamento`): usar o parcial e `continuidade.em_seguida`; a saída é a de antes (o teste de `backend/tests/interface/test_reavaliacao_pelas_telas.py` continua passando) (FR-10015)

**Checkpoint**: T002 passa; T003 continua reprovando só nas rotas que as fases seguintes mudam.

---

## Phase 3: User Story 1 — Depois de consolidar, o que vem e a volta ao Edital (P1) 🎯 MVP

**Objetivo**: a Distribuição e as telas da Etapa respondem com o bloco, e a trilha passa pelo Edital.

**Teste independente**: no C05, consolidar como `treino.presidencia` (quickstart, incremento A).

- [X] T008 [P] [US1] (feito em `backend/tests/interface/test_em_seguida.py`, com o cenário da presidência da `012`, sem carregar o C05: a forma é a mesma, e a carga custa um minuto) Testes: no C05, a trilha da Distribuição tem "Edital SIM05/2026" com link; consolidar responde com a frase, o "Em seguida" e a volta (SC-3800, FR-10012, FR-10013)
- [X] T009 [P] [US1] Testes de interface, um por rota, em `backend/tests/interface/test_continuidade_dos_atos.py`: distribuir, remover da distribuição, impedimentos, registrar ocorrência, reabrir avaliação e encaminhar ao vivo respondem com o bloco
- [X] T010 [US1] Trilha com o Edital (`_ate_o_edital_na_trilha.html` ou o elo escrito como nas telas da agenda) em `tpl/distribuicao.html`, `tpl/ocorrencia.html`, `tpl/impedimentos.html`, `tpl/conclusoes.html`, `tpl/resultados.html` e `tpl/encaminhar_ao_vivo.html` (FR-10012, D-007)
- [X] T011 [US1] Em `ps/interface/views.py` (`distribuicao`, `distribuicao_remover`, `impedimentos`, `reabrir_avaliacao`, `consolidar_resultados`, `registrar_ocorrencia`) e `ps/interface/verificacao.py` (`encaminhar_ao_vivo`): a chave `em_seguida`, posta só quando a frase do ato saiu da sessão, com o recorte da Etapa (R-002); o parcial nos modelos, logo abaixo da frase (FR-10013)

**Checkpoint**: o C05 do quickstart passa à mão e por teste.

---

## Phase 4: User Story 2 — O Publicador publica o resultado da Etapa e continua na gestão (P1)

**Objetivo**: a única rota que sai da gestão passa a responder nela.

**Teste independente**: no C22, publicar como Publicador.

- [X] T012 [P] [US2] Testes no C22, em `backend/tests/integration/treinamento/test_continuidade_nos_cenarios.py`: a resposta é da gestão (não redireciona a `portal:`), tem "Ver na página pública" com o endereço do documento, o "Em seguida" diz que o definitivo aguarda até ‹dia›, e há a volta (FR-10000, FR-10011, SC-3801)
- [X] T013 [US2] Em `ps/interface/resultados_da_etapa.py`: depois de publicar, redirecionar à própria tela com o sinal do ato (a publicação guardada na sessão), e não ao portal; no `GET` com o sinal, a frase, o link do documento e `em_seguida` com o recorte da Etapa (R-005)
- [X] T014 [US2] Em `tpl/resultados_da_etapa.html`: a trilha com o Edital, "Entenda o ato" (um conceito em `ps/interface/conceitos.py`, se a publicação do resultado da Etapa ainda não tiver) e o bloco (FR-10011)

**Checkpoint**: o C22 do quickstart passa; o guardião (c) não acha mais `portal:`.

---

## Phase 5: User Story 3 — Todo ato sobre um Edital volta com as quatro respostas (P2)

**Objetivo**: o resto do inventário. Cada grupo é independente dos outros.

**Teste independente**: o guardião (T003) passa inteiro.

- [X] T015 [P] [US3] Recurso: em `ps/interface/views.py` (`admitir_recurso`) e `ps/interface/instrucao_do_recurso.py` (`instruir_recurso`), a frase do ato (admitir não tem nenhuma hoje) e o bloco, recorte `RECURSO` e `INSTRUIR`, com a volta aos recursos do Edital ou aos recursos a instruir; modelos `tpl/recurso.html` e `tpl/instrucao_do_recurso.html` (FR-10001, FR-10005)
- [X] T016 [P] [US3] Cadeia da Retificação (forma *bastão* no inventário): em `ps/interface/views.py` (`retificar`, `retificacao_editar`, `retificacao_ato`) e `tpl/retificacao_detalhe.html`, a frase nomeia o ato (o rótulo do ato da Retificação, no lugar de "Ato registrado."), o bastão que já existe continua sendo o "Em seguida", e a volta ao Edital entra (FR-10014, R-006); teste no C13
- [X] T017 [P] [US3] Telas do marco: o bloco do marco (`_proximo_nesta_lista.html`) em `tpl/publicacoes_do_marco.html` (depois de publicar o resultado) e em `tpl/marco.html` (depois de um gesto), com `views._proximo_nesta_lista` nas duas views (FR-10027)
- [X] T018 [P] [US3] Agenda da Etapa: em `ps/interface/agenda_da_etapa.py`, o bloco nas respostas de configurar, publicar, reenviar, remarcar e cancelar (recorte `AGENDA`, `ETAPA`, `AVISAR`), e a volta ao Centro nas de preencher, agendar e liberar (série), em `tpl/agenda_montar.html` e `tpl/agenda_publicada.html`
- [X] T019 [P] [US3] Avisos: em `ps/interface/avisos.py` e `tpl/aviso.html`, o bloco depois de confirmar, reenviar e interromper (sem recorte)
- [X] T020 [P] [US3] Formalização: em `ps/interface/views_formalizacao.py` e `tpl/formalizacao_definicao.html`, o bloco depois de definir, designar e revogar (recorte da passagem ao setor)
- [X] T021 [P] [US3] Validade e publicações das inscrições: em `ps/interface/views.py` (`validade_do_processo_seletivo`) e `ps/interface/inscricoes_publicadas.py`, com `tpl/validade_do_processo_seletivo.html` e `tpl/publicacoes_das_inscricoes.html`, o bloco (sem recorte)
- [X] T022 [P] [US3] Coincidências de CPF: em `ps/coincidencias/interface/views.py` e no modelo do detalhe, o bloco depois de cada registro (sem recorte); a trilha fica como está (R-015)
- [X] T023 [P] [US3] Série: a volta ao Centro na resposta parcial da conferência de documento (`tpl/_confirmacao_da_conferencia.html`, FR-10028) e no horário a horário da agenda (`tpl/agenda_montar.html`). Revisto: a conferência de identidade e a Mesa do avaliador ficaram **fora** (o contrato diz por quê)
- [X] T024 [US3] Regressão: as cinco rotas *Centro* continuam com a frase no alto, e as 26 do marco com o bloco da `139` (os testes de `test_andamento_transicoes.py` e `test_chegada_e_volta_nos_cenarios.py` continuam passando) (FR-10006, FR-10007)

**Checkpoint**: o guardião passa inteiro; o C13 do quickstart passa.

---

## Phase 6: Polish do incremento A

- [X] T025 Orçamento de consultas (revisto: `test_a_leitura_so_acontece_quando_o_modelo_a_le` prende que a leitura não consulta nada até o modelo a ler, e que sem ato não há leitura; o custo dela é o de `em_aberto.do_edital`, o mesmo que o Centro paga): a resposta com o bloco custa uma derivação do andamento, numa rota de cada grupo, presa em `backend/tests/interface/test_em_seguida.py`; abrir a tela sem ato não paga nada (SC-3806)
- [X] T026 [P] Varreduras: classe nova com regra na folha, nenhum estilo ou script inline, vocabulário (as telas novas entram na lista literal da varredura, se a usarem); acessibilidade do parcial (UX-1700, UX-1703)
- [X] T027 [P] Visão do Sistema (`docs/visao-sistema/`) e CHANGELOG do mês. A nota das Novidades **depois do merge**: a curadoria não deixa citar PR fora da `main`; o texto proposto está na descrição do PR
- [ ] T028 `cd backend && make lint check` e os diretórios afetados contra PostgreSQL (`make test-pg DB_NAME=<próprio>`); o inventário de negativas da `033`, se entrar `raise Http404`
- [X] T029 [P] Verificar à mão o C05 e o C22 num banco de demonstração (quickstart) e anexar ao PR o que se viu (18/12, banco `ps_198_demo`: a consolidação no C05 e a publicação preliminar no C22)
- [X] T030 Marcar as tarefas feitas, atualizar o *Status* da spec e a linha do README; conferir que a seção "Operação e ajuda" do plano descreve o que A mudou (FR-10026)
- [X] T030b Revisão do diff (18/12): o lote recusado por inteiro (0 feitas) mostrava o "Em seguida" como se o ato tivesse acontecido, na Distribuição, na consolidação, no encaminhamento e na Ocorrência; agora o bloco só aparece com `feitas` > 0 (Edge Cases), com teste em `test_em_seguida.py`. O guardião passou a exigir também que o módulo que responde monte o "Em seguida" (um `include` sem a variável desenha nada, calado). As asserções de retorno entraram nos testes que já percorrem os atos: marco, publicação do resultado, avisos, validade, Retificação e instrução
- [X] T030c Material da Parte 1 da validação de B: o protótipo `prototipo-w2-para-a-validacao.html` (C13 nas duas versões, C02 e C14, com as decisões de 18/12), a ficha de registro e o modelo do resultado, em `validacao-com-a-equipe.md`
- [ ] T030a Depois do merge de A, propor ao usuário a data da Parte 2 da validação (C05 e C22, [validacao-com-a-equipe.md](validacao-com-a-equipe.md)); o resultado entra em `resultado-da-validacao.md` (SC-3804). Não bloqueia nada

---

## Phase 7: User Story 4 — Ações por intenção (P2) · incremento B

**Pré-condição**: A mergeado (#653). ~~A validação com a equipe feita antes~~ — a pré-condição de 18/12
(`Q-OP-3`) caiu em 21/12, por decisão do usuário (FR-10025): a validação
([validacao-com-a-equipe.md](validacao-com-a-equipe.md), Parte 1, que mede o SC-3803) olha o cartão no sistema,
com o PR em rascunho. Se ela mudar o desenho, as tarefas que ela tocar se reescrevem antes de o cartão mudar.

**Teste independente**: o incremento B do [quickstart](quickstart.md).

- [X] T031 [P] [US4] Testes em `backend/tests/interface/test_acoes_por_intencao.py`, sem banco: a repartição em cinco intenções; nada inexistente, desligado (as duas chaves), incompatível com o estado ou desabilitado com motivo; a linha de quem não pode só a quem conduz, sem link, com o papel e sem permissão; o cartão some sem linha; cada ação num lugar só (FR-10016 a FR-10023, SC-3805)
- [X] T032 [P] [US4] Testes nos cenários em `backend/tests/integration/treinamento/test_acoes_por_intencao_nos_cenarios.py` (o arquivo que esta tarefa nomeava não existe na `main`): C02 (Gestor, avaliador, as três chaves desligadas), C13 (Elaborador, presidência sem papel — o C13 nasce sem comissão, e o caso a constitui pelo comando da carga), C14 (Gestor)
- [X] T033 [US4] `por_intencao(edital, conjunto, *, comunicado, aviso, conduz)` em `ps/interface/acoes.py`, ao lado de `hierarquia`, com a tabela fixa de "quem pode" (R-008, R-009). O estado de quem não pratica é o da `104` sem a permissão (`retificavel`, `_suspensao_cabivel`, as situações do ato); o do comunicado, `comunicados.no_cartao_por_intencao`, porque só a apresentação lê o comunicado (FR-9402 da `192`)
- [X] T034 [US4] `tpl/_por_intencao.html` e a inclusão em `tpl/centro_do_edital.html`, dentro da coluna de "O que fazer agora"; a regra em `ps/interface/static/interface/telas/centro.css`, empilhando a 375 px (UX-1701, UX-1702)
- [X] T035 [US4] Tirar de "Ações e consultas do Edital" e de "Interromper o Edital" o que foi para o cartão, em `tpl/centro_do_edital.html` e `ps/interface/centro_do_edital.py` (FR-10023)
- [X] T036 [US4] A nota de cobertura de Minhas atividades nomeia o cartão, em `ps/interface/atividades.py` (FR-10024)
- [X] T037 [US4] Orçamento de consultas do Centro igual com e sem o cartão (SC-3806), preso para o Gestor no C02 e para a presidência sem o papel de Gestor no C13 — esta lê a suspensão aberta do histórico que o Centro já leu, e a versão da memória da requisição (revisão do #661). Desde a decisão de 21/12, a pergunta "há o que avisar?" custa até duas consultas `EXISTS` a quem envia aviso, presas em teste, e, depois do merge do #660 (161), os tetos do detalhe ficaram em 75 e 90 (62 e 75 medidos com os dois blocos, mais ~20%); a primeira dobra (UX-1701 × R-011) tem um caso no navegador marcado como falha esperada estrita, até a decisão do usuário; lint, check, test-pg, Visão do Sistema e CHANGELOG. As Novidades, **depois do merge**, em outro PR (`doc/curadoria-das-novidades.md`)

---

## Dependencies & Execution Order

- **Setup (T001)** → **Foundational (T002–T007)** → US1, US2 e US3 podem correr em paralelo entre si
  (arquivos diferentes), mas **T011** e **T015**/**T016**/**T021** tocam `ps/interface/views.py`: em
  série, para não conflitar.
- **Polish (T025–T030)** depois das três histórias de A.
- **US4 (T031–T037)** depois do merge de A (e, até 21/12, da validação). Nada de B entra no PR de A.

### Parallel Example: Phase 5

```text
T018 agenda (agenda_da_etapa.py)   T019 avisos (avisos.py)   T020 formalização (views_formalizacao.py)
T022 coincidências (coincidencias/interface/views.py)        T023 série (modelos)
```

## Implementation Strategy

**MVP = Foundational + US1 + US2**: o bloco, o guardião, a Distribuição e a publicação do resultado da
Etapa. É o que o plano de 17/12 nomeia, e o que a validação confirma no C05 e no C22. US3 completa o
inventário no mesmo PR, porque o guardião só fica verde com ele inteiro; se o PR crescer demais, US3
pode ir num segundo PR de A, com as rotas dele marcadas no inventário até lá.

**O mínimo que resolve**: em quase todas as rotas, a mudança é uma chave de contexto e um `include`.
Nenhuma rota, permissão, migration ou regra de disponibilidade nova.
