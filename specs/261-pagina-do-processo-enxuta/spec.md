# Feature Specification: A página do Processo, só com o que já se aplica

**Feature Branch**: `claude/pagina-do-processo-enxuta`, sobre a branch da `260`

**Created**: 2026-12-31

**Status**: autorizada pelo usuário em 31/12/2026, sobre a avaliação e o protótipo do mesmo dia.

> **Faixa de identificadores.** Abre em **FR-16500**, **SC-9500** e **UX-5000**. Os tetos medidos em 31/12/2026, em todas as worktrees, eram o requisito dezesseis mil quatrocentos e dez, o critério nove mil quatrocentos e um e a UX quatro mil novecentos e seis.

## Por que esta feature existe

A diretriz do usuário: **mostrar a informação necessária, no momento em que ela se torna necessária.** Cada frase da página tinha a sua razão, e somadas elas a tornaram um texto a estudar. Medido no sistema em 31/12/2026, a 1366 pixels:

- um Processo recém-criado sem Elaborador usava 201 palavras para dizer isso, e repetia "em elaboração" cinco vezes;
- os Editais começavam a 824 pixels do topo, depois de dois cartões vazios;
- "Ninguém pode elaborar" ficava ao lado de "Nenhuma condição de atenção";
- enviado o Edital para homologação, a página dizia que o próximo passo era "compor e publicar o Edital", e calava que ninguém podia homologar.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Saber o próximo passo de um Processo novo (Priority: P1)

Gil abre o Processo que acabou de criar e lê uma frase, uma explicação curta e onde clicar.

**Independent Test**: o Processo sem Elaborador, com equipe permanente, e aberto por quem elabora.

1. **Given** um Processo sem ninguém para elaborar, **When** Gil o abre, **Then** a página diz o que falta e a quem pedir, e não mostra inscrições, marcos nem atenção.
2. **Given** o Edital enviado para homologação sem ninguém para homologar, **When** Gil abre o Processo, **Then** a página diz que falta definir quem vai homologar.
3. **Given** quem elabora, **When** abre o Processo, **Then** o que fazer agora é o botão de elaborar.

### User Story 2 — Acompanhar um Processo ativo (Priority: P2)

Helena vê o trabalho e a atenção juntos, os marcos ao lado, e os Editais logo abaixo.

**Independent Test**: Processos com um, quatro e trinta e um Editais.

### Edge Cases

- **Vários Editais na mesma etapa.** O papel é do Processo, e uma frase vale para todos.
- **Editais em etapas diferentes.** Uma frase por etapa, com a falta que para o trabalho na frente.
- **Quem enviou e homologou o Edital é a única pessoa com o papel de Publicador.** Ela não publica: a página diz que falta quem publique, e por quê.
- **Uma pessoa só tem os três papéis.** A página avisa que será preciso outra para publicar.
- **Quem conduz e também tem o ato.** O botão ou o item já é o próximo passo; ao lado dele, só o que ainda falta.
- **Processo ativo sem condição de atenção.** Uma linha, e não um cartão vazio. A quem não alcança espécie alguma, nem a linha.
- **Edital cancelado antes de publicado.** Não houve inscrição nem período: a página não mostra zeros.
- **Processo terminado sem nada a mostrar.** Uma frase.
- **Demonstração.** Não há vínculo, e "falta definir" seria falso: continua "Aguardando quem elabora".

## Requirements *(mandatory)*

- **FR-16500**: A página MUST mostrar só o que se aplica à fase. Antes da primeira publicação, as inscrições, a ausência de atenção e a cobertura da lista de trabalho MUST NOT aparecer. Sem marcos por vir, a seção deles MUST NOT aparecer. No Processo terminado sem ato, condição nem marco, uma frase MUST substituir o cartão.
- **FR-16501**: A situação do Processo MUST aparecer no selo, e a contagem dos Editais por situação, no título da lista deles, quando houver mais de um. A página MUST NOT repeti-las noutro lugar.
- **FR-16502**: Publicado um Edital, o topo MUST dizer em uma linha as inscrições, com o instante da leitura.
- **FR-16503**: Publicado um Edital, "O que fazer agora" MUST dizer em uma linha que há atos em cada Edital e em Minhas atividades, sem enumerar as famílias. Sem condição de atenção, MUST dizer a ausência em uma linha, com a frase do alcance de quem lê (FR-730 da `045`).
- **FR-16504**: Os atos do Processo MUST ficar num grupo recolhido só, por último. Encerrar o Processo com todos os Editais finais continua em "O que fazer agora".
- **FR-16505**: A quem conduz, a página MUST dizer, para cada etapa até a publicação em que haja Edital, quem a faz ou que falta definir quem a faça, e neste caso a quem pedir. O que ainda faltará para publicar MUST ser dito uma vez, em uma frase. A falta de presidência MUST NOT aparecer antes da publicação.
- **FR-16506**: Quem enviou e homologou um Edital MUST NOT ser dito como quem o publica.

### Requisitos de experiência

- **UX-5000**: A ordem é: quem é; o que fazer agora e a atenção, com os marcos ao lado; os Editais; as submissões por dia; a administração. No estreito, o trabalho, a atenção e os marcos.
- **UX-5001**: Só a falta que para o trabalho MUST ter o traço âmbar, o mesmo da linha do Edital com atenção, e nunca sem o texto.

## Requisitos revistos

| Requisito | De | O que muda |
|---|---|---|
| FR-5301, FR-5302 | `147` | "Onde estamos" e o ciclo saem do Processo. Na página do Edital, que tem fases, continuam. |
| FR-5303 | `147` | A cobertura deixa de ser a frase da Lista. |
| FR-5305 | `147` | O texto de quem não tem ato, e o do Processo terminado. |
| FR-5306, FR-5307 | `147` | Ativar entra no grupo recolhido, e o impedimento é dito dentro dele. |
| FR-5318, FR-5319 | `147` | A ausência vira linha ou some; sem marcos, a seção some. |
| FR-5321 | `147` | As inscrições em uma linha, depois da primeira publicação. |
| UX-440, UX-441 | `147` | Os marcos vão para o lado; o topo deixa de ser o do Edital. |
| FR-16405 | `260` | A orientação acompanha as três etapas, e o texto encurta. |

## Success Criteria *(mandatory)*

- **SC-9500**: No Processo recém-criado sem Elaborador, a página tem no máximo um terço das palavras de antes, e os Editais começam na metade da distância do topo.
- **SC-9501**: Todo destino que a página oferecia continua oferecido, menos "Minhas atividades" antes da publicação e depois do fim, que fica na barra lateral.
- **SC-9502**: A página não rola de lado a 390 e a 1366 pixels.

## Fora do escopo

Permissões, regras e fluxos; a página do Edital; a linha de cada Edital na lista; as submissões por dia.
