# Feature Specification: Telefone obrigatório no envio da inscrição

**Feature Branch**: `claude/candidate-phone-required-c43b3e`, sobre a `main` em `5506cbf9`

**Created**: 2026-12-22

**Status**: Draft

**Input**: a avaliação pedida pelo usuário em 22/12/2026 — "tornar o telefone do candidato item
obrigatório no cadastro; parece que hoje é opcional" —, aceita por ele na forma recomendada: a
exigência vale para **enviar** a inscrição, e não para guardar o rascunho.

> **Faixa de identificadores.** Esta spec abre em **FR-11000**, **SC-4800** e **UX-2700**. O teto foi
> medido em 22/12/2026 na `main`, nas worktrees desta máquina e nos PRs abertos: a `main` para, com a
> `204`, no requisito dez mil oitocentos e trinta e um; a `205`, no PR 687 ainda aberto, vai até o
> requisito dez mil novecentos e trinta e seis, o critério quatro mil setecentos e sete e a diretriz
> dois mil seiscentos e quatro. A pasta `206` não existe em nenhum desses lugares.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela
> feature. Uma decisão de outra feature é citada pelo assunto, nunca pelo número.

---

## Por que esta feature existe

A inscrição guarda o telefone só de quem quis informá-lo. O campo diz "Telefone (opcional)", e a
FR-036 da `009` escreve a palavra "opcional" no requisito.

O telefone só se torna obrigatório no Requerimento de Matrícula (`029`). Muitos Editais pedem o
Requerimento apenas aos convocados. O suplente desses Editais é a pessoa que a comissão precisa
encontrar em poucos dias quando uma vaga abre, e dele o sistema pode não ter telefone nenhum. O texto
dos próprios Editais conta com esse contato: o da chamada pública por sorteio reserva à Unidade o
contato individual com o convocado em chamada de suplentes, pelo "telefone ou e-mail informado".

Esta feature passa a exigir o telefone de quem envia uma inscrição, diz ao candidato para que ele
serve e não toca em nenhuma inscrição já enviada.

### O que o GPS já tem

| O que existe hoje | Onde está escrito |
|---|---|
| Telefone opcional na inscrição, com DDD e dez ou onze dígitos quando informado | FR-036 da `009` |
| O telefone mora em cada inscrição e congela no envio; o cadastro da pessoa não o guarda | `009` |
| Celular obrigatório para enviar o Requerimento, pré-preenchido com o da inscrição | FR-379 da `029` |
| Recusa de envio por dado pessoal ausente, com a revisão avisando antes | FR-8303 da `180` |
| Telefone fora da confirmação por e-mail | FR-084a da `010`, FR-8356 da `181` |
| Telefone fora do que se publica | FR-019 da `017` |

---

## Clarifications

### Session 2026-12-22

- Q: Onde o telefone mora, agora que é obrigatório para enviar? → A: Na inscrição, como hoje, com a
  inscrição nova nascendo com o número da mais recente (*D-004*).
- Q: A inscrição aceita número de fora do Brasil? → A: Não; só o formato brasileiro com DDD (*D-005*).
- Q: O telefone precisa ser celular? → A: Não; fixo ou celular (*D-006*).

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Informar o telefone e enviar a inscrição (Priority: P1)

A candidata abre "Sua inscrição". O campo do telefone não diz mais "opcional": diz que é necessário e
para que serve. Ela digita o número, a máscara se forma enquanto digita, e ela segue para a revisão e
envia. Se tentar seguir sem o telefone, a tela diz o que falta ali mesmo, com o foco no campo.

**Why this priority**: é a mudança inteira. Sem ela nada do resto tem efeito.

**Independent Test**: num Edital com inscrições abertas, tentar enviar uma inscrição sem telefone e
conferir a recusa; informar o telefone e conferir que o envio conclui e que o comprovante o mostra.

**Acceptance Scenarios**:

1. **Given** um rascunho sem telefone, **When** a candidata aciona "Revisar inscrição" na tela da inscrição,
   **Then** ela permanece na tela, lê que o telefone é necessário, com um exemplo de formato, e o foco
   vai para o campo.
2. **Given** um rascunho com telefone válido e os documentos obrigatórios, **When** ela revisa e
   envia, **Then** a inscrição é enviada e o comprovante traz o telefone.
3. **Given** um rascunho sem telefone, **When** o envio é pedido por qualquer caminho, **Then** o
   envio é recusado com o motivo nomeado e nada é gravado como enviado.
4. **Given** a tela da inscrição, **When** a candidata lê o campo do telefone, **Then** encontra, sem
   acionar nada, uma frase que diz para que a comissão usa o número.

---

### User Story 2 - Guardar o rascunho antes de ter o telefone à mão (Priority: P1)

O candidato está escolhendo a modalidade e anexando documentos. Ele guarda a escolha, sai e volta
depois. Nada disso exige o telefone: a exigência é do envio.

**Why this priority**: sem isso a mudança quebra o que a inscrição já promete — "você pode sair e
voltar quantas vezes precisar" — e a escolha da modalidade deixaria de recarregar a lista de
documentos para quem ainda não digitou o telefone.

**Independent Test**: com o telefone em branco, guardar a escolha de modalidade, anexar um documento,
sair e voltar; conferir que tudo ficou guardado e que nenhuma recusa apareceu.

**Acceptance Scenarios**:

1. **Given** um rascunho sem telefone, **When** o candidato guarda a escolha de modalidade, **Then** a
   escolha é guardada e a lista de documentos é atualizada, sem recusa.
2. **Given** um rascunho sem telefone, **When** o candidato anexa, substitui ou remove um documento,
   **Then** a operação conclui normalmente.
3. **Given** um telefone digitado pela metade, **When** o candidato guarda a escolha de modalidade,
   **Then** a tela recusa o número incompleto, como já faz hoje, e mantém o que ele digitou.

---

### User Story 3 - Não digitar o telefone de novo (Priority: P2)

A candidata já se inscreveu em outro Edital no mês passado. Ao abrir uma inscrição nova, o campo do
telefone já vem com o número que ela informou da última vez. Ela confere, corrige se mudou, e segue.

**Why this priority**: obrigar um campo que a pessoa já preencheu antes é o atrito que a `009` recusa.
A exigência funciona sem esta história; ela tira o custo da exigência de quem volta.

**Independent Test**: com uma inscrição enviada num Edital, abrir uma inscrição em outro e conferir
que o campo vem preenchido, que o valor pode ser trocado e que a troca não alcança a inscrição
anterior.

**Acceptance Scenarios**:

1. **Given** uma pessoa com inscrição anterior que tem telefone, **When** ela abre uma inscrição nova,
   **Then** o campo do telefone vem preenchido com o número da inscrição mais recente dela.
2. **Given** o campo pré-preenchido, **When** ela troca o número e envia, **Then** a inscrição nova
   guarda o número novo e a anterior continua com o que tinha.
3. **Given** uma pessoa sem inscrição anterior, ou cujas inscrições anteriores não têm telefone,
   **When** ela abre uma inscrição, **Then** o campo vem em branco.
4. **Given** um Edital que pede o Requerimento de Matrícula na inscrição, **When** a pessoa informa o
   telefone em um dos dois, **Then** o outro já o apresenta como ponto de partida.

---

### User Story 4 - Encontrar o telefone de quem foi convocado (Priority: P2)

A pessoa da comissão abre o detalhe da inscrição de um suplente convocado. O telefone está lá. Numa
inscrição enviada antes desta mudança, sem telefone, a tela diz que ele não foi informado, em vez de
omitir a linha.

**Why this priority**: é o ganho que justifica a exigência. A tela já existe; o que muda é que a
ausência passa a ser dita, porque passa a ter um significado.

**Independent Test**: abrir o detalhe de uma inscrição enviada depois da mudança e de uma enviada
antes, sem telefone; conferir o número na primeira e a frase de ausência na segunda.

**Acceptance Scenarios**:

1. **Given** uma inscrição enviada depois desta mudança, **When** quem tem acesso ao detalhe dela o
   abre, **Then** o telefone aparece.
2. **Given** uma inscrição enviada antes, sem telefone, **When** o detalhe é aberto, **Then** a linha
   do telefone diz que ele não foi informado.
3. **Given** quem avalia documentos na mesa, **When** abre a inscrição para avaliar, **Then** continua
   sem ver telefone nem e-mail.

---

### Edge Cases

- **Rascunho aberto antes da mudança, já na revisão.** A revisão lista o telefone entre o que falta,
  com o caminho de volta à tela da inscrição, e o envio recusa por si.
- **Inscrição enviada antes, sem telefone.** Continua válida, participa de tudo e não gera pendência.
  O Requerimento dela continua exigindo o celular quando chegar a hora.
- **Inscrição cancelada e nova inscrição no mesmo Edital.** A nova nasce com o telefone da inscrição
  mais recente da pessoa, a cancelada inclusive.
- **Duas pessoas com o mesmo CPF declarado.** O pré-preenchimento segue a pessoa que entrou, e nunca o
  CPF: o telefone de uma não aparece para a outra.
- **Número inventado para passar.** DDD que não existe e número de dígitos repetidos são recusados. O
  que passar disso não é verificado (ver *D-003*).
- **Mudança de modalidade com confirmação de descarte.** O telefone digitado atravessa a confirmação e
  volta ao campo, como hoje.
- **Período encerrado, inscrições suspensas ou Edital retificado.** As recusas que já existem vêm
  antes e não mudam de texto nem de ordem.
- **Quem só tem número de fora do Brasil.** Não consegue enviar a inscrição (*D-005*). A recusa é a
  mesma de formato, e não há caminho alternativo nesta feature.

---

## Requirements *(mandatory)*

### A exigência

- **FR-11000**: O envio de uma inscrição DEVE ser recusado enquanto ela não tiver telefone válido. A
  recusa DEVE nomear o telefone e NÃO PODE gravar nada como enviado.
- **FR-11001**: A recusa DEVE valer para qualquer caminho que envie uma inscrição, e não só para a
  tela: quem chegar ao envio sem passar pelas telas encontra a mesma recusa.
- **FR-11002**: Guardar o rascunho, guardar a escolha de modalidade e anexar, substituir ou remover
  documento NÃO PODEM exigir telefone.
- **FR-11003**: Ao seguir da tela da inscrição para a revisão sem telefone, a pessoa DEVE permanecer
  na tela da inscrição, com a recusa dita ali e o foco no campo.
- **FR-11004**: A revisão DEVE listar o telefone entre o que impede o envio quando ele faltar, antes
  de qualquer tentativa, com o caminho de volta ao campo.
- **FR-11005**: A recusa por falta de telefone DEVE vir depois da recusa por falta de data de
  nascimento (FR-8303 da `180`) e antes das recusas de documentos e de declarações. A ordem e o texto
  das recusas que já existem NÃO PODEM mudar.

### A validação

- **FR-11006**: O telefone DEVE ter DDD existente no Brasil e dez ou onze dígitos ao todo; com onze, o
  primeiro depois do DDD DEVE ser 9. Número de fora do Brasil NÃO É aceito (*D-005*). O número
  brasileiro escrito com o código do país, `+55`, DEVE ser aceito, e guardado sem ele.
- **FR-11007**: O telefone NÃO PODE ser aceito quando todos os dígitos depois do DDD forem iguais.
- **FR-11008**: Um número recusado NÃO PODE ser aparado nem corrigido pelo sistema, e o que a pessoa
  digitou DEVE voltar ao campo.
- **FR-11009**: O telefone DEVE continuar guardado numa forma só, qualquer que seja a forma em que foi
  digitado.
- **FR-11010**: Telefone fixo DEVE continuar sendo aceito (*D-006*).

### Não digitar de novo

- **FR-11011**: Uma inscrição nova DEVE nascer com o telefone da inscrição mais recente da mesma
  pessoa que tenha telefone, enviada ou cancelada (*D-004*).
- **FR-11012**: O pré-preenchimento DEVE seguir a pessoa autenticada, e NÃO PODE usar o CPF para
  encontrar a inscrição de origem.
- **FR-11013**: O telefone pré-preenchido DEVE ser editável, e a troca NÃO PODE alcançar nenhuma outra
  inscrição.
- **FR-11014**: Quando o Edital pede o Requerimento de Matrícula na inscrição, o telefone informado na
  inscrição DEVE ser o ponto de partida do celular do Requerimento (FR-379 da `029`), e o celular do
  Requerimento já enviado DEVE ser o ponto de partida do telefone da inscrição que ainda não o tem.

### O passado

- **FR-11015**: Nenhuma inscrição enviada ou cancelada antes desta mudança PODE ser alterada por causa
  dela.
- **FR-11016**: Uma inscrição enviada sem telefone NÃO PODE gerar pendência, bloquear ato algum nem
  ser tratada de modo diferente em Etapa, classificação, sorteio, convocação ou recurso.
- **FR-11017**: O comprovante de uma inscrição já enviada NÃO PODE mudar.
- **FR-11018**: A FR-036 e o SC-UX-001 da `009` DEVEM receber, na spec da `009`, a nota de que esta
  feature os altera, com a redação anterior preservada.

### Proteção do dado

- **FR-11019**: A tela da inscrição DEVE dizer, junto ao campo, para que o telefone é usado: contato
  da comissão com a pessoa sobre aquela seleção.
- **FR-11020**: O telefone NÃO PODE passar a constar de aviso, mensagem, documento publicado,
  relatório ou conversa com o assistente. Continuam valendo a FR-084a da `010`, a FR-8356 da `181` e
  a FR-019 da `017`.
- **FR-11021**: Esta feature NÃO PODE dar acesso ao telefone a quem hoje não o tem. Quem avalia na
  mesa continua sem vê-lo.
- **FR-11022**: O telefone NÃO PODE ser usado para divulgação, campanha ou envio automático de
  mensagem.

### Para a gestão

- **FR-11023**: O detalhe da inscrição DEVE dizer que o telefone não foi informado quando a inscrição
  não o tiver, em vez de omitir a linha.

### Dados de demonstração e de treinamento

- **FR-11024**: As inscrições criadas pelos dados de demonstração e pelos cenários de treinamento
  DEVEM ter telefone fictício válido, de modo que esses dados obedeçam à regra que o produto impõe.

### Experiência

- **UX-2700**: O rótulo do campo deixa de dizer "opcional" e leva a mesma marca de obrigatório que a
  modalidade leva na mesma tela.
- **UX-2701**: A finalidade cabe em uma frase, visível sem acionar nada, logo abaixo do campo.
- **UX-2702**: A mensagem de recusa nomeia o campo, dá um exemplo de formato e deixa de oferecer
  "deixe em branco".
- **UX-2703**: A tela continua sem rolagem horizontal a 375 px de largura.

### Key Entities

- **Inscrição**: continua sendo onde o telefone mora e onde ele congela no envio. Ganha a regra de
  que o envio o exige (*D-004*). O cadastro da pessoa não ganha campo.
- **Requerimento de Matrícula**: não muda. Continua exigindo o celular para enviar e continua sendo o
  lugar em que a pessoa o confirma meses depois.

---

## Decisões

### D-001 — A exigência é do envio, e não do rascunho

O rascunho nasce vazio e a pessoa o completa em várias visitas. Exigir o telefone para guardar
impediria a escolha de modalidade de recarregar a lista de documentos, que é o primeiro passo da
tela. A data de nascimento da `180` segue a mesma regra: obrigatória para enviar.

### D-002 — Sem preenchimento retroativo e sem restrição que alcance o passado

Inscrição enviada é imutável. As que estão sem telefone continuam sem, e nenhuma regra nova as
invalida. A exigência vale do envio seguinte em diante.

### D-003 — O número não é verificado

Não há código por SMS nem ligação de conferência. Exigir sem verificar atrai número inventado, e a
resposta desta feature é só a de formato: DDD existente e dígitos que não sejam todos iguais.
Verificar o número é outra feature, com custo e fornecedor próprios.

### D-004 — O telefone mora na inscrição, com pré-preenchimento

Decidida pelo usuário em 22/12/2026. O telefone continua congelando com a inscrição enviada, que é o
que a comissão lê, e o cadastro da pessoa não ganha campo. A alternativa recusada, no cadastro,
pediria o telefone uma vez como a data de nascimento, mas obrigaria a decidir o que acontece com as
inscrições enviadas quando a pessoa o troca.

### D-005 — Só número brasileiro

Decidida pelo usuário em 22/12/2026. Todo candidato tem CPF, os Editais da amostra não tratam de
residente no exterior, e formato livre desfaria a validação que impede o número truncado. O custo é
conhecido e aceito: quem só tem número estrangeiro, e hoje deixa o campo em branco, passa a não
conseguir enviar.

**O `+55` não é número estrangeiro.** A revisão de código de 22/12 achou que a implementação
recusava `+55 27 99999-0000`, que é como a agenda do celular e o autopreenchimento do navegador
entregam um número brasileiro. Ele é aceito, e guardado sem o código do país. Só com o `+` na
frente: 55 também é o DDD de parte do Rio Grande do Sul.

### D-006 — Fixo ou celular

Decidida pelo usuário em 22/12/2026. A finalidade é a comissão conseguir ligar, e um fixo atende. O
Requerimento pede celular porque o sistema acadêmico de destino o pede; a inscrição não herda essa
razão.

### D-007 — Convivência com a `205`

A `205`, no PR 687 ainda aberto, acrescenta à mesma tela a pergunta do município, "depois do
telefone", e mexe nos mesmos pontos do envio. As duas não se contradizem. Esta feature se planeja
sobre a `main` que existir no dia: se a `205` entrar antes, a recusa do telefone e a da residência
convivem no envio, cada uma com o seu motivo.

---

## Fora do escopo

- Verificação do número por SMS, WhatsApp ou ligação.
- Envio de aviso por SMS ou WhatsApp.
- Telefone no cadastro da pessoa (*D-004*).
- Número de fora do Brasil (*D-005*).
- Segundo telefone ou telefone de recado.
- Preencher o telefone de inscrições já enviadas, por qualquer meio.
- Mudar o celular do Requerimento de Matrícula.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-4800**: Toda inscrição enviada depois desta mudança tem telefone válido: nenhuma é enviada sem
  ele, por nenhum caminho.
- **SC-4801**: Nenhuma inscrição enviada ou cancelada antes desta mudança é alterada: o conteúdo de
  todas é idêntico antes e depois.
- **SC-4802**: Quem já tem inscrição anterior com telefone envia uma inscrição nova sem digitar o
  telefone.
- **SC-4803**: A inscrição de referência do SC-UX-001 da `009` continua custando duas telas e três
  acionamentos de ação principal, com um campo próprio a preencher.
- **SC-4804**: Em todo caminho que leva ao envio, quem está sem telefone é avisado antes do
  acionamento final: a recusa do envio nunca é a primeira vez que a pessoa lê que o telefone falta.
- **SC-4805**: Nenhum aviso, mensagem, documento publicado ou relatório passa a conter telefone.
- **SC-4806**: Na primeira chamada de suplentes de um Edital aberto depois desta mudança, a comissão
  encontra telefone no detalhe da inscrição de todo convocado.

---

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. Quem passa a ter de informar o telefone é o candidato,
   na tela em que já estava; ninguém da equipe ganha tarefa.
2. **Gera pendência para Minhas atividades?** Não. Inscrição sem telefone não é pendência de
   ninguém (FR-11016), e a derivação não ganha natureza nova.
3. **Altera um fluxo existente?** Sim. No portal, "Sua inscrição" deixa de aceitar o telefone em
   branco para seguir. Na gestão, o detalhe da inscrição passa a dizer "não informado" onde antes a
   linha sumia.
4. **Muda tutorial ou ajuda contextual?** Não. O Guia do GPS não cita o telefone do candidato, e
   nenhum bloco "Entenda o ato" trata dele.
5. **Pede procedimento novo?** Sim. A finalidade do telefone precisa constar de onde a instituição
   registra o tratamento de dados pessoais, o que se faz fora do GPS; fica registrado no quickstart
   desta feature.

---

## Assumptions

- A base legal para tratar o telefone é a mesma dos demais dados da inscrição. Esta spec declara a
  finalidade e a necessidade; a confirmação da base é da instituição.
- O telefone é guardado pelo mesmo tempo que a inscrição a que pertence; esta feature não cria prazo
  próprio.
- Não se mediu quantas inscrições enviadas em produção estão sem telefone. O número diz o tamanho do
  ganho, e não muda o desenho.
- Os números fictícios dos dados de demonstração e de treinamento seguem os que o repositório já usa,
  e obedecem à validação nova.
- A lista de DDDs existentes muda raramente e é mantida com o produto.
- A nota das Novidades do GPS, se houver, é escrita na implementação, pela curadoria que o
  repositório já tem.
