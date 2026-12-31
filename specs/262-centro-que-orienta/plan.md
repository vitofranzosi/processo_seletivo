# Implementation Plan: O Centro de Controle que orienta sem repetir

**Input**: [spec.md](spec.md)

Sem migration, permissão, script, rota nem consulta nova.

| Parte | Onde |
|---|---|
| As ações por fase, a próxima data, as marcas por lista e a fase sob demanda | `interface/centro.py` |
| O acontecimento de cada data | `interface/andamento.py`, `ACONTECIMENTOS` |
| A página | `centro_do_edital.html`, `_marca_da_fase_na_lista.html`, `telas/centro.css` |

As decisões estão em [research.md](research.md).
