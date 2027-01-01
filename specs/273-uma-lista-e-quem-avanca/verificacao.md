# Verificação da 273

Medido em 01/01/2027, num banco de demonstração, com os dois códigos servindo o mesmo banco: a `main` em `603810b52` e cada PR.

## PR 1, a página de uma lista

Altura da página e posição do botão que classifica, em pixels.

| Situação | Pessoas com posição | Altura a 1280 | Botão a 1280 | Altura a 390 | Botão a 390 |
|---|---|---|---|---|---|
| Pronta para classificar | 816 | 57.128 → 1.779 | 56.995 → 1.595 | 73.818 → 2.034 | 73.685 → 1.850 |
| Já classificada | 108 | 8.606 → 1.511 | recolhido | 12.322 → 1.694 | recolhido |
| Com gente de fora e sem posição | 28 | 3.622 → 1.992 | 3.489 → 1.808 | 6.080 → 2.463 | 5.947 → 2.279 |

Nenhuma rola de lado, e o console não acusa erro. Classificar passou de duas telas e dois cliques para uma e um.

| Abertura, com 900 inscrições | Consultas | Tempo no servidor | Página |
|---|---|---|---|
| Ampla, 816 pessoas | 38 → 38 | 0,39 → 0,38 s | 2.083 → 2.062 KB |
| Uma lista reservada | 39 → 39 | 0,10 → 0,10 s | 381 → 385 KB |

O tamanho da página quase não muda porque o porquê de cada posição continua nela, recolhido: é o que deixa a chave responder na hora.

### Revisão independente

Feita por quem não participou do código. Nenhuma gravação indevida nem diferente do que a página mostrou. Seis textos falsos ou incompletos, corrigidos com teste:

- a lista com gente à espera dizia que não podia ser classificada e, abaixo, que seria classificada vazia;
- "Pronta para classificar" com cotista à espera da verificação, que o comando recusa (`225`);
- quem só consulta era mandado pedir uma classificação que ninguém podia fazer;
- ao refazer, faltava dizer que o ato não se apaga e que o público só o vê depois de publicado;
- o aviso da definição desatualizada falava em "geração" e prometia Etapa onde não há;
- "você não precisa fazer nada aqui" com decisão de recurso ainda por cumprir.

## PR 2, quem avança

| Situação | Pessoas | Altura a 1280 | Altura a 390 |
|---|---|---|---|
| A definir, lista longa | 816 | 51.741 → 1.814 | 124.948 → 2.859 |
| Já definida | 108 | 7.631 → 1.559 | 17.109 → 2.406 |
| A definir, lista curta | 23 | 2.343 → 1.814 | 4.860 → 2.580 |
| Todas as listas, três a definir | 108 | 900 → 1.782 | 1.034 → 2.785 |

A conferência de todas as listas cresce de propósito: antes dizia só quantas pessoas. Nenhuma rola de lado. Definir numa lista passou de duas telas e dois cliques para uma e um.

| Abertura, com 900 inscrições | Consultas | Tempo no servidor | Página |
|---|---|---|---|
| Ampla, 816 pessoas | 44 → 52 | 0,11 → 0,28 s | 283 → 2.028 KB |
| Uma lista reservada | 44 → 52 | 0,05 → 0,08 s | 61 → 380 KB |

O custo a mais é o porquê de cada posição, que a tela não trazia. As consultas não crescem com as pessoas, e um teste cobra isso.

### Revisão independente

Nenhuma gravação diferente do cálculo assinado, e as proteções resistiram às tentativas de contorno. Quatro textos falsos ou calados e uma dúzia de pontos menores, corrigidos com teste em `tests/interface/test_quem_avanca_nos_estados.py`:

- com a definição em dia e a classificação para trás, sumiam "Refazer" e "Chamar mais pessoas" sem dizer por quê;
- quem refazia e encontrava uma mudança alheia lia "você não precisa fazer nada aqui", com a correção ainda por fazer;
- quando mudava quem avança, e não quantos, a volta do envio repetia a mesma frase sem nomear ninguém;
- o registro de uma chamada dizia que não avança quem já avançava.

Ficaram como estão, e são anteriores a esta entrega: a página do sorteio ainda diz "faixa" e "corte", porque a troca vale só para estas telas (D-002); e o motivo gravado em cada registro conserva as palavras de quando foi gravado, embora a página do registro o diga em outras.
