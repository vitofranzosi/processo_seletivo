# Feature Specification: Tratamento institucional de CPF coincidente

**Feature Branch**: `feat/182-cpf-coincidente-comissao`

**Created**: 2026-11-24

**Status**: Especificada a partir das decisões do usuário e do estudo de 17/11; pronta para planejamento.

**Input**: Manter o acesso facilitado por código enviado ao e-mail, sem Gov.br e sem conta única por
CPF, mas detectar inscrições enviadas por identidades diferentes com o mesmo CPF no Edital. Usar a
data de nascimento já capturada pela `180`; solicitar documento oficial de identificação quando o
Edital ainda não o exigir; permitir que a comissão instrua e decida cedo, antes da publicação da
relação de inscrições; preservar todos os envios; considerar a última inscrição efetiva quando ficar
comprovado que se trata da mesma pessoa; comunicar e admitir revisão; e impedir que casos pendentes
produzam vantagem em processos com ou sem sorteio.

> **Identificadores definidos.** Esta spec define **FR-8400 a FR-8474**, **SC-2940 a SC-2950** e
> **UX-1040 a UX-1045**. A `180` ocupa a faixa iniciada em FR-8300 e a `181`, a iniciada em FR-8350.

## Por que esta feature existe

O candidato entra no portal provando o controle de um e-mail. Nome, CPF e data de nascimento são
declarados e congelados na Inscrição, mas não provam que duas identidades de acesso pertencem à
mesma pessoa. Esse desenho reduz a fricção e protege o titular contra a reserva maliciosa de seu CPF;
ele deve permanecer.

Hoje, duas identidades podem enviar inscrições com o mesmo CPF. A aceitação é intencional, mas a
consulta administrativa apenas assinala a coincidência. Sem um caso institucional, a mesma pessoa
pode obter números distintos em sorteio, avaliações independentes, posições múltiplas em
classificação, recursos ou convocações, ou contornar o teto de inscrições entre Perfis.

Esta feature transforma a coincidência em pendência administrativa. CPF coincidente abre uma
análise, nunca decide sozinho. A comissão consulta manualmente o canal oficial da Receita Federal,
examina as evidências legitimamente disponíveis e registra uma decisão motivada. O sistema aplica
somente os efeitos objetivos previamente publicados no Edital, sem apagar Inscrição, alterar CPF,
fundir contas ou declarar fraude automaticamente.

### Relação com a data de nascimento já existente

A spec `180-data-de-nascimento-no-cadastro` já determina que nome, CPF e data de nascimento sejam
informados juntos em "Seus dados", que o envio seja recusado sem a data e que os três valores sejam
congelados na Inscrição. Esta feature **não cria outro campo, tela ou migration para nascimento**.
Ela usa o valor congelado na Inscrição para a conferência excepcional e preserva todas as proibições
da `180`: nascimento não autentica, não recupera acesso e não aparece em área pública.

### Vocabulário

- **Identidade de acesso**: sujeito autenticado pelo controle de um ou mais e-mails verificados e
  titular histórico das próprias inscrições.
- **Caso de CPF coincidente**: pendência administrativa de um Edital aberta porque inscrições
  enviadas por identidades de acesso diferentes declaram o mesmo CPF normalizado. É um sinal, não
  uma conclusão sobre identidade civil.
- **Inscrição efetiva**: inscrição enviada apta a produzir efeitos posteriores depois das decisões
  vigentes. Não significa habilitada, deferida, classificada ou contemplada.
- **Inscrição substituída por envio posterior**: inscrição enviada e preservada que deixa de gerar
  participação independente porque a comissão reconheceu a mesma pessoa e a regra publicada fez
  prevalecer envio posterior.
- **Evidência de identificação**: documento privado apresentado ou já exigido pelo Edital e usado
  apenas para instruir o caso.
- **Manifestação**: resposta do candidato recebida pelo e-mail institucional do Processo Seletivo e
  registrada pela comissão no caso.

### Escopo desta entrega

Esta feature cobre a regra publicada para Editais novos, a detecção concorrente, a solicitação
condicional de evidência, a fila e o dossiê da comissão, a consulta manual à Receita, decisão,
comunicação e revisão, a projeção única de inscrições efetivas, os gates de publicação e de todas as
cadeias de vantagem, além da preservação histórica e do descarte autorizado dos bytes da evidência.

Não cria identidade civil única, não associa contas, não recupera e-mail antigo, não consolida o
histórico do candidato e não integra Gov.br ou Receita Federal.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — O candidato envia sem ser bloqueado por CPF alheio (Priority: P1)

Depois de provar o e-mail, o candidato informa nome, CPF e data de nascimento no fluxo já existente.
Se outra identidade já enviou inscrição com o mesmo CPF naquele Edital, o envio continua aceito e o
protocolo é emitido. O portal oferece, sem expor a outra identidade, o envio de documento de
identificação quando nenhuma evidência adequada já existir naquela inscrição.

O documento ajuda a comissão, mas sua ausência não desfaz nem impede o envio. Se o Edital já exige
documento adequado de todos os candidatos, o mesmo arquivo é aproveitado e não se pede uma segunda
cópia.

**Why this priority**: preserva a proteção da FR-064 da `010` e impede que a feature crie reserva de
CPF ou negação de serviço contra o titular legítimo.

**Independent Test**: uma identidade envia primeiro usando o CPF de outra; a titular entra por outro
e-mail, envia a própria inscrição sem documento e recebe protocolo. Nenhuma delas vê dados da outra.

**Acceptance Scenarios**:

1. **Given** uma inscrição enviada por outra identidade com o mesmo CPF no Edital, **When** o
   candidato envia a sua, **Then** o envio é aceito, o protocolo é emitido e um único caso passa a
   abranger as inscrições coincidentes.
2. **Given** que o Edital já exige documento classificado como identificação adequada, **When** a
   coincidência é detectada, **Then** o caso referencia esse documento e não solicita outra cópia.
3. **Given** que não há evidência aproveitável, **When** o candidato não envia o documento no fluxo,
   **Then** a Inscrição permanece enviada e a ação pendente aparece na própria área, com prazo.
4. **Given** duas submissões simultâneas do mesmo CPF por identidades distintas, **When** ambas
   terminam, **Then** há um só caso e nenhuma solicitação individual é duplicada.

---

### User Story 2 — A comissão instrui e decide o caso antes dos atos seguintes (Priority: P1)

A comissão encontra os casos numa fila do Edital, priorizados pelo marco que pode publicar ou
conceder vantagem. No dossiê, vê as inscrições alcançadas, os dados civis necessários, os documentos
de cada identidade, a entrega dos avisos, manifestações e prazo. Consulta manualmente o canal oficial
da Receita Federal com CPF e nascimento e registra o resultado e a evidência sem automatizar a
consulta.

A comissão classifica separadamente a relação entre as identidades e a situação do CPF declarado.
Antes de confirmar, vê o alcance e o efeito derivado em cada Inscrição. A falta de resposta ou de
novo documento não impede a decisão com as evidências legitimamente disponíveis; o silêncio nunca é
tratado como confissão.

A ausência inicial de comissão ou presidência não impede a publicação do Edital. Enquanto não houver
presidência ativa, os casos ficam atribuídos ao Gestor da unidade, que pode instruir, decidir e revisar;
constituída a presidência, os novos casos e a lista pessoal passam a ela. A fila também é alcançável
pela navegação normal do Edital, sem depender de endereço digitado diretamente.

**Why this priority**: concretiza a FR-066 da `010` e impede que igualdade de CPF determine direitos.

**Independent Test**: abrir caso com três identidades, evidência já exigida para uma, novo arquivo
para outra e nenhuma resposta da terceira; registrar consulta, manifestação e decisão; conferir a
prévia dos efeitos e a trilha completa.

**Acceptance Scenarios**:

1. **Given** pessoa sem capacidade específica ou fora do escopo do Edital, **When** tenta abrir caso
   ou arquivo, **Then** nenhum dado nem existência do objeto é revelado.
2. **Given** evidência de que as identidades pertencem à mesma pessoa, **When** a comissão confirma a
   decisão, **Then** a última Inscrição segundo a ordem publicada fica efetiva no recorte aplicável e
   as anteriores ficam substituídas por envio posterior.
3. **Given** prazo encerrado sem manifestação, **When** a comissão decide com a consulta oficial e as
   evidências disponíveis, **Then** a decisão é válida, motivada e revisável, sem usar o silêncio como
   fundamento.
4. **Given** evidência de pessoas distintas, CPF informado incorretamente ou possível uso indevido,
   **When** a comissão decide, **Then** registra separadamente a relação entre as identidades, a
   situação do CPF e a compatibilidade da identificação, preserva os valores enviados e não funde
   identidades nem declara fraude automaticamente.
5. **Given** pessoas distintas que declararam o mesmo CPF, **When** a comissão confirma qual grupo é
   compatível com a identificação oficial, **Then** somente as inscrições desse grupo podem produzir
   efeitos posteriores e as inscrições dos grupos incompatíveis ficam sem efeito por
   incompatibilidade de identificação, sem serem apagadas ou apresentadas como fraude.
6. **Given** que a comissão ainda não consegue concluir qual grupo é compatível com o CPF, **When**
   tenta encerrar o caso, **Then** o sistema mantém o gate e não libera duas pessoas distintas para
   obter vantagem com o mesmo CPF.
7. **Given** Edital publicado sem comissão constituída, **When** nasce um caso, **Then** ele aparece
   em “Minhas atividades” do Gestor, que consegue abrir a fila e praticar os mesmos atos de gestão.
8. **Given** Processo com presidência ativa, **When** nasce um caso, **Then** a presidência o encontra
   em “Minhas atividades” e recebe aviso operacional neutro; o Gestor mantém acesso pelo Edital.

---

### User Story 3 — Nenhum caso pendente produz vantagem independente (Priority: P1)

Antes de qualquer publicação das inscrições ou operação que possa criar trajetórias independentes,
o sistema verifica se o recorte contém caso sem decisão definitiva. Se contiver, recusa a operação,
diz quantos casos faltam e conduz a comissão à fila. A opcionalidade da publicação das inscrições
não permite contornar o gate: avaliação, sorteio, classificação e convocação também o aplicam.

Depois da decisão, todos os consumidores usam a mesma definição de Inscrição efetiva. A regra
mantém uma Inscrição por Perfil para a mesma pessoa e aplica, quando publicado, o teto total de
inscrições do Edital entre Perfis.

**Why this priority**: elimina vantagem duplicada tanto em sorteios quanto em processos de prova,
análise documental, avaliação ou classificação.

**Independent Test**: sem publicar relação de recebidas, tentar distribuir, avaliar, sortear,
classificar e convocar recorte com caso pendente; todas as entradas de efeito são recusadas. Depois
da decisão, todas usam o mesmo conjunto.

**Acceptance Scenarios**:

1. **Given** caso pendente, **When** alguém tenta confirmar a relação de recebidas, o preliminar ou a
   homologação, **Then** a publicação é recusada e nenhuma prévia obsoleta pode ser confirmada.
2. **Given** que a publicação das inscrições é opcional, **When** a comissão tenta seguir para um
   consumidor posterior, **Then** o mesmo gate é aplicado.
3. **Given** mesma pessoa em Perfis diferentes e teto de duas inscrições por candidato, **When** há
   três vencedoras de Perfil, **Then** somente as duas mais recentes permanecem efetivas.
4. **Given** um sorteio e uma seleção por avaliação, **When** o conjunto de participantes é formado,
   **Then** a pessoa reconhecida não recebe participação duplicada no mesmo Perfil nem ultrapassa o
   teto publicado do Edital.

---

### User Story 4 — O candidato é avisado e pode pedir revisão (Priority: P2)

Cada identidade envolvida recebe aviso neutro no e-mail verificado e encontra a ação na própria
área. A manifestação e a revisão usam o e-mail institucional publicado pelo Processo Seletivo; a
comissão registra o recebimento no caso. Depois da decisão, cada candidato recebe apenas o próprio
efeito, o fundamento que pode conhecer, o prazo e o canal de revisão.

Falha de entrega fica visível à comissão e permite reenvio, mas não estende prazo nem reabre o caso
automaticamente. A área autenticada permanece a fonte da pendência.

**Why this priority**: assegura contraditório sem converter e-mail em credencial ou tornar a
indisponibilidade do correio uma trava indefinida.

**Independent Test**: falhar o aviso de uma identidade, registrar manifestação da outra, decidir,
pedir revisão no prazo e conferir que a nova decisão sucede a anterior.

**Acceptance Scenarios**:

1. **Given** abertura do caso, **When** avisos são preparados, **Then** cada mensagem fala apenas em
   ação necessária para a própria inscrição e orienta o acesso normal por código.
2. **Given** falha de entrega, **When** a comissão abre o caso, **Then** vê a falha e pode reenviar,
   sem dado sensível em log e sem suspensão automática do Edital.
3. **Given** pedido tempestivo, **When** a comissão registra e decide a revisão, **Then** a decisão
   anterior permanece íntegra e a nova declara o que confirma ou sucede.
4. **Given** prazo encerrado sem manifestação, **When** a decisão se torna definitiva, **Then** ela
   continua aplicável e o silêncio não aparece como fundamento de identidade ou fraude.

---

### User Story 5 — Publicações e história continuam reproduzíveis (Priority: P2)

A relação de recebidas continua contendo toda Inscrição enviada, inclusive as substituídas.
Publicações posteriores e consumidores aplicam a decisão vigente. Revisão que altere efeito já
publicado exige ato sucessor motivado; nenhum documento, envio ou decisão anterior é reescrito.

**Why this priority**: mantém a integridade normativa e a compatibilidade com a spec `148`.

**Independent Test**: decidir, publicar recebidas, revisar a decisão e publicar o sucessor;
conferir que universos e documentos anteriores continuam reproduzíveis.

**Acceptance Scenarios**:

1. **Given** Inscrição substituída, **When** a relação de recebidas é publicada, **Then** ela continua
   constando como recebida, sem CPF ou explicação sensível.
2. **Given** decisão antes do preliminar ou homologação, **When** o ato é composto, **Then** a
   substituída não exige avaliação própria nem aparece como homologada independente.
3. **Given** revisão depois de publicação, **When** o novo efeito é confirmado, **Then** o sistema
   exige correção ou sucessão dos atos alcançados e conserva os anteriores consultáveis.

### Edge Cases

- Rascunhos com CPF coincidente não abrem caso nem impõem obrigação a outra identidade.
- Um caso pode envolver mais de duas identidades e inscrições em vários Perfis do mesmo Edital.
- A mesma identidade pode ter várias inscrições legítimas em Perfis distintos dentro do teto.
- Documento oficial sem CPF pode ser combinado com comprovante separado; isso não causa recusa
  automática da Inscrição.
- Documento vencido, legível e suficiente pode instruir a identidade, sem relaxar validade exigida
  para outra finalidade do Edital.
- Arquivo ilegível, incompleto, ativo, excessivo ou de tipo não aceito pode ser reenviado no prazo.
- Indisponibilidade da Receita mantém o caso pendente e aciona contingência operacional; o sistema
  não automatiza nem contorna captcha.
- Prévia aberta antes de nova Inscrição, evidência, manifestação ou decisão fica obsoleta.
- Decisões concorrentes e nova identidade adicionada durante análise não podem produzir duas
  decisões vigentes nem perder integrante do caso.
- Suspeita de uso indevido não equivale a fraude comprovada e não autoriza acesso cruzado.
- Se a evidência continuar inconclusiva, a comissão registra a limitação e decide motivadamente o
  efeito administrativo antes do marco; o sistema não escolhe pelo CPF nem pelo silêncio.

## Requirements *(mandatory)*

### Functional Requirements

#### Regra publicada e dados já congelados

- **FR-8400**: A feature DEVE alcançar somente Edital novo cuja versão ainda não publicada declare,
  de forma estruturada, o tratamento de CPF coincidente, a coleta condicional de evidência, a regra
  da última Inscrição, o efeito da ausência de manifestação, os prazos e o canal de revisão.
  > **Emendado pela `193` (FR-9500, FR-9510, 16/12/2026):** todo Edital segue o tratamento, sem
  > declaração, opção ou campo; a regra deixa de ser declarada e publicada, e o Edital publicado
  > antes, com ou sem ela, entra no fluxo.
- **FR-8401**: Edital já publicado sem essa regra NÃO DEVE recebê-la automaticamente. Eventual adoção
  futura exige Retificação expressa e fica fora desta entrega.
  > **Emendado pela `193` (FR-9500, FR-9510, FR-9511, 16/12/2026):** o Edital já publicado entra no
  > tratamento sem Retificação; as coincidências enviadas antes viram casos pelo comando
  > `abrir_casos_de_cpf_coincidente`, sem aviso retroativo ao candidato cujo período de inscrições
  > terminou.
- **FR-8402**: A feature DEVE usar nome, CPF e data de nascimento congelados na Inscrição conforme a
  `180`; NÃO DEVE criar segunda captura, duplicar os campos ou preencher retroativamente Inscrição
  anterior.
- **FR-8403**: Data de nascimento NÃO DEVE autenticar, recuperar acesso, vincular contas ou decidir
  titularidade; as proibições das FR-8310 e FR-8311 da `180` permanecem integrais.
- **FR-8404**: O Edital DEVE publicar quais documentos instruem a coincidência, inclusive documento
  oficial com foto e comprovante separado de CPF quando necessário.
  > **Emendado pela `193` (FR-9503, FR-9506, 16/12/2026):** o Edital deixa de publicar a regra; a
  > finalidade de identificação dos documentos exigidos (FR-8421) continua dizendo o que instrui o
  > caso.
- **FR-8405**: O prazo de apresentação e revisão DEVE ter término explícito na zona institucional e
  constar da versão publicada. Nenhum prazo fixo em código pode substituí-lo.
  > **Emendado pela `193` (FR-9520, FR-9530, 16/12/2026):** o prazo de apresentação é o fim do
  > período de inscrições da versão vigente, e não há prazo de revisão. Os Eventos de evidência e de
  > revisão saem do Cronograma.
- **FR-8406**: A ausência de comissão constituída ou de presidência ativa NÃO DEVE impedir elaboração,
  homologação ou publicação do Edital. Caso que surja nesse estado DEVE ser atribuído ao Gestor do
  escopo até que exista presidência, sem afrouxar nenhum gate sobre vantagem posterior.

#### Detecção e caso

- **FR-8410**: Inscrições enviadas por identidades diferentes com o mesmo CPF normalizado no mesmo
  Edital DEVEM abrir ou atualizar um único Caso de CPF coincidente, inclusive entre Perfis.
- **FR-8411**: Rascunho NÃO DEVE abrir caso. O caso nasce somente depois da segunda Inscrição
  coincidente enviada.
- **FR-8412**: A coincidência NÃO DEVE recusar, atrasar ou desfazer o envio, exigir evidência como
  precondição do protocolo, reservar CPF, associar identidades ou conceder acesso cruzado.
- **FR-8413**: A restrição de uma Inscrição por identidade, Edital e Perfil da FR-062 da `010` DEVE
  permanecer intacta.
- **FR-8414**: A abertura e a atualização DEVEM ser idempotentes e consistentes sob submissões
  concorrentes, com um caso por CPF normalizado e Edital e todas as inscrições comprometidas.
- **FR-8415**: Nova Inscrição, evidência, manifestação ou decisão que altere o caso DEVE invalidar
  prévia ainda não confirmada de publicação ou operação consumidora.
  > **Emendado pela `190` (FR-9226, 15/12/2026):** o **cancelamento** de inscrição do caso pela
  > titular também altera o caso: a revisão sobe, e a prévia ainda não confirmada deixa de valer.
- **FR-8416**: O caso DEVE ter ciclo de vida explícito, distinguindo detecção, evidência, análise,
  manifestação, decisão, revisão e definitividade sem apagar a história.
  > **Emendado pela `190` (FR-9226, 15/12/2026):** o ciclo ganha o estado derivado
  > **dissolvido**: o caso cujo universo vigente ficou com menos de duas identidades de acesso, por
  > cancelamento. Não é gravado, não gera pendência e não apaga a história do caso.
  > **Emendado pela `193` (FR-9530, 16/12/2026):** a definitividade por fim de prazo sai: a decisão
  > que cobre o universo vale na confirmação, e o estado *definitivo* deixa de existir — decidido é
  > terminal até nova integrante, cancelamento ou pedido de revisão registrado.

#### Solicitação e evidências

- **FR-8420**: Cada identidade do caso sem evidência aproveitável DEVE receber solicitação própria,
  inclusive as identidades das inscrições anteriores.
- **FR-8421**: Documento já exigido pela versão aceita do Edital DEVE ser reaproveitado somente
  quando estiver classificado como evidência adequada de identificação.
- **FR-8422**: Sem documento aproveitável, a identidade DEVE poder enviá-lo pela própria Área do
  Candidato, durante o fluxo da Inscrição ou depois do protocolo, sempre após autenticação normal.
  > **Emendado pela `193` (FR-9520, FR-9522, 16/12/2026):** o envio depois do protocolo fica
  > limitado ao período de inscrições; encerrado o período, por término ou cancelamento, o servidor
  > o recusa por qualquer caminho.
- **FR-8423**: A ausência do arquivo NÃO DEVE invalidar a Inscrição nem impedir a comissão de decidir
  com as evidências disponíveis.
- **FR-8424**: O envio posterior DEVE instruir o caso sem alterar Inscrição, versão aceita,
  protocolo, CPF, nascimento ou fatos congelados.
- **FR-8425**: A Área do Candidato DEVE mostrar situação, prazo, arquivos recebidos e comprovante
  somente à identidade titular da solicitação.
- **FR-8426**: Arquivos DEVEM ter tipo, tamanho, conteúdo e integridade validados; nome e endereço
  público NÃO DEVEM revelar identidade ou CPF; conteúdo ativo NÃO DEVE ser executado.
- **FR-8427**: Evidências DEVEM permanecer em armazenamento privado. Toda visualização ou cópia DEVE
  conferir capacidade e escopo e registrar finalidade, sem copiar conteúdo para auditoria.
- **FR-8428**: O descarte autorizado dos bytes DEVE seguir a política institucional aplicável e
  preservar metadados, hash, decisão e trilha suficientes para provar o ato.
  > **Emendado pela `193` (FR-9560, FR-9561, 16/12/2026):** os arquivos seguem a mesma guarda dos
  > demais documentos da inscrição, sem prazo próprio, e o descarte próprio do tratamento deixa de
  > existir; as eliminações já feitas permanecem registradas.

#### Análise e decisão institucional

- **FR-8430**: A comissão DEVE ter fila própria por Edital, com quantidade, prazo, proximidade do
  primeiro marco, estado, falhas de aviso e ações necessárias. Caso aberto DEVE aparecer em “Minhas
  atividades” da presidência e a fila DEVE ter caminho na navegação normal do Edital, sem exigir URL
  direta. Caso já decidido que apenas aguarda o prazo de revisão DEVE aparecer em “Em espera”, sem
  ser contado como ação imediata; manifestação de revisão posterior DEVE devolvê-lo a “Para fazer
  agora”.
  > **Emendado pela `193` (FR-9533, 16/12/2026):** o "Em espera" do prazo de revisão sai: o caso
  > decidido é resolvido, e o pedido de revisão registrado o devolve a "Para fazer agora".
- **FR-8431**: Analisar evidências, decidir e revisar DEVEM exigir capacidades explícitas, negadas por
  padrão e verificadas no escopo do Processo e Edital. Permissão de publicar, sozinha, não concede
  acesso. O Gestor com capacidade de gerir comissões PODE praticar esses atos e, sem presidência ativa,
  DEVE receber o caso em sua lista pessoal como contingência institucional.
- **FR-8432**: A consulta à Receita Federal DEVE ser manual no canal oficial. O sistema NÃO DEVE
  automatizar consulta, contornar captcha nem tratar comprovante cadastral como prova de controle do
  e-mail.
- **FR-8433**: O caso DEVE registrar quem consultou, quando, resultado cadastral, referência de
  autenticidade e evidência considerada, sem repetir CPF completo em logs ou auditoria.
- **FR-8434**: A conclusão DEVE separar três eixos: relação entre identidades — mesma pessoa, pessoas
  distintas ou inconclusiva durante instrução —; situação do CPF — confirmado, incorreto,
  contestado, possível uso indevido ou inconclusivo —; e compatibilidade da identificação com o CPF
  oficial — compatível ou incompatível.
- **FR-8435**: Possível uso indevido DEVE permanecer suspeita até apuração competente; não pode ser
  apresentado como fraude nem produzir punição automática. Impedir vantagem de uma Inscrição cuja
  identificação foi julgada incompatível NÃO constitui conclusão de fraude e DEVE usar fundamento
  administrativo próprio.
- **FR-8436**: Antes de confirmar, a comissão DEVE ver todas as inscrições alcançadas, a ordem total,
  conclusão, fundamento e efeito derivado. Confirmação com versão obsoleta DEVE ser recusada.
- **FR-8437**: A decisão DEVE registrar ator, instante, motivo, evidências, limitações, alcance, regra
  publicada e efeitos. Decisão confirmada NÃO PODE ser alterada nem excluída.
- **FR-8438**: Falta de manifestação ou novo documento NÃO DEVE impedir a decisão, mas silêncio NÃO
  PODE ser registrado como admissão de identidade, erro ou uso indevido.
- **FR-8439**: Conclusão inconclusiva NÃO DEVE liberar vantagem. A comissão DEVE registrar decisão
  administrativa motivada sobre a compatibilidade antes do marco; enquanto não o fizer, o caso
  permanece pendente e o sistema não a completa automaticamente.

#### Efeito sobre as inscrições

- **FR-8440**: Confirmada a mesma pessoa, a Inscrição mais recente segundo a ordem total DEVE ser a
  efetiva dentro de cada Perfil, e cada anterior DEVE receber o efeito "substituída por envio
  posterior".
- **FR-8441**: A ordem total DEVE usar primeiro o instante confirmado de envio e, no empate, um
  identificador estável e único. A comissão NÃO DEVE escolher o desempate.
- **FR-8442**: Inscrição substituída DEVE permanecer enviada, pertencer à identidade original,
  constar do histórico e da relação de recebidas e conservar comprovante e conteúdo.
- **FR-8443**: Quando o Edital publicar teto `N` de inscrições por candidato, a decisão de mesma
  pessoa DEVE aplicar o teto ao conjunto reconhecido: depois da unicidade por Perfil, permanecem
  efetivas as `N` mais recentes no Edital.
- **FR-8444**: Sem teto, a mesma pessoa PODE manter uma Inscrição efetiva por Perfil, conforme a
  Constituição, sem que a coincidência crie limite entre Perfis.
- **FR-8445**: CPF incorreto DEVE preservar o valor enviado e registrar separadamente a
  compatibilidade reconhecida, evidência, alcance e efeito. A decisão NÃO PODE reescrever
  identidade ou Inscrição, nem persistir outro número de CPF como correção implícita.
- **FR-8446**: A decisão NÃO DEVE associar e-mails, fundir identidades, transferir Inscrição,
  consolidar histórico ou ampliar autorização do candidato.
- **FR-8447**: Em um Caso, no máximo um grupo de pessoa PODE ser declarado compatível com o CPF.
  Todas as identidades agrupadas como a mesma pessoa DEVEM receber a mesma compatibilidade. A
  confirmação DEVE recusar conclusões contraditórias ou mais de um grupo compatível.
- **FR-8448**: Toda Inscrição de identidade incompatível DEVE receber o efeito “sem efeito por
  incompatibilidade de identificação”, permanecer enviada e preservar protocolo, conteúdo,
  documentos, histórico e direito de revisão. Ela NÃO PODE participar de avaliação, sorteio,
  classificação, resultado, ocupação ou convocação.
- **FR-8449**: Situação “confirmado” DEVE exigir identificação compatível; “informado
  incorretamente” e “possível uso indevido” DEVEM exigir identificação incompatível. Situações
  contestada ou inconclusiva somente PODEM encerrar o caso quando acompanhadas de decisão
  administrativa explícita de compatibilidade, com fundamento e revisão.

#### Gates e consumidores

- **FR-8450**: Caso sem decisão definitiva no recorte DEVE impedir confirmação da relação de
  recebidas, preliminar e homologação, informando quantidade e caminho para a fila sem CPF em texto
  ou URL.
- **FR-8451**: Independentemente de publicação das inscrições, o mesmo gate DEVE anteceder
  habilitação, congelamento de relação, distribuição, avaliação, resultado, classificação, sorteio,
  recurso dependente de resultado, ocupação e convocação.
  > **Emendado pela `193` (FR-9540, FR-9541, 16/12/2026):** o gate passa a exigir também o período
  > de inscrições encerrado, e a recusa diz qual das duas condições falta.
- **FR-8452**: Toda leitura que produza vantagem DEVE consumir uma única definição vigente de
  Inscrição efetiva. Nenhum módulo pode reinterpretar CPF, decisão ou ordem.
- **FR-8453**: A recusa DEVE identificar recorte e quantidade de casos. Recorte separável sem caso
  PODE continuar quando isso não alterar o universo do ato coletivo.
- **FR-8454**: Resolver o caso DEVE liberar o gate somente para a versão da decisão conferida. Nova
  revisão ou integrante torna o recorte instável novamente.
- **FR-8455**: A relação de recebidas da `148` DEVE conter todas as inscrições enviadas, inclusive as
  substituídas.
- **FR-8456**: Em preliminar e homologação, substituída NÃO DEVE exigir Resultado de Etapa próprio
  nem aparecer homologada independentemente; a publicação DEVE contar a situação sem expor CPF ou
  outra identidade.
- **FR-8457**: Decisão revista depois de ato publicado DEVE exigir ato sucessor ou correção motivada
  em cada cadeia afetada. Ato e documento anteriores NÃO PODEM ser alterados.

#### Comunicação, manifestação e revisão

- **FR-8460**: Abertura e decisão DEVEM preparar aviso individual para cada identidade, usando
  somente seus e-mails verificados.
- **FR-8460a**: A abertura DEVE enviar aviso operacional neutro à presidência ativa e à caixa
  institucional publicada. Sem presidência ativa, DEVE avisar os Gestores vigentes do escopo e a
  caixa institucional. O aviso NÃO DEVE conter CPF, nome, nascimento, e-mail de candidato, Perfil,
  protocolo, documento ou endereço direto do caso; falha de correio NÃO PODE desfazer o envio nem
  alterar prazo, atribuição ou decisão.
  > **Emendado pela `193` (FR-9550, 16/12/2026):** sem caixa institucional: o aviso operacional vai
  > à presidência ativa ou, sem ela, aos Gestores vigentes do escopo.
  > **Emendado pela `227` (FR-12900, 26/12/2026):** a presidência com o acesso suspenso não conta: sem
  > outra, o aviso e o caso vão aos Gestores.
- **FR-8461**: Aviso e tela do candidato DEVEM ser neutros e NÃO DEVEM expor existência, quantidade,
  nome, e-mail, Perfil, protocolo, documento ou manifestação de outra identidade.
  > **Emendado pela `191` (FR-9300, FR-9301, 16/12/2026), por decisão do usuário:** a **tela** do
  > candidato passa a dizer que o CPF aparece em mais de uma inscrição enviada no Edital, feitas com
  > e-mails diferentes. A existência é a única informação admitida; quantidade, nome, e-mail, Perfil,
  > protocolo, documento, manifestação e situação da outra identidade continuam proibidos. O
  > **aviso** por e-mail continua neutro.
- **FR-8462**: O aviso DEVE orientar acesso normal, informar prazo e canal e NÃO DEVE carregar token,
  documento ou CPF completo.
  > **Emendado pela `193` (FR-9551, 16/12/2026):** o aviso orienta o contato pelo atendimento
  > informado no Edital e não cita prazo de revisão.
- **FR-8463**: Manifestação e revisão recebidas no e-mail institucional publicado DEVEM poder ser
  registradas com remetente, instante, resumo, anexos admitidos e responsável.
  > **Emendado pela `193` (FR-9550, FR-9551, 16/12/2026):** não há e-mail institucional publicado
  > pelo tratamento; a manifestação e o pedido de revisão chegam pelo atendimento informado no
  > Edital e continuam registráveis.
- **FR-8464**: Falha de entrega DEVE ficar visível e permitir reenvio idempotente. Ela NÃO DEVE
  prorrogar prazo, anular decisão ou bloquear todo o Edital automaticamente.
- **FR-8465**: Pedido tempestivo DEVE levar a revisão e impedir novo ato dependente no recorte até a
  decisão; pedido tardio DEVE ser registrado sem efeito suspensivo automático.
  > **Emendado pela `193` (FR-9531, 16/12/2026):** sem distinção entre pedido tempestivo e tardio:
  > todo pedido de revisão registrado depois da decisão vigente devolve o caso à pendência até a
  > decisão sucessora.
- **FR-8466**: Revisão DEVE produzir decisão sucessora que confirma ou altera a anterior, com motivo
  e efeitos explícitos; a anterior permanece íntegra.

#### Segurança, privacidade e auditoria

- **FR-8470**: Candidato, público e gestão sem capacidade ou escopo NÃO DEVEM consultar caso,
  evidência, manifestação ou efeito alheio, ainda que manipulem identificadores.
- **FR-8471**: Respostas externas NÃO DEVEM confirmar se CPF, nascimento, e-mail ou caso existem.
  Limites e mensagens DEVEM evitar enumeração e abuso sem distinguir estados sensíveis.
- **FR-8472**: Logs, métricas, avisos, filas e auditoria NÃO DEVEM expor CPF completo, data completa,
  conteúdo de documento, código de acesso ou endereço alheio.
- **FR-8473**: Abertura, estado, solicitação, envio, visualização, cópia, consulta cadastral,
  manifestação, decisão, revisão, gate e reenvio DEVEM ser auditáveis com correlação e sem conteúdo
  pessoal desnecessário.
- **FR-8474**: Operações mutáveis DEVEM resistir a requisição forjada, repetição, concorrência e
  versão obsoleta; repetição legítima NÃO DEVE duplicar decisão, solicitação ou aviso.

### Requisitos de experiência

- **UX-1040**: A confirmação deve começar por "Inscrição enviada" e separar a ação de identificação,
  para que o documento pendente não pareça falha do envio.
- **UX-1041**: "Minhas inscrições" deve mostrar ação, prazo, arquivo e comprovante sem mencionar
  coincidência, duplicidade ou outra pessoa.
  > **Emendado pela `191` (FR-9304, FR-9321, UX-1161, 16/12/2026):** a lista nomeia a ação
  > ("Confirme sua identidade") e pode dizer o motivo com o vocabulário da UX-1161 — "inscrição
  > feita com outro e-mail" —, ainda sem "coincidência", "duplicidade" ou "outra pessoa".
- **UX-1042**: A fila da comissão deve levar do impedimento ao caso em uma ação e ordenar primeiro o
  que se aproxima do próximo marco.
- **UX-1043**: A confirmação da decisão deve mostrar na mesma página cada Inscrição alcançada, ordem
  e efeito; paginação escondendo alcance não satisfaz a conferência.
- **UX-1044**: Termos públicos devem distinguir recebida, efetiva e substituída por envio posterior,
  sem chamar Inscrição preservada de apagada ou cancelada.
- **UX-1045**: Telas do candidato e comissão devem funcionar a 375 px, com teclado e leitor de tela,
  sem depender apenas de cor para estado ou urgência.

### Key Entities

- **Regra de CPF coincidente do Edital**: norma publicada que ativa a feature e congela finalidade,
  evidências, prazos, canal, ausência de resposta e efeitos.
- **Caso de CPF coincidente**: pendência por CPF normalizado dentro de um Edital, com estado, prazo,
  integrantes e versão; não representa pessoa consolidada.
- **Solicitação de evidência**: ação individual de uma identidade dentro do caso.
- **Evidência de identificação**: arquivo privado novo ou referência a documento já exigido.
- **Consulta cadastral**: registro da conferência manual no canal oficial.
- **Manifestação**: resposta recebida pelo canal institucional e registrada no caso.
- **Decisão sobre CPF coincidente**: ato imutável com conclusão, fundamento, alcance e efeitos;
  revisão cria sucessora.
- **Efeito da Inscrição**: projeção vigente que informa se continua efetiva ou foi substituída sem
  alterar seu estado histórico.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-2940**: Em 100% dos cenários com CPF usado por outra identidade, a nova Inscrição recebe
  protocolo mesmo sem novo documento.
- **SC-2941**: Em submissões concorrentes do mesmo CPF e Edital, um único caso contém todas as
  inscrições comprometidas e nenhuma solicitação é duplicada.
- **SC-2942**: Em todo caso decidido como mesma pessoa, todos os consumidores da FR-8451 produzem o
  mesmo conjunto de inscrições efetivas.
- **SC-2943**: Nenhuma publicação, avaliação, sorteio, classificação ou convocação confirma recorte
  com caso pendente ou revisão tempestiva aberta.
- **SC-2944**: A relação de recebidas reproduz todas as inscrições enviadas, enquanto fluxos
  posteriores não concedem efeito independente às substituídas.
- **SC-2945**: Em testes positivos e negativos por papel e Edital, toda leitura de evidência respeita
  capacidade e escopo; identificador manipulado não revela existência.
- **SC-2946**: Nenhum aviso, resposta, log ou evento da feature contém CPF completo, nascimento
  completo, documento ou dado de outra identidade.
- **SC-2947**: Com evidências disponíveis, pessoa treinada da comissão abre o caso, registra consulta,
  confere alcance e decide em até 5 minutos, sem planilha ou banco.
- **SC-2948**: Candidato localiza a ação, envia documento e obtém comprovante em até 3 minutos no
  celular; quatro de cinco pessoas entendem que a Inscrição já foi enviada.
- **SC-2949**: Decisões concorrentes, repetidas ou obsoletas não produzem duas decisões vigentes em
  nenhum cenário de teste no banco de produção.
- **SC-2950**: Depois de revisão, todos os atos anteriores continuam consultáveis e cada efeito novo
  aponta para a decisão e, quando aplicável, para o ato sucessor.

## Assumptions

- O sistema ainda não está em produção; a regra será oferecida apenas a Editais novos, sem migração
  de decisões nem ativação automática em Edital já publicado.
- A comissão dispõe de acesso legítimo ao canal oficial da Receita Federal; indisponibilidade é
  contingência operacional, não autorização para automação.
- O e-mail institucional do Processo pode ser publicado e operado pela comissão como canal de
  manifestação, revisão e redundância do aviso operacional da abertura.
- A política institucional de retenção aplicável às inscrições é autoridade para as evidências; a
  feature não inventa prazo legal nem autoriza produção sem essa política.
- A classificação de documento como evidência é estruturada; texto livre semelhante não autoriza
  reaproveitamento.
- A comissão decide a relação administrativa. O sistema aplica apenas efeitos objetivos ligados à
  conclusão e à regra publicada.

## Out of Scope

- Autenticação, assinatura ou identidade civil pelo Gov.br.
- Integração automática, consulta em lote ou contorno de captcha da Receita Federal.
- Uma conta por CPF, unicidade global ou CPF como credencial.
- Associação ou fusão de identidades, histórico consolidado e recuperação de e-mail antigo.
- Decisão automática de fraude, sanção ou comunicação automática a autoridade externa.
- Correção destrutiva do CPF, nascimento ou Inscrição enviada.
- Aplicação retroativa a Edital publicado sem a regra.
- Expurgo geral de dados pessoais; somente evidências desta feature seguem descarte próprio.

## Requisitos vigentes afetados

- A FR-064 da `010` permanece integral: coincidência nunca recusa o envio.
- A FR-065 da `010` passa de indicação visual a origem do Caso de CPF coincidente.
- A FR-066 da `010` é concretizada: a comissão decide os fatos e o sistema aplica efeito publicado.
- As FR-8300 a FR-8311 da `180` permanecem autoridades para captura, congelamento e proteção do
  nascimento; esta feature apenas o consome na instrução.
- O teto das FR-063 a FR-066 da `015`, hoje contado por identidade, ganha o efeito adicional da
  FR-8443 somente depois de decisão de mesma pessoa.
- A opcionalidade da publicação da `148` permanece; o gate protege também o fluxo que não publica.
- O universo de recebidas da `148` permanece completo.

## Decisões incorporadas

1. O acesso continua por e-mail; CPF não autentica e Gov.br fica fora desta entrega.
2. Nascimento já existe pela `180`; não será capturado de novo.
3. A coincidência abre caso, não pessoa, vínculo ou conta.
4. O envio sempre é aceito; documento e manifestação instruem depois do protocolo.
5. A comissão decide cedo e pode decidir sem resposta, com motivação e sem tratar silêncio como
   confissão.
6. Confirmada a mesma pessoa, vale a última Inscrição pela ordem total; anteriores são substituídas,
   nunca apagadas.
7. Pessoas distintas nunca seguem simultaneamente como efetivas com o mesmo CPF: no máximo um grupo
   compatível produz efeitos; os incompatíveis permanecem enviados, mas sem efeito por identificação.
8. Entre Perfis, aplica-se o teto publicado; sem teto, uma Inscrição efetiva por Perfil permanece
   legítima.
9. A relação de recebidas conserva todos os envios; a decisão governa atos posteriores.
10. Há gate em toda operação capaz de publicar ou conceder vantagem, com ou sem sorteio.
11. Evidência já exigida é reaproveitada; sem ela, todas as identidades do caso são chamadas, mas a
    comissão pode decidir sem novo arquivo.
11. Associação de histórico e recuperação institucional permanecem em feature futura.
