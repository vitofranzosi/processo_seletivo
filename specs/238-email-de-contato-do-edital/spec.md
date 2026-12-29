# Feature Specification: Contato do Edital e direcionamento das respostas

**Feature Branch**: `238-email-de-contato-do-edital`

**Created**: 2026-12-28

**Status**: Aprovada pelo usuário em 28/12/2026, na 3ª versão, com ordem de implementar. Implementada no #770, na `main` desde 29/12/2026. O SC-7407, que é humano, foi conferido pelo usuário na homologação em 29/12/2026.

**Input**: Cada Edital passa a declarar o seu contato: um e-mail obrigatório, um telefone opcional, que pode ser WhatsApp, e um
horário de atendimento opcional. O contato é conteúdo normativo: gera um item do Edital, entra no resumo do PDF e, depois da publicação, só
muda por Retificação. O sistema continua enviando por uma conta SMTP institucional única, e a resposta do candidato vai ao e-mail do contato, pelo cabeçalho `Reply-To`. Edital sem
contato e mensagem sem Edital usam no `Reply-To` o endereço do `From`. O `PORTAL_ATENDIMENTO` deixa de existir: o atendimento é o do Edital
ou, na falta dele, o da unidade.

> **Faixa de identificadores.** Esta spec abre em **FR-14000**, **SC-7400** e **UX-4100**. Nasceu como `234`, e foi renumerada em 29/12/2026,
> antes do PR: a `main` já tinha outra `234` (o link da TV), e os PRs abertos #768 e #769 usam da `235` à `237`. O teto foi medido de novo
> nesse dia, na `main` (`c159426f`) e nesses dois PRs, que vão até o requisito treze mil novecentos e cinquenta e um, o critério sete mil
> trezentos e seis e a diretriz quatro mil e três. As decisões começam em `D-001`.

## Por que esta feature existe

O GPS envia tudo por uma conta institucional (`DEFAULT_FROM_EMAIL`), e nenhuma mensagem leva `Reply-To`. Quem responde escreve para a
conta de envio, que não atende ninguém. Quem sabe responder é a comissão de cada processo seletivo, e o Edital já diz como falar com ela,
mas em texto livre, que o sistema não consegue usar.

Falta também o endereço certo dentro da mensagem. A carta da convocação diz *"Em caso de dúvida, fale com…"* e, sem canal cadastrado na
unidade, imprime o valor da instalação (`PORTAL_ATENDIMENTO`), que no ambiente local é um endereço de exemplo.

O contato vira dado estruturado do Edital. Dele saem o item do documento, a linha do resumo, a página pública, a linha de dúvidas das
mensagens e o `Reply-To`.

### O que já existe, e por que não basta

| O que existe | De quem é | Por que não atende |
|---|---|---|
| Canal de atendimento da unidade (`109`, FR-3211) | Unidade | Um só para todos os Editais da unidade. É opcional e aceita telefone ou página |
| `PORTAL_ATENDIMENTO` | Instalação | Um só para o sistema, mudado só no servidor. Sai com esta entrega |
| Canal lido do texto do Edital (`070`) | Edital, em texto livre | É achado por busca no texto, pode faltar ou ser mais de um, e não é campo |

**Este pedido revê uma decisão anterior.** Em 11/11/2026, a 5ª decisão da `156` escolheu o canal da unidade, *"sem campo da comissão"*
(FR-6415). Agora cada Edital tem o seu.

### O que não muda

- As situações em que o sistema envia mensagem (FR-084 da `010`), quem recebe cada uma e quando.
- A frase *"Esta mensagem é automática; não responda."*, que permanece em todas as mensagens (D-004).
- O servidor, a conta, a senha e o `From`, um só por instalação (FR-3215 da `109`).
- O correio de homologação e a lista `CORREIO_REAL_PERMITIDOS` (`195`).
- O conteúdo, o PDF e as versões de todo Edital já publicado.

## Decisões do usuário (28/12/2026)

1. O contato é **ato normativo**: alterá-lo depois da publicação exige Retificação.
2. Ele gera um **item no Edital**, em "Informações gerais", e uma linha no **resumo do Edital**, ambos no PDF.
3. O escopo inclui **telefone**, fixo ou celular, com máscara, opcional, e a indicação de que o número **é WhatsApp**. O item é montado com o
   que foi informado.
4. As mensagens **continuam dizendo** que são automáticas e que não se deve responder. O `Reply-To` serve a quem responder mesmo assim.
5. A **página pública** mostra o contato.
6. Aceita-se endereço **fora do domínio do Ifes**, com orientação para usar caixa institucional.
7. Edital antigo ainda **não publicado** não publica sem contato. A dispensa vale só para os **já publicados**.
8. Depois da publicação, o contato segue a **cadeia atual da Retificação**: Elaborador, Homologador e Publicador. Gestor e presidência não
   ganham acesso a ela.
9. O item **mantém a palavra "exclusivamente"**, ciente do efeito no assistente de dúvidas.
10. O `PORTAL_ATENDIMENTO` é **eliminado**. Vale o contato do Edital e, quando não houver, o canal da unidade.
11. O contato ganha um campo opcional de **horário de atendimento** (29/12/2026). A versão anterior desta spec o deixava fora do escopo.

O exemplo institucional que serve de modelo ao item:

> *Quaisquer dúvidas sobre o Processo Seletivo e sobre este Edital deverão ser esclarecidas exclusivamente pelo e-mail:
> selecaoextensao.cefor@ifes.edu.br ou pelo whatsapp: (27) 3198-0925.*

## Mapa dos envios

Varredura da `main` em 28/12/2026. Os remetentes são os declarados em `backend/tests/test_situacoes_de_mensagem.py`, que reprova um
módulo novo que envie sem estar na lista. "Contato" é o e-mail do contato do Edital.

| Mensagem | Módulo que envia | Edital | `Reply-To` |
|---|---|---|---|
| Código para entrar, retomar a participação ou acrescentar endereço | `identidade` | Nenhum | `From` |
| Aviso de mudança de endereço da conta | `identidade` | Nenhum | `From` |
| Avisos da recuperação de acesso, do pedido e da conclusão (`237`) | `identidade` | Nenhum | `From` |
| Código para cancelar a inscrição ou renunciar à vaga | `identidade` | Indireto, pela inscrição | Contato (D-006) |
| Confirmação do envio da inscrição | `inscricoes` | Direto | Contato |
| Aviso de cancelamento da inscrição | `inscricoes` | Direto | Contato |
| Recibo da renúncia e aviso de renúncia sem efeito | `inscricoes` | Direto | Contato |
| Convocação por mensagem individual, inicial ou corrigida | `convocacao` | Direto | Contato |
| Aviso de resultado, de chamada e do passo da Etapa | `avisos` (despacho) | Direto | Contato |
| Aviso de pendência documental | `avisos` (despacho) | Direto | Contato |
| Aviso da convocação publicada, lembrete e comprovante de recebimento | `avisos` (despacho) | Direto | Contato |
| Aviso do desfecho da convocação e aviso de agenda | `avisos` (despacho) | Direto | Contato |
| Aviso de programação a quem avalia | `avisos` (despacho) | Direto | Contato |
| Aviso operacional de CPF coincidente, à presidência ou aos Gestores | `coincidencias` | Direto | Contato |
| Mensagem de teste do ambiente | `diagnostico` | Nenhum | `From` |

- **Recursos e formalização não enviam e-mail próprio.** O que o candidato recebe sobre resultado sai como aviso; a conferência
  documental sai como aviso de pendência.
- **O despacho dos avisos é periódico**, e uma execução leva mensagens de vários Editais pela mesma conexão. É o ponto em que o contato de
  um Edital poderia vazar para outro.
- **A `233` (PR #764, aberto)** acrescenta o convite para acompanhar um Edital, que segue o contato dele, e um código de acesso ao painel,
  que pode reunir vários Editais e segue o `From`. Quem for mergeada depois ajusta a tabela.

## Retirada do `PORTAL_ATENDIMENTO`

É um texto livre da instalação, sem tela que o edite e obrigatório para subir em produção. Cada uso dele passa a ter outra fonte:

| Onde aparece hoje | De onde o canal passa a vir |
|---|---|
| Avisos, lembretes, pendências, desfechos, comprovante, carta da convocação, mensagens da renúncia; telas de convocação, renúncia, acompanhamento e falha de arquivo; prévia do rodapé; assistente de dúvidas | Edital; senão, unidade do Edital |
| Mensagem de cancelamento da inscrição | Edital; senão, unidade do Edital |
| "Meus dados", com CPF ou data de nascimento congelados | Edital da inscrição enviada mais recente; senão, unidade dele. Sempre há uma: é o envio que congela |
| Aviso de mudança de endereço da conta | O mesmo; sem inscrição enviada, o canal das unidades |
| Avisos da recuperação de acesso (`237`) | A unidade que registrou o pedido, porque é ela que pode encerrá-lo |
| Limite de pedidos de código, ao entrar | Seleção a caminho da qual a pessoa se identifica; sem ela, o canal das unidades |
| Participação anterior não confirmada | O mesmo da linha acima, **nunca** o Edital da participação encontrada (FR-14052) |

"Canal das unidades" é o da unidade ativa. Com mais de uma, são todos, cada um com a sigla da sua unidade, porque o sistema não tem como
escolher por quem lê. Hoje só o Cefor está cadastrado, e **sem canal**: ele precisa ser preenchido antes da atualização.

## User Scenarios & Testing *(mandatory)*

### User Story 1: o Edital diz com quem falar (Priority: P1)

O Gestor cria o Edital e informa o e-mail da comissão. O Elaborador acrescenta o telefone, marca que é WhatsApp e vê, na composição, o item
como sairá no documento. Publicado, o PDF traz o item em "Informações gerais" e uma linha no resumo, e a página pública mostra o contato.

**Why this priority**: é a fonte de tudo. Sem o dado no Edital, não há item, resumo nem `Reply-To`.

**Independent Test**: publicar três Editais (só e-mail; e-mail e telefone; e-mail e WhatsApp) e comparar prévia, PDF e página pública.

**Acceptance Scenarios**:

1. **Given** a tela de criação, **When** o Gestor informa um e-mail de contato válido, **Then** o Edital é criado com ele.
2. **Given** a tela de criação ou a API, **When** o e-mail falta ou não é válido, **Then** a criação é recusada, o erro aponta o campo, e
   nem Processo nem Edital é gravado.
3. **Given** só o e-mail informado, **When** o documento é gerado, **Then** o item cita só o e-mail.
4. **Given** e-mail e telefone que não é WhatsApp, **When** o documento é gerado, **Then** o item diz "ou pelo telefone".
5. **Given** e-mail e telefone marcado como WhatsApp, **When** o documento é gerado, **Then** o item diz "ou pelo WhatsApp".
6. **Given** um telefone sem DDD válido ou incompleto, **When** a equipe salva, **Then** é recusado, com o que foi digitado de volta no
   campo.
7. **Given** um Edital publicado com contato, **When** se lê o resumo do PDF, **Then** há uma linha de dúvidas com o contato e o número do
   item.
8. **Given** o horário de atendimento informado, com ou sem telefone, **When** o documento é gerado, **Then** o item termina com a frase do
   horário, e a linha do resumo também o traz.

---

### User Story 2: a resposta do candidato chega a quem conduz o Edital (Priority: P1)

Ana recebe a confirmação da inscrição. Ela diz que é automática e que não se deve responder, e informa o e-mail da comissão para dúvidas.
Ana responde mesmo assim, e o programa de e-mail já traz o endereço da comissão. O remetente continua sendo a conta do sistema.

**Why this priority**: é o pedido original. Hoje essas respostas se perdem.

**Independent Test**: em dois Editais com contatos diferentes, provocar uma mensagem em cada um e ler os cabeçalhos e o corpo no coletor.

**Acceptance Scenarios**:

1. **Given** um Edital com contato, **When** uma mensagem dele sai, **Then** `From` é o remetente configurado, `To` é o destinatário e
   `Reply-To` é o e-mail do contato.
2. **Given** dois Editais com contatos diferentes, **When** uma só execução do despacho envia avisos dos dois, **Then** cada mensagem leva o
   contato do seu Edital.
3. **Given** um Edital com contato, **When** a mensagem sai, **Then** ela mantém a frase de que é automática e não deve ser respondida.
4. **Given** um Edital com contato, **When** a carta da convocação diz *"Em caso de dúvida, fale com…"*, **Then** traz o e-mail do contato, e
   não o canal da unidade nem o da instalação.

---

### User Story 3: o que já foi publicado continua funcionando (Priority: P1)

Um Edital publicado antes desta entrega não tem contato. Ele segue recebendo inscrição e avisando, e o documento dele não muda. O código de
acesso à conta também não muda.

**Why this priority**: a homologação tem Editais em andamento, e o e-mail é o único meio de entrada do candidato.

**Independent Test**: num Edital publicado sem contato, percorrer inscrição, aviso, convocação e uma Retificação de outro assunto; pedir um
código de acesso; ler os cabeçalhos.

**Acceptance Scenarios**:

1. **Given** um Edital publicado sem contato, **When** uma mensagem dele sai, **Then** o `Reply-To` é o endereço do `From`, e o texto é o de
   hoje.
2. **Given** um pedido de código de acesso, **When** a mensagem sai, **Then** o `Reply-To` é o endereço do `From`.
3. **Given** o remetente trocado na configuração, **When** a próxima mensagem sem contato sai, **Then** `From` e `Reply-To` trazem o novo.
4. **Given** um Edital publicado sem contato, **When** a equipe retifica outro ponto, **Then** a Retificação não é impedida pela falta dele.
5. **Given** a homologação com `CORREIO_REAL_PERMITIDOS` preenchida, **When** sai mensagem a destinatário fora da lista, **Then** ela fica só
   no coletor, ainda que o contato do Edital esteja na lista.

---

### User Story 4: o rascunho antigo recebe o contato antes de publicar (Priority: P2)

Um Edital em elaboração, criado antes desta entrega, não tem contato. A Revisão diz que falta e leva ao campo. Informado, ele segue.

**Why this priority**: sem isso, um Edital novo sairia sem o item que passou a ser obrigatório.

**Independent Test**: tentar submeter, homologar e publicar Editais sem contato em cada estado anterior à publicação.

**Acceptance Scenarios**:

1. **Given** um Edital em elaboração sem contato, **When** a equipe o submete, **Then** é recusado, e a Revisão aponta o campo.
2. **Given** um Edital em revisão ou homologado sem contato, **When** se tenta homologar ou publicar, **Then** é recusado, e a mensagem diz
   como devolvê-lo à elaboração.

---

### User Story 5: a equipe corrige o contato por Retificação (Priority: P2)

A comissão mudou de caixa postal com as inscrições abertas. O Elaborador abre uma Retificação, troca o e-mail, e ela é homologada e
publicada. A partir da vigência, as mensagens levam o endereço novo. O mesmo caminho serve ao Edital publicado que nunca teve contato.

**Why this priority**: um endereço errado não pode ficar até o fim do certame.

**Independent Test**: num Edital publicado, retificar o contato entre dois avisos e comparar documento, versões, cabeçalhos e página pública.

**Acceptance Scenarios**:

1. **Given** um Edital publicado, **When** alguém tenta mudar o contato fora de uma Retificação, **Then** não há caminho, na tela nem na API.
2. **Given** uma Retificação do contato publicada e vigente, **When** sai uma mensagem, inclusive um aviso que já esperava na fila, **Then**
   o `Reply-To` é o novo.
3. **Given** uma Retificação publicada com vigência futura, **When** sai uma mensagem antes dela, **Then** o `Reply-To` é o anterior.
4. **Given** uma Retificação do contato, **When** se compara com a versão anterior, **Then** a mudança aparece com o valor de antes e o de
   depois, e a versão anterior e o documento dela continuam idênticos.
5. **Given** um Edital publicado com contato, **When** uma Retificação tenta apagar o e-mail, **Then** é recusada. O telefone pode sair.

### User Story 6: a conta do candidato tem a quem recorrer sem canal da instalação (Priority: P2)

Ana enviou uma inscrição e percebe um erro no CPF. A tela, que não a deixa corrigir, manda falar com o contato do Edital em que ela se
inscreveu. Bruno ainda não tem inscrição e esbarra no limite de códigos: a tela mostra o canal do Cefor.

**Why this priority**: são os pontos em que a pessoa já está travada. Retirar o canal antigo sem outro no lugar a deixaria sem saída.

**Independent Test**: com a variável ausente, percorrer as seis linhas da tabela da retirada, com uma e com duas unidades ativas.

**Acceptance Scenarios**:

1. **Given** inscrição enviada num Edital com contato, **When** a pessoa abre "Meus dados", **Then** lê o e-mail do contato desse Edital.
2. **Given** inscrição enviada num Edital sem contato, **When** abre "Meus dados", **Then** lê o canal da unidade dele.
3. **Given** quem se identifica a partir de uma seleção, **When** esbarra no limite de códigos, **Then** lê o contato dessa seleção.
4. **Given** uma participação anterior encontrada pelo endereço, **When** a tela pede o CPF, **Then** o canal mostrado é o mesmo que se
   mostraria sem ela.
5. **Given** a instalação sem `PORTAL_ATENDIMENTO`, **When** o sistema sobe em produção, **Then** sobe.
6. **Given** o cadastro de uma unidade ativa, **When** é salvo sem canal, **Then** é recusado, com o erro no campo.

### Edge Cases

- **Unidade ativa ainda sem canal depois da atualização.** O sistema não inventa um: a linha some da mensagem, a tela diz "o atendimento
  institucional", e o Diagnóstico acusa a unidade (FR-14054).
- **Inscrição mais recente num Edital encerrado há muito tempo.** O contato dele pode não ser mais lido. É aceito; o Edital continua sendo o
  vínculo mais certo da pessoa.
- **O texto livre já traz a frase das dúvidas.** Vários Editais e cinco modelos do GPS a trazem. O documento diria duas vezes, talvez com
  endereços diferentes. A Revisão adverte e mostra os dois lado a lado (FR-14017), sem impedir.
- **Horários diferentes para o e-mail e para o WhatsApp.** O campo é um só, em texto livre, e a frase vale para o contato inteiro. Quem precisa
  distinguir escreve nele, como em *"WhatsApp: das 8h às 17h"*.
- **Horário já com ponto final.** O item não o repete.
- **Telefone fixo com WhatsApp.** É aceito: o número do exemplo institucional é um.
- **0800, ramal ou número de fora do Brasil.** Não cabem no campo. Vão no texto livre.
- **Telefone retirado.** A marca de WhatsApp sai junto.
- **"Informações gerais" sem texto livre.** A seção sai com o item. Num Edital já publicado que não a tinha, as seções seguintes avançam um
  número no documento retificado.
- **Edital publicado antes da apresentação por perguntas (`069`).** O documento retificado dele leva o item na seção correspondente e não
  tem resumo.
- **Contato retificado entre a confirmação e o envio de um aviso.** O texto congelado pode citar o anterior; o `Reply-To` já é o novo
  (D-003). O texto não se reescreve.
- **Contato errado depois da publicação.** As respostas vão ao endereço errado até a Retificação entrar em vigor. É o preço de ele ser
  normativo (D-001).
- **Mensagem devolvida por endereço inexistente.** Volta para a conta de envio, como hoje.
- **Remetente com nome de exibição, ou vazio.** O fallback usa o mesmo valor do `From`. Vazio só existe fora de produção; a mensagem sai sem
  `Reply-To`, como hoje.
- **O contato é uma caixa que não existe.** O sistema não tem como saber.
- **"Informações gerais" sem texto.** Antes a seção não saía; agora sai, pelo item, e as seções seguintes andam um número. A comissão que
  digitou a numeração à mão recebe a recusa que já existe na publicação (`065`), com o parágrafo a corrigir. A Retificação que declara o contato
  num Edital antigo sem essa seção também desloca os números, e ali isso é aviso, e não recusa.

## Requirements *(mandatory)*

### Functional Requirements

#### A. Os dados do contato

- **FR-14000**: Cada Edital DEVE ter o seu contato, com um **e-mail**, um **telefone** opcional e a indicação de que o telefone **é
  WhatsApp**, e um **horário de atendimento** opcional. Editais diferentes PODEM ter contatos diferentes ou o mesmo.
- **FR-14001**: Criar Edital DEVE exigir o e-mail em todos os caminhos: a criação do Processo com o primeiro Edital, a criação de outro
  Edital e a API. A recusa DEVE ser do domínio, e NÃO DEVE deixar nada gravado.
- **FR-14002**: O e-mail DEVE ser um único endereço válido, sem nome de exibição, de até 254 caracteres e sem quebra de linha. Espaços nas
  pontas DEVEM ser retirados. Qualquer domínio DEVE ser aceito.
- **FR-14003**: O telefone, quando informado, DEVE seguir a regra da `206` (FR-11006, FR-11007 e FR-11010): DDD existente, fixo ou celular,
  guardado numa forma só. Número recusado NÃO DEVE ser corrigido pelo sistema.
- **FR-14004**: A indicação de WhatsApp só DEVE existir com telefone, fixo ou celular. Sem marcação, o número é lido como telefone.
- **FR-14005**: O e-mail DEVE trazer a ajuda: *"E-mail responsável pelo atendimento aos candidatos, esclarecimento de dúvidas e suporte
  relacionado a este Edital. Ele sai no texto do Edital, e as respostas às mensagens do sistema serão direcionadas a ele. Use uma caixa
  institucional, e não o e-mail de uma pessoa."*
- **FR-14006**: O sistema NÃO DEVE pedir nem guardar credencial, servidor ou permissão de envio associados ao contato.
- **FR-14007**: Reaproveitamento, importação e modelo de Edital NÃO DEVEM levar o contato da origem nem substituir o do destino.
- **FR-14008**: Os dados de demonstração e de treinamento DEVEM usar e-mails de domínio reservado, que não alcancem caixa real.
- **FR-14009**: O horário de atendimento DEVE ser texto livre, numa linha só, de até 150 caracteres, e NÃO DEVE depender do telefone. Espaços a
  mais e quebras de linha digitados DEVEM virar um espaço. O sistema NÃO DEVE interpretar o horário nem usá-lo em prazo ou envio.

#### B. O item do Edital, a prévia e o resumo

- **FR-14010**: O documento DEVE trazer, na seção "Informações gerais", um item numerado com o título **"Dúvidas e contato"**, gerado do dado
  estruturado, depois do texto livre da seção. Ele DEVE sair ainda que o texto livre esteja vazio.
- **FR-14011**: O texto do item DEVE ser um destes, conforme o que foi informado:

  | Informado | Texto |
  |---|---|
  | Só o e-mail | *"Quaisquer dúvidas sobre o Processo Seletivo e sobre este Edital deverão ser esclarecidas exclusivamente pelo e-mail: ‹e-mail›."* |
  | E-mail e telefone | *"… exclusivamente pelo e-mail: ‹e-mail› ou pelo telefone: ‹número›."* |
  | E-mail e WhatsApp | *"… exclusivamente pelo e-mail: ‹e-mail› ou pelo WhatsApp: ‹número›."* |
  | Horário, em qualquer dos casos | O texto acima, seguido de *"Horário de atendimento: ‹horário›."* |

- **FR-14012**: O número DEVE sair formatado, como em *(27) 3198-0925*.
- **FR-14013**: A composição DEVE mostrar a prévia do item, gerada pela mesma regra que o documento usa.
- **FR-14014**: O **resumo do Edital** no PDF DEVE ganhar a linha **"Dúvidas"**, com o e-mail, o telefone ou WhatsApp e o horário quando
  houver, e a remissão ao número do item, como as demais linhas (FR-1370 da `069`).
- **FR-14015**: Sem contato declarado, item e linha do resumo NÃO DEVEM sair, e o documento DEVE ser igual ao de hoje.
- **FR-14016**: O texto do item NÃO DEVE ser editável. Complemento DEVE ir no texto livre da seção.
- **FR-14017**: A Revisão DEVE advertir, sem impedir, quando um texto livre do Edital trouxer e-mail ou telefone de dúvidas, repetido ou
  diferente do contato, e DEVE mostrar os dois lado a lado.
- **FR-14018**: Os modelos de Edital do GPS que trazem essa frase DEVEM ganhar versão nova sem ela. A versão já lançada NÃO DEVE mudar.

#### C. O contato como conteúdo normativo

- **FR-14020**: O contato DEVE integrar o conteúdo publicado, a versão, a comparação entre versões, a homologação, o documento e a API pública
  de leitura.
- **FR-14021**: Antes da publicação, o contato DEVE ser editável na composição, por quem já a edita, enquanto o Edital estiver em elaboração.
- **FR-14022**: Depois da publicação, o contato DEVE mudar só por **Retificação**, com a cadeia, as permissões, a autoria e a trilha que ela já
  tem. NÃO DEVE haver outro caminho de alteração. Nenhum papel
  DEVE ganhar permissão nova (decisão 8).
- **FR-14023**: Edital ainda não publicado e sem e-mail de contato NÃO DEVE ser submetido, homologado nem publicado. A recusa DEVE dizer o que
  falta e como voltar à elaboração.
- **FR-14024**: Edital publicado antes desta entrega DEVE ser lido como **contato não declarado**, sem valor inventado. A falta NÃO DEVE
  impedir leitura, inscrição, envio nem Retificação de outro assunto.
- **FR-14025**: A Retificação DEVE poder declarar o contato num Edital publicado sem ele. Declarado, o e-mail NÃO DEVE poder ser apagado, só
  substituído; o telefone e o horário PODEM ser acrescentados, trocados ou retirados.
- **FR-14026**: Publicações, versões e documentos anteriores NÃO DEVEM mudar.

#### D. O `Reply-To`

- **FR-14030**: Toda mensagem do sistema DEVE sair com um `Reply-To` de um único endereço, definido nesta ordem: o e-mail do contato do Edital
  da mensagem; na falta dele ou do Edital, o endereço efetivamente usado no `From` daquela mensagem.
- **FR-14031**: O endereço do fallback DEVE vir da configuração em vigor e NÃO DEVE estar escrito no código.
- **FR-14032**: O contato NÃO DEVE alterar o `From`, a autenticação, o servidor nem os destinatários.
- **FR-14033**: O contato DEVE ser o da versão do Edital **vigente no momento de cada tentativa de envio** (D-003), resolvido mensagem a
  mensagem. Mensagens que saem pela mesma conexão NÃO DEVEM compartilhar contato.
- **FR-14034**: A regra da FR-14030 DEVE existir num lugar só, usado por todos os remetentes. Remetente que não a use DEVE reprovar a suíte.
- **FR-14035**: Os códigos para cancelar a inscrição e para renunciar à vaga DEVEM usar o contato do Edital da inscrição. Os demais códigos, o
  aviso de mudança de endereço e a mensagem de teste DEVEM usar o fallback (D-006).
- **FR-14036**: A lista de destinatários reais da homologação DEVE continuar olhando só os destinatários. A cópia no coletor DEVE levar os
  mesmos cabeçalhos.

#### E. O que as mensagens e as telas dizem

- **FR-14040**: Toda mensagem DEVE manter a frase de que é automática e não deve ser respondida. Nenhuma DEVE convidar a responder nem
  mencionar o `Reply-To`.
- **FR-14041**: Onde uma mensagem ou tela de um Edital cita o canal de atendimento, a ordem DEVE ser: o contato do Edital, o canal da
  unidade dele. Isto alcança a carta da convocação e o aviso de cancelamento da inscrição.
- **FR-14042**: Nas mensagens e nas telas da conta, a frase DEVE citar o e-mail do contato. O telefone e o horário ficam no documento e nas páginas
  (D-005).
- **FR-14043**: O texto de aviso já confirmado NÃO DEVE mudar (FR-3216 da `109`).
- **FR-14044**: A página pública da seleção DEVE mostrar o contato da versão vigente, com o telefone ou WhatsApp e o horário quando
  houver. Sem contato, NÃO DEVE mudar.
- **FR-14045**: O assistente de dúvidas DEVE usar o contato declarado como canal do Edital, antes do que encontrar no texto. Texto com canal
  diferente DEVE continuar gerando ponto para revisão (FR-1440 da `070`).

#### F. A retirada do `PORTAL_ATENDIMENTO`

- **FR-14050**: O sistema NÃO DEVE mais ler, exigir nem documentar `PORTAL_ATENDIMENTO`. Se a variável continuar no ambiente, DEVE ser ignorada,
  sem impedir a subida.
- **FR-14051**: As telas e mensagens da conta do candidato DEVEM tirar o canal das fontes da tabela "Retirada do `PORTAL_ATENDIMENTO`", na
  ordem dela.
- **FR-14052**: Antes de a pessoa provar quem é, o canal mostrado NÃO DEVE depender do endereço informado nem de participação encontrada por
  ele, porque revelaria em que Edital alguém se inscreveu.
- **FR-14053**: O canal de atendimento DEVE passar a ser obrigatório na unidade ativa: ao cadastrar, alterar e reativar. A forma
  continua livre: e-mail, telefone ou página (FR-3211 da `109`). A semente de um banco novo PODE omiti-lo, porque o arquivo não o inventa; a
  unidade nasce então como a da FR-14054.
- **FR-14054**: Unidade ativa já registrada sem canal DEVE continuar funcionando, e o Diagnóstico DEVE acusá-la. A atualização NÃO DEVE preencher
  o canal por conta própria.
- **FR-14055**: Sem canal nenhum, a mensagem DEVE omitir a linha da dúvida. A tela, e a mensagem que avisa de um ato que a pessoa pode não ter
  praticado, DEVEM dizer "o atendimento institucional", como já fazem.

### Requisitos de experiência

- **UX-4100**: Na criação, o e-mail aparece junto dos dados do Edital, marcado como obrigatório, com a ajuda e o erro ao lado. Telefone,
  WhatsApp e horário aparecem ali como opcionais.
- **UX-4101**: O telefone é formatado durante a digitação e aceita número colado. Sem JavaScript, o campo funciona, e a conferência é do
  servidor.
- **UX-4102**: A marca de WhatsApp é uma caixa de seleção, *"Este número é WhatsApp"*, ligada ao telefone e sem efeito enquanto ele está vazio.
- **UX-4103**: No Edital publicado, a página da gestão mostra o contato e diz que ele se altera por Retificação. Sem contato, diz que não foi
  declarado, que as respostas vão ao remetente do sistema e que as mensagens citam o canal da unidade.

### Key Entities

- **Contato do Edital**: e-mail, telefone opcional, a indicação de WhatsApp e horário de atendimento opcional. Conteúdo
  normativo do Edital, presente em toda publicação nova e "não declarado" nas anteriores.
- **Unidade**: o canal de atendimento, que já existe, passa a ser obrigatório na unidade ativa.
- **Remetente**: a configuração de envio da instalação, sem mudança.

## Requisitos de segurança e proteção de dados

- **O `Reply-To` recebe dado pessoal.** O candidato pode responder com CPF e documento. Trocar o contato redireciona essas respostas; por
  isso a troca passa pela homologação e pela publicação da Retificação.
- **O contato é público e permanente.** Fica no documento e nas versões. Deve ser de um setor, e não de uma pessoa; a ajuda diz isso.
- **Cabeçalho não se injeta.** Quebra de linha e lista de endereços são recusadas na entrada (FR-14002).
- **Nada novo vai ao registro técnico.** A falha de envio continua sem endereço (FR-1279 da `066`).
- **A equivalência do pedido de código continua** (FR-083 da `010`): a resposta da tela não depende do `Reply-To`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-7400**: Em 100% das linhas do mapa dos envios, `From`, `To` e `Reply-To` lidos da mensagem montada são os que a tabela diz, com
  contato e sem contato.
- **SC-7401**: Nenhum caminho cria Edital, nem publica um pela primeira vez, sem e-mail de contato válido.
- **SC-7402**: Nas três combinações da FR-14011, a prévia, o item do PDF, a linha do resumo e a página pública trazem o mesmo contato.
- **SC-7403**: Numa execução do despacho com avisos de Editais diferentes, nenhuma mensagem leva o contato de outro.
- **SC-7404**: Com o contato preenchido, trocado ou ausente, servidor, conta e `From` são os mesmos.
- **SC-7405**: Os documentos e versões publicados antes desta entrega mantêm o mesmo resumo criptográfico.
- **SC-7406**: Num Edital sem contato, de unidade com canal, o assunto e o corpo de toda mensagem são idênticos aos de antes.
- **SC-7407**: Na homologação, a resposta a uma mensagem real, num programa de e-mail comum, abre endereçada ao contato do Edital.
- **SC-7408**: Nenhuma mensagem de Edital com contato cita o canal da unidade.
- **SC-7409**: Não resta leitura de `PORTAL_ATENDIMENTO` no sistema, e, com o canal da unidade preenchido, todas as linhas da tabela da retirada
  mostram um canal.

## Cobertura dos critérios do pedido

| Critério do pedido | Onde está |
|---|---|
| 1 a 3: cadastro válido, sem contato e inválido | US1, cenários 1 e 2; FR-14001, FR-14002; SC-7401 |
| 4 e 6: envio com contato, dois Editais | US2, cenários 1 e 2; FR-14030, FR-14033; SC-7403 |
| 5 e 7: Edital legado, mensagem sem Edital | US3, cenários 1 a 3; FR-14030, FR-14031 |
| 8: SMTP global | FR-14032; SC-7404 |
| 9 e 10: cadastro posterior e alteração | US4 e US5; FR-14021 a FR-14025. Depois da publicação, por Retificação |
| 11 e 12: ambientes e lista da homologação | US3, cenário 5; FR-14036 |
| 13: cabeçalhos efetivos | SC-7400, SC-7407 |
| 14: sem regressão | US3; SC-7405, SC-7406 |

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim. Quem cria o Edital informa o contato, e a comissão passa a receber respostas nessa caixa. Lê-la
   acontece fora do GPS.
2. **Gera pendência para Minhas atividades?** Não uma nova. Antes da publicação, a falta aparece na Revisão, como os outros impeditivos.
3. **Altera um fluxo existente?** Sim. A criação ganha um campo obrigatório; a composição e a Retificação ganham o contato.
4. **Muda tutorial ou ajuda contextual?** Sim. O Guia do GPS e os roteiros que criam ou retificam Edital ganham o contato.
5. **Pede procedimento novo?** Sim. Antes de criar o Edital, a comissão define a caixa e quem a lê. **Antes de atualizar
   cada ambiente, o Administrador institucional preenche o canal da unidade**, na tela que já existe. O manual de implantação perde o
   `PORTAL_ATENDIMENTO` e diz que a caixa do remetente recebe só devoluções e respostas sem Edital.

## Análise de impacto

| Área | Impacto |
|---|---|
| Domínio e banco | Campos no Edital e uma migration que só acrescenta, sem valor nos existentes. A obrigatoriedade fica na criação e na publicação, e não no banco |
| Conteúdo publicado | Nova versão do esquema, com degrau que lê o acervo como "não declarado". Entrada no contrato de mutabilidade, como retificável. O precedente direto é o lugar da convocação, da `217` |
| Documento | Lugar gerado novo em "Informações gerais" e linha nova no resumo, sem mexer nos documentos já emitidos |
| Retificação | O contato entra entre os campos retificáveis, na comparação e na Revisão |
| API | O contrato de criação (`specs/001-processo-seletivo-editais/contracts/openapi.yaml`) ganha campo obrigatório: quem cria sem ele é recusado. A leitura pública ganha o contato |
| Avisos, convocação e códigos | Todo remetente passa a resolver o `Reply-To`, e a linha de dúvidas ganha uma fonte antes da unidade. O rodapé não muda |
| Configuração | Sai o `PORTAL_ATENDIMENTO`: das settings, da exigência de produção, do `.env.example`, do README e do manual de implantação |
| Unidades | O canal passa a obrigatório na unidade ativa. A semente continua podendo omiti-lo |
| Conta do candidato | Quatro pontos passam a resolver o canal pelo Edital ou pela unidade |
| Telefone | A regra e a máscara da `206` são hoje do portal e passam a servir também à gestão, sem cópia |
| Correio de homologação e Mailpit | Nenhuma mudança de regra |
| Testes | Todo caso que cria ou publica Edital precisa do contato. São dezenas de fixtures, e é o maior custo mecânico da entrega |

## Decisões

### D-001: O contato é normativo

É a 1ª decisão do usuário. O Edital manda procurar aquele canal, e só aquele; mudar o canal é mudar o Edital. Pela Constituição (II), a
informação normativa tem fonte única, muda por ato próprio e não altera o que já foi publicado. O preço é que corrigir um endereço errado
leva o tempo de uma Retificação.

### D-002: O item é gerado, e não escrito

O mesmo dado precisa sair no documento, no resumo, na página e no `Reply-To`. Texto digitado divergiria do campo na primeira troca. A
Revisão adverte sobre repetição no texto livre sem impedir, como na validade do processo (`187`), porque o sistema não interpreta texto para
bloquear ato.

### D-003: O contato vale no momento do envio

O aviso confirmado antes de uma Retificação e enviado depois dela leva o `Reply-To` novo, porque o anterior deixou de ser o canal do Edital.
Retificação com vigência futura só conta quando entra em vigor.

### D-004: As mensagens continuam pedindo para não responder

É a 4ª decisão do usuário. O canal de dúvidas é o que o Edital declara, e a mensagem o informa. O `Reply-To` evita que se perca a resposta de
quem não leu o aviso, sem transformar resposta de e-mail em meio de atendimento.

### D-005: Na mensagem, só o e-mail

O texto dos avisos é congelado e usado em muitos lugares, e o e-mail é o canal obrigatório e o mesmo do `Reply-To`. O telefone está no
documento e na página, a um clique.

### D-006: Só os códigos ligados a uma inscrição usam o contato

Os códigos para cancelar e renunciar nascem de uma inscrição, que é de um Edital. Os demais são da conta, que não é de Edital nenhum.

### D-007: Sem canal da instalação, a conta usa o vínculo que a pessoa tem

A decisão 10 deixa a conta do candidato sem canal próprio. O vínculo mais certo é o Edital em que ela se inscreveu ou a seleção de onde ela
veio; na falta dos dois, a unidade. O `Reply-To` das mensagens da conta não acompanha essa regra: segue o `From`, como o pedido determina para
mensagem sem Edital.

### D-008: O canal da unidade passa a obrigatório

Ele era opcional porque havia a instalação por baixo. Sem ela, uma unidade sem canal deixaria a pessoa sem a quem recorrer. A exigência que
hoje impede a produção de subir passa para o cadastro da unidade e para o Diagnóstico, porque o registro muda por tela, e não na subida.

## Requisitos vigentes afetados

| Spec | Requisito | O que muda |
|---|---|---|
| `010` | FR-084 | Nada: nenhuma situação nova |
| `066` | FR-1257 | O rodapé fica; o canal que ele informa é o da FR-14041 |
| `069` | FR-1370 | O resumo ganha a linha "Dúvidas" |
| `070` | FR-1440, FR-1441 | O contato declarado é o primeiro canal do Edital. O canal institucional passa a ser só o da unidade |
| `070` | FR-1442 | Nada na regra. O item gerado contém "exclusivamente", e o ponto passa a aparecer em todo Edital (decisão 9) |
| `109` | FR-3211 | O canal da unidade ativa passa de opcional a obrigatório |
| `109` | FR-3212, FR-3213 | O contato do Edital vem antes do canal da unidade, e a recaída na instalação sai |
| `109` | FR-3214, FR-3215 | Caem o canal da instalação na conta e a exigência dele em produção. O correio continua um só |
| `156` | FR-6415 | Cai o *"nenhum campo de contato da comissão"*; a ordem passa a ser Edital e unidade |

As notas de revisão nessas specs entram com a implementação, e não com este documento.

## Assumptions

- O servidor institucional aceita `Reply-To` diferente do `From`. Comprovado na homologação em 29/12/2026 (SC-7407).
- A comissão tem uma caixa institucional e alguém que a leia.
- O sistema não está em produção, e a mudança no contrato de criação da API não precisa de transição.
- Nenhuma dependência nova é necessária.

## Out of Scope

- Conta, servidor ou `From` por Edital ou por unidade.
- Receber, guardar ou responder no GPS as respostas dos candidatos.
- Enviar mensagem por WhatsApp ou SMS.
- Verificar se a caixa ou o número existe, é lido ou tem WhatsApp.
- Horário estruturado por dia da semana, ou um horário para cada meio de contato.
- Mais de um e-mail ou telefone por Edital, por assunto ou por Perfil.
- O contato nas peças de divulgação, que usam o canal da unidade (FR-3820 da `119`).

## Perguntas a validar

Nenhuma em aberto. As da 2ª versão foram respondidas em 28/12/2026 (decisões 8 a 10). A regra da conta do candidato (D-007) e a
obrigatoriedade do canal da unidade (D-008) decorrem da decisão 10 e são validadas com a aprovação desta spec.

**Falta um dado, que não é da spec:** o canal de atendimento do Cefor, para o cadastro da unidade em cada ambiente.
