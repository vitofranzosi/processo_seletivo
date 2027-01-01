# Feature Specification: Uma lista por vez, e quem avança

**Feature Branch**: `claude/273-classificar-uma-lista` e, sobre ela, `claude/273-quem-avanca`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, com as duas decisões abaixo. É a terceira de quatro entregas; antes dela vieram a `267` e a `270`. Uma spec e dois PRs.

> **Faixa de identificadores.** Abre em **FR-17700**, **SC-10700** e **UX-6200**. Em 01/01/2027, com as branches abertas, os maiores em uso eram os da `272`.

## As duas decisões do usuário

- **D-001 — A página da lista é a conferência.** Quando a lista é uma só, a tela intermediária sai. A página mostra o conteúdo, as consequências e o botão que confirma. As proteções contra mudança entre ler e confirmar continuam, também ao refazer.
- **D-002 — "Faixa" sai destas telas, das conferências delas, do Guia e do treinamento.** Com Etapa seguinte, "Definir quem avança". Sem ela, "Definir até quem pode ser convocado". Chamar mais pessoas e corrigir uma definição continuam dois atos, com dois nomes. Não há troca no resto do GPS.

## Por que esta feature existe

A condução (`267`) e a conferência em lote (`270`) já dizem o que fazer e mostram o que se confirma. As duas telas de uma lista só, não. Medido em 01/01/2027, num Edital fictício de quatro listas e 120 inscrições:

| Tela | Altura a 1280 | Botão | Altura a 390 |
|---|---|---|---|
| Lista de 108 pessoas, já classificada | 8.498 px | nenhum | 12.042 px |
| Lista de 28 pessoas, pronta para classificar | 3.622 px | 3.489 px | 5.974 px |
| Definir quem avança, 108 pessoas | 7.824 px | 7.693 px | 17.512 px |

No fim dessa rolagem, o botão não confirma: abre outra tela, com contagens do que já se leu. A tela de quem avança não mostra a nota, nem por que a última pessoa entrou e a seguinte não, e repete em cada linha a mesma causa.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Classificar uma lista sem sair dela (Priority: P1, PR 1)

Helena abre a lista de escola pública. Lê em que pé ela está, as pessoas na ordem, quem ficou de fora e o que acontece ao classificar. Clica uma vez, e a lista está classificada.

**Independent Test**: classificar uma lista pela página, e comparar a ordem gravada com a mostrada.

1. **Given** uma lista pronta, **When** abre, **Then** o botão "Classificar a lista" está na página, depois do conteúdo e das consequências, e confirma.
2. **Given** uma nota que mudou depois de ela abrir a página, **When** confirma, **Then** nada é gravado, e a mesma página volta com quem mudou, a ordem de agora e o que ela tinha escrito.
3. **Given** uma lista ainda sem resultado, **When** abre, **Then** lê o que falta e o caminho, sem botão.

### User Story 2 — Refazer com o motivo ao lado do que muda (Priority: P1, PR 1)

Um recurso mudou uma nota. Helena lê quem muda de lugar, a ordem nova, e escreve o motivo ali.

1. **Given** uma lista desatualizada, **When** abre, **Then** o que muda vem antes da tabela, e o motivo e as decisões de recurso, junto do botão.
2. **Given** uma lista em dia, **When** abre, **Then** refazer está recolhido, com o motivo exigido.

### User Story 3 — Ver quem está no limite (Priority: P1, PR 2)

Helena vai definir quem avança. Lê "Avançam 33 pessoas: as 20 vagas da lista, 10 suplentes e 3 empatadas no 30º lugar". Vê quem é a última dentro, quem é a primeira fora e o que as separou.

1. **Given** uma lista classificada, **When** abre, **Then** a frase soma exatamente quem avança, e as pessoas próximas do limite aparecem juntas, com a nota e o critério.
2. **Given** o último lugar decidido no desempate, **When** lê o limite, **Then** lê o critério e os dois valores.
3. **Given** um empate que o Edital manda esperar, **When** abre, **Then** lê por que não dá para definir, e quem está empatado.

### User Story 4 — Chamar mais gente não é corrigir (Priority: P2, PR 2)

1. **Given** uma definição em dia que admite continuação, **When** abre, **Then** "Chamar mais pessoas da lista" e "Refazer" estão separados, e cada um diz o que faz com a definição atual.
2. **Given** a quantidade informada, **When** confere, **Then** lê as pessoas que serão chamadas antes de confirmar.

### Edge Cases

- **Lista com centenas de pessoas.** Rola no quadro, e um caminho leva direto ao limite.
- **Lista vazia, sem ninguém a esperar.** Diz por quê, e ainda se classifica (`265`).
- **A explicação não confere com a ordem.** O aviso da `228`, sem a razão.
- **O ato nasceu por outra pessoa enquanto se lia.** Nada é gravado; a página volta como refazer, e pede o motivo.
- **Página aberta antes desta versão.** O envio sem a confirmação explícita não grava, e volta à página.
- **Marco que a Retificação removeu.** A página mostra o que está registrado e não oferece ato (`015`).
- **Quem só consulta.** Lê tudo, sem formulário, e sabe a quem pedir (`033`).
- **Todas as pessoas avançam, ou nenhuma.** A frase diz isso, e não há limite a mostrar.
- **Definição feita em mais de uma vez.** O limite é o da última chamada.
- **Classificação por sorteio.** Não se classifica aqui; quem avança se define, sem nota.
- **Sem Etapa seguinte.** Nenhum texto promete Etapa: fala de quem pode ser convocado.

## Requirements *(mandatory)*

### A lista (PR 1)

- **FR-17700**: A página da lista MUST ser a conferência dela. O botão MUST praticar o ato, e a tela intermediária MUST deixar de existir.
- **FR-17701**: O envio MUST levar a confirmação explícita, a assinatura do que a página mostrou, a chave de idempotência e o retrato. Sem a confirmação explícita, nada é gravado.
- **FR-17702**: Recusado porque o cálculo mudou ou porque outro ato nasceu, o envio MUST voltar à mesma página, sem gravar, com o que mudou no alto, a ordem de agora, e o motivo e as decisões que a pessoa tinha informado.
- **FR-17703**: A página MUST começar pela situação em uma frase: pronta; classificada em tal data; precisa ser refeita, e por quê; ou o que ainda falta. A divulgação MUST ser dita na mesma leitura, com quem a faz.
- **FR-17704**: A tabela MUST ser a da conferência em lote, na mesma moldura, com a chave dos motivos. Quem fica de fora MUST vir agrupado como nela, com os nomes.
- **FR-17705**: As consequências MUST vir junto do botão: o registro em nome da pessoa, o que acontece com a classificação anterior, e que o público só vê depois da publicação.
- **FR-17706**: Ao refazer uma lista desatualizada, o que muda MUST vir antes da tabela. O motivo e as decisões de recurso MUST ficar junto do botão, e a página MUST dizer que a decisão não marcada continua pendente.
- **FR-17707**: As regras da ordem, o registro do ato e o histórico MUST ficar a um clique.
- **FR-17708**: Com definição de quem avança prevista ou feita, a página MUST oferecer um caminho direto à linha do limite dentro da tabela.

### Quem avança (PR 2)

- **FR-17720**: A página MUST dizer em uma frase quantas pessoas avançam e de onde vem o número: as vagas da lista ou o número fixo do Edital, os suplentes e os empatados no último lugar. A soma MUST fechar. Quando a lista acaba antes, MUST dizer isso.
- **FR-17721**: A página MUST mostrar à parte quem está no limite: as últimas pessoas que avançam e as primeiras que não avançam, com o lugar, a nota e o que separou as duas do meio.
- **FR-17722**: A tabela MUST ser a da classificação, com a nota, a razão da posição e a linha que separa quem avança. A causa que é a mesma para todos abaixo da linha MUST NOT se repetir em cada pessoa. Quem segue por outra lista MUST continuar dito.
- **FR-17723**: Definir e refazer MUST se praticar na própria página, com as proteções da FR-17701 e da FR-17702. A conferência intermediária desses dois sai.
- **FR-17724**: "Chamar mais pessoas da lista" MUST ficar separado de "Refazer", com o que cada um faz com a definição atual, e MUST manter a conferência própria, porque a quantidade só se sabe depois de pedida.
- **FR-17725**: A conferência em lote de definir quem avança MUST mostrar, por lista, a frase da FR-17720, o limite da FR-17721 e as pessoas. Ela segue a `270`: o que não pode vem primeiro, e o botão vem no fim.
- **FR-17726**: A página MUST dizer que avançar não é ter vaga, e quem define as vagas.
- **FR-17727**: Nenhuma regra do alvo, do empate, do excedente, da continuação ou da sucessão muda. A recomendação de aguardar e o aviso de reingresso continuam, antes do botão.

### Terminologia (a leitura comum no PR 1; o resto no PR 2)

- **FR-17730**: Nas telas de uma lista, de quem avança, nas conferências delas, no Guia e no treinamento, MUST NOT aparecer "faixa", "corte", "progressão", "alvo" nem "geração". O nome técnico ("no GPS: emitir o corte", "emitir a ordem") fica no registro do ato, e não na página que se confere (pedido do usuário de 01/01/2027, que revê a decisão de 22/12/2026 para estes dois atos).
- **FR-17733**: O empate que os critérios não desfazem MUST ser dito como "posição dividida", sem cor de alerta. Só o que impede definir é aviso. O motivo de quem não tem nota MUST ser lido como "Sem nota em…", sem mudar o que está gravado.
- **FR-17734**: Depois de definida, a frase MUST continuar dizendo como se chegou ao número, do que o registro guardou; sem os dados, diz só o número.
- **FR-17731**: O nome do ato MUST ser "Definir quem avança" com Etapa seguinte e "Definir até quem pode ser convocado" sem ela, do mesmo lugar único (`267`).
- **FR-17732**: O documento do Edital, a composição, a Retificação, as vagas, a convocação, a trilha e as notas já publicadas MUST NOT mudar de palavra nesta feature, salvo o nome do ato, que é um só.

### Requisitos de experiência

- **UX-6200**: A ordem da página é: a situação; o que pede atenção; o que muda, quando há; as pessoas; quem fica de fora; o botão, com as consequências; e, recolhidos, as regras, o registro e o histórico.
- **UX-6201**: A moldura da lista sozinha MUST ser mais alta que a da conferência em lote, e MUST caber na janela.
- **UX-6202**: No celular, MUST valer a linha curta por pessoa da `270`, sem rolagem lateral.
- **UX-6203**: As explicações que a `267` e a `270` tiraram MUST NOT voltar: nada de definir termos que a tela não usa, nem de dizer que abrir a página não grava.

## Requisitos revistos

| Requisito | De | O que muda |
|---|---|---|
| FR-4035 a FR-4037, UX-227 | `126` | O que a confirmação dizia passa à página: os alertas nomeiam quem está sem resultado, e quem fica sem posição vem agrupado por motivo. |
| FR-4215 | `128` | Não há mais rota de confirmação a fechar. O envio que a página não oferece é recusado pelo comando. |
| FR-13030 | `228` | Vale para a página da lista, que é a conferência. |
| FR-13104 | `229` | A recusa volta à página da lista, com o que mudou, e não a uma conferência separada. |
| FR-1051 | `057` | O bloco "Termos desta tela" sai da página da lista e da de quem avança: as palavras dele deixam de ser usadas. |
| FR-5825 a FR-5828, UX-531 | `152` | A definição e a sucessão se conferem na própria página. A faixa seguinte mantém a conferência dela. |
| FR-1002 | `055` | Os seis números dão lugar à frase da FR-17720. |
| FR-424 | `030` | A definição no primeiro uso sai da página da lista: a frase da situação e as regras recolhidas dizem o mesmo. "No GPS: emitir a ordem" passa ao registro do ato. |
| FR-17108 | `267` | O nome sem Etapa seguinte muda para "Definir até quem pode ser convocado". |

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não.
2. **Gera pendência para Minhas atividades?** Não. Muda o nome de uma providência, sem Etapa seguinte.
3. **Altera um fluxo existente?** Sim: um passo a menos ao classificar e ao definir numa lista só.
4. **Muda tutorial ou ajuda contextual?** Sim: o Guia e o treinamento, no PR 2, e os passos que citam a tela de conferência, no PR 1.
5. **Pede procedimento novo?** Não.
6. **Acrescenta ou muda o que uma tela mostra?** Sim. Entram a situação em uma frase, o limite e a nota em quem avança. Saem a tela intermediária, as definições de termos e os seis números.

## Success Criteria *(mandatory)*

- **SC-10700**: Classificar, refazer, definir e refazer a definição numa lista custam um clique a menos, e a ordem e a definição gravadas são iguais às mostradas.
- **SC-10701**: Em toda mudança entre ler e confirmar, nada é gravado e a página diz o que mudou.
- **SC-10702**: Com 108 pessoas, a página da lista e a de quem avança caem a menos de um quarto da altura de hoje, a 1280 e a 390, sem rolagem lateral.
- **SC-10703**: A frase de quem avança soma exatamente o número de pessoas gravado, em todo tipo de alvo e de empate.
- **SC-10704**: Nenhum ato, destino, aviso ou dado que as telas ofereciam a cada papel se perde.
- **SC-10705**: O número de consultas não cresce com as pessoas, e o custo antes e depois é medido e declarado, inclusive com 900 inscrições.

## Fora do escopo

A ocupação das vagas e a `268`; a distribuição; os recursos; a palavra "faixa" no resto do GPS; qualquer regra, permissão, tabela ou mecanismo genérico.
