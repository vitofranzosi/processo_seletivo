# Research — 188 Biblioteca institucional de Modelos de Edital

As decisões de produto estão na spec (D-001 a D-012). Aqui estão as questões técnicas, em `T-NNN`,
como nas features anteriores. Todas foram resolvidas pela leitura do código e pela
[prova de conceito](../../doc/poc-biblioteca-de-modelos-de-edital-2026-12-15.md).

## T-001 — O núcleo comum com o reaproveitamento

**Decisão**: extrair de `reaproveitar_edital` (`editais/application/reaproveitamento.py:281`) a
parte que vem depois da leitura da versão, numa função `copiar_versao(...)`:

- teto e Requerimento, pelas regras dos comandos deles;
- mapa de identidades;
- anexos como artefato próprio;
- remapeamento, conversão e *payload*;
- `replace_draft`;
- regra de CPF coincidente.

Os dois comandos mantêm o que é deles: trava, origem, reserva da chave, precondições, descarte de
anexos na substituição e evento de trilha.

**Razão**: a prova mostrou que as únicas diferenças são a versão e a elegibilidade. Copiar o
corpo seria a "segunda porta" que o repositório evita.

**Alternativa descartada**: passar `versao=` como parâmetro de `reaproveitar_edital`. O comando
continuaria com o evento, a operação e a elegibilidade do `023`, e a prova mostrou que é
justamente isso que precisa ser outro (D-005).

**Garantia**: os 39 casos de `tests/integration/editais/test_reaproveitamento.py`, mais os de
autorização e os dos incrementos (A-10, `115`, `116`, `146`, `182`, `185`), sem alteração de
asserção (SC-3128).

## T-002 — Onde o modelo mora e como não se exclui

**Decisão**: `editais/models/modelos.py`, na migration `editais/0037`. O molde é o do
`ModeloDeAviso`:

- `delete()` levanta erro;
- um gatilho `BEFORE DELETE` recusa a exclusão;
- a tabela fica fora de `TABELAS_APPEND_ONLY`, porque a role de runtime precisa de `UPDATE`.

A unicidade do nome é por `Lower("nome")`. A revisão (`revision`) existe para a edição concorrente
(FR-9011).

**Consequência medida**: o guardião `tests/migrations/test_migrations.py` conta as migrations de
`editais`, e ela sobe de 36 para 37. A limpeza dos casos transacionais desliga os gatilhos
(`session_replication_role = replica`), como faz com os avisos.

## T-003 — Elegibilidade lida a cada uso

**Decisão**: um modelo é **oferecido** quando estão `DISPONIVEL` **e**
`versao.edital.status ∈ {PUBLICADO, ENCERRADO}`, a constante `ORIGENS_ELEGIVEIS` do `023`. Uma
consulta só, com `select_related("versao__edital")`. Fora disso:

- para o elaborador, 404;
- para o curador, a seção "Fora da biblioteca", com o motivo.

## T-004 — Características, itens a revisar e síntese: funções puras

**Decisão**: `editais/domain/modelos.py`, sobre o conteúdo **elevado** (`elevar`), como o resumo
do `023` (`com_resumo_da_origem`). As regras:

| Característica | Regra |
|---|---|
| Sorteio | algum marco com `orderProduction == "POR_SORTEIO"`, ou `drawMethod` declarado sem `orderProduction` (o acervo anterior à `030`) |
| Classificação por pontuação | algum marco com `orderProduction == "POR_PONTUACAO"` |
| Ações afirmativas | algum Perfil com linha de quadro de Modalidade reservada (`modalityId` não nulo) |
| Barema | alguma Etapa com `criteria` |
| N Etapas | `len(stages)` |
| Cadastro de reserva | algum Perfil com `reserveType` diferente de `"NONE"` |
| Recurso previsto | algum marco com `appealWindow.admits` |
| Documentos na convocação | algum documento com `moment == "AT_CALL"` |
| Requerimento de Matrícula | `matriculationRequest.moment` declarado |

Os itens a revisar seguem a FR-9032. A síntese lista as Etapas pela ordem, com nome, forma e número
de critérios, e no fim a forma da classificação.

## T-005 — A busca

**Decisão**: o filtro corre em Python, sobre a lista dos oferecidos, comparando o termo sem
acentos e sem distinguir maiúsculas (`unicodedata.normalize("NFKD")`) com o nome, a finalidade e o
nome das características.

**Razão**: são dezenas de linhas, e as características não estão no banco. A extensão `unaccent`
não está instalada (`auditoria-assistente-de-duvidas-do-edital-2026-10-12.md`, §"Não existe").

## T-006 — A conferência de aplicabilidade

**Decisão**: a técnica da `183` (`conferir_importacao`, `editais/application/importacao.py:241`):

- `aplicar_modelo` inteiro dentro de `transaction.atomic()`;
- desfeito por exceção própria;
- com uma chave de idempotência única, que é desfeita junto.

Devolve "aplicável" ou a mensagem do `DomainError`. Erros de permissão, escopo, estado e rascunho
sobem como hoje, porque não são do modelo.

**O custo, aceito e registrado** (revisão de código do #605). A conferência roda a cada abertura do
detalhe vindo da composição, e copia os bytes dos anexos da base dentro da transação desfeita, com o
Edital de destino travado. Com dezenas de modelos e anexos de poucos MB, ela fica na faixa medida pela
`183`. Se uma base com muitos anexos grandes tornar o detalhe lento, o próximo passo é conferir sem
copiar os anexos — a recusa que importa é a do `replace_draft`, e não a da cópia de bytes. A contagem
de aplicações do curador lê a trilha por `detalhe__modelo`, sem índice; com a trilha grande, ela
passa a consulta indexada por operação e agregado.

## T-007 — O banner de origem

**Decisão**: `_origem_reaproveitada` (`interface/views.py:5643`) passa a ler o evento **mais
recente** entre `REAPROVEITAR_EDITAL` e `APLICAR_MODELO_DE_EDITAL`. Quando é de modelo, devolve
também:

- o nome do modelo, do `detalhe`;
- a Unidade da base;
- os itens a revisar, do `detalhe`.

Não devolve link de gestão para o Edital-base (FR-9034). O texto do banner do `023` continua
intacto no caso dele.

**Razão**: a substituição é permitida nos dois sentidos, e o evento mais recente é o que
descreve o rascunho de agora.

## T-008 — O caminho de cada categoria de revisão

| Categoria | Etapa da composição |
|---|---|
| vagas, fundamentos | `perfis` |
| datas | `cronograma` |
| textos | `conteudo` |
| anexos | `anexos` |
| contatos | `inscricao` (a regra de CPF coincidente) |

Antes de escrever os links, conferir as chaves de `CHAVES_ETAPA`.

## T-009 — Permissão e navegação

**Decisão**:
- `modelo:curar` entra em `PAPEIS_INSTITUCIONAIS[ADMINISTRADOR_INSTITUCIONAL]`
  (`seguranca/acessos.py`).
- O item "Modelos de Edital" entra em `SECOES`, grupo Trabalho, com o predicado
  `edital:elaborar` ou `modelo:curar`, e o ícone `i-documento`.
- O curador o vê no escopo institucional, e o elaborador na Unidade.

**Atenção ao nome**: `pode_gerir_modelos` já existe e é dos modelos de **aviso**. O predicado
novo se chama `pode_ver_modelos_de_edital`.

## T-010 — As telas

**Decisão**: módulo `interface/modelos_de_edital.py`, fora de `views.py`. O inventário das
negativas da `033` varre só `views.py`, mas as negativas seguem a mesma regra: inexistente,
indisponível e fora de alcance respondem igual.

As rotas sob `/gestao/modelos-de-edital/` estão no [contrato](contracts/telas.md).

**A curadoria não exige a entrada institucional por si.** A permissão só existe no papel
institucional, que só vem por vínculo institucional. Ainda assim a aplicação confere a permissão em
todo comando, e a tela é a segunda barreira.

## T-011 — Os eventos de trilha

| Operação | Agregado | `reason` | `detalhe` |
|---|---|---|---|
| `DISPONIBILIZAR_MODELO_DE_EDITAL` | o modelo | o nome | `{versao, edital, depois}` |
| `ALTERAR_MODELO_DE_EDITAL` | o modelo | o nome | `{antes, depois}` dos campos mudados |
| `ATUALIZAR_VERSAO_DO_MODELO` | o modelo | o nome | `{antes: versao, depois: versao}` |
| `DESCONTINUAR_MODELO_DE_EDITAL` / `REATIVAR_MODELO_DE_EDITAL` | o modelo | o nome | `{antes, depois}` da situação |
| `APLICAR_MODELO_DE_EDITAL` | o Edital de destino | o id da versão (como o `023`) | `{modelo, nome, versao, edital_base, unidade_base, revisar}` |

Os rótulos legíveis entram no dicionário da trilha (`interface/views.py`, perto de
`"REAPROVEITAR_EDITAL"`). As aplicações de um modelo se contam por `detalhe__modelo` (FR-9049).

## T-012 — A conta do que vem

**Decisão**: reusar a contagem de `com_resumo_da_origem`. Ela é extraída para
`resumo_do_conteudo(conteudo)` no domínio e chamada pelos dois. Assim o cartão promete o que a
aplicação entrega, pela mesma regra do `023`.
