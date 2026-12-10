# Feature Specification: Importação da configuração do Edital por arquivo

**Feature Branch**: `claude/183-importacao-de-configuracao`

**Created**: 2026-12-10

**Status**: Especificada a partir da auditoria de 10/12, da prova de conceito do mesmo dia e do
encaminhamento do usuário que autorizou o ciclo completo.

**Input**: Permitir que o Elaborador use um arquivo estruturado — produzido por uma *skill* oficial
do GPS a partir do edital em PDF, por outro sistema, por um script ou por uma pessoa — como ponto de
partida da configuração de um Edital em elaboração. O GPS valida, confere sem gravar, pede à pessoa
as decisões que o edital não tomou e o domínio exige, grava atomicamente no rascunho vazio pelos
mecanismos existentes e mantém consultáveis, durante a elaboração, a origem e as pendências da
importação. O GPS não depende de IA.

> **Identificadores definidos.** Esta spec define **FR-8500 a FR-8561**, **SC-2960 a SC-2969** e
> **UX-1050 a UX-1058**. As decisões são `D-001` a `D-012`, desta feature.

## Por que esta feature existe

A primeira oferta de cada família de Edital é sempre composta do zero, porque o reaproveitamento
(`023`) exige um Edital de origem publicado no próprio GPS
([decisão sem carga retroativa](../../doc/decisao-sem-carga-retroativa.md)). O estudo de esforço
de 21/09 contou de ~116 a ~730 campos por Edital, e a maior parte é digitação de Perfis,
Modalidades, Cronograma, documentos e barema — informação que já existe no PDF do edital.

A [auditoria](../../doc/auditoria-importacao-estruturada-2026-12-10.md) mostrou que o GPS já faz a
operação com outra origem: o reaproveitamento grava um conteúdo estruturado no rascunho vazio pela
mesma porta que a tela usa. A [prova de conceito](../../doc/poc-importacao-estruturada-2026-12-10.md)
importou cinco editais reais com 98,1% de cobertura e 99,9% de exatidão, e mostrou onde a
materialização falha: hora que o edital não diz, condição de documento que o domínio não representa
e valor que o domínio exige e o edital não declara.

**A importação é uma nova origem para o ponto de partida, e não uma nova forma de compor.** Tudo o
que vem depois — completar, revisar, submeter, homologar, publicar — é o que já existe.

### Vocabulário

- **Arquivo de configuração**: o arquivo JSON no contrato `gps.edital.configuracao/1`.
- **Produtor**: quem fez o arquivo (a *skill*, outro sistema, uma pessoa). O GPS não sabe nem
  precisa saber qual.
- **Conferência**: o diagnóstico da importação antes de gravar.
- **Decisão da conferência**: um valor que o domínio exige, que o arquivo diz não saber, e que a
  pessoa informa na conferência.
- **Pendência da extração**: um aviso que o produtor escreveu no arquivo — divergência da fonte,
  regra não representável, ambiguidade, tema fora do escopo.
- **Não importado**: um objeto do arquivo que a importação não materializa, por decisão do contrato
  (condição não representável, valor incerto) ou da pessoa (não importar um Evento).
- **Derivado**: um valor que o GPS produz por regra determinística (código de Perfil que o edital não
  dá, numeração digitada retirada do texto).

### Escopo desta entrega

Uma spec só, em três incrementos internos: (A) contrato, tradução e importação; (B) conferência,
decisões, confirmação e painel da importação; (C) *skill* oficial e orientação. A Classificação e
tudo o que a §Out of Scope lista ficam fora.

## Clarifications

### Session 2026-12-10

*Respondidas sem consulta ao usuário, por serem técnicas ou de UX e estarem resolvidas pelo
encaminhamento de 10/12 (§8, §9, §13, §15 e §16), pela auditoria e pela prova. Nenhuma muda escopo,
significado normativo, regra de negócio ou estrutura de domínio.*

- Q: A hora decidida na conferência é norma do Edital ou convenção operacional? → A: É norma, como a
  hora digitada na etapa Cronograma. Por isso é decisão humana explícita, e a conferência diz que ela
  será publicada no Edital (D-006, FR-8533).
- Q: Por quanto tempo a confirmação vale depois da conferência? → A: Duas horas. Expirado o vínculo,
  a pessoa confere de novo (FR-8538, FR-8540).
- Q: A marca de "conferida" numa pendência da extração pode ser desfeita? → A: Não nesta entrega. A
  marca é um registro histórico; outra pessoa pode registrar a própria conferência sobre o mesmo item
  (FR-8550).
- Q: Quem vê o painel da importação, e até quando? → A: Quem pode ler o rascunho — elaborar,
  submeter ou homologar —, enquanto o Edital não é publicado. Marcar como conferido exige elaborar e
  o Edital em elaboração (FR-8547, FR-8551).
- Q: Como o painel fica recolhido "depois da primeira visita" sem guardar estado? → A: Aberto na
  página que segue a importação e recolhido em todas as outras; o resumo do painel mostra quantas
  pendências da extração faltam conferir (UX-1056).
- Q: Quem pode baixar a *skill* e o esquema? → A: Quem acessa a Documentação da gestão. O conteúdo é
  público por natureza e não traz dado de Edital nenhum (FR-8552).
- Q: Quais os limites padrão de leitura? → A: 1 MiB e 32 níveis de aninhamento, configuráveis; as
  cardinalidades e os tamanhos de texto ficam no próprio contrato (FR-8511, FR-8512).
- Q: Como o arquivo aponta a Modalidade da ampla concorrência? → A: Por uma marca na própria
  Modalidade, no máximo uma por Perfil, que só se usa quando o edital trata a ampla como modalidade;
  a quantidade dela é a do quadro na linha da ampla (FR-8515, FR-8517).

## User Scenarios & Testing *(mandatory)*

### User Story 1 — O Elaborador parte de um arquivo e chega ao rascunho composto (Priority: P1)

O Elaborador abre a composição de um Edital vazio, escolhe "Partir de um arquivo de configuração",
envia o arquivo, lê a conferência, responde às decisões que ela pede, confirma e cai na etapa
Identificação com os Perfis, o Cronograma, as Etapas, o barema, os documentos e as seções
preenchidos. Daí segue a composição normal.

**Why this priority**: é o valor inteiro da feature.

**Independent Test**: com um arquivo válido do conjunto de exemplos, a importação grava o rascunho e
as etapas da composição mostram o conteúdo, com as pendências do GPS de sempre.

**Acceptance Scenarios**:

1. **Given** um Edital em elaboração, de rascunho vazio, e um Elaborador, **When** ele envia um
   arquivo válido sem decisões pendentes e confirma, **Then** o rascunho recebe todos os objetos
   importáveis, a revisão do Edital avança uma vez, a trilha registra uma importação, e a pessoa vê a
   etapa Identificação com a confirmação do que foi importado.
2. **Given** o mesmo arquivo, **When** a conferência é exibida, **Then** nada foi gravado: nenhuma
   linha, nenhum registro de trilha, nenhuma revisão nova.
3. **Given** o Edital importado, **When** a pessoa completa a Classificação e o signatário pelas telas
   existentes, **Then** o Edital é submetido, homologado e publicado pelo fluxo de sempre.

---

### User Story 2 — O arquivo errado é recusado antes de tocar o rascunho (Priority: P1)

A pessoa envia um arquivo malformado, de outra versão, com campo desconhecido, com referência
quebrada, grande demais ou incompatível com o domínio (um Evento que termina antes de começar, um
barema que não fecha). O GPS diz o que está errado, onde no arquivo, em linguagem de quem compõe, e
deixa enviar outro.

**Why this priority**: o arquivo é entrada não confiável; recusar bem é tão importante quanto
importar.

**Independent Test**: cada classe de recusa do conjunto de exemplos inválidos produz a mensagem
esperada, e o rascunho continua vazio.

**Acceptance Scenarios**:

1. **Given** um arquivo com propriedade desconhecida, **When** enviado, **Then** a conferência diz
   "o arquivo não segue o formato" e nomeia a propriedade e o lugar; nada é gravado.
2. **Given** um arquivo cujo Evento termina antes de começar, **When** enviado, **Then** a recusa é do
   domínio, nomeia o Evento pela descrição e pela referência do arquivo, e nada é gravado.
3. **Given** um arquivo de 5 MB, **When** enviado, **Then** a recusa diz o limite antes de ler o
   conteúdo.

---

### User Story 3 — O que o edital não diz é decidido pela pessoa, e não inventado (Priority: P1)

O edital não diz a hora da maioria dos Eventos, nem sempre declara o cadastro de reserva, o caráter
de uma Etapa ou a data da norma da reserva. O domínio exige esses valores. A conferência mostra cada
caso com o trecho do edital e pede a decisão — com atalho para aplicar a mesma resposta a vários
casos —, e permite não importar um Evento cuja hora a pessoa não quer decidir agora.

**Why this priority**: sem isso, 56 de 59 Eventos da prova não chegariam ao rascunho, ou o GPS
publicaria horas que ninguém afirmou.

**Independent Test**: um arquivo com Eventos sem hora só pode ser confirmado depois de cada hora
informada ou de cada Evento marcado para não importar; a hora gravada é a informada, e a trilha a
registra como decisão humana.

**Acceptance Scenarios**:

1. **Given** um arquivo com 10 Eventos sem hora, **When** a conferência é exibida, **Then** ela lista
   os 10, com a data e o trecho, e o botão de importar só fica disponível quando todos têm resposta.
2. **Given** a pessoa informa "08:00" no atalho "mesma hora para os inícios sem hora", **When** confere
   de novo, **Then** todos os inícios sem resposta recebem 08:00, e os que ela já tinha preenchido
   ficam como estavam.
3. **Given** um Perfil cujo cadastro de reserva o arquivo diz `ausente`, **When** a pessoa não escolhe
   o tipo, **Then** a importação não é confirmada; o GPS nunca assume "não há cadastro".

---

### User Story 4 — A origem e as pendências da importação ficam à mão durante a elaboração (Priority: P2)

Dois dias depois, a pessoa volta ao Edital. Um painel recolhível, "Da importação", diz de que
arquivo o Edital partiu, quais pendências o produtor escreveu, o que não foi importado e por quê,
que valores ela decidiu na conferência e que valores o GPS derivou, cada um com a página do edital.
Ela marca uma pendência como conferida.

**Why this priority**: as pendências da extração são o que o GPS não sabe recalcular; perdê-las ao
fim da conferência devolveria o trabalho de ler o edital inteiro.

**Independent Test**: depois da importação e de uma gravação de etapa qualquer, o painel continua
listando as mesmas pendências, e as origens dos objetos que continuam existindo.

**Acceptance Scenarios**:

1. **Given** um Edital importado, **When** a pessoa grava a etapa Perfis, **Then** o painel continua
   com as pendências e as origens dos Perfis.
2. **Given** um Perfil importado e depois removido, **When** o painel lista as origens, **Then** o
   Perfil aparece como "removido depois da importação", e não como valor vigente.
3. **Given** uma pendência da extração, **When** a pessoa a marca como conferida, **Then** o painel
   passa a mostrá-la como conferida, por quem e quando, e a trilha registra o ato.

---

### User Story 5 — Quem não é técnico sabe como obter o arquivo (Priority: P2)

A pessoa nunca ouviu falar de JSON. A página de orientação explica o que é o arquivo, como gerá-lo a
partir do PDF com a *skill* oficial numa ferramenta de IA de sua escolha, ou escrevê-lo de outra
forma, como importar, o que fazer quando der erro, quais são os limites e por que é preciso conferir.
Ela baixa a *skill*.

**Why this priority**: sem orientação, o importador serve só a desenvolvedores.

**Independent Test**: a página está na Documentação da gestão, o pacote da *skill* é baixável, e o
esquema dentro dele é o mesmo que o GPS usa para validar.

**Acceptance Scenarios**:

1. **Given** um Elaborador na tela de importar, **When** segue "Como obter o arquivo", **Then** chega
   à orientação, sem jargão, com o link de download da *skill*.
2. **Given** o pacote baixado, **When** se compara o esquema dele com o do GPS, **Then** são idênticos.

---

### Edge Cases

- Rascunho que deixou de estar vazio entre a conferência e a confirmação: a confirmação é recusada
  como obsoleta, nada é gravado, e a pessoa volta à composição.
- Outra pessoa grava o rascunho entre a conferência e a confirmação: revisão obsoleta; conferir de
  novo.
- Clique duplo em "Importar": um Edital, uma importação na trilha.
- O mesmo arquivo importado em dois Editais vazios: legítimo; cada um ganha identidades próprias.
- Arquivo com chave JSON repetida no mesmo objeto: recusado como ambíguo.
- Arquivo com o mesmo `ref` em dois objetos: recusado.
- Arquivo com texto contendo marcação HTML, instruções ou chaves de template: gravado como texto,
  exibido escapado, nunca executado.
- Arquivo que declara o número do Edital diferente do Edital de destino: aviso de divergência; a
  identidade do destino não muda.
- Barema com critérios mutuamente exclusivos que a fonte declara com máxima menor que a soma: o
  domínio recusa; a importação não remove a máxima nem soma pontuações para passar.
- Documento condicional que o domínio não representa: não importado e listado; nunca vira
  obrigatório para todos nem facultativo.
- Edital de destino de outra Unidade, fora da elaboração, de Processo encerrado, ou pessoa sem
  permissão: a importação não é oferecida, e a rota responde como as demais da composição.
- Conferência aberta e abandonada: nada fica gravado; não há o que limpar.
- Arquivo com origem que aponta página além do total declarado: aviso de conferência, sem recusa.
- Arquivo sem nenhum Perfil: recusado, porque o domínio exige ao menos um.

## Requirements *(mandatory)*

### Functional Requirements

#### Disponibilidade e permissão

- **FR-8500**: A importação MUST ser oferecida somente na composição de um Edital em elaboração, de
  Processo que aceita mudanças, cujo rascunho está vazio pela mesma definição que o reaproveitamento
  já usa, e a quem tem a permissão de elaborar o Edital no escopo da Unidade dele.
- **FR-8501**: Fora dessas condições, as rotas da importação MUST responder como as demais rotas da
  composição respondem a quem não pode compô-la, sem revelar a existência do Edital.
- **FR-8502**: A importação MUST NOT criar Processo, Edital, pessoa, vínculo, permissão, Unidade ou
  autoridade, nem alterar número, ano, título ou descrição do Edital de destino.

#### Contrato

- **FR-8503**: O GPS MUST validar o arquivo contra o contrato versionado `gps.edital.configuracao/1`,
  publicado como JSON Schema e distribuído junto da *skill*.
- **FR-8504**: O contrato MUST representar o que o edital diz em conceitos do domínio — Perfil,
  Modalidade, quadro de vagas, Evento, Etapa, critério, documento, seção, pendência —, e MUST NOT
  reproduzir tabelas, serializers ou o conteúdo canônico interno.
- **FR-8505**: Todo objeto normativo do arquivo MUST trazer a origem no edital (página e trecho), que
  serve à conferência humana e não prova que o valor está certo.
- **FR-8506**: O contrato MUST distinguir, nos campos em que a diferença muda o significado, o valor
  declarado, o ausente (o edital não diz), o incerto (o edital é contraditório ou ilegível, com
  evidências) e o não aplicável (o edital diz que não há).
- **FR-8507**: Os objetos MUST se referenciar por identificadores locais únicos no arquivo; o GPS MUST
  gerar identidades próprias e MUST recusar referência a identificador inexistente ou repetido.
- **FR-8508**: Propriedade fora do contrato MUST ser recusada, exceto dentro do bloco de extensões,
  que é ignorado e listado na conferência.
- **FR-8509**: O contrato MUST NOT admitir expressão, fórmula, template ou outro conteúdo executável.
- **FR-8510**: Uma versão maior diferente da aceita MUST ser recusada com a versão esperada na
  mensagem; versões novas só acrescentam campos opcionais dentro da mesma versão maior.

#### Leitura do arquivo

- **FR-8511**: O GPS MUST recusar, antes de interpretar o conteúdo, arquivo acima do limite de
  tamanho configurado (1 MiB por padrão), que não seja texto UTF-8, que não seja JSON, que tenha chave
  repetida num mesmo objeto, ou cuja profundidade de aninhamento passe do limite configurado (32
  níveis por padrão).
- **FR-8512**: Cardinalidades e tamanhos de texto MUST ter limites no contrato, e o GPS MUST aplicá-los
  antes de traduzir.
- **FR-8513**: O arquivo MUST NOT ser guardado integralmente; o GPS guarda o resumo criptográfico dele,
  o nome, a versão do contrato, o produtor declarado e a proveniência.

#### Tradução

- **FR-8514**: Cada Perfil do arquivo MUST virar um Perfil do rascunho com código, nome, descrição,
  localidade, vagas imediatas, requisitos, atribuições, carga horária e remuneração quando o arquivo
  os traz; o código ausente MUST ser derivado de forma determinística e listado como derivado.
- **FR-8515**: As Modalidades MUST ser importadas com código, nome e Regra Normativa quando o arquivo
  traz fundamento, data do fundamento e percentual declarado ou não aplicável; a Modalidade marcada
  como a ampla concorrência MUST ser apontada como tal no Perfil.
- **FR-8516**: Percentual ausente ou incerto MUST NOT virar "sem percentual": a Regra Normativa dessa
  Modalidade MUST ficar não importada, com a razão listada, e a Modalidade importada sem ela.
- **FR-8517**: O quadro de vagas MUST ser importado com a quantidade da ampla concorrência e a de
  cada lista reservada quando o arquivo o traz; quantidade incerta MUST impedir a confirmação até o
  arquivo ser corrigido.
- **FR-8518**: Os Eventos MUST ser importados com descrição, tipo, início, término, local e a marca do
  período de inscrições; o tipo ausente MUST ser derivado e listado.
- **FR-8519**: As Etapas MUST ser importadas com nome, ordem, forma, caráter eliminatório e
  classificatório, peso, notas mínima e máxima, Evento e os rótulos do resultado da Etapa decisória,
  quando o arquivo os traz.
- **FR-8520**: O barema de cada Etapa MUST ser importado com nome, descrição, pontuação máxima,
  pontos por unidade, unidade e documento comprobatório de cada critério; critério de pontuação
  incerta MUST deixar o barema da Etapa inteiro não importado, com a razão listada.
- **FR-8521**: Os documentos exigidos MUST ser importados com nome, instruções, obrigatoriedade,
  momento, Perfil e código de Modalidade; a condição de exigência MUST ser importada só onde o
  domínio a admite.
- **FR-8522**: Documento com condição que o domínio não admite, ou com obrigatoriedade incerta, MUST
  ficar não importado, com a condição citada; MUST NOT ser convertido em obrigatório para todos nem em
  facultativo.
- **FR-8523**: As seções textuais MUST ser importadas pelas chaves do catálogo; várias entradas da
  mesma chave MUST ser unidas na ordem do arquivo; a numeração digitada no começo dos parágrafos MUST
  ser retirada e a retirada listada como derivada.
- **FR-8524**: O limite de inscrições por candidato MUST ser importado quando declarado, pela regra
  que o GPS já aplica a esse campo; ausente, o campo continua vazio ("sem limite declarado", que é o
  significado dele hoje); incerto, fica não importado e listado.
- **FR-8525**: A identificação do arquivo (número, ano, título) MUST ser comparada com a do Edital de
  destino, e a divergência MUST aparecer como aviso da conferência.
- **FR-8526**: Contagens anunciadas pelo edital (Perfis, vagas, Eventos, documentos) MUST ser
  comparadas com as extraídas, e a diferença MUST aparecer como aviso da conferência.
- **FR-8527**: As únicas derivações MUST ser: o código de Perfil ausente, o tipo de Evento ausente,
  a chave de documento e a retirada da numeração digitada no começo dos parágrafos. Nenhum outro
  texto é alterado; caractere que o documento oficial não imprime MUST continuar sendo recusado pela
  conferência de publicação, como hoje.

#### Decisões da conferência

- **FR-8528**: Quando o domínio exige um valor que o arquivo declara ausente ou incerto, a importação
  MUST pedir a decisão da pessoa na conferência, e MUST NOT completá-lo com um padrão.
- **FR-8529**: São decisões da conferência: a hora de cada início e término de Evento que o edital
  não diz; o tipo de cadastro de reserva de Perfil que o edital não declara com segurança; o caráter
  eliminatório e classificatório e a forma de Etapa que o edital não declara; a data do fundamento de
  Regra Normativa que o edital não diz.
- **FR-8530**: A hora MAY ser respondida por um atalho que preenche, de uma vez, os inícios ou os
  términos ainda sem resposta; o atalho MUST NOT sobrescrever resposta já dada.
- **FR-8531**: A pessoa MUST poder decidir não importar um Evento sem hora; a data do fundamento MUST
  poder ficar em branco, e então a Regra Normativa fica não importada.
- **FR-8532**: A confirmação MUST ficar indisponível enquanto alguma decisão obrigatória estiver sem
  resposta.
- **FR-8533**: O valor decidido MUST ser gravado como o valor do rascunho e registrado, na trilha da
  importação, como decisão humana, com a decisão e a origem no edital.

#### Conferência e confirmação

- **FR-8534**: A conferência MUST executar a importação inteira com as decisões dadas, ler as
  pendências que o GPS calcularia sobre o rascunho resultante, e desfazer tudo, sem deixar linha,
  registro de trilha, reserva de idempotência, revisão nova, trava ou efeito externo.
- **FR-8535**: A conferência MUST mostrar: o arquivo e o produtor declarado; a versão do contrato; o
  Edital de destino; as divergências de identificação e de contagem; o resumo do que será importado,
  por componente e com quantidades; o que não será importado e por quê; os valores derivados; as
  decisões pedidas; as pendências da extração; os impedimentos e avisos que o GPS calcula sobre o
  resultado; e a página do edital de cada item, quando o arquivo a traz.
- **FR-8536**: Recusa estrutural, de tradução ou de domínio MUST aparecer como impedimento da
  importação, nomeando o objeto pela referência do arquivo e pelo nome legível, e MUST impedir a
  confirmação. Recusa é do arquivo inteiro; "não importado" é de um objeto, por regra do contrato
  ou decisão da pessoa, e não impede a importação.
- **FR-8537**: Os impedimentos de publicação calculados pelo GPS (por exemplo, Perfil sem marco)
  MUST aparecer como o que falta compor depois, e MUST NOT impedir a importação.
- **FR-8538**: A confirmação MUST estar vinculada ao conteúdo conferido, às decisões dadas, ao Edital
  de destino, à revisão do rascunho e à pessoa, por um vínculo que o cliente não consegue forjar nem
  reaproveitar com outro conteúdo, e que vale por duas horas.
- **FR-8539**: No momento da confirmação, o GPS MUST refazer todas as validações e precondições —
  permissão, escopo, estado, revisão, rascunho vazio, contrato, tradução e domínio — e MUST NOT confiar
  no resultado da conferência.
- **FR-8540**: Vínculo expirado, revisão obsoleta ou rascunho que deixou de estar vazio MUST recusar a
  confirmação sem gravar nada, com o caminho de volta (conferir de novo ou ir à composição).

#### Gravação

- **FR-8541**: A importação MUST gravar o rascunho exclusivamente pelos comandos que a composição já
  usa — o de substituição do rascunho e o do limite de inscrições —, numa transação só, e MUST NOT
  duplicar regra de domínio.
- **FR-8542**: A importação MUST ser idempotente: a mesma confirmação repetida devolve o mesmo
  Edital e produz um registro só; a mesma chave com outro conteúdo é recusada.
- **FR-8543**: Falha em qualquer ponto da gravação MUST desfazer a importação inteira.
- **FR-8544**: A importação MUST NOT ser parcial por recuperação de erro: só não é importado o que o
  contrato ou a decisão da pessoa marcou para não importar, e tudo isso é listado.
- **FR-8545**: A importação MUST NOT publicar, submeter, homologar, notificar, enviar mensagem,
  convocar nem executar qualquer ato posterior à elaboração.

#### Proveniência e pendências

- **FR-8546**: A importação MUST registrar na trilha do Edital, num evento próprio, o resumo do
  arquivo, o nome, a versão do contrato, o produtor declarado, a origem de cada objeto importado por
  identidade, as pendências da extração, os não importados, os derivados, as decisões e os avisos da
  conferência — e nenhum valor normativo.
- **FR-8547**: Enquanto o Edital não for publicado, a composição MUST mostrar, em todas as etapas e
  a quem pode ler o rascunho, que o Edital partiu de um arquivo, e oferecer o painel da importação.
- **FR-8548**: O painel MUST separar pendências da extração, não importados, decisões da conferência,
  derivados e origem dos objetos; MUST NOT misturá-los às pendências que o GPS calcula.
- **FR-8549**: A origem de um objeto MUST ser resolvida pela identidade dele no rascunho atual, e o
  objeto removido depois MUST aparecer como removido; o painel MUST dizer que o valor pode ter sido
  alterado depois da importação.
- **FR-8550**: A pessoa com permissão de elaborar, com o Edital em elaboração, MUST poder marcar uma
  pendência da extração ou um não importado como conferido; a marca MUST ser registrada na trilha,
  com autor e instante, MUST NOT alterar o registro da importação e não se desfaz nesta entrega.
- **FR-8551**: Depois da publicação, o painel MUST deixar de ser oferecido na composição, e a trilha
  MUST continuar guardando a importação.

#### Skill oficial e orientação

- **FR-8552**: O GPS MUST distribuir a *skill* oficial como pacote baixável pela gestão, com o núcleo
  de instruções independente de fornecedor, o JSON Schema, exemplos válidos, exemplos inválidos, a
  tabela de ambiguidades, as instruções de uso e uma embalagem de referência para plataformas que
  aceitam *skills*.
- **FR-8553**: O esquema do pacote MUST ser o mesmo arquivo que o GPS usa para validar.
- **FR-8554**: A *skill* MUST instruir o produtor a ler o edital inteiro com anexos e tabelas, não
  inventar, não corrigir a fonte, distinguir ausente, incerto e não aplicável, registrar a origem de
  cada objeto, preservar condições, não presumir horas, não estruturar o que está fora do escopo e
  validar a saída quando a plataforma permitir; e MUST orientar o uso com PDF digitalizado.
- **FR-8555**: A Documentação da gestão MUST ter uma página de orientação para quem não é técnico,
  com o que é o arquivo, como obtê-lo, como importar, o que fazer diante de erros, os limites e a
  razão de conferir.
- **FR-8556**: A importação MUST funcionar sem a *skill* e sem qualquer componente de IA no GPS.

#### Segurança e trilha

- **FR-8557**: Todo texto vindo do arquivo MUST ser exibido escapado nas telas e tratado como dado.
- **FR-8558**: A importação e a marca de conferência MUST exigir a permissão de elaborar e o escopo
  da Unidade, como os demais comandos da composição.
- **FR-8559**: Exemplos válidos e inválidos da *skill* MUST ser verificados pela suíte contra o
  esquema, a tradução e o domínio, para que esquema, exemplos, instruções e tradução não divirjam.
- **FR-8560**: Mensagens de recusa MUST ser escritas para quem compõe o Edital, nomeando o que está
  errado e onde no arquivo, sem rastro técnico.
- **FR-8561**: O GPS MUST registrar a importação de modo que a origem de um Edital iniciado por
  arquivo possa ser respondida pela trilha, como já se responde a do reaproveitamento.

### Requisitos de experiência

- **UX-1050**: A etapa Identificação de um Edital vazio MUST apresentar os três pontos de partida —
  compor do zero, partir de um Edital anterior, partir de um arquivo — sem nova etapa obrigatória.
- **UX-1051**: A tela de importar MUST dizer o formato e o limite, mostrar o arquivo escolhido e
  oferecer o caminho para a orientação e para a *skill*.
- **UX-1052**: A conferência MUST começar pela situação (pode importar / precisa de decisões / não
  pode importar) e pelo resumo em quantidades; os detalhes de cada grupo MUST ficar recolhidos até
  serem pedidos, salvo os impedimentos.
- **UX-1053**: As decisões MUST ser agrupadas por tipo, com o trecho do edital ao lado de cada uma e
  o atalho de aplicar a vários; a decisão que muda conteúdo normativo MUST ser diferente, em texto, de
  uma confirmação operacional.
- **UX-1054**: Listas longas (dezenas de Perfis, Eventos, documentos ou critérios) MUST caber na
  largura da coluna da composição, sem tabela que role na horizontal.
- **UX-1055**: Depois de importar, a pessoa MUST chegar à etapa Identificação com a confirmação do
  que foi importado e do que ficou para ela.
- **UX-1056**: O painel da importação MUST abrir expandido na página que segue a importação e
  recolhido nas demais, com o número de pendências da extração ainda não conferidas visível no resumo.
- **UX-1057**: Telas e painel MUST funcionar a 375 px, por teclado e com leitor de tela, sem depender
  só de cor para dizer situação, e MUST usar os componentes e as folhas da gestão.
- **UX-1058**: Os estados — elegível, não elegível, sem arquivo, arquivo inválido, arquivo
  incompatível, válido com pendências, com decisões pedidas, confirmação obsoleta, conflito de
  concorrência, importação concluída e falha — MUST ter texto próprio e caminho de saída.

### Key Entities

- **Arquivo de configuração**: o documento JSON do contrato. Não é guardado.
- **Importação**: o evento da trilha do Edital que registra a importação, com a proveniência, as
  pendências, os não importados, os derivados e as decisões.
- **Marca de conferência**: o evento da trilha que registra que alguém conferiu uma pendência da
  importação.
- Os objetos do rascunho (Perfil, Modalidade, Regra Normativa, linha do quadro, Evento, Etapa,
  critério, documento, seção) são os que já existem.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-2960**: Os arquivos de regressão vindos dos cinco editais com texto da prova de conceito
  importam no GPS, depois das decisões da conferência, com todos os objetos importáveis presentes no
  rascunho.
- **SC-2961**: Todo exemplo inválido da *skill* é recusado na camada esperada, com a mensagem
  esperada, e o rascunho permanece vazio.
- **SC-2962**: Depois de uma conferência, o banco tem exatamente as mesmas linhas, registros de trilha
  e reservas que antes.
- **SC-2963**: A conferência de um arquivo de 1 MiB responde em menos de 5 segundos no ambiente de
  desenvolvimento.
- **SC-2964**: Nenhum valor que o arquivo declara ausente ou incerto chega ao rascunho sem uma decisão
  registrada da pessoa.
- **SC-2965**: Um Edital importado e completado pelas telas existentes é submetido, homologado e
  publicado pelo fluxo de sempre.
- **SC-2966**: Depois de qualquer gravação de etapa, o painel continua resolvendo a origem de todo
  objeto importado que continua existindo.
- **SC-2967**: Uma pessoa sem conhecimento de JSON, seguindo só a página de orientação, obtém a
  *skill* e chega à conferência de um arquivo (validação operacional, roteiro no quickstart).
- **SC-2968**: Na sessão cronometrada com a equipe, o tempo de importar, conferir e corrigir é medido
  contra o de compor à mão nas mesmas etapas (roteiro no quickstart; enquanto não executada, a
  redução de esforço continua estimada).
- **SC-2969**: As telas novas passam nos guardiões de acessibilidade, de estilo e de vocabulário da
  suíte, e são conferidas no navegador a 375 px e na largura da gestão.

## Assumptions

- O Elaborador já criou o Processo e o Edital, com número, ano e título; a importação parte daí.
- O limite padrão de 1 MiB cobre com folga os editais medidos (de 30 a 106 KB na prova).
- A hora decidida na conferência é norma do Edital a partir daí, como a hora digitada na etapa
  Cronograma; a conferência deixa isso explícito.
- O pacote da *skill* é versionado com o contrato e servido pela própria aplicação.
- O tempo humano de conferência só é medido pela sessão com a equipe, que não depende desta entrega.

## Out of Scope

- Marcos classificatórios, corte, sorteio, desempate, reversão, forma de convocação, comissões,
  agenda, inscrições, resultados.
- Importação para Edital publicado, Retificação por arquivo, substituição ou mescla de rascunho
  preenchido, exportação, API externa, anexos binários, OCR ou extração de PDF no GPS, integração com
  provedor de IA, carga de Edital histórico.
- Evento com precisão de data, condição de documento na inscrição, critérios mutuamente exclusivos
  no barema, reserva por ordem ordinal de chamada: limites de domínio registrados separadamente
  ([achados](../../doc/achados-importacao-estruturada-2026-12-10.md)), sem autorização de escopo.

## Requisitos vigentes afetados

- O reaproveitamento (`023`) continua igual; a importação divide com ele a etapa Identificação e a
  definição de rascunho vazio.
- A trilha ganha dois tipos de evento; nenhuma regra de trilha muda.

## Decisões incorporadas

### D-001 — Importar no rascunho vazio de um Edital existente

A importação acontece na composição, e não na criação do Processo, para preservar a separação entre
Gestor (cria o Processo) e Elaborador (compõe). Substituir rascunho preenchido fica fora.

### D-002 — Contrato próprio, e não o formato interno

O contrato descreve o que o edital diz, com referências locais, e é traduzido para o rascunho. O
formato da API e o conteúdo canônico mudam a cada spec e exigem identidades internas.

### D-003 — A gravação é a do reaproveitamento

O comando segue o molde de `reaproveitar_edital`: trava, chave de idempotência antes das precondições
mutáveis, rascunho vazio, limite de inscrições pela regra dele, `replace_draft` e evento de trilha.

### D-004 — Conferência por desfazimento

A conferência executa a importação e desfaz a transação. Mostra o que o GPS diria sem duplicar a
Revisão e sem entidade intermediária. Medido na prova: de 70 a 170 ms, sem resíduo.

### D-005 — Confirmação assinada, conteúdo reenviado

O conteúdo conferido viaja de volta com a confirmação, junto de uma assinatura do servidor sobre o
resumo do conteúdo, as decisões, o Edital, a revisão e a pessoa. Nada é guardado entre os dois
passos, e tudo é revalidado na confirmação.

### D-006 — Hora ausente é decisão humana, e não convenção

O PDF imprime a hora do Evento, e o período de inscrições abre e fecha por ela. Completar a hora por
convenção publicaria como norma uma hora que ninguém afirmou. A pessoa decide cada hora, com atalho
para vários Eventos, ou não importa o Evento. Representar Evento com precisão de data seria evolução
estrutural do cronograma, registrada como proposta à parte.

### D-007 — Ausente nunca vira negativa

Cadastro de reserva, caráter e forma da Etapa e data do fundamento que o edital não diz são decisões
da conferência. Percentual ausente deixa a Regra Normativa não importada. Obrigatoriedade incerta
deixa o documento não importado.

### D-008 — Não importar é explícito

O que o contrato não pode representar com fidelidade fica não importado e listado na conferência e
no painel. A importação não é parcial por erro: recusa estrutural, de tradução ou de domínio impede
a gravação inteira.

### D-009 — Proveniência e pendências na trilha

Ficam no `detalhe` do evento de importação, campo JSON *append-only* que a `051` criou para a
Revisão dizer de onde veio um valor. A origem é por identidade; a prova mostrou que as identidades
sobrevivem às gravações de etapa.

### D-010 — Marca de conferência por evento de trilha

Marcar uma pendência como conferida grava um evento de trilha próprio. Não há tabela de pendências
nem estado mutável.

### D-011 — Normalização só determinística

A tradução só retira a numeração digitada no começo dos parágrafos e deriva código de Perfil, tipo
de Evento e chave de documento ausentes (FR-8527). Caractere fora da grafia continua sendo recusado na publicação, pela decisão de
08/10 sobre a grafia.

### D-012 — Skill oficial versionada com o contrato

O pacote da *skill* sai da mesma pasta do esquema que o GPS usa. Um núcleo de instruções serve a
qualquer fornecedor; a embalagem de referência é gerada a partir dele, e não mantida à parte.
