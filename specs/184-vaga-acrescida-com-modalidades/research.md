# Research: Vaga acrescida em Perfil com modalidades

Decisões técnicas do plano, em `T-NNN`. As decisões de produto estão na spec, em `D-NNN`. Lido em
10/12/2026 sobre a `main` em `7dafe92f`, com a spec no commit `38840d44`.

## As quatro conferências pedidas antes de fechar o plano

### Conferência 1 — consumo cumulativo, desfazimento anterior, reuso de posição e atos preservados

**O total líquido não determina a distribuição.** A spec dizia, na FR-8608, que *"a k-ésima vaga
acrescida líquida vai para a k-ésima posição"*. Isso só vale sem desfazimento fora de ordem, e
contradiz a D-005, que o usuário decidiu: o desfazimento devolve as posições **do acréscimo citado**,
e a próxima a consumir é a menor livre. Exemplo, com a sequência *AC, PcD, AC, PPIQ, AC*:

| Histórico | Posições consumidas | Líquido | Ampla | PcD | PPIQ |
|---|---|---|---|---|---|
| A = 3 | 1, 2, 3 | 3 | 2 | 1 | 0 |
| A = 3, B = 2 | 1–5 | 5 | 3 | 1 | 1 |
| A = 3, B = 2, desfaz 1 de A | 1, 2, 4, 5 | 4 | 2 | 1 | 1 |
| um acréscimo único de 4 | 1–4 | 4 | 2 | 1 | 1 |
| A = 3, B = 2, desfaz 1 de B | 1–4 | 4 | 2 | 1 | 1 |

Na terceira e na quarta linhas o líquido é 4 e as contagens coincidem por acaso da sequência; com *AC,
PcD, PPIQ, AC, AC*, desfazer 1 de A devolve a 3ª posição, a PPIQ, e o líquido 4 dá ampla 3 e PcD 1,
onde o acréscimo único de 4 dá ampla 2, PcD 1 e PPIQ 1. **A equivalência vale entre históricos equivalentes**: mesma
sequência, sem desfazimento, ou com desfazimentos só do acréscimo mais recente. A FR-8608 e a SC-3001
foram corrigidas nesse sentido (`T-003`).

**Reuso.** O acréscimo seguinte consome as posições livres **em ordem crescente**, a devolvida
primeiro (D-005). Assim a sequência não salta nem repete posição.

**Atos preservados.** O desfazimento só tira vaga de recorte que fica com efetivas ≥ pessoas chamadas
(a trava da `097`, recorte a recorte, `T-005`), e nenhum acréscimo nem desfazimento apaga convocação ou
desfecho. A posição consumida por um acréscimo nunca muda de recorte depois: a substituição da
sequência preserva cada posição consumida (FR-8605), e a reversão não a devolve (FR-8611).

### Conferência 2 — chamadas feitas fora do GPS

**Os atos que existem não guardam a data original.** `comunicar` grava `enviado_em = agora` e recusa
vencimento anterior ao envio; `Convocacao.criado_em` é o instante do registro. Registrar pelo caminho
comum uma chamada publicada há dois meses faria o prazo correr a partir de hoje, e o desfecho de não
atendimento seria recusado como prematuro. A FR-8624 dizia *"nenhum ato novo"*, e isso contradiz o
pedido de distinguir **data do ato original**, **data do registro**, **documento comprobatório** e
**responsável**. Corrigida (`T-010`): a chamada externa passa pela mesma `convocar` — ordem, apuração,
déficit, espécie e idempotência, sem nenhuma verificação desligada —, e grava, na mesma transação, um
registro complementar com a data do ato original e o documento, e a comunicação com `enviado_em` igual
a essa data. O registro no sistema é o `criado_em` da convocação; o responsável, o ator.

**Duplicação.** A vaga não se duplica porque a vaga da história é acréscimo pela sequência, com a mesma
idempotência e a mesma assinatura de prévia; a posição, porque o consumo é o do lote (`T-003`); a
chamada, porque `convocar` já recusa a segunda convocação aberta no mesmo recorte, e o registro externo
acrescenta a recusa da chamada aberta ou atendida **noutro** recorte do Perfil (`T-010`). Nada é escrito
direto no banco: todo registro passa por comando com trava do Processo.

### Conferência 3 — subgrupos da sequência e modalidades do Edital

**A sequência nomeia só linhas do quadro deste Perfil.** O campo da transcrição aceita os códigos das
Modalidades **deste** Perfil que têm linha no quadro, e o token da linha geral; a tela os lista. Nenhuma
tabela de outro Edital é importada, e não há sequência padrão (FR-8604). A tabela do 140/2025 separa
*PPIQ (Pretos/Pardos)*, *PPIQ (Indígenas)* e *PPIQ (Quilombolas)*; se o Edital atendido tiver uma linha
PPIQ só, essas posições **não se transcrevem**, e a recusa diz qual código falta. **O tratamento não é
do sistema**: ou o Edital publica as linhas por subgrupo (Retificação do quadro, ato normativo), ou a
instituição decide que a tabela daquele Edital nomeia a PPIQ inteira — e então quem transcreve escreve
o que o Edital diz, com o item citado. Juntar os três subgrupos numa linha por conta do sistema seria
escolher recorte, que é o que a `097` recusou (`T-011`).

### Conferência 4 — a FR-8613 e a ocupação pela ampla

**Medido no código.** `selectors.ocupantes_da_ampla` calcula os titulares da ampla com
`publicadas + movimentos`, e **não** soma as vagas acrescidas da linha geral. A apuração da ampla soma
(`calculo.apurar(acrescidas=…)`), de modo que as duas contas divergem assim que a ampla recebe vaga
acrescida: a cotista que vira titular da ampla pela vaga nova continua sendo computada na reservada, e
ocupa as duas. Hoje o defeito não aparece porque a `097` recusa acréscimo em Perfil com Modalidade. A
correção (`T-006`) soma o saldo dos acréscimos da linha geral em `ocupantes_pela_ampla`, pela mesma
função `conta.saldo`, e a apuração reservada congela quais acréscimos da ampla leu, para a
obsolescência e a reprodução. Regressão: vagas publicadas sem acréscimo dão o mesmo número de antes, e
o titular da ampla por vaga acrescida sai da reservada.

## Decisões técnicas

### T-001 — A sequência transcrita é tabela nova, append-only, na ocupação

`SequenciaDeConvocacao`: Perfil, posições (lista de identidades de Modalidade, com `""` para a linha
geral), regra de fim, reversão transcrita, fundamento, declaração de convocação externa, a versão
vigente no registro, autor, instante, e a anterior que substitui. Vigente é a sem sucessora, como na
apuração. **Não é conteúdo publicado** (FR-8600): mora ao lado da vaga acrescida, que é o fato que ela
destina. *Alternativa descartada*: guardar a sequência no `universo` de cada acréscimo — a sequência é
anterior a qualquer acréscimo, e a tela precisa mostrá-la sem nenhum.

### T-002 — Posição nomeia Modalidade, e não linha do quadro

A linha do quadro tem `id`, mas a Retificação pode trocá-lo (`vacancyTable/id` é estrutural) mantendo
a Modalidade; o recorte da ocupação é a Modalidade (`lista_id`). Uma Modalidade tem no máximo uma linha
(FR-155 da `025`), de modo que a identidade dela identifica a linha. FR-8601 ajustada na redação.

### T-003 — O acréscimo do Perfil é um lote de vagas acrescidas por recorte

O ato grava, numa transação, uma `AcrescimoDeVagas` por recorte destinado, todas com o mesmo `lote` e
cada uma com as `posicoes` que consumiu. A apuração, a leitura do recorte, a trilha e a obsolescência
continuam lendo o recorte exato, como na `097`: **nenhuma conta nova** (FR-8612). Posições consumidas =
posições dos acréscimos menos as dos desfazimentos, no Perfil e marco; as próximas = as menores livres.
Com regra *encerra*, posição além da última é recusada (`sequencia_esgotada`); com *recomeça*, a k-ésima
posição é a `((k−1) mod n)+1`-ésima da lista.

### T-004 — A conferência e a assinatura

A prévia diz, vaga a vaga, a posição, o recorte e quem a ordem dele alcança; a assinatura cobre a
sequência vigente, as posições consumidas, a quantidade e as apurações vigentes de **todos** os recortes
que o ato muda (FR-8617). A identidade da apuração continua sendo o que impede confirmar sobre leitura
velha, como na `097`.

### T-005 — O desfazimento cita o lote

Desfazer *k* do lote devolve as *k* maiores posições ainda não devolvidas dele; grava uma linha de
desfazimento por recorte afetado, citando a linha do lote daquele recorte, com as posições devolvidas.
A trava da `097` (efetivas − quantidade ≥ pessoas chamadas) é avaliada **por recorte**, sob a trava do
Processo, com `pessoas_chamadas` passado como argumento — a seta continua da convocação para a
ocupação.

### T-006 — A concomitância conta a vaga acrescida da ampla (FR-8613)

`ocupantes_da_ampla` soma o saldo dos acréscimos da linha geral às efetivas que entram na janela. A
apuração reservada grava `acrescimosDaAmplaLidos`; acréscimo da ampla fora dessa lista é causa de
obsolescência da reservada (a sexta causa, com descrição própria), consultada **na mesma `UNION`** de
`_registros_posteriores` — sem consulta nova por recorte, pelo orçamento da `155`. Apuração anterior a
esta entrega não tem a chave: num Perfil com Modalidade ela nunca teve acréscimo na ampla (a `097` o
recusava), e não fica obsoleta à toa.

### T-007 — O ato emite as apurações que muda, a ampla primeiro

Ordem: a ampla, se recebeu vaga; os outros recortes destinados; as reservadas que a concomitância
alcança. Cada emissão roda em *savepoint*, pela `emitir_sucessora_por_efeito` de sempre: a que moveria
vaga pela reversão, ou que tem outra causa de obsolescência, fica pendente, e a resposta diz recorte a
recorte qual ato falta (FR-8614). Recorte reservado sem ordem vigente, alcançado só pela concomitância,
não tem apuração a emitir e é pulado; recorte **destinado** sem ordem recusa o ato (FR-8609).

### T-008 — D-007: a recusa, e só ela

Enquanto a D-007 estiver pendente, **esta entrega não constrói a declaração da regra de prevalência
(FR-8615) nem o reenquadramento (FR-8633)**: seriam política sem fundamento. Constrói a FR-8632. A
prévia calcula, para cada recorte que o ato muda, os titulares antes e depois; o conflito é a pessoa que
**passa a ser titular** de um recorte e tem chamada pendente ou ocupação confirmada **noutro** recorte do
Perfil. Havendo conflito, a confirmação é recusada (`prevalencia_pendente`) e a tela diz quem, em quais
recortes, e se a chamada é pendente ou confirmada. Sem conflito, o ato segue — acréscimo sem relação
com o caso não é bloqueado. A mesma conferência vale no desfazimento. As chamadas chegam por argumento
(`chamadas_do_perfil`), respondidas pela convocação.

### T-009 — D-009 e a falta de candidato

A vaga destinada a recorte sem quem a ocupe segue **só** a reversão expressamente declarada: a do
Perfil publicado (`016`) ou, quando ele não a declara, a transcrita junto com a sequência, com o item do
Edital (FR-8611, D-008 item 1). A transcrição entra em `_declaracao` da emissão como segunda fonte, só
quando o Perfil publicado não declara nenhuma. **O avanço à posição seguinte não é executado**: a
prévia diz que a ordem não alcança ninguém para aquela vaga, que ela fica no recorte, faltando, e que a
passagem à posição seguinte depende da decisão D-009. Nenhum dado de "salto" é gravado.

### T-010 — A chamada externa

`registrar_chamada_externa` chama `convocar` com um gancho na mesma transação (o `ao_gravar` que a
`159` criou) e marca o pedido na reserva de idempotência. O gancho recusa chamada aberta ou atendida
da mesma pessoa noutro recorte do Perfil (`chamada_em_outro_recorte`), grava `RegistroDeChamadaExterna`
(data do ato original, documento comprobatório) e a `ComunicacaoEmitida` com `enviado_em` igual à data
do ato e a referência do documento — **sem enviar nada a ninguém**. Data do ato no futuro, ou anterior à
primeira publicação do Edital, é recusada; vencimento, quando declarado, não pode ser anterior à data
do ato. O acréscimo da história leva `fato_em`, a data em que a vaga surgiu.

**A declaração de história (FR-8626)** é a flag `convocacao_externa` da sequência; com ela, o acréscimo
sem `fato_em` é recusado (`historia_externa_pendente`) até o ato `HistoriaExternaRegistrada`, e depois
dele o acréscimo com `fato_em` é recusado — a história entra antes, na ordem real.

### T-011 — Os códigos da transcrição

A tela recebe a sequência como uma linha por posição, com o código da Modalidade, como os Editais a
escrevem; uma tabela de 50 posições não se transcreve em 50 caixas de seleção. Os códigos aceitos são
os das Modalidades **deste** Perfil com linha no quadro, e o token `AMPLA` para a linha geral (ou o
código da Modalidade apontada como ampla, quando houver). A conferência mostra a sequência lida,
posição a posição, por extenso, antes da confirmação.

### T-012 — Autoridade

Todos os atos novos percorrem `comando_de_comissao`, como o acréscimo da `097` (D-006): gestão da
comissão do Processo, escopo institucional, Processo travado, idempotência.

### T-013 — O campo publicado (US6) é o segundo incremento

O levantamento de 10/12 mostrou o alcance: degrau 27 do esquema canônico (`SCHEMA_VERSION`, elevação,
`DEGRAUS_DE_PERFIL`), modelo relacional novo no Perfil, as quatro travessias da etapa Perfis (`ler_perfis`,
`perfis_persistidos`, `perfis_do_edital`, `replace_draft`), a verificação de publicação, o documento
(Perfil único e consolidado, redação versionada), a apresentação HTML, o contrato de mutabilidade e a
tela da Retificação, a cobertura das dúvidas, o OpenAPI, e uma dúzia de guardiões que enumeram campos.
É o tamanho da `016` inteira. **Incremento A** (esta entrega): US1 a US5, FR-8625 e a correção da
concomitância. **Incremento B**: US6, FR-8627 a FR-8631, que lê a sequência publicada pela mesma
função de domínio do incremento A — a ocupação pergunta "qual a sequência vigente", e B só acrescenta
uma fonte, com precedência (FR-8630).

### T-015 — O incremento B: forma do dado e o que ficou fora

**Campo JSON no Perfil, na forma do objeto publicado**: `convocationSequence = {"positions": [...],
"endRule": "RESTART"|"END"}` ou `null`, cada posição a identidade de uma Modalidade com linha no
quadro, `null` para a linha geral. Há precedente — `requirements` e `etapas` são JSON — e uma
tabela própria pediria uma quinta travessia sem garantia nova: a conferência mora na publicação.
A tela recebe **códigos**, uma posição por linha, e grava identidades; o código desconhecido viaja
como foi digitado, e a publicação o recusa nomeando a posição (FR-8629). Degrau 27 do esquema
canônico, com o acervo lido como `null`. A duplicação remapeia por valor e alcança a sequência
sozinha; o reaproveitamento, campo a campo, ganhou a troca das posições.

**A Retificação da sequência ficou fora** (FR-8631), pelo precedente da `182` com a regra de CPF
coincidente: os dois caminhos `convocationSequence/positions` e `/endRule` são `nao_retificavel`
com o motivo escrito, e o objeto não nasce por Retificação. Uma lista posicional pede um campo novo
na tela da Retificação, com códigos na tela e identidades no conteúdo. **Consequência**: uma
sequência publicada com erro não tem saída hoje — a transcrição é recusada porque a publicada
vence (FR-8630). A conferência impeditiva da publicação reduz o risco, e a próxima entrega é a
tela da Retificação.

### T-016 — O desfecho na ampla e a reservada (achado da revisão, anterior a esta branch)

A revisão de código achou um defeito que a `184` não criou: o efeito de um desfecho na ampla — o
aceite, a desistência — muda quem ocupa pela ampla, e portanto quem a reservada computa pela
concorrência concomitante (FR-252 da `016`), mas a apuração reservada continuava vigente. O usuário
pediu a correção nesta branch. A reservada passa a registrar `efeitosDaAmplaLidos` e fica obsoleta
pelo efeito da ampla que não leu, na mesma `UNION` de `_registros_posteriores`; a apuração anterior
à correção, sem a chave, lê como posterior o efeito registrado depois de ela ser emitida. E o
desfecho na ampla emite, no mesmo ato, as reservadas cuja única causa é esse efeito, como o
acréscimo do Perfil já fazia (T-007); a que tem outra causa fica obsoleta, dita na ocupação.

### T-017 — A Retificação da sequência (FR-8631), feita pela `225` em 26/12/2026

**O campo é o da composição**: a mesma caixa de códigos, com a mesma leitura e a mesma escrita
(`forms.sequencia_do_formulario` e `texto_da_sequencia`). Só aparece no Perfil que publicou a
sequência. Os dois campos em branco a retiram do Edital.

**A posição consumida é aviso, e não recusa**, como a FR-8631 manda: a vaga guarda a lista no próprio
registro do acréscimo, e a Retificação não a move. O aviso sai na conferência e na homologação, e a
ocupação passou a mostrar a posição consumida na lista em que a vaga está.

**Não nasce por Retificação.** Uma sequência publicada depois da transcrita passaria por cima dela, e
com ela da declaração de convocações feitas fora do sistema, que segura o acréscimo até a história ser
registrada (FR-8626). A transcrição já atende quem não a publicou, e a FR-8631 diz "PODE".

**A conferência voltou a impedir na Retificação** a sequência que nomeia linha fora do quadro. Era
advertência só porque a sequência não se corrigia; agora se corrige no mesmo ato.

### T-014 — Orçamento de consulta

Prévia e ato leem os acréscimos e as sequências do Perfil uma vez cada; o custo cresce com o número de
recortes do Perfil (no máximo algumas linhas do quadro), e não com o de acréscimos, de posições ou de
pessoas na ordem (SC-3005).
