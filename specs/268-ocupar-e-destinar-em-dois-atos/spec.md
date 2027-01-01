# Feature Specification: Ocupar a vaga reservada e passá-la à ampla são dois atos

**Feature Branch**: `claude/ocupar-e-destinar`

**Created**: 2026-12-31

**Status**: direção aprovada pelo usuário em 31/12/2026. **Não implementar ainda**: ele pediu para ver antes os cenários, as consequências para Editais publicados e o que precisa de validação da instituição.

> **Faixa de identificadores.** Abre em **FR-17200**, **SC-10200** e **UX-5700**. Os tetos medidos em 31/12/2026, em todas as branches e cópias de trabalho, com os arquivos sem commit, eram o requisito dezessete mil cento e doze, o critério dez mil cento e seis e a UX cinco mil seiscentos e três, os três da `267`.

## Por que esta feature existe

O Edital pode dizer que a vaga reservada não preenchida passa à ampla concorrência. O GPS conhece duas formas. Numa, a vaga só passa quando não resta aprovado na lista, por um ato próprio, com conferência e prazo de recurso respeitado (`155`). Na outra, chamada aqui de **reversão pelo saldo**, a vaga passa sozinha, dentro do ato de definir quem ocupa. Medido em 31/12/2026, em banco descartável, já com a `265`:

| O que aconteceu | Pelo saldo, hoje | Quando não resta aprovado |
|---|---|---|
| João habilitado, Maria e Pedro eliminados com prazo de recurso aberto, 2 vagas | João é convocado, e a segunda vaga já foi para a ampla | João é convocado, e a segunda vaga fica |
| Maria ganha o recurso depois | Não há vaga para ela | É convocada |
| O único ocupante desiste, e há dois suplentes habilitados na reserva | **A vaga passa à ampla** | A vaga fica, e o suplente é chamado |

A `265` evitou que a vaga passasse com gente ainda por avaliar ou com recurso já interposto. Os três casos acima continuam possíveis, e nenhum ato traz a vaga de volta.

## O que o usuário decidiu

- **Separar os dois atos.** Definir quem ocupa e convocar quem está habilitado não esperam. Passar a vaga à ampla tem condições próprias.
- **A direção para a pergunta que a `155` deixou aberta**: prioridade para os candidatos da própria reserva enquanto houver quem possa ocupar. Encerrar a chamada de suplentes antes disso, só com fundamento aplicável no Edital, autoridade competente, motivo, conferência e registro.
- **Nenhuma autorização genérica** para encerrar uma lista reservada.
- Os impedimentos de prazo, recurso e resultado por refazer ficam.
- Os atos já praticados ficam.
- Reaproveitar o que a `155` construiu.

## Duas entregas

| | O que traz | Depende de validação |
|---|---|---|
| **A** | Pelo saldo, definir quem ocupa deixa de mover vaga. A passagem usa o ato "Destinar à ampla concorrência", que já existe. A condição é não restar quem possa ocupar pela reserva. | Das perguntas 1 e 2 |
| **B** | O encerramento antecipado da chamada de suplentes, com fundamento no Edital. | Das perguntas 3 a 6 |

A entrega A protege a vaga nos três casos medidos. A B só serve ao Edital que permite parar de chamar com gente ainda na lista. Separá-las evita que a proteção espere a discussão jurídica do encerramento.

## Uma lacuna que já existe no ato da `155`

A revisão da `265` viu, pelo código e num teste parcial, que o ato de destinar só pergunta pelos recursos ligados à última classificação. O recurso de quem parou numa classificação anterior não aparece como impedimento. Isso alcança a reversão que já usa o ato, e estendê-lo ao saldo sem corrigir levaria a lacuna junto. Por isso a entrega A corrige as duas formas. **Falta provar o caso até o fim**, com o resultado definitivo divulgado: é a primeira tarefa dela.

## Cenários

Duas vagas na reserva, salvo quando dito.

| # | Situação | Ocupar e convocar | Passar à ampla |
|---|---|---|---|
| C1 | João habilitado; Maria e Pedro eliminados; prazo de recurso aberto | Sim, João | Não. Diz até quando cabe recurso |
| C2 | O mesmo, com recurso de Maria pendente | Sim, João | Não. Diz que há recurso por julgar |
| C3 | Maria ganha o recurso | Sim, João e Maria | Não há vaga sobrando |
| C4 | Prazo encerrado, ninguém recorreu, resultado definitivo | Sim, João | Sim, 1 vaga, com conferência |
| C5 | O ocupante desiste, e há suplente habilitado na reserva | O suplente é chamado | Não |
| C6 | O ocupante desiste, e não resta ninguém na reserva | — | Sim |
| C7 | Há classificados na reserva além do limite de chamada, e o Edital admite chamar mais | Chamar mais pessoas da lista | Não |
| C8 | O mesmo, e o Edital **não** admite chamar mais | Não há quem chamar | **Não, e a vaga fica sem saída pelo GPS.** Ver a pergunta 2 |
| C9 | Sobram suplentes, e o Edital permite encerrar a chamada (entrega B) | — | Só depois do encerramento registrado |
| C10 | Alguém da reserva ainda vai fazer a Etapa seguinte | Sim, quem já está habilitado | Não |
| C11 | Ninguém se inscreveu na reserva | — | Sim, com o resultado definitivo |
| C12 | Quem parou na primeira classificação recorre, e a vaga é da segunda | Sim, quem já está habilitado | Não, até o recurso ser julgado e a primeira classificação o ler |

O **C10** muda o que a `265` faz: hoje a definição inteira espera, e a convocação de quem está habilitado espera junto.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Convocar quem tem direito sem gastar a vaga dos outros (Priority: P1)

Helena define quem ocupa as vagas da reserva. João está habilitado e pode ser convocado. A segunda vaga continua na reserva, e a tela diz por que ela ainda não pode passar à ampla.

**Why this priority**: é o dano que não se desfaz.

**Independent Test**: o mesmo certame, com a reversão pelo saldo, do C1 ao C4.

1. **Given** o C1, **When** Helena define a ocupação, **Then** nenhuma vaga sai da reserva e João pode ser convocado.
2. **Given** o C1, **When** ela procura passar a vaga, **Then** lê o impedimento e até quando ele dura.
3. **Given** o C3, **When** ela define de novo, **Then** Maria ocupa a segunda vaga e pode ser convocada.
4. **Given** o C4, **When** ela confere e confirma a passagem, **Then** uma vaga passa à ampla, com autoria, motivo e a frase do Edital.

### User Story 2 — O suplente da reserva vem antes da ampla (Priority: P1)

**Why this priority**: hoje a desistência leva a vaga embora com suplente habilitado esperando.

**Independent Test**: C5, C6 e C7.

1. **Given** o C5, **When** a desistência é registrada e a ocupação é refeita, **Then** a vaga continua na reserva e a tela leva à chamada do suplente.
2. **Given** o C6, **When** Helena abre a ocupação, **Then** a passagem é oferecida.

### User Story 3 — Encerrar a chamada de suplentes com fundamento (Priority: P2, entrega B)

O Edital tem cláusula que permite parar de chamar suplentes. Quem tem autoridade registra o encerramento, cita o item e dá o motivo. Só então a vaga pode passar.

**Why this priority**: atende poucos Editais, e a regra precisa da instituição.

**Independent Test**: C9, com e sem a previsão no Edital.

1. **Given** um Edital sem a previsão, **When** se procura encerrar a chamada, **Then** o ato não existe na tela, e o comando o recusa.
2. **Given** a previsão declarada, **When** se confere o encerramento, **Then** a tela diz quantas pessoas ainda poderiam ocupar a vaga e deixarão de ser chamadas.

### Edge Cases

- **Vagas já passadas antes desta mudança.** Continuam passadas e contam como tais. Nada é recalculado.
- **Edital cuja reversão a comissão transcreveu do texto** (`184`). Segue a mesma regra.
- **Sorteio sem ninguém na reserva.** O ato próprio já trata isso na outra forma, e passa a valer no saldo.
- **Duas reservas com vaga sobrando.** Uma passagem pode levar à ampla quem ocupava outra reserva. A outra precisa ser refeita antes da própria passagem, como a `155` já exige.
- **Resultado que nunca será definitivo**, porque o Edital não prevê divulgação. A espera não teria fim: entra na pergunta 1.
- **Passagem feita por engano.** Desfaz-se pelo ato da `155`, enquanto ninguém foi chamado para a vaga.

## Requirements *(mandatory)*

### Entrega A

- **FR-17200**: Definir quem ocupa as vagas de uma lista reservada MUST NOT mover vaga, em nenhuma forma de reversão.
- **FR-17201**: A passagem à ampla pelo saldo MUST ser o ato de destinação da `155`: com conferência, a frase publicada, autoria, registro e o mesmo desfazimento.
- **FR-17202**: Enquanto houver quem possa ocupar a vaga pela reserva, a passagem MUST NOT ser oferecida nem aceita. Estar além do limite de chamada MUST NOT, sozinho, tirar a pessoa dessa conta.
- **FR-17203**: Os impedimentos da FR-6306 da `155` MUST valer para o saldo. MUST impedir também, nas duas formas: inscrição que ainda pode entrar na classificação, classificação por refazer, limite de chamada por definir ou por refazer, e pessoa chamada à Etapa seguinte sem resultado nela. O recurso de quem parou numa classificação **anterior** MUST contar, pendente ou deferido e ainda não lido por ela, inclusive quando a anterior é por sorteio.
- **FR-17204**: Com a passagem impedida, quem já está habilitado MUST continuar podendo ser convocado, e a definição da ocupação MUST NOT ser recusada por causa da vaga que sobra.
- **FR-17205**: A tela, o Centro e Minhas atividades MUST dizer que a vaga sobrou, por que ainda não passa, e o que a libera.
- **FR-17206**: Os movimentos gravados antes MUST continuar válidos e legíveis, e a vaga que eles levaram MUST NOT passar outra vez.
- **FR-17207**: As prévias do rascunho MUST mostrar a vaga como "a destinar", e não como já passada.

### Entrega B

- **FR-17208**: O encerramento da chamada de suplentes MUST existir só onde o Edital o prevê, declarado no conteúdo publicado, com o item que o fundamenta. MUST NOT haver forma de encerrar sem essa declaração.
- **FR-17209**: O ato MUST registrar autoridade, motivo, o item do Edital e quantas pessoas ainda poderiam ocupar a vaga, e MUST ter conferência.
- **FR-17210**: O encerramento MUST NOT dispensar nenhum impedimento de prazo, recurso ou resultado.
- **FR-17211**: O encerramento MUST valer só para aquela lista daquele Perfil, e MUST NOT mover vaga: a passagem continua sendo outro ato.

### Requisitos de experiência

- **UX-5700**: "Definir quem ocupa cada vaga" MUST NOT mencionar passagem à ampla no botão nem na conferência. A vaga que sobra aparece depois, com a situação dela.
- **UX-5701**: A razão do impedimento MUST dizer a data, quando houver, e de quem é o próximo passo.

## Consequências para Editais já publicados

Dos seis modelos do GPS, só *ingresso por títulos com reserva* usa a reversão pelo saldo.

| Situação do Edital na data da mudança | O que muda |
|---|---|
| Publicado, sem vagas definidas | Passa a seguir os dois atos. O texto do Edital não muda: ele diz que a vaga passa, e não em que clique |
| Vagas definidas, sem sobra | Nada |
| Vaga já passada à ampla | Continua passada. O inventário da `265` ajuda a achar as que passaram cedo demais |
| Ocupante desiste depois da mudança | A vaga fica na reserva enquanto houver suplente. Hoje ela iria para a ampla |
| Ocupação refeita por outro motivo | A vaga que já passou não volta, e a que sobrar agora não passa sozinha |

Duas vagas do mesmo Edital podem acabar tratadas de formas diferentes, uma antes e outra depois da mudança. Não há como evitar sem desfazer atos, o que não está autorizado. Não sei quantos Editais da homologação estão em cada linha.

**O trabalho da comissão aumenta em um ato** por lista com vaga sobrando. Em troca, a passagem deixa de ser efeito de outro botão.

## Perguntas que precisam da instituição

| # | Pergunta | O que proponho | Trava |
|---|---|---|---|
| 1 | A passagem pelo saldo deve esperar o resultado **definitivo** e o fim do prazo, como na outra forma? E se o Edital não prevê divulgação? | Sim. Sem divulgação prevista, a tela diz que a saída é a Retificação | A |
| 2 | No C8, com classificados além do limite e sem previsão de chamar mais, a vaga passa, fica ou exige Retificação? | Retificação para admitir a chamada, porque os Editais 57/2026 e 35/2026 mandam chamar o suplente primeiro (item 8.8) | A |
| 3 | A cláusula *"a chamada de suplentes será realizada conforme o interesse da administração"* (57/2026, 8.14.1; 35/2026, 8.13.1) autoriza passar a vaga reservada à ampla com cotista ainda na lista? | Não presumir. É leitura jurídica | B |
| 4 | Quem é a autoridade competente para encerrar? | Não a comissão sozinha. Depende da resposta | B |
| 5 | O encerramento precisa ser publicado, e cabe recurso contra ele? | Publicar e dar prazo, porque tira expectativa de candidato | B |
| 6 | Encerrada a chamada, ela pode ser reaberta? | Enquanto a vaga não passou, sim, com motivo | B |

As cláusulas foram lidas na pesquisa da `155`. A leitura delas aqui é de quem desenha o produto, e não parecer.

## Requisitos revistos

| Requisito | De | O que muda |
|---|---|---|
| FR-6305 | `155` | Ganha a condição: não restar quem possa ocupar pela reserva e, na entrega B, o encerramento fundamentado |
| FR-6315 | `155` | Passa a valer também no saldo |
| FR-16900 | `265` | A recusa de definir a ocupação por vaga a ceder deixa de existir. As pendências passam a impedir a passagem |
| FR-16902 | `265` | O número de vagas que passariam sai da conferência da ocupação |
| FR-12768 | `225` | A espera da verificação passa a impedir a passagem, e não a definição |

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim: pelo saldo, alguém passa a ter de destinar a vaga que sobrou.
2. **Gera pendência para Minhas atividades?** Sim, a mesma que a `155` já criou para a outra forma.
3. **Altera um fluxo existente?** Sim: a vaga deixa de passar sozinha.
4. **Muda tutorial ou ajuda contextual?** Sim: o "Entenda o ato" da ocupação, a pergunta da reversão no Edital e o Guia.
5. **Pede procedimento novo?** Não na entrega A. Na B, sim: o encerramento fundamentado.
6. **Acrescenta ou muda o que uma tela mostra?** Sim. Entra a situação da vaga que sobrou, só quando há sobra. Sai o aviso de quantas vagas passam ao definir a ocupação.

## Success Criteria *(mandatory)*

- **SC-10200**: Nos cenários C1 a C12, as duas colunas da tabela se confirmam por teste, nas duas formas de reversão onde se aplicam.
- **SC-10201**: Nenhuma definição de ocupação grava passagem de vaga.
- **SC-10202**: A soma das vagas do Perfil não muda em nenhum cenário.
- **SC-10203**: Os registros de vaga passada antes da mudança são lidos com os mesmos números.

## Fora do escopo

A passagem entre cotas; a ordem das cotas; mudar o que os Editais publicados dizem; desfazer passagens antigas; qualquer permissão nova antes da resposta à pergunta 4.
