# Implementation Plan: Conceder acesso numa página

**Input**: [spec.md](spec.md)

Sem migration e sem permissão. Um script pequeno, `conceder.js`, só para a resposta que não traz o quadro.

| Parte | Onde |
|---|---|
| A ordem dos Processos | `seguranca/application/acessos.py` |
| Quem e onde; a página dos papéis com as três perguntas | `interface/acessos.py`, `acessos_papeis.html` |
| Quem pode cada papel, quando faz falta, e o preparo do Edital | `interface/equipe.py`, `_preparo_do_edital.html`, `_equipe_papeis.html` |
| A lista vazia | `interface/views.py`, `lista.html` |

`acessos_conceder.html` fica só para o nível institucional. As decisões estão em [research.md](research.md).
