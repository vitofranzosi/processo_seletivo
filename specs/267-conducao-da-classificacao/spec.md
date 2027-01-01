# Feature Specification: A condução da classificação que orienta sem repetir

**Feature Branch**: `claude/conducao-da-classificacao`

**Created**: 2026-12-31

**Status**: autorizada pelo usuário em 31/12/2026, sobre os protótipos do mesmo dia. A implementação começa depois do merge da `265`.

> **Faixa de identificadores.** Abre em **FR-17100**, **SC-10100** e **UX-5600**. A `266` é a jornada de inscrição, que já usava a faixa anterior quando esta foi escrita. Os tetos medidos em 31/12/2026, em todas as branches e cópias de trabalho, com os arquivos sem commit, eram o requisito dezessete mil e trinta e sete, o critério dez mil e quatro e a UX cinco mil quinhentos e dois, os três da `266`.

## Por que esta feature existe

A tela de condução reúne as listas de uma classificação e pratica o mesmo ato em várias de uma vez. Ela mostra o estado de cada operação, e não sabe o que depende do quê. O Centro do Edital sabe. Por isso as duas se contradizem. Medido em 31/12/2026, num Edital fictício de 120 inscrições e quatro listas:

- com nada classificado, a tabela diz "Falta" 16 vezes, inclusive onde nada pode ser feito ainda;
- antes da avaliação, o botão verde é classificar, e o Centro manda distribuir avaliações;
- depois de classificar, a mensagem diz que o próximo passo é publicar, e o botão verde da mesma tela é "Definir até onde se chama";
- com um recurso deferido, a lista que precisa ser refeita aparece só como "Obsoleto" na tabela, e o botão verde é outro.

Quem abre a tela precisa responder a três perguntas: em que situação estou, o que faço agora e o que vem depois.

Esta é a primeira de quatro entregas. As outras, na ordem: a conferência com conteúdo, a tela de uma lista com "Quem avança", e as vagas.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Quem preside sabe o que fazer agora (Priority: P1)

Helena abre a classificação. A primeira frase diz em que pé ela está. Logo abaixo há uma ação, com as listas que ela alcança, e uma linha com o que vem depois.

**Why this priority**: é a pergunta que a tela hoje responde errado.

**Independent Test**: a mesma classificação, de "nada avaliado" a "vagas definidas", com a ação da tela comparada à do Centro em cada estado, para a mesma pessoa.

1. **Given** as avaliações por terminar, **When** abre a tela, **Then** lê o que se espera e em qual Etapa, e classificar não aparece como a ação do momento.
2. **Given** três listas prontas e uma à espera de avaliação, **When** abre, **Then** lê "3 de 4 listas prontas para classificar", com o nome da que espera e o motivo.
3. **Given** as listas classificadas e quem avança por definir, **When** abre, **Then** lê a ação que o Centro lhe dá, e que o resultado está com o Publicador.
4. **Given** tudo feito, **When** abre, **Then** lê que não há nada a fazer ali e qual é o próximo lugar, com o caminho.

### User Story 2 — A lista que precisa ser refeita vem primeiro (Priority: P1)

Um recurso foi deferido depois da classificação. Helena lê qual lista precisa ser refeita e por quê, e a ação leva a ela.

**Why this priority**: seguir adiante sobre uma classificação superada produz atos que terão de ser refeitos.

**Independent Test**: um recurso deferido com as outras listas em dia, em cada operação já feita.

1. **Given** uma lista desatualizada e três em dia, **When** abre a tela, **Then** a ação é refazer aquela lista, com o motivo em uma frase, e leva à tela dela, onde se declara o motivo do ato.
2. **Given** a mesma lista, **When** lê a tabela, **Then** as operações que dependem dela dizem que esperam, e não "Falta".

### User Story 3 — O Publicador vê só o que é dele (Priority: P2)

Rita publica resultados e não preside. Ela abre a tela e encontra quais listas pode divulgar, com a natureza e a autoridade no mesmo lugar do botão.

**Why this priority**: hoje ela lê botões e termos de atos que não pratica.

**Independent Test**: a tela aberta pela presidência, pelo Publicador, por quem acumula os dois e por quem só consulta.

1. **Given** listas classificadas e não divulgadas, **When** Rita abre, **Then** o formulário de publicar é a ação principal.
2. **Given** nada classificado, **When** ela abre, **Then** o formulário não aparece, e ela lê que se espera a presidência.
3. **Given** alguém que só consulta, **When** abre, **Then** lê a situação e com quem está o próximo passo, sem botão.

### Edge Cases

- **Publicar e definir quem avança ao mesmo tempo.** São caminhos paralelos. A principal é a primeira do Centro para aquela pessoa, e a outra aparece como possível também.
- **Prazo de recurso aberto antes de definir quem avança.** O Centro manda esperar. A tela diz até quando, e definir antes continua possível, a pedido, com o aviso.
- **Listas esperando coisas diferentes.** Cada motivo aparece uma vez, com as listas dele.
- **Lista sem inscrição, ou em que todos foram eliminados.** Não conta na frase da situação. A segunda ainda se classifica, e a tela diz que sairá sem ninguém (`265`).
- **Lista vazia que espera um recurso, e empate na última vaga.** A tela mostra a razão que o Centro dá (`265`).
- **Classificação por sorteio.** Não há classificar aqui: a ação leva ao Sorteio.
- **Classificação intermediária.** Não define vagas, e a coluna não aparece.
- **Edital sem limite de chamada.** A coluna de quem avança não aparece.
- **Gesto com parte das listas recusada.** O resultado do gesto continua no alto, com as recusas primeiro, e a situação já conta o que sobrou.
- **Processo encerrado ou cancelado, presidência suspensa.** A tela só consulta. Quem publica ainda divulga o que não abre prazo de recurso, porque o comando aceita (`256`).
- **A leitura do Centro falhou.** A tabela e as ações aparecem como hoje, sem a frase da situação.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-17100**: A tela MUST começar pela situação daquela classificação, em uma frase, que conta só as listas com inscrições.
- **FR-17101**: A situação, a ação e o estado de cada operação MUST sair da derivação do andamento, a mesma do Centro e de Minhas atividades. A tela MUST NOT ter regra própria de precedência. As condições de cada ato, o alcance de cada gesto e a conferência MUST continuar os mesmos.
- **FR-17102**: MUST haver no máximo uma ação principal: a primeira providência daquela classificação que cabe a quem abriu a tela. Ela MUST dizer em quantas listas age e, quando não são todas, em quais.
- **FR-17103**: A lista desatualizada MUST ser dita na situação, e a ação de refazê-la, com o motivo em uma frase, MUST levar à tela dela. A ordem entre ela e as outras é a do Centro. O gesto em lote continua sem refazer ato (`049`).
- **FR-17104**: A tela MUST dizer o que vem depois da ação e com quem está. Sem ação agora, MUST dizer o que se espera e, havendo prazo, até quando.
- **FR-17105**: Outra ação que também cabe agora MUST aparecer como secundária. O que o Centro manda esperar, e o comando aceitaria, MUST NOT aparecer como ação do momento, e MUST ficar recolhido em "Outras ações disponíveis". Cada uma MUST dizer, ao lado do botão, por que se recomenda esperar e o que acontece se for feita agora. O que o comando aceitaria MUST ser perguntado à conferência do gesto, e não deduzido.
- **FR-17106**: O formulário de publicar MUST aparecer só para quem publica e só quando há lista a divulgar.
- **FR-17107**: A tabela MUST ter uma linha por lista e uma coluna por operação que se aplica a alguma delas. Cada célula MUST dizer uma destas coisas, com o caminho de hoje: feita, com a data; falta; espera, com o que se espera; ou precisa ser refeita, com o motivo.
- **FR-17108**: Quando o limite de chamada decide quem vai a uma Etapa seguinte, o ato MUST se chamar "Definir quem avança", com o nome da Etapa quando couber. Sem Etapa seguinte, continua "Definir até onde se chama". O nome MUST ser o mesmo no Centro, em Minhas atividades, nesta tela, na conferência e nas mensagens do GPS, e MUST sair de um lugar só.
- **FR-17109**: "Definir quem ocupa cada vaga" MUST continuar com esse nome.
- **FR-17110**: Depois de um gesto, o resultado dele MUST vir no alto, com a contagem e as recusas primeiro. A situação e a ação logo abaixo MUST ser o próximo passo: o bloco "Próximo" sai desta tela.
- **FR-17111**: Quem não pratica os atos MUST ler o que se espera e de quem. A origem da permissão MUST ficar a um clique.
- **FR-17112**: Sem a derivação do andamento, a tela MUST mostrar a tabela e as ações como antes desta feature.

### Requisitos de experiência

- **UX-5600**: A ordem é: o resultado do gesto, quando há; a situação; a ação, com o que vem depois; a tabela; as outras ações disponíveis, recolhidas.
- **UX-5601**: A tela MUST dizer "lista", e não "recorte", e chamar a classificação pelo nome dela, e não de "marco". MUST NOT dizer "obsoleto", "ato vigente" nem "faixa".
- **UX-5602**: O botão que abre a conferência MUST dizer que ela vem antes: "Conferir e classificar 3 listas". Com isso, a frase "Abrir esta tela não pratica nada" sai.
- **UX-5603**: No celular, cada lista MUST virar um cartão com as operações dela, e a ação MUST vir antes dos cartões.

## Requisitos revistos

| Requisito | De | O que muda |
|---|---|---|
| UX-091 | `049` | A tabela continua, uma lista por linha e uma operação por coluna. A coluna que não se aplica a nenhuma lista sai, e a célula diz o que se espera em vez de "Falta". |
| FR-1048 | `057` | A ação principal passa a ser a primeira do Centro, e não a primeira na ordem das operações. |
| FR-1051 | `057` | O bloco "Termos desta tela" sai daqui: a palavra que ele explicava deixa de ser usada. |
| FR-1053 | `057` | A frase "Abrir esta tela não pratica nada" sai daqui; o botão passa a dizer que há conferência. |
| FR-10027 | `198` | O bloco "Próximo" sai desta tela: a situação e a ação são o próximo passo. |

Ficam como estavam as regras do gesto da `049` (alcance, conferência, idempotência, recusa parcial, trilha e autoridade), as da `133` sobre a classificação intermediária e as recusas da `265`.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não: nenhum ato novo.
2. **Gera pendência para Minhas atividades?** Não. O nome de uma providência muda quando há Etapa seguinte.
3. **Altera um fluxo existente?** Não: os atos, as condições e a ordem possível são os mesmos. Muda o que a tela aponta como próximo.
4. **Muda tutorial ou ajuda contextual?** Sim: o nome "Definir quem avança" entra no Guia, no treinamento e no "Entenda o ato".
5. **Pede procedimento novo?** Não.
6. **Acrescenta ou muda o que uma tela mostra?** Sim. Entram a situação, a ação da vez, o que vem depois e a razão de cada espera. Saem os "Falta" que ninguém pode resolver ainda, a definição de recorte e a frase sobre abrir a tela. Ficam sob demanda as outras ações disponíveis e a origem da permissão.

## Success Criteria *(mandatory)*

- **SC-10100**: Em cada estado do percurso, a ação principal é a primeira providência do Centro para aquela classificação e aquela pessoa.
- **SC-10101**: Em todo estado com ação, o botão está na primeira tela, a 1280 por 900 e a 390 por 844.
- **SC-10102**: Nenhuma célula diz "Falta" onde o Centro manda esperar.
- **SC-10103**: Nenhum ato que o comando aceite, nem destino ou campo que a tela oferecia a cada papel, se perde. Sai só o botão que levava sempre a uma recusa, o dos atos que leem uma classificação que ainda não existe.
- **SC-10104**: A tela não tem mais palavras do que hoje em nenhum estado com ação.
- **SC-10105**: O número de consultas não cresce com a quantidade de Perfis do Edital, e o custo antes e depois é medido e declarado.
- **SC-10106**: Três pessoas do Cefor que nunca usaram a tela dizem, sem ajuda, a situação, o que fariam e o que vem depois. Depende de sessão com a equipe, e não segura o merge.

## Assumptions

- A `265` está na `main`: a espera da lista vazia e o empate vêm da derivação que ela corrigiu.
- O protótipo do estudo de 31/12/2026 dá a direção visual e os textos; o que ele mostra das outras três entregas fica fora.
- Definir quem avança com o prazo de recurso aberto continua permitido, como hoje. Mudar isso é regra de negócio, e não desta feature.

## Fora do escopo

O conteúdo da conferência; a tela de uma lista; a de quem avança; a das vagas; a separação entre definir a ocupação e passar vaga à ampla; qualquer regra, permissão, tabela ou motor de fluxo.
