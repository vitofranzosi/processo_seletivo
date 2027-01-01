# Feature Specification: A conferência mostra o que se vai confirmar

**Feature Branch**: `claude/270-conferencia-com-conteudo`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, sobre o estudo e os protótipos de 31/12/2026. É a segunda de quatro entregas; a primeira foi a `267`.

> **Faixa de identificadores.** Abre em **FR-17400**, **SC-10400** e **UX-5900**. Em 01/01/2027, com as branches abertas, o número `269` e as faixas dezessete mil e trezentos, dez mil e trezentos e cinco mil e oitocentos eram os maiores em uso.

## Por que esta feature existe

Classificar e publicar não se desfazem. Mesmo assim, a conferência em lote pede a confirmação mostrando só contagens: "108 com posição, 12 sem posição". Quem confirma não lê quem ficou em primeiro, quem empatou, quem ficou de fora nem o que o público vai ver. Para conferir, precisa abrir cada lista noutra tela e guardar na memória.

Na publicação de uma lista só, o conteúdo existe, e vem depois do botão. E não é fiel à página pública: escreve a nota com outras casas e, no sorteio, mostra uma coluna de pontuação vazia que o público não vê.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Quem preside confere as listas antes de classificar (Priority: P1)

Helena escolhe classificar quatro listas. Ela lê quais serão classificadas e quais não, com o motivo. Em cada uma vê as pessoas, na ordem, com a nota e, se quiser, a razão da posição. Vê também quem ficou de fora e por quê. Só então encontra o botão, que confirma todas de uma vez.

**Why this priority**: o ato é imutável, e hoje se confirma um número.

**Independent Test**: conferir quatro listas, com empate, gente sem posição e gente eliminada antes, e comparar o que a conferência mostra com o ato gravado depois.

1. **Given** quatro listas prontas, **When** abre a conferência, **Then** lê, antes do botão, o nome, a posição e a nota de cada pessoa de cada lista.
2. **Given** uma lista impedida e uma já classificada, **When** abre, **Then** lê as duas antes do conteúdo, cada uma com o motivo.
3. **Given** uma lista que mudou depois da conferência, **When** confirma, **Then** ela é recusada, com o que mudou, e as outras são classificadas.

### User Story 2 — O Publicador lê o que o público vai ler (Priority: P1)

Rita vai publicar o resultado preliminar. Ela vê a lista como a página pública a mostrará, até quando se poderá recorrer e o que deixa de valer. O que é só da gestão está dito à parte.

**Why this priority**: não se despublica.

**Independent Test**: comparar célula a célula a tabela da conferência com a da página pública, depois de publicar.

1. **Given** quatro listas classificadas, **When** confere o preliminar, **Then** lê as quatro tabelas, iguais às que o público lerá, e a data em que termina o prazo de recurso.
2. **Given** pessoas sem posição, **When** confere, **Then** lê quantas são, com o aviso de que não aparecem na página pública.
3. **Given** uma lista já divulgada, **When** confere a nova publicação, **Then** lê que ela substitui a de tal data.
4. **Given** uma lista só, na tela dela, **When** abre a prévia, **Then** o conteúdo vem antes das escolhas e do botão.

### Edge Cases

- **Lista com centenas de pessoas.** A tabela rola numa moldura, e a página não cresce com ela.
- **Listas pequenas.** Todas vêm abertas, sem clique.
- **Lista vazia.** Diz por que está vazia, no lugar da tabela (`265`).
- **Empate sem solução.** As pessoas dividem a posição, e a marca está na linha delas.
- **A explicação não confere com a ordem.** A lista aparece com o aviso da `228`, sem a razão.
- **Processo encerrado ou cancelado.** O resultado que abriria prazo de recurso aparece como impedido, com a recusa do comando (`256`).
- **Nenhuma lista a praticar.** Aparecem os motivos, sem botão.
- **Classificação por sorteio.** Não se classifica aqui. Na publicação, a proveniência do sorteio aparece como na página pública, e não há coluna de nota.
- **Grupos de prioridade.** A divisão por grupo aparece nas duas conferências (`204`).
- **Edital que nega recurso, ou que nada declarou.** O primeiro é dito. O segundo não vira negativa (`225`).
- **Definitivo de um resultado já divulgado como preliminar.** Não abre prazo novo, e a conferência diz isso.
- **A mesma pessoa em duas listas.** Aparece nas duas, e a página diz que ocupa no máximo uma vaga (`228`).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-17400**: A conferência de classificar MUST mostrar, para cada lista a classificar, cada pessoa com posição, com o lugar, o nome, o protocolo, a modalidade e a nota, na ordem que o ato gravará.
- **FR-17401**: A razão de cada posição, com o critério que separou quem tem a mesma nota, MUST estar disponível ali, pela mesma leitura e pela mesma chave da tela de uma lista (`228`).
- **FR-17402**: Cada lista MUST dizer quem ficou sem posição e quem não chegou a ela, agrupado e com os nomes. O motivo que traz a nota fica na linha da pessoa.
- **FR-17403**: Toda lista que não será praticada MUST aparecer antes do conteúdo, com o motivo, separada em "não pode agora" e "já está feita".
- **FR-17404**: A conferência de publicar MUST mostrar, de cada lista, a tabela que a página pública mostrará. As duas MUST sair do mesmo modelo de página, e a do sorteio MUST trazer a proveniência, recolhida e fora do quadro que rola.
- **FR-17405**: O que não vai à página pública MUST ser dito à parte: quantas pessoas ficam sem posição, pela consequência, sem nome e sem motivo. O motivo traz a nota da pessoa ou o texto da comissão. Nenhum papel passa a ler dado que não lia.
- **FR-17406**: A conferência de publicar MUST dizer o que a publicação produz: a data em que termina o prazo de recurso, pela conta da interposição; ou que não abre prazo novo; ou que não cabe recurso, quando o Edital o declara. MUST dizer também que divulgação substitui e, na correção por recurso, a frase que a página trará.
- **FR-17407**: A confirmação MUST vir depois do conteúdo e das consequências, e MUST continuar única para todas as listas. Nenhuma tela, campo ou confirmação nova.
- **FR-17408**: A ordem e a projeção pública que a tela mostra MUST ser as que a assinatura de cada lista cobre. A data do prazo e quem não chegou à lista são leituras do momento, e não as cobre. As recusas por mudança entre a conferência e a confirmação continuam as de hoje (`049`, `229`, `017`).
- **FR-17409**: A prévia de publicar uma lista só MUST seguir a mesma ordem: o conteúdo, as escolhas, as consequências e o botão. A recusa e os avisos continuam no alto.
- **FR-17410**: O conteúdo MUST ser composto só quando a conferência é aberta. A tela da classificação, que pergunta o alcance dos gestos, MUST NOT pagar por ele.

### Requisitos de experiência

- **UX-5900**: Até vinte pessoas somadas, todas as listas vêm abertas. Acima disso, só a primeira. Cada lista fechada diz, na linha dela, quantas pessoas tem e quantas ficaram de fora.
- **UX-5901**: A tabela comprida MUST rolar dentro de uma moldura alcançável pelo teclado, com o cabeçalho à vista.
- **UX-5902**: No celular, cada pessoa MUST caber numa linha curta, com o lugar, o nome e a nota, sem rolagem lateral.
- **UX-5903**: As conferências de classificar e de publicar MUST dizer "lista", e não "recorte".
- **UX-5904**: As regras da nota e do desempate MUST aparecer uma vez para todas as listas, recolhidas.

## Requisitos revistos

| Requisito | De | O que muda |
|---|---|---|
| UX-092 | `049` | Os três grupos continuam com título próprio. Ao classificar e publicar, os títulos dizem o ato, e os que não serão praticados vêm antes. |
| FR-13031 | `228` | Os alertas por lista continuam. Agora vêm junto do conteúdo a que se referem. |
| FR-1856 | `083` | Na prévia de publicar uma lista só, o que acontece ao confirmar vem antes do botão, e não mais antes do formulário inteiro. A recusa continua logo depois do título. |

O estudo de 31/12 previa a mudança de "faixa" para "quem avança". Ela fica para a terceira entrega, porque a palavra vem da leitura que a tela de uma lista também usa.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não.
2. **Gera pendência para Minhas atividades?** Não.
3. **Altera um fluxo existente?** Não: o mesmo número de telas e de cliques.
4. **Muda tutorial ou ajuda contextual?** O Guia e o treinamento são conferidos depois do merge.
5. **Pede procedimento novo?** Não.
6. **Acrescenta ou muda o que uma tela mostra?** Sim. Entram as pessoas, os motivos, a prévia fiel e o prazo de recurso. Sai a explicação sobre atos e recortes.

## Success Criteria *(mandatory)*

- **SC-10400**: A ordem gravada é igual, pessoa a pessoa, à que a conferência mostrou, em toda lista praticada.
- **SC-10401**: A tabela da conferência é igual, célula a célula, à da página pública, no preliminar, no definitivo e no sorteio.
- **SC-10402**: A altura da página não acompanha o número de pessoas: com 900 inscrições, cresce no máximo um quinto sobre a de 120. Nenhuma largura rola de lado.
- **SC-10403**: O número de consultas não cresce com a quantidade de pessoas. O custo antes e depois é medido e declarado, inclusive com mil pessoas.
- **SC-10404**: Classificar ou publicar todas as listas custa os mesmos cliques de antes.

## Fora do escopo

A tela de uma lista e a conferência dela; definir quem avança; as vagas e a `268`; a distribuição; os recursos. As conferências em lote dessas operações continuam como estão. Nenhuma regra, permissão, tabela ou migration.
