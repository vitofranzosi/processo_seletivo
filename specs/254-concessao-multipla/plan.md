# Implementation Plan: Vários papéis numa operação

**Input**: [spec.md](spec.md)

Sem migration, sem permissão nova e sem script. Um comando e duas telas.

| Parte | Onde |
|---|---|
| `conferir_alteracao` e `alterar_papeis`, que chamam `conceder` e `revogar` sob a trava da pessoa | `seguranca/application/acessos.py` |
| Marcar, conferir e gravar; a lista por pessoa e por papel | `interface/acessos.py` |
| A rota `acessos/pessoas/<id>/papeis`; sai a de revogar vínculo na unidade | `interface/urls.py` |

As decisões estão em [research.md](research.md).
