# Research: Uma vaga por pessoa no curso (223)

## D-001: recusar a segunda chamada

*Decisão do usuário em 24/12/2026.* As três saídas foram simuladas sobre a `main` antes da pergunta.

| Saída | O que acontece com a fila | Por que não, ou por que sim |
|---|---|---|
| Avisar | como hoje: Ana conta nas duas, e a seguinte da PPI é oferecida | a dupla ocupação continua possível |
| Recusar só o segundo aceite | a vaga da segunda lista fica presa pela chamada em aberto | nenhum desfecho descreve o caso: a desistência encerra as duas, e o indeferimento ou a reclassificação diriam o que não houve |
| **Recusar a segunda chamada** | Ana para na fila; a seguinte só com precedência declarada | decide-se antes de chamar, com registro e sem desfecho falso |

## D-002: a convocação em aberto também impede

Recusar só quando a outra já foi aceita deixa as duas chamadas em aberto conviverem, e o caso medido com aceites simultâneos
volta. É também o que a recomendação da QC8 do estudo de 07/11/2026 pedia.

## D-003: uma regra só, na verificação comum

A chamada feita fora do sistema já recusava quem tinha chamada noutro recorte, num gancho próprio depois de gravar. A regra
sobe para `convocar.verificar_chamada` e `convocar_em_sequencia`, os dois lugares que gravam `Convocacao`, e o gancho perde a
cópia. O código da recusa, `chamada_em_outro_recorte`, é o que já existia.

## D-004: o alcance é o Perfil, e não o marco

A `184` lê as chamadas por Perfil e marco; a `208` encerra por Perfil. Vale a leitura da `208`: a vaga é do curso, e a
desistência que encerra e a trava que impede precisam enxergar as mesmas convocações.

## D-005: o gesto dos titulares para, em vez de ser recusado

A renúncia à espera recusa o gesto inteiro, porque a comissão a resolve em seguida. Aqui o impedimento pode durar até a
instituição responder, e recusar o gesto deixaria sem convocar quem está à frente. O gesto já sabe parar numa pessoa e dizer por
quê (`050`), e ganha uma razão a mais.

## D-006: a pessoa não sai da fila

Tirá-la da fila faria a ordem dos atos decidir a lista dela sem que ninguém o declarasse: é o que a revisão de 07/11 apontou na
alternativa que pula. Com ela na fila, passar à frente continua sendo ato de alguém, com a precedência e a trilha da `019`.

## D-007: o segundo aceite é recusado no registro

Fica em `desfechar.registrar`, que é o caminho único de todo desfecho, e vira predicado de `desfechos_cabiveis`, para o seletor da
tela e a recusa dizerem a mesma frase (`152`). A especificação do alcance do indeferimento vai mexer no mesmo módulo: o ponto de
contato é só esta guarda, ao lado das outras do registro.

## D-008: os testes que partem de duas chamadas em aberto

A `208` prova o alcance da desistência e a renúncia com o par de chamadas em aberto. O par continua existindo no acervo e não
nasce mais pelo comando. A fixture `duas_listas` o monta dentro de `antes_da_223()`, que suspende a recusa só ali.
