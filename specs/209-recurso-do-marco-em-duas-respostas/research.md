# Research: O recurso do marco em duas respostas

As decisões desta feature e o que foi lido para tomá-las. As premissas vêm do
[achado de 22/12/2026](../../doc/achado-recurso-oferecido-no-silencio-do-marco.md) e das decisões do
usuário no mesmo dia: duas respostas, obrigatórias e sem padrão; a publicação recusa o marco que cala; o
sorteio não decide a resposta; não há produção nem acervo a preservar.

## D-001 — Duas respostas, obrigatórias e sem padrão

**Decisão.** O marco responde "cabe recurso, em N dias corridos" ou "não cabe recurso pelo sistema". A
terceira opção sai da tela. Nenhuma resposta vem marcada.

**Por quê.** A terceira opção tinha o rótulo mais neutro e o efeito mais permissivo, e era o padrão. Um
padrão em qualquer das duas restantes repetiria o defeito com outro sinal: "cabe" por padrão inventaria
um prazo que ninguém escolheu, e "não cabe" por padrão retiraria um direito sem que ninguém decidisse.
Sem padrão, a decisão é de quem elabora — e a forma de seleção não a antecipa: dos modelos de
referência por sorteio, dois admitem recurso e um não.

**A ausência continua existindo no rascunho**, e só nele: é "ainda não respondido". O rascunho pela
metade se grava, como já se grava sem o desfecho do empate no corte; quem cobra é a publicação.

**Alternativa descartada.** Tornar o campo obrigatório no formulário (`required`). Recusaria a gravação
do rascunho pela metade, e a regra do projeto é a contrária — a tela não é a fronteira (Princípio IV).

## D-002 — Nenhum ato publica marco que cala

**Decisão.** A conferência de publicação acusa, como impeditivo, cada marco sem resposta — no Edital e
na Retificação. O código é próprio (`appeal_declaration_required`), a mensagem nomeia o marco e o Perfil,
e o caminho é o da declaração do marco, que a interface já leva ao passo Classificação.

**Por quê nos dois atos.** Os impeditivos que nasceram depois de haver acervo (`ato` de publicação só)
poupam a Retificação porque o Edital antigo "não tem como deixar de ter publicado" o que publicou. Aqui
não há acervo, e a regra única é a mais simples de sustentar: se valesse só no Edital, a Retificação
poderia apagar uma resposta publicada, e seria preciso uma segunda guarda para isso. Com a regra nos dois
atos, o marco publicado em silêncio em homologação ganha a resposta na próxima Retificação — que, pela
D-006, pode ser qualquer das duas.

**O custo, dito.** A próxima Retificação de um Edital de homologação publicado em silêncio precisa
declarar o recurso de cada marco, mesmo que o motivo dela seja outro. É o preço de não conviver com o
silêncio, e a recusa diz onde resolver.

**Onde mora.** `_validar_janela_recursal` ganha o modo que exige a declaração; a gravação do rascunho
continua chamando o modo que a admite ausente. `_coerencia_da_janela_recursal` é quem chama o modo
exigente — a regra continua uma só, como a `026` deixou escrito.

## D-003 — A ausência, na leitura, é "não cabe pelo sistema"

**Decisão.** `admite_recurso` passa a responder `False` para a declaração ausente ou que não é objeto.
Todos os leitores — a interposição, a oferta da ação, o parecer, o encerramento — herdam a resposta de
lá. O estado ausente fica na leitura só como defesa contra conteúdo sem resposta: o de homologação,
publicado antes desta entrega, e o malformado.

**Por quê esta direção, e não a contrária.** O pedido é que recurso sem prazo não seja alcançável por
nenhum caminho. Ler a ausência como "cabe" manteria o caminho aberto para todo conteúdo que escapasse da
validação. Ler como "não cabe" fecha, e põe o sistema de acordo com o documento: o Edital que não diz
uma palavra sobre recurso deixa de oferecer o botão.

**A tensão com o Princípio II, dita.** "Regras atuais não podem substituir regras históricas", e esta
decisão muda a leitura de conteúdo já publicado. Ela só é aceitável pela premissa do usuário: não há
produção, e os Editais publicados em silêncio são de homologação e de demonstração. Com acervo real, a
saída seria elevar a versão canônica e manter a leitura antiga para as versões anteriores. Fica
registrado no plano, em *Complexity Tracking*.

**Sem elevar a versão canônica.** A forma do conteúdo não muda: o campo, os tipos e os valores são os
mesmos. O que muda é o que a publicação aceita e o que a leitura faz da ausência.

**Alternativa descartada.** Migrar os Editais de homologação, gravando "não cabe" neles. Reescreveria
publicação — o que os gatilhos impedem e a Constituição proíbe mesmo em homologação.

## D-004 — Só se interpõe com prazo aberto

**Decisão.** `_janela` recusa quando não há prazo algum para o objeto, e não só quando todos os marcos
negam. A peça nova sempre grava abertura e encerramento.

**Por quê.** Com a D-003, sobra um caso sem prazo: o Resultado de Etapa alcançado por um marco que nega
e por outro que admite mas ainda não divulgou nada. Nenhum prazo corre, e a regra antiga aceitava a
interposição sem prazo. A recusa usa o código de recurso não previsto, com frase própria — "não há prazo
de recurso aberto" —, porque dizer "o Edital nega" seria falso: quando o marco que admite divulgar, o
prazo abre.

**O que não muda.** Os caminhos da publicação própria da Etapa (`185`) e da publicação das inscrições
(`148`) já devolviam prazo ou negativa, e não passam por este ramo.

## D-005 — A declaração de encerramento do prazo deixa de existir

**Decisão.** O resultado definitivo não pede mais a declaração escrita de que "o prazo se encerrou". O
campo sai das duas telas, e o comando recusa a declaração enviada.

**Por quê.** Ela existia para o caso em que o sistema não sabia contar o prazo e ainda assim aceitava
recurso. Depois da D-003 e da D-004, o ato sem prazo computável é o ato contra o qual não cabe recurso
pelo sistema: não há prazo sobre o qual declarar. Onde há prazo, o sistema já o conferia e já recusava a
declaração.

**Recusar, e não ignorar.** É a razão que a `018` já dava: aceitar em silêncio ensinaria a preenchê-la
sempre. O código da recusa continua o mesmo; a frase passa a servir aos dois casos.

**O que fica.** A coluna que guarda a declaração nas publicações já feitas continua lá, com o que foi
gravado.

## D-006 — A Retificação declara qualquer das duas respostas onde o Edital calava

**Decisão.** A guarda que recusava o nascimento de "não admite" por Retificação sai. O nascimento da
declaração continua sendo campo a campo, pela tela que a `048` criou, agora com as duas respostas.

**Por quê.** A razão da guarda era que negar onde o Edital calava "faria a interposição recusar o que
antes era juízo de tempestividade". Depois da D-003, o silêncio já recusa: declarar "não cabe" não tira
nada de ninguém, e só faz o documento dizer o que o sistema aplica. Conceder continua possível, e
continua contando da publicação que divulgou o ato.

**O que não muda.** A Retificação que troca a resposta de um marco com resultado já divulgado não alcança
aquele ato para retirar nem para encurtar (decisão de 28/09, `RC-121`).

## D-007 — O modelo do bolsista ganha a versão 2, com "não cabe"

**Decisão.** `bolsista-por-carta-e-entrevista` ganha `v2.json`: o conteúdo da versão 1, com o marco
declarando que não cabe recurso. A versão 1 não é tocada, e a atual passa a ser a 2.

**Qual das duas respostas é a fiel.** A extração do Edital 47/2025 registra, entre as pendências: "O
edital não prevê fase de recursos nem prazo para recurso contra o resultado (…). Não há evento de recurso
no cronograma." O registro da revisão de domínio, aprovado pelo usuário em 21/12/2026, descreve o modelo
como "sem fase de recurso", e o catálogo repete a frase. O precedente é o modelo da chamada pública, cuja
origem também "não prevê recurso" e que foi lançado com "não admite". A resposta fiel é "não cabe".

**O que fica para o usuário.** O Edital de origem cala, e não nega: o derivado passa a publicar a frase
"Não caberá recurso contra o resultado…", que o 47/2025 não escreve. É a consequência de não haver mais
silêncio, e fica dita no registro da revisão da versão 2, para ser aprovada no merge.

**Como a versão nasce.** Do arquivo da versão 1, e não de uma nova importação: regerar num banco novo
troca todas as identidades do conteúdo sem mudar texto nenhum, e a diferença entre as versões deixaria de
ser legível. A diferença entre `v1.json` e `v2.json` é a declaração do marco e o efeito esperado da
verificação, que na versão 1 conferia justamente a ausência (`"recurso": null`). Os metadados entram
pelo roteiro `scripts/metadados_do_modelo_de_referencia.py`, e a prévia do derivado, por
`scripts/gerar_modelo_de_referencia.py --previa`, num banco descartável.

## D-008 — A demonstração e o treinamento declaram; o acervo de homologação não é migrado

**Decisão.** `seed_demo`, os cenários de treinamento e o banco da validação do CPF coincidente declaram a
resposta em todo marco. O cenário de demonstração da "ausência" some: o estado não é mais publicável.

**Os bancos já semeados.** Não são migrados. Um banco de demonstração antigo continua com os Editais em
silêncio, lidos pela D-003; quem quiser o estado novo semeia de novo.

## D-009 — A unidade deixa de ser pergunta

**Decisão.** A lista "Unidade", que tinha uma opção só, sai do cartão. O prazo é pedido como "Prazo, em
dias corridos", e a unidade continua gravada e publicada.

**Por quê.** Uma lista de uma opção é um controle que recebe foco e não decide nada. A unidade continua
conteúdo publicado pela razão que a `018` deu: a frase do documento a cita, e os Editais já publicados
continuam dizendo em que unidade o prazo deles corria.

## D-010 — As peças já interpostas sem prazo ficam como estão

**Decisão.** A fila, a admissibilidade e o canal do candidato continuam lendo a peça sem prazo gravado
como foi gravada — "sem prazo computável", com a tempestividade no juízo de admissibilidade.

**Por quê.** A peça grava o prazo no ato, de propósito: recalcular na leitura responderia com a norma de
hoje sobre um ato de ontem. O que esta entrega fecha é o nascimento de peças assim, e não a leitura das
que existem.

## O que foi lido

| Assunto | Onde | O que se confirmou |
|---|---|---|
| Os três estados | `recursos/domain/janela.py` | `admite_recurso` é o único ponto que distingue ausência de negativa; os leitores o chamam |
| A interposição | `recursos/application/interpor.py` | `_janela` devolvia `(None, None)` sem janela; `_no_prazo` e `situacao_do_prazo` respondiam "aberto" |
| A publicação | `editais/domain/validation.py`, `editais/domain/perfis.py` | a regra da janela é uma função só, chamada na gravação e na conferência |
| O definitivo | `divulgacao/application/publicar.py`, `interface/conducao_do_marco.py` | a declaração era exigida sempre que o ato não tinha janela computável, inclusive sob a negativa |
| O encerramento | `processos/application/pendencias_do_edital.py` | a advertência do prazo não declarado depende de `admite_recurso` não ser `False` |
| A Retificação | `publicacoes/domain/changes.py`, `interface/retificacao.py` | o nascimento é campo a campo; a guarda da negativa compara antes e depois |
| O modelo do bolsista | extração do Edital 47/2025; registro da revisão | o Edital de origem não prevê recurso; a prosa do registro já dizia "sem fase de recurso" |
| As fixtures | `backend/tests/fixtures/` | os marcos nascem de poucos construtores; a declaração entra neles |
