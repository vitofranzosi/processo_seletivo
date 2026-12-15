# Feature Specification: Biblioteca institucional de Modelos de Edital

**Feature Branch**: `claude/188-biblioteca-de-modelos-de-edital`

**Created**: 2026-12-15

**Status**: Especificada a partir da
[auditoria de 15/12](../../doc/auditoria-biblioteca-de-modelos-de-edital-2026-12-15.md), da
[prova de conceito](../../doc/poc-biblioteca-de-modelos-de-edital-2026-12-15.md) do mesmo dia e do
encaminhamento do usuário, que escolheu a Alternativa D e autorizou o ciclo completo.

**Input**: Organizar e disseminar, para todas as Unidades da instituição, configurações de
processos seletivos escolhidas como exemplo, para servirem de ponto de partida de novos Editais.
Um modelo é uma referência curada a uma versão publicada de um Edital, com metadados próprios. A
aplicação usa o mecanismo de reaproveitamento que já existe.

> **Identificadores definidos.** Esta spec define **FR-9000 a FR-9049**, **SC-3120 a SC-3130** e
> **UX-1120 a UX-1129**. As decisões são `D-001` a `D-012`, desta feature. A faixa foi medida sobre
> a `main` e sobre o PR aberto da `187` (#604), cujos tetos são 8949 nos requisitos funcionais, 3108
> nos critérios de sucesso e 1106 nos de experiência.

## Por que esta feature existe

O reaproveitamento (`023`) já permite partir de um Edital anterior, mas só da própria Unidade. A
lista dele oferece todo Edital publicado ou encerrado, do mais recente ao mais antigo, sem dizer
qual é bom exemplo de quê, e a cópia lê a versão vigente: uma Retificação da origem muda o que a
próxima cópia entrega.

A auditoria mostrou que o mecanismo de uma biblioteca já existe inteiro: identidades novas,
referências remapeadas, operação descartada, gravação pela porta única do rascunho, trilha e
elevação de esquema. A prova de conceito confirmou que basta fixar a versão e permitir a origem de
outra Unidade.

**O que falta é curadoria e alcance.** A Constituição já delimita a figura: *"Modelos reutilizáveis
DEVEM ser apenas origem controlada. Alterá-los NÃO PODE modificar retroativamente instâncias
incorporadas por Edital; estas DEVEM preservar independência e versão"*
(`.specify/memory/constitution.md:283-284`).

A biblioteca também serve para capacitar elaboradores, demonstrar o que o GPS sabe fazer e
apoiar a adoção por novas Unidades (decisão do usuário de 15/12). Por isso a listagem descreve as
capacidades de cada configuração, e não só o título do Edital.

### Vocabulário

- **Modelo de Edital** (ou **modelo**): o registro curado que aponta uma versão-base e diz para
  que ela serve.
- **Versão-base**: a versão publicada do Edital-base que o modelo fixa.
- **Edital-base**: o Edital publicado de onde vem a versão-base, de qualquer Unidade.
- **Aplicar o modelo**: iniciar o rascunho de um Edital a partir da versão-base.
- **Derivado**: o Edital cujo rascunho foi iniciado por um modelo.
- **Características**: o que a configuração faz, derivado do conteúdo por regra fechada. Por
  exemplo: sorteio, ações afirmativas, barema, número de Etapas.
- **Itens a revisar**: os elementos da versão-base que são da oferta de origem e precisam ser
  conferidos no derivado. São vagas, datas, textos, contatos, anexos e fundamentos normativos.
- **Aplicabilidade**: se a versão-base ainda é aceita pelas regras vigentes, conferida por
  aplicação desfeita.
- **Curador**: quem tem a permissão de curadoria.

### Escopo desta entrega

A entrega compreende:

- o registro de modelos e a curadoria;
- a biblioteca, com a lista e o detalhe;
- o quarto ponto de partida na composição;
- a aplicação, com o evento de trilha próprio;
- a revisão contextual no banner de origem.

Portabilidade, deslocamento de cronograma, editor de conteúdo e papel institucional próprio ficam
fora (§Out of Scope).

## Clarifications

### Session 2026-12-15

*As seis questões da auditoria foram respondidas pelo usuário no encaminhamento de 15/12 (Q-BM-1 a
Q-BM-6). As decisões abaixo são técnicas ou de UX, resolvidas pela auditoria, pela prova e pelo
código, e nenhuma muda escopo, regra de negócio ou estrutura de domínio além do que o usuário
autorizou.*

- **Q: A curadoria vai num papel institucional próprio?**
  - A: Não nesta entrega. Conceder papel no escopo institucional exigiria estender o mecanismo de
    designação das `106` e `107`, que hoje só concede papel em Unidade, exceto o do comando de
    implantação.
  - A permissão é própria (`modelo:curar`) e vai no papel do Administrador institucional, pelo
    mesmo caminho das `110` e `170`. Esse papel continua sem nenhuma permissão sobre Processo,
    Edital ou resultado (D-003).
- **Q: Atualizar a versão-base pode apontar outro Edital?**
  - A: Não. Só uma versão posterior do mesmo Edital-base. Mudar de Edital é outro modelo, e o
    histórico de aplicações fica legível (D-009).
- **Q: A revisão contextual exige confirmação item a item?**
  - A: Não. A lista fica visível durante toda a elaboração, com o caminho para cada etapa.
  - O GPS não tem como saber se a pessoa revisou, e uma confirmação repetiria a homologação. Os
    impedimentos da publicação continuam onde estão (D-007).
- **Q: A aplicabilidade aparece também sem um Edital de destino?**
  - A: Não. Ela é a aplicação desfeita sobre um rascunho, e sem rascunho não há sobre o que
    aplicar.
  - No detalhe aberto a partir da composição ela aparece. Na biblioteca, o detalhe diz como usar
    (D-008).
- **Q: O que acontece com o modelo cujo Edital-base é cancelado depois?**
  - A: Ele deixa de ser oferecido para uso, com o motivo dito ao curador. O registro não muda, e os
    derivados não são alcançados (D-010).
- **Q: Quem vê a biblioteca?**
  - A: Quem pode elaborar Edital, em qualquer Unidade, e o curador.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — O Elaborador parte de um modelo da instituição (Priority: P1)

O Elaborador abre a composição de um Edital vazio. Em "Como começar este Edital", escolhe "Partir
de um modelo da instituição" e vê os modelos disponíveis. Abre um deles e lê:

- quando usar;
- o que vem;
- o que vai precisar revisar;
- o que não vem;
- a origem;
- se o modelo se aplica.

Ele confirma e cai na etapa Identificação com o rascunho composto e a lista do que revisar.

**Why this priority**: é o valor inteiro da feature.

**Independent Test**: com um modelo disponível de outra Unidade, um Edital vazio recebe a
configuração da versão-base, e a composição mostra o banner com o modelo e os itens a revisar.

**Acceptance Scenarios**:

1. **Given** um Edital em elaboração e vazio, um Elaborador e um modelo disponível cuja base é de
   outra Unidade, **When** ele aplica o modelo, **Then**:
   - o rascunho recebe todas as coleções elegíveis da versão-base;
   - a revisão do Edital avança uma vez;
   - a trilha registra uma aplicação de modelo com o modelo e a versão;
   - a pessoa vê a etapa Identificação com o banner do modelo.
2. **Given** o mesmo modelo, **When** o detalhe é aberto a partir da composição, **Then** ele diz
   se o modelo se aplica a este Edital, e nada foi gravado.
3. **Given** o Edital derivado, **When** a pessoa completa o que falta e o submete, **Then** ele é
   homologado e publicado pelo fluxo de sempre.

---

### User Story 2 — O curador disponibiliza um modelo (Priority: P1)

O curador abre a biblioteca, escolhe "Disponibilizar modelo" e procura um Edital publicado de
qualquer Unidade. Dá ao modelo nome, finalidade e categoria e disponibiliza. O modelo aparece para
os elaboradores de todas as Unidades, com as características que o conteúdo da versão-base tem.

**Why this priority**: sem curadoria a biblioteca é vazia.

**Independent Test**: um curador disponibiliza um modelo a partir de um Edital publicado de uma
Unidade, e um elaborador de outra Unidade o vê na biblioteca.

**Acceptance Scenarios**:

1. **Given** um Edital publicado no Cefor e um curador, **When** ele disponibiliza um modelo com
   nome, finalidade e categoria, **Then**:
   - o modelo aponta a versão vigente do Edital no instante do ato;
   - a trilha registra quem e quando;
   - a biblioteca o mostra a elaboradores de qualquer Unidade.
2. **Given** um Edital cancelado ou em elaboração, **When** o curador o procura, **Then** ele não
   aparece entre as bases possíveis.
3. **Given** um nome igual ao de outro modelo, ignorando maiúsculas, **When** o curador
   disponibiliza, **Then** a recusa diz que o nome já existe.

---

### User Story 3 — O modelo evolui sem alcançar os derivados (Priority: P1)

O curador corrige a finalidade e atualiza a versão-base para a versão retificada do mesmo Edital.
Mais tarde, descontinua o modelo. Nada disso muda um Edital já derivado, e a trilha de cada
derivado continua dizendo qual versão foi usada.

**Why this priority**: é a regra constitucional da feature.

**Independent Test**: depois de aplicar um modelo, alterar os metadados, atualizar a versão e
descontinuar não alteram o derivado; a aplicação seguinte usa a versão nova.

**Acceptance Scenarios**:

1. **Given** um derivado e uma Retificação publicada na base, **When** o curador atualiza a
   versão-base, **Then** o derivado não muda e a próxima aplicação entrega a versão nova.
2. **Given** um modelo descontinuado, **When** um elaborador abre a biblioteca, **Then** o modelo
   não é oferecido para uso, e o banner dos derivados continua nomeando o modelo.
3. **Given** uma Retificação da base **sem** atualização do modelo, **When** o modelo é aplicado,
   **Then** vem a versão fixada, e não a vigente.

---

### User Story 4 — A pessoa sabe o que revisar desde a aplicação (Priority: P1)

No banner de origem, o Elaborador vê, por categoria, o que é da oferta de origem: vagas de cada
Perfil, datas do cronograma, texto das seções redigidas, contatos, anexos e fundamentos
normativos. Cada item leva à etapa onde se corrige.

**Why this priority**: é o principal risco da feature, publicar contexto de outra oferta
(encaminhamento de 15/12, §3.1).

**Independent Test**: aplicado um modelo com Perfis, Eventos, seções, anexo, Regra Normativa e
regra de CPF coincidente, o banner nomeia cada um deles na categoria certa.

**Acceptance Scenarios**:

1. **Given** um derivado, **When** a pessoa abre qualquer etapa da composição, **Then** o banner
   mostra os itens a revisar com o caminho para a etapa de cada um.
2. **Given** um modelo de sorteio, **When** a pessoa lê o detalhe antes de aplicar, **Then** ele
   diz que a extração do sorteio não vem e que a publicação a pedirá.
3. **Given** um derivado publicado, **When** alguém abre o Edital, **Then** o banner não aparece
   mais.

---

### User Story 5 — A biblioteca ensina o que o GPS sabe fazer (Priority: P2)

Uma pessoa que não conhece o GPS abre a biblioteca, filtra por categoria, busca por "sorteio" e
entende, pelos cartões, que configurações existem e qual serve ao problema que ela tem.

**Why this priority**: é o valor de capacitação e demonstração pedido pelo usuário.

**Independent Test**: cada cartão mostra nome, finalidade, categoria, características derivadas e
a origem, e a busca encontra pela finalidade e pelas características.

**Acceptance Scenarios**:

1. **Given** três modelos de categorias diferentes, **When** a pessoa filtra por uma categoria,
   **Then** só os dela aparecem.
2. **Given** um modelo de sorteio com cotas, **When** a pessoa busca "sorteio", **Then** ele
   aparece, embora o curador não tenha escrito a palavra.
3. **Given** nenhum modelo disponível, **When** um elaborador abre a biblioteca, **Then** a página
   diz o que fazer em vez disso.

---

### User Story 6 — Usar o modelo não abre a Unidade de origem (Priority: P1)

Um elaborador de outra Unidade aplica um modelo cuja base é do Cefor. Ele não ganha acesso
nenhum ao Edital-base, ao Processo dele, à comissão, às inscrições ou à trilha do Cefor. O curador
não ganha acesso a Edital nenhum.

**Why this priority**: é a segregação institucional que o encaminhamento exige (§3.2).

**Independent Test**: os testes negativos de autorização respondem 404 a cada endereço de gestão
da base para o elaborador de outra Unidade e para o curador.

**Acceptance Scenarios**:

1. **Given** um elaborador do `campus-a` e uma base do Cefor, **When** ele abre a página de
   gestão do Edital-base pelo identificador, **Then** recebe 404, como antes da feature.
2. **Given** o curador, **When** ele tenta compor, submeter ou publicar qualquer Edital, **Then** é
   recusado.
3. **Given** alguém sem `edital:elaborar` nem curadoria, **When** abre a biblioteca, **Then**
   recebe a recusa da área.

### Edge Cases

- **Rascunho não vazio.** A aplicação pede a confirmação de substituição do `023`, com o que será
  descartado, e só substitui com ela.
- **Repetição.** O mesmo envio, com a mesma chave, devolve o mesmo Edital sem nova linha.
- **Versão-base inaplicável.** Uma regra vigente que recusa a versão-base recusa a aplicação
  inteira, com a mensagem do domínio. O detalhe a mostra como "não se aplica a este Edital", e o
  rascunho continua vazio.
- **Esquema antigo.** A versão-base anterior ao esquema atual é elevada na leitura, como no `023`.
- **Base cancelada depois do modelo.** O modelo deixa de ser oferecido. O curador vê o motivo.
- **Modelo descontinuado entre abrir o detalhe e aplicar.** A aplicação é recusada como modelo
  indisponível.
- **Base com anexo.** O derivado recebe artefato próprio, em rascunho, com os mesmos bytes.
- **Base sem extração de sorteio declarada.** Nada muda. A publicação do derivado pede a extração
  de qualquer forma.
- **Dois curadores editando o mesmo modelo.** A segunda gravação sobre a mesma revisão é recusada
  por revisão obsoleta.
- **Nome com espaços nas bordas ou vazio.** O nome é aparado, e vazio é recusado.
- **Elaborador sem Edital vazio.** O detalhe aberto da biblioteca diz como usar, sem botão de
  aplicar.

## Requirements *(mandatory)*

### Functional Requirements

#### O registro de modelos

- **FR-9000**: O sistema MUST manter um registro de Modelos de Edital da instituição, único por
  instalação, visível a todas as Unidades.
- **FR-9001**: Cada modelo MUST ter:
  - nome, único na instituição sem distinguir maiúsculas;
  - finalidade, em texto curto;
  - categoria, de uma lista fechada;
  - situação (disponível ou descontinuado);
  - a versão-base;
  - quem o disponibilizou e quando;
  - quem o alterou por último e quando.
- **FR-9002**: O modelo MUST NOT guardar cópia do conteúdo normativo da versão-base. O conteúdo é
  lido da versão publicada, que é imutável.
- **FR-9003**: A versão-base MUST ser uma versão publicada de um Edital `PUBLICADO` ou `ENCERRADO`,
  de qualquer Unidade.
- **FR-9004**: O modelo MUST NOT ser excluído. Descontinuar é a forma de deixar de oferecê-lo.
- **FR-9005**: A categoria MUST ser uma de: Estudantes, Bolsistas, Tutores, Profissionais e
  servidores, Outras seleções.

#### A curadoria

- **FR-9006**: Disponibilizar um modelo MUST:
  - receber o Edital-base, o nome, a finalidade e a categoria;
  - fixar a versão vigente do Edital-base no instante do ato.
- **FR-9007**: O curador MUST poder alterar nome, finalidade e categoria de um modelo.
- **FR-9008**: O curador MUST poder atualizar a versão-base para a versão vigente do **mesmo**
  Edital-base. A atualização MUST ser recusada quando a versão vigente já é a fixada.
- **FR-9009**: O curador MUST poder descontinuar e reativar um modelo.
- **FR-9010**: Cada ato de curadoria MUST registrar na trilha:
  - o ator e o instante;
  - o modelo;
  - o valor antes e depois de cada campo alterado;
  - na disponibilização e na atualização, a versão-base.
- **FR-9011**: A edição concorrente MUST ser recusada por revisão obsoleta.
- **FR-9012**: A busca de Edital-base MUST:
  - listar só Editais `PUBLICADO` ou `ENCERRADO`, de todas as Unidades;
  - procurar por número, ano, título e código do Processo;
  - mostrar a Unidade de cada um.
- **FR-9013**: A curadoria MUST exigir a permissão `modelo:curar`. Ela MUST NOT conceder leitura de
  rascunho, Processo, inscrição, resultado, comissão ou trilha de Unidade nenhuma.

#### A biblioteca

- **FR-9014**: A biblioteca MUST listar os modelos disponíveis com:
  - nome;
  - finalidade;
  - categoria;
  - características;
  - o resumo do que vem;
  - a origem, como Edital-base, Unidade e data da versão-base.
- **FR-9015**: As características MUST ser derivadas do conteúdo da versão-base por regra fechada,
  sem preenchimento do curador. São elas:
  - sorteio;
  - classificação por pontuação;
  - ações afirmativas (Modalidade reservada com regra normativa);
  - barema;
  - número de Etapas;
  - cadastro de reserva;
  - recurso previsto;
  - documentos na convocação;
  - Requerimento de Matrícula.
- **FR-9016**: A biblioteca MUST filtrar por categoria e buscar, sem distinguir maiúsculas e
  acentos, em nome, finalidade e características.
- **FR-9017**: A biblioteca MUST ordenar os modelos por nome.
- **FR-9018**: Modelos descontinuados, ou cuja base deixou de ser elegível, MUST NOT ser oferecidos
  ao elaborador. O curador MUST vê-los em seção própria, com o motivo.
- **FR-9019**: O detalhe do modelo MUST dizer:
  - quando usar (a finalidade);
  - o que vem, por coleção;
  - a síntese das Etapas e da forma de classificação;
  - os itens a revisar, por categoria;
  - o que não vem: identificação do Edital, comissão, agenda, autoridade, inscrições e resultados,
    status do Cronograma e extração do sorteio;
  - a origem.
- **FR-9020**: O detalhe MUST oferecer a consulta pública da versão-base, para ver o conteúdo
  inteiro. Ele MUST NOT ter uma segunda renderização do Edital.
- **FR-9021**: Aberto a partir da composição de um Edital vazio, o detalhe MUST mostrar a
  aplicabilidade a esse Edital. Aberto da biblioteca, MUST dizer como usar o modelo, sem ação de
  aplicar.

#### A aplicação

- **FR-9022**: A composição MUST oferecer "Partir de um modelo da instituição" entre os pontos de
  partida da etapa Identificação, nas mesmas condições dos outros: Edital em elaboração, rascunho
  vazio e permissão de elaborar.
- **FR-9023**: Aplicar um modelo MUST gravar no rascunho do destino a configuração da
  **versão-base**, e não a vigente do Edital-base. A gravação MUST seguir as mesmas regras do
  reaproveitamento:
  - identidades novas;
  - referências remapeadas;
  - status do Evento reinicializado;
  - extração do sorteio, campos sem tela e identificação do Edital descartados;
  - teto e Requerimento copiados;
  - anexos como artefato próprio.
- **FR-9024**: A aplicação MUST ser uma transação única, idempotente pela chave, com a reserva da
  chave antes das precondições mutáveis.
- **FR-9025**: Sobre rascunho não vazio, a aplicação MUST exigir a confirmação de substituição,
  com o que será descartado.
- **FR-9026**: A aplicação MUST exigir `edital:elaborar` no escopo do Edital de destino, e MUST
  NOT exigir nem conceder nada no escopo do Edital-base.
- **FR-9027**: A aplicação MUST ser recusada para modelo descontinuado ou de base não elegível,
  com a mesma resposta de modelo inexistente.
- **FR-9028**: A aplicação MUST registrar na trilha um evento próprio de aplicação de modelo com:
  - o modelo e o nome dele no instante;
  - a versão-base;
  - o Edital-base;
  - os itens a revisar.
- **FR-9029**: A aplicabilidade MUST ser conferida executando a aplicação inteira e desfazendo-a,
  sem deixar linha, evento, reserva de chave nem avanço de revisão.
- **FR-9030**: Uma recusa da aplicação MUST trazer a mensagem do domínio e deixar o rascunho como
  estava.
- **FR-9031**: O reaproveitamento (`023`) e a importação (`183`) MUST continuar com o mesmo
  comportamento observável.

#### A revisão contextual e a origem

- **FR-9032**: Os itens a revisar MUST ser derivados da versão-base por regra fechada:
  - **vagas**: cada Perfil com vagas imediatas ou com linha do quadro;
  - **datas**: cada Evento do Cronograma;
  - **textos**: cada seção redigida;
  - **contatos**: a regra de CPF coincidente com e-mail institucional;
  - **anexos**: cada anexo;
  - **fundamentos**: cada Regra Normativa de Modalidade.
- **FR-9033**: A composição de um derivado MUST mostrar, em toda etapa e enquanto o Edital estiver
  em elaboração:
  - o banner com o nome do modelo, o Edital-base, a Unidade de origem e a data da versão-base;
  - os itens a revisar, cada categoria com o caminho para a etapa em que se corrige.
- **FR-9034**: O banner do derivado MUST NOT apontar páginas de gestão do Edital-base.
- **FR-9035**: Os itens a revisar MUST ser lidos do evento de aplicação. Alterar o modelo depois
  MUST NOT mudá-los.
- **FR-9036**: O detalhe e o banner MUST dizer que a extração do sorteio não vem, quando a
  versão-base declara sorteio.
- **FR-9037**: A revisão contextual MUST NOT acrescentar regra de validação à publicação. As
  advertências e impedimentos existentes (`028`) continuam sendo os únicos da publicação.

#### Autorização e segregação

- **FR-9038**: A biblioteca e o detalhe MUST ser acessíveis a quem tem `edital:elaborar` ou
  `modelo:curar`, em qualquer escopo. A quem não tem, a área MUST responder com a recusa de
  sempre.
- **FR-9039**: Modelo inexistente, descontinuado (para quem não cura) e de base não elegível MUST
  responder igual: 404.
- **FR-9040**: Os endereços de gestão do Edital-base MUST continuar respondendo 404 a quem não é
  do escopo dele, inclusive depois de aplicar o modelo.
- **FR-9041**: A biblioteca MUST expor do Edital-base só o que a consulta pública expõe: número,
  ano, título, Unidade, data da versão e o conteúdo publicado.
- **FR-9042**: O curador MUST NOT ganhar, pela curadoria, nenhuma permissão de composição,
  submissão, homologação ou publicação.
- **FR-9043**: Toda escrita no Edital de destino MUST passar pela porta única do rascunho.

#### Navegação e capacidades

- **FR-9044**: A navegação da gestão MUST oferecer "Modelos de Edital" a quem tem acesso à
  biblioteca.
- **FR-9045**: O papel Administrador institucional MUST passar a incluir `modelo:curar`. A
  ampliação MUST ser registrada nas notas de implantação, como nas `110` e `170`.
- **FR-9046**: A disponibilização de um modelo MUST NOT ser apresentada como aprovação do Edital
  derivado. A tela MUST dizer que o derivado passa por submissão, homologação e publicação como
  qualquer outro.
- **FR-9047**: A aplicação MUST ser registrada como gravação do rascunho com área própria
  ("Modelo de Edital"), que não é nome de etapa.
- **FR-9048**: A trilha do Edital derivado MUST permitir responder qual modelo, qual versão e
  quando, sem depender do estado atual do modelo.
- **FR-9049**: O sistema MUST permitir que a trilha liste as aplicações de cada modelo, para a
  curadoria saber onde foi usado.

### Requisitos de experiência

- **UX-1120**: A biblioteca é uma grade de cartões que colapsa em uma coluna no estreito. Cada
  cartão tem:
  - nome como título;
  - categoria e até quatro características como etiquetas;
  - a finalidade;
  - a contagem do que vem;
  - a origem em linha discreta;
  - o nome como o único link para o detalhe (revisão de UX de 15/12: título e botão levavam ao mesmo
    lugar).
- **UX-1121**: A listagem não usa termos técnicos: nada de *hash*, *schema*, *snapshot*, versão
  canônica nem identificador. A versão-base se diz "versão de DD/MM/AAAA".
- **UX-1122**: O detalhe se organiza nesta ordem: "Quando usar", como parágrafo de abertura logo
  abaixo do título; "O que vem" e "O que você revisa", lado a lado; "O que não vem". A origem vai no
  rodapé. A ação principal fica no topo, quando há Edital de destino.
- **UX-1123**: A síntese das Etapas é uma lista ordenada:
  - nome e forma de cada Etapa, em palavras de quem compõe ("com nota", "apto ou inapto");
  - o barema, quando houver, com o número de critérios.

  A forma da classificação, por sorteio ou por pontuação, vem depois da lista, numa frase própria:
  ela não é uma Etapa.
- **UX-1124**: A aplicabilidade aparece como estado. "Pode ser usado neste Edital" quando a
  aplicação desfeita passa. "Não pode ser usado neste Edital", com a mensagem do domínio, quando
  não passa.
- **UX-1125**: O estado vazio da biblioteca diz que a instituição ainda não disponibilizou modelos
  e oferece os outros pontos de partida.
- **UX-1126**: O banner do derivado agrupa os itens a revisar por categoria. Cada categoria diz
  quantos são e leva à etapa.
- **UX-1127**: A curadoria fica na própria biblioteca, visível só ao curador:
  - "Disponibilizar modelo";
  - em cada modelo, "Editar", "Atualizar versão", "Descontinuar" e "Reativar";
  - os descontinuados e os indisponíveis em seção própria.
- **UX-1128**: Todas as telas seguem o design system da gestão, sem estilo ou script inline (CSP),
  e são legíveis a 375 px sem rolagem horizontal.
- **UX-1129**: Confirmações e recusas usam o padrão da gestão: mensagem de sucesso no topo depois
  do redirecionamento, recusa junto do formulário.

### Key Entities

- **Modelo de Edital**: nome, finalidade, categoria, situação, versão-base, autoria e revisão.
  Mutável e nunca excluído. Aponta uma versão publicada, que é imutável.
- **Versão publicada (existente)**: o conteúdo consolidado de um Edital num instante, *append-only*.
  É a fonte única do conteúdo do modelo.
- **Evento de aplicação (trilha, existente)**: registra no Edital derivado o modelo, a versão e os
  itens a revisar.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-3120**: Em 100% dos testes de aplicação, inclusive entre Unidades, o derivado recebe todas as
  coleções elegíveis da versão-base, nas mesmas contagens.
- **SC-3121**: Nenhuma identidade da versão-base aparece no conteúdo do derivado.
- **SC-3122**: Retificar a base, alterar metadados, atualizar a versão e descontinuar o modelo
  produzem zero alteração em derivados existentes.
- **SC-3123**: Zero dado operacional da base no derivado: inscrições, alocações, resultados,
  sorteios e recursos.
- **SC-3124**: A conferência de aplicabilidade deixa zero linha, zero evento e zero avanço de
  revisão.
- **SC-3125**: Em 100% dos testes negativos, quem não é do escopo da base recebe 404 nos endereços
  de gestão dela. Isso vale para o elaborador de outra Unidade, com e sem aplicação, e para o
  curador. O curador é recusado em toda escrita de Edital.
- **SC-3126**: Os itens a revisar nomeiam 100% dos elementos das seis categorias da versão-base.
- **SC-3127**: As características de cada modelo testado coincidem com o conteúdo da versão-base em
  100% dos casos.
- **SC-3128**: A suíte existente do reaproveitamento e da importação passa sem alteração de
  asserção.
- **SC-3129**: As telas da biblioteca não têm rolagem horizontal a 375 px e não registram violação
  de política de conteúdo no navegador.
- **SC-3130**: *(validação humana, pendente)* Numa sessão com a equipe, um elaborador que não
  conhece o modelo escolhe e aplica o adequado a um problema descrito em até cinco minutos.

## Assumptions

- O conteúdo publicado e os anexos congelados já são públicos pela API pública. Por isso a
  biblioteca não expõe nada novo da Unidade de origem (prova de conceito, §Segurança).
- A instituição tem um Administrador institucional designado. Sem ele, a biblioteca fica vazia, e
  o estado vazio diz isso.
- O volume é pequeno, de dezenas de modelos. Paginação não é necessária.
- A elevação de esquema (`elevar`) continua sendo a forma de ler versões antigas.

## Out of Scope

- Papel institucional próprio de curador e a designação de papel no escopo institucional (D-003).
- Conteúdo próprio do modelo, editor de modelo, edição de texto da versão-base.
- Exportação, portabilidade entre instituições, modelos distribuídos com o GPS.
- Deslocamento do cronograma por data de referência, e Evento sem hora ou sem data. Cada um vai
  numa spec própria, que valerá também para o reaproveitamento.
- Marca de conferência dos itens a revisar.
- Aprovação, avaliação, ranking ou recomendação oficial de modelo.
- Herança, sincronização ou notificação de derivados.
- Aplicar modelo a Edital publicado, ou gerar Retificação a partir de modelo.

## Requisitos vigentes afetados

- O reaproveitamento (`023`): o núcleo da cópia passa a ser compartilhado, e o comportamento
  observável não muda (FR-9031).
- Os pontos de partida da etapa Identificação (UX-1050) passam de três a quatro.
- O papel Administrador institucional ganha `modelo:curar` (FR-9045). Ele continua sem permissão
  sobre Processo, Edital ou resultado.
- A trilha ganha os eventos da curadoria e o da aplicação. Nenhuma regra de trilha muda.

## Decisões incorporadas

### D-001 — Referência a uma versão publicada, e não conteúdo próprio

O modelo aponta uma versão consolidada, imutável e com resumo, e não guarda cópia. Duplicar
conteúdo normativo criaria segunda fonte (Princípio II) e um conteúdo que envelhece com o esquema.
Escolhida pelo usuário em 15/12 (Alternativa D).

### D-002 — Escopo institucional

Um registro por instalação, visível a todas as Unidades. É o único ganho sobre o reaproveitamento,
que é por Unidade. Escolhido pelo usuário em 15/12 (Q-BM-1).

### D-003 — Permissão própria, no papel do Administrador institucional

`modelo:curar` é uma permissão distinta, para poder migrar a um papel próprio sem tocar o código
que a exige.

Ela vai no Administrador institucional pelo caminho das `110` e `170`: um papel novo no escopo
institucional pediria um segundo mecanismo de designação, e hoje só o comando de implantação
concede papel naquele escopo.

O Administrador institucional continua sem nenhuma permissão de Processo, Edital ou resultado. A
segregação que o usuário pediu preservar se mantém. O papel próprio fica para quando houver
designação institucional (§Out of Scope).

**Confirmada pelo usuário em 15/12/2026**, depois da implementação: a curadoria fica no
Administrador institucional.

### D-004 — A aplicação é o reaproveitamento com a versão fixada

O núcleo da cópia — a partir da versão lida — é compartilhado entre o reaproveitamento e o modelo.
Nenhum motor novo, nenhuma segunda porta para as invariantes do rascunho. A prova de conceito
mostrou que as únicas diferenças são a versão e a elegibilidade.

### D-005 — Evento de trilha próprio

A aplicação registra um evento com operação própria, com modelo, versão, Edital-base e itens a
revisar no detalhe, e não `REAPROVEITAR_EDITAL`. A prova mostrou que, sem ele, a trilha não
distingue as duas origens e o banner nomearia um Edital de outra Unidade.

### D-006 — Características derivadas, nunca escritas

As características saem do conteúdo por regra fechada. O curador escreve só nome, finalidade e
categoria. Uma etiqueta escrita poderia mentir sobre o que o modelo faz.

### D-007 — Revisão contextual por lista determinística, sem confirmação

Os itens a revisar são calculados uma vez, na aplicação, e gravados no evento. O banner os mostra
enquanto o Edital está em elaboração.

Não há marca de conferência: o GPS não verifica a revisão, e a homologação já é o portão humano.
As datas continuam cobradas pela `028` na publicação, e a lista não duplica a regra, só a antecipa
como orientação.

### D-008 — Aplicabilidade só com Edital de destino

A aplicabilidade é a aplicação desfeita, a técnica da `183`. Sem rascunho de destino, não há sobre
o que aplicar, e simular um destino criaria Processo e Edital fictícios.

### D-009 — Atualizar a versão só dentro do mesmo Edital-base

Trocar de Edital-base mudaria o que o modelo é. O histórico de aplicações com versões de Editais
diferentes sob o mesmo nome ficaria enganoso. Para outro Edital, outro modelo.

### D-010 — Elegibilidade lida a cada uso

A base precisa estar `PUBLICADO` ou `ENCERRADO` no momento do uso, e não só no da
disponibilização. Um Edital cancelado depois é ato desfeito, pelo mesmo critério da decisão 008 da
`023`. O registro do modelo não muda; ele só deixa de ser oferecido.

### D-011 — Categoria em lista fechada

As cinco categorias cobrem os públicos que o usuário nomeou. Lista aberta viraria grafias
duplicadas num filtro. Acrescentar categoria é mudança de código, rara e revisada.

### D-012 — Usar só a partir da composição

A aplicação acontece no Edital vazio, onde os outros pontos de partida estão. A biblioteca é
descoberta, e o detalhe aberto dela diz como usar. Criar Processo continua sendo do Gestor, e
compor do Elaborador.
