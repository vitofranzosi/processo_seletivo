# Research: Atendimento da convocação

O que foi lido, medido e decidido. As decisões do usuário estão na [spec](spec.md); as daqui são de desenho.

## O que se verificou

| Fato | Onde |
|---|---|
| A página sem documento só informa; a com documento conduz | capturas da [auditoria](../../doc/auditoria-atendimento-da-convocacao-2026-12-23.md) |
| Publicar no GPS não envia e-mail | simulação: 2 convocados, caixa de saída vazia |
| O texto do aviso manual não diz prazo, e leva à lista | [texto real](../../doc/auditoria-atendimento-da-convocacao-2026-12-23/capturas/hoje/aviso-manual.txt) |
| Quem entrega em papel não pode ser aceito e cai no lote | [reprodução](../../doc/modelos-e-o-atendimento-da-convocacao-2026-12-23.md) com o modelo real |
| O Evento do Cronograma tem local, início e fim, e o vencimento pode vir dele | `editais/models/cronograma.py`; `convocacao/application/fluxo.py`, `eventos_do_cronograma` |
| O Evento escolhido não fica gravado: só a data e uma frase na trilha | `resolver_vencimento`, `_razao_do_vencimento` |
| O local do Evento é publicado e retificável | `editais/domain/mutabilidade.py` |
| Comunicação por publicação nasce em três lugares: dois são atos de hoje, e o terceiro registra chamada antiga | `convocacao/application/publicar.py`, `comunicar.py` e `externa.py` |
| `comunicar` grava sob a trava do Processo, e confere desfecho e renúncia **antes** dela | `comunicar.py`; por isso a releitura no despacho |
| A porta de um aviso depende da origem | `avisos/application/comando.py` |
| Os avisos já têm um por pessoa, texto congelado, releitura antes do envio e reenvio | `134` e `167` |
| A relação publicada tem formato versionado | `convocacao/domain/publicacao.py`, `VERSAO_DO_CONTEUDO` |

## D-001 — Uma projeção do atendimento, sobre as leituras que existem

**Decisão.** Um módulo puro, `portal/atendimento.py`, compõe o que a página, o acompanhamento e a lista dizem:
título, motivo, prazo, o que fazer, ação, passos e fechamento. Ele recebe a projeção de `portal/obrigacoes.py`, a
situação da resposta da `211`, a orientação do ato, o estado do prazo, o desfecho e o trecho do Edital. Não consulta
banco nem lê relógio.

**Por quê.** `obrigacoes.py` devolve vazio quando não há documento, e dezenas de casos dependem disso. Uma camada
acima unifica sem reescrever a de baixo. É o molde da `063` e da `118`.

**Alternativas descartadas.** *Estender `obrigacoes.py`* ao caso sem documento: mudaria o contrato que a `118`, a
`121`, a `150` e a `154` prendem. *Resolver no template:* a regra não se testaria caso a caso.

## D-002 — "O que fazer" tem uma fonte, e três leitores

**Decisão.** `convocacao/domain/o_que_fazer.py`, puro, devolve as frases a partir do que foi pedido e da orientação. A
página, o aviso, a mensagem individual e a prévia da conferência o chamam. O portal acrescenta as contagens do dia; o
e-mail não conta nada, porque envelhece na caixa.

**Por quê.** O círculo de hoje, em que o e-mail manda à área e a área manda ao Edital, nasceu de duas redações.

## D-003 — A orientação é do ato de convocar

**Decisão.** Gravada uma vez por ato, citada por cada convocação dele.

| Nível | Veredito |
|---|---|
| **Edital** | já tem o que é fixo: local e período no Cronograma. Um campo novo pediria degrau de esquema e Retificação a cada chamada |
| **Ato de convocar** | varia entre chamadas; é onde o Edital do modelo 2 diz que a data é indicada |
| **Pessoa** | nada varia por pessoa num mesmo ato. Atendimento com hora marcada é a agenda (`167`) |

**Alternativas descartadas.** *Copiar o texto em cada convocação:* cem cópias do mesmo parágrafo. *Usar o complemento do
fundamento:* é motivação do ato, aparece recolhido e não vai à relação. *Usar `callInformation`:* campo do Edital sem
tela, opaco e não retificável.

## D-004 — Cinco campos, e o fim nunca é perguntado

**Decisão.** O que fazer; onde; início; horário de atendimento; o que levar; outras instruções. O fim é o vencimento.

**Por quê.** Dois fins dariam a contradição que o Princípio II proíbe. *Horário de atendimento* é texto curto porque os
Editais dizem *"das 7h às 18h, em dias úteis"*. *Onde* é um texto só, físico ou eletrônico, como o local do Evento, que a
`021` decidiu não separar. *O que levar* só cobre o que não está na lista de documentos do GPS.

**O que não se pergunta.** Se o atendimento é presencial ou eletrônico: nada no sistema depende da resposta, e o texto já
diz.

## D-005 — Um aviso por pessoa, com origem própria

**Decisão.** Origem nova, `CONVOCACAO`, nos avisos da `066`. Um aviso por pessoa, com o texto congelado e um
destinatário ligado à convocação.

**Por quê.** Cada texto tem o link da pessoa. A interrupção da `066` é por aviso: com cem destinatários num só, a
renúncia de um pararia os outros. É o precedente da `134` e da `167`.

**Alternativas descartadas.** *Reusar a origem `CHAMADA`:* o despacho não distinguiria o automático, que precisa reler, do
manual. *Mandar pela `ComunicacaoEmitida`:* é o registro que inicia o prazo, e o aviso não pode parecer com ele. *Mandar
na requisição:* prende a tela.

## D-006 — O aviso nasce na transação, protegido por ponto de salvamento

**Decisão.** Nos dois atos que comunicam por publicação, os textos são montados dentro da transação, num ponto de salvamento,
antes da comunicação. Ela é gravada já dizendo o que houve com o aviso, e os avisos entram em seguida.

**Por quê.** Na mesma transação, publicação recusada não deixa aviso (FR-11832). Sem o ponto de salvamento, um modelo de
texto quebrado impediria publicar (FR-11833).

**Como a falha aparece.** Numa coluna da comunicação, gravada no `INSERT` porque a tabela não admite alteração.

**Alternativa descartada na análise.** *Deduzir a falha da ausência do aviso.* Há três ausências legítimas: a segunda lista da
mesma pessoa, a chamada antiga e os avisos desligados. A providência falsa nunca sumiria.

## D-007 — Unicidade pela trava, e não por índice

**Decisão.** Antes de criar, a função procura aviso `CONVOCACAO` da mesma convocação. As duas portas detêm a trava do
Processo, o que serializa a conferência e a gravação.

**Por quê.** A regra atravessa duas tabelas, e um índice parcial não a exprime. A `213` quer unicidade no banco para o
lembrete porque ele nasce de um temporizador, fora da trava.

**Duas listas, uma inscrição.** No mesmo ato, vale a convocação que a página mostra (`vigentes_por_inscricao`). No registro
externo, em que cada comunicação tem a própria transação e o gesto é por lista, procura-se aviso da mesma inscrição com a
mesma referência.

## D-008 — Prazo como data, sem dizer de onde conta

**Decisão.** O aviso diz a data, que a convocação oficial é a publicação e que ele não a substitui. Não diz *"contado
de"*.

**Por quê.** Há Edital que conta da ciência por e-mail. A data informada pela comissão é verdadeira em qualquer dos casos;
a origem, não. É como cumprir a diretriz de não reinterpretar Edital vigente.

## D-009 — O trecho do Edital é citado, e não interpretado

**Decisão.** As seções de chave `convocacao` e `matricula` do conteúdo vigente, inteiras, recolhidas quando houver
orientação e abertas quando não houver, com o título publicado.

**Por quê.** A página pública não mostra o texto das seções e o PDF não tem destino nomeado, como a `156` verificou. O
texto está no conteúdo que a tela já leu, e não custa consulta. Em dois modelos o trecho diz que nada precisa ser feito, em
um diz para comparecer: só a leitura humana distingue.

**O limite.** Seção muito longa é mostrada inteira dentro do bloco recolhido. Cortar seria escolher norma.

## D-010 — A relação publicada ganha uma versão de formato

**Decisão.** `VERSAO_DO_CONTEUDO` passa a 2, com a orientação no grupo. A leitura e o PDF aceitam a 1, sem ela. O grupo
passa a se distinguir também pela orientação, porque a página de publicação junta atos diferentes.

**Por quê.** Os bytes de uma publicação feita não mudam (FR-11891).

**A regra que muda.** A `149` só admitia texto do sistema na relação, por medo de dado de terceiro. A orientação é texto
da comissão, e fica pública. O que a protege: a conferência mostra o texto como sairá, a ajuda do campo diz que é público, e
ele é do ato, e não de uma pessoa.

## D-011 — Orientação tira do lote quem o GPS não pode julgar

**Decisão.** Na derivação da `211`, onde se concluiria que a pessoa *não enviou nada, e devia*, a convocação com orientação
resulta *não dá para saber*. Só essa conclusão muda. O não atendimento individual continua possível, com a declaração de que os
outros canais foram verificados.

**Por quê.** A reprodução mostrou quem entregou em papel no lote. Na dúvida, fora do lote: é o princípio da própria `211`.

**O que não resolve.** O aceite de quem entregou em papel um documento que o Edital configurou para o GPS continua
recusado. A saída é corrigir a configuração do Edital, que é da frente dos modelos.

## D-012 — A providência só existe na falha

**Decisão.** Natureza Avisar, que a `171` criou, com *"Ver N avisos de convocação que não saíram"*, para quem conduz a
convocação. Conta aviso falho em definitivo, expirado, sem endereço, não criado por falha ou de resultado indeterminado, de
convocação com prazo correndo e sem desfecho.

**Por quê.** A diretriz é não criar obrigação nova. Publicação sem falha não gera linha.

**Sem endereço.** Conta também: é o caso em que só a comissão pode agir. A linha some com o desfecho ou o vencimento.

## D-013 — As emendas entram com a implementação

**Decisão.** O texto das emendas fica em [contracts/emendas.md](contracts/emendas.md), e a primeira tarefa o leva às specs
de origem.

**Por quê.** A `211` já alterou a `115`, a `143` e a `152` na worktree dela, e a `213` também revê a FR-084 da `010`.
Emendar agora geraria conflito em texto normativo.

## D-014 — Uma spec, três entregas

**Decisão.** Uma spec com três PRs, na ordem A, B, C.

**Por quê.** As três leem a mesma fonte de *"o que fazer"* (D-002). Cada uma tem valor sozinha: a A melhora a página; a B
avisa, com o texto da A; a C acrescenta o que o GPS não sabe. A auditoria sugeria três specs; o usuário pediu a
especificação consolidada.

## D-015 — O tipo de atendimento é perguntado, porque passou a mudar a tela

**Decisão, de 23/12/2026.** A orientação ganha um tipo: *Pessoalmente*, *Por outro canal* ou *Nada a fazer*. Revê a D-004, que não o
perguntava, e completa a D-003: a orientação continua do ato, e a forma de atender passa a poder ser do Edital, pela `217`.

**Por quê.** A D-004 dizia que nada dependia da resposta. Agora dependem o título do próximo passo, o nome do passo, a consequência
de não atender e o não atendimento. E *nada a fazer* não cabia em campo nenhum: a ausência de orientação quer dizer *ninguém disse*.

**O limite.** O PDF do Edital afirma que os documentos da convocação são apresentados na área do candidato. Por isso o ato não
transforma envio em entrega pessoal (FR-11883); quem faz isso é a declaração do Edital.

## D-016 — A Entrega A2 é um PR próprio, antes da B

**Decisão.** O bloco e os passos mudam primeiro, só com o que o GPS já sabe.

**Por quê.** Não tem migration, melhora já as convocações pelo GPS, e a B reusa o título no assunto e no corpo do e-mail.

## Riscos

| Risco | O que o contém |
|---|---|
| A `211` mudar até o merge | FR-11895; a primeira tarefa relê o que ela entregou |
| Conflito com a frente da operação de convocar, na mesma tela | esta spec define conteúdo; o lugar é um parcial incluído, que muda de tela sem mudar de texto |
| E-mail lido como a convocação | FR-11839 e a tabela da spec; caso de teste CA-C7 |
| Temporizador parado: ninguém é avisado | aviso na fila há muito tempo aparece na tela da convocação, com a palavra da `066` |
| Dado pessoal na orientação | conferência, ajuda do campo e escopo do ato |
| Migração de origem de aviso colidir com a `213` | quem chegar depois refaz os `CHECK` sobre a outra, como a `167` e a `171` fizeram |
