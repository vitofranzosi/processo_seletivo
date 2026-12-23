# Research: Grupos de prioridade

*21/12/2026. As questões técnicas do plano, numeradas `T-NNN`. As decisões de domínio são as
`Q-GP-1` a `Q-GP-5` da spec, respondidas pelo usuário; a única decisão de spec é a `D-001` (um Perfil
por grupo, descartado). Os caminhos são relativos a `backend/processo_seletivo/`, salvo indicação, e
as linhas são as de `6fb22d3f`.*

## T-001 — Onde a prioridade age: na ordem, e não no corte

**Decisão.** "Grupo antes da nota" é uma **partição externa da ordem do marco**, aplicada antes da
partição por pontuação em `classificacao/domain/desempate.py` (`ordenar_com_trajetoria`, l.157-202),
só quando o marco tem prioridade por grupo. A posição gravada em `PosicaoNaOrdem` já sai com o grupo
à frente da nota.

**Razão.** Todo consumidor lê `PosicaoNaOrdem.posicao`:

- o corte (`classificacao/domain/faixa.py:124`, `calcular`) recebe só pares (inscrição, posição) e
  conta pessoas sobre as posições — "completar com o Grupo 2" sai de graça, na mesma emissão
  (`Q-GP-2`, FR-10812);
- a convocação para a vaga (`ocupacao/application/selectors.py:481`, `progrediram_em_ordem`, e a fila
  de `convocacao/domain/fila.py`) lê a ordem do ato vigente — "esgota o Grupo 1 antes de chamar o 2"
  sai de graça (`Q-GP-3`, FR-10819);
- cada lista de Modalidade tem a sua ordem (`classificacao/application/calculo.py:90-93`), e a
  sequência de convocação da `184` escolhe a lista antes da fila — "a reserva primeiro" sai de graça
  (`Q-GP-4`, FR-10820);
- a prévia da `094` (`classificacao/application/previa.py:254`, `:324`) usa a mesma
  `ordenar_com_trajetoria`.

O empate na fronteira (FR-10813) também: com o grupo particionando primeiro, dois candidatos de
grupos diferentes nunca têm a mesma posição, e o empate do padrão 1,1,3 só acontece dentro de um
grupo.

**Alternativas descartadas.**

- *Só no corte* (reordenar em `faixa.calcular`): o corte convocaria certo, mas a ocupação, a fila e o
  resultado publicado continuariam pela nota — o Grupo 3 com 95 passaria à frente do Grupo 1 com 62
  na bolsa, contra a `Q-GP-3`.
- *Um critério de desempate "grupo"*: o desempate só separa quem empata na nota; o grupo precisa vir
  antes dela.
- *O grupo como recorte* (a forma da decisão de 12/09/2026): recusado pela `Q-GP-1`.

## T-002 — O grupo efetivo e a obsolescência

**Decisão.** O grupo de uma inscrição para a ordem é o **grupo efetivo**: o grupo comprovado do
Resultado vigente da Etapa da comprovação, se houver (T-006); senão, o declarado. A ordem guarda no
`universo` do ato (`calculo.py:432`, `_resumo_do_universo`) a chave nova `participantGroups`
(inscrição → grupo efetivo), e `comparar` (`classificacao/domain/universo.py:58`) a compara. Um ato
cujo universo não tem a chave é o de um Edital sem grupos, e compara igual.

**Razão.** O rebaixamento pode acontecer numa Etapa que não está entre as do marco — no 114/2026 a
comprovação é na Análise documental, e o marco dos títulos lê só a Prova de Títulos. Sem a chave, o
`stageResults` não veria a mudança, e a ordem continuaria vigente com o grupo antigo. Com ela, a ordem
fica obsoleta, o corte que a lê também (`classificacao/application/corte.py:261`, `ordem_sucedida`), e
a prontidão já acusa `CORTE_OBSOLETO` (`resultados/application/prontidao.py:258`) — FR-10826 sem causa
nova de obsolescência no corte.

**A posição grava o grupo.** `PosicaoNaOrdem` ganha `grupo_id` (nulo em Edital sem grupos): a
publicação e a convocação leem o grupo da posição, e não da inscrição, porque a posição é o ato. A
assinatura da proposta (`classificacao/application/emissao.py:192`) passa a incluir o grupo, e a
reprodução (`classificacao/application/reproducao.py:124`) o reaplica.

## T-003 — A forma no conteúdo publicado: degrau 31

**Decisão.** `SCHEMA_VERSION` sobe de 30 para 31 (`shared/canonical.py:208`). Três chaves novas, cada
uma com a ausência que é verdade sobre todo o acervo publicado:

| Onde | Chave | Ausência | Forma |
|---|---|---|---|
| raiz (`DEGRAUS_DA_RAIZ[31]`) | `priorityGroups` | `[]` | lista ordenada de `{id, position, name, definition}` |
| marco (`DEGRAUS_DE_MARCO[31]`) | `groupPriority` | `false` | booleano |
| Etapa (`DEGRAUS[31]`) | `provesPriorityGroup` | `false` | booleano |

`[]` e não `null` na raiz, pela convenção de `attachments`. O guardião de que o degrau só acrescenta é
`tests/unit/publicacoes/test_elevacao_ate.py`; o teste do degrau é
`tests/contract/test_elevacao_degrau_31.py`, como do 8 ao 30.

**Serialização.** `publicacoes/application/publish_edital.py`, `edital_snapshot` (l.183): a raiz perto
de `validity` (l.~404-416), o marco ao lado de `cutRule` (l.266), a Etapa ao lado de `modalityCodes`
(l.103). O caminho inteiro segue o da `184` (commit `0b78c8bb`): modelo, serializer da API,
publicação, elevação, `Campo` da validação, mutabilidade, Retificação, revisão, formulário, cobertura
do assistente (`duvidas/domain/cobertura.py`), o Edital máximo de `tests/fixtures/snapshot.py` e
`tests/unit/editais/test_forma_do_snapshot.py`.

## T-004 — Onde os grupos moram no rascunho

**Decisão.** Tabela `editais_grupodeprioridade` (`GrupoDePrioridade`: Edital, posição, nome,
definição), com unicidade de (Edital, posição) e de (Edital, nome normalizado). Duas colunas
booleanas: `MarcoClassificatorio.prioridade_por_grupo` e `EtapaAvaliacao.comprova_o_grupo`. Uma
migration, `editais/0039`.

A lista de grupos se grava por **comando de raiz próprio** (`editais/application/grupos.py`,
`atualizar_grupos`), chamado no ramo da etapa da composição antes do `replace_draft`, como o
`validade_command.atualizar_validade` da `187` (`interface/views.py:3036-3046`). Os dois booleanos
viajam no `replace_draft` com o marco e a Etapa, como o `cutRule` e o alcance.

**Razão.** Os grupos são do Edital, e não de Perfil (spec, Assumptions): não cabem na travessia dos
Perfis (`interface/forms.py:721`, as "4 travessias"). A tabela relacional dá a constraint de
unicidade que a Constituição pede para invariante persistente; um JSON no Edital não daria.
`GrupoDePrioridade` não é append-only — é rascunho, como `PerfilVaga` —, e o `M` do `make preparar`
não muda.

**Identidade.** O `id` do grupo é a identidade estável do conteúdo publicado: a inscrição o guarda
como guarda `modality_id` (T-005). A cópia e a aplicação de modelo o remapeiam em
`editais/domain/reaproveitamento.py` (`mapa_de_identidades`, l.41; `remapear`, l.92), como a
sequência da `184` (l.157-167), e `copiar_conteudo` (`editais/application/reaproveitamento.py:305`)
chama `atualizar_grupos`.

## T-005 — A escolha na inscrição

**Decisão.** `Inscricao.grupo_id` (UUID nulo, migration `inscricoes/0013`), escolhido em
`inscricoes/application/rascunho.py` por `_grupo_escolhido`, ao lado de `_modalidade_escolhida`
(l.375); reconferido e congelado no envio, no mesmo `compare_and_swap` que congela a Modalidade
(`inscricoes/application/submissao.py:470-487`). Num Edital com grupos, o envio sem grupo é recusado
nomeando o campo (FR-10807). O `ADD COLUMN` nulo não dispara o gatilho `inscricao_enviada_imutavel`
(comentário da `inscricoes/0008`).

**Portal.** Grupo de rádios com o nome e a definição de cada grupo, e não `<select>`: a definição é o
que o candidato precisa ler para escolher (UX-2501). Gravado com os outros dados em
`portal/views.py:2189` (`inscricao`), repassado no descarte.

**Comprovante.** Um par `("Grupo", nome)` em `_dados_do_comprovante` (`portal/views.py:3980`). O
renderizador pula valor vazio (`inscricoes/infrastructure/comprovante_pdf.py:117`), de modo que o
comprovante de quem se inscreveu antes sai byte a byte igual — o congelamento da `178` não é tocado.

## T-006 — A comprovação do grupo é consequência do Resultado

**Decisão.** O grupo comprovado é uma coluna de `ResultadoEtapa` (`grupo_comprovado_id`, nulo;
migration `resultados/0009`), gravada na consolidação da Etapa marcada com `comprova_o_grupo`. Quem
consolida informa, por inscrição, o grupo que a documentação comprova, só entre os de prioridade menor
que a do declarado (FR-10824), com o motivo que a consolidação já exige. Nulo quer dizer "comprovou o
declarado".

**Razão.** O precedente exato é a retirada da reserva da `164` (`ResultadoEtapa.Consequencia
.RETIRADA_DA_RESERVA`, `resultados/models.py:51`): uma consequência do Resultado que muda onde a
inscrição concorre sem eliminá-la. Como Resultado, o rebaixamento herda de graça:

- append-only, com autoria e motivo (FR-10825);
- o recurso contra o Resultado da Etapa (`recursos/application/julgar.py:83`), que, provido, cria o
  Resultado sucessor (`_superar`, l.354-400) — com o grupo declarado de volta, ou outro;
- a vedação de piora (`recursos/domain/pejus.py:37`): rebaixar mais, no julgamento, é piora.

**Por que não na avaliação individual.** Com várias pessoas avaliando (a deliberação da `165`), o
grupo comprovado de cada parecer precisaria de regra de combinação. A consolidação é o ato da
comissão, e é ela quem diz o efeito — como o efeito do desfecho.

**Alternativa descartada.** Um ato próprio, fora do Resultado: precisaria de modelo append-only novo,
gatilho, privilégio, recurso próprio e causa nova de obsolescência — tudo o que o Resultado já tem.

**Horizonte.** O grupo efetivo é lido na hora de calcular a ordem, pelo Resultado **vigente** da Etapa
da comprovação. Ordem emitida antes do rebaixamento fica obsoleta pela T-002, e não é reescrita.

## T-007 — O marco terminal de um Edital com grupos

**Decisão.** Num Edital com grupos, a publicação recusa o marco terminal (o que não governa Etapa)
sem prioridade por grupo — impeditivo `terminal_milestone_without_group_priority` (FR-10831). O marco
que governa Etapa declara livremente.

**Razão.** A `Q-GP-3` fixou que a ordem vale até a vaga, e a ordem da vaga é a do marco terminal. Se
o elaborador pudesse deixar o terminal sem prioridade, o Edital publicaria grupos que não decidem a
bolsa, contra a resposta do usuário. Derivar a prioridade sozinha, sem o booleano, esconderia do
elaborador uma regra que muda quem é selecionado (Constituição, IV: o que o sistema deriva aparece
antes do ato).

## T-008 — A validação da publicação

Regras novas em `editais/domain/validation.py`, chamadas de `validate_for_publication` (l.2268):

| Código | Gravidade | Quando |
|---|---|---|
| `priority_group_incomplete` | impeditivo | grupo sem nome ou sem definição, nome repetido, ou lista com um grupo só (FR-10802) |
| `group_priority_without_groups` | impeditivo | marco com prioridade num Edital sem grupos (FR-10811) |
| `terminal_milestone_without_group_priority` | impeditivo | T-007 (FR-10831) |
| `more_than_one_group_proof_stage` | impeditivo | duas Etapas marcadas como a da comprovação |
| `priority_groups_without_proof_stage` | advertência | Edital com grupos e nenhuma Etapa da comprovação (FR-10830) |
| `intermediate_milestone_without_group_priority` | advertência | Marco que governa Etapa, sem prioridade, num Edital com grupos (FR-10811) |

## T-009 — A Retificação

No contrato de mutabilidade (`editais/domain/mutabilidade.py`, `CONTRATO`, l.170), por campo:

- nome e definição de um grupo: retificáveis a qualquer tempo (FR-10806);
- a lista (acrescentar, remover, reordenar): retificável **até a primeira inscrição enviada**; depois,
  recusada por `_recusar_grupos_mudados_apos_envio`, encadeado em
  `publicacoes/application/retificacoes.py:246`, como o alcance estreitado (l.376);
- `groupPriority` do marco: segue a regra que o `cutRule` já tem;
- `provesPriorityGroup`: retificável até o primeiro Resultado consolidado daquela Etapa.

O guardião `tests/contract/test_mutabilidade.py` falha por omissão de campo publicado, e é ele que
obriga a decidir cada um.

## T-010 — As publicações

- **Lista de inscritos** (`divulgacao/domain/inscricoes.py:138`, `projetar`): dentro de cada lista do
  Perfil (l.199-211), uma subdivisão por grupo, na ordem dos grupos (FR-10821). A leitura
  retrocompatível do acervo (`grupos_publicados`, l.256 — o nome é coincidência: são os grupos de
  lista) continua.
- **Resultado** (`divulgacao/domain/conteudo.py:50`, `compor`): a coluna do grupo em
  `COLUNAS_DA_POSICAO` (l.34) e a divisão da saída por grupo, lida de `PosicaoNaOrdem.grupo_id`
  (FR-10822). Num ato sem grupo, a saída é a de hoje (FR-10823).
- **Documento do Edital**: uma cláusula gerada com os grupos, a Etapa em que a prioridade se aplica e
  quantos são convocados por código, e — havendo Modalidade — a frase de que a reserva se aplica antes
  da prioridade (FR-10803, FR-10820), no compositor de `publicacoes/infrastructure/pdf.py`, perto da
  sequência da `184` (l.3207).

## T-011 — A convocação cita a regra

O `fundamento` da `Convocacao` (`convocacao/models.py:123`) é obrigatório e montado na convocação
(`convocacao/application/convocar.py:143-179`, e `convocar_em_sequencia`, l.842-957). Num Edital com
grupos, o texto gerado acrescenta o grupo do convocado e, quando ele foi chamado porque o grupo
anterior se esgotou na lista, essa razão; com sequência, a posição dela já citada pela `184`
(FR-10820). Nenhuma coluna nova: o texto é o registro.

O motivo de cada `ItemDoCorte` (`classificacao/application/corte.py:238`, `_motivo`) passa a dizer o
grupo e se o convocado entrou "pela prioridade" ou "para completar" (FR-10818). O "para completar" se
deriva da ordem: o grupo do item não é o primeiro grupo com candidato no recorte.

## T-012 — Os modelos de referência

O modelo sintético (`backend/tests/referencia_sintetica.py`, JSON em
`backend/tests/modelos_de_referencia/sintetico-de-teste/v1.json`) **não** ganha grupos no `v1`: versão
lançada não se edita. Ganha um **segundo modelo sintético**, `sintetico-com-grupos`, com três grupos,
a Prova de Títulos como Etapa da comprovação e o marco dela com prioridade (FR-10828). Os dois resumos
saem de `test_regerar` e se copiam para `VERSAO`. O `v1` do modelo antigo continua no esquema 29 e é
elevado na aplicação (`elevar(ate=…)`), o que prova, de passagem, o degrau 31 sobre um modelo real.

## T-013 — Migrations e guardiões

| App | Migration | O que faz |
|---|---|---|
| `editais` | `0039_grupos_de_prioridade` | tabela `GrupoDePrioridade`; `prioridade_por_grupo` no marco; `comprova_o_grupo` na Etapa |
| `inscricoes` | `0013_grupo_da_inscricao` | `grupo_id` |
| `classificacao` | `0008_grupo_na_posicao` | `grupo_id` em `PosicaoNaOrdem` |
| `resultados` | `0009_grupo_comprovado` | `grupo_comprovado_id` em `ResultadoEtapa` |

`tests/migrations/test_migrations.py` conta as migrations por app nos dois dicionários `esperadas`
(a da `017`, l.694, e a da `022`, l.976): cada número sobe com um comentário "Sobe para N com a 204".
Nenhuma tabela append-only nova: o `M` do `provisionar_papeis` continua 91, e o CLAUDE.md não muda
nesse parágrafo. As colunas novas em tabelas append-only (`PosicaoNaOrdem`, `ResultadoEtapa`) são
`ADD COLUMN` nulo, que os gatilhos não veem.

## T-014 — LGPD

O grupo diz se a pessoa é servidora efetiva da instituição e onde está lotada, em termos gerais. É
dado pessoal, não sensível. Os editais já publicam as três listas, e a finalidade é a da própria
norma. Minimização: a publicação mostra o **nome** do grupo, e nunca o documento que o comprova nem o
motivo do rebaixamento, que ficam com o Resultado, sob o acesso que ele já tem.

## T-015 — O que a implementação decidiu (22/12/2026)

*A `205` entrou na `main` antes, com o degrau 30 e a migration `inscricoes/0012`; esta feature ficou
com o degrau 31 e a `inscricoes/0013`, e o `M` da preparação do banco, que já era 91, não mudou. As
decisões abaixo são as que o plano não previa.*

- **A precedência da reserva mora num lugar só.** A leitura da Q-GP-4, que espera a procuradoria
  (FR-10829), é uma seção marcada de `editais/domain/grupos.py`: a frase do documento e a explicação
  do que mudar. O efeito vem da partição em `classificacao/domain/desempate.py`, que ordena dentro de
  cada lista.
- **Marco por sorteio não tem prioridade por grupo.** A ordem sorteada não tem nota que o grupo
  anteceda; a publicação recusa o par (`group_priority_over_draw`), e o cartão sob sorteio não mostra
  a caixa. A Etapa da comprovação num Edital sem grupos também é recusada
  (`group_proof_stage_without_groups`).
- **A posição dos grupos é única e positiva, e não precisa ser contígua**: uma Retificação que retira
  o do meio não renumera os outros. Quem lê ordena; a composição a grava contígua.
- **O rascunho de inscrição que aponta grupo retirado** por Retificação é reconferido no envio, que
  recusa nomeando o campo. Inscrição sem grupo conhecido fica depois de todos os grupos.
- **A Retificação pela tela** edita nome, definição e posição; acrescentar e retirar grupo, que a
  FR-10806 admite até a primeira inscrição enviada, só pela API.
- **A lista de grupos, e a Etapa da comprovação, mudam na publicação da Retificação**, e nunca com
  vigência marcada (`priority_groups_change_with_scheduled_effect`). A guarda da FR-10806 pergunta se
  já há inscrição enviada; com a vigência adiante, alguém enviaria, no intervalo, por um grupo que vai
  sumir. Nome e definição aceitam vigência, porque não mudam o grupo de ninguém.
- **A relação das inscrições** usa o grupo declarado — e o efetivo só quando ela lê a própria Etapa da
  comprovação. Grupo sem ninguém aparece nela com zero; no resultado, não.
- **O motivo do grupo é coluna própria** (`motivo_do_grupo`), e não um trecho do `motivo`: este é a
  justificativa da consequência, sai de um texto publicado, e misturar os dois impediria mostrar um
  sem o outro. O banco cobra o par.
- **O julgamento pergunta o grupo** quando o Resultado contestado o rebaixou: sem resposta, a decisão
  sobre a nota mudaria o grupo, ou o manteria, em silêncio (`appeal_group_required`). A reavaliação e
  a regularização posterior levam o grupo considerado.
- **O fundamento da convocação** ganha, por pessoa, a ordem dos grupos e os que se esgotaram. A
  posição da sequência da `184` não estava no fundamento, como a T-011 supunha: num Edital com grupos
  ela passa a estar, lida dos acréscimos de vaga do recorte. A chamada externa não recebe a frase,
  porque transcreve um ato já praticado.
- **O segundo modelo sintético tem raiz própria** (`tests/modelos_de_referencia_com_grupos/`): o
  guardião do catálogo acusa todo arquivo da raiz que não está no registro.

## T-016 — O que a revisão do PR corrigiu (23/12/2026)

- **A cláusula diz onde a prioridade não vale.** A frase geral saía inteira mesmo com um marco
  intermediário sem prioridade, e prometia uma ordem que o corte não aplica. Agora ela nomeia a
  exceção ("salvo na convocação para a Etapa “Entrevista”, que não observa os grupos"), com o Perfil
  só quando outro Perfil a observa. Com a prioridade em todos os marcos, o texto é o de antes.
- **O marco da vaga pode governar Etapa.** A FR-10831 recusa o marco terminal, o que não governa
  Etapa. O marco que governa uma Etapa que nenhum outro lê (a habilitação, a matrícula) também
  decide a vaga, e a publicação o aceita sem prioridade: a cláusula não promete a ordem da vaga ali,
  e a advertência diz que é a vaga também. **Se deve virar recusa, é decisão do usuário** — mudaria a
  FR-10831.
- **Quem regulariza é medido nas duas filas.** O esgotamento de um grupo, na convocação para
  regularizar, considera os indeferidos ainda sem chamada e os habilitados da fila.
- **A frase do grupo entra na assinatura da correção** (FR-3857 da `120`), e só quando existe: a
  chamada de outra pessoa pode mudá-la sem apuração nem versão nova. Sem grupos, o resumo é o mesmo.
- **O limite do nome é um só** (`MAXIMO_DO_NOME`), na composição, na cópia e na Retificação.
