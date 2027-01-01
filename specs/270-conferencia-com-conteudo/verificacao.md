# Verificação da 270

Medido em 01/01/2027, num banco de demonstração, com os dois códigos servindo o mesmo banco: a `main` em `7da2581e1` e esta branch.

## Telas

Edital de quatro listas; altura da página e posição do botão em pixels.

| Tela | Pessoas | Altura a 1280 | Botão a 1280 | Altura a 390 | Botão a 390 |
|---|---|---|---|---|---|
| Classificar as quatro listas | 120 | 900 → 1.529 | 686 → 1.428 | 1.427 → 2.367 | 1.274 → 2.214 |
| Classificar três, com uma impedida | 40 | 990 → 1.879 | 889 → 1.794 | 1.841 → 3.130 | 1.688 → 2.993 |
| Classificar as quatro listas | 900 | 1.676 | 1.591 | 2.779 | 2.642 |
| Publicar as quatro listas | 120 | 900 → 1.243 | 513 → 1.158 | 971 → 1.916 | 818 → 1.779 |
| Publicar as quatro listas | 900 | 1.270 | 1.185 | 1.942 | 1.805 |
| Publicar uma lista só | 108 | 7.620 → 1.359 | 783 → 1.295 | 11.105 → 2.001 | 1.234 → 1.937 |

As conferências em lote ficam maiores de propósito: antes não havia o que conferir nelas. Nenhuma rola de lado. O número de cliques é o mesmo. O limite de duas telas e meia (SC-10402) vale a 1280 em todas; a 390, a de classificar com 900 inscrições e a que tem lista impedida passam dele, por causa dos avisos e dos nomes de quem falta avaliar.

## Custo

| Abertura | Inscrições | Consultas | Tempo no servidor | Página |
|---|---|---|---|---|
| Classificar, três listas | 40 | 64 → 76 | 0,04 → 0,07 s | 15 → 102 KB |
| Classificar, quatro listas | 900 | 50 → 66 | 0,18 → 0,35 s | 43 KB → 3,0 MB |
| Publicar, quatro listas | 120 | 95 → 95 | 0,11 → 0,10 s | 12 → 69 KB |
| Publicar, quatro listas | 900 | 95 → 95 | 0,17 → 0,19 s | 12 → 445 KB |
| Tela da classificação, todas as situações | | sem mudança | sem mudança | sem mudança |

As quatro consultas a mais por lista são as que dizem quem não chegou à classificação. Não crescem com as pessoas. A página de 3 MB traz a conta da nota e a comparação de cada empate, as mesmas da tela de uma lista.
