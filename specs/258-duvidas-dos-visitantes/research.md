# Decisões da 258

## D-001 — Somar e apagar num comando só do banco

**Decisão.** Um `DELETE ... RETURNING` alimenta as duas somas, na mesma instrução, sob uma trava consultiva. **Por quê.** É o que a prova de conceito mostrou: não há instante em que a
interação saiu e a contagem não entrou, e repetir não acha nada. Ler em Python, somar e apagar traria à memória o conteúdo das fontes, que é grande, e abriria janelas entre os passos.
**Custo.** SQL do PostgreSQL, que é o banco do sistema. A trava serializa duas limpezas, que sem ela poderiam se travar mutuamente ao somar em ordens diferentes.

## D-002 — Contadores, e não uma linha por avaliação

**Decisão.** Uma linha por Edital, mês, estado e tipo, com quatro contadores. **Por quê.** A avaliação aceita vazio, e uma chave única com vazio pediria tratamento especial.

## D-003 — A conversa termina antes de sumir

**Decisão.** A sessão guarda o dia do último envio. Passados o corte menos um dia sem envio, a pergunta seguinte começa conversa nova. **Por quê.** A ordem de cada troca é a maior que
existe mais um. Com todas as trocas apagadas, a mesma chave recomeçaria do 1, e a conversa se contaria duas vezes. Uma sessão pode durar mais que o prazo, porque se renova a cada uso.
Terminada antes, a chave antiga nunca volta a gravar. Se só parte das trocas saiu, a ordem continua de onde estava. **O dia a mais** cobre a pergunta feita no último instante e gravada depois
de o modelo responder. **Alternativa recusada.** Ver se a conversa ainda tem linha no banco: durante a espera da primeira resposta ela também não tem, e uma segunda aba partiria a
conversa em duas.

## D-004 — Um dia de folga no corte

**Decisão.** O corte é o prazo menos um dia. **Por quê.** A rotina é diária: cortando nos 90, uma interação poderia ficar até 91. O que se diz ao candidato é "até 90". A rotina parada por
dias passa disso, e o diagnóstico do ambiente a acusa.

## D-005 — A parte do Edital é o lugar que a fonte já traz

**Decisão.** Conta-se `lugar` (resposta do modelo) ou `localizacao` (resposta pronta), que são o mesmo texto. Ficam fora a fonte calculada, a explicação do sistema e o aviso que a aplicação
acrescenta. **Por quê.** É o que o candidato leu como origem, e não pede classificar assunto.

## D-006 — Uma regra de SQL para ler e para somar

**Decisão.** A expressão que tira as partes de uma troca é uma só, usada na soma e na página. **Por quê.** Duas divergiriam, e os números mudariam no dia da limpeza.

## D-007 — O acesso é o da comissão, sem trilha de leitura

**Decisão.** `pode_gerir_comissao`, conferido na página e no link. **Por quê.** É a decisão 3. As outras consultas do Edital também não gravam na trilha; se o encarregado pedir, entra depois.
