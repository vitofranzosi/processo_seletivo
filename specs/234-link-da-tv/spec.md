# Feature Specification: O link da TV, criado pela tela

**Feature Branch**: `claude/234-link-da-tv`, sobre a branch da [`233`](../233-convite-para-acompanhar/spec.md)

**Created**: 2026-12-28

**Status**: em especificação

> **Faixa de identificadores.** Esta spec abre em **FR-13600** e **SC-7005**; o teto anterior é o da `233`, FR-13510 e SC-7004.

## Contexto

Uma TV na parede da sala mostra a central de captação (`232`) sem o login de ninguém: ela entra por um endereço com chave. Hoje esse endereço depende de alguém no servidor gravar
um arquivo e de montar o texto à mão, a chave é uma só para todas as TVs, e ela abre todas as unidades. Em 28/12/2026 o usuário pediu para fazer isso na interface do GPS.

Aqui, **TV** é um aparelho ligado à parede, e não uma pessoa nem um papel. O usuário confundiu as duas coisas ao ler a palavra, e a tela precisa dizer isso.

### Decisões do usuário

1. **Quem cria o link.** [A DECIDIR. Recomendação: o Gestor da unidade]
2. **O alcance.** [A DECIDIR. Recomendação: só a unidade de quem o criou]
3. **A validade.** [A DECIDIR. Recomendação: até ser retirado]
4. **A chave por arquivo.** [A DECIDIR. Recomendação: deixa de existir]

### O que fica fora

Editar uma TV já criada (retira-se e cria-se outra); mostrar o link de novo; código para parear a TV; QR code; ver o que a TV está mostrando agora; aviso quando ela para.

## User Scenarios & Testing

### User Story 1: criar o link e abrir na TV (Priority: P1)

A gestora abre a central, escolhe *"Mostrar numa TV"*, dá o nome *"TV da sala da direção"*, marca dois Editais e o rodízio e cria o link. A tela o mostra pronto para copiar. Ela o abre no
navegador da TV, e a central aparece.

**Independent Test**: criar o link, abri-lo num navegador sem sessão e ver só os Editais escolhidos, com o rodízio ligado.

**Acceptance Scenarios**:

1. **Given** quem pode criar, **When** cria com um nome, **Then** a tela mostra o endereço completo uma vez, com o botão de copiar.
2. **Given** o link aberto na TV, **When** a página aparece, **Then** a chave não está na barra de endereço, e a TV não abre nenhuma outra tela da gestão.
3. **Given** um link sem Editais marcados, **When** outro Edital da unidade abre as inscrições, **Then** ele aparece na TV sozinho.
4. **Given** um link da unidade A, **When** o endereço da TV é alterado para pedir a unidade B ou outro Edital, **Then** nada muda.

### User Story 2: saber quais TVs têm link e retirar uma (Priority: P1)

A TV da recepção vai ser trocada. A gestora vê a lista, com a última consulta de cada uma, e retira o link daquela. As outras continuam.

**Acceptance Scenarios**:

1. **Given** duas TVs ligadas, **When** o link de uma é retirado, **Then** ela para na consulta seguinte, e a outra não é afetada.
2. **Given** uma TV ligada, **When** a lista é aberta, **Then** diz quando ela consultou pela última vez.

### User Story 3: o link se perdeu ou vazou (Priority: P2)

Ninguém guardou o endereço, ou ele foi parar num grupo de mensagens. A gestora gera outro para a mesma TV: o anterior deixa de valer, e o nome e as escolhas ficam.

### Edge Cases

- **EC-1** Recarregar a página que mostrou o link: ele não é mostrado de novo, e não nasce outra TV.
- **EC-2** Link retirado, trocado ou digitado errado: a TV diz que ele não vale e a quem pedir outro.
- **EC-3** Os Editais escolhidos encerraram as inscrições: a TV diz que não há seleção aberta.
- **EC-4** Quem criou o link abre-o no próprio navegador: continua vendo a central como pessoa, com o caminho de volta à gestão.
- **EC-5** Quem criou o link perde o papel: a TV continua, porque o link é da unidade, e outro Gestor o retira.
- **EC-6** O botão de copiar não funciona naquele navegador: o endereço está num campo, e se copia à mão.

## Requirements

### A. Quem cria e o que o link alcança

- **FR-13600**: Criar, trocar, ver e retirar links de TV MUST exigir a permissão própria `captacao:gerir_televisoes`, que MUST ser só do Gestor. O papel Captação e a presidência
  MUST NOT ganhá-la.
- **FR-13601**: O link MUST mostrar só a unidade de quem o criou, conferida no servidor a cada consulta. A unidade e os Editais pedidos no endereço MUST NOT mudar o que a TV recebe.
- **FR-13602**: Cada pessoa MUST ver e retirar só as TVs da própria unidade. A de outra MUST responder como inexistente.

### B. Criar

- **FR-13603**: A TV MUST ter um nome, e dois links em vigor da mesma unidade MUST NOT ter o mesmo.
- **FR-13604**: Quem cria MUST poder escolher os Editais, entre os publicados da unidade com inscrições abertas, suspensas ou por abrir, e o rodízio. Sem escolha, MUST valer todos,
  inclusive os que abrirem depois.
- **FR-13605**: O endereço completo MUST aparecer uma vez só, na resposta à criação. O GPS MUST guardar só o resumo da chave, e a chave MUST NOT ir à trilha, ao log, à sessão nem a
  mensagem de erro.
- **FR-13606**: MUST ser possível gerar outro link para a mesma TV. O anterior MUST deixar de valer na consulta seguinte, e o nome e as escolhas MUST ficar.

### C. Na TV

- **FR-13607**: A chave MUST sair da barra de endereço ao abrir e MUST abrir só a central (FR-13445 da `232`, que continua).
- **FR-13608**: Retirar MUST valer na consulta seguinte, sem afetar as outras TVs, e MUST NOT apagar o registro do link.
- **FR-13609**: O link MUST valer até ser retirado.
- **FR-13610**: O GPS MUST registrar quando a TV consultou pela última vez, no máximo uma vez por minuto. É a única escrita que uma consulta à central provoca, e só a da TV: a FR-13414
  da `232` fica precisada.

### D. A tela e o registro

- **FR-13611**: A tela MUST dizer que TV é um aparelho, e não uma pessoa; que o link abre a central sem login; e que a TV só pode ficar em lugar de acesso restrito à equipe.
- **FR-13612**: Criar, gerar outro e retirar MUST ir à trilha da unidade, com o nome do aparelho e sem a chave.
- **FR-13613**: A central MUST oferecer a tela a quem pode usá-la. Com a central desligada, ela MUST responder como endereço inexistente.
- **FR-13614**: A chave por arquivo MUST deixar de existir, com a configuração dela: um mecanismo só. A FR-13444 da `232` fica substituída.

## Success Criteria

- **SC-7005**: Da central ao link copiado são três gestos: abrir a tela, dar o nome e criar. Ninguém precisa de acesso ao servidor.
- **SC-7006**: Retirado o link, a TV para em até 15 segundos.

## Operação e ajuda

1. **Cria responsabilidade operacional?** Sim, do Gestor: retirar o link da TV que saiu do lugar. Tira do servidor a de guardar e trocar a chave.
2. **Gera pendência para Minhas atividades?** Não.
3. **Altera um fluxo existente?** Não. A central ganha um botão para quem pode criar.
4. **Muda tutorial ou ajuda?** Não. A própria tela explica.
5. **Pede procedimento novo?** Não. O de ligar a central perde o passo da chave.
