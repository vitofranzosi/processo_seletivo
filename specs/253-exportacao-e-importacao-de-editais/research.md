# Pesquisa e decisões: exportar e importar Editais (253)

O diagnóstico, as alternativas e a prova de conceito estão no [estudo de 30/12](../../doc/estudo-exportacao-importacao-de-editais-2026-12-30.md). Aqui ficam as decisões de desenho.

### D-001 — O arquivo leva o conteúdo canônico, e a importação é mais uma origem de `copiar_conteudo`

A alternativa D do estudo. O conteúdo publicado já tem versão declarada e conversão para a frente (`elevar`), e três origens já gravam por `copiar_conteudo`. Um segundo contrato exigiria tradução nos dois sentidos, e o da `183` não leva a Classificação.

### D-002 — O conteúdo vai fiel, e o destino é quem descarta

O arquivo leva o conteúdo como publicado, com a identificação, o contato e a extração do sorteio. Quem não os aplica é a rotina de cópia, como já faz. O ganho: o resumo do conteúdo no arquivo é o `content_hash` da versão publicada na origem, e o mesmo valor fica nos dois registros de trilha.

O custo é de linguagem: a tela não pode dizer que essas coisas "não vão". Ela diz que estão no arquivo e não são aplicadas (FR-15703).

### D-003 — Zip com três partes, e os anexos pelo resumo

`manifesto.json`, `conteudo.json` e `anexos/<sha256>`. O nome do anexo dentro do zip é o resumo dos bytes: não há caminho que o remetente escolha, e a conferência de integridade é o próprio nome. A extensão é `.gps`.

### D-004 — Conferir e importar na mesma página

A `183` devolve o arquivo ao servidor num campo oculto, porque nada fica guardado entre os dois passos — decisão daquela spec —, e por isso o limita a 1 MiB. Um arquivo com anexos não cabe ali.

Guardar o arquivo no servidor entre os passos foi recusado na `183` e continua recusado. A saída: a conferência é desenhada **dentro do mesmo formulário** em que o arquivo foi escolhido, sem recarregar a página, e o botão de importar reenvia o formulário, com o arquivo. O servidor confere que o arquivo recebido é o conferido, pelo resumo preso ao vínculo assinado.

Sem script, a conferência vem em página inteira e pede o mesmo arquivo de novo. É mais um passo, e a garantia é a mesma.

### D-005 — Os recursos da instalação viajam como indicadores, em lista fechada

Sim ou não para cada recurso que muda o comportamento de um Edital, e os nomes das fontes de sorteio, que já são vocabulário público. Lista fechada no código, conferida contra `contracts/arquivo.md`: chave nova não entra por configuração.

Quem classifica a diferença é o destino, olhando o conteúdo do arquivo: a verificação por vídeo só interessa ao Edital que tem Etapa com vídeo. O arquivo antigo, sem os indicadores, é dito como "não foi possível comparar" (FR-15744).

### D-006 — "O que mudou" compara resumos por item, guardados no registro da importação

Para dizer o que mudou é preciso lembrar como o rascunho estava. Guardar o conteúdo importado seria a segunda cópia da norma que a `183` recusou (FR-8513).

O registro guarda, para cada item de cada parte, só um resumo: o SHA-256 do item como ficou no rascunho **ao fim da importação**. Na Revisão, o GPS tira o mesmo resumo do rascunho de agora e compara por identidade. São cerca de 150 pares por Edital, alguns kB.

Duas consequências boas de comparar com o rascunho importado, e não com o arquivo:

- as identidades já são as do destino, e as telas da composição as preservam: não há mapa a manter;
- o que a importação não aplica nunca aparece como alteração (FR-15761).

A comparação não diz o valor de antes: diz quantos itens mudaram em cada parte. Dizer o valor pediria guardá-lo.

### D-007 — O que existia depois da publicação é lido pela interface, e não por `editais`

A agenda, a orientação de atendimento, o texto para depois da vaga e a definição da formalização moram em apps que dependem de `editais`. Ler esses apps de dentro de `editais` inverteria a dependência. Quem os lê é a camada de interface, que já compõe os apps, e entrega ao comando de exportação uma estrutura de indicadores. O comando confere a forma e grava.

### D-008 — A cópia dos anexos recebe de onde vêm os bytes

`_copiar_anexos` buscava os bytes em `ArtefatoAnexo`, no mesmo banco. Passa a receber uma função que devolve os bytes e os dados de cada anexo. O padrão é a de sempre; a importação passa a do arquivo. É a única mudança em código que as outras origens usam.

### D-009 — Sem substituição de rascunho

As outras três origens aceitam substituir um rascunho com conteúdo, com confirmação. O usuário decidiu que esta não: só rascunho vazio. Quem quiser substituir esvazia o rascunho por outro caminho, ou cria outro Edital.

### D-010 — Exportar é POST, e a página fica

Baixar grava evento de trilha, e por isso é POST com a proteção de sempre. A resposta é o arquivo; a página de exportar continua aberta, e é ela que diz como usar o arquivo na outra instalação.

### D-011 — Os limites

| Limite | Valor | De onde |
|---|---|---|
| Arquivo | 32 MiB | cabe nos 60 MB que o proxy da gestão já aceita |
| Total descomprimido | 64 MiB | o dobro do arquivo: PDF quase não comprime |
| Conteúdo | 4 MiB | o maior modelo do GPS tem 0,1 MiB |
| Manifesto | 256 KiB | |
| Cada anexo | `EDITAL_ANEXOS_LIMITE_BYTES` | o limite de quem anexa pela tela |
| Anexos | 40 | |

A leitura de cada item para no limite: o tamanho declarado no zip não é confiado.

### D-013 — A fonte do sorteio que o destino não tem é escolhida ao importar

Achado da implementação. O estudo e o protótipo diziam que a fonte ausente "impede a submissão": o Edital entraria, e a pessoa trocaria a fonte na etapa Classificação. Não é possível. O rascunho recusa fonte que a instalação não consulta (`046`, FR-757), justamente para que a fonte de demonstração não chegue a um Edital de produção por reaproveitamento.

Como quem ensaia o sorteio em homologação usa a fonte de demonstração, sem tratar isso o caso central da feature não importaria. Três saídas foram pesadas:

| Saída | Por que não |
|---|---|
| Recusar o arquivo e mandar retificar a fonte na origem | Obrigaria a retificar um certame já ensaiado só para poder exportá-lo, e o que se exportaria não seria mais o que foi ensaiado |
| Gravar o método sem fonte, como se faz com a extração | O rascunho não aceita método sem fonte válida; mudar isso mexeria na regra da `046` |
| **Pedir a fonte na conferência** | — |

A pessoa escolhe a fonte deste Edital entre as que a instalação oferece, e a importação troca só esse campo. É a única coisa que a importação grava diferente do arquivo, e fica no registro (`fonte_trocada`) e na faixa de origem da composição. A escolha entra no vínculo assinado: confirmar com outra fonte é outra conferência.

### D-014 — O lembrete na página do Edital custa uma consulta

O que a origem tinha configurado depois de publicar só é útil **depois** que o destino publica, e a página do Edital publicado é onde a pessoa está nessa hora. Lê-lo é uma consulta à trilha, por página, que não cresce com nada. O teto de consultas do Centro na convocação estava no medido, sem folga, e subiu de 185 para 186.

Pesado contra: deixar a lista só na composição, que some na publicação — justamente quando ela passa a servir.

### D-015 — A ordem dos itens se compara à parte, e o número de ordem não entra no resumo

Achado da revisão de código do PR. O resumo de cada item levava o `order`, e as telas da composição renumeram ao gravar: salvar a etapa Inscrição sem mudar nada aparecia como sete documentos alterados, e retirar o segundo de sete, como cinco alterados e um retirado.

O resumo do item deixou de levar o `order`. O retrato passou a guardar, além dos resumos, a sequência das identidades de cada parte em que a ordem é decisão de quem compõe — Cronograma, Etapas, barema, Classificação, documentos e anexos —, dentro do grupo em que ela vale: os critérios de uma Etapa, os marcos de um Perfil. Mudou a ordem se os itens que continuam no grupo estão em outra sequência, e a Revisão diz "ordem alterada". São identidades do destino, e nenhum valor do Edital (FR-15762).

Pesado contra: trocar o número pela posição no resumo. Resolvia a renumeração e não a retirada, porque a posição dos seguintes muda do mesmo jeito.

### D-012 — A recusa por versão mais nova é na leitura

`elevar` deixa passar intacto o conteúdo de versão que não conhece, para ser recusado na publicação. Entre instalações isso seria importar um Edital com regras que o destino ignora. A leitura do arquivo compara a versão antes de tudo.
