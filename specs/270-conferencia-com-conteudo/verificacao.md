# Verificação da 270

Medido em 01/01/2027, num banco de demonstração, com os dois códigos servindo o mesmo banco: a `main` em `7da2581e1` e esta branch.

## Telas

Edital de quatro listas; altura da página e posição do botão em pixels.

| Tela | Pessoas | Altura a 1280 | Botão a 1280 | Altura a 390 | Botão a 390 |
|---|---|---|---|---|---|
| Classificar as quatro listas | 120 | 900 → 1.516 | 686 → 1.431 | 1.427 → 2.375 | 1.274 → 2.238 |
| Classificar três, com uma impedida | 40 | 990 → 1.906 | 889 → 1.821 | 1.841 → 3.178 | 1.688 → 3.041 |
| Publicar as quatro listas | 120 | 900 → 1.310 | 513 → 1.225 | 971 → 2.003 | 818 → 1.866 |
| Publicar uma lista só | 108 | 7.598 → 1.386 | 783 → 1.322 | 11.105 → 2.048 | 1.234 → 1.984 |

As conferências em lote ficam maiores de propósito: antes não havia o que conferir nelas. Nenhuma rola de lado, e o número de cliques é o mesmo.

**A altura não acompanha o número de pessoas** (SC-10402). De 120 para 900 inscrições, a de classificar cresceu 10% a 1280 e 17% a 390; a de publicar ficou igual. De 4 para 40 eliminados por nota, a de classificar encolhe, porque o grupo grande vem recolhido. A primeira redação do critério fixava duas telas e meia, e o celular passava dela com qualquer número de pessoas.

## Custo

| Abertura | Inscrições | Consultas | Tempo no servidor | Página |
|---|---|---|---|---|
| Classificar, três listas | 40 | 64 → 76 | 0,04 → 0,07 s | 15 → 102 KB |
| Classificar, quatro listas | 900 | 50 → 66 | 0,18 → 0,35 s | 43 KB → 3,0 MB |
| Publicar, quatro listas | 120 | 95 → 95 | 0,11 → 0,10 s | 12 → 69 KB |
| Publicar, quatro listas | 900 | 95 → 95 | 0,17 → 0,19 s | 12 → 445 KB |
| Tela da classificação, todas as situações | | sem mudança | sem mudança | sem mudança |

As quatro consultas a mais por lista são as que dizem quem não chegou à classificação. Não crescem com as pessoas. A página de 3 MB traz a conta da nota e a comparação de cada empate, as mesmas da tela de uma lista.

## Revisão independente

Feita sobre a primeira versão, por quem não participou dela. Dois achados impediam o merge:

- **Quem só publica passava a ler a nota de cada eliminado, ou o texto que a comissão escreveu na ocorrência.** O motivo de quem fica sem posição traz os dois. Agora sai só a consequência, com a contagem.
- **No sorteio, a proveniência ocupava o quadro que rola e escondia todas as pessoas.** Saiu do quadro e vem recolhida.

Outros, também corrigidos e com teste: eliminados por nota davam um bloco por pessoa; o Processo encerrado prometia um prazo de recurso que o comando recusa; a prévia do ato impedido falava como se ele fosse sair; o nome do grupo de prioridade ficava à direita.
