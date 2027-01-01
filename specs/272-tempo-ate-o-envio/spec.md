# Feature Specification: Em até quanto tempo as inscrições chegam ao envio

**Feature Branch**: `claude/272-tempo-ate-o-envio`, sobre a da `271`

**Created**: 2027-01-01

**Status**: aprovada pelo usuário em 01/01/2027, sobre a parte 2 do estudo do tempo de utilização (`doc/estudo-tempo-de-utilizacao-2027-01-01.md`). **A coleta em produção continua à espera do encarregado de dados** ([parecer da 266](../266-jornada-de-inscricao/dados-pessoais.md)).

> **Faixa de identificadores.** Abre em **FR-17600**, **SC-10600** e **UX-6100**.

## Por que esta feature existe

A pergunta é: **das jornadas concluídas, quantas chegaram ao envio em até 5, 10 ou 15 minutos?** O relatório só dava a mediana, e o arredondamento da `266`, para o múltiplo de cinco mais próximo, guardava 7 minutos e 59 segundos como 5. Na simulação do estudo, diria 69% onde a verdade era 49%.

## Fora do escopo

Estimar quanto tempo a pessoa usou o sistema, descontadas as pausas. O usuário decidiu não fazer.

## User Scenarios

### US1 — A gestão sabe quantas pessoas terminam depressa (P1)

1. **Given** um Edital com jornadas concluídas, **When** o Gestor abre o relatório, **Then** lê numa frase a parte que chegou ao envio em até 5 e em até 15 minutos, e na tabela as demais faixas.
2. **Given** gente nova e gente com o cadastro completo, **Then** as duas aparecem lado a lado.

### Edge Cases

- **Exatamente 5 minutos** cabe em "até 5". **Um segundo a mais** não cabe.
- **Pausa de dias**: conta. O tempo é o do relógio.
- **Concluída e depois cancelada**: conta, pelo primeiro envio.
- **Menos de cinco concluídas com o tempo medido**: a tabela não aparece.
- **Um começo com menos de cinco concluídas, ou nenhuma**: o tempo por começo não aparece em lugar nenhum, nem como mediana, porque o total entregaria o que faltasse.
- **Menos de cinco inscrições ativas no Edital**: nada de tempo aparece, pela `271`.
- **Jornada já fechada com o arredondamento antigo**: só existiria trinta dias depois da primeira medição, e a coleta nunca esteve ligada em produção.

## Requirements

- **FR-17600**: O tempo do clique ao envio MUST ser guardado e contado sempre para cima, a partir da duração com os segundos, de minuto em minuto até 5, de cinco em cinco até 60, de hora em hora até 24 horas, e depois em dias.
- **FR-17601**: Cada faixa (2, 3, 5, 10, 15 e 30 minutos, 1 hora e 24 horas) MUST contar exatamente as jornadas cuja duração não passou do limite. Quantas passaram de 24 horas MUST ser dito.
- **FR-17602**: A base MUST ser as jornadas concluídas com o tempo medido, dita como "jornadas concluídas", e MUST NOT ser chamada de pessoas. As concluídas sem o tempo medido MUST ser ditas à parte.
- **FR-17603**: A página MUST dizer que o tempo inclui as pausas e não inclui a leitura do Edital antes do clique.
- **FR-17604**: Primeiro acesso e cadastro completo MUST aparecer separados, com o total de cada um, salvo quando algum começo, tendo jornada iniciada, tiver menos de cinco concluídas medidas. Nesse caso a mediana por começo também MUST sair.
- **FR-17605**: O tempo até abrir o formulário MUST continuar guardado de cinco em cinco minutos, no mínimo: com os dois minuto a minuto, a linha sem nome seria mais fácil de ligar a uma inscrição.
- **FR-17606**: As medianas MUST ser um valor medido em que pelo menos metade coube, e ditas com "até". Emenda a FR-17034 da `266`.
- **UX-6100**: A resposta MUST vir numa frase, antes da tabela. A 375 px ficam a faixa, a contagem e o percentual, sem rolagem lateral.

## Success Criteria

- **SC-10600**: 1min59s, 2min00s, 2min01s, 4min59s, 5min00s, 5min01s, 5min59s, 7min59s e os dois lados de cada outra fronteira caem na faixa certa.
