# Feature Specification: Lembretes e notificações da convocação

**Feature Branch**: a criar, depois da `211`

**Created**: 2026-12-23

**Status**: Implementada em 26/12/2026, com Q-LN-1 a Q-LN-6 aprovadas pelo usuário. Fora: SC-5504, que pede
leitores; o aviso da `134` por filtro (US5), que depende da Frente 2; e Q-LN-7. Ver
[rastreabilidade.md](rastreabilidade.md) e as decisões de desenho em [research.md](research.md).

**Input**: a Frente 3 do [roadmap do fluxo documental](../../doc/roadmap-fluxo-documental-2026-12-23.md) e as
diretrizes do usuário de 23/12/2026.

> **Faixa de identificadores.** Esta spec abre em **FR-11700**, **SC-5500** e **UX-3300**, a centena
> seguinte à da `212`.

## Por que esta feature existe

A pessoa convocada recebe uma mensagem no começo do prazo e, depois, nada. Na simulação de 23/12/2026, na
véspera do vencimento, 97 convocações estavam sem resposta e nenhum e-mail saiu. O aviso que existe é de
pendência, por botão, e não alcança quem não enviou nada. Quem entrega tudo não recebe confirmação.

A `211` separa quem respondeu de quem não respondeu. Esta diz às pessoas, a tempo, em qual dos dois lados
elas estão.

### O que já foi decidido pelo usuário (23/12/2026)

- **Lembrete automático**, uma vez, dois dias antes do fim do prazo, só a quem ainda precisa agir.
- **Aviso consolidado** de desconformidades, acionado pela comissão.
- **Comprovante de recebimento** quando a entrega estiver completa, sem confundir com aprovação.
- **Comunicação do desfecho.**
- Tratar prazo alterado, prorrogado e período menor que dois dias.
- Reaproveitar fila, tentativas, histórico e prevenção de duplicidade, e **revalidar a situação no envio**.

### Entregas, cada uma com valor sozinha

| Ordem | Entrega | História | O que é |
|---|---|---|---|
| 1 | Lembrete | US1, US2 | novo |
| 2 | Recebimento da entrega | US3 | novo |
| 3 | Aviso do desfecho | — | **já especificado na `156`**; aqui, só o que a `208` e a `211` mudam nele |
| 4 | Prazo prorrogado | US4 | texto e deduplicação sobre a mensagem que já existe |
| 5 | Desconformidades | US5 | emenda à `134` |

### O que fica fora

SMS e WhatsApp; confirmação de leitura; lembrete a quem tem rascunho de inscrição (Q-LN-5); lembrete à
comissão, que tem "Minhas atividades"; e campanha.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Quem ainda precisa agir é lembrado dois dias antes (Priority: P1)

Dois dias antes do vencimento, quem deve documento, correção ou o Requerimento recebe um e-mail: o que falta,
até quando, e onde. Quem já entregou tudo não recebe nada.

**Why this priority**: é a única entrega que evita a perda da vaga, em vez de explicá-la.

**Independent Test**: um recorte com as situações da `211`, relógio a 48 horas do vencimento, um despacho;
conferir quem recebeu, o que leu e que o segundo despacho não repete ninguém.

**Acceptance Scenarios**:

1. **Given** nada enviado, entrega parcial, pendência a corrigir e requerimento em rascunho, a 48 horas do
   vencimento, **When** o despacho roda, **Then** as quatro pessoas recebem uma mensagem cada, com o que
   falta a cada uma.
2. **Given** tudo enviado, conferido ou não, **When** o despacho roda, **Then** ninguém recebe.
3. **Given** um lembrete enviado, **When** o despacho roda de novo, **Then** nada se repete.
4. **Given** um lembrete na fila, **When** a pessoa completa a entrega antes do envio, **Then** ele é
   interrompido, e o histórico diz por quê.
5. **Given** desfecho, renúncia ou Processo encerrado antes do envio, **When** o despacho roda, **Then** ele é
   interrompido.

---

### User Story 2 - O prazo mudou, e o lembrete acompanha (Priority: P1)

O lembrete é do vencimento, e não da pessoa. Prazo novo tem lembrete novo; prazo curto demais não tem.

**Why this priority**: sem isto, a pessoa receberia uma data errada, o que é pior do que não receber.

**Independent Test**: corrigir a convocação antes e depois do lembrete, e convocar com prazo de um e de três
dias.

**Acceptance Scenarios**:

1. **Given** prazo corrigido antes do lembrete, **When** chega a data antiga, **Then** nada sai; dois dias
   antes da nova, sai.
2. **Given** prazo corrigido depois do lembrete, **When** chegam os dois dias antes da nova data, **Then** sai
   outro, com a data nova.
3. **Given** convocação com prazo menor que dois dias, **When** ela é comunicada, **Then** nenhum lembrete é
   previsto, e a comissão lê isso no cartão.
4. **Given** convocação sem vencimento, **When** o despacho roda, **Then** nenhum lembrete existe.
5. **Given** o despacho parado por um dia, **When** ele volta com o prazo ainda aberto, **Then** o lembrete
   sai atrasado; com o prazo vencido, não sai.

---

### User Story 3 - Quem completou a entrega recebe o comprovante (Priority: P2)

Quando chega o último item que faltava, a pessoa recebe um e-mail com o que foi recebido e quando, dizendo
que **a comissão ainda vai conferir**.

**Why this priority**: tira a dúvida que gera telefonema, e dá à pessoa uma prova. Não evita perda de prazo.

**Independent Test**: enviar um a um os itens de uma chamada e conferir que o e-mail sai só no último;
devolver um como pendente, reenviar e conferir a segunda mensagem.

**Acceptance Scenarios**:

1. **Given** quatro de cinco documentos enviados, **When** o quinto chega e o requerimento já estava enviado,
   **Then** sai uma mensagem, com os cinco e o requerimento.
2. **Given** a mesma entrega sem o requerimento exigido, **When** o quinto documento chega, **Then** nada sai:
   a entrega não está completa.
3. **Given** uma pendência corrigida que completa a entrega de novo, **When** o arquivo chega, **Then** sai
   outro comprovante, com a data nova.
4. **Given** qualquer comprovante, **When** ele é lido, **Then** nenhuma palavra diz aprovado, aceito, conforme
   ou deferido.

---

### User Story 4 - O prazo prorrogado é dito como o mesmo chamado (Priority: P2)

Corrigido o vencimento, a mensagem diz que é a mesma convocação, qual era o prazo, qual é agora, e que o já
enviado continua valendo.

**Why this priority**: a mensagem de hoje se lê como convocação nova, e a pessoa pode enviar tudo outra vez.

**Independent Test**: corrigir a convocação de quem enviou parte e ler a mensagem.

**Acceptance Scenarios**:

1. **Given** uma correção que muda só o vencimento, **When** a comunicação sai, **Then** ela diz os dois
   prazos e que nada precisa ser reenviado.
2. **Given** a prorrogação de várias pessoas num ato (Frente 2), **When** ela é confirmada, **Then** cada
   pessoa recebe uma mensagem só.

---

### User Story 5 - A comissão avisa as desconformidades de quem escolher (Priority: P3)

O gesto da `134` já envia, por pessoa, um e-mail com os documentos pendentes. Passa a dizer também o que não
chegou, e a alcançar as pessoas que a comissão filtrou.

**Why this priority**: o que existe já cobre a maior parte, e o filtro depende da Frente 2.

**Independent Test**: com pendência e item não enviado na mesma pessoa, pedir o aviso e ler um e-mail só.

**Acceptance Scenarios**:

1. **Given** uma pessoa com um documento pendente e outro não enviado, **When** o aviso é pedido, **Then** ela
   recebe uma mensagem com os dois, separados.
2. **Given** lembrete enviado hoje, **When** o aviso é pedido no mesmo dia, **Then** ela fica de fora, com a
   razão.

---

### Edge Cases

- **Só documento condicional falta.** O lembrete o cita com a condição publicada, "se for o seu caso".
- **Só falta a comissão conferir.** Nada: a vez não é da pessoa.
- **Convocação por publicação.** O lembrete sai do mesmo jeito. Ele não é a comunicação oficial, e diz isso.
- **Sem e-mail na conta.** Não sai, e o cartão diz por quê.
- **Vencimento de madrugada ou em fim de semana.** O lembrete segue o dia, e não a hora (Q-LN-2).
- **Avisos desligados na instalação.** Nada sai, e a tela diz que está desligado.
- **Dois envios quase simultâneos do último documento.** Um comprovante só.
- **Entrega completa no último minuto.** O comprovante sai depois do vencimento, e a data do recebimento é a
  do arquivo.

---

## Requirements *(mandatory)*

### A. O lembrete

- **FR-11700**: O sistema MUST enviar, sem gesto humano, **um** lembrete por vencimento a cada pessoa
  convocada que ainda possa e precise agir, dois dias antes do fim do prazo.
- **FR-11701**: Precisa agir quem tem, na chamada, documento obrigatório por enviar, documento pendente por
  corrigir, ou Requerimento pedido e não enviado. A leitura MUST ser a situação da resposta da `211`.
- **FR-11702**: MUST NOT receber: quem é de Edital cancelado; quem nada tem a fazer; quem só espera a comissão; quem tem desfecho,
  renúncia, prazo vencido, prazo não iniciado ou sem vencimento; e quem não tem endereço.
- **FR-11703**: A unidade de repetição MUST ser o **vencimento**: convocação corrigida com outra data é outro
  prazo. A prevenção MUST ser garantida no banco, e não só no comando.
- **FR-11704**: Quando entre a comunicação e o vencimento houver menos de dois dias, MUST NOT haver lembrete.
  *(Acrescida em 26/12/2026, por decisão da coordenação na revisão independente, pela razão da Q-LN-4.)* A
  comunicação do prazo MUST ser de **dia anterior** ao do lembrete, no fuso de Brasília: no mesmo dia, a mensagem
  acabou de chegar. A correção que mantém o vencimento não é comunicação nova do prazo.
- **FR-11705**: Se o despacho não rodou na hora, o lembrete MUST sair enquanto houver prazo útil para agir
  (Q-LN-3) e MUST NOT sair depois do vencimento.
- **FR-11706**: Antes de **cada** tentativa, a situação MUST ser relida. Mudou o que falta, o vencimento ou o
  direito de agir: o aviso MUST ser interrompido com a razão. Ainda precisando agir, ele MUST ser recomposto
  com o que falta agora, sem contar como outro lembrete.
- **FR-11707**: A mensagem MUST dizer o Edital, o que falta pelo nome do documento, o vencimento com dia, mês,
  ano e hora, e o caminho do portal. MUST NOT dizer o motivo da pendência, CPF, classificação, modalidade nem
  documento que a revele, pela regra da `134`.
- **FR-11708**: A mensagem MUST dizer que é lembrete e que não altera o prazo.
- **FR-11709**: O autor registrado MUST ser o sistema, com a regra que o fundamenta; e o histórico de avisos
  MUST mostrá-lo como os outros.
- **FR-11710**: O cartão da chamada MUST dizer a situação do lembrete: previsto para tal dia, enviado,
  interrompido e por quê, ou não previsto e por quê.

### B. O recebimento

- **FR-11720**: Quando a entrega da chamada se completa, o sistema MUST enviar um comprovante de recebimento.
  Completa é: todo obrigatório devido apresentado e o Requerimento exigido enviado.
- **FR-11721**: MUST haver um comprovante por vez que a entrega se completa. Pendência reabre; o reenvio
  completa de novo.
- **FR-11722**: O texto MUST listar o que foi recebido, com data e hora, e dizer que a comissão ainda vai
  conferir. MUST NOT usar aprovado, aceito, conforme, deferido nem regular.
- **FR-11723**: Falha do e-mail MUST NOT desfazer nem impedir o envio do documento.
- **FR-11724**: O mesmo comprovante MUST ficar disponível no portal.

### C. Prazo e desconformidades

- **FR-11730**: A comunicação de convocação corrigida só no vencimento MUST dizer que é a mesma convocação, o
  prazo anterior, o novo, e que o já enviado continua valendo.
- **FR-11731**: O aviso da `134` MUST passar a incluir, separado das pendências, o obrigatório não enviado e o
  Requerimento, e MUST continuar por gesto.
- **FR-11732**: O aviso da `134` e o lembrete MUST dividir o limite de um por pessoa, por chamada, por dia.

### D. O desfecho

- **FR-11740**: O aviso do desfecho MUST seguir a `156`, com três ajustes: não sai da renúncia registrada, que
  já tem recibo (`208`); não diz que a pessoa "não atendeu" sem que o desfecho seja não atendimento (`211`); e
  é interrompido se o registro for revisto (`212`) antes do envio.

### E. O que vale para todas

- **FR-11750**: Nenhuma mensagem desta spec MUST ser o ato oficial, iniciar, suspender ou alterar prazo.
- **FR-11751**: A regra nominal das situações de mensagem (FR-084 da `010`) MUST ser revisada antes da primeira
  linha de código de cada entrega, com a redação anterior preservada e o teste dela atualizado.
- **FR-11752**: As mensagens MUST usar a fila, as tentativas, a interrupção e o histórico da `066`. MUST NOT
  nascer outro mecanismo de envio.
- **FR-11753**: Desligada a chave dos avisos, nada MUST sair, e ligá-la depois MUST NOT criar mensagem de fato
  anterior.

### Diretrizes de texto e de tela

- **UX-3300** — **O assunto diz o que fazer e até quando**: "Faltam documentos da sua convocação: prazo até
  21/12".
- **UX-3301** — **O que falta em lista, primeiro**; o prazo, logo depois; o resto, no portal.
- **UX-3302** — **"Recebemos", e não "está tudo certo".**
- **UX-3303** — **A comissão vê o que o sistema vai fazer sozinho**: "Lembrete previsto para 19/12".

### Key Entities

- **Aviso** (existente, `066`): ganha as origens *lembrete* e *recebimento*.
- **Situação da resposta** (existente, `211`): diz quem precisa agir.

## Success Criteria *(mandatory)*

- **SC-5500**: No cenário dos 100, a 48 horas do vencimento, recebem lembrete exatamente as pessoas que ainda
  devem algo, uma vez cada.
- **SC-5501**: Nenhuma pessoa recebe lembrete com vencimento diferente do vigente no instante do envio.
- **SC-5502**: Cem execuções do despacho produzem o mesmo número de mensagens que uma.
- **SC-5503**: Nenhum comprovante sai de entrega incompleta, e nenhum traz palavra de aprovação.
- **SC-5504** *(com pessoas)*: cinco de cinco leitores do comprovante respondem que ainda falta a comissão
  conferir.

## Perguntas ao usuário

> **Aprovado pelo usuário em 26/12/2026**: as perguntas Q-LN-1 a Q-LN-6 seguem a recomendação escrita ao lado de cada uma. A Q-LN-7, ligar em produção o aviso do desfecho, continua com ele (decisão 18 da `225`); o aviso em si já existe, pela `156`.

| # | Pergunta | Recomendação |
|---|---|---|
| Q-LN-1 | O lembrete nasce ligado em toda instalação? | Sim, atrás da chave que já liga os avisos. É o primeiro e-mail sem gesto humano, e por isso a tela diz antes o que vai sair |
| Q-LN-2 | A que hora ele sai? | Às 9h do segundo dia antes do vencimento. Contar 48 horas exatas mandaria à meia-noite quase sempre |
| Q-LN-3 | Atrasado, até quando ainda vale? | Até 12 horas antes do vencimento |
| Q-LN-4 | Prazo menor que dois dias: nenhum lembrete, ou um na metade? | Nenhum. A convocação acabou de chegar |
| Q-LN-5 | Lembrar também quem tem inscrição em rascunho? | Não nesta spec. É outro público, muito maior, e pede outra decisão sobre dados |
| Q-LN-6 | O comprovante sai a cada vez que a entrega se completa? | Sim. Só na primeira, a pessoa que corrigiu não saberia que a correção chegou |
| Q-LN-7 | O aviso do desfecho espera a validação institucional que a `156` pedia? | É decisão sua: a `156` foi escrita com essa condição |

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não para a comissão: lembrete e comprovante são automáticos. Para
   quem opera o servidor, o temporizador dos avisos passa a importar mais.
2. **Gera pendência para Minhas atividades?** Não.
3. **Altera um fluxo existente?** O cartão da chamada ganha a linha do lembrete; o aviso de pendência passa a
   dizer também o que não chegou.
4. **Muda tutorial ou ajuda contextual?** Sim: o guia da convocação e o da pendência.
5. **Pede procedimento novo?** Conferir, na implantação, que o temporizador dos avisos está ativo e que o
   correio aceita o volume.

## Assumptions

- **A `211` está implementada.** O lembrete depende da leitura dela.
- **O temporizador da `066` roda a cada minuto** em produção. Em desenvolvimento, ninguém o roda.
- **O limite por minuto da `066` basta**: 100 lembretes no mesmo dia saem em poucos minutos.
