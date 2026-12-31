# Feature Specification: A situação da pessoa no Apoio ao atendimento

**Feature Branch**: `claude/247-situacao-no-apoio`

**Created**: 2026-12-29

**Status**: Aprovada pelo usuário em 30/12/2026, com os ajustes da seção "O que a aprovação mudou"

**Input**: "Aprovo a direção geral da proposta de evolução do Apoio ao Atendimento", com as orientações do usuário de 29/12/2026 sobre P0 a P3, as três decisões pedidas na auditoria, a visão equivalente à do candidato, a natureza das pendências e o desempenho

**Evidência**: [segunda rodada da auditoria](../../doc/auditoria-apoio-segunda-rodada-2026-12-29.md), [medição da proposta](../../doc/proposta-situacao-no-apoio-2026-12-29.md) e [protótipo](../../doc/proposta-situacao-no-apoio-2026-12-29/prototipo/index.html)

> **Faixa de identificadores.** Abre em FR-14900, SC-8100 e UX-4300. A faixa anterior está em uso pela `246`, noutra branch. As regras de outras specs são citadas pelo assunto.

## Por que esta feature existe

O Apoio diz o que a pessoa **pode fazer**. Não diz **em que pé ela está**. O portal já calcula isso para cada inscrição, e a pessoa lê "Falta um passo seu". Quem a atende lia "Não há prazo de recurso aberto".

Em 50 ligações simuladas, 18 se resolveram na tela do Apoio. Em avaliação e classificação, 1 de 11.

Os três erros que levavam a resposta errada, e outros cinco achados depois, saíram antes, na `236`. Esta spec trata do que falta.

## O que muda, numa frase

Quem atende vê, por inscrição, **o mesmo bloco que a pessoa vê no portal**, ao lado do que precisa para responder.

## O que a aprovação mudou (30/12/2026)

1. **A coluna "Para responder" tem três grupos**, e não uma lista só: pendências agora, informações complementares e orientação ao atendimento (FR-14928).
2. **Os documentos pendentes e devolvidos são uma lista estruturada**, com o nome e o estado de cada um (FR-14929).
3. **Menos molduras e menos repetição:** o bloco do portal é a única moldura do cartão, e o que ele já diz não se repete ao lado (UX-4305, UX-4306).
4. **Sigilo por padrão:** até a instituição decidir, o nome da lista reservada não aparece em lugar nenhum do Apoio (FR-14923).
5. **O desempenho tem teste de regressão** com 1, 5, 12 e 30 inscrições, de consultas e de tempo (FR-14952).
6. **Os dois defeitos do portal** saíram num PR próprio, antes do cartão, com a varredura das cores e das ações oferecidas.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Acompanhar a tela da pessoa durante a ligação (Priority: P1)

Bernardo liga: "aparece uma etiqueta amarela dizendo que falta um passo meu". Quem atende abre a página dele e lê a mesma etiqueta, com as mesmas palavras, sem entrar na conta de ninguém.

**Independent Test**: abrir a mesma inscrição no portal e no Apoio e comparar o texto do bloco, palavra por palavra, em todas as situações que o portal conhece.

1. **Given** uma inscrição enviada, **When** a página abre, **Then** o bloco "O que a pessoa vê no portal" traz a situação, o porquê, o que fazer e o prazo que o portal mostra naquele momento.
2. **Given** o bloco tem links e botões no portal, **When** ele aparece no Apoio, **Then** eles são texto, e nada ali leva à conta da pessoa nem pratica ato.
3. **Given** a situação mudou no portal, **When** a página é aberta de novo, **Then** o Apoio mostra a nova, sem que nenhum texto tenha sido escrito duas vezes.

### User Story 2 — Saber de quem é a vez (Priority: P1)

Marina tem seis inscrições. A primeira coisa que se lê é "6 inscrições: 2 com ação necessária", e a primeira da lista é a que vence antes.

**Independent Test**: com inscrições nas sete situações, conferir a etiqueta de cada uma e a ordem.

1. **Given** uma convocação com documento a enviar, **Then** a etiqueta é *Ação necessária*, com o prazo.
2. **Given** tudo entregue, **Then** a etiqueta é *Em análise*, e nenhum prazo aparece como cobrança.
3. **Given** um recurso aberto e nenhuma pendência, **Then** a marca diz *Recurso disponível, se quiser*, e a inscrição não conta como ação necessária.

### User Story 3 — Responder sem investigar (Priority: P1)

Cecília pergunta o que falta. Quem atende lê o documento pelo nome, o motivo da devolução, o local e o horário de entrega, e a quem encaminhar se ela pedir mais prazo.

1. **Given** um documento devolvido, **Then** aparecem o nome, o motivo escrito para a pessoa e o que fazer.
2. **Given** um documento que só vale para quem está numa condição, **Then** a tela manda perguntar se é o caso, e não cobra.
3. **Given** um compromisso presencial da convocação, **Then** quando e onde estão no cartão, e não só no e-mail.
4. **Given** um risco conhecido de interpretação errada, **Then** há uma advertência; sem risco, não há.

### User Story 4 — Confirmar quem fala (Priority: P1)

Quem liga diz ser a mãe do candidato. A tela diz o que se pode falar a qualquer pessoa, o que pede confirmação e o que não se diz por telefone.

### User Story 5 — Entender o que aconteceu (Priority: P2)

A história junta o que a instituição fez e o que a pessoa fez: publicou o resultado, convocou, devolveu um documento, registrou o resultado. Nove pedidos de código repetidos viram uma linha.

### Edge Cases

- **EC-1** Rascunho e inscrição cancelada não têm o bloco de acompanhamento no portal: o Apoio mostra o que a lista "Minhas inscrições" diz, e na cancelada, até quando se pode recomeçar.
- **EC-2** A pessoa não consegue entrar no portal: o bloco continua, com o aviso de que ela **não** o está vendo.
- **EC-3** O bloco traz dado sensível, como a lista em que a pessoa concorre: ver FR-14923.
- **EC-4** Situação nova no portal, sem etiqueta definida: a suíte reprova; em produção, o bloco aparece sem etiqueta, e nunca com uma errada.
- **EC-5** Duas inscrições no mesmo Edital: o curso ou a vaga as distingue, no título.
- **EC-6** Trinta inscrições: a lista cabe, e só a primeira nasce aberta.
- **EC-7** A leitura da situação falha: a página abre com o que o Apoio já tem, e diz que a situação não pôde ser lida.

## Requirements *(mandatory)*

### A. O que a pessoa vê

- **FR-14900**: Para cada inscrição enviada, a página MUST mostrar o bloco de situação do portal, com o mesmo texto, na mesma ordem e com a mesma etiqueta, produzido pela mesma leitura e pelo mesmo modelo de tela. O Apoio MUST NOT ter redação própria da situação.
- **FR-14901**: No Apoio, o bloco MUST ser só leitura: links e botões MUST virar texto, sem endereço. Mostrá-lo MUST NOT registrar que a pessoa abriu a convocação nem mudar coisa alguma.
- **FR-14902**: O bloco MUST incluir o que o portal mostra junto dele e muda a resposta: a decisão sobre CPF coincidente, o horário marcado e o aviso de que o Edital foi atualizado depois da inscrição. MUST NOT mostrar nada que o portal não mostre à própria pessoa.
- **FR-14903**: Quando há impedimento provável de acesso, a página MUST dizer que a pessoa pode não estar vendo esse bloco.
- **FR-14904**: O portal MUST continuar com o mesmo conteúdo, a mesma aparência e, no máximo, as mesmas consultas de hoje.

### B. De quem é a vez

- **FR-14910**: Cada inscrição MUST ter uma, e só uma, natureza: *Ação necessária*, *Em análise*, *Aguardando próxima etapa*, *Sem pendências* ou *Encerrada*. Ela MUST sair da situação do portal por uma tabela única, sem regra nova do certame.
- **FR-14911**: Duas marcas MUST poder somar-se à natureza: *Prazo próximo*, só com ação necessária e a três dias ou menos do fim; e *Recurso disponível, se quiser*, que MUST NOT aparecer no título de inscrição encerrada ou sem pendências: ali o recurso fica dentro do cartão.
- **FR-14912**: O recurso facultativo MUST NOT contar como ação necessária, nem dar à inscrição prioridade na ordem.
- **FR-14913**: Com mais de uma inscrição, a página MUST dizer quantas exigem ação e pô-las primeiro, pela que vence antes. As demais vêm na ordem: em análise, aguardando, sem pendências, encerradas. Só a primeira nasce aberta.
- **FR-14914**: A natureza MUST ser dita em palavras. A cor só a repete.
- **FR-14915**: Toda situação do portal MUST ter natureza na tabela, e a suíte MUST reprovar a que faltar.

### C. Para responder

- **FR-14920**: Ao lado do bloco, a página MUST trazer, quando houver: documentos que faltam, pelo nome; os devolvidos, com o motivo escrito para a pessoa; os condicionais, como pergunta; o Requerimento de Matrícula; o compromisso presencial ou o local e o horário de entrega; o horário marcado, dito como passado quando já passou; que não há convocação, a quem já tem classificação; o recurso apresentado e em que pé está; o recurso aberto, dito como opcional e de qual resultado; o recurso encerrado, com a data; as próximas datas do Edital; e, na cancelada, até quando se pode recomeçar.
- **FR-14921**: Advertência MUST aparecer só nas situações da tabela do `research.md` (D-005), que são as em que uma resposta apressada promete ou nega o que não se pode. O que está no cartão e não se diz por telefone MUST ser dito ali, junto da orientação, e não só no alto da página (achado das 50 ligações).
- **FR-14922**: Todo cartão MUST dizer a quem encaminhar e em que caso, com o contato daquele Edital, e levar à página do Edital e ao resultado publicado.
- **FR-14923**: Até a instituição autorizar, o nome da lista reservada em que a pessoa concorre MUST NOT aparecer no Apoio: onde o portal o escreve, lê-se "lista reservada". A autorização MUST ser um ponto só no código, e com ela o nome passa a aparecer onde o portal o usa para explicar a situação e ao abrir "Dados da inscrição". Em nenhum dos casos ele aparece na procura nem no título do cartão.
- **FR-14924**: A justificativa do indeferimento da convocação e a do documento devolvido MUST ser as escritas para a própria pessoa, como o portal as mostra. Parecer, voto, deliberação, fundamentação de verificação de autodeclaração ou de laudo, e dado de terceiro MUST NOT aparecer. Da verificação, só o efeito e o que o portal já diz a ela.
- **FR-14925**: "Dados da inscrição" MUST trazer curso ou vaga, protocolo, data do envio, como concorre, qual arquivo está valendo em cada documento e a posição publicada.
- **FR-14926**: A resposta por e-mail continua, recolhida, e MUST ser composta do texto do bloco, sem segunda redação da situação.
- **FR-14927**: Quem pode renunciar MUST ter, recolhido, como se faz e o que acontece, no texto que o portal mostra antes da renúncia.

- **FR-14928**: "Para responder" MUST separar três grupos, nesta ordem, e omitir o que estiver vazio: *Pendências agora* (o que depende da pessoa ou da comissão, com o prazo), *Informações complementares* e *Orientação ao atendimento* (a advertência, quando houver, e a quem encaminhar).
- **FR-14929**: Cada documento da convocação MUST ocupar uma linha com o nome e o estado, os que pedem ação primeiro; o devolvido traz o motivo escrito para a pessoa.

### D. Quem fala

- **FR-14930**: A página MUST dizer à vista, antes de qualquer inscrição, o que confirmar e o que se diz a terceiros; e, recolhido, o que cabe em cada nível de informação — pública, individual e sensível — e a quem perdeu o e-mail. O mesmo MUST valer para a conta sem inscrição e para a página do código de referência.
- **FR-14933**: A página MUST dizer de que unidade são as inscrições, e que as de outra unidade não aparecem.
- **FR-14931**: O GPS MUST NOT registrar que a identidade foi confirmada nem decidir se ela basta. O texto MUST dizer que o procedimento está em proposta até a instituição o validar.
- **FR-14932**: O telefone MUST aparecer só com impedimento e prazo correndo, como hoje. O e-mail cadastrado MUST estar no alto da página, porque é com ele que se confere quem fala: recolhido, era a primeira coisa de toda ligação e a mais escondida.

### E. O que aconteceu

- **FR-14940**: A história MUST reunir os atos da pessoa e os da instituição que a pessoa já pode ver no portal: publicação de resultado, decisão sobre o recurso, convocação, conferência e devolução de documento, resultado da convocação. Ato não publicado ou só interno MUST NOT aparecer.
- **FR-14941**: Entradas no portal e pedidos de código MUST ficar recolhidos, e a repetição seguida do mesmo fato MUST virar uma linha, com quantas vezes e desde quando.
- **FR-14942**: O resumo do alto MUST sair quando a lista de inscrições disser o mesmo. A falha do sistema MUST ter destaque sobre a repetição de pedidos.

- **FR-14943**: A procura por um e-mail inteiro que nada acha MUST sugerir endereços iguais antes do “@” com domínio parecido, entre os que quem consulta já alcança.

### F. Palavras

- **UX-4300**: "Saiu do GPS" no lugar de "Aceita pelo servidor de correio", com a ressalva de que não se sabe se chegou.
- **UX-4301**: "Não foi enviada: deixou de ser necessária" no lugar de "Interrompida antes de sair", quando for o caso; senão, o motivo.
- **UX-4302**: "Trilha", "período guardado", "identificador" e tamanhos em bytes MUST NOT aparecer à primeira vista.
- **UX-4304**: O mesmo fato MUST ter o mesmo nome em todos os blocos da página.
- **UX-4305**: O bloco do portal MUST ser a única moldura dentro do cartão. O resto se separa por espaço e título.
- **UX-4306**: O que o bloco do portal já diz MUST NOT ser repetido ao lado, salvo o prazo, que está no título do cartão.
- **UX-4307**: O que é link na tela da pessoa MUST parecer texto no Apoio, com a marca de que é dela; os links de quem atende ficam juntos, no fim da coluna.
- **UX-4303**: O símbolo "–" MUST NOT marcar o que não é problema.

### G. Desempenho

- **FR-14950**: Durante uma abertura da página, cada fato MUST ser lido uma vez só, por quem quer que o peça. Nada MUST ser guardado entre uma abertura e outra.
- **FR-14951**: A página com a situação MUST NOT fazer mais consultas do que a de hoje, em nenhum dos quatro tamanhos medidos (1, 5, 12 e 30 inscrições).

- **FR-14952**: A suíte MUST prender a quantidade de consultas e o tempo com 1, 5, 12 e 30 inscrições, e reprovar o custo por inscrição que crescer.

## Success Criteria *(mandatory)*

- **SC-8100**: Repetidas as 50 ligações, **nenhuma** resposta errada por causa da tela.
- **SC-8101**: Ao menos 80% resolvidas ou encaminhadas corretamente só com o Apoio. Eram 40%, e o protótipo chegou a 84%.
- **SC-8102**: O texto do bloco é idêntico no portal e no Apoio em todas as situações que o portal conhece, salvo o nome da lista reservada (FR-14923), conferido pela suíte.
- **SC-8103**: No máximo 107, 220, 511 e 1.034 consultas com 1, 5, 12 e 30 inscrições, na mistura de fases da medição.
- **SC-8104**: Em 1366 × 768, com uma inscrição e sem aviso, a situação e o que fazer aparecem sem rolar.
- **SC-8105**: Duas pessoas do Cefor, sem treino, respondem a dez das ligações sem orientação errada.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. É a mesma página, para quem já a usa.
2. **Gera pendência para Minhas atividades?** Não. Consultar não tem prazo.
3. **Altera um fluxo existente?** Não. O portal continua igual, e o Apoio continua só de leitura.
4. **Muda tutorial ou ajuda contextual?** Sim. A nota das Novidades e a Visão do Sistema, depois de cada entrega.
5. **Pede procedimento novo?** Sim, um: como confirmar quem está ao telefone. É da instituição, e a tela mostra a proposta até lá.

## Avaliação de LGPD *(exigida pela Constituição, princípio III)*

- **Dado novo:** nenhum. O Apoio passa a mostrar o que o portal já mostra à própria pessoa.
- **Dado sensível:** a lista em que a pessoa concorre pode dizer raça ou deficiência. Aparece quando explica a situação, ou ao abrir os dados. A tela orienta a não a dizer por telefone.
- **Acesso:** o mesmo papel, a mesma unidade, o mesmo registro na trilha. Nenhuma permissão nova.
- **A decidir pela instituição antes da produção**, sem travar a construção:
  1. como se confirma a identidade de quem liga (a tela mostra a proposta, marcada como proposta);
  2. se quem atende pode ler o nome da lista reservada (até lá, não lê);
  3. quem corrige nome e CPF depois do envio (até lá, a tela encaminha à comissão).

## Fora do escopo

- Entrar na conta da pessoa, ou praticar ato por ela.
- Chamados, fila, responsável, histórico de atendimento.
- IA.
- Dizer se a pessoa será chamada, ou quantas vagas faltam.
- Corrigir nome ou CPF depois do envio: continua sem regra institucional.
- O recurso de quem tem caso de CPF ainda sem decisão: o portal o oferece, o sistema o recusa enquanto a comissão não decide, e o prazo corre. Se ele deve parar é regra do certame.

## Assumptions

- A `236` com as correções do PR 790 e o portal com as do PR 791 estão na `main`.
- O bloco do portal continua sendo a primeira coisa da página "Acompanhar".
