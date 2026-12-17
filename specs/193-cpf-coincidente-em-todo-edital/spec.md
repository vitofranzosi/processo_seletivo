# Feature Specification: CPF coincidente em todo Edital, sem configuração

**Feature Branch**: `feat/193-cpf-coincidente-em-todo-edital`

**Created**: 2026-12-16

**Status**: Especificada a partir da conversa do usuário com a área de negócio e das decisões de
16/12/2026; pronta para planejamento.

**Input**: A área de negócio achou o tratamento de CPF coincidente burocrático demais para uma
exceção. Todo Edital passa a ter o fluxo, sem configuração por Edital, e a configuração atual sai. O
candidato só envia documento de identificação durante o período de inscrições, e só se ainda não o
enviou na própria inscrição. Depois do período, não se envia mais documento, mas o caso continua
aberto para a comissão ou o Gestor analisar, e as travas continuam: as etapas seguintes só avançam
sem caso em aberto. Encerrado o período e resolvidos ou dissolvidos todos os casos, as etapas seguem.
Sai toda a criação de Eventos do Cronograma ligada ao fluxo. As documentações do sistema sobre o
tema devem ser atualizadas.

> **Faixa de identificadores.** Esta spec abre em **FR-9500**, **SC-3300** e **UX-1300**. O teto foi
> medido em 16/12/2026 na `main` (`6d9fcb3b`): o requisito nove mil quatrocentos e oitenta e um, a
> diretriz mil duzentos e onze e os critérios da faixa três mil e duzentos, todos da `192`. A faixa
> começa numa centena redonda acima do teto. As decisões começam em `D-001`.

## Por que esta feature existe

A `182` fez da coincidência de CPF uma pendência institucional, e isso continua certo: igualdade de
CPF não pode dar vantagem duplicada em sorteio, avaliação, classificação ou convocação. O que a
operação achou caro foi o caminho até lá. Para o Edital entrar no fluxo, alguém precisava declarar a
regra na composição: marcar a opção, criar no Cronograma um Evento para o prazo de evidência e outro
para o prazo de revisão, informar um e-mail institucional, escrever as orientações ao candidato e
fixar a guarda dos arquivos. Edital sem a declaração ficava **fora** do fluxo — sem caso, sem trava —,
justamente o contrário do que a proteção pede. E a declaração tinha armadilha própria: o Edital
101/2026 da homologação publicou os dois prazos em Eventos sem término, a decisão do caso nunca ficou
definitiva e as Etapas travaram (`e392beb0`).

Tudo isso existe para tratar uma exceção. A `193` mantém o que protege — o caso, a fila, a decisão
motivada, os efeitos e as travas — e tira o que se configura: o fluxo vale para todo Edital, o prazo
de envio é o próprio período de inscrições, e a decisão vale quando a comissão a confirma.

### O que não muda

- O envio da inscrição continua sempre aceito; a coincidência nunca recusa nem atrasa o protocolo
  (FR-064 da `010`, FR-8412).
- O caso nasce do segundo envio com o mesmo CPF normalizado por identidades diferentes, um por CPF e
  Edital, inclusive entre Perfis (FR-8410 a FR-8414).
- A comissão — ou o Gestor, sem presidência ativa — instrui, consulta a Receita manualmente e decide
  em três eixos, com prévia dos efeitos (FR-8430 a FR-8449).
- Os efeitos são os mesmos: a última inscrição por Perfil, o teto do Edital entre Perfis e "sem
  efeito por incompatibilidade de identificação" (FR-8440 a FR-8448).
- A porta única de participação e as travas de todos os consumidores (FR-8450 a FR-8457).
- O caso dissolvido por cancelamento da `190` não pende (FR-9226), e a área do candidato da `191`
  continua dizendo o motivo da pendência (FR-9300).
- Nada se apaga: decisões, evidências, manifestações e publicações anteriores permanecem.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — A equipe publica o Edital sem configurar nada sobre CPF (Priority: P1)

Quem compõe o Edital não encontra mais a seção "CPF coincidente" na composição da Inscrição, nem
precisa criar Eventos de prazo de evidência ou de revisão no Cronograma. A publicação não cobra nada
sobre o tema. Ainda assim, o Edital publicado entra no fluxo: duas inscrições enviadas com o mesmo
CPF por identidades diferentes abrem o caso, como hoje.

**Why this priority**: é o pedido da área de negócio, e a ausência de configuração é o que faz a
proteção valer para todo Edital, inclusive o que antes ficava de fora por esquecimento.

**Independent Test**: compor e publicar um Edital sem tocar em nada de CPF; enviar duas inscrições
com o mesmo CPF por e-mails diferentes; o caso abre e aparece na fila do Edital.

**Acceptance Scenarios**:

1. **Given** um Edital em elaboração, **When** a equipe abre a composição da Inscrição, **Then** não
   há seção, campo ou opção sobre CPF coincidente.
2. **Given** um Edital publicado sem nenhuma configuração de CPF, **When** a segunda identidade envia
   inscrição com o mesmo CPF, **Then** o caso abre, as identidades sem documento recebem a pendência
   e a presidência — ou o Gestor — recebe o aviso operacional.
3. **Given** um Edital em elaboração, **When** a equipe o valida ou publica, **Then** nenhum achado
   cobra Evento, e-mail, orientação ou guarda relativos a CPF coincidente.
4. **Given** um modelo de Edital, uma importação de configuração ou um Edital reaproveitado que
   ainda traga a regra antiga, **When** a equipe o usa, **Then** a operação não é recusada por isso
   e a regra antiga não é aplicada.

---

### User Story 2 — O candidato envia o documento até o fim das inscrições (Priority: P1)

O candidato cuja inscrição entrou num caso e que ainda não entregou documento de identificação na
própria inscrição vê, na área dele, a pendência com o prazo: o fim do período de inscrições. Até lá,
envia o documento. Encerrado o período, a área diz que o prazo terminou e que a comissão analisará o
caso com o que tiver; não há mais botão de envio.

**Why this priority**: o prazo do envio passa a ser um só, conhecido de todos e já publicado, em
vez de um Evento criado à parte.

**Independent Test**: com o período aberto, abrir caso e enviar o documento pela área do candidato;
encerrar o período e conferir que outra identidade do mesmo caso não consegue mais enviar e vê o
aviso de prazo encerrado.

**Acceptance Scenarios**:

1. **Given** inscrição num caso, sem documento de identificação entregue na inscrição, e período de
   inscrições aberto, **When** o candidato abre "Minhas inscrições", **Then** vê a pendência com o
   prazo igual ao fim do período e consegue enviar o documento.
2. **Given** inscrição num caso cujo documento de identificação já foi entregue na própria
   inscrição, **When** o caso abre, **Then** nenhuma pendência de envio é criada para ela e o
   documento instrui o caso.
3. **Given** período de inscrições encerrado, **When** o candidato tenta enviar o documento — pela
   tela ou por requisição direta —, **Then** o envio é recusado e a tela diz que o prazo terminou e
   que a comissão seguirá a análise.
4. **Given** período prorrogado ou antecipado por Retificação, **When** o candidato abre a
   pendência, **Then** o prazo mostrado e aplicado é o fim do período vigente.

---

### User Story 3 — A comissão decide, e a decisão vale na hora (Priority: P1)

A comissão — ou o Gestor, sem presidência — instrui e decide o caso como hoje, durante ou depois do
período. Confirmada a decisão, o caso deixa de pender imediatamente, sem esperar prazo de revisão.
Encerrado o período de inscrições e sem caso pendente no recorte, as etapas seguintes avançam. Se o
candidato pedir revisão, a comissão registra o pedido; o caso volta a pender, e as etapas seguintes
travam de novo, até a nova decisão.

**Why this priority**: é a mudança que destrava as Etapas sem depender de Evento de revisão — a
causa do travamento do Edital 101/2026.

**Independent Test**: decidir um caso depois do fim das inscrições e conferir que a distribuição ou
o sorteio do recorte passam a ser aceitos na hora; registrar um pedido de revisão e conferir que
voltam a ser recusados até a decisão sucessora.

**Acceptance Scenarios**:

1. **Given** caso decidido e período de inscrições encerrado, **When** alguém confirma ato que
   consome o recorte, **Then** a trava de CPF coincidente não recusa o ato.
2. **Given** caso decidido com o período ainda aberto, **When** chega nova inscrição com o mesmo CPF,
   **Then** o caso volta a pender, como hoje (FR-8454).
3. **Given** caso decidido, **When** a comissão registra pedido de revisão do candidato, **Then** o
   caso volta a pender e as etapas do recorte são recusadas até a decisão sucessora.
4. **Given** período de inscrições aberto e nenhum caso pendente, **When** alguém tenta confirmar ato
   que congela o universo das inscrições, **Then** o ato é recusado porque o período não terminou.
5. **Given** caso sem nenhum documento entregue e período encerrado, **When** a comissão decide com a
   consulta oficial e as evidências disponíveis, **Then** a decisão é válida e motivada, e a falta do
   documento não aparece como fundamento de identidade ou fraude.

---

### User Story 4 — Editais já publicados entram no mesmo fluxo (Priority: P2)

Os Editais da homologação publicados antes desta mudança — com a regra antiga ou sem regra nenhuma
— passam a seguir o fluxo novo. O caso decidido num Edital com a regra antiga deixa de esperar o fim
do Evento de revisão. Os documentos já publicados não mudam.

**Why this priority**: um comportamento só é mais simples de operar e de manter, e o sistema ainda
não está em produção.

**Independent Test**: no Edital 101/2026 da homologação, o caso já decidido deixa de travar as
Etapas; num Edital publicado sem regra, duas inscrições novas com o mesmo CPF abrem caso.

**Acceptance Scenarios**:

1. **Given** Edital publicado com a regra antiga e caso já decidido, **When** a trava é aferida,
   **Then** o caso não pende, ainda que o Evento de revisão não tenha terminado ou não tenha término.
2. **Given** Edital publicado sem regra e com inscrições já enviadas com o mesmo CPF por
   identidades diferentes, **When** a mudança entra em vigor, **Then** essas coincidências passam a
   ser casos, e o recorte delas pende até a decisão.
3. **Given** Edital publicado com a regra antiga, **When** se abre o PDF ou a versão publicada,
   **Then** o documento continua como foi publicado, inclusive a seção da regra antiga.

---

### Edge Cases

- **Coincidência no último instante.** O caso que abre perto do fim do período dá pouco tempo ao
  candidato. Não há prorrogação automática: a comissão decide com o que tiver.
- **Período sem término.** Enquanto o Evento das inscrições não tiver término, o envio de documento
  continua aberto e as etapas que esperam o fim do período não avançam — é o que o Evento diz.
- **Período cancelado.** O período declarado cancelado está encerrado (RC-119): o envio de documento
  fecha junto.
- **Complementação depois do período.** O pedido de complementação existe para o candidato enviar
  outro arquivo; depois do período ele não pode enviar, e a ação não é oferecida.
- **Pedido de revisão a qualquer tempo.** Sem prazo de revisão, o pedido pode chegar depois de ato
  já publicado. Registrado, ele trava o próximo ato do recorte; o ato já publicado só muda por ato
  sucessor ou correção da cadeia (FR-8457).
- **Manifestações antigas.** No Edital com a regra antiga, pedido de revisão registrado antes da
  decisão vigente não reabre nada; só reabre o registrado depois dela.
- **Caso dissolvido.** Cancelamento que deixe uma só identidade dissolve o caso, como na `190`, antes
  ou depois de decisão.
- **Edital sem período designado.** Não recebe inscrição pelo sistema, não tem caso e não tem trava
  de CPF.

## Requirements *(mandatory)*

### Functional Requirements

#### Todo Edital, sem configuração

- **FR-9500**: Todo Edital DEVE seguir o tratamento de CPF coincidente, sem declaração, opção ou
  campo por Edital. Substitui a FR-8400 e a FR-8401 da `182`.
- **FR-9501**: A composição do Edital NÃO DEVE oferecer a seção "CPF coincidente" nem campo de
  Evento de evidência, Evento de revisão, e-mail institucional, orientações ao candidato ou guarda
  dos arquivos.
- **FR-9502**: A validação e a publicação do Edital NÃO DEVEM produzir achado sobre a regra de CPF
  coincidente; a validação da regra, inclusive a do término dos dois Eventos (`e392beb0`), sai.
- **FR-9503**: A versão publicada a partir desta entrega NÃO DEVE conter a regra de CPF coincidente.
  O PDF do Edital, a tela de revisão, a de Retificação e a comparação entre versões NÃO DEVEM mostrá-la
  nem tratá-la como alteração.
- **FR-9504**: Versão já publicada que contenha a regra antiga DEVE continuar reproduzível como foi
  publicada; o conteúdo da regra antiga NÃO DEVE governar caso, prazo, aviso ou trava.
- **FR-9505**: Modelo de Edital, importação de configuração e reaproveitamento de Edital NÃO DEVEM
  levar a regra adiante. Arquivo ou modelo que ainda a contenha NÃO DEVE ser recusado por isso; a
  regra é ignorada, e o relatório da importação diz que ela foi desconsiderada.
- **FR-9506**: A finalidade de identificação dos documentos exigidos (FR-8421) PERMANECE como está: é
  ela que diz se o documento já entregue na inscrição instrui o caso.

#### Detecção em todo Edital

- **FR-9510**: A detecção da FR-8410 DEVE alcançar todo Edital publicado que receba inscrição pelo
  sistema, inclusive os publicados antes desta entrega, com ou sem a regra antiga.
- **FR-9511**: Coincidências já existentes entre inscrições enviadas antes desta entrega, em Edital
  sem a regra antiga, DEVEM tornar-se casos pela mesma regra de detecção, sem alterar inscrição,
  protocolo ou instante de envio, e sem disparar aviso retroativo ao candidato por inscrição cujo
  período de inscrições já terminou.

#### Envio do documento durante o período

- **FR-9520**: O prazo para o candidato enviar documento de identificação DEVE ser o fim do período
  de inscrições da versão vigente do Edital. Substitui o Evento de evidência da FR-8405 e da FR-8422.
- **FR-9521**: A pendência de envio DEVE nascer só para a identidade do caso que não tenha entregue,
  na própria inscrição, documento com finalidade de identificação (FR-8420, FR-8421).
- **FR-9522**: Encerrado o período — por término ou cancelamento —, o envio de documento DEVE ser
  recusado no servidor, qualquer que seja o caminho da requisição; a tela NÃO DEVE oferecer o envio.
- **FR-9523**: Depois do período, a área do candidato DEVE dizer que o prazo de envio terminou e que
  a comissão seguirá a análise; a pendência NÃO DEVE aparecer como ação a fazer.
- **FR-9524**: O pedido de complementação da comissão DEVE ser aceito só com o período aberto, e o
  prazo dele é o mesmo fim do período.
- **FR-9525**: A prorrogação ou a antecipação do período por Retificação DEVE mover junto o prazo de
  envio, sem novo ato sobre o caso.

#### Decisão vigente e revisão

- **FR-9530**: A decisão confirmada que cubra o universo atual do caso DEVE valer na confirmação,
  sem esperar prazo de revisão. Substitui o prazo de revisão da FR-8405 e a definitividade da FR-8416.
- **FR-9531**: O registro, pela comissão, de pedido de revisão recebido depois da decisão vigente DEVE
  devolver o caso à pendência até a decisão sucessora (FR-8466), qualquer que seja a data do pedido.
  Substitui a distinção entre pedido tempestivo e tardio da FR-8465.
- **FR-9532**: A manifestação do candidato que não seja pedido de revisão DEVE continuar registrável
  e NÃO DEVE devolver o caso decidido à pendência.
- **FR-9533**: A fila da comissão DEVE mostrar o caso decidido como resolvido, e não "em espera" de
  prazo de revisão; o caso com pedido de revisão registrado volta a "Para fazer agora" (FR-8430).

#### Liberação das etapas

- **FR-9540**: O recorte DEVE ficar estável para os consumidores da FR-8451 somente quando o período
  de inscrições estiver encerrado **e** todo caso do recorte estiver decidido pela decisão vigente ou
  dissolvido (FR-9226).
- **FR-9541**: A recusa DEVE dizer qual das duas condições falta — período aberto ou quantidade de
  casos pendentes — e levar à fila quando a causa forem casos, sem CPF em texto ou endereço (FR-8450).
- **FR-9542**: A publicação da relação de recebidas, o preliminar e a homologação DEVEM aplicar a
  mesma condição da FR-9540.

#### Canal e comunicação

- **FR-9550**: O tratamento NÃO DEVE ter e-mail institucional próprio. O aviso operacional de
  abertura DEVE ir à presidência ativa ou, sem ela, aos Gestores vigentes do escopo, sem cópia a
  caixa institucional. Substitui a parte da FR-8460a sobre a caixa institucional.
- **FR-9551**: Aviso e tela do candidato DEVEM orientar o contato pelo atendimento informado no
  Edital, sem nomear e-mail próprio do tratamento; o aviso de decisão NÃO DEVE citar prazo de
  revisão. Ajusta a FR-8462 e a FR-8463.
- **FR-9552**: As orientações ao candidato DEVEM ser um texto único do sistema, igual para todo
  Edital, com a mesma neutralidade da FR-8461 tal como emendada pela `191`.

#### Guarda dos arquivos

- **FR-9560**: Os arquivos de identificação e os comprovantes da consulta cadastral DEVEM seguir a
  mesma guarda dos demais documentos da inscrição, sem prazo próprio. Substitui a FR-8428.
- **FR-9561**: O descarte próprio dos arquivos do tratamento DEVE deixar de existir; as eliminações
  já feitas permanecem registradas.

#### Documentação

- **FR-9570**: A documentação do sistema DEVE descrever o fluxo novo: o guia do tratamento de CPF
  coincidente, o README (linha da `182` e linha desta entrega), a Visão do Sistema e o seu CHANGELOG,
  e uma nota das Novidades do GPS conforme a curadoria das Novidades.
- **FR-9571**: A spec da `182` DEVE receber, em cada requisito substituído ou ajustado, a nota
  "Emendado pela `193`", no formato já usado pelas emendas da `190` e da `191`.
- **FR-9572**: Os roteiros de validação e de treinamento que mandam configurar a regra ou criar os
  dois Eventos DEVEM ser atualizados para o fluxo sem configuração.

### Requisitos de experiência

- **UX-1300**: A pendência do candidato diz o prazo como data e hora do fim das inscrições, e não
  como nome de Evento.
- **UX-1301**: Depois do período, a área do candidato troca o bloco de ação por uma informação de
  prazo encerrado, sem cor ou ícone de urgência.
- **UX-1302**: A recusa da trava diz, em uma frase, se espera o fim do período ou a decisão de casos;
  quando forem casos, o caminho para a fila é a ação da recusa.

### Key Entities

- **Caso de CPF coincidente**: o mesmo da `182`. O estado "decidido" passa a ser terminal até nova
  integrante, cancelamento ou pedido de revisão registrado.
- **Período de inscrições**: o Evento designado do Cronograma (`periodo_de_inscricoes`), que passa a
  dar também o prazo do envio de documento.
- **Regra de CPF coincidente do Edital**: deixa de existir como configuração. Nas versões já
  publicadas, permanece só como texto histórico.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-3300**: Um Edital é composto e publicado sem nenhum passo sobre CPF coincidente: zero campos,
  zero Eventos dedicados e zero achados de validação sobre o tema.
- **SC-3301**: Em 100% dos Editais publicados, inclusive os anteriores a esta entrega, duas
  inscrições enviadas com o mesmo CPF por identidades diferentes resultam em um caso.
- **SC-3302**: Nenhum envio de documento de identificação é aceito depois do fim do período de
  inscrições, por nenhum caminho.
- **SC-3303**: Em todo cenário de teste, o recorte com período encerrado e todos os casos decididos
  ou dissolvidos é aceito pelos consumidores no mesmo instante da última decisão, sem espera.
- **SC-3304**: Em todo cenário de teste, o recorte com período aberto, caso pendente ou pedido de
  revisão registrado é recusado por todos os consumidores da FR-8451.
- **SC-3305**: O caso já decidido do Edital 101/2026 da homologação deixa de travar as Etapas depois
  da atualização, sem nenhuma intervenção no Edital.
- **SC-3306**: Nenhum documento já publicado muda de conteúdo ou de assinatura.

## Assumptions

- O sistema não está em produção; mudar o comportamento de Editais já publicados na homologação é
  aceitável (D-004).
- O Edital informa o atendimento ao candidato no próprio texto; o tratamento não precisa de canal
  próprio (D-002).
- Os documentos da inscrição não têm hoje descarte automático; "mesma guarda da inscrição" significa
  que os arquivos do tratamento também não terão, até haver política institucional comum (D-003).
- Algumas etapas já esperam o fim do período (distribuição, relação do sorteio); a FR-9540 estende a
  espera a todas as que passam pela porta da participação.
- A comissão continua podendo decidir durante o período; a decisão só fica estável se não chegar
  nova inscrição com o mesmo CPF até o fim dele.

## Out of Scope

- Mudar a detecção, os três eixos da conclusão, os efeitos ou a porta de participação.
- Criar canal de atendimento, e-mail do Processo ou da Unidade.
- Criar política de guarda ou de descarte para os documentos da inscrição.
- Reescrever documento ou versão já publicados.
- Remover dados gravados das regras antigas: nada se apaga; o plano decide como a configuração
  deixa de ser lida.

## Requisitos vigentes afetados

- **FR-8400, FR-8401** (`182`): substituídas pela FR-9500 e pela FR-9510.
- **FR-8404, FR-8405** (`182`): o Edital deixa de publicar a regra; o prazo de envio é o período de
  inscrições (FR-9520) e não há prazo de revisão (FR-9530).
- **FR-8416** (`182`): a definitividade por fim de prazo sai; vale a FR-9530.
- **FR-8422** (`182`): o envio depois do protocolo fica limitado ao período (FR-9522).
- **FR-8428** (`182`): substituída pela FR-9560 e pela FR-9561.
- **FR-8430** (`182`): o "Em espera" do prazo de revisão sai (FR-9533).
- **FR-8460a, FR-8462, FR-8463** (`182`): sem caixa institucional e sem prazo de revisão no aviso
  (FR-9550, FR-9551).
- **FR-8465** (`182`): substituída pela FR-9531.
- **FR-9226** (`190`) e **FR-9300** (`191`): permanecem.

## Decisões incorporadas

Decisões do usuário em 16/12/2026, depois da conversa com a área de negócio:

### D-001 — A decisão vale na confirmação

A decisão vale na confirmação. Pedido de revisão registrado pela comissão devolve o
caso à pendência e trava as etapas até a decisão sucessora.

### D-002 — Sem e-mail institucional próprio

Sai o e-mail institucional do tratamento. O aviso de abertura vai só à presidência ou
aos Gestores; o candidato é orientado ao atendimento já informado no Edital.

### D-003 — A guarda é a da inscrição

Os arquivos do tratamento seguem a guarda dos documentos da inscrição, sem prazo
próprio.

### D-004 — Vale para todo Edital, inclusive os já publicados

O fluxo novo vale para todo Edital, inclusive os já publicados, com ou sem a regra
antiga; a regra gravada nos publicados é ignorada.

### D-005 — Documento só durante o período de inscrições

O candidato envia documento só durante o período de inscrições, e só se não o entregou
na própria inscrição. Depois do período, o caso segue com a comissão ou o Gestor.

### D-006 — Nenhum Evento dedicado no Cronograma

Sai do Cronograma toda criação de Eventos ligada ao tratamento.
