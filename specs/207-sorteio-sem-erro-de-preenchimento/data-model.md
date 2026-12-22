# Data Model: Configurar o sorteio sem erro de preenchimento

Nenhuma tabela, coluna, migration ou chave do conteúdo publicado. As leituras abaixo são calculadas e descartadas.

| Leitura | De onde sai | Valores |
|---|---|---|
| Data que vale | data informada; vazia, a do Evento escolhido | instante no fuso institucional, ou nenhum |
| Origem | qual das duas valeu | informada · do Evento, com nome · nenhuma |
| Evento ignorado | Evento escolhido com data informada | sim · não |
| Estado | método da tela, fim das inscrições, regra da `102` | não declarado · falta a extração · faltam as regras · cedo demais · declarada |
| Janela | fim das inscrições e limite da extração | começo e fim · nenhuma, por falta de dado · nenhuma, por inviável |
| Texto do documento | `dados_do_sorteio`, da redação vigente | abertura e pares, com a lista do que falta |

**Precedência dos estados**, da primeira que valer: não declarado → falta a extração → faltam as regras → cedo demais →
declarada.
