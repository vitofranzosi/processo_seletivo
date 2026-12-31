# Implementation Plan: O Sorteio que orienta sem repetir

**Input**: [spec.md](spec.md)

Sem migration, permissão, script nem rota nova.

| Parte | Onde |
|---|---|
| A situação, a ação da vez e o que vem depois | `interface/agora_no_sorteio.py` |
| Os quatro passos | `interface/jornada_do_sorteio.py`, sobre as células da `127` |
| A página | `sorteio.html`, com uma parte por formulário, `_sorteio_agora_acoes.html`, `_extracao_do_sorteio.html` e `_lista_do_sorteio.html` |
| O estilo | `telas/sorteio.css`, com as classes de `telas/centro.css` |

As decisões estão em [research.md](research.md).
