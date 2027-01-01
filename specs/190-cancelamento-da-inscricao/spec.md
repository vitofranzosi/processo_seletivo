# Feature Specification: Cancelamento da inscrição pela titular durante o período de inscrições

**Feature Branch**: `feat/187-cancelamento-da-inscricao`

**Created**: 2026-12-15

**Status**: Especificada a partir do estudo de 15/12 e das decisões do usuário registradas nele;
pronta para planejamento.

**Input**: Permitir que a pessoa que enviou uma inscrição a cancele enquanto o período de
inscrições estiver aberto — por exemplo, porque se inscreveu no Perfil errado e quer refazer a
inscrição no Perfil certo —, com um fluxo seguro que sempre peça confirmação antes do efeito.
Avaliar e tratar o impacto em todo o sistema.

> **Identificadores definidos.** Esta spec define **FR-9200 a FR-9230**, **SC-3160 a SC-3166** e
> **UX-1150 a UX-1153**. Os maiores números em uso em 15/12/2026, na `main` em `9dcb2544` e nas
> specs 188 e 189 ainda em PR, eram 9131 nos FR, 3156 nos SC e 1145 nos UX. As decisões ficam em
> `research.md` e começam em `D-001`.
>
> **Renumeração.** A spec nasceu como 187, na branch `feat/187-cancelamento-da-inscricao`, com os
> números 8900 a 8930 nos FR, 3100 a 3106 nos SC e 1100 a 1103 nos UX. A 187 da validade do
> processo seletivo chegou antes à `main` (#604), com faixas que cobrem essas. Por isso, antes do
> PR, esta spec passou a ser a 190, com os identificadores acima. A branch manteve o nome.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela
> feature ("a FR-062 da `010`"). Uma decisão de outra feature é citada pelo assunto e pela feature.

## Por que esta feature existe

Hoje uma inscrição enviada não se altera, não se corrige e não se cancela: a `009` fixou dois
estados (FR-027), a `010` proibiu o cancelamento (FR-075) e um gatilho de banco garante as duas
coisas desde o parecer A-03. Quem errou o Perfil não tem saída pelo sistema. A única saída é abrir
outra conta com outro e-mail — e é exatamente esse envio honesto, de quem só queria corrigir, que a
`182` passou a tratar como caso de CPF coincidente, com trabalho para a comissão.

Os próprios Editais dizem outra coisa. O 14/2026, o 173 e o 89/2026 dizem que "será considerada
apenas a última inscrição"; os Editais técnicos do Ifes 19/2026 e 46/2026 dizem "cancelar e fazer
nova inscrição", válido dentro do prazo. O GPS é hoje mais rígido que os Editais que publica.

A Constituição não impede: ela exige que cancelamento seja ato de domínio, nunca exclusão, com
motivo, responsável, data e hora e histórico. O estudo de 17/11 já tinha decidido abrir o
incremento (P-11, I5) e ele ficou sem spec. Esta feature é esse incremento.

O estudo completo, com a auditoria consumidor a consumidor, está em
`doc/estudo-cancelamento-da-inscricao-pelo-candidato-2026-12-15.md`.

### Vocabulário

- **Titular**: a identidade de acesso que enviou a Inscrição (FR-022 da `009`). Só ela cancela.
- **Inscrição cancelada**: Inscrição enviada que a titular cancelou dentro do período. Continua
  existindo, com protocolo, comprovante, documentos e dados como foram enviados; deixa de valer
  para a seleção.
- **Ato de cancelamento**: o registro append-only que fundamenta a transição — quem, quando, sob
  qual versão do Edital e por qual motivo declarado.
- **Código de cancelamento**: código de uso único enviado ao e-mail principal da conta, válido só
  para cancelar aquela Inscrição.
- **Caso dissolvido**: caso de CPF coincidente (`182`) cujo universo vigente deixou de ter duas
  identidades de acesso.

O termo "cancelada" é exclusivo do ato da titular. A "inscrição substituída por envio posterior" e a
inscrição "sem efeito" da `182` são outra coisa, decidida pela comissão, e os três termos não se
misturam (FR-9227).

### Escopo desta entrega

Cobre: o estado e o ato; a janela; a confirmação com código; o aviso por e-mail; o comprovante de
cancelamento; a nova inscrição depois do cancelamento; os efeitos em todos os consumidores da
inscrição enviada (participação, gestão, portal, CPF coincidente); e as emendas às specs que hoje
proíbem o cancelamento.

Não cobre: cancelamento pela comissão ou por outro ator institucional; cancelamento depois do fim do
período; desistência depois do resultado (já existe na convocação); reaproveitamento de documentos
da inscrição cancelada; eliminação de dados da inscrição cancelada (segue a política institucional
de retenção, ainda aberta — PC-003 da `010`); campo normativo no Edital (decisão do usuário: a regra
vale para todos os Editais).

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Corrigir o Perfil errado (Priority: P1)

Uma candidata envia a inscrição no Perfil "Pedagogia" quando queria "Letras". Ainda dentro do prazo,
ela abre a inscrição em "Minhas inscrições", lê o que vai acontecer, recebe um código no e-mail,
confirma, e faz nova inscrição em "Letras".

**Why this priority**: é o caso que motivou a feature e que hoje produz contas duplicadas.

**Independent Test**: com um Edital de dois Perfis e o período aberto, enviar em A, cancelar com
código e confirmação, enviar em B; a gestão vê A cancelada e B recebida, e a participação conta só B.

**Acceptance Scenarios**:

1. **Given** uma inscrição enviada da titular e o período aberto, **When** ela abre a conferência da
   inscrição, **Then** vê a ação "Cancelar esta inscrição" com aparência secundária.
2. **Given** a tela de consequências, **When** a titular a lê, **Then** vê seleção, Perfil,
   modalidade, protocolo, data do envio, o que acontece ao cancelar, que não pode ser desfeito e até
   quando pode se inscrever de novo, no fuso institucional.
3. **Given** a titular pediu o código, **When** digita o código certo, marca a declaração de ciência e
   aciona "Cancelar minha inscrição", **Then** a inscrição fica cancelada, ela vê a confirmação com o
   comprovante de cancelamento e o caminho para nova inscrição, e todo e-mail da conta recebe o aviso.
4. **Given** a inscrição cancelada no Perfil A, **When** a titular se inscreve no Perfil B e envia,
   **Then** o envio é aceito mesmo com teto de uma inscrição por candidato.

---

### User Story 2 — Refazer no mesmo Perfil (Priority: P1)

Um candidato percebe que escolheu a modalidade errada. Cancela e faz nova inscrição no mesmo Perfil.

**Independent Test**: cancelar e abrir novo rascunho no mesmo Perfil; o banco aceita, o novo envio
recebe protocolo novo, e a cancelada continua consultável.

**Acceptance Scenarios**:

1. **Given** a inscrição cancelada no Perfil A, **When** o candidato abre "Inscrever" em A, **Then**
   um rascunho novo é criado, sem os documentos da cancelada.
2. **Given** o novo envio, **When** ele é aceito, **Then** recebe protocolo diferente do da cancelada.

---

### User Story 3 — Ninguém cancela pela titular (Priority: P1)

Uma sessão esquecida aberta num computador compartilhado, ou outra conta que conheça o endereço da
inscrição, não consegue cancelar.

**Acceptance Scenarios**:

1. **Given** uma sessão autenticada sem acesso ao e-mail principal, **When** tenta confirmar sem o
   código, **Then** nada é cancelado e a tela diz o que falta.
2. **Given** outra conta, **When** acessa as rotas de cancelamento da inscrição alheia, **Then**
   recebe a mesma resposta de recurso inexistente e nenhum ato é gravado.
3. **Given** um código pedido para entrar no portal ou para cancelar outra inscrição, **When** é
   usado nesta confirmação, **Then** é recusado.

---

### User Story 4 — A comissão continua vendo o que aconteceu (Priority: P2)

A presidência abre a lista de inscrições do Edital e vê as recebidas, as canceladas pela titular e os
rascunhos separados; os números do painel dizem quantas foram recebidas e quantas canceladas.

**Acceptance Scenarios**:

1. **Given** uma inscrição cancelada, **When** a comissão abre a lista do Edital, **Then** ela aparece
   na seção das canceladas, com data do cancelamento, e não entre recebidas nem rascunhos.
2. **Given** a relação pública de inscrições publicada depois do período, **When** é lida, **Then**
   não menciona a cancelada.

---

### User Story 5 — Fora do prazo, não (Priority: P1)

**Acceptance Scenarios**:

1. **Given** o período encerrado, **When** a titular abre a inscrição, **Then** a ação não aparece, e
   a conferência diz que o prazo para cancelar terminou e quando.
2. **Given** a confirmação enviada um segundo depois do fim do período, **When** chega ao servidor,
   **Then** é recusada com a hora do fim, e a inscrição continua enviada.
3. **Given** o período reaberto por Retificação depois que a relação do sorteio foi congelada com a
   inscrição, **When** a titular tenta cancelar, **Then** é recusada com o motivo.

---

### User Story 6 — CPF coincidente que se resolve sozinho (Priority: P2)

Uma pessoa que criou duas contas cancela a inscrição de uma delas dentro do prazo.

**Acceptance Scenarios**:

1. **Given** um caso de CPF coincidente com duas identidades, **When** uma delas cancela a única
   inscrição que tinha no Edital, **Then** o caso fica dissolvido e não bloqueia nenhum ato posterior.

### Edge Cases

- **Duplo clique ou duas abas**: um só ato, uma só mensagem (FR-9214).
- **Cancelar a A enquanto envia a B no limite do teto**: as duas operações se serializam; nenhuma
  combinação deixa duas inscrições valendo acima do teto (FR-9215).
- **Código esgotado ou expirado**: a tela diz qual dos dois e oferece pedir outro, com a espera
  vigente.
- **Edital ou período cancelado enquanto a tela está aberta**: a confirmação é recusada (FR-9201).
- **Inscrição enviada antes da `178`** (comprovante antigo): o comprovante do envio continua o de
  antes, byte a byte; o de cancelamento é sempre PDF/A.
- **Vídeo de verificação já enviado** (`166`): permanece como registro; a cancelada deixa de ter
  disponibilidade de vídeo.
- **Aviso por e-mail não entregue**: o cancelamento continua válido; a falha é registrada (FR-9218).

## Requirements *(mandatory)*

### Regra e janela

- **FR-9200**: A titular de uma Inscrição enviada PODE cancelá-la, em todo Edital, sem declaração no
  conteúdo do Edital, enquanto o Edital recebe inscrições — Edital publicado, período de inscrições
  aberto e não cancelado, pela mesma regra que admite o envio.
- **FR-9201**: Fora dessa janela o cancelamento DEVE ser recusado, inclusive por requisição montada à
  mão. O instante que decide é o do servidor, revalidado dentro da transação do ato.
- **FR-9202**: O cancelamento DEVE ser recusado quando a Inscrição já constar de ato que fecha o
  universo de inscritos — relação de sorteio congelada, publicação das inscrições, atribuição a
  avaliador ou avaliação —, mesmo que uma Retificação tenha reaberto o período.
- **FR-9203**: Só a titular cancela. Para qualquer outra identidade, as rotas de cancelamento
  respondem como recurso inexistente, sem distinguir a inscrição alheia da que não existe.

### Estado e ato

- **FR-9204**: A Inscrição DEVE ter o estado `CANCELADA`, alcançável só a partir de `SUBMETIDA`, e
  terminal. Não existe desfazer o cancelamento; o remédio é nova inscrição dentro do prazo.
- **FR-9205**: Todo cancelamento DEVE ser registrado por ato append-only próprio, um por Inscrição,
  com a titular, o instante, a versão do Edital vigente no ato, o motivo declarado e a referência ao
  desafio que o autorizou. Nada é excluído.
- **FR-9206**: A transição DEVE alterar só o estado e a revisão da Inscrição. Dados, protocolo,
  instantes, versão aceita, documentos, valores de fato e lista exigida permanecem como enviados. O
  banco DEVE recusar qualquer outra alteração na Inscrição enviada, qualquer alteração na cancelada,
  e a transição sem o ato correspondente.
- **FR-9207**: O cancelamento DEVE produzir evento na trilha de auditoria, com a operação, o estado
  anterior e o posterior.
- **FR-9208**: A Inscrição cancelada NÃO DEVE contar para o teto de inscrições por candidato e NÃO
  DEVE impedir nova inscrição no mesmo Perfil: a unicidade por identidade, Edital e Perfil vale
  entre as inscrições não canceladas.
- **FR-9209**: O protocolo da cancelada NÃO DEVE ser reutilizado; a nova inscrição recebe outro.
- **FR-9210**: CPF e data de nascimento do cadastro DEVEM continuar congelados enquanto houver
  Inscrição enviada **ou cancelada** da identidade: os dois constaram de comprovante emitido.

### Confirmação e segurança

- **FR-9211**: Antes de qualquer efeito, a titular DEVE ver a tela de consequências, que não altera
  nada: seleção, Perfil, modalidade, protocolo e data do envio; que a inscrição deixa de valer; que
  os documentos ficam guardados e não passam para nova inscrição; que o cancelamento não pode ser
  desfeito; e até quando é possível se inscrever de novo, no fuso institucional.
- **FR-9212**: O efeito DEVE exigir código novo, de finalidade própria de cancelamento, vinculado
  àquela Inscrição e enviado à credencial principal da conta. Validade, teto de tentativas, espera
  entre envios e limites por endereço e por origem são os do desafio de acesso da `010`. Código de
  outra finalidade ou de outra Inscrição NÃO DEVE valer. A sessão autenticada sozinha nunca basta.
- **FR-9213**: A confirmação final DEVE exigir, juntos, o código, a declaração de ciência marcada
  ("Entendo que esta inscrição deixará de valer e que o cancelamento não pode ser desfeito") e o
  acionamento do botão "Cancelar minha inscrição". Faltando qualquer um, nada acontece e a tela diz
  o que falta.
- **FR-9214**: A confirmação DEVE ser idempotente: requisições repetidas produzem um só ato, um só
  evento e um só aviso.
- **FR-9215**: O cancelamento DEVE se serializar com o envio de inscrição da mesma identidade no
  mesmo Edital e com qualquer escrita na própria Inscrição, na mesma ordem de travas do envio.
- **FR-9216**: O motivo é opcional e de lista fechada — Perfil errado, dados a corrigir, desistência,
  prefere não informar. Não há texto livre.

### Depois do cancelamento

- **FR-9217**: O sistema DEVE enviar aviso de cancelamento a toda credencial da conta. O aviso diz a
  seleção, o protocolo e o instante do cancelamento, que outra inscrição pode ser feita até o fim do
  período e o que fazer se não foi a pessoa. Não contém CPF, nome, documento, nem link que autentica.
  É a nona situação de mensagem da FR-084 da `010`.
- **FR-9218**: Falha de entrega do aviso NÃO DEVE desfazer o cancelamento e DEVE ser registrada no
  servidor.
- **FR-9219**: O sistema DEVE oferecer o comprovante de cancelamento: documento PDF/A, nível U,
  determinístico, com a unidade, o protocolo, a seleção, o Perfil, o instante do envio, o instante do
  cancelamento e um código de verificação. O comprovante do envio NÃO DEVE ser reescrito; continua
  disponível, e a tela que o oferece diz que a inscrição foi cancelada.
- **FR-9220**: Concluído o cancelamento, a titular DEVE ver a confirmação com o instante, o
  comprovante de cancelamento e o caminho para fazer nova inscrição, com o prazo.
- **FR-9221**: A nova inscrição NÃO DEVE reaproveitar documentos da cancelada. Os dados pessoais vêm
  do cadastro, como em qualquer inscrição.
- **FR-9222**: Na página da seleção, quando o teto de inscrições impedir outra inscrição, o convite
  DEVE dizer que é possível cancelar a inscrição existente, com caminho para a tela de consequências,
  em vez de só recusar.
  > **Emendado em 30/12/2026:** o caminho só aparece quando ao menos uma das enviadas ainda pode ser
  > cancelada. Num período reaberto por Retificação, a que já consta de ato da seleção não pode
  > (FR-9202), e o caminho levava à recusa.

### Efeitos sobre o resto do sistema

- **FR-9223**: A Inscrição cancelada NÃO DEVE participar de nenhum ato posterior: relação de
  inscrições, sorteio, distribuição, avaliação, classificação, resultado, recurso, convocação,
  ocupação, verificação por vídeo e agendamento. A participação é decidida pela porta única de
  participação da `182`, que considera só as enviadas não canceladas.
- **FR-9224**: Na gestão, a lista de inscrições do Edital DEVE separar recebidas, canceladas pela
  titular e rascunhos; os painéis que contam inscrições DEVEM contar recebidas e canceladas
  separadamente; a cancelada NUNCA é contada como rascunho.
- **FR-9225**: O relatório do Edital DEVE contar as recebidas sem as canceladas e informar as
  canceladas à parte.

  > **Emenda (271).** Com menos de cinco inscrições ativas, o relatório não diz quantas foram
  > canceladas, e diz que não o diz: entre tão poucas, o número quase apontaria alguém.

- **FR-9226**: Um caso de CPF coincidente cujo universo vigente tenha menos de duas identidades de
  acesso DEVE ser lido como dissolvido e NÃO DEVE gerar pendência para nenhum ato. O cancelamento de
  inscrição de um caso conta como alteração do caso para a FR-8415 da `182`.
- **FR-9227**: "Cancelada" é termo exclusivo do ato da titular. Tela, relatório e mensagem NÃO DEVEM
  chamar de cancelada a inscrição substituída por envio posterior ou sem efeito (`182`), nem o
  contrário.
- **FR-9228**: No portal, a cancelada NUNCA volta a ser editável. "Minhas inscrições" a mostra como
  cancelada, com a data e os dois comprovantes; acompanhamento e recurso não a oferecem.
- **FR-9229**: Requisição de cancelamento para inscrição já cancelada DEVE levar à confirmação já
  registrada, sem novo ato, e para inscrição em rascunho DEVE ser recusada.
- **FR-9230**: A ajuda do portal DEVE explicar a regra: quem pode cancelar, até quando, o que
  acontece e como fazer nova inscrição.

### Key Entities

- **Inscrição** (existente): ganha o estado `CANCELADA`.
- **Ato de cancelamento** (novo, append-only): Inscrição (uma), titular, instante, versão vigente,
  motivo, referência ao desafio.
- **Desafio de acesso** (existente, `010`): ganha a finalidade de cancelamento e a referência à
  Inscrição-alvo.

## Experience Requirements

- **UX-1150**: A ação de cancelar é secundária e tem aparência de perigo; na tela de consequências, a
  ação visualmente principal é "Voltar sem cancelar".
- **UX-1151**: O botão final diz "Cancelar minha inscrição"; nunca só "Confirmar" ou "OK".
- **UX-1152**: Toda recusa diz o motivo e o que fazer: prazo encerrado com a hora; código errado com
  as tentativas restantes; código esgotado ou expirado com o caminho para pedir outro.
- **UX-1153**: As telas funcionam a 375 px, com teclado e leitor de tela, e não dependem só de cor
  para indicar perigo ou estado.

## Success Criteria *(mandatory)*

- **SC-3160**: Nenhum caminho — modelo, queryset ou SQL direto — altera a Inscrição cancelada, ou
  leva a enviada a estado diferente de `CANCELADA`, ou faz a transição sem o ato: verificado contra o
  PostgreSQL.
- **SC-3161**: Nenhum ato posterior ao período conta a Inscrição cancelada: verificado pela porta
  única de participação e pela relação de inscrições.
- **SC-3162**: Nenhum cancelamento acontece sem o código de cancelamento daquela Inscrição: 100% dos
  casos de teste com sessão sem código, código de outra finalidade ou de outra Inscrição são
  recusados.
- **SC-3163**: Cancelar no Perfil A e enviar no Perfil B dentro do prazo funciona com teto de uma
  inscrição, do começo ao fim, pela interface do portal.
- **SC-3164**: Um caso de CPF coincidente dissolvido pelo cancelamento não bloqueia nenhum ato.
- **SC-3165**: O comprovante de cancelamento passa no veraPDF como PDF/A nível U, e o comprovante do
  envio continua idêntico, byte a byte, ao emitido antes do cancelamento.
- **SC-3166**: Duas confirmações simultâneas da mesma inscrição produzem um só ato, um só evento e
  um só aviso.

## Assumptions

- O período de inscrições é o mesmo que governa o envio (`inscricoes/domain/periodo.py`); não há
  prazo de cancelamento distinto.
- O e-mail principal da conta é verificado (só existem credenciais verificadas, `010`).
- A política institucional de retenção de dados continua aberta; esta feature não elimina nada.

## Emendas a outras specs

Esta feature emenda, com nota datada sob cada requisito afetado:

- `009`: FR-027 (terceiro estado) e FR-054 (cancelamento pela titular dentro do prazo).
- `010`: FR-062 (unicidade entre não canceladas), FR-075 (cancelamento admitido nesta forma),
  FR-084 (nona situação de mensagem) e o Fora do Escopo.
- `012`: a decisão sobre retirada de inscrição — o cancelamento só ocorre antes da distribuição.
- `015`: FR-064 (o teto não conta a cancelada).
- `148` e `181`: o Fora do Escopo deixa de dizer que o cancelamento não existe.
- `178`: FR-8150 (o comprovante de cancelamento é o décimo tipo PDF/A).
- `182`: FR-8415 (o cancelamento altera o caso) e FR-8416 (o caso dissolvido).
