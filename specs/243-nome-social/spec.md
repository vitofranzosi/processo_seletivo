# Feature Specification: Nome social, da inscrição à matrícula

**Feature Branch**: `claude/nome-social-243`, sobre a `242`

**Created**: 2026-12-29

**Status**: fluxo aprovado pelo usuário em 2026-12-29 e implementado. As perguntas à instituição (L-1 a L-4) continuam abertas

**Input**: "Separe o nome social em uma spec própria. Faça uma auditoria transversal à luz da Resolução CS 70/2020, incluindo privacidade, participação do representante legal, listas públicas, documentos, e-mails e permissões. Não adote contato telefônico obrigatório como regra geral. Apresente a proposta de fluxo antes
de implementar essa frente." · Em 2026-12-29: "aprovar o fluxo do nome social e implementar a 243"

> **Faixa de identificadores.** Abre em **FR-14500** e **SC-7900**. A auditoria está em [auditoria.md](auditoria.md).

## Por que esta feature existe

O GPS não tem o campo em tela nenhuma. O Decreto 8.727/2016, art. 3º, o exige nos formulários e sistemas de autarquias, e a Resolução CS/Ifes 70/2020, art. 5º, em todo formulário de aluno **e de candidato**. Hoje, uma pessoa trans que se inscreve lê o nome civil no portal, nos e-mails e na lista pública.

O nome aparece em cerca de cem pontos do código e em cinco publicações. Por isso o que se decide aqui não é um campo: é quem vê qual nome.

### Palavras

**Nome social** é a designação pela qual a pessoa travesti, transexual, transgênero ou intersexual se identifica e é reconhecida (Resolução 70, art. 1º). **Nome civil** é o do registro.

## O fluxo

1. **Onde se informa.** Em "Seus dados", logo depois do nome civil, com o mesmo destaque. É facultativo, cita o decreto que o garante, e não pede prova nem motivo.
2. **Quando vale.** Na hora, para tudo o que o GPS mostrar dali em diante, inclusive nas inscrições já enviadas. Pode ser mudado ou retirado a qualquer momento.
3. **O que as pessoas veem.** Só o nome social, em toda tela, lista, e-mail e documento. O civil aparece ao lado apenas a quem precisa dele para um ato (FR-14503).
4. **O que já saiu.** Publicação feita não muda. As seguintes trazem o nome social.
5. **Quem tem menos de 18 anos.** A tela diz que o pedido é feito com o responsável legal, pede o nome dele e a declaração. Vale na hora, e ninguém telefona. Na matrícula, o nome social consta do Requerimento que o responsável assina, onde o Edital exige a assinatura (`242`).
6. **Na matrícula.** O Registro Acadêmico recebe os dois nomes. O registro definitivo do nome social no Ifes continua sendo o requerimento interno da Resolução, com prazo de 30 dias: o GPS informa isso à pessoa, e não o substitui.

### As decisões do fluxo, e as alternativas

Aprovadas em 2026-12-29, como propostas.

| | Proposta | Alternativa | Por que a proposta |
|---|---|---|---|
| **P-1** Mostrar | O social em toda parte; o civil é a exceção declarada | Trocar o nome em cada tela | Com cem pontos, algum seria esquecido, e o esquecimento exporia a pessoa. Invertido, o esquecimento só faz faltar o civil a quem confere |
| **P-2** Menor | Vale com a declaração e o nome do responsável | Esperar documento assinado e conferido; ou telefonar | A Resolução pede o representante, e não diz a forma. Esperar deixaria o nome civil exposto justamente enquanto se decide, e a ligação pode expor a pessoa à família |
| **P-3** Depois do envio | Vale também para inscrição enviada | Só para as próximas | O decreto, art. 6º, garante o pedido "a qualquer tempo" |
| **P-4** Apoio ao atendimento | Vê só o nome social | Vê os dois | A Resolução, art. 5º, §§ 1º e 2º, restringe os dois nomes, e o Apoio acha a pessoa por CPF ou protocolo |

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Lia é tratada pelo nome dela (Priority: P1)

Lia informa o nome social antes de se inscrever. A lista de inscritos, a classificação, a convocação e os e-mails dizem Lia.

**Independent Test**: percorrer da inscrição ao setor com nome social e procurar o civil em cada tela, lista, e-mail e documento.

1. **Given** "Seus dados", **When** a página abre, **Then** o campo está à vista, facultativo e explicado.
2. **Given** o nome social, **When** qualquer lista é publicada, **Then** ela traz só ele.
3. **Given** alguém sem nome social, **When** percorre tudo, **Then** nada mudou.

### User Story 2 — Quem confere o documento consegue conferir (Priority: P1)

Marta abre a identidade de Lia. O nome no documento é outro, e a página diz os dois, com o social em destaque.

1. **Given** a conferência, **When** Marta abre a pessoa, **Then** vê os dois nomes.
2. **Given** a banca, o avaliador ou o Apoio, **When** abrem a mesma pessoa, **Then** veem só o social.

### User Story 3 — Lia informa depois da primeira lista (Priority: P2)

1. **Given** a lista já publicada, **When** Lia informa o nome social, **Then** a lista não muda, na página nem no PDF, **and** a relação do sorteio continua conferindo.
2. **Given** a publicação seguinte, **When** sai, **Then** traz o nome social.

### User Story 4 — Téo tem 16 anos (Priority: P1)

1. **Given** a idade no cadastro, **When** Téo preenche o nome social, **Then** a tela pede o nome do responsável e a declaração de que o pedido é feito com ele.
2. **Given** a declaração, **When** grava, **Then** vale na hora, **and** nenhuma pendência nasce para a equipe.

### User Story 5 — O Registro Acadêmico recebe os dois (Priority: P2)

1. **Given** o pacote do setor, **When** se abre, **Then** as pastas trazem o nome social, e a relação e o Requerimento, os dois.
2. **Given** a planilha de matrícula, **When** é gerada, **Then** `NOME` traz o civil, e o relatório diz de quem há nome social a registrar.

### Edge Cases

- **EC-1 A pessoa tira o nome social.** Vale daí em diante, e o publicado com ele não muda.
- **EC-2 Alguém escreve um apelido.** O GPS não julga, e a tela não adverte (D-007).
- **EC-3 Duas pessoas ficam com o mesmo nome na lista.** O protocolo as distingue, como hoje.
- **EC-4 A equipe procura pelo nome civil.** Quem vê os dois acha pelos dois. Quem só vê o social não acha, e a busca não diz por quê.
- **EC-5 A pessoa retificou o registro civil.** Não é nome social: ela corrige o nome civil, e o GPS não guarda o anterior à vista.
- **EC-7 "Seus dados" aberto em duas abas.** O nome social só muda na aba em que a pessoa o mudou. Guardar outro dado na aba antiga não o retira.
- **EC-6 A lista publicada traz o nome civil, e a pessoa pede que mude.** Publicação é imutável. É decisão da instituição (L-1).

## Requirements *(mandatory)*

- **FR-14500**: "Seus dados" MUST ter o campo de nome social, facultativo, junto do nome civil, que passa a se chamar assim. MUST NOT pedir prova, motivo nem identidade de gênero.
- **FR-14501**: Incluir, mudar e retirar MUST ser da própria pessoa, a qualquer momento, e MUST valer para todas as inscrições dela daí em diante.
- **FR-14502**: Havendo nome social, **toda** superfície MUST mostrar só ele, salvo as da FR-14503. Superfície nova MUST nascer assim.
- **FR-14503**: Só estas MUST mostrar os dois, com o social em destaque, cada uma pela razão escrita na auditoria: à própria pessoa, os dados, a revisão, o comprovante e o Requerimento; a quem confere documento, a página em que confere; a quem decide a coincidência de CPF, o caso; ao setor que formaliza, a página
  da pessoa, o Requerimento e a relação do pacote.
- **FR-14504**: Publicações, agenda, relação do sorteio, transmissão, e-mails e pastas do pacote MUST trazer só o nome social.
- **FR-14505**: Mudar o nome MUST NOT alterar publicação feita, nem fazer a relação do sorteio deixar de conferir. O GPS MUST saber que nome valia em cada data.
- **FR-14506**: A planilha MUST levar o civil, e o relatório de lacunas MUST dizer de quem há nome social, e qual.
- **FR-14507**: A busca MUST achar pelo civil só para quem vê os dois.
- **FR-14508**: A trilha MUST registrar a inclusão, a mudança e a retirada, sem nenhum dos nomes. Log e mensagem de erro MUST NOT trazê-los.
- **FR-14509**: De quem tem menos de 18 anos, MUST ser pedidos o nome do responsável e a declaração de que o pedido é feito com ele. MUST valer na hora. O GPS MUST NOT exigir contato telefônico nem criar pendência para a equipe.
- **FR-14510**: A tela MUST dizer que o registro do nome social no Ifes se pede ao Registro Acadêmico, na matrícula.
- **FR-14511**: Uma verificação da suíte MUST reprovar a superfície nova que leia o nome civil sem estar na FR-14503.

### Key Entities

- **Nome social da conta**: o nome e desde quando vale, com o histórico preservado. Quem manda é a conta. A inscrição guarda uma cópia, que não é parte do que foi declarado no envio (D-002).

## Success Criteria *(mandatory)*

- **SC-7900**: Num certame inteiro com nome social, o nome civil aparece zero vezes fora da FR-14503, conferidos listas, e-mails, documentos e telas.
- **SC-7901**: Quem não tem nome social recebe as mesmas listas e e-mails de antes, byte a byte.
- **SC-7902**: As publicações anteriores à mudança continuam idênticas, e a relação do sorteio confere.
- **SC-7903**: Banca, avaliador, Apoio e público nunca recebem o nome civil de quem tem nome social, nem por busca nem por endereço montado à mão.

## Avaliação de LGPD *(exigida pela Constituição, princípio III)*

- **Finalidade:** tratar a pessoa pelo nome dela, por dever legal.
- **Risco principal:** o civil ao lado do social revela a identidade de gênero. É dado que se trata como sensível, e por isso o civil é a exceção.
- **Terceiro:** do responsável, só o nome.
- **Retenção:** a da conta. O histórico existe para o publicado continuar conferindo, e só o GPS o lê.

## O que depende da instituição

- **L-1**: o que fazer com listas já publicadas com o nome civil, quando a pessoa pede.
- **L-2**: se a declaração com o nome do responsável basta para o menor, ou se o Ifes quer documento assinado (Núcleo de Gênero e Sexualidade, art. 8º da Resolução, e Procuradoria).
- **L-3**: a justificativa, pelo art. 5º, § 2º, para quem confere documento ver os dois nomes.
- **L-4**: como o Registro Acadêmico quer receber o nome social, que a planilha não comporta.

## Decisões da implementação

### D-001 — `nome` passa a ser calculado pelo banco

A coluna que existia se chama `nome_civil`, e `nome` é o social, ou o civil de quem não tem. As cerca de cem leituras do nome, e as que ainda vão ser escritas, mostram o nome certo sem mudar uma linha, inclusive em consulta e ordenação. É a P-1 levada ao banco: o que se escreve à mão é a exceção.

### D-002 — A inscrição guarda uma cópia do nome social

A proposta dizia que ele ficaria só na conta. Lê-lo de lá custaria uma consulta por linha nas listas, ou uma alteração em cada uma. A cópia vai na linha que toda tela já lê. O gatilho da inscrição enviada admite só essa coluna, e só com o valor que a conta tem: nome civil, protocolo e tudo o que se declarou continuam sem poder mudar.

### D-003 — O que saiu guarda o nome com que saiu

A relação do sorteio e o horário publicado da agenda reliam a inscrição. Passam a gravar o nome na própria linha. Os comprovantes, que mostram o resumo do arquivo, usam o nome que valia no ato, pelo histórico da conta.

### D-004 — Sem chave de liga e desliga

A proposta sugeria três entregas atrás de uma chave, para a pessoa não ser tratada por dois nomes no meio do caminho. Saiu tudo de uma vez, e a chave perdeu a razão.

### D-005 — A página da inscrição, na gestão, mostra só o social

O civil aparece em "Conferir identidade", que já pede motivo e deixa registro. É mais restrito do que a FR-14503 permitia.

### D-006 — O Apoio não fica sabendo

Informar, mudar e retirar vão à trilha, e não à linha do tempo do Apoio: "informou o nome social", ali, revelaria o que a P-4 protege. Na recuperação de acesso (`240`), quem registra e quem aprova comparam um documento com a conta, e é o único lugar em que o Apoio lê que há nome social: a página diz que o documento pode trazer outro nome e manda conferir pelo CPF, sem mostrar o civil.

### D-007 — A dica do campo é só o decreto

Decisão do usuário em 2026-12-29. A primeira redação listava as identidades a que o nome social se destina, e fazia a pessoa se enquadrar numa lista para usar um direito. O aviso de que não é apelido também foi dispensado. O que muda com o nome social fica num bloco recolhido.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. Nenhuma conferência, aprovação nem contato.
2. **Gera pendência para Minhas atividades?** Não.
3. **Altera um fluxo existente?** Sim: "Seus dados" ganha um campo, e a conferência de documento mostra dois nomes quando houver.
4. **Muda tutorial ou ajuda contextual?** Sim: a Visão do Sistema e a ajuda da conferência.
5. **Pede procedimento novo?** Sim: como tratar o pedido sobre lista já publicada, quando a L-1 for respondida.

## Assumptions

- O GPS não está em produção: não há lista oficial publicada com nome civil a corrigir.
- Quem retoma a conta antiga leva o nome social que tiver informado na nova.
- O nome social não muda a ordem de nenhuma lista classificada; muda só a das listas em ordem alfabética.
