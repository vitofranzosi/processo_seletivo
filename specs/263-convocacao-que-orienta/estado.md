# Estado da 263

**Implementada em 31/12/2026; nenhuma migration, permissão, rota ou script novo.** A convocação de uma lista começa pela situação, em uma frase, e pelo que cabe a quem a abriu. A conta, a fila e as exceções vêm a pedido.

Medido no sistema, antes e depois:

| Cenário | Palavras | Altura a 1280 | Altura a 390 |
|---|---|---|---|
| Chamadas em andamento | 1.020 → 329 | 3.799 → 1.330 | 6.438 → 2.506 |
| Convocar os titulares | 699 → 309 | 2.917 → 1.391 | 4.608 → 2.288 |
| Desistência, com suplente na fila | 703 → 338 | 2.872 → 1.631 | 4.561 → 2.379 |
| Faixa esgotada | 513 → 137 | 2.203 → 900 | 3.557 → 1.341 |
| Vaga pronta para confirmar | 933 → 293 | 3.684 → 1.253 | 5.741 → 2.261 |
| Mensagem que não saiu | 881 → 258 | 3.468 → 1.185 | 5.487 → 1.922 |
| 60 convocadas para 60 vagas | 598 → 283 | 2.550 → 1.396 | 4.207 → 2.228 |
| Antes da apuração | 414 → 107 | 2.013 → 900 | 2.859 → 1.071 |
| Quem só consulta | 635 → 268 | 2.604 → 1.178 | 4.673 → 2.116 |

- **Nada se perdeu.** Em 91 telas com três identidades, os mesmos formulários com os mesmos campos, nenhuma rolagem lateral a 390 pixels e nenhum erro no navegador. Os links que saíram são os de grupos vazios e atalhos para pessoas que continuam na relação.
- **A ação, ou o começo do formulário dela, está na primeira tela** em todas elas, a 1280 por 900.
- **As três telas concordam.** Em cada cenário da suíte, as ações da Convocação e as do Centro são as mesmas, com o mesmo nome, para a mesma pessoa.
- **Desempenho.** As mesmas consultas de antes nos seis estados medidos, de 51 a 143. Na lista sem concorrente e na faixa esgotada há algumas a mais, as que o Centro já fazia.

Telas em [capturas/](capturas/), com dados fictícios. A desistência, a faixa esgotada e as 60 convocadas foram montadas pelas fixtures da suíte.

**Limites.** O portal e o Apoio continuam mostrando "para vaga que vagou", o rótulo do modelo: mudá-lo ali é outra decisão. "Termos desta tela" continua no alto, porque a definição vem antes do primeiro uso (FR-424 da `030`).

Mergeada em 31/12/2026 (#835), com Novidades e Visão do Sistema. Falta o uso pela equipe do Cefor.
