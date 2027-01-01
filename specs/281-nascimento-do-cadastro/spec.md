# Feature Specification: A data de nascimento do cadastro, sem digitar de novo

**Feature Branch**: `claude/281-nascimento-do-cadastro`, sobre a da `280`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, que mandou rever a D-003 da `180` com sete condições. Cinco estão cumpridas aqui; o que ficou dependendo dele está em [estado](estado.md).

> **Faixa de identificadores.** Abre em **FR-18600**, **SC-11600** e **UX-7100**.

## Por que esta feature existe

Três dos seis modelos do GPS usam a data de nascimento no desempate e a pediam de novo na inscrição, embora o cadastro já a tivesse. As duas podiam ser diferentes. Numa prova, o cadastro dizia 2000, a pessoa declarou 1950, e o sistema aceitou sem avisar. A mais antiga vence o desempate.

A `180` decidiu não preencher sozinha, porque isso mudaria o desempate sem o Edital dizer. Agora **o Edital diz**: quem elabora escolhe um tipo de dado próprio, o documento publicado declara a origem, e só então o sistema deixa de perguntar.

## User Scenarios

### US1 — Vejo a data que vai contar, e não a digito (P1)

1. **Given** um Edital que usa a data do cadastro, **When** a pessoa abre "Sua inscrição", **Then** lê a data, que ela é a do cadastro, e se serve ao desempate.
2. **When** percebe um erro, **Then** corrige em "Seus dados" e volta à inscrição com a data nova.
3. **When** envia, **Then** a inscrição registra aquela data, uma só, e ela não muda mais.

### US2 — Declaro no Edital de onde vem a data (P1)

1. **When** quem elabora acrescenta um dado exigido, **Then** pode escolher "Data de nascimento, do cadastro".
2. **Given** um rascunho que pede a data de nascimento à mão, **Then** a Revisão avisa que ela pode sair diferente do cadastro, e nada é impedido.

### Edge Cases

- **Edital já publicado que pede a data à mão**: continua a pedir. Nada muda em silêncio.
- **Retificação**: o tipo de um dado não se retifica. Retira-se um e acrescenta-se outro, à vista de todos.
- **Cadastro sem data**: o envio leva a "Seus dados", como já fazia.
- **Quem já enviou alguma inscrição**: a data do cadastro está congelada (`180`, D-001). A tela diz com quem falar antes de enviar.
- **Cadastro corrigido depois do envio**: a inscrição enviada não muda.
- **Valor montado no pedido**: ignorado.
- **Data de outra pessoa** (filho, dependente): continua a ser um dado do tipo data, e se pergunta.

## Requirements

- **FR-18600**: O Edital MUST poder exigir a data de nascimento como dado do cadastro, com tipo próprio, uma vez por Perfil.
- **FR-18601**: O documento MUST dizer que a data é a registrada no cadastro, na lista dos dados e no critério de desempate.
- **FR-18602**: A inscrição MUST mostrar a data, e MUST NOT pedi-la nem aceitar outra. O envio MUST gravar a mesma data na identificação e no dado que a classificação lê.
- **FR-18603**: A pessoa MUST poder corrigir a data antes do envio e voltar ao ponto em que estava. Congelada, a tela MUST dizer a quem pedir.
- **FR-18604**: Mudança posterior no cadastro MUST NOT alterar inscrição enviada.
- **FR-18605**: O dado do tipo data MUST continuar a ser perguntado, inclusive o que se chama "data de nascimento".
- **FR-18606**: A classificação, a prévia e a reprodução da ordem MUST tratar o tipo novo como data.
- **FR-18607**: A Revisão do Edital MUST avisar quando a data de nascimento é pedida à mão, sem impedir.
- **UX-7100**: A tela MUST falar em desempate só quando o Edital usa a data nele.

## Success Criteria

- **SC-11600**: Num Edital que usa a data do cadastro, não há como uma inscrição ter duas datas de nascimento.

## O que muda na 180

A FR-8318 e a D-003 continuam valendo para o dado do tipo data. O tipo novo é a exceção que o usuário autorizou, e ele exige que o Edital o declare.

## Fora do escopo

Mudar os modelos do GPS e corrigir data já congelada: ver [estado](estado.md).
