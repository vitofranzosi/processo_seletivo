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

### D-012 — A recusa por versão mais nova é na leitura

`elevar` deixa passar intacto o conteúdo de versão que não conhece, para ser recusado na publicação. Entre instalações isso seria importar um Edital com regras que o destino ignora. A leitura do arquivo compara a versão antes de tudo.
