# Decisões da 272

## D-001 — Arredondar para cima, a partir dos segundos

"Em até quanto tempo" pede um limite, e não uma aproximação. Eram dois erros somados: o minuto era truncado antes (5min59s virava 5), e depois ia ao múltiplo mais próximo (7 virava 5). Os dois favoreciam o GPS. O teto é calculado por divisão inteira de durações, sem ponto flutuante.

## D-002 — Guardar o valor, e não a faixa

Guardar a faixa tornaria impossível mudar os limites depois. O valor arredondado custa o mesmo campo, sem migration, e todo limite de faixa é um valor possível dele.

## D-003 — Minuto a minuto só no total

Abaixo de cinco minutos estão quase todos os que já têm cadastro, e cinco em cinco os esconderia. O tempo até abrir o formulário não precisa disso: subtraído do total, daria a duração do preenchimento, que a inscrição guarda com hora exata.

## D-004 — As duas colunas, ou nenhuma

São três começos e um total. Omitido um começo pequeno, as outras colunas o entregariam. Em vez de repetir o cálculo do complemento, as colunas somem, e a frase e o total ficam.

## D-005 — A tabela fica à vista, e as medianas, recolhidas

A frase responde, e a tabela mostra de onde ela vem. As medianas de cada parte são complemento.
