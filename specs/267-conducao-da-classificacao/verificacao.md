# Verificação da 267

Feita em 31/12/2026 e 01/01/2027, contra a `main` com a `265`.

## A tela diz o que o Centro diz

Em todas as classificações dos 30 Editais de treinamento e do Edital fictício de 120 inscrições, com quatro papéis (presidência, quem publica, quem acumula os dois e auditoria), 156 leituras:

- a ação principal foi sempre a primeira providência do Centro para aquela pessoa;
- nenhuma célula disse "Falta" onde o Centro manda esperar.

`tests/interface/test_conducao_que_orienta.py` repete a comparação em cada estado do percurso.

A primeira versão desta comparação dizia zero divergência e deixava de fora dois passos do sorteio, congelar a relação e obter a semente. A revisão independente o apontou; eles entraram na tela e na comparação.

## Revisão independente

Duas passadas completas antes do PR. A primeira achou 17 pontos, e a segunda, cinco, três deles na forma como a tela deduzia o que o comando aceitaria. Ela deixou de deduzir, e pergunta à conferência. Todos foram tratados, os de comportamento com teste. Os mais importantes:

- com uma lista por refazer, o gesto em lote das outras sumia da tela;
- o corte por refazer aparecia como nunca feito, com uma frase sem sentido;
- "Também pode ser feito agora" e "Outras ações" ofereciam o que o comando recusaria;
- com o Processo encerrado, a tela ainda mostrava ação;
- no sorteio, a tela não levava ao passo da vez e falava em classificar;
- com tudo feito, faltava dizer o próximo lugar;
- a tela anunciava prazo de recurso em Edital que não o prevê.

## Antes e depois

Edital de 120 inscrições e quatro listas, pela tela.

| Momento | Palavras | Botão, a 1280 por 900 |
|---|---|---|
| Quatro listas prontas para classificar | 218 → 149 | 790 → 277 pixels do topo |
| Recurso deferido, uma lista a refazer | 209 → 168 | 790 → 310, e agora leva à lista certa |

A 390 por 844, o botão também está na primeira tela, e não há rolagem lateral. Nenhum erro no console.

## Custo

A tela passa a ler a derivação do Centro para aquele Perfil e, quando alguma lista espera, a perguntar à conferência o que ela aceitaria. No Edital de 120 inscrições, para a presidência, são 526 consultas a mais e 0,43 segundo; nos outros medidos, de 109 a 198 consultas e de 0,10 a 0,18 segundo. Não cresce com a quantidade de Perfis: no Edital de 24 Perfis são 196. Depois de um gesto, parte desse custo já existia, no bloco "Próximo" que saiu.

## Testes que mudaram com a regra

- Os que fixavam "Definir até onde se chama" em corte que alimenta Etapa.
- Os que fixavam a contagem "ordem 1 de 3", o bloco de termos e a frase "Abrir esta tela não pratica nada".
- Os que esperavam os quatro botões lado a lado. A tela antiga continua existindo para quando a derivação não responde, e eles passaram a olhar para ela.
