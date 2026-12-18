# Research: Minhas atividades de todas as responsabilidades

As decisões de produto estão na [spec](spec.md) (D-001 a D-015). Aqui ficam as escolhas técnicas, de
R-001 a R-019, cada uma com a alternativa descartada. Os caminhos são relativos a
`backend/processo_seletivo/`. O código foi lido na `main` em `66a08bf5`.

## O que existe hoje, e em que ponto a 196 toca

| Peça | Onde | O que faz hoje | O que a 196 muda |
|---|---|---|---|
| A leitura entre Editais | `interface/atividades.py` (`ler`) | presidência, conferência, avaliação e CPF coincidente; filtra `item.grupo == SUA` por `responsavel` | passa a ler por **base**, com as bases de papel da unidade (R-001, R-003) |
| A regra de "sua" | `interface/andamento.py`, `_Leitor.e_sua` e `Alcance` | `Alcance.pratica` cobre `CONDUZ`, `PUBLICA`, `JULGA`, `RETIFICA`; `conduz = pode_gerir_comissao(...)`, que devolve a permissão sistêmica antes da presidência | separa "é sua" de "pode praticar" para o Gestor (R-002); ganha `ACESSOS` e `SETOR` |
| A providência | `interface/providencias.py`, `Providencia.da_celula` | `url = celula.url if sua else ""` | o link passa a seguir "pode praticar" (R-002); ganha a origem da data (R-008) |
| Os atos do documento | `interface/trabalho.py`, `do_ator` | a faixa da Lista: Edital, Retificação, recursos, avaliação; custo constante (a FR-2806 da `104`) | vira fonte da página (R-006); a faixa some da Lista (R-014) |
| A data de uma célula | `Celula.ate` | treze emissões em `andamento.py`, e mais duas fora dele (a avaliação pela carga e o CPF coincidente), com sete significados (fim das inscrições, período da Etapa, publicação própria, extração, prazo recursal, prazo do candidato, validade) | ganha `origem`, e só duas origens vencem (R-008) |
| A decisão condicional | `Celula.condicional` | já existe, e o Centro a lê | vira o bloco "Se for preciso", fora da contagem (R-009) |
| A saída de um impedimento | `Providencia.quem_resolve`, `pode_resolver`, `url_da_saida` | o Centro mostra a saída a quem pode resolver | vira linha de ação na página para quem resolve (R-012) |

## R-001 — A leitura continua em `atividades.py`, agora por bases

**Decisão.** O módulo da `160` continua a única leitura entre Editais, com a mesma divisão: uma função
que toca o banco (`ler`) e funções puras testadas sem banco. Muda o miolo: em vez de três caminhos
(presidência, conferência, avaliação), um **registro de bases**. Cada base sabe três coisas:
1. que Editais ela traz (a escolha, R-003);
2. que providências de um Edital são dela (o filtro, sempre sobre o que a derivação marcou);
3. como ela se diz na linha ("pela presidência", "como Publicadora", "designada a você").

A página junta as linhas de todas as bases pela chave do ato sobre o objeto (R-007).

**Por quê.** São onze bases (spec, FR-9800). Três caminhos escritos à mão viravam onze, e cada base
nova repetiria a escolha, o filtro e o rótulo. O registro deixa cada base num lugar, e o teste de
coerência itera sobre ele.

**Descartado.** Um módulo por papel. A fusão das bases (D-007) precisa de todas as linhas juntas, e
módulos separados só se encontrariam na view, que voltaria a ter regra.

## R-002 — "É sua" e "pode praticar" se separam, e o link segue o segundo

**Decisão.** `Alcance` ganha `responde_pela_conducao`: verdadeiro quando a pessoa **preside** o
Processo (vínculo ativo, função presidente), ou quando tem a permissão de gerir comissões **e** o
Processo **não tem presidência ativa** (Q-MA-1). `Alcance.pratica(CONDUZ)` passa a ler esse campo, e
é ele que decide a marca SUA no Centro e a linha na página. `Alcance.conduz` continua sendo
`pode_gerir_comissao(...) is not None` — o que o domínio aceita — e passa a decidir só o **link**:
`Providencia.da_celula` recebe `pode` ao lado de `sua`, e `url = celula.url if pode else ""`.

No Centro, a consequência é uma só: o Gestor sem vínculo, num Processo com presidência ativa, vê o ato
de condução em "Com outros papéis — Quem conduz a seleção", **com o link**. O caminho dele para agir
continua; só deixa de ser dito "seu".

A presidência ativa de cada Processo é lida uma vez por requisição, em lote, para os Processos dos
Editais que a página ou o Centro leem.

**Por quê.** Hoje o link só existe quando a célula é sua. Tirar a marca do Gestor sem separar as duas
perguntas tiraria dele o caminho para um ato que o domínio aceita, e o Gestor é quem intervém quando a
presidência falta ou trava. A Q-MA-1 decidiu o que é **dele**, e não o que ele **pode**.

**Descartado.**
- Mudar `pode_gerir_comissao`. É a porta do domínio, lida por todos os comandos da comissão; o Gestor
  continua podendo: a permissão sistêmica "é como a comissão é constituída e como a administração
  superior intervém" (o comentário de `pode_gerir_comissao`).
- Resolver só na página, como a `160` fez (escolhendo os Editais pela presidência no vínculo). Foi o que
  produziu a divergência observada no C14: o Centro dizia "2 ações são suas" e a lista estava vazia.

**Risco.** As transições da `127` leem `e_sua`. O teste de coerência do Centro ganha os dois casos do
Gestor (com e sem presidência ativa) antes de a regra mudar.

## R-003 — Cada base traz seus Editais por uma leitura em lote

**Decisão.** A escolha dos Editais é feita por base, sempre em lote para a unidade, nunca por Edital:

| Base | Leitura em lote | Traz |
|---|---|---|
| Presidência | `MembroComissao` ativo, presidente (já lida pela página) | os Editais publicados ou encerrados dos Processos presididos não finais |
| Gestor sem presidência ativa | Processos não finais da unidade sem `MembroComissao` presidente ativo | os Editais publicados ou encerrados deles; e o próprio Processo, para "Constituir a comissão" e "Encerrar o Processo" |
| Alocação à Etapa | a carga que a página já lê | nenhum (a avaliação não roda a derivação, a decisão 003 da `160`) |
| Alocação à conferência | `AlocacaoAConferencia` ativa (já lida) | os Editais alocados, só a conferência |
| Designação para a formalização | as designações vigentes da pessoa | os Editais designados, só a passagem ao setor |
| Elaborador, Homologador, Publicador do Edital e da Retificação | a leitura por estado da `104` (`trabalho.do_ator`) | nenhum para a derivação: os itens vêm prontos |
| Publicador, resultados | pré-filtro: Edital publicado com ato de ordenação vigente, ou resultado de Etapa com publicação própria, mais recente que a última publicação daquele marco ou Etapa (`AtoDeOrdenacao`, `ResultadoEtapa`, `PublicacaoResultado`, `PublicacaoDaEtapa`) | os Editais candidatos |
| Publicador, inscrições | a cadeia das inscrições (`PublicacaoDasInscricoes`), em lote, para os Editais com inscrições encerradas | os Editais com publicação devida |
| Julgador de recursos | `acoes.recursos_por_edital` (já em lote, na `104`) | nenhum para a derivação |
| Administração de acessos | pré-filtro: Editais com pessoa apta e sem designação vigente que a alcance | os Editais candidatos, só a passagem ao setor |
| Quem publica comunicado | `RascunhoDeComunicado` da unidade, onde a chave está ligada | nenhum para a derivação |

**Por quê.** É a D-009: o sinal barato decide onde a derivação roda.

**Descartado.** Rodar a derivação em todo Edital da unidade e filtrar depois. A matriz estimou de 0,7
a 4 mil consultas com 30 Editais.

## R-004 — O pré-filtro é superconjunto, e o teste de coerência o prova

**Decisão.** Todo pré-filtro pode trazer Edital sem trabalho (paga a derivação à toa) e **nunca** pode
deixar de trazer um com trabalho. A prova é o teste de coerência (SC-3607): para cada identidade dos
cenários, a derivação roda em **todos** os Editais da unidade, sem pré-filtro, e as células SUA que ela
encontra têm de estar todas na página.

**Por quê.** Um pré-filtro que esquece um caso reproduz o defeito que motivou a spec — a Publicadora
lendo "nada" com trabalho pendente —, e esquece em silêncio.

**Descartado.** Provar o pré-filtro por teste próprio, caso a caso. Ele seria uma segunda descrição do
que é "trabalho de publicar", e divergiria da derivação.

## R-005 — Uma derivação por Edital por requisição, qualquer que seja o número de bases

**Decisão.** `ler` reúne os Editais de todas as bases num dicionário por id antes de derivar, e chama
`andamento.do_edital` uma vez por Edital, dentro de `versao_vigente_da_requisicao()`, que a página já
usa (a decisão de leitura única da versão vigente da `160`). Cada base filtra as providências do mesmo
andamento.

**Por quê.** Na equipe de duas ou três pessoas, a mesma pessoa preside, publica e julga: sem isto, o
mesmo Edital seria derivado três vezes (FR-9845).

**Descartado.** Guardar o andamento entre requisições. Seria a segunda fonte de verdade que a `160`
recusou.

## R-006 — Os atos do documento vêm da `104`, inteiros

**Decisão.** A página chama `trabalho.do_ator` sobre os Editais da unidade em elaboração, em revisão e
homologados, e sobre as Retificações em curso, e converte cada objeto em providência pelo
`Providencia.do_objeto` que já existe. A `104` já aplica a segregação de funções
(`impede_por_segregacao`) e já é constante no número de Editais. "Quem iniciou" (Q-MA-3) entra no
`ObjetoDeTrabalho` a partir dos participantes que a `104` já lê em lote (`participantes_em_lote`), sem
consulta por Edital.

**Por quê.** É a mesma regra da Lista hoje: nenhuma segunda.

**Descartado.** Derivar os atos do documento na `127`. A derivação só lê Editais publicados ou
encerrados (`ESTADOS_COM_ANDAMENTO`), e a `127` decidiu que a Retificação em curso não vira providência
dela.

## R-007 — A fusão: uma linha por ato sobre o objeto, com as bases juntas

**Decisão.** A chave da fusão é `(edital.id, providencia.chave)`. Duas bases que trazem a mesma
providência viram uma linha com as duas bases, ordenadas: as atribuídas (presidência, alocação,
designação) antes das disponíveis ao papel (D-006, FR-9813). Só depois da fusão vem o agrupamento do
mesmo ato entre Editais (a decisão 006 da `160`), cuja chave passa a incluir o **conjunto** de bases.

**Por quê.** Fundir depois de agrupar juntaria grupos de bases diferentes num só, e a linha deixaria de
dizer por que cada Edital é da pessoa.

## R-008 — A data ganha origem, e só duas origens vencem

**Decisão.** `Celula` e `Providencia` ganham `origem` (texto curto, de um conjunto fechado):
`FIM_DAS_INSCRICOES`, `PERIODO_DA_ETAPA`, `PUBLICACAO_PROPRIA`, `EXTRACAO`, `PRAZO_RECURSAL`,
`PRAZO_DO_CANDIDATO`, `VALIDADE`, `PRAZO_DA_ANALISE`, `DESDE`. As treze emissões de `ate` em
`andamento.py` passam a dizer a sua, e também as duas linhas que a página monta fora da derivação: a
avaliação, em `atividades.linhas_de_avaliacao` (o fim do período da Etapa, `PERIODO_DA_ETAPA`), e o CPF
coincidente, em `atividades.linhas_de_coincidencia` (`PRAZO_DA_ANALISE`, que não vence). Uma linha é **vencida** quando `origem in {PERIODO_DA_ETAPA, PUBLICACAO_PROPRIA}`, a data passou e
a situação é *Pendente* ou *Obsoleto* (FR-9849, D-011). A frase da origem sai de um dicionário único,
lido pela página e pelo Centro.

**Por quê.** Hoje `ate` mistura sete significados, e a página teria de adivinhar a origem pela
natureza — que é a regra própria que a D-003 recusa. Conferido no código: o período ligado à Etapa e os
papéis da publicação própria (`EventoCronograma.etapa_do_resultado`) são as únicas datas que o Edital
vincula ao ato por estrutura; o `type` do Evento é texto livre.

**Descartado.** Ler a data do texto do Cronograma. Nada valida o `type`, e inferir prazo dali seria
decidir regra lendo o que alguém digitou (o comentário de `is_registration_period`).

## R-009 — Ordem e contagem

**Decisão.** `ordenar` passa a ter a chave da FR-9833: (vencida, tem prazo, data do prazo, situação,
Edital mais antigo, ordem de emissão). Só a data de origem estrutural entra na chave. A providência com
`condicional` vai para o bloco "Se for preciso", fora da contagem do grupo e do resumo (FR-9825).

**Por quê.** É a D-012. O campo `condicional` já existe e o Centro já o lê; a página só deixa de o
contar.

## R-010 — Os grupos, o resumo e os filtros são apresentação, por GET

**Decisão.** `Atividades` passa a ter `requerem`, `se_preciso`, `impedidas`, `aguardando_prazo` e
`nao_lidos`, e um `resumo` com os quatro números (o quarto, da MA-2, fica zero e escondido). `filtrar`
ganha `papel`, `situacao`, `mostrar` (o grupo aberto além do limite) e `agrupar` (`edital` ou o padrão),
todos lidos de `request.GET`, sem estado entre visitas; valor inválido mostra tudo (como a FR-6886 da
`160`). Os limites ficam em constantes nomeadas — `LINHAS_POR_GRUPO = 8`,
`AGRUPAR_POR_EDITAL_A_PARTIR_DE = 30` — para a validação (SC-3609) poder trocá-los sem tocar regra.

**Por quê.** É a D-014, e a decisão de filtro da `160`: filtrar não muda a derivação nem a regra de
"sua".

**Descartado.** Filtrar no navegador. A CSP recusa script em linha, e o filtro por GET já é o padrão
da página.

## R-011 — As naturezas novas nascem na derivação

**Decisão.** Cada linha **derivação nova** da matriz vira uma emissão em `andamento.py`, com natureza
própria, e por isso aparece também no Centro:

| Natureza | Linhas | De onde | Responsável |
|---|---|---|---|
| `publicar_inscricoes` | 20, 21, 22 | a cadeia das inscrições (`divulgacao/application/inscricoes.py`: `cadeia`, `vigente`, `recurso_ate_do_preliminar`) | `PUBLICA` |
| `instruir` | 67a | `Recurso` admitido (`JuizoDeAdmissibilidade`), sem `AtoDeInstrucao` nem `DecisaoRecurso` | `CONDUZ` |
| `alocar` | 9 | Etapa com inscrição a avaliar e nenhum membro alocado | `CONDUZ` |
| `agenda` (nova célula) | 37 | `situacao_da_agenda`, quem passou a participar depois da publicação | `CONDUZ` |

Fora da derivação por Edital, porque não são de um Edital: **Constituir a comissão** (linha 8) e
**Encerrar o Processo** (linha 86), lidas em lote pelos Processos da unidade, para o Gestor, como
providências de Processo. **Ativar o Processo** (linha 6) fica fora: a publicação do primeiro
Edital já ativa o Processo (a ativação derivada de `publish_edital`), e o estado "em elaboração com
Edital publicado", que a primeira versão cobrava, não acontece (code review de 18/12).

"Quem resolve" onde falta (linhas 19 e 50) é preenchido na própria célula, na fonte.

A **análise de CPF coincidente** (linha 17) passa a alcançar o membro alocado à conferência de todos
os Perfis pela regra que o seletor `resumos_para_atividades` já tem para quem analisa
(`coincidencias/application/selectors.py`).

**Por quê.** É a D-003: a página não escreve frase própria.

## R-012 — Retificar como saída: a linha nasce da célula impedida, e o custo decide a entrada

**Decisão.** Quando uma célula *Impedido* tem `quem_resolve == RETIFICA`, a derivação já calcula
`pode_resolver` e `url_da_saida`. A página faz dela, para quem pode resolver, uma linha de "Requerem sua
ação" com o ato "Retificar o Edital" e o motivo do impedimento. O ato vem de uma constante da
derivação (`ATO_DA_SAIDA_POR_RETIFICACAO`), e não da página.

O difícil é **onde** rodar a derivação para o Elaborador. As oito linhas (29, 41, 42, 45, 47, 58, 60,
77) se repartem em duas famílias, que a primeira tarefa do incremento D classifica uma a uma:
- **de conteúdo**: o impedimento é fato da versão vigente (a data da extração ausente, a forma de
  comunicação não declarada). A condição vira função pura sobre o conteúdo, lida pela derivação **e**
  pelo pré-filtro — uma regra só, em dois leitores;
- **de estado**: o impedimento depende de atos (a consolidação, a anulação do sorteio). Estes só entram
  se houver sinal barato; senão, voltam ao usuário com a medição (FR-9848).

**Por quê.** Rodar a derivação em todo Edital publicado da unidade para quem tem `edital:retificar`
custaria o que a D-009 existe para evitar.

**A classificação e a medição (T049, T051, 17/12).** Lidas as sete emissões com
`quem_resolve=RETIFICA` em `interface/andamento.py`, e a célula de `responsavel=RETIFICA` da reversão:

| Linha | Célula | De conteúdo ou de estado |
|---|---|---|
| 29 | "Consolidar ‹Etapa›" impedido pelo bloqueio da regra | estado: o bloqueio sai dos resultados da Etapa |
| 41 | "Congelar a relação" inviável pela data da extração | conteúdo **e** estado: a data é do conteúdo, mas só pesa com a relação ainda não congelada |
| 42 | "Congelar a relação sucessora" | estado: a relação congelada e a extração anterior |
| 45 | "Observar a extração" recusada | estado: a recusa é do app do sorteio |
| 47 | "Anular e sortear de novo"; "Realizar o sorteio" obsoleto | estado: a relação sucedida |
| 58 | "Retificar o Edital para declarar a reversão" | estado: a ocupação apurada |
| 60 | acervo sem quadro | estado: a Supervisão |
| 77 | "Convocar" sem forma de comunicação | conteúdo **e** estado: a forma é do conteúdo, mas só pesa na convocação |

**Nenhuma é só de conteúdo**: todas pedem o estado que a derivação calcula, e não há sinal barato
para o pré-filtro. Medido em 17/12 na cópia do banco da auditoria (`ps_196_visual`, os vinte
cenários e o `seed_demo`), com um Elaborador da unidade: **21 Editais publicados, 2181 consultas
para derivar todos (≈104 por Edital)**, e **nenhum** com saída por Retificação naquele momento. É o
custo que a D-009 existe para evitar.

**Decidido pelo usuário em 18/12: (b), manter no Centro.** As alternativas apresentadas:
- **(a)** aceitar o custo para quem tem `edital:retificar`, com teto por Edital publicado — a página do
  Elaborador passaria de dezenas a milhares de consultas numa unidade com 20 a 30 Editais;
- **(b)** manter a saída onde ela é barata: no Centro de Controle do Edital, para o Elaborador, e em
  "Impedidas" de quem conduz, com "resolve quem elabora Retificações" (o que já existe desde o
  incremento A). Quem conduz chama quem elabora; o Elaborador não é chamado pela página;
- **(c)** um sinal gravado no momento em que o impedimento nasce. Contraria a D-002 (nada gravado):
  seria a segunda fonte de verdade que a `160` e a `196` recusaram.

**Descartado.** Mostrar a saída só ao Elaborador que também preside. Seria a cobertura parcial de um
papel, o argumento da decisão 004 da `160` que a D-001 reviu.

## R-013 — A matriz conferida é um registro no código

**Decisão.** `interface/cobertura.py` guarda, para cada natureza da derivação e de cada fonte, as
linhas da matriz que ela cobre e a decisão (grupo, ou fora e por quê). Dois testes:
1. toda natureza emitida pela derivação nos casos de `tests/interface/test_andamento_*` e nos cenários
   de treinamento está no registro;
2. toda natureza do registro existe como constante na derivação.

Natureza nova sem entrada reprova a suíte (FR-9810, SC-3610). O arquivo `matriz-de-cobertura.md` da
spec continua o documento de leitura; o registro é a guarda.

**Descartado.** Ler a matriz em Markdown no teste. Uma tabela de texto como fonte de verdade de um
guardião quebra na primeira reformatação (a lição da varredura de vocabulário).

## R-014 — A faixa da Lista vira uma linha

**Decisão.** A view da Lista deixa de montar `trabalho.Faixa` e passa uma frase com o link para
"Minhas atividades", sem número. `trabalho.do_ator` e `trabalho.Faixa` continuam: a página do Processo
(`pagina_do_processo.py`) tem a sua faixa, que a Q-MA-2 não alcança, e a derivação lê `do_ator`. Saem
da Lista o modelo da faixa e os testes que a fixam ali (`tests/interface/test_organizacao_da_lista.py`,
no que for da faixa); `FORA_DA_FAIXA` e `COBERTURA` ficam enquanto a página do Processo os ler.

**Por quê.** É a Q-MA-2. A Lista fica mais barata, e o teste de custo dela passa com folga.

## R-015 — A linha responde à largura da lista, por consulta de contêiner

**Decisão.** `interface/telas/minhas-etapas.css` ganha os três arranjos do wireframe por
`@container`, com `container-type: inline-size` na lista. A folha é estática, e duas armadilhas já
pagas valem aqui: `}}` no fim de um bloco aninhado reprova `test_estaticos` (fechar com `;` antes da
chave) e toda classe citada no modelo precisa de regra na folha (`test_acessibilidade`).

**Por quê.** A largura da janela não diz quanto a lista tem: a barra lateral ocupa 16rem aberta e
4,25rem recolhida (`gestao/moldura.css`).

**Descartado.** `@media` pela janela, como o wireframe tinha na primeira versão: a 1024 px com a barra
aberta, a coluna da ação ficava com 180 px.

## R-016 — O custo, base a base

**Decisão.** `tests/performance/test_minhas_atividades_em_escala.py` ganha um teste por base da tabela
de orçamento da spec, com 1 e com 30 Editais publicados sem trabalho para aquela base: o número de
consultas tem de ser o mesmo nos dois. E um teste da pessoa com todos os papéis. Os tetos por Edital
continuam os da `160` (24, 33 e 141); os termos constantes de cada base são medidos na tarefa e presos
com ~20% de folga, como os da `160`.

## R-017 — Os testes montam os seus cenários; a CEN-1 serve à verificação humana

**Decisão.** Os testes automáticos montam os próprios estados pelas fixtures da `127`
(`tests/fixtures/andamento`), um cenário por teste (a idempotência da publicação faz dois colidirem). A
CEN-1 traz os cenários de treinamento que faltam para o SC-3600 e o SC-3601 na interface; ela é
dependência do quickstart, e não da suíte.

## R-018 — O guia da equipe e o manual mudam junto

**Decisão.** `doc/cenarios-de-treinamento/guia-da-equipe.md` diz hoje que "os demais papéis começam
em Processos Seletivos" e que o Julgador encontra os recursos em "Ações disponíveis para você". As duas
frases mudam com o incremento B, que é o que as torna falsas; o manual de operação, idem.

## R-019 — Os guardiões que a página nova acorda

**Decisão.** O plano conta com eles desde a primeira tarefa:
- a varredura de vocabulário tem lista literal de telas: a página continua nela, e as frases novas
  ("Requerem sua ação", "Aguardando prazo", "Se for preciso", "Vencida") passam pelo vocabulário;
- o inventário de negativas da `033`: nenhum 404 novo — filtro inválido mostra tudo;
- a CSP: nenhum estilo em linha, nenhum script;
- a ordem física das linhas: toda consulta nova com `ORDER BY` completo (a limpeza por `DELETE`).

## R-020 — O recurso impedido continua contado

**Decisão.** "Decidir recursos (N)" conta todo recurso que espera decisão no Edital, pela mesma
contagem em lote que a `104` e o Centro já leem (`acoes.recursos_por_edital`). O impedimento do
Julgador num recurso não é perguntado na página; a tela da peça o nomeia antes do botão (FR-9802).

**Por quê.** É decisão anterior, registrada no módulo `recursos/domain/elegibilidade.py`: "cinco
perguntas por ato de julgamento, e nenhuma por linha de listagem", porque perguntar na listagem custaria
a consulta por linha que a `012` já recusou. E descontar só na página a faria divergir do Centro, que é
o que o teste de coerência (FR-9809) existe para impedir. A primeira versão das tarefas (T025) previa o
desconto; o `/speckit-analyze` de 17/12 apontou a divergência, e a leitura do módulo decidiu.

**Descartado.** Descontar na fonte, em `trabalho._dos_recursos`, para as três telas de uma vez. A
função `impedimento` faz até cinco consultas por recurso, e não tem versão em lote; escrevê-la seria
reabrir a decisão da `012`, que é do usuário.


## R-021 — Alocar membros à Etapa, sem consulta nova (linha 9; 18/12)

**Decisão do usuário (18/12):** *"Quando houver trabalho de avaliação e faltar alocação, avise quem
preside. Meça o custo e confira o orçamento de consultas. Se ultrapassar o limite, apresente a medição
e as alternativas."*

**A regra.** Na Etapa com inscrição sem avaliador suficiente (`carentes`) e **nenhum** membro com
alocação ativa, a derivação emite `alocar` — *"Alocar membros à Etapa"*, de `CONDUZ`, com o link da tela
das alocações do Processo — **no lugar de** *"Distribuir"*, que não teria a quem atribuir
(`_membros_alocados` recusa `avaliador_sem_alocacao`). A Etapa com alguém alocado continua pedindo
distribuir; alocar a mais, quando há alguém, é decisão de quem conduz, e não falta.

**A medição** (`tests/performance/test_minhas_atividades_em_escala.py`, consultas por Edital presidido,
18/12, sobre a `main` em `13b96316`):

| Cenário | Antes | Leitura à parte, preguiçosa | Dobrada no resumo |
|---|---|---|---|
| Sorteio (teto 24) | 24 | 24 | 24 |
| Pontuação (teto 33) | 33 | **34** | 33 |
| Convocação (teto 141) | 128 | 129 | 128 |

A primeira versão lia as Etapas com alocação ativa numa consulta por Edital, só quando alguma Etapa
tinha carência: passou o teto da pontuação, que já estava no limite. **A adotada** pergunta na própria
agregação de `resumo_da_etapa`, que a derivação já faz por Etapa: uma contagem filtrada por um `EXISTS`
que não depende da linha (o PostgreSQL o avalia uma vez). Custo zero em número de consultas, nos três
cenários.

**Descartado.** Subir o teto da pontuação para 34, que a FR-9846 admite para natureza nova "medida e
declarada": a instrução do usuário era parar se passasse do limite, e havia caminho dentro dele. E ler as
alocações de todos os Editais derivados uma vez na página: seria termo constante novo na base da
presidência, e o Centro, que também deriva, pagaria a leitura à parte.

**O que o resumo ganha.** A chave `sem_alocacao` aparece também para a tela da distribuição e para a
Supervisão, que chamam o mesmo resumo; nenhuma das duas a lê.

**Sem presidência ativa, alocar é Impedido** (code review do #647). A tela das alocações recusa alocar
sem presidente (`comissao_sem_presidente`, "Designe a presidência antes de alocar."), e o Gestor, que
conduz onde ninguém preside (Q-MA-1), recebia "Alocar membros à Etapa" como ação sua, com um link para
a recusa (FR-9840). Agora a célula é *Impedida*, com "a comissão não tem presidência ativa, e alocar
exige presidente", resolve quem conduz, e leva à tela da comissão. Saber se há presidência não custa
consulta para quem conduz: a presidência sabe que preside, e o Gestor já lia as presidências para a
Q-MA-1 (`Alcance.presidencia_ativa`); para quem só lê, uma consulta, só na Etapa que pede alocação.

## R-022 — O comunicado em rascunho, e a revisão da FR-9402 da `192` (linha 87; 18/12)

**Decisão do usuário (18/12):** *"Mostre a atividade para quem tem responsabilidade e permissão para
continuar o comunicado, respeitando o escopo da unidade. A autorização é para exibir a atividade; o
comunicado continua sem determinar regras do processo. Registre nos artefatos o ajuste necessário na
restrição da spec 192."*

**Quem vê.** Quem pode **gravar** o rascunho, pela mesma porta de `base_do_comunicado`: a capacidade
`comunicado:elaborar` (o papel Elaborador), com base *como Elaborador*, para todo rascunho aberto da
unidade; ou a presidência da comissão do Processo, pelo vínculo (FR-9411 da `192`), com base *pela
presidência*, para os rascunhos dos Processos que preside. As duas bases se juntam numa linha. Quem só
publica não vê: a tela do rascunho lhe diz *"Só quem elabora comunicados altera o texto."*, e publicar
sem escrever não é continuar — a FR-9824 original, que dizia "quem publica comunicado", foi revista nesse
ponto. O Gestor não vê, como não elabora (FR-9411 da `192`).

**O que não entra.** O rascunho descartado ou já publicado; o do Edital cancelado, que só se descarta
(FR-9457 da `192`); e tudo, com a chave `COMUNICADOS_DO_EDITAL` desligada — nem a linha, nem a consulta.

**Custo.** Para quem elabora, uma consulta para a unidade inteira, com o Edital e o Processo juntos; não
cresce com os rascunhos nem com os Editais (o termo constante da tabela de orçamento). Para a
presidência, a primeira versão pagava a mesma consulta em toda página, e os tetos da `160` por Edital
presidido acusaram: o sorteio foi a 25 (teto 24) e a pontuação a 34 (teto 33). A adotada pergunta
`com_rascunho` na consulta dos Editais presididos, que já existe, por um `EXISTS`: sem rascunho, nenhuma
consulta a mais (24, 33 e 128, como antes); com rascunho, a leitura dele.

**O que a presidência não vê.** Como no resto da página, a base da presidência não lê o Processo
encerrado: o rascunho de um Edital de Processo encerrado, que a G-1 da `192` admite, aparece a quem
elabora comunicado, e não à presidência sem o papel.

**A restrição da `192`.** A FR-9402 diz que só as leituras de apresentação leem o comunicado, e
`tests/test_dependencia_do_comunicado.py` recusa qualquer outro import. Minhas atividades é
apresentação — mostra o rascunho e leva à tela dele —, e o guardião passou a listá-la, com o porquê. A
derivação do andamento, que é regra de "sua", continua sem ler o comunicado: a linha nasce fora dela,
como as do Processo (R-011). O ajuste está registrado na `192`, como nota à FR-9402, sem reescrevê-la.

## R-023 — A publicação das inscrições devida (linhas 20 a 22; 18/12)

**Decisão do usuário (18/12):** *"Na nossa rotina, acredito que todos os Editais demandam publicação
das inscrições. [...] O objetivo é mostrar em Minhas atividades as publicações devidas em cada caso. A
ausência de um campo no sistema não basta para excluir uma responsabilidade real."* A regra, aceita por
ele, está na decisão 007 da `148`, revista na mesma data; o FR-5401 da `148` continua — nada trava por
falta de publicação.

**A regra, pura** (`situacoes_da_publicacao_das_inscricoes`), sobre o período encerrado, as inscrições
enviadas, a natureza vigente, o tipo de análise e, com o preliminar vigente, o prazo e a disputa:

| Análise | Nada publicado | Recebidas vigente | Preliminar vigente |
|---|---|---|---|
| Sem análise | recebidas e homologação | homologação | — |
| Antes da classificação | recebidas; e o preliminar, quando a análise termina | o preliminar, quando a análise termina | homologação: aguarda o prazo; aguarda recurso ou reavaliação; ou pendente |
| Só depois da classificação | recebidas | — | — |

**"Antes da classificação" sai do que a derivação já sabe**: das candidatas da tela
(`etapas_de_analise` — decisória, eliminatória, que alcança todas), as que **nenhum corte governa**. A
Etapa governada só recebe a faixa do corte, e por isso vem depois da ordem; a heteroidentificação,
restrita, já não é candidata. A análise "termina" com a pergunta da própria tela (FR-5411 da `148`):
toda inscrição enviada com resultado vigente numa Etapa de análise. A primeira versão lia a situação
da Etapa no Centro, e o teste de página reprovou: a análise das inscrições muitas vezes não alimenta
marco nenhum, o Centro a diz "sem efeito no GPS" e nunca a dá por concluída. A disputa da homologação é a da própria tela (`disputa_em_aberto`, que expõe o
`_disputa_em_aberto` da `148`): o que a tela recusa, a página espera.

**A exceção, opção A do usuário (18/12).** No Edital cuja única análise é governada pelo corte — a
análise documental do 77/2026, depois do sorteio —, a tela da `148` exige resultado de toda inscrição
numa Etapa de que só a faixa participa: recusa o preliminar, a homologação com análise e, porque o
Edital tem Etapa decisória eliminatória, a sem análise (FR-5412). Cobrar a homologação levaria a uma
tela que recusa (FR-9840). Só a relação de recebidas é cobrada; a FR-5408 e a FR-5412 não mudam.
Descartadas: mudar a tela para tratar a governada como não análise (a homologação "todas deferidas"
seria contradita pela análise que elimina depois) e cobrar a homologação como *Impedida* (ficaria lá
para sempre).

**A medição** (`tests/performance/test_minhas_atividades_em_escala.py`, consultas por Edital presidido,
18/12):

| Cenário | Antes | `cadeia` lida à parte | Dobrada nas inscrições enviadas |
|---|---|---|---|
| Sorteio (teto 24) | 24 | **25** | 24 |
| Pontuação (teto 33) | 33 | **34** | 33 |
| Convocação (teto 141) | 128 | 129 | 128 |

A natureza vigente vem numa subconsulta que não depende da linha, na consulta das inscrições enviadas
que a derivação já fazia (`_perfis_das_inscricoes`); sem inscrição enviada não há linha, e não há o que
cobrar. A cadeia só se lê com o preliminar vigente (o prazo e a Etapa dele), e os recursos e as
reavaliações só com o prazo terminado. **A análise concluída custa uma consulta por Edital**, só no
Edital com análise antes da classificação e sem o preliminar; nenhum dos três cenários dos tetos está
nesse estado, e a medição deles não a vê. Dobrá-la na consulta das inscrições enviadas, como a natureza
vigente, pediria uma subconsulta por linha e por Etapa: ficou de fora, como complexidade que o
orçamento ainda não pede. O pré-filtro do
Publicador ganhou a terceira fonte na mesma consulta de `resultados_a_publicar` (Edital com inscrição
enviada e sem homologação vigente), e o termo constante dele não mudou.

**Dois achados do code review do #648, corrigidos.** Com caso de CPF coincidente pendente, a tela da
`148` recusa toda natureza (`aferir`), e a cobrança passava como *Pendente*: agora toda publicação
espera, com a frase da tela ("a publicação aguarda a conclusão institucional de coincidências de
CPF"). A existência de caso vem na mesma consulta das inscrições enviadas, e a participação só se
afere no Edital que tem caso, como a tela afere. E o pré-filtro do Publicador mantinha para sempre o
Edital que já publicou a relação e tem a análise só depois da classificação, em que nada mais é devido:
ele sai, pela análise lida das versões vigentes em lote (`versoes_vigentes`, duas consultas), só quando
há candidato com a relação vigente e sem outra fonte.

**O Centro muda a fase em que abre** para quem não tem ação própria no Edital (o Gestor onde há
presidência, quem só consulta): `fase_consultada` escolhe a primeira com algo em aberto, e a fase
Inscrições, com a publicação devida, vem antes das outras. É a regra de sempre aplicada a uma
providência nova; os testes dos cenários C06 e C08 e o da confirmação do encerramento foram ajustados a
ela.

**Limites.** Uma Etapa decisória e eliminatória que alcança todas, vem depois da classificação e nenhum
corte governa conta como análise antes dela: a derivação não tem como distingui-la, e a tela da `148`
também a trata como análise. E a Etapa de análise que não recebe toda inscrição enviada (uma eliminada
antes) nunca fica "concluída" pela pergunta da tela: o preliminar não aparece, como a tela também o
recusa.
