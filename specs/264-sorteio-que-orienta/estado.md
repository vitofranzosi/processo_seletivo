# Estado da 264

**Implementada em 31/12/2026; nenhuma migration, permissão, rota ou script novo.** A tela do sorteio começa pelo que falta, traz o formulário da vez logo abaixo e conta a história de cada lista num cartão só.

Medido no sistema, antes e depois, em pixels:

| Cenário | Palavras | Altura a 1280 | Altura a 390 |
|---|---|---|---|
| Congelar as relações | 1.042 → 408 | 5.280 → 1.632 | 8.414 → 2.299 |
| À espera da extração | 603 → 216 | 2.769 → 1.137 | 4.163 → 2.042 |
| Pronto para sortear | 793 → 255 | 3.239 → 1.297 | 4.973 → 2.338 |
| Tudo sorteado | 779 → 309 | 3.982 → 1.524 | 5.901 → 2.725 |
| Extração trocada por Retificação | 1.095 → 362 | 4.080 → 1.831 | 6.750 → 2.968 |
| Anular e sortear de novo | 871 → 399 | 4.080 → 1.751 | 6.212 → 3.124 |
| Inscrições abertas | 524 → 146 | 2.318 → 902 | 3.709 → 1.524 |

- **Nada se perdeu.** O sorteio do C06 foi conduzido do começo ao fim, com três identidades em cada estado, nas duas versões: os mesmos formulários com os mesmos campos, os mesmos links e os mesmos resumos criptográficos.
- **O primeiro botão está na primeira tela** a 1280 por 900 em todos os estados com ação. Antes, ficava entre 1.536 e 2.713 pixels do topo.
- **As telas concordam.** Em cada estado do percurso, a ação da tela é a providência do Centro, que é a de Minhas atividades.
- **Na transmissão.** Numa janela de 1280 por 720, os números da extração e os botões de sortear cabem na primeira tela. Depois do ato, a mensagem traz a semente e o manifesto, com o caminho da ordem.
- **Desempenho.** As mesmas consultas de antes nos estados medidos (73, 81 e 119). Com várias vagas na mesma extração, a primeira versão lia a relação de cada uma. Medido com 1, 10 e 50 vagas:

| Vagas | Antes da 264 | Primeira versão | Hoje |
|---|---|---|---|
| 1 | 63 consultas, 30 ms | 63, 30 ms | 63, 30 ms |
| 10 | 63, 33 ms | 180, 82 ms | 65, 33 ms |
| 50 | 63, 42 ms | 700, 440 ms | 65, 42 ms |

  Quando uma vaga de fato falta congelar, são 76 consultas, com 10 ou com 50. O Centro, que lê o Edital inteiro, faz duas consultas a mais.

Telas em [capturas/](capturas/), com dados fictícios. Os estados com três listas e 40 inscritos, com duas vagas e com o resultado divulgado foram montados pelas fixtures da suíte.

Mergeada em 31/12/2026 (#837, com a orientação do Centro no #836), com Novidades e Visão do Sistema. Falta o uso pela equipe do Cefor.
