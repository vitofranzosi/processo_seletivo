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
