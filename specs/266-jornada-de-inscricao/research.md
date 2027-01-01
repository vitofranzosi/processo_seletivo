# Decisões técnicas da 266

## D-001 — Uma linha por jornada, e a inscrição como fonte de quem abriu

Contar cliques por dia não separa pessoa de clique nem diz onde se para. Copiar a inscrição para a tabela da medição faria dois números para o mesmo fato. A tabela responde só pelo que vem antes da inscrição; dali em diante, conta a inscrição, que é permanente. Por isso a falha da medição aparece como cobertura menor, e não como conclusão menor.

## D-002 — Cada passo se grava quando acontece

A auditoria propunha gravar dois pontos e deduzir o resto do pedido de código, da conta e da trilha. Isso prendia a retenção aos 60 dias do pedido, dizia "confirmou o código" de quem já estava na conta e não separava novos de antigos. Os passos passaram a ser quatro, todos numa linha só, e a leitura não deduz nada.

## D-003 — O prazo corre do último movimento

Contar do fim das inscrições pediria regra para período longo, prorrogação, suspensão e retomada. Contar do último movimento dispensa todas. Só o rascunho consulta o período, porque fechado cedo constaria como não enviado para sempre.

## D-004 — A trilha mede a pausa, somada

A `022` deixou em aberto usar a trilha como fonte de indicador. Aqui ela responde uma pergunta só, quantas inscrições pararam doze horas e continuaram, e o resultado é um par de números.

## D-005 — Fechada, a linha é outra

A identidade antiga está na sessão da pessoa. Fechar apaga a linha e grava outra, com identidade nova e em ordem sorteada, e a restrição do banco recusa a fechada que ainda leve a alguém.

**As durações se arredondam.** Exatas, a diferença entre abrir e enviar seria a da própria inscrição, e em dois dias e trinta e sete minutos quase todo mundo é único. A aberta se lê arredondada também, para fechar não mudar a mediana.

## D-009 — O clique depois do e-mail começa outra linha

Num laboratório, quem clica depois de alguém parar no código é a pessoa seguinte, e quem parou ali não está na conta e não tem "Sair" a tocar. Continuar a mesma linha apagaria a primeira pessoa. Sendo a mesma, ela informa o mesmo e-mail, e a leitura junta as duas. O erro que sobra é de quem clica de novo e desiste antes do e-mail: conta a mais, e não a menos.

## D-010 — A perda se anota noutra tabela, e não se deduz

A cobertura olha as inscrições abertas. Quem teve o clique perdido e foi embora não está entre elas, e o relatório diria 100% de cobertura. O log tem a falha, mas a tela não lê log, e o registro do Apoio (`235`) guarda a pessoa, que aqui não interessa, e não pode ser lido por ninguém de fora. Uma linha sem pessoa, noutra tabela, é o mínimo: as falhas prováveis são de trava ou de demora na tabela da jornada, e a outra continua livre. Se o banco inteiro cair, a sessão cai junto, e a pessoa vê a página de erro em vez de seguir sem medição.

Cada passo perdido conta como uma jornada que faltou. É o pior caso, de propósito: o erro que se quer evitar é parecer completo.

## D-006 — Abaixo de 95% de cobertura não há taxa

Inscrição sem clique medido quer dizer que outros cliques também se perderam, e esses não se veem. Calcular assim mesmo daria um número melhor do que o real, que é o erro que a feature existe para corrigir.

## D-007 — A chave governa a gravação, e não a leitura

Desligar não pode esconder o que já se mediu nem interromper o esquecimento: a limpeza roda com ou sem ela.

## D-008 — O PDF fica de fora

O PDF é numerado e tem composição própria. A seção vai a ele quando o primeiro Edital medido mostrar o que vale a pena levar.
