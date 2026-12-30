# Plano: a origem da página pública e a avaliação do candidato (257)

Dois PRs empilhados, uma migration cada. Nenhuma permissão, variável, serviço ou tabela.

| Entrega | O que muda | Onde |
|---|---|---|
| 1. A origem | `PAGINA` entre as origens; os envios do painel recebem a origem; a exclusão do piloto nomeia as dela | `duvidas/domain/estruturas_do_piloto.py`, `interface/painel_do_assistente.py`, `portal/assistente.py`, `interface/prototipo_do_assistente.py`, `interface/experimentar.py`, `excluir_registros_do_piloto`, `duvidas/0005` |
| 2. A avaliação | uma coluna que aceita vazio, o caso de uso, a rota e o trecho no corpo do painel | `duvidas/models.py`, `duvidas/application/avaliar.py`, `portal/assistente.py`, `_corpo_do_painel.html`, a folha e o script do painel, `duvidas/0006` |

A 2 depende da 1 só pela ordem das migrations. A 1 vale sozinha.

As decisões estão em [research.md](research.md). A **Constituição** não é tocada: a troca não é dado normativo, e nada aqui é append-only.
