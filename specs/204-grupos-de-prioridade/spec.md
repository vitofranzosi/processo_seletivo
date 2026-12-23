# Feature Specification: Grupos de prioridade

**Feature Branch**: `claude/204-grupos-de-prioridade`

**Created**: 2026-12-21

**Status**: Implementada em 22/12/2026; clarificada com o usuário em 21/12/2026 (Q-GP-1 a Q-GP-5, todas
na recomendada). **Pendente a confirmação da procuradoria** sobre a precedência da reserva (FR-10829)

**Input**: Os grupos de prioridade dos editais de bolsistas da UAB — a lacuna de domínio dos grupos
na convocação para a Etapa, a sétima da seção 5 de
`doc/biblioteca-de-modelos-2026-12-16/06-lacunas-do-gps.md`. O art. 20 da Portaria CAPES 309/2024
manda priorizar os docentes efetivos; os editais do Cefor fazem isso com grupos ordenados,
escolhidos na inscrição (Grupo 1, efetivos do campus ofertante; Grupo 2, efetivos de outros campi;
Grupo 3, externos). A Etapa seguinte convoca primeiro os N melhores do Grupo 1 por código e completa
com o Grupo 2 e depois o 3; publicam-se listas por grupo, e quem não é convocado não é classificado
no resultado final. É o que permite aos modelos de referência 5 (Edital 14/2026) e 7 (Edital
114/2026) da `201` voltarem ao catálogo.

> **Faixa de identificadores.** Esta spec abre em **FR-10800**, **SC-4600** e **UX-2500**, número de
> feature **204**. O teto medido em 21/12/2026 em todas as refs remotas (a `main` em `6fb22d3f` e os
> PRs abertos #661, #671 e #672), nas worktrees desta máquina e nas notas das sessões era o da `203`
> (o requisito dez mil setecentos e quarenta e três). A centena que a `203` deixou de folga para quem
> abrisse em paralelo fica intocada. A reserva foi registrada na nota compartilhada das sessões
> irmãs. As decisões desta feature começam em `D-001`; as perguntas ao usuário são `Q-GP-1` a
> `Q-GP-5`.
>
> **Como esta spec cita outras.** Requisito de outra feature, pelo identificador e pela feature ("a
> FR-10441 da `201`"); decisão de outra feature, pelo assunto e pela data, nunca pelo identificador.
> As lacunas e os achados da biblioteca de 16/12 se citam pelo assunto e pelo arquivo.

## Por que esta feature existe

Em 21/12/2026 o usuário decidiu que os modelos 5 e 7 de 16/12 ficam **fora da primeira leva** da
`201`. Os dois dependem dos grupos de prioridade, e os grupos não são particularidade do Cefor: são a
forma que a instituição dá a uma norma da CAPES. Sem eles, o modelo levaria a um Edital UAB em
desacordo com a portaria. A revisão de domínio da `201` já apontava o risco na pergunta M5-6
(`specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md`): com o corte que o GPS tem, *"um
externo com mais pontos passa à frente de um docente do campus"*, e uma limitação que muda quem é
selecionado tira o modelo da leva (FR-10441 da `201`).

A norma, nas palavras que os dois editais transcrevem:

> Para as modalidades de Professor Formador e Professor Conteudista, os processos seletivos deverão
> priorizar a participação dos docentes efetivos do quadro da instituição, sendo admitida a ocupação
> de vagas não preenchidas por professores externos. (Portaria CAPES 309/2024, art. 20)

O que o GPS faz hoje com um Edital assim é a pior das duas saídas: **aceita** compô-lo e
publicá-lo, e **ordena sem o grupo**. A prioridade fica só no texto, e quem conduz o certame refaz à
mão, fora do sistema, a convocação que o sistema calculou — ou não refaz.

### A regra nos editais do acervo

Seis editais lidos têm grupos (`doc/biblioteca-de-modelos-2026-12-16/matriz/leituras.json` e as duas
extrações):

| Edital | Grupos | Etapa que o grupo governa | Quantos por código | Reserva de vagas |
|---|---|---|---|---|
| 14/2026 (modelo 5) | 3: efetivos do campus, de outros campi, externos | Entrevista | 10 | não |
| 114/2026 (modelo 7) | 3, idem | Prova de Desempenho Didático | 4 | sim, por ordem de convocação (50 posições) |
| 06/2026 | 3, idem | Prova de Desempenho Didático | 4 | — |
| 61/2026 (Pronatec) | 3: servidores lotados no Cefor, de outros campi, externos | Entrevista | não consta | não |
| 74/2025 | **2**: servidores efetivos, externos | Entrevista | 6 | não |
| 122/2022 | **2**: concursados do Ifes, externos | Entrevista | 4 | sim, por ordem de convocação (21 posições) |

O que os seis têm em comum:

1. **O candidato escolhe o grupo na inscrição**, junto com o código (o Perfil). No 14/2026 e no
   114/2026 o grupo entra até no nome do arquivo que ele envia.
2. **Os grupos são ordenados e valem para o Edital inteiro**: as definições não mudam de um código
   para outro, embora "o campus ofertante" seja o de cada código.
3. **O grupo governa a convocação para a Etapa seguinte, por código.** 14/2026, item 6.1: *"Serão
   convocados prioritariamente Professores Concursados do Ifes do Grupo 1 mais bem classificados na
   Prova de Títulos, até o limite máximo de 10 (dez) candidatos por código de inscrição."*
4. **Quem não é convocado não é classificado no resultado final** (14/2026, 6.1; 114/2026, 6.3.1 —
   que admite convocá-lo depois, por necessidade institucional, dentro da validade).
5. **Publicam-se listas por grupo**: de inscritos no 14/2026 (item 4) e de classificação no
   114/2026 (6.1.4) e no 14/2026 (9.3).
6. **A ordem dos grupos se repete depois da Etapa**: na mobilidade entre perfis (14/2026, item 10;
   114/2026, 8.3), e, no 61/2026, na convocação para a vaga — *"só esgotado ou vazio o G1 chama o G2,
   e só então o G3"*.

O que varia: **dois ou três grupos**; o número convocado por código; e a existência de reserva de
vagas ao lado dos grupos (114/2026, 122/2022).

### O que os editais não dizem com clareza

**Quando o grupo seguinte entra.** *(Respondida: no próprio corte — `Q-GP-2`.)* O 14/2026 diz no item 6.1 "até o limite de 10, prioritariamente
do Grupo 1", o que se lê como uma convocação só, completada na hora. Mas o item 4 e o 6.6 dizem que
os Grupos 2 e 3 são convocados *"após os resultados de ambas as etapas, caso o número de classificados
deste grupo seja menor que 10"*, e o 114/2026 repete (6.1.6: *"Após a realização das etapas do
processo seletivo, caso o número de candidatos classificados do Grupo 1 seja inferior a 4"*). Lido
assim, é uma segunda rodada, depois dos resultados do Grupo 1. É a `Q-GP-2`.

**Se o grupo vale depois da Etapa.** *(Respondida: vale até a vaga — `Q-GP-3`.)* "Três listas de classificação" pode querer dizer que o resultado
final é ordenado pelo grupo antes da nota — todo o Grupo 1 antes do Grupo 2 —, ou só que a mesma
ordem por nota é apresentada em três partes. A portaria fala em "ocupação de vagas não preenchidas
por professores externos", o que sugere a primeira leitura. É a `Q-GP-3`.

**Como o grupo convive com a reserva de vagas.** *(Respondida: a reserva primeiro — `Q-GP-4`.)* No 114/2026 o candidato escolhe o grupo **e** a
modalidade (AC, PcD, PPIQ, PTT), e a convocação segue a tabela de 50 posições **e** a prioridade
G1 > G2 > G3. Nenhum dos dois editais diz qual manda quando as duas regras apontam pessoas diferentes.
É a `Q-GP-4`.

**O que acontece com quem não comprova o grupo.** *(Respondida: vai ao grupo comprovado — `Q-GP-5`.)* Só o 61/2026 diz: *"quem não prova o vínculo de G1
ou G2 cai para G3 automaticamente"*. Os outros pedem o comprovante (a declaração da chefia, o
documento "para docentes concursados no Ifes") e não escrevem o efeito. É a `Q-GP-5`.

## Clarifications

### Session 2026-12-21

- Q: O grupo é um eixo próprio da inscrição, ao lado da Modalidade, ou uma Modalidade? (Q-GP-1) → A:
  **eixo próprio**. Não reserva vaga nem tem Regra Normativa; a inscrição guarda grupo e Modalidade
  em campos distintos. O mérito da decisão de 12/09/2026 — a cascata é do corte e dispara por
  contagem de classificados — se mantém; muda só a forma (o grupo não é recorte). Ver FR-10804 e
  FR-10810.
- Q: O grupo seguinte completa no próprio corte, ou só depois dos resultados do anterior? (Q-GP-2) →
  A: **no próprio corte**. Uma convocação só: o corte toma o Grupo 1 e completa na hora com o 2 e o
  3, contando os classificados no marco que convoca. Quem é eliminado na Etapa governada não é
  reposto, salvo pela continuação, como hoje. Ver FR-10812.
- Q: A ordem dos grupos vale só para a Etapa governada, ou também no resultado final e na
  convocação para a vaga? (Q-GP-3) → A: **vale até a vaga**. O resultado final lista todo o grupo
  anterior antes do seguinte, cada um pela nota, e a convocação esgota o grupo anterior antes de
  chamar o seguinte. Ver FR-10819.
- Q: Num Edital com grupos e reserva de vagas, qual regra manda primeiro? (Q-GP-4) → A: **a reserva
  primeiro**. A sequência de convocação e as listas de Modalidade decidem a lista; dentro de cada
  lista, o grupo vem antes da nota — no corte para a Etapa e na convocação. Leitura jurídica a
  confirmar com a procuradoria, registrada como tal (FR-10820).
- Q: O que acontece com quem não comprova o grupo declarado? (Q-GP-5) → A: **vai ao grupo
  comprovado**. Quem avalia registra o grupo que a documentação comprova (sem vínculo nenhum, o
  último), com motivo e recurso; o candidato continua no certame. Ver FR-10824.

## O que o GPS já tem, e o que serve ou conflita

Conferido no código e nas specs em 21/12/2026.

| O que existe | Serve? | Por quê |
|---|---|---|
| **O marco da Classificação e o corte** (`014`, `015`): ordem por pontuação ou média ponderada; alvo fixo ou das vagas do Perfil; excedente; empate na fronteira; o marco que governa a Etapa seguinte; continuação | **Serve, e é onde a prioridade mora.** O "até 10 por código" já é um alvo fixo de 10 num corte por Perfil, e "quem não é convocado não é classificado" já é o corte sem continuação | O corte toma as primeiras posições da ordem **dentro de cada recorte** (Perfil, marco, lista), e só por nota. Não há ordem entre grupos antes da nota |
| **O recorte e a Modalidade** (`016`, `163`): uma lista por Modalidade; a inscrição declara **uma** Modalidade; a ampla alcança todos | **Não serve para o grupo**, e é o conflito central | No 114/2026 o mesmo candidato é do Grupo 1 **e** da lista PPIQ. Se o grupo fosse Modalidade, a inscrição precisaria de duas, e o GPS admite uma (a `158` registra o mesmo limite). E o grupo não reparte vaga — "cada código tem 1 vaga" no 14/2026 —, enquanto a Modalidade reparte. A extração do 14/2026 recusou a mesma saída pelo mesmo motivo |
| **A decisão do usuário de 12/09/2026, ao especificar a `016`**: a cascata do 14/2026 é da `014`, como uma segunda espécie de alvo derivado, que dispara por contagem de **classificados**, e não de vagas ocupadas | **O mérito serve; a forma não.** | A decisão fixou duas coisas: a cascata é do corte, e o gatilho é contagem de classificados. As duas são mantidas aqui (FR-10811 e FR-10812; a `Q-GP-2` confirmou o gatilho no próprio corte). Mas a mesma decisão descreveu a cascata como algo que "lê `callRules` e alcança o recorte seguinte", isto é, com o grupo como recorte. O 114/2026, que a decisão não leu, mostra que o grupo não pode ser recorte. A `Q-GP-1` respondeu: eixo próprio |
| **As regras de convocação da Regra Normativa** (`callRules`): publicadas, sem consumidor | **Não.** | São da Modalidade e da norma que a fundamenta. O grupo não tem Regra Normativa: a norma (a portaria) fundamenta a ordem entre grupos, e não uma reserva |
| **A sequência de convocação** (`184`): posições AC, PcD, PPIQ… para as vagas que surgem depois | **Não para o grupo; convive com ele** | Distribui **quantidade** de vagas entre listas de Modalidade, na ocupação. Não ordena nomes nem governa o corte entre Etapas. No 114/2026 ela continua fazendo o que faz, e decide a lista antes do grupo (`Q-GP-4`) |
| **A passagem entre cotas** (`158`, só a spec, com oito perguntas abertas) | **Não; registra o mesmo limite** | Trata da vaga reservada sem ocupante que passa por outras cotas antes da ampla. Deixa de fora, com as mesmas palavras, a inscrição em mais de uma cota com prioridade entre elas |
| **O fato declarado** (data ou número inteiro, congelado na inscrição) | **Não** | Um inteiro 1, 2 ou 3 carregaria o número, mas não o nome, a definição publicada nem a ordem; e o fato declarado só é lido pelo desempate |
| **A publicação do resultado e da lista de inscritos** (`017`, `148`): uma publicação por Perfil, marco e lista; a de inscritos agrupa por Perfil e lista | **Serve como forma** | A lista por grupo é uma divisão a mais dentro do Perfil, ao lado da lista de Modalidade |

**A alternativa que a revisão da `201` sugeriu — um Perfil por grupo — não serve**, e fica
registrada como descartada (`D-001`): triplicaria os códigos, repartiria entre grupos a vaga que o
edital não reparte ("cada código tem 1 vaga") e continuaria sem cascata, porque o GPS não convoca de
um Perfil para outro.

### Vocabulário

- **Grupo de prioridade** (na tela, **grupo**): uma das categorias ordenadas de candidatos que o
  Edital declara, com nome e definição, e que o candidato escolhe na inscrição. Não é Modalidade: não
  reserva vaga, não tem Regra Normativa e não forma lista de concorrência própria.
- **Ordem dos grupos**: a ordem em que o Edital os declara; o primeiro é o de maior prioridade.
- **Prioridade por grupo** de um marco: o marco que a declara ordena, para o corte, todo o grupo
  anterior antes do seguinte, e cada grupo pela nota.
- **Completar** (o corte): convocar do grupo seguinte o que faltou ao anterior para chegar ao alvo.
- **Lista por grupo**: a divisão, por grupo, de uma lista de inscritos ou de classificação de um
  Perfil.
- **Marco**, **corte**, **alvo**, **excedente**, **continuação**, **recorte**, **Modalidade**: como na
  `014`, na `015` e na `016`.

## Escopo desta entrega

**Dentro**: declarar os grupos no Edital; a escolha do grupo na inscrição; a prioridade por grupo no
corte que governa a Etapa seguinte; as listas por grupo nas publicações; a comprovação do grupo,
com o grupo comprovado substituindo o declarado (`Q-GP-5`); a ordem dos grupos no resultado final e
na convocação para a vaga (`Q-GP-3`); a composição com a reserva de vagas, com a lista antes do
grupo (`Q-GP-4`); a Retificação dos grupos; o conteúdo canônico dos modelos de referência com
grupos, para que os modelos 5 e 7 possam voltar.

**Fora**, e por quê:

- **A volta dos modelos 5 e 7 ao catálogo.** É um PR próprio de cada modelo, depois da revisão de
  domínio dele, como a `201` manda para todo modelo real. Esta feature entrega o que eles precisam e
  responde à M5-6; não responde às demais perguntas dos dois modelos.
- **A mobilidade entre perfis** (14/2026, item 10; 114/2026, cap. 8). Usa a mesma ordem de grupos,
  mas convoca de um Perfil para outro "no interesse da Administração", o que o GPS não faz para
  ninguém. Continua no texto do Edital.
- **O documento exigido só de um grupo** (a declaração de lotação, "para docentes concursados no
  Ifes"). É o achado A-2 da importação, mais geral que os grupos — documento com condição. A
  comprovação do grupo, aqui, acontece na avaliação da Etapa que o Edital indicar (FR-10830), e não por
  documento condicionado.
- **A importação da configuração** (`183`) com grupos. O contrato `gps.edital.configuracao/1` não
  tem onde pô-los, e as extrações registram os grupos como "não representável". Ampliar o contrato
  é um incremento da `183`.
- **Prioridade entre grupos sem Etapa que ela governe**, isto é, numa seleção de Etapa única. Nenhum
  dos seis editais faz isso. Com a `Q-GP-3` respondida "vale até a vaga", o marco final de um Edital
  com grupos já ordena pelo grupo (FR-10819), e isso basta para esse caso se ele aparecer.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Convocar para a Entrevista o Grupo 1 primeiro (Priority: P1)

A Presidência elabora um Edital de orientadores de TFC como o 14/2026: sete códigos, uma vaga cada,
Prova de Títulos e Entrevista. Declara três grupos e diz que o marco da Prova de Títulos, que
convoca 10 por código para a Entrevista, tem prioridade por grupo. Num código com 6 inscritos do
Grupo 1, 3 do Grupo 2 e 20 do Grupo 3, o corte convoca os 6 do Grupo 1, os 3 do Grupo 2 e o melhor
do Grupo 3 — e não os 10 de maior nota, que seriam quase todos externos.

**Why this priority**: É a regra da portaria e o motivo de os dois modelos terem saído da leva. Sem
ela, o GPS seleciona outra pessoa.

**Independent Test**: Compor um Edital com três grupos e um marco com prioridade por grupo, inscrever
candidatos dos três grupos com notas cruzadas, emitir o corte e conferir quem é convocado.

**Acceptance Scenarios**:

1. **Given** um código com alvo 10, 6 inscritos do Grupo 1, 3 do Grupo 2 e 20 do Grupo 3, o melhor
   do Grupo 3 com nota maior que a de todos do Grupo 1, **When** o corte é emitido, **Then** os
   convocados são os 6 do Grupo 1, os 3 do Grupo 2 e o 1º do Grupo 3, numa convocação só
   (`Q-GP-2`).
2. **Given** um código com 15 inscritos do Grupo 1, **When** o corte é emitido, **Then** os
   convocados são os 10 melhores do Grupo 1 e ninguém dos outros grupos.
3. **Given** um Edital sem grupos, **When** o corte é emitido, **Then** o resultado é idêntico ao de
   hoje.
4. **Given** empate na 10ª posição entre dois candidatos do Grupo 2, **When** o corte é emitido,
   **Then** a regra de empate do marco se aplica dentro do Grupo 2, e nenhum candidato do Grupo 3
   entra por causa do empate.

---

### User Story 2 - O candidato escolhe o grupo, e as listas saem por grupo (Priority: P1)

O candidato se inscreve num código e escolhe o grupo, vendo o nome e a definição publicada de cada
um. A lista de inscritos e as de classificação do código saem divididas por grupo, na ordem dos
grupos.

**Why this priority**: Sem a escolha não há grupo a priorizar; sem as listas, o candidato não confere
a própria posição, e o Edital não cumpre o que publica.

**Independent Test**: Inscrever-se num Edital com grupos e conferir a escolha obrigatória, o
comprovante, a lista de inscritos e a de classificação.

**Acceptance Scenarios**:

1. **Given** um Edital com grupos, **When** o candidato tenta enviar a inscrição sem grupo, **Then** o
   envio é recusado nomeando o campo.
2. **Given** uma inscrição enviada com o Grupo 2, **When** o candidato abre o comprovante, **Then**
   ele lê o nome do grupo escolhido.
3. **Given** a lista de inscritos publicada de um código, **When** alguém a abre, **Then** os inscritos
   aparecem em uma parte por grupo, na ordem dos grupos, com o nome de cada grupo.

---

### User Story 3 - O grupo segue depois da Etapa (Priority: P2)

*Respondida pela `Q-GP-3`: vale até a vaga.* O resultado final do código lista todo o Grupo 1
classificado antes do Grupo 2, e a convocação para a vaga esgota o Grupo 1 antes de chamar o 2.

**Why this priority**: Decide quem ocupa a bolsa quando há mais classificados que vagas. É P2 porque
a Etapa governada (história 1) já resolve a maior parte dos casos: com alvo 10 e uma vaga, os
convocados para a Entrevista são quase sempre do Grupo 1.

**Independent Test**: Com classificados dos três grupos num código de uma vaga, homologar o resultado
e convocar; conferir quem é convocado.

**Acceptance Scenarios**:

1. **Given** um código de 1 vaga com um classificado do Grupo 1 (nota 62) e um do Grupo 2 (nota 95),
   **When** a vaga é convocada, **Then** o convocado é o do Grupo 1.
2. **Given** o resultado final publicado desse código, **When** alguém o abre, **Then** o do Grupo 1
   aparece em 1º, na parte do Grupo 1, e o do Grupo 2 em 2º, na parte do Grupo 2.
3. **Given** o Grupo 1 sem classificado nenhum, **When** a vaga é convocada, **Then** é convocado o
   1º do Grupo 2 — "admitida a ocupação de vagas não preenchidas".

---

### User Story 4 - Grupo e reserva de vagas no mesmo Edital (Priority: P2)

*Respondida pela `Q-GP-4`: a reserva primeiro.* Num Edital como o 114/2026, o candidato escolhe grupo
e Modalidade. A sequência de convocação e as listas de Modalidade decidem a lista; dentro de cada
lista, o grupo vem antes da nota — no corte para a Etapa e na convocação para a vaga.

**Why this priority**: É o que o modelo 7 precisa. O modelo 5 não tem reserva e volta sem ela.

**Independent Test**: Compor um Edital com três grupos e quatro listas, inscrever candidatos com as
combinações relevantes e conferir corte e convocação contra o exemplo da `Q-GP-4`.

**Acceptance Scenarios**:

1. **Given** a posição da sequência de convocação é PPIQ, sobram um candidato do Grupo 1 na ampla
   (nota 80) e um do Grupo 2 na PPIQ (nota 90), e nenhum PPIQ do Grupo 1, **When** a vaga é
   convocada, **Then** é convocado o do Grupo 2 na PPIQ, e a convocação cita a posição da sequência
   e a ordem dos grupos.
2. **Given** a lista PPIQ de um código com um candidato do Grupo 3 (nota 95) e um do Grupo 1 (nota
   70), **When** o corte para a Prova de Desempenho Didático é emitido nessa lista, **Then** o do
   Grupo 1 vem antes do do Grupo 3.
3. **Given** a lista PPIQ sem candidato nenhum na posição PPIQ da sequência, **When** a vaga é
   convocada, **Then** a reversão à ampla segue a regra que já existe, e, na ampla, o grupo vem antes
   da nota.

---

### User Story 5 - Comprovar o grupo declarado (Priority: P3)

*Respondida pela `Q-GP-5`: vai ao grupo comprovado.* Quem avalia a Etapa em que o grupo se comprova
registra que o candidato não comprovou o grupo declarado e qual grupo a documentação comprova, com
motivo; o candidato passa a concorrer no grupo comprovado, continua no certame, e pode recorrer.

**Why this priority**: Sem ela, quem declara Grupo 1 sem ser efetivo passa à frente de todos — mas é
o caso de exceção, e as listas e o corte servem sem ela.

**Independent Test**: Declarar Grupo 1 sem comprovante, registrar a não comprovação, e conferir o
grupo resultante, o corte e o recurso.

**Acceptance Scenarios**:

1. **Given** uma candidata que declarou o Grupo 1 e cuja documentação comprova que é efetiva de
   outro campus, **When** quem avalia registra o Grupo 2 como comprovado, **Then** ela passa a
   concorrer no Grupo 2, e o corte que ainda não foi emitido a considera no Grupo 2.
2. **Given** um candidato que declarou o Grupo 1 e não comprova vínculo nenhum, **When** a não
   comprovação é registrada, **Then** ele passa ao último grupo e continua no certame.
3. **Given** o registro do grupo comprovado, **When** o candidato recorre e o recurso é provido,
   **Then** o grupo declarado volta a valer, e o corte emitido no intervalo é acusado como obsoleto.

---

### User Story 6 - Os modelos de referência levam grupos (Priority: P3)

O conteúdo canônico de um modelo de referência da `201` declara os grupos e a prioridade do marco,
e aplicar o modelo cria um Edital com eles, como cria com o resto.

**Why this priority**: É o que permite aos modelos 5 e 7 voltarem; a volta de cada um é o PR próprio
dele.

**Independent Test**: Aplicar o modelo sintético da suíte com grupos e conferir os grupos e o marco
do Edital derivado.

**Acceptance Scenarios**:

1. **Given** um modelo de referência com três grupos e um marco com prioridade por grupo, **When** é
   aplicado, **Then** o Edital derivado tem os três grupos, na mesma ordem, e o marco com prioridade.

---

### Edge Cases

- **Grupo sem inscritos** num código: o corte passa ao grupo seguinte sem registro de falta.
- **Todos os grupos somados não chegam ao alvo**: todos são convocados, como hoje.
- **Inscrito num grupo que a Retificação removeu**: a Retificação que remove ou reordena grupos
  depois da primeira inscrição enviada é recusada (FR-10806).
- **Candidato eliminado na Etapa governada**: a vaga dele na Etapa não é reposta, como hoje
  (`Q-GP-2`); a continuação do corte, onde o marco a admite, é que convoca o seguinte.
- **Candidato que declarou grupo de prioridade menor que o seu** (um efetivo do campus que escolheu o
  Grupo 3): fica no declarado. O ato da `Q-GP-5` só rebaixa (FR-10824); a escolha do grupo é do
  candidato.
- **Grupo comprovado registrado depois do corte emitido**: o corte não muda; a prontidão o acusa como
  obsoleto (FR-10826), como acusa hoje a mudança de nota.
- **Continuação do corte** (114/2026, 6.3.1: convocar depois quem não foi convocado, dentro da
  validade): a continuação segue a mesma ordem — o grupo anterior antes do seguinte.
- **Empate na fronteira entre grupos**: não existe — o último do Grupo 1 e o primeiro do Grupo 2 nunca
  empatam, porque o grupo vem antes da nota.
- **Marco com prioridade por grupo num Edital sem grupos**: a publicação recusa.
- **Edital com grupos e marco terminal sem prioridade**: a publicação recusa (FR-10831) — a ordem
  dos grupos vale até a vaga (`Q-GP-3`), e a ordem da vaga é a do marco terminal.
- **O mesmo candidato em dois códigos** (onde o Edital admite): o grupo é da inscrição, e não da
  pessoa; cada inscrição escolhe o seu.
- **Edital com grupos e marco que governa uma Etapa sem prioridade**: a publicação adverte e não
  impede, e o documento publica a exceção — quem é de um grupo pode ir àquela Etapa antes de quem é
  dos grupos anteriores.
- **Grupo cujo nome repete outro, ou grupo sem definição**: a composição recusa.
- **Nome de grupo com mais de 120 caracteres**: recusam a composição, a cópia e a Retificação, pelo
  mesmo limite.

## Requirements *(mandatory)*

### Functional Requirements

**Declarar os grupos**

- **FR-10800**: O elaborador MUST poder declarar, na composição do Edital, uma lista ordenada de dois
  ou mais grupos de prioridade, cada um com nome e definição. Sem lista, o Edital não tem grupos, e
  nada muda nele.
- **FR-10801**: Os grupos MUST valer para todos os Perfis do Edital; a ordem declarada é a ordem de
  prioridade, e a primeira posição é a de maior prioridade.
- **FR-10802**: A composição MUST recusar grupo sem nome, sem definição ou com nome repetido, e lista
  com um grupo só.
- **FR-10803**: O documento do Edital MUST publicar os grupos, na ordem, com nome e definição, e dizer
  em que Etapa a prioridade se aplica e quantos são convocados por código. Onde um marco não a
  observa, o documento MUST dizer a exceção, com a Etapa nomeada (e o Perfil, quando outro a observa).
- **FR-10804**: O grupo MUST NOT ser Modalidade (`Q-GP-1`): não reserva vaga, não exige Regra
  Normativa, não forma lista de concorrência e não entra no quadro de vagas nem nas prévias de cotas.
  Na ocupação, ele só ordena dentro da lista (FR-10820).
- **FR-10805**: Os grupos MUST entrar no conteúdo publicado do Edital com versão de esquema, e o
  conteúdo publicado antes desta feature MUST ser lido como Edital sem grupos.
- **FR-10806**: A Retificação MUST poder corrigir nome e definição de um grupo a qualquer tempo, e
  MUST recusar acrescentar, remover ou reordenar grupos depois da primeira inscrição enviada, nomeando
  o motivo. Antes dela, a mudança da lista MUST valer a partir da publicação, sem vigência marcada para
  depois.

**Escolher o grupo na inscrição**

- **FR-10807**: Num Edital com grupos, a inscrição MUST exigir a escolha de exatamente um grupo,
  mostrando nome e definição de cada um, e recusar o envio sem ela.
- **FR-10808**: O grupo escolhido MUST ficar congelado no envio da inscrição, como a Modalidade, e só
  mudar pelo ato do FR-10824 ou pelo recurso contra ele.
- **FR-10809**: O comprovante da inscrição e a área do candidato MUST mostrar o grupo escolhido.
- **FR-10810**: Num Edital com grupos e Modalidades, o candidato MUST escolher os dois, em campos
  distintos, e a inscrição MUST guardar os dois.

**Prioridade no corte**

- **FR-10811**: O elaborador MUST poder declarar, num marco que governa uma Etapa seguinte, que ele tem
  **prioridade por grupo**. Só se declara num Edital com grupos. Sem ela, a publicação MUST advertir,
  nomeando o marco e a Etapa, e MUST NOT impedir.
- **FR-10812**: No corte de um marco com prioridade por grupo, o GPS MUST tomar as posições do alvo,
  em cada recorte, primeiro do grupo de maior prioridade, pela ordem do marco, e completar com o
  grupo seguinte, e assim por diante, até o alvo — **na mesma emissão** (`Q-GP-2`). O que se conta
  para completar é o número de classificados do grupo no marco que convoca.
- **FR-10813**: A regra de empate na fronteira MUST se aplicar dentro do grupo em que cai a última
  posição do alvo, e nunca admitir candidato de grupo posterior por causa de empate.
- **FR-10814**: O excedente do marco MUST seguir a mesma ordem: grupo antes da nota.
- **FR-10815**: A continuação de um corte com prioridade por grupo MUST seguir a mesma ordem.
- **FR-10816**: O corte de um marco sem prioridade por grupo MUST ser idêntico ao de hoje, haja ou não
  grupos no Edital.
- **FR-10817**: A prévia da classificação (`094`) e a simulação MUST mostrar o corte com a prioridade
  por grupo, e, para cada convocado, o grupo dele.
- **FR-10818**: O ato do corte MUST registrar, para cada convocado, o grupo e se ele entrou pela
  prioridade ou para completar, de modo que o recurso contra o corte leia o mesmo critério.

**Depois da Etapa**

- **FR-10819**: Num Edital com grupos, o GPS MUST ordenar pelo grupo antes da nota também o marco
  final e a convocação para a vaga (`Q-GP-3`): todo o grupo anterior classificado vem antes do
  seguinte, e a convocação só chama do grupo seguinte quando o anterior se esgota na lista.
- **FR-10831**: Num Edital com grupos, a publicação MUST recusar o marco terminal (o que não governa
  Etapa) sem prioridade por grupo, nomeando o marco. É a consequência da `Q-GP-3` na composição: o
  elaborador vê a regra que decide a bolsa, em vez de o GPS derivá-la em silêncio.
- **FR-10820**: Num Edital com grupos e Modalidades, a lista MUST ser decidida primeiro — pela
  sequência de convocação, pelas listas de Modalidade e pela reversão que já existem —, e o grupo
  MUST ordenar **dentro** de cada lista, no corte e na convocação (`Q-GP-4`). A convocação MUST citar
  a posição da sequência e a ordem dos grupos que decidiram quem foi chamado. O documento do Edital
  MUST dizer que a reserva se aplica antes da prioridade por grupo.
- **FR-10829**: A precedência da reserva sobre o grupo MUST ficar registrada nesta spec como leitura
  jurídica a confirmar pela procuradoria; se a confirmação vier contrária, a mudança é Retificação da
  regra e incremento próprio, e não ajuste silencioso.

**Listas por grupo**

- **FR-10821**: A lista de inscritos publicada de um Perfil MUST sair dividida por grupo, na ordem dos
  grupos, com o nome de cada um, dentro da divisão por lista que já existe.
- **FR-10822**: O resultado publicado de um marco com prioridade por grupo, e o resultado final, MUST
  sair divididos por grupo, na ordem dos grupos.
- **FR-10823**: Num Edital sem grupos, as publicações MUST ser idênticas às de hoje.

**Comprovar o grupo**

- **FR-10824**: O GPS MUST permitir registrar, na avaliação da Etapa que o Edital indicar como a da
  comprovação do grupo, que o candidato não comprovou o grupo declarado e **qual grupo a
  documentação comprova** — de prioridade menor que a do declarado; sem vínculo nenhum, o último —,
  com motivo (`Q-GP-5`). O candidato passa a concorrer no grupo comprovado e continua no certame.
- **FR-10830**: O elaborador MUST poder indicar, num Edital com grupos, a Etapa em que o grupo se
  comprova; sem indicação, o registro do FR-10824 fica indisponível, e a publicação adverte.
- **FR-10825**: O registro do FR-10824 MUST ser ato com autoria, data e motivo, append-only, e MUST
  ser recorrível como o resultado da Etapa em que foi registrado.
- **FR-10826**: O grupo efetivo de uma inscrição MUST ser lido sempre do último ato sobre ele, e o
  corte emitido depois do ato MUST usá-lo; o corte já emitido antes MUST continuar como foi emitido,
  e a prontidão MUST acusá-lo como obsoleto, como acusa hoje.

**Modelos de referência**

- **FR-10827**: O conteúdo canônico de um modelo de referência (`201`) MUST poder declarar grupos e a
  prioridade dos marcos, e aplicar o modelo MUST criar o Edital derivado com eles.
- **FR-10828**: O modelo sintético da suíte MUST ganhar grupos, para que a verificação de cada
  modelo da `201` exercite a prioridade sem esperar os modelos reais.

### Diretrizes de experiência

- **UX-2500**: Na composição, os grupos aparecem como lista ordenada, com a posição visível e a
  primeira posição rotulada como a de maior prioridade; o marco mostra a prioridade por grupo ao lado
  da regra de corte, e o marco terminal de um Edital com grupos diz por que ela é obrigatória.
- **UX-2501**: Na inscrição, o candidato escolhe o grupo lendo o nome e a definição de cada um, todos à
  vista, e não numa lista suspensa que esconda as definições.
- **UX-2502**: Nas listas publicadas, cada parte por grupo tem o nome do grupo como título, e a
  posição do candidato é a que o resultado lhe dá; a lista não repete a definição do grupo.
- **UX-2503**: Na consolidação da Etapa da comprovação, o grupo comprovado só oferece os grupos de
  prioridade menor que a do declarado, e o padrão é "comprovou o declarado".

### Key Entities

- **Grupo de prioridade**: pertence ao Edital; nome, definição e posição na ordem. Publicado com o
  Edital.
- **Escolha do grupo**: pertence à inscrição; o grupo escolhido, congelado no envio.
- **Prioridade por grupo do marco**: atributo do marco que governa uma Etapa.
- **Ato sobre o grupo**: o registro, na avaliação, de que o grupo declarado não se comprovou, com o
  grupo comprovado, o motivo e a autoria; append-only.
- **Etapa da comprovação do grupo**: atributo do Edital com grupos.
- **Posição no corte**: o grupo do convocado e se entrou por prioridade ou para completar.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-4600**: No cenário do 14/2026 (alvo 10; 6, 3 e 20 inscritos nos três grupos; o melhor externo
  com a maior nota), o corte convoca os 6 do Grupo 1, os 3 do Grupo 2 e 1 do Grupo 3, sem nenhum
  ajuste à mão.
- **SC-4601**: Em todos os Editais sem grupos que a suíte compõe, corte, resultado e publicações saem
  idênticos aos de antes da feature.
- **SC-4602**: O candidato identifica, no comprovante e na lista publicada, o grupo em que concorre,
  sem consultar o texto do Edital.
- **SC-4603**: Os modelos sintéticos com grupos aplicam e passam na verificação da `201` a cada
  execução da suíte.
- **SC-4604**: As cinco perguntas desta spec (`Q-GP-1` a `Q-GP-5`) têm resposta do usuário registrada
  antes do plano, e a M5-6 da revisão de domínio da `201` deixa de ser limitação.
- **SC-4606**: No cenário da `Q-GP-4` (posição PPIQ; um do Grupo 1 na ampla com 80; um do Grupo 2 na
  PPIQ com 90), a convocação chama o do Grupo 2 na PPIQ e cita a posição e a ordem dos grupos.
- **SC-4605**: Quem elabora um Edital UAB com grupos não precisa de nenhuma convocação fora do
  sistema para cumprir a prioridade da portaria na Etapa governada.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim: o elaborador passa a declarar os grupos e a prioridade
   do marco na composição, e quem avalia a Etapa indicada passa a conferir o grupo declarado e a
   registrar o comprovado quando divergir (`Q-GP-5`).
2. **Gera pendência para Minhas atividades?** Não: a conferência do grupo acontece dentro da avaliação
   de uma Etapa, que já é natureza com linha na matriz de cobertura, e o corte continua sendo o ato
   que já é.
3. **Altera um fluxo existente?** Sim: a composição ganha os grupos e a prioridade do marco; a
   inscrição, a escolha do grupo; o corte, a prévia e as publicações, a divisão por grupo — só nos
   Editais com grupos.
4. **Muda tutorial ou ajuda contextual?** Sim: o bloco que explica o corte do marco e a ajuda da
   inscrição precisam dizer o que é o grupo; o Guia do GPS (`203`) ainda não tem tutorial que cite
   essas telas.
5. **Pede procedimento novo?** Não: a prioridade já é praticada à mão, fora do GPS; o que muda é que o
   GPS a faz.

## Assumptions

- Os grupos são do Edital, e não do Perfil, porque os seis editais os definem uma vez; "o campus
  ofertante" é lido pelo candidato no Perfil que escolhe, e o GPS não confere lotação.
- O grupo é escolhido pelo candidato e não derivado de cadastro de servidor: o GPS não tem cadastro
  funcional, e a identidade institucional (`106`) diz quem a pessoa é, e não onde está lotada.
- O número de grupos é livre a partir de dois; os editais usam dois ou três.
- O ato da `Q-GP-5` só rebaixa: quem declarou grupo de prioridade menor que o seu fica no declarado.
  A resposta do usuário foi "vai ao grupo comprovado", dada sobre o exemplo de quem declarou mais do
  que comprova; o caso inverso não foi perguntado, e esta leitura — a escolha é do candidato, e só o
  rebaixamento é consequência de não comprovar — fica registrada aqui para o usuário confirmar.
- A prioridade por grupo é por Perfil (código), como nos seis editais.
- A mobilidade entre perfis, o documento condicionado ao grupo e a importação com grupos ficam fora
  (ver Escopo).
- A volta dos modelos 5 e 7 é trabalho dos PRs próprios deles, depois da revisão de domínio; esta
  feature não muda o catálogo.

## Perguntas ao usuário

As cinco foram respondidas em 21/12/2026, todas na opção recomendada; as respostas estão em
Clarifications. Cada uma foi feita com o exemplo e a consequência de cada opção:

| Pergunta | Opções apresentadas | Resposta |
|---|---|---|
| **Q-GP-1** — O grupo é eixo próprio ou Modalidade? | eixo próprio; como Modalidade (duas Modalidades por inscrição); eixo próprio só sem reserva (o modelo 7 fica fora) | eixo próprio |
| **Q-GP-2** — Quando o grupo seguinte entra? | no próprio corte; segunda rodada depois dos resultados (mais fiel à letra do 6.6, com segunda agenda); o Edital escolhe | no próprio corte |
| **Q-GP-3** — A ordem vale depois da Etapa? | até a vaga (no exemplo, a bolsa vai ao docente com 62); só na Etapa (vai ao externo com 95) | até a vaga |
| **Q-GP-4** — Grupo ou reserva primeiro? | a reserva primeiro (é convocado o do Grupo 2 na PPIQ); o grupo primeiro (o do Grupo 1 na ampla); fora desta entrega | a reserva primeiro, a confirmar com a procuradoria |
| **Q-GP-5** — Quem não comprova o grupo? | vai ao grupo comprovado; vai ao último grupo (61/2026); é eliminado | vai ao grupo comprovado |

### O que esta spec responde da revisão de domínio da `201`

- **M5-6** (grupos de prioridade do modelo 5): **respondida**. Com esta feature, a prioridade decide
  quem vai à Entrevista (FR-10812), a ordem vale até a bolsa (FR-10819), e a limitação deixa de
  existir. A proposta de 16/12 ("fora") e a alternativa "um Perfil por grupo" (`D-001`) deixam de
  valer. O modelo 5 volta com os três grupos, o marco da Prova de Títulos com prioridade por grupo,
  e a Prova de Títulos como a Etapa da comprovação.
- **Modelo 7**: a revisão da `201` não tem perguntas dele (ele já estava "aguardando revisão de
  domínio"). Esta spec responde a limitação "os três grupos de prioridade, que ordenam a convocação
  para a prova, não têm representação" do catálogo, e a convivência com as quatro listas (`Q-GP-4`).
  O roteiro de perguntas do modelo 7 continua por escrever, no PR que o trouxer.
- **Não responde**: M5-1 a M5-5, M5-7 (o terceiro critério de desempate, que é do fato declarado
  sim/não, outra lacuna da biblioteca) e M5-8; nem as limitações do modelo 7 que não são de grupo
  (submodalidades da PPIQ, PTT sem Regra Normativa, documentos com condição, Moodle).

## D-001 — Um Perfil por grupo foi descartado

*Registrada nesta spec, 21/12/2026.* A revisão de domínio da `201` sugeriu, na M5-6, representar cada
grupo como um Perfil. Descartado por três razões: triplica os códigos; reparte entre grupos a vaga
que o edital não reparte (no 14/2026, uma vaga por código, disputada pelos três grupos); e não faz a
cascata, porque o GPS não convoca de um Perfil para outro. Não é decisão de domínio — é a constatação
de que a alternativa não representa a regra —, e por isso não vai ao usuário como pergunta.
