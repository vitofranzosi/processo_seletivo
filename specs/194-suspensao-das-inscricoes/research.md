# Research: Suspensão e retomada das inscrições

As decisões de produto estão na spec, em § *Clarifications* (dez decididas pelo usuário em 17/12) e em §
*Decisões pendentes* (só a `Q-SUS-10` no escopo, que não muda requisito). Aqui ficam as **técnicas**, em
`T-NNN`. Caminhos relativos a `backend/processo_seletivo/`, salvo os que começam por `backend/`, `specs/` ou
`doc/`. As linhas citadas são as da `main` em `e3eda72b`, lidas em 17/12.

## Medições de 17/12/2026

| O quê | Valor | Onde |
|---|---|---|
| Tabelas append-only (`M`) | **87** | `len(TABELAS_APPEND_ONLY)`, `seguranca/papeis.py:35-252` |
| Tipos no lote PDF/A | **11** | `backend/tests/pdfa/exemplares.py:209-221` (o último é o comunicado) |
| Chamadas da régua do período fora de `tests/` | **~31, em 21 arquivos** | `periodo_de_inscricoes`, `recebe_inscricoes`, `edital_recebe_inscricoes` |
| Templates que comparam o estado do período como texto | **~8** | `portal/_periodo.html`, `_cartao_da_selecao.html`, `_rascunho_fechado.html`, `inscricoes.html`, `interface/_linha_do_edital*.html`, `visao_geral.html`, `_consulta.html` |
| Migrations de `inscricoes` e de `avisos` | 10 e 5 | `inscricoes/migrations/`, `avisos/migrations/`; a contagem por app tem guardião em `backend/tests/migrations/test_migrations.py` |
| Origens de aviso | 6 (vão a 8) | `avisos/domain/nomes.py:24` |

**Medir de novo na implementação.** O PR #625 (`193`) e outras frentes podem mudar `M`, o lote e as
contagens antes do merge desta.

## T-001 — Os atos moram em `inscricoes`, ao lado da régua do período

**Decisão**: os dois modelos (`SuspensaoDasInscricoes`, `RetomadaDasInscricoes`), o domínio
(`inscricoes/domain/suspensao.py`), a aplicação (`inscricoes/application/suspensao.py`) e o documento
(`inscricoes/infrastructure/documento_da_suspensao.py`) ficam no app `inscricoes`.

**Razão**: a régua do recebimento é `inscricoes/domain/periodo.py`, e a suspensão só existe para mudá-la.
O ato de cancelamento da titular (`CancelamentoDaInscricao`, `190`) já mora ali, append-only. Ao contrário
do comunicado, a suspensão **deve** ser lida por todos — não há guardião de leitores a sustentar, e um app
próprio não compraria nada.

**Alternativas**: um app `interrupcoes`, que receberia também o cancelamento do incremento 2. Recusada
agora: o cancelamento mora em `processos/` e o incremento 2 não está especificado; mover depois é mais
barato que adivinhar hoje. Em `divulgacao`, ao lado da prorrogação: recusada, porque a suspensão não é
divulgação de resultado e a régua não mora lá.

## T-002 — Duas tabelas append-only, e as duas invariantes no banco

**Decisão**:

- `SuspensaoDasInscricoes`: Edital, número (por Edital), instante em que o recebimento parou, motivo,
  autoridade e unidade congeladas, documento e resumo, alcance gravado, publicado por e em.
  `UniqueConstraint(edital, numero)`.
- `RetomadaDasInscricoes`: `OneToOneField` para a suspensão (**a segunda retomada é recusada pelo banco**,
  FR-9610), instante em que o recebimento voltou, término que vale, Retificação citada (nula), motivo,
  autoridade, unidade, documento, alcance. O número é o da suspensão (FR-9641): não há coluna, para não
  haver duas fontes.
- **"No máximo uma suspensão sem retomada por Edital"** (FR-9602) não cabe em constraint declarativa,
  porque depende da outra tabela. Vai num **gatilho `BEFORE INSERT`** na suspensão, na mesma migration dos
  gatilhos append-only: recusa a linha se houver suspensão do mesmo Edital sem retomada. É a segunda
  camada; a primeira é a trava do comando (T-006).

**Razão**: o molde da `107` (suspensão de pessoa aberta enquanto não houver reativação) e da `190`. Duas
tabelas deixam cada ato com o seu documento, a sua autoria e o seu motivo, sem coluna mutável.

**Alternativas**: uma tabela só, com `tipo` (suspensão ou retomada). Recusada: a retomada aponta para uma
suspensão, e a FK para a mesma tabela com `tipo` exigiria CHECKs compostos que a forma de duas tabelas
dispensa. Uma coluna `retomada_em` na suspensão: recusada, a suspensão é append-only.

## T-003 — A régua do período: a suspensão é parâmetro obrigatório

**Decisão**: `periodo_de_inscricoes(conteudo, agora, *, suspensao)` — keyword **obrigatório, sem
padrão**. `suspensao` é um valor de domínio (`Suspensao(desde, numero)`) ou `None`, e é sempre a suspensão
**aberta** (sem retomada) do Edital. A função continua pura. Regra:

1. calcula o estado como hoje (`FUTURO`, `ABERTO`, `ENCERRADO`, `NAO_DESIGNADO`; declarado cancelado);
2. com suspensão aberta e o estado `FUTURO` ou `ABERTO`, o estado é **`SUSPENSO`**, com `suspensa_desde` e
   `antes_da_abertura` (`desde < inicio`);
3. com suspensão aberta e o estado `ENCERRADO` por data (não declarado cancelado), o estado continua
   `ENCERRADO`, com `suspensa_desde` preenchido — é a frase da `QE-2` (FR-9674);
4. `NAO_DESIGNADO` e o período declarado cancelado ignoram a suspensão (que não pode nascer neles,
   FR-9673).

Consequências que saem sozinhas, sem regra própria: a Retificação que estende o término passado faz o
passo 1 dar `ABERTO`, e o passo 2 devolve `SUSPENSO` (FR-9621); a retomada antes do início deixa `FUTURO`,
depois dele `ABERTO` (FR-9672); `recebe_inscricoes` continua `edital_recebe_inscricoes(status) and
periodo.aberto`, e `SUSPENSO` não é aberto (FR-9620).

`Periodo` ganha `suspensa_desde: datetime | None` e `antes_da_abertura: bool`. `SUSPENSO = "suspenso"`.

**Razão**: a FR-9622 exige que **toda** leitura enxergue a suspensão. Um parâmetro opcional deixaria cada
chamador esquecido lendo "aberto" — exatamente o defeito que a L-1 existe para evitar. Obrigatório, todo
chamador falha (`TypeError`) até decidir, e a suíte acusa. O único `None` legítimo é a validação do
conteúdo antes da publicação (`editais/domain/validation.py:3306,3724,3769`), que não tem ato possível; ali
o `None` vai escrito, com o porquê.

**Alternativas**: (a) ler a tabela dentro de `periodo_de_inscricoes`: recusada, a função é pura e é usada
pelo domínio sem banco (`validation.py`, `fase_do_evento.py`, `duvidas/`). (b) Parâmetro opcional mais um
guardião por AST que exija o argumento: recusada, porque o obrigatório já é o guardião, sem varredura.

## T-004 — Como cada chamador obtém a suspensão aberta

**Decisão**: duas leituras em `inscricoes/application/suspensao.py`:

- `suspensao_aberta(edital_id) -> Suspensao | None` — uma consulta (suspensão sem retomada, pelo índice do
  Edital);
- `suspensoes_abertas(edital_ids) -> dict[id, Suspensao]` — uma consulta para uma lista, para a vitrine
  (`portal/views.py:377`), a supervisão (`interface/supervisao.py:460`), a visão geral
  (`interface/visao_geral.py:609`) e o andamento com vários Editais.

Os chamadores da régua que só recebem `conteudo` (`visao_geral.situacao_do_periodo`,
`supervisao.periodo_do_edital`, `editais/domain/fase_do_evento.py:68`, `duvidas/domain/*`) passam a
receber a suspensão de quem os chama, que tem o Edital (mapa do chamador por chamador no plano, §
*Leitores da régua*). O `Contexto` do Assistente (`duvidas/domain/estruturas.py:134`) ganha o campo
`suspensao`, preenchido em `duvidas/application/consultar.py`, como já é feito com o desfecho.

**Cache**: não há cache persistente do período nem do conteúdo. A memória por requisição
`versao_vigente_da_requisicao()` (`publicacoes/application/selectors.py:30-62`) guarda a versão, não a
suspensão; a leitura da suspensão é feita por requisição e não precisa de invalidação.

## T-005 — Os cinco lugares em que um estado novo cai no ramo errado

**Decisão**: cada um ganha um ramo explícito para `SUSPENSO`, e um teste de exaustividade percorre os
estados do período e exige resposta definida em cada mapa:

| Lugar | Hoje, com estado desconhecido | Com `SUSPENSO` |
|---|---|---|
| `interface/centro.py:560` | `NAO_INICIADA` | em curso, com a marca "suspensa" |
| `processos/application/pendencias_do_edital.py:155` | sem impedimento | impedimento `PERIODO_SUSPENSO` (FR-9661) |
| `interface/andamento.py:3565` | "não designado" | "suspensas desde dd/mm" |
| `duvidas/domain/explicacao.py:75` | "não declara período" | frase da suspensão (FR-9653) |
| `portal/ficha.py:317-321` | passa adiante | `SEM_MATERIAL` com frase própria (FR-9652) |

Os templates que comparam `periodo.estado` com texto (§ medições) ganham o ramo `"suspenso"`, e os
filtros de `visao_geral.html` e `_consulta.html` ganham a opção.

## T-006 — O comando, a trava e a serialização com o envio

**Decisão**: `comando_de_suspensao` no molde de `comando_de_comunicado` (`comunicados/application/comando.py:189-209`):

1. recusa se a chave estiver desligada (404, T-011);
2. `command_context()`; trava o **Processo** `FOR UPDATE` e relê o Edital depois da trava;
3. autoriza pela capacidade, no escopo (T-007);
4. revalida o estado (Edital `PUBLICADO`, Processo não final; período pela régua com a suspensão relida
   sob a trava);
5. reserva a idempotência.

**Serialização com o envio (FR-9670, SC-3401)**: o envio trava o Processo `FOR SHARE`
(`inscricoes/application/submissao.py:38-57`), depois o par e o Edital, e relê a versão e o período sob as
travas (`:215-218`). O `FOR UPDATE` da suspensão no mesmo Processo conflita com o `FOR SHARE`: ou o envio
termina antes (e vale), ou espera e relê a régua já com a suspensão (e é recusado). O mesmo vale para o
cancelamento da titular, que usa as mesmas três travas (`cancelamento.py:227-229`).

**Gravar, anexar e remover** travam só a Inscrição (`rascunho.py:445-466`, de propósito, pelo deadlock da
`182`). Uma gravação em curso no instante do ato pode concluir antes do commit dele, e é lida como anterior
ao ato. Nada se recebe depois do commit: a revalidação em `rascunho.py:460` lê a suspensão já gravada. Não
há envio nessa janela, porque o envio passa pela trava do Processo.

**A trava nunca recai em tabela append-only** (`comando.py:26-27`; vigia em `backend/tests/guardiao_de_travas.py`).

**Alternativas**: travar o Edital `FOR UPDATE`. Recusada: conflitaria com o `FOR SHARE` da Retificação,
mas não com o do envio antes de o envio chegar à terceira trava; a do Processo é a primeira do envio e
basta.

## T-007 — A capacidade "suspender e retomar as inscrições", só do Gestor

**Decisão**: `"inscricoes:suspender"` no dict `PAPEIS` (`interface/identidade.py:31`), só no `"gestor"`,
ao lado de `edital:encerrar` e `edital:cancelar` (`:71-90`), com o comentário de que ela não é a de
cancelar (`QE-1`). Nenhuma presidência pelo vínculo. A base explicada sai de `base_de_permissao`
(`seguranca/application/authorization.py:42`), e um teste de papel no molde de
`backend/tests/authorization/test_papel_do_comunicado.py` confere que só o Gestor a tem. Fora do escopo:
404; dentro, sem a capacidade: 403, como o comunicado (`comando.py:110-131`). As rotas novas entram no
inventário da `033` (`specs/033-navegacao-por-capacidade/inventario-das-negativas.md:246-259`) e o módulo
de view em `MODULOS_DE_VIEW` (`backend/tests/test_gramatica_das_portas.py:30`).

## T-008 — A prévia e a sua assinatura

**Decisão**: no molde de `assinatura_da_previa` (`comunicados/application/publicar.py:96-113`): resumo
canônico do Edital, do ato (suspender ou retomar), do motivo, da autoridade, do número que o ato receberá,
da suspensão aberta (id ou nada), do término vigente e da versão vigente. A publicação recalcula e compara;
divergência é 409 `previa_desatualizada`, com a frase do que mudou (FR-9679). A prévia é composta na hora
e não se guarda, marcada "PRÉVIA" (FR-9644).

## T-009 — O documento: um compositor, dois tipos no lote PDF/A

**Decisão**: `inscricoes/infrastructure/documento_da_suspensao.py`, com `render_suspensao_pdf` e
`render_retomada_pdf`, sobre `Composicao(metrica=METRICA_DO_EDITAL)` e `render_documento(..., estrito=True)`
(`publicacoes/infrastructure/pdf.py:738, 5862, 6286`), no molde de
`divulgacao/infrastructure/documento_da_validade.py:86-114`. Autoridade e unidade congeladas por
`contexto_do_ato` e `colunas_da_unidade` (`publicacoes/application/contexto_do_ato.py:51,83`). Sem links
(não há endereço no texto). O lote PDF/A do CI ganha **dois** exemplares (`suspensao`, `retomada`): de 11
para 13, medido de novo na implementação.

O texto do documento é **montado pelo GPS** a partir dos fatos (FR-9642): o motivo é o único trecho livre,
e entra num parágrafo próprio, rotulado. As palavras vedadas (FR-9643) são conferidas por teste sobre o
texto composto.

## T-010 — O aviso: duas origens novas, `SUSPENSAO` e `RETOMADA`

**Decisão**: duas origens (cabem nos 16 caracteres de `Aviso.origem`, `avisos/models.py:103`), com a
referência ao ato numa coluna nova nula, `ato_da_suspensao` (UUID por referência simples, como
`desafio_id` em `CancelamentoDaInscricao`). `natureza` e `referencia_da_publicacao` ficam vazias, como na
pendência e no passo. A migration segue o molde de `avisos/migrations/0005_origem_coincidencia.py`: remove
os quatro CHECKs que citam a origem (`avisos/models.py:143-199`), altera as `choices`, acrescenta a coluna
e recria os CHECKs com as duas origens entre as do Edital inteiro (sem Perfil, sem marco, sem etapa) e um
CHECK novo: `ato_da_suspensao` preenchido se, e só se, a origem é uma das duas.

**O lote nasce dentro do ato**, no molde de `agendamento/application/avisar.py:82-145`:

- `if not envio_habilitado(): return` (FR-9678; a tela avisa antes, pela mesma função);
- destinatários: rascunhos do Edital e, na suspensão, também as inscrições `SUBMETIDA`
  (`Inscricao.objects.filter(edital=, status=…)`), com o endereço de `identidade/application/endereco.py:28`
  `enderecos_das_inscricoes`, porque o `Inscricao.email` do rascunho pode estar vazio; dedupe por
  `identity_subject`, como `coincidencias/application/avisos.py:73-79`. Quem tem rascunho **e** inscrição
  enviada recebe um aviso só, o da inscrição enviada;
- idempotência `f"suspensao:{ato_id}"` e `f"retomada:{ato_id}"`, de modo que o reenvio do mesmo pedido não
  gera segundo lote (FR-9671);
- `bulk_create` dos destinatários.

O texto é composto pelo GPS, sem modelo editável da unidade: não é comunicação da comissão, é a notícia
de um ato. O despacho (`avisos/application/despacho.py:393`) ganha os ramos em `_html` (`:357-372`): o texto
cita o documento e a página, e **não** o motivo (FR-9648).

**Alternativas**: uma origem só, com a distinção em `natureza`. Recusada: `natureza` é a do resultado
(`PRELIMINAR`, `DEFINITIVA`, `avisos/domain/nomes.py:52`), presa por CHECK (`avisos/models.py:149-165`), e
reaproveitá-la daria dois sentidos ao mesmo campo. O custo de duas origens é uma linha a mais em cada CHECK.

## T-011 — A chave `SUSPENSAO_DAS_INSCRICOES`

**Decisão**: no molde de `COMUNICADOS_DO_EDITAL`: `true` em `backend/config/settings/base.py`, `false` em
`production.py` (`_booleano`), lida por `habilitado()` e recusada por `recusar_se_desligado()` com 404 nas
rotas da gestão (FR-9692). **Desligada, só as ações somem** (FR-9693): a régua do período, o portal, os
documentos e o histórico **não** passam pela chave. Um teste liga e desliga a chave com uma suspensão aberta
e confere que o envio continua recusado. Teste da configuração de produção em
`backend/tests/test_configuracao_producao.py`, ao lado do da `192` (`:153-155`).

## T-012 — Conjunto fechado, sorteio e encerramento

**Decisão**:

- `avaliacoes/domain/conjunto.py:42`: `EM_CURSO = {ABERTO, FUTURO, SUSPENSO}`, e `recusa_por_inscricoes_em_curso`
  (`:68-94`) ganha a redação da suspensão (FR-9659, FR-9660). Os seis chamadores (distribuição, relação do
  sorteio, aferição das inscrições, prévia, tela da distribuição, andamento) herdam a recusa.
- `sorteios/application/previa.py:506`: `SUSPENSO` não está em `(ENCERRADO, NAO_DESIGNADO)`, e devolve
  vazio, que é o certo. `:277` lê só `fim`/`cancelado`, sem mudança.
- `pendencias_do_edital._do_periodo` (`:143-159`): `SUSPENSO` é impedimento novo, `PERIODO_SUSPENSO`, com a
  frase da FR-9659 (FR-9661). `_dos_rascunhos` (`:286-294`) passa a contar também os rascunhos de Edital
  suspenso.

## T-013 — O cancelamento da titular durante a suspensão

**Decisão**: a recusa `FORA_DO_PRAZO` de `inscricoes/application/cancelamento.py:120` deixa de ler
`recebe_inscricoes` e passa a ler `admite_cancelamento(status, periodo)` — Edital `PUBLICADO` e período
`ABERTO` ou `SUSPENSO` — em `inscricoes/domain/periodo.py`, ao lado de `recebe_inscricoes`. As recusas da
FR-9202 da `190` (`ATOS_QUE_FECHAM_O_UNIVERSO`, `cancelamento.py:63, 97-104`) não mudam. A tela do
cancelamento (`portal/cancelamento.py:258`) e a área do candidato oferecem a ação pela mesma função.

## T-014 — A retomada: término vigente e Retificação citada

**Decisão**:

- **Término passado** (FR-9612): a régua com a suspensão aberta devolve `ENCERRADO` com `suspensa_desde`
  (T-003, passo 3), e a retomada recusa com `termino_publicado_passou`.
- **Retificação citada** (FR-9613): compara o Evento designado da versão vigente no instante da suspensão
  com o da versão vigente agora; se início ou término mudaram, cita a **última** Retificação publicada entre
  os dois instantes que tocou o período (número e data, pela cadeia de publicações). Sem mudança, nada é
  citado.
- **Edital cancelado durante a suspensão** (FR-9676): a recusa geral de estado do comando cobre.

## T-015 — As superfícies

**Decisão**: a frase sai de um ponto só por superfície, e o ponto comum é o `Periodo`, que já chega a
quase todas (T-004):

| Superfície | Onde | Mudança |
|---|---|---|
| Frase e marca do período | `portal/templates/portal/_periodo.html:16-38` | ramo `suspenso` e o de `encerrado` com `suspensa_desde`; o desfecho do Edital continua vencendo |
| Marca, grupo e filtro da vitrine | `portal/leitura.py:285, 308, 321` | marca "Suspensa" |
| "Faltam N dias" | `portal/views.py:561-565, 681-685`; `identificacao.html:37` | nenhuma: a condição já é `estado == "aberto"`; teste de regressão |
| Cronograma | `portal/leitura.py:37-101` | terceiro ramo: período "suspenso", Eventos posteriores "a confirmar"; o do cancelado e o do encerrado ficam (FR-9651) |
| Rascunho fechado | `_rascunho_fechado.html:8-19`; `portal/views.py:1760` | três casos (FR-9631, FR-9632) |
| Requerimento | `requerimentos/application/selectors.py:104-108` | três casos |
| Sua situação | `portal/situacao.py:270, 335-353` | frase da suspensão (FR-9655) |
| Kit | `portal/ficha.py:298-330` | `SEM_MATERIAL` com frase própria |
| "Prazo prorrogado" | `interface/kit_textos.py:63-69`; `kit_peca.py:678,1256` | **nenhuma**: compara o `endAt` original com o vigente, e a retomada não muda conteúdo. Teste de regressão (FR-9654) |
| Agenda dos Editais | `interface/agenda.py:445-532` via `fase_do_evento` | a fase do período ganha "suspenso" |
| Relatório, visão geral, supervisão, andamento | `relatorio_do_edital.py:608,679`; `visao_geral.py:440`; `supervisao.py:366`; `andamento.py:2142` | `SituacaoDoPeriodo` com o valor novo |
| Assistente | `duvidas/domain/respostas.py:124-178`; `estruturas.py:269` | `SituacaoDeCalendario` com `suspenso` e a referência ao documento |
| Edital e documentos | `portal/views.py:786-816`; `_documentos_do_edital.html` | lista nova dos documentos de suspensão e retomada; a condição de `selecao.html:557` ganha o termo |

## T-016 — A orientação do comunicado (FR-9690) muda três testes da `192`

**Decisão**: `interface/templates/interface/comunicado_rascunho.html:52` troca "O GPS não tem ato de
suspensão" pela frase que aponta a suspensão, com link para quem tem a capacidade. Três testes da `192`
afirmam a frase antiga e são revistos **junto**, na mesma tarefa:
`backend/tests/test_vocabulario_do_comunicado.py:94-95` (a frase) e `:73-77` (veda botão ou link com
"suspen" nas telas da `192` — passa a admitir exatamente o link para a suspensão),
`backend/tests/interface/test_comunicados_gestao.py:60` e `backend/tests/navegador/test_jornada_do_comunicado.py:87`.

**Ordem**: depende da tela de suspender existir. Fica no último incremento.

## T-017 — Vocabulário e acessibilidade

**Decisão**: `backend/tests/test_vocabulario_da_suspensao.py`, com lista literal das telas e superfícies
(no molde de `test_vocabulario_do_aviso.py:19-27, 53`): com Edital suspenso, nenhuma delas contém
"abertas", "encerradas" (fora da frase da `QE-2`), "Faltam", "prorrogado" ou "não pode mais ser"
(SC-3403). O documento é conferido pelo mesmo teste. Os guardiões de acessibilidade, larguras e masculino
genérico varrem por glob e alcançam as telas novas sem registro.

## T-018 — Append-only e `M`

**Decisão**: as duas tabelas entram em `TABELAS_APPEND_ONLY`; o gatilho de recusa de `UPDATE`/`DELETE` e o
gatilho `BEFORE INSERT` (T-002) vão na migration, com `proteger`/`desproteger` só em PostgreSQL, como
`comunicados/migrations/0001_comunicados.py:18-55, 268`. `M` vai de **87** a **89**; o `CLAUDE.md` ganha a
frase da contagem, no molde das anteriores.

## T-019 — Trilha

**Decisão**: `auditar(...)` (`avaliacoes/application/trilha.py:28`) com as operações
`SUSPENDER_INSCRICOES` e `RETOMAR_INSCRICOES`, e o detalhe: número, instante, alcance (rascunhos,
inscrições, avisos criados) e o motivo — que é público, no documento, e por isso pode estar na trilha
(FR-9682). A página do Edital na gestão lista o histórico pela tabela, e a trilha é link para o Histórico
filtrado, como no comunicado.

## T-020 — Concorrência e idempotência nos testes

**Decisão**: casos transacionais (as garantias moram no banco): 100 pares envio × suspensão com duas
conexões (SC-3401); 100 pares de suspensões concorrentes e de retomadas concorrentes (SC-3402); a segunda
retomada e a segunda suspensão aberta recusadas pelo banco com a aplicação contornada; a repetição pela
chave de idempotência. Rodar o diretório tocado, e não a suíte inteira, durante o trabalho (`CLAUDE.md`).

## T-021 — Novidades e documentação

**Decisão**: a nota das Novidades entra com a **liberação** em produção, e não com o código, como a da
`192`. O `README` ganha a linha da implementação; a Visão do Sistema acompanha o merge. O registro da
liberação dos Comunicados (`doc/liberacao-dos-comunicados-2026-12-16.md`) **não** é tocado (FR-9691).
