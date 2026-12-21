# Research: Modelos de etapa e mapa do certame (199)

Cada decisão diz o que foi escolhido, por quê, e o que se descartou. Os arquivos citados são os da
`main` em `14eaf853`.

## R-001 — O modelo é um dicionário no formato do cartão, aplicado pelo fragmento que já existe

**Decisão.** "Acrescentar Etapa" já é um `hx-get` ao fragmento `fragmento_etapa`
(`interface/views.py`), que desenha `_etapa.html` a partir de um dicionário `etapa_linha` no formato
de `ler_etapas` (`name`, `forma`, `maximumScore`, `weight`, `eliminatory`, `classificatory`,
`modalityCodes`, `evaluationsPerRegistration`, `deliberationRule`, `ownResultPublication`,
`criteria`…). O catálogo dos modelos (`editais/domain/modelos_de_etapa.py`) é uma tabela de
dicionários nesse formato; o fragmento recebe `?modelo=<chave>` e funde o dicionário do modelo no da
Etapa nova. "Escolher outro modelo" e "Começar em branco" são o mesmo `hx-get`, com `hx-swap` do
cartão inteiro (`outerHTML`) e o mesmo índice de linha.

**Por quê.** O pré-preenchimento é servidor desenhando valores, como a reexibição depois de uma
recusa — não há segunda cópia do cartão no navegador, que envelheceria a cada campo novo (o mesmo
argumento do rascunho local, `rascunho.js`). Nada grava: o fragmento só desenha.

**Descartado.** Preencher por JavaScript a partir de um JSON embutido: duplicaria o conhecimento de
quais campos existem e quebraria sem JavaScript.

## R-002 — A escolha do modelo fica num painel fora do cartão, com um botão por modelo

**Decisão.** O botão "Acrescentar Etapa" vira um `details` "Acrescentar Etapa" que abre a pergunta
"Começar de um modelo?" e sete botões, um por linha, cada um com o nome e a descrição. Cada botão é o
`hx-get` do fragmento com o modelo. Sem JavaScript o `details` abre por teclado e toque, e o `hx-get`
precisa do htmx, como hoje.

**Por quê.** A FR-428 da `030` proíbe ajuda dentro do cartão; a escolha antes do cartão é o que a v1
já fazia e a v3 manteve (C-9). `details` é o elemento que a composição já usa para "Como preencher".

**Descartado.** Um `select` com os modelos: esconde as descrições, que são a parte que fala a língua
de quem elabora (Q-VAL-2).

## R-003 — O contexto dos modelos mora numa linha por Edital, fora das tabelas da Etapa

**Decisão.** Modelo novo `editais.ContextoDosModelosDeEtapa`: uma linha por Edital (`OneToOne`),
com `etapas` em JSON — `{id da Etapa: {"modelo": chave, "confirmadas": {campo: contexto}}}`. A
interface o regrava inteiro a cada gravação do passo Etapas, na mesma transação do `replace_draft`.

**Por quê.**
- `replace_draft` apaga e recria as Etapas a cada gravação de **qualquer** passo; uma chave
  estrangeira para `EtapaAvaliacao` com `CASCADE` apagaria o contexto quando alguém gravasse os
  Perfis. A identidade da Etapa é estável (o formulário a preserva), e é ela que o JSON usa.
- Nada nele entra no `edital_snapshot`, no resumo canônico nem na `RevisaoEdital`: a FR-10141 exige
  isso, e a linha separada o garante por construção — o snapshot lê as tabelas do conteúdo, e esta
  não é uma delas.
- Uma linha por Edital, e não uma por Etapa, evita excluir linha quando a Etapa sai: a regravação
  simplesmente não a leva no JSON.

**Descartado.** Colunas em `EtapaAvaliacao` (levaria a origem ao domínio da Etapa, contra a
`Q-COMP-2`); uma tabela por Etapa com FK (o `CASCADE` acima); a sessão do navegador (perde-se ao
trocar de máquina e não cobra a submissão).

## R-004 — O pendente não se grava: deriva-se do contexto atual

**Decisão.** `modelos_de_etapa.pendentes(etapa, registro)` devolve as decisões críticas visíveis na
configuração atual (FR-10111) cujo contexto atual não é o contexto confirmado. O contexto é uma
cadeia estável (FR-10142):

| Decisão | Visível quando | Contexto |
|---|---|---|
| `eliminatory` (pontuada) | forma pontuada | `PONTUADA` |
| `unfavorableOutcomeEffect` | alcance restrito e eliminatória | `forma|R:códigos ordenados` |
| `absenceEffect` | idem | idem |

"Elimina?" com "Sim" e sem nota mínima é pendente, ainda que confirmado.

**Por quê.** Guardar "o que está pendente" duplicaria a configuração e envelheceria com ela — uma
mudança pela API, por exemplo, deixaria a lista errada. Derivar garante a D-005 por construção:
mudar nome ou peso não muda o contexto; mudar as Modalidades muda.

## R-005 — Como a gravação decide que uma resposta foi dada no contexto atual

**Decisão.** Cada decisão crítica do cartão leva um campo oculto `etapa-N-contexto-<campo>`. O
servidor o desenha com o contexto da confirmação, se a decisão está confirmada no contexto atual, e
vazio se está pendente (e então a opção vem desmarcada). Na gravação, a decisão está confirmada se, e
só se, **há resposta enviada** e o oculto é **o contexto atual ou vazio**:

- desenhada pendente, sem resposta: continua pendente;
- desenhada pendente, respondida (com ou sem JavaScript): o oculto está vazio → confirmada no
  contexto atual;
- desenhada confirmada, nada mudou: o oculto é o contexto atual → continua confirmada;
- desenhada confirmada, a pessoa mudou o contexto **sem** JavaScript: a opção marcada é sobra, o
  oculto é o contexto antigo → pendente;
- **com** JavaScript (`modelos-de-etapa.js`), a mudança de contexto desmarca a decisão e esvazia o
  oculto na hora, e a resposta seguinte grava o contexto novo nele.

**Por quê.** É a única forma de distinguir, no servidor, uma resposta dada de uma opção que ficou
marcada de outro contexto, sem depender de JavaScript para a correção (só para a experiência). O
caso que escapa — sem JavaScript, a pessoa responde **e** muda o contexto no mesmo envio de uma
decisão desenhada pendente — confirma a resposta no contexto novo; é o comportamento de quem vê a
pergunta aberta e a responde, e fica registrado.

## R-006 — "Elimina?" é um par de rádios com nome próprio, e só no cartão de modelo

**Decisão.** No cartão de Etapa com modelo, a caixa `etapa-N-eliminatory` da pontuada dá lugar a
`etapa-N-eliminaResposta`, com `SIM` e `NAO`. `ler_etapas` lê `eliminatory` da resposta quando o
envio traz o marcador `etapa-N-modelo`; sem resposta, `False` (o valor da caixa desmarcada) e a
pendência. A folha ganha a regra que esconde `.so-eliminatoria` na pontuada sem `SIM` marcado, ao
lado das que já existem em `gestao/telas.css`.

**Por quê.** Com dois rádios de nome `-eliminatory`, a regra existente
(`:has(input[name$="-eliminatory"]:not(:checked))`) seria verdadeira sempre e esconderia os efeitos.
Nome próprio separa "Não" de "sem resposta" (C-12, item 1) sem mexer no cartão de hoje.

## R-007 — Os efeitos e o "O mesmo efeito" sem resposta

**Decisão.** No cartão de modelo, os rádios dos efeitos nascem desmarcados quando pendentes. A
leitura distingue **ausência** do campo (sem resposta) de **presença vazia** ("O mesmo efeito", cujo
valor é `""`), que `_texto(...) or None` hoje confunde. A gravação continua guardando `None` para os
dois — o "mesmo efeito" é `None` na coluna desde a `164` —, e a diferença fica no contexto da
confirmação.

## R-008 — A pendência é um achado impeditivo, só na submissão e na Revisão

**Decisão.** `modelos_de_etapa.achados(stages, registro)` devolve `ValidationFinding` com severidade
impeditiva, código `decisao_do_modelo_a_confirmar` e caminho `/stages/id=<id>/<campo>`, mensagem
que nomeia a Etapa e a decisão. Quem a consome:

- `submit_edital` (`publicacoes/application/publish_edital.py`) soma os achados aos de
  `validate_for_publication` antes de `blocking_findings`;
- `_pendencias` (`interface/views.py`) os soma no Edital em elaboração, e o caminho `/stages/…` já
  leva ao passo Etapas por `_destino`.

`validate_for_publication` **não** muda: a conferência da publicação (`028`) continua a mesma
(FR-10119), e a homologação e a publicação só acontecem depois da submissão.

**Descartado.** Pôr o achado em `validate_for_publication` — exigiria levar o contexto ao snapshot,
contra a FR-10141, e faria a publicação conferir o que só a composição conhece.

## R-009 — "Novo Evento" do Evento da Etapa reaproveita a criação das publicações próprias

**Decisão.** O seletor `etapa-N-scheduleEventId` ganha a opção `novo` e os campos
`etapa-N-evento-inicio` e `etapa-N-evento-fim`, no mesmo parcial de datas das publicações próprias.
`forms.com_eventos_da_publicacao_propria` — renomeada por dentro para tratar também a execução —
cria o Evento com `_na_posicao_da_data`, tipo "Avaliação" e descrição composta do nome da Etapa
(`"Avaliação — <Etapa>"`), e põe a identidade nova em `scheduleEventId` antes do `replace_draft`. A
descrição composta acompanha o nome, pela regra que já existe para os papéis.

**Por quê.** É o mecanismo da `185` (D-006 desta spec): posição pela data, recusa com âncora,
reexibição do digitado, nada criado se a gravação for recusada. A duplicidade (FR-10145) não pode
acontecer por construção: o Evento só nasce na gravação que dá certo, e a tela seguinte já mostra o
Evento vinculado, e não "Novo Evento".

## R-010 — O mapa lê a sequência como o andamento, e as frases da configuração

**Decisão.** `interface/mapa_do_certame.py` monta, por Perfil, a lista de pontos a partir de
`andamento.sequencia_do_perfil` — a leitura da `jornada()` sem selecionado que o andamento da `127`
já faz, com a inversão do sorteio com Etapa de habilitação. Cada ponto ganha o resumo e as três
colunas, escritas a partir dos campos da Etapa e do marco, e as publicações das fontes do R-011. Não
há consulta a inscrição, candidato nem resultado.

**Por quê.** C-14 e D-008: nenhuma regra de passagem nova, e a sequência já testada da `127`.

## R-011 — As fontes das seis publicações no rascunho

Levantado no código em 20/12 (snapshot de `edital_snapshot`, `publicacoes/application/publish_edital.py`):

| Tipo | No rascunho | Quando, no mapa |
|---|---|---|
| Relação das inscrições (`148`) | **não há**: o ato escolhe a Etapa de análise e o período de recurso na hora (decisão de não configurar o cronograma, na `148`) | "no ato, depois do período de inscrições" — o fim do Evento com `isRegistrationPeriod`, quando há |
| Convocação para a Etapa | a convocação própria: `schedule[].stageResult = {stageId, role: "CONVOCACAO"}`, lida por `etapas.eventos_do_resultado` (`editais/domain/etapas.py`). A agenda (`167`) **não se declara** na composição | a data do Evento; sem publicação própria, "agenda ou convocação, decididas depois da publicação" |
| Resultado da Etapa | papéis `PRELIMINAR` e `DEFINITIVA` do mesmo mecanismo | a data do Evento |
| Prazo de recurso | papel `RECURSO` (Evento com início e término); no marco, `appealWindow = {admits, durationDays, unit}`, **sem Evento** | a data do Evento; no marco, "N dias contados da divulgação do resultado" (o texto de `prazo_do_recurso` do PDF) |
| Resultado classificatório | o marco; **sem data** (o modelo do marco não tem Evento) | "no ato, depois da publicação" |
| Convocação para as vagas (`149`) | `callForm`, `convocationSequence`, `callInformation` no Perfil; **sem data** — o veículo se declara no ato | "no ato, depois do resultado"; a forma de comunicação do Perfil |

**Consequência para a spec (corrigida em 20/12):** o protótipo dizia que a agenda "precisa do
término" do Evento. Não precisa — "Evento com início e sem fim é um dia só"
(`agendamento/application/leitura.py`) —, e a composição não declara agenda. A FR-10125 e o caso-limite
foram corrigidos, e o aviso "a agenda desta Etapa não poderá ser montada" não entra no mapa.

**Os avisos que existem e o mapa usa** (R-012): `appeal_schedule_review` (advertência, caminho
`schedule`, nos marcos que publicam recurso); `stage_without_schedule_event` (advertência, na Etapa);
`field_constraint_violated` em `/stages/id=<e>/ownResultPublication` (o recurso sem término e a ordem
dos papéis) e em `/stages/id=<e>/stageResult/<PAPEL>` (papel sem Evento); `appeal_window_invalid` no
marco. A sequência e a `expectativa_das_etapas` do andamento são puras sobre o conteúdo, e valem
sobre o snapshot do rascunho.

## R-012 — Os avisos do mapa são as pendências de `_pendencias`, postas pelo caminho

**Decisão.** O mapa recebe a mesma lista de `_pendencias` que "O que falta para submeter" mostra, e
põe cada item no ponto cujo caminho ele nomeia: `/stages/id=<id>…` na Etapa, os papéis da publicação
própria na Etapa, `/profiles/id=…/classificationMilestones/id=<id>…` no marco, e a advertência da
conferência dos prazos de recurso (`schedule`) nos marcos que publicam recurso. O que não tem ponto
fica só em "O que falta para submeter", que não muda (FR-10133).

**Por quê.** D-009: o aviso do mapa é lugar, e não regra. A lista é a mesma, de modo que as duas
superfícies nunca discordam.

## R-013 — A ajuda é texto do bloco recolhido, e o Cronograma ganha o seu

**Decisão.** As entradas novas da FR-10137 vão para o `details.como-preencher` de
`compor_etapas.html`; a FR-10147 cria o mesmo bloco em `compor_cronograma.html`. Nada dentro dos
cartões (o guardião da FR-428 da `030` continua valendo).

## R-014 — Operação e ajuda

A seção que a governança de 17/12 pede (FR-10140) está no `plan.md`.
