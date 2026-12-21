# Feature Specification: O que eu conduzo e está com outra pessoa

**Feature Branch**: `claude/200-aguardando-outros-responsaveis`, sobre a `main` em `2ba04624`

**Created**: 2026-12-21

**Status**: Especificada e clarificada em 21/12/2026; planejada e implementada no mesmo dia, depois da
`161` na `main` (#660), com a revisão abaixo (*Revisão da implementação*). É a **MA-2** do plano de
evolução da auditoria de experiência operacional: o quarto grupo de Minhas atividades, que a `196`
reservou e não implementou. As três perguntas de produto (`Q-MA2-1` a `Q-MA2-3`) foram respondidas
pelo usuário no mesmo dia, todas na alternativa recomendada (ver *Clarifications*). **Depende da
`161`** (o resolvedor de responsáveis e o bloco "Quem faz o quê"), que outra sessão implementa agora:
o plano desta spec só começa com a `161` na `main`.

**Input**: o plano de evolução
([`plano-de-evolucao.md`](../../doc/auditoria-experiencia-operacional-2026-12-17/plano-de-evolucao.md),
seção 4, "MA-2"), a matriz de cobertura
([`matriz-de-cobertura-operacional.md`](../../doc/auditoria-experiencia-operacional-2026-12-17/matriz-de-cobertura-operacional.md),
classe **ACOMP**: linhas 5, 24, 38, 61 e 67) e os wireframes da mesma pasta e da `196`
([`wireframes.html`](../196-minhas-atividades-de-todas-as-responsabilidades/wireframes.html), grupo
"Aguardando outros responsáveis"). **Toda citação "linha N" desta spec é uma linha daquela matriz.**

A definição do plano, nas palavras dele:

> Para quem conduz o Edital (presidência; o Gestor, quando não há presidência), uma linha por ato
> parado noutra mão, com o papel e, quando o resolvedor da `161` encontra, o nome — e o link para o
> bloco "Quem faz o quê" do Centro. [...] A `161` responde, num Edital, "quem responde por cada
> frente"; a MA-2 responde, entre Editais, "o que eu coordeno está parado onde". As duas leem o mesmo
> resolvedor, e nenhuma grava nada. Critério: nos cenários C08 e SIM04, a presidência vê "Decidir 1
> recurso — com quem julga recursos" e "Publicar o resultado — com quem publica", e nenhuma linha da
> MA-2 repete uma da MA-1.

As restrições do usuário que valem aqui: cuidado com excesso de engenharia; nenhuma funcionalidade
nova para compensar navegação; nenhuma taxonomia nova sem demonstrar a necessidade.

> **Faixa de identificadores.** Esta spec abre em **FR-10300**, **SC-4100** e **UX-2000**. O teto
> medido em 21/12/2026, nas 766 branches locais e remotas e nas worktrees desta máquina, era o
> requisito dez mil cento e quarenta e oito, o critério três mil novecentos e dez e a diretriz mil
> oitocentos e quatro, da `199` (a branch da `161` em curso ainda não tinha commit próprio). A `199`
> reservara até a centena seguinte (o requisito dez mil cento e noventa e nove, e o mesmo nos outros dois). A faixa deixa uma centena livre acima dessa reserva para
> as duas sessões abertas agora — a `161` e o incremento B da `198` — e foi registrada na nota
> compartilhada das sessões irmãs. As decisões começam em `D-001`; as perguntas ao usuário são
> `Q-MA2-1` a `Q-MA2-3`.
>
> **Revisão da implementação (21/12/2026).** Relida contra a `161` mergeada ([research.md](research.md),
> R-001): a D-005 foi revista (o resolvedor passou a ler o Elaborador, e a decisão continua), e a
> FR-10316 foi corrigida pela D-008 (o número do resumo conta como os outros números). Nenhuma
> decisão de produto mudou.
>
> **Como esta spec cita outras.** Requisito de outra feature, pelo identificador e pela feature ("a
> FR-6907 da `161`"). Decisão de outra feature, pelo assunto e pela feature ("a decisão do Gestor
> como nota, da `161`"), porque a varredura de citações exige que todo `D-` escrito seja desta spec.

---

## Por que esta feature existe

Minhas atividades (`196`) responde "o que depende de **mim**, em todos os Editais": o que a pessoa
pratica agora, o que está impedido e o que espera uma data. Para quem conduz um Edital, falta a
outra metade da pergunta de quem coordena: **o que eu conduzo está parado na mão de quem?**

O GPS já sabe a resposta, Edital por Edital. A derivação do andamento (`127`) emite, em cada Edital,
as providências em aberto com o papel de quem as pratica, e o Centro de Controle as mostra a quem
não é dono delas sob o papel ("Quem julga recursos: Decidir 1 recurso"). Mas só dentro de cada
Edital: com doze Editais em andamento, a presidente só descobre que um recurso espera julgamento há
uma semana, ou que o resultado está pronto e ninguém o publicou, abrindo o Centro de um por um. A
auditoria de 17/12 viu exatamente isso no SIM04 (linha 61, **[obs]**): o resultado pronto, o Centro
dizendo "Quem publica resultado", e nenhuma lista de ninguém mostrando o ato.

A `196` resolveu a metade do Publicador — ele agora vê "Publicar o resultado" em "Requerem sua ação".
A metade de quem conduz ficou reservada: a `196` desenhou o grupo **"Aguardando outros
responsáveis"** (a FR-9830, a UX-1500 e a UX-1505 da `196`), deu-lhe o lugar, o nome e o número no
resumo, e mandou para cá as linhas 5, 24 e a face "com outro papel" das linhas 38, 61 e 67 (a
FR-9835 da `196`).

**Esta entrega não deriva nada de novo, não grava nada e não cria ação nenhuma.** As linhas são
providências que o Centro já mostra; o papel é o que a derivação já escreve; o nome, quando há, sai
do resolvedor de responsáveis da `161`; e a linha só leva ao bloco "Quem faz o quê" da `161`, onde a
pergunta "quem responde por isto" já tem resposta completa.

### O que esta spec cobre, e o que fica fora

**Cobre:**
- o grupo **"Aguardando outros responsáveis"** de Minhas atividades, no lugar que a `196` reservou;
- para quem **responde pela condução** de um Edital (a presidência ativa; o Gestor só no Processo sem
  presidência ativa, a regra da `Q-MA-1` da `196`);
- uma linha por providência em aberto daquele Edital que **não é linha de Minhas atividades da
  pessoa** — o complemento exato da MA-1 nos Editais que ela conduz;
- o papel de quem tem a mão, pelo texto que o Centro já usa, e o nome, pelo resolvedor da `161`;
- o link para o bloco "Quem faz o quê" do Centro do Edital;
- o número "com outros responsáveis" no resumo da página, que a `196` reservou.

**Fica fora:**
- **qualquer ação**: a linha não tem botão de ato, e nada se pratica dali (D-004);
- **"Vencida", "atrasado", "parado há N dias"**: nada diz que outra pessoa está em falta
  (`Q-MA2-2`);
- **nomear quem resolve um impedimento**: "Impedidas" continua da `196`, com o papel de quem resolve
  (D-005);
- **frase própria de consequência** ("segura o resultado definitivo", que o wireframe da `196`
  esboça): a derivação não a tem, e escrevê-la aqui seria segunda fonte (D-006);
- **os atos de antes da publicação** — homologar, conferir e publicar o Edital, a Retificação em
  curso: quem conduz a seleção não os conduz (o caso-limite do Edital não publicado, na `196`), e a
  derivação do andamento não os emite (`Q-MA2-3`);
- **a carga de cada pessoa entre Editais** ("onde há acúmulo"): a `161` a deixou para a sua terceira
  entrega, e esta spec não soma nada por pessoa (D-007);
- **e-mail, aviso, contador na barra, tarefa gravada** — como na `160` e na `196`.

## Clarifications

### Session 2026-12-21 (o que já estava decidido antes desta spec)

Não são perguntas: são decisões do usuário em outras specs que esta lê como dadas.

- Q: Como se chama o grupo, e onde fica? → A: **"Aguardando outros responsáveis"**, por último,
  recolhido quando "Requerem sua ação" tem linha, sem botão de ação (a `Q-MA-13` da `196`, respondida
  pela aprovação do W1 em 17/12; a FR-9830 e a UX-1500 da `196`).
- Q: Quem conduz, para o Gestor? → A: **Só nos Processos sem presidência ativa**, e o Centro diz o
  mesmo (a `Q-MA-1` da `196`; a FR-9806 e a FR-9807 da `196`).
- Q: O grupo conta como trabalho pendente? → A: **Não.** Não mantém a ressalva de "Nada depende de
  você agora" (a FR-9838 da `196`), mas entra no resumo como "N com outros responsáveis" (a FR-9850
  da `196`).
- Q: De onde vêm os nomes? → A: **Do resolvedor da `161`**, e de nenhuma outra fonte: nem da trilha
  de quem já atuou, nem do papel declarado no seletor de demonstração (a FR-6907 da `161`; a decisão
  "a `161` é a lente do Edital" da `196`).
- Q: A MA-2 grava alguma coisa? → A: **Não** (plano de evolução, seção 4).

### Session 2026-12-21 (`/speckit-clarify`, por decisão informada)

Nenhuma destas é decisão de produto: são ambiguidades da redação que o código de hoje resolve, e cada
uma pode ser revista. As de produto são as três `Q-MA2-` abaixo, e ficam com o usuário.

- Q: "Não é linha da MA-1" basta para dizer que o ato está noutra mão? → A: **Não basta.** A `196`
  deixa de fora, de propósito, atos que **são** de quem conduz — configurar a agenda (linha 36),
  enquanto nada no Edital o declarar, e os informativos que repetem uma providência (a FR-9835 da
  `196`). Pelo complemento puro, eles cairiam no grupo novo como "com quem conduz a seleção", o que
  é falso. A linha do grupo é a providência que **não é da pessoa pela regra de "sua" do Centro** (a
  FR-9807 da `196`) **e** não é linha da MA-1 dela. A segunda condição cobre os atos que a `196`
  entrega por uma base que a regra do Centro não marca — designar quem recebe os documentos, da
  presidência. FR-10303, SC-4102.
- Q: O número "com outros responsáveis" do resumo conta o quê? → A: **Linhas do grupo, na mesma
  unidade dos outros números do resumo** (a FR-9850 da `196`): cada Edital de uma linha fundida conta.
  A primeira redação dizia "a fundida contando uma", que não é a unidade dos outros números; corrigida
  na implementação (D-008). FR-10316.
- Q: E quando o grupo não tem linha, para quem conduz? → A: **Comporta-se como os outros grupos
  vazios da `196`**: não é desenhado, e o resumo não ganha um "0" por ele. FR-10316.
- Q: O "Ver no Centro" chega a um bloco que a pessoa vê? → A: **Sim, sempre**: o bloco "Quem faz o
  quê" aparece à presidência e a quem tem a base de gestão da comissão (a FR-6901 da `161`), e o grupo
  só aparece a quem conduz (FR-10301). Não há linha que leve a um bloco ausente. FR-10312.

### Session 2026-12-21 (perguntas `Q-MA2-1` a `Q-MA2-3`, respondidas pelo usuário)

- Q: Nos papéis da unidade (Publicador, Julgador de recursos), a linha diz o nome das pessoas
  (`Q-MA2-1`)? → A: **Sim: papel e nomes**, pelo resolvedor da `161`, e a frase de ausência quando
  não há vínculo (alternativa A). FR-10309, FR-10310, SC-4105.
- Q: Uma linha do grupo cuja data estrutural passou diz "Vencida" (`Q-MA2-2`)? → A: **Não**: diz a
  data no passado, com a origem (alternativa A). FR-10315, SC-4106.
- Q: A linha 5 da matriz ("publicar o Edital exige outra pessoa") entra (`Q-MA2-3`)? → A: **Fica
  fora**: o grupo é só de quem conduz, sobre o andamento do Edital publicado (alternativa A).
  FR-10302, FR-10318.

### Session 2026-12-21 (a T033, da revisão do #664, respondida pelo usuário)

- Q: As linhas de "Aguardando outros responsáveis" contam para o limiar do resumo — o resumo e os
  filtros aparecem com mais de 5 linhas "somados todos os grupos" (a FR-9850 da `196`)? A revisão
  propôs não contar, para que o grupo não fizesse o resumo aparecer a quem antes não o via; contando,
  quem tem poucas linhas próprias vê o número "N com outros responsáveis". → A: **Contam, como está**
  — nas palavras do usuário, "Sim, como está". FR-10316.

### Perguntas ao usuário (abertas e respondidas em 21/12/2026)

As respostas estão na sessão acima; as tabelas ficam como registro das alternativas que se
descartaram.

#### Q-MA2-1 — Nos papéis da unidade (Publicador, Julgador de recursos), a linha diz o nome das pessoas?

**Contexto.** O plano diz "com o papel e, quando o resolvedor da `161` encontra, o nome". O W1 da
`196`, aprovado como referência, anota outra coisa: "o nome de pessoa só aparece quando a base é
nominal (alocação, designação); o papel da unidade aparece pelo papel". Os dois foram escritos em
17/12, e a `196` deixou o desenho da MA-2 como lugar reservado (a UX-1505 da `196`), sem decidir.
Para as bases nominais — os avaliadores alocados à Etapa e o setor designado para a formalização — não
há dúvida: o nome entra. A dúvida é só para Publicador e Julgador de recursos, que vêm do **vínculo
de papel na unidade** (a FR-6907 da `161`).

| Opção | Resposta | O que implica |
|---|---|---|
| **A (recomendada)** | **Papel e nomes**: "com quem publica resultado · ‹o nome de quem tem o vínculo›"; sem vínculo, a frase de ausência da `161` ("nenhum vínculo de Publicador registrado na unidade") | Responde "na mão de quem" sem abrir o Centro, que é a pergunta do grupo; mostra a ausência, que é o que mais trava (ninguém na unidade pode publicar). Na demonstração, como o seletor não grava vínculo, a linha diz a ausência. Usa a FR-6907 da `161` como ela está |
| B | **Só o papel** nos papéis da unidade; nome só nas bases nominais | Mais curto e mais barato (nenhuma leitura de vínculo). A ausência de Publicador ou de Julgador não aparece na lista: só no bloco da `161`, um clique adiante |
| C | Nome só quando o papel tem **uma** pessoa na unidade; com mais, "N pessoas" | Evita linha longa em unidade grande; cria uma regra de apresentação que nenhuma outra tela tem |

#### Q-MA2-2 — Uma linha cuja data estrutural passou diz "Vencida"?

**Contexto.** A `196` diz "Vencida" numa linha de "Requerem sua ação" quando o Edital vincula **por
estrutura** uma data ao ato e ela passou (a FR-9849 da `196`) — por exemplo, o período da Etapa no
Cronograma. Na MA-2, o caso típico é "Avaliar 8 inscrições distribuídas · com os avaliadores alocados ·
treino.avaliacao1", com o período da Etapa terminado. A `161` proíbe apresentar
data como prazo de quem age (a FR-6917 da `161`), e a MA-2 lê a mesma base.

| Opção | Resposta | O que implica |
|---|---|---|
| **A (recomendada)** | **Não diz "Vencida"**: diz a data e a origem, no passado ("o período da Etapa terminou em 15/12, no Cronograma") | O fato fica à vista sem acusar ninguém; a mesma regra da `161` vale nas duas telas que nomeiam outras pessoas. "Vencida" continua sendo palavra só do que é da própria pessoa |
| B | Diz "Vencida", nas condições da FR-9849 da `196` | Uma regra de "Vencida" para os quatro grupos; e, com nome na linha (`Q-MA2-1`), a página passa a dizer que uma pessoa nomeada está vencida — o que a `161` evitou de propósito |

#### Q-MA2-3 — A linha 5 da matriz ("publicar o Edital exige outra pessoa") entra?

**Contexto.** A matriz propõe ACOMP para **quem homologou** o Edital: pela segregação de funções, quem
homologou não pode publicar, e o ato fica com outro Publicador. Mas quem homologou não conduz nada:
antes da publicação não há andamento nem condução (a presidência não ganha linha por presidir, pelo
caso-limite do Edital não publicado da `196`). Entrar exigiria uma segunda regra de "quem acompanha",
fora da condução.

| Opção | Resposta | O que implica |
|---|---|---|
| **A (recomendada)** | **Fica fora**: o grupo é só de quem conduz, sobre o andamento do Edital publicado | Uma regra só de quem vê o grupo. Quem homologou vê o estado do Edital na Lista de Processos, como hoje; o Publicador já tem "Conferir e publicar o Edital" em "Requerem sua ação" |
| B | Entra, para quem homologou, até a publicação | Cobre a linha 5 inteira; cria uma base de acompanhamento ("homologou este Edital") que nenhuma tela tem, e uma leitura dos atos do documento para quem não conduz |

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — A presidência vê o que espera outro papel, em todos os Editais que conduz (Priority: P1)

A presidente conduz o SIM04 e o SIM08. Abre Minhas atividades. Em **Requerem sua ação**, o que é
dela. No fim da página, recolhido, **"Aguardando outros responsáveis · 2"**. Abre: "Decidir 1
recurso · Edital SIM08/2026 · com quem julga recursos" e "Publicar o resultado · Edital SIM04/2026 ·
Professor de Informática · com quem publica resultado". Cada linha tem "Ver no Centro", que abre o
bloco "Quem faz o quê" do Edital na frente da linha. Ela não abriu Edital nenhum para saber.

**Why this priority**: é a pergunta do grupo e o critério do plano, e o caso que motivou a revisão
(linha 61): o resultado pronto, e quem coordena sem saber que ninguém o publicou.

**Independent Test**: no C08, com a identidade da presidência e o recurso da 03 sem decisão, o grupo
tem "Decidir 1 recurso", com "quem julga recursos"; no SIM04, depois de a presidência emitir a ordem,
o grupo tem "Publicar o resultado", com "quem publica resultado".

**Acceptance Scenarios**:

1. **Given** o C08 com o recurso admitido e sem decisão, **When** `treino.presidencia` abre Minhas
   atividades, **Then** "Aguardando outros responsáveis" tem "Decidir 1 recurso", Edital SIM08/2026,
   com "quem julga recursos", e a linha não está em nenhum outro grupo da página dela.
2. **Given** o SIM04 com a ordem emitida e o resultado não publicado, **When** a presidência abre a
   página, **Then** o grupo tem "Publicar o resultado", com o lugar e "quem publica resultado".
3. **Given** a mesma situação, **When** o Julgador de recursos ou a Publicadora abre a sua página,
   **Then** vê o ato em "Requerem sua ação" (a `196`), e não tem o grupo.
4. **Given** uma linha do grupo, **When** a presidência segue "Ver no Centro", **Then** chega ao
   Centro do Edital, no bloco "Quem faz o quê", aberto, na frente em que a providência está.
5. **Given** o recurso decidido, **When** a presidência abre a página de novo, **Then** a linha não
   está mais lá, sem que ninguém tenha marcado nada.

---

### User Story 2 — A linha diz na mão de quem, e quando não há ninguém (Priority: P1)

No SIM05, a prova está distribuída a `treino.avaliacao1`, e a avaliação não terminou. A linha diz
"Avaliar 8 inscrições distribuídas · com os avaliadores alocados · treino.avaliacao1". No SIM18, a
Etapa restrita já traz os nomes no próprio ato ("faltam 3 pareceres: …"), como o Centro já diz, e a
linha não os repete. No SIM16, a formalização espera o setor: "Exportar os documentos das pessoas aptas ·
com o setor da formalização · treino.formalizacao". Numa unidade sem Publicador com vínculo, a linha
do resultado diz "com quem publica resultado · nenhum vínculo de Publicador registrado na unidade"
(`Q-MA2-1`).

**Why this priority**: "parado na mão de quem" é a outra metade da pergunta; e a ausência — ninguém
pode praticar o ato — é o que mais trava, e o que menos se vê.

**Independent Test**: no C05, a linha da avaliação nomeia `treino.avaliacao1`, alocado à Etapa; no
C16, a linha da exportação nomeia `treino.formalizacao`; num banco com o vínculo de Publicador
concedido a uma pessoa, a linha do resultado a nomeia, e sem vínculo diz a ausência com o que foi
lido.

**Acceptance Scenarios**:

1. **Given** uma Etapa com inscrições distribuídas a membros alocados e sem parecer, **When** a
   presidência abre a página, **Then** a linha tem o texto da derivação e os membros alocados àquela
   Etapa; na Etapa restrita, em que o ato já traz os nomes e as contagens, a linha não os repete.
2. **Given** uma designação vigente para a formalização e pessoas aptas a exportar, **When** a
   presidência abre a página, **Then** a linha da exportação nomeia a pessoa designada, com a base.
3. **Given** um Publicador com vínculo vigente na unidade do Edital, **When** a presidência abre a
   página, **Then** a linha do resultado o nomeia (`Q-MA2-1`).
4. **Given** nenhum vínculo de Julgador de recursos na unidade, **When** a presidência abre a
   página, **Then** a linha do recurso diz "nenhum vínculo de Julgador de recursos registrado na
   unidade", e não "ninguém pode julgar".

---

### User Story 3 — Nada se repete, nada se pratica dali (Priority: P1)

Numa equipe de três pessoas, a presidente também é Publicadora. "Publicar o resultado" do SIM04 é
dela: está em "Requerem sua ação", com as duas bases, e **não** em "Aguardando outros responsáveis".
"Decidir 1 recurso" do SIM08 é do Julgador: está só no grupo novo. Nenhuma linha aparece duas vezes,
e nenhuma linha do grupo tem botão de ato.

**Why this priority**: o critério do plano ("nenhuma linha da MA-2 repete uma da MA-1"); uma lista
com repetição ensina a pular linhas.

**Independent Test**: com uma identidade que preside e tem o papel de Publicador, no SIM04 com a
ordem emitida, "Publicar o resultado" aparece uma vez, em "Requerem sua ação".

**Acceptance Scenarios**:

1. **Given** a presidência que acumula o papel do ato, **When** abre a página, **Then** o ato está só
   em "Requerem sua ação".
2. **Given** um ato *Aguarda* ou *Impedido* de outro papel num Edital conduzido, **When** a
   presidência abre a página, **Then** ele está em "Aguardando prazo" ou "Impedidas" (a `196`), e
   não no grupo novo.
3. **Given** qualquer linha do grupo, **When** é lida, **Then** o único link é "Ver no Centro", e o
   título não é link de ato.

---

### User Story 4 — O Gestor, onde ninguém preside (Priority: P2)

Um Processo da unidade está sem presidência ativa. O Gestor da unidade conduz ali (a `Q-MA-1`
da `196`), e o grupo lhe mostra o que, naquele Processo, espera outro papel. Nos Processos com
presidência ativa, o Gestor não tem o grupo.

**Why this priority**: a regra de quem conduz é uma só em toda a página (a FR-9807 da `196`).

**Independent Test**: com a identidade do Gestor, num Processo sem presidência ativa com um recurso
sem decisão, o grupo tem a linha; no mesmo banco, num Processo com presidência ativa, não.

**Acceptance Scenarios**:

1. **Given** um Processo sem presidência ativa, **When** o Gestor abre a página, **Then** o grupo tem
   as providências daquele Processo que estão com outro papel.
2. **Given** um Processo com presidência ativa, **When** o Gestor abre a página, **Then** o grupo não
   tem linha daquele Processo.

---

### User Story 5 — Quem não conduz não vê o grupo, nem paga por ele (Priority: P2)

O avaliador, o Publicador, o Julgador de recursos, quem elabora e o membro que só confere abrem
Minhas atividades como a `196` a deixou: sem o grupo, sem o número no resumo e sem custo a mais.

**Independent Test**: com a identidade de quem não conduz Edital nenhum, a página não tem o grupo, e
o número de consultas é o da `196`.

**Acceptance Scenarios**:

1. **Given** uma pessoa que não responde pela condução de Edital nenhum, **When** abre a página,
   **Then** o grupo e o número "com outros responsáveis" não aparecem, e o custo da página não muda.

### Edge Cases

- **A presidência alocada à Etapa, com inscrições suas e de outros.** A derivação já emite duas
  células: "Avaliar N inscrições", dela, em "Requerem sua ação"; e "Avaliar M inscrições
  distribuídas", dos outros, no grupo novo. São atos diferentes sobre o mesmo
  objeto pela derivação, e cada um aparece uma vez.
- **A conferência dos documentos.** Quem conduz também confere (a regra da conferência, na `115`):
  a linha é sempre de "Requerem sua ação" para a presidência, ainda que haja membro alocado à
  conferência. Nunca vai ao grupo novo.
- **Designar quem recebe os documentos.** É da presidência (a revisão de 12/11 da `117`), e por isso
  da MA-1. Só a exportação, que é do setor designado, vai ao grupo novo.
- **Decisão condicional de outro papel.** Se a derivação emitir uma decisão "se for preciso" que não
  é de quem conduz, ela não entra: o estado a permite, e não a exige (a FR-9825 da `196`).
- **O mesmo ato em vários Editais** ("Decidir 1 recurso" no SIM08 e no SIM12). Uma linha, "2
  Editais", como a FR-9834 da `196` manda em qualquer grupo; os nomes, Edital a Edital, na lista
  aberta.
- **Unidades diferentes.** A presidente conduz Processos de duas unidades: os nomes do papel saem da
  unidade de cada Edital.
- **Gestor que também preside** o Processo: conduz por presidência, e o grupo o trata como à
  presidência.
- **Os Gestores não aparecem como quem tem a mão** nos atos de condução: não há ato de condução no
  grupo (ele é de quem conduz), e onde a `161` os mencionaria, ela os põe numa nota, e não em nome
  (a FR-6911 da `161`).
- **Processo encerrado ou cancelado, Edital cancelado, Edital não publicado.** Não são lidos, como na
  `196`. O Edital encerrado com formalização em curso é lido, e a exportação do setor aparece.
- **A leitura de um Edital falha.** A página já o nomeia (a FR-9839 da `196`); o grupo não acrescenta
  nada sobre ele.
- **Pessoa suspensa, vínculo revogado, designação revogada.** Não contam como quem tem a mão: o
  resolvedor da `161` lê os predicados das telas (a FR-6916 da `161`). Se ninguém resta, a linha diz a
  ausência.
- **Demonstração.** No seletor de identidade, os papéis da unidade são declarados na sessão, e não são
  vínculo: a linha do recurso e a do resultado dizem que nenhum vínculo está registrado
  (`Q-MA2-1`). É a mesma leitura do bloco da `161`.
- **A pessoa abre o grupo e o ato foi praticado no meio-tempo.** A página é lida de novo a cada
  visita; nada fica marcado.
- **Filtro por papel** (a FR-9851 da `196`). O grupo pertence à base de condução: aparece no filtro
  "Presidência" (ou "Gestão", para o Gestor), e não nos filtros de outros papéis.

## Requirements *(mandatory)*

### Functional Requirements

#### A. O grupo e quem o vê

- **FR-10300**: Minhas atividades MUST ganhar o grupo **"Aguardando outros responsáveis"**, no lugar
  que a FR-9830 da `196` reserva: o último dos quatro, antes das Etapas de avaliação e das comissões,
  recolhido quando "Requerem sua ação" tem linha (a UX-1500 da `196`). Nenhuma página, rota ou item de
  barra novos.
- **FR-10301**: O grupo MUST aparecer só a quem **responde pela condução** de pelo menos um Edital lido
  pela página, pela mesma regra de "sua" do Centro e de Minhas atividades: a presidência ativa do
  Processo, e o Gestor só nos Processos sem presidência ativa (a FR-9806 e a FR-9807 da `196`). Para os
  demais, o grupo e o número dele no resumo MUST NOT ser montados.
- **FR-10302**: O grupo MUST ler só os Editais que a página já lê para a condução da pessoa (a FR-9803
  da `196`): publicados ou encerrados, com o andamento lido, de Processo não final. Os atos de antes da
  publicação MUST NOT entrar (`Q-MA2-3`).

#### B. As linhas, e por que não se repetem

- **FR-10303**: As linhas do grupo MUST ser as providências *Pendente* e *Obsoleto* da derivação do
  andamento, nos Editais conduzidos, que **não são da pessoa pela regra de "sua" do Centro** (a
  FR-9807 da `196`) **e não são linha de Minhas atividades dela** em grupo nenhum — o complemento do
  que a `196` mostra a ela naqueles Editais, sem os atos que são dela e que a `196` deixa de fora de
  propósito (a FR-9835 da `196`), que não vão a grupo nenhum (D-001). O ato MUST ser o
  texto da derivação, como o Centro o escreve (a decisão "a linha é a célula", da `160`); o grupo
  MUST NOT escrever frase própria para um ato, nem rodar a derivação de novo.
- **FR-10304**: Nenhuma providência MUST aparecer no grupo e em outro grupo da página para a mesma
  pessoa ao mesmo tempo. O ato que a pessoa pratica por qualquer base — presidência, papel da unidade,
  alocação, designação — MUST ficar só na MA-1, com as bases juntas (a FR-9811 da `196`).
- **FR-10305**: As células *Aguarda* e *Impedido* MUST NOT entrar no grupo: para quem conduz, elas já
  são "Aguardando prazo" e "Impedidas" (a FR-9830 e a FR-9832 da `196`). A decisão condicional de outro
  papel MUST NOT entrar (a FR-9825 da `196`).
- **FR-10306**: O mesmo ato, com o mesmo texto sem contagem, em vários Editais MUST ser uma linha, como
  a FR-9834 da `196` manda em qualquer grupo; quem tem a mão em cada Edital MUST aparecer na lista
  aberta.
- **FR-10307**: Dentro do grupo, a ordem MUST ser: as linhas com data, a mais próxima primeiro; depois
  as sem data; e, em cada nível, o Edital mais antigo primeiro e a ordem em que a derivação emite as
  células. Nenhuma linha do grupo MUST mudar a ordem dos outros grupos.

#### C. Na mão de quem

- **FR-10308**: Toda linha MUST dizer o **papel** de quem tem a mão, com o texto que o Centro já usa
  para a providência de outro papel ("com quem julga recursos", "com quem publica resultado", "com os
  avaliadores alocados", "com o setor da formalização"). Nenhum nome de papel, frente ou categoria novo
  MUST ser criado (D-002).
- **FR-10309** *(decidida na `Q-MA2-1`)*: Toda linha MUST dizer, depois do papel, **quem
  tem a base** para praticar o ato, pelo resolvedor de responsáveis da `161` — os membros alocados
  à Etapa, as pessoas com designação vigente para a formalização (a FR-6906 da `161`) e as pessoas com
  vínculo vigente do papel na unidade do Edital (a FR-6907 da `161`) —, cada uma pelo nome legível.
  Quando a derivação já escreve os nomes no ato (os pareceres que faltam, da `171`), a linha MUST NOT
  repeti-los.
- **FR-10310**: Quando o resolvedor não acha ninguém, a linha MUST dizer a ausência com o que foi lido,
  na frase da `161` ("nenhum vínculo de Julgador de recursos registrado na unidade", "ninguém
  designado para receber"), e MUST NOT dizer "ninguém pode".
- **FR-10311**: Os nomes MUST sair só do resolvedor da `161`, que lê os predicados das telas (a FR-6916
  da `161`): nem da trilha de quem já atuou, nem do papel declarado no seletor de demonstração. Esta
  spec MUST NOT ter cópia do resolvedor nem leitura própria de vínculo, alocação ou designação (D-003).

#### D. Para onde a linha leva

- **FR-10312**: Toda linha MUST levar, por "Ver no Centro", ao **bloco "Quem faz o quê neste Edital"**
  do Centro de Controle do Edital (a FR-6900 da `161`), aberto, na frente em que a providência está. A
  linha MUST NOT ter botão de ato, e o título MUST NOT ser link (D-004).
- **FR-10313**: A linha MUST NOT levar à tela do ato do outro papel, ainda que a pessoa possa abri-la
  para consulta: quem tem a mão e o contexto dela estão no bloco, e a tela do ato é de quem a pratica.

#### E. Datas e palavras

- **FR-10314**: Toda data de linha MUST dizer a origem (a FR-9837 da `196`), e nenhuma data MUST ser
  apresentada como prazo de quem tem a mão (a FR-6917 da `161`). O grupo MUST NOT dizer "atrasado",
  "seu prazo", "prazo da comissão", "parado" nem "há N dias".
- **FR-10315** *(decidida na `Q-MA2-2`)*: O grupo MUST NOT dizer "Vencida". Quando a
  data estrutural do ato passou (a FR-9849 da `196`), a linha MUST dizê-la no passado, com a origem
  ("o período da Etapa terminou em 15/12, no Cronograma").

#### F. A página

- **FR-10316**: O resumo da página MUST passar a ter "N com outros responsáveis" — N é o número de
  linhas do grupo, contadas como os outros números do resumo contam as suas, cada Edital de uma linha
  fundida uma vez (D-008) —, e o filtro de situação, a opção correspondente, como a
  FR-9850 da `196` reservou. As linhas do grupo contam para o limiar que faz o resumo aparecer ("até
  5 linhas somados todos os grupos", a mesma FR-9850), decidido pelo usuário na revisão (T033).
  Sem linha, o grupo MUST NOT ser desenhado e o resumo MUST NOT dizer "0", como os outros grupos
  vazios da `196`. O filtro por Edital (a FR-9841 da `196`) MUST valer para o grupo; no filtro por
  papel (a FR-9851 da `196`), o grupo MUST pertencer à base da condução.
- **FR-10317**: O grupo MUST NOT contar como trabalho da pessoa: "Nada depende de você agora" continua
  pela FR-9838 da `196`, e uma página só com linhas do grupo MUST dizer "Nada depende de você agora" e
  mostrar o grupo abaixo.
- **FR-10318**: A nota de cobertura da página MUST deixar de nomear como fora "o que está com outra
  pessoa" (a FR-9836 da `196`), e MUST continuar nomeando como fora o que esta spec deixa fora: os atos
  de antes da publicação (`Q-MA2-3`) e a carga das pessoas entre Editais.

#### G. Nada se grava, nada se concede, e o custo

- **FR-10319**: Abrir a página com o grupo MUST NOT gravar nada — tarefa, status, responsável, marca de
  visto, evento de trilha — e MUST NOT conceder nem verificar permissão nova. Nomear uma pessoa não lhe
  dá acesso a nada.
- **FR-10320**: O grupo MUST NOT rodar a derivação do andamento em Edital nenhum além dos que a página
  já deriva para a condução da pessoa (a FR-9845 da `196`). O que ele acrescenta é a leitura do
  resolvedor da `161`, e esse acréscimo MUST NOT crescer com o número de pessoas, vínculos, alocações,
  designações ou linhas.
- **FR-10321**: O acréscimo MUST ser medido e preso em teste com dois tamanhos de carteira — 1 e 30
  Editais conduzidos —, no molde da FR-9847 da `196`. O teto, e se o termo é constante ou um por
  Edital conduzido com linha no grupo, MUST ser fixado no plano a partir da medição.
- **FR-10322**: Para quem não responde pela condução de Edital nenhum (FR-10301), a página MUST custar o
  mesmo número de consultas de hoje.

#### H. Dependência, treinamento e governança

- **FR-10323**: A implementação MUST começar com a `161` na `main`: o resolvedor (a FR-6906 e a FR-6907
  da `161`) e o bloco (a FR-6900 da `161`) são pré-requisitos, e esta spec MUST NOT antecipá-los nem os
  redesenhar.
- **FR-10324**: O guia da equipe (`doc/cenarios-de-treinamento/guia-da-equipe.md`) MUST ganhar, na
  tabela dos grupos de Minhas atividades, a linha de "Aguardando outros responsáveis", com o C08 e o
  C04 (SIM04), e o exercício do C08 MUST dizer o que a presidência vê no grupo.
- **FR-10325**: A seção "Operação e ajuda" (a governança aprovada em 17/12) MUST constar do plano: o que
  esta spec muda em Minhas atividades e na nota de cobertura, e o que os tutoriais da operação (onda 5)
  passam a poder descrever.

### Requisitos de experiência

- **UX-2000**: A linha MUST seguir as colunas da UX-1506 da `196`, com três diferenças: na coluna da
  situação, um sinal de "com outro papel" com a palavra, e não a situação da própria pessoa; na coluna
  "por que é seu", **"com ‹papel›"** seguido dos nomes (FR-10309), em pílula neutra, nunca verde (o
  verde é do atribuído à pessoa); e, no lugar do botão, o link secundário "Ver no Centro".
- **UX-2001**: A ausência (FR-10310) MUST ser palavra, com sinal, e não só cor (a UX-721 da `161`).
- **UX-2002**: A 375 px e a 1024 px com a barra lateral aberta, o grupo MUST caber sem rolagem
  horizontal, também com três nomes numa linha: os nomes quebram em várias linhas, e não alargam a
  coluna (a UX-1503 e a UX-1507 da `196`).
- **UX-2003**: Toda pessoa MUST aparecer pelo nome legível, nunca pelo identificador interno (a UX-724
  da `161`).

### Key Entities

Nenhuma entidade nova, nenhuma tabela, nenhuma migration. O grupo lê:
- **Providência** (`127`): o trabalho em aberto de cada Edital conduzido, com o papel de quem age — a
  mesma que a página já lê para a pessoa;
- **Responsáveis por providência** (o resolvedor da `161`): quem tem a base para cada ato, pelo nome e
  pela base, ou a ausência com o que foi lido.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-4100**: **O critério do plano, no C08**: com o recurso da 03 sem decisão, `treino.presidencia`
  vê em "Aguardando outros responsáveis" a linha "Decidir 1 recurso", Edital SIM08/2026, com "quem
  julga recursos"; o Julgador de recursos a vê em "Requerem sua ação"; nenhuma das duas páginas tem a
  linha em dois grupos.
- **SC-4101**: **O critério do plano, no SIM04**: com a ordem emitida e o resultado não publicado, a
  presidência vê "Publicar o resultado", com o lugar e "quem publica resultado"; a Publicadora o vê em
  "Requerem sua ação".
- **SC-4102**: **Uma vez e só uma**: em todos os cenários de treinamento, para cada identidade que
  conduz, 100% das providências *Pendente* e *Obsoleto* não condicionais dos Editais conduzidos que
  **não são dela** pela regra de "sua" do Centro aparecem na página dela exatamente uma vez — em
  "Aguardando outros responsáveis" ou, quando a `196` a mostra por outra base, em "Requerem sua ação"
  —; 0 providências aparecem nos dois grupos; e 0 providências que são dela vão ao grupo novo.
- **SC-4103**: **Acúmulo**: com uma identidade que preside e tem o papel de Publicador, "Publicar o
  resultado" do SIM04 aparece uma vez, em "Requerem sua ação", e o grupo novo não o tem.
- **SC-4104**: **Quem vê**: a presidência e o Gestor de Processo sem presidência ativa têm o grupo; o
  Gestor de Processo com presidência ativa não tem linha daquele Processo; o Elaborador, o Homologador,
  o Publicador, o Julgador de recursos e o membro que só avalia ou só confere não têm o grupo nem o
  número no resumo.
- **SC-4105** *(decidida na `Q-MA2-1`)*: **Nomes e ausência**: no C05, a linha da avaliação nomeia
  `treino.avaliacao1`; no C16, a linha da exportação nomeia `treino.formalizacao`; num banco com o vínculo de Julgador de recursos concedido, a linha do recurso
  nomeia a pessoa; sem o vínculo, diz que nenhum está registrado na unidade.
- **SC-4106**: **Vocabulário**: em todos os cenários de treinamento, o texto do grupo não contém
  "atrasad", "seu prazo", "prazo da comissão", "parado", "há N dias" nem (`Q-MA2-2`) "Vencida".
- **SC-4107**: **Nada gravado**: abrir a página com o grupo não acrescenta linha a tabela nenhuma.
- **SC-4108**: **Custo**: o número de consultas que o grupo acrescenta segue o teto que o plano fixar
  (FR-10321), medido com 1 e com 30 Editais conduzidos e com 1 e 10 pessoas no papel; para quem não
  conduz, a página custa o que custa hoje.
- **SC-4109**: **Destino**: 100% das linhas do grupo levam ao Centro do próprio Edital, com o bloco
  "Quem faz o quê" aberto, e nenhuma linha leva a tela de ato.
- **SC-4110**: **Validação com pessoas**, humana e sem bloquear o plano: na próxima rodada com a
  equipe, a tarefa "diga o que você conduz está parado, e com quem" é cumprida pela presidência sem
  abrir Edital nenhum, pelo método de tarefas do estudo do Centro de Controle.

## Assumptions

- **A `196` está na `main`** com os quatro grupos menos este, o resumo e os filtros; esta spec só
  preenche o lugar reservado. As regras de "sua" e de quem conduz não mudam.
- **A `161` vai à `main` antes do plano desta.** Se o resolvedor dela sair com outra forma, esta spec
  segue a forma que estiver na `main`: o que ela exige é o requisito (FR-6906, FR-6907, FR-6916 da
  `161`), e não a função.
- **A derivação do andamento não muda.** O papel de cada providência e o texto do ato já existem; os
  nomes dos avaliadores que faltam já estão no ato da Etapa restrita (`171`).
- **Equipe inicial de 2–3 pessoas, acumulando papéis.** Na operação real, boa parte do que estaria no
  grupo é da própria presidência e fica na MA-1; o grupo vale sobretudo pelo recurso, pelo resultado
  e pela avaliação distribuída.
- **Os cenários de treinamento já cobrem a entrega**: o C08 (recurso admitido sem decisão), o C04
  (SIM04, ordem a emitir e resultado a publicar), o C05 e o C18 (avaliação distribuída), o C16 e o C17
  (formalização). No seletor, os papéis da unidade não são vínculo.
- **A frase do critério do plano é abreviada**: o plano escreve "com quem publica"; o texto do Centro é
  "Quem publica resultado", e é ele que a linha usa (FR-10308).

## Decisões

### D-001 — O grupo é o complemento da MA-1 nos Editais conduzidos

A regra "nenhuma linha da MA-2 repete uma da MA-1" se cumpre por construção, e não por filtro de
texto: o grupo pega, nos Editais que a pessoa conduz, as providências a praticar que não são
dela pela regra de "sua" do Centro e que a `196` não mostrou a ela. A primeira condição impede que um
ato dela que a `196` deixa de fora de propósito (configurar a agenda, linha 36) reapareça aqui como
se fosse de outro. Assim não existe segunda regra de "sua": o que a MA-1 passar a mostrar sai do grupo
sozinho, e o que ela deixar de mostrar entra. A alternativa — uma lista de naturezas "de outro papel"
— divergiria da `196` na primeira natureza nova.

### D-002 — O papel é o texto que o Centro já escreve

A derivação já diz, para cada providência, o papel de quem a pratica, e o Centro já o escreve
("Quem julga recursos"). Agrupar por frente, por tipo de pendência ou por pessoa seria taxonomia nova
sem necessidade demonstrada; o grupo é uma lista, na ordem da página.

### D-003 — O nome vem do resolvedor da `161`, sem cópia

A `161` define quem tem a base para cada ato pelos predicados das telas, e o bloco dela os mostra no
Centro. Uma leitura própria de vínculos aqui seria a segunda fonte que a `161` recusou (a decisão "a
linha é a providência; os nomes saem das bases", da `161`), e as duas telas diriam nomes diferentes no
primeiro vínculo revogado.

### D-004 — A linha não é ação: leva ao bloco da `161`

O grupo responde "parado onde", entre Editais; a `161` responde "quem responde por cada frente", num
Edital. Por isso a linha não oferece o ato de outro papel nem a tela dele, e leva ao bloco: ali estão
as bases, a ausência e o caminho para criá-la, quando a pessoa pode. Nenhuma funcionalidade nova
compensa navegação — o link é o que já existe, com a âncora certa.

### D-005 — "Impedidas" continua com o papel de quem resolve

A `196` diz, em "Impedidas", o papel de quem resolve ("resolve quem elabora Retificações") e, onde a
derivação não sabe, "o GPS não identifica quem resolve" (a FR-9818 da `196`). Esta spec não muda
nenhum dos dois: "Impedidas" é grupo da `196`, e o grupo desta spec é o do ato a praticar noutra mão.

*Revista na implementação (21/12/2026).* A primeira redação dizia que o resolvedor da `161` não lê o
papel de Elaborador. A `161` mergeada passou a lê-lo, para a Retificação a propor (a revisão de 21/12
da `161`): nomear quem resolve "resolve quem elabora Retificações" ficou possível sem estender o
resolvedor. A decisão não muda — seria uma mudança no grupo da `196`, que nenhuma das duas specs
pede —, e as células sem quem resolve (linhas 19 e 50) continuam sem papel nenhum a nomear. Fica
registrado como achado, para o usuário decidir se vira entrega.

### D-006 — Sem frase de consequência

O W1 da `196` esboça "segura o resultado definitivo" sob a linha do recurso. A derivação não tem essa
frase: dizê-la exigiria um mapa do que cada ato segura, escrito aqui, que divergiria da derivação. A
consequência já está na página — o definitivo aparece em "Aguardando prazo", à espera do recurso.

### D-007 — Sem carga por pessoa

A `161` deixou "onde há acúmulo", a comparação entre Editais da carga de cada pessoa, para a sua
terceira entrega. O grupo é entre Editais, mas não soma nada por pessoa: cada linha é uma providência
de um Edital, com quem tem a mão nele. Somar seria a terceira entrega por outra porta.

### D-008 — O número do resumo conta como os outros

A clarificação pediu que "N com outros responsáveis" estivesse "na mesma unidade dos outros números do
resumo", e a mesma frase dizia "a fundida contando uma". As duas não cabem juntas: os outros números
(`requerem`, `impedidas`, `aguardando`) contam **cada Edital** de uma linha fundida — "Decidir 1 recurso
· 2 Editais" conta 2. Vale a mesma unidade, que era a intenção: uma barra com dois modos de contar
diria números que não se somam. Correção da redação, e não decisão de produto.
