# Feature Specification: Segurança do não atendimento e do aceite

**Feature Branch**: `claude/beautiful-curran-7582c2`, sobre a `main` em `bf3e8c20`

**Created**: 2026-12-23

**Status**: Especificada, planejada, **aprovada pelo usuário em 23/12/2026 com seis decisões** e
implementada no mesmo dia, sem merge. O que se verificou está em [verificacao.md](verificacao.md). As
decisões de desenho estão em [research.md](research.md); os casos de regressão, em
[testes-de-regressao.md](testes-de-regressao.md); o efeito sobre classificação, ocupação, formalização
e matrícula, em [impacto.md](impacto.md).

**Input**: a [auditoria do fluxo documental de 23/12/2026](../../doc/auditoria-fluxo-documental-2026-12-23.md)
e as decisões do usuário no mesmo dia. É a **Frente 1** da evolução do fluxo documental; as Frentes 2, 3
e 4 estão no [roadmap](../../doc/roadmap-fluxo-documental-2026-12-23.md).

> **Faixa de identificadores.** Esta spec abre em **FR-11500**, **SC-5300** e **UX-3100**. O teto na
> `main` em 23/12/2026 era o requisito onze mil trezentos e quarenta e três, o critério cinco mil cento
> e cinco e a diretriz três mil e três; a `210`, em PR aberto, usa os requisitos onze mil e quatrocentos
> e os critérios cinco mil e duzentos. A faixa abre na centena seguinte à dela.

## Por que esta feature existe

Quatro defeitos da mesma família: o sistema trata uma coisa como prova de outra.

1. **O vencimento é lido como prova de que a pessoa não atendeu.** Passado o prazo, um botão registra
   "não atendimento" para todas as convocações vencidas. Na simulação com 100 convocados, ele alcançou
   97 pessoas; 83 delas tinham enviado documentos, e 41 tinham enviado todos, sem pendência. O
   candidato que entregou tudo lê "o prazo terminou sem que ela fosse atendida".
2. **Os documentos conferidos são lidos como prova de que está tudo pronto para o aceite.** O
   Requerimento de Matrícula não é consultado. A pessoa é aceita sem tê-lo enviado, o portal fecha o
   envio, e a planilha de matrícula da turma inteira passa a ser recusada por causa dela.
3. **O arquivo anexado é lido como inscrição enviada.** O rascunho diz "Todos os 5 documentos
   obrigatórios foram enviados" a quem ainda não enviou a inscrição.
4. **"Minhas atividades" convida ao erro.** Ela põe "Registrar o não atendimento de 97 convocações
   vencidas" antes de "Conferir os documentos de 82".

**Esta entrega troca o indício pelo fato.** O lote passa a olhar o que cada pessoa fez; o aceite passa a
exigir tudo o que o Edital pediu; o rascunho diz o que ele é; e a lista de trabalho põe a conferência
antes do encerramento.

### O que já foi decidido pelo usuário (23/12/2026)

- Sai do lote quem enviou qualquer documento, **inclusive quem fez entrega parcial**. Esses casos pedem
  tratamento individual ou decisão fundamentada, conforme o Edital.
- "O vencimento isolado não deve ser interpretado como prova suficiente de não atendimento", inclusive
  na convocação que não pede documento e pede o Requerimento de Matrícula ou outra ação.
- O aceite é **impedido** quando o Requerimento é obrigatório e não foi enviado, independentemente dos
  documentos.
- O rascunho distingue arquivo anexado de inscrição enviada.
- Nada de módulo paralelo de gestão documental: reaproveitar o que existe.

**Na aprovação, no mesmo dia, sobre as seis perguntas da spec:**

- **Q-1.** Verificar, só com leitura, se há casos históricos. Havendo, apresentar uma regularização
  auditável, sem alterar registro em silêncio.
- **Q-2.** Sai do lote a convocação que não exige nenhuma ação pelo GPS.
- **Q-3.** Requerimento em rascunho não é submissão formal, e a existência dele continua visível à
  comissão.
- **Q-4.** Decisão individual fundamentada, com a distinção entre **não atendimento**, **entrega
  incompleta** e **documentação desconforme**. "A mera ciência expressa não deve ser suficiente para
  caracterizar um não atendimento quando houve entrega." *Muda a proposta original, que era a ciência.*
- **Q-5.** Entra no lote quem teve parte aproveitada só se restar obrigação não cumprida e não houver
  outra submissão válida em resposta à convocação. Quem já satisfez todas as exigências, inclusive por
  aproveitamento, não entra.
- **Q-6.** A revisão do não atendimento registrado indevidamente é spec independente, com preservação do
  histórico: a [`212`](../212-revisao-do-nao-atendimento/spec.md).

### O que esta spec cobre, e o que fica fora

**Cobre** o lote do não atendimento (`050`), o não atendimento individual, o aceite e a regularização
(`019`, `115`, `152`), a situação do requerimento na tela da convocação (`029`), as providências da
convocação no andamento e em "Minhas atividades" (`127`, `143`, `196`), os textos do rascunho da
inscrição (`009`) e um inventário, só de leitura, dos casos anteriores.

**Fica fora**, com o destino de cada item:

- filtro, paginação, planilha e quadro da entrega, e a prorrogação coletiva: Frente 2;
- lembrete, aviso consolidado, comprovante da entrega e aviso do desfecho: Frente 3;
- documento pedido numa Etapa: Frente 4;
- a tela para rever um desfecho já registrado: o domínio admite a sucessão com motivo, e nenhuma tela a
  oferece. É a [`212`](../212-revisao-do-nao-atendimento/spec.md);
- a população da planilha de matrícula, que hoje inclui convocação ainda sem decisão: o
  [estudo](../../doc/estudo-exportacao-de-matriculas-e-convocacao-em-aberto-2026-12-23.md) traz a
  análise, e a regra não muda sem validação.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - O lote só alcança quem não enviou nada (Priority: P1)

A presidência abre a convocação depois do vencimento. A seção do não atendimento lista só as pessoas a
quem o Edital pediu algo pelo sistema e que não enviaram nada. Cada linha diz o que foi pedido e que
nada chegou. Logo abaixo, a tela diz quantas convocações vencidas ficaram de fora e por quê, com o
caminho até cada uma.

**Why this priority**: é o único defeito que tira a vaga de quem cumpriu o Edital, em massa e num clique.

**Independent Test**: num recorte com uma pessoa em cada situação da entrega, todas vencidas, conferir
que a prévia lista só a que não enviou nada, que o gesto grava um desfecho só e que as outras continuam
em aberto, ocupando a vaga que ocupavam.

**Acceptance Scenarios**:

1. **Given** uma convocação vencida com todos os documentos enviados e nenhum conferido, **When** a
   prévia do lote é montada, **Then** a pessoa fica de fora, contada como quem enviou.
2. **Given** uma convocação vencida com um documento enviado e três por enviar, **When** a prévia é
   montada, **Then** a pessoa fica de fora.
3. **Given** uma convocação vencida com um documento devolvido como pendente e não corrigido, **When** a
   prévia é montada, **Then** a pessoa fica de fora.
4. **Given** uma convocação vencida com um documento pendente já corrigido pela pessoa, **When** a prévia
   é montada, **Then** a pessoa fica de fora.
5. **Given** uma convocação vencida em que nenhum documento obrigatório foi enviado, **When** a prévia é
   montada, **Then** a pessoa entra no lote.
6. **Given** uma convocação vencida que pede só o Requerimento, **When** ele foi enviado, **Then** a
   pessoa fica de fora; **When** ele não existe ou está só em rascunho, **Then** ela entra, e a linha
   diz que o requerimento foi começado e não enviado, se for o caso.
7. **Given** uma convocação vencida que não pede documento nem requerimento pelo sistema, **When** a
   prévia é montada, **Then** a pessoa fica de fora, com a razão de que o sistema não tem como saber se
   ela atendeu.
8. **Given** uma prévia aberta antes de o prazo de uma das pessoas ser corrigido, **When** o gesto é
   confirmado, **Then** ele é recusado por alcance mudado, e nada é gravado.

---

### User Story 2 - Ninguém é aceito sem o Requerimento que o Edital exige (Priority: P1)

Quem conduz vê, na chamada de cada pessoa, a situação do Requerimento de Matrícula ao lado da dos
documentos. Sem ele enviado, "Aceite da vaga" não aparece entre os desfechos que cabem, e a nota diz o
que falta. Quem tentar por outro caminho recebe a recusa, e nada é gravado.

**Why this priority**: o aceite fecha o envio do requerimento. Um aceite errado hoje não tem saída na
tela e bloqueia a matrícula dos demais.

**Independent Test**: num Edital que pede o Requerimento na convocação, com todos os documentos conformes,
tentar o aceite com o requerimento ausente, em rascunho e enviado; só o terceiro grava.

**Acceptance Scenarios**:

1. **Given** documentos conformes e nenhum requerimento, **When** o aceite é registrado, **Then** ele é
   recusado, a recusa nomeia o Requerimento de Matrícula, e nenhum desfecho nem efeito é gravado.
2. **Given** documentos conformes e requerimento em rascunho, **When** o aceite é registrado, **Then** a
   recusa é a mesma.
3. **Given** documentos conformes e requerimento enviado, **When** o aceite é registrado, **Then** ele
   é gravado como hoje.
4. **Given** um Edital que não pede requerimento, **When** o aceite é registrado, **Then** nada muda.
5. **Given** uma convocação para regularizar, num Edital que pede o requerimento, **When** a
   regularização é registrada sem ele, **Then** ela é recusada, e nenhum resultado sucessor nasce.
6. **Given** um não atendimento já registrado, **When** um aceite o sucede sem requerimento enviado,
   **Then** ele é recusado pela mesma regra.
7. **Given** a recusa depois do vencimento, **When** ela é mostrada, **Then** ela diz que o prazo pode
   ser reaberto corrigindo a convocação.

---

### User Story 3 - "Minhas atividades" leva primeiro ao que protege a pessoa (Priority: P1)

Depois do vencimento, a comissão encontra primeiro a conferência dos documentos entregues, depois as
convocações prontas para o desfecho, depois as que precisam de decisão uma a uma, e só então o não
atendimento de quem não enviou nada. Cada convocação vencida é contada uma vez, e nenhuma some.

**Why this priority**: o lote seguro ainda deixaria a lista empurrando a comissão para o encerramento. E
quem sai do lote sem ganhar lugar em outra linha ficaria invisível.

**Independent Test**: montar o recorte da História 1 e conferir a ordem, os textos e as contagens das
providências; somar as convocações vencidas contadas e comparar com o total.

**Acceptance Scenarios**:

1. **Given** convocações vencidas com documento a conferir e convocações vencidas sem nenhum envio,
   **When** a lista é montada, **Then** "Conferir os documentos de N" vem antes do não atendimento.
2. **Given** uma convocação vencida com entrega parcial já toda conferida, **When** a lista é montada,
   **Then** ela aparece em "Decidir, uma a uma, N convocações vencidas", e não no não atendimento.
3. **Given** só convocações vencidas sem envio, **When** a lista é montada, **Then** o não atendimento é
   a primeira providência da convocação, com a contagem só delas.
4. **Given** convocações com o prazo em curso e outras vencidas, **When** a espera é descrita, **Then**
   ela conta só as que ainda podem enviar.
5. **Given** uma chamada vencida com documento a conferir, **When** o cartão dela é mostrado, **Then** o
   passo é conferir, e não registrar o desfecho.

---

### User Story 4 - Quem respondeu não é dado como quem não atendeu (Priority: P2)

Quem conduz abre a chamada vencida de alguém que enviou parte dos documentos. "Não atendimento à
convocação" não está entre os desfechos que cabem, e a nota diz por quê: a pessoa respondeu. A tela diz o
que a chamada tem de fato, **entrega incompleta** ou **documentação desconforme**, e oferece o
indeferimento com o fundamento já redigido a partir disso. Quando o Edital nada pediu pelo sistema, o não
atendimento cabe, com fundamento e a declaração de que os outros canais foram verificados.

**Why this priority**: sem isto, a mesma injustiça continua possível, uma pessoa por vez. Vem depois das
três primeiras porque exige um clique por pessoa e já tem fundamento obrigatório.

**Independent Test**: abrir o desfecho de quem fez entrega parcial, conferir que o não atendimento não é
oferecido e que o comando o recusa; indeferir com o fundamento pré-redigido e ler a trilha.

**Acceptance Scenarios**:

1. **Given** uma chamada vencida com entrega parcial, **When** o não atendimento é enviado ao comando,
   **Then** ele é recusado, com qualquer ciência, e nada é gravado.
2. **Given** a mesma chamada, **When** o cartão é aberto, **Then** ele diz *entrega incompleta*, e o
   indeferimento traz os itens que não chegaram.
3. **Given** uma chamada vencida com documento pendente e nada mais por enviar, **When** o cartão é
   aberto, **Then** ele diz *documentação desconforme*, e o indeferimento traz o motivo da pendência.
4. **Given** uma chamada em que nada foi enviado e algo era pedido, **When** o não atendimento é
   registrado, **Then** nenhuma declaração a mais é pedida, como hoje.
5. **Given** uma chamada em que o Edital nada pediu pelo sistema, **When** o não atendimento é registrado
   sem a declaração sobre os outros canais, **Then** ele é recusado; com ela, é gravado, e a trilha a
   guarda.
6. **Given** uma pessoa com todas as exigências satisfeitas por aproveitamento, **When** o não atendimento
   é enviado, **Then** ele é recusado.

---

### User Story 5 - O rascunho diz que a inscrição ainda não foi enviada (Priority: P2)

O candidato anexa os cinco documentos. A tela diz "5 de 5 documentos obrigatórios anexados" e, em
destaque, que a inscrição ainda não foi enviada, com o caminho até a conferência final. Depois do prazo,
a tela diz que a inscrição não foi enviada, sem marca de concluído.

**Why this priority**: quem lê "todos os documentos foram enviados" fecha a página e perde o prazo. É
mudança de texto, pequena e independente das outras.

**Independent Test**: abrir o rascunho com zero, alguns e todos os documentos, antes e depois do prazo, e
procurar "enviado" associado a arquivo.

**Acceptance Scenarios**:

1. **Given** um rascunho com todos os obrigatórios anexados, **When** ele é aberto, **Then** a tela diz
   que estão anexados e que a inscrição ainda não foi enviada.
2. **Given** o mesmo rascunho depois do prazo, **When** ele é aberto, **Then** a tela diz que a inscrição
   não foi enviada, e os documentos não aparecem com marca de conclusão.
3. **Given** uma inscrição enviada, **When** ela é aberta, **Then** os documentos continuam "enviados".
4. **Given** a página de documentos da convocação, **When** ela é aberta, **Then** nada muda: lá, cada
   arquivo chega à comissão quando é enviado.

---

### User Story 6 - Quem implanta sabe quais casos anteriores existem (Priority: P3)

Antes de abrir produção, quem implanta roda um comando que lista os aceites e regularizações sem
requerimento enviado e os não atendimentos de quem tinha enviado algo. O comando só lê.

**Why this priority**: não há produção, segundo o usuário em 22/12/2026. O inventário confirma isso com
dado, e decide se vale construir a reabertura auditada.

**Independent Test**: semear um aceite e um não atendimento de antes da regra, rodar o comando e conferir
as linhas, a contagem e que nada foi gravado.

**Acceptance Scenarios**:

1. **Given** um aceite sem requerimento num Processo em andamento, **When** o comando roda, **Then** ele
   lista o Edital, o protocolo e a data, sem nome nem CPF.
2. **Given** uma base sem casos, **When** o comando roda, **Then** ele diz zero nos dois grupos.

---

### Edge Cases

- **Só um documento facultativo enviado.** A pessoa respondeu: fica fora do lote.
- **Todos os documentos aproveitados da inscrição, e nenhum requerimento pedido.** A pessoa nada tinha a
  enviar. Fica fora do lote; depende da comissão.
- **Parte aproveitada da inscrição, e o restante nunca enviado.** Enquanto a comissão não conferir o
  aproveitado, a pessoa fica fora do lote. Conferido, ela devia o resto e nada enviou nesta chamada (o
  aproveitamento não é ato dela, FR-5809 da `152`): entra no lote (Q-5).
- **Documento condicional ainda por enviar, e nada mais devido.** Só a comissão diz se a condição se
  aplica. A pessoa está *à espera da comissão*: fica fora. Conferido como pendente, a condição se aplica, e
  ela entra; como "não se aplica", ela já satisfez tudo.
- **Quem enviou os documentos e não fez algo que o Edital pede fora do sistema** (comparecer, assinar,
  entregar em papel). Respondeu à convocação: o desfecho é o indeferimento, com o fundamento escrito por
  quem conduz, e não o não atendimento.
- **Lista de documentos incompleta por falha do registro** (FR-4401 da `115`). O sistema não sabe o que
  a pessoa devia: fica fora, com razão própria.
- **Requerimento enviado numa chamada anterior da mesma inscrição.** Atende ao aceite, porque está
  enviado. Não conta como resposta a esta chamada.
- **Requerimento atualizado durante a chamada.** Conta como resposta.
- **Requerimento coletado na inscrição.** O aceite confere do mesmo jeito. A inscrição não é enviada sem
  ele, de modo que a recusa só aparece se o vigente for um rascunho antigo de atualização.
- **Convocação corrigida.** A chamada é uma só: o que a pessoa enviou antes da correção continua
  contando, e o vencimento é o novo.
- **Arquivo enviado no último segundo, com o lote confirmado em seguida.** O gesto espera o envio
  terminar e o lê (FR-11514).
- **Convocação sem vencimento, com prazo em curso, com prazo não iniciado ou com renúncia à espera.**
  Continuam fora do lote, como hoje.
- **Todas as vencidas ficam de fora.** A seção não oferece o botão, e diz quantas esperam decisão e
  onde.
- **Edital que só pede entrega fora do sistema.** Ninguém entra no lote; cada caso é decidido
  individualmente (Q-2).
- **Edital que configura o documento "na convocação" e manda entregá-lo em papel.** *Limite conhecido,
  achado em 23/12/2026, depois da implementação.* O GPS lê o documento como devido pelo sistema: quem o
  entregou em papel consta como quem nada enviou, e **entra no lote**. É assim no modelo "chamada pública por
  sorteio", com 11 documentos. A regra não tem como saber, porque o Edital não diz em campo nenhum por onde
  se entrega. Até haver esse dado, a tela do lote manda conferir as entregas em papel antes do registro
  (FR-11517). A correção é proposta na `214`.

---

## Requirements *(mandatory)*

### A. A resposta da pessoa à chamada

- **FR-11500**: Para cada convocação vigente sem desfecho, o sistema MUST derivar uma de seis **situações
  da resposta**: *enviou algo*; *à espera da comissão*; *não dá para saber*; *não enviou nada, e devia*;
  *exigências já atendidas*; e *nada exigido pelo sistema*. A situação MUST ser derivada dos registros
  existentes, e MUST NOT ser gravada como dado próprio (D-001).
- **FR-11501**: A pessoa *enviou algo* quando, nesta chamada, há ao menos um documento apresentado por
  ela, obrigatório ou facultativo, em qualquer versão e com qualquer conferência, ou um Requerimento de
  Matrícula **enviado** depois de a chamada ser praticada, inclusive a atualização dele e o que um
  rascunho sucedeu depois.
  *(Emendada em 2026-12-23 pela [`217`](../217-comunicacao-e-atendimento-da-convocacao/spec.md), que vigora
  com a implementação dela; o texto acima é a redação anterior.)* Conta também como resposta o recebimento
  presencial registrado (FR-12066).
- **FR-11502**: MUST NOT contar como envio nesta chamada: o documento aproveitado da inscrição ou de
  outra chamada; o requerimento em rascunho; e a consulta à página.
- **FR-11503**: A pessoa *devia* algo quando há, nesta chamada, ao menos um: documento obrigatório sem
  condição ainda não apresentado; documento obrigatório conferido como pendente; ou Requerimento pedido
  **na convocação** e não enviado.
- **FR-11504**: Quando a lista de documentos da chamada está incompleta diante do que o Edital pede (a
  condição da FR-4401), e nada foi enviado, a situação MUST ser *não dá para saber*.
- **FR-11505**: A chamada MUST ser lida com as correções dela: o enviado antes da correção continua
  contando.
- **FR-11506**: O lote, o desfecho individual, o passo da chamada, o índice da convocação e as
  providências MUST ler a mesma derivação, para que nenhuma tela diga o que o ato recusa.
- **FR-11507**: Quando a pessoa nada enviou nesta chamada, a situação MUST ser *à espera da comissão* se
  houver documento **aproveitado** ainda sem conferência, mesmo que ela deva outro item; ou se o único item
  em aberto for documento **condicional** ainda não conferido, ou "não se aplica" registrado sem condição
  publicada (FR-4470 da `131`), que é conferência a refazer.

  **Acréscimo da `214` (2026-12-23, Entrega C).** Onde a derivação concluiria que a pessoa *não respondeu*, a convocação com orientação de atender por outro meio resulta
  *não dá para saber*, fora do lote (FR-11879 da `214`). As outras situações não mudam. Com *Nada a fazer*, a situação é nova, **nada a
  atender** (FR-11882).

- **FR-11508**: Quando a pessoa nada enviou nesta chamada, nada está em aberto e ao menos uma exigência
  obrigatória foi satisfeita, por aproveitamento ou por requerimento já enviado, a situação MUST ser
  *exigências já atendidas*. Sem exigência obrigatória nenhuma, *nada exigido pelo sistema*.

### B. O lote do não atendimento

- **FR-11510**: O lote do não atendimento MUST alcançar só as convocações que já alcança hoje
  (vencimento decorrido, sem desfecho e sem renúncia à espera) **e** cuja situação é *não enviou nada, e
  devia*. O vencimento é condição do lote, e MUST NOT ser a prova dele (D-002).
- **FR-11511**: A prévia MUST dizer quantas convocações vencidas ficaram de fora por cada razão:
  *enviou documento ou requerimento*; *à espera da comissão*; *exigências já atendidas*; *nada exigido
  pelo sistema*; *lista de documentos incompleta*. As razões que já existem MUST continuar.
- **FR-11512**: Cada pessoa alcançada MUST aparecer na prévia com o que lhe foi pedido e não chegou:
  quantos documentos obrigatórios e, quando for o caso, o Requerimento, com a indicação de que foi
  começado e não enviado.
- **FR-11513**: As pessoas vencidas que ficaram de fora MUST ser alcançáveis a partir da seção, cada uma
  no próprio cartão. Sem ninguém alcançado e com alguém de fora, a seção MUST aparecer sem o botão.

  > **Emendado pela `216` (FR-12103, FR-12141, 23/12/2026; vigora com a implementação
  > dela):** as vencidas que ficam de fora estão no grupo
  > *decidir uma a uma*, cada uma com a página dela, e a conferência do lote leva a elas por razão. Sem
  > ninguém alcançado, o grupo *sem nenhum envio* diz isso, sem botão. A
  > redação acima fica preservada, e é a que vale até lá.

- **FR-11514**: A confirmação MUST recalcular a situação de cada pessoa sob as mesmas travas que o envio
  de documento e o envio do requerimento tomam. Divergência entre o alcance confirmado e o recalculado
  MUST recusar o gesto inteiro sem gravar nada.
- **FR-11515**: O fundamento derivado do lote MUST dizer que nenhum documento nem requerimento pedido foi
  enviado pelo sistema até o vencimento, além do que já diz.
- **FR-11516**: O registro de cada desfecho na trilha MUST guardar a situação da resposta que o permitiu.
- **FR-11517** *(acrescentado em 23/12/2026, pela análise de consistência)*: Antes do botão do lote, a tela
  MUST dizer que o GPS só conhece o que foi enviado por ele, e MUST mandar conferir o que o Edital recebe
  por outro canal. É aviso, e não trava: o sistema não sabe por onde cada documento se entrega.
- **FR-11518** *(acrescentado em 23/12/2026, depois do merge, pela
  [auditoria do lote](../../doc/auditoria-nao-atendimento-em-lote-2026-12-23.md), por decisão do usuário)*: O
  registro em lote MUST passar por uma conferência antes do ato, **com ou sem complemento digitado**, e nenhum
  pedido MUST gravar desfecho sem trazer o resumo da conferência que o mostrou. A conferência MUST dizer quem é
  alcançado, o texto que cada pessoa lerá, que não há como desfazer pela tela e o aviso da FR-11517, antes do
  botão que registra. Pedi-la MUST NOT gravar desfecho, efeito nem trilha. *Por que:* sem complemento, o primeiro
  clique gravava; na cópia do cenário dos 100, foram 15 desfechos irreversíveis. É a regra que a `140` deu ao
  gesto dos titulares (FR-4800).

  > **Emendado pela `216` (FR-12140 a FR-12149, 23/12/2026; vigora com a implementação
  > dela):** a conferência passa a página própria, com a lista
  > inteira ao lado do botão, e abri-la não guarda nada, nem na sessão. A garantia é a mesma. A
  > redação acima fica preservada, e é a que vale até lá.

### C. A decisão individual de quem está fora do lote

- **FR-11520**: O não atendimento individual MUST ser recusado, sem gravar nada, quando a situação é
  *enviou algo*, *à espera da comissão* ou *exigências já atendidas*. Nenhuma ciência, confirmação ou texto
  MUST dispensar a recusa (D-005; Q-4). Vale para o desfecho raiz e para o que sucede outro.

  **Acréscimo da `214` (2026-12-23, Entrega C).** A situação *nada a atender* também recusa o não atendimento, em lote e um a um.
  *(Emendada em 2026-12-23 pela [`217`](../217-comunicacao-e-atendimento-da-convocacao/spec.md), que vigora
  com a implementação dela; o texto acima é a redação anterior.)* Recusa também em *nada a atender*, a
  situação do Edital que declara *Nada a fazer* (FR-12055).

- **FR-11521**: A recusa, e a nota do seletor, MUST dizer o que a pessoa fez e qual decisão descreve o
  caso: conferir, aceitar ou indeferir.
- **FR-11522**: O não atendimento individual de convocação em *nada exigido pelo sistema* ou *não dá para
  saber* MUST exigir, além do fundamento, a declaração de que os outros canais foram verificados, numa
  marca que nasce desmarcada. A situação MUST ser relida sob a trava do ato.
  *(Emendada em 2026-12-23 pela [`217`](../217-comunicacao-e-atendimento-da-convocacao/spec.md), que vigora
  com a implementação dela; o texto acima é a redação anterior.)* *Não dá para saber* inclui a entrega pessoal
  e o outro canal sem registro (FR-12054).
- **FR-11523**: A situação da resposta, e a declaração quando houver, MUST ficar na trilha do não
  atendimento e do indeferimento.
- **FR-11524**: O indeferimento pelas pendências (FR-5800) MUST tratar o Requerimento pedido na convocação
  como trata um documento obrigatório: enviado, é resposta da pessoa; não enviado depois do vencimento,
  entra no fundamento pré-redigido de quem respondeu com falta.
- **FR-11525**: Na chamada vencida de quem enviou algo, a tela MUST nomear o caso: **entrega incompleta**,
  quando falta item obrigatório ou o Requerimento; **documentação desconforme**, quando há item conferido
  como pendente; ou as duas. O fundamento pré-redigido MUST dizer, item a item, se não foi apresentado no
  prazo ou por que não atende.

### D. O aceite e a regularização

- **FR-11530**: O aceite e a regularização MUST ser recusados quando o Edital exige o Requerimento de
  Matrícula e o vigente da pessoa não está enviado, **independentemente da situação dos documentos**. A
  recusa MUST nomear o Requerimento, MUST NOT gravar nada e MUST ter código próprio.
- **FR-11531**: A regra MUST usar a mesma leitura do requerimento que a exportação de matrícula usa, para
  que quem é aceito nunca seja recusado lá por esse motivo.
- **FR-11532**: A regra MUST valer para o desfecho que abre a chamada decidida e para o que sucede outro.
- **FR-11533**: Nenhuma ciência, permissão ou configuração MUST dispensar a regra (D-006).
- **FR-11534**: Num Edital que não exige o Requerimento, nada MUST mudar.
- **FR-11535**: A leitura do requerimento MUST acontecer sob as travas do ato, de modo que um envio
  concorrente seja visto ou espere.
- **FR-11536**: A tela da convocação e a página de documentos da pessoa MUST mostrar a situação do
  Requerimento, na chamada sem desfecho, quando o Edital o exige: *não começado*, *começado e não enviado* ou *enviado em ‹data›*. O
  rascunho MUST ser visível à comissão e MUST NOT ser tratado como enviado (Q-3).
- **FR-11537**: A chamada MUST ser dita *pronta para o desfecho* só com os documentos obrigatórios
  conferidos **e** o Requerimento exigido enviado. Sem documento a conferir e com o Requerimento enviado
  **nesta chamada**, ela MUST ser dita pronta: o enviado em outra chamada atende, e não é resposta a esta.
- **FR-11538**: Depois do vencimento, a recusa e a nota do seletor MUST dizer que o prazo só reabre
  corrigindo a convocação.

### E. Os casos anteriores

- **FR-11540**: Um comando de leitura MUST listar, nos Processos em andamento, (a) os aceites e
  regularizações vigentes sem Requerimento enviado em Edital que o exige e (b) os não atendimentos
  vigentes de quem havia enviado algo na chamada **até o registro dele**, com a contagem de cada grupo
  (D-007).
- **FR-11541**: O comando MUST NOT gravar, corrigir nem sugerir correção, e MUST NOT imprimir nome, CPF
  nem e-mail: o protocolo basta para achar a pessoa na tela.
- **FR-11542**: Nenhum desfecho anterior MUST ser alterado, sucedido ou reinterpretado por esta entrega.

### F. As providências e a tela da convocação

- **FR-11550**: As providências da convocação MUST ser emitidas nesta ordem: comunicar; registrar
  renúncia; **conferir documentos**; registrar o desfecho das prontas; **decidir, uma a uma, as
  vencidas**; registrar o não atendimento; e as demais, como hoje. A ordem de "Minhas atividades" entre
  Editais e pelos prazos não muda (FR-9833).
- **FR-11551**: A providência do não atendimento MUST contar só as convocações que o lote alcança, e
  MUST dizer que nada foi enviado por elas.
- **FR-11552**: MUST existir a providência de decidir individualmente as convocações vencidas que estão
  fora do lote e que não têm documento a conferir nem estão prontas para o desfecho. Ela é de quem
  conduz e leva às chamadas.
- **FR-11553**: Cada convocação vencida sem desfecho nem renúncia MUST ser contada em exatamente uma
  providência.
- **FR-11554**: A espera pelo candidato MUST contar só convocação com o prazo em curso.
- **FR-11555**: Na chamada vencida com documento a conferir, o passo MUST ser conferir, com a data do
  vencimento. Nas demais vencidas, o passo MUST descrever a situação da resposta, e MUST apontar o não
  atendimento só a quem não enviou nada, e devia.
- **FR-11556**: No índice da convocação, as vencidas MUST aparecer separadas: as que nada enviaram e as
  que pedem decisão individual. A pendência e a espera de documentos de chamada vencida MUST NOT ser
  ditas "aguardando o candidato".
- **FR-11557**: Quem conduz e não confere MUST ver que há documentos por conferir antes do não
  atendimento, com o papel de quem confere.
- **FR-11558**: As leituras acrescentadas MUST custar um número fixo de consultas por recorte, qualquer
  que seja o número de convocações.

### G. O rascunho da inscrição

- **FR-11560**: No rascunho e na revisão da inscrição, o arquivo anexado MUST ser dito **anexado**, e
  MUST NOT ser dito *enviado*, no resumo, na contagem, na linha de cada arquivo, no botão e na falta.
- **FR-11561**: Enquanto a inscrição não foi enviada e ainda pode ser, a tela MUST dizer em destaque, ao
  lado da situação dos documentos, que a inscrição **ainda não foi enviada**, com todos anexados ou não.
- **FR-11562**: Fechado o envio, a tela MUST dizer que a inscrição não foi enviada e MUST NOT mostrar os
  documentos com sinal de conclusão.
- **FR-11563**: A inscrição enviada, o comprovante dela, o Requerimento e os documentos da convocação
  MUST continuar com "enviado": lá, o envio aconteceu.

### H. O que não muda

- **FR-11570**: O decurso do prazo MUST continuar sem produzir desfecho sozinho (FR-274), e nenhum
  documento recebido MUST ser alterado, excluído ou conferido por esta entrega.
- **FR-11571**: Nenhum papel, permissão nem chave de configuração novos MUST ser criados.

### Diretrizes de texto e de tela

- **UX-3100** — **A prévia diz o fato.** *"14 convocações venceram sem que a pessoa enviasse nada do que
  foi pedido."*, e não *"tiveram o vencimento decorrido sem desfecho"*.
- **UX-3101** — **Quem ficou de fora tem caminho.** *"83 convocações vencidas ficam de fora: enviaram
  documento ou requerimento, e a decisão é uma a uma."*, com o link para elas.
- **UX-3102** — **O Requerimento tem linha própria no cartão**, junto dos documentos, e não dentro do
  passo.
- **UX-3103** — **Os três casos têm três nomes**, e nenhum serve pelo outro: *não atendimento* é não ter
  respondido; *entrega incompleta*, ter respondido em parte; *documentação desconforme*, ter enviado o que
  não atende. A declaração do FR-11522 é uma frase inteira: *"Verifiquei os outros canais, e esta pessoa não
  atendeu à convocação."*
- **UX-3104** — **"Anexado" e "ainda não foi enviada" na mesma leitura**: em 375 px, as duas informações
  cabem sem rolagem.
- **UX-3105** — **A providência diz por que é individual**: *"enviaram parte do que foi pedido, ou o
  sistema não tem como saber se atenderam"*.

### Key Entities

- **Situação da resposta** (nova, derivada): o que a pessoa fez nesta chamada diante do que lhe foi
  pedido. Não é gravada; a trilha guarda a que valia no ato.
- **Chamada** (existente, `019`, `115`): a convocação e as correções dela.
- **Desfecho da convocação** (existente, `019`): continua um registro por pessoa, append-only.
- **Requerimento de Matrícula** (existente, `029`): vigente é o que ninguém sucedeu; enviado ou rascunho.

## Success Criteria *(mandatory)*

- **SC-5300**: No cenário da auditoria (100 convocados, 97 vencidos), o lote alcança 14 pessoas, as que
  nada enviaram, e nenhuma das 83 que enviaram algo.
- **SC-5301**: Nenhuma combinação de documentos, desfecho e ordem de atos produz aceite ou regularização
  sem o Requerimento enviado, em Edital que o exige.
- **SC-5302**: A planilha de matrícula nunca é recusada por falta de Requerimento de uma pessoa aceita
  depois desta entrega.
- **SC-5303**: No mesmo cenário, a soma das convocações vencidas nas providências é 97, sem repetição, e
  a conferência aparece antes do não atendimento.
- **SC-5304**: No rascunho e na revisão da inscrição, nenhuma frase diz que um arquivo anexado foi
  enviado.
- **SC-5305**: A prévia do lote e o andamento custam o mesmo número de consultas com 3 e com 100
  convocações.
- **SC-5306** *(com pessoas)*: diante do rascunho completo, cinco de cinco pessoas que não conhecem o
  sistema respondem que a inscrição ainda não foi enviada.

- **SC-5307**: Nenhuma sequência de telas ou de comandos registra não atendimento de quem enviou documento
  ou requerimento na chamada, ou já satisfez tudo o que foi exigido.

## O que esta spec revê nas anteriores

As emendas foram escritas nas próprias specs, com a redação anterior preservada, e **vigoram com a
implementação da `211`**.

| Spec | Requisito | O que muda |
|---|---|---|
| `050` | FR-878 | o alcance do lote passa a exigir a situação da resposta |
| `115` | FR-3592, FR-3593 | o aceite deixa de depender só dos documentos |
| `152` | FR-5800, FR-5809, FR-5835 | o requerimento conta como resposta e como falta; o não atendimento só é oferecido a quem não respondeu |
| `127` | FR-4073, FR-4075 | a ordem e a repartição das vencidas |
| `143` | FR-5001, FR-5011 | o índice separa as vencidas; a conferência precede o desfecho |

A `196` (FR-9833) não muda: a ordem entre linhas continua a dela, e o que muda é a ordem de emissão que
ela já usa no desempate. A `031` (FR-435) não muda: a recusa da planilha continua, e deixa de ter essa
causa entre os aceitos.

## Perguntas ao usuário, respondidas em 23/12/2026

| # | Pergunta | Resposta | Onde está |
|---|---|---|---|
| Q-1 | Há desfecho anterior sem lastro? | Verificar com leitura; havendo, propor regularização auditável | FR-11540 a FR-11542, D-007 |
| Q-2 | A convocação que nada pede pelo sistema sai do lote? | Sai | FR-11508, FR-11510 |
| Q-3 | Requerimento em rascunho conta como resposta? | Não, e continua visível à comissão | FR-11502, FR-11512, FR-11536 |
| Q-4 | O não atendimento individual de quem enviou algo? | Não cabe. A decisão é fundamentada e distingue os três casos | FR-11520 a FR-11525 |
| Q-5 | Parte aproveitada e o resto não enviado entra? | Entra, se restar obrigação e não houver outra submissão; satisfeito tudo, não | FR-11503, FR-11507, FR-11508 |
| Q-6 | Tela para rever um não atendimento indevido? | Sim, em spec independente | `212` |

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim. Quem conduz a convocação passa a decidir uma a uma as
   convocações vencidas de quem enviou algo ou de quem nada devia pelo sistema. Antes, um clique as
   encerrava. No cenário da auditoria são 83 decisões; as que tiverem documentos conformes são aceites,
   que já eram individuais.
2. **Gera pendência para Minhas atividades?** Sim, na natureza Convocação, que já existe: "Decidir, uma a
   uma, N convocações vencidas", de quem conduz. A matriz de cobertura da `196` ganha a linha do ato, e a
   linha do não atendimento muda de texto.
3. **Altera um fluxo existente?** Sim. A seção do não atendimento mostra menos gente e diz o porquê; o
   aceite some do seletor enquanto faltar o Requerimento, e o não atendimento, quando a pessoa respondeu; a conferência sobe na lista de trabalho; o
   rascunho troca "enviado" por "anexado".
4. **Muda tutorial ou ajuda contextual?** Sim. O guia da convocação, na parte dos vencidos e do
   desfecho, a Visão do Sistema e o "Entenda o ato" da convocação. Uma nota nas Novidades anuncia a
   mudança depois do merge.
5. **Pede procedimento novo?** Sim, um: rodar o inventário em homologação e antes de abrir produção. Fica
   no [quickstart](quickstart.md) e no `AGENTS.md`.

## Assumptions

- **Não há produção nem acervo a preservar**, conforme o usuário em 22/12/2026 (Q-1).
- **O momento do Requerimento não muda por Retificação**: é declaração não retificável. Por isso a versão
  que a chamada citou responde se ele é exigido.
- **A equipe tem duas ou três pessoas**, com papéis acumulados: a mesma pessoa verá a conferência e o não
  atendimento na mesma lista, e a ordem é o que a orienta.
- **O Edital pode pedir coisa fora do sistema.** O GPS não sabe disso, e por isso a decisão individual
  nunca é bloqueada só pela falta de registro de envio.
