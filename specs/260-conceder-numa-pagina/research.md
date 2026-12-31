# Research: Conceder acesso numa página

## D-001 — As respostas moram no endereço

Quem e onde são parâmetros, e cada escolha pede a página de novo ao servidor. É o que garante que a caixa marcada seja a do lugar escolhido: desmarcar revoga, e uma marca trazida de outra pessoa revogaria ou concederia sem ninguém pedir. O htmx troca só o miolo; sem ele, a página inteira volta.

## D-002 — A rota dos papéis continua a mesma

Com as duas respostas, a página é a `acessos/pessoas/<id>/papeis` da `254`, com `?processo=` da `259`. Os envios, as recusas e os testes delas valem sem mudança.

## D-003 — Sem filtro por situação, e sem "em elaboração primeiro"

A data já põe o recém-criado na frente. Em dois blocos, um rascunho esquecido há um ano ficaria acima do Processo ativo da semana passada. E a situação não pode ir para a tela de quem só administra acessos: a FR-16311 lhe dá código e título.

## D-004 — A tabela fica na Equipe

Na página do Processo vai uma mensagem curta: o próximo passo, o que será preciso depois e a quem pedir. A tabela de papéis já existia na Equipe, e lá ganhou "Quando faz falta" no lugar de duas colunas de origem.

## D-005 — A unidade no endereço das escolhas

O envio já conferia a unidade (decisão da `259`). As escolhas são leituras, e seguiriam na unidade nova sob o cabeçalho da antiga. A recusa é a mesma do envio, e chega à pessoa pela D-008.

## D-006 — O navegador não guarda a página

O htmx guarda cópia das páginas para o botão de voltar. Esta tem nome e e-mail de servidor: `hx-history` falso, e voltar a pede de novo, inteira (`refreshOnHistoryMiss`): trocado só o corpo, a barra lateral perdia o botão de recolher.

## D-007 — As opções de alcance são links, e uma escolha espera a outra

Link leva à resposta com ou sem script, como a escolha da pessoa e a do Processo; botão de opção marcado antes de o htmx carregar ficaria sem saída.

E uma escolha a caminho segura as seguintes. O link que ainda está na tela não sabe dela: numa rede lenta, clicar no lugar antes de a pessoa voltar perdia a pessoa. A CI pegou o caso.

## D-008 — A resposta sem o quadro abre a página inteira

O htmx não mostra resposta de recusa, e a de quem perdeu a sessão é a página de entrada, com 200: trocado por ela, o quadro sumia. `conceder.js` reconhece os dois casos pela falta do quadro e abre o endereço pedido, como o link faria sem script. Um lugar só, e não um cabeçalho em cada recusa do servidor. A revisão de código pegou os casos.
