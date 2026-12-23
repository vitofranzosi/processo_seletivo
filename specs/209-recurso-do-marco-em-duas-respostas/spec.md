# Feature Specification: O recurso do marco em duas respostas

**Feature Branch**: `claude/recurso-do-marco-duas-opcoes-d7b6f2`, sobre a `main` em `37e1f8c0`

**Created**: 2026-12-22

**Status**: Especificada, planejada e implementada em 22/12/2026. As decisões estão em
[research.md](research.md), a implementação em [tasks.md](tasks.md), e o que foi verificado, em
[verificacao.md](verificacao.md).

**Input**: o [achado de 22/12/2026](../../doc/achado-recurso-oferecido-no-silencio-do-marco.md) — um
Edital por sorteio, composto com a terceira opção de recurso do marco, ofereceu a interposição na área
do candidato, sem prazo, enquanto o documento publicado não dizia uma palavra sobre recurso. O usuário
decidiu, no mesmo dia: a escolha passa a ter **duas** respostas, obrigatórias e sem padrão; a publicação
recusa o marco que cala; a forma de seleção não decide a resposta; e **o sistema não está em produção**,
de modo que não há acervo publicado a preservar.

> **Faixa de identificadores.** Esta spec abre em **FR-11300**, **SC-5100** e **UX-3000**. O teto medido
> em 22/12/2026, na `main` e nas worktrees desta máquina, era o requisito onze mil duzentos e oitenta e
> três, o critério cinco mil e dez e a diretriz dois mil novecentos e cinco. A faixa abre na centena
> seguinte.

## Por que esta feature existe

Cada marco classificatório do Edital diz se cabe recurso contra o resultado dele. A tela oferecia três
respostas, e a terceira — "Não declarar nada sobre recurso" — vinha marcada, dentro de um bloco fechado.
Quem lia "não declarar nada" entendia "não haverá recurso". O sistema entendia o contrário: cabe, sem
prazo — contra o resultado preliminar, contra o definitivo e depois do encerramento do Edital. O
documento publicado ficava calado, e o portal oferecia o botão.

Não era defeito de código. Era o que a `018` especificava: sem prazo publicado, o sistema não inventava
prazo, e a tempestividade voltava ao juízo de quem admite o recurso. A regra existia para dar
significado a Editais publicados antes de o campo existir — e esses Editais não existem: o sistema só
roda em homologação.

**Esta entrega tira o silêncio de onde ele nasce e de onde ele é lido.** Quem elabora responde sim ou
não, com a consequência escrita na resposta. O Edital não publica sem a resposta. E, se um conteúdo sem
resposta chegar à leitura por qualquer caminho, ele vale como "não cabe pelo sistema" — nunca mais como
"cabe para sempre".

### O que esta spec cobre, e o que fica fora

**Cobre** o recurso contra o resultado do **marco classificatório**: a pergunta no cartão do marco, a
recusa da publicação e da Retificação, a leitura do conteúdo sem resposta, a declaração que o resultado
definitivo exigia, o modelo de referência que caiu no silêncio e os dados de demonstração.

**Fica fora**, por decisão do pedido:

- o recurso da publicação própria da Etapa (`185`), que nasce do Evento do Cronograma;
- o recurso da publicação das inscrições (`148`);
- os Editais já publicados em silêncio no ambiente de homologação: nada é migrado nem reescrito
  (Princípio II). Eles passam a ser lidos pela regra nova (D-003).

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Quem elabora responde se cabe recurso, e lê a consequência na resposta (Priority: P1)

Quem compõe o Edital chega ao cartão do marco, no passo Classificação. A pergunta "Cabe recurso contra
o resultado deste marco?" está à vista, marcada como obrigatória, com duas respostas e nenhuma
escolhida. Cada resposta diz o que acontece: numa, o candidato recorre pelo sistema dentro do prazo, e
o Edital publica o prazo; na outra, o sistema não recebe recurso contra aquele resultado, e o Edital
publica que não cabe. Quem escolhe a primeira informa o prazo em dias corridos.

**Why this priority**: é onde o engano nascia. Enquanto a tela tiver uma resposta que parece neutra e
não é, todo Edital novo pode repetir o achado.

**Independent Test**: abrir o passo Classificação de um rascunho com um marco novo; conferir que
nenhuma resposta vem marcada, que a pergunta está fora de bloco recolhido e que os dois rótulos dizem a
consequência; escolher cada resposta, gravar, reabrir e conferir que a resposta gravada volta marcada.

**Acceptance Scenarios**:

1. **Given** um marco recém-criado, **When** o cartão é exibido, **Then** a pergunta do recurso
   aparece à vista, com duas respostas e nenhuma marcada.
2. **Given** a resposta "cabe recurso" com prazo de 2 dias, **When** a etapa é gravada e reaberta,
   **Then** a resposta e o prazo voltam como foram gravados, e a visão do conjunto diz "cabe, em 2
   dias".
3. **Given** a resposta "não cabe recurso", **When** a etapa é gravada, **Then** nenhum prazo é
   gravado, mesmo que o campo do prazo tenha sido preenchido antes da troca.
4. **Given** um marco sem resposta, **When** a etapa é gravada, **Then** o rascunho é aceito, e a etapa
   lista a pendência daquele marco, com o caminho até a pergunta.
5. **Given** um envio com o valor da antiga terceira opção, **When** a etapa é gravada, **Then** o
   marco fica sem resposta — o valor não é reconhecido.

---

### User Story 2 - O Edital não publica com marco que cala (Priority: P1)

Quem submete ou publica um Edital em que algum marco não diz se cabe recurso recebe a recusa. Ela nomeia
o marco e o Perfil, diz o que falta e leva à pergunta do cartão. Vale pela tela e pela API, e vale para a
Retificação: nenhum ato publica conteúdo em que um marco cala.

**Why this priority**: a tela pode ser contornada — pela API, por importação, por um rascunho antigo. A
garantia é do domínio (Princípio IV).

**Independent Test**: publicar pelo caminho real um Edital cujo marco não traz a declaração e conferir o
impeditivo, com o código, o nome do marco e o caminho do campo; declarar e publicar de novo; retificar
um Edital publicado em silêncio sem declarar, e conferir a mesma recusa.

**Acceptance Scenarios**:

1. **Given** um Edital com um marco sem resposta, **When** a publicação é conferida, **Then** há um
   impeditivo que nomeia o marco e o Perfil e aponta a pergunta do cartão.
2. **Given** o mesmo Edital com a resposta declarada, **When** a publicação é conferida, **Then** o
   impeditivo some, e a conferência dos prazos de recurso contra o Cronograma (da `067`) continua.
3. **Given** dois marcos sem resposta em Perfis diferentes, **When** a publicação é conferida, **Then**
   há um impeditivo por marco.
4. **Given** um Edital publicado em que um marco cala, **When** uma Retificação que não o declara é
   confirmada, **Then** ela é recusada pela mesma razão.
5. **Given** a Revisão do rascunho, **When** um marco está sem resposta, **Then** a linha do recurso
   diz que falta responder, e não "nada declarado".

---

### User Story 3 - Nenhum caminho leva a recurso sem prazo (Priority: P1)

O candidato só encontra a ação de recorrer contra o resultado de um marco quando o Edital declarou que
cabe e o prazo está aberto. Conteúdo publicado sem resposta — o de homologação, ou o malformado — é lido
como "não cabe pelo sistema": a ação não aparece, e a interposição direta é recusada com a mesma
mensagem do marco que nega.

**Why this priority**: é o efeito que o achado mediu — a interposição aceita 400 dias depois, contra o
definitivo, depois do encerramento.

**Independent Test**: publicar o resultado de um marco cujo conteúdo citado não traz a declaração
(gravado diretamente, como o acervo de homologação); conferir que a área do candidato não oferece a ação,
que o envio direto é recusado e que nenhuma peça é gravada sem prazo.

**Acceptance Scenarios**:

1. **Given** um resultado divulgado de marco sem declaração, **When** o candidato abre a área dele,
   **Then** não há ação de recorrer contra aquele resultado.
2. **Given** o mesmo resultado, **When** a interposição é enviada diretamente, **Then** ela é recusada
   por recurso não previsto, e nenhuma peça é gravada.
3. **Given** um marco que admite recurso em 2 dias, **When** o candidato recorre dentro do prazo,
   **Then** a peça grava a abertura e o encerramento do prazo, como antes.
4. **Given** uma peça interposta antes desta entrega, sem prazo gravado, **When** a comissão abre a
   fila, **Then** ela continua lá, lida como foi gravada.
5. **Given** um Edital com resultado divulgado de marco sem declaração, **When** o encerramento é
   conferido, **Then** não há a advertência de que recursos continuam podendo chegar.

---

### User Story 4 - O resultado definitivo não pede uma declaração sobre um prazo que não existe (Priority: P2)

Quem publica o resultado definitivo de um marco que não admite recurso não encontra o campo "Declaração
de encerramento do prazo recursal". Onde o marco admite, o sistema já confere o prazo sozinho. A
declaração deixa de existir.

**Why this priority**: é o item menor do achado, e sai de graça da regra nova: sem recurso sem prazo, não
sobra caso em que alguém precise afirmar à mão que o prazo acabou.

**Independent Test**: publicar o definitivo de um marco que nega o recurso, sem declaração, e conferir
que publica; enviar a declaração assim mesmo, e conferir a recusa; conferir que o marco que admite
continua esperando o prazo fechar.

**Acceptance Scenarios**:

1. **Given** um marco que não admite recurso, **When** o definitivo é publicado sem declaração,
   **Then** a publicação acontece, e a tela não oferece o campo.
2. **Given** qualquer marco, **When** a declaração é enviada pela API, **Then** ela é recusada.
3. **Given** um marco que admite recurso com o prazo aberto, **When** o definitivo é tentado, **Then**
   ele continua impedido até o prazo fechar.

---

### User Story 5 - A Retificação declara a resposta que faltava (Priority: P2)

Quem retifica um Edital publicado em silêncio encontra, no marco, a declaração do recurso para
preencher — com as duas respostas. Antes, a Retificação só concedia prazo; "não admite" era recusado.

**Why this priority**: sem isso, o Edital de homologação publicado em silêncio não teria como passar a
dizer "não cabe", e a User Story 2 o deixaria sem Retificação possível a não ser concedendo.

**Independent Test**: num Edital publicado sem declaração, retificar declarando "não cabe" e conferir
que o ato publica e que o documento da Retificação diz a regra; repetir com "cabe, em 3 dias".

**Acceptance Scenarios**:

1. **Given** um marco publicado sem declaração, **When** a Retificação declara "não cabe", **Then** o
   ato é aceito, e o documento consolidado passa a dizer que não cabe recurso.
2. **Given** o mesmo marco, **When** a Retificação declara "cabe, em 3 dias", **Then** o ato é aceito, e
   o prazo conta da divulgação do resultado, como a `048` já definia.
3. **Given** um marco publicado com resposta, **When** uma Retificação tenta apagá-la, **Then** o ato é
   recusado.

---

### User Story 6 - O modelo do bolsista e a demonstração deixam de calar (Priority: P3)

O modelo de referência "Seleção de bolsista de pesquisa ou extensão por carta e entrevista" ganha a
versão 2, em que o marco diz que não cabe recurso — o que o registro da revisão de domínio já afirmava
em prosa ("sem fase de recurso"). Os Editais semeados para demonstração, treinamento e validação passam
a declarar a resposta em todo marco.

**Why this priority**: sem isso, o primeiro Edital derivado do modelo não publica, e o `seed_demo` quebra
na primeira execução.

**Independent Test**: aplicar a versão 2 do modelo a um Edital novo e conferir que a publicação não
acusa o marco; rodar o `seed_demo` e os cenários de treinamento num banco novo e conferir que todos os
Editais publicam.

**Acceptance Scenarios**:

1. **Given** a biblioteca de modelos, **When** o modelo do bolsista é aplicado, **Then** o marco do
   derivado declara que não cabe recurso, e a versão 1 continua no catálogo, intocada.
2. **Given** um banco novo, **When** o `seed_demo` roda, **Then** todo Edital semeado publica, e nenhum
   marco semeado cala.

---

### Edge Cases

- **Resposta "cabe" sem prazo.** Continua recusada já na gravação do rascunho, como hoje: prazo pela
  metade prometeria ao candidato um prazo que ninguém sabe contar.
- **Marco que admite e ainda não divulgou resultado; outro marco da mesma Etapa nega.** Contra o
  Resultado da Etapa não há prazo correndo: a interposição é recusada, com a frase de que não há prazo
  aberto — e passa a ser aceita quando o marco que admite divulgar.
- **Retificação que troca "cabe" por "não cabe" depois de um resultado divulgado.** Nada muda nesta
  entrega: o ato já divulgado segue a versão que citou, e o prazo dele continua (decisão de 28/09,
  `RC-121`).
- **Marco removido por Retificação depois de divulgar o resultado, com prazo de recurso correndo.** O
  prazo que a divulgação citou continua valendo: o Resultado da Etapa segue visível ao titular, e a
  interposição contra ele é aceita até o prazo fechar — o conteúdo vigente não tem mais o marco, e
  quem diz o prazo é a versão que o ato divulgado citou.
- **Retificação que troca "não cabe" por "cabe".** Continua concedendo: o prazo conta da publicação
  que divulgou o ato.
- **Rascunho antigo com a terceira opção gravada.** O rascunho guarda a ausência; a tela o reabre sem
  resposta marcada, e a publicação o recusa.
- **Edital de homologação publicado em silêncio, com recurso já interposto e pendente.** A peça
  continua na fila, e o definitivo continua impedido enquanto ela estiver pendente. Só interposições
  novas deixam de ser aceitas.
- **Importação de arquivo-modelo sem a declaração.** O rascunho nasce sem resposta, e a publicação o
  recusa — a importação não inventa resposta.
- **"Aplicar aos demais Perfis".** Copia a resposta como copia hoje; marco de origem sem resposta copia
  a ausência, e cada destino fica com a pendência.
- **Envio forjado com um valor desconhecido na pergunta.** Lido como ausência de resposta.

---

## Requirements *(mandatory)*

### A pergunta no cartão do marco

- **FR-11300**: O cartão do marco MUST perguntar se cabe recurso contra o resultado daquele marco, com
  exatamente duas respostas: **cabe**, no prazo declarado; e **não cabe** pelo sistema (D-001).
- **FR-11301**: Num marco sem resposta gravada, nenhuma das duas MUST vir marcada. Num marco com
  resposta gravada, a gravada MUST voltar marcada, com o prazo.
- **FR-11302**: A pergunta MUST ficar à vista no cartão, fora de bloco recolhido, e MUST ser marcada como
  obrigatória.
- **FR-11303**: Cada resposta MUST dizer, no próprio rótulo, a consequência: o que o candidato pode
  fazer no sistema e o que o Edital publica.
- **FR-11304**: O prazo MUST ser pedido só sob a resposta "cabe", em dias corridos, e a tela MUST dizer
  de quando ele conta. A unidade MUST continuar sendo conteúdo publicado, e MUST NOT ser pergunta
  (D-009).
- **FR-11305**: O rascunho MUST poder ser gravado sem a resposta. A etapa Classificação MUST listar a
  pendência de cada marco sem resposta, com o caminho até a pergunta.
- **FR-11306**: A visão do conjunto da etapa MUST dizer, por marco, a resposta com o prazo, ou que falta
  responder.
- **FR-11307**: A ajuda "Como preencher" da etapa MUST explicar as duas respostas e a contagem do
  prazo, e MUST NOT descrever a ausência de resposta como escolha.
- **FR-11308**: A resposta "não cabe" MUST NOT gravar prazo, e um valor desconhecido na pergunta MUST
  ser lido como ausência de resposta.
- **FR-11309**: A Revisão MUST dizer a resposta de cada marco, e MUST dizer que falta responder quando o
  marco cala.

### A publicação e a Retificação

- **FR-11310**: A conferência de publicação do Edital MUST acusar, como impeditivo, cada marco sem
  resposta sobre o recurso. O impeditivo MUST nomear o marco e o Perfil, MUST ter código próprio e MUST
  apontar a pergunta do cartão (D-002).
- **FR-11311**: A recusa MUST valer por qualquer canal — tela, API e importação —, na submissão e na
  publicação.
- **FR-11312**: A Retificação cujo conteúdo resultante tenha marco sem resposta MUST ser recusada pelo
  mesmo impeditivo (D-002).
- **FR-11313**: A Retificação MUST poder declarar qualquer das duas respostas em marco publicado sem
  resposta. A recusa da resposta "não cabe" nesse nascimento MUST deixar de existir (D-006).
- **FR-11314**: Na Retificação, o rótulo do vazio da declaração MUST dizer que o marco sem resposta
  impede o ato, e MUST NOT descrever o vazio como silêncio admitido.
- **FR-11315**: A conferência dos prazos de recurso contra o Cronograma, da `067`, MUST continuar como
  é: aviso, sempre que algum marco declara.

### A leitura

- **FR-11320**: O marco cuja declaração aplicável está ausente ou não é objeto MUST ser lido como
  **não cabe recurso pelo sistema**: a ação MUST NOT ser oferecida, e a interposição MUST ser recusada
  pelo código de recurso não previsto (D-003).
- **FR-11321**: A interposição contra o resultado de um marco MUST ser aceita somente com prazo aberto
  que o sistema saiba contar. Nenhum caminho MUST gravar peça nova sem abertura e encerramento do prazo
  (D-004).
- **FR-11322**: Quando nenhum prazo corre para o objeto atacado e ele não é negado por todos os marcos
  que o alcançam, a recusa MUST dizer que não há prazo de recurso aberto, e MUST NOT dizer que o Edital
  o nega.
- **FR-11323**: A leitura do parecer no canal do candidato (da `036`) MUST tratar a ausência de
  declaração como recurso não admitido.
- **FR-11324**: O encerramento do Edital MUST NOT advertir que recursos continuam podendo ser
  interpostos por falta de prazo declarado: a situação deixa de existir.
- **FR-11325**: As peças já interpostas sem prazo gravado MUST continuar lidas como foram gravadas, na
  fila, na admissibilidade e no canal do candidato. Nada MUST ser reescrito (D-010).
- **FR-11326**: A versão do conteúdo canônico MUST NOT ser elevada por esta entrega: a forma do
  conteúdo não muda (D-003).

### O resultado definitivo

- **FR-11330**: Publicar o resultado definitivo MUST NOT exigir declaração de encerramento do prazo
  recursal, e as telas MUST NOT oferecer o campo (D-005).
- **FR-11331**: A declaração enviada por qualquer canal MUST ser recusada, com a razão.
- **FR-11332**: O impedimento do definitivo por prazo aberto e por recurso pendente MUST continuar como
  é.

### O modelo de referência e a demonstração

- **FR-11340**: O modelo `bolsista-por-carta-e-entrevista` MUST ganhar a versão 2, em que o marco
  declara que não cabe recurso. A versão 1 MUST continuar no catálogo, byte a byte, e a versão atual
  MUST passar a ser a 2 (D-007).
- **FR-11341**: A versão 2 MUST ter registro de revisão de domínio próprio, com a cláusula de origem, a
  resposta e a prévia do documento do derivado.
- **FR-11342**: O `seed_demo`, os cenários de treinamento e o banco da validação do CPF coincidente MUST
  declarar a resposta em todo marco que publicam (D-008).
- **FR-11343**: Nenhum modelo de referência atual MUST trazer marco sem resposta: a suíte MUST conferir
  o catálogo.

### Diretrizes de experiência

- **UX-3000**: Os rótulos das respostas MUST usar linguagem simples, e MUST NOT usar "janela recursal",
  "por esta via", "tempestividade" nem "admissibilidade".
- **UX-3001**: A explicação que não cabe no rótulo MUST ir para a ajuda da etapa, e MUST NOT entrar no
  cartão como texto de ajuda visível.
- **UX-3002**: O prazo MUST aparecer junto da resposta que o pede, e MUST NOT ficar habilitado sob a
  resposta "não cabe".
- **UX-3003**: O impeditivo MUST dizer o que falta, por quê e onde resolver, na língua da tela — sem
  nome de campo técnico.

### Key Entities

- **Declaração de recurso do marco** (`appealWindow`): conteúdo normativo do marco classificatório.
  Passa a ter duas respostas válidas para publicação — admite, com duração em dias corridos; não
  admite. A ausência continua existindo só no rascunho, como "ainda não respondido".
- **Peça de recurso** (`Recurso`): continua gravando a abertura e o encerramento do prazo. As colunas
  continuam admitindo vazio, pelas peças anteriores; nenhuma peça nova nasce assim.
- **Modelo de referência**: o do bolsista ganha a versão 2.

---

## Success Criteria *(mandatory)*

- **SC-5100**: Nenhum Edital e nenhuma Retificação publicados depois desta entrega têm marco sem
  resposta sobre o recurso — conferido pela suíte, nos dois atos e pela API.
- **SC-5101**: Em nenhum dos caminhos da matriz do achado — área do candidato, formulário, envio
  direto, 400 dias depois, contra o definitivo — o sistema grava peça sem prazo.
- **SC-5102**: Um Edital por sorteio reproduzido com cada uma das duas respostas mostra documento,
  página pública, área do candidato, fila da comissão e resultado definitivo coerentes entre si: o que
  o documento diz é o que o sistema faz.
- **SC-5103**: Os rótulos das duas respostas dizem, cada um, o que o candidato pode fazer e o que o
  Edital publica — conferido por teste sobre o texto exibido.
- **SC-5104**: **(validação humana, pendente)** Uma pessoa da equipe que elabora Editais, sem
  explicação prévia, diz corretamente o que acontece com o candidato em cada resposta, lendo só o
  cartão.
- **SC-5105**: A suíte contra PostgreSQL fecha sem falha, com os testes que fixavam o silêncio
  reescritos para a regra nova.

---

## O que esta spec supera

| Onde | O que dizia | O que passa a valer |
|---|---|---|
| `018`, decisão dos três estados da janela e FR-020 | o marco *pode* declarar; três estados | o marco **declara**; duas respostas publicáveis (FR-11300, FR-11310) |
| `018`, FR-028 | sem janela declarada, a interposição permanece possível | sem declaração, não cabe pelo sistema (FR-11320, FR-11321) |
| `018`, FR-029 | a ausência, em conteúdo anterior, significa janela não declarada | a ausência é lida como "não cabe" (FR-11320); a versão canônica não se eleva (FR-11326) |
| `018`, FR-034 | sem janela, a tempestividade é juízo humano motivado | vale só para as peças já gravadas sem prazo (FR-11325) |
| `018`, FR-085 e FR-086 | o definitivo exige declaração expressa onde não há janela computável | a declaração deixa de existir (FR-11330, FR-11331) |
| `018`, FR-113 | a negativa não se confunde com a ausência | a ausência é lida como a negativa; a distinção de código entre "não previsto" e "prazo encerrado" continua |
| `036`, FR-522 | prazo "aberto" inclui a falta de janela declarada | a falta de declaração é "não admitido" (FR-11323) |
| `049`, FR-827 | na definitiva, o gesto do marco pede uma vez a declaração de encerramento | o gesto não a pede (FR-11330) |
| `048`, FR-787 e a decisão de que a janela que nasce concede | a janela que nasce por Retificação precisa admitir | nasce com qualquer das duas respostas (FR-11313) |
| `048`, FR-799, no campo da janela | o rótulo do vazio descreve o silêncio | o rótulo diz que o vazio impede o ato (FR-11314) |
| `113`, FR-3534, na situação do prazo não declarado | advertência no encerramento | a situação deixa de existir (FR-11324) |

Os requisitos da `018` sobre a contagem, a âncora, a negativa declarada e a janela mais generosa (FR-021
a FR-027, FR-030 a FR-033) continuam como são.

---

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim, pequena e no mesmo momento: quem elabora o Edital passa a
   ter de responder, em cada marco, se cabe recurso. Antes podia não responder — e era o que a tela fazia
   por padrão. Quem publica o resultado definitivo deixa de escrever a declaração de encerramento do prazo.
2. **Gera pendência para Minhas atividades?** Não. A falta da resposta é pendência da composição, na
   etapa Classificação e na Revisão, como as outras do rascunho; nenhuma natureza nova entra na derivação,
   e a matriz de cobertura não muda.
3. **Altera um fluxo existente?** Sim. No passo Classificação, o bloco recolhido "Recurso contra o
   resultado", com três opções, vira a pergunta à vista "Cabe recurso contra o resultado deste marco?",
   com duas respostas e nenhuma marcada. A publicação de um resultado definitivo perde o campo
   "Declaração de encerramento do prazo recursal". A Retificação de um Edital publicado sem a resposta
   passa a exigir que ela seja dada, e oferece as duas.
4. **Muda tutorial ou ajuda contextual?** Sim. O "Como preencher estes campos" da Classificação troca a
   explicação de "não declarar e negar" pela das duas respostas. O Guia do GPS não cita a tela. A Visão
   do Sistema descreve as três opções, a declaração de encerramento e a advertência do prazo não
   declarado, e precisa acompanhar o merge; uma nota nas Novidades anuncia a mudança, depois dele.
5. **Pede procedimento novo?** Sim, um, em homologação: os Editais publicados antes desta entrega com
   marco sem resposta deixam de receber recurso novo, e a próxima Retificação de cada um tem de declarar a
   resposta. O `seed_demo` e os cenários de treinamento precisam ser semeados de novo para mostrar o
   estado atual. Fica registrado no `AGENTS.md` e em [verificacao.md](verificacao.md).

## Assumptions

- **Não há produção.** O único conteúdo publicado está em homologação e em bancos de demonstração; a
  leitura dele pela regra nova foi decidida pelo usuário em 22/12/2026 (D-003).
- **O acervo de homologação não é migrado.** Os Editais publicados em silêncio deixam de oferecer
  recurso novo; a próxima Retificação de cada um tem de declarar a resposta.
- **A resposta do modelo do bolsista é "não cabe"**, pela extração do Edital 47/2025 ("o edital não
  prevê fase de recursos") e pelo registro da revisão aprovado em 21/12/2026 ("sem fase de recurso"). A
  aprovação da versão 2 é do usuário, no merge do PR (D-007).
- **A tela do recurso do candidato e a fila da comissão não mudam de forma.** Só deixam de receber o
  caso sem prazo.
