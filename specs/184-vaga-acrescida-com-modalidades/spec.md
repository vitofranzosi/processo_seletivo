# Feature Specification: Vaga acrescida em Perfil com modalidades, pela sequência de convocação

**Feature Branch**: `claude/friendly-goldwasser-87da16`, sobre a `main` em `7dafe92f`

**Created**: 2026-12-10

**Status**: Implementada em 10/12/2026, sem merge — incremento A (US1 a US5, FR-8625 e a correção
da concorrência concomitante) e incremento B (US6, a sequência publicada, FR-8627 a FR-8630). Fora
desta entrega: a Retificação da sequência publicada (FR-8631; entregue pela `225` em 26/12/2026) e o que depende da D-007 (FR-8615,
FR-8633) (`research.md`, T-013 e T-015). Clarificada com o usuário em 10/12/2026 (cinco
perguntas). Ficam pendentes, para decisão institucional, a regra de prevalência de quem já foi
convocado e depois alcança a ampla (`D-007`) e o consumo da posição saltada por falta de candidato
(`D-009`, item 3).

**Input**: a investigação de 10/12/2026 sobre o Edital 98/2026 (cadastro de reserva de professores
regentes da UAB): Perfis com zero vagas publicadas, quatro recortes no quadro — ampla concorrência,
PcD, PPIQ e PTT —, e cinco vagas surgidas depois da publicação. O acréscimo da `097` recusa o Perfil
inteiro com `acrescimo_fora_da_linha_geral` (a FR-2464 da `097`). É a *"spec própria, depois desta"*
que o *Out of Scope* da `097` prometeu aos Editais de bolsista de cadastro de reserva (140/2025,
173/2025, 89/2026, 90/2026), e o 98/2026 parece ser da mesma família. O roteiro de auditoria PS-CR-001
(10/12/2026, fora do repositório) é entrada desta spec, e não norma: dele vêm a recomendação de
produto (seção 3.4) e os cenários CA-01 a CA-16, aqui critérios de aceitação candidatos.

> **Faixa de identificadores.** Esta spec abre em **FR-8600**, **SC-3000** e **UX-1080**. O teto
> medido em 10/12/2026 — na `main` (`7dafe92f`), no PR aberto #591 e nas worktrees locais — era o
> requisito oito mil quinhentos e sessenta e um, o critério dois mil novecentos e sessenta e nove e o
> requisito de experiência mil e cinquenta e oito, todos da worktree da `183`, que também toma a pasta
> 183. A folga é deliberada. As decisões reiniciam em `D-001`.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela
> feature ("a FR-2464 da `097`"). Uma decisão de outra feature é citada pelo assunto e pela feature.

---

## Por que esta feature existe

**A vaga nova é fato de execução, e o sistema não sabe de que modalidade ela é.** Num Edital de
cadastro de reserva, o surgimento de uma vaga não muda o que o Edital diz: ele já previu o
aproveitamento e a regra de chamada. A `097` modelou isso para a linha geral — a vaga acrescida,
append-only, com origem, fundamento, prévia assinada, trilha e desfazimento motivado — e recusou o
Perfil com linha de Modalidade por uma razão que continua certa: decidir a modalidade da vaga nova é
decidir a ordem de chamada entre modalidades, e esse dado não existe no sistema. Remover a recusa
faria o sistema escolher um recorte por conta própria.

**Os Editais da família dizem a regra, e ela é uma sequência.** O 140/2025 a escreve como posições:
*"1ª AC, 2ª PcD, 3ª PPIQ…"* (item 10.5). Cada vaga que surge ocupa a posição seguinte. Uma vaga hoje e
quatro amanhã têm de dar a mesma repartição que cinco de uma vez; reiniciar a sequência a cada
acréscimo daria à ampla a primeira posição toda vez, e as reservas nunca seriam alcançadas.

**A Retificação a cada vaga é o contorno errado, e já foi recusada.** A reprodução de 10/12/2026 em
cenário de teste mostrou que retificar o quadro torna a ampla convocável — inclusive a cotista que
está na lista geral —, mas ela usa ato normativo público, com versão, PDF e aviso, para registrar
fato de execução. A `097` recusou esse caminho (o *Out of Scope* dela, e a decisão que trata o
acréscimo como fato operacional), e esta spec não o reabre.

**O que já existe e não muda.** A apuração por recorte, a reversão declarada (`016`), a concorrência
concomitante que impede o cotista de ocupar duas vagas (a FR-252 e a FR-253 da `016`), a convocação
e os desfechos (`019`, `050`), e a vaga que um desfecho devolve ao mesmo recorte. Esta feature
acrescenta **um passo**: destinar cada vaga nova a um recorte pela sequência registrada, e entregar o
resto à apuração que já existe.

---

## Clarifications

### Session 2026-12-10

- Q: Num Edital já publicado (como o 98/2026), como a sequência de convocação entre modalidades — e a
  volta à ampla, se o texto a prevê — entra no sistema? → A: **Por transcrição da comissão, como ato de
  execução**, citando o item do Edital, com trilha e sem mudar o publicado. A Retificação continua
  sendo o caminho quando a regra não está no Edital ou precisa mudar — uma vez, e não a cada vaga
  (`D-008`, item 1).
- Q: Como entram na sequência as convocações que um Edital já fez fora do sistema antes desta
  entrega? → A: **Pelos atos que já existem**, na ordem real, antes do primeiro acréscimo novo:
  acréscimos pela sequência, convocações por publicação citando o registro de onde se publicou, e
  desfechos (`D-008`, item 2).
- Q: Nos Editais futuros, a sequência de convocação passa a ser campo publicado do Edital? → A: **Sim,
  e nesta spec**: quem elabora a declara no Perfil, a Revisão a confere, o documento a imprime, e a
  ocupação a lê da versão vigente; a transcrição fica para o Edital publicado sem ela (`D-008`, item 3;
  US6).
- Q: Ao desfazer um acréscimo que não é o mais recente, quais posições da sequência voltam a ficar
  livres? → A: **As do acréscimo citado**, da última para a primeira; o acréscimo seguinte as consome
  antes de avançar, e só os recortes delas perdem vaga (`D-005`).
- Q: A cotista já convocada na PPIQ passa a ficar entre as titulares da ampla por um acréscimo
  posterior: o que prevalece? → A: **A regra do Edital e da norma aplicável, distinguindo convocação
  pendente de ocupação confirmada.** Nem a primeira convocação como critério automático, nem migração
  silenciosa entre modalidades. Se a regra mandar reenquadrar na ampla, o sistema mostra o impacto
  nas duas listas e formaliza a mudança com trilha, sem dupla convocação nem dupla ocupação; se mandar
  manter a modalidade da primeira chamada, preserva a vinculação e passa ao próximo elegível da ampla.
  Identificar o fundamento antes de fechar; sem definição suficiente, registrar a decisão
  institucional como pendente. *Fundamento procurado em 10/12/2026: não resolve o caso — ver
  `D-007` e `D-009`.*

---

## User Scenarios & Testing *(mandatory)*

O ator é quem conduz a ocupação e a convocação do Edital — a comissão do Processo, como na `097`. O
candidato não ganha tela nova: ele vê a convocação como vê hoje.

### User Story 1 - Registrar a sequência de convocação que o Edital estabelece (Priority: P1)

O Edital 98/2026 já foi publicado, e diz em texto como as vagas futuras se repartem entre as
modalidades. Quem conduz abre a ocupação do Perfil e registra essa regra como sequência: as posições,
na ordem, cada uma nomeando um recorte do quadro publicado; o que acontece quando a sequência acaba; e
o item do Edital de onde a transcreveu. O sistema mostra a sequência ao lado do quadro antes de
confirmar.

**Why this priority**: sem a sequência, nenhuma vaga nova tem destino, e a confirmação do acréscimo
continua recusada (CA-15). É a precondição de tudo o mais.

**Independent Test**: num Perfil publicado com linha geral e três linhas de Modalidade, registrar
pela interface uma sequência de cinco posições com fundamento, e lê-la na ocupação.

**Acceptance Scenarios**:

1. **Given** um Perfil publicado com cadastro de reserva e quatro linhas no quadro (ampla, PcD, PPIQ,
   PTT), **When** quem conduz registra a sequência *ampla, PcD, ampla, PPIQ, ampla* com o fundamento
   *"item 10.5 do Edital"* e a regra de fim *"recomeça do início"*, **Then** a ocupação mostra a
   sequência, o fundamento, o autor e o instante, e nenhuma posição consumida.
2. **Given** a mesma tela, **When** quem conduz tenta registrar uma posição que nomeia Modalidade sem
   linha no quadro publicado, **Then** o registro é recusado e diz qual recorte falta.
3. **Given** um Perfil sem linha de Modalidade, **When** alguém abre a ocupação, **Then** a tela não
   oferece sequência: o acréscimo segue exatamente como na `097` (CA-02).
4. **Given** uma pessoa sem a autorização da ocupação, **When** ela tenta registrar a sequência,
   **Then** o ato é recusado no servidor e nada é gravado (CA-13).

---

### User Story 2 - Acrescentar vagas e ver o destino de cada uma (Priority: P1)

Surgiram vagas. Quem conduz declara a quantidade, a origem e o fundamento, como na `097`. Antes de
confirmar, a prévia diz, vaga por vaga, a posição da sequência que ela consome, o recorte para onde
vai, e quem a ordem daquele recorte alcança — já com a concorrência concomitante aplicada. A
confirmação grava o acréscimo e emite as apurações seguintes dos recortes que ele muda; a convocação
que já existe passa a oferecer quem ficou titular.

**Why this priority**: é a capacidade que o 98/2026 precisa. Sem ela, as cinco vagas são convocadas
fora do sistema, e o sistema perde a história que a sequência consome.

**Independent Test**: com a sequência da US1 registrada, acrescentar 5 vagas pela interface, ler a
prévia, confirmar, e convocar pela tela da convocação os titulares de cada recorte, sem Retificação,
shell nem banco.

**Acceptance Scenarios**:

1. **Given** a sequência *ampla, PcD, ampla, PPIQ, ampla* sem posição consumida, ordens vigentes nos
   quatro recortes e nenhum acréscimo, **When** quem conduz acrescenta 5 vagas, **Then** a prévia diz
   *1ª → ampla, 2ª → PcD, 3ª → ampla, 4ª → PPIQ, 5ª → ampla*, e depois da confirmação a ampla tem 3
   efetivas, a PcD 1, a PPIQ 1 e a PTT 0, e a ocupação diz 5 posições consumidas (CA-03, CA-05).
2. **Given** o mesmo Perfil, **When** quem conduz acrescenta 1 vaga e, noutro dia, 4, **Then** cada
   recorte termina com as mesmas efetivas do cenário anterior (CA-10).
3. **Given** que a 1ª da ordem da ampla é cotista PPIQ, **When** a prévia mostra a ampla, **Then** ela
   é titular da ampla, sem exclusão pela modalidade de inscrição, e a prévia da PPIQ mostra o próximo
   autodeclarado, e não ela (CA-04, CA-06).
4. **Given** um Perfil com linhas de Modalidade e **sem** sequência registrada, **When** quem conduz
   tenta acrescentar, **Then** a prévia diz que falta a sequência e a confirmação é recusada, sem
   escolher recorte nenhum (CA-15).
5. **Given** um titular convocado que não atende, **When** o desfecho é registrado, **Then** a vaga
   volta a faltar **no mesmo recorte**, o próximo daquela ordem é chamável, e nenhuma posição da
   sequência é consumida (CA-09).
6. **Given** 3 vagas destinadas à ampla e só 2 pessoas na ordem dela, **When** a prévia é lida,
   **Then** ela diz que a ordem alcança menos pessoas do que as vagas, sem inventar candidato (CA-07,
   CA-08).
7. **Given** a mesma confirmação enviada duas vezes, ou dois acréscimos confirmados sobre a mesma
   prévia, **When** o segundo chega, **Then** nenhuma posição é consumida duas vezes e nenhum recorte
   recebe vaga em dobro (CA-12).

---

### User Story 3 - A vaga sem candidato na Modalidade segue o destino que o Edital declara (Priority: P2)

A 2ª posição foi para a PcD, e a ordem da PcD não tem ninguém. Se o Edital declara a volta à ampla, a
vaga segue o mesmo destino que uma vaga publicada da PcD seguiria, pela regra que a ocupação já aplica.
Se não declara, a vaga fica na PcD, faltando, e a tela diz por quê.

**Why this priority**: os Editais da família a escrevem (4.5 do 140, 7.6 do 89), e sem ela a vaga
reservada sem candidato ficaria parada. Não é P1 porque a destinação e a convocação funcionam sem ela
nos recortes que têm gente.

**Independent Test**: num Perfil que declara a reversão e cuja ordem da PcD está vazia, acrescentar
uma vaga que a sequência destina à PcD, e conferir que a apuração da PcD a cede pela regra declarada e
a da ampla a recebe.

**Acceptance Scenarios**:

1. **Given** a reversão declarada no Perfil e a ordem da PcD vazia, **When** a vaga da 2ª posição é
   destinada à PcD, **Then** a apuração da PcD a cede pela espécie declarada e a ampla a recebe, como
   faria com uma vaga publicada da PcD.
2. **Given** nenhuma reversão declarada, **When** o mesmo acontece, **Then** a vaga fica na PcD, a
   ocupação diz que falta candidato e que o Edital não declara destino, e nada se move.
3. **Given** uma vaga revertida à ampla, **When** a sequência é lida, **Then** a posição continua
   consumida pela PcD: a reversão não devolve posição nem consome outra.

---

### User Story 4 - O acréscimo errado se desfaz, e devolve as posições (Priority: P2)

Quem conduz registrou 3 vagas quando eram 2. O desfazimento é o da `097` — ato contrário, com motivo
— e devolve à sequência as posições que o acréscimo consumiu, se ninguém foi chamado para as vagas que
elas destinaram.

**Why this priority**: o erro vai acontecer, e sem a saída correta a sequência ficaria adiantada para
sempre. Não é P1 porque o caso feliz não precisa dela.

**Independent Test**: acrescentar 3 vagas, desfazer 1 com motivo, acrescentar 1 de novo, e conferir
que ela vai para o recorte da posição devolvida.

**Acceptance Scenarios**:

1. **Given** um acréscimo de 3 vagas que consumiu as posições 1 a 3 e ninguém chamado para elas,
   **When** quem conduz desfaz 1, **Then** a posição 3 volta a estar livre, o recorte dela perde a vaga,
   e o próximo acréscimo a consome de novo (CA-11).
2. **Given** o titular da vaga da posição 3 já convocado, **When** alguém tenta desfazê-la, **Then** o
   ato é recusado e diz qual desfecho registrar antes (CA-11).
3. **Given** um desfazimento sem motivo, **When** alguém confirma, **Then** o ato é recusado.

---

### User Story 5 - A história de antes desta entrega entra na sequência (Priority: P2)

O 98/2026 pode ter convocado fora do sistema enquanto esta feature não existia. Antes do primeiro
acréscimo pela sequência, a comissão leva ao sistema o que já aconteceu, para que a sequência não
recomece do início sem saber quem já foi chamado.

**Why this priority**: sem isso, o primeiro acréscimo do sistema consumiria posições já usadas fora, e
chamaria de novo quem já foi chamado. Não é P1 porque Edital sem convocação anterior não precisa dela.

**Independent Test**: num Perfil cuja comissão convocou duas pessoas fora do sistema para duas vagas
surgidas antes, registrar a sequência, o acréscimo de 2, as duas convocações por publicação citando
onde se publicaram e o desfecho de uma delas; depois acrescentar 1 vaga e conferir que ela consome a
3ª posição e que nenhuma das duas pessoas é oferecida de novo.

**Acceptance Scenarios**:

1. **Given** duas vagas surgidas e convocadas fora do sistema, **When** a comissão registra o acréscimo
   de 2 pela sequência e as duas convocações por publicação, com o registro de onde cada uma foi
   publicada, **Then** as posições 1 e 2 ficam consumidas, os dois recortes destinados mostram as
   convocações, e a trilha diz que os atos registram fatos anteriores.
2. **Given** a história registrada, **When** quem conduz acrescenta 1 vaga, **Then** ela vai para a 3ª
   posição, e a prévia não oferece quem já foi convocado fora (`FR-8615`).
3. **Given** um Perfil em que a comissão declarou ter convocado fora do sistema e ainda não registrou a
   história, **When** alguém tenta o primeiro acréscimo pela sequência, **Then** a prévia diz que a
   história precisa ser registrada antes, e a confirmação é recusada.

---

### User Story 6 - Quem elabora declara a sequência no Perfil, e o Edital a publica (Priority: P2)

Quem elabora o próximo Edital de cadastro de reserva com cotas declara, no Perfil, a sequência de
convocação ao lado do quadro de vagas: as posições, a regra de fim, e a volta à ampla pela reversão que
já existe. A Revisão confere que cada posição nomeia uma linha do quadro; o documento imprime a
sequência; e, publicada, ela é a que a ocupação usa, sem transcrição.

**Why this priority**: a transcrição resolve o acervo, mas deixa a regra como interpretação de quem
conduz. Publicada, a sequência tem uma fonte só — o Edital — e o candidato a lê antes de se inscrever.
Não é P1 porque o 98/2026 e o acervo dependem da transcrição, e não dela.

**Independent Test**: elaborar um Perfil com reserva, quadro de quatro linhas e sequência de cinco
posições, publicar, ler a sequência no documento, e acrescentar vagas sem registrar transcrição.

**Acceptance Scenarios**:

1. **Given** um Perfil em elaboração com reserva e linha de Modalidade, **When** quem elabora declara a
   sequência *ampla, PcD, ampla, PPIQ, ampla* que recomeça do início, **Then** a Revisão a mostra ao
   lado do quadro, e o documento a imprime por extenso, posição a posição.
2. **Given** uma posição que nomeia Modalidade sem linha no quadro, ou uma sequência sem regra de fim,
   **When** a Revisão roda no ato de publicação, **Then** a publicação é recusada com o erro nomeado.
3. **Given** um Perfil com reserva e linha de Modalidade **sem** sequência, **When** a Revisão roda,
   **Then** ela adverte que vagas surgidas depois da publicação só serão destinadas com sequência
   transcrita pela comissão, e a publicação segue.
4. **Given** um Edital publicado com sequência, **When** quem conduz abre a ocupação, **Then** a
   sequência vigente é a publicada, e a tela não oferece transcrição.
5. **Given** posições já consumidas, **When** uma Retificação muda a sequência, **Then** as vagas já
   destinadas continuam nos recortes em que estão, e a sequência retificada vale da próxima posição
   livre em diante.

---

### Edge Cases

Os que mudam comportamento viraram requisito; os demais são consequência do que já existe.

- **Vaga nova na ampla muda quem ocupa a reservada.** Uma vaga acrescida à ampla pode fazer titular da
  ampla uma cotista que hoje é titular da PPIQ, e a concorrência concomitante a tira da PPIQ. O ato
  emite a apuração da ampla e a das reservadas que ela muda, na ordem certa (`FR-8613`).
- **A pessoa já convocada numa reservada fica titular da ampla por um acréscimo posterior.** O que
  prevalece é a regra de prevalência declarada para o Perfil, distinta para convocação pendente e
  para ocupação confirmada; sem ela, o sistema não decide, e o acréscimo que produziria o caso é
  recusado com o impacto nas duas listas à vista (`FR-8615`, `FR-8632`, `D-007`).
- **A tabela nomeia subgrupos que o quadro não tem.** A tabela do 140 separa *PPIQ (Pretos/Pardos)*,
  *PPIQ (Indígenas)* e *PPIQ (Quilombolas)*. Se o quadro publicado tem uma linha PPIQ só, essas
  posições não nomeiam recorte, e a sequência não se registra (`FR-8602`) — o que a tabela separa, o
  quadro precisa separar (`D-009`).
- **Posição que nomeia recorte sem ordem vigente.** O acréscimo é recusado e diz qual recorte falta
  classificar — a mesma recusa que a `097` dá para o recorte sem ordem (`FR-8609`).
- **A sequência acaba.** Ela recomeça do início ou se encerra, conforme foi registrada; encerrada, o
  acréscimo que passaria dela é recusado, e a recusa diz quantas posições restam (`FR-8603`).
- **Retificação do quadro depois de acréscimos.** O quadro retificado continua somando os acréscimos de
  cada recorte, como na `097`. Se a Retificação remover linha que a sequência nomeia, a posição
  ainda não consumida que a nomeia deixa o acréscimo recusado até que a sequência seja substituída
  (`FR-8605`).
- **Ordem sucedida depois de um acréscimo** (desempate julgado, recurso deferido). O acréscimo é do
  recorte, e não da ordem: continua valendo sobre a ordem nova, como na `097`.
- **Perfil só com a linha geral.** Nada muda: a `097` continua valendo, e não se pede sequência
  (`FR-8618`).
- **Percentuais no lugar da sequência.** O Edital dá só *"5% PcD, 20% PPIQ"*. O sistema não os converte
  em posições; quem conduz transcreve a sequência que o Edital ou ato institucional estabelece, ou o
  acréscimo continua recusado (`FR-8604`).

## Requirements *(mandatory)*

### A sequência de convocação

- **FR-8600**: O sistema MUST permitir registrar, num Perfil publicado com cadastro de reserva e linha
  de Modalidade no quadro, uma **sequência de convocação**: lista ordenada de posições, cada uma
  nomeando um recorte do quadro vigente (a linha geral ou uma linha de Modalidade), com fundamento
  obrigatório (o item do Edital ou o ato institucional de onde vem), autor e instante. O registro MUST
  ser append-only e MUST NOT alterar o conteúdo publicado do Edital, nem produzir Publicação, versão,
  documento ou aviso aos candidatos. Num Edital publicado **sem** sequência, ela entra por
  **transcrição da comissão**: ato de execução que reproduz a regra que o Edital já estabelece, e não a cria. Quando a
  regra não está no Edital, ou precisa mudar, o caminho é a Retificação, e a sequência é transcrita da
  versão retificada (`D-008`, item 1).
- **FR-8601**: Cada posição MUST nomear o recorte pela identidade da Modalidade que tem linha no
  quadro publicado — uma Modalidade tem no máximo uma linha, e a identidade da linha muda por
  Retificação sem mudar o recorte (`research.md`, T-002). A ampla concorrência MUST ser nomeada pela linha geral, numa grafia só, e MUST valer no recorte em que
  a `097` registra o acréscimo da ampla.
- **FR-8602**: O registro MUST ser recusado quando uma posição nomear Modalidade sem linha no quadro
  vigente, quando a sequência estiver vazia, ou quando o Perfil não declarar cadastro de reserva.
- **FR-8603**: A sequência MUST declarar o que acontece quando suas posições acabam: **recomeça do
  início** ou **encerra**. Encerrada, o acréscimo que exigiria posição além da última MUST ser
  recusado, e a recusa MUST dizer quantas posições restam. Ausente a declaração, o registro MUST ser
  recusado — o sistema não escolhe.
- **FR-8604**: O sistema MUST NOT inferir, calcular ou completar a sequência a partir de percentuais,
  de arredondamento, do quadro, de lei ou de qualquer regra geral, nem propor uma sequência padrão.
- **FR-8605**: Uma sequência MAY ser substituída por outra, com motivo, autor e instante, citando a
  anterior; a substituição MUST preservar as posições já consumidas — as mesmas, na mesma ordem,
  apontando os mesmos recortes — e MUST ser recusada quando não as preservar. Nenhuma das duas MUST ser
  alterada ou excluída.
- **FR-8606**: A sequência transcrita e o registro dela MUST aparecer só na gestão, ao lado do quadro
  do Perfil, com fundamento, autor, instante, posições consumidas e posições livres. A página pública,
  o documento do Edital e o portal MUST continuar dizendo o que o Edital publicou (a FR-2468 da
  `097`); a sequência publicada aparece onde o Edital a publica (`FR-8628`).

### A sequência publicada no Edital

- **FR-8627**: O Perfil com cadastro de reserva e linha de Modalidade MUST poder declarar, na
  elaboração, a sequência de convocação, com as mesmas regras da `FR-8601` à `FR-8604`: posições que
  nomeiam linhas do quadro do próprio Perfil, regra de fim obrigatória, nenhuma posição inferida. A
  volta à ampla continua sendo a reversão que o Perfil já declara (`016`); a regra de falta de
  candidato da `FR-8611` e a regra de prevalência da `FR-8615` MAY ser declaradas junto, e a Revisão
  MUST advertir, sem impedir, o Perfil com sequência que não declare a de prevalência.
- **FR-8628**: A sequência declarada MUST ser conteúdo publicado do Edital: congelada na versão,
  coberta pelo resumo canônico, e impressa no documento junto do quadro de vagas, posição a posição,
  derivada dos dados estruturados. Edital publicado antes desta feature MUST continuar legível e
  reproduzível sem ela, e MUST NOT ser reavaliado nem republicado (a FR-2476 da `097`).
- **FR-8629**: No ato de publicação, a Revisão MUST recusar, como erro impeditivo, sequência com
  posição que nomeie linha inexistente no quadro do Perfil, sequência vazia declarada, ou sequência
  sem regra de fim; e MUST advertir, sem impedir, o Perfil com reserva e linha de Modalidade que não
  declare sequência.
- **FR-8630**: Com sequência publicada na versão vigente, ela MUST ser a sequência que a ocupação usa,
  e a transcrição da `FR-8600` MUST ser recusada para aquele Perfil: a fonte é uma só (Princípio II).
- *Esta entrega e a FR-8631*: a sequência publicada **não se retifica nem nasce por Retificação**
  nesta entrega, pelo precedente da `182`: o contrato de mutabilidade a declara não retificável, com
  o motivo escrito, até que a tela da Retificação tenha o campo da lista de posições
  (`research.md`, T-015).
  > **Superado em 26/12/2026 pela `225`:** a tela da Retificação ganhou o campo, e a sequência
  > publicada se corrige e se retira por ela. **Continua sem nascer** por Retificação: a FR-8631 diz
  > que ela PODE, e o Edital publicado sem sequência já é atendido pela transcrição (`research.md`,
  > T-017).
- **FR-8631**: A Retificação MAY acrescentar, alterar ou remover a sequência publicada. As vagas já
  destinadas MUST continuar nos recortes em que estão; a sequência retificada MUST valer da próxima
  posição livre em diante, contada pelo índice; e a Revisão da Retificação MUST advertir quando ela
  alterar posição já consumida, dizendo que a mudança não alcança as vagas já destinadas. Retificação
  que remova a sequência de Perfil que já a consumiu MUST deixar o Perfil sem sequência vigente até
  nova transcrição ou Retificação.

### A destinação da vaga acrescida

- **FR-8607**: Em Perfil com linha de Modalidade, o acréscimo MUST ser registrado **no Perfil**, com a
  quantidade, origem, fundamento e referência opcional da FR-2450 e da FR-2451 da `097`; e cada vaga
  dele MUST ser destinada a um recorte pela posição seguinte livre da sequência vigente. O resultado
  MUST ser, em cada recorte destinado, uma vaga acrescida daquele recorte, que a apuração lê como lê a
  vaga acrescida da `097`. Esta spec revisa a FR-2464 da `097` nessa medida, e só nela.
- **FR-8608**: O consumo da sequência MUST ser **cumulativo** entre acréscimos sucessivos do Perfil:
  cada acréscimo MUST consumir as posições livres de menor número, e posição consumida MUST NOT ser
  consumida de novo enquanto não for devolvida (`FR-8619`). Entre históricos equivalentes — a mesma
  sequência, sem desfazimento ou só com desfazimentos do acréscimo mais recente —, acréscimos que somam
  N vagas MUST produzir, em cada recorte, as mesmas efetivas que um acréscimo único de N, qualquer que
  seja a partição. **O total líquido, sozinho, não determina a distribuição**: desfazer um acréscimo
  anterior devolve posições do meio da sequência, e o mesmo líquido passa a ter outra repartição até
  que o acréscimo seguinte as consuma (`research.md`, conferência 1).
- **FR-8609**: O acréscimo MUST ser recusado, sem gravar nada e sem escolher recorte, quando o Perfil
  tiver linha de Modalidade e nenhuma sequência vigente (CA-15), e quando um recorte destinado não
  tiver ordem vigente ou linha no quadro — com a recusa que a FR-2459 da `097` já dá, nomeando o
  recorte.
- **FR-8610**: A vaga que um desfecho de convocação devolve MUST continuar no recorte em que estava, e
  MUST NOT consumir posição nova da sequência: não é vaga nova. A apuração e a convocação já fazem
  isso por recorte, e esta feature MUST NOT mudá-lo.
- **FR-8611**: A vaga destinada a uma Modalidade sem quem a ocupe MUST seguir o destino que a regra
  de falta de candidato declarada para o Perfil manda, e nenhum outro. São as formas que os Editais da
  família e a resposta institucional escrevem (`D-009`): a reversão declarada no Perfil (`016`), pela
  espécie declarada — no 140 (10.5.1), às demais submodalidades de PPIQ e depois à ampla; no 89 (7.6),
  à ampla —; ou a passagem da vaga à posição seguinte da sequência, como a resposta institucional
  descreve. Sem regra declarada, a vaga MUST ficar no recorte, faltando, e a ocupação MUST dizer por
  quê. *Enquanto a D-009, item 3, estiver pendente, a passagem à posição seguinte MUST NOT ser
  executada: a vaga fica no recorte, e a prévia diz que o avanço depende daquela decisão
  (`research.md`, T-009).* A reversão MUST NOT devolver nem consumir
  posição da sequência. Quando o texto do Edital declara a volta à ampla e o Perfil publicado não a
  estrutura, a comissão MAY transcrevê-la junto com a sequência, pela mesma via e com o item citado;
  a apuração MUST aplicá-la como aplica a reversão declarada, e a transcrição MUST NOT declarar
  espécie que o texto não escreve (a FR-251 da `016`) (`D-008`, item 1).

### A apuração, sem regra duplicada

- **FR-8612**: A apuração de cada recorte MUST somar as vagas acrescidas que a destinação lhe deu,
  pelas regras de congelamento, obsolescência e reprodução da FR-2452 à FR-2454 da `097`. Nenhuma
  conta nova de efetivas, ocupadas, reversão ou concorrência concomitante MUST ser criada: a
  destinação é o único passo que esta feature acrescenta.
- **FR-8613**: A concorrência concomitante MUST contar as vagas acrescidas da ampla: quem é titular da
  ampla por vaga acrescida MUST ser excluído do preenchimento da reservada em que também concorre,
  como o titular de vaga publicada (a FR-252 e a FR-253 da `016`). O ato que muda a ampla MUST tornar
  obsoletas as apurações das reservadas que essa exclusão alcança, e MUST emiti-las depois da
  apuração da ampla quando o acréscimo for a única causa de obsolescência.
- **FR-8614**: O próprio ato MUST emitir as apurações seguintes de todo recorte que ele muda — os
  destinados e as reservadas da `FR-8613` — quando o acréscimo for a única causa de obsolescência de
  cada um; com qualquer outra causa num deles, MUST gravar o acréscimo, deixar obsoletas as apurações
  afetadas, e dizer, recorte a recorte, qual ato falta (a FR-2454 da `097`).
- **FR-8615**: Quando um acréscimo fizer titular de um recorte quem já tem convocação noutro recorte do
  Perfil, o sistema MUST aplicar a **regra de prevalência** declarada para o Perfil, que distingue
  **convocação pendente** (em aberto) de **ocupação confirmada** (atendida), e que diz, para cada uma,
  se a pessoa **mantém a vinculação da primeira chamada** ou é **reenquadrada na ampla**. A regra MUST
  ser declarada pela mesma via da sequência — publicada no Edital ou transcrita pela comissão —, com o
  item do Edital ou da norma que a funda, e MUST NOT ser presumida pelo sistema: nem a primeira
  convocação como critério automático, nem a concorrência concomitante da `016` aplicada por cima de
  ato praticado (CA-06, `D-007`).
- *Esta entrega e a D-007*: enquanto a D-007 estiver pendente, a regra de prevalência não se declara
  — nem publicada nem transcrita —, e o reenquadramento da `FR-8633` não existe como ato. Vale sempre a
  `FR-8632` (`research.md`, T-008).
- **FR-8632**: Sem regra de prevalência declarada, a prévia MUST mostrar, nominalmente, quem o caso
  alcança e o impacto nas duas listas, e a confirmação do acréscimo MUST ser recusada, dizendo que a
  regra falta — como a `FR-8609` recusa sem sequência (CA-15). Acréscimo que não produz o caso MUST
  seguir sem ela.
- **FR-8633**: Com a regra *mantém a vinculação*, a pessoa MUST NOT contar como titular do outro
  recorte, a vaga dela ali MUST ir ao próximo elegível daquela ordem, e a prévia MUST dizê-lo
  nominalmente. Com a regra *reenquadra na ampla*, o reenquadramento MUST ser **ato próprio da
  comissão**, e não efeito da conta: com prévia do impacto nas duas listas, motivo, autor, instante e
  trilha; ele encerra a convocação no recorte reservado com desfecho que diz o reenquadramento,
  devolve a vaga reservada ao próximo da lista dela, e só então a pessoa conta na ampla. Em nenhum
  caso uma pessoa MUST ter duas convocações abertas nem duas ocupações no mesmo Perfil (SC-3002).

### A prévia e o ato

- **FR-8616**: Antes da confirmação, a tela MUST declarar, para cada vaga do acréscimo, a posição da
  sequência que ela consome, o recorte de destino e quem a ordem daquele recorte alcança para ela,
  nominalmente, com a concorrência concomitante e a `FR-8615` já aplicadas; os acréscimos anteriores
  do Perfil com as posições que consumiram; as apurações vigentes que o ato sucede; e que as apurações
  seguintes serão emitidas pelo ato, com o autor e o motivo que levarão.
- **FR-8617**: A confirmação MUST carregar a identidade da prévia — a sequência vigente, as posições
  consumidas e as apurações vigentes de todos os recortes que o ato muda; se qualquer uma tiver mudado
  entre a prévia e a confirmação, o ato MUST ser recusado sem gravar nada, e a tela MUST mostrar a
  prévia nova (a FR-2457 da `097`). O ato MUST ser idempotente pela chave da requisição (a FR-2458 da
  `097`), e nenhuma posição MUST ser consumida duas vezes.
- **FR-8618**: Em Perfil sem linha de Modalidade, o acréscimo MUST continuar exatamente como na `097`,
  sem sequência, e as recusas da `097` para esse Perfil MUST continuar valendo.

### Desfazer

- **FR-8619**: O desfazimento da FR-2460 da `097` MUST, em Perfil com sequência, citar o acréscimo do
  Perfil e devolver à sequência as posições que ele consumiu, da última para a primeira; o recorte de
  cada posição devolvida MUST perder a vaga correspondente. A posição devolvida MUST ser a primeira
  consumida pelo acréscimo seguinte, de modo que a sequência nunca salte nem repita posição (`D-005`).
- **FR-8620**: O desfazimento MUST ser recusado quando deixaria qualquer recorte afetado com menos
  vagas efetivas do que pessoas com convocação em aberto ou atendida nele, e a recusa MUST dizer o
  recorte e o desfecho a registrar antes (a FR-2462 da `097`, recorte a recorte).

### Quem pode, onde, e o que se registra

- **FR-8621**: Registrar e substituir a sequência, acrescentar e desfazer MUST exigir a mesma
  autorização e a mesma verificação de escopo da FR-2465 da `097` — a gestão da comissão do Processo
  —, validadas no servidor, e MUST NOT criar autoridade nova.
- **FR-8622**: Sequência, substituição, acréscimo e desfazimento MUST entrar na trilha de auditoria do
  Processo com ator, ação, Perfil, posições consumidas ou devolvidas antes e depois, recortes
  destinados com a quantidade de cada um, fundamento ou motivo, apurações anteriores e seguintes,
  instante e correlação.
- **FR-8623**: Os atos desta feature MUST preservar o quantitativo publicado de cada recorte —
  inclusive zero —, a classificação, as ordens, as versões do Edital, e as convocações e desfechos já
  praticados (CA-14).
- **FR-8624**: As convocações feitas fora do sistema antes desta entrega MUST entrar **pelos atos que
  já existem**, na ordem real e antes do primeiro acréscimo novo do Perfil: o acréscimo pela sequência,
  com a origem, o fundamento e a data em que cada vaga surgiu; a convocação, pelas mesmas verificações
  de ordem, apuração, déficit e idempotência da convocação comum; e o desfecho, quando houver. Como os
  atos de hoje gravam o instante do registro, a chamada externa MUST levar um **registro complementar**,
  na mesma transação, que distinga a **data do ato ou da publicação original**, a **data do registro no
  sistema**, o **documento comprobatório** e o **responsável pelo registro**; o prazo da chamada MUST
  correr da data original, e nada MUST ser enviado ao candidato. A chamada externa MUST ser recusada
  quando a pessoa já tiver chamada pendente ou atendida noutro recorte do Perfil (`D-008`, item 2;
  `research.md`, conferência 2).
- **FR-8626**: Ao registrar a sequência, a comissão MUST declarar se o Perfil teve convocação fora do
  sistema. Declarada, o primeiro acréscimo que não registre a história MUST ser recusado até que a
  comissão declare a história registrada; o sistema MUST NOT recomeçar a sequência sem saber quem já
  foi chamado.

### A Revisão

- **FR-8625**: O aviso da FR-2475 da `097` MUST deixar de dizer que o acréscimo não alcança Perfil com
  Modalidade reservada, e MUST passar a dizer que o acréscimo nesse Perfil exige a sequência de
  convocação — a publicada pelo próprio Edital (`FR-8629`) ou, sem ela, a transcrita na ocupação. Editais já publicados MUST NOT ser reavaliados nem republicados
  (a FR-2476 da `097`).

### A tela

- **UX-1080** — **A sequência mora na ocupação, ao lado do quadro que ela reparte.** As posições
  aparecem em ordem, as consumidas marcadas com o acréscimo que as consumiu, e a próxima livre
  destacada. Nunca uma porcentagem.
- **UX-1081** — **A prévia fala de vagas e de pessoas, uma linha por vaga.** *"1ª vaga → ampla
  concorrência: Maria S., 1ª da ordem"*; *"2ª vaga → PcD: a ordem da PcD não tem ninguém; o Edital
  declara a volta à ampla"*.
- **UX-1082** — **O botão diz o número.** *"Acrescentar 5 vagas"*, *"Registrar sequência de 5
  posições"*, *"Desfazer 1 vaga"*, como a UX-222 da `097`.
- **UX-1083** — **Sem sequência, a tela diz o que falta, e não esconde o formulário.** Em Perfil com
  Modalidade e sem sequência, a ocupação mostra a frase da recusa e o caminho para registrar a
  sequência, em vez da recusa genérica de hoje.
- **UX-1084** — **Na elaboração, a sequência mora ao lado do quadro, e o documento a escreve por
  extenso.** *"1ª vaga: ampla concorrência; 2ª: pessoa com deficiência; …; depois da 5ª, recomeça da
  1ª"* — nunca só siglas, e nunca percentual.

### Key Entities

- **Sequência de convocação**: lista ordenada de posições de um Perfil, cada uma nomeando um recorte do
  quadro, com regra de fim. Tem duas origens: **publicada**, conteúdo do Edital declarado na elaboração
  e mudado só por Retificação; ou **transcrita**, ato de execução da comissão com fundamento, autor e
  instante, append-only e substituível só preservando o prefixo consumido, para o Edital publicado sem
  ela. Leva junto, quando declaradas, a regra de falta de candidato (`FR-8611`) e a regra de
  prevalência (`FR-8615`).
- **Reenquadramento na ampla**: ato da comissão, sob a regra de prevalência que o manda, que encerra a
  convocação num recorte reservado e passa a pessoa à ampla, com prévia das duas listas, motivo e
  trilha (`FR-8633`).
- **Acréscimo do Perfil**: o ato que traz N vagas a um Perfil com sequência e as destina posição a
  posição. Produz, em cada recorte destinado, a vaga acrescida da `097`.
- **Vaga acrescida** (existe, `097`): passa a ser produzida também pela destinação, num recorte de
  Modalidade.
- **Apuração de ocupação** (existe, `016`/`097`): lê as vagas acrescidas por recorte; a concorrência
  concomitante passa a contar as da ampla.
- **Convocação** (existe, `019`/`050`): não muda.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-3000**: O cenário do 98/2026 fecha pela interface administrativa, sem shell, banco nem
  Retificação: registrar a sequência, acrescentar 5 vagas, convocar os titulares de cada recorte
  destinado, registrar um não atendimento e convocar o seguinte do mesmo recorte.
- **SC-3001**: Para toda partição de N vagas em acréscimos sucessivos (de 1 a N atos), **sem
  desfazimento entre eles**, as efetivas de cada recorte são iguais às de um acréscimo único de N —
  conferido para todo N até o comprimento de duas voltas da sequência.
- **SC-3002**: Nenhuma pessoa é titular de dois recortes nem recebe duas convocações para a mesma
  finalidade, em nenhuma combinação de acréscimos, desfechos e desfazimentos dos cenários de
  aceitação.
- **SC-3003**: Nenhum acréscimo é confirmado em Perfil com linha de Modalidade sem sequência
  registrada, e nenhuma sequência é gravada sem fundamento.
- **SC-3004**: Para toda apuração de um recorte, a diferença entre efetivas e publicadas é igual às
  vagas acrescidas que a destinação lhe deu e que ela leu, menos os desfazimentos lidos, mais os
  movimentos de vaga; a conferência vale também para a apuração antiga relida.
- **SC-3005**: Prévia e ato do acréscimo têm custo de consulta que não cresce com o número de
  acréscimos registrados, com o comprimento da sequência nem com o tamanho das ordens.
- **SC-3006**: Um Edital novo de cadastro de reserva com cotas fecha o cenário da `SC-3000` pela
  sequência publicada, sem transcrição: elaborar, publicar, ler a sequência no documento, acrescentar
  e convocar.

### Critérios de aceitação do PS-CR-001

Os dezesseis cenários do roteiro PS-CR-001 entram como critérios de aceitação candidatos. A coluna da
direita diz onde esta spec os cobre.

| ID | Cenário | Onde |
|---|---|---|
| CA-01 | Zero vagas e cadastro de reserva sem acréscimo | nada a convocar; comportamento atual (`FR-8623`) |
| CA-02 | Perfil exclusivamente geral recebe vagas | US1 cenário 3, `FR-8618` |
| CA-03 | Perfil com cotas recebe vagas supervenientes | US2 cenário 1, `FR-8607` |
| CA-04 | Cotista bem classificado na lista geral | US2 cenário 3, `FR-8613` |
| CA-05 | Vagas reservadas e gerais simultâneas | US2 cenário 1, `FR-8608` |
| CA-06 | Mesmo candidato em duas listas | US2 cenário 3, `FR-8613`, `FR-8615` a `FR-8633` |
| CA-07 | Cinco vagas e cinco classificados | US2 cenário 6, `FR-8616` |
| CA-08 | Candidatos insuficientes ou fora do corte | US2 cenário 6; o corte continua o da `162` |
| CA-09 | Desistência ou não atendimento | US2 cenário 5, `FR-8610` |
| CA-10 | Novo acréscimo após chamadas anteriores | US2 cenário 2, `FR-8608`, `SC-3001` |
| CA-11 | Desfazimento de acréscimo | US4, `FR-8619`, `FR-8620` |
| CA-12 | Operações simultâneas ou repetidas | US2 cenário 7, `FR-8617` |
| CA-13 | Usuário sem autorização | US1 cenário 4, `FR-8621` |
| CA-14 | Edital anteriormente publicado | `FR-8600`, `FR-8623`, `FR-8625` |
| CA-15 | Regra normativa insuficiente | US2 cenário 4, `FR-8604`, `FR-8609` |
| CA-16 | Vagas efetivas e candidatos elegíveis | US2 cenário 1, `FR-8612` |

## Assumptions

### D-001 — A sequência é dado de execução registrado, e nunca inferido

A modalidade de cada vaga nova vem da regra do Edital, transcrita como sequência de posições; o
sistema não a calcula de percentuais nem de lei. É a razão pela qual a `097` recusou o Perfil com
modalidades — escolher um recorte é decidir a ordem de chamada —, e continua valendo: sem sequência,
o acréscimo é recusado (CA-15). Sequência é a forma que os Editais da família escrevem (*"1ª AC, 2ª
PcD, 3ª PPIQ…"*, 10.5 do 140); regra escrita só em percentuais precisa ser transcrita em posições
por quem responde por ela, ou o acréscimo continua recusado.

*Num Edital já publicado, ela mora na transcrição da comissão — decisão do usuário em 10/12/2026
(`D-008`, item 1).*

### D-002 — A destinação é cumulativa e conta vagas líquidas

A k-ésima vaga líquida do Perfil vai para a k-ésima posição. É o que faz uma vaga hoje e quatro
depois darem a mesma repartição que cinco de uma vez (seção 3.4 do PS-CR-001), e o que impede a
ampla de receber a primeira posição a cada acréscimo.

### D-003 — A vaga devolvida por desfecho não é vaga nova

O desfecho devolve a vaga ao recorte em que ela estava, e o seguinte daquela ordem é chamado. Nenhuma
posição se consome: consumir daria à reserva, ou tiraria dela, uma vaga que o Edital não criou.

### D-004 — A destinação é o único passo novo

A apuração já recebe as efetivas por recorte, aplica a reversão e a concorrência concomitante. Esta
feature destina e entrega; uma segunda conta de reversão ou de concomitância divergiria na primeira
regra nova, como o código da ocupação já registra para a prévia da classificação.

### D-005 — O desfazimento devolve posições, e a devolvida é a primeira a ser consumida de novo

*Decidida pelo usuário em 10/12/2026, pela recomendação desta spec.* O desfazimento devolve as posições que o
acréscimo citado consumiu, da última para a primeira, e o acréscimo seguinte as consome antes de
avançar. A alternativa — devolver sempre as últimas posições do Perfil, qualquer que seja o acréscimo
citado — mantém a identidade "N líquidas = posições 1 a N" sempre, mas tira a vaga de um recorte que
o desfazimento não citou e pode alcançar quem já foi chamado. Desfazer o acréscimo mais recente, que
é o caso do erro de digitação, dá o mesmo resultado nas duas.

### D-006 — A autoridade é a da ocupação, e nenhuma nova

Registrar a sequência e acrescentar exigem a gestão da comissão do Processo, como na `097`. A
transcrição é interpretação do Edital por quem conduz, e a trilha guarda o fundamento citado.

### D-007 — Quem já foi convocado e depois alcança a ampla: a regra é do Edital, e está pendente

*Decisão do usuário em 10/12/2026 sobre a forma; o conteúdo é decisão institucional pendente.* Com
vagas publicadas, a ampla e as reservadas são apuradas juntas, e a concorrência concomitante decide
de uma vez quem ocupa onde. Com acréscimos ao longo do tempo, uma vaga nova na ampla pode fazer
titular dela a cotista já convocada na PPIQ. O usuário recusou as duas saídas automáticas — manter a
primeira chamada por critério do sistema, ou migrar a pessoa em silêncio pela conta — e mandou seguir
a regra do Edital e da norma, distinguindo convocação pendente de ocupação confirmada (`FR-8615` a
`FR-8633`).

**O fundamento procurado não resolve o caso.** Lidos em 10/12/2026: o 140/2025 (10.5.2), o 173/2025
(9.5.2) e o 89/2026 (12.4 e 7.7) dizem que quem concorre à reserva participa *"simultaneamente, da
classificação geral de Ampla Concorrência, sem prejuízo da reserva legal"* — a participação dupla,
mas não o que acontece quando a ampla alcança quem já foi chamado pela reserva. O item 8.9 do
28/2026, que a `016` aplica, trata da apuração simultânea das vagas publicadas, e não de chamada ao
longo do tempo. A resposta institucional sobre a ordem de convocação (`D-009`) diz que a substituta de
uma posição sai da mesma lista, mas não trata do caso. **Pendente, para decisão institucional**: para
convocação pendente e para ocupação confirmada, mantém-se a vinculação ou reenquadra-se na ampla. Até
lá, a `FR-8632` recusa o acréscimo que produziria o caso, e só ele.

### D-008 — Três decisões de governança, tomadas pelo usuário

São do usuário, e esta spec as registra como ele as tomou em 10/12/2026:

1. **Onde mora a sequência num Edital já publicado** — *decidida pelo usuário em 10/12/2026*:
   **transcrição pela comissão como ato de execução**, com fundamento e trilha, sem mudar o publicado,
   incluindo a volta à ampla que o texto declare. Foram descartadas a Retificação como via única —
   ela multiplicaria atos públicos para registrar o que o Edital já diz, e o 98/2026 precisaria dela
   antes da primeira vaga — e a transcrição sujeita a homologação por outra pessoa. A Retificação
   continua sendo o caminho quando a regra não está no Edital ou precisa mudar.
2. **Como entram as convocações feitas fora do sistema antes desta entrega** — *decidida pelo usuário
   em 10/12/2026*: **pelos atos que já existem** (acréscimo pela sequência, convocação por publicação
   com o registro de onde se publicou, e desfecho), na ordem real, antes do primeiro acréscimo novo.
   Foram descartadas a declaração de posições consumidas sem pessoas — o sistema ofereceria de novo
   quem já foi chamado — e deixar fora da entrega o Perfil com convocação externa, que é justamente o
   caso do 98/2026 se as cinco vagas já tiverem sido chamadas.
3. **Se a sequência de Editais futuros passa a ser campo publicado do Edital** — *decidida pelo
   usuário em 10/12/2026*: **sim, e nesta spec** (US6, `FR-8627` a `FR-8631`). A recomendação desta
   spec era registrar a direção e deixar a elaboração, a Revisão e o documento para a seguinte; o
   usuário preferiu uma entrega só, com a fonte única desde o próximo Edital. A transcrição continua
   para o acervo publicado sem sequência.

### D-009 — A resposta institucional sobre a ordem de convocação é entrada desta spec

Um documento de respostas da instituição às dúvidas sobre a ordem de convocação dos Editais de
bolsista, lido em 10/12/2026 (fora do repositório, como o PS-CR-001), responde cinco perguntas, e esta
spec as incorpora assim:

1. **A contagem é por Perfil** (ou polo): cada um começa da 1ª posição, com lista e convocações
   próprias — a sequência é do Perfil (`FR-8600`).
2. **A substituta de quem desistiu sai da mesma lista** da posição — a vaga devolvida fica no recorte
   e não consome posição (`FR-8610`).
3. **Faltando candidato na modalidade da vez, segue-se a próxima posição da tabela** (*"se não tiver
   inscritos para PCD, segue o próximo da tabela, que é o PPIQ"*). É regra diferente da reversão do
   10.5.1 do 140 e do 7.6 do 89, e por isso a `FR-8611` a admite como forma declarada, e não como
   padrão. **Pendente, para decisão institucional**: se a posição saltada fica consumida (a vaga
   seguinte vai à posição depois da que a recebeu) ou volta a ser a próxima livre.
4. **Depois da última posição, a tabela recomeça da 1ª** — a regra de fim *recomeça do início*
   (`FR-8603`), que continua declarada, e não padrão.
5. **A tabela separa os subgrupos de PPIQ** (Pretos/Pardos, Indígenas, Quilombolas). Para que a
   sequência os nomeie, o quadro do Perfil precisa tê-los como linhas; se o Edital publicou uma linha
   PPIQ só, a transcrição da tabela não fecha (`FR-8602`). **Pendente, para o plano**: verificar como o
   98/2026 e os Editais da família declaram essas linhas no GPS.

### Outras premissas

- **O corte continua decidindo quem a ordem alcança.** A `162` leu o limite do cadastro de reserva do
  corte; esta spec não o muda, e a prévia diz quantos a faixa alcança em cada recorte.
- **A validade do cadastro e o desligamento do bolsista ficam fora**, como a `097` os listou.
- **A convocação por publicação aceita publicação anterior ao registro.** A FR-876 da `050` faz o
  prazo correr do registro de onde se publicou; o plano precisa confirmar que esse registro admite data
  passada e que um prazo já vencido leva ao desfecho, e não a recusa, antes que a `FR-8624` dependa
  dele.
- **O texto do 98/2026 não foi lido.** Se ele não tiver regra suficiente para repartir vagas futuras,
  a sequência depende de ato institucional, e não desta feature (seção 6, item 0, do PS-CR-001).
- **A ordem vazia de uma Modalidade precisa existir como ordem vigente** para que a vaga destinada a
  ela seja apurada e, havendo reversão, cedida. Se a classificação de recorte sem inscrito não emitir
  ordem, o plano precisa dizê-lo antes de a `FR-8609` recusar todo Perfil com Modalidade vazia.

## Out of Scope

- Inferir sequência de percentuais, arredondamento ou lei (`FR-8604`).
- Validade do cadastro de reserva, prazo final das convocações e desligamento do bolsista depois da
  vinculação.
- Retificar o quadro como meio de convocação.
- Derivar a vaga acrescida de outro Processo deste sistema.
- A passagem da vaga reservada entre cotas antes da ampla, que é da `158`: quando ela existir, a vaga
  destinada segue por ela como a publicada (`FR-8611`).
