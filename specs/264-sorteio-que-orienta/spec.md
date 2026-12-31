# Feature Specification: O Sorteio que orienta sem repetir

**Feature Branch**: `claude/sorteio-que-orienta`

**Created**: 2026-12-31

**Status**: autorizada pelo usuário em 31/12/2026, sobre os protótipos do mesmo dia, com refinamentos.

> **Faixa de identificadores.** Abre em **FR-16800**, **SC-9800** e **UX-5300**. Os tetos medidos em 31/12/2026, em todas as worktrees, eram o requisito dezesseis mil setecentos e dez, o critério nove mil setecentos e quatro e a UX cinco mil duzentos e três, os três da `263`.

## Por que esta feature existe

A `142` acertou a sequência e os nomes: congelar, obter a semente, sortear. A tela contava essa sequência inteira, em toda situação, em quatro lugares: os cartões dos passos, uma seção por passo, os cartões das listas e as explicações. Medido em 31/12/2026:

- a ação da vez ficava entre 1.536 e 2.713 pixels do topo, sempre fora da primeira tela; no celular, até 4.646;
- na anulação, o passo dizia "Agora", e o formulário estava dentro de uma seção recolhida;
- com a extração trocada por Retificação, o mesmo aviso aparecia uma vez por lista;
- a tela dizia "não congele hoje", e os botões verdes de congelar eram o maior destaque dela.

Quem nunca usou a tela precisa responder depressa a três perguntas: em que situação estou, o que preciso fazer agora e o que acontecerá depois.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Quem conduz sabe em que pé o sorteio está e o que fazer (Priority: P1)

Helena abre o sorteio. A primeira frase diz o que falta. Logo abaixo está o formulário da vez, com a consequência dita uma vez, e ao lado a extração.

**Independent Test**: um sorteio percorrido de "nada congelado" a "resultado divulgado", com a ação da vez comparada à do Centro em cada estado.

1. **Given** três listas por congelar, **When** abre a tela, **Then** lê "Falta congelar a relação das 3 listas" e, para cada uma, os participantes com número antes do botão.
2. **Given** a relação congelada e a extração marcada para daqui a cinco dias, **When** abre a tela, **Then** lê a data e o que vem depois, e nenhum botão aparece como ação do momento.
3. **Given** a semente obtida, **When** abre a tela, **Then** lê os números da extração antes dos botões de sortear.
4. **Given** as listas sorteadas, **When** abre a tela, **Then** lê se o resultado foi divulgado e com quem está o próximo passo.

### User Story 2 — Várias vagas, a mesma extração (Priority: P1)

O Edital tem duas vagas com o mesmo concurso. Helena congelou a relação de uma. A tela diz que falta a outra, com o caminho, em vez de mandar obter a semente.

**Independent Test**: duas vagas com a mesma extração, percorridas até os dois sorteios.

### User Story 3 — A transmissão pública (Priority: P2)

A tela é projetada durante o sorteio. Quem assiste vê quem participa e com que número, os números da extração antes do ato e, depois dele, o manifesto e a ordem.

**Independent Test**: cada ato praticado numa janela de 1280 por 720.

### Edge Cases

- **Inscrições abertas.** A tela diz até quando, e que congela depois.
- **Extração que não serve mais.** A saída é a Retificação, e vem no lugar da ação. Congelar continua disponível, na lista, como exceção (D-005 da `102`, preservada).
- **Relação presa à extração antiga.** O aviso aparece uma vez por causa. Os nomes das listas só aparecem quando não são todas.
- **Uma Retificação ainda por vir.** Suceder a relação não é a ação da vez, e continua na lista.
- **Lista à espera da Etapa de habilitação.** A projeção é zero, e não falta gente: a tela diz o que se espera.
- **Inscrições suspensas.** A frase é a da recusa, com a saída, e não um prazo que não corre.
- **Anulação sem extração nova.** O próximo passo é a Retificação, e a tela o diz.
- **Lista sem inscrito.** Não conta nas frases, e tem cartão dizendo que não se aplica.
- **Extração ilegível ou cadeia esgotada.** A recusa fica à vista, mesmo com listas ainda por congelar.
- **Sem a derivação do andamento.** Os passos aparecem sem situação, e os formulários continuam (FR-4918 da `142`).
- **Modalidade chamada "Ampla concorrência".** O alcance ao lado do nome a separa da ampla.

## Requirements *(mandatory)*

- **FR-16800**: A tela MUST começar pela situação do sorteio, em uma frase, que conta só as listas com participantes.
- **FR-16801**: A situação e a ação da vez MUST sair da derivação do andamento, a mesma do Centro e de Minhas atividades. As condições dos formulários MUST continuar as mesmas.
- **FR-16802**: Os quatro passos MUST aparecer em uma linha, com nome, sinal e contagem. O quarto é "Divulgar o resultado", que é o que falta depois do sorteio, e conta a lista cujo resultado vigente o público já lê, preliminar ou definitivo. Divulgadas todas, o passo MUST dizer qual: "Resultado preliminar divulgado" ou "Resultado definitivo divulgado".
- **FR-16803**: O formulário da vez MUST ocupar o lugar principal, com a consequência dita uma vez, antes do botão. Ao congelar, a relação inteira MUST vir antes do botão.
- **FR-16804**: Cada lista MUST ter um cartão só, com a relação, o sorteio, o resultado e o corte. A ordem sorteada, os participantes e o registro para conferência (o resumo, a semente, o manifesto e quem praticou) MUST ficar nele, a um clique, com os links do canal público à vista.
- **FR-16805**: O que não é a vez MUST NOT aparecer como ação do momento. Obter a semente antes da hora continua disponível, a pedido, sem bloqueio nem confirmação. Corrigir a relação e anular o sorteio ficam no cartão da lista, recolhidos.
- **FR-16806**: Quem não pratica o ato MUST ler o que se espera, e de quem. A origem da permissão fica a um clique.
- **FR-16807**: Sem ação agora, a tela MUST dizer o que vem depois e, havendo data, quando.
- **FR-16808**: Enquanto os números não são obtidos, quando outra vaga do Edital usa a mesma extração e ainda tem relação a congelar, a tela MUST dizer qual, com o caminho. Com a Loteria Federal, no dia da extração já é tarde. Ao obter a semente, MUST dizer para quantas vagas ela vale.
- **FR-16809**: O aviso sobre relação que não pode ser sorteada MUST aparecer uma vez por causa.
- **FR-16810**: O que impede uma lista MUST ser dito também quando outra lista tem ação, com a saída. A lista que só uma Retificação destrava MUST NOT segurar a ação das outras.

### Requisitos de experiência

- **UX-5300**: A ordem é: a mensagem do ato, quando há; a situação; os passos; a ação da vez, com a extração ao lado; as listas; a regra do sorteio e a explicação dos passos, recolhidas.
- **UX-5301**: A lista de todos MUST se chamar "Ampla concorrência", como nas outras telas, com o alcance ao lado: "todos os inscritos" ou, com Etapa de habilitação, "todos os habilitados".
- **UX-5302**: O título MUST NOT repetir "Sorteio" quando o nome do marco já começa por ele.
- **UX-5303**: Os números da extração MUST estar à vista antes do botão de sortear, também no celular.

## Requisitos revistos

| Requisito | De | O que muda |
|---|---|---|
| FR-4900 | `142` | O quarto passo passa de "Consultar a ordem sorteada" a "Divulgar o resultado". |
| FR-4901 | `142` | O que cada passo é, por quê e se volta atrás ficam numa explicação só, recolhida. |
| FR-4904, FR-4911, FR-4912, FR-4914 | `142` | A organização por passo dá lugar à organização por lista. |
| FR-4905 | `142` | Os passos dizem a contagem; a situação de cada lista está no cartão dela. |
| FR-4907 | `142` | O método sai do passo da semente para uma seção própria, inteiro e recolhido. |
| FR-4909 | `142` | Fora da vez, o botão de observar fica recolhido em "Consultar a fonte agora". |
| FR-4916 | `142` | O "Próximo nesta lista" sai desta tela: a situação e a ação da vez, logo abaixo da mensagem, são o próximo passo. |

Ficam como estavam a FR-4902, a FR-4903, a FR-4906, a FR-4908, a FR-4910, a FR-4913, a FR-4915, a FR-4917 e a FR-4918, e as regras da `021`, da `035`, da `102`, da `122` e da `126`.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não: nenhum ato novo.
2. **Gera pendência para Minhas atividades?** Não.
3. **Altera um fluxo existente?** Não: os atos, as condições e a ordem são os mesmos.
4. **Muda tutorial ou ajuda contextual?** Sim: as ajudas de cada passo viram uma, "Entenda os passos do sorteio", com o link do Guia. O guia de treinamento acompanha.
5. **Pede procedimento novo?** Não.
6. **Acrescenta ou muda o que uma tela mostra?** Sim. Entram a frase da situação, o que vem depois e as outras vagas da mesma extração. Saem as repetições da mesma lista. Ficam sob demanda os resumos criptográficos, a origem da permissão e a explicação de cada passo.

## Success Criteria *(mandatory)*

- **SC-9800**: Em todos os estados medidos, a tela tem menos da metade das palavras de antes.
- **SC-9801**: Em todos os estados com ação, o primeiro botão está na primeira tela, a 1280 por 900.
- **SC-9802**: Em cada estado do percurso, a ação da tela é a providência do Centro para a mesma pessoa.
- **SC-9803**: Nenhum formulário, campo ou destino que a tela oferecia se perde.
- **SC-9804**: A tela não custa mais consultas ao banco do que antes, fora um número fixo de consultas, que não cresce com a quantidade de vagas que usam a mesma extração.

## Fora do escopo

As regras do sorteio, da relação, da fonte, da anulação e da divulgação; o portal e a página pública de verificação; um modo próprio para transmissão.
