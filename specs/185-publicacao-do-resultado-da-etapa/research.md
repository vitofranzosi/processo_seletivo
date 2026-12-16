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

*Revista em 16/12/2026 pela D-009, pela D-010 e pela D-014: quem escolhe o Evento passa a ser quem
elabora, e declarar Não desvincula em vez de remover. O texto abaixo é o da decisão de 11/12.*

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

## Revisão de 16/12/2026 — quem escolhe o Evento

As oito decisões abaixo respondem à revisão registrada no início da [especificação](spec.md). A
auditoria que a motivou, com a reprodução do caso das capturas, está em
[doc/auditoria-publicacoes-da-etapa-e-cronograma-2026-12-16.md](../../doc/auditoria-publicacoes-da-etapa-e-cronograma-2026-12-16.md).
Elas mantêm a D-001 inteira — a marca no Evento, as duas constraints e a referência sem ação na
exclusão — e não pedem migração nem degrau do conteúdo canônico.

## D-009 — A escolha do Evento passa a quem elabora

A revisão de 11/12 misturou duas decisões. **Onde mora o vínculo** — no Evento, com constraint —
estava certo e continua (D-001). **Quem escolhe o Evento** — sempre o GPS, criando — produzia a
duplicação: o passo Cronograma vem antes das Etapas, e quem elabora já cadastrou ali a convocação,
a preliminar, o recurso e a definitiva. Seguir a ordem do compositor duplicava o Cronograma em todos
os casos, e não só no do equívoco.

Para cada papel, o cartão oferece um seletor com os Eventos do Cronograma e a opção **Novo Evento
neste Cronograma**. As duas escolhas gravam a mesma marca, pela mesma gravação que já escrevia nas
duas coleções. É o desenho do período de inscrições, que a D-001 já citava como modelo: o seletor
está no passo que decide, e a marca mora no Evento.

**Alternativas descartadas** (detalhadas no §5 da auditoria): marcar o papel no passo Cronograma,
onde as Etapas ainda não existem; uma taxonomia global de tipos de Evento, que mudaria o conteúdo de
todos os Editais e deduziria o papel do texto, como a D-001 recusou; e detectar a duplicata por
data e descrição, que decide por proximidade de texto.

**A redação anterior**, para o histórico:

- FR-8711, de 11/12: "Ao declarar **Sim**, o GPS deve criar no Cronograma os quatro Eventos da
  publicação própria [...], cada um vinculado à Etapa e ao seu papel. O vínculo é estabelecido
  pelo GPS; quem elabora define os períodos. Nenhum canal pode vincular à Etapa um Evento escolhido
  à mão, nem atribuir o mesmo papel a dois Eventos da mesma Etapa."
- FR-8712, de 11/12: "[...] Declarar **Não**, ou remover a Etapa, em elaboração, remove os Eventos
  vinculados a ela. [...]"
- FR-8713, de 11/12, no último período: "Sem ato dependente, ligar por Retificação cria os quatro
  Eventos com os períodos declarados no mesmo ato, e desligar os remove."
- FR-8700, de 11/12: o rótulo era **Publicar resultado próprio desta etapa**.
- SC-3026, de 11/12: "[...] exatamente os quatro Eventos vinculados, um por papel, criados pelo
  GPS."

## D-010 — Desvincular, nunca excluir

*Decisão do usuário (P-1).* Declarar Não, deixar de ser admitida, remover a Etapa ou trocar o Evento
de um papel retira a marca; o Evento continua no Cronograma, adotado ou criado. Uma regra só para os
dois casos: distinguir o Evento "criado pela Etapa" pediria coluna de origem e migração, e uma
segunda regra que quem elabora precisaria adivinhar. O Evento adotado existia antes da Etapa, e
excluí-lo seria a exclusão inadvertida que as diretrizes vetam.

O custo é a linha que sobra quando a Etapa criou o Evento e depois voltou a Não. A tela paga esse
custo nomeando-o: antes de gravar, o cartão com Eventos associados diz o que o Não fará com eles; depois de
gravar, a etapa diz quais Eventos ficaram sem vínculo e oferece o Cronograma, onde a remoção é ato
explícito e respeita os demais vínculos do Evento (o Evento de execução de uma Etapa, o período de
inscrições e a regra do CPF coincidente continuam impedindo a remoção, como antes).

**No Cronograma, o Evento associado não se remove sozinho.** Com o rascunho incompleto gravável
(D-015), a remoção isolada deixaria a Etapa com um papel vazio sem que ninguém a tivesse
desvinculado. A remoção é recusada na gravação do passo, com a frase que diz onde trocar o Evento —
e o cartão continua sem lixeira. A API, que substitui o rascunho inteiro, declara o conteúdo que
quer; o papel que ela deixar vazio é recusado na publicação.

## D-011 — Orientação permanente sobre recursos, sem heurística

*Decisão do usuário (P-4).* Junto ao prazo de recurso, o cartão diz, em voz discreta:
«Os recursos contra o resultado preliminar desta etapa são recebidos e julgados pelo fluxo de
recursos do GPS. Não é necessário cadastrar uma etapa de avaliação adicional para analisar esses
recursos.»

A heurística da auditoria — duas Etapas decisórias restritas na mesma Modalidade, a segunda depois
da primeira — foi **recusada como gatilho**: ela dispara em casos legítimos, como análise
documental seguida de entrevista. A investigação não achou sinal mais forte que não dependa do nome
da Etapa, e o nome não fundamenta regra. Por isso não há aviso contextual, nem bloqueio, nem
repetição na revisão do Edital. A orientação mora dentro do grupo **Recursos administrativos**, que
aparece só com Sim, e por isso não acompanha Etapa que não tem prazo de recurso próprio.

É a única frase visível do cartão da Etapa. O guardião `test_medida_dos_campos` proíbe ajuda visível
(`class="ajuda"`) nos cartões do assistente, porque explicação conceitual repetida por cartão disputa
a leitura com os dados; o conceito da publicação própria — adotar, criar, desvincular — foi para o
"Como preencher estes campos" da etapa, como ele pede. A orientação sobre recursos fica no cartão
por decisão do usuário, com classe própria (`orientacao-do-recurso`), e o teste da composição confere
que ela só existe dentro do grupo do recurso, uma vez por cartão.

## D-012 — Uma Etapa por Evento

*Decisão do usuário (P-2), depois da investigação.* O pedido era separar duas perguntas: (a) uma
linha do Cronograma servir a duas Etapas e (b) um ato de publicação consolidar duas Etapas.

A busca percorreu as specs 163 a 167, 185 e 188, os testes, as sementes, os cenários de treinamento,
o estudo da verificação da autodeclaração (`doc/estudo-verificacao-da-autodeclaracao-2026-11-13/`)
e os PDFs da amostra. O que apareceu:

| Evidência | Linha compartilhada | Ato consolidado | Leitura |
|---|---|---|---|
| Edital 173/2025, Anexo II, linhas 7 a 11: "dos candidatos PPIQ e PcD" (`tests/importacao/arquivos/e173.json`, ev-07 a ev-11) | sim | — | O corpo só regula a entrevista de negros (10.1); para PcD exige o laudo na inscrição. A própria importação registra a divergência. |
| Edital 46/2026: resultado e recurso "da análise da documentação de cotas e da entrevista" | sim | sim | O Edital declara uma Etapa só, "comprovação da condição de cotista", com uma lista ACEITO/RECUSADO. |
| Editais 28, 35 e 57/2026 e 149/2024: entrevista de pretos e pardos e análise documental de indígenas nas mesmas linhas, "listagem geral" | sim, dentro de PPI | sim, dentro de PPI | A análise de indígenas é Documento Exigido e conferência, e não Etapa (spec 164). PcD não tem data no Cronograma. |
| Quickstart da 185 e testes da divulgação | não | não | PPI e PcD com Eventos próprios. |

Nenhum Edital da amostra tem duas Etapas de verificação com procedimentos próprios e regulados que
dividam convocação, preliminar, recurso e definitiva. Os casos reais de linha compartilhada cabem
numa Etapa só, restrita a várias Modalidades, o que a 164 já admite ("tira cada inscrição da reserva
da **sua** Modalidade declarada"). O modelo fica: a marca aponta uma Etapa, e o ato é por Etapa. O
seletor de um papel não oferece o Evento já associado a outra Etapa, e a gravação recusa a segunda
marca, que o modelo nem representa — o Evento tem uma marca só. Se a demanda aparecer no uso, é
ampliação de domínio, com tabela de associação e consolidação do ato, para decisão do usuário.

## D-013 — A Retificação escolhe pela mesma regra

*Decisão do usuário (P-3).* A composição e a Retificação não podem ter comportamentos
conceitualmente diferentes. Na Retificação, a linha **Publicações próprias da etapa** escolhe a Etapa
e, para cada papel, um Evento do Cronograma vigente ou **Novo Evento**, com os mesmos rótulos, as
mesmas exclusões e a mesma ordem da composição. O Evento já associado aparece com o papel e a
Etapa no rótulo: escolhê-lo para outro papel da mesma Etapa é a troca que a composição também faz
numa gravação; escolhê-lo para outra Etapa é recusado, salvo se a dona o solta no mesmo ato. O
Evento que o próprio ato remove do Edital é recusado na linha. Adotar emite `REPLACE` da marca no Evento existente;
criar continua emitindo o `ADD` do Evento inteiro, já marcado; desligar, remover a Etapa ou trocar
o Evento emite `REPLACE` da marca para `null` — o Evento fica, e a conferência diz "deixa de ser
associado; continua no Cronograma".

**A marca continua derivada** no contrato de mutabilidade: ela não aparece como campo do Evento na
tela, e quem a escreve é o ato sobre a Etapa. Para a gramática da Retificação, ela passa a ser
endereçável e conferida em outro lugar, como o `scheduleEventId` da Etapa já é: a coerência é a da
publicação (`_coerencia_da_publicacao_propria`), e a guarda da FR-8713 passa a comparar, além da
declaração, o mapa de papéis de cada Etapa — trocar o Evento de um papel depois de ato dependente
mudaria o prazo que o regeu. Com ato dependente, só as datas dos Eventos associados se retificam,
como antes. Versões publicadas não se reescrevem.

## D-014 — O Evento criado entra na posição da data

O Evento criado pela Etapa nascia com `order` depois do último, e o PDF imprime o Cronograma pela
posição (`eventos_no_documento`): quem não reordenasse publicava a convocação depois do resultado
definitivo. A regra da 144 é que nada se reordena sem o gesto (FR-5124), e a ordenação é estável
(FR-5122). As duas se mantêm: o Evento criado entra **antes do primeiro Evento que começa depois
dele**, e os demais não mudam de posição entre si. Num Cronograma já em ordem, o resultado é a ordem
cronológica; num ordenado à mão, a ordem manual fica. Vale na composição e na Retificação. O
seletor oferece os Eventos em ordem cronológica, e não pela posição, porque escolher um papel é
procurar uma data.

## D-015 — O rascunho incompleto grava; a publicação exige os quatro

*Decisão do usuário (P-6).* Sim e Não continuam, e os quatro papéis continuam obrigatórios. O que
muda é **quando** a falta é recusada. A D-002 recusava já na gravação do rascunho a Etapa com Sim a
que faltasse Evento; com a escolha nas mãos de quem elabora, isso impediria gravar o passo para
ir ao Cronograma cadastrar o Evento que falta — exatamente o que **Salvar e editar o cronograma**
existe para fazer. A conferência de `problemas_da_publicacao_propria` se divide: a gravação recusa
o que é incoerente (marca de forma inválida, marca órfã, papel repetido, Evento de outra função
estrutural); a publicação recusa também o papel que falta, como antes. O cartão mostra a falta ao
lado do seletor, como aviso, lendo o mesmo achado da conferência da publicação.

A ordem fora do lugar continua impeditivo da publicação e aviso no rascunho, pela razão da D-002 —
datas provisórias. A mensagem passa a nomear o primeiro par de períodos que a viola.

## D-016 — Os Eventos oferecidos, e os rascunhos já duplicados

**Um Evento, uma função estrutural.** O seletor de um papel não oferece o período de inscrições, o
Evento de execução de qualquer Etapa nem o Evento associado a outra Etapa ou a outro papel; o
Evento cancelado também não, salvo o já escolhido. A gravação confere as três primeiras exclusões
contra o próprio conteúdo, por qualquer canal — e a da tela da composição recusa também o cancelado
que o POST trouxer (revisão de código do PR #611) —, porque cada uma dessas funções é lida por um ato
diferente — abrir inscrições, distribuir a avaliação, abrir o recurso — e um mesmo Evento com duas
delas faria um ato ler a data do outro. Os Eventos da regra do CPF coincidente (182) **não** saem
da lista: a regra é configurada depois, no passo Inscrição, e a escolha dela é de outra feature;
registra-se como limitação.

**Concorrência.** A gravação continua sob a revisão do Edital (`expected_revision`); duas abas que
escolham Eventos diferentes para o mesmo papel produzem uma recusa de conflito na segunda, como em
qualquer passo.

**Rascunhos com Eventos duplicados** (*decisão do usuário, P-5*). Nada se funde, exclui, desvincula
ou corrige sozinho, e nenhuma correspondência se presume por nome, descrição ou data. O cartão
mostra os Eventos associados — os que o GPS criou antes da revisão aparecem escolhidos —, e quem
elabora troca cada um pelo que cadastrou; o anterior fica no Cronograma, com a orientação de
removê-lo lá. O diagnóstico administrativo foi avaliado e **não** entra como funcionalidade: sem
coluna de origem, a correspondência inequívoca não existe — o par "Evento do GPS × Evento cadastrado
à mão" só se reconhece por data ou texto, que é indício. Para a equipe medir o alcance antes de
decidir, o [roteiro](quickstart.md) traz uma consulta somente leitura que lista os rascunhos com
Eventos associados e o indício, sem nada gravar. Editais publicados ficam intactos.
