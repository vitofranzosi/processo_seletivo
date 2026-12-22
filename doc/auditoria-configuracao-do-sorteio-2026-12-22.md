# Auditoria de UI/UX — configuração do sorteio na composição do Edital

**Data:** 22/12/2026 · **Base:** `main` em `5506cbf9` · **Fase:** diagnóstico e proposta; nenhum código de produção foi alterado.

**Revisão 2, no mesmo dia:** incorpora a avaliação do relatório. Mudaram a classificação dos cinco problemas antes chamados de críticos, a separação entre interface e regra, e o encaminhamento, agora em duas entregas. Dois pontos que eram leitura de código foram executados (seção 4.1).

**Anexos:** [wireframes de alta fidelidade](auditoria-configuracao-do-sorteio-2026-12-22/wireframes.html) (abrir no navegador) · [capturas](auditoria-configuracao-do-sorteio-2026-12-22/capturas/).

## Resumo

O relato procede. Para configurar um sorteio, a tela exige que a pessoa conheça o funcionamento interno do GPS. São **nove campos**, com o mesmo peso, sem ajuda visível e em vocabulário interno («ocorrência que fixará a semente», «regra de normalização»). Dois pedem informação que **só o operador tem**: o dia da extração da Loteria Federal e o número do concurso. Os outros sete o GPS pode propor, mas **o operador precisa conferir**: são regras que o Edital vai publicar, e ter uma opção só não tira de ninguém a responsabilidade por elas.

**O problema mais grave é a confusão entre duas datas**: o dia da extração da Loteria Federal e o dia em que a comissão faz o sorteio no GPS. A tela oferece o Evento «Realização do Sorteio» como data da extração. Num banco descartável, um Edital com esse engano foi submetido, homologado e **publicado com uma extração num domingo**, sem que nada o impedisse.

Compondo do zero, a gravação recusou **cinco vezes seguidas**, uma falta por vez, citando `algorithm`, `derivation`, `rule` e `text`.

A proposta organiza a tela em torno de três perguntas do Edital — **qual extração**, **quem participa**, **quantos seguem para a próxima etapa** — e se divide em duas entregas:

1. **Evitar erros**, sem mudar regra: distinguir as duas datas, deixar inequívoca a data que vale, corrigir mensagens e estados, mostrar o texto do Edital junto dos campos.
2. **Mudar regras**, conforme as suas decisões: participantes habilitados, configuração proposta pelo GPS, conferência entre data e concurso, prazo mínimo para congelar.

## 1. Como a auditoria foi feita

- **Código:** os dois templates da etapa (`compor_classificacao.html`, `_marco.html`), a validação do método (`editais/domain/perfis.py`, `validation.py`) e a execução (`sorteios/`).
- **Interface real:** banco de demonstração próprio (`ps_sorteio_auditoria`, com `seed_demo`), como Elaborador. Compus quatro Editais e gravei, conferi na Caixa, simulei e abri a Revisão e a prévia do PDF.
- **Submissão e publicação:** numa cópia descartável do banco (`ps_sorteio_submissao`), pelas mesmas telas, acionadas por script.
- **Frentes em andamento:** specs 183 a 205, PRs abertos, estudos e auditorias em `doc/`.

| Edital de teste | Cenário | Exemplo real de origem |
|---|---|---|
| 76/2027 | Do zero: um Perfil por pontuação, outro por sorteio | — |
| 91/2027 | Modelo «Ingresso por sorteio, com reserva de vagas» (7 polos, PcD e PPI) | Edital 28/2026 |
| 92/2027 | Modelo «Chamada pública com cadastro por sorteio» (1 Perfil, sem Etapa) | Edital 69/2026 |
| 93/2027 | Modelo «Ingresso por sorteio, sem reserva» (3 cursos) | Edital 58/2026 |

O que **não** fiz está na seção 9. O principal: não executei o sorteio (congelar a relação, obter a semente) e não testei com operadores.

## 2. Onde e como o sorteio é configurado

O sorteio se declara em quatro lugares do assistente, e só um deles tem «sorteio» no nome.

| Etapa | O que se declara ali | Ligação com o sorteio |
|---|---|---|
| 3 · Cronograma | Eventos, de tipo livre (ex.: «Realização do sorteio das vagas») | Nenhuma formal: o Evento não sabe que é do sorteio |
| 4 · Etapas de Avaliação | As Etapas que vêm antes ou depois | A Etapa pode habilitar ao sorteio ou receber os sorteados |
| 5 · Classificação | **O método do sorteio** (do Edital) e, em cada Perfil, que a ordem é por sorteio, quem participa e o corte | É a tela auditada |
| 9 · Revisão | Resumo e impeditivos; a submissão consulta a Caixa | Onde a maior parte dos erros aparece |

### 2.1 Os campos do método

O «Método do sorteio comum a este Edital» tem nove campos e uma lista de Eventos. O método próprio de um Perfil repete os nove e acrescenta a Etapa que habilita.

| Rótulo na tela | O que é | Opções e padrão | Papel do operador | Efeito |
|---|---|---|---|---|
| Algoritmo e versão | O cálculo que transforma a semente em ordem | 1 opção (`IFES-SORTEIO-SHA256-v1`); nasce «Não declarado» | Conferir | Nome publicado; qualquer pessoa refaz a conta |
| Fonte pública externa da semente | De onde vêm os números | 1 opção em produção (Loteria Federal); nasce «Não declarada» | Conferir | Qual serviço o sistema consulta |
| Ocorrência que fixará a semente | O número do concurso da Loteria Federal | Texto; exemplo «6115» | **Informar** | O concurso consultado no dia |
| Quando a ocorrência acontece | Dia e hora da extração | Lista de Eventos do Cronograma + data e hora | **Informar** | Publicado no Edital; antes dele, «a fonte ainda não publicou» |
| Como a ocorrência decorre da data programada | Frase que explica a escolha do concurso | Texto livre, obrigatório; os modelos a trazem pronta | Conferir; do zero, escrever | Só impresso («Qual concurso:») |
| Regra de normalização | Como o resultado vira semente | 2 opções; nasce «Não declarada» | Conferir¹ | Calcula a semente |
| Como a regra de normalização será publicada | A frase dessa regra | Texto; o sistema gera se ficar vazio | Conferir | Só impresso («Semente:») |
| Regra de substituição | O que vale se a extração não acontecer | 1 opção; nasce «Não declarada» | Conferir | Passa ao concurso seguinte, até 5 vezes |
| Como a regra de substituição será publicada | A frase dessa regra | Texto; o sistema gera se ficar vazio | Conferir | Só impresso («Se faltar:») |
| Etapa que habilita a participar do sorteio *(só no Perfil)* | Quem entra na relação | «Nenhuma» ou uma Etapa classificatória | **Decidir** | Define os participantes |

¹ Pela leitura de `sorteios/domain/normalizacao.py` e do adaptador da Loteria, as duas regras produzem a mesma semente com o resultado da Caixa. Não executei para confirmar.

Em desenvolvimento e homologação a lista de fontes traz ainda duas «fontes de demonstração». Produção recusa subir com elas.

### 2.2 Regras de validação

- **Tudo ou nada.** Os sete primeiros campos são obrigatórios em conjunto. A exceção é o rascunho: concurso e data podem ficar os dois vazios, e a publicação cobra.
- **O Perfil não herda campo a campo.** Qualquer campo preenchido no método do Perfil cria um método próprio inteiro, que precisa dos sete.
- **A gravação para na primeira falta** e não informa em qual campo.
- **O que se confere:** a forma do concurso (só o número), ao gravar; a extração em dia posterior ao fim das inscrições, na etapa e na Revisão; o concurso ainda não realizado, na submissão e na publicação (`116`, FR-3634).
- **Entre Evento escolhido e data informada, vale a informada** (`051`, FR-929; mantida pela `202`, FR-10508).
- **O que não se confere:** se o número do concurso corresponde à data; se a data é dia de extração; se a frase da derivação combina com o concurso escolhido.

## 3. Como o sorteio funciona

Explicação para quem conhece processo seletivo e não conhece o GPS.

1. **O Edital promete um número que ainda não existe.** Ele diz: a ordem dos candidatos sairá do resultado de uma extração futura da Loteria Federal. Como ninguém conhece esse resultado, ninguém pode escolher a ordem.
2. **As inscrições terminam, e a comissão fecha a lista.** Cada inscrito recebe um número. No GPS isso se chama **congelar a relação**, e acontece uma vez por Perfil. Tem de ser feito **antes do dia da extração**: é o que prova que a lista foi fechada sem conhecer o resultado.
3. **A Loteria Federal extrai** (quartas e sábados). Os cinco números premiados viram a **semente**.
4. **O GPS calcula a ordem** a partir da semente e da lista congelada. O cálculo é público: com os dados do Edital, qualquer pessoa chega à mesma ordem.
5. **O corte diz quem é chamado.** O sorteio ordena todos. Os primeiros, até o número de vagas, mais os suplentes, seguem para a Etapa seguinte — em geral a análise documental.

Três consequências que o operador precisa conhecer e que a tela hoje não mostra:

- **Uma extração serve o Edital inteiro.** Cada Perfil tem a sua ordem, mas todas saem do mesmo concurso.
- **Com reserva de vagas há uma ordem por lista.** Quem concorre por cota entra também na ampla concorrência.
- **Se a extração não acontecer, vale a seguinte**, sem ninguém decidir nada no dia.

## 4. Cenários suportados e o que aconteceu em cada um

| Cenário | Exemplo | O operador consegue sem documentação? |
|---|---|---|
| A. Sorteio entre todos os inscritos, sem reserva | Cursos FIC, Edital 58/2026 | Parcialmente: faltam dois campos, sem ajuda para achar o concurso |
| B. Sorteio com reserva de vagas, por polo | Especialização, Edital 28/2026 | Parcialmente; a prévia das listas ajuda |
| C. Chamada pública com cadastro sorteado | Vagas remanescentes, Edital 69/2026 | Parcialmente, como A |
| D. Sorteio do zero, sem modelo | — | **Não**: cinco recusas seguidas |
| E. Sorteio só entre habilitados numa Etapa | Triagem antes do sorteio | **Não**: recusado, com mensagem que contradiz a tela |
| F. Perfil com sorteio próprio, diferente do Edital | — | Não testado; o mecanismo é o de E |

**A, B e C — partindo de modelo.** As regras vêm prontas, e a tela avisa que «a extração do sorteio não veio do modelo». O operador precisa de dois valores. Para achar o número do concurso, contei quartas e sábados à mão a partir do último realizado: o sistema informa «o último é o 6127, de 19/12/2026» e manda conferir no calendário da Caixa. Feita a conta certa, salvou na primeira tentativa.

**B — o engano do Evento.** A lista «Quando a ocorrência acontece» oferece os 17 Eventos do Cronograma. Escolhi «Realização do Sorteio das vagas — 14/02/2027 10:00», que é o que o nome sugere. Salvou sem aviso, a Revisão não acusou nada sobre a data, e a prévia do PDF saiu assim:

> A ordem será definida a partir do resultado de “6142”, da fonte “Loteria Federal”, de 14/02/2027, às 10h.

14/02/2027 é domingo. O Evento é o dia em que a comissão roda o sorteio no GPS, e não a extração da Loteria. No mesmo bloco, a frase do modelo diz «de quarta-feira ou sábado».

![Conferência com o Evento de domingo](auditoria-configuracao-do-sorteio-2026-12-22/capturas/13-evento-domingo.jpg)

![O trecho na prévia do PDF](auditoria-configuracao-do-sorteio-2026-12-22/capturas/17-pdf-dados-do-sorteio.png)

**D — do zero.** A sequência real, no Edital 76/2027:

| Tentativa | O que preenchi | Resposta |
|---|---|---|
| 1 | Só «Por sorteio» no Perfil | Salvou, com impeditivo: «ordena por sorteio e não publica método» |
| 2 | Fonte, «Concurso 6115 da Loteria Federal» e data | Recusa: «não declara o algoritmo e a sua versão (`algorithm`)» |
| 3 | + algoritmo | Recusa: «não declara como a ocorrência decorre da data programada (`derivation`)» |
| 4 | + uma frase de derivação | Recusa: «`normalization` deve declarar `rule` […] e `text`» |
| 5 | + regra de normalização | Recusa: «`substitutionRule` deve declarar `rule` […] e `text`» |
| 6 | + regra de substituição | Recusa: o concurso «é informado só pelo número» |
| 7 | Concurso «6115» | Salvou, «sem pendência» |

O 6115 é o exemplo que o próprio campo mostra, e é um concurso **já realizado** em 04/11/2026. Só o botão «Conferir na Caixa», que é opcional, disse isso. A Revisão não disse; a submissão, sim (seção 4.1).

![Recusa citando o identificador interno](auditoria-configuracao-do-sorteio-2026-12-22/capturas/05-recusa-algorithm.jpg)

**E — só entre habilitados.** Com o método do Edital completo e à vista, escolhi «Prova objetiva» em «Etapa que habilita a participar do sorteio» e salvei. A recusa foi «O método do sorteio não declara o algoritmo e a sua versão (`algorithm`)» — com o algoritmo declarado logo abaixo. A causa: aquele campo, sozinho, cria um método próprio do Perfil, que exige os outros sete. A mensagem não diz de qual método fala. Além disso, a lista só traz Etapas classificatórias: uma análise documental eliminatória não aparece como opção.

![Recusa ao escolher só a Etapa que habilita](auditoria-configuracao-do-sorteio-2026-12-22/capturas/10-recusa-habilitacao.jpg)

### 4.1 O que acontece depois da Revisão

Na cópia descartável, levei dois enganos adiante. São eles que decidem a classificação da seção 5.

| Engano | Etapa e Revisão | Submissão | Homologação e publicação |
|---|---|---|---|
| Concurso já realizado (6115), no Edital 92/2027 | Nada acusam | **Recusada**: «O concurso 6115 da Loteria Federal já foi realizado, em 04/11/2026» | Não chegou lá |
| Evento do sorteio como extração (domingo, 14/02/2027), no Edital 91/2027 | Nada acusam | **Aceita**, com a informação «confira no calendário oficial que o concurso 6142 é o de 14/02/2027» | **Publicado**: o documento oficial declara a extração em 14/02/2027, às 10h |

**O que está demonstrado e o que não está.** Demonstrado, em banco descartável: o PDF oficial, e não só a prévia, sai com uma extração num dia em que a Loteria Federal não extrai (captura 18). Não demonstrado: que isso tenha acontecido num Edital real, nem o que o GPS faz no dia do sorteio com essa data.

![O documento publicado, com a extração num domingo](auditoria-configuracao-do-sorteio-2026-12-22/capturas/18-pdf-publicado.png)

## 5. Problemas, por impacto

Cada problema diz também **o que a correção mexe**: só a *interface*, ou também uma *regra* do domínio ou de uma spec vigente.

«Observado» é o que vi na interface. «Código» é leitura, sem execução.

### Crítico — leva um erro de preenchimento ao Edital publicado

| # | Problema | Correção | Evidência |
|---|---|---|---|
| S-01 | **Risco de publicar uma extração incompatível.** Duas datas são confundidas: a lista de Eventos induz a declarar o dia do sorteio da comissão como dia da extração. Nada confere dia, dia da semana e concurso entre si, e o Edital é publicado assim. | *Interface* para distinguir as datas; *regra* para conferi-las | Observado até o documento publicado, em banco descartável; capturas 13, 17 e 18 |

### Alto — fazem errar, travam ou obrigam a decifrar o sistema

| # | Problema | Correção | Evidência |
|---|---|---|---|
| S-05 | **A tela deixa acreditar que a data mudou.** Com uma data já informada, escolher um Evento não tem efeito: salva, e a data antiga continua. A precedência é a especificada; o defeito é a tela não dizer qual data vale. | *Interface* | Observado |
| S-02 | **Aviso tardio de concurso já realizado.** A etapa e a Revisão dizem «sem pendência»; só a submissão recusa. O exemplo do campo («6115») é um concurso realizado. | *Interface* para o estado e o exemplo; *regra* para avisar antes | Observado; captura 7 |
| S-04 | **«Só entre habilitados» não se configura.** É recusado com mensagem que contradiz a tela, obriga a redigitar o método em cada Perfil e não oferece Etapa eliminatória. | *Interface* na mensagem; *regra* no resto | Observado; captura 10 |
| S-06 | Sete campos pedem que se declare o que bastaria conferir. Seis têm uma resposta só, duas equivalentes ou uma frase que o sistema escreve; os de lista nascem «Não declarado». | *Interface* quando já vêm preenchidos; *regra* para o GPS propor do zero | Observado e código; seção 2.1 |
| S-07 | Nenhuma ajuda visível junto dos campos. Ela existe só para leitor de tela e no «Como preencher», no alto da página, que explica 2 dos 10 campos. «Como a ocorrência decorre da data programada» é obrigatório e não tem explicação em lugar nenhum. | *Interface* (ver D-1) | Observado; capturas 1, 2 e 4 |
| S-08 | Recusas uma por vez, no alto da página, com identificadores internos, sem apontar o campo nem dizer se o método é o do Edital ou o do Perfil. | *Interface* nas frases; *regra* para listar todas e apontar o campo | Observado; capturas 5 e 6 |
| S-09 | Sob sorteio o cartão continua perguntando o que é da pontuação: Etapas com peso, combinação, normalização e desempate. O bloco do método nasce fechado, «ainda não declarado». | *Regra*: o desempate é publicado mesmo sob sorteio | Observado; captura 3 |
| S-10 | O cartão diz «usa o método comum» e, aberto, mostra dez campos em branco com «Não declarado». Convida a preencher «apenas se precisar de método distinto», sem dizer que é tudo ou nada. | *Interface* | Observado; captura 15 |
| S-11 | Os estados não dizem a verdade: o bloco diz «declarado» sem extração e com extração inviável; a tabela diz «sem pendência» nos três Perfis com um impeditivo no Edital. | *Interface* | Observado; capturas 12 e 16 |
| S-12 | A consequência só aparece quatro etapas depois. A frase clara do Edital já existe e só se lê na Revisão; as datas que a comissão terá de cumprir não aparecem antes da publicação. | *Interface* | Observado; captura 9 |

![O método comum vazio: nove campos, nenhuma ajuda](auditoria-configuracao-do-sorteio-2026-12-22/capturas/01-metodo-comum-vazio.jpg)

![O cartão sob sorteio](auditoria-configuracao-do-sorteio-2026-12-22/capturas/03-cartao-sob-sorteio.jpg)

### Médio

| # | Problema | Correção | Evidência |
|---|---|---|---|
| S-13 | Três vocabulários para a mesma coisa (tabela abaixo). | *Interface*, em várias telas (ver D-6) | Observado |
| S-14 | Quatro colunas truncam frases e listas; a resposta da Caixa cabe numa coluna de ~200 px e desce por 12 linhas. | *Interface* | Capturas 7 e 12 |
| S-15 | No Edital que partiu de modelo, o impeditivo cita `occurrence` e `occurrenceAt` e fala em «Edital reaproveitado». | *Interface* | Captura 11 |
| S-16 | A simulação é o melhor recurso da tela, mas abre vazia no cadastro de reserva («ninguém concorreu»), usa «faixa», «recorte» e «linha geral do quadro», e não mostra o sorteio no tempo. | *Interface* | Capturas 8 e 14 |

| Composição | Revisão | PDF do Edital |
|---|---|---|
| Ocorrência que fixará a semente | Ocorrência | «resultado de “6142”» |
| Quando a ocorrência acontece | Quando | «de 14/02/2027, às 10h» |
| Como a ocorrência decorre da data programada | Derivação | Qual concurso |
| Como a regra de normalização será publicada | Semente | Semente |
| Como a regra de substituição será publicada | Se faltar | Se faltar |

### Risco previsto pela regra, e não defeito

**S-03 — um minuto para congelar.** Com inscrições até 23h59 e extração no dia seguinte, a relação precisa ser congelada antes da meia-noite. A `102` trata exatamente esse caso: «Ainda é viável, desde que o congelamento aconteça antes da meia-noite. A conferência de publicação não acusa.» A primeira versão deste relatório o chamou de crítico e «a confirmar»; a spec já respondia. **O risco operacional continua**: estar conforme a regra não significa oferecer tempo suficiente para trabalhar. Por isso ele fica registrado, com duas saídas: **mostrar a janela a quem compõe** (interface) e **decidir se a regra deve exigir mais tempo** (D-5).

### O que mudou na classificação

| # | Era | Ficou | Por quê |
|---|---|---|---|
| S-01 | Crítico | Crítico | Único sem barreira até a publicação |
| S-02 | Crítico | Alto | A submissão recusa; sobram o aviso tardio e o estado enganoso |
| S-03 | Crítico | Risco da regra | Previsto pela `102` |
| S-04 | Crítico | Alto | Trava a configuração, mas não publica errado |
| S-05 | Crítico | Alto | A precedência é especificada; o defeito é o retorno da tela |

### O que já funciona e a proposta preserva

- O método declarado uma vez para o Edital, e não sete vezes.
- «Conferir na Caixa», que não grava nada e diz o último concurso realizado.
- A mensagem da extração cedo demais: nomeia as datas e diz o que mudar (captura 16).
- A simulação, com semente fictícia e as listas de cada reserva.
- As frases da Revisão e do PDF, que já estão em linguagem de Edital.

## 6. Proposta

**Princípio:** o operador informa o que só ele sabe e confere o que o Edital vai declarar. O GPS pode propor uma regra; não pode assumi-la calado.

| Pergunta do Edital | Onde | Campos de hoje que ela reúne |
|---|---|---|
| Qual extração define a ordem? | Bloco do Edital | Quando a ocorrência acontece; Ocorrência que fixará a semente |
| Quem participa do sorteio? | Cartão do Perfil | Etapa que habilita a participar do sorteio |
| Quantos são chamados, e para onde seguem? | Cartão do Perfil | Regra de corte (sem mudança) |

Os outros sete campos do método continuam gravados e publicados como hoje. Mudam de papel: viram uma frase legível, marcada como sugestão e sempre à vista, para ser conferida. As três redações ficam editáveis em «Ajustar a redação que será publicada».

### As duas datas

| | Extração da Loteria Federal | Sorteio pela comissão |
|---|---|---|
| O que é | O dia em que saem os números | O dia em que a comissão obtém a semente e classifica a lista |
| Quem define | O calendário da Caixa | O Cronograma do Edital |
| Onde se declara | No sorteio do Edital | No Evento do Cronograma |
| Ordem | Depois do congelamento da relação | Depois da extração |

A proposta as separa de três modos, sem mudar regra: a ajuda diz que uma não é a outra; o caminho do sorteio mostra as duas em pontos diferentes; e uma linha abaixo do campo diz **qual data vale, de onde veio e em que dia da semana cai**. No engano reproduzido, ela diria «domingo, 14/02/2027, às 10h — tirada do Evento “Realização do Sorteio das vagas”».

![A linha da data que vale, nos dois enganos reproduzidos](auditoria-configuracao-do-sorteio-2026-12-22/capturas/w1-data-que-vale.jpg)

**Por que uma linha, e não uma escolha entre «usar Evento» e «informar outra data».** A escolha explícita é mais clara como controle, e continua disponível como alternativa (D-4). Três razões me fazem preferir a linha na primeira entrega:

- a escolha dá destaque ao Evento, que é justamente o caminho do engano: a lista oferece todos os Eventos, e o mais convidativo é o errado;
- o Evento é copiado, e não vinculado: se o Cronograma mudar depois, a data da extração não acompanha, e «usar Evento» prometeria isso;
- ela mexe na `202`, que mantém a lista disponível antes do campo e a primeira opção «Outro instante, informado abaixo» (FR-10508, UX-2201). Não precisa inverter a precedência: se um caminho desabilitar o outro, os dois nunca são preenchidos juntos na tela. A precedência continuaria necessária no servidor, para o envio sem script.

### Os wireframes

- **W1 — o sorteio do Edital, partindo de modelo.** A extração vem primeiro, marcada «a completar», com a linha que diz qual data vale; as regras, como frase, marcadas «sugestão do modelo»; em seguida, «Como sairá no Edital»; ao lado, o caminho do sorteio no tempo.
- **W2 — do zero, e as recusas.** O GPS propõe as regras; a gravação lista todas as faltas de uma vez, cada uma com o nome do campo e o caminho até ele.
- **W3 — o cartão do Perfil.** «Quem participa do sorteio» como escolha direta; uma linha dizendo qual sorteio vale; a frase do corte junto dos campos do corte; saem as perguntas de pontuação.
- **W4 — a Revisão.** O sorteio com os rótulos da composição, a janela do congelamento e uma linha por Perfil.

**Interface atual ou reorganização?** Para quem parte de modelo, basta aprimorar a tela. Para o sorteio do zero e para «só entre habilitados», não: o que atrapalha é a regra de tudo ou nada do método, e isso é do domínio. Por isso a proposta tem duas entregas.

**O que a proposta acrescenta, e por quê.** Nenhum campo novo. Quatro elementos de leitura, todos derivados de dado que o sistema já tem:

- *A linha da data que vale* — responde ao S-01 e ao S-05.
- *«Como sairá no Edital»* — responde ao S-12. É a frase que `publicacoes/` já compõe.
- *O caminho do sorteio* — responde ao S-03 e ao S-12. Usa o fim das inscrições, a data da extração e o Evento do Cronograma.
- *A tabela por Perfil na Revisão* — substitui um parágrafo por Perfil.

## 7. Comparativo

| | Hoje | Proposta | Entrega |
|---|---|---|---|
| Qual data vale como extração | Não se diz; o Evento escolhido pode ser ignorado | Uma linha com data, dia da semana e origem | 1ª |
| Extração em dia que não é de extração | Publicada sem aviso | Dia da semana à vista; conferência depende de decisão | 1ª e 2ª |
| Onde se lê o que será publicado | Revisão e PDF | Junto dos campos | 1ª |
| Onde se vê a dependência de datas | Numa recusa, depois de salvar | No caminho do sorteio | 1ª |
| Estado do bloco sem extração | «declarado» | «falta a extração» | 1ª |
| Ajuda junto do campo | Nenhuma visível | No bloco do Edital | 1ª (D-1) |
| Campos do método, partindo de modelo | 9 de mesmo peso, 2 vazios | 2 a informar e as regras a conferir, numa frase | 1ª |
| Campos do método dentro do cartão do Perfil | 11, em branco, a um clique | Só no Perfil com sorteio próprio | 1ª |
| Campos do método, do zero | 9 e uma lista | 2 a informar, 1 frase a escrever e as regras a conferir | 2ª |
| Tentativas para salvar o método do zero | 6, com 5 recusas | 1 lista com todas as faltas | 2ª |
| Sortear só entre habilitados | Redigitar o método em cada Perfil | Uma escolha no cartão | 2ª |
| Perguntas de pontuação no cartão sob sorteio | Até 4: Etapas com peso, combinação, normalização, desempate | Nenhuma | 2ª |
| Achar o número do concurso | Conta à mão, com o calendário da Caixa | Igual na 1ª; sugestão do sistema, se decidida | 2ª |
| Nome das coisas | Três vocabulários | Um, se decidido (D-6) | — |

Lado a lado, o mesmo momento — Edital que partiu de modelo, faltando a extração:

![Hoje](auditoria-configuracao-do-sorteio-2026-12-22/capturas/12-modelo-metodo-truncado.jpg)

![Proposta — W1](auditoria-configuracao-do-sorteio-2026-12-22/capturas/w1-proposta.jpg)

E o cartão do Perfil na proposta (W3), para comparar com a captura do cartão sob sorteio da seção 5:

![Proposta — W3](auditoria-configuracao-do-sorteio-2026-12-22/capturas/w3-proposta.jpg)

## 8. Encaminhamento

### Primeira entrega — evitar erros

Só interface: mesma regra, mesmo dado gravado, mesmo documento publicado. Cabe numa spec curta, do porte da `202`. Em ordem de prioridade:

1. **Distinguir as duas datas** (S-01): ajuda junto do campo e caminho do sorteio com a extração e o sorteio da comissão em pontos separados.
2. **Deixar inequívoca a data escolhida** (S-01, S-05): a linha com data, dia da semana e origem; quando há data informada e Evento escolhido, ela diz qual foi usada e como trocar.
3. **Corrigir os estados** (S-02, S-11): «falta a extração», «extração cedo demais»; o estado do sorteio do Edital refletido na coluna da ordem da tabela; e, com concurso declarado, dizer que a Caixa só é consultada no botão e na submissão.
4. **Corrigir as mensagens** (S-04, S-08, S-15): sem identificador interno e dizendo de qual método falam. O exemplo «6115» sai do campo.
5. **Mostrar o texto do Edital junto dos campos** (S-12): no bloco do sorteio e junto do corte.
6. **Reorganizar o bloco** (S-06, S-07, S-10, S-14): extração primeiro; regras preenchidas como frase a conferir; campos do método próprio só para quem o abre; largura inteira para a resposta da Caixa.
7. **Mostrar a janela para congelar** (S-03): no caminho do sorteio e na Revisão.
8. **Simulação** (S-16): população inicial diferente de zero no cadastro de reserva.

**Duas decisões antes de começar, resolvidas em 22/12/2026.** A D-6 foi decidida pelo usuário: os nomes mudam em **todas as telas de uma vez**. A D-1 segue a leitura abaixo, como premissa declarada na spec `207`, e continua aberta a objeção. A entrega está especificada em `specs/207-sorteio-sem-erro-de-preenchimento/`.

| # | Decisão | O que se sabe |
|---|---|---|
| D-1 | A regra «sem ajuda visível no cartão» (`030`, FR-428) alcança o bloco do método do Edital? | Leitura minha: não. A regra e o teste falam dos cartões de Perfil, Modalidade e marco. Nenhum documento afirma nem nega. Sem essa ajuda, o item 1 fica só no caminho do sorteio |
| D-6 | Trocar os nomes dos campos («Quando a extração acontece», «Número do concurso»), e em todas as telas de uma vez? | Ajuda a separar as datas. Os rótulos atuais estão na Revisão, na Retificação, no «O que mudou» público e em mais módulos, além de testes de contrato. Trocar só na composição criaria um quarto vocabulário |

Guardiões que esta entrega toca: `test_metodo_do_marco.py` (rótulos e exemplo), `test_acessibilidade_da_classificacao.py`, `test_visao_da_classificacao.py`, `test_vocabulario_da_composicao.py` («faixa» e «recorte» exigem definição no primeiro uso).

### Segunda entrega — mudar regras

Cada linha é uma decisão sua, e a spec traz só as aceitas.

| # | Decisão | Problema | O que muda |
|---|---|---|---|
| D-3 | **Participantes habilitados.** Declarar quem participa sem criar método próprio? Permitir Etapa eliminatória? | S-04 | Domínio: o método do Edital não aceita a Etapa que habilita, e o do Perfil é tudo ou nada |
| D-4 | **Data e concurso.** Conferir dia, dia da semana e concurso entre si? Sugerir o concurso a partir da data? Tornar exclusivos os dois caminhos, Evento ou outra data? Avisar concurso realizado antes da submissão? | S-01, S-02, S-05 | A `202` deixou o aviso do dia à espera da sua decisão; a precedência é da `051` e da `202`; a `116` diz que nenhuma tela consulta a Caixa ao abrir (FR-3644) e que a conferência é da submissão e da publicação (FR-3634) |
| D-2 | **Configuração proposta.** O GPS propõe as regras num Edital do zero, à vista e para conferência? | S-06 | O método nasce vazio de propósito, para não aplicar norma que o Edital não publicou. A favor: a `030` recusa perguntar o dedutível, e os modelos do GPS já trazem esses valores. A conferência explícita é a condição |
| D-5 | **Prazo mínimo para congelar.** Exigir mais que «antes da meia-noite»? | S-03 | Regra da `102`, vigente |
| D-7 | **Perguntas de pontuação sob sorteio.** Combinação e desempate saem da tela e do PDF? | S-09 | Conteúdo publicado: o desempate é impresso mesmo sob sorteio |
| D-8 | **Todas as faltas de uma vez**, cada uma no seu campo? | S-08 | A validação para na primeira falta e não informa o campo |

**D-4 é a que eu decidiria primeiro.** A primeira entrega torna o engano das datas visível, mas ainda depende de alguém ler; só a conferência o impede.

### Relação com as frentes em andamento

| Frente | Situação | Como a proposta se encaixa |
|---|---|---|
| `204` grupos de prioridade | Só documentos; 0 de 54 tarefas | Vai pôr um bloco antes dos marcos e uma caixa ao lado do corte. O bloco do sorteio fica onde a `053` o pôs — tabela, sorteio, cartões — e não disputa o lugar |
| `201` e `188` modelos | No ar | Os três modelos por sorteio chegam sem a extração: W1 é o caminho principal. As marcas «sugestão» e «a completar» são as da `199` |
| `202` instante por seletor | No ar desde 21/12 | Preservada: campo de data e hora, lista antes do campo, o digitado vence. A primeira entrega só torna visível a data que vale; o que ela deixou de fora fica para a D-4 |
| `199` mapa do certame | No ar | O caminho do sorteio e «Como sairá no Edital» reusam os componentes do mapa. Avaliar na spec se o caminho deve ser o próprio mapa, filtrado |
| `203` Guia do GPS | No ar, catálogo vazio | «Configurar um sorteio» é candidato a primeiro tutorial |
| Estudo da classificação, de 01/11 | Em branch, sem merge | Aposta em mostrar no cartão a frase do documento. A proposta segue a mesma linha; o sorteio tinha ficado fora daquele estudo |
| Um nome para cada ato, de 22/12 | Decidido | Os wireframes usam «Congelar a relação», «Obter a semente pública» e «Classificar a lista» |
| Design system (`175`) | Migrado; validação humana pendente | A regra «ajuda abaixo do campo» da auditoria do DS conflita com a regra dos cartões. A proposta só põe ajuda no bloco do Edital |
| `198`, redesenho da tela de condução do sorteio | Fora de escopo lá | Não tocado aqui |

## 9. O que não foi verificado

- **A execução do sorteio.** Não congelei relação nem obtive semente. A janela do congelamento vem da `102`, e não de um sorteio rodado.
- **O que acontece no dia, com a data errada publicada.** Sei que o Edital é publicado; não rodei o sorteio dele.
- **Operadores.** É percurso e análise heurística. O relato original não foi reproduzido com quem o fez.
- **A tela de Retificação** do método.
- **Celular e acessibilidade.** Nem a tela atual nem os wireframes passaram por leitor de tela ou teclado. A tela atual não foi vista a 375 px; os wireframes só foram conferidos quanto à largura, e não transbordam.
- **O cenário F** (sorteio próprio de um Perfil).
- **A equivalência das duas regras de normalização**: leitura de código.

## 10. O que ficou no ambiente

- Banco `ps_sorteio_auditoria`, com os quatro Editais de teste, e a cópia `ps_sorteio_submissao`, com o 91/2027 publicado.
- Uma entrada `sorteio-auditoria` (porta 8205) no `.claude/launch.json`, **sem commit**.
- Esta auditoria, os wireframes e as capturas, **sem commit**.
