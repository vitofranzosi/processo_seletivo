# Feature Specification: A classificação que se explica

**Feature Branch**: `claude/228-classificacao-que-se-explica`, sobre a `main` em `8e437980`

**Created**: 2026-12-27

**Status**: Aprovada pelo usuário em 27/12/2026, depois do estudo e dos protótipos do mesmo dia. Implementada nesta branch.

**Input**: a comissão obtém uma classificação correta e não consegue dizer por que cada pessoa está onde está. O
[estudo](../../doc/estudo-classificacao-explicavel-2026-12-27.md) propôs três incrementos; o usuário aprovou o primeiro para
agora e mandou registrar os outros dois no [roadmap](../../doc/roadmap-classificacao-explicavel.md).

> **Faixa de identificadores.** Esta spec abre em **FR-13000**, **SC-6600** e **UX-4000**. O teto medido em 27/12/2026, em
> todas as branches e worktrees da máquina, era o requisito doze mil novecentos e vinte e cinco, o critério seis mil
> quinhentos e três e a diretriz três mil novecentos e quatorze.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela feature. Uma decisão de
> outra feature é citada pelo assunto.

## Por que esta feature existe

A página "Classificar a lista" já calcula a ordem com o motor da gravação, sem gravar, e o GPS já recusa o cálculo que mudou
entre a conferência e o clique. O que ela não faz é dizer **por quê**. Medido em 27/12/2026, na `main` em `8e437980`, num Edital
do modelo de títulos com cotas (25, 2 e 9 vagas) com 62 inscrições fictícias:

- quatro pessoas têm 49 pontos; a 25ª entra na faixa, a 26ª fica fora, e a página não diz o motivo;
- o motivo só aparece depois do ato irreversível, numa página de 12.747 px com 349 identificadores técnicos;
- **e às vezes aparece trocado.** Três pessoas com 41 pontos ficam em 37º, 38º e 39º. A 38ª ficou atrás da 37ª pela
  experiência, e a página marca a data de nascimento, que a separou da 39ª. A FR-050 da `015` pede o critério que separou **duas
  posições vizinhas**, e a página mostra o último que separou alguém no grupo;
- o gesto que classifica as três listas de uma vez não avisa que falta avaliação; classificar uma lista por vez avisa.

### O que esta spec cobre, e o que fica fora

**Cobre** o porquê de cada posição, a conta da nota, as regras da ordem, o que olhar antes de classificar, a faixa prevista e
quem não chegou à classificação, na página da lista, nas duas conferências e na página do ato.

**Fica fora**, no [roadmap](../../doc/roadmap-classificacao-explicavel.md): dizer **o que** mudou entre a leitura e a gravação; o
percurso de uma pessoa por todas as Etapas; o cruzamento, pessoa a pessoa, entre a reserva e a ampla; a explicação da ordem
sorteada. **Não muda**: nenhuma regra de classificação, corte ou ocupação, nenhuma publicação e nenhuma página do candidato.

## User Scenarios & Testing

### User Story 1: conferir antes de classificar (Priority: P1)

A presidência abre a lista da ampla. Lê em quatro linhas como a ordem se forma, vê que falta a avaliação de uma pessoa e que o
último lugar da faixa se decide no desempate, abre a linha da 25ª e entende o motivo.

**Why this priority**: é o ponto em que ainda dá para corrigir.

**Independent Test**: num Edital com quatro pessoas de mesma nota na fronteira das vagas, a página responde por que a 25ª ficou
à frente da 26ª, sem gravar nada.

**Acceptance Scenarios**:

1. **Given** duas pessoas com a mesma nota, **When** a presidência lê a segunda, **Then** a linha diz de quem é a mesma nota, o
   critério que decidiu e os dois valores.
2. **Given** três pessoas com a mesma nota, separadas por dois critérios, **When** se lê a do meio, **Then** o critério dito é o
   que a separou **de quem está à frente dela**.
3. **Given** uma pessoa sem avaliação, **When** a página abre, **Then** ela é nomeada em "Antes de classificar, olhe".
4. **Given** um Edital com cotas, **When** se lê a faixa prevista, **Then** a página diz que estar na faixa não é ter vaga.

### User Story 2: classificar as três listas sabendo o que olhar (Priority: P1)

A presidência usa o gesto que classifica todas as listas. A conferência diz, lista a lista, quem falta avaliar, onde a faixa se
decide no desempate e quantas pessoas aparecem em mais de uma faixa.

**Independent Test**: com uma avaliação pendente, a conferência do gesto a nomeia antes do botão.

**Acceptance Scenarios**:

1. **Given** uma pessoa sem resultado na ampla, **When** a conferência do gesto abre, **Then** ela é nomeada na lista dela.
2. **Given** cotistas na faixa da reserva e na da ampla, **When** a conferência abre, **Then** ela diz quantas pessoas diferentes
   estão em alguma faixa, e que cada uma ocupa no máximo uma vaga.

### User Story 3: justificar um resultado já emitido (Priority: P1)

Meses depois, a comissão responde a um recurso. Abre o ato, mesmo já sucedido, e lê por que a pessoa ficou naquela posição, pelas
regras e pelos dados daquele ato.

**Independent Test**: depois de uma Retificação que muda o nome e o peso da Etapa, a página do ato antigo explica com o nome e o
peso de então.

**Acceptance Scenarios**:

1. **Given** um ato sucedido por recurso, **When** se abre o antigo, **Then** a explicação é a da nota antiga.
2. **Given** o ato que o sucedeu, **When** se abre, **Then** a página diz quem mudou de nota ou de posição em relação ao anterior.
3. **Given** um ato cuja refeitura não bate com o gravado, **When** se abre, **Then** a página mostra o gravado, não explica, e
   avisa.

### Edge Cases

- **EC-1** Empate que nenhum critério separa: "divide a posição com".
- **EC-2** Esse empate na última posição da faixa, com o corte que espera resolver o empate: o alerta diz que a faixa não sairá.
- **EC-3** Valor de desempate não informado: a linha diz que não foi informado, e quem o tem fica à frente.
- **EC-4** Critério que não se aplica ao grupo por ausência: não aparece como quem decidiu.
- **EC-5** O mesmo par em duas listas pode ter motivos diferentes: a explicação é da lista.
- **EC-6** Prioridade por grupo: a primeira razão é o grupo, e não a nota.
- **EC-7** Marco só com Etapas de decisão: não há nota, e a explicação começa no desempate.
- **EC-8** Nota fixada em recurso: a conta diz que veio de recurso, e a ficha antiga não é mostrada como se somasse.
- **EC-9** Quadro com zero vaga imediata: a faixa prevista não alcança ninguém, e a página diz isso.
- **EC-10** Lista sem linha no quadro: não há faixa a prever.
- **EC-11** Nenhum resultado ainda: vale a recusa da `128`, e nenhum bloco novo aparece.
- **EC-12** Lista sem ninguém: a página de hoje.
- **EC-13** Ato de sorteio: sem nota nem desempate, a página diz de onde veio a ordem. Nenhuma ordem se antecipa.
- **EC-14** Cotista alcançada só pela faixa da reserva e depois retirada dela: a faixa da reserva deixa de contar (164, FR-7013).
- **EC-15** Quem voltou por recurso depois da faixa definida: a página diz que a faixa foi definida sem a inscrição.
- **EC-16** A faixa que o Edital manda definir e ainda não saiu: a página diz que a pessoa espera por ela (014, FR-214, emendada).

## Requirements

### O porquê da posição

- **FR-13000**: Na lista calculada e no ato emitido, cada pessoa com posição MUST ter a razão dela em uma frase: a nota, o
  desempate, o empate que ficou ou o grupo de prioridade.
- **FR-13001**: Havendo mesma nota, a frase MUST nomear quem está imediatamente à frente, o critério publicado que separou as duas
  posições e os valores comparados. É a FR-050 da `015`, que a página do ato descumpria no empate resolvido por mais de um critério.
- **FR-13002**: O empate que nenhum critério separou MUST aparecer como posição dividida, com quem a divide.
- **FR-13003**: No marco que observa a prioridade por grupo, a mudança de grupo MUST ser a razão dita, antes da nota.
- **FR-13004**: A explicação MUST sair do cálculo que produziu a ordem mostrada, e MUST NOT ser texto livre nem segunda ordenação.
- **FR-13005**: Se a ordem refeita com a explicação diferir da mostrada, a página MUST mostrar a ordem sem explicação e dizer que
  não conseguiu explicá-la. Uma explicação falsa é pior do que nenhuma.
- **FR-13006**: Sob demanda, a página MUST mostrar como a nota se formou: cada Etapa com nota e peso, a operação, o
  arredondamento e, onde a Etapa tem barema, a parcela de cada critério.
- **FR-13007**: A ficha do barema MUST ser a da versão que o Resultado cita, e só MUST aparecer quando soma a nota do Resultado.
  A nota que veio de recurso MUST ser dita como tal.
- **FR-13008**: A comparação entre quem tem a mesma nota MUST mostrar só os valores dos critérios que foram aplicados àquela
  pessoa. A data de nascimento que não desempatou ninguém não aparece.

### As regras e a faixa

- **FR-13010**: A página da lista MUST dizer, com as frases do documento publicado, quem entra na lista, como a nota se forma e
  em que ordem os critérios desempatam.
- **FR-13011**: Antes do corte, a página MUST marcar até onde iria a faixa, pela regra publicada, como previsão. Com o corte
  emitido sobre a ordem mostrada, MUST marcar a faixa definida, com a data, ainda que o corte esteja desatualizado: ele vale até
  a geração que o suceda.
- **FR-13012**: Junto da marca, a página MUST dizer que estar na faixa não é ter vaga; e, no Perfil com reserva, que quem concorre
  pela reserva está também na ampla e ocupa no máximo uma vaga. Ordem, faixa, ocupação e convocação MUST aparecer como quatro
  coisas distintas.
- **FR-13013**: A previsão MUST NOT gravar nada, nem alterar o que o corte ou a ocupação fazem.
- **FR-13014**: Uma chave na página da lista MUST mostrar ou esconder o motivo de cada posição e o detalhe dele. Ela começa
  desligada, e o navegador lembra a escolha. MUST NOT esconder os alertas, as regras nem a marca da faixa. A página do ato não a
  tem: quem abre um ato vai justificar um resultado. *(Sugerida pelo usuário em 27/12/2026.)*

### Antes de classificar, olhe

- **FR-13020**: Enquanto há classificação a emitir, a página MUST nomear quem está sem posição por falta de resultado, com a Etapa, e
  quem tem posição sem resultado numa Etapa de decisão. A Etapa que não alcança a pessoa não está pendente para ela.
- **FR-13021**: MUST dizer quando o último lugar da faixa prevista se decide no desempate, com as duas pessoas e o critério.
- **FR-13022**: MUST dizer quando o empate sem solução atravessa a última posição da faixa, e o que o corte fará.
- **FR-13023**: O bloco MUST existir só quando há o que olhar, e MUST NOT exigir ação nem confirmação.

### As duas conferências

- **FR-13030**: A conferência de uma lista MUST nomear quem falta avaliar e dizer quem é o último da faixa prevista.
- **FR-13031**: A conferência do gesto de todas as listas MUST trazer, por lista, os mesmos alertas da conferência de uma lista.
- **FR-13032**: A conferência do gesto MUST dizer quantas pessoas diferentes estariam em alguma faixa, quando alguém está em mais
  de uma.
- **FR-13033**: MUST NOT existir etapa, tela ou confirmação obrigatória nova.

### O ato emitido

- **FR-13040**: A página do ato MUST explicar cada posição pela regra, pelos resultados e pelos valores que o ato congelou, também
  quando já foi sucedido e quando é anterior a esta feature.
- **FR-13041**: Posição, nota e motivo mostrados MUST ser os gravados. A refeitura explica, não substitui, e não é operação: não
  grava, não tem rota e não produz ato. É a FR-047 da `015` preservada.
- **FR-13042**: O ato que sucede outro MUST dizer quem mudou de nota, entrou ou saiu, e quantos mudaram só de posição.
- **FR-13043**: A proveniência inteira e os identificadores (FR-048 da `015`) MUST continuar na página, recolhidos.
- **FR-13044**: O ato de sorteio MUST dizer que a ordem veio do sorteio, sem nota nem desempate, e levar à página dele.

### Quem não chegou

- **FR-13050**: A página MUST dizer quem se inscreveu na lista e não chegou à classificação, agrupado pelo motivo: a Etapa que
  eliminou, a retirada da reserva, a faixa que não alcançou, a decisão sobre o CPF coincidente ou o resultado que falta. O que
  foi decidido MUST vir antes do que falta, e a faixa conta como conta para a participação na Etapa.
- **FR-13051**: No ato emitido, esses motivos MUST ser os que valiam no instante do ato, e a página MUST dizer que eles vêm dos
  registros daquela data, e não do ato.

### Limites

- **FR-13060**: O número de consultas MUST NOT crescer com o número de participantes.
- **FR-13061**: Nada MUST mudar nas publicações, no portal ou nos documentos, e nenhuma migration MUST ser criada.
- **FR-13062**: A leitura MUST continuar restrita a quem já abria estas páginas: gestão, presidência e auditoria.

### Interface

- **UX-4000**: A frase usa as palavras do Edital e do operador: *lista*, *mesma nota*, *à frente*. Nomes internos ficam nos dados
  técnicos.
- **UX-4001**: O detalhe abre na própria linha, sem mudar de página e sem depender de script.
- **UX-4002**: A tabela principal mantém uma linha por pessoa.
- **UX-4003**: A 375 px, a página não rola na horizontal; a tabela rola dentro dela.

## Success Criteria

- **SC-6600**: Em 100% das posições de cada cenário da [rastreabilidade](rastreabilidade.md), a razão dita confere com a ordem do
  motor: refeita à mão a partir da frase, ela separa as duas pessoas.
- **SC-6601**: 100% dos atos por pontuação dos cenários, sucedidos inclusive, são explicados com as regras da versão que citam.
- **SC-6602**: Nenhum clique a mais entre abrir a lista e classificá-la.
- **SC-6603**: Com mil participantes com posição, a página abre dentro do teto que a `015` já tinha.
- **SC-6604** *(pessoas)*: alguém da comissão, sem ajuda, explica três posições de uma lista com empate na última vaga. Pendente
  de teste com a equipe.

## Assumptions

- A experiência e a data de nascimento são declaradas pelo candidato, como hoje; a página não as confere.
- Só há um degrau de corte por marco, e a previsão usa a regra dele, pela mesma função da simulação da composição.
