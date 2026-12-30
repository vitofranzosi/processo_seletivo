# Implementation Plan: Vários papéis numa operação

**Input**: [spec.md](spec.md)

Sem migration, sem permissão nova e sem script. Um comando e duas telas.

| Parte | Onde |
|---|---|
| `conferir_alteracao` e `alterar_papeis`, que chamam `conceder` e `revogar` sob a trava da pessoa | `seguranca/application/acessos.py` |
| Marcar, conferir e gravar; a lista por pessoa e por papel | `interface/acessos.py` |
| A rota `acessos/pessoas/<id>/papeis`; sai a de revogar vínculo na unidade | `interface/urls.py` |

## Decisões

## D-001 — Um conjunto, e não uma lista de concessões

A tela envia o que a pessoa passa a ter e o que a página mostrou (`tinha`). Sem o segundo, o papel concedido por outra pessoa nesse meio-tempo pareceria desmarcado, e seria retirado por quem nunca o viu.

## D-002 — As funções da `106` continuam sendo a única porta

`alterar_papeis` não grava vínculo: chama `conceder` e `revogar`, com as recusas e a trilha deles. Custa uma trava repetida por papel, na mesma transação.

## D-003 — Sai a revogação por vínculo na unidade

Desmarcar já é revogar. Dois caminhos para o mesmo ato seriam duas telas a manter. No nível institucional, em que o papel é um só, ela fica.
