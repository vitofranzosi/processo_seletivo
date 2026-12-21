# Feature Specification: Modelos de etapa e mapa do certame na composição do Edital (COMP-2)

**Feature Branch**: `claude/199-modelos-de-etapa-e-mapa-do-certame`, sobre a `main` em `14eaf853`

**Created**: 2026-12-20

**Status**: Especificada e clarificada em 20/12/2026. O usuário respondeu as duas perguntas de produto
(`Q-COMP-1` e `Q-COMP-2`, ver *Clarifications*) e aprovou a D-005 e a FR-10137, e mandou seguir o
fluxo inteiro — plano, tarefas, análise e implementação — sem nova aprovação por fase. As decisões de
interface que a validação com os elaboradores pode mudar continuam **abertas até a sessão**
(`Q-VAL-1` a `Q-VAL-8`): a implementação segue em branch própria, e a validação humana precede a
integração definitiva. **Implementada em 20/12/2026** na branch `claude/199-implementacao-modelos-e-mapa`
([revisão da implementação](revisao-da-implementacao.md)); a sessão com os elaboradores não aconteceu.

**Input**: a **COMP-2** do
[plano de evolução da auditoria de experiência operacional de 17/12/2026](../../doc/auditoria-experiencia-operacional-2026-12-17/plano-de-evolucao.md),
a partir dos protótipos da COMP-1 na **v3**, aprovada pelo usuário em 20/12/2026:
[`prototipos-composicao.html`](../../doc/auditoria-experiencia-operacional-2026-12-17/prototipos-composicao.html),
[`achados-da-composicao.md`](../../doc/auditoria-experiencia-operacional-2026-12-17/achados-da-composicao.md)
e [`roteiro-validacao-composicao.md`](../../doc/auditoria-experiencia-operacional-2026-12-17/roteiro-validacao-composicao.md).
Os três estão no PR #655, só de documentação e ainda sem merge: os links desta spec valem depois
dele.

A quarta decisão do usuário de 17/12, nas palavras dela: *"Prototipar primeiro, com quem elabora
Editais. A receita aproxima a linguagem do GPS da de quem elabora, e não é só atalho de formulário.
Nenhuma taxonomia rígida de Etapas sem necessidade demonstrada."* E as duas exigências que vieram
com a aprovação da v3, em 20/12:

> **O pré-preenchimento é requisito**: o modelo sugere todo valor inicial razoável, e o elaborador o
> muda.
>
> **A confirmação acompanha a configuração**: se uma mudança revela um campo que elimina o candidato
> ou o tira da reserva, ele também pede confirmação.

> **Faixa de identificadores.** Esta spec abre em FR-10100, SC-3900 e UX-1800. O teto medido em
> 20/12/2026 na `main` (`14eaf853`) era o da `198`: requisito dez mil e vinte e oito, SC-3806 e
> UX-1703. A faixa foi reservada na nota compartilhada das sessões irmãs.
>
> **Como esta spec cita outras.** Requisito de outra feature, pelo identificador e pela feature ("a
> FR-7001 da `164`"); decisão de outra feature, pelo assunto, nunca pelo identificador. Os achados da
> COMP-1 se citam como estão no documento deles (`C-1` a `C-17`).

## Por que esta feature existe

A auditoria de 17/12 encontrou a composição da Etapa correta e fria: o cartão tem tudo o que um
Edital real precisa — a COMP-1 montou sete modelos **sem pedir nenhum campo novo** —, mas fala a
língua do GPS. Quem elabora pensa "vai ter uma entrevista", e o cartão pergunta pela forma de
conclusão, pelo caráter, pelo alcance e pelo efeito na reserva, todos em branco ou num padrão que
ninguém escolheu. E, montado o Edital, ninguém o vê de cima: a Revisão mostra as frases do documento
e o que falta para submeter, mas não responde *"do jeito que montei, o certame anda como imagino?"*.

A COMP-1 levou três versões para chegar ao equilíbrio que o usuário aprovou:

- a **v1** preenchia o cartão inteiro, e sugeria até o que elimina candidato;
- a **v2** separou sugestão de decisão e esvaziou o cartão;
- a **v3** recuperou o preenchimento com **três estados** — *sugerido*, *a completar*, *a confirmar*
  —, e só o que elimina alguém ou o tira da reserva fica sem resposta.

Esta spec fixa o que a v3 mostrou, e o que a construção dela exige (C-12, C-14, C-16, C-17).

### O que esta spec cobre, e o que fica fora

**Cobre:**

1. os **sete modelos de etapa** na escolha de "Acrescentar Etapa", e o pré-preenchimento de cada um;
2. os **três estados** no cartão, e a **confirmação que acompanha a configuração** (C-17);
3. **"Novo Evento neste Cronograma"** no Evento da Etapa (C-8), com o mecanismo das publicações
   próprias da `185`;
4. o **mapa do certame** na Revisão, com quem prossegue lido só da `jornada()` da `094` (C-14) e as
   publicações lidas de cada fonte (C-16);
5. a **ajuda contextual** que os modelos pedem, fora do cartão (FR-428 da `030`), e a que o plano de
   evolução previa para a composição: os campos sem explicação, o passo Cronograma e o documento do
   barema.

**Fica fora, como registro e não como escopo** (governança é do usuário; nada daqui vira escopo da
próxima feature sem decisão dele):

| Achado | O que é | Por que fica fora |
|---|---|---|
| C-1 | Nota da banca como média dos examinadores | Lacuna normativa: o GPS não combina notas; é regra de norma, e não de interface |
| C-2 | Sorteio do tema da aula na prova didática | Lacuna funcional: não há campo, e "sorteio" já nomeia outra coisa |
| C-7 | Faixas qualitativas da ficha de entrevista | Lacuna funcional; cabe como texto em "Exigências e observações" e não bloqueia |
| C-13 | Gabarito, recurso contra o gabarito, leitura óptica e local de prova | Lacuna funcional: a prova objetiva do modelo é a que o GPS sabe fazer hoje |
| C-6 | O documento do barema vem de passo posterior (achado A7 da auditoria) | Continua aberto; o modelo de títulos o deixa vazio |
| — | Mapa no Edital publicado, na Retificação ou no portal | O mapa nasce na Revisão da composição; levá-lo adiante é outra decisão |
| — | Modelos criados ou editados por usuário, ou por unidade | O conjunto é do GPS (D-002); curadoria seria outra feature |

## Clarifications

### Session 2026-12-20 (decisões do usuário, depois da spec)

- Q: Onde a falta de resposta a uma decisão crítica impede — ao gravar a Etapa ou ao submeter o
  Edital? (`Q-COMP-1`) → A: **Ao submeter o Edital.** O rascunho continua gravando incompleto, para
  que se possa interromper a elaboração e retomá-la; nenhum valor implícito substitui uma decisão
  ainda não confirmada.
- Q: A Etapa guarda que partiu de um modelo? (`Q-COMP-2`) → A: **Sim, só no rascunho, e só o mínimo**
  para preservar o contexto e as confirmações pendentes. Sem taxonomia de Etapas, e sem levar a origem
  ao domínio da Etapa publicada.
- Q: O campo crítico que some e volta volta sem resposta? (D-005) → A: **Aprovada, quando decorre de
  uma alteração relevante da configuração.** A confirmação se renova quando uma alteração muda o
  contexto da decisão; recarregar a página, ou mudar um campo não relacionado, não a invalida.
- Q: A ajuda contextual da FR-10137 entra? → A: **Aprovada, com as melhorias de ajuda contextual que o
  plano de evolução previa para a COMP-2**: Caráter, Peso, alcance e efeito sem explicação; o passo
  Cronograma sem bloco de ajuda; o documento do barema, que vem de passo posterior.
- Q: O aviso "o sistema não relaciona o Cronograma aos marcos" entra no mapa? → A: **Só se
  corresponder a uma advertência real do GPS.** Corresponde: é a conferência dos prazos de recurso da
  publicação (advertência, e não impedimento), e o mapa a põe nos pontos dos marcos que publicam
  recurso.

### Session 2026-12-21 (decisão do usuário, depois do teste visual)

- Q: O mapa deve dizer que a nota de uma Etapa classificatória que nenhum marco enumera não entra em
  classificação nenhuma? (item 2 de [oportunidades-de-ux.md](oportunidades-de-ux.md)) → A: **Sim,
  como advertência nova da composição** (FR-10148). Ela nasce na validação, e o mapa a recebe como
  recebe as outras; o "MUST NOT acrescentar regra" da FR-10133 continua valendo para o mapa.

### Session 2026-12-20 (`/speckit-clarify`, por decisão informada)

O usuário pediu que o fluxo não parasse para perguntas. As ambiguidades que restavam foram resolvidas
assim, e cada uma pode ser revista:

- Q: O que é "alteração relevante" para cada decisão crítica? → A: a que muda o **contexto** dela
  (FR-10142). Para "Elimina quem ficar abaixo da nota mínima?", a forma de conclusão. Para os dois
  efeitos na reserva, a forma, o alcance, as Modalidades marcadas e o caráter eliminatório. Nome, peso,
  pontuação máxima, Evento, barema e publicações próprias não são relevantes.
- Q: O que o rascunho guarda, exatamente? → A: por Etapa vinda de modelo, **qual modelo** e, para cada
  decisão crítica confirmada, **o contexto em que foi confirmada** (FR-10141). O que está pendente não se
  grava: deriva-se do que a configuração mostra e não foi confirmado no contexto atual.
- Q: Onde a pendência aparece? → A: no aviso acima do cartão, em "O que falta para submeter", como
  impedimento com o caminho até o campo, e no mapa, como *a confirmar* no ponto da Etapa (FR-10143,
  FR-10144).
- Q: A pendência vale para a publicação também? → A: não precisa: o Edital só chega à homologação e
  à publicação depois de submetido, e a submissão já a recusa. A conferência da publicação (`028`)
  continua a mesma.
- Q: O que acontece com o "Elimina?" sem resposta quando o rascunho grava? → A: a Etapa grava como não
  eliminatória — o mesmo valor da caixa desmarcada —, e a pendência impede a submissão; o mapa e o
  cartão o mostram *a confirmar*, nunca como "não elimina".

- Q: A agenda da Etapa precisa do término do Evento, como o protótipo dizia? → A: **Não**, e foi
  corrigido no plano (R-011 da pesquisa): a composição não declara agenda, e a agenda lê o Evento sem
  término como um dia só. A FR-10125 e o caso-limite dizem isso; o mapa não traz o aviso do protótipo.
  A relação das inscrições, o resultado do marco e a convocação para as vagas também não têm data no
  rascunho, e o mapa diz "no ato" em vez de inventá-la (FR-10132).

## Perguntas ao usuário (respondidas em 20/12/2026)

As duas perguntas de produto ficam aqui como foram postas, com as opções que se ofereciam; a resposta
está em *Clarifications*.

### Q-COMP-1 — Onde a falta de resposta impede: ao gravar a Etapa ou ao submeter o Edital?

**Respondida: B, ao submeter o Edital.**

| Opção | O que acontece | O que implica |
|---|---|---|
| A — Ao gravar a Etapa | O passo Etapas recusa gravar enquanto houver campo *a confirmar* sem resposta | Nada novo no rascunho, mas o rascunho deixa de gravar incompleto, e "Salvar e editar o cronograma" trava |
| **B — Ao submeter o Edital** | O rascunho grava com a pergunta sem resposta; ela aparece em "O que falta para submeter" e impede a submissão | Preserva o rascunho incompleto. Exige guardar no rascunho o contexto das confirmações (FR-10141) e uma pendência nova da submissão — a exceção do C-12, item 3, que o usuário aprovou |

### Q-COMP-2 — A Etapa guarda que partiu de um modelo?

**Respondida: B, guarda no rascunho, só o mínimo.**

| Opção | O que acontece | O que implica |
|---|---|---|
| A — Não guarda | Estados e confirmação valem até a primeira gravação | O C-17 vale só na primeira composição |
| **B — Guarda no rascunho** | A Etapa guarda, só no rascunho, o modelo de que partiu e o contexto das confirmações | Registro novo, fora do conteúdo publicado, sem tipo de Etapa |
| C — A confirmação não depende de origem | Todo campo crítico revelado nasce sem resposta em qualquer Etapa | Mudaria os padrões da `164` para todo Edital |

## Perguntas que a validação com a equipe responde

O bloco de 15 minutos com os elaboradores está planejado e **ainda não aconteceu**. Pela decisão 7 do
usuário (validar antes de consolidar decisão de interface que depende de hipótese de comportamento),
as perguntas abaixo **ficam abertas até a sessão**. Cada uma diz o que a observação mudaria, como a
tabela "O que mudaria a ideia" do roteiro. O que esta spec fixa sem elas são os requisitos de
comportamento e de domínio; a forma visual de cada um é provisória.

| # | Pergunta | Se a sessão mostrar… | …muda isto nesta spec |
|---|---|---|---|
| Q-VAL-1 | O modelo paga o que custa? | T2 (com modelo) não sai mais rápida nem mais certa que T1 (em branco) | A User Story 1 perde a prioridade, e o investimento vai para o "Como preencher" e o Guia (achados A1 e A5 da auditoria) |
| Q-VAL-2 | Os nomes dos modelos falam a língua de quem elabora? | A pessoa escolhe "Em branco" em T2 ou T3 com o modelo no painel; ou, no fechamento, cita uma fase que aparece em dois ou mais Editais reais | Os nomes e as descrições da Tabela dos modelos; um modelo novo entra por revisão desta spec |
| Q-VAL-3 | Quanto o modelo sugere, e com que realce? | A pessoa sai de T2 com o peso 1 sugerido, e não com o 2 da tarefa | Quais números a Tabela dos modelos sugere, e a forma visual do estado *sugerido* (UX-1800) |
| Q-VAL-4 | As perguntas a confirmar são lidas? | A pessoa responde pela primeira opção, sem ler; ou as deixa sem resposta e diz que terminou | O texto das perguntas da FR-10111; a segunda observação já não muda o ponto do impedimento, que a Q-COMP-1 fixou na submissão |
| Q-VAL-5 | Qual nome a Etapa da verificação leva? | A pessoa troca "Verificação da autodeclaração" por "Heteroidentificação" | É decisão do usuário (C-3): a linguagem de quem elabora conflita com a advertência da FR-7336 da `171` |
| Q-VAL-6 | "Novo Evento neste Cronograma" é visto onde está? | Em T1, a pessoa sai do cartão para criar o Evento, com a opção à mão | Onde a opção aparece (FR-10120) |
| Q-VAL-7 | O mapa responde às perguntas dele? | A pessoa responde T4a e T4b sem procurar noutra aba; confunde as duas convocações; vê o aviso só depois da pergunta; ou diz que a Simulação do passo Classificação já resolve | Se responde, a User Story 4 segue como está. Se confunde, mudam os nomes das publicações (FR-10132). Se a Simulação basta, avaliar abrir a jornada que já existe a partir da Revisão, em vez de construir o mapa |
| Q-VAL-8 | Quem elabora espera um "tipo" de Etapa? | A pessoa pergunta se a Etapa "continua sendo entrevista" depois de gravada | Nada: registra-se a expectativa, e não se constrói taxonomia (decisão 4; D-001) |

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Quem elabora acrescenta uma Etapa a partir de um modelo, e o cartão abre preenchido (Priority: P1)

A Elaboradora do Edital 7/2027 precisa de uma prova didática: aula de 20 minutos, de 8 a 10 de
fevereiro, nota de 0 a 100, mínimo de 70, peso 2, eliminatória e classificatória. Em "Acrescentar
Etapa", o GPS pergunta como começar e lista sete opções, uma linha cada. Ela escolhe "Prova de
desempenho didático". O cartão abre com o nome, a forma "Com pontuação", a máxima 100, o peso 1 e
"Classificatória" já preenchidos e marcados como sugestão; acima do cartão, um aviso diz o que ela
precisa confirmar (se a prova elimina) e completar (o Evento do Cronograma), cada item com um link até
o campo. Ela troca o peso para 2, responde "Sim" à pergunta da eliminação, informa 70 e grava. A Etapa
gravada é igual a uma que ela tivesse montado em branco com os mesmos valores.

**Why this priority**: é a primeira ideia da COMP-1 e o que aproxima a linguagem do GPS da de quem
elabora (decisão 4). Sem ela, a confirmação e o aviso não têm de onde partir.

**Independent Test**: num Edital em elaboração, acrescentar uma Etapa por cada um dos seis modelos,
conferir os valores de cada cartão contra a Tabela dos modelos, mudar um valor sugerido, gravar e
comparar o conteúdo da Etapa com o de uma Etapa composta em branco com os mesmos valores.

**Acceptance Scenarios**:

1. **Given** um Edital em elaboração no passo Etapas, **When** a pessoa aciona "Acrescentar Etapa",
   **Then** o GPS oferece os seis modelos e "Em branco", fora de qualquer cartão, cada um com nome e
   uma descrição do trabalho em uma linha.
2. **Given** a escolha de um modelo, **When** o cartão abre, **Then** cada campo da Tabela dos modelos
   vem no estado que ela diz — preenchido e marcado como *sugerido*, vazio e marcado *a completar*, ou
   sem resposta e marcado *a confirmar* — e nada foi gravado.
3. **Given** um campo *sugerido*, **When** a pessoa o muda, **Then** o novo valor vale como em
   qualquer campo, sem gesto de desbloqueio.
4. **Given** o cartão aberto por um modelo, **When** a pessoa aciona "Escolher outro modelo" ou
   "Começar em branco", **Then** o cartão inteiro é substituído, sem misturar valores, e o GPS diz
   antes que o que foi digitado nele se perde.
5. **Given** a Etapa gravada a partir de um modelo, **When** se compara o conteúdo dela — no rascunho,
   no documento, na publicação e no resumo canônico — com o de uma Etapa em branco com os mesmos
   valores, **Then** não há diferença.
6. **Given** a escolha de "Em branco", **When** o cartão abre, **Then** é o cartão de hoje, com os
   padrões de hoje, sem estado *sugerido*, *a completar* ou *a confirmar*.

---

### User Story 2 — O que elimina alguém ou o tira da reserva vem sem resposta, também quando aparece depois (Priority: P1)

A mesma Elaboradora escolhe "Heteroidentificação". O cartão abre como "Verificação da
autodeclaração", só para as Modalidades que ela marcar, com 3 pareceres, "Deferido" só por
unanimidade e publicações próprias. As duas perguntas sobre o que acontece com quem tem «Indeferido» e
com quem não comparece vêm **sem nenhuma opção marcada**. Ela responde as duas. Depois, abre a
Entrevista que veio de modelo e troca o alcance de "Todas as inscrições" para "Só as inscrições destas
Modalidades": os efeitos na reserva aparecem, e também vêm sem resposta — não com o padrão do cartão.

**Why this priority**: é a exigência do usuário de 20/12 (C-17). Sem ela, o modelo sugere a decisão
que elimina candidato, ou a deixa para o padrão de um cartão que ninguém leu.

**Independent Test**: para cada modelo, percorrer as mudanças de forma, de alcance e de caráter que
fazem aparecer um campo crítico, e verificar que cada um aparece sem resposta e entra no aviso; e que
a falta de resposta impede a submissão do Edital, e não a gravação do rascunho.

**Acceptance Scenarios**:

1. **Given** um modelo com pontuação, **When** o cartão abre, **Then** a pergunta "Elimina quem ficar
   abaixo da nota mínima?" aparece no lugar da caixa "Eliminatória", sem resposta, e "Não" e "sem
   resposta" são estados distintos.
2. **Given** "Sim" a essa pergunta, **When** a nota mínima está vazia, **Then** a nota mínima entra no
   aviso como parte da mesma confirmação.
3. **Given** o modelo de heteroidentificação, **When** o cartão abre, **Then** o efeito do desfecho
   desfavorável e o efeito do não comparecimento vêm sem opção marcada, e não com o padrão da FR-7001
   e da FR-7004 da `164`.
4. **Given** uma Etapa vinda de modelo com alcance "Todas as inscrições", **When** a pessoa muda para
   "Só as inscrições destas Modalidades", **Then** os efeitos que aparecem vêm sem resposta e entram
   no aviso.
5. **Given** uma Etapa decisória vinda de modelo, **When** a pessoa a troca para "Com pontuação",
   **Then** a pergunta da eliminação aparece sem resposta.
6. **Given** um campo crítico respondido, **When** uma mudança relevante o esconde e outra o faz
   voltar, **Then** ele volta sem resposta (D-005).
7. **Given** um campo crítico sem resposta, **When** a pessoa grava o passo, **Then** o rascunho
   grava; **When** ela tenta submeter o Edital, **Then** o GPS recusa, e "O que falta para submeter"
   aponta o campo. Em nenhum caso o GPS grava a resposta por ela.
8. **Given** o modelo de análise documental, **When** o cartão abre, **Then** a Etapa vem eliminatória
   sem pedir confirmação, porque a Etapa decisória que não elimina não tem Resultado.
9. **Given** uma Etapa vinda de modelo, com os efeitos confirmados, gravada, **When** a pessoa recarrega
   a página, ou muda o nome, o peso ou o Evento, **Then** as respostas continuam confirmadas; **When**
   ela muda as Modalidades do alcance, **Then** os efeitos voltam sem resposta.

---

### User Story 3 — A Etapa ganha o seu Evento sem sair do cartão (Priority: P2)

O período da entrevista, de 2 a 4 de fevereiro, ainda não está no Cronograma. No seletor "Evento do
Cronograma" da Etapa, a Elaboradora escolhe "Novo Evento neste Cronograma", informa início e término e
grava. O Evento aparece no Cronograma na posição da data, com o nome da Etapa, e a Etapa fica
vinculada a ele.

**Why this priority**: o C-8. As publicações próprias já fazem isso desde a `185`; o Evento da Etapa
obrigava a sair para o passo Cronograma, que vem antes, e voltar.

**Independent Test**: criar o Evento de uma Etapa pelo cartão, gravar, e conferir o Cronograma e o
vínculo; repetir com término antes do início e sem início.

**Acceptance Scenarios**:

1. **Given** qualquer Etapa — de modelo ou em branco —, **When** a pessoa abre o seletor do Evento,
   **Then** ele oferece "Novo Evento neste Cronograma", com início e término.
2. **Given** um novo Evento com início válido, **When** o passo grava, **Then** o Evento entra no
   Cronograma na posição da data, com tipo e descrição compostos do nome da Etapa, e a Etapa fica
   vinculada a ele.
3. **Given** um novo Evento sem início, ou com término antes do início, **When** o passo grava,
   **Then** o GPS recusa, nomeia a Etapa, aponta o campo e reexibe o que foi digitado.
4. **Given** uma Etapa com Evento criado pelo cartão, **When** a Etapa é removida ou passa a outro
   Evento, **Then** o Evento continua no Cronograma.

---

### User Story 4 — Na Revisão, quem elabora vê o certame inteiro de cima (Priority: P2)

Antes de submeter, a Elaboradora abre a Revisão. Acima do que falta para submeter, "Como este Edital
vai andar" mostra, para o Perfil TUT, a sequência: Inscrição, análise documental, prova de títulos,
verificação da autodeclaração só para PP, classificação final por lista, convocação para as vagas. Em
cada ponto, três colunas: quem participa, quem prossegue, o que o candidato vê. As seis publicações
aparecem no ponto em que acontecem, com a data. No ponto da verificação, um aviso diz que o Evento do
prazo de recurso não tem término, obrigatório na publicação, com o caminho para corrigir.

**Why this priority**: é a segunda ideia da COMP-1. Responde *"do jeito que montei, o certame anda
como imagino?"*, que a Revisão de hoje não responde. Depende da composição existir, e não dos modelos.

**Independent Test**: compor os três cenários do protótipo (heteroidentificação com três listas;
corte para a entrevista; sorteio com reserva), abrir a Revisão e comparar os pontos, as colunas, as
publicações e os avisos com o protótipo.

**Acceptance Scenarios**:

1. **Given** um Edital em elaboração com Etapas e marcos, **When** a pessoa abre a Revisão, **Then**
   vê um mapa por Perfil, acima de "O que falta para submeter", que continua como hoje.
2. **Given** o mapa, **When** se confere a sequência, **Then** ela é a da `jornada()` da `094` lida sem
   marco selecionado, do mesmo jeito que o andamento da `127` a lê.
3. **Given** uma Etapa restrita com efeito "deixa de concorrer pela reserva", **When** se lê "quem
   prossegue", **Then** o mapa diz que o desfecho desfavorável passa a concorrer só na ampla, e marca a
   passagem entre listas.
4. **Given** um marco que corta e alimenta uma Etapa, **When** se lê o ponto do marco, **Then** o mapa
   diz quantos prosseguem pela regra de corte declarada, que os demais param ali, e marca o corte.
5. **Given** uma pendência ou advertência que já existe na composição, **When** ela pesa num ponto do
   mapa, **Then** aparece nesse ponto, com o caminho para corrigir, e continua também em "O que falta
   para submeter".
6. **Given** um Perfil sem marco, ou uma Etapa sem Evento, **When** o mapa é aberto, **Then** ele mostra
   o que existe e diz, no ponto, o que ainda não foi declarado, sem esconder o Perfil.

---

### User Story 5 — A ajuda dos modelos e dos campos que eles cobram fica no "Como preencher" (Priority: P3)

A Elaboradora não sabe o que o azul quer dizer. Abre "Como preencher estes campos", acima das Etapas,
e encontra a entrada "Modelos de etapa", que explica os três estados e que a Etapa gravada é igual a
qualquer outra. Encontra também o que é Caráter, Peso, alcance e efeito na reserva. Dentro do cartão,
nenhum texto de ajuda.

**Why this priority**: o modelo deixa a pessoa diante de perguntas que ela antes não via; a auditoria
apontou que esses campos não têm explicação. É pequena e não muda comportamento.

**Independent Test**: abrir o bloco recolhido e conferir as entradas; o guardião da FR-428 da `030`
continua verde.

**Acceptance Scenarios**:

1. **Given** o passo Etapas, **When** a pessoa abre "Como preencher estes campos", **Then** encontra as
   entradas "Modelos de etapa", "Caráter", "Peso", "A quem a Etapa se aplica" e "Efeito na reserva".
2. **Given** qualquer cartão, de modelo ou em branco, **When** é aberto, **Then** não há texto de ajuda
   visível dentro dele.

---

### Edge Cases

- **Modelo aplicado e nada gravado.** A pessoa escolhe um modelo e sai do passo sem gravar: nada
  existe, como hoje com o cartão novo.
- **Dois modelos seguidos.** A pessoa escolhe "Entrevista" e depois "Prova didática" antes de gravar: o
  segundo substitui o primeiro por inteiro; nenhum valor do primeiro sobra no cartão.
- **Modelo com pontuação trocado para decisória.** A pergunta da eliminação some; a caixa da decisória
  nasce marcada (a Etapa decisória que não elimina não tem Resultado), sem confirmação.
- **Decisória restrita trocada de volta para "Todas as inscrições".** Os efeitos somem e não se gravam
  (a FR-7002 da `164` proíbe efeito na Etapa que alcança todas).
- **Heteroidentificação sem Modalidade marcada.** O alcance restrito sem Modalidade é o que a
  composição já recusa ou adverte hoje; o modelo só o marca *a completar*.
- **Nome da verificação.** O modelo se chama "Heteroidentificação", e a Etapa abre "Verificação da
  autodeclaração". Se a pessoa usar o termo no nome, a advertência da FR-7336 da `171` continua (Q-VAL-5).
- **Prova de títulos e o documento que comprova.** Os critérios vêm sem documento, porque os
  documentos se cadastram no passo Inscrição, depois (C-6, fora do escopo).
- **Pontuada com mais de uma avaliação por inscrição.** O modelo sugere 1; quem muda para mais cai na
  falta de Resultado de hoje (C-1, fora do escopo).
- **Novo Evento com o nome da Etapa vazio.** A descrição sai só com o tipo; o nome da Etapa é
  obrigatório e a recusa dele já existe.
- **Nome da Etapa mudado depois de criado o Evento.** A descrição composta pelo GPS acompanha o nome
  novo, como nas publicações próprias da `185`; a escrita à mão no Cronograma fica.
- **Etapa com agenda e Evento sem término.** A composição não declara agenda, e a agenda da `167` lê o
  Evento sem término como um dia só. O protótipo avisava "a agenda desta Etapa não poderá ser
  montada": não há essa verificação no GPS, e o mapa não a inventa (D-009).
- **Sorteio com Etapa de habilitação.** O marco vem depois da Etapa, como no andamento da `127`, e não
  no começo, onde a `jornada()` o põe.
- **Etapa decisória que não entra em marco nenhum, marco que não corta, marco que não alimenta Etapa.**
  A `jornada()` tem um tipo de ponto para cada caso (FR-2251 da `094`), e o mapa diz o que acontece ali
  em vez de desenhar uma seta reta.
- **"Quem prossegue" que depende de notas.** O mapa diz a regra em palavras ("quem tirar 60 ou mais"),
  sem número de candidatos; números são da Simulação do passo Classificação.
- **Edital com muitos Perfis.** Um mapa por Perfil; as Etapas, comuns a todos, se repetem em cada um.
- **Edital derivado de Modelo de Edital (`188`).** O banner e os itens a revisar continuam; os modelos
  de etapa valem para a Etapa acrescentada, e não para as que vieram do modelo de Edital.

## Requirements *(mandatory)*

### Functional Requirements

#### A. Modelos de etapa

- **FR-10100**: "Acrescentar Etapa" MUST perguntar, antes de abrir o cartão, como começar, e oferecer
  os seis modelos e "Em branco", uma linha cada, com o nome e uma descrição do trabalho na linguagem de
  quem elabora (Tabela dos modelos). A escolha MUST ficar fora do cartão.
- **FR-10101**: O conjunto de modelos MUST ser fechado e definido pelo GPS: entrevista,
  heteroidentificação, análise documental, análise de títulos, prova objetiva ou escrita, prova de
  desempenho didático e "Em branco". Nenhum usuário o cria ou edita (D-002). Modelo novo, ou valor
  sugerido novo, entra por revisão desta spec.
- **FR-10102**: O modelo MUST NOT criar tipo de Etapa, categoria, campo ou valor no conteúdo normativo.
  A Etapa gravada a partir de um modelo MUST ser idêntica — no rascunho, no documento, na publicação e
  no resumo canônico — à Etapa composta em branco com os mesmos valores (D-001). O contexto que o
  rascunho guarda (FR-10141) MUST ficar fora de tudo o que se submete, homologa e publica.
- **FR-10103**: **O pré-preenchimento é requisito.** O modelo MUST preencher todo campo para o qual a
  Tabela dos modelos traz valor sugerido, e todo valor sugerido MUST ser editável como qualquer campo.
- **FR-10104**: O modelo MUST usar só os campos que o cartão da Etapa já tem. A COMP-1 montou os sete
  sem campo novo, e esta spec não acrescenta nenhum.
- **FR-10105**: Aplicar um modelo MUST NOT gravar nada; a Etapa existe quando o passo grava, como
  hoje. "Escolher outro modelo" e "Começar em branco" MUST substituir o cartão inteiro, e, se a pessoa
  já mudou algum campo, MUST dizer antes que o digitado se perde.
- **FR-10106**: "Em branco" MUST abrir o cartão de hoje, com os padrões de hoje — a decisória nasce
  eliminatória (FR-931 da `051`), e a restrita nasce com os efeitos da FR-7001 e da FR-7004 da `164` —,
  sem nenhum dos três estados, e sem contexto guardado.
- **FR-10107**: O modelo de heteroidentificação MUST abrir a Etapa com o nome "Verificação da
  autodeclaração", e não com o nome do modelo, para não entrar na advertência da FR-7336 da `171`. O nome
  do modelo é de quem elabora, e o candidato não o lê.
- **FR-10108**: Aplicado o modelo, MUST aparecer acima do cartão, fora dos campos, um aviso único com
  duas listas — o que confirmar e o que completar —, cada item com o caminho até o campo, e as ações
  "Escolher outro modelo" e "Começar em branco". O aviso MUST acompanhar o cartão: o item resolvido
  sai, o campo crítico que aparece entra (FR-10113), e o aviso some quando nada resta.
- **FR-10109**: Os modelos MUST estar onde quer que o compositor ofereça "Acrescentar Etapa" a quem
  tem a permissão de elaborar, sem permissão nova.

#### B. Os três estados e a confirmação

- **FR-10110**: Cada campo que o modelo toca MUST estar num de três estados enquanto o Edital está em
  elaboração, e o estado MUST se derivar da configuração e do contexto guardado (FR-10141), de modo que
  recarregar a página não o mude:
  - **sugerido** — valor preenchido pelo modelo, editável;
  - **a completar** — o que o modelo não tem como saber: o Evento da Etapa, as Modalidades do alcance
    restrito e os Eventos das publicações próprias;
  - **a confirmar** — decisão que elimina alguém ou o tira da reserva, que vem **sem resposta**.
- **FR-10111**: Os campos *a confirmar* MUST ser exatamente estes, e só estes (D-003):
  1. na Etapa com pontuação, "Elimina quem ficar abaixo da nota mínima?" — com "Sim", a nota mínima
     passa a fazer parte da mesma confirmação;
  2. na Etapa restrita e eliminatória, o efeito do desfecho desfavorável;
  3. na mesma Etapa, o efeito do não comparecimento.
- **FR-10112**: Na Etapa com pontuação vinda de modelo, a caixa "Eliminatória" MUST dar lugar à
  pergunta Sim/Não, em que "Não" e "sem resposta" são estados distintos (C-12, item 1). Gravada a
  resposta, a Etapa guarda o mesmo valor de caráter que a caixa guardaria.
- **FR-10113**: **A confirmação acompanha a configuração** (C-17, D-004). Enquanto o cartão de uma Etapa
  vinda de modelo é composto, todo campo da FR-10111 que uma mudança de forma, de alcance ou de caráter
  faz aparecer MUST aparecer sem resposta e entrar no aviso — nunca com o padrão da FR-7001 ou da
  FR-7004 da `164`. Vale também depois da gravação, enquanto o Edital estiver em elaboração.
- **FR-10114**: Uma decisão crítica confirmada MUST voltar a pedir confirmação quando uma alteração
  relevante muda o contexto dela (FR-10142), inclusive a que a esconde e a que a faz voltar (D-005).
  Recarregar a página, ou mudar campo não relevante, MUST NOT invalidá-la.
- **FR-10115**: O campo crítico escondido pela configuração MUST NOT se gravar; vale a regra que já
  existe (a FR-7002 da `164`: Etapa que alcança todas as inscrições, ou não eliminatória, não declara
  efeito).
- **FR-10116**: A Etapa decisória vinda de modelo MUST nascer eliminatória **sem** pedir confirmação:
  a decisória que não elimina não tem Resultado, e não há alternativa a confirmar.
- **FR-10117**: O GPS MUST NOT preencher sozinho nenhuma resposta *a confirmar* — nem ao gravar, nem
  ao submeter, nem ao publicar. O rascunho MUST gravar com a decisão sem resposta, e a falta de
  resposta MUST impedir a **submissão do Edital**, apontando o campo (Q-COMP-1).
- **FR-10118**: Os estados *sugerido* e *a completar* MUST NOT acrescentar impedimento nenhum: o que
  falta num campo *a completar* é cobrado pelas regras que já existem, onde já existem (por exemplo, o
  papel da publicação própria sem Evento grava, como a `185` decidiu).
- **FR-10119**: A pendência da FR-10143 MUST ser a única regra nova desta spec, e MUST valer só na
  submissão. As advertências e os impedimentos da publicação (`028`) continuam os mesmos, como a
  FR-9037 da `188` exige para os itens a revisar.

- **FR-10141**: O rascunho MUST guardar, por Etapa vinda de modelo, só duas coisas: **qual modelo** e,
  para cada decisão crítica confirmada, **o contexto em que foi confirmada**. O que está pendente MUST
  NOT se gravar: deriva-se da configuração. O registro MUST NOT entrar no conteúdo que se submete,
  homologa ou publica, nem no resumo canônico, nem na versão do Edital, e MUST NOT criar tipo de Etapa.
  Ao remover a Etapa, ele sai com ela.
- **FR-10142**: O **contexto** de cada decisão crítica é o conjunto de campos que, mudado, faz dela
  outra decisão:
  - "Elimina quem ficar abaixo da nota mínima?": a forma de conclusão;
  - os efeitos do desfecho desfavorável e do não comparecimento: a forma, o alcance, as Modalidades
    marcadas e o caráter eliminatório.

  A confirmação vale enquanto o contexto atual for o contexto em que foi dada.
- **FR-10143**: A submissão do Edital MUST ser recusada enquanto alguma Etapa vinda de modelo tiver
  decisão crítica visível sem confirmação no contexto atual — e "Elimina?" com "Sim" e sem nota mínima
  conta como sem confirmação. Cada uma MUST aparecer em "O que falta para submeter", no passo Etapas,
  como impedimento que nomeia a Etapa e a decisão, com o caminho até o campo.
- **FR-10144**: Enquanto uma decisão crítica estiver pendente, o cartão, o aviso e o mapa MUST mostrá-la
  como *a confirmar* — nunca pelo valor que o rascunho guarda por falta de resposta (não eliminatória,
  ou o efeito padrão da `164`).

#### C. O Evento da Etapa no cartão

- **FR-10120**: O seletor "Evento do Cronograma" de toda Etapa, de modelo ou em branco, MUST oferecer
  "Novo Evento neste Cronograma", com início obrigatório e término opcional, como o das publicações
  próprias da `185` (FR-8700 da `185`).
- **FR-10121**: Ao gravar o passo, o GPS MUST criar o Evento no Cronograma — de tipo «Avaliação», com a
  descrição composta do nome da Etapa ("Avaliação — <Etapa>"), na posição da data, planejado e no documento como os demais — e vincular a Etapa a
  ele, pela mesma regra de posição e de composição das publicações próprias da `185`. Criado, é um
  Evento como outro qualquer, e se edita no Cronograma.
- **FR-10122**: O GPS MUST recusar o novo Evento sem início ou com término antes do início, nomeando a
  Etapa, apontando o campo e reexibindo o que foi digitado.
- **FR-10123**: Remover a Etapa, ou trocar o Evento dela, MUST NOT excluir o Evento criado pelo cartão:
  ele continua no Cronograma, como os das publicações próprias da `185`.
- **FR-10124**: A descrição que o GPS compôs com o nome da Etapa MUST acompanhar o nome novo; a
  descrição escrita por alguém fica como está.
- **FR-10125**: O término do novo Evento MUST ser opcional, como nas publicações próprias da `185`. A
  composição não declara agenda (a `167` a cria depois da publicação), e a agenda aceita Evento sem
  término como um dia só: o rótulo MUST NOT prometer o contrário.
- **FR-10145**: Uma gravação MUST criar no máximo um Evento por "Novo Evento" escolhido: regravar o passo,
  voltar depois de uma recusa ou gravar outro passo MUST NOT duplicar o Evento no Cronograma nem no
  documento.

#### D. O mapa do certame na Revisão

- **FR-10126**: A Revisão da composição MUST mostrar, acima de "O que falta para submeter" e das frases
  do documento, "Como este Edital vai andar": um mapa por Perfil, lido da configuração do rascunho. O
  mapa MUST NOT gravar nada nem simular candidatos, e MUST remeter à Simulação do processo seletivo, no
  passo Classificação, para números.
- **FR-10127**: A sequência dos pontos MUST ser a da `jornada()` da `094` lida **sem marco
  selecionado**, como o andamento da `127` já a lê (FR-4103 da `127`): só a sequência e os tipos de
  ponto, com os estados de simulação ignorados, e com o marco por sorteio que tem Etapa de habilitação
  depois dela (C-14, D-008). O mapa começa na Inscrição e termina na Condução (convocação para as
  vagas).
- **FR-10128**: Cada ponto MUST mostrar o nome, as datas do Evento vinculado (ou que não há Evento), um
  resumo de uma linha da configuração e três colunas: **Quem participa**, **Quem prossegue** e **O que
  o candidato vê**.
- **FR-10129**: "Quem participa" e "Quem prossegue" MUST sair só da `jornada()` e de configuração já
  gravada — caráter, alcance, efeitos da `164`, regra de deliberação, regra de corte e Etapa alimentada
  do marco, quadro de vagas por lista. O mapa MUST NOT ter regra própria de quem passa (D-008).
- **FR-10130**: Onde o destino depende de nota ou decisão, o mapa MUST dizer a regra em palavras, sem
  número de candidatos; os únicos números são os que a configuração declara (vagas do quadro, suplentes,
  quantidade do corte).
- **FR-10131**: O mapa MUST marcar as passagens que a configuração declara: **elimina**, **move entre
  listas** e **corte**.
- **FR-10132**: O mapa MUST mostrar, no ponto em que acontece, cada publicação do Edital, de seis tipos,
  cada um lido da fonte que já o guarda (C-16):

  | Tipo | Fonte |
  |---|---|
  | Relação das inscrições | a publicação e homologação das inscrições (`148`) |
  | Convocação para a Etapa | a convocação própria da Etapa (`185`); sem ela, a agenda ou a convocação que se decidem depois da publicação (`167`) |
  | Resultado da Etapa | as publicações próprias da Etapa, preliminar e definitivo (`185`) |
  | Prazo de recurso | o papel de recurso da publicação própria (`185`), ou a declaração de recurso do marco |
  | Resultado classificatório | o marco |
  | Convocação para as vagas | a publicação das convocações (`149`) |

  Cada publicação MUST trazer o nome do tipo, a mesma marca visual de seu tipo em todo o mapa, com
  uma legenda, e **quando ela acontece, como a configuração o diz**: a data do Evento, quando há
  Evento; o prazo relativo, no recurso do marco ("N dias contados da divulgação"); e "no ato, depois
  da publicação", quando o rascunho não tem data — a relação das inscrições, o resultado do marco, a
  convocação para as vagas e a agenda da Etapa. O mapa MUST NOT inventar data.
- **FR-10133**: Os avisos do mapa MUST ser só as pendências e advertências que a composição e a
  publicação já têm, postas no ponto em que pesam, cada uma com o caminho para corrigir (D-009). O mapa
  MUST NOT acrescentar regra de validação, e "O que falta para submeter" MUST continuar completo:
  o aviso no mapa não o substitui.
- **FR-10134**: Com a configuração incompleta, o mapa MUST mostrar o que existe e dizer no ponto o que
  ainda não foi declarado (Perfil sem marco, Etapa sem Evento, publicação sem Evento), sem omitir o
  Perfil nem deixar de abrir.
- **FR-10146**: O mapa MUST distinguir três coisas que o certame mistura no tempo: as **publicações**
  (atos documentais, da FR-10132), o que o **candidato vê na área dele** (informação individual, na
  terceira coluna) e as **datas do Cronograma** (o período de cada ponto). Uma não se apresenta como a
  outra.
- **FR-10135**: O mapa MUST ser visível a quem pode ver a Revisão da composição, sem permissão nova, e
  MUST ler só o conteúdo do rascunho, nunca dado de candidato.
- **FR-10148**: A composição MUST advertir, no ato de publicação, a Etapa classificatória que nenhum
  marco usa — nem a enumera, nem a compara num critério de desempate —, porque a nota dela não entra
  em classificação nenhuma: "a Etapa «X» é classificatória, e nenhum marco a enumera", com os dois
  caminhos que resolvem (enumerá-la num marco, ou desmarcar «Classificatória»). **Advertência, e
  nunca impedimento**: pode ser intenção. Uma por Etapa, no Edital inteiro e não por Perfil; calada
  quando não há marco nenhum (o Perfil sem marco já impede) e na Etapa restrita (restrita e
  classificatória já impede). A regra é da validação, e não do mapa: o mapa a põe no ponto da Etapa,
  como qualquer advertência (FR-10133, D-009). Decisão do usuário de 21/12/2026, sobre o item 2 de
  [oportunidades-de-ux.md](oportunidades-de-ux.md).

#### E. Ajuda

- **FR-10136**: Nenhum texto de ajuda visível MUST aparecer dentro dos cartões (FR-428 da `030`). As
  perguntas *a confirmar* são rótulos de campo, e não ajuda.
- **FR-10137**: O bloco "Como preencher estes campos" do passo Etapas MUST ganhar as entradas "Modelos
  de etapa" (os três estados, e que a Etapa gravada é igual a qualquer outra), "Caráter", "Peso", "A
  quem a Etapa se aplica" e "Efeito na reserva"; e a entrada "Documento que comprova" MUST dizer que os
  documentos se cadastram no passo Inscrição, que vem depois, e que o critério pode ficar sem documento
  até lá.
- **FR-10147**: O passo Cronograma MUST ganhar um bloco "Como preencher estes campos", recolhido e fora
  dos cartões, no padrão do passo Etapas: o que é um Evento, o período de inscrições, o Evento sem
  término, os Eventos criados pelos cartões das Etapas, e por que remover o Evento associado se faz no
  cartão da Etapa.
- **FR-10138**: Os tutoriais da composição MUST ficar para o Guia do GPS (onda 5), escritos depois que
  a interface desta spec estabilizar.

#### F. Validação e governança

- **FR-10139**: As decisões de interface das perguntas `Q-VAL-1` a `Q-VAL-8` MUST ficar abertas até a
  sessão com os elaboradores, e o que ela mostrar MUST voltar a esta spec antes da implementação delas
  (decisões 7 e 8 do usuário).
- **FR-10140**: A seção "Operação e ajuda" (a governança aprovada em 17/12) MUST constar do plano: o que
  esta spec muda na composição e na ajuda contextual, e o que o Guia passa a poder descrever.

### Requisitos de experiência

- **UX-1800**: Os três estados MUST se distinguir por mais que cor — uma marca de texto ou um rótulo
  acessível a leitor de tela —, e a legenda deles MUST ficar fora do cartão.
- **UX-1801**: O caminho "Ir ao campo" do aviso MUST levar o foco ao campo, e não só rolar a página.
- **UX-1802**: As três colunas do mapa MUST virar uma sequência legível em tela de 375 px, sem rolagem
  horizontal.
- **UX-1803**: Cada ponto do mapa MUST ter título próprio na hierarquia da página, e as três colunas
  MUST ser lidas pelo leitor de tela com o nome de cada uma.
- **UX-1804**: A marca de cada tipo de publicação MUST trazer o nome do tipo em texto, e não só a cor.

### Tabela dos modelos

Os valores são os da v3 aprovada; as fontes estão nas notas do protótipo. Tudo o que está na coluna
"Sugerido" vem preenchido.

| Modelo | Descrição na escolha | Sugerido | A completar | A confirmar |
|---|---|---|---|---|
| Entrevista | com nota; a banca atende cada pessoa num horário | nome "Entrevista"; com pontuação; máxima 100; peso 1; classificatória; uma avaliação por inscrição; todas as inscrições | Evento da Etapa | Elimina? (e a nota mínima) |
| Heteroidentificação | verificação da autodeclaração, só nas Modalidades escolhidas | nome "Verificação da autodeclaração"; com decisão; «Deferido» / «Indeferido»; eliminatória; só as Modalidades escolhidas; 3 pareceres; «Deferido» só quando todos forem «Deferido»; publicações próprias: Sim | Modalidades; Evento de cada publicação própria; Evento da Etapa, se houver entrevista com horário | efeito do «Indeferido»; efeito do não comparecimento |
| Análise documental | Deferido ou Indeferido, para todas as inscrições | nome "Análise documental"; com decisão; «Deferido» / «Indeferido»; eliminatória; todas as inscrições | Evento da Etapa | — |
| Análise de títulos | curricular, com nota pela ficha (barema) | nome "Prova de Títulos"; com pontuação; barema de 4 critérios por unidade — Especialização (4 por diploma, até 4), Mestrado (6, até 6), Doutorado (8, até 8), Experiência na função (2 por mês, até 40) —, máxima pela soma; peso 1; classificatória; todas as inscrições | Evento da Etapa | Elimina? (e a nota mínima) |
| Prova objetiva ou escrita | com nota, aplicada a todos no mesmo dia | nome "Prova objetiva"; com pontuação; máxima 100; peso 1; classificatória; todas as inscrições | Evento da Etapa | Elimina? (e a nota mínima) |
| Prova de desempenho didático | com nota; a banca assiste a uma aula de cada pessoa | nome "Prova didática"; com pontuação; máxima 100; peso 1; classificatória; todas as inscrições | Evento da Etapa | Elimina? (e a nota mínima) |
| Em branco | o cartão de hoje, sem nada preenchido | os padrões do cartão de hoje | — | — |

O "Documento que comprova" dos critérios da análise de títulos vem vazio (C-6).

### Key Entities

- **Modelo de etapa**: ponto de partida fixo, definido pelo GPS — nome, descrição, valores sugeridos,
  campos a completar e campos a confirmar. Não se grava, não tem curador e não é tipo de Etapa. Difere
  do Modelo de Edital da `188`, que é versão publicada, curada e lembrada pelo derivado (C-15).
- **Campo crítico**: campo do cartão cuja resposta elimina o candidato ou o tira da reserva; a lista é
  fechada (FR-10111).
- **Estado do campo na composição**: sugerido, a completar ou a confirmar, derivado da configuração e
  do contexto guardado.
- **Contexto do modelo da Etapa**: registro só do rascunho (FR-10141) — a Etapa, o modelo e, por decisão
  crítica confirmada, o contexto da confirmação. Não é tipo de Etapa e não se publica.
- **Mapa do certame**: projeção de leitura da configuração de um Perfil, sem estado próprio — pontos
  da `jornada()`, colunas, publicações e avisos.
- **Publicação do mapa**: um dos seis tipos da FR-10132, com a fonte de que é lida.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-3900**: Para cada um dos seis modelos, a Etapa gravada depois de respondidas as confirmações e
  completados os campos tem conteúdo idêntico, no rascunho e no resumo canônico, ao de uma Etapa
  composta em branco com os mesmos valores — seis de seis, verificado por teste.
- **SC-3901**: Em todas as combinações de forma, alcance e caráter alcançáveis a partir de um modelo,
  todo campo crítico visível nasce sem resposta e está no aviso — nenhum nasce com padrão, verificado
  por teste que percorre as transições.
- **SC-3902**: Nenhum Edital com Etapa vinda de modelo é submetido com decisão crítica sem confirmação,
  e nenhuma resposta a confirmar é preenchida pelo GPS; o rascunho com a pendência continua gravando.
- **SC-3910**: Criar o Evento da Etapa pelo cartão e gravar o passo três vezes, voltar de uma recusa e
  gravar outro passo deixa exatamente um Evento novo no Cronograma e uma linha no documento.
- **SC-3903**: Na sessão com os elaboradores, a Etapa da tarefa T2 (com modelo) sai completa e certa em
  tempo menor ou igual ao da T1 (em branco), com menos campos errados.
- **SC-3904**: Na mesma sessão, nenhuma pessoa sai do cartão para criar o Evento da Etapa.
- **SC-3905**: Para os três cenários do protótipo, o mapa gerado pelo GPS tem os mesmos pontos, as
  mesmas três colunas e as mesmas publicações do protótipo; toda divergência é explicada por erro do
  protótipo, que não foi gerado pelo GPS, e registrada.
- **SC-3906**: Toda frase de "quem participa" e "quem prossegue" do mapa se rastreia a um ponto da
  `jornada()` e a um campo da configuração — verificado por teste, sem regra de passagem própria.
- **SC-3907**: Todo aviso do mapa corresponde a uma pendência ou advertência que já existe; com o
  mapa, "O que falta para submeter" continua listando as mesmas pendências que sem ele.
- **SC-3908**: Na sessão, as perguntas T4a e T4b são respondidas olhando o mapa, sem abrir outro passo.
- **SC-3909**: O guardião da FR-428 da `030` continua verde: nenhum texto de ajuda dentro dos cartões.

## Decisões

### D-001 — O modelo é ponto de partida, e não tipo de Etapa

Pela decisão 4 do usuário ("nenhuma taxonomia rígida sem necessidade demonstrada") e pelo primeiro
direcionamento da v2. A COMP-1 não demonstrou a necessidade: os sete modelos se montam com os campos de
hoje. Gravada, a Etapa não sabe de onde veio — salvo a marca de rascunho que a Q-COMP-2 pode decidir,
que não é tipo e não se publica.

### D-002 — O conjunto é do GPS, sem curador

O modelo de etapa e o Modelo de Edital da `188` dividem o nome e não a natureza (C-15): este é fixo,
versionado com o código e revisto por spec; aquele é publicado, curado e lembrado pelo derivado. Abrir
a criação de modelos a usuários seria outra feature.

### D-003 — Confirmação só do que elimina ou tira da reserva

A v1 sugeria até a eliminação; a v2 tirou a sugestão de quase tudo. A v3, aprovada, sugere o que tem
valor inicial razoável e deixa sem resposta só as três decisões da FR-10111. A eliminação da Etapa
decisória fica fora da lista porque não tem alternativa.

### D-004 — A confirmação acompanha a configuração

Exigência do usuário em 20/12 (C-17). No protótipo, só os campos críticos que o modelo abre vinham sem
resposta; uma mudança de alcance fazia aparecer os efeitos com o padrão do cartão. Um padrão que
ninguém escolheu num campo que elimina é o que a confirmação existe para impedir.

### D-005 — A confirmação se renova quando o contexto muda

Aprovada pelo usuário em 20/12, com a ressalva de que a renovação decorre de alteração **relevante**.
A resposta valia para a configuração em que foi dada: o efeito escolhido para a reserva PP não é,
necessariamente, o que a pessoa quer quando o alcance passa a PcD. Perguntar de novo custa um clique;
herdar em silêncio pode eliminar quem não devia. Por isso o rascunho guarda o contexto de cada
confirmação (FR-10141), e não um "foi respondido": recarregar a página não muda o contexto, e mudar o
nome ou o peso também não. Quem esconde a decisão e a faz voltar mudou o contexto duas vezes, e
responde de novo.

### D-006 — "Novo Evento" reaproveita as publicações próprias

O mecanismo da `185` já resolve a escolha, a criação, a posição pela data, a descrição que acompanha
o nome e o Evento que continua no Cronograma quando o vínculo cai. O Evento da Etapa usa o mesmo, e
não um segundo.

### D-007 — O mapa fica na Revisão, acima do que já existe

A Revisão é onde quem elabora confere antes de submeter. O mapa não substitui "O que falta para
submeter" nem as frases do documento: fica acima deles, e os dois continuam como estão.

### D-008 — Quem prossegue vem da `jornada()`, como no andamento

A `jornada()` da `094` calcula a partir de um marco selecionado; o andamento da `127` já a lê sem
seleção, ignorando os estados de simulação, e corrige a posição do sorteio com Etapa de habilitação.
O mapa lê do mesmo jeito (C-14). O resto de cada frase — elimina, move entre listas, para no corte — é
a configuração gravada dita em palavras. Nenhuma regra de passagem nasce aqui.

### D-009 — O aviso do mapa é lugar, e não regra

Pela FR-9037 da `188`, a revisão contextual não acrescenta regra à publicação. O mapa segue o mesmo
padrão: põe no ponto em que pesa o que a composição já pendencia ou adverte, com o caminho para
corrigir. Aviso do protótipo que não corresponda a verificação existente fica fora, como registro.

### D-010 — A prova didática fica, e a prova objetiva entra com o que o GPS tem

A amostra de Editais é quase toda do Cefor e não traz prova didática, mas o GPS pode servir a outras
unidades, e o usuário relatou a necessidade (C-11). A prova objetiva entra como o GPS a faz hoje — a
comissão lança a nota —, sem gabarito, leitura óptica ou recurso contra o gabarito (C-13, fora).

## Assumptions

- A composição da Retificação usa o mesmo cartão da Etapa; onde ela não oferece "Acrescentar Etapa",
  os modelos não aparecem, e nada muda nela.
- Os valores sugeridos da Tabela dos modelos são os da v3; os nomes dos Editais que os fundamentam
  estão nas notas do protótipo, e não se repetem aqui.
- O cenário de heteroidentificação do protótipo não foi gerado pelo GPS: que a verificação alcança só
  os «Deferido» na análise documental, e que o «Indeferido» aparece na classificação da ampla, se
  conferem contra o motor na construção (SC-3905).
- O aviso do protótipo "o sistema não relaciona o Cronograma aos marcos: confira se há período de
  recurso" é a advertência da conferência dos prazos de recurso que a publicação já faz; o mapa o põe
  nos marcos que publicam recurso (D-009).
- A API do rascunho (`PUT /draft`) não carrega o contexto dos modelos. Uma mudança por ela que altere o
  contexto de uma decisão a deixa pendente, e a pendência só se resolve pela interface — o que é
  coerente com "nenhum valor implícito".
- O custo de leitura do mapa cabe no orçamento de consultas da Revisão; o plano o mede.
- A equipe que elabora tem 2 ou 3 pessoas, que acumulam papéis; a validação terá uma ou duas pessoas
  que elaboram, com T1 e T2 trocadas na segunda.
