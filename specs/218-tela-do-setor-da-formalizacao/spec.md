# Feature Specification: A tela do setor da formalização

**Feature Branch**: `claude/218-tela-do-setor-4ee4f4`

**Created**: 2026-12-24

**Status**: Especificada, planejada, com tarefas, analisada e implementada em 24/12/2026. As recomendações vêm da
auditoria e foram aprovadas pelo usuário no mesmo dia. O que ela não decidiu está marcado como **proposta** e lista-se em
[Propostas à espera de confirmação](#propostas-à-espera-de-confirmação).

**Input**: a auditoria de ponta a ponta da formalização, de 24/12/2026 (`doc/auditoria-formalizacao-2026-12-24.md`, no
commit `4e48f0903`), e a resposta do usuário a ela: *"corrija todos seguindo fluxo sdd, se necessário abra sessoes
específicas"*. Esta spec cobre os itens R1, R3 a R10, R12 a R14 e o lado do setor da R15. A planilha de matrícula (R2 e a
hora da R6) é da `219`; o pacote ZIP (R11), da `220`; o Requerimento de Matrícula para o setor (E1), da `221`.

> **Faixa de identificadores.** Esta spec abre em **FR-12200**, **SC-5920** e **UX-3720**, na faixa reservada para ela na
> divisão do trabalho entre as quatro sessões.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela feature. Uma decisão
> de outra feature, pelo assunto e pela feature.

## Por que esta feature existe

O setor que recebe os documentos dos candidatos aceitos consegue baixar a primeira leva em três cliques. Da segunda em
diante, a tela deixa de responder o que ele precisa saber:

- **Quem desistiu depois de exportado some, sem aviso.** O setor já tem os documentos e pode formalizar o vínculo de quem
  não o quer mais. O GPS sabe disso e não diz.
- **Quem é novo está misturado a quem já foi exportado.** Achar os novos é ler pessoa por pessoa.
- **Um documento acrescentado depois do pacote passa calado.** Ele aparece na pessoa, e nada diz que falta baixá-lo.
- **Três informações estão erradas.** A atividade de uma pessoa conta os Perfis de outra; o histórico nega pacotes que
  existem; e *"Chamada 1"* é dito de quem foi chamado meses depois.
- **A lista não cabe.** Quarenta pessoas dão 16.246 px, com o botão de baixar no fim.

A comissão já tem, desde a `216`, um quadro que separa as pessoas pelo que se faz com cada uma. Esta spec o leva ao setor.

### O que esta feature não faz

- Não registra que o setor formalizou, recebeu ou concluiu. O GPS continua afirmando só o que ele fez.
- Não cria tabela, papel, permissão, evento de trilha nem estado gravado. Tudo é lido do que já existe.
- Não muda o ZIP, os nomes dentro dele nem as colunas da relação (`220`), nem a planilha (`219`).
- Não leva o Requerimento de Matrícula ao setor (`221`). Até lá, diz por onde ele sai.
- **Fora, por não haver caso real**: devolver impedimento à comissão (E2), avisar por e-mail quem foi designado (E3) e
  documentos diferentes por setor (E4).

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Saber quem deixou de ser apto depois do pacote (Priority: P1)

Renata, do setor, gerou um pacote com Alice. Dias depois, a comissão registra a desistência de Alice. Ao abrir o Edital,
Renata lê que Alice deixou de ser apta, por quê, desde quando, em que pacote os documentos dela saíram e quem o gerou. A
mesma notícia está em "Minhas atividades".

**Why this priority**: é o único erro da tela que pode terminar num vínculo indevido.

**Independent Test**: exportar uma pessoa, registrar a desistência dela e abrir a página e "Minhas atividades" como a
pessoa designada, como designada a outro Perfil e como presidência.

**Acceptance Scenarios**:

1. **Given** Alice exportada e depois desistente, **When** Renata abre o Edital, **Then** o aviso no alto nomeia Alice, com o
   protocolo, *desistência expressa* e a data, e o pacote com a data e quem o gerou.
2. **Given** a mesma situação, **When** Renata abre "Minhas atividades", **Then** há uma linha para ver quem deixou de ser
   apto, que leva à relação dessas pessoas.
3. **Given** Bia designada só a outro Perfil, **When** ela abre a página e "Minhas atividades", **Then** nada menciona Alice,
   nem por contagem.
4. **Given** uma pessoa que renunciou à vaga pelo portal e a comissão ainda não registrou, **When** Renata abre o Edital,
   **Then** o aviso diz *renúncia à vaga, ainda sem registro da comissão*.
5. **Given** alguém que deixou de ser apto **sem** nunca ter sido exportado, **When** a página é aberta, **Then** ele não está
   no aviso nem na contagem. Quem renunciou e espera o registro continua dito na nota da FR-11236 da `208`.
6. **Given** que a comissão corrige o resultado e Alice volta a ser apta, **When** a página é reaberta, **Then** o aviso some e
   ela volta ao grupo dela.

---

### User Story 2 - Baixar só o que é novo (Priority: P1)

Na segunda leva, Renata abre o Edital já em *A exportar*, com uma pessoa. O botão acima da lista diz *"Verificar e exportar a
1 pessoa a exportar"*. Ela confere, baixa, e a tela volta à lista com a confirmação.

**Why this priority**: é o trabalho que se repete a cada chamada.

**Independent Test**: com três pessoas exportadas e uma nova, exportar só a nova sem marcar ninguém e ver os grupos
mudarem.

**Acceptance Scenarios**:

1. **Given** quatro aptas, três delas já em pacote, **When** a página é aberta, **Then** *A exportar* diz 1, *Já exportadas* diz
   3, e a lista mostra só a nova, desmarcada.
2. **Given** essa página, **When** o botão do grupo é acionado, **Then** a verificação traz só a pessoa nova.
3. **Given** a verificação completa, **When** o pacote é baixado, **Then** a tela volta à lista atualizada e diz que o pacote foi
   gerado, quando e com quantas pessoas.
4. **Given** uma pessoa já exportada, **When** a definição ganha um documento que ela tem, **Then** ela volta para *A exportar*,
   e a linha diz qual documento falta e que ele entrou na definição depois do último pacote dela.
5. **Given** ninguém marcado, **When** *"as marcadas"* é acionado, **Then** a mesma página volta com o aviso junto da lista, no
   grupo e no Perfil em que estava.
6. **Given** quarenta pessoas a exportar, **When** a página é aberta a 1280 px, **Then** o botão está acima da lista, e a página
   tem menos de 4.000 px.

---

### User Story 3 - Ler os documentos de uma pessoa numa página só (Priority: P2)

Renata abre Bernardo. À esquerda, os documentos dele com a situação de cada um; ao lado, o arquivo que ela escolheu ler. Ela
passa ao seguinte sem voltar à lista.

**Why this priority**: hoje são cinco abas para cinco documentos, e a comissão já tem o leitor ao lado.

**Independent Test**: abrir os documentos de uma pessoa, ir à próxima, voltar à lista e exportar só ela.

**Acceptance Scenarios**:

1. **Given** uma pessoa com quatro arquivos, **When** *Ver* é acionado em tela larga, **Then** o arquivo abre ao lado, com o
   nome dele e o da pessoa, e a visualização fica na trilha.
2. **Given** tela estreita, ou sem script, **When** *Ver* é acionado, **Then** o arquivo abre como hoje, fora da página.
3. **Given** um arquivo que falta no armazenamento, **When** ele é aberto no painel, **Then** a frase da recusa aparece ali.
4. **Given** a página aberta a partir de *A exportar*, **When** se vai à próxima e se volta, **Then** a vizinhança e a volta são
   as do mesmo grupo e do mesmo Perfil.
5. **Given** alguém fora do alcance, não apto ou inexistente, **When** o endereço dele é aberto, **Then** a resposta é a de
   inexistente.

---

### User Story 4 - Cada pessoa vê o trabalho que é dela (Priority: P1)

Caio atende o curso de Logística e Bia, o de Informática. Quando só Informática tem gente nova, a atividade é de Bia, e Caio
não a recebe. Na lista de Editais, cada um lê quantas pessoas há a exportar no que é seu.

**Why this priority**: atividade que não é da pessoa ensina a ignorar a lista.

**Independent Test**: duas designações por Perfil, com pessoas aptas num Perfil só; entrar com cada uma.

**Acceptance Scenarios**:

1. **Given** uma pessoa a exportar de Informática, **When** Caio abre "Minhas atividades", **Then** nada pede ação dele.
2. **Given** a mesma situação, **When** Bia a abre, **Then** a linha diz 1 pessoa.
3. **Given** um pacote de Bia só com gente de Informática, **When** Caio abre o histórico, **Then** ele lê que há pacotes com
   pessoas de outros Perfis, sem nome, protocolo nem quantas são.
4. **Given** um pacote com pessoas dos dois Perfis, **When** Caio abre o histórico, **Then** o pacote aparece só com as dele, e
   diz que há outras.
5. **Given** Bia com trabalho pendente, **When** ela entra no GPS sem destino pedido, **Then** cai em "Minhas atividades"; sem
   trabalho, cai onde cai hoje.

---

### User Story 5 - Definir e designar num gesto (Priority: P2)

A presidência abre "Documentos para a formalização" pela primeira vez. Marca de uma vez os documentos pedidos na convocação,
escolhe Renata, escreve um motivo e grava. Depois disso, cada parte se muda em separado.

**Why this priority**: são duas gravações e dois motivos para uma decisão só.

**Independent Test**: gravar as duas partes num envio; repetir com uma pessoa que não pode ser designada e ver que nada foi
gravado.

**Acceptance Scenarios**:

1. **Given** nada definido e ninguém designado, **When** a presidência grava documentos, pessoa e motivo, **Then** a definição e
   a designação existem com o mesmo motivo, cada uma com o seu evento.
2. **Given** o mesmo envio com uma pessoa que perdeu o papel, **When** ele é gravado, **Then** nada é gravado, a razão é dita, e
   marcas, pessoa e motivo continuam na tela.
3. **Given** o atalho *Marcar os pedidos na convocação*, **When** acionado, **Then** eles ficam marcados, os que só uma
   modalidade de reserva entrega ficam de fora, o que já estava marcado e escrito continua, e nada é gravado.
4. **Given** ninguém escolhido em *Quem recebe*, **When** a definição é gravada, **Then** só ela é gravada.
5. **Given** uma definição ou uma designação já gravada, **When** a página é aberta, **Then** os dois formulários de hoje estão
   lá, cada um com o seu motivo.

---

### User Story 6 - Entender de onde vem cada pessoa e com quem falar (Priority: P2)

O setor, que nunca viu o Edital, lê quando cada pessoa foi convocada, em que campus é o curso, quem preside a comissão e onde
está o Edital publicado. Se o Edital pede Requerimento de Matrícula, lê por onde ele sai. Se foi encerrado, lê que a
exportação continua.

**Why this priority**: é o que separa baixar arquivos de conseguir trabalhar sozinho.

**Independent Test**: abrir a página de um Edital com Requerimento, de um sem, e de um encerrado.

**Acceptance Scenarios**:

1. **Given** Fernando, chamado depois dos demais, **When** a lista é lida, **Then** a linha dele diz *Convocada em* e a data da
   chamada dele.
2. **Given** um Edital que pede o Requerimento de Matrícula, **When** a página do setor ou a da definição é aberta, **Then** ela
   diz que ele não está nestes documentos e que sai pela planilha de matrícula, com quem tem o papel Exportador.
3. **Given** um Edital de bolsistas, sem Requerimento, **When** a página é aberta, **Then** a palavra *matrícula* não aparece.
4. **Given** um Edital encerrado, **When** a página é aberta, **Then** ela diz que ele foi encerrado e que a exportação
   continua.
5. **Given** alguém que teve a designação revogada, **When** abre "Formalização", **Then** lê que não há designação vigente e a
   quem pedir, sem que se diga que nunca foi designado.
6. **Given** um Edital com gente apta e convocações em curso, **When** a presidência abre o Centro, **Then** a fase Conclusão está
   em curso.

---

### Edge Cases

- **Exportada em vários pacotes.** O aviso cita o último e diz em quantos outros ela saiu.
- **Exportada, saiu e voltou a ser apta.** Está entre as aptas. É *já exportada* se nada mudou nos documentos dela.
- **Nova chamada para quem já foi exportado.** Os documentos são outros: volta a *a exportar*, com a razão.
- **Definição que perde um documento.** Ninguém volta a *a exportar* por isso.
- **Definição esvaziada depois do pacote.** Quem foi exportado continua em *já exportadas*, sem documento a mostrar.
- **Definição nunca gravada.** As aptas estão em *sem documento a exportar*, com a razão, e não há botão.
- **Pessoa não incluída num pacote parcial.** Continua *a exportar*: ela não saiu nele.
- **Só há pessoas que deixaram de ser aptas.** A página abre com o aviso e a relação delas.
- **Ninguém apto e ninguém exportado.** A página diz o que diz hoje.
- **Grupo desconhecido no endereço.** É ignorado, e abre o de sempre. Perfil fora da designação continua inexistente.
- **Mais de sete documentos definidos.** A matriz dá lugar à relação por nome.
- **O navegador não roda script.** Tudo funciona. Depois de baixar, a página da verificação já dizia como voltar.
- **Download recusado.** Nada mudou: a recusa é a página que já existe, e a confirmação não aparece.
- **Duas abas baixando pacotes diferentes.** Cada uma volta com o próprio pacote.
- **Endereço de confirmação de outra pessoa ou de outro Edital.** A lista abre sem confirmação nenhuma.
- **A pessoa procurada está em outro grupo.** A busca a acha, e a linha diz em que situação está.
- **Quem designa não pode definir** (administração de acessos), **ou define e não designa** (Gestor). O gesto único não é
  oferecido; ficam os formulários que cada um alcança.
- **Renúncia à espera de registro, de quem já foi exportado.** Está no aviso de quem deixou de ser apto, e não se repete na nota
  da `208`.
- **Processo sem presidência ativa.** A página não cita a presidência.
- **Perfil sem localidade.** Só o nome.

---

## Requirements *(mandatory)*

### A. A situação de cada pessoa

- **FR-12200**: A página do Edital, para o setor, MUST pôr cada pessoa do alcance em **exatamente uma** situação: *a exportar*,
  *já exportadas*, *sem documento a exportar* ou *deixaram de ser aptas*. As três primeiras MUST somar as pessoas aptas do
  alcance (FR-3669 da `117`). A situação MUST ser derivada na leitura e MUST NOT ser gravada.
- **FR-12201**: *A exportar* MUST ser a pessoa apta com ao menos um documento disponível que não saiu em nenhum pacote que a
  incluiu, contada também quem nunca esteve num pacote.
- **FR-12202**: *Já exportada* MUST ser a pessoa apta incluída em ao menos um pacote e sem documento disponível fora deles.
- **FR-12203**: *Sem documento a exportar* MUST ser a pessoa apta nunca incluída em pacote e sem documento disponível. O grupo
  MUST aparecer só quando tem alguém, e MUST dizer se a definição não foi gravada ou se nenhum documento se aplica.
- **FR-12204**: *Deixou de ser apta* MUST ser a pessoa incluída em ao menos um pacote que não está apta agora. A página MUST
  dizer: nome e protocolo; o que aconteceu, com a data; e o último pacote em que ela saiu, com o instante, quem o gerou e em
  quantos outros esteve. O motivo escrito pela comissão MUST NOT aparecer.
- **FR-12205**: Quem volta a *a exportar* depois de um pacote MUST aparecer com a razão, que nomeia os documentos que faltam e
  distingue o que **entrou na definição** do que **ficou disponível** depois do último pacote dela.
- **FR-12206**: Situações, contagens, nomes e documentos MUST vir só do alcance da designação de quem lê (FR-3664 da `117`).
- **FR-12207**: A passagem ao setor (FR-6102 da `153`) MUST usar a mesma regra: a pessoa com documento disponível que não saiu
  em pacote nenhum volta a contar como pendente, na causa da FR-6106 da `153`.
- **FR-12208**: O aviso de quem deixou de ser apto MUST dizer o que fazer sem afirmar que o vínculo foi formalizado. Ele MUST
  ficar acima da relação, em qualquer grupo, com os nomes quando são até três e com a contagem e o caminho quando são mais.

  *Esclarecida em 24/12/2026, no code review:* quem só foi **chamado de novo** e espera resultado pode manter a vaga. O aviso
  MUST dizer que a situação está em aberto e que o vínculo não se desfaz antes do resultado.

### B. A relação

- **FR-12210**: Os grupos MUST estar à vista, com a contagem e uma frase. Sem grupo no endereço, MUST abrir o primeiro com
  gente, nesta ordem: *a exportar*, *já exportadas*, *sem documento a exportar*, *deixaram de ser aptas*.
- **FR-12211**: A relação das aptas MUST ser uma matriz, com uma coluna por documento definido que se aplica a alguém do grupo.
  Com mais de **sete** documentos, MUST dar lugar à relação por nome (FR-12112 da `216`).
- **FR-12212**: Cada documento MUST mostrar uma situação só, com forma, cor e palavra (UX-3700 da `216`). O ✓ MUST ser só do
  documento julgado conforme pela comissão; o da inscrição, que sai sem conferência, MUST dizer isso (FR-3671 da `117`).
- **FR-12213**: As pessoas MUST vir separadas por Perfil, com a localidade dele, e em ordem de nome.
- **FR-12214**: A página MUST ter busca por nome ou protocolo e, com mais de um Perfil no alcance, o Perfil. A busca MUST
  alcançar todos os grupos, MUST dizer a situação de cada pessoa achada, MUST NOT aceitar CPF e MUST NOT pôr no endereço o que
  foi digitado (FR-3703 da `117`).
- **FR-12215**: A relação MUST começar sem marcação (FR-3683 da `117`) e MUST trazer todas as pessoas do grupo numa página só.
- **FR-12216**: Os botões de exportar MUST ficar acima da relação: um para todas do grupo, com o número, e um para as marcadas.
  Com busca, MUST ficar só o das marcadas.
- **FR-12217**: *Todas do grupo* MUST alcançar as pessoas que estão nele **no instante do envio**, no alcance da designação e no
  Perfil escolhido. O registro da exportação MUST dizer *todos os aptos* só quando o grupo é a população inteira que se pode
  exportar; senão, *pessoas selecionadas*. Nenhum alcance novo MUST ser criado (FR-3682 da `117`).
- **FR-12218**: Exportar sem marcar ninguém MUST voltar à mesma página, no mesmo grupo e Perfil, com o aviso junto da relação.
- **FR-12219**: O histórico de exportações MUST continuar na página, recolhido, com o número de pacotes à vista.
- **FR-12220**: Com designação por Perfil, o histórico MUST mostrar todo pacote com ao menos uma pessoa do alcance, só com as
  pessoas do alcance, e MUST dizer que há outras. MUST NOT dizer que não há pacote quando há, nem nome, protocolo, quantidade ou
  autor do que está fora do alcance.

### C. Depois do pacote

- **FR-12225**: Depois de o pacote começar a ser baixado, a tela MUST voltar sozinha à origem, a lista ou a página da pessoa,
  já atualizada, com a confirmação: que o pacote foi gerado, quando e com quantas pessoas.
- **FR-12226**: A confirmação MUST aparecer só a quem gerou aquele pacote, naquele Edital, e MUST NOT afirmar que o arquivo foi
  salvo ou recebido (FR-3698 e FR-3701 da `117`).
- **FR-12227**: Sem script, a página da verificação MUST dizer, antes do download, como voltar à lista.
- **FR-12228**: A volta MUST NOT depender de guardar o pacote (FR-3688 da `117`), nem dado pessoal no navegador ou no
  endereço.

### D. A página da pessoa

- **FR-12230**: Cada pessoa apta MUST ter uma página própria para o setor, pelo mesmo predicado da página do Edital (FR-3664 da
  `117`). Fora do alcance, não apta ou inexistente MUST ser a mesma recusa de inexistente.
- **FR-12231**: Ela MUST trazer nome, protocolo, Perfil e localidade, quando foi convocada, o desfecho com a data, a última
  exportação, a razão da FR-12205 e cada documento com a situação, *Ver* e *Baixar*. MUST NOT mostrar CPF, contato, modalidade,
  nota ou classificação (FR-3676 da `117`).
- **FR-12232**: *Ver* MUST abrir o arquivo ao lado, em tela larga, pelo leitor que a conferência já usa (`157`), e fora da página
  nos demais casos. Nada MUST carregar sozinho, e cada abertura MUST ir para a trilha como hoje.
- **FR-12233**: A página MUST levar à pessoa anterior e à próxima **do mesmo grupo e Perfil** de onde se veio, e voltar a ele.
- **FR-12234**: *Exportar esta pessoa* MUST continuar um clique (FR-3685 da `117`), nesta página.

### E. As atividades e a entrada

- **FR-12240**: *Exportar os documentos das pessoas aptas* MUST ser atividade da pessoa designada só quando há alguém a exportar
  **nos Perfis dela**, e MUST contar só essas pessoas (FR-9820 da `196`).
- **FR-12241**: As pessoas a exportar de Perfis de outra designação MUST continuar no Centro como providência do setor, sem
  link, de modo que a soma continue a do Edital (FR-6115 da `153`).
- **FR-12242**: MUST haver, para a pessoa designada, a atividade *Ver quem deixou de ser apto depois de exportado*, com a
  contagem dos Perfis dela e o caminho à relação da FR-12204. Ela MUST durar **60 dias** a partir do que tirou a aptidão; a
  relação da página MUST NOT ter prazo.
- **FR-12243**: A lista de Editais do setor MUST dizer, em cada um, quantas pessoas há a exportar e quantas deixaram de ser aptas
  no alcance da designação, ou que não há nada a exportar.
- **FR-12244**: Quem entra na gestão sem destino pedido e tem atividade da FR-12240 ou da FR-12242 MUST cair em "Minhas
  atividades". Os demais MUST cair onde caem hoje. Só contam os Editais que "Minhas atividades" mostra.

### F. Definir e designar

- **FR-12245**: Com nada definido e ninguém designado, quem pode **as duas coisas** MUST poder gravá-las num envio só, com um
  motivo, que vai às duas. MUST gravar as duas ou nenhuma, pelos mesmos comandos, recusas e eventos de hoje.
- **FR-12246**: Escolher a pessoa MUST ser facultativo: sem ela, MUST gravar só a definição.
- **FR-12247**: Definir e designar em separado MUST continuar possível, sempre.
- **FR-12248**: MUST haver um atalho que marca os documentos pedidos na convocação, menos os que só uma modalidade de reserva
  entrega. Ele MUST NOT gravar, desmarcar o que já estava marcado, nem perder o que foi escrito.
- **FR-12249**: A lista de documentos MUST continuar começando sem marcação (FR-3653 da `117`).

### G. O contexto e os textos

- **FR-12250**: Onde a tela dizia *Chamada N*, MUST dizer *Convocada em* e a data da chamada mais recente da pessoa.
- **FR-12251**: A página do setor MUST trazer a localidade do Perfil, quem preside a comissão do Processo e o caminho ao Edital
  publicado.
- **FR-12252**: Com o Edital encerrado, a página do setor MUST dizê-lo, e que a exportação continua (FR-3710 da `117`).
- **FR-12253**: A fase Conclusão do Centro MUST estar *em curso* quando há pessoa apta e o Edital não está encerrado.
- **FR-12254**: Quando o Edital pede o Requerimento de Matrícula, as telas do setor e a da definição MUST dizer que ele não está
  nestes documentos e que sai pela planilha de matrícula, com quem tem o papel Exportador de matrículas. Quando não pede, MUST
  NOT mencioná-lo.

  *Revista pela `221` em 24/12/2026:* a presidência passa a poder incluí-lo. A nota aparece ao setor só enquanto ele não está
  na definição, e a tela da definição mostra a opção no lugar dela (FR-12313 e FR-12337 da `221`).
- **FR-12255**: Sem designação vigente, a página inicial do setor MUST dizer a quem pedir, a presidência do Processo ou quem
  administra os acessos, e MUST NOT dizer que a pessoa nunca foi designada. Se houve designação revogada, MUST dizer quando.
- **FR-12256**: Contagem e palavra MUST concordar em número em toda tela desta feature e no resultado da exportação.
- **FR-12257**: As telas MUST servir a qualquer vínculo e MUST NOT supor matrícula (FR-3680 da `117`, com os termos vedados).

### H. O que não muda

- **FR-12258**: MUST NOT haver tabela, coluna, papel, permissão ou evento de trilha novo, nem mudança em quem alcança o quê.
- **FR-12259**: As consultas da página do Edital e da página da pessoa MUST NOT crescer com o número de pessoas (SC-1111 da
  `117`), e tudo MUST funcionar sem script e com o teclado.

### Diretrizes de texto e de tela

- **UX-3720** — **O que se faz vem primeiro.** A página abre no que falta exportar. O que já saiu e quem saiu ficam a um
  acionamento.
- **UX-3721** — **Quem saiu não se esconde.** O aviso está acima da relação e tem peso de aviso, em qualquer grupo.
- **UX-3722** — **Os sinais e a relação são os da `216`.** O setor e a comissão leem a mesma marca do mesmo jeito.
- **UX-3723** — **No estreito, só o que difere.** A linha vira bloco, com o nome, a razão, os documentos que não estão disponíveis
  e a ação.
- **UX-3724** — **A frase diz o que o GPS fez.** *Gerado* e *disponibilizado para download*; nunca *baixado*, *entregue* ou
  *recebido*.

### Key Entities

Nenhuma nova. A situação é derivada do registro da exportação, da definição, da designação, do desfecho e da renúncia à vaga.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-5920**: Em qualquer alcance, os grupos das aptas somam as pessoas aptas dele, e ninguém está em dois.
- **SC-5921**: Toda pessoa que esteve num pacote e não está apta aparece ao setor que a alcança, na página e, por 60 dias, em
  "Minhas atividades"; e a nenhum outro.
- **SC-5922**: Com 40 pessoas a exportar e cinco documentos, a 1280 px, a página tem menos de 4.000 px, contra 16.246, e o botão
  está acima da relação.
- **SC-5923**: Exportar só as pessoas novas leva três acionamentos a partir do Edital, sem marcar ninguém.
- **SC-5924**: Os cinco documentos de uma pessoa se leem sem sair da página dela.
- **SC-5925**: A contagem da atividade, a da lista de Editais e a do grupo *a exportar* são a mesma, para cada designação.
- **SC-5926**: Definir e designar pela primeira vez é uma gravação e um motivo.
- **SC-5927**: A 1280 e a 375 px, nenhuma tela desta feature rola na horizontal.
- **SC-5928**: A página do Edital e a da pessoa fazem o mesmo número de consultas com 5 e com 45 aptas.
- **SC-5929** *(com pessoas)*: três de três pessoas de um setor real dizem, sem ajuda e em até um minuto cada, quem é novo, quem
  saiu e onde está o Requerimento de Matrícula.

---

## Decisões

Origem comum: o usuário aprovou as recomendações da auditoria em 24/12/2026, ao mandar corrigir todas. Cada decisão diz o item
de que veio. As **propostas** são escolhas desta spec onde a auditoria não decidiu.

### D-001 — Quatro situações, derivadas, sem estado gravado (R1, R7)

A auditoria pediu três. A quarta, *sem documento a exportar*, só aparece quando há alguém: sem ela, a contagem *a exportar*
incluiria quem não tem o que exportar e não bateria com a atividade. **Proposta** na parte da quarta.

### D-002 — O que falta sair se mede por documento, e não por versão da definição (R5)

Revê a pergunta P-2 da `153`, que contava como disponibilizada quem esteve em algum pacote, *"em qualquer versão da definição e
em qualquer chamada"*. A objeção de lá era o ruído: cada versão nova reabriria todas as pessoas. Medir pelo documento que não
saiu tira o ruído: só volta quem tem algo que o setor não tem. A versão que retira documento, ou que acrescenta um que a pessoa
não apresentou, não reabre ninguém. **Proposta** na parte que vai além da definição: o documento de uma chamada nova também
conta, porque é outro arquivo.

### D-003 — A atividade de quem saiu dura 60 dias (R1)

**Proposta.** Nada se grava, e por isso não há como dizer *"já vi"*. Sem prazo, a linha ficaria para sempre em "Requerem sua
ação", e uma atividade que nunca sai ensina a ignorar as outras. Sessenta dias cobrem as férias de janeiro. A relação na página
do Edital não tem prazo, e a lista de Editais continua a contá-la.

### D-004 — A busca vai no corpo do envio, e não no endereço (R7)

A `216` pôs o nome procurado no endereço, para a comissão. A `117` veda dado pessoal nos endereços do setor, porque eles vão
para o registro do servidor. Esta spec segue a `117`: a busca não sobrevive à recarga, e em troca nenhum nome fica em log.
**Proposta.**

### D-005 — Sem páginas (R7)

A `216` mostra 25 pessoas por vez. Aqui se marca quem exportar, e trocar de página perderia as marcas. Quarenta linhas cabem em
menos de 4.000 px. **Proposta.**

### D-006 — Todas do grupo é uma seleção feita pelo servidor (R7)

O registro só admite três alcances, e criar um quarto pediria migration numa tabela append-only. O grupo é resolvido no
servidor, no instante do envio, e segue como *pessoas selecionadas*. Quando é a população inteira, segue como *todos os
aptos*, que é o que o histórico diz hoje.

### D-007 — A volta depois do download usa um cookie sem dado pessoal (R8)

A resposta do download é o arquivo, e o navegador não sai da página. O servidor devolve, junto do arquivo, um cookie de um
minuto com o identificador do pacote; a página que pediu o reconhece e volta à lista. As alternativas eram guardar o pacote, que
a `117` veda, ou montá-lo na memória do navegador, que não serve a 400 MB. **Proposta.**

### D-008 — O gesto único só na primeira vez (R12)

Depois que uma das partes existe, a pergunta muda: trocar quem recebe não é rever os documentos. **Proposta** na condição; o
gesto e o atalho vieram da auditoria.

### D-009 — A Conclusão começa com a primeira pessoa apta (R14)

Revê a decisão da `153` de não mexer no andamento da Conclusão. O receio de lá era a fase *Concluída* de um Edital encerrado
voltar a *Em curso*: isso continua vedado, porque o encerrado continua *Concluída*. O que muda é o Edital publicado com gente
apta, que dizia *Ainda não começou* ao lado de uma ação da própria presidência.

### D-010 — O histórico mostra o pacote misto pela metade que é da pessoa (R4)

Esconder o pacote inteiro é o que produzia a contradição entre *Última exportação* e *Nenhum pacote foi gerado*. Mostrá-lo sem
as outras pessoas e sem o total delas diz a verdade sem expor ninguém.

### D-011 — Entrar em "Minhas atividades" depende do trabalho, e não do papel (R10)

Quem acumula papéis e não tem nada a exportar continua caindo na lista de Processos.

---

## Specs revistas

Com a redação anterior preservada em cada uma:

| Spec | O que muda |
|---|---|
| `117` | FR-3676 (*Convocada em* no lugar da chamada; a página da pessoa), FR-3679 (o histórico por Perfil, FR-12220), FR-3681 (a busca e os grupos) |
| `153` | FR-6102 e a resposta P-2 (FR-12207); FR-6108 e FR-6111 (a contagem da pessoa designada, FR-12240); FR-6122 e a decisão sobre o andamento da Conclusão (FR-12253) |
| `136` | FR-4714 (FR-12253) |
| `196` | FR-9820 (as atividades do setor, FR-12240 e FR-12242) |

## Dependências

- **`216`**, na `main`: os sinais e a folha do quadro.
- **`157`**, na `main`: o leitor de documentos.
- **`219` e `220`**, em paralelo: nenhum arquivo em comum além de `formalizacao/application/exportar.py`, em que esta spec muda só
  a frase do resultado.
- **`221`**, depois: o Requerimento entra como mais um item da matriz e da página da pessoa.

## Propostas à espera de confirmação

| # | O que se escolheu | Onde |
|---|---|---|
| 1 | A atividade de quem deixou de ser apto dura 60 dias; a relação na página, sempre | D-003 |
| 2 | Documento novo de uma chamada nova também devolve a pessoa a *a exportar* | D-002 |
| 3 | A busca não fica no endereço, e some ao recarregar | D-004 |
| 4 | A lista não tem páginas | D-005 |
| 5 | O gesto único aparece só enquanto nada foi definido nem designado | D-008 |
