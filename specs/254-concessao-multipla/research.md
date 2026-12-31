# Research: Vários papéis numa operação

## D-001 — Um conjunto, e não uma lista de concessões

A tela envia o que a pessoa passa a ter e o que a página mostrou (`tinha`). Sem o segundo, o papel concedido por outra pessoa nesse meio-tempo pareceria desmarcado, e seria retirado por quem nunca o viu.

## D-002 — As funções da `106` continuam sendo a única porta

`alterar_papeis` não grava vínculo: chama `conceder` e `revogar`, com as recusas e a trilha deles. Custa uma trava repetida por papel, na mesma transação.

## D-003 — Sai a revogação por vínculo na unidade

Desmarcar já é revogar. Dois caminhos para o mesmo ato seriam duas telas a manter. No nível institucional, em que o papel é um só, ela fica.
