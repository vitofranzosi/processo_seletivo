# Estudo: compor o Cronograma por duração (29/12/2026)

**Recomendação: não construir o montador por durações (A) nem o motor de dependências (C). Construir a versão reduzida do editor (B)**: ao mudar uma data ou o número de dias de um Evento, os que vêm depois andam junto, com prévia e sem guardar dependência nenhuma. Ela cabe na tela de reprogramação já aprovada, depois da entrega 1A.

- Protótipo navegável: [prototipo/index.html](estudo-composicao-por-duracao-2026-12-29/prototipo/index.html), com as três alternativas. Abra no navegador.
- Capturas: [capturas/](estudo-composicao-por-duracao-2026-12-29/capturas/). Números: `scripts/simular.py`, sobre os cronogramas em `scripts/cronogramas.py`.
- A reprogramação (Frente 1) está especificada em [specs/244](../specs/244-reprogramacao-do-cronograma/spec.md) e não depende deste estudo.

## 1. Uma correção à auditoria anterior

A [auditoria da reprogramação](auditoria-reprogramacao-do-cronograma-2026-12-29.md) comparou "17 datas a redigitar" com "1 data, mais a conferência". Isso vale quando a comissão aceita os intervalos do Edital de origem. **Os Editais reais mostram que ela costuma mudá-los.**

Comparei nove pares de cronogramas reais: movi o primeiro para a abertura do segundo e contei o que ainda ficava diferente.

| De → para | Datas em comum | Diferentes depois de mover tudo | Correções, se as seguintes acompanham |
|---|---|---|---|
| 149/2024 → 28/2026, mesmo curso | 19 | 17 | 9 |
| 28/2026 → 35/2026 | 18 | 14 | 9 |
| 59/2026 → 78/2026, mesmo curso | 12 | 11 | 9 |
| 125/2024 → 58/2026 | 11 | 9 | 6 |
| 58/2026 → 77/2026 | 11 | 9 | 5 |
| 140/2025 → 89/2026 | 16 | 14 | 8 |
| 146/2025 → 14/2026 | 15 | 13 | 8 |
| 89/2026 → 90/2026, Editais irmãos | 16 | 8 | 6 |
| 89/2026, antes e depois do atraso | 16 | 8 | 3 |
| **Total** | **134** | **103** | **63** |

A reprogramação continua valendo: tira o Edital do passado, preserva horas, vínculos e dias da semana, e evita erro de digitação. Mas o ganho em digitação é menor que o anunciado, e é aí que a Frente 2 acrescenta: **39% menos correções**, sem perguntar nada a mais.

**Limite da medida**: ela supõe que a comissão queria exatamente as datas que publicou. Parte das diferenças pode ser só escolha de quem digitou.

**E um achado a favor da Frente 1.** Três Editais publicaram ano errado na abertura das inscrições: o 28/2026 e o 35/2026 (07/04/2025 e 17/04/2025, em vez de 2026) e o 173/2025 (31/12/2026 a 13/01/2026). O 28 e o 35 erram as mesmas duas linhas, o que sugere um copiado do outro. É o erro de trocar data por data.

## 2. O que os cronogramas reais dizem

Quinze Editais de 2024 a 2026, mais a retificação do 89/2026. Dias corridos.

| | Menor | Mediana | Maior |
|---|---|---|---|
| Inscrições | 15 | 19 | 42 |
| Recurso do resultado preliminar | 2 | 3 | 5 |
| Entrevistas de verificação | 3 | 5 | 18 |
| Recurso da verificação | 2 | 2 | 4 |
| Fim das inscrições → lista de inscritos | 1 | 1 | 10 |
| Fim do recurso → resultado | 2 | 3 | 6 |
| Sorteio → resultado preliminar | 1 | 12,5 | 28 |
| Lista → resultado preliminar, por títulos | 7 | 14 | 37 |

Três consequências:

- **Só o recurso tem duração estável.** Inscrições e análise variam de três a cinco vezes. Uma "duração padrão" do GPS erraria quase sempre.
- **O trabalho da comissão não aparece.** "Análise documental" é o vazio entre dois Eventos publicados.
- **Mais da metade dos Eventos (103 de 187) começa no mesmo dia de outro.** Um cronograma não é uma fila.

**O atraso real do 89/2026.** Na retificação de 04/12, as entrevistas foram de 07/12 para 14/12. O resto não andou por igual: a convocação para elas andou 1 dia; o resultado e o recurso, 7; os dois últimos Eventos, 5, porque a equipe comprimiu o fim. Mover junto acerta a maior parte; quem fecha a conta é uma pessoa.

## 3. As três alternativas

| | **A. Montador** | **B. Ajuste com as seguintes** | **C. Motor de dependências** |
|---|---|---|---|
| O que faz | Do início e das durações, escreve as datas | Muda uma data ou duração; as seguintes andam junto | Guarda de quem cada Evento depende e recalcula sempre |
| Quando ajuda | Edital do zero | Qualquer Edital com Cronograma | Edital que muda muitas vezes |
| O que a pessoa responde | Uma linha por atividade, mais as que a comissão não publica | Só o que quer mudar | Três respostas por Evento: 36 no 154/2025 |
| O que fica guardado | Nada | Nada | Dependência, lado e distância, por Evento |
| Previsível? | Sim, mas põe resultado em domingo | Sim: a tela mostra quem andou | Menos: uma mudança chega aonde ninguém olhou |
| Custo | Médio | Baixo, sobre a 1A | Alto |
| Manutenção | Uma segunda forma de criar Evento | Uma função | Permanente |
| **Conclusão** | **Não** | **Sim, reduzida** | **Não** |

### Por que não A

Seu exemplo, no protótipo, começando em 01/03/2027 (15, 5, 2, 3 e 5 dias, mais os dois resultados): o preliminar cai num **domingo**, o definitivo num **sábado**, a matrícula abre no **domingo**, e a análise dos recursos termina na Sexta-feira Santa. O GPS não tem calendário, então quem monta por duração corrige depois, data a data.

E o problema que A resolve já tem solução melhor: o modelo do GPS traz as atividades, as durações de um Edital real, as horas e as ligações com as Etapas. A devolveria só as datas.

### Por que não C

- **As dependências não existem no documento.** A importação não as traz, e supô-las pela ordem é inventar regra.
- **Um campo a mais no Evento custa caro.** O último simples, "sai no PDF", tocou 34 arquivos do sistema e 20 de teste. Cada caminho de gravação precisa carregá-lo, e campo esquecido se perde sem aviso, como já aconteceu.
- **Data publicada não pode ser consequência.** Depois da publicação, data só muda por Retificação, com motivo. Um motor vivo criaria dúvida sobre qual vale: a data ou a conta.
- **Traz problemas próprios**: dependência em círculo (o protótipo mostra), Evento apagado de que outros dependem, conflito entre a conta e a data digitada.

É aqui que o GPS viraria gestão de projetos.

### Como a B reduzida funciona

1. A pessoa muda o início, o término ou o número de dias de um Evento.
2. Os que começam a partir dali andam o mesmo número de dias. Os que já corriam ao mesmo tempo ficam.
3. "Data fixa" segura um Evento, e a tela avisa se outro passar por ele.
4. Desligando "levar junto", muda só aquele.
5. Nada é guardado além das datas. A regra é a ordem no tempo, dita na tela, e não uma dependência de negócio.

O protótipo tem quatro cenários: [encurtar inscrições](estudo-composicao-por-duracao-2026-12-29/capturas/b-1-encurtar-inscricoes.png), [o atraso real](estudo-composicao-por-duracao-2026-12-29/capturas/b-2-atraso-real.png), [data fixa](estudo-composicao-por-duracao-2026-12-29/capturas/b-3-data-fixa.png) e [simultâneos](estudo-composicao-por-duracao-2026-12-29/capturas/b-4-simultaneos.png).

**O preço.** Mudança que não é de semanas inteiras empurra datas para o fim de semana: aumentar 8 dias no 154/2025 deixa cinco Eventos para conferir. E turmas que começam em datas independentes também andam, como no 58/2026; a pessoa precisa marcá-las como fixas.

## 4. Os pontos que você pediu

| Ponto | Resposta |
|---|---|
| Sequência, simultaneidade, intervalo | A ordem no tempo basta. O intervalo é o vazio entre Eventos, e a tela o mostra ("6 dias livres antes") |
| Evento pontual e data fixa | Pontual não tem duração. Fixa é uma marca da tela, não gravada |
| Atividades internas da comissão | **Não viram Evento.** Mesmo o Evento oculto do PDF é publicado com o Edital. Ficam como intervalo |
| Contagem | "15 dias" conta o primeiro e o último: 09/07 a 23/07, como no 59/2026 |
| Dias úteis e feriados | Fora, como em todo o GPS. Nos oito Editais extraídos, dias úteis só aparecem na resposta à convocação e em pedido protocolado, nunca no Cronograma |
| Recurso do marco | O marco conta **sem** o dia da publicação; o Cronograma mostra as duas pontas. Os dois números diferem quando o recurso abre no dia do resultado, o que ocorre em 9 de 15 Editais. Mudar a duração do Evento não muda o prazo do marco; a Revisão já põe os dois lado a lado |
| Etapas e publicações próprias | Compatíveis: o vínculo é por identidade, e só a data muda |
| Convocação e formalização | Os prazos nascem em cada ato, depois da publicação. Nada muda |
| Durações nos modelos | Já estão lá: são as datas do Edital de referência. Um campo de duração sugerida repetiria a informação |
| Cronogramas importados | A duração sai das datas. Dependência nenhuma é suposta |

## 5. Arquitetura conjunta

| Peça | Frente 1 | B reduzida | Compartilhar? |
|---|---|---|---|
| Mover uma data em dias inteiros, na hora de Brasília | Usa | Usa | Sim. Já existe nos modelos; a 1A só a tira de lá |
| Marcas da prévia (passado, fim de semana) | Usa | Usa | Sim, na 1A |
| Tabela com a data atual e a nova editável | Cria | Usa | Sim, por ser a mesma tela |
| Gravação: recebe **a data final de cada Evento** | Cria | Usa | Sim. A 1A já precisa disso, porque a data é editável |
| Registro na trilha, com antes e depois | Cria | Usa | Sim |
| Quem anda junto, data fixa, número de dias | — | Cria | **Não antecipar** |

O ponto que evita retrabalho é um só, e a 1A já o exige: **gravar as datas conferidas, e não "a referência e o deslocamento"**. Com isso, a Frente 2 acrescenta uma forma de calcular e não toca na gravação. Nenhum campo, tabela ou interface entra na Frente 1 por causa dela.

## 6. Sequência e complexidade

| Ordem | Entrega | Complexidade | Meu tempo, em ordem de grandeza |
|---|---|---|---|
| 1 | **1A** Reprogramar o Cronograma | Média-baixa; a tela é a parte grande | 1 a 2 horas de sessão |
| 2 | **1B** Conferir as datas do texto | Baixa a média; o risco é avisar demais | cerca de 1 hora |
| 3 | **2** Levar os seguintes junto (B reduzida) | Baixa, sobre a 1A | cerca de 1 hora |
| — | A. Montador | Média | não recomendado |
| — | C. Motor | Alta, e permanente | não recomendado |

O tempo é uma estimativa grosseira, com testes e CI, e sem a sua revisão nem o teste com a equipe.

**Antes da entrega 2**, vale usar a 1A em um ou dois Editais de verdade. Se a equipe aceitar os intervalos do Edital de origem, a 2 perde o motivo; se corrigir muitas datas, como os pares acima sugerem, ela se justifica.

## 7. Limites

- Os pares são de Editais do Cefor/Ifes, transcritos dos PDFs, e as duas versões do 89/2026 são a do arquivo local e a retificada em 04/12.
- Ninguém da equipe testou o protótipo.
- O protótipo faz as contas no navegador; no produto, seria o servidor.
