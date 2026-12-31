# Plano: Experimentar o assistente (253)

Um PR, uma migration (`duvidas/0004`), nenhuma permissão, nenhuma variável.

| Parte | Onde |
|---|---|
| O serviço de uma pergunta, com medidas | `duvidas/application/perguntar.py`: aceita qual serviço usar e devolve as medidas da troca |
| Modelos conferidos | `ia/application/experimento.py`: os que se podem experimentar e a conversa com eles |
| Experimentos | `duvidas/models.py` (`Experimento`, `TrocaDoExperimento`), `duvidas/application/experimentar.py` |
| Compatibilidade | `duvidas/application/compatibilidade.py` |
| Páginas | `interface/experimentar.py`; o corpo do painel do candidato sai para `_corpo_do_painel.html`, comum às duas telas |

As decisões estão em [research.md](research.md).
