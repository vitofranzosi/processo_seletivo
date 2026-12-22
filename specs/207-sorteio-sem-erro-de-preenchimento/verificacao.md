# Verificação: Configurar o sorteio sem erro de preenchimento

Feita em 22/12/2026, na branch `claude/sorteio-configuracao-audit-5c5858`, sobre a `main` em `97c7b486`.

## Suíte

Contra PostgreSQL, em quatro partes ao mesmo tempo, cada uma com o seu banco. A rodada inteira deu 25.726 passando,
51 pulados e 52 falhas ou erros, e **a suíte inteira não foi repetida depois das correções**: cada arquivo que falhou
foi corrigido e repetido, e passou. As causas:

| Quantas | Causa | O que se fez |
|---|---|---|
| 43 | O arquivo do modelo sintético da `201` foi reescrito no meio da rodada: a chamada passou `tests/*.py`, que inclui `referencia_sintetica.py`, o gerador dele. A suíte normal não o coleta | Arquivo restaurado do `HEAD`; os cinco arquivos de teste repetidos passam |
| 6 | Testes de integração que esperavam a frase antiga da recusa; status e código iguais | Texto esperado atualizado |
| 2 | Guardiões: a função nova fora do inventário das negativas, e a 207 fora da tabela do README | As duas linhas acrescentadas |
| 1 | O teste de tempo da ocupação, sob carga (0,135 s contra 0,019 s) | Isolado, passou cinco de cinco; o que mudou naquele caminho é uma palavra de uma frase |

Também passam: os 324 casos de JavaScript, `ruff check`, `ruff format --check`, `manage.py check` e
`makemigrations --check` (nenhuma migration).

## No navegador

Edital 93/2027 do banco de demonstração, como elaborador e gestor.

| O que se fez | O que se viu |
|---|---|
| Escolher só o Evento do sorteio (engano 1 da auditoria) | "O Edital vai declarar a extração de segunda-feira, 01/02/2027, às 10h — tirada do Evento…", antes de salvar |
| Escolher o Evento e informar outra data (engano 2) | Vale a informada, e a linha diz que o Evento "não está sendo usado: para usar a data dele, apague a informada" |
| Extração no dia seguinte ao fim das inscrições | "das 23h59 até a meia-noite: 1 minuto. É o tempo que a comissão terá, em cada Perfil" |
| Extração no próprio dia em que as inscrições terminam | Estado "extração cedo demais", e "Não há janela" no caminho |
| Apagar uma regra | "faltam as regras do sorteio", no bloco, no cartão e na tabela; o texto do Edital nomeia a que falta |
| Preencher um campo do sorteio próprio | O cartão deixa de dizer que usa o do Edital, e a tabela passa a "próprio deste marco: falta a extração" |
| Mudar a quantidade do corte | A frase do corte acompanha |
| Salvar | A data gravada é a que a linha dizia |
| Comparar "Como sairá no Edital" com o PDF da prévia | O mesmo texto |
| Conferir na Caixa | A resposta ocupa a largura do bloco |
| Salvar o sorteio próprio pela metade | "Sorteio próprio do marco SORTEIO-010: Falta «Algoritmo do sorteio»", com o digitado preservado |
| Simular um Perfil de cadastro de reserva (Edital 76/2027) | Abre com dez inscritos; com o painel aberto, o bloco vai para uma coluna |
| Revisão | Traz "Tempo para congelar a relação" |
| Como homologador, em somente leitura | A leitura aparece, sem pedir nada ao servidor |
| Retificação de três Editais e tela do sorteio de um | Só os nomes novos |
| 375 px e 1280 px | Sem rolagem horizontal |
| Teclado | O foco vai da lista para a data; nenhum identificador repetido |
| Console | Nenhuma recusa da política de conteúdo; os dois registros de erro são do htmx, do pedido que o seguinte cancela |

## Revisão do código

Feita depois da suíte, sobre o diff inteiro do Python, do JavaScript e dos templates da etapa. Nenhuma regra, ordem de
acusação, código ou status mudou na condução do sorteio nem na validação. Corrigido, com teste ou no navegador:

| Achado | Correção |
|---|---|
| O cartão mandava o marco inteiro num GET. O gunicorn recusa por padrão linha acima de 4.094 bytes, e um sorteio próprio com cerca de dois critérios de desempate passava disso: a leitura pararia, calada, só em produção | Vai só o que a leitura lê: 2.787 bytes no caso medido, sem depender dos critérios |
| Pedido que falhava deixava a leitura antiga na tela, afirmando uma data que já não estava no campo | A linha diz que não foi possível atualizar e manda salvar para conferir |
| 31/12/9999 às 23h59 derrubava a leitura com erro 500 | Tratada como data que não se lê |
| Com o sorteio do Edital apagado na tela, o próprio ainda se dizia "diferente do comum", lido do gravado | Vale o que está na tela |
| Data escolhida de um Evento que mudou noutra aba era dita "informada no campo" | A linha diz que ela veio da lista |
| O registro da trilha ao observar a extração tinha mudado de "Ocorrência…" para "Extração…" | Voltou ao que era: a entrega não muda o que se grava |

**Achado que não é desta entrega, e não foi corrigido:** com 31/12/9999 às 23h59 já gravada como data da extração, a
Classificação e a Revisão respondem 500, em `retificacao._para_formulario`, que a 207 não tocou.

## O refinamento

Pedido pelo usuário antes do PR, e verificado depois de tudo o que está acima. A comparação das três versões, com
capturas e medidas nos dois cenários e nas duas larguras, está em
[tres-versoes.html](../../doc/auditoria-configuracao-do-sorteio-2026-12-22/tres-versoes.html).

**Suíte inteira repetida**, contra PostgreSQL, em partes ao mesmo tempo:

| Parte | Resultado |
|---|---|
| Interface e integração | 12.763 passando, 2 pulados, 1 falha |
| Todo o resto, menos o navegador | 13.063 passando, 24 pulados, 2 falhas |
| `tests/navegador`, com o Playwright | 134 passando, 2 pulados, 1 falha esperada pelo projeto |
| JavaScript | 324 passando |

- A falha da interface era defeito desta entrega: o "Desfazer" ia para a página, escondido e ativo, em somente leitura.
  Corrigido, com teste, e repetidos os 346 arquivos de teste que tratam desta etapa e do sorteio: 7.336 passando.
- As outras duas são testes de tempo, com suítes de outras sessões na máquina: a tela do corte (26 s, teto de 3 s) e a
  apuração (2,7 vezes a ordem, teto de 2). Isolados, passam quatro de quatro, no mesmo tempo da versão original.

**No navegador**, com script:

| O que se fez | O que aconteceu |
|---|---|
| Edital do zero, por teclado: data, concurso, "Usar estas regras", salvar | Gravou exatamente as regras dos modelos; a tela disse antes que ainda não estavam salvas |
| "Desfazer" | Os sete campos voltam a vazio, e a sugestão reaparece |
| Evento e data digitada juntos | As duas saídas resolvem, cada uma com o foco no campo que passa a valer |
| Extração no dia do fim das inscrições | "Cedo demais" junto da data |
| O mesmo sorteio nas três versões | O formulário envia os mesmos valores |

**Corrigido ao olhar a tela com desconfiança**: a primeira forma do botão que resolve as duas datas oferecia, num clique
e sem mostrar a data, o Evento do sorteio pela comissão, que é o engano da auditoria.

## A revisão do refinamento

Feita antes do PR, sobre o código do refinamento, que a primeira revisão não tinha visto. Corrigido:

| Achado | Correção |
|---|---|
| A ajuda mandava usar "Conferir na Caixa" para saber o último concurso, e com o número em branco o botão recusava | Em branco, ele responde o último concurso, o dia e o próximo anunciado (FR-11154) |
| Num Edital do zero o botão nunca servia: exigia a fonte, que a tela pede depois | Sem fonte escolhida, pergunta à Loteria Federal, e diz isso (FR-11155) |
| A resposta da Caixa ficava na tela depois de o concurso, a data ou a fonte mudarem | Ela sai, e o pedido ainda sem resposta é abandonado (FR-11156) |

Na mesma passada, a opção de cada Evento ganhou o dia da semana (FR-11157), e a lista e o campo da data, a mesma
largura. Percorrido no navegador do zero, com a Caixa de verdade, a 1280 e a 375 px: o último era o 6127, de sábado,
19/12/2026, e o 6139 em 30/01/2027 fica 12 extrações e 42 dias adiante.

**Suíte inteira repetida**, já com a `main` incorporada, em quatro partes: 25.930 passando, 26 pulados e 2 falhas, as
duas destes ajustes (um `%}` na folha e um teste que esperava a opção do Evento sem o dia da semana), corrigidas e
repetidas. `tests/navegador`: 134 passando. JavaScript: 324 passando.

## O que não foi verificado

- O teste com ao menos três pessoas (SC-4907) e o leitor de tela (SC-4908): são da equipe.
- A submissão e a publicação pela tela com os textos novos: cobertas pela suíte, e não percorridas à mão.
