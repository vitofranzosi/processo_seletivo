# Feature Specification: A inscrição diz o necessário

**Feature Branch**: `claude/288-inscricao-enxuta`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, depois do comparativo antes e depois das telas, com três ajustes: perguntar antes de perder o que foi digitado, em "Trocar vaga"; dizer na revisão quando falta escolher a concorrência; e manter "Nenhum arquivo escolhido" sem JavaScript.

> **Faixa de identificadores.** Abre em **FR-19400**, **SC-12400** e **UX-7800**. Os números 286 e 287 ficam para duas branches de outras sessões.

## Por que esta feature existe

O usuário viu que o formulário da inscrição tinha virado um manual: explicava o que a própria tela mostra. Num Edital com reserva e dez documentos, o GPS escrevia 924 palavras entre a entrada e a confirmação, sem contar o texto do Edital. "PDF de até 10 MB, ou foto" aparecia nove vezes, a contagem dos documentos três, e o prazo ficava no fim de um parágrafo cinza.

Cinco frases eram desmentidas por outra tela. Uma dizia que bastava anexar os documentos para poder enviar, quando faltavam também outros dados.

A régua é a diretriz do AGENTS.md: a informação necessária, à pessoa certa, no momento em que ela importa. Prazo, risco, consequência, impedimento e o que alguém precisa para exercer um direito ficam à vista.

## User Scenarios

### US1 — Saber a situação de relance (P1)

1. **When** a pessoa abre a inscrição ou a revisão, **Then** lê numa caixa só que ela ainda não foi enviada, até quando enviar e o que falta.
2. **When** anexa um documento, **Then** a caixa muda o que falta e conserva o prazo.

### US2 — Preencher sem ler um manual (P1)

1. **Given** um cadastro novo no celular, **Then** os campos e o botão de "Seus dados" cabem numa tela.
2. **When** um documento é anexado, **Then** ele encolhe, e o que o Edital pede dele continua a um toque.

### US3 — Enviar sabendo que não volta atrás (P1)

1. **When** a pessoa chega ao botão "Enviar inscrição", **Then** já leu, logo antes dele, que não dá para alterar.

### Edge Cases

- **Quem já atingiu o limite de inscrições do Edital** lê quando as inscrições terminam, e não "envie até".
- **Prazo encerrado, inscrições suspensas ou Edital cancelado**: os avisos ficam como eram, e nada convida a enviar nem a editar. O que faltou aparece como "Não informado".
- **Inscrições suspensas com documento por anexar**: a caixa diz quantos não foram anexados, sem dizer que é definitivo.
- **Nome ou CPF errado**: "Corrigir", ao lado de "Seus dados", leva aonde se corrige e traz de volta.
- **Edital retificado**: a lista do que mudou e do que será removido fica inteira.
- **Só o Requerimento de Matrícula falta**: a revisão diz isso, e não "falta 1 documento". A inscrição não diz que o envio é na próxima tela.
- **Vaga com uma modalidade só**: ela é informada, e a revisão não manda escolher.
- **Recusa de um arquivo já anexado**: o motivo aparece, e o envio de outro já vem aberto.
- **Campo pela metade**: a tela diz o defeito e que ainda não foi salvo.
- **Quem usa leitor de tela** continua a ouvir a etapa e o nome do documento em cada botão, e cada "Editar" diz o quê.
- **Sem JavaScript**: o botão "Anexar" continua, com "Nenhum arquivo escolhido" ao lado, e a tela dos dados diz que trocar de vaga perde o que foi digitado. As gavetas são do próprio navegador.
- **Dados recusados pelo servidor**: o que a pessoa digitou volta aos campos e ainda não foi salvo; trocar de vaga pergunta.

## Requirements

- **FR-19400**: Nenhuma frase MUST repetir o que o título, o rótulo ou o botão da mesma tela já dizem. A lista das frases está em [research.md](research.md).
- **FR-19401**: "Sua inscrição" e a revisão MUST dizer juntos, com as mesmas palavras, que a inscrição ainda não foi enviada e até quando se pode enviar. A primeira MUST dizer também quantos documentos faltam, e as três informações MUST continuar juntas depois de cada envio de arquivo.
- **FR-19402**: A regra do arquivo MUST aparecer uma vez, antes da lista, e MUST ser a descrição de cada campo de arquivo.
- **FR-19403**: O texto do Edital sobre um documento MUST ficar à vista enquanto ele falta. Anexado, MUST ficar a um toque, com um nome que diga o que é. O do documento que comprova critério de pontuação MUST ficar à vista sempre. Nenhuma palavra dele muda.
- **FR-19404**: A revisão MUST dizer, antes do botão de enviar, que depois não dá para alterar.
- **FR-19405**: A revisão com pendência MUST dizer cada coisa que falta uma vez no aviso, com o caminho até ela. A concorrência que falta escolher MUST estar entre elas.
- **FR-19406**: O campo "nome social" MUST ter destaque entre os outros, e MUST ficar sempre à vista. A explicação e a referência ao Decreto nº 8.727/2016 MAY ficar a um toque.
- **FR-19407**: Os avisos de prazo, suspensão, cancelamento, limite e retificação, as duas declarações e as recusas de arquivo MUST continuar à vista.
- **FR-19409**: "Trocar vaga", em "Seus dados", MUST perguntar antes de descartar o que foi digitado, e MUST NOT perguntar a quem não tem o que perder.
- **FR-19408**: Regra, permissão, ordem das etapas e dado guardado MUST NOT mudar.
- **UX-7800**: A inscrição MUST NOT pedir nenhum toque a mais.
- **UX-7801**: A 375 por 812, a vaga, os quatro campos e o botão de "Seus dados" MUST caber na primeira tela de quem ainda não preencheu.
- **UX-7802**: Gaveta fechada MUST dizer no nome o que guarda.

## Success Criteria

- **SC-12400**: Da entrada à confirmação, no Edital com reserva e dez documentos, o GPS escreve pelo menos 40% menos palavras, sem contar o texto do Edital.
- **SC-12401**: Nenhuma das telas fica mais alta, a 375 por 812, e nenhuma rola para o lado.

## O que muda em outras specs

Cada requisito abaixo leva a emenda no arquivo dele, com a redação anterior.

- `057`, FR-1063: a regra do arquivo aparece uma vez, e não junto de cada seletor.
- `072`, FR-1619: sai a frase de confirmar o e-mail.
- `180`, FR-8314: a finalidade da data fica na mesma frase do nome e do CPF, que a `072` pede (FR-1627).
- `181`, FR-8362: sai a hora da confirmação.
- `237`, FR-13901: a orientação a quem perdeu o e-mail abre com um toque.
- `269`, FR-17301, UX-5800, UX-5801 e UX-5802.
- `274`, FR-17901, FR-17907, UX-6400 e UX-6401.
- `275`, UX-6501: sai o aviso de que o arquivo é anexado na hora.

## Fora do escopo

O texto dos Editais e dos modelos. A página da vaga. O Requerimento de Matrícula, redesenhado pela `246`. A convocação. A data de nascimento pedida duas vezes, que se resolve com a `281`.
