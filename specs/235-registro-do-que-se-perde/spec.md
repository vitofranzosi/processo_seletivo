# Feature Specification: O registro do que hoje se perde

**Feature Branch**: `claude/gps-support-journey-41ad2a`, sobre a `main` em `c159426f8`

**Created**: 2026-12-28

**Status**: Aprovada em 28/12/2026, com os ajustes da seção *Clarifications*

**Input**: a [auditoria de suporte](../../doc/auditoria-suporte-ao-usuario-2026-12-28.md) de 28/12/2026 mostrou que parte do que acontece
com o candidato não fica registrada em lugar nenhum. O usuário aprovou a proposta no mesmo dia, com a condição de que não vire sistema de
chamados: o candidato escreve para o e-mail do Edital, e a equipe consulta o GPS para responder.

> **Faixa de identificadores.** Abre em **FR-13700** e **SC-7100**. O teto medido em 28/12/2026, em todas as worktrees da máquina, era o
> requisito treze mil seiscentos e trinta e três e o critério sete mil e dez. Não define diretrizes de interface: a única tela que muda é a
> página de erro.

## Por que esta feature existe

Uma tela se constrói depois; um fato que não foi gravado não volta. Reproduzido em execução na auditoria:

- **A tentativa recusada some.** Uma candidata fictícia fez onze gestos; seis foram recusados, dois deles tentativas de envio, e nenhum ficou
  na trilha, no banco ou no log. *"Tentei enviar antes do prazo"* não se confirma nem se desmente.
- **O pedido de código some na madrugada seguinte.** E o pedido barrado por limite nunca chega ao banco.
- **O erro do sistema não tem nome.** A página não mostra código nem horário, e a linha do erro no log sai sem o identificador da requisição.
- **Quatro mensagens ao candidato saem sem deixar marca**: mudança no acesso à conta, aviso de cancelamento, recibo da renúncia e renúncia
  tornada sem efeito.
- **Mudanças na conta não deixam rastro**: trocar o e-mail principal, corrigir nome, CPF ou nascimento, juntar uma conta antiga.

### O que ela desbloqueia

Esta feature é quase toda interna, e a Constituição pede que isso se diga (princípio VI). Ela desbloqueia o **Apoio ao atendimento**, a
tela em que quem lê o e-mail do Edital procura a pessoa e vê o que aconteceu. A tela é a spec seguinte e lê o que esta grava. O que já muda
para alguém nesta entrega é a página de erro, que passa a dar ao candidato um código para citar no e-mail.

### As palavras desta spec

| Palavra | O que quer dizer |
|---|---|
| **Tentativa não concluída** | Um ato que o candidato mandou fazer e o GPS recusou, ou não concluiu por falha própria |
| **Recusa** | A tentativa que uma regra impediu: prazo, documento faltando, arquivo inválido |
| **Falha** | A tentativa que o sistema não conseguiu processar |
| **Registro de envio** | O que se sabe de uma mensagem que o GPS tentou enviar: para quem, quando e o que o servidor de correio respondeu |
| **Código de referência** | O código curto que a página de erro mostra, e que leva à linha do log |
| **Endereço sem conta** | Um e-mail que pediu código e nunca o usou |

## Clarifications

### Session 2026-12-28

- **Prazos.** Um ano para os registros novos e 30 dias para o pedido de código de endereço que nunca concluiu a autenticação. São referência inicial: **configuráveis**, com descarte automático, e
  sujeitos à validação institucional. A trilha e os atos do certame seguem a regra que já têm. A validade do código e a guarda do segredo dele não aumentam.
- **Produção.** Implementa-se já, para gravar desde o primeiro dia de produção. O dossiê de dados ([dados-pessoais.md](dados-pessoais.md)) serve à avaliação do encarregado, em paralelo ao desenvolvimento e antes da ativação.
- **Nomes.** A tela é **Apoio ao atendimento**, porque também servirá a dúvidas da equipe. O identificador das páginas de erro é **código de referência**.
- **Recuperação de acesso.** Frente independente, que não bloqueia esta.

### Session 2026-12-29

- **Prazo do endereço sem conta.** Passa de 30 para **60 dias**, por decisão do usuário; o de um ano fica como está. Os textos das telas leem o prazo configurado. A validade do código e a guarda do segredo dele não mudam.
- **Continuidade.** A tela vem logo em seguida, na spec seguinte.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — A tentativa recusada fica registrada (Priority: P1)

Joana clica em enviar às 16h58, e falta um documento. Ela corrige, volta às 17h01, e o prazo acabou. No recurso, a comissão precisa saber se
ela tentou antes do encerramento, e por que não conseguiu.

**Why this priority**: é a única prova possível, e a informação mais cara de perder num certame.

**Independent Test**: provocar cada recusa pelo portal e conferir que há um registro com instante, ato e motivo, e que a tela não mudou.

**Acceptance Scenarios**:

1. **Given** uma inscrição em rascunho sem o documento exigido, **When** a pessoa manda enviar, **Then** a tela diz o que falta, como hoje,
   **and** fica registrada uma tentativa não concluída, com o instante em que o pedido chegou, o ato, o motivo e o que faltava.
2. **Given** um arquivo que não é PDF, ou acima do limite, **When** a pessoa o anexa, **Then** o registro traz o requisito, o motivo e o
   tamanho, **and** não traz o nome nem o conteúdo do arquivo.
3. **Given** o período encerrado, **When** a pessoa manda abrir ou enviar uma inscrição, **Then** a recusa fica registrada com o instante.
4. **Given** uma falha ao gravar o registro, **When** a pessoa pratica o ato, **Then** ela recebe a mesma resposta que receberia sem a falha.

---

### User Story 2 — O pedido de código dura mais que uma noite (Priority: P1)

Maria escreve na terça: *"pedi o código ontem e não chegou"*. O pedido de segunda ainda está lá: o endereço, a hora, o que o servidor de
correio respondeu, e se o código foi usado.

**Why this priority**: é a pergunta mais provável do primeiro dia, e hoje não tem resposta depois das 03h30.

**Independent Test**: pedir um código, rodar a limpeza com o relógio um dia adiante e conferir que o pedido permanece, sem o resumo do código.

**Acceptance Scenarios**:

1. **Given** um pedido de código de ontem, **When** a limpeza diária roda, **Then** o pedido permanece, com endereço, instante, resultado do
   envio, tentativas e uso, **and** o que serviria para conferir o código foi apagado.
2. **Given** um endereço que já esgotou os pedidos da hora, **When** pede outro, **Then** fica registrada uma tentativa não concluída, com o
   endereço e qual limite a barrou, **and** esse registro não conta para limite nenhum.
3. **Given** o servidor de correio recusa o endereço em definitivo, **When** o código é enviado, **Then** o registro de envio diz isso, com o
   código da resposta.
4. **Given** qualquer dos casos acima, **When** a pessoa olha a tela, **Then** ela lê exatamente o que lê hoje.

---

### User Story 3 — O erro tem um código que o candidato cita (Priority: P1)

Joana clica em enviar às 16h58 e o sistema falha. A página mostra um código e o horário. Ela os copia no e-mail ao contato do Edital, e a
equipe acha a falha sem procurar por aproximação.

**Why this priority**: sem o código, um erro relatado não se liga a linha nenhuma do log.

**Independent Test**: provocar uma falha com o banco no ar e outra com ele fora, e achar as duas no log pelo código da página.

**Acceptance Scenarios**:

1. **Given** uma falha interna, **When** a página de erro aparece, **Then** ela mostra o código de referência e o horário, **and** a linha do erro
   no log traz o mesmo código e o identificador da requisição.
2. **Given** o banco fora do ar, **When** a falha acontece, **Then** a página e o log trazem o código do mesmo jeito.
3. **Given** a falha aconteceu num ato do candidato e o banco responde, **When** se procura o registro, **Then** há uma tentativa não
   concluída por falha, com o ato e a pessoa.
4. **Given** um prazo prestes a acabar, **When** a página de erro aparece, **Then** ela não manda esperar: diz para tentar de novo agora se o
   prazo está acabando.

---

### User Story 4 — Toda mensagem ao candidato deixa registro (Priority: P2)

Bernardo renunciou à vaga e diz que não recebeu o recibo. O GPS sabe que tentou enviá-lo, para qual endereço, e o que o servidor respondeu.

**Why this priority**: as quatro mensagens sem marca acompanham atos sérios, dois deles irreversíveis; os avisos, que são a maioria, já têm registro completo.

**Independent Test**: provocar cada mensagem que sai na hora, com o correio aceitando, recusando e fora do ar, e conferir os três registros.

**Acceptance Scenarios**:

1. **Given** cada mensagem ao candidato que sai fora da fila de avisos, **When** o servidor a aceita, a recusa ou não responde, **Then** há um
   registro de envio com o tipo da mensagem, o endereço, o instante e o resultado.
2. **Given** um aviso da fila, **When** ele é enviado, **Then** o registro dele continua sendo o da fila, sem cópia, **and** a tentativa guarda
   o identificador da mensagem.
3. **Given** um registro de envio aceito, **When** alguém o lê, **Then** nada nele afirma que a mensagem foi entregue ou lida.

---

### User Story 5 — As mudanças na conta e nos documentos ficam na trilha (Priority: P2)

Carla trocou o e-mail principal e diz que os avisos vão para o endereço errado. A trilha diz quando ela trocou.

**Why this priority**: explica para onde foram os avisos e se o documento recebido é o último enviado; é acréscimo a eventos que já existem.

**Independent Test**: praticar cada mudança pelo portal e conferir o evento.

**Acceptance Scenarios**:

1. **Given** uma conta com dois e-mails, **When** a pessoa troca o principal, **Then** a trilha ganha um evento, na mesma transação.
2. **Given** um cadastro ainda editável, **When** a pessoa corrige nome, CPF ou nascimento, **Then** o evento diz quais campos mudaram, sem o
   valor antigo nem o novo.
3. **Given** um documento substituído no rascunho, **When** se leem os dois eventos de anexar, **Then** cada um traz o tamanho e o resumo do
   arquivo daquele momento, e se vê qual é o que ficou.

### Edge Cases

- **EC-1** O ato é recusado porque a inscrição não é da pessoa, ou não existe: nada é registrado. Quem monta endereço não enche o registro.
- **EC-2** A pessoa repete a mesma recusa muitas vezes, ou um robô o faz: há um teto por pessoa, ou por endereço, em cada dia. Acima dele, só o log.
- **EC-3** Dois cliques seguidos em enviar: o primeiro conclui, e o segundo leva ao comprovante, como hoje. Nenhuma recusa é inventada.
- **EC-4** O arquivo passa do limite do servidor de entrada, antes da aplicação: não há registro no GPS. A consulta futura tem de dizer que o que não chegou não aparece.
- **EC-5** O processo cai no meio do envio de uma mensagem: o registro fica como indeterminado, e não como aceito nem como falha.
- **EC-6** O endereço sem conta passa a ter conta dentro do prazo: os pedidos dele seguem o prazo de quem tem conta.
- **EC-7** Uma conta vazia é descartada ao retomar a antiga: o evento fica na conta que permanece, com o identificador da descartada.
- **EC-8** A limpeza encontra registro vencido de pessoa com recurso em andamento: o recurso guarda o que precisa por si; o registro sai no prazo.

## Requirements *(mandatory)*

### A. As tentativas não concluídas

- **FR-13700**: O GPS MUST registrar a tentativa não concluída destes atos do candidato: pedir código, abrir a inscrição, enviá-la, anexar e remover documento, cancelar, recorrer, enviar o Requerimento
  de Matrícula, apresentar documento da convocação e renunciar.
- **FR-13701**: O registro MUST trazer o instante em que o pedido chegou, o ato, a pessoa ou o endereço, o Edital e a inscrição quando houver, o motivo por um código estável, se foi recusa ou falha, e o identificador da
  requisição.
- **FR-13702**: Quando a recusa é por item que falta, o registro MUST dizer quais, pelo identificador do requisito. Quando é por arquivo, MUST trazer o requisito e o tamanho.
- **FR-13703**: O registro MUST NOT trazer nome nem conteúdo de arquivo, CPF, telefone, texto de recurso ou qualquer valor que a pessoa digitou.
  O endereço de e-mail só entra no pedido de código, que não tem pessoa a quem se ligar.
- **FR-13704**: O registro MUST sobreviver ao desfazimento do ato recusado, e a falha ao gravá-lo MUST NOT mudar a resposta que a pessoa recebe nem o estado de nada.
- **FR-13705**: Nenhuma tela, texto ou código de resposta do portal MUST mudar por causa do registro. No pedido de código, a tela MUST continuar sem revelar se o endereço tem conta (`FR-021` da `010`).
- **FR-13706**: Recusa por inscrição alheia ou inexistente MUST NOT ser registrada. Cada pessoa, ou endereço, MUST ter no máximo 100 registros por dia; acima disso, o fato vai só ao log.

### B. O pedido de código

- **FR-13710**: O pedido de código encerrado MUST permanecer pelo prazo da `FR-13740`. Isto muda a limpeza de uma hora da `010` e revisa a frase final da `FR-12429` da `222`: o desfecho continua apagado junto com o pedido,
  agora no prazo novo. A `FR-033` da `010` continua valendo, porque o pedido segue descartável.
- **FR-13711**: Na primeira limpeza depois de encerrado, como hoje, o pedido MUST perder o resumo do código e o da origem. O que resta MUST NOT servir para conferir código algum.
- **FR-13712**: Guardar pedidos por mais tempo MUST NOT mudar os limites, a espera entre envios, a reconciliação nem as contagens do diagnóstico do ambiente.
- **FR-13713**: O uso do código de entrar MUST ser o registro da entrada da pessoa no portal. Saída e páginas abertas MUST NOT ser registradas.

### C. O código de referência

- **FR-13720**: Toda página de erro interno, no portal e na gestão, MUST mostrar o código de referência e o horário, em texto que se possa selecionar, sem depender do banco nem da sessão (`FR-12701` da `225`).
- **FR-13721**: O código MUST ter oito caracteres, em dois grupos de quatro, sem os que se confundem na leitura, e MUST ser derivado do identificador da requisição.
- **FR-13722**: Toda linha que a aplicação escreve no log durante uma requisição MUST levar o identificador da requisição. A linha do erro interno MUST levar também o código de referência.
- **FR-13723**: A falha interna MUST gerar tentativa não concluída, com o código de referência, o ato ou a página e a pessoa quando conhecida. O registro MUST NOT abrir conexão com o banco nem atrasar a página: sem
  conexão em uso, a falha fica só no log.
- **FR-13724**: A página MUST dizer para tentar de novo agora se o prazo está acabando, em lugar de "em alguns minutos", e MUST pedir que se informe o código ao contato do Edital. Ela MUST NOT mostrar um endereço, porque não sabe de
  qual Edital a pessoa veio.
- **FR-13725**: A página MUST NOT mostrar a causa técnica.

### D. Os envios de e-mail

- **FR-13730**: Toda mensagem ao candidato que sai fora da fila de avisos MUST deixar registro de envio *(em 29/12/2026, a `239` estendeu a regra às mensagens que não vão a candidato)*: código de acesso, confirmação da inscrição, mudança no acesso à conta, aviso de cancelamento, recibo da renúncia, renúncia tornada sem
  efeito e convocação individual.
- **FR-13731**: O registro MUST trazer o tipo da mensagem, o endereço usado, a pessoa e a inscrição quando houver, o instante, o resultado, o código da resposta do servidor quando houver, e o identificador da mensagem.
- **FR-13732**: O resultado MUST usar as palavras da fila de avisos: aceita, falha temporária, falha definitiva ou indeterminada. O registro MUST nascer antes do envio, como indeterminado. Na confirmação da inscrição, que envia
  dentro da transação que impede a mensagem dupla (`181`), a queda do processo desfaz também o registro.
- **FR-13733**: O registro MUST NOT guardar o assunto, o corpo, o código de acesso nem o texto da resposta do servidor.
- **FR-13734**: Os avisos da fila MUST continuar com o registro que têm, sem cópia. A tentativa de aviso MUST passar a guardar o identificador da mensagem.
- **FR-13735**: Os registros que cada mensagem já tem MUST permanecer: o evento da confirmação na trilha (`181`), a comunicação da convocação (`019`) e o desfecho no pedido de código (`222`). O de envio acrescenta, e não os substitui.
- **FR-13736**: Nenhuma mensagem nova MUST ser enviada, e nenhuma MUST ser reenviada por causa desta feature.

### E. Por quanto tempo

- **FR-13740**: Tentativas não concluídas, pedidos de código e registros de envio MUST ser apagados depois de **365 dias**, e os de endereço que nunca concluiu a autenticação, depois de **60 dias**. Os dois prazos MUST ser
  configuráveis no ambiente, e valor ausente, zero ou negativo MUST NOT desligar o descarte: vale a referência, ou a aplicação recusa subir.
- **FR-13741**: A limpeza diária MUST fazê-lo, como partes próprias, e a falha de uma MUST NOT impedir as outras (`FR-12439` da `222`).
- **FR-13742**: Esses registros MUST NOT ser append-only nem ato do certame. O que é ato continua na trilha, sem prazo.

### F. Os eventos que faltam na trilha

- **FR-13750**: Trocar o e-mail principal, corrigir o cadastro, reconciliar e retomar uma conta MUST gerar evento na trilha, na mesma transação do ato, como já fazem acrescentar e remover e-mail (`FR-089` da `010`).
- **FR-13751**: O evento da correção MUST dizer quais campos mudaram, e MUST NOT trazer valor. Gravar sem mudar nada MUST NOT gerar evento.
- **FR-13752**: Os eventos de anexar e remover documento do rascunho MUST trazer o tamanho e o resumo do arquivo. MUST NOT trazer o nome, que costuma ter dado pessoal.

### G. Quem lê

- **FR-13760**: Esta feature MUST NOT criar tela nem permissão de leitura. Até o Apoio ao atendimento existir, os registros são lidos por quem opera o servidor, e o manual de operação MUST dizer como.

### Key Entities

- **Tentativa não concluída**: o ato, o motivo, o instante e de quem. Tem prazo.
- **Registro de envio**: uma mensagem fora da fila, com endereço e resultado. Tem prazo.
- **Pedido de código**: o que já existe, guardado por mais tempo e com menos dentro.
- **Evento de trilha**: o que já existe, com quatro atos novos e dois eventos mais completos. Não tem prazo.

## Success Criteria *(mandatory)*

- **SC-7100**: Refeito o roteiro da auditoria, as cinco recusas de envio e de anexo da candidata fictícia ficam registradas, contra nenhuma hoje, e as telas são iguais às de antes. O telefone incompleto fica fora, de propósito.
- **SC-7101**: Um pedido de código de até 60 dias é encontrado pelo endereço, com hora, resultado do envio e uso.
- **SC-7102**: Dado o código mostrado na página de erro, a linha do erro é encontrada com uma busca só, com o banco no ar ou fora dele.
- **SC-7103**: Para as sete mensagens que saem fora da fila, nos três desfechos do correio, há 21 registros em 21 envios.
- **SC-7104**: Nenhum registro novo traz nome de arquivo, CPF, telefone, código de acesso ou texto digitado, conferido por teste em todos os atos.
- **SC-7105**: Passado o prazo, a limpeza não deixa registro vencido, e nada da trilha nem do certame é apagado.

## Avaliação de LGPD *(exigida pela Constituição, princípio III)*

- **Finalidade:** responder ao próprio titular e instruir recurso. Não serve a estatística de uso, avaliação de candidato nem divulgação.
- **Dado pessoal novo:** a ligação entre a pessoa e as tentativas dela; e o endereço de quem foi barrado por limite.
- **Dado guardado por mais tempo:** o endereço de quem pediu código. O endereço sem conta pode ser de um terceiro, por erro de digitação: por isso tem o prazo mais curto.
- **Minimização:** nenhum conteúdo, nome de arquivo ou valor digitado (`FR-13703`, `FR-13733`, `FR-13751`); o pedido encerrado perde os resumos (`FR-13711`).
- **Acesso:** nenhum novo nesta feature (`FR-13760`). A tela seguinte define quem lê, e registra cada consulta.
- **Retenção:** a premissa `PC-003` da `010` já exigia política institucional de retenção antes de dados reais. Os prazos daqui precisam caber nela.

## O que depende da instituição

- A avaliação do encarregado de dados sobre finalidade e prazos, antes da ativação em produção. Mudar um prazo é mudar uma variável.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. Ninguém passa a ter tarefa: o registro é automático e a limpeza é a que já roda.
2. **Gera pendência para Minhas atividades?** Não. Nada aqui depende de ação da equipe.
3. **Altera um fluxo existente?** Só a página de erro, que ganha código, horário e outra orientação.
4. **Muda tutorial ou ajuda contextual?** Não. Nenhuma tela citada pelo Guia do GPS muda.
5. **Pede procedimento novo?** Sim: o manual de operação ganha como achar um erro pelo código e como consultar os registros até a tela existir.

## O que esta feature não cobre, deliberadamente

- **A tela do Apoio ao atendimento**, com busca, papel e resposta sugerida. É a spec seguinte.
- **O e-mail de contato por Edital**, que está sendo feito em outra frente. Quando existir, as páginas que sabem o Edital mostram o contato dele; a página de erro não sabe.
- **O que fazer com quem perdeu o e-mail.** É frente própria, em estudo desde 28/12/2026; esta feature só torna o caso visível.
- **A equipe reenviar a confirmação da inscrição.** A `FR-8364` da `181` a reservava à titular; a `236` a reviu.
- **Campo preenchido errado antes de avançar**, como telefone incompleto; **páginas abertas**, cliques e navegação.
- **Entrega, devolução e leitura de e-mail**, que o GPS não tem como saber.
- **Convite da central de captação, mensagem de teste e aviso interno de CPF à equipe**: não vão a candidato.

## Assumptions

- O volume é pequeno: poucas linhas a mais por candidato.
- O identificador da requisição já existe e chega do servidor de entrada; esta feature o leva ao log e à página.
- Não há acervo a preservar: o GPS ainda não está em produção.
