# 6. Lacunas e oportunidades de evolução do GPS

*16/12/2026. **Registro, e não escopo**: nada aqui foi alterado no produto, e nada está autorizado
por estar escrito. Cada evolução segue o fluxo de especificação do projeto, por decisão de quem
responde pelo produto. Os achados A-1 a A-6 citados são os de
[`doc/achados-importacao-estruturada-2026-12-10.md`](../achados-importacao-estruturada-2026-12-10.md):
este relatório os mede sobre um acervo maior, e não os repete.*

A frequência vem de três bases, e cada linha diz qual: **acervo** (254 publicações, pela contagem de
termos onde não houve leitura), **lidos** (53 editais lidos inteiros) e **modelos** (os 8 editais
extraídos e construídos).

## O que mais pesa, em uma página

| # | Achado | Categoria | Frequência | Impacto |
|---|---|---|---|---|
| 1 | Um modelo só existe se um Edital for publicado, e Edital publicado aparece ao público e abre inscrições | Biblioteca | todos os modelos | Não há como ter modelo sem conduzir um certame; a primeira oferta de cada família se compõe do zero |
| 2 | O arquivo de configuração não leva a Classificação | Contrato | 53 pendências nos 8 modelos | O arquivo-modelo, sozinho, entrega metade do modelo: quem decide a seleção fica para compor |
| 3 | Documento exigido só de parte dos candidatos não entra na inscrição | Domínio (A-2) | 52 dos 53 lidos; 24 documentos nos 8 modelos | Todo modelo nasce sem ao menos um documento do edital |
| 4 | O cronograma histórico de sorteio não comporta a extração pública que o GPS exige | Domínio | 54 publicações de sorteio no acervo | Todo edital de sorteio precisa redesenhar o calendário |
| 5 | Reserva por ordem de convocação: o domínio representa, o contrato manda registrar como não representável | Contrato | 12 dos 53 lidos; 86 publicações na família | A maior família do acervo importa sem a regra que a define |
| 6 | A lista de revisão da biblioteca não aponta bolsa, requisitos, barema nem nomes | Biblioteca | os 5 modelos de bolsistas | Risco de publicar valor ou critério da oferta de origem |
| 7 | As remissões do texto original viram dezenas de advertências | UI/UX e contrato | 151 das 236 advertências dos 8 modelos | As advertências de estrutura se perdem entre as de texto |

## 1. Limitações da skill de extração

| Achado | Evidência | Frequência | Impacto | Alternativas |
|---|---|---|---|---|
| **S-1** A skill não diz se a verificação da autodeclaração é Etapa | Duas extrações a estruturaram como Etapa (28, 154) e duas a deixaram em pendência (89, 114), com o mesmo núcleo | 2 de 4 editais com o procedimento | O mesmo certame importa com três Etapas ou com duas, conforme quem extrai | Dizer no `NUCLEO.md`: procedimento com capítulo e linha no cronograma é Etapa decisória; o efeito continua em pendência |
| **S-2** Títulos de capítulo copiados no texto das seções | 23 linhas ("5. DA INSCRIÇÃO") em duas extrações (69, 89) | 2 de 8 | O documento do GPS imprime o título duas vezes, e a composição avisa de cada linha | Instruir a skill a não copiar o título; ou o tradutor retirá-lo, como já retira a numeração dos itens |
| **S-3** A skill pede "leia com os anexos", e a fonte é um arquivo só | Em 6 dos 8 editais o cronograma é PDF separado no portal; foi preciso unir os PDFs antes | 6 de 8 | Sem unir, a extração sai sem datas ou sem barema | O pacote dizer como tratar anexo avulso: unir antes, e dizer em `fonte.observacao` |
| **S-4** Tabela complexa reescrita em prosa | A matriz curricular do 28 e do 69 virou frase do extrator | 2 de 8 | O texto da seção deixa de ser o do edital | Tabela que não é vaga, cronograma nem barema: copiar célula a célula, ou registrar pendência |
| **S-5** Trecho de origem não literal em linha de tabela | A verificação achou trechos linearizados nas linhas de cronograma | todos, em grau menor | A conferência humana não acha o trecho com Ctrl+F | Aceitar; o esquema já diz que a origem "não prova que o valor está certo" |
| **S-6** PDF de imagem | 3 editais do acervo; não havia OCR no ambiente | 3 de 254 | Não lidos | A skill já prevê leitura como imagem; aqui não foi exercitada |

## 2. Limitações do contrato de importação

| Achado | Evidência | Frequência | Impacto | Alternativas |
|---|---|---|---|---|
| **C-1** Classificação fora do contrato (marco, sorteio, corte, desempate, convocação, reversão) | 53 pendências "fora do escopo" nas 8 extrações; 70 decisões de composição nos 8 modelos | todos | É a parte em que "o erro é mais caro" (auditoria da `183`), e a que o modelo mais poupa. O arquivo não a carrega | Acréscimo opcional e compatível ao contrato, só para arquivos produzidos por sistema (e não por skill); ou manter, e fazer a biblioteca viajar |
| **C-2** Sequência de convocação | O `ambiguidades.md` manda registrar "1ª vaga AC, 2ª PcD…" como não representável; desde a `184` o Perfil publica a sequência | 12 dos 53 lidos | A regra central dos editais de bolsistas e tutores fica em pendência | Atualizar o pacote e o contrato: a tabela de posições é estruturável |
| **C-3** Etapa restrita a uma lista, efeito do desfecho, deliberação e publicação própria | A heteroidentificação importa como Etapa de todos; os campos da `163`, `164`, `165` e `185` não estão no contrato | 21 dos 53 lidos | Importada sem restrição, a Etapa alcança todos os candidatos até alguém a restringir | Campos opcionais na Etapa do contrato |
| **C-4** Data sem hora | 117 dos 127 instantes dos 8 modelos; nenhum dos 53 lidos traz hora em todas as linhas | todos | 117 respostas na conferência | A-1, já registrado |
| **C-5** Uma fonte por arquivo | Ver S-3 | 6 de 8 | A origem de um valor de anexo cita página de um PDF que não é o do portal | `fonte` com partes; ou manter e documentar a união |
| **C-6** Requerimento de Matrícula, anexos e regra de CPF coincidente | O Requerimento entra como documento comum nos modelos de estudantes | os 4 modelos de estudantes | O modelo não usa o Requerimento nativo (`189`) | Avaliar depois de C-1 |

## 3. Limitações do mecanismo de importação

| Achado | Evidência | Frequência | Impacto | Alternativas |
|---|---|---|---|---|
| **I-1** Documento com condição na inscrição não é importado | 24 documentos nos 8 modelos: alistamento militar, documentos de candidatos indígenas e quilombolas, autodeclaração étnico-racial, declaração da chefia | 30 dos 93 documentos extraídos têm condição | O documento fica listado e fora; quem importa o cria à mão, como obrigatório para todos ou facultativo — as duas aproximações que a `183` recusou fazer | Depende de A-2 |
| **I-2** Regra Normativa sem percentual não é importada | A lista de pessoas trans dos editais da Capes só tem percentual conjunto (25%) | 12 Regras em 2 modelos | A Modalidade entra sem fundamento | Depende de D-9 |
| **I-3** "Eliminatória" sem nota mínima é aceita na importação e recusada na publicação | 14/2026: o item 5.1 diz "classificatória e eliminatória", sem nota mínima; a publicação recusa (`stage_result_unreachable`) | família de títulos e entrevista (32 publicações) | A pessoa descobre no fim, e a mensagem pede uma nota que o edital não tem | A conferência avisar; a skill orientar (ver D-3) |

## 4. Limitações da biblioteca de modelos

| Achado | Evidência | Frequência | Impacto | Alternativas |
|---|---|---|---|---|
| **B-1** O modelo é um Edital publicado, e publicar é ofertar | Os oito Editais-base aparecem na vitrine pública do banco local e abririam inscrições em 2027 | todos | Em produção não se constrói uma biblioteca de antemão: só se cura o que já foi ofertado. A decisão de 25/09 (sem carga retroativa) faz a primeira oferta de cada família ser composta do zero | (a) curar os Editais reais à medida que forem publicados, que é o caminho que a `188` prevê; (b) especificar uma base que não se oferta — reabre a D-001 da `188`. **Respondido em 21/12 pela spec 201**: o modelo de referência do GPS mora no código e aparece em toda instalação sem Edital publicado ([07-disponibilizacao.md](07-disponibilizacao.md), caminho D) |
| **B-2** A biblioteca não viaja entre instalações | Fora do escopo da `188`: "exportação, portabilidade entre instituições, modelos distribuídos com o GPS" | todos | Uma biblioteca de referência para a Rede Federal não tem por onde ser entregue; o que viaja é o arquivo, sem a Classificação (C-1) | Especificar a portabilidade; C-1 é pré-requisito ou alternativa |
| **B-3** O cronograma não se desloca | Fora do escopo da `188`; 101 Eventos nos 8 modelos, todos com data da base; 27 advertências de ano divergente | todos | Rever data a data, em todo uso | A spec de deslocamento por data de referência, que a `188` adiou |
| **B-4** A lista de revisão é fechada em seis categorias | Vagas, datas, textos, contatos, anexos e fundamentos. Não aponta: valor da bolsa, carga horária, requisitos, nome e código do Perfil, pontuações do barema, nome de documento ("eleições de 2024"), posições da sequência | os 5 modelos de bolsistas e tutores | No modelo de cadastro de reserva, a lista traz fundamentos, datas e textos, e nada sobre a bolsa nem o barema | Ampliar a regra fechada: é mudança de código da `188`, com spec |
| **B-5** O modelo carrega o texto de uma oferta | 8 a 14 seções por modelo, com remissões, contatos e nomes de curso da origem | todos | Outra Unidade reescreve o texto inteiro; a biblioteca só diz "revisar" | Decidir se o modelo de referência leva texto; ver B-2 |
| **B-6** A extração do sorteio não acompanha o modelo | Por desenho (FR-9023); o derivado nasce com um impeditivo | os 3 modelos de sorteio | Nenhum: é o comportamento certo, e a tela o diz antes de aplicar | — |

## 5. Limitações do domínio

| Achado | Evidência | Frequência | Impacto | Alternativas |
|---|---|---|---|---|
| **D-1** Condição de exigência em documento da inscrição | A-2 | 52 dos 53 lidos | Ver I-1. É a lacuna mais frequente do acervo | A-2 |
| **D-2** O sorteio do GPS pede extração pública posterior ao fim das inscrições | 58/2026: inscrições até domingo, sorteio na quarta às 10h. A primeira extração da Loteria Federal depois do fim das inscrições é a da própria quarta, às 20h — depois do sorteio marcado. A extração de véspera é recusada (`draw_occurrence_not_after_registration`) | 54 publicações de sorteio | O calendário histórico (dois ou três dias entre o fim das inscrições e o sorteio) não funciona. O modelo declara a extração possível, e o Evento do sorteio fica para rever | Orientar na composição; o modelo já traz o método certo. Não é defeito: é a regra da `102` e da `116` |
| **D-3** "Eliminatória" quer dizer coisas diferentes no edital e no GPS | No edital, eliminatória é a Etapa de que só segue quem o corte convoca; no GPS, é a que tem nota mínima | 9 editais de títulos e entrevista lidos | O modelo declara a Prova de Títulos como não eliminatória, com o corte no marco; a extração guarda a palavra do edital | Vocabulário na skill e na tela; nenhuma mudança de regra |
| **D-4** Reserva de vagas de um Perfil a um público | 154/2025 e 56/2024: 4 das 40 vagas de cada polo para professores de uma secretaria, com ampla, PcD e PPI dentro | 2 dos 3 lidos da família | O modelo soma as duas partes e aguarda revisão | Dois Perfis por polo; ou reserva por público, que é domínio novo |
| **D-5** Sublistas dentro de uma lista reservada | PPIQ: posições próprias para indígenas (9ª, 39ª) e quilombolas (26ª), e reversão entre sublistas antes da ampla | 12 dos 53 lidos | O modelo junta as três em PPIQ | Três Modalidades; a reversão entre elas não se representa |
| **D-6** O que vem depois da última posição, e na falta de candidato da lista | A sequência exige "recomeça" ou "encerra"; nenhum edital lido diz | 12 dos 53 lidos | "Recomeça" é interpretação nos dois modelos | Pergunta à equipe; já aberta desde 16/11 |
| **D-7** Grupos de prioridade na convocação para a Etapa | Docente do campus, de outros campi, externo: a ordem para a entrevista ou a prova respeita o grupo antes da nota | editais de bolsistas da UAB (14, 114, 61, 74, 6, 122) | O corte do marco não distingue grupo | Um Perfil por grupo; ou domínio novo |
| **D-8** Fato declarado só admite data e número inteiro | Desempate "ter feito o curso X" | 14, 89, 114, 44, 36 | O terceiro critério de desempate fica fora | Tipo sim/não no fato declarado |
| **D-9** Percentual conjunto de reservas | Portaria da Capes: 25% para o conjunto de pretos, pardos, indígenas, pessoas com deficiência e pessoas trans | editais da UAB de 2025 em diante | A lista de pessoas trans fica sem Regra Normativa | Regra Normativa sem percentual próprio; ou texto |
| **D-10** Resultado e recurso próprios só para Etapa restrita | A análise documental de todos tem resultado preliminar, recurso e resultado no cronograma; a publicação própria (`185`) só vale para Etapa restrita por Modalidade | os 2 modelos de sorteio com análise documental | O resultado e o recurso da análise documental são os do marco | É decisão da `185`; registrar se a equipe estranhar |
| **D-11** Turmas de um curso, reclassificação do faltoso, mobilidade entre perfis, limite de convocados para a verificação | 58/2026; 69/2026; 14, 89, 114; 89, 114 | um a três editais cada | Ficam no texto | Nenhuma por ora |
| **D-12** Cotas de escola pública e renda em dois níveis, com tabela de prioridade das sobras | 52/2026: 108 listas | 1 lido | Sem modelo | Revisão de domínio antes de qualquer coisa |
| **D-13** Famílias que não são seleção para vagas | Auxílio estudantil (18), propostas (6), eleições (4) | 28 das 254 | Fora do sistema | Fora do propósito do GPS; registrar a decisão |

## 6. Problemas de UI/UX na configuração

| Achado | Evidência | Frequência | Impacto | Alternativas |
|---|---|---|---|---|
| **U-1** As advertências de remissão dominam a revisão | No modelo de sorteio sem reserva, 25 das 28 advertências são remissão ou anexo citado; no conjunto, 151 de 236 | todos os modelos com texto | A advertência que pede decisão (sequência de convocação, prazos de recurso) fica no meio | Agrupar por espécie na Revisão, com a contagem; ou uma ação "conferir as remissões" por seção |
| **U-2** A simulação fica atrás de "Editar", Perfil a Perfil | Na etapa Classificação, "Simular sorteio" e "Simular classificação" só aparecem com o cartão do Perfil aberto | observado em 2 modelos | Quem aplica um modelo de sete Perfis não vê que pode simular | Um atalho na tabela de Perfis |
| **U-3** Empate estrito com poucos critérios impede o corte, e só a simulação mostra | Simulação do modelo de títulos e entrevista: "Ninguém avançaria por enquanto" | modelos por pontuação | O elaborador só descobre se simular | A revisão avisar quando o desfecho é estrito e os desempates são poucos |
| **U-4** O Edital-base aparece na vitrine pública | Ver B-1 | todos | — | Depende de B-1 |

Não foi medido na tela: o custo de responder a 117 horas na conferência da importação. As respostas
foram dadas pelo comando, com uma regra só.

## 7. Ambiguidades e inconsistências dos documentos de origem

As 8 extrações registram 24 divergências do próprio edital, e as 53 fichas, dezenas. Nenhuma foi
corrigida na extração; no arquivo-modelo, só as duas datas do item abaixo, com registro.

| Espécie | Exemplos | Editais |
|---|---|---|
| Ano errado no cronograma | Início das inscrições em 07/04/**2025** num edital de 2026 | 28/2026, 35/2026, 4/2026 |
| Evento antes do que o antecede | Gravação do sorteio dois dias antes do sorteio; inscrição aberta um dia antes da publicação; bolsa que começa antes do fim das inscrições | 58/2026, 78/2026, 47/2025 |
| Remissão a item ou anexo que não existe | "item 9.13"; "Anexo X"; "Anexo II" num edital sem ele | 28, 57, 102/2026; 154/2025; 76/2026 |
| Duas cláusulas que se contradizem | Efeito da ausência na verificação (8.10 × 8.11); desempate (6.2.5 × 10.2); canal de inscrição (3.1 × 3.4); sorteio presencial × on-line (6.5 × 6.6) | 57, 89/2026; 47/2025; 58/2026 |
| Números que não fecham | Lista PcD com 3 vagas onde 5% daria 2; barema que soma 115; total de vagas que não bate com o quadro | 154/2025, 59/2025, 63/2022 |
| Extenso diferente do algarismo | "04 (cinco) dias"; "5 (dez) primeiros" | 154/2025, 56/2024, 59/2025 |
| Duas versões do mesmo anexo | Cronograma dentro do edital e avulso, com datas diferentes; lista de documentos | 28/2026, 69/2026 |
| Norma citada com duas datas ou dois números | Portaria com 4 de março e 6 de fevereiro; "Portaria 309/2025" e "de 2024" | 89, 67, 14/2026 |
| Texto herdado de outro edital | Pandemia e protocolos sanitários; Adobe Flash Player; número de outro edital; nome de outro curso | 28, 35, 57, 5/2026; 149/2024; 173/2025 |
| Regra que o edital não escreve | Tamanho do cadastro de reserva; caráter de cada Etapa; validade; o que vem depois da última posição da tabela de convocação | quase todos |

**O que isso diz ao produto.** A maior parte destas inconsistências nasce de copiar o edital
anterior e mudar o que se lembra de mudar. É exatamente o que um modelo estruturado evita: datas que
o sistema confere, quadro que soma, barema que fecha, remissão que o sistema acusa. O acervo é o
argumento mais forte a favor da biblioteca.

## Sobre o que este relatório não propõe

Não propõe mudança de domínio para acomodar cada particularidade. Onze dos treze achados de domínio
têm alternativa de composição com o que existe, ou ficam no texto. Os que pedem decisão antes de
qualquer coisa são três: a condição em documento da inscrição (A-2 / D-1), que alcança quase todo
edital; a forma de a biblioteca existir sem ofertar (B-1) e de viajar (B-2); e as duas perguntas da
ordem de convocação (D-5, D-6), de que dependem três modelos.
