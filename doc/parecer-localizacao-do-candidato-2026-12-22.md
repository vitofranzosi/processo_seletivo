# Parecer: perguntar onde o candidato mora, na inscrição

*22/12/2026. Diagnóstico e proposta; nada implementado. Base: `main` em `fa4268be`. As telas são
wireframes montados sobre as páginas reais do sistema, com os estilos atuais. Imagens em
[parecer-localizacao-do-candidato-2026-12-22/](parecer-localizacao-do-candidato-2026-12-22/).*

> **Aprovado pelo usuário em 22/12/2026**, com dois acréscimos: leitura por curso ou oferta e nenhuma pergunta
> repetida ao candidato. A [spec 205](../specs/205-municipio-do-candidato/spec.md) revê dois pontos daqui: a
> escolha continua disponível com o Requerimento na inscrição, e no preenchimento vale a declaração mais recente
> da pessoa. Onde divergirem, vale a spec.

## Recomendação

**Oferecer duas opções, e não três: não perguntar (padrão) ou perguntar município e estado. O endereço
completo fica no Requerimento de Matrícula, que já existe e já pode ser pedido na inscrição.**

- **Sem opção de obrigatório ou facultativo.** Quando o Edital pergunta, a pessoa responde, e uma das
  respostas é "Prefiro não informar".
- **Sem CEP.** Para saber o município, o CEP pede um dado mais preciso que o necessário e depende de uma
  base que pode estar vazia.
- **A leitura entra junto com a pergunta.** Uma tabela por município no Relatório do Edital. Sem ela, o
  Ifes guardaria um dado pessoal que ninguém usa.
- **Pede uma spec nova e pequena (205).** Há cinco decisões suas no item 8.

---

## 1. Estado atual e specs relacionadas

**A inscrição não pergunta onde a pessoa mora.** Ela guarda nome, CPF, e-mail, telefone opcional e data
de nascimento ([inscricoes/models.py](../backend/processo_seletivo/inscricoes/models.py)). O endereço
só existe no Requerimento de Matrícula.

| Spec | O que já decidiu | Efeito aqui |
|---|---|---|
| 029, Requerimento de Matrícula | O Edital escolhe não pedir, pedir na inscrição ou pedir na convocação. O endereço faz parte. | O endereço completo na inscrição já é possível, dentro do Requerimento. |
| 015, limite de inscrições | Opção do Edital inteiro, na etapa Inscrição, com comando próprio | Molde da nova configuração |
| 180, data de nascimento | Dado pedido ao candidato, congelado no envio, ponto de partida do Requerimento | Molde do novo dado |
| 183, importação | O arquivo de importação não traz o Requerimento | A nova opção também pode ficar fora |
| 188 e 201, Modelos de Edital | Copiam a configuração da inscrição pelo mesmo caminho do reaproveitamento | A opção precisa entrar nesse caminho |
| 099 e 100, relatórios | Grupo com menos de 5 pessoas não é detalhado | Regra pronta para a tabela por município |
| 111, Kit de Divulgação | Origem de campanha ficou para uma spec própria | Fora deste escopo |
| 204, grupos de prioridade | Especificada, não implementada; reserva a próxima versão do conteúdo publicado (30) | A 205 usa a versão seguinte |

**Frentes abertas.** Nenhum PR aberto trata de localização. O
[PR 677](https://github.com/vitofranzosi/processo_seletivo/pull/677) mexe no cadastro do candidato, tela
que esta proposta não toca. O Ifes ADS aparece no repositório só como ideia exploratória.

**O que os Editais reais pedem.** Procurei nos Editais da amostra:

- **Endereço completo:** aparece no anexo do Requerimento de Matrícula (por exemplo, 28, 35, 57, 59, 77
  e 78). Não encontrei Edital que o peça no formulário de inscrição. Dois arquivos não tinham texto
  pesquisável e ficaram fora da busca.
- **Residência como regra:** 154/2025 e 173/2025 exigem morar no Espírito Santo, com comprovante. O 154
  ainda pontua quem mora no município do polo, e o 140/2025 prefere quem mora lá. O 69/2026 pede
  comprovante de residência a todos. Isso é regra do certame, e não estatística (ver item 7).

## 2. O que dá para reaproveitar

| Peça | Onde está | Serve? |
|---|---|---|
| Lista de estados e saneamento dos campos | [nomes.py](../backend/processo_seletivo/requerimentos/domain/nomes.py), [declaracao.py](../backend/processo_seletivo/requerimentos/domain/declaracao.py) | Sim |
| Resposta "prefiro não declarar" | Cor ou raça e renda, no Requerimento | Sim, o mesmo padrão |
| Cópia do requerimento anterior para o novo | [preencher.py:337](../backend/processo_seletivo/requerimentos/application/preencher.py) | Sim, com mais uma origem |
| Opção do Edital com comando próprio, publicada e copiada | Limite de inscrições e momento do Requerimento | Sim, o mesmo caminho |
| Proteção da inscrição enviada | Gatilho que compara a linha inteira | Sim: uma coluna nova já nasce protegida |
| Relatório do Edital e regra dos menos de 5 | [relatorio_do_edital.py](../backend/processo_seletivo/interface/relatorio_do_edital.py) | Sim |
| Serviço de CEP | [endereco.py](../backend/processo_seletivo/requerimentos/domain/endereco.py) | **Não neste caso** |
| Bloco de endereço na tela e o script do CEP | `portal/requerimento.py`, `cep.js` | **Não**, estão presos à tela do Requerimento |

**Sobre o CEP.** O pedido fala em serviço de CEP; o que existe é uma **base local** de 1,2 milhão de
CEPs, por decisão de não enviar CEP a terceiros. Ela funciona bem como ajuda ao preenchimento, mas não
pode ser requisito da inscrição:

- É carregada à parte, precisa de atualização mensal e ainda
  não tem responsável definido (resolvido na `245`: ela vem com o sistema). Base vazia é um estado previsto.
- Sem CEP reconhecido, o município vira texto livre, e "V. Velha" e "Vila Velha" contam separado.

**A única peça nova** é a lista de municípios do IBGE: 5.571 nomes, cerca de 49 KB comprimidos, num
arquivo do próprio sistema. Nenhum nome se repete dentro do mesmo estado, então estado e nome bastam para
achar o código. Não há serviço externo que possa cair.

## 3. Alternativas de coleta

| | Não perguntar | Município e estado | Endereço completo |
|---|---|---|---|
| Campos a mais | 0 | 2 | 7 |
| Altura a mais no celular (375 px)¹ | 0 | 374 px (+18%) | 849 px (+41%) |
| Mostra de onde vem a procura | Não | Sim | Sim, sem ganho sobre o município |
| Uso comprovado na inscrição | n/a | Planejamento da oferta | Nenhum na amostra |
| Depende da base de CEP | Não | Não | Para ser rápido, sim |
| Já existe | É o comportamento atual | Não | Sim, no Requerimento |

¹ A página "Sua inscrição" tem 2.047 px hoje, no Edital de demonstração.

**Por que o endereço completo não entra.** A LGPD limita a coleta ao mínimo necessário para a finalidade
(art. 6º, III), e o projeto adota a mesma regra (Constituição, Princípio III). Rua e número não respondem a
nenhuma pergunta de planejamento que o município não responda. Quem precisa do endereço para a matrícula
já tem o Requerimento. Se surgir um Edital com cláusula que use o endereço na seleção, a questão reabre
com um caso concreto.

**Outros caminhos que descartei:**

- **Deduzir pelo DDD ou pelo endereço de rede:** é impreciso e usa o dado para algo que a pessoa não
  autorizou.
- **Guardar no cadastro do candidato:** o dado passaria a ser pedido a todos, inclusive em Editais que não
  perguntam.
- **Usar os fatos declarados do Perfil:** existem para a classificação, e a resposta não pode influir nela.

**Obrigatório ou facultativo?** Deixar a escolha ao responsável criaria duas versões do dado, impossíveis
de comparar entre Editais. Campo facultativo em branco também não diz se a pessoa não quis responder ou
não viu a pergunta. Com "Prefiro não informar", ninguém é barrado e o silêncio vira resposta contável.

## 4. Modelo de configuração recomendado

**Uma caixa de seleção por Edital, desmarcada por padrão:** "Perguntar o município e o estado em que o
candidato mora".

| Situação | Comportamento |
|---|---|
| Caixa desmarcada | Nada muda na inscrição |
| Caixa marcada | A pessoa informa estado e município, "Moro fora do Brasil" ou "Prefiro não informar" |
| Requerimento **na convocação** | A caixa funciona, e a resposta adianta parte do Requerimento |
| Requerimento **na inscrição** | A caixa fica indisponível: município e estado já são obrigatórios ali |
| Depois de publicado | Não se altera por Retificação |

- **Vale para o Edital inteiro**, e não por Perfil. Não encontrei caso que peça a divisão.
- **Não se retifica** pela mesma razão do momento do Requerimento: mudar no meio do prazo deixaria parte
  dos inscritos com a pergunta e parte sem.
- **Aparece no PDF** em uma frase, na seção da inscrição, dizendo o que se pergunta, para quê e que não
  influi na seleção.

## 5. Telas

### 5.1 Responsável pelo Edital

Fica na etapa **Inscrição**, em seção própria, antes do Requerimento de Matrícula. É a etapa que já reúne o
que se pede ao candidato, e não cria etapa nem página nova.

**Padrão, sem perguntar:**

![Seção Município do candidato com a caixa desmarcada](parecer-localizacao-do-candidato-2026-12-22/edital-1-padrao.png)

**Perguntando, com a ajuda aberta:**

![Caixa marcada e a ajuda da seção aberta](parecer-localizacao-do-candidato-2026-12-22/edital-2-perguntando.png)

**Com o Requerimento na inscrição, a tela explica por que a caixa não está disponível:**

![Caixa indisponível, com o motivo](parecer-localizacao-do-candidato-2026-12-22/edital-3-requerimento-na-inscricao.png)

### 5.2 Candidato

A pergunta fica em **"Sua inscrição"**, logo depois de "Seus dados". O motivo aparece antes dos campos.

| Em branco | Já preenchido |
|---|---|
| ![Pergunta em branco](parecer-localizacao-do-candidato-2026-12-22/candidato-1-em-branco.png) | ![Pergunta preenchida com a última inscrição](parecer-localizacao-do-candidato-2026-12-22/candidato-2-preenchido.png) |

| Município não encontrado | Prefiro não informar |
|---|---|
| ![Erro no campo Município](parecer-localizacao-do-candidato-2026-12-22/candidato-3-nao-encontrado.png) | ![Só o campo Estado aparece](parecer-localizacao-do-candidato-2026-12-22/candidato-4-prefiro-nao-informar.png) |

- **Preenchimento rápido:** a pessoa escolhe o estado e digita o começo do município, com sugestões. Acento
  e maiúscula não importam. Sem JavaScript, o campo continua funcionando e o servidor confere.
- **Quem já se inscreveu antes** recebe a última resposta, vinda da última inscrição enviada ou, na falta
  dela, do último Requerimento. A tela diz a origem e deixa mudar. Seria o primeiro dado que a inscrição
  traz de outro Edital.
- **Na revisão,** aparece uma linha: "Onde mora: Vila Velha/ES".

![Linha Onde mora na revisão](parecer-localizacao-do-candidato-2026-12-22/candidato-5-revisao.png)

**No Requerimento, depois:** município e estado já vêm preenchidos. O CEP completa o resto e, se apontar
outro município, vale o do CEP.

![Requerimento com município e UF preenchidos](parecer-localizacao-do-candidato-2026-12-22/requerimento-preenchido.png)

**Para comparar,** a [alternativa descartada, com endereço completo](parecer-localizacao-do-candidato-2026-12-22/alternativa-endereco-completo.png).

### 5.3 Leitura pela equipe

![Tabela Onde moram os inscritos, no Relatório do Edital](parecer-localizacao-do-candidato-2026-12-22/relatorio-do-edital.png)

*Números de exemplo.* A tabela conta inscrições enviadas, e não pessoas. No Edital que pede o Requerimento
na inscrição, ela leria o município dele, conferido contra a mesma lista (decisão 4).

## 6. Impactos

| Área | O que muda |
|---|---|
| **Inscrição** | Quatro colunas: tipo de resposta, código do IBGE, município e estado. Sem tabela nova e sem gatilho novo. Vazio significa "não foi perguntado". |
| **Edital** | Uma coluna, com comando próprio e registro na trilha |
| **Conteúdo publicado** | Uma chave nova, com a versão seguinte à da 204, e uma linha em cada lista que cobre o conteúdo: Retificação, alterações, PDF, revisão e assistente |
| **Requerimento** | Mais uma origem no preenchimento inicial. O requerimento anterior, quando existe, continua vencendo. Nada muda no que ele exige. |
| **Modelos de Edital e reaproveitamento** | Copiam a escolha pela função que já copia o limite e o Requerimento, e as telas de confirmação passam a mostrá-la |
| **Modelos do GPS (201)** | Nenhum arquivo muda. Sem a chave, vale "não perguntar". |
| **Importação (183)** | Fica fora, como o Requerimento hoje. Dá para acrescentar depois como campo opcional. |
| **Editais publicados** | Continuam iguais, inclusive o documento e o resumo criptográfico. São lidos como "não pergunta". |
| **Rascunhos de Edital** | Ficam com a caixa desmarcada |
| **Quem vê a resposta** | O candidato e quem já pode consultar inscrições. Ela não vai para comprovante, listas públicas, avaliação nem trilha. |

## 7. Governança, riscos e casos de borda

### 7.1 O que o dado permite saber

- **De onde vem a procura**, por Edital, já na primeira versão.
- **Demanda por região e comparação entre Editais**, depois, somando os relatórios.
- **Procura e oferta presencial**, só com leitura humana por enquanto. O local do Perfil é texto livre ("Campus
  de Alegre", "Cefor, Vitória/ES", ou quatro cidades na mesma frase), e o sistema não consegue cruzá-lo.
- **Não diz como a pessoa soube do Edital.** Morar em Alegre não significa ter vindo de um anúncio em Alegre.
  Canal de divulgação é outro dado, que o GPS não coleta, e a tabela avisa isso.

### 7.2 LGPD

| Exigência | Como a proposta atende |
|---|---|
| Finalidade informada (art. 6º, I; art. 23, I) | Texto no ponto da pergunta e frase no Edital |
| Mínimo necessário (art. 6º, III) | Município, sem CEP nem rua |
| Base legal | Sugiro política pública e estudos (art. 7º, III e IV), a confirmar com o encarregado de dados |
| Uso posterior | Só para finalidade compatível com a informada |
| Dado agregado (art. 12) | Deixa de ser pessoal se ninguém puder ser identificado, daí o agrupamento dos menores que 5 |
| Menores de 18 (art. 14) | Mesma pergunta, com a mesma saída "Prefiro não informar" |

**Responder à pergunta não autoriza campanha.** Autorização genérica é nula (art. 8º, § 4º). Usar os dados
de contato para divulgação exigiria consentimento próprio, separado da inscrição e revogável, em outra spec.
Com o Ifes ADS, o caminho compatível seria entregar **só totais por município**, nunca pessoas.

### 7.3 Riscos

| Risco | Resposta |
|---|---|
| **Usarem a pergunta como prova de residência** (o maior) | A ajuda diz que a pergunta não verifica residência e aponta para Documentos exigidos. A resposta não chega à avaliação nem à classificação. |
| Coletar e ninguém usar | A tabela sai na mesma entrega |
| Identificar alguém em município pequeno | Agrupar municípios com menos de 5 inscrições e não deixar o total revelar o que foi agrupado |
| Muitos "Prefiro não informar" | A própria tabela mostra o percentual. Se for alto, revê-se o texto da pergunta. |
| Resposta falsa ou desatualizada | Aceitável para estatística, e a tabela diz que o dado não é conferido |

### 7.4 Casos de borda

- **A pessoa muda de cidade depois do envio:** a inscrição guarda o que foi dito no envio, e o Requerimento
  aceita o endereço novo.
- **Inscrição cancelada e refeita:** a nova traz a resposta anterior para confirmar.
- **O rascunho foi aberto sem resposta:** o envio pede a resposta e leva ao campo.
- **Município criado ou renomeado:** atualiza-se a lista. As inscrições antigas mantêm código e nome do envio.
- **O responsável marca a caixa e depois pede o Requerimento na inscrição:** o sistema recusa a combinação e
  diz qual das duas mudar.
- **Edital reaproveitado de um que pergunta:** nasce perguntando, com aviso na confirmação.

## 8. Precisa de spec nova?

**Sim: a 205, pequena.** Não cabe como ajuste da 029, porque cria um dado pessoal novo, muda o conteúdo
publicado do Edital e tem finalidade própria.

| Entrega | Conteúdo |
|---|---|
| **A** | Caixa no Edital, publicação, pergunta ao candidato, revisão e cópia entre Editais |
| **B** | Tabela no Relatório do Edital e preenchimento inicial do Requerimento |

As duas devem chegar juntas à produção, porque a A sozinha coleta sem usar.

**Fora do escopo:** endereço completo, campanhas, CRM, Ifes ADS, canal de divulgação, mapa, painel entre
Editais, comprovação de residência e padronização do local de oferta. Este último é o próximo passo natural
se o Ifes quiser comparar procura e oferta.

### Decisões que preciso de você

| # | Decisão | Recomendo | Se for o contrário |
|---|---|---|---|
| 1 | Quantas opções | Duas, sem endereço completo | Sete campos na inscrição, e é preciso definir para que servem |
| 2 | Obrigatório ou facultativo | Sem escolha; "Prefiro não informar" é resposta | Mais uma opção por Edital, e dados que não se comparam |
| 3 | Retificação | Não permitir | É preciso decidir o que vale para quem já se inscreveu |
| 4 | Requerimento na inscrição | Caixa indisponível, e a tabela lê o município do Requerimento, com a finalidade informada também naquela tela | Esses Editais ficam sem a tabela, e o texto da caixa muda |
| 5 | Finalidade e base legal | Levar o texto da pergunta ao encarregado de dados antes de liberar em produção | n/a |

As quatro primeiras são necessárias para escrever a spec. A quinta pode correr em paralelo.

---

**Como verifiquei.** Li o código e as specs na `main` atual. Os wireframes e as medidas vêm das telas reais,
num banco de demonstração à parte. Os artigos da LGPD foram conferidos no texto atualizado da Câmara, e a
contagem de municípios, no serviço do IBGE. Não testei com candidatos nem com a equipe, e a análise de LGPD
não substitui a do encarregado de dados.
