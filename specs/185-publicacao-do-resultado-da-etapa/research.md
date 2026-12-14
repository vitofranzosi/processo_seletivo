# Pesquisa técnica — Publicação do resultado da Etapa

## Convocação anterior à verificação

Usar a relação congelada do ato da agenda da Etapa como fonte da convocação. A agenda já
congela horários individualizados e produz documento. A divulgação da convocação deve apontar
para a Etapa e o ato de agenda vigente. A implementação deverá conferir que a relação pública
usa a projeção minimizada desta spec e expõe somente os dados de comparecimento aprovados.
Uma lista mantida à parte criaria duas fontes para o mesmo conjunto de convocados.

Referência: [publicação da agenda](../../backend/processo_seletivo/agendamento/application/publicar.py).

## Resultado próprio

Criar cadeia em `divulgacao` por Edital e Etapa, reutilizando os padrões de prévia assinada,
transação, idempotência, autoridade, trilha e PDF/A da publicação de inscrições. O
`PublicacaoResultado` atual cita um ato de ordenação e usa os eixos de um marco. Tornar essa
referência opcional misturaria duas identidades e mudaria garantias dos consumidores atuais.

Referências: [divulgação do marco](../../backend/processo_seletivo/divulgacao/application/publicar.py),
[publicação de inscrições](../../backend/processo_seletivo/divulgacao/application/inscricoes.py).

## Recurso da preliminar

Ampliar a resolução da origem pública do resultado por inscrição e Etapa. Quando a publicação
própria rege a Etapa, a preliminar da verificação ancora o recurso, inclusive antes de qualquer
marco classificatório. Aplicar as regras existentes de autorização do titular, tempestividade,
impedimento, julgamento, reavaliação e sucessão. Reusar a contagem a partir da divulgação efetiva
e preservar a janela já aberta quando sair um marco. Um segundo fluxo de julgamento duplicaria
estados e permitiria decisões concorrentes sobre o mesmo desfecho.

Em `recursos/application/interpor.py`, selecionar o resultado exato incluído na preliminar
para prazo e interposição. O seletor de resultados do portal hoje libera por Etapa e consulta
o resultado operacional vigente. Para publicação própria, a lista e o desfecho divulgado no
portal devem partir da linha congelada, enquanto a decisão do recurso aparece individualmente.
Reaproveitar `recursos_pendentes_da_etapa` e `reavaliacoes_pendentes` para aferir a definitiva.

## Definitiva e consumo

Resolver a definitiva vigente a partir da cadeia publicada. O ato dependente deve conferir se
a Etapa integra o alcance e o horizonte da operação, ler os desfechos congelados e citar a
publicação que consumiu. Uma sucessora afeta novas operações. Publicações e ordens anteriores
continuam reproduzíveis pelas referências originais. A dependência fica nos comandos de emissão
e convocação, com a mesma aferição disponível às telas. Uma trava global impediria recortes
cuja classificação independe da verificação.

Aplicar a guarda na emissão da ordem, na publicação de ordens já emitidas e na convocação
individual e em lote. A retirada condiciona a reserva. Quando a regra publicada prevê
eliminação, aferir também o efeito na ampla. Ao consumir uma definitiva sucessora, reavaliar
a vigência da base dos atos novos.

Referência: [cálculo da ordem](../../backend/processo_seletivo/classificacao/application/calculo.py).

## Concorrência e dados públicos

Conferir edição, publicação e atos dependentes sob a trava do Processo usada nos comandos
normativos. A prévia deve identificar a versão normativa, a fonte de convocação, os resultados
vigentes e o predecessor. Proteger os novos registros publicados com gatilho e ausência de
privilégio de atualização e exclusão. A projeção pública usa protocolo, Perfil e desfecho ou
orientação de comparecimento. O detalhe do recurso permanece sob autorização individual.

## Revisão de 11/12/2026 — o regime da publicação própria

As cinco decisões abaixo respondem à revisão registrada no início da [especificação](spec.md).
Elas substituem o desenho anterior, em que a Etapa guardava num campo JSON os identificadores de
quatro Eventos escolhidos à mão.

## D-001 — O vínculo é marca do Evento

Cada Evento do Cronograma pode levar a Etapa e o papel que cumpre na publicação própria dela:
convocação, preliminar, recurso ou definitiva. A Etapa declara só **Sim** ou **Não**, e o mapa
de papéis é lido dos Eventos (FR-8711).

É o desenho que o período de inscrições já tem: a marca mora no Evento, e não num campo de
outro objeto, porque o pertencimento é da estrutura e a unicidade cabe numa constraint. Duas
constraints o garantem: a marca é inteira (Etapa e papel juntos, ou nenhum) e um papel por
Etapa. A referência à Etapa é chave estrangeira, como a da Etapa ao Evento; ela não age na
exclusão (`DO_NOTHING`), porque o rascunho apaga e recria Etapas com as mesmas identidades na
mesma transação, e a constraint do PostgreSQL, adiada, confere no fim.

Alternativa descartada: guardar os quatro identificadores na Etapa, como fazia o desenho anterior.
Era um segundo lugar para a mesma relação, sem integridade referencial, e qualquer Evento podia
ser apontado. Outra descartada: inferir o papel pelo `type` do Evento, que é texto livre — seria
decidir um prazo de recurso lendo o que alguém digitou.

## D-002 — Os Eventos nascem da Etapa, e o Cronograma os preserva

Na composição, a gravação das Etapas escreve em duas coleções, como a de Inscrição já faz com o
período. Para cada Etapa com **Sim**, o cartão mostra os quatro períodos; ao gravar, o GPS
reaproveita o Evento que já tem aquela marca ou cria um, com tipo e descrição compostos pelo
papel e pelo nome da Etapa, e grava os períodos digitados. Tipo, local, visibilidade e posição
de um Evento que já existia não são reescritos: quem os ajustou no Cronograma continua com o
ajuste. A descrição composta pelo GPS acompanha o nome da Etapa; a que alguém reescreveu fica. Declarar **Não**, deixar de ser admitida ou remover a Etapa remove os
Eventos dela (FR-8712).

No Cronograma, os Eventos vinculados aparecem com a Etapa a que pertencem, editáveis nas datas e
no local, sem botão de remover; a marca viaja entre os passos pela mesma fusão que preserva o
período de inscrições. O domínio recusa, já na gravação do rascunho, marca órfã, papel
repetido e Etapa com **Sim** a que falte Evento de algum papel; a recusa se ancora no período que
falta, no cartão da Etapa. A ordem entre os períodos continua conferida na publicação, como no
desenho anterior, porque o rascunho admite datas provisórias.

## D-003 — Atos dependentes valem para os dois sentidos

Mudar o regime muda de onde sai o prazo de recurso do resultado da Etapa e se a classificação
espera a definitiva. Por isso a recusa da FR-8713 vale para ligar e para desligar, e alcança
todo ato que já se apoiou no regime vigente:

- publicação do resultado de um marco que lê a Etapa — pelo critério de
  `efeito.etapas_lidas_pelo_marco`, o mesmo que decide quem vê o resultado pela publicação;
- ordem de classificação emitida para marco que lê a Etapa, incluída a ordem do sorteio cuja
  Etapa de habilitação é ela;
- relação de habilitados para sorteio publicada para marco cuja habilitação é a Etapa;
- recurso interposto contra resultado da Etapa;
- publicação das inscrições (148) que cita a Etapa;
- publicação própria da Etapa (o que já era recusado ao desligar).

A conferência lê o conteúdo base da Retificação, porque é nele que os atos foram praticados. Ela
roda na gravação e na publicação do ato, pela mesma função de `retificacoes.py`.

## D-004 — Fora do recorte, a tela descarta e o domínio recusa

A opção fica no bloco que a folha esconde quando a forma é pontuada ou o alcance é de todas as
inscrições, pela regra do `:has` que já governa os campos dependentes. Esconder não é descartar:
a leitura do formulário só aceita **Sim** de Etapa decisória e restrita, e, sem ele, remove os
Eventos vinculados. A API, que não passa pela tela, continua recusada por `validate_stage`.

## D-006 — O mapa do Edital pergunta à tela de publicação

O teste pela tela de 11/12/2026 mostrou que o mapa do Edital (127) dizia "Avaliação: não se aplica"
e "nenhum ato do GPS depende do resultado" das verificações, e que quem publica lia "nenhuma ação é
sua" com a preliminar pronta. A expectativa da Etapa vinha só dos marcos de classificação.

A Etapa que declara publicação própria passa a ser esperada pela própria declaração: os atos dela
leem o resultado. As providências de publicar seguem a regra do mapa — leitura, e não motor —:
a situação sai de `divulgacao.application.etapas.preparar`, a mesma função que decide a tela de
publicação. Sem recusa, a publicação é pendente para quem publica; com prazo em curso ou recurso por
concluir, aguarda, com a data ou a razão; sem convocação ou com resultado pendente, vem depois, e a
presidência já vê o que fazer pela distribuição. A providência mora na fase de Avaliação, porque o
resultado é da Etapa, e não de um marco. A publicação própria não puxa as Etapas anteriores para a
expectativa: nada indica que elas filtrem quem chega à verificação.

## D-005 — Migração nova, sem reescrever a anterior

A migração `editais/0035` do PR já pode estar aplicada em bancos de desenvolvimento. A revisão
acrescenta a `0036`, que acrescenta a marca ao Evento, converte o JSON dos rascunhos que já
declaravam **Sim** — marcando os quatro Eventos que ele apontava, ou voltando a Etapa a **Não**
quando o JSON não fechava os quatro papéis — e só então retira o campo `cronograma_do_resultado`.
Nenhum Edital publicado antes do PR tem marca, e nenhum rascunho anterior ao PR declara **Sim**
(FR-8714).

## D-007 — A lista pública da Etapa traz o desfecho de cada protocolo

*Decisão do usuário em 11/12/2026, depois da análise crítica do PR #598.*

**Pergunta.** A preliminar e a definitiva da Etapa publicam, por protocolo, quem segue apenas na
ampla concorrência e quem foi eliminado. A homologação das inscrições (148) publica protocolo e
nome, e por isso o protocolo leva ao nome. Numa verificação PPI ou PcD, "Segue apenas na ampla
concorrência" diz que a autodeclaração ou a condição não foi confirmada — dado sensível (LGPD,
art. 11). A regra de divulgação vigente desde a 017, retomada na decisão 10 da 148, é outra:
contar os eliminados, sem nomeá-los, e publicá-los nominalmente é escolha institucional.

**Decisão.** A lista fica como está: *protocolo · Perfil · desfecho*, com os três desfechos —
"Permanece na reserva", "Segue apenas na ampla concorrência" e "Eliminada do processo seletivo"
(FR-8704). É a escolha
institucional que a 148 reservava, feita para o resultado da verificação; ela não muda a regra da
017 nem a das listas da 148, que continuam contando os indeferidos e os eliminados.

**O que continua fora da lista** (FR-8710): parecer, motivo individual, laudo, condição de
deficiência e documento comprobatório. Eles ficam no acompanhamento autenticado do titular e na
gestão, sob a permissão de quem avalia e julga.

**Por que se registra.** Sem o registro, a exposição seria efeito do desenho, e o Princípio V não
deixa comportamento acidental virar regra. A avaliação de LGPD que o Princípio III pede para esta
publicação — finalidade, base legal e necessidade de nomear o desfecho negativo — é da instituição,
e não foi feita nesta spec: a decisão acima é do produto, e não substitui essa avaliação.

**Consequência para quem mudar isto.** Passar a contar, em vez de listar, os desfechos negativos é
mudança de FR-8710 e desta decisão, e alcança o PDF, a página pública e a prévia da gestão, que
compõem a mesma lista (`divulgacao/application/etapas.py`, `DESFECHOS`).

## D-008 — A correção da preliminar não reabre o prazo para todos

*Decisão do usuário em 11/12/2026.* A interposição lia o prazo da preliminar **mais recente** com o
resultado da inscrição, e a correção reabria o recurso para todos. Passa a ler a **primeira**: o
resultado que a correção publica pela primeira vez — desfecho alterado, resultado refeito ou
inscrição acrescentada — tem o prazo dela; o que ela só republica guarda o prazo original. A linha
publicada já guarda o resultado, e a regra não pede coluna nova.
O documento, a página pública e a prévia da correção dizem que o prazo vale só para as inscrições
cujo resultado ela alterou: sem isso, quem nada mudou lê o prazo aberto, recorre e é recusado.

*Pendente, por ora sem efeito no candidato:* a correção que não publica resultado novo ainda grava
e anuncia um prazo próprio, que não vale para ninguém, e a definitiva espera por ele.
