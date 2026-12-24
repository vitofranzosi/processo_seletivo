# Feature Specification: A conferência da convocação com uma decisão

**Feature Branch**: `claude/215-conferencia-da-convocacao`, sobre o PR 712

**Created**: 2026-12-23

**Status**: Especificada em 23/12/2026, com quatro decisões do usuário no mesmo dia, e aprovada por ele para
seguir o fluxo. Planejada e com tarefas no mesmo dia. Implementada sobre o PR 712 e a `211`, integrados nesta
branch; o merge espera o dos dois.

**Input**: pedido do usuário de 23/12/2026, *"Especificar a tela nova da conferência"*, sobre a [auditoria da
operação de convocar](../../doc/auditoria-operacao-da-convocacao-2026-12-23.md), da qual esta é a entrega 1. Os
wireframes estão em
[prototipos/](../../doc/auditoria-operacao-da-convocacao-2026-12-23/prototipos/2-primeira-vez-no-gps.html).

> **Faixa de identificadores.** Esta spec abre em **FR-11900**, **SC-5700** e **UX-3500**. A `210`, a `211`, a
> `212`, a `213` e a `214` estão em PR aberto, e o teto entre elas, em 23/12/2026, era o requisito onze mil
> oitocentos e noventa e cinco, o critério cinco mil seiscentos e nove e a diretriz três mil quatrocentos e oito.
> Os requisitos delas são citados aqui pelo assunto, e não pelo número: os números ainda não estão na `main`.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela feature. Uma
> decisão de outra feature, pelo assunto e pela feature.

## Por que esta feature existe

Quem convoca precisa saber cinco coisas antes de um ato que não se desfaz: quem, por quê, até quando, onde sai e
o que acontece ao confirmar. A tela de hoje tem as cinco respostas, e não as deixa achar:

- **Dois botões convocam.** Um é vermelho e publica no GPS; o outro é verde e não publica. Os dois são
  irreversíveis, e a cor recomenda o errado. A escolha de onde publicar só existe no botão.
- **O nome de quem será convocado** está em corpo comum, dentro de uma caixa vermelha de erro.
- **A tela explica os dois caminhos ao mesmo tempo**, e uma das frases é falsa: diz que o prazo corre *"do
  registro da publicação"* também para quem publica no GPS.
- **O item do Edital é pedido em todo ato.** Num Edital de sete cursos com três listas, são até vinte e uma
  vezes só na primeira chamada.
- **Um prazo de quarenta minutos** passa sem aviso.

**Esta entrega troca a explicação por respostas.** Uma página, uma decisão quando houver o que decidir, e um
botão.

### O que o usuário decidiu (23/12/2026)

1. **A resposta de onde publicar vale para as convocações seguintes do mesmo Edital**, à vista, com quem a deu e
   com como alterá-la. Uma Retificação faz a pergunta voltar.
2. **A única autoridade vigente já vem dita.** Com mais de uma, a escolha continua obrigatória.
3. **Prazo menor que dois dias gera aviso**, e não impede.
4. **O texto que o candidato lê é reescrito**, para os atos novos. O já gravado não muda.

### O que fica fora

- **O Edital dizer onde a convocação é publicada.** É a entrega 2 da auditoria: muda o conteúdo publicado e tem
  spec própria. Quando ela existir, a resposta vem do Edital, no mesmo lugar da tela (FR-11914).
- **O e-mail de aviso e a orientação ao convocar**: conteúdo, envio e campos são da `214`. Aqui, só o lugar
  deles.
- **Lembrete e comprovante**: são da `213`.
- **O veículo da agenda da Etapa** (`167`). Continua perguntado no ato dela.
- **Conferir se o item informado existe no Edital.** Continua sendo declaração de quem convoca, com autor.
- **O texto do não atendimento e dos outros desfechos.**
- **Escolher as pessoas, a fila e o formulário que abre a conferência**, salvo as frases da FR-11942 e o texto da
  FR-11950, que ele mostra.

---

## Clarifications

### Session 2026-12-23

- Q: Enquanto o Edital não diz onde a convocação é publicada, a resposta da primeira vale para as seguintes? →
  A: **Sim, à vista.** Já vem, com quem a deu, quando, e como alterar. Pergunta de novo depois de uma
  Retificação.
- Q: A única autoridade vigente já vem definida? → A: **Sim, dita na tela.** Com mais de uma, escolher continua
  obrigatório.
- Q: A partir de quanto o prazo é curto? → A: **Menos de dois dias**, a régua do lembrete da `213`. Só avisa.
- Q: O texto que o candidato lê é reescrito? → A: **Sim**, com o mesmo conteúdo em palavras correntes, só nos
  atos novos.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Uma pessoa, uma página, um botão (Priority: P1)

A presidência vai chamar Davi, o próximo da fila, para uma vaga disponível. A conferência abre com quatro
respostas lado a lado: Davi Souza Martins; o curso e a lista; por que ele; até quando. Abaixo, onde a convocação
sai e o que Davi recebe. No fim, três consequências em ordem e um botão: *"Convocar Davi Souza Martins e
publicar"*.

**Why this priority**: é o ato mais praticado e o que não se desfaz. Sozinha, já troca a tela.

**Independent Test**: abrir a conferência de uma pessoa, responder às cinco perguntas só pela página e
confirmar.

**Acceptance Scenarios**:

1. **Given** uma suplente na vez, num Perfil por publicação, **When** a conferência abre, **Then** o alto da
   página diz quem, vaga e lista, por quê e o prazo, cada um com a origem: calculado, do Edital ou informado por
   quem convoca.
2. **Given** a mesma conferência, **When** a pessoa procura o que fazer, **Then** há um só botão que convoca, e
   ele nomeia Davi e diz se publica.
3. **Given** o GPS como lugar, **When** ela lê a página, **Then** nenhuma frase fala de registrar publicação
   depois, e o prazo é dito como contado da publicação.
4. **Given** um Perfil por mensagem individual, **When** a conferência abre, **Then** a página é a mesma, sem
   pergunta de onde publicar, e diz que a mensagem é a convocação e que a relação publicada é informativa.
5. **Given** uma exceção à ordem, uma convocação para regularizar ou uma desistência anterior no curso, **When**
   a conferência abre, **Then** a informação própria do caso está à vista, sem precisar abrir nada.

---

### User Story 2 - Escolher onde publicar uma vez, e não em todo ato (Priority: P1)

É a primeira convocação do Edital. A conferência pergunta onde o Edital manda publicar. A presidência marca *"Na
página desta seleção, no GPS"* e informa o item 7.2. Na semana seguinte, ao chamar outra pessoa de outro curso,
a tela já diz: na página desta seleção, no GPS; item 7.2, informado por ela em 18/12. Não há o que preencher.

**Why this priority**: tira a repetição sem perder a declaração, que existe porque há Edital que manda publicar
em outro site.

**Independent Test**: convocar duas vezes no mesmo Edital, em listas diferentes, e conferir que a segunda não
pergunta; retificar o Edital e conferir que a terceira pergunta.

**Acceptance Scenarios**:

1. **Given** nenhuma convocação por publicação no Edital, **When** a conferência abre, **Then** as duas opções
   aparecem sem nenhuma marcada, e só depois de escolher aparecem os campos daquela opção.
2. **Given** *"no GPS"* marcado e o item vazio, **When** ela confirma, **Then** a recusa aparece no campo, nada
   é gravado e o resto do que ela preencheu continua.
3. **Given** *"em outro lugar"* marcado, **When** ela lê a página, **Then** o item e a autoridade não são
   pedidos, e a tela diz que, até o registro, o prazo não conta e a pessoa não vê a convocação.
4. **Given** uma convocação anterior publicada no GPS sob a versão vigente do Edital, **When** outra conferência
   abre, em qualquer vaga ou lista dele, **Then** o lugar e o item já vêm ditos, com quem os informou e quando.
5. **Given** a resposta reaproveitada, **When** ela escolhe alterar, **Then** as opções aparecem com a resposta
   anterior marcada, sem perder o prazo, a pessoa nem a frase digitada.
6. **Given** uma Retificação publicada depois da resposta, **When** a conferência abre, **Then** a pergunta
   volta sem opção marcada, e a tela diz que o Edital mudou.

---

### User Story 3 - Os titulares, na mesma página (Priority: P1)

São três titulares. A conferência diz *"3 titulares"*, lista os três nomes e diz quem fica de fora e por quê. O
botão é *"Convocar 3 pessoas e publicar"*.

**Why this priority**: é o gesto que alcança mais gente de uma vez, e usa a mesma página.

**Independent Test**: conferir três titulares com uma suplente e uma pessoa a regularizar, e localizar cada
grupo.

**Acceptance Scenarios**:

1. **Given** três titulares e uma suplente, **When** a conferência abre, **Then** os três nomes e protocolos
   estão à vista, na ordem da fila, e a suplente aparece como quem fica de fora, com a razão e o gesto que a
   alcança.
2. **Given** quarenta titulares, **When** a conferência abre, **Then** todos os nomes estão na página, e o
   resumo e o botão dizem 40.
3. **Given** ninguém de fora, **When** a conferência abre, **Then** a página diz isso em uma frase.

---

### User Story 4 - O prazo curto demais é percebido antes (Priority: P2)

A presidência digitou o dia de hoje no lugar do dia seguinte. A conferência avisa: *"Prazo de 40 minutos"*, com
o caminho para alterar. Ela corrige. Noutro certame, o Edital manda dar um dia, e ela confirma assim mesmo.

**Why this priority**: um erro de digitação aqui pode custar a vaga de alguém.

**Independent Test**: conferir com prazos de 40 minutos, 47 horas, exatamente 48 horas e 7 dias.

**Acceptance Scenarios**:

1. **Given** um vencimento a menos de 48 horas, **When** a conferência abre, **Then** há um aviso no alto com
   quanto tempo falta, e o botão continua disponível.
2. **Given** um vencimento a 48 horas ou mais, **When** a conferência abre, **Then** não há aviso, e o prazo diz
   em quantos dias vence.
3. **Given** a conferência aberta por meia hora, **When** ela confirma, **Then** a passagem do tempo no aviso
   não faz a conferência voltar.
4. **Given** nenhum vencimento informado, **When** a conferência abre, **Then** a página diz que vale o prazo do
   Edital, sem aviso de prazo curto.

---

### User Story 5 - Depois de confirmar, o que aconteceu (Priority: P2)

Confirmada a convocação, a tela diz que Davi foi convocado e a convocação está publicada, quando, até quando ele
tem, e o que houve com o e-mail. Dali ela abre a publicação ou a convocação dele.

**Why this priority**: hoje a resposta fala do ato e da imutabilidade, e não diz que ninguém foi avisado.

**Independent Test**: confirmar no GPS, fora dele e por mensagem, e ler a resposta de cada um.

**Acceptance Scenarios**:

1. **Given** a confirmação no GPS, **When** a tela volta, **Then** diz quem foi convocado, em qual publicação,
   até quando, e leva à publicação e à convocação.
2. **Given** a confirmação sem publicar, **When** a tela volta, **Then** diz que o prazo ainda não conta e leva
   ao registro da publicação.
3. **Given** que nenhum aviso sai sozinho, **When** a tela volta, **Then** ela diz isso e leva ao aviso manual
   daquela publicação.
4. **Given** duas de três mensagens enviadas, **When** a tela volta, **Then** diz quantas saíram, quantas
   falharam e que o prazo das que falharam não começou.

---

### User Story 6 - Corrigir e publicar o pendente com a mesma resposta (Priority: P3)

Ao corrigir a convocação de Davi, a presidência não informa de novo onde publicar nem o item. O mesmo na página
que publica o que ficou pendente.

**Why this priority**: são os outros lugares que fazem a mesma pergunta. Sem isto, a repetição só muda de tela.

**Independent Test**: corrigir uma convocação e publicar uma pendente depois de uma resposta dada, sem digitar o
item.

**Acceptance Scenarios**:

1. **Given** uma resposta vigente, **When** o formulário de correção abre, **Then** ele a mostra como a
   conferência, e tem um só botão que corrige.
2. **Given** uma resposta vigente no GPS, **When** a página de publicação abre com convocações a publicar,
   **Then** o item já vem preenchido e continua editável.

---

### Edge Cases

- **Resposta anterior dada por quem já saiu da comissão.** Vale do mesmo jeito, com o nome de quem a deu. Quem
  confirma o ato de hoje é o autor dele.
- **Duas respostas diferentes no mesmo Edital.** Vale a do ato mais recente.
- **Convocação feita fora do GPS e ainda sem registro.** Conta como resposta *"em outro lugar"*. Publicada
  depois no GPS, passa a contar como *"no GPS"*.
- **Convocação antiga, feita fora do sistema e registrada depois** (`184`). Não é resposta a esta pergunta, e
  não conta.
- **Só convocações por mensagem individual no Edital.** Não há resposta, porque não houve pergunta.
- **Retificação que só muda outra parte do Edital.** A pergunta volta do mesmo jeito: o sistema não sabe se a
  mudança tocou no lugar.
- **A resposta muda entre a conferência e a confirmação**, porque outra pessoa convocou com outra. Vale o que a
  tela mostrou a quem confirma, e não o mais recente.
- **Retificação publicada entre a conferência e a confirmação.** Nada é gravado; a conferência volta com a
  pergunta. Nos titulares, a recusa é a de alcance mudado: a lista de pessoas pode ter mudado junto.
- **Nenhuma autoridade vigente.** O lugar *"no GPS"* não pode ser confirmado, e a página diz por quê e quem
  resolve. *"Em outro lugar"* continua possível, como hoje.
- **A única autoridade deixa de ser vigente entre a conferência e a confirmação.** A recusa fica na conferência,
  no lugar de quem assina.
- **Forma de comunicar não declarada, apuração obsoleta, pessoa já convocada, Processo encerrado.** Como hoje: a
  razão e o caminho de volta, sem botão que convoca.
- **Frase acrescentada e não conferida.** Confirmar com a frase editada volta à conferência com o texto novo,
  aberto, e a frase de que ele mudou.
- **Pessoa de um grupo de prioridade** (`204`) ou **posição da sequência de convocação** (`184`). A razão da
  chamada é a dela, à vista, e não só *"próxima da fila"*.
- **Vaga acrescida** (`097`). *"Vaga disponível"* também é verdade para ela; *"vaga que vagou"* não era.
- **Nome longo ou de curso longo.** Quebra de linha, sem cortar o nome de quem é convocado nem o da autoridade.

---

## Requirements *(mandatory)*

### A. A página

- **FR-11900**: A conferência de uma pessoa, a de quem regulariza e a dos titulares MUST ter a mesma página,
  nesta ordem: resumo; onde será publicada; o que a pessoa recebe; ao confirmar.
- **FR-11901**: O resumo MUST responder, sem abrir nada: **quem** (nome e protocolo, ou a quantidade); **vaga**
  (o nome público do Perfil, a lista pelo nome público e o Edital); **por quê**; e **prazo**, com dia da semana,
  data, hora e em quanto tempo vence.
- **FR-11902**: O resumo MUST dizer a origem do motivo e do prazo: o que foi calculado, com a data da apuração;
  o que veio do Cronograma, com o Evento; e o que quem convoca informou, com o caminho para alterar.
- **FR-11903**: *Por quê* MUST dizer a razão em palavras correntes e a posição da pessoa: *"Está entre as
  vagas"*, *"Há vaga disponível"* ou *"Regulariza um indeferimento"*, e se é a próxima da fila. O grupo de
  prioridade ou a posição da sequência que a trouxe MUST aparecer quando houver.
- **FR-11904**: MUST ficar à vista, e nunca só em bloco recolhido: quem é passado à frente e que a exceção fica
  registrada; o resultado indeferido que se regulariza; a desistência anterior no curso (FR-11207 da `208`); e o
  aviso de prazo curto.
- **FR-11905**: Nos titulares, a página MUST listar todas as pessoas na ordem da fila, com protocolo, e dizer
  quem fica de fora com a razão e o gesto de cada grupo (FR-4806 da `140`), ou que ninguém fica.
- **FR-11906**: A página MUST mostrar só as regras do lugar escolhido. Sem lugar escolhido, MUST mostrar a
  diferença entre os dois em uma frase cada.
- **FR-11907**: O texto que o candidato lerá, a mensagem e o conteúdo público MUST poder ser lidos inteiros na
  própria página, e MAY vir recolhidos. O rótulo MUST dizer o que se abre.
- **FR-11908**: A frase a acrescentar ao texto MUST ficar junto dele, com o aviso de que a pessoa a lerá e com o
  botão que atualiza o texto. O prazo, aberto para alterar, MUST ter o dele. Fora dos blocos que se editam, MUST
  NOT haver botão de conferir de novo.
- **FR-11909**: O conteúdo público MUST ser mostrado como sai na relação, com a frase do que não aparece: CPF,
  contato, texto da convocação e documentos.

### B. Onde será publicada

- **FR-11910**: Na forma por publicação e sem resposta vigente, a página MUST perguntar onde o Edital manda
  publicar, com duas opções e nenhuma marcada: na página desta seleção, no GPS; ou em outro lugar. A escolha
  MUST NOT estar no botão que convoca.
  *(Emendada em 2026-12-23 pela [`217`](../217-comunicacao-e-atendimento-da-convocacao/spec.md), que vigora
  com a implementação dela; o texto acima é a redação anterior.)* A pergunta só existe quando o Edital não
  declara o lugar (FR-12039).
- **FR-11911**: Os campos MUST ser só os da opção escolhida: no GPS, o item do Edital e quem assina; em outro
  lugar, nenhum. A opção não escolhida MUST NOT impedir a confirmação da outra.
- **FR-11912**: Há **resposta vigente** quando a convocação por publicação mais recente do Edital, em qualquer
  vaga ou lista, foi praticada sob a versão do Edital que vigora agora. Ela diz *no GPS*, com o item declarado,
  se uma publicação do GPS a convocou; e *em outro lugar* se não. A convocação externa registrada pela `184`
  MUST NOT contar.
- **FR-11913**: Com resposta vigente, a página MUST mostrar o lugar, o item, quem informou e quando, sem campo a
  preencher, e MUST oferecer alterar. Alterar MUST trazer as opções com a resposta marcada e MUST NOT perder
  nada do que foi preenchido.
- **FR-11914**: Quando o Edital publicado disser o lugar, ele MUST prevalecer sobre qualquer resposta anterior,
  e alterar MUST NOT ser oferecido. Vale a partir da entrega que puser esse dado no Edital; até lá, este
  requisito só reserva o lugar.
  *(Emendada em 2026-12-23 pela [`217`](../217-comunicacao-e-atendimento-da-convocacao/spec.md), que vigora
  com a implementação dela; o texto acima é a redação anterior.)* Cumprida: o Edital declara o lugar desde a
  `217` (FR-12006, FR-12039).
- **FR-11915**: Com uma Retificação posterior à resposta, a página MUST perguntar de novo, sem opção marcada, e
  dizer que o Edital mudou desde a última resposta.
- **FR-11916**: A confirmação MUST levar o lugar, o item e a autoridade que a página mostrou, e o ato MUST
  gravar esses, com quem confirma como autor. Sem lugar, MUST ser recusada, na própria página. Se a versão
  vigente do Edital mudou desde a conferência, nada MUST ser gravado, e a conferência MUST voltar.
  Nos titulares, o alcance já assina a versão, e a recusa é a de alcance mudado, com a volta à tela da
  convocação (FR-4810 da `140`).
- **FR-11917**: A declaração reaproveitada MUST ser gravada no ato e na trilha como a digitada, e a trilha MUST
  dizer de qual publicação ela veio.
- **FR-11918**: Com uma só autoridade vigente na unidade, a página MUST dizer quem assina e que é a única, sem
  campo de escolha. Com mais de uma, a escolha MUST ser obrigatória, sem nenhuma marcada. A verificação da
  autoridade no ato não muda.
- **FR-11919**: Na forma por mensagem individual, a página MUST NOT perguntar onde publicar, MUST dizer que a
  relação publicada é informativa e que o prazo corre do envio, e MUST tratar quem assina como na FR-11918.

### C. O que a pessoa recebe

- **FR-11920**: A página MUST dizer, por canal, o que chega à pessoa e quando: por e-mail e na área do
  candidato. Em outro lugar, MUST dizer que nada chega até o registro.
- **FR-11921**: A linha do e-mail MUST dizer o que o sistema fará de fato. Enquanto o aviso da convocação
  publicada não sair com a publicação, ela MUST dizer que nenhum e-mail sai sozinho e que o aviso se envia
  depois. Quando sair, MUST dizer quantas pessoas serão avisadas e quantas não têm endereço. Com os avisos
  desligados na instalação, MUST dizer isso.
- **FR-11922**: A orientação de atendimento da `214`, quando existir, MUST aparecer neste grupo, à vista, e não
  recolhida.

### D. O prazo curto

- **FR-11925**: Com menos de 48 horas entre a conferência e o vencimento, a página MUST avisar no alto quanto
  tempo há, em minutos, horas ou dias, e oferecer alterar. MUST NOT impedir a confirmação nem pedir ciência.
- **FR-11926**: O tempo que falta e o aviso MUST NOT entrar no que a confirmação confere. A data e a hora do
  vencimento, sim.

### E. Ao confirmar

- **FR-11930**: A página MUST listar, em ordem, o que a confirmação faz, com quantidades: quem é convocado e com
  qual autor; se a convocação é publicada e se o prazo começa; e o que é enviado. MUST marcar o ato como
  irreversível e dizer como mudar depois.
- **FR-11931**: MUST haver **um** botão que convoca. Ele MUST dizer quem ou quantos e a consequência: *"Convocar
  ‹quem› e publicar"*; *"Convocar ‹quem› sem publicar"*; ou, por mensagem, *"Convocar ‹quem› e enviar a
  mensagem"*, no plural com o número.
- **FR-11932**: Além dele, no fim da página, MUST haver só *"Cancelar"*, que volta à tela da convocação do mesmo
  recorte.
- **FR-11933**: O que hoje protege o ato MUST continuar: a conferência não grava nada; a confirmação confere o
  texto, a pessoa, a chave e o alcance; Enter não pratica; a recusa que se corrige na página fica nela (FR-6809
  da `159`); convocar e publicar no GPS são um ato só; e a permissão é a de hoje.
- **FR-11934**: *Alterar*, no prazo, MUST abrir a data e o Evento na própria conferência, com o valor de agora, e
  MUST NOT perder nada do resto. Confirmar com o prazo mudado MUST voltar à conferência com o prazo novo. Um prazo
  inválido MUST ser recusado no campo, com o que foi digitado e o resto da página como estava.

### F. Depois de confirmar

- **FR-11940**: A resposta MUST dizer quem ou quantos foram convocados, se e onde a convocação foi publicada,
  até quando vai o prazo ou que ele não começou, e o que houve com os e-mails, com os caminhos para a publicação
  e para a convocação.
- **FR-11941**: Quando falta algo para a pessoa saber da convocação, a resposta MUST dizer o quê e levar ao ato:
  registrar a publicação, enviar o aviso ou reenviar a mensagem. Isso MUST vir antes do próximo passo do
  certame.
- **FR-11942**: O formulário dos titulares e o da chamada individual MUST NOT dizer que a publicação é sempre
  registrada depois, nem que o prazo corre sempre do registro.

### G. O texto que o candidato lê

- **FR-11950**: O fundamento derivado das convocações novas MUST ser o da tabela, com os nomes públicos da vaga
  e da lista. O complemento e a frase do grupo de prioridade continuam depois dele.

  | Caso | Texto |
  |---|---|
  | Vaga inicial | *Convocação para vaga inicial: ‹vaga›, lista ‹lista›, ‹Edital›. A pessoa está dentro do número de vagas, na ordem de classificação, conforme a apuração de vagas de ‹data›.* |
  | Vaga disponível | *Convocação para vaga disponível: ‹vaga›, lista ‹lista›, ‹Edital›. A chamada segue a ordem de classificação e a apuração de vagas de ‹data›.* |
  | Regularização | *Convocação para regularizar o indeferimento: ‹vaga›, lista ‹lista›, ‹Edital›. A pessoa foi alcançada pela ordem de classificação, e há vaga disponível na apuração de vagas de ‹data›.* |

- **FR-11951**: O fundamento já gravado MUST NOT mudar, em tela nenhuma. A correção de convocação antiga usa o
  texto novo, porque é ato novo.
- **FR-11952**: O texto mostrado antes do ato e o gravado MUST ser o mesmo, no formulário, na conferência e na
  correção.

### H. Os outros lugares que perguntam

- **FR-11960**: O formulário de correção MUST tratar o lugar, o item e a autoridade como a seção B, com um só
  botão que corrige e que diz se publica. A prévia assinada e os campos da `120` não mudam.
- **FR-11961**: A página de publicação da `149` MUST trazer preenchido, e editável, o item da resposta vigente,
  e MUST tratar a autoridade como na FR-11918.
- **FR-11962**: O registro da publicação externa e o reenvio das mensagens MUST tratar a autoridade como na
  FR-11918.

### Diretrizes de texto e de tela

- **UX-3500** — **O nome de quem é convocado é o maior texto depois do título**, e a cor de erro não o cerca.
  Vermelho fica no botão irreversível, na marca dele e na recusa.
- **UX-3501** — **Fora da tela:** *recorte*, *linha geral do quadro*, *espécie*, *veículo*, *fundamento
  derivado*, *suceder com motivo*. No lugar: a lista pelo nome; *por quê*; *onde será publicada*; *explicação*;
  *corrigir esta convocação*.
- **UX-3502** — **Uma frase por consequência.** Garantia interna, como a chave, a trava e a imutabilidade dos
  registros, não se explica.
- **UX-3503** — **A largura serve às respostas:** quatro partes iguais no resumo, dois grupos lado a lado, e
  tudo em uma coluna no celular, na mesma ordem.
- **UX-3504** — **A escolha mostra a consequência na própria opção**, e a escolhida se distingue por mais que a
  cor.
- **UX-3505** — **Funciona sem script**, com teclado e com leitor de tela: a mudança de opção não depende de ver
  o que surgiu, e a recusa é ligada ao campo.

### Key Entities

Nenhuma entidade nova, e nenhuma muda de forma. A **resposta vigente** é leitura dos atos já gravados: a
convocação mais recente por publicação, a publicação que a convocou e a versão do Edital que ela citou.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-5700**: Numa tela de 1280 × 900, com uma pessoa e resposta vigente, o resumo, o lugar, o que a pessoa
  recebe e o botão cabem sem rolar.
- **SC-5701**: Num mesmo Edital, entre duas convocações por publicação sem Retificação no meio, a segunda é
  confirmada sem nenhum campo preenchido na conferência, com uma autoridade vigente.
- **SC-5702**: Em toda conferência que permite convocar há exatamente um botão que convoca, nas três formas: no
  GPS, em outro lugar e por mensagem.
- **SC-5703**: Nenhuma conferência mostra, no lugar escolhido, frase do lugar não escolhido.
- **SC-5704**: Prazos de 40 minutos e de 47 horas e 59 minutos avisam; de 48 horas e de 7 dias, não.
- **SC-5705**: Toda convocação publicada no GPS tem a declaração gravada, digitada ou reaproveitada, e pela
  trilha se chega a quem a digitou.
- **SC-5706**: Nenhum texto de convocação gravado antes desta entrega muda, comparado byte a byte.
- **SC-5707**: A 375 e a 320 px nenhuma variante rola na horizontal, e a página de uma pessoa com resposta
  vigente é mais curta que a de hoje.
- **SC-5708**: O número de consultas da conferência é o mesmo com 3 e com 40 titulares, e com 1 e com 20
  convocações anteriores no Edital.
- **SC-5709** *(com pessoas)*: cinco de cinco pessoas da comissão dizem, sem ajuda e em até um minuto, quem será
  convocado, por quê, até quando, onde sai e o que acontece ao confirmar.

## Decisões

### D-001 — A resposta é lida dos atos, e não guardada à parte

Uma configuração por Edital, fora do conteúdo publicado, seria uma segunda fonte para uma regra que é do Edital,
e nasceria para ser apagada pela entrega 2. A convocação anterior já diz onde saiu, com qual item, por quem e
sob qual versão. Basta lê-la.

### D-002 — *Em outro lugar* também se reaproveita

A alternativa era reaproveitar só o GPS, que tem item declarado. Quem publica fora teria a pergunta em todo ato,
e é justamente quem mais a repete. O risco de seguir um erro anterior é contido pela tela: o lugar aparece em
destaque, e o botão diz *"sem publicar"*.

### D-003 — Reaproveitar não é presumir

A `159` proíbe supor o lugar, e a proibição continua: sem resposta anterior, nada vem marcado. O que vem pronto
é o que alguém da comissão declarou para o mesmo Edital, na mesma versão, com nome e data. Por isso a FR-6808 é
revista, e não revogada.

### D-004 — O sistema não julga o item informado

Exigir um formato, como *"item"* seguido de número, recusaria *"Anexo II"* e *"cláusula terceira"*, e aceitaria
um item errado. A conferência de verdade vem quando o Edital disser o lugar.

### D-005 — *Vaga disponível*, e não *vaga que vagou*

A chamada de suplente também serve à vaga acrescida e à que nunca foi ocupada. O termo corrente é verdadeiro nos
três casos. Os registros continuam com a espécie de sempre: muda a palavra que se lê.

## Specs a revisar

A redação anterior de cada uma é preservada, com a data e o motivo, na implementação.

| Spec | Requisito | O que muda |
|---|---|---|
| `159` | FR-6803 | os textos do botão |
| `159` | FR-6808 | o lugar é escolha na página, e a resposta vigente vem dita |
| `159` | FR-6809 | a declaração pode ser a da resposta vigente |
| `140` | FR-4804, FR-4811, FR-4814, UX-330, UX-331 | o que se diz na publicação; o prazo inválido, recusado no campo; o prazo e a frase, editáveis na página; o desenho; o botão |
| `152` | FR-5813, FR-5817, FR-5820 | os mesmos, na chamada de uma pessoa. A UX-530 continua: o botão nomeia a pessoa |
| `149` | FR-5729 | o item da página de publicação vem preenchido, e a única autoridade, dita |
| `050` | FR-870 | a redação do fundamento |
| `125` | FR-4000 | as frases da gestão separam publicar no GPS de registrar a publicação feita fora |
| `120` | FR-3844 | a correção mostra o lugar e a autoridade como a conferência |

## Dependências

- **PR 712**, que corrige o Enter, a recusa e o registro sobre a publicação oficial. Esta spec parte dele.
- **`211`**, que altera as mesmas telas. Está integrada nesta branch; o merge desta vem depois do dela.
- **`214`**, em qualquer ordem. Se o aviso e a orientação entrarem antes, a página nova os recebe nos lugares
  das FR-11921 e FR-11922. Se entrarem depois, as linhas já existem.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. Quem convoca é quem já convocava.
2. **Gera pendência para Minhas atividades?** Não. O que fica por fazer, como registrar a publicação, já tem
   linha.
3. **Altera um fluxo existente?** Sim, o de convocar. A equipe vai notar um botão no lugar de dois, a escolha de
   onde publicar na página, e a resposta já dada nas convocações seguintes.
4. **Muda tutorial ou ajuda contextual?** Sim. O exercício de convocar do guia da equipe, nos cenários de
   treinamento, descreve a conferência pelas palavras que saem. O Guia do GPS não tem tutorial de convocar.
5. **Pede procedimento novo?** Não. Convém combinar com a equipe que, depois de uma Retificação, a tela volta a
   perguntar onde publicar.

## Assumptions

- **Não há produção**: só homologação. Não se prevê convivência entre a tela antiga e a nova.
- **O lugar é um por Edital.** Editais que mandam publicar em dois sites existem na amostra, e a comissão decide
  qual declarar, como hoje. De qual publicação o prazo corre é pergunta à equipe de seleção, e pertence à
  entrega 2.
- **As 48 horas são corridas**, no horário institucional. O sistema não conta dias úteis (`019`).
