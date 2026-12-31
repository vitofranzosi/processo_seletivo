# Implementation Plan: A página do Processo, só com o que já se aplica

**Input**: [spec.md](spec.md)

Sem migration, permissão, script nem componente novo.

| Parte | Onde |
|---|---|
| Quem leva cada etapa até a publicação | `interface/equipe.py`, `orientacoes` |
| Se já houve publicação, e se terminou sem nada a mostrar | `interface/pagina_do_processo.py` |
| A página | `processo_detalhe.html`, `_orientacao_do_edital.html`, `telas/processo.css` |

A segregação é lida em lote, e só havendo Edital homologado. As decisões estão em [research.md](research.md).
