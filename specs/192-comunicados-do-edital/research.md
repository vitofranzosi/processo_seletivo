# Research: Comunicados do Edital

As decisões de produto estão na spec (`D-001` a `D-010`) e as de governança, também lá (G-1, aprovada em
16/12; G-2, pendente). Aqui
ficam as **técnicas**, em `T-NNN`. Caminhos relativos a `backend/processo_seletivo/`, salvo os que
começam por `backend/`, `specs/` ou `doc/`. As linhas citadas são as da `main` em `c10ce4bb`.

## Medições de 16/12/2026

| O quê | Valor | Onde |
|---|---|---|
| Tabelas append-only (`M`) | **86** | `len(TABELAS_APPEND_ONLY)`, `seguranca/papeis.py:35` |
| Tipos no lote PDF/A | **10** | `backend/tests/pdfa/exemplares.py:201-212`; `test_exemplares.py:41`; `test_conformidade_pdfa.py:66-69` |
| Teto de identificadores na `main` | FR 9230, SC 3166, UX 1153 | `specs/190-…/spec.md` |
| Teto no PR #610 (`191`) | FR 9348, SC 3176, UX 1163 | `origin/feat/191-ajustes-na-area-do-candidato` |
| Próxima pasta | `192` | `specs/` e PR #610 |

**Medir de novo na implementação.** Se o achado do PDF/A da `185` e da `187` entrar antes, o lote vai a
12 e esta feature o leva a 13.

## T-001 — App próprio `comunicados`

**Decisão**: um app novo, em `INSTALLED_APPS`, com `domain/`, `application/` e `infrastructure/`.

**Razão**: o guardião de leitores (T-014) fica de uma regra só: "quem importa
`processo_seletivo.comunicados`". Dentro de `divulgacao`, a casa dos atos com efeito, o guardião
precisaria separar módulo a módulo, e o próximo ato de execução escrito ali poderia ler o comunicado sem
que nada acusasse.

**Alternativas**: em `divulgacao`, ao lado da prorrogação. Recusada por isso. O custo do app novo é a
contagem de migrations por app, que tem guardião próprio (a da `022`), e uma linha em `INSTALLED_APPS`.

## T-002 — Duas tabelas, e o sem efeito no próprio ato

**Decisão**:

- `RascunhoDeComunicado`: mutável. Tem `revisao` para a gravação concorrente e `situacao` (`RASCUNHO`,
  `DESCARTADO`).
- `Comunicado`: append-only. O sem efeito são três colunas do ato que o produz:
  - `torna_sem_efeito` (FK nula para outro `Comunicado`, **única**);
  - `motivo_do_sem_efeito`;
  - `so_sem_efeito` (booleano: o ato de texto gerado).

**Constraints**:

- `uq_comunicado_numero` (edital, numero);
- `uq_comunicado_torna_sem_efeito`, parcial, onde a FK não é nula;
- `ck_comunicado_motivo`: o motivo existe se, e só se, há alvo;
- `ck_comunicado_so_sem_efeito`: `so_sem_efeito` implica alvo;
- `ck_comunicado_numero`: número ≥ 1.

**O mesmo Edital vai no banco**: `UNIQUE (edital_id, id)` e
`FOREIGN KEY (edital_id, torna_sem_efeito_id) REFERENCES comunicados_comunicado (edital_id, id)`, por
`RunSQL` na migration. Assim o alvo de outro Edital é impossível sem depender do serviço.

**"Não tornar sem efeito o que só tornou sem efeito"** é regra entre linhas e fica no serviço, sob a
trava, com teste. Um gatilho só para ela seria desproporcional.

**Alternativas**: uma tabela própria de "ato de sem efeito". Recusada: o ato precisaria de documento,
número e autoridade, exatamente as colunas do `Comunicado`, e duplicaria o molde.

## T-003 — Autorização: duas capacidades, e a presidência pelo vínculo

**Decisão**:

- `comunicado:elaborar` no papel Elaborador, e `comunicado:publicar` no papel Publicador, em `PAPEIS`
  (`interface/identidade.py:31`). As descrições do papel mudam em `DESCRICOES`.
- A presidência da comissão do Processo tem as duas pelo vínculo: `membro_ativo(ator, processo)` com
  função `PRESIDENTE` (`comissoes/domain/autorizacao.py:94-96`), num predicado próprio do comunicado.
- A grafia é conferida por `backend/tests/authorization/test_papel_do_comunicado.py`.

**Não usar `pode_gerir_comissao` nem `base_do_aviso`** (`avisos/application/comando.py:60-67`). Os dois
aceitam também `comissao:gerir`, que é do Gestor (`comissoes/domain/autorizacao.py:92-93`). Copiá-los
daria ao Gestor as duas capacidades, contra a FR-9411 e a D-006. Do aviso se aproveita só a ideia de a
presidência entrar pelo vínculo, e não o predicado.

**Razão**: é a D-006 da spec. A T030 cobre o Gestor sem acesso, na tela e no servidor.

**Consequência**: as frases de `DESCRICOES` do Elaborador e do Publicador citam os comunicados, e o
guardião que exige as mesmas chaves nos dois mapas continua verde.

## T-004 — O guardião de estado do comunicado, e onde mora a G-1

**Decisão**: `comunicados/domain/estado.py`, `aceita_comunicado(processo, edital)`:

- Edital `PUBLICADO` ou `ENCERRADO`, **e** Processo `ATIVO` → aceita;
- Processo `ENCERRADO` (o que implica Edital em estado final), Edital `ENCERRADO` → **aceita** (G-1,
  aprovada pelo usuário em 16/12/2026), com `processo_encerrado` no ato e na trilha;
- Edital ou Processo `CANCELADO` → recusa `comunicado_em_edital_cancelado`;
- Edital ainda não publicado → recusa `comunicado_indisponivel`.

**`ensure_processo_accepts_changes` não muda**, e nenhum outro ato o deixa de chamar. A G-1 vira código
no guardião, e não configuração: um teste prova que o comunicado passa com o Processo encerrado, e outro,
que a Retificação, a prorrogação e o aviso continuam recusados. A trilha grava `processo_encerrado: true`
quando for o caso (FR-9432).

**O que a investigação encontrou** (para a G-1):

- `ensure_processo_accepts_changes` (`processos/domain/finalizacao.py:116`) olha só o Processo. É
  chamado em cerca de vinte comandos e não tem parametrização.
- `close_process` exige todos os Editais em estado final (`processos/domain/finalizacao.py:33-54`).
- A FR-1244 da `066` aplica a recusa ao aviso, embora ele não tenha efeito
  (`avisos/application/comando.py:98-105`).
- Já há gravação com o Processo encerrado: `eliminar_evidencias_de_cpf_coincidente` age justamente
  sobre Processos em estado final (`coincidencias/management/commands/…:35-72`).
- [I] Não verificado nesta sessão, só registrado: `formalizacao/application/designar.py:61-64,181-195`
  trava o Processo sem conferir o estado final e aceita Edital `ENCERRADO`. Se isso permite designar com
  o Processo encerrado, é achado da `117`, e não escopo desta feature.

## T-005 — O invólucro `comando_de_comunicado`

**Decisão**: `comunicados/application/comando.py`, no molde de `comando_de_comissao`
(`comissoes/application/__init__.py:76-92`):

1. `command_context()`: transação e instante;
2. `select_for_update` do Processo do Edital, filtrado por `institution_scope` (404 se não achar);
3. a autorização da capacidade pedida, ou a presidência (404 fora do escopo; 403 dentro, conforme o
   inventário da `033`);
4. `aceita_comunicado` (T-004);
5. a chave de disponibilidade (T-011);
6. `reserve` da idempotência.

**Razão**: a trava do Processo serializa a numeração, o sem efeito, o encerramento e o cancelamento.
Travar o Edital não bastaria, porque encerrar e cancelar travam o Processo. A trava nunca recai sobre a
tabela append-only (o vigia `guardiao_de_travas.py` o recusaria).

## T-006 — A prévia e a sua assinatura

**Decisão**: a assinatura da prévia é o `canonical_sha256` de:

- rascunho e revisão (no "Só tornar sem efeito", que não tem rascunho, o alvo ocupa esse lugar);
- título e texto;
- autoridade;
- alvo e motivo do sem efeito;
- `so_sem_efeito`;
- o **número que receberia**;
- a **data civil** de hoje.

A confirmação recompõe e compara, e qualquer diferença é `previa_desatualizada`.

**Razão**: o molde é `assinatura_da_previa` da `017` (`divulgacao/application/publicar.py:70`). Ele deixa
o **instante** fora, porque o instante só existe no POST, e esta assinatura também o deixa fora. A
**data** entra porque aparece no documento: a prévia de ontem confirmada hoje mostraria uma data que não
sai. O número entra porque a outra publicação no meio o muda (FR-9452). Diferente da `017`, a autoridade
entra: aqui ela é parte do documento que a pessoa conferiu.

**A prévia em PDF** é o mesmo compositor, com `marca="PRÉVIA"`. A linha de integridade é trocada por
"Prévia — sem valor de publicação". A rota é da gestão, com `Cache-Control: no-store`, e nunca pública.

## T-007 — O texto: uma função de domínio para o PDF e para a página

**Decisão**: `comunicados/domain/texto.py`:

- `blocos(texto)`: uma tupla de `Paragrafo(texto)` e `Item(texto)`. Separa parágrafos por linha em
  branco e itens por linha que começa com `•` ou `-` seguido de espaço; tira espaços nas pontas.
- `enderecos(texto)`: os endereços web e de e-mail, com os **mesmos padrões** do compositor
  (`pdf.py:5911-5912`), importados dele e não copiados, para que PDF e página reconheçam o mesmo.
- `problemas(titulo, texto, motivo)`: limites (FR-9418, FR-9440), vazio, caractere sem grafia (T-008) e
  CPF (T-009), com campo e linha.

**O PDF**: um `escrever` por parágrafo (`justificar=True`, `ANTES_DE_PARAGRAFO`) e `_item(..., "•", …)`
por item (`pdf.py:2874`). É o laço do Edital (`pdf.py:5245-5255`), e o compositor não muda.

**A página**: um filtro de template que percorre os blocos e escreve `<p>`, `<ul><li>` e `<a>`, com
autoescape. É o único lugar com HTML: o texto do usuário nunca é marcado como seguro.

## T-008 — Caractere sem grafia recusa

**Decisão**: `grafia.sem_grafia` (`publicacoes/domain/grafia.py:99`) sobre título, texto e motivo, ao
guardar (aviso), na prévia (aviso) e na publicação (recusa `caractere_sem_grafia`, com o caractere e a
linha). O documento é composto com `estrito=True`, como o Edital, para que a recusa seja a segunda
guarda, e não `?`.

## T-009 — CPF válido

**Decisão**: `cpfs(texto)` em `comunicados/domain/texto.py`.

- O padrão é `(?<![\d.\-/])\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?![\d/]|[.\-]\d)`, a forma do de
  `duvidas/domain/mascara.py:22`, com fronteiras mais estritas, para não pegar pedaço de CNPJ nem de
  sequência maior.
- Cada candidato passa por `cpf_valido` (`inscricoes/domain/pessoais.py:33`), que confere os dígitos
  verificadores e rejeita os onze repetidos.
- O aviso mostra a ocorrência mascarada por `mascarar_cpf` (`pessoais.py:13`), nunca inteira.

**Razão**: domínio puro e já testado. O assistente só confere padrão (é anonimização de pergunta, e não
recusa), e por isso não serve como está.

**Prova** (SC-3205): 1.000 CPFs gerados com dígito certo, 1.000 com dígito errado, CNPJs, telefones com
pontuação e datas, num teste parametrizado e determinístico (semente fixa).

## T-010 — Links: `render_documento(com_links=True)`

**Decisão**: um parâmetro opt-in. Com ele, o ramo sem navegação de `_arquivo_do_edital`
(`pdf.py:6058-6074`) chama `_anotacoes` com navegação vazia e os endereços da composição, acrescenta
`/Annots` às páginas e emite os objetos de link com `/F 4`. O laço que hoje vive no ramo com navegação
(`pdf.py:6089-6107, 6163-6175`) vira função comum dos dois ramos.

**Medido**: 25 a 35 linhas no compositor. Nenhuma mudança de bytes para quem não pede.

**Limite**: endereço maior que a linha se parte e fica sem link (`pdf.py:755-763`), de propósito: o
link do primeiro pedaço levaria a outro lugar. A prévia o lista (FR-9422).

**Prova**: o exemplar do lote PDF/A tem `/Subtype /Link` cobrado em `EXERCITA`, e um teste de unidade
confere o `/URI` e o `mailto:`.

## T-011 — A chave `COMUNICADOS_DO_EDITAL`

**Decisão**:

- `base.py`: `os.getenv("COMUNICADOS_DO_EDITAL", "true")`;
- `production.py`: `_booleano("COMUNICADOS_DO_EDITAL", "false")`.

Desligada, o cartão não mostra ação nem a linha dos rascunhos, as rotas da gestão dos comunicados
respondem 404 (com linha no inventário) e o comando recusa. A página pública continua lendo os
publicados.

**Razão**: D-008 da spec. É o precedente de `AVISOS_AOS_CANDIDATOS` (`base.py:327`), com o padrão
invertido em produção. `test_configuracao_producao.py` ganha o caso do padrão desligado.

## T-012 — Concorrência e idempotência

**Decisão**:

- **Número**: `max(numero)+1` do Edital, sob a trava do Processo, mais a constraint. Um `IntegrityError`
  vira 409, e não 500.
- **Sem efeito concorrente**: a mesma trava, mais a unicidade parcial.
- **Rascunho**: `UPDATE … WHERE id = %s AND revisao = %s`, que incrementa a revisão. Zero linhas é recusa
  `rascunho_alterado`, com o autor e o instante da gravação que ganhou. O texto enviado volta ao
  formulário.
- **Idempotência**: `reserve` com a chave do formulário e o payload (rascunho, revisão, assinatura). A
  repetição devolve o comunicado gravado.

**Prova**: SC-3203, 100 pares em casos transacionais (`transaction=True`), no molde de
`test_prorrogacoes_concorrentes.py`.

## T-013 — Trilha e Histórico

**Decisão**:

- **Operações**: `COMUNICADO_RASCUNHO_CRIAR`, `COMUNICADO_RASCUNHO_DESCARTAR`, `COMUNICADO_PUBLICAR`.
  O sem efeito é a publicação, com o alvo no contexto. Gravar o rascunho não vai à trilha: não é
  operação sensível, e cada tecla de "guardar" encheria o Histórico.
- **O que vai ao evento**: número, resumos, autoridade, alvo, motivo do sem efeito (que é público, no
  documento) e `processo_encerrado`. **Nunca o texto** (FR-9464).
- **Onde aparece**:
  - os rótulos no Histórico do Edital (`interface/views.py:5897`, ao lado dos da validade) e no
    relatório da trilha (`interface/relatorio_trilha.py:51`);
  - os agregados na união de `auditoria/selectors.py:308`, para que o orçamento do relatório continue
    constante, como a `187` fez.

## T-014 — O guardião de leitores

**Decisão**: `backend/tests/test_dependencia_do_comunicado.py`, no molde de
`test_dependencia_da_convocacao.py`. Usa a mesma `importados()` por AST, que pega o import tardio.

**Regra**: todo módulo de `processo_seletivo/` que importe `processo_seletivo.comunicados` tem de estar
na lista permitida, e nenhum outro.

**A lista permitida**:

- o próprio app;
- `interface/comunicados.py`, `interface/views.py` e `interface/urls.py`;
- `interface/relatorio_do_edital.py`, `relatorio_pdf.py` e `relatorio_trilha.py`;
- `portal/views.py`;
- `auditoria/selectors.py`;
- `config/`.

**Prova de alcance**: o teste confere que a lista não é vazia e que cada entrada existe. Uma entrada
renomeada não pode fazer a regra aprovar em silêncio.

**Razão**: é a FR-9402. A regra de efeito nulo deixa de depender de ninguém escrever a leitura errada.

## T-015 — Reaproveitamento, modelo e importação

**Decisão**: nada a excluir no código, porque a garantia é estrutural. `copiar_versao`
(`editais/application/reaproveitamento.py:284`), `aplicar_modelo` (`modelos.py:481,535`) e a importação
leem só o conteúdo da versão, e o comunicado não está nele.

**O que se acrescenta são testes, que a `187` não teve**: a partir de um Edital com comunicado e
rascunho, os três caminhos produzem Edital com zero de cada.

**Importação**: o esquema já recusa chave desconhecida (`additionalProperties: false`,
`editais/importacao/recursos/esquema.json:7`). O teste confere que um arquivo com `comunicados` é
recusado, e é essa recusa que a FR-9473 pede.

## T-016 — Assistente

**Decisão**: também estrutural. `duvidas/application/consultar.py` lê só a versão consolidada e as
Publicações (`consultar.py:1-48`). O guardião de leitores (T-014) já recusa `duvidas` importando o
comunicado, e um caso a mais em `tests/unit/duvidas/test_importacoes.py` deixa isso explícito.

## T-017 — PDF/A: o tipo novo no lote

**Decisão**:

- `Exemplar("comunicado", pdfa.NIVEL_U, comunicado)` em `backend/tests/pdfa/exemplares.py`, com um
  cenário de texto que tenha parágrafo, item, URL e e-mail;
- `EXERCITA["comunicado"] = {b"/Subtype /Link": 1}`;
- as contagens de `test_exemplares.py` e `test_sao_os_dez_tipos_da_fr_8150`. O nome do teste muda com o
  número, como a `190` fez;
- a emenda textual à FR-8150 na spec da `178`, no precedente da emenda da `190`;
- as menções em `AGENTS.md` e o comentário do job `pdfa` no workflow.

A contagem é **medida no rebase** (ver a coordenação no plano).

## T-018 — Append-only e `M`

**Decisão**:

- `comunicados_comunicado` em `TABELAS_APPEND_ONLY`, com o gatilho da migration no molde da `187`;
- as contagens em `backend/tests/migrations/test_migrations.py`;
- a frase do `M` em `AGENTS.md`, que hoje termina em "são **86** com o cancelamento da inscrição da
  `190`": passa a "eram 86 …, são **87** com os comunicados da `192`".

`comunicados_rascunhodecomunicado` **não** entra. Não é dado normativo, e muda.

## T-019 — O seletor público único (o encaixe da G-2)

**Decisão**: `comunicados/application/leitura.py`, `publicos_do_edital(edital, agora)`, é a única
leitura pública. Ele é usado:

- pela lista da página da seleção;
- pela página do comunicado;
- pela rota do PDF.

Numa consulta só, com `defer` do documento e do conteúdo, ele devolve número, título, data, autoridade e
a situação derivada (o ato que o tornou sem efeito, por junção à esquerda pela FK reversa).

**Razão**: se a G-2 aprovar a restrição, o ato novo entra aqui, num lugar só, e as três superfícies
seguem. Sem isso, a restrição teria de ser lembrada em três views.

## T-020 — Telas: o design system migrado

**Decisão**: as telas usam os componentes já em uso nas telas recentes (`187`):

- `interface/base.html` e a trilha `nav.caminho-da-secao` com `_produto_na_trilha` e
  `_ate_o_edital_na_trilha`;
- `h1` e `p.sub`;
- `.cartao`, `.vazio`, `.campo` e `.campo.largo`, `.ajuda`, `.nota`, `.aviso`;
- `.consequencias.irreversivel` e `.marca-irreversivel`;
- `.botao`, `.botao.secundario`, `.botao.pequeno` e `.barra-de-acoes`;
- `p.sucesso` com `role=status`, e `p.erro` com `role=alert`;
- o include `_escolha_da_autoridade.html`.

A folha própria fica em `interface/static/interface/telas/comunicados.css`, pelo bloco
`estilo_da_pagina`. Nada inline (CSP). Toda classe nova tem regra na folha, cobrada pelo guardião.

**O contador** é melhoria progressiva, em `comunicados.js`. Sem ele, o limite está escrito junto do campo
e o servidor recusa. A orientação recolhível é `<details>`, sem script.

**O portal**: regras novas em `portal/static/portal/portal.css`, para a página do comunicado e a marca
de sem efeito na lista.

## T-021 — Vocabulário

**Decisão**: `backend/tests/test_vocabulario_do_comunicado.py`.

- **Lista literal de templates** (a varredura tem lista literal, e tela nova escapa em silêncio sem ela).
- **Proíbe**, em texto visível de comunicado: "vigente", "em vigor", "revogad", "retificad", "cancelad",
  "assinado digitalmente", "assinatura eletrônica" e qualquer botão ou link com "suspen".
- **Exige** a frase do caráter informativo no documento e na página.

## T-022 — Relatório do Edital

**Decisão**: `_documentos_dos_comunicados`, ao lado de `_documentos_da_validade`
(`interface/relatorio_do_edital.py:1494-1506`). Cria um `Documento(..., do_comunicado=True, sem_efeito=…)`
por comunicado e junta em `:1074-1076`. O PDF do relatório lê a mesma lista. O consolidado não muda
(D-009).

## T-023 — Centro do Edital

**Decisão**: `_documentos_publicados` (`interface/views.py:4267-4290`) continua com Edital e
Retificações. O cartão ganha um bloco com:

- os três mais recentes;
- o total;
- os rascunhos (contagem), só para quem pode vê-los;
- a ação "Novo comunicado".

São duas consultas (os três mais o total numa janela, e a contagem dos rascunhos), cobertas por um teste
de orçamento de consultas.

## T-024 — Novidades e documentação

**Decisão**:

- uma nota em `novidades/novidades.toml`, segundo `doc/curadoria-das-novidades.md`: título que promete o
  ganho, duas frases em "você" e um exemplo ("Na prática: a aula inaugural …"), sem palavra do sistema;
- a linha da `192` no `README.md` (já entra com a spec);
- a seção do `AGENTS.md` sobre a chave `COMUNICADOS_DO_EDITAL`, desligada em produção, e o porquê.
