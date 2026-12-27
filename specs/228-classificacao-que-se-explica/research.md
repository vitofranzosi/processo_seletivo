# Research: A classificação que se explica (228)

## D-001: a razão se procura no par, e não na marca gravada

O ato grava o último critério que separou alguém no grupo da pessoa. Com três empatados e dois critérios, ele não é o que a
separou de quem está à frente. A FR-050 da `015` pede o critério entre duas vizinhas. A marca gravada não muda, porque é registro:
muda o que a página diz dela, e a razão passa a sair do caminho do motor, lido no par.

## D-002: a reprodução do ato explica, e não vira operação

A FR-047 da `015` proíbe expor a reprodução "como operação administrativa", porque não existe autoridade para recalcular o passado.
A página lê a reprodução só para dizer o motivo: não há botão, rota, gravação nem ato, e a posição mostrada é a gravada. O corte
histórico já fazia o mesmo. O teste que prova que a rota não existe continua.

## D-003: sem confirmação, sem explicação

Se a ordem refeita com o caminho diferir da mostrada, a página não explica. A alternativa era explicar o que desse; uma explicação
errada ao lado de uma posição certa é o defeito que originou esta spec.

## D-004: o valor só aparece onde foi usado

A página do ato listava todos os critérios de todos. Na leitura comum, cada pessoa mostra só o que o motor usou com ela; na linha,
nem a data que decidiu aparece, porque "data de nascimento mais antiga" já responde. O registro inteiro, que a FR-048 da `015`
exige, fica nos dados técnicos, recolhido.

## D-005: previsão antes do ato, faixa definida depois

*Aprovada pelo usuário em 27/12/2026, "desde que fique inequívoca a diferença entre ordenação, faixa prevista, ocupação efetiva de
vagas e convocação".* A previsão usa a função da simulação da composição sobre a ordem calculada, e não toca o corte. No ato, só se
mostra a faixa emitida sobre ele: prever sobre um ato antigo diria o que ninguém decidiu.

## D-006: quem não chegou, na data do ato

O ato guarda só quem considerou. Os motivos dos outros vêm de registros datados e append-only, lidos até a data dele, e a página
diz isso. Quando nenhum registro explica, ela diz que não sabe, em vez de inventar.

## D-007: o detalhe no servidor, aberto pela folha de estilo

Buscar o detalhe por pedido deixaria a página menor e criaria estado de falha, rota e script. Com mil posições, tudo no servidor
dá 1,5 MB e 0,2 s; a comparação é recortada à vizinhança para não crescer com o quadrado. O `<details>` da célula abre a linha
seguinte por `:has()`; o navegador sem ele mostra tudo aberto.

## D-009: a chave esconde a explicação, e não o aviso

*Ideia do usuário, em 27/12/2026.* A chave governa só a coluna do motivo e o detalhe. Esconder também os alertas devolveria o
defeito A2: a comissão classificaria sem ler que falta avaliar alguém. As regras ficam porque é nelas que a página diz que faixa
não é vaga, condição da D-005. A folha de estilo esconde; o script só lembra a escolha no navegador, sem tabela nem permissão.

## D-008: a contagem de pessoas entre as faixas, só no gesto

O gesto de todas as listas já calcula as três ordens, e contar quem se repete não custa consulta. Dizer pessoa a pessoa, na página
de uma lista, pediria o cálculo da outra: é do incremento 3 do roadmap.
