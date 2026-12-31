# Feature Specification: Operação do Edital publicado — continuidade depois do ato e ações por intenção

**Feature Branch**: `claude/198-operacao-continuidade-e-intencao`, sobre a `main` em `ef90d7f6`

**Created**: 2026-12-18

**Status**: Especificada, clarificada, planejada e com tarefas em 18/12/2026 ([plano](plan.md),
[pesquisa](research.md), [tarefas](tasks.md)). As três perguntas `Q-OP-` foram respondidas pelo
usuário no mesmo dia, todas na recomendada. O **incremento A** foi implementado em 18/12, na branch
`claude/198-implementacao-continuidade` (T001 a T029 do [tasks](tasks.md)) e mergeado (#653). Em
21/12/2026 o usuário decidiu adiantar o **B**, sem esperar a validação com a equipe: ela passa a ser
feita no sistema, sobre o cartão implementado (`Q-OP-3`, revista; FR-10025). O B foi implementado em
21/12, na branch `claude/198-b-acoes-por-intencao-efa36d` (T031 a T037 do [tasks](tasks.md)), em PR
de rascunho até a validação olhar o cartão.

**Input**: o bloco **Operação** do
[plano de evolução da auditoria de experiência operacional de 17/12/2026](../../doc/auditoria-experiencia-operacional-2026-12-17/plano-de-evolucao.md)
— a OP-1 (continuidade dos fluxos) e a OP-2 (ações por intenção) — e a terceira decisão do usuário de
17/12: *"Aprovada a descoberta por intenção e a continuidade dos fluxos: onde estou, o que acabei de
fazer, qual o próximo passo, quem é o próximo responsável, como volto. Nenhuma ação inexistente,
desabilitada ou incompatível com o estado é oferecida."*

As regras do usuário que valem aqui, nas palavras dele:

> Não disponibilize ações inexistentes, não habilitadas ou incompatíveis com o estado do edital.
>
> Evitar soluções excessivamente complexas e não introduzir novas funcionalidades apenas para
> compensar deficiências de navegação ou compreensão.

Mais: cuidado com excesso de engenharia; um bloco por vez; validação com pessoas reais antes de
consolidar decisão de interface que dependa de hipótese de comportamento.

> **Faixa de identificadores.** Esta spec abre em FR-10000, SC-3800 e UX-1700. O teto medido em
> 18/12/2026, na `main` (`ef90d7f6`) e nos PRs abertos (#647, #648, #649), era o da `197`: requisito
> nove mil novecentos e sessenta e cinco (no #649), SC-3755 e UX-1652. A faixa foi reservada na nota compartilhada das sessões irmãs.
>
> **Como esta spec cita outras.** Requisito de outra feature, pelo identificador e pela feature ("a
> FR-4090 da `127`"); decisão de outra feature, pelo assunto, nunca pelo identificador.

## Por que esta feature existe

A auditoria de 17/12 mostrou que o GPS conduz bem o que **o estado do Edital exige**, e conduz mal em
duas pontas:

1. **Depois do ato.** A convocação é o percurso exemplar: o retorno diz o que aconteceu, o próximo
   passo e a volta ao Centro. As telas do marco (`127`, `139`) fazem o mesmo, e a decisão de recurso
   passou a fazer na U1 (#637). **As demais não.** A Distribuição e a consolidação moram fora do
   Edital — a trilha é *Processos › código › Alocação por Etapa › Etapa*, sem o Edital, sem "Voltar
   ao Centro" e sem "próximo" (B5). A publicação do resultado de uma Etapa, depois de confirmada,
   **leva para fora da gestão**, à página pública (B4). Quem acabou de agir fica sem a resposta à
   pergunta que mais importa: *e agora, quem faz o quê?*
2. **O que nasce de uma decisão de alguém.** Retificar, mudar uma data, informar os candidatos,
   suspender as inscrições, ver as inscrições, encerrar ou cancelar: nenhum estado os exige, e por
   isso nem o "O que fazer agora" do Centro nem Minhas atividades os mostram — de propósito (a
   FR-9835 da `196` os manda para cá). Eles ficam em "Administração e histórico", ~2.000 px abaixo do
   topo (B1), com o nome do instrumento e não da intenção ("Retificar", e não "mudar uma data", B2), e
   quem não pode lê uma **permissão** ("Peça a alguém com a permissão de retificar"), e não um papel.

**Nenhuma das duas pede função nova.** A continuidade já existe em três telas, e o que falta é
estendê-la às outras com a mesma derivação (a do andamento, `127`). As ações já existem, com a
disponibilidade já calculada num lugar só (a `104`); o que falta é **onde** e **com que nome**
aparecem.

### O que esta spec cobre, e o que fica fora

| Cobre | Fica fora |
|---|---|
| **Incremento A (OP-1):** o retorno de todo ato da gestão sobre um Edital — o que foi gravado, o próximo passo, quem age nele, a volta —, e a trilha das telas da Etapa com o Edital | Qual providência a derivação escolhe, e qualquer regra de disponibilidade (são da `127` e da `104`) |
| A publicação do resultado da Etapa deixar de levar ao portal | A conferência antes do ato irreversível (G3 do estudo de continuidade de 10/11), o redesenho do sorteio (G4) e da convocação (G5) |
| Um inventário dos atos da gestão, conferido pela suíte, com a forma de retorno de cada um | Os nomes canônicos dos atos (U2): o retorno usa os do Centro, e acompanha o que a U2 decidir |
| **Incremento B (OP-2):** no alto do Centro, as ações que a pessoa decide fazer, agrupadas pela intenção, cada uma dizendo quem pode | O que está com outra pessoa entre Editais (MA-2) e o nome de quem responde (resolvedor da `161`) |
| | Ato novo — "mudar uma data" continua sendo Retificação; a simplificação da Retificação de datas está pendente do usuário e não é reaberta |
| | Página inicial nova, contador na barra, tarefa gravada, motor de fluxo, prazo de quem age |
| | O Guia do GPS e os tutoriais (onda 5): os tutoriais da operação vêm **depois** desta spec fechar |

### Uma spec com dois incrementos, e não duas specs

As duas metades (D-001) leem as **mesmas duas fontes** — a derivação do andamento, para dizer o que
vem depois e quem age, e o conjunto de ações da `104`, para dizer o que se pode fazer —, usam o
**mesmo vocabulário de papéis** e se validam **na mesma sessão com a equipe, nos mesmos cenários**.
Duas specs repetiriam o contexto, a faixa, a validação e a matriz de cenários. Os incrementos
continuam independentes na entrega: **A** é um PR, **B** é outro, e B só começa depois de A mergeado e
da validação do protótipo dele.

---

## Clarifications

### Session 2026-12-18 (respostas do usuário)

O usuário aceitou as três recomendações ("Aceito as três"):

- Q: Quem vê a linha de uma ação que a pessoa não pode praticar? → A: **Só quem conduz o Edital**
  (presidência ativa ou gestão da comissão), em texto, sem link, com o papel que pode (`Q-OP-1`,
  alternativa A; FR-10020).
- Q: As ações que vão para o cartão saem de "Administração e histórico"? → A: **Saem**: cada ação
  aparece num lugar só (`Q-OP-2`, alternativa A; FR-10023).
- Q: O cartão por intenção espera a validação? → A: **Sim.** O incremento B espera a validação com a
  equipe; o A segue já (`Q-OP-3`, alternativa A; FR-10025).

### Session 2026-12-21 (a chamada sem resultado vigente: a página de destino muda)

A segunda revisão do #661 achou alcançável uma chamada comunicada por publicação sem resultado
publicado vigente: a convocação exige ordem vigente e apuração, e a apuração, o quadro de vagas
publicado — nenhuma exige `PublicacaoResultado`. Nesse estado, a linha "Aviso aos candidatos" levava
a uma página que não listava chamadas. Levadas ao usuário duas saídas (o cartão contar só o
resultado; ou a linha levar à convocação de um marco), ele escolheu uma terceira, em 21/12/2026:
*"Preservem o critério 'resultado publicado vigente ou chamada comunicada por publicação'. Corrijam a
página de destino para oferecer também o acesso ao aviso da chamada. Atualizem a spec e cubram o
caso de chamada sem resultado vigente, verificando que o link permite chegar à prévia correta."*

- Q: O que a página "Avisos aos candidatos" oferece de uma chamada? → A: **O acesso ao aviso dela**:
  uma linha por marco e lista com chamada comunicada por publicação, que leva à seção do aviso na
  convocação do marco, onde a prévia já está (FR-10017). Nada se refaz na página.
- Q: Quem vê a chamada? → A: **Quem tem a base da origem chamada** — a gestão da comissão
  (`base_do_aviso`), as permissões de hoje. Para quem só publica resultado, a chamada não aparece
  na página nem faz a linha do cartão aparecer (FR-10018).

### Session 2026-12-21 (decisões do usuário sobre a revisão do #661)

Duas propostas da revisão do PR do B foram levadas ao usuário, que respondeu, em 21/12/2026:
*"Aceito as duas"*. A terceira questão da revisão — o cartão na primeira dobra a 1440 × 900
(UX-1701 × R-011) — continua aberta, e o layout não muda até ela. *Fechada pela `262` em 31/12/2026:* o cartão fica ao lado das ações.

- Q: "Aviso aos candidatos" aparece no cartão quando o Edital ainda não tem o que avisar? → A:
  **Não.** A linha sai de "Informar os candidatos" enquanto o Edital não tiver resultado publicado
  nem chamada comunicada por publicação — os critérios das duas telas que avisam, e não uma regra
  paralela (FR-10017, FR-10018). Antes, a linha levava a uma página que dizia "Nenhum resultado foi
  publicado neste Edital ainda".
- Q: "Retomar as inscrições" deixa a linha do estado das inscrições, para ficar num lugar só? → A:
  **Não.** O link continua também ao lado de "Inscrições suspensas desde…", como a `194` decidiu em
  17/12; é a única exceção à regra de um lugar só (FR-10023).

### Session 2026-12-21 (decisão do usuário: o B não espera a validação)

Nas palavras do usuário, em 21/12/2026: *"quero avançar, comece pelo incremento B"*.

- Q: O cartão por intenção continua esperando a validação com a equipe? → A: **Não.** O B se implementa
  já, e a validação passa a ser feita no sistema, com o cartão de verdade, e não com o protótipo W2 —
  na prática, a alternativa **B** da `Q-OP-3`, com o risco que ela nomeia: refazer o cartão se a
  validação o recusar. Por isso o PR do B sobe como **rascunho**, até a equipe olhar o cartão. A
  resposta de 18/12 (alternativa A) fica registrada acima; a FR-10025 diz as duas. Nenhum outro
  requisito muda: `Q-OP-1` e `Q-OP-2` continuam na alternativa A.

### Session 2026-12-18 (`/speckit-clarify`)

A clarificação não achou ambiguidade que o material lido não resolvesse; as três perguntas que
restam são de **produto** e vão ao usuário (abaixo), sem decisão aqui. Resolvido pela leitura:

- Q: A continuidade grava "de onde a pessoa veio" para voltar exatamente lá? → A: **Não.** A volta é
  sempre ao Centro do Edital (a `139` já o faz), e à lista da própria tela quando ela existe. Guardar a
  origem seria estado novo (R-004).
- Q: "Mudar uma data" vira ato próprio? → A: **Não.** É a Retificação, com o nome da intenção; a
  simplificação da Retificação de datas está pendente do usuário e fica fora.
- Q: A suspensão das inscrições entra na OP-2? → A: **Sim, onde a chave estiver ligada.** O plano de
  17/12 a deixava fora "enquanto não existir"; a `194` a fez existir e a liberação de 17/12 a ligou em
  todo ambiente.
- Q: O Centro de um Edital cancelado entra? → A: **Não.** O cancelado cai na página anterior, sem
  andamento (achado da auditoria); a OP-2 vale onde o Centro existe.

### Perguntas ao usuário (abertas e respondidas em 18/12/2026)

As respostas estão na primeira sessão acima; as tabelas ficam como registro das alternativas.

#### Q-OP-1 — A linha da intenção que a pessoa não pode praticar aparece?

**Contexto.** O W2 mostra, por exemplo, "Corrigir o Edital ou mudar uma data — *Elaborador propõe*" a
quem não é Elaborador. A ação existe, está ligada e é compatível com o estado; só não é desta pessoa.
Mostrá-la **não** a oferece (não há botão), mas diz a quem pedir. Numa equipe de duas ou três pessoas
que acumulam papéis, é a informação que faltou ao operador que criou uma Etapa de "análise de recurso"
por não conhecer o fluxo (B6).

| Opção | Resposta | O que implica |
|---|---|---|
| **A (recomendada)** | Aparece **só a quem conduz o Edital** (presidência ativa ou gestão da comissão), em texto, sem link, com o papel que pode | Quem coordena sabe a quem pedir; avaliador, Publicador e Julgador veem só o que podem fazer, sem ruído |
| B | Aparece a toda pessoa que abre o Centro | Mais transparência, e linhas inúteis para quem só avalia |
| C | Não aparece: o cartão lista só o que a pessoa pode praticar | Nada de novo a mostrar; a frase da permissão (B2) continua sendo a única pista |

#### Q-OP-2 — As ações saem de "Administração e histórico" ou ficam nos dois lugares?

**Contexto.** O cartão por intenção traz para o alto cinco intenções. Hoje as mesmas ações estão em
"Ações e consultas do Edital" e em "Interromper o Edital", no fim da página.

| Opção | Resposta | O que implica |
|---|---|---|
| **A (recomendada)** | **Saem**: cada ação aparece num lugar só. "Administração e histórico" fica com as consultas que não são intenção (relatório, trilha, kit, coincidências), os documentos e quem atuou | Um lugar por ação. Encerrar e cancelar continuam por último **dentro** do cartão novo, em peso fraco, e levam à tela que confere antes (D-006) |
| B | Ficam nos dois lugares | Mais caminhos para o mesmo destino, e duas listas para manter em sintonia (a mesma fonte, mas duas apresentações) |

#### Q-OP-3 — O cartão por intenção sobe antes ou depois da validação?

**Contexto.** A decisão 7 de 17/12 diz que a validação vem antes de consolidar decisão de interface
que depende de hipótese de comportamento. O lugar e os nomes do cartão são essa hipótese: *a pessoa
procura "mudar uma data" no alto, pelo nome da intenção*. O incremento A não depende dela: estende um
padrão que a equipe já usa (a convocação, a `139`).

| Opção | Resposta | O que implica |
|---|---|---|
| **A (recomendada)** | A implementa já; B espera a validação com o W2 e o Centro de hoje lado a lado | Uma rodada a mais antes de B; nenhuma tela é refeita depois |
| B | A e B sobem juntos, e a validação é feita no sistema | Uma rodada só, e o risco de refazer o cartão |

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Depois de consolidar a Etapa, a pessoa sabe o que vem e volta ao Edital (Priority: P1) · incremento A

No C05, a presidência consolida a prova. Hoje a tela confirma, e a trilha é *Processos Seletivos ›
SIM-TREINAMENTO-005 › Alocação por Etapa › Prova*: o Edital não aparece, e não há "Voltar ao Centro"
nem "próximo". Depois, a trilha passa pelo Edital, e abaixo da confirmação vem "Em seguida, neste
Edital", com o próximo ato, quem age nele e o link da volta.

**Why this priority**: é o ato de condução mais frequente fora das telas do marco, e o achado B5 é o
único da Frente B visto na tela.

**Independent Test**: no C05, consolidar como `treino.presidencia` e conferir na resposta: a frase do
que foi gravado, uma linha "Em seguida" com o ato e o papel, e o link ao Centro do SIM05; a trilha tem
"Edital SIM05/2026" com link.

**Acceptance Scenarios**:

1. **Given** uma Etapa com todas as avaliações concluídas, **When** a presidência consolida, **Then**
   a resposta diz o que foi consolidado, o que o Centro mostra em aberto **neste Edital** sobre a
   seleção (com link no que é dela e o papel no que não é) e "Voltar ao Centro de Controle do Edital".
2. **Given** nada mais em aberto no Edital, **When** a resposta chega, **Then** ela diz isso, e não
   inventa passo.
3. **Given** a Distribuição, os Resultados ou as Conclusões de uma Etapa, **When** a pessoa os abre,
   **Then** a trilha tem o Edital, com link, entre o Processo e a Etapa.

---

### User Story 2 — O Publicador publica o resultado da Etapa e continua na gestão (Priority: P1) · incremento A

No C22, o Publicador publica o resultado preliminar da Verificação da autodeclaração. Hoje a
confirmação leva à página pública do resultado, fora da gestão: para voltar, só o botão do navegador.
Depois, a resposta fica na gestão: o que foi publicado, com o link do documento na página pública, o
que vem em seguida ("Publicar o resultado definitivo — aguarda até ‹dia›") e a volta ao Centro.

**Why this priority**: é a única rota de ato que sai da gestão (B4), e o C22 existe desde o #645.

**Independent Test**: no C22, publicar como Publicador e conferir que a resposta é da gestão, com o
link do documento publicado, o "Em seguida" e a volta.

**Acceptance Scenarios**:

1. **Given** o resultado preliminar de uma Etapa pronto para publicar, **When** o Publicador
   confirma, **Then** a resposta está na gestão, diz o que foi publicado e oferece o documento na
   página pública como link, e não como destino.
2. **Given** a publicação feita, **When** a resposta chega, **Then** "Em seguida" diz que o definitivo
   aguarda o fim do prazo de recurso, com a data e a origem dela.
3. **Given** a tela de publicar o resultado da Etapa, **When** a pessoa a abre, **Then** ela tem a
   trilha com o Edital e "Entenda o ato", como as outras publicações.

---

### User Story 3 — Todo ato da gestão sobre um Edital volta com as quatro respostas (Priority: P2) · incremento A

Quem homologa, publica, retifica ou encerra recebe, depois do ato, as mesmas quatro coisas: o que foi
gravado, o próximo passo, quem age nele e a volta. Os atos que hoje voltam ao Centro já as têm — o
Centro *é* o "onde estou", o "o que fazer agora" e o "com outros papéis" —; o que falta a eles, quando
falta, é a frase do que acabou de ser feito. Os que ficam na própria tela ganham o bloco.

**Why this priority**: fecha o critério do plano ("um teste percorre as rotas de ato da gestão"),
mas cada ato a mais tem menos uso que os da US1 e da US2.

**Independent Test**: o inventário dos atos da gestão (FR-10008) classifica toda rota que grava ato
sobre um Edital; a suíte reprova rota de ato sem classificação, e rota classificada que sai da gestão
ou volta sem a sua forma de retorno.

**Acceptance Scenarios**:

1. **Given** uma rota nova que grava ato sobre um Edital, **When** a suíte roda sem que ela esteja no
   inventário, **Then** a suíte reprova e diz qual rota falta.
2. **Given** um ato da cadeia da Retificação (enviar, homologar, publicar), **When** ele é confirmado,
   **Then** a resposta diz o que foi feito e quem age no passo seguinte da Retificação, e leva ao
   Edital.
3. **Given** um ato que volta ao Centro, **When** a resposta chega, **Then** o alto do Centro diz qual
   ato foi registrado.

---

### User Story 4 — "Preciso mudar uma data": a pessoa acha pela intenção, no alto do Centro (Priority: P2) · incremento B

No C13, a presidência precisa prorrogar as inscrições. Hoje ela procura no alto, não acha, e o caminho
é "Retificar", no fim da página; se ela não é Elaboradora, lê *"Peça a alguém com a permissão de
retificar"*. Depois, ao lado de "O que fazer agora", o cartão **"Precisa fazer outra coisa?"** tem
"Corrigir o Edital ou mudar uma data", que leva à Retificação a quem pode, e diz "quem elabora
Retificações propõe; depois, homologação e publicação" a quem conduz e não pode (`Q-OP-1`).

**Why this priority**: é o achado B1/B2, mas depende de validação: a hipótese de que a pessoa procura
pela intenção, no alto, ainda não foi vista com gente. Em 18/12, B esperaria a validação (`Q-OP-3`,
alternativa A); em 21/12 o usuário o adiantou, e a validação olha o cartão já no sistema (FR-10025).

**Independent Test**: no C13, como Elaborador, o cartão tem a linha com link para a Retificação; como
presidência sem o papel, a linha está em texto, com o papel (`Q-OP-1`).

**Acceptance Scenarios**:

1. **Given** um Edital publicado e uma pessoa que pode retificar, **When** ela abre o Centro, **Then**
   a primeira dobra tem "Corrigir o Edital ou mudar uma data", com link para a Retificação.
2. **Given** a chave dos comunicados ligada e a pessoa com permissão de escrever ou publicar
   comunicado, **When** ela abre o Centro, **Then** "Informar os candidatos" lista comunicado e aviso,
   cada um com o seu canal.
3. **Given** um Edital com suspensão aberta, **When** quem pode suspender abre o Centro, **Then** a
   intenção oferece "Retomar as inscrições", e não "Suspender".
4. **Given** uma ação que não existe, cuja chave está desligada ou que o estado do Edital não permite,
   **When** qualquer pessoa abre o Centro, **Then** a linha **não aparece** — nem em texto.
5. **Given** um avaliador alocado, **When** ele abre o Centro, **Then** o cartão traz só o que ele pode fazer,
   e não aparece se não houver nada (`Q-OP-1`).

---

### Edge Cases

- **O ato que falha.** Recusa, conflito ou validação: a resposta é a de hoje (a tela com o erro), sem
  bloco de continuidade — não houve ato.
- **O Centro sem andamento.** Edital em elaboração, em revisão, homologado ou cancelado: a página do
  Edital não é o Centro. O ato que volta a ela volta à página que existe, com a frase do ato, e o
  cartão por intenção não aparece (não há Centro).
- **"Em seguida" vazio.** Nada em aberto no Edital: a frase diz isso ("Nada mais em aberto neste
  Edital"), e a volta continua.
- **Muitas providências.** "Em seguida" recorta pelas naturezas que o ato move (como a decisão de
  recurso já faz) e mostra no máximo as primeiras do Centro, na ordem dele, com "e mais N no Centro".
- **O ato sobre o Processo, e não sobre um Edital** (encerrar o Processo, comissão, alocação,
  acessos, unidades): fora do inventário desta spec, que trata do Edital; listados no inventário como
  fora, com o porquê, para que a suíte não os confunda com esquecimento.
- **O ato do candidato no portal**: fora — não é gestão.
- **O ato que se repete na mesma tela** (conferir documento por documento, preencher horário a
  horário): fica na tela, com o "próximo" dela; a volta ao Centro aparece, e a pessoa não é tirada do
  trabalho em série. A Mesa do avaliador fica fora: o trabalho dele é inscrição a inscrição, o retorno
  é a próxima inscrição ou a Mesa, e o Edital não é a unidade do trabalho dele.
- **A pessoa sem leitura do Edital** depois do ato (encerrou e perdeu o acesso? não ocorre hoje): o
  link da volta leva à porta do Edital, que responde como responde hoje.
- **Duas abas.** Outra pessoa agiu no meio: "Em seguida" é lido no momento da resposta, e pode já não
  conter o que a pessoa esperava. Nenhum aviso: é a leitura do estado real.
- **A ação desabilitada da `104`** (o relatório antes da publicação, o kit fora de estado): na OP-2 a
  linha não aparece, pela regra do usuário. No cartão de consultas, que não muda, continua como está.

## Requirements *(mandatory)*

### Functional Requirements

#### A. Continuidade depois do ato (incremento A, OP-1)

- **FR-10000**: Todo ato confirmado na gestão sobre um Edital MUST responder **na gestão**. Nenhuma
  resposta de ato MUST redirecionar para o portal ou para outra área; o documento público, quando o ato
  o produz, MUST ser oferecido como link na resposta.
- **FR-10001**: A resposta de todo ato confirmado MUST dizer **o que foi gravado**, numa frase com o
  nome do ato e o objeto (o Edital, a Etapa, a lista, a pessoa).
- **FR-10002**: A resposta MUST dizer **o que vem em seguida neste Edital** e **quem age**, tirados da
  mesma derivação que o Centro mostra (o andamento da `127`, composto como no Centro): link no que é da
  pessoa, o papel no que não é, "aguarda até ‹data›" com a origem no que espera, e "impedida", com
  quem resolve, no que está impedido. Nenhuma frase de próximo passo MUST ser escrita à mão numa tela.
- **FR-10003**: "Em seguida" MUST recortar pelas naturezas que o ato move, quando a tela fala de uma
  frente só (como a decisão de recurso, que recorta por recurso e resultado), e MUST mostrar no máximo
  as três primeiras na ordem do Centro, com "e mais N no Centro" quando houver mais.
- **FR-10004**: Sem nada em aberto, a resposta MUST dizer que nada mais está em aberto neste Edital (ou
  nesta frente), e MUST NOT inventar passo.
- *Revista pela `264` em 31/12/2026: na tela do sorteio, a situação e a ação da vez fazem o papel do "Próximo nesta lista".*
- **FR-10005**: A resposta MUST terminar em "Voltar ao Centro de Controle do Edital" e, quando a tela
  do ato pertence a uma lista (os recursos do Edital, as Retificações, as publicações das inscrições),
  em "Voltar a ‹a lista›". A volta MUST NOT depender de onde a pessoa veio: nada se guarda sobre a
  origem.
- **FR-10006**: As telas do marco que já mostram o bloco da `127` e da `139` (sorteio, ordenação,
  corte, ocupação, convocação, documentos da convocação) MUST continuar com ele, sem mudança: o bloco
  delas já responde às quatro perguntas, e o "próximo nesta lista" é mais preciso que o do Edital.
- **FR-10027**: As duas telas do marco que respondem a um ato sem o bloco — a das publicações do marco,
  depois de publicar o resultado, e a do marco, depois de um gesto (ordenar, cortar, apurar, publicar)
  — MUST ganhar o bloco do marco (FR-10006), e não o "Em seguida" do Edital.
- **FR-10007**: Os atos que voltam ao Centro (hoje: publicar e encerrar o Edital, comunicado,
  suspensão e retomada) MUST continuar voltando, com a frase do ato no alto; o Centro responde ao resto.
  Ato que hoje volta a uma tela intermediária sem bloco MUST ganhar o bloco **ou** voltar ao Centro, o
  que o inventário decidir pela regra da FR-10009. O inventário de 18/12
  ([contracts/inventario-dos-atos.md](contracts/inventario-dos-atos.md)) classifica as 129 rotas que
  aceitam `POST`: das 69 que são atos sobre um Edital, 31 já respondiam como a regra pede, e 38 mudam.
- **FR-10008**: MUST existir um **inventário dos atos da gestão**, versionado com o código, com uma
  linha por rota que grava ato sobre um Edital, dizendo a forma de retorno: *Centro* (volta ao Centro
  com a frase do ato), *bloco* (fica na tela, com o "Em seguida"), *marco* (o bloco da `127`/`139`) ou
  *série* (ato repetido na mesma tela, com o "próximo" da própria tela e a volta). As rotas de ato que
  não são sobre um Edital MUST estar listadas como *fora*, com o motivo.
- **FR-10009**: A forma de retorno MUST seguir uma regra só: o ato que **encerra o trabalho da tela**
  volta ao Centro; o que **deixa trabalho na mesma tela** fica nela, com o bloco; o que **se repete por
  item** é *série*. A regra fica escrita no inventário.
- **FR-10010**: A suíte MUST reprovar (a) rota da gestão que aceita gravação e não está no inventário,
  (b) rota do inventário cuja resposta de sucesso sai da gestão, e (c) rota *bloco* ou *série* cuja
  resposta de sucesso não tem a volta ao Centro.
- **FR-10011**: A publicação do resultado da Etapa (`185`) MUST responder na gestão (FR-10000), com a
  trilha do Edital, "Entenda o ato" como as outras publicações e, depois de publicar, o link do
  documento na página pública.
- **FR-10012**: A trilha da Distribuição, dos Resultados e das Conclusões de uma Etapa MUST passar pelo
  Edital, com link, entre o Processo e a Etapa. "Alocação por Etapa", que é do Processo, continua
  alcançável de onde é hoje.
- **FR-10013**: A consolidação e a Distribuição (registrar ocorrência, distribuir) MUST ganhar o bloco
  "Em seguida" (FR-10002) e a volta (FR-10005).
- **FR-10014**: Os atos da cadeia da Retificação (enviar, devolver, homologar, publicar) MUST dizer, na
  resposta, quem age no passo seguinte **da Retificação**, com o papel, e MUST levar de volta ao
  Edital.
- **FR-10028**: Na resposta parcial de um ato em série (conferir documento sem recarregar a página),
  a volta ao Centro MUST aparecer quando a série termina (não há outro documento a conferir), ao lado
  da volta à convocação; enquanto houver próximo, o "próximo" da própria tela basta.
- **FR-10015**: O bloco MUST ser um só componente, usado pela decisão de recurso (que hoje o escreve no
  próprio modelo) e pelas telas novas, e MUST NOT ser usado onde o bloco do marco já está.

#### B. Ações por intenção (incremento B, OP-2)

- **FR-10016**: O Centro de Controle MUST ter, na primeira dobra e ao lado de "O que fazer agora", o
  cartão **"Precisa fazer outra coisa?"**, com as ações que nenhum estado exige, agrupadas pela
  intenção, nesta ordem:
  1. **Corrigir o Edital ou mudar uma data** — a Retificação;
  2. **Informar os candidatos** — o comunicado do Edital (página pública) e o aviso aos candidatos
     (e-mail sobre um resultado ou chamada), cada um com o canal;
  3. **Ver as inscrições recebidas (N)**;
  4. **Suspender as inscrições** ou **Retomar as inscrições**, uma das duas;
  5. **Encerrar ou cancelar o Edital** — por último, em peso fraco, levando à tela de cada ato, que
     mostra antes o que ainda está em aberto.
- **FR-10017**: O cartão MUST ler o **mesmo conjunto de ações** que a página já calcula (a `104`), mais
  as permissões de comunicado e de aviso que o Centro já lê. MUST NOT existir regra de disponibilidade
  nova: o cartão reparte e nomeia, e não decide. *Desde 21/12 (decisão do usuário):* o aviso pede
  também **algo a avisar** — resultado publicado vigente, o critério da tela "Avisos aos candidatos",
  ou chamada comunicada por publicação, o da tela da convocação —, lido pelos mesmos critérios das
  duas telas, e não por uma regra própria do cartão. Custa até duas consultas `EXISTS`, só a quem
  envia aviso com a chave ligada e o Processo ativo (SC-3806). O critério mede **"existe resultado
  vigente"**, e não "há natureza ainda não avisada": com tudo já avisado, a linha continua, a tela
  diz "nada novo a avisar", e o reenvio fica na página de cada aviso. Perguntar pelas naturezas
  pendentes (`naturezas_pendentes`) custaria uma consulta por marco. *Desde a segunda decisão de
  21/12:* a página de destino, "Avisos aos candidatos", MUST listar também as chamadas comunicadas
  por publicação — uma linha por marco e lista, com o mesmo filtro da convocação —, e cada linha MUST
  levar à seção do aviso na convocação do marco, de onde a prévia da chamada certa se abre. Com
  chamada e sem resultado, a página MUST NOT dizer "Nenhum resultado foi publicado".
- **FR-10018**: Uma linha MUST NOT aparecer quando a ação não existe para o Edital, quando a chave que
  a liga está desligada no ambiente, ou quando o estado do Edital não a permite — nem em texto, nem
  desabilitada. A ação que a `104` mostra desabilitada com motivo MUST NOT aparecer no cartão. O aviso
  sem resultado publicado nem chamada comunicada por publicação conta como incompatível com o estado
  (decisão de 21/12, FR-10017): a linha não aparece; a consulta do histórico dos avisos continua em
  "Ações e consultas do Edital", para quem a lê. A chamada MUST contar só para quem tem a base da
  origem chamada (a gestão da comissão): o cartão não oferece o que a página de destino não mostra
  àquela pessoa (segunda decisão de 21/12).
- **FR-10019**: A linha que a pessoa pode praticar MUST levar à tela do ato, onde a autorização e a
  confirmação continuam sendo as de hoje. Nenhuma linha MUST praticar ato.
- **FR-10020**: A linha de uma ação que existe, está ligada e é compatível com o estado, mas não é da
  pessoa, MUST aparecer **só a quem conduz o Edital** (presidência ativa ou gestão da comissão), em
  texto, sem link, com **o papel** que pode ("quem elabora Retificações propõe"), e MUST NOT nomear
  permissão (`Q-OP-1`). A quem não conduz, MUST NOT aparecer.
- **FR-10021**: O nome da linha MUST ser o da intenção, e o nome do GPS MUST aparecer junto, em tom
  menor ("por Retificação: homologada e publicada antes de valer"), para que a pessoa reconheça a tela
  ao chegar.
- **FR-10022**: Sem nenhuma linha para a pessoa, o cartão MUST NOT aparecer.
- **FR-10023**: As ações que vão para o cartão MUST sair de "Ações e consultas do Edital" e de
  "Interromper o Edital", e cada ação MUST aparecer num lugar só (`Q-OP-2`). **Exceção** (decisão do
  usuário de 21/12): "Retomar as inscrições" MUST continuar também ao lado do estado das inscrições
  ("Inscrições suspensas desde…"), como a `194` decidiu em 17/12 — ali o link responde ao estado que
  a linha anuncia, no lugar em que a pessoa lê que o recebimento parou, e não é uma segunda lista de
  ações.
- **FR-10024**: A nota de cobertura de Minhas atividades, que hoje manda as ações por intenção "ao
  Centro de Controle de cada Edital", MUST passar a nomear o cartão ("Precisa fazer outra coisa?, no
  Centro de cada Edital").

#### C. Validação e governança

- **FR-10025**: O incremento B MUST ser validado com a equipe, com o roteiro de
  [validacao-com-a-equipe.md](validacao-com-a-equipe.md). O incremento A MUST NOT esperar a validação.
  *Redação de 18/12 (`Q-OP-3`, alternativa A):* a validação vinha **antes** da implementação de B.
  *Desde 21/12 (decisão do usuário, alternativa B na prática):* B se implementa antes, e a validação
  olha o cartão **no sistema**; o PR de B MUST ficar em rascunho até ela, e o que ela recusar MUST
  voltar à spec antes de o cartão mudar.
- **FR-10026**: A seção "Operação e ajuda" (a governança aprovada em 17/12) MUST constar do plano: o
  que esta spec muda em fluxo existente e em ajuda contextual, e o que os tutoriais da operação (onda
  5) passam a poder descrever.

### Requisitos de experiência

- **UX-1700**: O bloco "Em seguida" MUST ter a aparência do bloco da `139` (mesmas classes de estilo),
  logo abaixo da mensagem de sucesso, e o foco MUST ir para a mensagem de sucesso, como hoje.
- **UX-1701**: O cartão por intenção MUST caber na primeira dobra a 1440 × 900 ao lado de "O que fazer
  agora", e MUST empilhar abaixo dele no estreito (375 px), sem rolagem horizontal.
- **UX-1702**: Encerrar e cancelar MUST vir por último no cartão, separados das demais por espaço, em
  peso fraco, e MUST NOT ter a aparência de botão primário nem de botão perigoso: são links para a tela
  que confere antes (o gesto excepcional não fica no lugar da próxima ação, a FR-4741 da `136`).
- **UX-1703**: Nenhum estilo, script ou manipulador escrito no modelo: a CSP recusa (folhas em arquivo,
  como o resto da gestão).

### Key Entities

Nenhuma entidade nova, nenhuma migration. O que se lê:

- **Andamento do Edital** (`127`): as providências, já compostas pelo Centro, com situação, papel,
  data e origem.
- **Conjunto de ações do Edital** (`104`): o que a pessoa pode fazer com o Edital agora, com o
  motivo quando não pode.
- **Inventário dos atos da gestão** (novo, só código de teste e documento): rota → forma de retorno.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-3800**: Nos cenários C05 (consolidar), C22 (publicar o resultado da Etapa) e C13 (cadeia da
  Retificação), 100% das respostas de ato dizem o que foi gravado, o que vem em seguida com o papel, e
  têm a volta ao Centro.
- **SC-3801**: Zero rotas de ato da gestão sobre um Edital redirecionam para fora da gestão (hoje,
  uma), e as 69 do inventário respondem na forma que ele diz (antes, 31).
- **SC-3802**: 100% das rotas que gravam ato na gestão estão no inventário, e a suíte reprova a
  primeira que entrar sem classificação.
- **SC-3803**: Na validação, com o Centro de hoje, a pessoa leva N cliques/segundos para achar como
  "prorrogar as inscrições" no C13; com o W2, ao menos 2 de 3 pessoas apontam o caminho na primeira
  dobra, sem ajuda (a linha de base sai da rodada; o limiar é do usuário).
- **SC-3804**: Na validação, depois de consolidar no C05 e de publicar no C22, ao menos 2 de 3 pessoas
  dizem, sem ajuda, qual é o próximo ato e quem o faz.
- **SC-3805**: Em nenhum dos cenários carregados (C02, C05, C13, C14, C22), o cartão por intenção
  mostra ação inexistente, de chave desligada ou incompatível com o estado — conferido por teste em
  cada cenário e por papel.
- **SC-3806**: O custo de consulta do Centro não cresce com o cartão (ele lê o conjunto que a página já
  calculou); o custo da resposta de ato com o bloco é medido e preso em teste. *Desde 21/12:* a
  exceção é a pergunta "há o que avisar?" (FR-10017), até duas consultas `EXISTS`, só para quem envia
  aviso — medida e presa em teste.

## Decisões

### D-001 — Uma spec com dois incrementos

O bloco Operação é uma spec, e não duas: as duas metades leem as mesmas fontes (o andamento da `127`
e o conjunto de ações da `104`), usam os mesmos nomes de papel e se validam na mesma sessão, nos mesmos
cenários. A entrega continua em dois PRs: **A** (continuidade) primeiro; **B** (intenção) depois de A
mergeado. Em 18/12, B esperaria também a validação (`Q-OP-3`); desde 21/12, a validação olha o B já
implementado (FR-10025).

### D-002 — "Em seguida" é o Centro recortado, e não derivação nova

O que vem depois de um ato é o que o Centro mostraria naquele instante, pela composição que já existe
para telas de ato (`em_aberto.do_edital`, da U1). Nenhuma tela escreve à mão o próximo passo, e nenhum
estado novo se grava: o próximo passo é lido do estado real, como o Centro o lê. Um "próximo" escolhido
por prioridade, ou um motor de fluxo, foram recusados pelo estudo de continuidade de 10/11 e pela
auditoria de 17/12.

### D-003 — Uma regra de retorno, quatro formas

O ato que encerra o trabalho da tela volta ao Centro; o que deixa trabalho na mesma tela fica, com o
bloco; o que se repete por item é série; as telas do marco mantêm o bloco delas. Uma regra escrita, e
não um caso por tela, para que o inventário seja conferível e o ato novo saiba onde cair.

### D-004 — A volta não guarda a origem

A volta é ao Centro do Edital e, quando a tela pertence a uma lista, a essa lista. Guardar de onde a
pessoa veio (Minhas atividades, o Centro, a lista de Processos) pediria parâmetro ou sessão, e
multiplicaria as voltas possíveis; o Centro é o ponto de partida comum, e Minhas atividades está na
barra.

### D-005 — O cartão por intenção reparte e nomeia, e não decide

O cartão lê o conjunto de ações que a página já calcula, e as permissões que o Centro já lê. Ele não
tem regra de disponibilidade própria: o que a `104` não oferece, o cartão não mostra. É o que garante
a regra do usuário sem uma segunda fonte de verdade.

### D-006 — Encerrar e cancelar: por último, e como caminho para a tela que confere

Encerrar e cancelar entram no cartão porque são intenções que a pessoa procura ("como encerro este
Edital?"), mas por último, em peso fraco, e como link para a tela de cada ato, que já mostra antes o
que está em aberto. O gesto excepcional continua fora do lugar da próxima ação ("O que fazer agora"),
como a `136` exige.

### D-007 — A trilha da Etapa passa pelo Edital

A `139` deixou a migalha de fora porque o lugar do Centro nela era uma decisão em aberto do estudo do
Centro. A `138` resolveu isso ao pôr o Centro na rota do Edital: o elo "Edital" da trilha **é** o
Centro. As telas da Etapa recebem esse elo; nenhuma outra trilha muda.

## Assumptions

- O Centro continua sendo a página do Edital quando há andamento (a `138`), e o "O que fazer agora"
  continua sendo a resposta a "o que é meu agora".
- `interface/em_aberto.py` (U1, #637) é a fonte do "Em seguida": já compõe o Centro para telas de ato,
  com o recorte por natureza.
- Os nomes dos papéis são os do andamento ("Quem publica resultado", "Quem elabora Retificações"); se a
  U2 mudar os nomes, o bloco e o cartão os acompanham sem mudança nesta spec.
- Os cenários C05, C13, C14 e C22 existem e carregam (a `134` e o #645); nenhum cenário novo é
  necessário. O C02 serve para "ver as inscrições" e "informar os candidatos".
- A chave dos comunicados e a da suspensão estão ligadas em todo ambiente desde 17/12/2026; o cartão
  obedece a elas a cada requisição.
- A equipe que valida tem duas ou três pessoas, que acumulam papéis.
