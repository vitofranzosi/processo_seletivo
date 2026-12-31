# A página do Processo: avaliação e protótipo

31/12/2026. A página dizia tudo ao mesmo tempo, e um Processo recém-criado já pedia a leitura de um pequeno manual. Esta pasta guarda a avaliação e o protótipo que o usuário aprovou; a implementação é a `261`, no PR 826.

| Arquivo | O que é |
|---|---|
| [pagina-do-processo-avaliacao.pdf](pagina-do-processo-avaliacao.pdf) | a avaliação, com hoje e proposta nos sete cenários, em computador e celular, e as decisões anteriores que ela revê |
| [prototipo-pagina-do-processo.html](prototipo-pagina-do-processo.html) | hoje e proposta lado a lado, nos quinze casos; abra no navegador |
| [roteiros/](roteiros/) | como as telas foram montadas e medidas |

Pessoas e Processos são fictícios. Duas coisas mudaram entre o protótipo e a `261`: quem enviou e homologou o Edital não é dito como quem o publica, e o pedido de acesso usa a frase comum da gestão.

## Como repetir

Os roteiros escrevem em `/tmp/auditoria/proc/` e leem um banco de demonstração que não está no repositório: uma cópia do de referência da `147`, com as migrations de hoje.

1. `preparar.py` cria as pessoas, os Processos novos e as sessões.
2. `fotos.py <fase> <porta> <d|c>` fotografa e mede, em computador (`d`) ou celular (`c`).
3. `montar_html.py` e `pdf.py` montam o protótipo e a avaliação.

`proto_settings.py` põe o relógio em 11/11/2026, a data do banco, e com `PROTO=depois` usa os modelos de [roteiros/prototipo/](roteiros/prototipo/) no lugar dos do produto.
