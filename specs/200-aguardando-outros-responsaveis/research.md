# Research: O que eu conduzo e está com outra pessoa

Decisões de desenho, cada uma com o porquê e o que se descartou. A spec decide o quê; aqui fica o
como, lido no código da `main` em `4595bd04`.

## R-001 — A spec relida contra o que a `161` entregou

A `161` entrou na `main` em 21/12 (#660). O que a spec 200 supunha, conferido:

| A spec supunha | O que está na `main` | Efeito aqui |
|---|---|---|
| Um resolvedor de quem tem a base, por papel (a FR-6907 da `161`) | `responsaveis.ler(edital)` → `Bases`; `Bases.quem_pratica(responsavel, etapa_id=…, perfil_id=…)` → `[Quem]`, `[]` ou `None`. Não importa o Centro | Chamado como está (R-003) |
| Publicador, Julgador de recursos e administração de acessos pelo vínculo | Os três, e mais **o Elaborador**, para a Retificação a propor (`RETIFICA`, R-2 da revisão de 21/12 da `161`) | A linha nomeia também quem elabora; a D-005 é revista (abaixo) |
| A comissão lida pelos predicados das telas | Pela **derivação** (a decisão da comissão lida como a derivação a lê, da `161`): o presidente suspenso continua contando, até o achado A-1 de `doc/achado-comissao-suspensa-e-deriva-do-orcamento.md` | Nada a fazer: o grupo não lista a comissão (a presidência é quem o vê). Se a correção do A-1 mudar a leitura, ela muda nas duas telas juntas |
| A frase da ausência da `161` | `quem_faz_o_que._falta(responsavel, sem_presidencia)`, privada | Torna-se pública, sem mudar o texto (R-004) |
| O bloco no Centro, com âncora por frente | `<details id="quem-faz-o-que">`, e cada frente com `<h3 id="qf-‹fase›">` | A linha leva a `#qf-‹fase›` (R-005) |
| O bloco aparece a quem conduz (a FR-6901 da `161`) | `composto.ve_a_matriz`, que vale para a presidência e para quem tem a base de gestão da comissão | Toda linha leva a um bloco que existe para quem a vê |

**A D-005 revista.** A spec dizia que o resolvedor "não lê o papel de Elaborador". Agora lê, para a
Retificação a propor. A decisão não muda: "Impedidas" é grupo da `196`, a linha impedida diz o papel
de quem resolve, e nomear ali seria mudar a `196` por esta spec; as células sem quem resolve (linhas
19 e 50) continuam sem papel nenhum. A frase da D-005 foi atualizada, e o que ficou possível vai como
achado no relatório da entrega, para o usuário decidir.

## R-002 — As linhas: `DE_OUTRO`, não condicional, nos Editais conduzidos

**Decisão.** Nos Editais que a página já deriva pela base `PRESIDENCIA` ou `GESTAO`, as linhas do grupo
são os itens de `providencias.agrupar(andamento.providencias)` com `grupo == DE_OUTRO` e
`not condicional`.

**Por que basta.** `DE_OUTRO` é exatamente "a pessoa não pratica isto agora, pela regra de 'sua'": a
derivação o decide em `_Leitor.e_sua` (a porta do papel, a Mesa, a alocação à conferência) e, na
passagem ao setor, pelo predicado da tela de destino. E toda linha que a MA-1 tira da derivação exige
`SUA` (`da_presidencia`, `da_conferencia`, `da_base`) ou `EM_ESPERA` (`esperas`, `esperas_da_base`):
nenhuma providência `DE_OUTRO` é linha da MA-1. As linhas da MA-1 que não vêm da derivação — a carga
de avaliação, os objetos da `104`, as coincidências, os rascunhos, os atos do Processo — correspondem
a células `SUA` da mesma pessoa (avaliar com Mesa, julgar com a permissão de julgar) ou não são
derivadas. As duas condições da FR-10303 se cumprem pela marca, sem segunda regra; o teste dos
cenários (SC-4102) o confere em cada página.

`AGUARDA` e `IMPEDIDO` caem fora porque são `EM_ESPERA` (FR-10305). O condicional cai pelo campo
(FR-10305).

**Descartado.** Filtrar pela chave contra as linhas da MA-1: as células de uma Etapa compartilham a
chave `("etapa", eid)` — distribuir, consolidar e "avaliar as distribuídas" —, e a avaliação
distribuída sumiria do grupo sempre que a presidência tivesse o que distribuir na mesma Etapa.

## R-003 — Os nomes: o resolvedor uma vez por Edital com linha

**Decisão.** `responsaveis.ler(edital)` roda **só** nos Editais em que o grupo tem linha, uma vez
cada; `quem_pratica` responde cada linha sem consulta. A Etapa da linha de avaliação sai da chave
(`etapa_da`), e o Perfil, de `perfil_id`.

**Custo.** O termo é **linear nos Editais com linha no grupo**, e não constante: cada leitura custa as
seis consultas fixas que a `161` declara, e não cresce com pessoas, vínculos, alocações, designações nem
linhas (o SC-2294 da `161` o prende). A FR-10321 deixa ao plano escolher entre as duas formas; a
constante exigiria uma leitura das bases de vários Editais de uma vez, que é reescrever o resolvedor,
e a ordem é chamá-lo como está.

**A memória da requisição** (code review do #664). Das seis leituras, três não dependem do Edital: a
comissão e as pessoas dela, pelo Processo, e os vínculos, pela unidade. `responsaveis.ler` aceita um
dicionário `memoria`, que a página passa a todas as leituras da visita: a regra e as consultas são as
mesmas, feitas uma vez. Medido em 21/12 com 30 Editais com linha: **5** no primeiro, **4** no primeiro
de outro Processo, **3** em cada um dos demais (`TETO_DO_RESOLVEDOR_POR_EDITAL` = 3).

**Descartado.** Ler o resolvedor em todo Edital conduzido: quem conduz sem nada noutra mão pagaria seis
consultas por Edital à toa.

## R-004 — A ausência: a frase da `161`, pública

**Decisão.** `quem_faz_o_que._falta` vira `frase_da_falta`, e `_etapa_da`, `etapa_da`, sem mudar o
corpo. A linha usa as duas.

**Por que.** A FR-10310 manda a frase da `161`, e uma cópia aqui divergiria no primeiro texto revisto.
Importar o nome privado de outro módulo funcionaria, mas esconderia que a MA-2 depende dele.

**Na Etapa restrita**, o ato já diz de quem faltam os pareceres ("faltam 3 pareceres: …", da `171`), e
a linha não repete nomes (FR-10309): `quem` fica `None` quando o ato traz a marca `"; faltam "`, a
mesma frase que `andamento.situacoes_da_etapa` escreve.

## R-005 — "Ver no Centro": o Centro do Edital, na âncora da frente

**Decisão.** `reverse("interface:detalhe", args=[edital.id]) + "#qf-" + fase`, em que `fase` é
`centro.fase_da_providencia(item, governadas)` — a mesma função com que o Centro reparte as
providências pelas frentes do bloco.

**"Aberto", pelo servidor** (code review do #664). O bloco é `<details>`, fechado por padrão. O link
leva `?quem=1`, e o Centro desenha o `details` com `open`: sem script, e sem depender de o navegador
abrir o `details` pelo fragmento — o Chromium do painel abria, mas não é comportamento de todos.
Sem o parâmetro, o Centro continua como a `161` o deixou.

## R-006 — O custo, medido e preso

**Medição** (21/12, `make test-pg`): ver a tabela em [quickstart.md](quickstart.md#o-custo) — o teto
fixado é o do resolvedor por Edital com linha. Três testes:

1. **Por leitura**: um espião em `responsaveis.ler` conta as chamadas e as consultas de cada uma;
   chamadas = Editais com linha, consultas por chamada ≤ `TETO_DO_RESOLVEDOR`.
2. **1 e 30 Editais conduzidos**: a presidência de um certame com linha no grupo, e o mesmo com 29
   Editais conduzidos sem linha: o resolvedor roda uma vez nos dois (o acréscimo não cresce com os
   Editais sem linha).
3. **1 e 10 pessoas no papel**: o mesmo número de consultas na página.

4. **N Editais com linha**: a derivação substituída por uma providência de outro papel em 1 e em 30
   Editais; o acréscimo fica em `TETO_DO_RESOLVEDOR_POR_EDITAL` por Edital, mais
   `TETO_DO_RESOLVEDOR_POR_PROCESSO` por Processo novo.

Os testes da `196` que já prendem quem não preside (`com uma e com onze comissões`, `1 e 30 Editais
sem trabalho`) continuam valendo sem mudança: para eles o grupo não lê nada (FR-10322).

## R-007 — O número do resumo conta como os outros

A FR-10316 dizia "a fundida contando uma", "na mesma unidade dos outros números do resumo". As duas
partes não cabem juntas: os outros números (`quantos_atos`, `quantas_impedidas`, `quantas_esperas`)
contam **cada Edital** de uma linha fundida. O que a clarificação quis era a mesma unidade, e é o que
se implementa: "N com outros responsáveis" conta cada Edital. A spec foi corrigida (D-008).

## R-009 — O grupo não muda a MA-1 (code review do #664)

`Atividades.bases` — de que saem a base única do título, a pílula das linhas e o resumo de quem tem
uma base só — conta só o trabalho da pessoa; a base da condução pela qual o grupo entrou é
`bases_com_outros`, e só o filtro por papel a lê. As opções dos filtros dizem "só com outros
responsáveis" quando é o caso, e não "só em espera" nem "0 atos". O limiar de "Agrupar por Edital"
não conta o grupo, que o agrupamento não refaz.

## R-008 — A data: "termina" e "terminou", nunca "até" nem "Vencida"

**Decisão.** A coluna "quando" do grupo diz `termina em ‹data›` ou, com a data passada, `terminou em
‹data›`, sempre com a origem (`andamento.FRASES_DA_ORIGEM`). Nunca "até", que lê como prazo de quem
tem a mão (a FR-6917 da `161`), e nunca "Vencida" (`Q-MA2-2`). A marca de data passada é um campo da
linha (`passou`), calculado com o mesmo `agora` da página, como `vencida` é para os outros grupos.

**A ordem** é a de `ordenar`, a mesma dos outros grupos: a data estrutural primeiro, a mais próxima
antes; depois o Edital mais antigo e a ordem de emissão. As datas das providências de outro papel são
as estruturais (o período da Etapa, a publicação própria), e uma ordem própria seria a segunda regra
que a `196` recusou.
