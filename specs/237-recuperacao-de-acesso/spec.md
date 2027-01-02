# Feature Specification: Recuperação de acesso de quem perdeu o e-mail

**Feature Branch**: `claude/recuperacao-de-acesso-2f591b`, sobre `claude/gps-support-journey-41ad2a`

**Created**: 2026-12-28

**Status**: aprovada pelo usuário em 28/12/2026 ("Aprovo o conjunto, e o Apoio pode registrar o pedido"), com plano, tarefas e análise, e implementada no mesmo dia. Pendentes: a medida humana da SC-7306 e a validação institucional

**Input**: o [estudo](../../doc/estudo-recuperacao-de-acesso-2026-12-28.md), as decisões do usuário e a redução de escopo, todos de 28/12/2026: "Priorize o autosserviço e a prevenção. A recuperação institucional deve ser o último recurso, para quem realmente precisa
recuperar uma participação existente."

**Depende de**: `235` e `236`, no PR [vitofranzosi/processo_seletivo#768](https://github.com/vitofranzosi/processo_seletivo/pull/768), sem merge e em homologação.

> **Faixa de identificadores.** Abre em **FR-13900** e **SC-7300**, na centena seguinte à da `236`. Decisões de outras features são citadas pelo assunto.

## Por que esta feature existe

Ana se inscreveu com o e-mail do trabalho e saiu do emprego. Foi convocada, com 48 horas para enviar os documentos, e o código de acesso vai para uma caixa que ela não abre mais. Nenhuma tela do GPS resolve: com outro e-mail, ela ganha uma conta vazia.

Há também um defeito de hoje, reproduzido em 28/12/2026: quem troca de e-mail e remove o antigo continua exposto. Quem ficar com a caixa antiga e souber o CPF entra na conta.

### Cada situação, e o que se faz

| Situação | Tratamento |
|---|---|
| Ainda tem a caixa, ou outro e-mail na conta, ou o portal aberto num aparelho | A própria pessoa resolve, em "Acesso à conta" |
| Conta sem inscrição | Entra com outro e-mail. Sem fluxo |
| Só inscrição começada | Entra com outro e-mail e recomeça. O CPF não impede. Perde o que digitou e anexou. Com o período encerrado, não perde nada: ela já não podia ser enviada |
| **Inscrição enviada e todos os e-mails perdidos** | **Recuperação institucional** |
| Qualquer e-mail que saiu da conta | Não a abre mais e não recebe mais nada dela |

### Palavras

**Pedir** é registrar que a prova foi conferida; **aprovar** é outra pessoa decidir; **efetivar** é o instante em que a titular entra com o e-mail novo e o acesso muda.

## Clarifications

### Session 2026-12-28

- **Inegociável, pelo usuário:** duas pessoas distintas; prova de identidade; código no e-mail novo; sessões encerradas; trilha; aviso ao e-mail antigo, sem poder de reverter; e o e-mail perdido fora de todos os caminhos de entrada.
- **Prova:** documento oficial original com foto, presencialmente; ou requerimento com assinatura eletrônica verificável, no gov.br ou por certificado equivalente aceito.
- **Prazo:** decisão à parte, da autoridade competente. O pedido não suspende prazo nem reserva vaga.
- **O que a redução tirou**, item a item, está em [research.md](research.md): virou procedimento, espera, ou deixou de ser preciso.

Resolvidas sem consulta, pelo que o usuário já disse ou pela convenção da casa:

- Q: O e-mail que a própria pessoa remove segue a mesma regra do perdido? → A: Sim: "não abre mais a conta anterior, por nenhum caminho".
- Q: Por que ainda pedir o CPF? → A: Se alguém errar o e-mail novo, ou a conta, é ele que impede um estranho de entrar. A tela já existe.
- Q: Quem tem outra pessoa pedindo por si? → A: Vai no motivo, que fica na trilha, com o nome e o fundamento.
- Q: Quem tem o papel Apoio ao atendimento pode registrar o pedido? → A: **Sim, por decisão do usuário** (28/12/2026: "Aprovo o conjunto, e o Apoio pode registrar o pedido"). O Gestor aprova.
- Q: Pedido não aprovado vence? → A: Não. Ele não abre nada, e a equipe o encerra. Só a aprovação vence.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Não perder o acesso (Priority: P1)

Bruno envia a inscrição e lê um convite para cadastrar um segundo e-mail. Ana, na tela do código, lê o que tentar e com quem falar.

**Independent Test**: enviar inscrição com um e-mail só, ver o convite e vê-lo sumir com o segundo; pedir código para endereço com e sem conta e ler a mesma orientação.

1. **Given** uma inscrição enviada e um e-mail só, **When** se abre o comprovante ou "Minhas inscrições", **Then** há um convite facultativo, com o aviso de que o e-mail do trabalho ou da escola pode deixar de existir.
2. **Given** a tela do código, **When** qualquer endereço foi informado, **Then** ela orienta quem não abre mais aquele e-mail, com as mesmas palavras.
3. **Given** a lista vazia, **When** ela aparece, **Then** pergunta se a pessoa já se inscreveu com outro e-mail e diz com quem falar.

### User Story 2 — O e-mail que saiu não vale mais (Priority: P1)

Bruno troca de e-mail e remove o antigo, da empresa. A caixa vai a outro funcionário, que não entra na conta de Bruno nem recebe nada dela.

**Independent Test**: remover o e-mail com um aviso na fila e uma sessão aberta em outro navegador; conferir que o aviso vai ao principal, a sessão caiu e o e-mail removido, com o CPF, abre uma conta nova.

1. **Given** um e-mail removido, **When** alguém prova aquela caixa, **Then** não vê convite de participação anterior e ganha a própria conta.
2. **Given** a remoção, **When** se usa uma sessão aberta antes em outro aparelho, **Then** ela não vale mais, como se ninguém tivesse entrado, **and** a de quem removeu continua.
3. **Given** um aviso confirmado antes e ainda não enviado, **When** ele sai, **Then** vai ao principal, **and** o registro diz para onde foi.
4. **Given** a confirmação da inscrição reenviada depois, **When** ela sai, **Then** vai ao principal, **and** a ficha e o comprovante guardam o endereço da época.

### User Story 3 — Ana volta à conta (Priority: P1)

Ana escreve de um e-mail novo, com o requerimento assinado. Lúcia, do Apoio ao atendimento, confere e registra o pedido. Paulo, Gestor, aprova. Ana entra pela tela de sempre com o e-mail novo, informa o código e o CPF e abre a convocação.

**Independent Test**: percorrer o caso inteiro pelas telas, com três pessoas, até enviar o documento da convocação.

1. **Given** uma conta com inscrição enviada, **When** Lúcia registra o pedido, **Then** ele espera outra pessoa, **and** nada muda no acesso.
2. **Given** o pedido de uma Gestora, **When** ela mesma tenta aprová-lo, **Then** é recusado, na tela e em envio montado à mão.
3. **Given** a aprovação, **When** Ana informa o código e o CPF, **Then** só o e-mail novo abre a conta, ele é o principal, **and** as sessões de antes caíram.
4. **Given** que Ana já tinha entrado com o e-mail novo e ficado com uma conta vazia, **When** ela confirma, **Then** resta uma conta só.
5. **Given** a recuperação, **When** se comparam inscrições, documentos, ordem e prazos, **Then** nada mudou.

### User Story 4 — A titular fica sabendo (Priority: P1)

Alguém se passa por Carla. O aviso chega ao e-mail dela no pedido, ela fala com o contato, e a equipe encerra o pedido.

**Independent Test**: registrar e aprovar um pedido, encerrá-lo e conferir que o e-mail novo não entra; efetivar outro e conferir que não há como reverter.

1. **Given** um pedido registrado, **When** ele nasce, **Then** todos os e-mails da conta recebem o aviso, com o contato.
2. **Given** um pedido ou uma aprovação ainda não usada, **When** a equipe a encerra com motivo, **Then** o e-mail novo não abre a conta.
3. **Given** uma recuperação efetivada por engano, **When** a titular prova quem é, **Then** ela passa por nova recuperação, que remove o e-mail anterior.

### Edge Cases

- **EC-1 A unidade tem um só Gestor.** O Apoio pede e ele aprova. Se ele tem os dois papéis sozinho, quem administra os acessos dá um deles a outra pessoa.
- **EC-2 A titular é da equipe, ou parente de quem atende.** Não pede nem aprova o próprio caso. É regra do procedimento: o GPS não tem como saber, e a segunda pessoa e a trilha continuam valendo.
- **EC-3 O e-mail novo abre outra conta com inscrição, ou ganha uma antes da entrada.** É recusado, e nada muda. Contas com inscrição não se juntam (`FR-056` da `010`): a pessoa informa outro.
- **EC-4 O e-mail novo foi digitado errado.** O código chega a um estranho, e o CPF o impede. A equipe encerra e registra outro.
- **EC-5 O CPF da inscrição está errado.** A pessoa não consegue confirmar. Corrigi-lo está fora desta feature.
- **EC-6 A caixa antiga volta a abrir antes da entrada.** A pessoa entra por ela, e a equipe encerra o pedido.
- **EC-7 O golpista entra antes de a titular ler o aviso.** Ele pode praticar atos, até sem volta. É o risco que resta, e a razão da prova e das duas pessoas.
- **EC-8 Uma mensagem está sendo entregue no instante em que o e-mail sai.** Ela não volta. A pessoa a vê no portal.
- **EC-9 Dois atos ao mesmo tempo**, como encerrar e entrar: vale o primeiro, e quem chega depois lê o que aconteceu.

## Requirements *(mandatory)*

### A. Prevenir e orientar

- **FR-13900**: Quem tem inscrição enviada e um e-mail só MUST ver, no comprovante e em "Minhas inscrições", um convite facultativo a cadastrar outro. O convite MUST dizer que o e-mail do trabalho ou da escola pode deixar de existir e que os avisos vão ao
  principal, com texto igual para todos.
- **FR-13901**: A tela do código MUST orientar quem não abre mais aquele e-mail: entrar por outro da conta; usar um aparelho com o portal aberto; ou, se já enviou inscrição, falar com o atendimento. MUST ser igual para todo endereço (`FR-021` da `010`).
  *(Emendada pela `288` em 01/01/2027, por decisão do usuário: a pergunta fica à vista, e as três orientações abrem com um toque.)*
- **FR-13902**: A lista vazia MUST perguntar se a pessoa já se inscreveu com outro e-mail e dizer com quem falar. O contato MUST ser o do atendimento que o portal já usa.

### B. O e-mail que saiu da conta

- **FR-13910**: O e-mail que saiu da conta, removido pela pessoa ou pela recuperação, MUST NOT abri-la por caminho algum: código, participação anterior ou retomada. Quem o provar MUST ter a própria conta (`FR-057` da `010`).
- **FR-13911**: A saída de um e-mail MUST encerrar as sessões da conta abertas antes, em qualquer aparelho. Na remoção pela própria pessoa, a sessão em que ela está MUST continuar.
- **FR-13912**: Mensagem ao candidato MUST ir a e-mail que ainda é da conta. Vale para a confirmação da inscrição e o reenvio dela, para o aviso de CPF coincidente e para o aviso já confirmado e não enviado, ou a tentar de novo: MUST ir ao principal, e o
  registro do envio MUST dizer para onde foi. A única exceção é o último aviso, da FR-13941.
- **FR-13913**: O endereço gravado na inscrição, no comprovante e na confirmação de cada aviso MUST ficar como está.

### C. Pedir e aprovar

- **FR-13920**: Pedir e aprovar MUST ser permissões distintas. Pedir MUST ser do Apoio ao atendimento e do Gestor; aprovar, só do Gestor. Quem pediu MUST NOT aprovar o mesmo pedido, em caso nenhum.
- **FR-13921**: Só a conta com inscrição enviada e não cancelada, e com todas as inscrições na unidade de quem atende, MUST poder ser recuperada. Nas outras, a página MUST dizer o que fazer, sem revelar que há inscrição noutra unidade, e MUST levar à outra conta com o mesmo CPF, quando a unidade a alcança (EC-3 da `236`). A conferência MUST se repetir na aprovação. Conta fora do alcance MUST
  responder como inexistente (`FR-13801` da `236`).
- **FR-13922**: O pedido MUST trazer o e-mail novo, qual das duas provas foi conferida, quando a pessoa pediu e o motivo. A data MUST NOT ser futura. O GPS MUST NOT receber arquivo, e a página MUST dizer isso. *Revisto em 29/12/2026 pela `240`: recebe o requerimento assinado, e só ele; cópia de documento continua proibida.*
- **FR-13923**: O e-mail novo MUST ser recusado se já for da conta ou se abrir outra conta com inscrição. No segundo caso, a recusa MUST NOT dizer por quê. A conferência MUST se repetir na efetivação.
- **FR-13924**: Cada conta e cada e-mail novo MUST ter no máximo um pedido em aberto. A aprovação vencida MUST NOT impedir outro.
- **FR-13925**: Antes de aprovar, a pessoa MUST ver o pedido, quem o fez, os prazos correndo, e o último uso e a última resposta do correio a cada e-mail, com o caminho para a linha do tempo. MUST ser dito que são fatos, e que todos os e-mails de hoje sairão.
- **FR-13926**: Quem pode pedir ou aprovar MUST poder encerrar, com motivo, o pedido ou a aprovação ainda não usada. Encerrado, MUST NOT voltar.
- **FR-13927**: A aprovação não usada MUST vencer em cinco dias corridos.
- **FR-13928**: A página MUST mostrar data e hora do recebimento, do pedido, da aprovação e da efetivação, e MUST dizer que o pedido não suspende prazo nem reserva vaga. MUST NOT calcular nem sugerir devolução de prazo.

### D. Entrar

- **FR-13930**: Nada no acesso MUST mudar antes de a pessoa provar o e-mail novo por código e confirmar o CPF da conta. O convite MUST dizer que a instituição aprovou aquele e-mail. Os limites MUST ser os de hoje (`FR-052a` a `FR-052c` da `010`), e recusar ou
  errar MUST NOT gastar a aprovação.
- **FR-13931**: Numa operação só, a efetivação MUST tornar o e-mail aprovado o único da conta e encerrar as sessões. Prova de e-mail ou convite de antes dela MUST NOT servir para a conta, nem em outro aparelho. Conta vazia que o e-mail aprovado já abria
  MUST ser juntada, e outro e-mail que ela tivesse MUST NOT passar.
- **FR-13932**: A recuperação MUST NOT mudar inscrição, documento, resposta, ordem, desfecho, vaga nem prazo.

### E. Avisar

- **FR-13940**: O pedido MUST avisar todos os e-mails da conta: o que foi pedido, que nada mudou ainda e com quem falar.
- **FR-13941**: A efetivação MUST avisar todos os e-mails que saíram, pela última vez, e dizer que desfazer pede nova prova.
- **FR-13942**: Os avisos MUST mostrar o e-mail novo encoberto e MUST NOT trazer link que altere algo. A falha ao enviá-los MUST NOT desfazer o ato.
- **FR-13943**: MUST NOT haver ação de reverter. Desfazer MUST ser outra recuperação.

### F. Registrar

- **FR-13950**: Pedir, aprovar, encerrar e efetivar MUST ir à trilha, na mesma transação, com autor, instante, prova e motivo. Quem efetiva MUST ser a titular.
- **FR-13951**: A trilha MUST NOT trazer e-mail, CPF nem telefone, e o campo do motivo MUST lembrar de não os escrever.

### Key Entities

- **Recuperação**: a conta, a unidade, o e-mail novo, a prova, o motivo, quem pediu, aprovou ou encerrou, e quando. À espera, aprovada, efetivada ou encerrada.
- **Conta da titular**: a que já existe, com o instante a partir do qual as sessões valem.

## Success Criteria *(mandatory)*

- **SC-7300**: O caso da Ana se refaz pelas telas, sem terminal nem banco, até o documento enviado na convocação.
- **SC-7301**: Retirado qualquer um dos quatro — pedido, aprovação por outra pessoa, código no e-mail novo e CPF —, a entrada não acontece.
- **SC-7302**: Com um e-mail que saiu e o CPF da titular, ninguém entra na conta por nenhuma porta do portal; e nenhuma sessão de antes vale.
- **SC-7303**: Depois da saída do e-mail, zero mensagens da conta vão a ele, conferidos todos os tipos de mensagem ao candidato, salvo o último aviso.
- **SC-7304**: Comparados antes e depois da recuperação, inscrições, documentos, ordem, vagas, prazos e endereços históricos são idênticos.
- **SC-7305**: Nenhum evento da trilha traz e-mail, CPF ou telefone.
- **SC-7306**: Com a prova em mãos, duas pessoas que nunca usaram a página concluem pedido e aprovação em até 5 minutos. *(Humana.)*

## O que muda em outras specs, na implementação

| Spec | O que muda |
|---|---|
| `010`, `FR-090` | O texto abaixo |
| `010`, `FR-050` e `FR-053` | O convite só alcança conta sem e-mail provado, ou com recuperação aprovada |
| `010`, `FR-054` e `FR-018b` | Na recuperação, só o e-mail aprovado passa e é o principal, e o aviso vai a todos os que saem |
| `010`, `FR-084` | Mais uma situação de envio, o pedido de recuperação: dezoito. A confirmação vai ao principal |
| `066`, `FR-1250` e `FR-1253` | O endereço confirmado vale enquanto for da conta |
| `181`, `FR-8363` e `FR-8364`; `236`, `FR-13851` | A confirmação tentada de novo vai ao principal |
| `236`, `FR-13800` e `FR-13803` | O Apoio passa a poder pedir a recuperação, numa página própria; as de consulta continuam sem alterar nada |

**Texto final da `FR-090` da `010`:**

> **FR-090**: A recuperação de acesso de quem perdeu todas as credenciais é ato institucional, pedido por uma pessoa e aprovado por outra, com motivo e trilha. A prova DEVE ser a conferência presencial de documento oficial original com foto, ou requerimento
> da titular com assinatura eletrônica verificável, no gov.br ou por certificado equivalente aceito pela instituição, com o e-mail novo no texto assinado. NÃO DEVEM ser usadas perguntas pessoais, combinações de dados cadastrais nem foto ou cópia de documento
> enviada para suporte. O acesso só muda depois de a pessoa provar, por código, o e-mail novo. A tela em que a pessoa não consegue entrar DEVE dizer com quem falar.

## O que depende da instituição, antes da produção

Não impede a implementação. Entra na lista de verificação da produção, e não numa chave do GPS.

- **Que provas e assinaturas valem.** A Lei 14.063/2020, art. 5º, deixa o nível mínimo a ato de cada ente. O do Ifes não foi lido.
- **A regra do prazo.** A Lei 9.784/1999, art. 67: "Salvo motivo de força maior devidamente comprovado, os prazos processuais não se suspendem". Se alcança a convocação, e se perder o e-mail é força maior, é a procuradoria que diz.
- **Representantes e menores**: quem pode pedir, e com que documento.
- **Guarda do requerimento assinado**: por quanto tempo. *Onde e quem lê, a `240` resolveu em 29/12/2026: no GPS, e quem pede ou aprova na unidade.*

## Avaliação de LGPD *(exigida pela Constituição, princípio III)*

- **Finalidade:** devolver à titular o acesso ao que é dela. **Dado novo:** o e-mail novo, antes de ser da conta.
- **Não entram no GPS:** documento, dados de representante além do motivo. *O requerimento assinado entra desde a `240`.*
- **Ganho:** quem ficou com a caixa antiga deixa de receber dado da titular.
- **Retenção:** o e-mail de pedido não efetivado fica no registro. Apagá-lo depois de um ano, como os da `235`, entra antes de o primeiro completar esse prazo.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim, eventual: quem lê o e-mail do Edital pede, e um Gestor aprova, no mesmo dia se há prazo correndo.
2. **Gera pendência para Minhas atividades?** Não. O caso é raro, e quem pede já precisa falar com quem aprova. Fica fora da matriz de cobertura até o uso mostrar pedido esquecido.
3. **Altera um fluxo existente?** Sim: três telas do portal ganham orientação, e a página da pessoa ganha um link. Remover um e-mail passa a encerrar as outras sessões.
4. **Muda tutorial ou ajuda contextual?** Não. Nenhum tutorial cita essas telas.
5. **Pede procedimento novo?** Sim: o [procedimento de uma página](procedimento.md).

## O que esta feature não cobre, deliberadamente

- **Espera:** aprovação por autoridade institucional, que precisa existir antes de a segunda unidade receber inscrições; botão para contestar; Minhas atividades; descarte do e-mail de pedido antigo; e tirar o e-mail antigo do que vai ao ifes-ads, antes de ligar aquela integração.
- **Fora:** corrigir nome ou CPF; entrar com o gov.br; contato por Edital; avisos a mais de um e-mail; mudar ou calcular prazo; receber ou validar o requerimento.

## Assumptions

- O GPS não está em produção e não há conta da época sem login: toda conta nova nasce com e-mail provado.
- Cinco dias bastam para quem tem pressa e cobrem um fim de semana.
- A sessão do portal dura duas semanas, o padrão que o GPS não altera.
