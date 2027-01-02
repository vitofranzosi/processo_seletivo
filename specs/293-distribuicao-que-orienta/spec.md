# Feature Specification: A distribuição que orienta

**Feature Branch**: `claude/293-distribuicao-que-orienta`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, numa spec só para dois diagnósticos, com implementação em dois PRs: a situação e o acompanhamento, e depois as operações e as conferências.

> **Faixa de identificadores.** Abre em **FR-20000**, **SC-12900** e **UX-8300**. Em 01/01/2027, com as branches abertas, os maiores em uso eram os da `292`.

## As decisões do usuário

O porquê de cada uma está em [research.md](research.md).

- **D-001 — A situação e a próxima ação vêm da derivação do Centro**, com os mesmos nomes. A tela não tem regra própria sobre o que fazer.
- **D-002 — Três números no lugar de dez:** inscrições, avaliadas e pendentes, com a parte concluída.
- **D-003 — Avaliadores em ordem do que falta, com uma barra discreta.** Nenhum alerta, cor de desempenho ou destaque por média: o GPS não conhece a disponibilidade de ninguém.
- **D-004 — A divisão continua pela menor carga projetada** (FR-107 da `012`). Redistribuir pelo que falta concluir é pergunta para a instituição, e fica fora.
- **D-005 — Todos marcados na primeira distribuição.** Depois de uma retirada, a pessoa só vem sem marca quando **tudo** o que falta distribuir saiu dela. Com inscrições novas no meio, ela vem marcada, e a tela avisa.
- **D-006 — O que se confirma vem antes do botão**, em toda conferência: resumo, pessoas e inscrições, consequências e impedimentos, e só então confirmar.
- **D-007 — A seleção entre páginas está sempre à vista:** quantas são, quantas estão fora da página, quais são, e como limpar.
- **D-008 — A troca completa de uma pessoa continua na Equipe do Processo** (`250`).
- **D-009 — "Consolidar" continua sendo a palavra**, e consolidar em parte continua possível.

## Por que esta feature existe

Medido em 01/01/2027, em Etapas fictícias de 23 e de 600 inscrições:

- A tela é praticamente a mesma com ninguém designado, com nada a distribuir e com tudo consolidado. Nos três casos, o botão verde só leva a uma recusa.
- Com 600 inscrições e 12 avaliadores, ela tem 5.009 px, 958 palavras e 75 caixas de marcar.
- Não há busca: achar a 412ª inscrição abre 16 páginas. O filtro por avaliador só aceita o identificador institucional, e a tela mostra o nome.
- Passar 20 inscrições de um avaliador a outro pede 28 gestos. Com todos marcados, as 20 voltam a quem as perdeu.
- A conferência para consolidar 380 tem 24.158 px, com o botão no fim.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Saber em que pé está, e o que fazer (Priority: P1)

Marta preside a comissão. Abre a Etapa e lê a situação e a próxima ação, as mesmas que o Centro do Edital indica.

**Why this priority**: é a pergunta que leva à tela, e hoje ela não responde.

**Independent Test**: a mesma Etapa em cada momento, de ninguém designado até tudo consolidado.

1. **Given** ninguém designado, **When** abre, **Then** a ação é designar avaliadores, e nenhum botão de distribuir aparece.
2. **Given** tudo distribuído, **When** abre, **Then** lê que nada depende dela agora.
3. **Given** parte avaliada, **When** abre, **Then** pode consolidar as prontas, e vê quantas faltam.
4. **Given** o Processo encerrado, **When** abre, **Then** a tela diz que é só para consulta, sem botão de ato.

### User Story 2 — Acompanhar quem avalia (Priority: P1)

**Why this priority**: com muitos avaliadores, é como se descobre onde o trabalho parou.

**Independent Test**: doze avaliadores em ritmos diferentes.

1. **Given** ritmos diferentes, **When** abre, **Then** quem tem mais pendências vem primeiro.
2. **Given** um avaliador com 44 pendentes, **When** escolhe "Ver as 44", **Then** a lista mostra exatamente essas 44, com uma ou duas avaliações por inscrição.

### User Story 3 — Achar uma inscrição (Priority: P1)

1. **Given** 600 inscrições, **When** procura por parte do nome ou do protocolo, com ou sem acento, **Then** encontra.
2. **Given** a lista, **When** escolhe um avaliador, **Then** escolhe pelo nome.

### User Story 4 — Distribuir e conferir (Priority: P1)

1. **Given** a primeira distribuição, **When** abre, **Then** todos os avaliadores vêm marcados, e ela pode desmarcar.
2. **Given** a proposta, **When** confere, **Then** lê quem recebe quantas, e quem fica sem avaliador e por quê, antes do botão.
3. **Given** uma mudança entre conferir e confirmar, **Then** nada se grava, e a proposta nova aparece.

### User Story 5 — Passar parte do trabalho (Priority: P1)

1. **Given** 20 inscrições retiradas de Diego e nenhuma outra por distribuir, **When** volta, **Then** Diego vem sem marca, com a razão.
2. **Given** 20 retiradas de Diego e 100 novas, **When** volta, **Then** Diego vem marcado, e a tela avisa que as 20 podem voltar para ele.
3. **Given** 38 selecionadas em três páginas, **When** muda de página ou de filtro, **Then** continua vendo que são 38 e quantas estão fora da página.

### User Story 6 — Consolidar com segurança (Priority: P1)

1. **Given** 380 prontas, **When** confere, **Then** lê as eliminadas primeiro, alcança todas as pessoas e motivos, e o botão vem depois.

### Edge Cases

- Duas avaliações por inscrição: "pendente" do avaliador não é "pendente" da inscrição.
- Quem saiu da Etapa com avaliações pendentes: a ação é retirá-las para distribuir de novo.
- Inscrição consolidada por ocorrência, sem avaliação: não conta como pendente.
- Reavaliação determinada por recurso: aparece como ação, e se consolida pela seleção, uma a uma.
- Inscrições ainda abertas: a tela diz o que se espera, sem oferecer o ato. Corte por refazer: a espera vem na frente, e distribuir, que o GPS aceita, fica entre as outras ações. Com caso de CPF em análise, a página continua recusando a leitura, como antes, com a razão.
- Corte em só um dos Perfis: as inscrições do outro se distribuem enquanto ele não sai.
- Vídeo que não confirmou: a inscrição está pronta, e vai à entrevista, e não à consolidação.
- Ninguém participa porque a Etapa anterior não terminou.
- A agenda publicada ou em montagem, com conflito de horário.

## Requirements *(mandatory)*

### PR 1 — Situação, orientação e acompanhamento

- **FR-20000**: A tela MUST começar pela situação da Etapa e pela próxima ação, tiradas da mesma derivação do Centro (`situacoes_da_etapa` e a agenda), com os mesmos nomes de ato. Um teste MUST comparar as duas em cada situação.
- **FR-20001**: Ação que inevitavelmente seria recusada MUST NOT ser oferecida: distribuir sem avaliador designado, sem inscrição por distribuir ou com inscrições abertas, e qualquer ato com o Processo encerrado. Operação que o comando aceita MUST continuar alcançável.
- **FR-20002**: Quando há mais de um ato possível, a tela MUST destacar o primeiro e listar os outros.
- **FR-20003**: A tela MUST mostrar inscrições, avaliadas e pendentes, e a parte das avaliações já concluída. As três contas MUST fechar; a consolidada sem avaliação aparece à parte, só quando existe. As outras contagens (aguardando a Etapa anterior, eliminadas antes, fora do corte, fora do alcance) MUST aparecer só quando existem.
- **FR-20004**: Os avaliadores MUST vir em ordem do que têm pendente, com recebidas, concluídas, pendentes e uma barra de progresso com o valor em texto. Nenhuma cor, rótulo ou destaque MUST avaliar desempenho.
- **FR-20005**: O número pendente de cada avaliador MUST levar às inscrições em que **a avaliação dele** falta.
- **FR-20006**: A lista MUST poder ser procurada por parte do nome ou do protocolo, sem distinguir acento nem caixa.
- **FR-20007**: O filtro por avaliador MUST oferecer os nomes. Os endereços antigos, com `cobertura`, `prontidao` e `avaliador`, MUST continuar valendo.
- **FR-20008**: A lista MUST vir recolhida, e aberta quando a pessoa filtra, muda de página ou chega por um link que a aponta.
- **FR-20009**: Agenda, impedimentos, ocorrência, resultados, conclusões e trilha MUST continuar alcançáveis. A agenda configurada fica à vista; sem agenda, a tela a lembra enquanto nada foi distribuído, e depois a deixa entre as outras ações.
- **FR-20010**: Consolidar as prontas, todas ou as selecionadas, MUST continuar possível com outras em avaliação, e a explicação do ato MUST continuar ao lado do botão (FR-422 da `030`).
- **FR-20011**: As avaliações de quem saiu da Etapa MUST aparecer na situação, com o gesto que as devolve.
- **FR-20012**: A leitura da tela MUST ter custo constante de consultas, e MUST NOT derivar o Centro inteiro a cada abertura. A exceção é a Etapa concluída, que lê dele o próximo passo do Edital.

### PR 2 — Operações e conferências

- **FR-20020**: Na primeira distribuição, todos os avaliadores MUST vir marcados. A escolha continua da presidência.
- **FR-20021**: Depois de uma retirada, quem perdeu as inscrições MUST vir sem marca só quando todas as que faltam distribuir saíram dele. Com outras no meio, MUST vir marcado, com aviso de que elas podem voltar. Nada novo se grava: a origem se lê das atribuições inativas.
- **FR-20022**: A conferência da distribuição MUST dizer que a divisão é pelo total recebido, quantas voltariam a quem as perdeu, e quem fica sem avaliador e por quê.
- **FR-20023**: As conferências de distribuir, retirar, consolidar e impedir MUST seguir a ordem da D-006.
- **FR-20024**: A seleção MUST atravessar páginas e filtros, com a quantidade, quantas estão fora da página, a relação das selecionadas e como limpar. Sem script, a seleção da página MUST continuar funcionando.
- **FR-20025**: A tela MUST permitir selecionar as primeiras N do filtro, dizendo a ordem usada.
- **FR-20026**: O registro de impedimento MUST poder começar na linha da inscrição, com a pessoa e a inscrição preenchidas. O motivo e a confirmação do alcance (FR-041 da `012`) continuam.
- **FR-20027**: A conferência da consolidação MUST ser compacta, com as eliminadas primeiro, e com acesso a todas as pessoas, motivos, exceções e a quem fica de fora.
- **FR-20028**: A retirada MUST avisar que a avaliação começada recomeça com quem a receber.
- **FR-20029**: A tela MUST apontar a Equipe do Processo para a troca completa de um avaliador.

### O que não muda

- **FR-20030**: Os comandos `distribuir`, `propor_rodizio`, `confirmar_rodizio`, `remover_atribuicao`, `consolidar` e o impedimento MUST NOT mudar. Testes MUST mostrar que os mesmos dados e as mesmas escolhas dão as mesmas atribuições e resultados.
- **FR-20031**: Esta feature MUST NOT criar tabela, permissão, notificação, parâmetro de administração ou algoritmo de distribuição.

## Interface

- **UX-8300**: A situação, a ação, os números e a tabela usam as peças da `277`.
- **UX-8301**: No celular, cada avaliador e cada inscrição viram um cartão, com o nome da coluna antes do valor, sem rolagem lateral.
- **UX-8302**: O foco vai ao título ou à mensagem quando a tela muda.

## Success Criteria *(mandatory)*

- **SC-12900**: Em cada situação da User Story 1, a ação destacada é a primeira que o Centro mostra para a Etapa.
- **SC-12901**: Com 600 inscrições e 12 avaliadores, a tela em andamento cabe em 1.600 px e 250 palavras, com a lista recolhida.
- **SC-12902**: Distribuir 600 entre 12 ou entre 30 avaliadores pede até 3 gestos a partir da tela.
- **SC-12903**: Passar 20 inscrições de um avaliador a outro pede até 12 gestos.
- **SC-12904**: A conferência para consolidar 380 mostra o botão em até 1.200 px.
- **SC-12905**: As atribuições criadas pela tela nova são iguais às da tela anterior, para os mesmos dados e escolhas.

## Fora do escopo

Dividir pelo que falta concluir; carga máxima ou peso por avaliador; transferir num ato só; dividir por curso; impedimentos em lote; aviso ao avaliador; painel ou indicador de produtividade. **Antes de um Edital com bancas por curso**, a divisão por curso precisa ser resolvida: hoje a proposta mistura os cursos.
