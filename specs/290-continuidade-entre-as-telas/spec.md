# Feature Specification: Continuidade entre as telas da gestão

**Feature Branch**: `claude/290-passagens-da-gestao`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, só como mudança de apresentação. Uma spec e dois PRs: as passagens, e as palavras (`claude/290-palavras`).

> **Faixa de identificadores.** Abre em **FR-19600**, **SC-12600** e **UX-8000**. Em 01/01/2027, com as branches abertas, os maiores em uso eram os da `288`.

## Por que esta feature existe

As telas da gestão já se explicam uma a uma. Percorrida em sequência, num Edital fictício de quatro listas, a seleção ainda se perdia **entre** elas:

1. O Centro punha "Preencher a vaga disponível" de uma lista antes de "Convocar 4 titulares" de outra, com a frase "em qualquer ordem". Minhas atividades já separava as duas.
2. Convocada a ampla, a tela dizia "Próximo: publicar o resultado definitivo" e calava sete titulares por chamar nas reservadas.
3. Definido quem avança, a tela dizia "falta o resultado de quem avançou" e não levava à avaliação.
4. A tela recomendava aguardar, e o botão principal era o de fazer.
5. "Não enviado" aparecia em vermelho segundos depois da convocação, com catorze dias de prazo.
6. O Centro dizia "Avaliação: concluída" com a avaliação de quem avançou inteira por fazer.
7. "Publicar o resultado está com quem publica resultados" não dizia quem, nem que ninguém tinha o papel.
8. Recarregada a página, o próximo passo sumia.

## O limite desta entrega

**Só apresentação.** Nada muda no que a pessoa pode ou não fazer, na ordem que o Edital manda, nas permissões, nos prazos nem no que se grava. A ordem das ações é sugestão de leitura: nenhuma deixa de ser oferecida, e nenhuma passa a esperar outra.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Saber qual ação vem primeiro (Priority: P1)

1. **Given** titulares a chamar numa lista e uma vaga a preencher com suplente noutra, **When** a presidência abre o Centro, **Then** "Convocar 4 titulares" é a ação destacada, e a outra vem em "Se for preciso", com o link.
2. **Given** só a vaga a preencher, **When** abre, **Then** ela é a destacada, com o rótulo "Se for preciso".

### User Story 2 — Ir direto ao que vem depois (Priority: P1)

1. **Given** a ampla recém-convocada e a reservada por convocar, **When** a tela confirma, **Then** diz que esta lista espera as respostas, e leva à convocação da outra.
2. **Given** quem avança definido em todas as listas, **When** a tela confirma, **Then** leva à avaliação de quem avançou.

### User Story 3 — Retomar na segunda-feira (Priority: P1)

1. **Given** a lista classificada na sexta, **When** a pessoa volta à página dela, **Then** lê o próximo passo, sem ter praticado ato nenhum.
2. **Given** uma lista sem nada a fazer, ou só com um suplente a chamar se for preciso, **When** abre a convocação dela, **Then** lê o que as outras listas pedem.

### User Story 4 — Não ler erro onde não há (Priority: P1)

1. **Given** uma convocação no prazo, **When** a comissão vê o documento que não chegou, **Then** lê "A enviar"; vencido o prazo, "Não enviado".
2. **Given** uma convocação sem data de vencimento, **When** a tela fala do prazo, **Then** diz que não há data, e não que o prazo está correndo.

### Edge Cases

- **Quem não vê os nomes no Centro** (`161`): lê o papel, e não a pessoa.
- **Ninguém com o papel**: a tela diz qual vínculo falta.
- **Documento condicionado, ou entregue fora do portal**: o sinal dele não muda.
- **Renúncia ou resultado já registrado**: o documento que faltou continua como estava.
- **Quem acumula papéis**: depois de convocar, lê primeiro as outras convocações, e não a publicação que também é dele.
- **Processo encerrado**: quem volta à página não lê próximo passo, porque nenhum ato seria aceito.
- **Lista por refazer**: o próximo passo é refazer, e o bloco de quem volta não aparece.

## Requirements *(mandatory)*

- **FR-19600**: Entre as ações da pessoa, e entre as de cada outro papel, a condicional MUST vir depois das necessárias. A mudança MUST NOT retirar ação, link nem possibilidade.
- **FR-19601**: O Centro MUST mostrar as condicionais em "Se for preciso", com o nome que Minhas atividades usa. Elas MUST NOT disputar o destaque com uma necessária, e MUST continuar na contagem do alto.
- **FR-19602**: Depois de um ato, o que as outras listas pedem MUST seguir a mesma preferência da lista atual: primeiro o que é da pessoa, depois o que alguém pratica, e só então o que espera. Se nesta lista só houver o condicional, o que as outras pedem MUST vir antes.
- **FR-19603**: Depois de convocar, a continuação da lista MUST ser a espera das respostas, e não o ato que outro papel deve à classificação.
- **FR-19604**: Sem ação na tela da classificação, o próximo passo MUST incluir a Etapa que recebe quem avançou.
- **FR-19605**: A fase Avaliação MUST NOT aparecer concluída, no Edital ou numa lista, enquanto faltar a Etapa de quem avançou. O resumo MUST dizer qual.
- **FR-19606**: O que está com outra pessoa MUST trazer o nome dela, ou o vínculo que falta, para quem já vê os nomes no Centro. Para os demais, o papel.
- **FR-19607**: O próximo passo MUST continuar na página da lista classificada e na de quem avança, sem depender de um ato recém-praticado. Na convocação de uma lista sem ato necessário, a página MUST dizer o que as outras listas pedem à pessoa.
- **FR-19608**: Quando a tela recomenda aguardar antes de definir quem avança, o botão principal MUST ser o de voltar, e o de definir MUST continuar disponível, como "mesmo assim". Numa conferência de várias listas, isso vale quando a recomendação é para todas; quando é para algumas, o aviso diz quais, e o botão não muda. O mesmo MUST valer na conferência das vagas.
- **FR-19609**: O documento devido que não chegou MUST aparecer como "A enviar" enquanto o prazo não venceu. As contagens, os filtros e o que se cobra MUST NOT mudar.
- **FR-19610**: A convocação sem data de vencimento MUST dizer isso na conferência, na lista, na página da pessoa e no Centro. Convocar sem data MUST continuar possível.
- **FR-19611**: A convocação, o Centro e as recusas da condução MUST usar as palavras das outras telas: "lista", "quem avança", "até o limite definido" e "definir as vagas", no lugar de recorte, faixa, corte e apuração. A ampla MUST aparecer sem "(linha geral do quadro)", salvo quando outra lista tiver o mesmo nome. Atualizar as vagas MUST ter um nome só no Centro, em Minhas atividades, na classificação, na convocação e na tela das vagas.

- **UX-8000**: O próximo passo MUST vir em uma frase, com o link no nome do ato.

## Success Criteria

- **SC-12600**: Num Edital de quatro listas, seguir o link de cada tela leva da classificação à última convocação sem voltar ao Centro para descobrir o que falta.
- **SC-12601**: Nenhum comando, rota, permissão ou migration muda.

## Fora do escopo

- O aviso de que o resultado ainda é preliminar antes de convocar: `291`.
- Convocar várias listas numa conferência: `292`, só especificada.
- A vaga reservada que passa à ampla no meio da definição: `268`.
