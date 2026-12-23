# Research: Revisão do não atendimento registrado indevidamente

O que foi lido no código em 23/12/2026, e o desenho que decorre disso. É proposta, até as respostas às
perguntas da [spec](spec.md).

## D-001 — Reabrir a chamada, e não só suceder o desfecho

**Decisão.** Um ato próprio nega o não atendimento, e a chamada volta a não ter desfecho vigente.

**Por quê.** A sucessão que existe não alcança o caso principal. Medido na `211`: um aceite sucede um não
atendimento, com motivo, **quando os documentos já estavam conformes**. Sem conferência, o aceite é recusado,
e a conferência também, porque a convocação tem desfecho. A pessoa que entregou tudo e não foi conferida
ficaria sem saída.

**Alternativas descartadas.** *Permitir conferir convocação com desfecho*: abriria a conferência em todo
certame decidido, por causa de um caso. *Convocar de novo*: a fila exclui quem teve não atendimento, e a
segunda convocação faria a pessoa entregar tudo outra vez. *Um oitavo desfecho*: os sete são os que os
Editais nomeiam (`019`).

## D-002 — O molde é a renúncia sem efeito

**Decisão.** Tabela append-only que aponta o desfecho, no molde de `RenunciaSemEfeito` (`208`): hipótese,
motivo, autor e instante, um por desfecho.

**Onde a leitura muda.** `selectors.desfecho_de` devolve o que ninguém sucedeu; passa a saltar o desfecho
negado. É a função única de vigência do desfecho, lida pela fila, pela ocupação, pelo portal, pela
formalização, pela matrícula e pelo requerimento. A regra entra uma vez, e **todo leitor direto da relação
precisa ser inventariado no plano**.

## D-003 — O efeito negado sai da leitura, e nenhum efeito contrário é gravado

**Decisão.** `efeitos_do_recorte` deixa de devolver o efeito cujo ato de origem foi negado.

**Por quê não gravar uma inclusão.** O titular ocupava pela contagem, e o suplente, não: ele tinha só a
chamada em aberto. Um efeito de inclusão contaria os dois como ocupantes, e o suplente ganharia uma vaga que
não aceitou. Tirar o efeito da leitura devolve cada um ao que era.

**O cuidado.** A ocupação não conhece a convocação, e não pode passar a conhecer. A negação precisa chegar a
ela pela porta de efeitos, como registro dela.

## D-004 — A vaga de quem foi chamado não se mexe

**Decisão.** A revisão não encerra convocação de ninguém. Se faltar vaga, a tela diz, pede ciência e aponta
os atos que já existem.

**Por quê.** Quem foi chamado no lugar recebeu ato regular. O direito das duas pessoas pode colidir, e
resolvê-lo é decisão administrativa.

## D-005 — Tamanho

Pequena no gesto e delicada na leitura: a mudança de `desfecho_de` e de `efeitos_do_recorte` atravessa cinco
módulos. Os testes de ocupação e de fila com o registro negado são o centro do plano.
