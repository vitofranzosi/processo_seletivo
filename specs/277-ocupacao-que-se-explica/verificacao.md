# Verificação da 277

Medido em 01/01/2027, num banco de demonstração, com os dois códigos servindo o mesmo banco: a `main` em `539494594` e este PR.

## Altura da página, em pixels

| Situação | 1280 | 390 |
|---|---|---|
| Resultado pendente, 4 listas | 1.850 → 941 | 2.606 → 1.519 |
| Pronta para definir, 4 listas | 1.850 → 900 | 2.606 → 1.385 |
| Definida, 4 listas | 1.935 → 1.112 | 3.064 → 1.815 |
| Com desistência | 1.935 → 1.135 | 3.064 → 1.837 |
| Vagas passadas à ampla, a atualizar | 2.574 → 1.645 | 3.791 → 2.766 |
| Lista única | 1.106 → 900 | 1.515 → 914 |
| Empate na última vaga, 9 listas | 4.051 → 1.641 | 6.380 → 2.921 |
| Definida, 9 listas | 3.412 → 1.772 | 5.075 → 3.178 |

Nenhuma rola de lado.

## Revisão independente

Feita por quem não participou do código, com sondas em cerca de trinta estados. Nenhuma gravação, permissão ou condição de ação mudou, e a memória da página não alcança comando. Uma segunda conferência, depois das correções, completou duas delas. Dezessete pontos, corrigidos com teste em `tests/interface/test_vagas_nos_estados.py`. Os principais:

- a conta não fechava com vaga remanejada por Retificação;
- a pessoa eliminada aparecia como ocupante da ampla;
- o cadastro de reserva sem vaga dizia que ninguém concorria;
- a lista com vaga declarada não preenchida dizia "Completa";
- quem definiu antes dos resultados lia "0 de 2" com as duas pessoas já habilitadas;
- o suplente já chamado contava como disponível na fila;
- quem só consulta lia "Pronta para definir" onde o comando recusa;
- com o Processo encerrado, o botão levava a uma recusa;
- na lista desatualizada por desistência, a tela mandava atualizar sem dizer, ao lado do botão, que a vaga passaria à ampla.

## Custo

| Abertura | Consultas | Tempo no servidor |
|---|---|---|
| 900 inscrições, 9 listas, resultado pendente | 325 → 557 | 0,3 → 1,0 s |
| 900 inscrições, 9 listas, definida | 1.071 → 1.197 | 1,5 → 2,1 s |
| 44 inscrições, 4 listas, resultado pendente | 141 → 269 | 0,1 → 0,3 s |
| 44 inscrições, 4 listas, definida | 454 → 567 | 0,4 → 0,7 s |

O que entra é a orientação do Centro e a fila da convocação. A tela da classificação, no mesmo Edital grande, leva 2,8 s. Sem a memória da página, a ocupação ia a 1.911 consultas e 4 s. As consultas crescem com as listas, como antes, e não com as pessoas: um teste cobra isso.

## O segundo PR: conferir antes de definir

**A lacuna, reproduzida.** Com a conferência aberta, uma pessoa deixou de ser habilitada e outra passou a ser. Antes, a definição saía com a segunda, sem aviso. Agora nada é gravado, e a tela nomeia as duas.

| Abertura da conferência de todas as listas | Consultas | Tempo no servidor |
|---|---|---|
| 900 inscrições, 9 listas | 593 → 487 | 0,65 → 0,62 s |
| 44 inscrições, 4 listas | 235 → 198 | 0,16 → 0,14 s |

Não fica mais lenta com os nomes, porque a conta deixou de ser feita duas vezes por lista. A de uma lista só, com 900 inscrições: 59 consultas, 0,2 s. Nenhuma rola de lado, a 1280 e a 390.

**Revisão independente do segundo PR.** Nenhuma tentativa gravou alguém que a página não mostrou, inclusive com outra conexão mudando o resultado enquanto o envio esperava a trava. A conta extraída deu o mesmo que a anterior em 40 mil entradas aleatórias. Oito pontos, corrigidos com teste em `tests/interface/test_conferir_as_vagas.py`. Os principais:

- o que mudava enquanto a página abria podia sair assinado sem ter sido mostrado;
- a fila de suplentes incluía quem já tinha sido chamado, e deixava de fora o reclassificado;
- a pessoa eliminada aparecia como quem "conta pela ampla";
- a recomendação de aguardar valia também para quem está além das vagas;
- quem ocupa sem lugar na classificação de hoje era contado sem nome.
