# Feature Specification: Envio real de e-mail na homologação, com cópia no coletor

**Feature Branch**: `feat/correio-real-em-homologacao`

**Created**: 2026-12-17

**Status**: Implementada, mergeada (#630) e em uso na homologação. Especificada em 17/12/2026, **depois** da implementação e da revisão de código do PR
#630, por decisão do usuário. Formaliza o que a entrega faz, com as decisões tomadas na conversa e
os achados da revisão. **Validada na homologação em 17/12/2026** (T041). O estudo de origem é
[doc/estudo-envio-real-de-email-2026-12-17.md](../../doc/estudo-envio-real-de-email-2026-12-17.md).

**Input**: Garantir que o e-mail real funciona pelo SMTP institucional (porta 587) antes da
produção. Na homologação, a mensagem a um destinatário de uma lista de permitidos deve sair pelo
fluxo de e-mail real **e** continuar indo ao Mailpit; a qualquer outro destinatário, só ao Mailpit.
Em produção, só o envio real.

> **Faixa de identificadores.** Esta spec abre em **FR-9700** e **SC-3500**, e não tem requisito de
> experiência: nada muda em tela. O teto foi medido em 17/12/2026: a `194` (PR #629, fora da `main`
> na hora da medição e mergeada no mesmo dia) abre em nove mil e seiscentos, três mil e quatrocentos e mil e quatrocentos. A faixa
> começa numa centena redonda acima. As decisões começam em `D-001`.

## Por que esta feature existe

O e-mail é o único fator de autenticação do candidato (FR-081 da `010`): o código de acesso que não
chega tranca a pessoa fora. A produção já está pronta para o SMTP institucional — `production.py`
recusa mecanismo que não entrega, remetente vazio e servidor vazio (FR-1660 da `073`) —, mas nada
provava, antes dela, que a aplicação de fato alcança o servidor institucional, negocia o STARTTLS,
autentica e tem a mensagem aceita.

A homologação (CEF-GPS) roda o `compose.yaml`, e o compose **sobrescrevia** os `EMAIL_*` do
`backend/.env` com o coletor: apontar a homologação para o servidor real era impossível sem mexer no
arquivo versionado. E apontar tudo para o servidor real não serve: a equipe digita endereços
quaisquer ao testar, e a homologação mandaria código de acesso e convocação a estranhos.

### O que não muda

- As situações que enviam mensagem e o texto de cada uma (FR-084 da `010`, com as revisões).
- O despacho dos avisos e a classificação da resposta do servidor (`066`).
- O limite de tempo da conexão (FR-1270 da `066`).
- A produção: continua com o backend SMTP do Django, sem coletor e sem lista.
- O desenvolvimento e o CI: com a lista vazia, tudo continua indo ao coletor.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — A equipe recebe de verdade, e o coletor continua com tudo (Priority: P1)

Quem testa a homologação pede o código de acesso com o próprio e-mail institucional, que está na
lista. O código chega na caixa de entrada dela e também aparece no Mailpit. Quem pede com um
endereço fora da lista vê o código só no Mailpit, como antes.

**Why this priority**: é o pedido — garantir que o e-mail real funciona, sem perder o coletor.

**Independent Test**: com a lista preenchida e o servidor institucional configurado, pedir o código
com um endereço da lista e com um fora dela.

**Acceptance Scenarios**:

1. **Given** a lista com `pessoa@ifes.edu.br`, **When** se pede o código para esse endereço,
   **Then** a mensagem é aceita pelo servidor institucional e uma cópia fica no coletor.
2. **Given** a mesma lista, **When** se pede o código para `outra@gmail.com`, **Then** a mensagem
   fica só no coletor, e o servidor institucional não é contatado por ela.
3. **Given** a lista vazia, **When** qualquer mensagem é enviada, **Then** ela fica só no coletor.

---

### User Story 2 — A recusa real aparece como apareceria em produção (Priority: P1)

O servidor institucional recusa um destinatário, ou está fora do ar, ou recusa a conta. A
homologação registra isso exatamente como a produção registraria: a convocação e o aviso mostram a
recusa do servidor real, e não a aceitação do coletor; o despacho que não consegue abrir a conexão
não registra tentativa e tenta de novo no minuto seguinte.

**Why this priority**: sem isso, a homologação diria "aceita" para o que a produção recusaria, e a
prova do e-mail real seria falsa.

**Independent Test**: simular a recusa do destinatário, o servidor fora do ar e a conta recusada, e
conferir o resultado do envio e o do despacho.

**Acceptance Scenarios**:

1. **Given** o servidor real recusa o destinatário, **When** a mensagem é enviada, **Then** quem
   envia recebe a recusa do servidor real, e a cópia continua no coletor.
2. **Given** o servidor real fora do ar e o coletor no ar, **When** o despacho dos avisos roda,
   **Then** ele para por "a conexão não abriu", sem tentativa registrada.
3. **Given** um despacho com várias mensagens para a lista, **When** ele roda, **Then** usa uma
   sessão só com o servidor real.

---

### User Story 3 — Configuração errada é recusada na subida (Priority: P2)

Quem prepara a homologação esquece o servidor real ou o coletor, ou escreve a porta errada. A
aplicação recusa subir e diz qual variável falta, em vez de subir e falhar no primeiro pedido de
código. A produção recusa subir com o correio de homologação.

**Why this priority**: o erro de configuração do correio tranca todos os candidatos, e o
diagnóstico tardio é caro (auditoria de configurações, 14/10).

**Independent Test**: carregar as settings com cada combinação inválida.

**Acceptance Scenarios**:

1. **Given** o correio de homologação com lista e sem `EMAIL_HOST`, **When** a aplicação sobe,
   **Then** ela recusa e nomeia `EMAIL_HOST`.
2. **Given** a produção com o correio de homologação, **When** ela sobe, **Then** recusa e nomeia
   `DJANGO_EMAIL_BACKEND`.

### Edge Cases

- Mensagem com mais de um destinatário, um fora da lista: vai só ao coletor (hoje toda mensagem do
  sistema tem um destinatário só).
- `@ifes.edu.br` na lista e destinatário `@cefor.ifes.edu.br`: não casa; o subdomínio se lista à
  parte.
- O coletor falha na cópia de uma mensagem da lista: o envio real segue, e o log registra o tipo do
  erro, sem o endereço.
- O coletor falha numa mensagem fora da lista: a falha é a do envio, como antes.
- O servidor real devolve zero aceitas: quem envia vê zero.
- Com a lista preenchida e o servidor real fora do ar, o despacho dos avisos para inteiro, inclusive
  o que iria só ao coletor — como a produção pararia (D-004).

## Requirements *(mandatory)*

### Functional Requirements

#### O destino de cada mensagem

- **FR-9700**: O sistema DEVE oferecer o **correio de homologação**, um mecanismo de envio que
  entrega toda mensagem ao coletor do ambiente.
- **FR-9701**: A mensagem cujos destinatários estejam **todos** na lista de permitidos DEVE, além
  da cópia no coletor, sair pelo servidor SMTP configurado nos `EMAIL_*`, pelo mesmo mecanismo SMTP
  que a produção usa.
- **FR-9702**: A lista DEVE aceitar endereços inteiros e domínios começados por `@`, separados por
  vírgula e sem diferença de maiúsculas. O domínio DEVE casar só logo depois do `@`: não alcança
  subdomínio nem domínio que apenas termina igual.
- **FR-9703**: Com a lista vazia, nenhuma mensagem DEVE sair do coletor, e o servidor real NÃO DEVE
  ser contatado.

#### O resultado do envio

- **FR-9710**: Para a mensagem que vai ao servidor real, o número de mensagens aceitas e a exceção
  DEVEM ser os do servidor real, sem alteração, para que a convocação e o despacho dos avisos os
  classifiquem como em produção.
- **FR-9711**: A falha da cópia ao coletor NÃO DEVE alterar o resultado do envio real. DEVE ser
  registrada no log com o tipo do erro, e sem o endereço do destinatário (FR-1279 da `066`).
- **FR-9712**: Para a mensagem que vai só ao coletor, o resultado e a falha DEVEM ser os do coletor.

#### A conexão

- **FR-9720**: Com a lista preenchida, abrir a conexão DEVE abrir também a do servidor real. A falha
  de qualquer uma DEVE subir na abertura, com a do coletor fechada, para que o despacho a trate como
  conexão que não abriu, sem tentativa registrada.
- **FR-9721**: Com a conexão aberta, as mensagens ao servidor real DEVEM usar uma única sessão até o
  fechamento.
- **FR-9722**: Sem lista, abrir a conexão NÃO DEVE contatar o servidor real.
- **FR-9723**: A conexão com o coletor NÃO DEVE autenticar nem cifrar, e NÃO DEVE usar a conta dos
  `EMAIL_*`.

#### A configuração

- **FR-9730**: O coletor DEVE ser configurado por `CORREIO_COLETOR_HOST` e `CORREIO_COLETOR_PORTA`,
  e a lista por `CORREIO_REAL_PERMITIDOS`. A porta vazia DEVE valer 1025, e a porta inválida DEVE
  ser recusada na carga das settings, com o nome da variável.
- **FR-9731**: Com o correio de homologação configurado, a carga das settings DEVE recusar o coletor
  ausente e a lista preenchida sem `EMAIL_HOST`, com o nome da variável. Com outro mecanismo, essas
  variáveis NÃO DEVEM impedir a subida.
- **FR-9732**: O `compose.yaml` DEVE usar o correio de homologação com o coletor do próprio compose,
  e NÃO DEVE sobrescrever os `EMAIL_*` do `backend/.env`.
- **FR-9733**: A produção DEVE recusar subir com o correio de homologação.

#### Documentação

- **FR-9740**: O `.env.example` DEVE trazer `CORREIO_REAL_PERMITIDOS` vazia e dizer o que os
  `EMAIL_*` configuram dentro e fora do compose.
- **FR-9741**: O procedimento de ligar e verificar o envio real na homologação DEVE estar escrito,
  com a ordem segura de atualização.

### Key Entities

Nenhuma entidade persistida. O correio de homologação é configuração e código de envio.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-3500**: Na homologação, a mensagem a um destinatário da lista chega à caixa de entrada real e
  ao coletor; a mensagem a um destinatário fora da lista chega só ao coletor.
- **SC-3501**: Com o servidor real fora do ar ou a conta recusada, o despacho dos avisos termina sem
  nenhuma tentativa registrada, como em produção.
- **SC-3502**: Um despacho com qualquer número de mensagens para a lista abre uma sessão só com o
  servidor real.
- **SC-3503**: Com a lista vazia, nenhum caso de teste e nenhuma execução do compose de
  desenvolvimento contata o servidor real.
- **SC-3504**: A produção não sobe com o correio de homologação, e a homologação não sobe com
  configuração de correio incompleta.

## Assumptions

- O SMTP institucional usa a porta 587 com STARTTLS (confirmado pelo usuário em 17/12); a porta 465
  continua sem suporte (A-3 do estudo), fora desta spec.
- A homologação é o CEF-GPS, que roda o `compose.yaml`; o despacho dos avisos roda lá por cron do
  sistema operacional, dentro do container `app` (conferido em 17/12).
- Toda mensagem do sistema tem um destinatário só.

## Out of Scope

- Relay pelo próprio Mailpit (Caminho 1 do estudo): descartado pela D-001.
- `EMAIL_USE_SSL` e a porta 465.
- Atualizar o §10.3 do guia de implantação, que descreve outra homologação (A-4 do estudo).
- Restringir o acesso à porta 8025 e fixar a versão do Mailpit (A-7 e A-8 do estudo).

## Requisitos vigentes afetados

- FR-084 (`010`): sem mudança; o correio de homologação não cria situação de mensagem.
- FR-1281 (`066`): continua — os módulos dos avisos abrem a conexão só pelo mecanismo
  configurado; o correio de homologação é esse mecanismo.
- FR-1660 (`073`): complementado pela FR-9731, para o correio de homologação.

## Decisões incorporadas

Decisões do usuário em 17/12/2026, e os achados da revisão de código do mesmo dia.

### D-001 — A aplicação envia ao servidor real, e não o coletor

O objetivo é garantir que o e-mail real funciona. Um relay do Mailpit provaria só que o Mailpit
alcança o servidor, e a homologação registraria "aceita" quando o Mailpit aceitasse. Por isso o
envio real sai da aplicação, pelo mesmo mecanismo SMTP da produção, e o Mailpit recebe a cópia.

### D-002 — Envio real só para uma lista de permitidos

A equipe digita endereços quaisquer ao testar, e os dados fictícios usam domínios de exemplo. Sem
lista, a homologação mandaria mensagens a estranhos. A lista é de endereços e domínios, e não uma
expressão regular, para ser simples de escrever e de conferir.

### D-003 — A porta 587, com STARTTLS

O SMTP institucional usa a porta 587, e o sistema já fala STARTTLS. O suporte à 465 fica de fora.

### D-004 — A conexão real abre junto, como na produção

Achado da revisão: aberta só no envio, a falha do servidor real virava tentativa registrada — a
conexão recusada como "indeterminada", que não se reenvia sozinha, e a conta errada como
"temporária", gastando uma tentativa —, e cada mensagem abria uma sessão própria. Abrindo junto com
o coletor, a homologação se comporta como a produção. O preço, aceito: com a lista preenchida e o
servidor real fora do ar, o despacho para inteiro, inclusive o que iria só ao coletor.

### D-005 — A configuração incompleta é recusada na subida

Achado da revisão: conferida só no envio, a lista sem servidor real derrubava todo envio, inclusive o
que iria só ao coletor, e só no primeiro pedido de código. A recusa passa para a carga das settings.
