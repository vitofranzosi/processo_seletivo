# Feature Specification: Minhas atividades de todas as responsabilidades

**Feature Branch**: `claude/196-minhas-atividades-de-todas-as-responsabilidades`, sobre a `main` em `66a08bf5`

**Created**: 2026-12-17

**Status**: Especificada, clarificada, planejada e com tarefas em 17/12/2026 ([plano](plan.md), em
quatro incrementos; [tarefas](tasks.md), T001 a T059); nada implementado. É a **MA-1** do
plano de evolução da auditoria de experiência operacional, o primeiro incremento da onda "Minhas
atividades". As cinco decisões que mudavam esta spec (`Q-MA-1` a `Q-MA-5`) foram tomadas pelo usuário
no mesmo dia, todas na alternativa recomendada (ver *Clarifications*); as três restantes (`Q-MA-6` a
`Q-MA-8`) são de outros incrementos e ficam registradas. Em 17/12 o usuário aprovou o conceito do
W1, pediu uma iteração de UI/UX e, no mesmo dia, **aprovou a segunda iteração
([`wireframes.html`](wireframes.html)) como referência para a implementação**, com três ajustes
pontuais, já aplicados — o que respondeu as `Q-MA-9` a `Q-MA-13` (D-011 a D-015). O usuário pediu o plano
em seguida; a validação com pessoas (SC-3609), que confirma os limiares de escala, ficou por decidir,
e o plano os mantém em constantes.

**Input**: a auditoria de experiência operacional de 17/12/2026
(`doc/auditoria-experiencia-operacional-2026-12-17.md`, seções 4 e 11) e o seu plano de evolução
(`doc/auditoria-experiencia-operacional-2026-12-17/plano-de-evolucao.md`, seções 1, 3, 4 e 6) — os
dois ainda fora da `main` quando esta spec foi escrita. A matriz de cobertura operacional da
auditoria, núcleo dos requisitos, foi copiada para esta pasta:
[`matriz-de-cobertura.md`](matriz-de-cobertura.md). **Toda citação "linha N" desta spec é uma linha
daquela matriz.** A [rastreabilidade](rastreabilidade.md) liga cada linha a um requisito e a um
cenário de treinamento.

Em 17/12/2026, depois de ler o relatório, o usuário decidiu:

> Minhas atividades é o ponto de entrada unificado das pendências operacionais da pessoa, qualquer
> que seja a origem da responsabilidade: papel na unidade, comissão, presidência, alocação,
> designação. Derivada do estado real, sem tarefa persistida nem motor de workflow, e sem virar
> catálogo de ações possíveis. A relação com a `161` deve ser avaliada para não sobrepor.

E, para a sequência: **um incremento validado de cada vez**; a validação com pessoas vem antes de
consolidar decisão de interface que dependa de hipótese de comportamento.

> **Faixa de identificadores.** Esta spec abre em **FR-9800**, **SC-3600** e **UX-1500**. O teto
> medido em 17/12/2026, na `main` (`66a08bf5`), nas branches locais e remotas, nos PRs abertos (#635
> e #636, só de documentação) e nas worktrees desta máquina, era o requisito nove mil setecentos e
> quarenta e um, o critério três mil quinhentos e quatro e a diretriz mil quatrocentos e cinco, da
> `195` e da `194`. Nenhuma worktree tinha pasta acima da `195`. A faixa começa na centena redonda
> acima do teto. As decisões começam em `D-001`; as perguntas ao usuário são `Q-MA-1` a `Q-MA-13`.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela
> feature ("a FR-6907 da `161`"). Uma decisão de outra feature é citada pelo número por extenso e pela
> feature ("a decisão 004 da `160`"), porque a varredura de citações exige que todo `D-` escrito seja
> desta spec. As decisões do estudo de Minhas atividades são citadas pela ordem ("a 2ª decisão do
> estudo"), como a `160` as cita.

---

## Por que esta feature existe

O GPS já sabe, Edital por Edital, o que está pendente e qual papel o pratica. O Centro de Controle
mostra, com a marca SUA, o que é da pessoa que olha. Minhas atividades (`160`) reúne entre Editais
**parte** disso: o que é da pessoa por presidência, por alocação à Etapa e por alocação à
conferência. O que é dela por **papel na unidade** ficou de fora, de propósito (a decisão 004 da
`160`): uma cobertura parcial do papel "ensina a confiar numa lista incompleta".

A auditoria de 17/12 mostrou que a lista incompleta já existe, e são duas — a faixa "Ações
disponíveis para você", da Lista de Processos (`104`), e Minhas atividades —, e que o trabalho que
nenhuma das duas mostra é justamente o que trava o certame:

- **A Publicadora lê "Nada depende de você agora"** com "Publicar o resultado" pendente no Centro
  do SIM04 (linha 61, **[obs]**). Com 22 Processos em andamento, quem publica só descobre abrindo
  Edital por Edital. A mesma faixa que lhe mostra "Conferir e publicar o Edital" não mostra o
  resultado.
- **Quem resolve um impedimento não é chamado.** A presidência lê "Quem resolve: quem elabora
  Retificações", sem link; o Elaborador não recebe nada (linhas 29, 41, 45, 58, 77).
- **A instrução do recurso não é atividade de ninguém** (linha 67a): só a presidência ou o Gestor
  podem fazê-la, e o Julgador decide sem ela.
- **A formalização** — definir os documentos, designar quem recebe, exportar — está no Centro e não
  em lista pessoal nenhuma (linhas 82–84).
- **O Gestor** lê no Centro "2 ações são suas", e a Minhas atividades dele está vazia.

O objetivo da onda, nas palavras da decisão de 17/12: o GPS deixar de ser um sistema que **permite**
gerenciar processos seletivos e passar a ser um sistema que **conduz** a execução deles. Esta spec
faz a primeira parte: **toda pendência que o GPS já sabe que é de alguém chega à lista desse
alguém**, uma vez, com a base, o lugar e a saída.

### O que esta spec cobre, e o que fica fora

**Cobre:**
- as bases de vínculo — presidência, alocação à Etapa, alocação à conferência, designação para a
  formalização — e os papéis da unidade — Gestor, Elaborador, Homologador, Publicador, Julgador de
  recursos, quem administra acessos e quem publica comunicado; o Exportador de matrículas fica fora
  nesta entrega (`Q-MA-5`);
- três grupos, na linguagem que o usuário propôs — **Requerem sua ação**, **Impedidas** e **Aguardando
  prazo** —, com o bloco **Se for preciso** fora da contagem;
- a distinção, em texto, entre o que está **disponível ao papel** ("como Publicador") e o que está
  **atribuído à pessoa** ("pela presidência", "designada a você");
- uma linha por ato sobre um objeto, com as bases juntas, quando a pessoa acumula papéis;
- as derivações novas que a matriz pede: publicar o resultado e as inscrições, retificar como saída
  de impedimento, instruir o recurso, a formalização, os pré-requisitos da comissão, os atos de
  antes da publicação e o encerramento do Processo cujos Editais são todos finais (`Q-MA-4`);
- a absorção da faixa da Lista de Processos (`104`), que vira uma linha que aponta a página
  (`Q-MA-2`);
- o orçamento de consultas por papel, preso em teste;
- a matriz como artefato conferido: natureza nova da derivação sem linha na matriz reprova a suíte.

**Fica fora:**
- **o que está com outra pessoa** e a pessoa coordena: é a **MA-2**, que lê o resolvedor de
  responsáveis da `161`. Esta spec não nomeia ninguém além de "você";
- **as ações opcionais** — retificar por iniciativa, avisar os candidatos, acrescentar vaga, Kit,
  relatório, revogar homologação, cancelar (linhas 66, 78, 88): são a **OP-2**, ações por intenção.
  Minhas atividades não é catálogo do que é possível;
- **os nomes dos atos**: a página diz o que a derivação diz (a decisão "a linha é a célula" da
  `160`). Mudar o nome é a **U2**, na fonte;
- **o julgamento cego**: o que o Julgador vê do contestado é norma (`Q-MA-7`). Esta spec só torna a
  instrução visível como atividade;
- **prazo inventado, "atrasado", contador na barra, e-mail novo, tarefa gravada** — continuam fora,
  como na `160`;
- o pouso do login institucional, que continua na Lista (6ª decisão do estudo).

## Clarifications

### Session 2026-12-17 (decisões do usuário, já tomadas)

Registradas no plano de evolução, depois da leitura do relatório da auditoria:

- Q: Minhas atividades cobre os papéis da unidade? → A: **Sim, todas as responsabilidades**, qualquer
  que seja a origem (decisão 1 de 17/12). Cai a decisão 004 da `160` ("só as bases de vínculo, mesmo
  nos Editais presididos") e a exclusão dos "atos que são só acesso"; a 7ª decisão do estudo
  (formalização fora) é revista; a 2ª (o Gestor sem a condução) é revista na medida da `Q-MA-1`.
  Ficam as decisões 005 (a linha é a célula), 006 (o mesmo ato agrupa), 007 (a data é o fim de uma
  espera) e 008 (a Lista sem número) da `160` (D-001).
- Q: Como a página sabe o que é da pessoa? → A: **Pelo estado real, derivado a cada leitura**, sem
  tarefa persistida, sem motor de workflow e sem catálogo de ações possíveis (D-002).
- Q: Ações opcionais entram? → A: **Não.** São a entrada por intenção (decisão 3 de 17/12; a OP-2).
- Q: Ordem do trabalho? → A: correções (U1) → **Minhas atividades (esta)** → operação → composição →
  Guia. Um incremento validado de cada vez (decisão 8 de 17/12).
- Q: Validar com pessoas? → A: **Antes de consolidar decisão de interface que dependa de hipótese de
  comportamento** (decisão 7 de 17/12): o W1 revisto, antes do plano desta spec (SC-3609).

### Perguntas ao usuário (abertas em 17/12/2026)

As cinco primeiras mudavam esta spec, e foram respondidas na sessão seguinte; ficam aqui com as
alternativas que foram postas, para que se saiba o que se descartou. As três últimas são da seção 6 do
plano e não mudam esta spec: ficam registradas, abertas, para não se perderem.

- **Q-MA-1 — O Gestor recebe a condução sempre, ou só onde não há presidência ativa?** (seção 6, item
  3 do plano.) Hoje o Centro trata o Gestor como quem conduz em todo Edital da unidade ("2 ações são
  suas", **[obs]**), e Minhas atividades não lhe mostra nada (a 2ª decisão do estudo). As duas
  telas discordam. Alternativas: **(a, recomendada)** só nos Processos **sem presidência ativa**, e o
  Centro passa a dizer o mesmo — a regra de "sua" é uma só nas duas telas; é a regra que o CPF
  coincidente já segue (linha 17) e não transforma a lista do Gestor no inventário da unidade
  (22 atos em 12 Editais, medido pela `160`); **(b)** sempre, em todo Processo da unidade, com a base
  "por gestão"; **(c)** nunca, como hoje, e o Centro deixa de marcar SUA para o Gestor. **Respondida: (a).** Requisitos:
  FR-9806, FR-9807, SC-3601 (terceiro caso).
- **Q-MA-2 — A faixa da Lista de Processos, depois desta spec.** (Seção 6, item 2.) Alternativas:
  **(a, recomendada)** a faixa some, e no lugar fica **uma linha** que aponta Minhas atividades, sem
  número (a decisão 008 da `160` continua); **(b)** a faixa continua com os itens de hoje, como resumo
  que aponta a página; **(c)** a faixa continua igual. **Respondida: (a).** Requisitos: FR-9842, FR-9843, SC-3608.
- **Q-MA-3 — "Continuar a elaboração" e a Retificação em curso: todo Elaborador da unidade, ou só
  quem as iniciou?** (Linhas 1, 10 e 11 da matriz.) Alternativas: **(a, recomendada)** todo
  Elaborador da unidade, porque a tela aceita qualquer um (a base é a que a tela aceita, como a
  FR-6916 da `161`) e a equipe inicial é de duas ou três pessoas; a linha diz quem iniciou; **(b)** só
  quem iniciou, e os demais Elaboradores não a veem; **(c)** quem iniciou em "Requerem sua ação", e os
  demais não. **Respondida: (a).** Requisito: FR-9822.
- **Q-MA-4 — Encerrar o Edital e o Processo entram como atividade?** (Linhas 85 e 86.) O plano põe
  "encerrar sem pendência" entre as ações opcionais, e a matriz propõe AÇÃO "quando todas as listas
  concluíram" e "quando todos os Editais são finais". Alternativas: **(a, recomendada)** entra só o
  **encerramento do Processo cujos Editais são todos finais** (linha 86): é o único estado em que não
  resta outra coisa a fazer e o Processo fica aberto para sempre se ninguém o encerrar; o do Edital
  fica fora, porque a validade do processo seletivo (`187`) mantém a convocação possível depois de
  todas as listas concluídas, e "pode encerrar" seria um convite errado; **(b)** entram os dois, nas
  condições da matriz; **(c)** nenhum, e a `160` continua ("o encerramento nunca é linha"). **Respondida: (a).** Requisito: FR-9827.
- **Q-MA-5 — A exportação para a matrícula entra?** (Linha 81.) O GPS observa a exportação (ela
  registra a geração do arquivo), mas a matriz pergunta se a unidade a trata como rotina, e a
  formalização da `117` é hoje o caminho ao setor. Alternativas: **(a, recomendada)** fica fora
  nesta entrega, dita na nota de cobertura, até a unidade declarar que exporta para a matrícula
  como rotina; **(b)** entra como AÇÃO do Exportador de matrículas quando há população convocada que
  nenhuma geração alcançou. **Respondida: (a).** Requisito: FR-9828.
- **Q-MA-6 — Os nomes dos atos** (seção 6, item 1; é a **U2**): o nome simples do Centro, o termo do
  GPS, ou os dois na mesma linha? Esta spec não depende da resposta: a página diz o que a derivação
  diz, e a U2 muda na fonte. Recomendação do plano: implementar a U2 antes ou junto, porque as duas
  mexem na mesma derivação.
- **Q-MA-7 — O julgamento cego** (seção 6, item 4): o Julgador passa a ver a avaliação contestada,
  ou a instrução fica obrigatória antes do julgamento? É norma (o escopo institucional do recurso, da
  `018`), e não interface. Esta spec só põe "Instruir o recurso" na lista de quem instrui (FR-9819).
- **Q-MA-8 — A U1 vai com ou sem spec** (seção 6, item 5)? Não é desta spec; a U1 corre em sessão
  própria, em paralelo, e não toca os mesmos arquivos de especificação.

### Perguntas da segunda iteração do W1 (abertas e respondidas em 17/12/2026)

O usuário aprovou o conceito do W1 e pediu, antes de consolidar a interface, uma iteração de UI/UX
que fizesse da página uma central de trabalho, e não uma listagem: hierarquia entre ação, contexto,
responsabilidade, prazo e situação; linhas menos densas; atividades vencidas onde houver prazo
efetivamente estabelecido; filtros por Edital, papel e situação; comportamento com 3, 15, 32 e 50
atividades; e "Aguardando outros responsáveis" no lugar de "Com outra pessoa". A iteração está em
[`wireframes.html`](wireframes.html). Cinco pontos dela revisitavam o que estava escrito; foram
respondidos na sessão seguinte, pela aprovação do wireframe.

- **Q-MA-9 — "Vencida"** (G-1 do wireframe): a linha diz "Vencida" só quando o Edital publicado
  vincula **por estrutura** uma data àquele ato — o Evento do Cronograma ligado à Etapa e, na Etapa
  com publicação própria, as datas do preliminar e do definitivo —, com a origem; nunca data
  calculada nem lida do texto de um Evento. Revê a decisão 007 da `160` e a FR-9837 só nesses atos.
  Conferido no código: o tipo do Evento é texto livre; recurso, ordem, corte e convocação não têm
  data por ato.
- **Q-MA-10 — A espera da própria pessoa** (G-2): "Aguardando prazo" inclui as atividades da pessoa
  que ainda não podem ser feitas (o definitivo à espera do fim do prazo recursal, para o Publicador),
  além das esperas de quem conduz. Revê a D-010.
- **Q-MA-11 — O resumo no alto** (G-3): quatro números numa barra só, que é também o filtro de
  situação, com os grupos visíveis quando nenhum filtro está ativo. Revê a UX-711 da `160` e a
  UX-1500.
- **Q-MA-12 — Filtro por papel e agrupar por Edital** (G-4): o filtro por papel só a quem tem mais de
  uma base; agrupar por Edital como opção a partir de ~30 atividades; grupo longo mostra 8 linhas e
  "mais N". Revê a FR-6886 e a decisão 011 da `160`; os limiares saem da validação (SC-3609).
- **Q-MA-13 — O nome do grupo da MA-2** (G-5): "Aguardando outros responsáveis", só a quem conduz o
  Edital, sem botão de ação. Revê o nome que a D-005 reserva.

### Session 2026-12-17 (perguntas `Q-MA-1` a `Q-MA-5`, respondidas pelo usuário)

- Q: O Gestor recebe em Minhas atividades os atos de condução de quais Processos (`Q-MA-1`)? → A: **Só
  dos Processos sem presidência ativa, e o Centro passa a dizer o mesmo** (alternativa (a)). FR-9806,
  FR-9807.
- Q: O que acontece com a faixa "Ações disponíveis para você" da Lista de Processos (`Q-MA-2`)? → A:
  **Vira uma linha que aponta Minhas atividades, sem número** (alternativa (a)). FR-9842, FR-9843.
- Q: "Continuar a elaboração" e a Retificação em curso ou devolvida aparecem para quem (`Q-MA-3`)? →
  A: **Para todo Elaborador da unidade, com quem iniciou dito na linha** (alternativa (a)). FR-9822.
- Q: Encerrar o Edital e o Processo entram como atividade (`Q-MA-4`)? → A: **Só o Processo cujos
  Editais são todos finais**; o do Edital fica fora (alternativa (a)). FR-9827.
- Q: A exportação para a matrícula entra (`Q-MA-5`)? → A: **Fica fora por ora**, dita na nota de
  cobertura, até a unidade declarar que exporta para a matrícula como rotina (alternativa (a)).
  FR-9828.

### Session 2026-12-17 (o W1 revisto, aprovado pelo usuário)

- Q: A segunda iteração do W1 vale como referência para a implementação? → A: **Sim.** "Minha
  recomendação é aprovar esse wireframe como referência para a implementação. Não vejo necessidade de
  outra rodada extensa de redesign." Isso responde as `Q-MA-9` a `Q-MA-13` na alternativa desenhada:
  "Vencida" só com data estrutural (D-011), a espera da própria pessoa em "Aguardando prazo" (D-013),
  o resumo que filtra e os filtros por papel e Edital (D-014), e "Aguardando outros responsáveis" como
  nome do grupo da MA-2 (D-005). UX-1505.
- Q: Como se ordena "Requerem sua ação"? → A: **Vencidas primeiro; depois as de prazo mais próximo; a
  antiguidade do Edital é critério secundário** (ajuste 1 do usuário). D-012, FR-9833.
- Q: A decisão condicional ("Chamar a próxima da fila", "se for preciso") conta como ação obrigatória?
  → A: **Não**: "não deveria inflar o contador de atividades que requerem ação obrigatória" (ajuste 2).
  D-012, FR-9825.
- Q: A estrutura horizontal serve a notebooks e celulares? → A: **Validar** (ajuste 3). Medida em
  17/12, em seis larguras de 1440 a 375 px, sem rolagem lateral nem texto transbordando, depois de
  duas correções (D-015, UX-1503, UX-1507; tabela na seção D do wireframe).

### Session 2026-12-18 (a Retificação como saída, decidida pelo usuário)

- Q: Medida a Retificação como saída (FR-9848: nenhuma das oito linhas é só de conteúdo, e derivar
  os 21 Editais publicados da cópia da auditoria custou 2181 consultas ao Elaborador), qual caminho?
  → A: **Manter no Centro.** A saída continua no Centro de Controle do Edital e em "Impedidas" de
  quem conduz, com "resolve quem elabora Retificações"; o Elaborador **não** recebe "Retificar o
  Edital" em Minhas atividades. A parte do Elaborador na FR-9816 e na SC-3611 fica fora desta
  entrega (R-012).

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Quem publica vê o que espera publicação, em todos os Editais (Priority: P1)

A Publicadora abre Minhas atividades. Em **Requerem sua ação** ela lê "Publicar o resultado ·
Edital SIM04/2026 · Perfil … · lista …", com "como Publicadora", e o botão leva ao ponto da tela de
publicação. Em outro Edital, "Publicar a relação de inscrições recebidas". Ela não abre Edital
nenhum para saber.

**Why this priority**: é o caso que motivou a revisão da decisão 004 da `160`, visto ao vivo: o
resultado pronto, ninguém o publicando, e a pessoa que publica lendo "Nada depende de você agora".

**Independent Test**: com a identidade do Publicador num banco em que um Edital tem a ordem emitida
e o resultado não publicado, a página lista "Publicar o resultado" com o link da tela de publicação;
com a identidade de quem não tem o papel na unidade, a linha não aparece.

**Acceptance Scenarios**:

1. **Given** o SIM04 com a ordem emitida e o resultado não publicado, **When** a Publicadora abre a
   página, **Then** "Requerem sua ação" tem "Publicar o resultado", com o Edital, o lugar, a base
   "como Publicadora" e o link com âncora da mesma célula que o Centro lhe marca SUA.
2. **Given** o mesmo ato pendente em três Editais, **When** a página é lida, **Then** é uma linha que
   diz "3 Editais" e abre a lista deles (a decisão 006 da `160`).
3. **Given** a Publicadora de outra unidade, **When** ela abre a página, **Then** a linha não
   aparece.
4. **Given** o resultado definitivo que espera o fim do prazo recursal, **When** a Publicadora abre
   a página, **Then** ele não está em "Requerem sua ação": está em "Aguardando prazo", "disponível em
   ‹data›", com a origem da data; quem conduz o vê no mesmo grupo (D-013).
5. **Given** a relação de inscrições a publicar (`148`), **When** a Publicadora abre a página,
   **Then** lê "Publicar a relação de inscrições recebidas", e, depois do recurso do preliminar, "Publicar
   a homologação das inscrições".

---

### User Story 2 — Um impedimento chega a quem o resolve, e a quem conduz com a saída (Priority: P1)

A presidência lê em **Impedidas**: "Congelar a relação — a data da extração não está no Edital ·
resolve quem elabora Retificações". A linha não diz "ninguém precisa agir": diz quem resolve e leva
à saída. O Elaborador da unidade encontra a mesma saída no Centro de Controle do Edital (decisão de
18/12: a Retificação como saída não entra em Minhas atividades dele).

**Why this priority**: hoje o impedimento fica com quem não pode resolvê-lo, e quem pode não sabe
dele. O certame para sem que ninguém seja chamado.

**Independent Test**: num Edital com a extração sem data, a presidência vê a linha em "Impedidas"
com quem resolve.

**Acceptance Scenarios**:

1. **Given** uma célula *Impedido* cuja saída é uma Retificação (linhas 29, 41, 42, 45, 47, 58, 60,
   77), **When** quem conduz abre a página, **Then** a linha está em "Impedidas", diz o motivo e
   "resolve quem elabora Retificações", e nunca está em "Aguardando prazo".
2. *(Fora desta entrega, pela decisão de 18/12: o Elaborador recebendo "Retificar o Edital" em
   Minhas atividades. A saída fica no Centro de Controle do Edital.)*
3. **Given** "Publicar o resultado" impedido por algo que quem conduz resolve (linha 63), **When**
   quem conduz abre a página, **Then** vê o ato de saída em "Requerem sua ação"; **and when** a
   Publicadora abre a sua, **Then** vê "Publicar o resultado" em "Impedidas", com quem resolve.
4. **Given** um impedimento que a derivação hoje não diz quem resolve (linhas 19 e 50), **When** a
   página o mostra, **Then** diz quem resolve; se a derivação não souber, diz que o GPS não sabe, e
   não silencia.

---

### User Story 3 — Uma pessoa, vários papéis, cada ato uma vez (Priority: P1)

Numa equipe de três pessoas, a presidente também é Publicadora e Julgadora. Ela abre a página e lê
cada ato uma vez: "Publicar o resultado · pela presidência · como Publicadora". As bases aparecem
juntas na mesma linha. O que está disponível a todo Publicador da unidade diz "como Publicadora"; o
que é só dela diz "pela presidência" ou "designada a você".

**Why this priority**: sem a regra, quem acumula papéis — o caso normal da equipe inicial — leria o
mesmo ato duas ou três vezes, e uma lista com repetição ensina a pular linhas.

**Independent Test**: com uma identidade que preside um Processo e tem o papel de Publicador na
unidade, num Edital com resultado a publicar, a página tem uma linha "Publicar o resultado", com as
duas bases.

**Acceptance Scenarios**:

1. **Given** presidência e Publicador no mesmo Edital, **When** a página é lida, **Then** "Publicar o
   resultado" é uma linha, com "pela presidência · como Publicadora" — no texto, e não só por cor ou
   ícone.
2. **Given** presidência e alocação à conferência (linha 74), presidência e administração de acessos
   (linha 83), presidência e Julgador (linha 67), **When** a página é lida, **Then** cada ato é uma
   linha só.
3. **Given** uma pessoa com uma só base em toda a página, **When** a página é lida, **Then** a base é
   dita uma vez, no título do grupo, e não em cada linha (a regra da FR-6885 da `160`).
4. **Given** um ato que a tela recusaria à pessoa por segregação de funções — publicar o Edital que
   ela submeteu ou homologou (linha 4) —, **When** a página é lida, **Then** a linha não aparece
   para ela, embora ela tenha o papel.

---

### User Story 4 — O recurso e a formalização ganham dono (Priority: P2)

Quem conduz o SIM08 lê "Instruir o recurso da candidata 03" em "Requerem sua ação", ao lado de
"Decidir recursos (1)" que o Julgador lê na dele. No SIM17, a presidência lê "Designar quem recebe os
documentos — ninguém está designado", e a pessoa do setor, depois de designada, lê "Exportar os
documentos de 3 pessoas aptas".

**Why this priority**: são atos que hoje só o Centro de cada Edital mostra (ou nenhuma tela), e que
fecham o certame para o candidato: o recurso decidido e a matrícula formalizada.

**Independent Test**: no C08, quem conduz vê "Instruir o recurso" e o Julgador vê "Decidir recursos";
no C17, a presidência vê "Designar quem recebe os documentos", e, designada, `treino.formalizacao` vê
a exportação com a contagem.

**Acceptance Scenarios**:

1. **Given** um recurso admitido e não instruído, **When** quem conduz abre a página, **Then** lê
   "Instruir o recurso", com o link da peça do recurso; o Julgador não a lê.
2. **Given** o mesmo recurso, **When** um Julgador de recursos da unidade abre a página, **Then** lê
   "Decidir recursos (1)", com o mesmo número do Centro; se estiver impedido naquele recurso, a tela da
   peça o diz antes do botão (FR-9802).
3. **Given** pessoas aptas sem definição dos documentos (linha 82), **When** quem conduz abre a
   página, **Then** lê "Definir os documentos que vão ao setor".
4. **Given** a definição gravada e ninguém designado (linha 83), **When** a presidência ou quem
   administra acessos abre a página, **Then** lê "Designar quem recebe os documentos", uma vez só para
   quem tem as duas bases.
5. **Given** a designação vigente e pessoas aptas não exportadas (linha 84), **When** a pessoa
   designada abre a página, **Then** lê "Exportar os documentos das pessoas aptas", com quantas
   aguardam, "designada a você".

---

### User Story 5 — O Edital antes da publicação e a Retificação, na mesma lista (Priority: P2)

O Homologador abre a página e lê "Homologar o Edital SIM01/2026 · em revisão desde 17/12/2026 (envio
para revisão)". A Elaboradora lê "Corrigir a Retificação devolvida", com o motivo da devolução. O que
hoje só a faixa da Lista mostra passa a estar na página.

**Why this priority**: com a página como ponto de entrada unificado, os atos do documento não podem
ficar numa segunda lista. Eles já são baratos (a leitura por estado da `104`).

**Independent Test**: no C01, depois do envio, o Homologador vê "Homologar o Edital" na página; depois
da homologação, a Publicadora que não homologou vê "Conferir e publicar o Edital".

**Acceptance Scenarios**:

1. **Given** um Edital em revisão, **When** o Homologador abre a página, **Then** lê "Homologar o
   Edital", com "desde" e a origem da data.
2. **Given** uma Retificação devolvida (linha 11), **When** um Elaborador abre a página, **Then** lê
   "Corrigir a Retificação devolvida", com o motivo (todo Elaborador da unidade, pela `Q-MA-3`).
3. **Given** um Processo sem comissão (linha 8), **When** o Gestor abre a página, **Then** lê
   "Constituir a comissão e designar a presidência".
4. **Given** uma Etapa sem membro alocado e com inscrição a avaliar (linha 9), **When** quem conduz
   abre a página, **Then** lê "Alocar membros à Etapa".

---

### User Story 6 — O Gestor vê a condução onde ninguém preside (Priority: P2)

*Decidida na `Q-MA-1`.* O Gestor abre a página e lê os atos de
condução dos Processos **sem presidência ativa** da unidade, com a base "por gestão, sem presidência
ativa". Nos Processos com presidência, não lê condução nenhuma, e o Centro diz o mesmo.

**Why this priority**: o Centro e a lista pessoal discordam hoje sobre o Gestor, e no Processo sem
presidência ninguém é chamado a conduzir.

**Independent Test**: dois Processos da unidade, um com presidência ativa e outro sem; o Gestor sem
vínculo vê a condução só do segundo, e o Centro do primeiro não lhe marca a condução como SUA.

**Acceptance Scenarios**:

1. **Given** um Processo sem presidência ativa com ato de condução pendente, **When** o Gestor abre a
   página, **Then** vê o ato com a base "por gestão".
2. **Given** um Processo com presidência ativa, **When** o Gestor sem vínculo abre a página, **Then**
   não vê ato de condução dele, e o Centro daquele Edital não diz que as ações de condução são suas.
3. **Given** o Gestor que preside um Processo, **When** ele abre a página, **Then** vê a condução
   daquele Processo "pela presidência", como na `160`.

---

### User Story 7 — Uma lista só (Priority: P3)

*Decidida na `Q-MA-2`.* Na Lista de Processos, a faixa "Ações
disponíveis para você" dá lugar a uma linha: "O que depende de você está em Minhas atividades", com o
link e sem número. Ninguém precisa conferir duas listas.

**Why this priority**: a duplicidade de listas pessoais é achado de média severidade; resolvê-la é
consequência da cobertura, e não a cobertura.

**Independent Test**: a Lista de qualquer identidade não tem itens de trabalho, tem o link para a
página, não tem contagem, e custa o mesmo número de consultas de hoje ou menos.

**Acceptance Scenarios**:

1. **Given** qualquer identidade, **When** ela abre a Lista, **Then** lê a linha que aponta Minhas
   atividades, sem número, e nenhuma frase que negue o que a página mostra.
2. **Given** o Julgador que chegava aos recursos pela faixa (C08), **When** ele abre a página, **Then**
   encontra "Decidir recursos" lá.

### Edge Cases

- **A pessoa acumula todas as bases** (equipe de duas pessoas): cada ato uma vez, com as bases
  juntas; a ordem da linha das bases é a da FR-9813.
- **Segregação de funções.** Quem submeteu ou homologou a versão não vê "Conferir e publicar"
  daquela versão (linha 4); a Retificação segue a mesma regra que a tela aplica a ela. A linha não
  aparece, e não aparece "impedida": a pessoa não é quem resolve.
- **Julgador impedido num recurso** (a FR-039 da `018`): o recurso continua na contagem de "Decidir
  recursos", e a tela da peça diz o impedimento antes do botão (FR-9802). Se todos os Julgadores estão
  impedidos (linha 68), quem conduz vê a linha em "Impedidas", com quem resolve.
- **Pessoa suspensa** (`107`), **papel revogado**, **vínculo inativo**, **designação revogada**: a base
  não conta. A página lê esses predicados de onde as telas os leem.
- **Papel noutra unidade.** Só os Processos das unidades em que a pessoa tem o papel; a presidência e
  as alocações, como hoje.
- **Processo encerrado ou cancelado.** Não é lido. O encerramento do Processo (`Q-MA-4`) só é linha
  com o Processo ainda aberto.
- **Edital cancelado.** Não é lido.
- **Edital não publicado num Processo presidido.** A presidência não ganha linha por presidir: os
  atos do documento são de quem elabora, homologa e publica (FR-9822).
- **Retificação em curso.** Passa a ser linha para quem pratica o passo seguinte (linhas 10–13). Revê
  o caso-limite da `160`, que a deixava só na Lista.
- **Comunicado em rascunho com a chave desligada** no ambiente: não é linha (linha 87).
- **Ato com contagem** ("Convocar 3 titulares" em dois Editais): duas linhas, como na `160`.
- **A leitura de um Edital falha.** O Edital é nomeado, com o link; a página não diz "nada depende de
  você" sem nomeá-lo (a FR-6874 da `160`, estendida a toda base).
- **Ninguém da unidade tem o papel** que um ato pede (nenhum Publicador): o ato não é de ninguém nesta
  página; quem conduz o vê como pendente com outro papel na MA-2, e o "sem ninguém" é da `161`.
- **Pessoa sem papel, vínculo, alocação nem designação.** A orientação de hoje (a FR-028 da `002`).
- **A exportação pelo setor designado e a exportação para a matrícula** são atos diferentes; só a
  primeira é linha (`Q-MA-5`).

## Requirements *(mandatory)*

### Functional Requirements

#### A. As bases: quem a página lê

- **FR-9800**: Minhas atividades MUST reunir as pendências da pessoa por **todas** as bases que dão
  um ato no GPS: as de vínculo — presidência de comissão, alocação à Etapa com inscrição atribuída,
  alocação à conferência, designação vigente para a formalização — e as de papel na unidade —
  Gestor, Elaborador, Homologador, Publicador, Julgador de recursos, quem administra acessos e quem
  publica comunicado. O Exportador de matrículas fica fora nesta entrega (FR-9828). Revê a decisão
  004 da `160` (D-001).
- **FR-9801**: Uma base MUST contar só se a tela do ato a aceitaria agora: papel vigente na unidade
  do Processo, vínculo de comissão ativo, alocação ativa, designação sem revogação, pessoa não
  suspensa. A página MUST ler esses predicados de onde as telas os leem, e MUST NOT copiá-los (como a
  FR-6916 da `161`).
- **FR-9802**: Um ato que a tela recusaria à pessoa por **segregação de funções** MUST NOT ser linha
  dela, ainda que ela tenha a base: publicar a versão que ela submeteu ou homologou (linha 4). **O
  impedimento do Julgador num recurso não se aplica à contagem**: "Decidir recursos (N)" conta todo
  recurso que espera decisão no Edital, como o Centro e a lista de Processos contam, e é a tela da
  peça que nomeia o impedimento antes de qualquer botão. É a decisão da `012` que o módulo de
  elegibilidade do recurso registra — nenhuma pergunta de impedimento por linha de listagem —, e
  perguntar na página divergiria do Centro (FR-9809).
- **FR-9803**: A página MUST ler só Processos das unidades em que a pessoa tem a base, não encerrados
  nem cancelados, e, neles, só Editais não cancelados. **Exceção, achada na implementação (17/12):**
  os atos do documento e os recursos MUST ser lidos também em Processo encerrado — só o cancelado sai
  —, porque o recurso continua julgável depois do encerramento; a faixa da `104` já os mostrava ali.
  *(Corrigida pela `256` em 30/12/2026: dizia também que o Edital encerrado continua retificável. Não
  continua: desde 01/11/2026, pelo achado A-09, Edital em estado final não recebe Retificação.)* Os atos de antes da publicação MUST vir da
  leitura por estado do documento que a faixa da `104` já faz; os de depois, da derivação do
  andamento (`127`), que lê os Editais publicados ou encerrados.
- **FR-9804**: A página MUST NOT conceder nem verificar permissão nova, e MUST NOT gravar nada —
  tarefa, estado, responsável ou marca de visto (a FR-6884 da `160` continua). O link leva à tela do
  ato, que verifica pela porta de sempre.
- **FR-9805**: Uma base de papel MUST alcançar todo Processo da unidade em que o papel vale; uma base
  de vínculo, só o Processo, a Etapa, o Perfil ou o Edital que o vínculo alcança.
- **FR-9806** *(decidida na `Q-MA-1`)*: A permissão de gerir comissões
  MUST dar ao Gestor os atos de condução **só nos Processos sem presidência ativa**, com a base "por
  gestão". Nos Processos com presidência ativa, ela MUST NOT pôr condução na lista do Gestor que não
  preside.
- **FR-9807** *(decidida na `Q-MA-1`)*: A regra de "sua" MUST ser a mesma no Centro de Controle e na
  página: o Centro MUST marcar SUA ao Gestor exatamente o que a página lhe mostra. A divergência
  observada no C14 ("2 ações são suas" e a lista vazia) MUST NOT se repetir em cenário nenhum.

#### B. As linhas: uma fonte só

- **FR-9808**: Toda linha MUST sair de uma fonte que já existe: uma célula da derivação do andamento
  (`127`) ou um item da leitura por estado do documento (`104`). A página MUST NOT escrever frase
  própria para um ato (a decisão 005 da `160` continua). Toda natureza nova desta spec MUST nascer na
  fonte, e por isso aparece também no Centro de Controle.
- **FR-9809**: **Coerência com o Centro**, estendendo a FR-6859 e a FR-6860 da `160` a toda base: toda
  linha de "Requerem sua ação" que vem da derivação MUST ser uma célula que o Centro daquele Edital
  marca SUA à mesma pessoa, no mesmo instante, com o mesmo ato, lugar e link; e toda célula SUA do
  Centro MUST ter linha na página, sozinha ou num grupo, salvo as que esta spec põe fora (FR-9835).
- **FR-9810**: A **matriz de cobertura** desta pasta MUST ser artefato conferido: toda natureza que a
  derivação ou a leitura por estado emite MUST ter linha nela, com a classe e a proposta (entra,
  e em que grupo; ou fica fora, e por quê). Natureza nova sem linha MUST reprovar a suíte. É a camada
  2 do critério "Operação e ajuda" do plano, e a que impede a lacuna da auditoria de voltar.
- **FR-9811**: Uma linha MUST valer um ato sobre um objeto. Quando a pessoa tem mais de uma base
  para o mesmo ato sobre o mesmo objeto, a página MUST mostrar **uma linha**, com as bases juntas
  (D-007).
- **FR-9812**: Toda linha MUST dizer **por que é da pessoa**, em texto: "como ‹papel›" para a base
  disponível a todo portador do papel na unidade; "pela presidência", "alocada à Etapa", "alocada à
  conferência", "designada a você" para a base atribuída nominalmente; "por gestão" para a do
  Gestor (FR-9806). A marca MUST NOT ser só cor nem ícone (D-006).
- **FR-9813**: Na linha com mais de uma base, a atribuída MUST vir antes da disponível ao papel. Com
  uma base só em toda a página, ela MUST ser dita uma vez, no título do grupo (a FR-6885 da `160`).

#### C. As naturezas novas

Cada requisito cita as linhas da matriz que cobre. A coluna "Proposta" da matriz é a regra; o
requisito só a fixa.

- **FR-9814**: **Publicar o resultado** — o preliminar e o definitivo da Etapa, o resultado do marco,
  o resultado vigente e o definitivo depois do recurso (linhas 38, 61, 62, 64) — MUST ser ação do
  Publicador da unidade. Hoje só o Centro a mostra.
- **FR-9815**: **Publicar a relação de inscrições recebidas, o preliminar da análise e a homologação
  das inscrições** (`148`; linhas 20, 21, 22) MUST ser ação do Publicador, cada uma quando o estado
  da cadeia das inscrições a admite. A homologação, antes do fim do recurso do preliminar, MUST estar
  em "Aguardando prazo", para quem conduz e para o Publicador, com a data e a origem (FR-9832).
  - *Decidida pelo usuário em 18/12/2026*, depois de pendente desde o plano (a publicação não é
    declarada pelo Edital, e cobrá-la parecia inventar regra). A regra, sem campo novo e sem
    bloqueio, está na decisão 007 da `148`, revista: a relação de recebidas em todo Edital com o período
    encerrado e inscrição enviada; o preliminar só com Etapa de análise antes da classificação
    (decisória, eliminatória, que alcança todas e que nenhum corte governa), quando ela termina; a
    homologação em todo Edital — com análise, depois do preliminar, do prazo e dos recursos; sem
    análise, direta —; a natureza posterior dispensa as anteriores; os Editais já em andamento
    também. **Exceção (opção A):** com a análise só depois da classificação, governada pelo corte
    (a forma do 77/2026), só a relação de recebidas, porque a tela da `148` recusa as outras duas.
    Ver o R-023 do research.
- **FR-9816**: Toda célula *Impedido* cuja saída é **uma Retificação** (linhas 29, 41, 42, 45, 47,
  58, 60, 77) MUST ser linha de "Impedidas" para quem conduz, com "resolve quem elabora
  Retificações" (D-008). **Fora desta entrega, por decisão do usuário de 18/12** (FR-9848, R-012): a
  ação "Retificar o Edital" para todo Elaborador da unidade em Minhas atividades. A saída continua
  no Centro de Controle do Edital.
- **FR-9817**: Toda célula *Impedido* cuja saída é **um ato de quem conduz** (linha 63, e o
  equivalente das outras publicações) MUST ser ação de quem conduz, e "Impedidas" para quem tem a base
  do ato impedido (o Publicador).
- **FR-9818**: Toda linha de "Impedidas" MUST dizer **quem resolve**, pelo papel ou pela base, e
  levar à saída quando a pessoa pode praticá-la, ou à tela do ato que explica o impedimento. Onde a
  derivação hoje não diz quem resolve (linhas 19, 50), ela MUST passar a dizer, na fonte; onde não
  souber, a linha MUST dizer que o GPS não identifica quem resolve, e MUST NOT silenciar.
- **FR-9819**: **Instruir o recurso** (linha 67a) MUST ser ação de quem conduz, para todo recurso
  admitido e não instruído, com o link da peça do recurso. A derivação MUST ganhar essa natureza na
  fonte. **Decidir recursos** (linha 67) MUST ser ação do Julgador de recursos da unidade,
  com a contagem que o Centro mostra; o impedimento num recurso é dito na tela da peça (FR-9802).
- **FR-9820**: A **formalização** MUST entrar, revendo a 7ª decisão do estudo: **definir os
  documentos que vão ao setor** (linha 82), ação de quem conduz; **designar quem recebe os
  documentos** (linha 83), ação da presidência e de quem administra acessos; **exportar os documentos
  das pessoas aptas** (linha 84), ação da pessoa com designação vigente, dita com quantas pessoas
  aguardam a exportação. *Revista pela `218` em 24/12/2026:* quantas **dos Perfis dela** (FR-12240); e a mesma
  pessoa ganha **ver quem deixou de ser apto depois de exportado**, por 60 dias (FR-12242).
- **FR-9821**: Os **pré-requisitos** que nenhuma lista deriva hoje MUST entrar: **constituir a comissão
  e designar a presidência** (linha 8), ação do Gestor no Processo ativo sem comissão ou sem
  presidência ativa; **alocar membros à Etapa** (linha 9), ação de quem conduz quando a Etapa tem
  inscrição a avaliar e nenhum membro alocado; **incluir na agenda publicada quem passou a participar**
  (linha 37), ação de quem conduz.
  *(Emendada em 30/12/2026 pela `250`, FR-15328: a linha 9 se chama "Designar avaliadores".)*
- **FR-9822** *(decidida na `Q-MA-3`)*: Os **atos do documento** — continuar
  a elaboração (linhas 1, 2, 7), homologar o Edital (linha 3), conferir e publicar o Edital (linha 4),
  concluir e submeter a Retificação (linha 10), corrigir a Retificação devolvida (linha 11), com o
  motivo da devolução, analisar a Retificação (linha 12) e publicá-la (linha 13) — MUST ser ação de
  todo portador do papel na unidade, e a linha MUST dizer quem iniciou o documento. **Ativar o
  Processo** (linha 6) fica fora: a publicação do primeiro Edital já ativa o Processo, e não há
  ativação pendente a cobrar (code review de 18/12).
- **FR-9823**: **Analisar os casos de CPF coincidente** (linha 17) MUST alcançar também o membro
  alocado à conferência de todos os Perfis, como a regra de quem analisa já prevê, sem duplicar o
  e-mail que existe.
- **FR-9824**: **Publicar comunicado em rascunho** (linha 87) MUST ser ação de quem publica comunicado
  só onde a chave dos comunicados está ligada no ambiente.
  - *Revista pelo usuário em 18/12/2026*, ao autorizar a linha: *"Mostre a atividade para quem tem
    responsabilidade e permissão para continuar o comunicado, respeitando o escopo da unidade. A
    autorização é para exibir a atividade; o comunicado continua sem determinar regras do processo."*
    A ação passa a ser **continuar o comunicado em rascunho**, de quem pode gravá-lo — a capacidade de
    elaborar comunicado na unidade, ou a presidência da comissão do Processo, pelo vínculo (FR-9411 da
    `192`) —, e não de quem só publica. A chave continua valendo. A leitura exigiu acrescentar Minhas
    atividades às leituras de apresentação da FR-9402 da `192` (ver o R-022 do research).
- **FR-9825**: As **decisões condicionais** — pedir a faixa seguinte (linha 56), chamar a próxima da fila
  (linha 75) — MUST ficar num bloco **"Se for preciso"**, logo abaixo de "Requerem sua ação", com
  menos destaque (UX-1504), e MUST NOT entrar na contagem de "Requerem sua ação" nem no número do
  resumo (D-012): o estado as permite, e não as exige.
- **FR-9826**: A **avaliação** (linha 23) MUST contar uma vez em "Requerem sua ação", com o número da
  Mesa (a decisão 010 da `160`); o cartão da Etapa MUST continuar na seção das Etapas de avaliação
  como lugar da Etapa, e MUST NOT entrar nas contagens de pendência.
- **FR-9827** *(decidida na `Q-MA-4`)*: **Encerrar o Processo** (linha 86)
  MUST ser ação do Gestor quando todos os Editais do Processo são finais. **Encerrar o Edital** (linha
  85) MUST NOT ser linha: continua ação por intenção, e o Centro continua dizendo o que falta.
- **FR-9828** *(decidida na `Q-MA-5`)*: A **exportação para a matrícula**
  (linha 81) MUST NOT ser linha nesta entrega, e a nota de cobertura MUST dizê-lo.
- **FR-9829**: Os atos de condução que a `160` já mostra (linhas 25–32, 34, 35, 40, 43, 46, 48, 49,
  51, 53–57, 70–75, 79, 80) MUST continuar como estão, para toda base de condução (presidência e,
  pela `Q-MA-1`, o Gestor).

#### D. Os grupos

- **FR-9830**: A página MUST ter três grupos de pendência, nesta ordem: **Requerem sua ação**
  (pendência e decisão que a pessoa pode praticar agora: *Pendente* e *Obsoleto*), com o bloco "Se for
  preciso" (FR-9825); **Impedidas** (célula *Impedido* do ato que a pessoa praticaria, e, para quem
  conduz, toda célula *Impedido* dos Editais conduzidos); e **Aguardando prazo** (FR-9832). O quarto
  grupo, **Aguardando outros responsáveis**, é da MA-2: esta spec reserva o lugar, por último, e não o
  implementa. Depois deles, a seção das Etapas de avaliação e "Comissões que você integra", como na
  `160` (D-005).
- **FR-9831**: "Requerem sua ação" MUST NOT ter linha que a pessoa não possa praticar agora.
  "Impedidas" e "Aguardando prazo" MUST NOT ter linha em "Requerem sua ação" ao mesmo tempo para a
  mesma pessoa.
- **FR-9832**: "Aguardando prazo" MUST ter as células *Aguarda* dos Editais que a pessoa conduz e as
  atividades **da própria pessoa**, por qualquer base, que só ficam disponíveis numa data conhecida
  — o definitivo à espera do fim do prazo recursal, para o Publicador (D-013) —, com a frase da
  derivação, a data e a origem da data (as FR-6868 a FR-6870 da `160` continuam). A atividade da
  pessoa diz "disponível em ‹data›". Uma espera MUST NOT dizer "Ninguém precisa agir" quando é um
  impedimento: o impedido sai do grupo das esperas (achado 3 da frente C). O título de uma linha deste
  grupo MUST NOT ser link de ação.
- **FR-9833**: A ordem dentro de "Requerem sua ação" MUST ser (D-012): primeiro as **vencidas**
  (FR-9849); depois as que têm **prazo**, a mais próxima primeiro; depois as sem prazo, o *Obsoleto*
  antes do *Pendente*; e, em cada um desses níveis, o **Edital mais antigo** primeiro e a ordem em que
  a derivação emite as células. Só o prazo da FR-9849 ordena: as datas "desde" e as de espera MUST NOT
  ordenar. Revê a FR-6866 da `160` nesse ponto.
- **FR-9834**: O mesmo ato, com o mesmo texto sem contagem, em vários Editais MUST ser uma linha,
  em qualquer grupo (as FR-6865 e FR-6870 da `160` continuam), e o grupo MUST juntar bases iguais e
  dizer, quando as bases diferem entre os Editais, a base de cada um na lista aberta.

#### E. O que fica fora, dito

- **FR-9835**: MUST NOT ser linha em grupo nenhum: as ações opcionais (linhas 66, 78, 88), que são a
  OP-2; os informativos que repetem uma providência (linhas 33, 69); o despacho de avisos parado
  (linha 89), que é alerta técnico; configurar a agenda (linha 36), enquanto nada no Edital declarar
  que a Etapa exige horário (a decisão de horário da `167`); o que está com outra pessoa (linhas 5,
  24, e a face "com outro papel" das linhas 38, 61 e 67), que é a MA-2; e as linhas que as perguntas
  `Q-MA-4` e `Q-MA-5` deixarem fora.
- **FR-9836**: A nota de cobertura MUST passar a dizer só o que fica fora depois desta spec — as ações
  por intenção, com o lugar delas; o que está com outra pessoa, com o Centro de cada Edital; e o que
  as perguntas deixarem fora —, e MUST NOT nomear como fora o que a página passou a cobrir.

#### F. Datas, estados vazios e falha

- **FR-9837**: Toda data de linha MUST dizer a origem, em qualquer grupo: "em revisão desde ‹data›
  (envio para revisão)", "o período da Etapa, no Cronograma, termina em ‹data›", "o prazo de recurso
  aberto pela publicação corre até ‹data›", "a validade termina em ‹data› (início registrado em …)".
  Nenhuma linha MUST dizer "atrasado", "seu prazo" nem "prazo da comissão" (a decisão 007 da `160`);
  a única exceção é "Vencida", nas condições da FR-9849.
- **FR-9838**: "Nada depende de você agora" MUST aparecer só quando nenhuma base da pessoa tem linha
  em "Requerem sua ação", e nenhum Edital da pessoa falhou na leitura. A ressalva "no que esta página
  cobre" MUST aparecer só a quem tem uma base cujo trabalho a página deixa de fora — nesta entrega, o
  Exportador de matrículas (FR-9828) —, e MUST NOT aparecer aos demais. O que está com outra pessoa
  e as ações por intenção não são trabalho pendente da pessoa, e não mantêm a ressalva.
- **FR-9839**: O Edital cuja leitura falhou MUST ser nomeado, com o link, qualquer que seja a base
  que o trouxe (a FR-6874 da `160`, estendida).
- **FR-9840**: Toda linha MUST levar ao **contexto de execução**: a tela que oferece o ato, com o
  Edital, a Etapa, o marco, a lista ou a âncora que a célula já carrega. Nenhum link MUST levar à
  lista de Processos, ao Centro sem âncora, ou a tela em que a pessoa não pode praticar o ato.
- **FR-9841**: O filtro por Edital da FR-6886 da `160` MUST valer para todos os grupos, e a página MUST
  ganhar o filtro por **papel** (FR-9851) e o filtro por **situação**, pelo resumo (FR-9850). Todos
  por GET, sem script, sem nada guardado entre visitas; valor inválido mostra tudo, sem recusa.

#### F′. A central de trabalho (o W1 revisto)

- **FR-9849**: Uma linha de "Requerem sua ação" MUST ser **"Vencida"** só quando o Edital publicado
  vincula **por estrutura** uma data àquele ato, e essa data passou: o período do Evento do Cronograma
  ligado à Etapa, para avaliar e para os atos da verificação; e, na Etapa com publicação própria, as
  datas do preliminar e do definitivo, para publicar. A linha MUST dizer a data e a origem ("período
  da Etapa terminou em 15/12 · no Cronograma"). Uma data calculada pelo GPS, ou lida do texto de um
  Evento, MUST NOT tornar uma linha vencida (D-011).
- **FR-9850**: O alto da página MUST ter um **resumo**: uma barra só, com o número de cada situação
  ("6 requerem sua ação · 1 vencida", "2 impedidas", "4 aguardando prazo" e, com a MA-2, "3 com outros
  responsáveis"), em que cada número é o link do filtro daquela situação (D-014). Sem filtro, os grupos
  continuam visíveis. Com filtro, o resumo continua mostrando os números de todas as situações. O
  resumo e os filtros MUST NOT aparecer quando a página tem **até 5 linhas** somados todos os grupos
  **e** uma base só (o caso de 3 atividades do wireframe); o número fica numa constante, que a
  validação com pessoas pode trocar.
- **FR-9851**: O filtro por **papel** ("Como Publicadora", "Pela presidência", "Alocada", "Designada")
  MUST aparecer só a quem tem mais de uma base na página, e cada opção MUST dizer quantas atividades
  tem. Com uma base só, ela vai no título do grupo (a FR-6885 da `160`).
- **FR-9852**: Um grupo com mais linhas do que o limite MUST mostrar as primeiras e um link "mais N",
  sem script, na mesma ordem (o limite proposto é 8, a confirmar no SC-3609). Acima de um limiar de
  atividades (proposto: ~30, a confirmar), a página MUST oferecer **agrupar por Edital** como opção,
  com a mesma linha e a situação na coluna; o padrão continua o agrupamento do mesmo ato entre Editais
  (a decisão 011 da `160`).

#### G. A Lista de Processos

- **FR-9842** *(decidida na `Q-MA-2`)*: A faixa "Ações disponíveis para
  você" da Lista MUST dar lugar a uma linha que aponta Minhas atividades, com o link e **sem
  número** (a decisão 008 da `160` continua). A frase "Nenhum ato… aguarda você" MUST NOT existir.
- **FR-9843** *(decidida na `Q-MA-2`)*: A Lista MUST NOT rodar a derivação do andamento, e o custo dela
  MUST NOT crescer (a FR-2806 da `104`).

#### H. O custo

O orçamento por papel está em *Orçamento de consultas por papel*, adiante; os requisitos fixam a forma.

- **FR-9844**: Para toda base, o custo da página MUST se repartir em um **termo constante**, que MUST
  NOT crescer com o número de Processos, Editais ou comissões da unidade, e um **termo por Edital
  candidato**, que só existe para o Edital em que um **pré-filtro em lote** encontrou trabalho possível
  daquela base (D-009).
- **FR-9845**: A derivação do andamento MUST NOT rodar em Edital nenhum só porque a pessoa tem um
  papel da unidade: MUST rodar só nos Editais conduzidos e nos Editais candidatos do pré-filtro, e uma
  vez por Edital na requisição, qualquer que seja o número de bases que o trouxeram.
- **FR-9846**: O teto do termo por Edital MUST ser o que a `160` mede hoje por Edital presidido
  (`TETO_POR_EDITAL_NO_SORTEIO`, `TETO_POR_EDITAL_NA_PONTUACAO`, `TETO_POR_EDITAL_NA_CONVOCACAO`), sem
  aumento, salvo o que as naturezas novas acrescentarem, medido e declarado no plano com folga de
  ~20%.
- **FR-9847**: O custo MUST ser preso em teste por papel, com dois tamanhos de unidade (1 e 30 Editais
  publicados sem trabalho para aquela base): o termo constante MUST ser o mesmo nos dois. Uma pessoa
  com **todos** os papéis da unidade MUST ter teste próprio, porque é o caso da equipe inicial.
- **FR-9848**: Se o plano não encontrar pré-filtro barato para uma base — o candidato é a Retificação
  como saída de impedimento (FR-9816), que nasce da derivação —, essa base MUST voltar ao usuário como
  decisão, com a medição, e MUST NOT entrar pagando a derivação em todo Edital da unidade.

### Orçamento de consultas por papel

Referência medida pela `160` (12/11, revista na `194`): por Edital presidido, 24 consultas no
sorteio, 33 na pontuação e 141 na convocação; o membro sem presidência paga o mesmo com 1 e com 11
comissões. A estimativa da matriz para rodar a derivação em todo Edital da unidade, sem pré-filtro: de
0,7 a 4 mil consultas com 30 Editais. **Os números de cada termo constante são do plano**, medidos; a
spec fixa de onde vem cada termo e o que não pode crescer.

| Base | Termo constante (não cresce com a unidade) | Termo por Edital |
|---|---|---|
| Membro, avaliação | o de hoje (a FR-6877 da `160`) | nenhum |
| Alocação à conferência | o de hoje | o da conferência, nos Editais alocados |
| Presidência | o de hoje | teto da `160` por Edital presidido |
| Gestor, sem presidência ativa (`Q-MA-1`) | a leitura das presidências ativas da unidade, em lote | teto da `160` por Edital conduzido sem presidência; a comissão a constituir sai do termo constante |
| Elaborador, Homologador, Publicador do Edital e da Retificação | a leitura por estado da `104`, em lote | nenhum |
| Elaborador, a Retificação como saída | pré-filtro a definir no plano (FR-9848) | o teto da fase, por Edital candidato |
| Publicador, resultados | pré-filtro em lote: ato vigente sem publicação | teto da fase, por Edital candidato |
| Publicador, inscrições | a cadeia das inscrições, em lote | nenhum |
| Julgador de recursos | os recursos pendentes por Edital, em lote | nenhum |
| Administração de acessos, designar | as designações e as definições, em lote | nenhum |
| Formalização designada | as designações vigentes da pessoa | a passagem ao setor (`153`), por Edital designado |
| Quem continua comunicado (FR-9824, revista em 18/12) | os rascunhos da unidade, em lote, onde a chave está ligada | nenhum |
| Todas as bases juntas | a soma dos constantes | um termo por Edital, por mais bases que o tragam (FR-9845) |

### Requisitos de experiência

- **UX-1500**: Os grupos MUST se chamar **"Requerem sua ação"**, **"Impedidas"**, **"Aguardando prazo"**
  e, com a MA-2, **"Aguardando outros responsáveis"**, com a contagem no título ("Requerem sua ação · 6
  em 5 Editais"). O único número no alto da página é o resumo da FR-9850, que revê a UX-711 da `160`
  nesse ponto; abas e cartões de indicador continuam fora. "Aguardando prazo" e "Aguardando outros
  responsáveis" MUST ser recolhíveis por elemento nativo, sem script, e começar recolhidos quando
  "Requerem sua ação" tem linha.
- **UX-1501**: A base MUST ser texto secundário da linha, depois do Edital e do lugar, com a atribuída
  antes da disponível ("pela presidência · como Publicadora"), e MUST usar o nome do papel como a
  tela de acessos o escreve.
- **UX-1502**: A linha de "Impedidas" MUST ter o ato, o motivo, "resolve ‹quem›" e, quando a pessoa
  pode praticar a saída, o botão com o verbo da saída ("Abrir a Retificação"); o sinal ⊘ MUST vir com
  a palavra (a UX-715 da `160` continua).
- **UX-1503**: Em 375 px e em 1024 px com a barra lateral aberta, a página MUST caber sem rolagem
  horizontal e sem texto transbordando, com "Requerem sua ação" começando na primeira tela, também com
  três bases por linha; o resumo MUST mostrar as quatro situações sem rolagem própria (grade 2 × 2 no
  celular).
- **UX-1504**: A decisão condicional (FR-9825) MUST ter menos destaque que a pendência — sinal vazado,
  sem o botão primário, num bloco à parte e tracejado — e MUST dizer, em texto, que é "se for preciso".
- **UX-1505**: O W1 revisto ([`wireframes.html`](wireframes.html)), **aprovado pelo usuário em 17/12
  como referência para a implementação**, MUST ser a referência do plano e da validação com pessoas
  (SC-3609). O que o wireframe desenha da MA-2 — o grupo e o número "com outros responsáveis" — é
  lugar reservado, e MUST NOT ser renderizado nesta spec.
- **UX-1506**: A linha MUST ter cinco colunas, nesta ordem — **situação** (sinal e palavra: Vencida,
  Agora, Refazer, Impedida, Se preciso, ou a data), **ação e contexto** (o título é a frase da
  derivação; o contexto começa pelo Edital e pode ser cortado), **por que é seu** (a pílula do papel:
  neutra para o disponível ao papel, verde para o atribuído), **quando** (a data e a origem) e o
  **botão** com o verbo da tela de destino —, em no máximo duas linhas de texto. Só "Requerem sua
  ação" tem botão primário; a vencida e a impedida ganham um filete na borda.
- **UX-1507**: A linha MUST responder à largura **da lista**, e não à da janela, em três arranjos:
  cinco colunas (lista acima de ~760 px), quatro colunas com o papel sob o contexto (de ~480 a ~760 px)
  e empilhado (abaixo de ~480 px), em que a origem da data sai da linha e fica na tela de destino. O
  zoom de 125% e 150% e a barra lateral recolhida MUST ser conferidos no plano (não medidos em 17/12).

### Key Entities

Nenhuma entidade nova, nenhuma tabela, nenhuma migration. A página lê:
- **Vínculo de papel na unidade**: os papéis da pessoa, por unidade, vigentes.
- **Vínculo de comissão** (`MembroComissao`), **alocação à Etapa**, **alocação à conferência** (`115`) e
  **designação para a formalização** (`117`): as bases atribuídas.
- **Providência** (`127`): a célula do andamento, que ganha as naturezas novas (instruir o recurso,
  publicar as inscrições, retificar como saída, pré-requisitos, formalização onde faltar, encerrar o
  Processo) e quem resolve o impedimento onde faltar.
- **Item da leitura por estado** (`104`): os atos do documento antes da publicação e da Retificação.
- **Matriz de cobertura**: artefato versionado desta pasta, conferido pela suíte (FR-9810).

## Success Criteria *(mandatory)*

### Measurable Outcomes

Os critérios 1 a 7 do plano são o SC-3600 a SC-3606. Os cenários de treinamento que existem hoje e os
que faltam — dependência da **CEN-1** — estão por linha na [rastreabilidade](rastreabilidade.md).

- **SC-3600**: **Quem tem a base vê, quem não tem não vê** (critério 1): para cada linha da matriz
  classificada como pendência ou decisão, com responsável e proposta AÇÃO, existe um cenário de
  treinamento em que a pessoa com a base a vê na página e uma pessoa sem a base não a vê. 100% das
  linhas AÇÃO têm cenário; as que hoje não têm estão listadas como dependência da CEN-1.
- **SC-3601**: **Os três casos da auditoria** (critério 2): a Publicadora do SIM04, com a ordem
  emitida, vê "Publicar o resultado"; a presidência do SIM17 vê "Designar quem recebe os documentos";
  o Gestor de um Processo sem presidência ativa vê a condução, e o de um Processo com presidência
  ativa não a vê, nem no Centro (`Q-MA-1`).
- **SC-3602**: **Sem duplicidade** (critério 3): uma pessoa com papel de unidade e presidência no mesmo
  Edital vê cada ato uma vez, com as duas bases; vale para os pares presidência + Publicador,
  presidência + Julgador, presidência + conferência, presidência + acessos e presidência + avaliação.
- **SC-3603**: **"Nada depende de você agora" só quando é verdade** (critério 4): em nenhum cenário a
  frase aparece para uma pessoa com uma célula SUA em qualquer Centro da unidade dela.
- **SC-3604**: **Contexto de execução** (critério 5): 100% dos links da página, seguidos com a
  identidade que os viu, abrem a tela que oferece o ato, no ponto da âncora, sem recusa.
- **SC-3605**: **Data com origem** (critério 6): toda data da página vem com a origem; nenhuma tela da
  página diz "atrasado", "seu prazo" nem "prazo da comissão"; e "Vencida" aparece só nas linhas cuja
  data o Edital vincula por estrutura ao ato (FR-9849), verificado com um Edital cujo Cronograma tem um
  Evento de texto parecido com prazo e sem vínculo.
- **SC-3606**: **Custo preso** (critério 7): o teste de cada base da tabela de orçamento passa com 1 e
  com 30 Editais publicados sem trabalho e dá o mesmo número; a pessoa com todos os papéis paga o
  termo constante mais, no máximo, o teto por Edital vezes os Editais conduzidos ou candidatos.
- **SC-3607**: **Coerência com o Centro**, estendendo o SC-2271 da `160`: nos cenários, para cada
  identidade (presidência, avaliação, conferência, Gestor, Elaborador, Homologador, Publicador,
  Julgador, acessos, formalização), 100% das linhas da derivação são células SUA do Centro, e 100% das
  células SUA têm linha, salvo as de FR-9835.
- **SC-3608**: **Uma lista só** (`Q-MA-2`): a Lista não tem itens de trabalho nem contagem, tem o
  link para a página, e o teste de custo da Lista passa sem mudar o orçamento.
- **SC-3609**: **Validação com pessoas**, humana, **se o usuário a decidir** (o plano foi pedido antes
  dela, em 17/12, e não depende dela): o W1 revisto (UX-1505) — e, depois do incremento A, a página — é
  percorrido com duas ou três pessoas da equipe pelo protocolo de
  `doc/teste-com-a-equipe-2026-11-13/`, com a tarefa "sem abrir nenhum Edital, diga o que depende de
  você e faça o primeiro", em três papéis (presidência, Publicador, Elaborador); o achado confirma ou
  troca os limiares de escala (FR-9850, FR-9852) e vira decisão de interface antes do incremento B.
- **SC-3610**: **Matriz conferida**: com uma natureza de providência acrescentada à derivação sem linha
  na matriz, a suíte reprova; com a linha, passa.
- **SC-3611**: **O impedimento chega a quem resolve**: em todo cenário com célula *Impedido* cuja saída
  é uma Retificação, quem conduz tem a linha em "Impedidas" com "resolve quem elabora Retificações";
  nenhuma linha de "Impedidas" está sem quem resolve. (A parte do Elaborador ficou fora pela decisão
  de 18/12; ver a FR-9816.)
- **SC-3612**: **Ordem e contagem**: em todo cenário com uma linha vencida, uma com prazo e uma sem, a
  ordem é vencida, prazo mais próximo, sem prazo; o número de "Requerem sua ação", no título e no
  resumo, não conta as decisões "Se for preciso".
- **SC-3613**: **Larguras**: a página, com as linhas do cenário de papéis acumulados, não tem rolagem
  horizontal nem texto transbordando em 1440, 1366, 1280, 1024, 390 e 375 px, e a coluna da data fica
  alinhada nos arranjos de quatro e de cinco colunas.

## Assumptions

- **A derivação do andamento (`127`) é a fonte, e cresce.** As naturezas novas entram nela, e o Centro
  as ganha junto; a página filtra e agrupa. Se a coerência falhar, o defeito é da página ou da regra de
  "sua", e não do texto.
- **O resolvedor de responsáveis da `161` (FR-6907) não é pré-requisito desta spec.** A página só diz
  "você" e o papel de quem resolve; nomes de outras pessoas são da MA-2 e da `161`, que o consomem
  depois (D-004).
- **Equipe inicial de duas ou três pessoas, acumulando papéis.** Por isso o ato disponível ao papel vai
  a todo portador: numa unidade maior isso vira ruído, e a decisão de restringir volta com evidência da
  comissão real.
- **Os cenários de treinamento de hoje não cobrem tudo.** C01, C03, C04, C08, C12, C13, C14, C16, C17 e
  C20 cobrem parte; o que falta é a CEN-1 (rastreabilidade): publicação própria de resultado de Etapa;
  ordem emitida e resultado não publicado em mais de um Edital; Processo sem presidência ativa com
  condução pendente; recurso a instruir; agenda publicada com quem passou a participar; Edital
  cancelado; convocação com prazo vencido; e, desta spec, a cadeia das inscrições a publicar, a
  Retificação devolvida, a Retificação como saída de impedimento e o comunicado em rascunho.
- **A U2 (nomes dos atos) pode mudar o texto das linhas** sem mudar requisito nenhum daqui, porque a
  linha é a célula.
- **LGPD**: a página não mostra dado pessoal de candidato além do que a célula já mostra no Centro à
  mesma pessoa; a linha de CPF coincidente continua sem o CPF. Nenhum dado novo é tratado.
- **Constituição, Princípio VI**: o cenário de ponta a ponta é o SC-3601, percorrido pela interface
  com as identidades dos cenários, sem shell.

## Decisões

### D-001 — Todas as responsabilidades, por decisão do usuário

Revê a decisão 004 da `160` ("só as bases de vínculo"), a exclusão dos "atos que são só acesso" e a
7ª decisão do estudo (formalização fora), e revê a 2ª (o Gestor sem a condução) na medida da `Q-MA-1`.
O argumento da `160` — "uma cobertura parcial ensina a confiar numa lista incompleta" — continua
certo; a auditoria mostrou que a lista incompleta já existia, e eram duas. A resposta é a cobertura
inteira, e não a ausência. Ficam da `160` as decisões 005, 006, 007 e 008, e a página continua no
mesmo endereço, com o mesmo nome.

### D-002 — Derivada do estado, e não catálogo do que é possível

Uma linha existe porque o estado do certame tem algo que só aquela base resolve; quando o ato é
praticado, a linha some na leitura seguinte, sem ação na página. Por isso ficam fora as ações
opcionais, que nenhum estado exige (a OP-2), e o encerramento do Edital, que a validade do processo
seletivo mantém em aberto (`Q-MA-4`); entra o do Processo cujos Editais são todos finais, porque ali
o estado não admite outra coisa. Nenhuma tarefa é gravada: uma tarefa gravada seria uma
segunda fonte de verdade, que divergiria do estado na primeira Retificação.

### D-003 — A linha é a célula, também para as naturezas novas

As naturezas novas nascem na derivação, e não na página. Assim o Centro de cada Edital as mostra
também, e a coerência das duas telas continua sendo a guarda (a decisão 005 da `160`). A leitura por
estado da `104`, que já é fonte dos atos do documento, é a segunda fonte, e ela também não ganha
frase na página.

### D-004 — A `161` é a lente do Edital, e esta página não nomeia ninguém

A `161` responde, num Edital, quem responde por cada frente; esta página responde, entre Editais, o
que depende de mim. Para não sobrepor, a página diz só "você" e, no impedimento, o **papel** de quem
resolve; o nome de outra pessoa sai do resolvedor da `161`, que a MA-2 consome. A `161` fica
especificada como está e é implementada depois desta.

### D-005 — Três grupos, pela relação com o trabalho

"Requerem sua ação", "Impedidas" e "Aguardando prazo" (antes, "Em espera") são a linguagem que o usuário propôs, e seguem a regra
da FR-6883 da `160`: seções nomeadas pela relação da pessoa com o trabalho, para que a MA-2 acrescente
"Aguardando outros responsáveis" sem mudar as existentes — o nome que o usuário escolheu em 17/12, no
lugar de "Com outra pessoa", porque a responsabilidade pode ser de um papel, e não de uma pessoa
designada. "Impedidas" sai das esperas porque, ali, a frase
"Ninguém precisa agir até a data" era falsa para o impedido (achado 3 da frente C).

### D-006 — Disponível ao papel × atribuída a você, em texto

"Como Publicadora" diz que qualquer Publicador da unidade pode fazer, e que a pessoa pode deixar para
outro; "designada a você" diz que, se ela não fizer, ninguém faz. A diferença muda o que a pessoa faz
com a linha, e por isso é texto, e não cor.

### D-007 — Um ato sobre um objeto é uma linha

Quem acumula papéis é o caso normal da equipe inicial. Duas linhas do mesmo ato ensinariam a pular
linhas, que é o contrário do que a página existe para ensinar.

### D-008 — Retificar como saída: ação de quem elabora, impedimento para quem conduz

A matriz propõe, e esta spec fixa: o impedimento cuja saída é uma Retificação é ação do Elaborador, e
não espera de quem conduz. Quem conduz não pode retificar; quem pode não sabia. É a lacuna 2 da matriz.

### D-009 — Pré-filtro em lote, derivação só onde há candidato

Rodar a derivação em todo Edital da unidade para quem tem papel custaria de 0,7 a 4 mil consultas com
30 Editais. Cada base tem um sinal barato de "há trabalho possível aqui" — ato vigente sem publicação,
recurso pendente, Retificação em curso, cadeia das inscrições, designação —, e a derivação roda só onde
ele acende, uma vez por Edital. A base sem sinal barato volta ao usuário (FR-9848), e não entra cara.

### D-010 — A espera é de quem conduz

*Revista pela D-013 em 17/12: vale para as esperas da derivação, e não para as atividades da própria
pessoa.* A matriz põe "Em espera" para quem conduz. O Publicador que espera o fim do prazo recursal para
publicar o definitivo não tem o que fazer até lá, e a espera na lista dele seria ruído em toda
unidade; quem conduz responde pelo calendário do certame, e é quem precisa ver o que espera.

### D-011 — "Vencida" só com data que o Edital vincula ao ato

O usuário pediu atividades vencidas "quando houver prazo efetivamente estabelecido". No GPS, o
Cronograma só vincula data a ato por estrutura em poucos pontos — o período ligado à Etapa e os papéis
da publicação própria do resultado; o tipo de um Evento é texto livre, que nada valida. Ler "prazo" do
texto, ou calcular um, inventaria o atraso que a decisão 007 da `160` existe para evitar. Por isso a
exceção é estreita, e cresce só se a composição do Edital passar a marcar Eventos.

### D-012 — Ordem pelo que vence; a decisão opcional não conta

A ordem da `160` (o Edital mais antigo primeiro) foi feita para uma lista sem prazo. Com a vencida e o
prazo estrutural, quem trabalha precisa ver primeiro o que já passou e o que passa antes; a
antiguidade do Edital fica como desempate (ajuste 1 do usuário). As decisões condicionais saem da
contagem porque o número de "Requerem sua ação" é lido como obrigação, e o estado só as permite
(ajuste 2).

### D-013 — A atividade da própria pessoa que espera uma data é dela

Revê a D-010. O definitivo que só pode ser publicado em 22/12 é trabalho do Publicador, conhecido e
datado; escondê-lo até a data faria a lista dele parecer vazia na véspera. Ele fica em "Aguardando
prazo", com "disponível em", e nunca em "Requerem sua ação" antes da data.

### D-014 — O resumo é o filtro, e não um painel

Quatro números numa barra só, cada um link do filtro da sua situação: responde "quanto tenho" sem
cartões nem indicadores, e dá o filtro por situação que o usuário pediu sem acrescentar controle. Revê
a UX-711 da `160` (sem contador solto no alto) só nisso: o número no alto é também a navegação, e os
grupos continuam visíveis sem filtro.

### D-015 — A linha responde à largura da lista

A página tem barra lateral, e a mesma lista aparece em telas de larguras diferentes; a largura da
janela não diz quanto a lista tem. Três arranjos pela largura da própria lista cobrem o notebook
comum, o pequeno e o celular, e foram medidos em 17/12 (seção D do wireframe).
