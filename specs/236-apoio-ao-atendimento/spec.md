# Feature Specification: Apoio ao atendimento

**Feature Branch**: `claude/gps-support-journey-41ad2a`, sobre a `235`

**Created**: 2026-12-28

**Status**: Aprovada em 28/12/2026, com o protótipo e os refinamentos

**Input**: a [auditoria de suporte](../../doc/auditoria-suporte-ao-usuario-2026-12-28.md) e o [protótipo](../../doc/auditoria-suporte-ao-usuario-2026-12-28/prototipo/index.html). Quem lê o e-mail do Edital precisa saber o que
aconteceu com a pessoa que escreveu, sem pedir a ninguém que consulte o banco. O usuário fixou o limite: **não é sistema de chamados**. A pergunta chega e a resposta sai pelo e-mail do Edital.

> **Faixa de identificadores.** Abre em **FR-13800** e **SC-7200**, na centena seguinte à da `235`. Decisões de outras features são citadas pelo assunto.

## Clarifications

### Session 2026-12-28

- **Nome.** *Apoio ao atendimento*, porque também serve a dúvidas de servidores e de membros da comissão. O código da página de erro é o *código de referência*.
- **Consultar e reenviar são permissões separadas.** O papel de apoio só consulta. CPF completo continua no ato com motivo que já existe, na ficha da inscrição. Não há exportação.
- **Fato, hipótese e orientação** não se misturam, e ausência de registro nunca é dita como ausência de tentativa.
- **Primeira versão enxuta**: seções na mesma página, os registros mais recentes e um filtro por Edital, em vez de abas e muitos filtros.
- **Resposta sugerida** com modelos fixos, sem envio automático.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Achar quem escreveu (Priority: P1)

Quem lê o e-mail do Edital tem um nome, um endereço, um protocolo ou um código de referência. Digita o que tem e chega à pessoa, sem saber em que Edital ela está.

**Independent Test**: procurar a mesma pessoa pelos cinco dados e chegar sempre a ela; procurar quem é de outra unidade e não achar.

1. **Given** uma pessoa com inscrição na unidade, **When** se procura por parte do nome ou do e-mail, pelo CPF ou pelo protocolo da inscrição, do recurso ou da renúncia, **Then** ela aparece.
2. **Given** um endereço que recebeu códigos e nunca entrou, **When** se procura por parte dele, **Then** ele aparece à parte, com quantos pedidos e o que o correio respondeu.
3. **Given** alguém que só tem inscrição em outra unidade, **When** se procura por qualquer dado, **Then** a resposta é a de quem não existe.

### User Story 2 — Entender o que aconteceu com a pessoa (Priority: P1)

A página da pessoa responde em ordem: um resumo; se ela consegue entrar; as inscrições e o que pode fazer em cada uma; as mensagens; e a linha do tempo, com o que foi recusado.

**Independent Test**: refazer o roteiro da Carla e responder "valeu?" sem sair da página.

1. **Given** uma inscrição enviada cuja confirmação não saiu, **When** a página abre, **Then** o resumo diz as duas coisas, **and** a mensagem aparece como não enviada, com o endereço e o motivo.
2. **Given** tentativas recusadas antes do envio, **When** se lê a linha do tempo, **Then** cada uma está no lugar dela, com a hora e o que faltou.
3. **Given** um convocado cujo endereço o correio recusa, **When** a página abre, **Then** a primeira coisa que ela diz é que ele pode não conseguir entrar e qual prazo corre, **and** não manda orientá-lo a entrar no portal.
4. **Given** uma ação que não está disponível, **When** se lê a inscrição, **Then** a página diz por quê, pela mesma regra do portal.

### User Story 3 — Partir do código de referência (Priority: P1)

Joana manda o código que leu na página de erro. A equipe vê o que ela fazia, quando, e em que pé está a inscrição, e sabe o que dizer à infraestrutura.

1. **Given** uma falha registrada, **When** se procura pelo código, com ou sem traço, **Then** aparecem o instante, o ato, a pessoa, a situação da inscrição hoje, o fim das inscrições e se a mesma falha atingiu mais gente.
2. **Given** um código que não está nos registros, **When** se procura por ele, **Then** a página diz que ele pode estar só no registro técnico, e a quem encaminhar.

### User Story 4 — Responder a alguém da equipe (Priority: P2)

Rafael, da comissão, diz que a tarefa dele não aparece. A página diz de que ele participa, o que depende dele agora e, se nada depende, o que ele espera.

1. **Given** um membro alocado a uma Etapa sem inscrição distribuída, **When** se abre a página dele, **Then** ela diz a alocação e que nenhuma inscrição foi distribuída a ele.
2. **Given** alguém com o acesso suspenso, **When** se abre a página, **Then** é a primeira coisa que ela diz.

### User Story 5 — Responder e, com permissão, reenviar (Priority: P2)

1. **Given** uma situação comum, **When** se abre a resposta sugerida, **Then** há um texto montado só com fatos registrados, para copiar, **and** o aviso de enviá-lo ao endereço cadastrado.
2. **Given** a permissão de reenviar e uma confirmação que não saiu, **When** a pessoa a reenvia, **Then** a mensagem vai ao e-mail da inscrição e o ato fica na trilha com o nome de quem o fez.
3. **Given** só a permissão de consultar, **When** a página abre, **Then** não há botão que envie nada.

### Edge Cases

- **EC-1** A pessoa tem inscrição em duas unidades: cada unidade vê as suas, e a página não diz que há outras.
- **EC-2** A conta não tem inscrição em unidade nenhuma: só se acha pelo e-mail inteiro. Não há unidade que a delimite.
- **EC-3** Duas contas com o mesmo CPF, uma delas com inscrição na unidade: a procura pelo CPF mostra as duas, e a página de cada uma leva à outra. A página diz que o CPF é o que cada conta informou, e não afirma que são da mesma pessoa.
- **EC-4** Nenhum registro: a página diz "nenhuma tentativa registrada", e lembra que o que não chegou ao GPS não aparece.
- **EC-5** Muitos registros: aparecem os 20 mais recentes, e "ver todos" traz até 500.
- **EC-6** A pessoa conseguiu usar um código depois da recusa do correio: não há impedimento a anunciar.
- **EC-7** O Edital em que alguém da equipe trabalha ainda não foi publicado: quem não pode ler rascunho vê que há trabalho, e não de qual Edital.

## Requirements *(mandatory)*

### A. Quem consulta

- **FR-13800**: A consulta MUST pedir permissão própria, `apoio:consultar`, dada ao papel novo **Apoio ao atendimento** e ao Gestor. O papel novo MUST NOT ter outra permissão.
  *(Emendada pela `237`, FR-13920, em 28/12/2026, por decisão do usuário: o papel também registra o pedido de recuperação de acesso, que outra pessoa aprova.)*
- **FR-13801**: O alcance MUST ser a unidade de quem consulta: a pessoa com inscrição em Edital dela, e só essas inscrições. Quem só tem inscrição em outra unidade MUST responder como inexistente. A conta sem inscrição em unidade nenhuma MUST ser alcançada só pelo
  e-mail inteiro ou, quando o CPF informado é o de alguém com inscrição na unidade, pelo CPF (decisão 002 do `research.md`): é quem entrou e não começou, ou entrou com um segundo e-mail.
- **FR-13802**: Abrir a página de uma pessoa, de um endereço, de alguém da equipe ou de um código MUST ir à trilha, com quem abriu e quando, e MUST aparecer na Trilha da unidade. O endereço MUST NOT ir à trilha. Reabrir em 15 minutos
  MUST NOT repetir o registro.
- **FR-13803**: Nada nas páginas de consulta MUST alterar inscrição, documento, prazo, conta ou acesso. *(A recuperação de acesso, da `237`, tem página e permissões próprias; a da pessoa só leva a ela.)*

### B. Procurar

- **FR-13810**: Uma busca só MUST aceitar parte do nome ou do e-mail, com ao menos três letras; CPF inteiro; protocolo inteiro da inscrição, do recurso ou da renúncia; e código de referência. O nome MUST ser achado sem
  acento e por palavras, em qualquer ordem.
- **FR-13811**: O termo MUST NOT ir no endereço da página. A lista MUST trazer no máximo 20 pessoas e dizer quando havia mais.
- **FR-13812**: A lista MUST mostrar o CPF mascarado e o suficiente para distinguir homônimos: o e-mail e as inscrições na unidade.
- **FR-13813**: Endereços que pediram código e nunca concluíram a autenticação MUST aparecer à parte, enquanto durar a guarda, inclusive quando o código foi pedido para acrescentar o endereço a uma conta que já existe. A página do endereço MUST dizer a causa que está registrada: recusado, não saiu, não se sabe se saiu, limite da rede, limite do endereço, código errado ou não usado. Quando o domínio difere por pouco de um domínio comum, a página MUST dizê-lo como possibilidade.
- **FR-13814**: Quando muitos códigos deixam de sair na última hora, a página de procura MUST avisar que há indício de falha no envio.

### C. A pessoa

- **FR-13820**: A página MUST abrir com um resumo em frases, montado só do que está registrado. O resumo MUST dizer toda convocação, aberta ou não, e tudo o que a pessoa precisa fazer com prazo, antes do recurso, que é opcional. Com mais de uma inscrição, cada frase MUST dizer o Edital.
  *(Emendada em 29/12/2026, pela segunda rodada da auditoria: cabiam só os dois prazos mais próximos, sem o Edital, e dois recursos escondiam a convocação.)*
- **FR-13821**: A página MUST dizer se a pessoa consegue entrar, a partir da última resposta do correio a cada e-mail da conta e do último código usado. A recusa posterior ao último uso, em todos os e-mails, MUST ser dita como impedimento
  provável, e nunca como certeza.
- **FR-13822**: Com impedimento provável e prazo correndo — convocação, recurso ou inscrição não enviada —, o aviso MUST vir antes de tudo, com o prazo e o telefone da inscrição, e a página MUST NOT orientar a entrar no portal.
- **FR-13823**: Cada inscrição MUST dizer a situação, inclusive a decisão sobre CPF coincidente que lhe tirou o efeito, nas palavras do portal, e levar às páginas que já existem, quando quem consulta puder abri-las.
- **FR-13824**: Para cada inscrição, a página MUST dizer o que a pessoa pode fazer agora e por que não pode o resto, **pelas mesmas regras do portal**: enviar, cancelar, recorrer, ver a convocação, preencher o Requerimento de Matrícula e renunciar. Da convocação, MUST dizer a situação de cada documento e, no devolvido, o motivo
  que a comissão escreveu para a pessoa. O resumo e a resposta sugerida MUST dizer o mesmo próximo passo que a página da convocação mostra, e MUST NOT cobrar prazo de quem já entregou tudo o que se pediu.
  A renúncia MUST vencer o resultado da convocação, como no portal. Com resultado registrado, documento nenhum MUST aparecer à espera de conferência, e o prazo de recurso MUST dizer de que resultado é, e que não é do da convocação. O que não cabe mais — documento ou requerimento depois do prazo ou do resultado, recurso de inscrição sem efeito, espera num Edital cancelado — MUST ser dito como tal, e nunca como coisa a fazer.
  *(Emendada em 29/12/2026, pela segunda rodada da auditoria: quem renunciou depois do aceite aparecia só com "aceite", e o indeferido lia "à espera de conferência" ao lado de um recurso da classificação.)*
- **FR-13825**: As mensagens MUST reunir as da fila de avisos e as outras, cada uma com um resultado em palavras e, ao abrir, endereço, tentativas, motivo e identificador. "Aceita" MUST NOT ser dita como entregue. Código usado MUST ser dito
  como mensagem recebida.
- **FR-13826**: A linha do tempo MUST reunir pedidos e uso de código, tentativas não concluídas e os atos da pessoa, com hora e resultado, 20 por vez, com filtro por Edital.
- **FR-13827**: A página MUST lembrar que o que não chegou ao GPS não aparece.
- **FR-13828**: Os motivos MUST ser escritos em frase. Motivo sem frase conhecida MUST aparecer como recusa por uma regra, com o código, e nunca vazio.

### D. O código de referência

- **FR-13830**: A página do código MUST dizer quando, o que se fazia, quem, a situação da inscrição hoje, o fim das inscrições do Edital e quantas pessoas tiveram a mesma falha na mesma hora.
- **FR-13831**: A página MUST trazer o identificador da requisição, para a infraestrutura, e MUST NOT trazer a causa técnica.
- **FR-13832**: Falha sem Edital conhecido MUST aparecer sem dizer a pessoa, a quem não a alcança.

### E. A equipe

- **FR-13840**: A página de alguém da equipe MUST dizer os papéis na unidade, as comissões, as alocações e a designação, com desde quando; se o acesso está suspenso; e a última entrada. Em cada Etapa, MUST dizer quantas inscrições foram distribuídas a ela: é o que explica a tela vazia.
- **FR-13841**: A página MUST dizer o que depende da pessoa agora, o que está impedido e o que ela espera, **pela mesma derivação de Minhas atividades**.
- **FR-13842**: Trabalho em Edital não publicado MUST NOT ser nomeado a quem não pode lê-lo.

### F. Responder

- **FR-13850**: A página MUST oferecer resposta sugerida nas situações comuns, por modelo fixo, só com fatos registrados e sem CPF, telefone ou nota. Ao endereço sem conta, a resposta MUST seguir a causa registrada. MUST dizer que a resposta vai ao endereço cadastrado.
- **FR-13851**: Reenviar a confirmação da inscrição MUST pedir `apoio:reenviar`, do Gestor, e valer só quando nenhuma tentativa foi aceita. A mensagem MUST ir ao e-mail principal da conta (`237`, FR-13912), e a tentativa, à trilha, com quem a pediu.
  *Revisa a `FR-8364` da `181`, que a reservava à titular.*
- **FR-13852**: O GPS MUST NOT enviar a resposta sugerida, nem registrar pergunta, resposta ou andamento.

### G. As telas que já existem

- **FR-13860**: A busca da lista de inscrições de um Edital MUST aceitar o e-mail.
- **FR-13861**: A página do aviso MUST mostrar, por destinatário, o endereço usado, quando foi a última tentativa e o motivo da recusa.
- **FR-13862**: A ficha da inscrição MUST levar à página da pessoa, a quem tem a permissão.

## Success Criteria *(mandatory)*

- **SC-7200**: Repetidas as 29 perguntas da auditoria, nenhuma depende de terminal, e as que continuam sem resposta são só as que esperam decisão institucional ou o que não chega ao GPS.
- **SC-7201**: Do que está no e-mail até a página da pessoa são dois gestos: digitar e escolher.
- **SC-7202**: A página de uma pessoa com 10 inscrições, 60 mensagens e 300 registros abre com no máximo 1,5 vez as consultas da pessoa com o mesmo número de inscrições e nenhum registro.
- **SC-7203**: Nenhuma página nova mostra CPF completo, código de acesso, nome de arquivo recusado ou pilha de erro.
- **SC-7204**: A página cabe em 375 px sem rolagem horizontal.

## Avaliação de LGPD *(exigida pela Constituição, princípio III)*

- **Finalidade:** responder ao titular e instruir recurso. Nenhum dado novo é coletado.
- **Acesso:** permissão própria, restrita à unidade, com registro de cada página aberta. Conta sem inscrição alguma e endereço que nunca entrou não têm unidade, e qualquer uma os alcança. O papel de apoio não lê documento, não vê CPF completo e não decide nada.
- **Minimização:** CPF mascarado; telefone só quando há impedimento com prazo; termo de busca fora do endereço e fora da trilha.
- **Terceiros:** o endereço sem conta pode ser de outra pessoa; aparece por no máximo 60 dias. A resposta sugerida lembra que quem escreve pode não ser o titular.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. Quem já responde ao e-mail do Edital passa a ter onde olhar.
2. **Gera pendência para Minhas atividades?** Não. Consultar é por iniciativa, e nada aqui tem prazo.
3. **Altera um fluxo existente?** Dois acréscimos: a busca de inscrições aceita e-mail, e o aviso mostra endereço e motivo.
4. **Muda tutorial ou ajuda contextual?** Não. O item novo da barra se explica na própria página.
5. **Pede procedimento novo?** Sim: conceder o papel a quem lê o e-mail do Edital, na tela de acessos. E o que fazer com quem perdeu o e-mail, que está em estudo à parte.

## O que esta feature não cobre, deliberadamente

- **Chamados**: fila, situação, responsável ou conversa.
- **Entrar como a pessoa.** A página responde o que a tela dela diria.
- **Alterar cadastro ou trocar e-mail**: é a frente de recuperação de acesso.
- **O histórico no portal**, para o próprio candidato, e a sugestão de domínio na tela de acesso. São evoluções do portal.
- **O e-mail de contato por Edital**, de outra frente.
- **Abas, exportação e mais filtros**, até o uso pedir.

## Assumptions

- A `235` está na mesma entrega: sem ela, a página não tem o que dizer da porta de entrada.
- O volume é o do Cefor; a procura por parte do nome não pede índice próprio.
