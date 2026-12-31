# Feature Specification: O Centro de Controle que orienta sem repetir

**Feature Branch**: `claude/centro-que-orienta`

**Created**: 2026-12-31

**Status**: autorizada pelo usuário em 31/12/2026, sobre a segunda rodada de protótipos do mesmo dia.

> **Faixa de identificadores.** Abre em **FR-16600**, **SC-9600** e **UX-5100**. Os tetos medidos em 31/12/2026, em todas as worktrees, eram o requisito dezesseis mil quinhentos e seis, o critério nove mil quinhentos e dois e a UX cinco mil e um, os três da `261`.

## Por que esta feature existe

A página do Edital é a que todo papel abre, e a auditoria de 31/12/2026 mediu o que ela pede de quem a lê:

- a presidência que acumula papéis, o caso do Cefor, lia 990 palavras em 3.630 pixels, e 7.192 no celular;
- a mesma ação aparecia no cartão, no detalhe da fase e na tabela das listas, e a mesma explicação, cinco vezes;
- "Precisa fazer outra coisa?", que a FR-10016 da `198` quer ao lado das ações, ficava abaixo da primeira dobra;
- quem não tem ato no Edital lia cerca de 500 palavras para saber disso;
- num Edital fictício de 24 vagas e 96 listas, a página passava de 39 mil pixels.

A diretriz do usuário: apresentar a informação necessária, à pessoa certa, no momento em que ela se torna relevante.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Uma equipe pequena acha o que fazer (Priority: P1)

Helena preside a comissão e é Gestora, Elaboradora e Publicadora. Abre o Edital, vê as ações dela por fase e clica na que vai fazer.

**Independent Test**: o Edital de treinamento da verificação (C18), por quem preside e acumula cinco papéis.

1. **Given** seis ações dela em duas fases, **When** abre o Edital, **Then** cada ação tem um botão, uma vez, e o número é o mesmo no topo, no mapa e no cartão.
2. **Given** duas ações com o mesmo nome, a mesma tela e o mesmo prazo, **When** abre o Edital, **Then** elas são uma linha, que diz que são duas.
3. **Given** um celular, **When** abre o Edital, **Then** o caminho até as ações está na primeira tela.

### User Story 2 — Quem acompanha sabe que nada depende dele (Priority: P1)

Rafael avalia. Abre o Edital depois de concluir a parte dele e lê que nada depende dele, e qual é a próxima data.

**Independent Test**: o Edital da convocação (C10), por quem avalia.

1. **Given** o prazo de recurso correndo, **When** Rafael abre o Edital, **Then** a próxima data diz "fim do prazo de recurso", e não o ato que virá depois.

### User Story 3 — Acompanhar uma fase (Priority: P2)

Helena quer saber em que pé está a classificação de cada lista, e escolhe a fase no mapa.

**Independent Test**: o detalhe aparece só depois da escolha, com os passos e as listas.

### Edge Cases

- **Uma ação só, ou a que destrava as outras.** O destaque da `136` fica como está, com o botão cheio.
- **Ações de mesmo nome com prazo ou tela diferente.** Linhas diferentes: juntar esconderia o prazo, ou levaria à tela errada.
- **Lugares com situação diferente numa linha juntada.** Cada lugar leva a situação dele.
- **O mesmo ato em muitas telas.** Uma linha, com os lugares sob demanda, cada um com o seu link.
- **Retificação que espera a pessoa.** Conta como ação dela, no número e no atalho.
- **Quem resolve um impedimento, sem ter ato.** Depende dela: a página diz isso, e o impedimento vem aberto, com o caminho.
- **Várias esperas com data.** A próxima é a mais cedo, contando o impedimento com prazo. Espera sem data não inventa uma.
- **Uma célula com espera e outra impedida.** A marca é a da impedida, que não anda sozinha.
- **Fase escolhida que não existe.** Nenhum detalhe.
- **Listas com a mesma situação e destinos diferentes.** Linhas diferentes no detalhe da fase.

## Requirements *(mandatory)*

- **FR-16600**: O cartão "O que fazer agora" MUST listar cada ação da pessoa uma vez, agrupada por fase, com o verbo do ato no botão. Sem precedência conhecida, os botões MUST ter o mesmo peso. O número de ações MUST ser o mesmo no topo, no mapa e no cartão.
- **FR-16601**: Ações com o mesmo nome, a mesma tela e o mesmo prazo MUST ser uma linha, que diz quantas são e onde. O mesmo ato e o mesmo prazo em mais de três telas MUST ser uma linha, com os lugares sob demanda e o link de cada um. Prazo diferente MUST NOT ser juntado.
- **FR-16602**: O detalhe de uma fase MUST aparecer só quando a pessoa a escolhe, e só então uma fase leva a marca de consultada.
- **FR-16603**: "Onde cada lista está" MUST dizer, na célula de cada fase, se há algo a fazer ou a esperar, sem repetir o nome do ato. A célula leva ao detalhe da fase, onde o ato está com o nome e o link.
- **FR-16604**: A quem não tem ato, a página MUST dizer a próxima data pelo acontecimento dela, com o dia e a hora. O acontecimento sai da origem da data, e MUST NOT ser deduzido do ato que espera por ela.
- **FR-16605**: A quem não tem ato, a página MUST dizer que nada depende dela naquele Edital e onde está o que é dela. O que espera e o que é de outros MUST ficar sob demanda, com o número no resumo.
- **FR-16606**: Os documentos publicados MUST ficar à vista, com um link no topo. Quem atuou, o contato do Edital, o assistente e a exportação MUST ficar num recolhido que diz o que há dentro. Consulta disponível é link, e a indisponível continua com o motivo ao lado.
- **FR-16607**: Com mais de três vagas, cada uma MUST ser uma linha recolhida, com o que há nela no resumo, em "Onde cada lista está" e no detalhe da fase.

### Requisitos de experiência

- **UX-5100**: A ordem é: o topo e o mapa; as ações, com "Precisa fazer outra coisa?" ao lado; a fase escolhida; quem faz o quê; as listas; os documentos, as consultas e o histórico. O mapa não muda.
- **UX-5101**: Onde o mapa empilha, um botão logo abaixo de "Onde estamos" MUST levar às ações da pessoa e dizer quantas são. Na tela larga ele não aparece.
- **UX-5102**: A explicação de cada ato MUST aparecer uma vez, num recolhido só, com os atos que ela explica.

## Requisitos revistos

| Requisito | De | O que muda |
|---|---|---|
| FR-4724 | `136` | A frase de quem tem várias ações encurta: "Todas já podem ser feitas, em qualquer ordem". |
| FR-4726 | `136` | As ações se agrupam por fase; o que é de outros vem recolhido. |
| FR-4727 | `136` | "Nada depende de você neste Edital agora", com a próxima data. |
| FR-4730, FR-4731 | `136` | Sem escolha, nenhuma fase é a consultada. |
| FR-4733 | `136` | Listas que dizem o mesmo, com o mesmo destino, são uma linha. |
| FR-4737 | `136` | A coluna do ato sai, e a marca vai para a célula da fase. |
| FR-4740 | `136` | A validação fica com os documentos, e o que se consulta de vez em quando recolhe. |
| UX-317 | `136` | Ao lado das ações ficam as outras operações, e não o detalhe da fase. |
| FR-12760 | `225` | A página deixa de abrir numa fase. Ela existia para não sobrar coluna em branco, e a coluna agora é das outras operações. |

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não: nenhum ato novo.
2. **Gera pendência para Minhas atividades?** Não.
3. **Altera um fluxo existente?** Sim: o detalhe da fase deixa de vir aberto, e as ações passam a ter botão.
4. **Muda tutorial ou ajuda contextual?** Não: o "Entenda o ato" continua, e o Guia não cita esta página.
5. **Pede procedimento novo?** Não.
6. **Acrescenta ou muda o que uma tela mostra?** Sim. Entram a próxima data e o atalho no celular; saem as repetições; ficam sob demanda o detalhe da fase, o que é de outros e o histórico.

## Success Criteria *(mandatory)*

- **SC-9600**: No caso do Cefor, a página tem pelo menos um terço a menos de palavras e de altura.
- **SC-9601**: No celular, o caminho até as ações está na primeira tela.
- **SC-9602**: Num Edital de 24 vagas e 96 listas, a página cabe em um quinto da altura de antes, e nenhuma ação se perde.
- **SC-9603**: Todo destino que a página oferecia continua oferecido nela ou no detalhe da fase.
- **SC-9604**: A página não custa mais consultas ao banco do que antes.

## Fora do escopo

Permissões, regras e fluxos; o mapa; a Convocação, o Sorteio, o Portal e a composição; filtro e paginação.
