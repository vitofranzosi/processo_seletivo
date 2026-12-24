# Feature Specification: Diagnóstico do ambiente — a página do Administrador institucional

**Feature Branch**: `claude/busy-curie-e9a367`, sobre a `222` em `03df6ca71`

**Created**: 2026-12-24

**Status**: Especificada a partir do
[parecer do usuário](../../doc/decisao-diagnostico-do-ambiente-2026-12-24.md) sobre a
[auditoria de prontidão para produção](../../doc/auditoria-prontidao-para-producao-2026-12-24.md), os
dois de 24/12/2026, e do
[protótipo revisto](../../doc/auditoria-prontidao-para-producao-2026-12-24/prototipo/diagnostico-do-ambiente.html).
**Implementada em 24/12/2026.** As quatro perguntas de "Perguntas ao usuário" e os números de "Limites
desta spec" foram confirmados pelo usuário no mesmo dia, depois da implementação. O que mais a spec
fixou além do parecer está na seção "Assumptions".

**Input**: a segunda das duas specs aprovadas em 24/12/2026. A primeira, a
[`222`](../222-diagnostico-do-ambiente/spec.md), é o núcleo: verificações só de leitura, veredito,
oito capacidades, registro das rotinas, evidências da infraestrutura, comando e endereço de
monitoramento. Esta é a página que o Administrador institucional abre. Ela **lê** o que a `222`
calcula, e acrescenta três gestos de pessoa: pedir a verificação completa, enviar uma mensagem de
teste à própria caixa e baixar o relatório.

> **Faixa de identificadores.** Esta spec abre em **FR-12500**, **SC-6100** e **UX-3800**. O teto
> medido em 24/12/2026, em todas as worktrees da máquina e em todas as branches, era o último
> requisito e o último critério da `222` e a diretriz três mil setecentos e cinquenta e dois, de uma
> spec ainda sem merge. A faixa abre na centena seguinte. O número `223` é o primeiro livre: as
> pastas `218` a `221` existem em outras worktrees, e a `222` é a base desta.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela
> feature. Uma decisão de outra feature é citada pelo assunto, nunca pelo número. As decisões
> próprias estão no [research.md](research.md). As lacunas da auditoria são citadas como `L-01` a
> `L-17`, que é como ela as numera.

---

## Por que esta feature existe

A `222` dá a quem implanta um comando, e ao monitoramento um endereço. Falta a quem **responde pelo
sistema** um lugar para ver a mesma coisa sem terminal: o Administrador institucional não tem acesso
ao servidor, e é a ele que a equipe pergunta "o GPS está funcionando?" na véspera de abrir
inscrições.

O usuário pediu a página dentro da preparação para a entrada em produção, e não depois. Três coisas
só existem nela:

- **A leitura por quem decide.** O veredito, as oito capacidades e o que fazer, em palavras do GPS.
- **O degrau que nenhuma verificação automática sobe.** A `222` prova que o correio conecta e
  autentica. Só uma mensagem enviada prova que o servidor a aceita, e só uma pessoa prova que ela
  chegou. É o único gesto desta feature com efeito fora do sistema, e por isso é o mais cercado.
- **O papel que se anexa.** O relatório em PDF/A é a evidência que acompanha o checklist de entrada
  em produção.

### As palavras desta spec

As da `222` valem aqui sem mudança: verificação, situação, evidência, nível de evidência,
criticidade, capacidade, veredito, verificação contínua e completa, evidência da infraestrutura.
Esta spec acrescenta:

| Palavra | O que quer dizer |
|---|---|
| **Leitura consolidada** | O que a `222` devolve a quem pergunta: para cada verificação, o resultado mais recente entre a última contínua e a última completa, com o vencido já tratado como "não verificado", e o veredito e as capacidades calculados sobre isso |
| **Mensagem de teste** | Uma mensagem que o sistema envia, a pedido de uma pessoa, à caixa institucional dessa mesma pessoa, para provar que o servidor de correio aceita o envio |
| **Recebimento** | O que a pessoa que pediu a mensagem de teste informa depois: chegou à caixa de entrada, chegou ao lixo eletrônico, ou não chegou |
| **Degrau** | Um dos cinco passos da comunicação por e-mail, na ordem em que um depende do anterior. Um degrau não prova o seguinte |
| **Relatório do diagnóstico** | O documento em PDF/A com a leitura consolidada de um instante |
| **Entrada institucional** | A sessão de quem entrou pelo diretório institucional. A sessão de demonstração não é entrada institucional |

---

## Clarifications

### Session 2026-12-24

Decisões do usuário no parecer sobre a auditoria, no que toca esta spec:

- **Quem acessa.** O Administrador institucional, por permissão específica. Sem papel novo, por ora.
- **O nome.** A área se chama "Diagnóstico do ambiente".
- **A interface só lê as configurações.** Nada se edita por ela.
- **Por capacidade.** A visão das oito capacidades fica no topo, derivada das verificações, e o
  detalhe técnico é preservado abaixo. Ela não afirma que um fluxo foi validado quando só há
  evidência parcial.
- **Uma falha crítica não se dilui** nas verificações bem-sucedidas.
- **Evidências da infraestrutura.** Visíveis em modo somente leitura, distintas do que o GPS
  verificou. Sem evidência confiável, "não verificado". O GPS não executa backup nem restauração.
- **Endereços de serviço.** Visíveis quando pertinente, sem credencial, inclusive no relatório.
- **Mensagem de teste.** Aprovada, com a emenda da `FR-084` da `010`.
- **Cinco degraus da comunicação.** Configurado; conexão e autenticação; aceita pelo servidor;
  recebimento confirmado; entrada do candidato concluída. O envio de um código, sozinho, não prova
  que o candidato entrou.
- **Sem Edital fictício em produção.** O certame inteiro se ensaia só em homologação.
- **Lugar no roteiro.** A interface pertence à preparação para a entrada em produção. O núcleo vem
  antes por dependência técnica, e não por prioridade.

Depois da implementação, no mesmo dia, o usuário confirmou:

- **As alternativas (a) da `Q-PAG-1` à `Q-PAG-4`**, como foram implementadas.
- **Os números de "Limites desta spec"**.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — O Administrador institucional lê o ambiente sem terminal (Priority: P1)

Na véspera da abertura das inscrições, a pessoa que responde pelo GPS abre "Diagnóstico do
ambiente". No alto, ela lê o veredito e o que pesa nele. Logo abaixo, as oito capacidades do GPS,
cada uma com a situação. Uma delas está comprometida, e o cartão diz qual verificação a derruba.
Ela desce até a linha, e lê o que depende disso, o que fazer e quem responde.

**Why this priority**: é a razão da página. Sem ela, quem responde pelo sistema depende de alguém
com acesso ao servidor para saber o que o próprio sistema já sabe.

**Independent Test**: com uma leitura consolidada preparada — uma verificação crítica em falha entre
dezenas operacionais —, a pessoa chega, só pela página, à linha que pede ação e ao que fazer.

**Acceptance Scenarios**:

1. **Given** uma leitura com uma verificação crítica em falha e as demais operacionais, **When** a
   pessoa abre a página, **Then** o veredito é "comprometido", a verificação crítica em falha está
   nomeada no veredito, **and** a página diz que as verificações operacionais não mudam o resultado.
2. **Given** essa leitura, **When** a pessoa lê as capacidades, **Then** vê as oito, na ordem fixa,
   cada uma com a situação escrita, **and** a declaração de que a situação é evidência técnica, e
   não a certificação de um fluxo.
3. **Given** uma capacidade comprometida, **When** a pessoa usa o cartão dela, **Then** chega à
   linha da verificação que a determina, com o que depende, o que fazer e quem responde.
4. **Given** nenhuma evidência de teste de restauração, **When** a pessoa lê a seção da
   infraestrutura, **Then** a linha está como "não verificado", marcada como fornecida pela
   infraestrutura, com quem deve fornecê-la.
5. **Given** a página aberta cem vezes, **When** se comparam os registros, **Then** nenhuma
   verificação foi executada, nenhuma mensagem saiu e nenhum evento entrou na trilha.
6. **Given** nenhuma execução registrada ainda, **When** a pessoa abre a página, **Then** o veredito
   é "não comprovado", e a página diz que nada foi verificado e oferece a verificação completa.

---

### User Story 2 — Só a entrada institucional, com a permissão (Priority: P1)

Um Gestor de unidade, um auditor e uma pessoa na sessão de demonstração tentam abrir a página, pelo
endereço. Nenhum deles vê o veredito, o nome de uma verificação nem o endereço de um servidor. O
item não aparece na barra deles.

**Why this priority**: a página mostra o endereço dos servidores e o que está quebrado. É o mapa de
que um atacante precisa.

**Independent Test**: a matriz de papéis contra todas as rotas da feature, com e sem sessão de
demonstração.

**Acceptance Scenarios**:

1. **Given** uma pessoa com qualquer papel de unidade e sem a permissão, **When** ela pede qualquer
   rota da feature, **Then** recebe a recusa de não autorizado das páginas vizinhas, sem conteúdo.
2. **Given** a sessão de demonstração com o papel Administrador institucional escolhido, **When** a
   pessoa pede a página, **Then** é recusada antes de qualquer leitura, com a explicação de que a
   página é da entrada institucional.
3. **Given** uma pessoa sem a permissão, **When** ela olha a barra, **Then** o item "Diagnóstico do
   ambiente" não está lá.
4. **Given** uma pessoa que já tinha o papel Administrador institucional antes desta feature,
   **When** a feature é implantada, **Then** a permissão nova só chega a ela com a autorização
   expressa registrada antes do deploy.

---

### User Story 3 — Verificar tudo agora (Priority: P1)

Depois de uma implantação, a pessoa quer o resultado de agora, e não o de cinco minutos atrás. Ela
lê, ao lado do botão, o que a verificação faz e o que não faz, e pede. Em até meio minuto a página
volta com o resultado novo, o instante e o nome dela. Na trilha de auditoria fica o evento.

**Why this priority**: é o uso do dia da implantação, e o único que confere os documentos guardados
e a fonte do sorteio.

**Independent Test**: pedir a verificação, e conferir a execução registrada com origem "pessoa" e
autor, o evento na trilha e nenhuma mudança em dado de certame.

**Acceptance Scenarios**:

1. **Given** a página aberta, **When** a pessoa pede a verificação completa, **Then** a execução é a
   mesma que o comando faria, registrada com origem "pessoa" e a pessoa como autora, **and** um
   evento entra na trilha com a autora, o instante e o veredito.
2. **Given** uma verificação pedida pela página há dois minutos, **When** a pessoa pede outra,
   **Then** nada é executado, **and** a página diz quando poderá pedir de novo e mostra o resultado
   que há.
3. **Given** outra execução em curso, **When** a pessoa pede, **Then** nada é executado nem
   esperado, **and** a página diz que há uma verificação em curso.
4. **Given** a página recarregada depois do pedido, **When** o navegador reenvia, **Then** nenhuma
   segunda execução acontece.
5. **Given** a verificação pedida cem vezes ao longo de dias, **When** se compara o banco e o disco,
   **Then** nenhum Processo, Edital, inscrição, documento, publicação ou aviso foi criado, alterado
   ou excluído, **and** nenhuma mensagem saiu.

---

### User Story 4 — A mensagem de teste, e o recebimento (Priority: P1)

A pessoa quer saber se o correio do sistema entrega. Ela pede a mensagem de teste. Antes do botão, a
página mostra para onde a mensagem vai — a caixa institucional dela, sem campo para digitar —, de
quem, com que assunto, e quantas restam na hora. Ela confirma. A página diz que o servidor aceitou.
Minutos depois, ela acha a mensagem na caixa de entrada, volta e informa que chegou. Os degraus três
e quatro da comunicação passam a ter evidência, por sete dias.

**Why this priority**: o correio é o único fator de entrada do candidato. Conectar e autenticar não
prova que uma mensagem é aceita, e aceita não é entregue.

**Independent Test**: com um servidor de correio de teste, a mensagem chega só ao endereço da pessoa
que pediu, mesmo com a requisição adulterada; a quarta na mesma hora é recusada; e o recebimento só
pode ser informado por quem pediu.

**Acceptance Scenarios**:

1. **Given** a pessoa na confirmação, **When** ela lê, **Then** vê o destinatário, o remetente, o
   assunto, o limite e quantas restam, e o que vai e o que não vai acontecer, antes do botão.
2. **Given** uma requisição adulterada com outro endereço, **When** a mensagem é enviada, **Then**
   ela vai só à caixa institucional de quem pediu.
3. **Given** três mensagens de teste na última hora, de qualquer pessoa, **When** alguém pede a
   quarta, **Then** ela é recusada, e a página diz quando a próxima poderá sair.
4. **Given** o servidor de correio recusando a mensagem, **When** ela é enviada, **Then** o degrau
   "aceita pelo servidor" fica em falha, com a classe da recusa e sem segredo, **and** isso aparece
   junto do veredito como ressalva.
5. **Given** uma mensagem aceita, **When** quem a pediu informa que chegou à caixa de entrada,
   **Then** o degrau "recebimento confirmado" fica operacional, com o nível "confirmado por pessoa".
6. **Given** uma mensagem aceita por outra pessoa, **When** alguém que não a pediu tenta informar o
   recebimento, **Then** é recusado.
7. **Given** uma mensagem aceita e confirmada há oito dias, **When** a página é aberta, **Then** os
   degraus três e quatro estão como "não verificado", com a data do último teste.
8. **Given** o correio configurado, conectando e com a mensagem de teste confirmada, e nenhum pedido
   de código na última hora, **When** a pessoa lê os degraus, **Then** o quinto está como "não
   verificado": os quatro primeiros não o provam.
9. **Given** qualquer mensagem de teste, **When** se examinam as caixas dos candidatos e a fila dos
   avisos, **Then** nenhum candidato recebeu nada, e a fila não ganhou linha.

---

### User Story 5 — O relatório para o checklist de entrada em produção (Priority: P2)

Para o checklist de entrada em produção, a pessoa baixa o relatório. Ele traz o ambiente, a versão,
o veredito com o que pesa, as oito capacidades com a declaração, cada verificação com a evidência,
as evidências da infraestrutura com quem responde, e os cinco degraus. Nenhuma senha, e o endereço
de cada serviço só como servidor e porta.

**Why this priority**: é o que transforma a tela em evidência anexável. Não bloqueia o uso da
página.

**Independent Test**: o arquivo passa na conferência de PDF/A, traz as mesmas situações que a tela
na mesma leitura, e não contém nenhum valor-sentinela de segredo.

**Acceptance Scenarios**:

1. **Given** uma leitura consolidada, **When** a pessoa baixa o relatório, **Then** o veredito, as
   capacidades e a situação de cada verificação são os mesmos da página.
2. **Given** senha do correio, senha do diretório e chave da aplicação presentes, **When** o
   relatório é lido, **Then** nenhuma aparece, e cada uma consta só como presente ou ausente.
3. **Given** o relatório baixado, **When** a trilha é lida, **Then** há um evento com o
   identificador da emissão, quem o gerou, o instante e o resumo criptográfico do arquivo.
4. **Given** resultados vencidos na leitura, **When** o relatório é gerado, **Then** eles constam
   como "não verificado", com a data do último resultado, e o relatório não executa verificação.

---

### User Story 6 — O histórico curto (Priority: P2)

A pessoa quer saber se o ambiente estava assim ontem. O fim da página traz os fatos mais recentes:
as verificações completas, com quem as pediu; as mudanças de veredito da verificação contínua; as
mensagens de teste e os recebimentos informados.

**Why this priority**: dá contexto ao veredito de agora. Sem ele, a página continua útil.

**Independent Test**: com execuções e mensagens registradas, a lista sai na ordem, com o autor
certo, e limitada.

**Acceptance Scenarios**:

1. **Given** verificações completas pedidas por pessoa e por comando, **When** a pessoa lê o
   histórico, **Then** cada uma aparece com o instante, quem pediu e o veredito.
2. **Given** a verificação contínua com o mesmo veredito durante horas e uma mudança às 07:20,
   **When** a pessoa lê o histórico, **Then** há uma linha para a mudança, e não uma por execução.
3. **Given** mais de vinte fatos, **When** a página é aberta, **Then** aparecem os vinte mais
   recentes.

---

### Edge Cases

- **Nenhuma execução registrada.** O veredito é "não comprovado", as capacidades são "não
  comprovadas", cada verificação está como "não verificado", e a página oferece a verificação
  completa. Nenhuma linha aparece como operacional.
- **A verificação contínua parou.** A leitura consolidada da `222` já trata o vencido como "não
  verificado". A página mostra o veredito refeito e a idade da última contínua, e a linha da rotina
  da verificação contínua diz o que fazer.
- **Ambiente que não é de produção.** A página funciona, e diz, junto do veredito, que ele não vale
  como prontidão de produção. É o estado de homologação quando ela roda com configuração de
  desenvolvimento, e o do desenvolvimento local.
- **A pessoa não tem e-mail na entrada institucional.** A mensagem de teste não é oferecida, e a
  página diz por quê. Nenhum endereço é pedido.
- **O correio do ambiente não entrega mensagem.** Com o mecanismo de envio que só imprime, a
  mensagem de teste não é oferecida: ela registraria "aceita" sem servidor nenhum.
- **A mensagem demora a chegar.** A pessoa informou "não chegou", e ela chega depois. O recebimento
  pode ser informado de novo enquanto o teste vale, e cada registro fica na trilha.
- **Quem pediu a mensagem perdeu o papel.** O recebimento não pode mais ser informado. O degrau
  quatro fica "não verificado", com a mensagem aceita e sem confirmação.
- **Duas pessoas pedem a verificação ao mesmo tempo.** A segunda não executa nem espera: vê que há
  outra em curso.
- **A execução pedida não conseguiu rodar.** A página diz que não rodou e por quê, e não apresenta o
  resultado anterior como novo.
- **O relatório no primeiro dia.** Sai com o veredito "não comprovado" e as linhas "não verificado".
  É o correto, e o relatório o diz.
- **Recarregar depois de um gesto.** Nenhum gesto se repete por recarregar, voltar ou abrir a página
  em outra aba.
- **A 375 px.** A página não rola na horizontal. O veredito, a identificação, as capacidades e os
  degraus se leem sem rolagem lateral; as tabelas de detalhe rolam dentro da própria caixa.
- **Texto longo de evidência.** Um endereço de servidor ou um caminho comprido quebra dentro da
  célula, e não alarga a página.
- **A leitura muda entre a tela e o relatório.** O relatório diz o instante de cada resultado que
  traz. Ele é a leitura do momento em que foi gerado, e não a da tela que a pessoa tinha aberta.
- **Sessão expirada no meio.** O pedido leva à entrada, e nada é executado nem enviado.

---

## Requirements *(mandatory)*

### Functional Requirements

#### Quem acessa

- **FR-12500**: O acesso a tudo desta feature DEVE depender de uma permissão nova e distinta,
  `ambiente:diagnosticar`, acrescentada ao papel Administrador institucional. Nenhum papel novo é
  criado, e a permissão não é dada a nenhum outro papel.
- **FR-12501**: A ampliação do papel NÃO PODE chegar em silêncio a quem já o exerce. Antes do
  deploy, a implantação identifica quem tem o papel e registra a autorização expressa do usuário,
  como na `110`, na `170` e na `188`.
- **FR-12502**: Toda operação desta feature DEVE conferir, no caso de uso, a permissão **e** o
  escopo institucional. A tela é a segunda barreira, e não a primeira.
- **FR-12503**: A sessão de demonstração DEVE ser recusada antes de qualquer leitura, em todas as
  rotas, com a explicação de que a página é da entrada institucional.
- **FR-12504**: O item "Diagnóstico do ambiente" DEVE aparecer na barra da gestão ao lado de
  "Unidades" e de "Assistente do Edital", e só para quem tem a permissão.
- **FR-12505**: Quem não tem a permissão DEVE receber a mesma recusa das páginas vizinhas, sem
  veredito, sem nome de verificação e sem endereço de serviço. Nenhuma outra tela do GPS PODE expor
  o resultado do diagnóstico.

#### A página só lê

- **FR-12506**: Abrir a página NÃO PODE executar verificação, enviar mensagem, gravar registro nem
  gravar evento na trilha.
- **FR-12507**: A página DEVE mostrar a leitura consolidada da `222`. Ela NÃO refaz o veredito nem a
  situação das capacidades (`FR-12452` da `222`). O que pesa no veredito e o que determina cada
  capacidade saem da mesma consolidação, e não de uma conta da tela.
- **FR-12508**: Nenhum valor de configuração PODE ser editado por esta feature. Segredo aparece só
  como presente ou ausente, e endereço de serviço, só como servidor e porta (`FR-12403` e `FR-12405`
  da `222`).

#### A identificação

- **FR-12509**: A página DEVE identificar, antes de qualquer número: o ambiente, com o endereço
  público do sistema; a versão implantada
  e quando foi construída; o instante da última verificação contínua; e o instante da última
  verificação completa, com quem a originou. Quando foi uma pessoa, o nome dela.
- **FR-12510**: Num ambiente que não é de produção, a página DEVE dizer, junto do veredito, que ele
  não vale como prontidão de produção.
- **FR-12511**: Quando a versão implantada está como "não verificado", a página DEVE dizer isso. Ela
  não deduz a versão de outra fonte.

#### O veredito

- **FR-12512**: A página DEVE mostrar o veredito pelo nome e nomear o que pesa nele: cada
  verificação crítica em falha; cada verificação crítica sem evidência; e, em "pronto com
  ressalvas", cada ressalva.
- **FR-12513**: A quantidade de verificações em cada situação PODE aparecer, como informação, abaixo
  do veredito. Ela NUNCA é apresentada como a conclusão. Com uma falha crítica, a página DEVE dizer
  que as verificações operacionais não mudam o resultado.
- **FR-12514**: Sem nenhuma execução registrada, o veredito mostrado é "não comprovado", e a página
  DEVE dizer que nada foi verificado ainda.

#### As oito capacidades

- **FR-12515**: A página DEVE mostrar as oito capacidades da `222` antes do detalhe técnico, sempre
  as oito, na mesma ordem, cada uma com a situação.
- **FR-12516**: A declaração da `FR-12451` da `222` DEVE acompanhar as capacidades, na tela e no
  relatório: a situação representa a evidência técnica disponível, e não a certificação de um fluxo
  funcional completo.
- **FR-12517**: Cada capacidade fora de "operacional" DEVE dizer quais verificações a determinam e
  levar à linha de cada uma.

#### O detalhe técnico

- **FR-12518**: Abaixo das capacidades, a página DEVE trazer todas as verificações do catálogo da
  `222`, por grupo, na ordem da saída do comando. Nenhuma é omitida, nem a que "não se aplica".
- **FR-12519**: Cada linha DEVE trazer o nome, a situação, a evidência e o instante do resultado. A
  criticidade aparece na linha quando é crítica.
- **FR-12520**: Cada linha fora de "operacional" e de "não se aplica" DEVE dizer o que depende
  dela, o que fazer e quem responde, com os textos do catálogo da `222`.
- **FR-12521**: A situação DEVE ser uma das seis da `222`, com a palavra sempre escrita. O resultado
  vencido aparece como "não verificado", com a data do último resultado.
- **FR-12522**: A página DEVE declarar o que ela não verifica: a entrega de e-mail a todo provedor,
  o comportamento sob carga, o limite de envio do servidor web e o certame inteiro, que se ensaia em
  homologação.

#### As evidências da infraestrutura

- **FR-12523**: As evidências da infraestrutura DEVEM ficar em seção própria, marcada como
  fornecidas pela infraestrutura, separada do que o GPS verificou, com a coluna de quem responde.
- **FR-12524**: Sem evidência confiável, a linha DEVE estar como "não verificado", com o motivo e
  com quem deve fornecê-la. A página NÃO oferece registrar evidência, executar backup nem restaurar.

#### Verificar tudo agora

- **FR-12525**: Quem tem a permissão DEVE poder pedir a verificação completa pela página. A execução
  é a da `222`, a mesma do comando, registrada com origem "pessoa" e com a pessoa como autora.
- **FR-12526**: Junto do pedido, a página DEVE dizer o que a verificação faz, o que não faz e quanto
  demora: não envia mensagem, não grava dado de certame e leva até 30 segundos.
- **FR-12527**: Entre duas execuções pedidas pela página DEVE haver um intervalo mínimo de 5
  minutos, para o sistema inteiro, contado no registro das execuções. O pedido dentro do intervalo
  não executa, e a página diz quando poderá ser feito.
- **FR-12528**: Com outra execução em curso, o pedido NÃO executa nem espera. A página diz que há
  uma verificação em curso.
- **FR-12529**: Cada execução pedida por pessoa DEVE gravar um evento na trilha de auditoria, com a
  autora, o instante e o veredito. O pedido recusado não grava evento.
- **FR-12530**: Depois da execução, a página DEVE mostrar o resultado novo. A execução que não pôde
  rodar é dita como tal, com o motivo, e o resultado anterior NUNCA é apresentado como novo.
- **FR-12531**: A verificação só acontece por gesto explícito. Abrir, recarregar ou voltar à página
  NÃO PODE repeti-la.

#### Os cinco degraus da comunicação

- **FR-12532**: A página DEVE apresentar a comunicação por e-mail em cinco degraus, nesta ordem:
  **configurado**; **conexão e autenticação**; **mensagem aceita pelo servidor**; **recebimento
  confirmado**; e **entrada do candidato concluída**.
- **FR-12533**: Cada degrau DEVE trazer a situação, a evidência e o instante, e a página DEVE dizer
  que um degrau não prova o seguinte.
- **FR-12534**: O primeiro, o segundo e o quinto degraus são os resultados da `222`: a configuração
  do correio, a conexão e a conta, e a entrada dos candidatos, com os números de pedidos, de aceitos
  pelo servidor e de entradas concluídas. A página os mostra sem copiar regra nem refazer conta.
- **FR-12535**: O terceiro e o quarto degraus são a mensagem de teste, e a situação deles é:

  | Degrau | Operacional | Atenção | Falha | Não configurado | Não verificado |
  |---|---|---|---|---|---|
  | Mensagem aceita pelo servidor | o último teste válido foi aceito | — | o último teste válido não foi aceito | o correio do ambiente não entrega mensagem | nenhum teste válido |
  | Recebimento confirmado | quem pediu informou que chegou à caixa de entrada | informou que chegou ao lixo eletrônico | informou que não chegou | — | nenhum teste aceito e válido, ou aceito e sem recebimento informado |

- **FR-12536**: O terceiro e o quarto degraus NÃO entram no veredito nem nas capacidades. A página
  DEVE dizer isso junto deles. Quando um dos dois está em falha, a página DEVE dizê-lo também junto
  do veredito, como ressalva que o veredito não considera.

#### A mensagem de teste

- **FR-12537**: O destinatário da mensagem de teste é, sempre e só, o e-mail da entrada
  institucional de quem a pede. Não há campo para digitar endereço, e um endereço que chegue na
  requisição é ignorado.
- **FR-12538**: Sem e-mail na entrada institucional de quem pede, a mensagem NÃO é enviada, e a
  página diz por quê.
- **FR-12539**: Quando o correio do ambiente não entrega mensagem, o teste NÃO é oferecido, e o
  terceiro degrau fica como "não configurado".
- **FR-12540**: O limite é de 3 mensagens de teste por hora, para o sistema inteiro, contado no
  banco. A recusa por limite diz quando a próxima poderá sair.
- **FR-12541**: Antes do envio, uma confirmação DEVE mostrar o destinatário, o remetente, o assunto,
  o limite e quantas restam, e o que vai e o que não vai acontecer. O envio só acontece depois dela.
- **FR-12542**: A mensagem de teste DEVE ser enviada diretamente, fora da fila dos avisos, a um
  único destinatário, sem cópia, com tempo-limite. Ela NUNCA vai a candidato.
- **FR-12543**: A mensagem DEVE identificar o sistema e o ambiente, dizer que é um teste pedido pela
  própria pessoa, trazer o instante e uma referência que a página também mostra, e pedir que ela
  volte e informe o recebimento. Ela NÃO PODE conter link que autentica, segredo, dado de candidato
  nem o resultado do diagnóstico.
- **FR-12544**: O desfecho do envio DEVE ficar registrado e ser mostrado na hora: aceita pelo
  servidor, ou não aceita, com a classe da recusa e sem segredo.
- **FR-12545**: Cada mensagem de teste DEVE gravar um evento na trilha de auditoria, com a autora, o
  instante e o desfecho, aceita ou não.
- **FR-12546**: Um teste vale por 7 dias a contar do envio. Vencido, o terceiro e o quarto degraus
  voltam a "não verificado", com a data do último teste.
- **FR-12547**: O recebimento só pode ser informado por quem pediu a mensagem, só de mensagem aceita
  e só enquanto o teste vale. As respostas são três: chegou à caixa de entrada; chegou ao lixo
  eletrônico; não chegou.
- **FR-12548**: O recebimento PODE ser informado de novo enquanto o teste vale. Vale o último, e
  cada registro grava um evento na trilha.
- **FR-12549**: A página DEVE dizer, junto do terceiro degrau, que aceita não é entregue; e, junto
  do quarto, que a caixa institucional não prova a entrega a outros provedores.
- **FR-12550**: O registro da mensagem de teste NÃO guarda o endereço de destino. Guarda quem pediu.

#### O relatório

- **FR-12551**: Quem tem a permissão DEVE poder baixar o relatório do diagnóstico, em PDF/A,
  composto pelo compositor de documentos que o sistema já tem.
- **FR-12552**: O relatório DEVE trazer: o sistema, o ambiente e a versão; o identificador da
  emissão, o instante em que foi gerado e quem o gerou; o veredito e o que pesa nele; as oito capacidades, com a declaração; cada
  verificação, por grupo, com a criticidade, a situação, o nível de evidência, a evidência e o
  instante, e, fora de "operacional" e de "não se aplica", o que depende, o que fazer e quem
  responde; as evidências da infraestrutura, marcadas como fornecidas; os cinco degraus; e o que o
  diagnóstico não verifica.
- **FR-12553**: O relatório NÃO PODE conter segredo, dado de candidato nem o nome de integrante da
  equipe além de quem o gerou. O endereço de um serviço aparece só como servidor e porta.
- **FR-12554**: O relatório é a leitura consolidada do instante em que é gerado. Gerá-lo NÃO
  executa verificação, e o resultado vencido consta como "não verificado".
- **FR-12555**: Gerar o relatório DEVE gravar um evento na trilha de auditoria, com o identificador
  da emissão, quem gerou, o instante e o resumo criptográfico do arquivo. O arquivo não é guardado
  pelo sistema.
- **FR-12556**: O relatório DEVE passar na mesma conferência de conformidade de PDF/A dos demais
  documentos que o sistema compõe. A composição DEVE ser determinística: a mesma leitura, com a
  mesma emissão, produz o mesmo arquivo.

#### O histórico

- **FR-12557**: A página DEVE trazer um histórico com os 20 fatos mais recentes dos últimos 90 dias,
  de quatro espécies: verificação completa; mudança de veredito da verificação contínua; mensagem de
  teste; e recebimento informado.
- **FR-12558**: Cada linha DEVE dizer quando, o quê, quem e o resultado. "Quem" é o nome da pessoa,
  quando foi uma pessoa; "servidor", quando foi a rotina; e "comando", quando foi quem implanta.
- **FR-12559**: O histórico NÃO é série histórica: não tem gráfico, filtro nem exportação própria.

#### Registro, retenção e a norma das mensagens

- **FR-12560**: O registro das mensagens de teste é dado operacional, como o das execuções da `222`:
  é guardado por 90 dias e apagado pela mesma limpeza. Os eventos da trilha de auditoria ficam.
- **FR-12561**: A mensagem de teste é a **décima terceira** situação da `FR-084` da `010`, revisada
  por esta feature em 2026-12-24, com vigência na implementação. A lista conferida pela suíte DEVE
  ganhar a situação no mesmo commit do código que envia.

#### Isolamento

- **FR-12562**: Nenhuma operação desta feature PODE criar, alterar ou excluir Processo, Edital,
  inscrição, documento, publicação, convocação ou aviso, nem entrar em indicador, painel ou
  relatório de certame. Nenhum candidato recebe mensagem por ela.
- **FR-12563**: Nenhuma tela, relatório, mensagem, evento de trilha ou log desta feature PODE conter
  senha, credencial, chave ou o conteúdo de arquivo de segredo, nem dado pessoal de candidato.

### Diretrizes de interface

- **UX-3800**: O veredito DEVE ser a primeira coisa depois do título, em palavras, com o que pesa
  nomeado. A contagem por situação é uma linha de texto, abaixo.
- **UX-3801**: A situação DEVE vir sempre escrita. A cor nunca é o único sinal. "Não verificado" e
  "não se aplica" são neutros: verde só para o que foi verificado e está operacional.
- **UX-3802**: As oito capacidades DEVEM vir antes do detalhe, em cartões iguais, com a declaração
  logo abaixo: quatro por linha na tela larga, dois na média e um no celular, sempre em linhas
  cheias.
- **UX-3803**: A criticidade DEVE aparecer na linha só quando é crítica: é a marca que explica por
  que uma linha sozinha muda o veredito.
- **UX-3804**: "O que depende disso" DEVE estar em palavras da operação do GPS, e não do
  componente. Comando de servidor só aparece dentro de "o que fazer", marcado como código.
- **UX-3805**: A seção da infraestrutura DEVE se distinguir à vista das verificações do GPS, com o
  aviso de origem antes da tabela.
- **UX-3806**: Os cinco degraus DEVEM ser lidos como uma sequência numerada, de cima para baixo, com
  a frase de que um degrau não prova o seguinte antes do primeiro.
- **UX-3807**: A confirmação da mensagem de teste DEVE mostrar a consequência antes do botão, e
  oferecer o caminho de volta sem enviar, como a confirmação da `110`.
- **UX-3808**: Todo gesto DEVE ter resposta visível e anunciada: verificação concluída, verificação
  recusada e por quê, mensagem aceita ou não, recebimento registrado.
- **UX-3809**: O pedido da verificação completa DEVE dizer, antes do clique, quanto demora, e um
  segundo clique durante a espera NÃO PODE produzir segunda execução nem erro confuso.
- **UX-3810**: A 375 px a página NÃO rola na horizontal. O veredito, a identificação, as
  capacidades, os degraus e as confirmações se leem sem rolagem lateral; as tabelas de detalhe rolam
  dentro da própria caixa, como as demais da gestão.
- **UX-3811**: Todo estilo e todo script DEVEM estar em arquivo. Nada embutido na página, que a
  política de conteúdo recusa em silêncio.
- **UX-3812**: Os instantes DEVEM estar na hora de Brasília, com a data. A idade ("há 42 minutos")
  acompanha, quando é ela que decide a situação.
- **UX-3813**: Sem execução registrada, sem histórico e sem teste, a página DEVE dizer o que falta e
  qual é o primeiro passo, em vez de mostrar tabela vazia.
- **UX-3814**: As tabelas DEVEM ter nome acessível e cabeçalho de linha e de coluna; os cartões das
  capacidades e os degraus DEVEM ser listas; e toda ação DEVE ser alcançável pelo teclado.

### Limites desta spec

**Confirmados pelo usuário em 24/12/2026.** O parecer aprovou os mecanismos; os números são desta spec.

| O quê | Valor | De onde vem |
|---|---|---|
| Intervalo mínimo entre verificações pedidas pela página | 5 minutos, para o sistema inteiro | o ritmo da verificação contínua da `222` |
| Limite de mensagens de teste | 3 por hora, para o sistema inteiro | a auditoria, §8.3 |
| Validade de um teste | 7 dias | a auditoria, §8.3, e o pedido desta spec |
| Tempo-limite do envio da mensagem de teste | 10 segundos, por resposta do servidor de correio | o dobro do limite de uma verificação da `222` |
| Tamanho do histórico | 20 fatos, dos últimos 90 dias | a retenção do registro da `222` |
| Retenção do registro das mensagens de teste | 90 dias | a retenção do registro da `222` |

### Key Entities

- **Leitura consolidada**: o que a `222` devolve. Não é guardada por esta feature.
- **Execução do diagnóstico**: é a da `222`. Esta feature é a primeira a preencher a origem
  "pessoa" e o autor.
- **Mensagem de teste**: quem pediu, quando, a referência, o desfecho do envio e a classe da recusa,
  o recebimento informado e quando. Não guarda o endereço de destino.
- **Evento da trilha de auditoria**: é o que o sistema já tem. Esta feature grava quatro espécies:
  verificação pedida, mensagem de teste, recebimento informado e relatório gerado.
- **Relatório do diagnóstico**: um arquivo composto a pedido. Não é guardado; o resumo criptográfico
  dele fica na trilha.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-6100**: Diante de um ambiente comprometido, quem exerce o papel chega em menos de um minuto,
  só pela página, a qual capacidade está comprometida, o que fazer e quem responde.
- **SC-6101**: Depois de cem aberturas da página, não há execução nova, mensagem enviada nem evento
  na trilha, e as tabelas do certame são idênticas às de antes.
- **SC-6102**: Em 100% das combinações da tabela de casos da consolidação da `222`, o veredito e as
  oito capacidades mostrados na página e no relatório são os que o comando mostra para a mesma
  leitura.
- **SC-6103**: Um teste com valores-sentinela de senha, credencial, chave, CPF, nome e e-mail de
  candidato não os encontra em nenhuma tela, relatório, mensagem de teste, evento de trilha ou log
  desta feature.
- **SC-6104**: 100% das mensagens de teste vão só ao e-mail institucional de quem pediu, inclusive
  com a requisição adulterada; e a quarta mensagem na mesma hora é recusada em 100% dos casos.
- **SC-6105**: Na matriz de todos os papéis contra todas as rotas da feature, com e sem sessão de
  demonstração, 100% dos pedidos sem a permissão ou fora da entrada institucional são recusados sem
  conteúdo.
- **SC-6106**: O relatório passa na conferência de PDF/A e traz, para a mesma leitura, a mesma
  situação que a página em 100% das verificações.
- **SC-6107**: A 375 px, a página não rola na horizontal em nenhum de cinco estados: pronto,
  comprometido, sem execução registrada, confirmação da mensagem de teste e recusa.
- **SC-6108**: A verificação pedida pela página mostra o resultado em até 35 segundos em 95% dos
  casos, e o pedido repetido dentro do intervalo é recusado, sem execução, em 100% deles.
- **SC-6109**: Cada verificação pedida, cada mensagem de teste, cada recebimento informado e cada
  relatório gerado tem exatamente um evento na trilha de auditoria, com a autora.
- **SC-6110**: Com o correio conectando, autenticando e recusando a mensagem, o primeiro e o segundo
  degraus estão operacionais e o terceiro em falha; e em nenhuma combinação a página mostra o quarto
  ou o quinto como comprovados por causa dos anteriores.

---

## Proteção de dados (LGPD) *(exigida pela Constituição, princípio III)*

- **Dado pessoal novo:** a referência a quem pediu a verificação, a mensagem de teste e o relatório.
  É integrante da equipe, no exercício do papel, e é o que a trilha de auditoria já guarda de todo
  ato. Nenhum dado de candidato.
- **Minimização:** o registro da mensagem de teste não guarda o endereço de destino (`FR-12550`). O
  relatório nomeia só quem o gerou (`FR-12553`). As verificações sobre pessoas continuam trazendo só
  quantidades, como na `222`.
- **Finalidade da mensagem:** vai a quem a pediu, na caixa que a instituição lhe deu, e não leva
  dado de terceiro (`FR-12537`, `FR-12543`).
- **Segurança:** negar por padrão, com permissão distinta e recusa da demonstração (`FR-12500` a
  `FR-12505`); nenhum segredo em saída (`FR-12563`).
- **Retenção:** o registro das mensagens de teste é guardado por 90 dias (`FR-12560`). A trilha de
  auditoria segue a regra dela.

---

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim. Quem exerce o papel Administrador institucional passa
   a ter onde conferir o ambiente depois de cada implantação e antes de cada período crítico, e a
   poder enviar a mensagem de teste, informar o recebimento e gerar o relatório do checklist de
   entrada em produção. **Quem assume cada evidência é o sétimo critério de entrada em produção do
   parecer, e continua sem resposta.**
2. **Gera pendência para Minhas atividades?** Não. O ambiente comprometido chega à operação pelo
   monitor externo, que é da `222`, e quem o resolve não é usuário do GPS. A mensagem de teste sem
   recebimento informado aparece na própria página, e não vira cobrança. Nenhuma linha entra na
   matriz de cobertura. Confirmado na `Q-PAG-3`.
3. **Altera um fluxo existente?** Sim, um. A barra de quem é Administrador institucional ganha o
   item "Diagnóstico do ambiente", ao lado de "Unidades" e de "Assistente do Edital". Nenhuma outra
   tela muda, e nenhum outro papel nota diferença.
4. **Muda tutorial ou ajuda contextual?** Não. O Guia do GPS não traz tutorial das páginas do
   Administrador institucional, e esta não entra nele: a página diz, nela mesma, o que cada coisa
   prova e o que ela não verifica. Ela entra nas **Novidades do GPS**, com uma nota dirigida a quem
   tem a permissão. Confirmado na `Q-PAG-2`.
5. **Pede procedimento novo?** Sim, três, registrados no quickstart e no manual de implantação:
   - registrar a autorização expressa da permissão nova antes do deploy (`FR-12501`);
   - depois de cada ativação, abrir a página, pedir a verificação completa, enviar a mensagem de
     teste e informar o recebimento;
   - gerar o relatório e anexá-lo ao checklist de entrada em produção.

---

## O que esta feature não cobre, deliberadamente

- **Tudo o que a `222` define**: o catálogo, a consolidação, as tolerâncias, o registro das rotinas,
  a leitura das evidências, o comando, o endereço de monitoramento e os scripts.
- **Edição de configuração.** A página só lê.
- **Edital, inscrição ou publicação fictícios em produção.**
- **Série histórica, gráfico e métrica.** O histórico é uma lista curta.
- **Registrar evidência da infraestrutura pela tela.** Seria a palavra de uma pessoa no lugar de um
  fato do servidor.
- **Mensagem de teste a endereço escolhido**, a uma caixa externa ou a um candidato. O teste de
  entrada pelo portal com uma caixa externa autorizada continua no roteiro de implantação, feito por
  uma pessoa, e aparece no quinto degrau como entrada concluída.
- **Alerta por e-mail ou por outro canal a partir da página.** O alerta é do monitor externo.
- **Tutorial no Guia do GPS** e **pendência em Minhas atividades**, pelas respostas da seção
  anterior.
- **Papel novo.** Se um dia a permissão mudar de papel, a página não muda.

---

## Perguntas ao usuário

**Respondidas em 24/12/2026: a alternativa (a) nas quatro.** São as que mudavam o desenho; as outras
saídas ficam registradas, com o custo de cada uma.

- **`Q-PAG-1` — A mensagem de teste pesa no veredito?**
  - **(a) Não pesa — confirmada.** Os degraus três e quatro aparecem na página e no relatório, com a
    frase de que o veredito não os considera, e uma falha deles aparece junto do veredito
    (`FR-12536`). A `222` não muda. O custo: um correio que conecta e recusa mensagem pode conviver
    com o veredito "pronto" até haver pedido de código real.
  - **(b) Entra no catálogo da `222`, como verificação importante.** O veredito passa a ser, no
    máximo, "pronto com ressalvas" sempre que o último teste tiver mais de 7 dias. Pede emendar a
    `222` antes da implementação dela: mais uma ou duas linhas no catálogo e no contrato, e uma
    verificação que depende de gesto de pessoa.
  - **(c) Entra como crítica.** Sem teste semanal, o veredito é "não comprovado" e o endereço de
    monitoramento passa a alertar. Não se recomenda.
- **`Q-PAG-2` — A página entra no Guia do GPS?**
  - **(a) Não, e ganha nota nas Novidades — confirmada.** É como estão "Unidades" e "Assistente do
    Edital".
  - **(b) Ganha um tutorial**, o primeiro do papel Administrador institucional.
- **`Q-PAG-3` — O ambiente comprometido vira pendência em Minhas atividades?**
  - **(a) Não — confirmada.** O alerta é do monitor externo, e quem resolve é a infraestrutura.
  - **(b) Sim, para o Administrador institucional.** Pede natureza nova na derivação e linha na
    matriz de cobertura, e faz a página inicial depender da leitura do diagnóstico.
- **`Q-PAG-4` — O relatório nomeia quem o gerou?**
  - **(a) Sim, e só essa pessoa — confirmada.** Um anexo de checklist diz quem o emitiu. Quem pediu
    cada verificação e quem informou o recebimento constam como "pessoa", sem nome.
  - **(b) Ninguém é nomeado.** O relatório fica sem dado pessoal algum, e a autoria se lê na trilha.

---

## Assumptions

- **A `222` é implementada antes.** Esta feature não tem como existir sem a leitura consolidada, a
  execução com origem e autor e o catálogo com os textos. Os nomes do veredito e das situações são
  os da `222`: se mudarem lá, mudam aqui sem outra decisão.
- **A ordem dos grupos é a da saída do comando da `222`**, e não a do protótipo, que punha as
  rotinas e o correio antes. Quem está com a página aberta e fala com quem está no terminal lê as
  duas na mesma ordem. O que pede ação já está no alto, no veredito e nas capacidades.
- **O grupo do correio é apresentado pelos cinco degraus.** As linhas da configuração, da conexão e
  da entrada dos candidatos são os degraus um, dois e cinco, e não aparecem uma segunda vez. A fila
  dos avisos vem logo depois, como linha do mesmo grupo.
- **O recebimento tem três respostas**, e não só "chegou". Sem "não chegou", a falta de resposta
  seria ambígua entre esquecimento e mensagem perdida; e "chegou ao lixo eletrônico" é o caso que
  mais importa a quem vai escrever para candidatos.
- **O recebimento é declaração de quem pediu**, sem código a digitar. É o nível "confirmado por
  pessoa" da `222`, e a referência na mensagem serve para a pessoa reconhecer qual teste é.
- **O relatório é composto pelo compositor dos documentos gerenciais**, o do relatório do Edital e
  do consolidado, que já é PDF/A e já desenha cartões e tabelas. É o décimo sétimo tipo do lote de
  conformidade na base desta spec; outra frente sem merge já acrescenta um, e a contagem final
  depende da ordem dos merges.
- **O relatório registra o resumo do arquivo na trilha.** O parecer pediu o relatório; o resumo é o
  que permite, depois, conferir que o anexo do checklist é o que o sistema gerou.
- **A verificação pedida roda dentro do pedido da página**, e a pessoa espera até meio minuto. O
  servidor de aplicação do manual admite pedidos de até dois minutos.
- **O registro das mensagens de teste é apagado em 90 dias** pela limpeza que a `222` cria, que
  ganha uma parte. Não é dado normativo, e a trilha guarda o fato.
- **Em homologação com configuração de produção, a página diz "produção".** O que distingue os dois
  ambientes na tela e no relatório é o endereço público do sistema, que acompanha a identificação.
- **O GPS ainda não está em produção.** Não há quem migrar, e a autorização expressa da `FR-12501` é
  o registro de quem tem o papel em homologação.
