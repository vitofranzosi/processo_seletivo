# Feature Specification: Configurar o sorteio sem erro de preenchimento

**Feature Branch**: `claude/sorteio-configuracao-audit-5c5858`, sobre a `main` em `97c7b486`

**Created**: 2026-12-22

**Status**: Especificada, clarificada e planejada em 22/12/2026. A implementação está em [tasks.md](tasks.md), e o que
foi verificado, em [verificacao.md](verificacao.md).

**Input**: a primeira entrega da
[auditoria da configuração do sorteio](../../doc/auditoria-configuracao-do-sorteio-2026-12-22.md)
(seção 8), nascida do relato de que a tela não é de fácil entendimento, com os
[wireframes](../../doc/auditoria-configuracao-do-sorteio-2026-12-22/wireframes.html). O usuário aprovou a
direção e a divisão em duas entregas, e decidiu que os nomes dos campos mudam em todas as telas de uma
vez.

> **Faixa de identificadores.** Esta spec abre em **FR-11100**, **SC-4900** e **UX-2800**. O teto medido em
> 22/12/2026, nas worktrees desta máquina e nas branches remotas, era o de uma spec ainda não mergeada (a
> de número 206, noutra worktree): o requisito onze mil e vinte e quatro, o critério quatro mil oitocentos
> e seis e a diretriz dois mil setecentos e três. A faixa abre na centena seguinte.

## Por que esta feature existe

Quem compõe um Edital com sorteio precisa dizer de qual extração da Loteria Federal sairão os números. A
tela pede isso em vocabulário interno ("ocorrência que fixará a semente") e oferece, como atalho para a
data, todos os Eventos do Cronograma. O mais convidativo — "Realização do Sorteio" — é o dia em que a
comissão faz o sorteio no GPS, e não o da extração.

A auditoria seguiu esse engano até o fim, num banco descartável: o Edital foi submetido, homologado e
**publicado com a extração num domingo**, dia em que a Loteria Federal não extrai. Nada o impediu, e nada
na tela mostrava a data que seria publicada.

Outros erros nascem da mesma tela. Escolher um Evento quando já há data informada não tem efeito, e a tela
não diz. O bloco diz "declarado" sem extração ou com extração cedo demais. As recusas citam `algorithm`,
`derivation`, `rule` e `text`. O texto que será publicado só se lê quatro etapas depois.

**Esta entrega evita o erro mostrando.** Ela não recusa nada que hoje se aceita.

### O que esta spec cobre, e o que fica fora

**Cobre** o que a pessoa lê e onde lê: o bloco do sorteio do Edital e o cartão do marco, na etapa
Classificação; o resumo na Revisão; e os nomes dos campos em todas as telas em que aparecem.

**Fica fora**, por depender de decisão do usuário (segunda entrega da auditoria):

- conferir entre si o dia, o dia da semana e o concurso, ou sugerir o concurso a partir da data;
- avisar que o concurso já foi realizado antes da submissão, sem que a pessoa peça;
- tornar exclusivos os dois caminhos da data, Evento ou data informada;
- declarar quem participa do sorteio sem criar sorteio próprio, e permitir ali Etapa eliminatória;
- o GPS **aplicar** regra do sorteio por conta própria: a sugestão da FR-11150 só preenche a pedido;
- exigir prazo mínimo entre o fim das inscrições e a extração;
- tirar combinação de notas e desempate do marco por sorteio;
- mostrar todas as faltas de uma vez, cada uma no seu campo.

**Não muda**, e é o limite da entrega: o que se grava, o que a validação aceita ou recusa, o documento
publicado, a interface pública de dados, e a condução do sorteio, salvo os nomes que ela mostra.

## Clarifications

### Session 2026-12-22 (decidido pelo usuário)

- A primeira entrega só evita erros, sem mudar regra.
- Os nomes dos campos mudam em **todas as telas de uma vez**, para não criar mais um vocabulário.
- A data que vale é dita por uma linha; a escolha explícita entre Evento e outra data não é necessária
  nesta entrega.
- A janela curta para congelar é permitida pela `102` e continua sendo risco operacional: fica visível
  para quem compõe.

### Session 2026-12-22 (premissas e achados ao escrever)

- Q: O bloco do sorteio do Edital pode ter ajuda visível, se a FR-428 a proíbe nos cartões? → A: Sim, como
  premissa apresentada ao usuário, que não objetou. A razão da FR-428 é não repetir a mesma explicação uma
  vez por Perfil, e este bloco aparece uma vez por Edital. **Dentro do cartão do marco a proibição
  continua inteira** (UX-129).
- Q: O caminho do sorteio pode mostrar a data em que a comissão fará o sorteio, como no wireframe W1? → A:
  Não. O tipo do Evento é texto livre e nada liga um Evento ao sorteio: apontar um seria adivinhar pelo
  nome, que é o engano que esta entrega combate. O caminho diz "depois da extração", sem data.
- Q: Trocar os nomes muda o documento publicado? → A: Não. O PDF tem redação própria, já em linguagem de
  Edital ("Qual concurso", "Semente", "Se faltar"), e a redação anterior dele continua reproduzível para
  provar a história. Hoje a tabela que dá nome aos campos na Revisão também alimenta essa redação antiga:
  as duas coisas precisam ser separadas (FR-11143).
- Q: O histórico de Retificações já publicadas passa a mostrar os nomes novos? → A: Sim. A página "O que
  mudou" dá nome aos campos no momento da leitura; o ato e o documento dele não mudam.
- Q: A tabela pode dizer "1 pendência" em cada Perfil quando o impeditivo é do sorteio do Edital, como a
  auditoria sugeriu? → A: Não. A FR-948 proíbe atribuir a uma linha pendência que é do conjunto. O estado
  entra na coluna da ordem, que já repete o resumo do bloco (FR-11112).
- Q: E as regras do sorteio num Edital do zero, que hoje nascem vazias? → A: Continuam como campos vazios a
  preencher, com nome claro e ajuda. A frase no lugar dos campos só aparece quando há o que ler. *Revista na
  sessão do refinamento, abaixo.*

### Session 2026-12-22 (refinamento, pedido pelo usuário antes do PR)

A comparação medida mostrou a primeira revisão mais segura e bem mais longa: três campos em volta de 442
palavras, e o Edital do zero com os mesmos dez campos numa tela três vezes mais alta. O usuário pediu:
interface que se explique sem grande volume de texto, rótulo e organização antes de explicação, nada
redundante, apresentação progressiva, o essencial à vista, a prévia recolhida, e o Edital do zero tratado
agora. O critério é configurar certo, com autonomia e pouco esforço, e **não** a altura da tela.

- Q: O Edital do zero pode receber as regras usuais, se o método nasce vazio de propósito? → A: Pode, como
  **sugestão**. O que as specs vigentes proíbem é o valor aplicado por padrão, que poria no Edital uma norma
  que ninguém escolheu. A sugestão é lida por inteiro, só vai para os campos com um clique, e só salvar
  grava — o mesmo comportamento dos modelos de Etapa da `199`. Nenhuma regra de negócio muda: por isso
  entrou como emenda desta spec, e não como spec nova.
- Q: Usuais segundo quem? → A: Segundo os três modelos de Edital por sorteio da `201`, que passaram pela
  revisão de domínio e trazem as mesmas cinco regras. Um teste acusa quando um deles mudar.
- Q: E se a extração escolhida não for a que a regra usual descreve? → A: A sugestão diz quando serve, e
  pergunta de novo depois de usada. O GPS não confere uma coisa com a outra: isso é a conferência entre
  data e concurso, da segunda entrega.
- Q: Como quem começa do zero acha o número do concurso? → A: Pelo próprio "Conferir na Caixa", com o campo em
  branco. A ajuda já prometia isso e o botão recusava; e, sem a fonte escolhida mais abaixo, ele não servia para
  nada. Continua leitura sob demanda (`116`, FR-3645): nada se grava, e abrir a tela não consulta.
- Q: O botão que resolve as duas datas pode levar ao engano da auditoria? → A: Podia, e por isso oferece
  as duas saídas, com o dia da semana do Evento à vista, e a que não muda nada vem primeiro.

### Session 2026-12-22 (`/speckit-clarify`, por decisão informada)

Nenhuma pergunta ao usuário: as respostas abaixo saem do que o código e as specs vigentes já fixam.

- Q: Que estado a tela diz quando a extração está preenchida e falta alguma regra? Acontece antes de salvar e
  depois de uma recusa. → A: "Faltam as regras do sorteio". Ele vem antes de "extração cedo demais", porque o
  achado da `102` também se cala enquanto o método está incompleto (FR-11110, FR-11111).
- Q: A tabela dos Perfis pode mostrar "extração cedo demais", se a FR-963 diz que a linha não calcula
  impeditivo? → A: Pode, porque não calcula: repete o texto que o servidor escreveu no resumo do bloco. É a
  leitura que a própria FR-963 manda fazer das frases, e a contagem de pendências fica onde estava.
- Q: A frase gerada pelo GPS, "Não havendo a ocorrência na data prevista…", muda de palavra? → A: Não. Ela é
  redação que vai para o Edital, e o documento não muda (FR-11143). Continua editável por quem compõe.
- Q: E as opções das listas ("A ocorrência seguinte da mesma fonte", e os códigos crus na Retificação)? → A:
  Mudam junto com os nomes, e passam a ser as mesmas nas duas telas (FR-11140). O valor gravado é o de hoje.
- Q: Anunciar a leitor de tela a linha da data **e** a frase do documento a cada mudança? → A: Só a linha. O
  texto do Edital tem um parágrafo longo, e lê-lo inteiro a cada tecla impediria o preenchimento (UX-2801).

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Quem compõe vê qual data será publicada como extração (Priority: P1)

A comissão declara a extração do sorteio. Escolhe na lista o Evento "Realização do Sorteio das vagas". Antes
de salvar, lê logo abaixo: o Edital vai declarar a extração de **domingo**, 14/02/2027, às 10h, tirada
daquele Evento; e a ajuda diz que este é o dia em que a Loteria Federal extrai os números, e não o dia em
que a comissão faz o sorteio. Percebe a troca e informa a data certa.

**Why this priority**: é o único problema da auditoria sem barreira até o Edital publicado.

**Independent Test**: num Edital em elaboração, escolher um Evento de domingo e, depois, informar outra data
com o Evento ainda escolhido; ler a linha nos dois momentos, sem salvar.

**Acceptance Scenarios**:

1. **Given** o campo de data vazio, **When** a pessoa escolhe um Evento de 14/02/2027 às 10h, **Then** a
   linha diz "domingo, 14/02/2027, às 10h" e o nome do Evento de onde a data veio, antes de salvar.
2. **Given** a data 10/02/2027 às 19h já informada, **When** a pessoa escolhe aquele Evento, **Then** a linha
   diz "quarta-feira, 10/02/2027, às 19h", que é a data informada, que o Evento escolhido não está sendo
   usado e o que fazer para usá-lo.
3. **Given** qualquer dos dois estados, **When** a pessoa salva, **Then** o valor gravado é exatamente o que a
   linha dizia.
4. **Given** nem Evento nem data, **When** a tela é lida, **Then** a linha diz que a extração ainda não tem
   data, e não mostra data nenhuma.

---

### User Story 2 — A tela diz a verdade sobre o que falta (Priority: P1)

A comissão parte de um modelo com sete Perfis. O bloco do sorteio diz "falta a extração", e a tabela dos
Perfis repete isso na ordem de cada um que usa o sorteio do Edital. Depois de declarar uma extração
no próprio dia do fim das inscrições, o bloco passa a dizer que ela é cedo demais.

**Why this priority**: "declarado" e "sem pendência" sobre uma configuração que impede a publicação fazem a
pessoa seguir adiante e descobrir na submissão.

**Independent Test**: percorrer os cinco estados do bloco num Edital com mais de um Perfil e comparar o que
dizem o bloco, a tabela e as pendências da etapa.

**Acceptance Scenarios**:

1. **Given** o método sem a extração, **When** a etapa abre, **Then** o bloco diz "falta a extração", e nenhum
   lugar da etapa diz "declarado" sobre ele.
2. **Given** a extração em dia que a regra da `102` considera inviável, **When** a etapa abre, **Then** o bloco
   diz que a extração é cedo demais.
3. **Given** um impeditivo no sorteio do Edital, **When** a tabela dos Perfis aparece, **Then** a coluna da
   ordem de cada Perfil que usa esse sorteio diz o estado dele ("por sorteio, o deste Edital: falta a
   extração"), e a coluna da situação continua contando só as pendências do próprio Perfil.
4. **Given** um concurso declarado e ainda não conferido, **When** a pessoa lê o bloco, **Then** ela fica
   sabendo que o GPS só confere se o concurso já foi realizado quando se pede e na submissão.

---

### User Story 3 — O texto do Edital aparece junto do que se preenche (Priority: P1)

Ao lado dos campos, a comissão lê a frase que o Edital publicará sobre o sorteio e, no cartão do marco, a
frase do corte. Muda a data e vê a frase mudar.

**Why this priority**: o texto já existe e é claro; hoje só se lê na Revisão. É ele que permite conferir as
regras pelas quais quem compõe responde.

**Independent Test**: preencher o sorteio, ler a frase, salvar, abrir a prévia do documento e comparar.

**Acceptance Scenarios**:

1. **Given** o sorteio do Edital preenchido, **When** a pessoa lê "Como sairá no Edital", **Then** o texto é
   igual ao da prévia do documento gerada com os mesmos valores.
2. **Given** um campo alterado e não salvo, **When** a pessoa lê a frase, **Then** ela reflete o que está na
   tela.
3. **Given** a extração ainda vazia, **When** a pessoa lê a frase, **Then** ela mostra o que já dá para dizer
   e nomeia o que falta, sem inventar data nem concurso.
4. **Given** um marco por sorteio com corte declarado, **When** o cartão está aberto, **Then** a frase do corte
   aparece junto dos campos dele.

---

### User Story 4 — As mensagens dizem o que fazer, na língua da tela (Priority: P2)

A comissão tenta salvar um sorteio pela metade. A recusa diz se fala do sorteio do Edital ou do próprio de um
marco, usa o nome do campo como está na tela e diz o que fazer.

**Why this priority**: a auditoria levou cinco recusas seguidas, com identificadores internos; numa delas a
mensagem dizia faltar o algoritmo que estava visível, declarado, no bloco do Edital.

**Independent Test**: provocar cada recusa do sorteio, no Edital e num marco, e ler as mensagens.

**Acceptance Scenarios**:

1. **Given** o sorteio do Edital sem algoritmo, **When** a pessoa salva, **Then** a recusa diz "Sorteio deste
   Edital" e "Algoritmo do sorteio", sem `algorithm`.
2. **Given** o sorteio do Edital completo e, num marco, só a Etapa que habilita escolhida, **When** a pessoa
   salva, **Then** a recusa diz que aquela escolha criou um sorteio próprio do marco, que ele precisa ser
   preenchido por inteiro, e que deixar tudo em branco volta a usar o do Edital.
3. **Given** um Edital que partiu de um modelo, **When** falta a extração, **Then** a mensagem não o chama de
   "reaproveitado".
4. **Given** o campo do concurso vazio, **When** a pessoa olha para ele, **Then** não há número de exemplo que
   possa ser copiado como concurso.

---

### User Story 5 — O mesmo dado tem o mesmo nome em todas as telas (Priority: P2)

A comissão compõe, confere na Revisão, publica e, meses depois, retifica a extração. Em todas as telas o
campo se chama "Quando a extração acontece". O candidato que abre "O que mudou" lê o mesmo nome.

**Why this priority**: são três vocabulários hoje; mudar só a composição criaria o quarto. O nome é também a
primeira defesa contra a confusão das datas.

**Independent Test**: percorrer composição, Revisão, Retificação, condução do sorteio, "O que mudou" e o
assistente de dúvidas, e comparar os nomes com a tabela desta spec.

**Acceptance Scenarios**:

1. **Given** um Edital com sorteio, **When** se percorrem as telas do teste, **Then** cada dado tem um nome só,
   o da tabela "Os nomes".
2. **Given** um Edital publicado antes desta entrega, **When** o documento dele é aberto ou conferido,
   **Then** nada nele mudou.
3. **Given** uma Retificação publicada antes desta entrega, **When** alguém abre "O que mudou", **Then** os
   campos têm os nomes novos, e os valores são os mesmos.

---

### User Story 6 — Quem compõe vê quanto tempo a comissão terá para congelar (Priority: P2)

Com inscrições até 27/01 às 23h59 e extração em 28/01, a comissão lê, na composição, que a relação precisará
ser congelada entre 23h59 e a meia-noite daquele dia. Vê que é pouco e escolhe a extração seguinte.

**Why this priority**: a regra permite a janela de um minuto, e nada a mostra antes da publicação. Estar
conforme a regra não significa oferecer tempo suficiente para trabalhar.

**Independent Test**: declarar extrações a um dia e a três dias do fim das inscrições e ler o caminho do
sorteio na composição e na Revisão.

**Acceptance Scenarios**:

1. **Given** inscrições até 27/01/2027 às 23h59 e extração em 30/01/2027, **When** a pessoa lê o caminho,
   **Then** ele mostra, nesta ordem, o fim das inscrições, o congelamento entre 27/01 às 23h59 e o fim de
   29/01, a extração em 30/01 e o sorteio pela comissão depois dela.
2. **Given** a mesma inscrição e extração em 28/01/2027, **When** a pessoa lê o caminho, **Then** a janela
   aparece com o começo e o fim por extenso, de modo que um minuto se leia como um minuto; nada é recusado.
3. **Given** um Cronograma sem período de inscrições com término, **When** a pessoa lê o caminho, **Then** ele
   diz o que falta declarar para calcular a janela.

### Edge Cases

- **Regras vazias, no Edital do zero**: os campos aparecem para preencher; não há frase de regras a mostrar
  (FR-11131).
- **Regra ou fonte de origem que este sistema não executa**: o campo continua à vista, com o aviso de hoje; a
  frase não a apresenta como sugestão (FR-11131).
- **Redação própria, diferente da gerada**: a frase usa a que está gravada (FR-11130).
- **Marco com sorteio próprio**: a linha da data, os estados e o "Como sairá" valem para ele; o caminho do
  sorteio fica só no bloco do Edital, e a janela dele aparece na Revisão (FR-11106, FR-11123, FR-11126).
- **Dois métodos no mesmo Edital**, o comum e o de um marco: cada frase, estado e janela diz de qual sorteio
  fala (FR-11116).
- **Fonte que publica horário** (só a de demonstração, fora de produção): a janela vai até o horário da
  extração, e não até o fim da véspera (FR-11122).
- **Evento de onde veio a data removido ou alterado depois**: a data gravada não muda, como hoje; a linha a
  apresenta como informada, sem citar Evento (FR-11103).
- **Edital em somente leitura**: linha, estados, frase e caminho aparecem; os campos continuam desabilitados
  (FR-11107).
- **Sem script no navegador**: linha, frase e caminho mostram o que está gravado (FR-11107).
- **Caixa fora do ar**: nada muda; só o botão a consulta, e a resposta é a de hoje (FR-11114).
- **Perfil com vagas de quantidade zero no quadro** (cadastro de reserva): a simulação sugere dez inscritos,
  como já faz para a lista sem quantidade (FR-11135).

## Os nomes

Cada dado tem **um** nome, o da segunda coluna, em toda tela da gestão e do portal que o nomeie. O documento
publicado mantém a redação dele, na terceira.

| Hoje, conforme a tela | Nome único | No documento (não muda) |
|---|---|---|
| Método do sorteio comum a este Edital | **Sorteio deste Edital** | comum a este Edital |
| Método do sorteio (no marco) | **Sorteio próprio deste marco** | próprio deste sorteio |
| Algoritmo e versão · Algoritmo do sorteio · Algoritmo do sorteio comum · Algoritmo | **Algoritmo do sorteio** | algoritmo |
| Fonte pública externa da semente · Fonte pública da semente · Fonte da semente · Fonte | **Fonte dos números** | da fonte |
| Ocorrência que fixará a semente · Ocorrência | **Número do concurso** | a partir do resultado de |
| Quando a ocorrência acontece · Quando | **Quando a extração acontece** | a data, sem rótulo |
| Como a ocorrência decorre da data programada · Derivação | **Como o concurso é escolhido** | Qual concurso |
| Regra de normalização | **Formação da semente** | — |
| Como a regra de normalização será publicada · Normalização, como se publica · Normalização · Semente | **Formação da semente, como se publica** | Semente |
| Regra de substituição | **Se a extração faltar** | — |
| Como a regra de substituição será publicada · Substituição, como se publica · Se a ocorrência faltar · Se faltar | **Se a extração faltar, como se publica** | Se faltar |
| Etapa que habilita a participar do sorteio · Etapa que habilita ao sorteio · Habilitação | **Etapa que habilita a participar do sorteio** | a frase de quem participa |

**Palavras.** *Extração* é o ato em que a fonte divulga os números; *concurso* é o número que a identifica;
*semente* é o que se obtém dela. "Ocorrência" deixa de nomear a extração nas telas do sorteio. Ela continua
nomeando, sem relação com isto, a ocorrência que a comissão registra numa Etapa.

## Requirements *(mandatory)*

### Functional Requirements

#### A. A data que vale

- **FR-11100**: Junto de "Quando a extração acontece", a composição MUST dizer, numa linha, qual extração o
  Edital declarará: dia da semana, data e hora, no fuso institucional.
- **FR-11101**: A linha MUST dizer de onde a data veio: informada no campo, ou tirada do Evento, nomeado.
- **FR-11102**: Com data informada e Evento escolhido ao mesmo tempo, a linha MUST dizer que vale a
  informada, que o Evento não está sendo usado e como usá-lo. A precedência da FR-929 e da FR-10508 MUST
  continuar a mesma.
- **FR-11103**: A linha MUST acompanhar o que está na tela antes de salvar, e o valor gravado MUST ser o que
  ela dizia. Data gravada que não coincide com Evento oferecido MUST ser apresentada como informada.
- **FR-11146**: Com data informada e Evento escolhido, a linha MUST mostrar o dia da semana, a data e a hora do
  Evento, e oferecer as duas saídas: ficar com a informada, primeiro, ou usar a do Evento. Com Evento
  escolhido e nada informado, o campo da data MAY ficar escondido; escolher digitar MUST trazê-lo de volta.
- **FR-11147**: Extração cedo demais, pela regra da FR-11111, MUST ser dita também junto da data, assim que a
  data e a fonte bastarem para saber.
- **FR-11104**: A ajuda do bloco MUST dizer que este é o dia em que a fonte extrai os números, e não o dia em
  que a comissão faz o sorteio no GPS.
- **FR-11105**: A linha MUST NOT recusar, impedir nem qualificar o dia da semana como errado: ela informa.
- **FR-11106**: A linha MUST existir também no sorteio próprio do marco.
- **FR-11107**: A linha, os estados, a frase do documento e o caminho MUST aparecer em somente leitura e,
  sem script, MUST mostrar o que está gravado.

#### B. Os estados

- **FR-11110**: O resumo do bloco do sorteio, do Edital e do marco, MUST dizer um destes estados: não
  declarado; falta a extração; faltam as regras do sorteio; extração cedo demais; ou a extração declarada, com
  data e concurso. Falta a extração quando falta a data, o concurso ou os dois. "Declarado"
  sozinho MUST NOT ser usado.
- **FR-11111**: "Extração cedo demais" MUST ser decidida pela mesma regra do achado da FR-2652, e por nenhuma
  outra.
- **FR-11112**: Na tabela dos Perfis, a frase da ordem do marco por sorteio (FR-962) MUST trazer o estado da
  FR-11110 do sorteio que ele usa, lido do resumo do bloco (FR-963). A coluna da situação MUST continuar
  contando só as pendências do próprio Perfil: pendência do sorteio do Edital MUST NOT ser somada a linha
  nenhuma (FR-948).
- **FR-11113**: Com concurso declarado, o bloco MUST dizer que o GPS confere se ele já foi realizado quando se
  aciona "Conferir na Caixa" e na submissão, e MUST NOT afirmar nem sugerir que já conferiu.
- **FR-11114**: Nenhuma tela desta entrega MUST consultar a Caixa ao abrir ou ao salvar (FR-3644). A resposta de
  "Conferir na Caixa" MUST ocupar a largura do bloco.

#### C. As mensagens

- **FR-11115**: Toda recusa e todo achado sobre o sorteio mostrado na composição, na Revisão, na submissão, na
  publicação e na Retificação MUST nomear os campos pela tabela "Os nomes" e MUST NOT conter identificador
  interno.
- **FR-11116**: Cada uma dessas mensagens MUST dizer se fala do sorteio deste Edital ou do próprio de um marco,
  nomeando o marco.
- **FR-11117**: Quando o único dado preenchido no sorteio próprio for a Etapa que habilita, a recusa MUST
  explicar que ela criou um sorteio próprio, que ele vale por inteiro, e como voltar ao do Edital.
- **FR-11118**: A falta da extração MUST ser dita sem supor de onde o Edital partiu, e MUST continuar dizendo o
  que declarar e onde (FR-3717).
- **FR-11119**: O conjunto do que se aceita e do que se recusa, a severidade, a ordem das recusas e os códigos
  MUST continuar os de hoje.
- **FR-11120**: O campo do concurso MUST NOT mostrar número de exemplo. A forma esperada MUST continuar dita na
  ajuda (FR-508), sem citar concurso que alguém possa copiar.

#### D. O caminho do sorteio e a janela

- **FR-11121**: O bloco do sorteio do Edital MUST mostrar, em ordem no tempo, quatro pontos: fim das inscrições,
  "Congelar a relação", a extração e o sorteio pela comissão. A extração e o sorteio MUST ser pontos
  separados.
- **FR-11122**: O congelamento MUST aparecer com o começo e o fim da janela: do fim das inscrições até o último
  momento anterior ao limite que a `102` usa. Janela que comece e termine no mesmo dia MUST mostrar as horas.
- **FR-11123**: A Revisão MUST mostrar a janela de cada sorteio, do Edital e dos próprios.
- **FR-11124**: O sorteio pela comissão MUST aparecer como posterior à extração, sem data e sem apontar Evento do
  Cronograma.
- **FR-11125**: Faltando dado, o ponto MUST dizer o que falta e em que etapa se declara; com extração inviável,
  MUST dizer que não há janela.

#### E. O texto do Edital e a organização do bloco

- **FR-11126**: O bloco do sorteio do Edital e o sorteio próprio MUST oferecer "Como sairá no Edital",
  recolhido por padrão, com o mesmo texto que o documento traria para os valores da tela. O texto MUST vir da mesma fonte do documento, e
  não de uma segunda redação.
- **FR-11127**: No marco que ordena por sorteio e declara corte, a frase do documento sobre o corte MUST
  aparecer junto dos campos do corte.
- **FR-11128**: Com valores incompletos, o texto MUST mostrar o que já é possível e nomear o que falta.
- **FR-11129**: No bloco, a extração — data e concurso — MUST vir antes das regras do sorteio.
- **FR-11130**: Com as regras preenchidas, o bloco MUST apresentá-las em lista sempre à vista, uma por linha, com a redação
  gravada, e MUST dizer que são conteúdo do Edital a conferir e que mudá-las depois de publicado exige
  Retificação.
- **FR-11131**: Todo campo que hoje se pode editar MUST continuar editável, num bloco que abre. Com regra
  faltando ou que este sistema não executa, os campos MUST vir abertos; sem regra nenhuma, no sorteio do
  Edital, vale a FR-11150.
- **FR-11132**: O cartão do marco sem sorteio próprio MUST dizer que usa o deste Edital, com a data e o concurso
  dele, e que um sorteio próprio o substitui por inteiro. Campos vazios de sorteio próprio MUST só aparecer a
  quem os abrir. Fechado e vazio MUST continuar significando "usa o do Edital" (FR-430).
- **FR-11133**: Cada campo do sorteio MUST ter explicação no "Como preencher estes campos", inclusive os que hoje
  não têm nenhuma. As frases MUST ser as mesmas da ajuda do campo (FR-509, FR-3967).
- **FR-11145**: No bloco do sorteio do Edital, a ajuda à vista de cada campo MUST ser só a frase necessária para
  preenchê-lo. O resto — forma, razão e consequência — MUST estar no "Como preencher estes campos", e o do
  número do concurso também num detalhe ao lado do campo.
- **FR-11134**: A ordem da etapa — pendências, tabela, sorteio do Edital, cartões — MUST continuar a mesma
  (UX-127).
- **FR-11135**: Na simulação, a lista com quantidade zero no quadro MUST ser sugerida com dez inscritos, como a
  que não tem quantidade.

#### F. Os nomes

- **FR-11140**: Os dados do sorteio, e as opções das listas fechadas, MUST ter um nome só — o da tabela "Os nomes", quando ela os traz — na composição, na Revisão, na
  Retificação, na tela do sorteio, em "O que mudou" e nas referências do assistente de dúvidas, e a mudança
  MUST chegar a todas na mesma entrega.
- **FR-11141**: Os nomes MUST ter uma fonte única, e uma verificação automática MUST acusar tela que use nome
  antigo ou diferente.
- **FR-11142**: Nas telas do sorteio, a extração e o concurso MUST ser chamados assim, e não "ocorrência",
  inclusive em botões, títulos e recusas da condução. Os nomes dos atos decididos em 22/12/2026 MUST NOT
  mudar.
- **FR-11143**: O documento publicado, em toda redação que o sistema sabe reproduzir, os resumos calculados sobre
  o conteúdo, a interface pública de dados e a trilha gravada MUST NOT mudar.

#### H. Achar o número do concurso

- **FR-11154**: Com o número em branco, "Conferir na Caixa" MUST responder o último concurso realizado, o dia dele e
  o próximo anunciado, e o bloco do Edital MUST dizer que isso é possível. MUST NOT propor o número da extração
  escolhida: a fonte não diz em que dia será um concurso futuro.
- **FR-11155**: Sem fonte escolhida, a conferência na composição MUST perguntar à Loteria Federal, e dizer na
  resposta que a fonte ainda não foi escolhida.
- **FR-11156**: A resposta da conferência MUST sair da tela quando a fonte, o número ou a data mudarem, e o pedido
  ainda sem resposta MUST ser abandonado.
- **FR-11157**: Cada Evento oferecido como data da extração MUST trazer o dia da semana na própria opção.

#### G. As regras usuais

- **FR-11150**: Sem regra nenhuma declarada, o sorteio do Edital MUST mostrar as regras usuais por inteiro,
  marcadas como sugestão, com a origem delas e quando servem. MUST NOT preencher campo algum sem o clique de
  quem compõe, e MUST NOT existir no sorteio próprio do marco.
- **FR-11151**: Usá-las MUST preencher só os sete campos das regras, e só se todos estiverem vazios. Havendo
  qualquer regra declarada, a sugestão MUST NOT aparecer, e a tela MUST nomear as que faltam.
- **FR-11152**: Depois de usá-las, a tela MUST dizer que ainda não foram salvas, perguntar se a extração é a que a
  regra descreve, e permitir desfazer enquanto ninguém as ajustou. A sugestão MUST NOT aparecer em somente
  leitura. O dia e o concurso MUST NOT ser sugeridos.
- **FR-11153**: O que se grava MUST ser igual ao que se gravaria digitando os mesmos valores. A sugestão MUST ser
  igual à dos modelos de Edital por sorteio do GPS, com verificação automática.

### Diretrizes de experiência

- **UX-2800**: Ajuda visível MUST existir no bloco do sorteio do Edital, abaixo do campo a que se refere e ligada
  a ele para tecnologia assistiva. Nenhum cartão MUST ganhar ajuda visível (FR-428, UX-129): ali só entram
  declaração do que vale e aviso de estado.
- **UX-2801**: A mudança da linha da data MUST ser anunciada a leitor de tela sem tirar o foco do campo. A frase
  do documento MUST ser alcançável por título próprio e MUST NOT ser lida inteira a cada mudança.
- **UX-2802**: O bloco, o cartão e o resumo da Revisão MUST caber a 375 px e a 1280 px sem rolagem horizontal da
  página; no estreito, o caminho vem depois dos campos.
- **UX-2803**: Estado e origem MUST ser ditos em texto; cor só reforça.
- **UX-2804**: Os componentes MUST ser os que a gestão já tem — os do mapa do certame para o caminho e para "Como
  sairá", e a marca "a completar" dos modelos de Etapa. A marca "sugestão" vale para o conjunto das regras
  usuais, uma vez só; uma marca por campo repetiria o aviso.
- **UX-2806**: O caminho do sorteio MUST caber numa linha de título e uma de data por ponto, sem repetir o que o
  campo ao lado já explica.
- **UX-2805**: "Recorte" e "faixa" MUST NOT aparecer no bloco antes da definição que a etapa já dá.

### Key Entities

- **Sorteio do Edital e sorteio próprio**: as mesmas declarações de hoje, com os mesmos dados. Nada é
  acrescentado.
- **Data que vale**: leitura derivada da data informada, ou da do Evento quando ela está vazia. Não é gravada.
- **Janela para congelar**: leitura derivada do fim das inscrições e do limite da extração. Não é gravada.

## Relação com specs anteriores

| Spec | O que esta entrega muda | O que preserva |
|---|---|---|
| `021`, `199` | A sugestão das regras usuais, com a marca e o comportamento dos modelos de Etapa | O método nasce vazio, e nada se grava sem quem compõe |
| `030`, `053` | O nome e a organização do bloco; a frase da ordem na tabela ganha o estado, lido do resumo do bloco (FR-963) | Declarado uma vez, posição na etapa, ausência significa "o do Edital", contagem de pendências por linha |
| `035`, `124` | O nome do campo, o exemplo com número, e onde fica a consequência: no bloco do Edital, no detalhe ao lado do campo | Forma, razão e consequência ditas; frases iguais nos lugares |
| `051`, `202` | O nome citado na FR-10500 e na FR-10509 passa a ser "Quando a extração acontece" | Campo de data e hora, lista antes dele, precedência, preservação do gravado |
| `098` | A sugestão para a lista com quantidade zero | Todo o resto da simulação |
| `102` | Nada na regra; as mensagens passam a dizer "sorteio deste Edital" onde a FR-2653 dizia "método comum a este Edital" | Quando impede, quando adverte, e o que a mensagem informa |
| `116` | A frase da falta da extração | Quando a Caixa é consultada |
| `142` | "Extração" no lugar de "ocorrência" | Passos, atos e regras da condução |

A `204`, ainda sem implementação, acrescentará um bloco antes dos marcos e uma caixa ao lado do corte: nada
aqui ocupa esses lugares.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-4900**: Nos dois enganos reproduzidos na auditoria — Evento do sorteio como extração, e Evento escolhido
  com data já informada —, a tela mostra antes de salvar a data que será publicada, em 100% dos casos.
- **SC-4901**: A data dita na linha, a gravada e a da prévia do documento coincidem em todas as combinações de
  Evento e data informada.
- **SC-4902**: Nenhuma mensagem sobre o sorteio, em nenhuma das telas, contém identificador interno.
- **SC-4903**: Cada um dos doze dados da tabela tem um nome só em todas as telas; os nomes antigos não aparecem
  em nenhuma.
- **SC-4904**: O documento de todo Edital já publicado permanece idêntico, e o de um Edital novo com os mesmos
  dados é igual ao de antes da entrega.
- **SC-4905**: Toda configuração aceita antes continua aceita, e toda recusada continua recusada.
- **SC-4906**: Quem parte de um modelo por sorteio declara a extração informando dois dados, sem abrir outro
  bloco.
- **SC-4909**: Num Edital do zero, declarar o sorteio com as regras usuais exige dois dados e um clique, contra
  nove campos antes, e grava o mesmo.
- **SC-4907**: Num teste com ao menos três pessoas que conhecem processo seletivo e não o GPS, todas dizem
  corretamente qual é o dia da extração, qual é o do sorteio pela comissão e até quando congelar, só lendo a
  etapa.
- **SC-4908**: O bloco, o cartão e a Revisão se percorrem por teclado e leitor de tela, com a data que vale
  anunciada quando muda.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. A comissão faz o mesmo, nos mesmos momentos; passa a ver antes o
   que já era exigido.
2. **Gera pendência para Minhas atividades?** Não. Os achados são os de hoje, com a mesma severidade.
3. **Altera um fluxo existente?** Sim, na aparência. Na etapa Classificação, o bloco do sorteio muda de nome, de
   ordem e de vocabulário; a Revisão, a Retificação, a tela do sorteio e "O que mudou" mudam os nomes.
4. **Muda tutorial ou ajuda contextual?** Sim. O "Como preencher estes campos" da Classificação ganha os itens que
   faltavam e os nomes novos. A Visão do Sistema cita os nomes antigos e precisa acompanhar o merge. As notas
   das Novidades já publicadas ficam como estão; uma nota nova anuncia a mudança.
5. **Pede procedimento novo?** Não no GPS. O teste com pessoas da SC-4907 é feito pela equipe, e o registro fica na
   verificação desta feature.

## Assumptions

- **Ajuda visível no bloco do Edital** é a leitura da FR-428 registrada em *Clarifications*. Se for recusada, a
  FR-11104 e a UX-2800 passam a depender do "Como preencher" e do caminho do sorteio, e o resto se mantém.
- **A ajuda diz que a Loteria Federal extrai, em geral, às quartas e aos sábados.** É informação, e não regra;
  mudança no calendário da fonte se corrige na frase.
- **A frase do corte fica só no marco por sorteio.** Levá-la à ordem por pontuação é a aposta do estudo da
  classificação de 01/11/2026, ainda sem merge, e se decide lá.
- **O erro das duas datas continua possível.** Esta entrega o torna visível; impedi-lo é a conferência entre
  data e concurso, na segunda entrega.
- **O que o GPS faz no dia do sorteio com data incompatível publicada** não foi testado na auditoria e não é
  tratado aqui.
