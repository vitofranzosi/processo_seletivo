# Research: Reprogramar o Cronograma

Medições e código de 29/12/2026. As decisões do usuário estão na spec; aqui, as técnicas.

### D-001 — Recalcular depois de importar, no rascunho

A importação grava as datas do arquivo e, se for o caso, leva à tela. **Por quê**: a mesma tela serve às cinco origens, e a correção de uma data errada do PDF acontece na prévia. **Descartado**: deslocar dentro da tradução do arquivo, que criaria uma segunda prévia. **Preço**: o rascunho guarda as datas antigas entre as duas telas; se a pessoa parar ali, os avisos de hoje continuam, e o FR-14620 lembra.

### D-002 — A gravação recebe a data final de cada Evento

E não a partida com o número de dias. **Por quê**: a prévia é editável, então a conta sozinha não descreve o que se grava. O servidor lê do rascunho a hora e tudo o mais, e do formulário só as datas. **Descartado**: assinar a prévia, como na importação: lá o arquivo não está no banco; aqui a revisão do Edital basta.

### D-003 — Suspeita é distância dos dois vizinhos

Mais de 180 dias do Evento anterior **e** do seguinte, na ordem do Cronograma. Na ponta, valem os dois mais próximos: com um só, a "Publicação do edital" do 28/2026, que está certa, seria acusada por causa da linha errada ao lado. Aplicada aos 15 Editais do estudo e às oito extrações, acusa os dois erros do 28/2026 e nada mais. **Descartado**: "começa antes do anterior", que acusaria o 58/2026, cujas turmas alternam agosto e outubro sem erro nenhum.

### D-004 — O ajuste manual se reconhece por comparação

O formulário leva a partida com que a prévia foi calculada. O servidor refaz a conta e compara: o que difere foi mudado à mão. Sem marca escondida que o navegador possa perder, e sem JavaScript.

### D-005 — Retomada pelo rascunho local que já existe (postergada)

**Revisão de 29/12.** Ao implementar, o reaproveitamento não se mostrou direto: `rascunho.js` apaga uma chave por página, a da etapa salva, e a da tela nova ficaria guardada depois de gravar ou cancelar, oferecendo uma prévia vencida. Resolver exigiria mudar o script que protege toda a composição. Fica para depois.

`rascunho.js` guarda por 24 horas, oferece e devolve ao servidor, que remonta a tela. A tela nova só declara uma chave própria. **Descartado**: gravar a prévia no banco, que criaria tabela e prazo de descarte para um trabalho de minutos. **Limite**: vale no mesmo navegador; em outro, o que fica é a escolha feita na importação.

### D-006 — O registro mora na trilha, com o antes e o depois

A tela grava e registra na mesma transação, sem tocar em `gravar_aplicacao` (`051`), cujo nome de operação a Revisão lê como "aplicar a todos". **Por quê o antes**: a 1B precisa saber que datas o texto pode ainda citar, e o rascunho já não as tem.

### D-007 — A 1B procura o que saiu, e não tudo o que parece data

O alvo são as datas e os anos que estavam no Cronograma e deixaram de estar. Medido nas oito extrações: trechos em seis Editais, e as citações de norma ignoradas nos demais. **Risco**: o filtro foi ajustado na mesma amostra. A tarefa da 1B o prova em Editais que não entraram nela.

### D-008 — "Já conferi" é um registro por trecho

A marca leva o lugar e o resumo do trecho. Mudou o texto, muda o resumo, e a ocorrência volta. É a forma da marca da importação (`183`). **Descartado**: uma marca só para o Edital inteiro, que esconderia o trecho novo.

### D-009 — O que mais tem data num rascunho

| Campo | Existe no rascunho? | O que acontece |
|---|---|---|
| Início e término dos Eventos, inclusive os das publicações próprias | Sim | Andam |
| Extração do sorteio, no Edital ou no marco | Sim, se declarada | Não anda; a prévia mostra. A submissão já recusa a extração anterior ao fim das inscrições |
| Vigência da Regra Normativa | Sim | Não anda: é da norma |
| Validade e prazo de recurso do marco | Sim | São durações, e não datas |
| Agenda da Etapa: dias, janelas, horários | **Não** | Só se configura sobre a versão publicada (`comissoes/domain/etapas.py:32`). Nada a mover |
| Comissão, distribuição, convocação, formalização | Não | Nascem depois da publicação |

### D-010 — O cálculo muda de casa, e não de regra

**Revisão de 29/12: nem de casa.** `referencia.deslocar` já é pública e recebe só os Eventos; a reprogramação a chama como está. Mudá-la de arquivo não daria nada a quem usa e arriscaria o resumo dos modelos já aplicados, que depende do resultado byte a byte.

### D-011 — O que a Frente 2 pediria, e por que não está aqui

O estudo recomenda, para depois, levar junto os Eventos seguintes. Ela aproveitaria o cálculo, a tabela, a gravação e o registro como estão, por causa da D-002, que a Frente 1 já exige. Nenhum parâmetro, campo ou gancho entra por ela.

### D-012 — A gravação é a do passo Cronograma, sem extrair nada dela

A primeira versão do plano (T005) compartilharia a montagem das coleções entre a composição e a tela. Três caminhos:

| Caminho | Problema |
|---|---|
| Extrair a montagem de `_gravar_etapa` | Mexe na rotina por onde passa toda gravação do rascunho |
| Montar outra igual na tela | A próxima coleção nova entraria numa e não na outra, e `replace_draft` apaga calado o que não chega |
| **Chamar `_gravar_etapa` no passo "cronograma"** | Nenhum: para ela, é alguém que digitou as datas nos cartões |

A tela entrega os Eventos persistidos com só as datas trocadas. **A prova** compara o banco inteiro, linha a linha, antes e depois, nos seis modelos do GPS, em sete extrações reais, num derivado de modelo da instituição, num reaproveitado e num composto à mão.
