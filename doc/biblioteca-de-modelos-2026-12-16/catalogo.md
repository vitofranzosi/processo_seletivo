# Catálogo da biblioteca inicial de Modelos de Edital

*16/12/2026 · versão 1.0.0 · gerado por `scripts/gerar_catalogo.py` a partir de
`scripts/catalogo.py` e das evidências de construção e de validação. Não edite à mão.*

Este catálogo apresenta os oito modelos construídos a partir de editais reais do Cefor/Ifes, para
avaliação de quem responde pelo produto. Cada modelo existe em três formas:

- **arquivo-modelo** (`modelos/<modelo>.json`): o arquivo de configuração do contrato oficial da
  importação (`gps.edital.configuracao/1`). Serve em qualquer instalação do GPS, pelo ponto de
  partida "Partir de um arquivo de configuração";
- **Modelo de Edital na biblioteca** de um banco local (`ps_modelos`): o registro nativo da `188`,
  que aponta a versão publicada de um Edital-base e aparece em "Modelos de Edital";
- **esta ficha**, com o edital de referência, as decisões, o que se revê e o que o modelo não faz.

## Como ler a situação de cada modelo

| Situação | O que quer dizer |
|---|---|
| Validado com limitações documentadas | Foi construído, publicado e aplicado sem recusa, e o que ele não representa do edital de referência está listado na ficha. Pode ser usado; as limitações não mudam quem é selecionado, ou ficam por conta de quem conduz. |
| Aguardando revisão de domínio | Foi construído e aplicado sem recusa, mas depende de uma decisão que o edital não escreve e que muda quem é convocado. A ficha diz qual. Use só depois de alguém do domínio a conferir. |

Nenhum modelo ficou "validado" sem ressalva, e isso é resultado, e não cautela: todo edital de
referência tem ao menos um documento com condição, que a inscrição do GPS não admite, e todo
cronograma vem sem hora. As famílias que o GPS não suporta estão no fim.

## O que é igual em todos os modelos

- **As datas são de referência.** São as do edital de origem, deslocadas um número inteiro de anos
  (52 ou 104 semanas), para o cronograma ficar no futuro e conservar os dias da semana e os
  intervalos. Todas se reveem, e o GPS lista cada uma no Edital derivado.
- **A hora que o edital não diz é o dia inteiro** (00h00 a 23h59). O cronograma do Cefor quase nunca
  traz hora, e o GPS exige uma.
- **Vagas, cursos, polos, funções, valores, contatos e textos são os do edital de referência.** O
  modelo não os troca por nomes genéricos: quem o usa vê um edital de verdade e o adapta. O GPS os
  lista como "itens a revisar".
- **O texto das seções carrega as remissões do original** ("conforme o item 5.4", "Anexo I"). O GPS
  renumera os itens e não tem aqueles anexos, e avisa de cada remissão sem destino. São as
  advertências mais numerosas de todo modelo, e são revisão de texto, e não defeito de estrutura.
- **Nenhum dado de candidato, inscrição, avaliação ou resultado** do edital de origem entra.

## Os modelos, num relance

| # | Modelo | Categoria | Edital de referência | Situação |
|---|---|---|---|---|
| 1 | Ingresso em curso por sorteio, sem reserva de vagas | Estudantes | 58/2026 | Validado com limitações documentadas |
| 2 | Chamada pública com cadastro por sorteio e documentos na convocação | Estudantes | 69/2026 | Validado com limitações documentadas |
| 3 | Ingresso em curso por sorteio, com reserva de vagas e heteroidentificação | Estudantes | 28/2026 | Validado com limitações documentadas |
| 4 | Ingresso em curso por análise de títulos, com reserva de vagas | Estudantes | 154/2025 | Aguardando revisão de domínio |
| 5 | Seleção de bolsistas por títulos e entrevista, com vagas por código | Bolsistas | 14/2026 | Validado com limitações documentadas |
| 6 | Cadastro de reserva por títulos, com reserva de vagas por ordem de convocação | Tutores | 89/2026 | Aguardando revisão de domínio |
| 7 | Cadastro de reserva de professores por títulos e prova de desempenho didático | Bolsistas | 114/2026 | Aguardando revisão de domínio |
| 8 | Seleção de bolsista de pesquisa ou extensão por carta e entrevista | Bolsistas | 47/2025 | Validado com limitações documentadas |

## 1. Ingresso em curso por sorteio, sem reserva de vagas

**Categoria na biblioteca:** Estudantes · **Família:** E1 · **Versão:** 1.0.0 · **Situação:** Validado com limitações documentadas

**Quando usar.** Oferta de vagas em cursos de formação inicial e continuada, de idiomas ou de vagas remanescentes, em que todos concorrem na mesma lista. A ordem sai de um sorteio público e só a documentação dos sorteados é analisada, até completar as vagas e os suplentes de chamada imediata.

**De onde vem.** Edital 58/2026 do Cefor/Ifes, comparado com 125/2024, 5/2026, 1/2025, 59/2026, 77/2026, 78/2026, 158/2024. A família tem 21 publicações no acervo inventariado.

**O que vem pronto.** 3 Perfis, 15 Eventos no Cronograma, 1 Etapa, 7 documentos exigidos e 13 seções redigidas. Na biblioteca do GPS, o cartão mostra: Sorteio, 1 Etapa, Cadastro de reserva, Recurso previsto.

**Como a seleção acontece.**

1. Análise documental dos candidatos sorteados — apto ou inapto.

Ao final, a classificação é por sorteio.

**O que foi decidido além do arquivo** (a Classificação e o que mais a importação não traz):

| O quê | Valor no modelo | Natureza | Fundamento |
|---|---|---|---|
| Cadastro de reserva dos Perfis | Ilimitado | interpretação | Itens 6.9 e 6.11: os suplentes são chamados pela ordem do sorteio, sem número máximo, inclusive em nova oferta dentro da validade. O edital não usa a expressão «cadastro de reserva». |
| Análise documental dos sorteados | Etapa decisória (Deferida/Indeferida), eliminatória e não classificatória | do edital | Itens 6.3 e 6.7: a documentação incompleta indefere e chama o próximo. |
| Forma da ordem | Sorteio, um marco por curso | do edital | Item 6.3: o sorteio determina a ordem de classificação dos candidatos. |
| Fonte da semente do sorteio | Loteria Federal: a primeira extração de quarta ou sábado depois do fim das inscrições | exigência do GPS | O edital sorteia com software próprio e semente local (item 6.2). O GPS só sorteia com semente de fonte pública externa declarada no Edital, posterior ao congelamento da relação de participantes, e a Loteria Federal é a única fonte de produção. A extração é de cada certame: não acompanha o modelo. |
| Corte do sorteio | Alvo: as vagas do curso; excedente: 30; governa a análise documental; admite continuação | do edital | Item 6.3 (analisa-se até o número de vagas, e o próximo a cada indeferimento) e item 6.10 (até 30 suplentes por código para chamada imediata). |
| Recurso do resultado do sorteio e da análise documental | Admite, por 3 dias corridos contados da divulgação | interpretação | Item 7.1 (cabe recurso quanto ao resultado preliminar) e Anexo I, linhas 7 e 8: o resultado sai num dia e o período de recurso vai até três dias depois. O edital não escreve o prazo em dias; o número sai do cronograma. |
| Forma de convocação | Por publicação | interpretação | Item 6.11: a convocação é publicada no sítio do processo seletivo. O item 8.3 prevê e-mail só para a regularização do indeferido. |
| Hora dos Eventos que o edital publica só com a data | Início às 00h00 e término às 23h59 (o dia inteiro) | exigência do GPS | O GPS exige hora em todo Evento, e o cronograma do Cefor quase nunca a escreve (achado A-1 da importação). O dia inteiro é a resposta que não encurta prazo nenhum. |

**Reveja sempre, a cada uso:**

- Cursos (Perfis), vagas e requisitos de cada um
- Todas as datas e horas do Cronograma, inclusive o início de cada turma
- A extração da Loteria Federal do sorteio (o modelo não a traz)
- Os textos de «Informações gerais» (descrição e matriz de cada curso) e os contatos
- O comprovante eleitoral cita a eleição de 2024

O GPS lista no Edital derivado, por regra dele: 3 de vagas, 15 de datas, 13 de textos.

**Limitações conhecidas:**

- O alistamento militar, exigido só de candidatos do sexo masculino, não entra: o GPS só admite condição em documento da convocação (achado A-2).
- As turmas de um mesmo curso (1ª e 2ª, com vagas próprias) não têm representação: o Perfil guarda o total do curso, e as turmas aparecem só como Eventos de início.
- O Requerimento de Matrícula entra como documento exigido, e não pelo Requerimento nativo do GPS.

A importação oficial deixou de fora, e disse por quê:

- 1 × documento com condição que o GPS não admite na inscrição

**O que o Edital derivado acusa ao nascer** (pendências legítimas):

- impede a submissão: falta declarar a extração do sorteio deste certame
- 17 × advertência: remissão a item que o documento do GPS renumerou
- 5 × advertência: o texto cita um Anexo que o Edital ainda não tem
- 3 × advertência: remissão a «Quadro N», que no documento do GPS é «Tabela N»
- 1 × advertência: Etapa sem Evento de execução no Cronograma
- 1 × advertência: a seção de validade repete o prazo já declarado
- 1 × advertência: prazos de recurso a conferir com o Cronograma

**Validação.** Aplicado a um Edital novo de outra Unidade: aprovado. Contagens iguais à versão-base; 0 identidade em comum com a base (55 conferidas); nenhuma referência quebrada; nenhum dado operacional; versão-base inalterada depois de o derivado ser personalizado. A prévia do documento tem 13 páginas.

**Arquivos.** [extração](extracoes/edital-058-2026.json) · [arquivo-modelo](modelos/ingresso-por-sorteio-sem-reserva.json) · [construção](evidencias/construcao/ingresso-por-sorteio-sem-reserva.json) · [validação](evidencias/validacao/ingresso-por-sorteio-sem-reserva.json) · [prévia](evidencias/validacao/previa-ingresso-por-sorteio-sem-reserva.pdf)

## 2. Chamada pública com cadastro por sorteio e documentos na convocação

**Categoria na biblioteca:** Estudantes · **Família:** E1b · **Versão:** 1.0.0 · **Situação:** Validado com limitações documentadas

**Quando usar.** Chamada pública para preencher vagas remanescentes de um curso por um cadastro sorteado. A inscrição não pede documento nenhum; a ordem sai de um sorteio público, e os documentos da matrícula são entregues só por quem é convocado, na ordem sorteada, até as vagas se completarem.

**De onde vem.** Edital 69/2026 do Cefor/Ifes, comparado com 76/2026, 3/2026, 97/2025, 141/2024, 71/2024. A família tem 8 publicações no acervo inventariado.

**O que vem pronto.** 1 Perfil, 7 Eventos no Cronograma, nenhuma Etapa, 11 documentos exigidos e 8 seções redigidas. Na biblioteca do GPS, o cartão mostra: Sorteio, Cadastro de reserva, Documentos na convocação.

Ao final, a classificação é por sorteio.

**O que foi decidido além do arquivo** (a Classificação e o que mais a importação não traz):

| O quê | Valor no modelo | Natureza | Fundamento |
|---|---|---|---|
| Cadastro de reserva do Perfil | Ilimitado | interpretação | Itens 7.1 e 7.2: o sorteio classifica o cadastro, e os suplentes são convocados enquanto houver vaga e prazo no calendário acadêmico. O edital não diz o tamanho do cadastro. |
| Forma da ordem e corte | Sorteio; alvo: as vagas remanescentes; sem excedente; não governa Etapa; admite continuação | do edital | Itens 4.1 e 7.1 a 7.3: a ordem é a do sorteio, e as vagas não ocupadas são preenchidas pela convocação de suplentes. |
| Recurso contra o resultado do sorteio | Não admite | do edital | O edital não prevê recurso; só a impugnação do próprio edital (item 8.2). |
| Fonte da semente do sorteio | Loteria Federal: a primeira extração de quarta ou sábado depois do fim das inscrições | exigência do GPS | O edital sorteia com software próprio e semente local. O GPS só sorteia com semente de fonte pública externa declarada no Edital, posterior ao congelamento da relação de participantes, e a Loteria Federal é a única fonte de produção. A extração é de cada certame: não acompanha o modelo. |
| Forma de convocação | Por publicação | do edital | Item 7.2: os suplentes são convocados por publicação no sítio do Cefor. |
| Hora dos Eventos que o edital publica só com a data | Início às 00h00 e término às 23h59 (o dia inteiro) | exigência do GPS | O GPS exige hora em todo Evento, e o cronograma do Cefor quase nunca a escreve (achado A-1 da importação). O dia inteiro é a resposta que não encurta prazo nenhum. |

**Reveja sempre, a cada uso:**

- O curso, as vagas remanescentes e o edital de onde elas vêm
- Todas as datas do Cronograma e o horário de entrega dos documentos
- A extração da Loteria Federal do sorteio (o modelo não a traz)
- A lista de documentos da matrícula: o edital de origem traz duas versões dela
- Se as reservas de vagas do edital de origem das vagas se aplicam à chamada

O GPS lista no Edital derivado, por regra dele: 1 de vagas, 7 de datas, 8 de textos.

**Limitações conhecidas:**

- A reclassificação de quem perde o prazo de entrega (volta a ser convocado depois de esgotada a lista, item 6.3) não tem representação: fica só no texto.
- A entrega presencial de documentos, inclusive por procurador, é conduzida fora do sistema ou pelos documentos da convocação; o modelo os traz como documentos da convocação.

**O que o Edital derivado acusa ao nascer** (pendências legítimas):

- impede a submissão: falta declarar a extração do sorteio deste certame
- 2 × advertência: o texto cita um Anexo que o Edital ainda não tem
- 1 × advertência: remissão a item que o documento do GPS renumerou
- 1 × advertência: prazos de recurso a conferir com o Cronograma

**Validação.** Aplicado a um Edital novo de outra Unidade: aprovado. Contagens iguais à versão-base; 0 identidade em comum com a base (44 conferidas); nenhuma referência quebrada; nenhum dado operacional; versão-base inalterada depois de o derivado ser personalizado. A prévia do documento tem 8 páginas.

**Arquivos.** [extração](extracoes/edital-069-2026.json) · [arquivo-modelo](modelos/chamada-publica-por-sorteio.json) · [construção](evidencias/construcao/chamada-publica-por-sorteio.json) · [validação](evidencias/validacao/chamada-publica-por-sorteio.json) · [prévia](evidencias/validacao/previa-chamada-publica-por-sorteio.pdf)

## 3. Ingresso em curso por sorteio, com reserva de vagas e heteroidentificação

**Categoria na biblioteca:** Estudantes · **Família:** E2 · **Versão:** 1.0.0 · **Situação:** Validado com limitações documentadas

**Quando usar.** Oferta de vagas em especialização ou aperfeiçoamento, por polo, com reserva para pessoas com deficiência e para pretos, pardos e indígenas. A ordem sai de um sorteio público em cada lista; depois vêm a análise documental dos sorteados, a verificação da condição de pessoa com deficiência e a heteroidentificação, com resultado e recurso próprios.

**De onde vem.** Edital 28/2026 do Cefor/Ifes, comparado com 149/2024, 35/2026, 57/2026, 102/2026, 63/2022. A família tem 25 publicações no acervo inventariado.

**O que vem pronto.** 7 Perfis, 17 Eventos no Cronograma, 3 Etapas, 10 documentos exigidos e 14 seções redigidas. Na biblioteca do GPS, o cartão mostra: Sorteio, Ações afirmativas, 3 Etapas, Cadastro de reserva, Recurso previsto, Documentos na convocação.

**Como a seleção acontece.**

1. Análise da documentação dos candidatos sorteados — apto ou inapto.
2. Verificação da veracidade da autodeclaração (PPI): heteroidentificação e análise documental — apto ou inapto.
3. Verificação da elegibilidade às vagas reservadas para Pessoas com Deficiência — apto ou inapto.

Ao final, a classificação é por sorteio.

**O que foi decidido além do arquivo** (a Classificação e o que mais a importação não traz):

| O quê | Valor no modelo | Natureza | Fundamento |
|---|---|---|---|
| Datas que o edital de origem traz com o ano errado | Início das inscrições e resultado dos recursos corrigidos para 2026 | interpretação | O Anexo I escreve 07/04/2025 e 12/06/2025 num cronograma de 2026. A extração guarda o erro; o arquivo-modelo usa o ano das linhas vizinhas antes de deslocar o calendário. O Evento «Início das aulas», com duas datas em duas versões do anexo, não entra. |
| Cadastro de reserva dos Perfis | Ilimitado | interpretação | Item 8.11: os suplentes são chamados pela ordem do sorteio, sem número máximo. O edital não usa a expressão «cadastro de reserva». |
| Forma da ordem e corte | Sorteio em cada lista; alvo: a linha do quadro de vagas; excedente: 15; governa a análise documental; admite continuação | do edital | Itens 8.3, 8.6 e 8.7 a 8.9 (um sorteio da ampla com todos e, em seguida, o das reservas) e item 8.12 (até 15 suplentes por código de vaga). |
| Reversão de vagas | Por esgotamento: a vaga reservada vai à ampla do mesmo polo quando a lista não tem aprovados | do edital | Item 4.3: «havendo ausência de candidatos aprovados». |
| Análise documental, verificação da autodeclaração e verificação PcD | Três Etapas decisórias, eliminatórias e não classificatórias | interpretação | Itens 6, 7 e 8.3. O edital descreve os três procedimentos e não usa as palavras «eliminatória» e «classificatória». |
| Verificação da autodeclaração (PPI) | Etapa restrita à lista PPI; indeferido ou ausente sai da reserva e segue na ampla; convocação, resultado preliminar, recurso e resultado próprios | do edital | Itens 6.9.15 e 8.10, e as linhas 11 a 15 do Anexo I. |
| Verificação da elegibilidade às vagas de pessoas com deficiência | Etapa restrita à lista PcD, com os rótulos «Elegível» e «Não elegível»; o não elegível sai da reserva e segue na ampla | interpretação | Itens 7.2 e 7.3 (a equipe verifica a elegibilidade) e 4.3.1 (quem concorre à reserva concorre também à ampla). O edital não escreve o efeito. |
| Recurso do resultado do sorteio e da análise documental | Admite, por 2 dias corridos contados da divulgação | interpretação | Item 9.1 e Anexo I, linhas 8 e 9: o número sai do cronograma. |
| Fonte da semente do sorteio | Loteria Federal: a primeira extração de quarta ou sábado depois do fim das inscrições | exigência do GPS | O edital sorteia com software próprio e semente local. O GPS só sorteia com semente de fonte pública externa declarada no Edital, posterior ao congelamento da relação de participantes, e a Loteria Federal é a única fonte de produção. A extração é de cada certame: não acompanha o modelo. |
| Forma de convocação | Por publicação | interpretação | O edital publica resultados e convocações na página do processo seletivo, e não declara com estas palavras a forma. O GPS exige a declaração de todo Perfil que corta. |
| Hora dos Eventos que o edital publica só com a data | Início às 00h00 e término às 23h59 (o dia inteiro) | exigência do GPS | O GPS exige hora em todo Evento, e o cronograma do Cefor quase nunca a escreve (achado A-1 da importação). O dia inteiro é a resposta que não encurta prazo nenhum. |

**Reveja sempre, a cada uso:**

- Polos (Perfis) e o quadro de vagas de cada lista em cada polo
- Percentuais e a norma que fundamenta cada reserva
- Todas as datas do Cronograma, sobretudo as da verificação da autodeclaração
- A extração da Loteria Federal do sorteio (o modelo não a traz)
- Os textos de «Informações gerais» (matriz curricular) e os contatos
- O comprovante eleitoral cita a eleição de 2024
- O nome da Etapa de verificação usa a palavra «heteroidentificação», que o candidato lê

O GPS lista no Edital derivado, por regra dele: 7 de vagas, 14 de fundamentos, 17 de datas, 14 de textos.

**Limitações conhecidas:**

- O alistamento militar e os dois documentos exigidos só de candidatos indígenas não entram: o GPS só admite condição em documento da convocação (achado A-2).
- A regra de unanimidade da comissão de verificação não foi configurada: o edital de referência não diz quantos membros avaliam cada candidato.
- A ampla concorrência não é lista com nome neste edital: o GPS avisa que as duas Modalidades contam como reservadas, que é o que o edital quer.
- A sequência de convocação das vagas que surgirem depois não é declarada pelo edital.

A importação oficial deixou de fora, e disse por quê:

- 3 × documento com condição que o GPS não admite na inscrição

**O que o Edital derivado acusa ao nascer** (pendências legítimas):

- impede a submissão: falta declarar a extração do sorteio deste certame
- 15 × advertência: remissão a item que o documento do GPS renumerou
- 7 × advertência: ampla concorrência não declarada como lista
- 7 × advertência: sequência de convocação não declarada
- 6 × advertência: o texto cita um Anexo que o Edital ainda não tem
- 3 × advertência: remissão a «Quadro N», que no documento do GPS é «Tabela N»
- 1 × advertência: Etapa sem Evento de execução no Cronograma
- 1 × advertência: nome de Etapa com o termo «heteroidentificação»
- 1 × advertência: prazos de recurso a conferir com o Cronograma

**Validação.** Aplicado a um Edital novo de outra Unidade: aprovado. Contagens iguais à versão-base; 0 identidade em comum com a base (116 conferidas); nenhuma referência quebrada; nenhum dado operacional; versão-base inalterada depois de o derivado ser personalizado. A prévia do documento tem 20 páginas.

**Arquivos.** [extração](extracoes/edital-028-2026.json) · [arquivo-modelo](modelos/ingresso-por-sorteio-com-reserva.json) · [construção](evidencias/construcao/ingresso-por-sorteio-com-reserva.json) · [validação](evidencias/validacao/ingresso-por-sorteio-com-reserva.json) · [prévia](evidencias/validacao/previa-ingresso-por-sorteio-com-reserva.pdf)

## 4. Ingresso em curso por análise de títulos, com reserva de vagas

**Categoria na biblioteca:** Estudantes · **Família:** E3 · **Versão:** 1.0.0 · **Situação:** Aguardando revisão de domínio

**Quando usar.** Oferta de vagas em especialização, por polo, em que os candidatos são classificados pela pontuação de um barema de títulos e experiência, com reserva para pessoas com deficiência e para pretos, pardos e indígenas, análise documental e heteroidentificação.

**De onde vem.** Edital 154/2025 do Cefor/Ifes, comparado com 56/2024, 24/2026. A família tem 7 publicações no acervo inventariado.

**O que vem pronto.** 5 Perfis, 13 Eventos no Cronograma, 4 Etapas, 12 documentos exigidos e 13 seções redigidas. Na biblioteca do GPS, o cartão mostra: Classificação por pontuação, Ações afirmativas, Barema, 4 Etapas, Cadastro de reserva, Recurso previsto.

**Como a seleção acontece.**

1. Prova de Títulos (Histórico Profissional e Acadêmico) — com nota, com barema de 5 critérios.
2. Análise da documentação para matrícula e dos documentos específicos das vagas reservadas — apto ou inapto.
3. Verificação da veracidade da autodeclaração dos candidatos PPI — apto ou inapto.
4. Verificação da elegibilidade dos candidatos às vagas reservadas para pessoas com deficiência — apto ou inapto.

Ao final, a classificação é por pontuação.

**O que foi decidido além do arquivo** (a Classificação e o que mais a importação não traz):

| O quê | Valor no modelo | Natureza | Fundamento |
|---|---|---|---|
| Quadro de vagas de cada polo | 27 de ampla concorrência, 3 PcD e 10 PPI (40 vagas) | interpretação | O edital reparte cada polo em duas partes — público geral (25, 2 e 9) e professores da SECTI (2, 1 e 1) — e o GPS não tem como reservar vagas de um Perfil a um público. O quadro do modelo soma as duas partes: as listas ficam certas, e a reserva da SECTI se perde. **É a decisão que a revisão de domínio precisa tomar**: somar, ou abrir dois Perfis por polo. |
| Forma da ordem e corte | Pontuação da Prova de Títulos (peso 1); alvo: a linha do quadro; governa a análise documental; admite continuação | interpretação | Itens 6.1 a 6.3 (classificação pela pontuação, de 0 a 100) e 11.2 («próximo suplente»). O edital não diz quantos suplentes. |
| Desempate | 1º maior experiência profissional no perfil, em meses; 2º o mais idoso | do edital | Item 6.4. Os dois valores entram como fatos declarados pelo candidato na inscrição. |
| Reversão de vagas | Por saldo: as vagas reservadas não preenchidas vão à ampla concorrência | do edital | Item 4.3: «na hipótese do não preenchimento total». |
| Verificação da autodeclaração (PPI) e verificação PcD | Etapas restritas às listas PPI e PcD; indeferido ou ausente sai da reserva e segue na ampla; a da autodeclaração tem resultado e recurso próprios | interpretação | Item 7.9.16 (o indeferido é mantido na ampla concorrência) e linhas 7 a 11 do Anexo I. O efeito da ausência e o da verificação PcD não estão escritos. |
| Caráter das Etapas | Prova de Títulos classificatória; as três verificações, eliminatórias | interpretação | O edital não declara o caráter de nenhuma Etapa. |
| Cadastro de reserva dos Perfis | Ilimitado | interpretação | Item 11.2: convoca-se «o próximo suplente», sem número. |
| Recurso da Prova de Títulos e da análise documental | Admite, por 2 dias corridos contados da divulgação | interpretação | Anexo I, linhas 4 e 5: o número sai do cronograma. |
| Forma de convocação | Por publicação | interpretação | O edital publica resultados e convocações na página do processo seletivo, e não declara com estas palavras a forma. O GPS exige a declaração de todo Perfil que corta. |
| Hora dos Eventos que o edital publica só com a data | Início às 00h00 e término às 23h59 (o dia inteiro) | exigência do GPS | O GPS exige hora em todo Evento, e o cronograma do Cefor quase nunca a escreve (achado A-1 da importação). O dia inteiro é a resposta que não encurta prazo nenhum. |

**Reveja sempre, a cada uso:**

- Polos, quadro de vagas e, se houver, a reserva para um público específico
- Percentuais e a norma que fundamenta cada reserva
- O barema: os critérios de residência no município do polo e de vínculo são da oferta
- Todas as datas do Cronograma (o de referência atravessa a virada do ano)
- Os contatos e os endereços dos polos

O GPS lista no Edital derivado, por regra dele: 5 de vagas, 10 de fundamentos, 13 de datas, 13 de textos.

**Limitações conhecidas:**

- A reserva de vagas para professores da SECTI, dentro de cada polo, não tem representação: o modelo soma as duas partes do quadro.
- O GPS avisa que o quadro dá 3 vagas à lista PcD onde o percentual publicado (5%) daria 2: é do edital de origem.
- Cinco documentos com condição (alistamento, dois de candidatos indígenas, declaração de residência em nome de terceiro e o dos professores da SECTI) não entram.
- O comprovante de colação de grau, entregue até 30 dias depois do início do curso, fica só no texto.

A importação oficial deixou de fora, e disse por quê:

- 5 × documento com condição que o GPS não admite na inscrição

**O que o Edital derivado acusa ao nascer** (pendências legítimas):

- nenhum impeditivo
- 16 × advertência: remissão a item que o documento do GPS renumerou
- 11 × advertência: Evento em ano diferente do ano do Edital
- 7 × advertência: o texto cita um Anexo que o Edital ainda não tem
- 5 × advertência: sequência de convocação não declarada
- 5 × advertência: quadro diferente do percentual publicado
- 2 × advertência: Etapa sem Evento de execução no Cronograma
- 2 × advertência: remissão a «Quadro N», que no documento do GPS é «Tabela N»
- 1 × advertência: prazos de recurso a conferir com o Cronograma

**Validação.** Aplicado a um Edital novo de outra Unidade: aprovado. Contagens iguais à versão-base; 0 identidade em comum com a base (127 conferidas); nenhuma referência quebrada; nenhum dado operacional; versão-base inalterada depois de o derivado ser personalizado. A prévia do documento tem 18 páginas.

**Arquivos.** [extração](extracoes/edital-154-2025.json) · [arquivo-modelo](modelos/ingresso-por-titulos-com-reserva.json) · [construção](evidencias/construcao/ingresso-por-titulos-com-reserva.json) · [validação](evidencias/validacao/ingresso-por-titulos-com-reserva.json) · [prévia](evidencias/validacao/previa-ingresso-por-titulos-com-reserva.pdf)

## 5. Seleção de bolsistas por títulos e entrevista, com vagas por código

**Categoria na biblioteca:** Bolsistas · **Família:** B1 · **Versão:** 1.0.0 · **Situação:** Validado com limitações documentadas

**Quando usar.** Seleção de bolsistas para funções com número certo de vagas por código (orientador, coordenador, equipe de apoio). A Prova de Títulos, com barema, escolhe quem vai à Entrevista; a nota final é a média das duas, e a lista final se limita a quem foi entrevistado.

**De onde vem.** Edital 14/2026 do Cefor/Ifes, comparado com 146/2025, 74/2025, 59/2025, 61/2026, 44/2025, 36/2026, 122/2022. A família tem 32 publicações no acervo inventariado.

**O que vem pronto.** 7 Perfis, 13 Eventos no Cronograma, 2 Etapas, 6 documentos exigidos e 10 seções redigidas. Na biblioteca do GPS, o cartão mostra: Classificação por pontuação, Barema, 2 Etapas, Cadastro de reserva, Recurso previsto.

**Como a seleção acontece.**

1. Prova de Títulos — com nota, com barema de 5 critérios.
2. Entrevista — com nota, com barema de 5 critérios.

Ao final, a classificação é por pontuação.

**O que foi decidido além do arquivo** (a Classificação e o que mais a importação não traz):

| O quê | Valor no modelo | Natureza | Fundamento |
|---|---|---|---|
| Caráter da Prova de Títulos | Classificatória, e não eliminatória | interpretação | O item 5.1 a chama de «classificatória e eliminatória», sem nota mínima: elimina-se quem não fica entre os convocados para a Entrevista. No GPS essa eliminação é o corte do marco, e uma Etapa eliminatória sem nota mínima impede a publicação. A extração guarda o caráter que o edital escreve. |
| Caráter da Entrevista | Classificatória, e não eliminatória | interpretação | O item 4.1 diz «eliminatórias e/ou classificatórias». A falta à Entrevista desclassifica (item 6.3), e não há nota mínima. |
| Marco da Prova de Títulos | Pontuação dos títulos; alvo fixo de 10 por código; governa a Entrevista; não admite continuação; desempate: o mais idoso | do edital | Itens 5.5, 6.1 e 6.6: até 10 candidatos por código vão à Entrevista, e quem não é convocado para ela não é classificado. |
| Marco da classificação final | Média ponderada da Prova de Títulos e da Entrevista, com pesos iguais; alvo: as vagas do código; excedente: 9; não admite continuação | interpretação | Item 9.1 (média aritmética das duas notas) e 9.3. O excedente de 9 completa os dez entrevistados: a lista final não passa deles. |
| Desempate da classificação final | 1º o mais idoso; 2º maior experiência na docência em EaD, em meses | do edital | Item 9.2, alíneas a e b. A alínea c (ter feito o curso Moodle) não entra: ver limitações. |
| Cadastro de reserva dos Perfis | Limitado (o número vem do corte: nove por código) | interpretação | O edital não declara cadastro de reserva; a validade de dois anos e a lista de classificados por código o supõem. |
| Recursos | Prova de Títulos: 3 dias corridos; classificação final: 2 dias corridos | interpretação | Anexo I, linhas 4 e 5 e linhas 10 e 11: os números saem do cronograma. |
| Forma de convocação | Por publicação | interpretação | O edital publica resultados e convocações na página do processo seletivo, e não declara com estas palavras a forma. O GPS exige a declaração de todo Perfil que corta. |
| Hora dos Eventos que o edital publica só com a data | Início às 00h00 e término às 23h59 (o dia inteiro) | exigência do GPS | O GPS exige hora em todo Evento, e o cronograma do Cefor quase nunca a escreve (achado A-1 da importação). O dia inteiro é a resposta que não encurta prazo nenhum. |

**Reveja sempre, a cada uso:**

- Os códigos de vaga (Perfis), o curso, o campus e os requisitos de cada código
- O valor da bolsa, a carga horária e as normas da agência de fomento
- As pontuações do barema de títulos e da ficha da Entrevista
- Todas as datas do Cronograma
- As atribuições da função e a regra de validade

O GPS lista no Edital derivado, por regra dele: 7 de vagas, 13 de datas, 10 de textos.

**Limitações conhecidas:**

- Os três grupos de prioridade (docente do campus, de outros campi, externo), que ordenam a convocação para a Entrevista, não têm representação.
- O terceiro critério de desempate (ter feito o curso Moodle) não entra: o fato declarado do GPS é data ou número inteiro.
- Dois documentos com condição («para docentes concursados no Ifes», «para servidores do Ifes») não entram (achado A-2).
- As faixas qualitativas da ficha da Entrevista (fraco, bom, ótimo) ficam na descrição de cada critério; a nota de rodapé do barema («só pontuam os títulos que excedem os exigidos no perfil») fica como orientação a quem avalia.
- A mobilidade entre perfis (item 10) fica só no texto.

A importação oficial deixou de fora, e disse por quê:

- 2 × documento com condição que o GPS não admite na inscrição

**O que o Edital derivado acusa ao nascer** (pendências legítimas):

- nenhum impeditivo
- 14 × advertência: remissão a item que o documento do GPS renumerou
- 10 × advertência: o texto cita um Anexo que o Edital ainda não tem
- 1 × advertência: Etapa sem Evento de execução no Cronograma
- 1 × advertência: a seção de validade repete o prazo já declarado
- 1 × advertência: remissão pelo título de uma seção que não existe
- 1 × advertência: prazos de recurso a conferir com o Cronograma

**Validação.** Aplicado a um Edital novo de outra Unidade: aprovado. Contagens iguais à versão-base; 0 identidade em comum com a base (117 conferidas); nenhuma referência quebrada; nenhum dado operacional; versão-base inalterada depois de o derivado ser personalizado. A prévia do documento tem 20 páginas.

**Arquivos.** [extração](extracoes/edital-014-2026.json) · [arquivo-modelo](modelos/bolsistas-por-titulos-e-entrevista.json) · [construção](evidencias/construcao/bolsistas-por-titulos-e-entrevista.json) · [validação](evidencias/validacao/bolsistas-por-titulos-e-entrevista.json) · [prévia](evidencias/validacao/previa-bolsistas-por-titulos-e-entrevista.pdf)

## 6. Cadastro de reserva por títulos, com reserva de vagas por ordem de convocação

**Categoria na biblioteca:** Tutores · **Família:** B2 · **Versão:** 1.0.0 · **Situação:** Aguardando revisão de domínio

**Quando usar.** Cadastro de reserva de tutores, mediadores ou orientadores, sem vagas imediatas. Depois da análise documental, a Prova de Títulos classifica por barema; a reserva de vagas se aplica pela ordem de convocação (1ª ampla, 2ª PcD, 3ª PPIQ…), e os candidatos pretos e pardos passam por entrevista de verificação.

**De onde vem.** Edital 89/2026 do Cefor/Ifes, comparado com 90/2026, 140/2025, 33/2026, 173/2025, 94/2026, 161/2025, 123/2022. A família tem 86 publicações no acervo inventariado.

**O que vem pronto.** 2 Perfis, 13 Eventos no Cronograma, 3 Etapas, 10 documentos exigidos e 13 seções redigidas. Na biblioteca do GPS, o cartão mostra: Classificação por pontuação, Ações afirmativas, Barema, 3 Etapas, Cadastro de reserva, Recurso previsto, Documentos na convocação.

**Como a seleção acontece.**

1. Análise documental — apto ou inapto.
2. Prova de Títulos — com nota, com barema de 5 critérios.
3. Entrevista de verificação da autodeclaração dos candidatos pretos e pardos — apto ou inapto.

Ao final, a classificação é por pontuação.

**O que foi decidido além do arquivo** (a Classificação e o que mais a importação não traz):

| O quê | Valor no modelo | Natureza | Fundamento |
|---|---|---|---|
| Reserva de vagas | Quatro listas por código (ampla, PcD, PPIQ e PTT), sem vaga imediata, e sequência de convocação de 50 posições, que recomeça da primeira | interpretação | Item 12.2: tabela de 50 posições (1ª ampla, 2ª PcD, 3ª PPIQ…, 50ª PTT), transcrita posição a posição. O edital não diz o que acontece depois da 50ª: «recomeça» é interpretação. As posições que o edital dá a indígenas (9ª e 39ª) e a quilombolas (26ª) viram PPIQ, porque o GPS tem uma lista só para as três. |
| Entrevista de verificação da autodeclaração (pretos e pardos) | Etapa restrita à lista PPIQ; indeferido sai da reserva e segue na ampla; ausente é eliminado; convocação, resultado preliminar, recurso e resultado final próprios | do edital | Itens 4.11 (o indeferido concorre só à ampla concorrência) e 4.13 (o não comparecimento desclassifica), e as linhas da verificação no Anexo I. |
| Cadastro de reserva dos Perfis | Ilimitado, sem vaga imediata | interpretação | Item 7.1: «cadastro reserva», sem número de vagas nem limite. |
| Caráter das Etapas | Análise documental eliminatória; Prova de Títulos classificatória, e não eliminatória | do edital | Itens 6.1.2 e 6.2. O edital não dá nota mínima à Prova de Títulos. |
| Forma da ordem e corte | Pontuação da Prova de Títulos (peso 1); alvo: a linha do quadro (zero); admite continuação | interpretação | Itens 6.2.4, 10.1 e 10.3: ordem decrescente da pontuação, por código. Sem vaga imediata, a convocação depende das vagas que surgirem. |
| Desempate | 1º o mais idoso; 2º maior experiência em mediação pedagógica em EaD, em meses | do edital | Item 6.2.5, alíneas a e b. O item 10.2 escreve a alínea b de outro modo (docência em EaD): a divergência é do edital de origem. |
| Recurso da Prova de Títulos | Admite, por 3 dias corridos contados da divulgação | interpretação | Anexo I, linhas 4 e 5: o número sai do cronograma. |
| Forma de convocação | Por publicação | interpretação | O edital publica resultados e convocações na página do processo seletivo, e não declara com estas palavras a forma. O GPS exige a declaração de todo Perfil que corta. |
| Hora dos Eventos que o edital publica só com a data | Início às 00h00 e término às 23h59 (o dia inteiro) | exigência do GPS | O GPS exige hora em todo Evento, e o cronograma do Cefor quase nunca a escreve (achado A-1 da importação). O dia inteiro é a resposta que não encurta prazo nenhum. |

**Reveja sempre, a cada uso:**

- Os códigos de vaga (Perfis), o curso, o polo ou campus e os requisitos de cada código
- A tabela de ordem de convocação e os percentuais de cada reserva
- As normas citadas (leis, decretos e portarias da agência de fomento) e as datas delas
- O valor da bolsa e as pontuações do barema
- Todas as datas do Cronograma

O GPS lista no Edital derivado, por regra dele: 4 de fundamentos, 13 de datas, 13 de textos.

**Limitações conhecidas:**

- As submodalidades da PPIQ (pretos e pardos, indígenas, quilombolas), que o edital usa separadamente na tabela e na reversão, viram uma lista só.
- O que acontece depois da 50ª posição e na falta de candidato de uma lista não está no edital com a precisão que o GPS pede.
- A lista de pessoas trans (PTT) entra sem Regra Normativa: o edital só dá percentual para o conjunto das reservas (25%).
- Seis documentos com condição não entram, entre eles a autodeclaração étnico-racial e os de candidatos indígenas e quilombolas (achado A-2).
- O limite de até 3 convocados por código para a entrevista de verificação (item 4.12) fica só no texto.

A importação oficial deixou de fora, e disse por quê:

- 2 × Regra Normativa sem percentual declarado
- 6 × documento com condição que o GPS não admite na inscrição

**O que o Edital derivado acusa ao nascer** (pendências legítimas):

- nenhum impeditivo
- 11 × advertência: o texto cita um Anexo que o Edital ainda não tem
- 5 × advertência: remissão a item que o documento do GPS renumerou
- 2 × advertência: Etapa sem Evento de execução no Cronograma
- 2 × advertência: Perfil só de cadastro de reserva
- 1 × advertência: a seção de validade repete o prazo já declarado
- 1 × advertência: remissão pelo título de uma seção que não existe
- 1 × advertência: prazos de recurso a conferir com o Cronograma

**Validação.** Aplicado a um Edital novo de outra Unidade: aprovado. Contagens iguais à versão-base; 0 identidade em comum com a base (86 conferidas); nenhuma referência quebrada; nenhum dado operacional; versão-base inalterada depois de o derivado ser personalizado. A prévia do documento tem 18 páginas.

**Arquivos.** [extração](extracoes/edital-089-2026.json) · [arquivo-modelo](modelos/cadastro-de-reserva-por-titulos-com-reserva-de-vagas.json) · [construção](evidencias/construcao/cadastro-de-reserva-por-titulos-com-reserva-de-vagas.json) · [validação](evidencias/validacao/cadastro-de-reserva-por-titulos-com-reserva-de-vagas.json) · [prévia](evidencias/validacao/previa-cadastro-de-reserva-por-titulos-com-reserva-de-vagas.pdf)

## 7. Cadastro de reserva de professores por títulos e prova de desempenho didático

**Categoria na biblioteca:** Bolsistas · **Família:** B3 · **Versão:** 1.0.0 · **Situação:** Aguardando revisão de domínio

**Quando usar.** Cadastro de reserva de professores, por disciplina. A Prova de Títulos (peso 4) escolhe quem faz a Prova de Desempenho Didático (peso 6, com nota mínima); a nota final é a média ponderada das duas. A reserva de vagas se aplica pela ordem de convocação, com entrevista de verificação para pretos e pardos.

**De onde vem.** Edital 114/2026 do Cefor/Ifes, comparado com 91/2026, 32/2026, 6/2026, 138/2025, 98/2026. A família tem 7 publicações no acervo inventariado.

**O que vem pronto.** 10 Perfis, 18 Eventos no Cronograma, 4 Etapas, 11 documentos exigidos e 13 seções redigidas. Na biblioteca do GPS, o cartão mostra: Classificação por pontuação, Ações afirmativas, Barema, 4 Etapas, Cadastro de reserva, Recurso previsto, Documentos na convocação.

**Como a seleção acontece.**

1. Análise documental — apto ou inapto.
2. Prova de Títulos — com nota, com barema de 8 critérios.
3. Prova de Desempenho Didático — com nota, com barema de 8 critérios.
4. Entrevista de verificação da autodeclaração dos candidatos pretos e pardos — apto ou inapto.

Ao final, a classificação é por pontuação.

**O que foi decidido além do arquivo** (a Classificação e o que mais a importação não traz):

| O quê | Valor no modelo | Natureza | Fundamento |
|---|---|---|---|
| Reserva de vagas | Quatro listas por código (ampla, PcD, PPIQ e PTT), sem vaga imediata, e sequência de convocação de 50 posições, que recomeça da primeira | interpretação | Item 12.2: tabela de 50 posições (1ª ampla, 2ª PcD, 3ª PPIQ…, 50ª PTT), transcrita posição a posição. O edital não diz o que acontece depois da 50ª: «recomeça» é interpretação. As posições que o edital dá a indígenas (9ª e 39ª) e a quilombolas (26ª) viram PPIQ, porque o GPS tem uma lista só para as três. |
| Entrevista de verificação da autodeclaração (pretos e pardos) | Etapa restrita à lista PPIQ; indeferido sai da reserva e segue na ampla; ausente é eliminado; convocação, resultado preliminar, recurso e resultado final próprios | do edital | Itens 4.11 (o indeferido concorre só à ampla concorrência) e 4.13 (o não comparecimento desclassifica), e as linhas da verificação no Anexo I. |
| Cadastro de reserva dos Perfis | Ilimitado, sem vaga imediata | interpretação | Item 7.1: cadastro de reserva, sem número de vagas nem limite. |
| Marco da Prova de Títulos | Pontuação dos títulos; alvo fixo de 4 por código; governa a Prova de Desempenho Didático; não admite continuação | do edital | Itens 6.1.5 a 6.1.7 e 6.3.1: até quatro candidatos por código são convocados para a prova. |
| Marco da classificação final | Média ponderada: Prova de Títulos com peso 4 e Prova de Desempenho Didático com peso 6, nota mínima 60; admite continuação | do edital | Itens 6.1.9, 6.3.4 e 10.1. |
| Desempate | 1º o mais idoso; 2º maior experiência em docência em EaD, em meses | do edital | Itens 6.2.5 e 10.2, alíneas a e b. A alínea c (ter feito o curso Moodle) não entra: ver limitações. |
| Caráter das Etapas | Análise documental eliminatória; Prova de Títulos classificatória; Prova de Desempenho Didático eliminatória e classificatória | do edital | Itens 6.1 e 6.3.4. |
| Recursos | Prova de Títulos: 1 dia; classificação final: 3 dias corridos | interpretação | Anexo I, linhas 4 e 5 e linhas 10 e 11: os números saem do cronograma. |
| Forma de convocação | Por publicação | interpretação | O edital publica resultados e convocações na página do processo seletivo, e não declara com estas palavras a forma. O GPS exige a declaração de todo Perfil que corta. |
| Hora dos Eventos que o edital publica só com a data | Início às 00h00 e término às 23h59 (o dia inteiro) | exigência do GPS | O GPS exige hora em todo Evento, e o cronograma do Cefor quase nunca a escreve (achado A-1 da importação). O dia inteiro é a resposta que não encurta prazo nenhum. |

**Reveja sempre, a cada uso:**

- As disciplinas (Perfis) e os requisitos de formação de cada uma
- A tabela de ordem de convocação e os percentuais de cada reserva
- As normas citadas e as datas delas; o valor da bolsa
- Os dois baremas: títulos e critérios da Prova de Desempenho Didático
- Todas as datas do Cronograma (o de referência atravessa a virada do ano)

O GPS lista no Edital derivado, por regra dele: 20 de fundamentos, 18 de datas, 13 de textos.

**Limitações conhecidas:**

- Os três grupos de prioridade, que ordenam a convocação para a prova, não têm representação.
- As submodalidades da PPIQ viram uma lista só, e a PTT entra sem Regra Normativa, como no modelo de cadastro por títulos.
- O terceiro critério de desempate (ter feito o curso Moodle) não entra.
- Seis documentos com condição não entram (achado A-2).
- As faixas de nota de cada critério da prova ficam na descrição do critério.

A importação oficial deixou de fora, e disse por quê:

- 10 × Regra Normativa sem percentual declarado
- 6 × documento com condição que o GPS não admite na inscrição

**O que o Edital derivado acusa ao nascer** (pendências legítimas):

- nenhum impeditivo
- 16 × advertência: Evento em ano diferente do ano do Edital
- 14 × advertência: o texto cita um Anexo que o Edital ainda não tem
- 10 × advertência: Perfil só de cadastro de reserva
- 9 × advertência: remissão a item que o documento do GPS renumerou
- 2 × advertência: Etapa sem Evento de execução no Cronograma
- 1 × advertência: a seção de validade repete o prazo já declarado
- 1 × advertência: remissão pelo título de uma seção que não existe
- 1 × advertência: prazos de recurso a conferir com o Cronograma

**Validação.** Aplicado a um Edital novo de outra Unidade: aprovado. Contagens iguais à versão-base; 0 identidade em comum com a base (262 conferidas); nenhuma referência quebrada; nenhum dado operacional; versão-base inalterada depois de o derivado ser personalizado. A prévia do documento tem 30 páginas.

**Arquivos.** [extração](extracoes/edital-114-2026.json) · [arquivo-modelo](modelos/cadastro-de-reserva-com-prova-didatica.json) · [construção](evidencias/construcao/cadastro-de-reserva-com-prova-didatica.json) · [validação](evidencias/validacao/cadastro-de-reserva-com-prova-didatica.json) · [prévia](evidencias/validacao/previa-cadastro-de-reserva-com-prova-didatica.pdf)

## 8. Seleção de bolsista de pesquisa ou extensão por carta e entrevista

**Categoria na biblioteca:** Bolsistas · **Família:** B4 · **Versão:** 1.0.0 · **Situação:** Validado com limitações documentadas

**Quando usar.** Seleção simplificada de bolsista de iniciação à extensão ou à pesquisa. O candidato envia uma carta de apresentação e os comprovantes dos requisitos, e a classificação sai de uma entrevista pontuada por critérios, sem etapa de títulos nem fase de recurso.

**De onde vem.** Edital 47/2025 do Cefor/Ifes, comparado com 31/2024, 1/2026. A família tem 9 publicações no acervo inventariado.

**O que vem pronto.** 1 Perfil, 5 Eventos no Cronograma, 1 Etapa, 2 documentos exigidos e 8 seções redigidas. Na biblioteca do GPS, o cartão mostra: Classificação por pontuação, Barema, 1 Etapa, Cadastro de reserva.

**Como a seleção acontece.**

1. Entrevista — com nota, com barema de 4 critérios.

Ao final, a classificação é por pontuação.

**O que foi decidido além do arquivo** (a Classificação e o que mais a importação não traz):

| O quê | Valor no modelo | Natureza | Fundamento |
|---|---|---|---|
| Caráter da Entrevista | Classificatória, e não eliminatória | interpretação | Item 4.1: a classificação segue a ordem decrescente dos pontos. Não há nota mínima. |
| Forma da ordem e corte | Pontuação da Entrevista (peso 1); alvo: as vagas; admite continuação | interpretação | Itens 4.1, 5.1 e 7.4: a convocação segue a classificação, conforme a necessidade e a existência de bolsa, dentro da validade de um ano. |
| Desempate | 1º maior experiência no projeto; 2º maior experiência na área; 3º o mais idoso | interpretação | Item 4.2. O edital não diz em que unidade se mede a «maior experiência»: os dois fatos entram como número inteiro, e quem usa o modelo escreve a unidade no rótulo. |
| Cadastro de reserva do Perfil | Ilimitado | interpretação | O edital não fala em cadastro de reserva; os itens 6.1 e 7.4 supõem convocação posterior, sem número. |
| Recurso | Não declarado (nem admite, nem nega) | do edital | O edital não prevê fase de recurso e não a nega: o modelo deixa a janela ausente. |
| Forma de convocação | Por publicação | interpretação | O edital publica resultados e convocações na página do processo seletivo, e não declara com estas palavras a forma. O GPS exige a declaração de todo Perfil que corta. |
| Hora dos Eventos que o edital publica só com a data | Início às 00h00 e término às 23h59 (o dia inteiro) | exigência do GPS | O GPS exige hora em todo Evento, e o cronograma do Cefor quase nunca a escreve (achado A-1 da importação). O dia inteiro é a resposta que não encurta prazo nenhum. |

**Reveja sempre, a cada uso:**

- A função, os requisitos, os municípios de atuação e a vigência da bolsa
- O valor e a carga horária da bolsa
- Os critérios e as pontuações da Entrevista
- O canal de inscrição: o edital de origem diz formulário num item e e-mail em outro
- Todas as datas do Cronograma

O GPS lista no Edital derivado, por regra dele: 1 de vagas, 5 de datas, 8 de textos.

**Limitações conhecidas:**

- A carta de apresentação entra como documento exigido, e não é pontuada: o edital também não a pontua.
- A declaração da chefia imediata, exigida só de servidor do Ifes, não entra (achado A-2).
- O edital de origem não lista os comprovantes dos requisitos: o modelo traz um documento genérico, a desdobrar.
- As faixas qualitativas de cada critério ficam na descrição do critério.

A importação oficial deixou de fora, e disse por quê:

- 1 × documento com condição que o GPS não admite na inscrição

**O que o Edital derivado acusa ao nascer** (pendências legítimas):

- nenhum impeditivo
- 6 × advertência: o texto cita um Anexo que o Edital ainda não tem
- 2 × advertência: remissão a item que o documento do GPS renumerou
- 1 × advertência: a seção de validade repete o prazo já declarado

**Validação.** Aplicado a um Edital novo de outra Unidade: aprovado. Contagens iguais à versão-base; 0 identidade em comum com a base (44 conferidas); nenhuma referência quebrada; nenhum dado operacional; versão-base inalterada depois de o derivado ser personalizado. A prévia do documento tem 7 páginas.

**Arquivos.** [extração](extracoes/edital-047-2025.json) · [arquivo-modelo](modelos/bolsista-por-carta-e-entrevista.json) · [construção](evidencias/construcao/bolsista-por-carta-e-entrevista.json) · [validação](evidencias/validacao/bolsista-por-carta-e-entrevista.json) · [prévia](evidencias/validacao/previa-bolsista-por-carta-e-entrevista.pdf)

## Como escolher

| Quero selecionar… | E a ordem sai de… | Modelo |
|---|---|---|
| estudantes, todos na mesma lista | sorteio, com análise documental dos sorteados | 1 |
| estudantes para vagas remanescentes, sem documento na inscrição | sorteio de um cadastro | 2 |
| estudantes, com reserva de vagas (PcD, PPI) | sorteio em cada lista, mais heteroidentificação | 3 |
| estudantes, com reserva de vagas | pontuação de títulos e experiência | 4 |
| bolsistas para vagas certas | títulos e entrevista | 5 |
| tutores, mediadores ou orientadores, só cadastro de reserva | títulos, com reserva por ordem de convocação | 6 |
| professores, só cadastro de reserva | títulos e prova de desempenho didático | 7 |
| um bolsista de pesquisa ou extensão | entrevista pontuada | 8 |

Duas combinações frequentes no acervo não têm modelo próprio, de propósito, porque se montam a
partir de dois dos oito: **títulos e entrevista com reserva por ordem de convocação** (67/2026,
122/2022) é o modelo 5 com a reserva do modelo 6; **títulos e prova didática sem reserva**
(6/2026) é o modelo 7 sem as listas reservadas.

## Famílias do acervo sem modelo

| Família | Publicações | Por que não há modelo |
|---|---|---|
| Auxílio estudantil | 18 | Não é seleção para vagas com classificação e convocação: concede auxílios por condição socioeconômica, com teto orçamentário e parecer do Serviço Social. **Não suportado pela implementação atual.** |
| Eleição ou composição de colegiado | 4 | Decide por voto ou por deliberação dos pares. **Não suportado.** |
| Seleção de propostas | 6 | Classifica propostas de curso ou parceria, e não pessoas. **Não suportado.** |
| Composição de banca por sorteio | 3 | Sorteia servidores para uma banca; cabe na forma do modelo 2, mas é ato interno de três editais em quatro anos. Não construído. |
| Ingresso por prova | 1 | Um edital só (4/2026). Não construído. |
| Técnico subsequente com cotas de escola pública e renda | 1 (lido) | O 52/2026 tem 108 listas, em dois níveis de cota, com tabela de prioridade das sobras. **Aguardando revisão de domínio**, sem modelo. |

## Recomendação para a biblioteca de referência do GPS

A pergunta é quais modelos deveriam acompanhar o GPS para outras instituições da Rede Federal.
A resposta tem uma condição e uma ordem.

**A condição.** Hoje a biblioteca não se distribui: um modelo é a referência a um Edital publicado
naquela instalação (`188`, fora do escopo: "exportação, portabilidade entre instituições, modelos
distribuídos com o GPS"). O que se distribui hoje é o **arquivo-modelo**, pela importação. E o
arquivo traz o texto das seções de um edital do Cefor: outra instituição não o publica sem
reescrever. Uma biblioteca de referência pede, antes, duas decisões de produto, registradas em
`06-lacunas-do-gps.md`: como um modelo viaja entre instalações, e se o modelo de referência leva
texto.

**A ordem**, pelo que cada modelo tem de comum à Rede Federal e de particular ao Cefor:

1. **Ingresso por sorteio, com reserva de vagas e heteroidentificação** (3). É a forma mais
   exigente e a mais comum de ingresso com ação afirmativa, e a que mais poupa configuração: três
   listas por polo, reversão, verificação com resultado e recurso próprios. O que é do Ifes é o
   fundamento (uma resolução do Conselho Superior) e os percentuais — exatamente o que o GPS já
   manda rever.
2. **Cadastro de reserva por títulos, com reserva de vagas por ordem de convocação** (6) e
   **Cadastro de reserva de professores por títulos e prova de desempenho didático** (7). São os
   editais de bolsistas da Universidade Aberta do Brasil, regidos por portarias da Capes que valem
   para toda a Rede: o barema, as listas e a ordem de convocação se repetem de instituição em
   instituição. **Só depois da revisão de domínio**: a ordem de convocação tem duas perguntas
   abertas (o que acontece depois da última posição e na falta de candidato de uma lista).
3. **Seleção de bolsistas por títulos e entrevista** (5). Forma genérica, sem norma local.
4. **Ingresso em curso por sorteio, sem reserva de vagas** (1). O mais simples e o mais usado no
   Cefor (cursos de formação inicial e continuada), e útil como primeiro contato com o sistema.

**Ficam na biblioteca do Cefor, e não na de referência:** a chamada pública (2) e o bolsista por
carta e entrevista (8), que são práticas locais simples de compor do zero, e o ingresso por títulos
com reserva (4), cujo barema pontua residência no município do polo e cuja reserva para professores
de uma secretaria estadual é de um programa do Espírito Santo.
