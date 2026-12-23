# Feature Specification: Renúncia à vaga pela área do candidato

**Feature Branch**: `claude/gps-voluntary-vacancy-waiver-5d89a3`, sobre a `main` em `97c7b486`

**Created**: 2026-12-22

**Status**: Aprovada pelo usuário em 22/12/2026, com as quatro respostas que a spec tinha dado; implementada em quatro
PRs, desligada em produção até as respostas institucionais

**Input**: o parecer
[`doc/parecer-renuncia-a-vaga-2026-12-22.md`](../../doc/parecer-renuncia-a-vaga-2026-12-22.md), aprovado pelo
usuário em 22/12/2026 com as decisões e as nove diretrizes transcritas em "Clarifications".

> **Faixa de identificadores.** Esta spec abre em **FR-11200**, **SC-5000** e **UX-2900**. O teto foi medido em
> 22/12/2026 na `main`, nas worktrees desta máquina e nos PRs abertos. Duas specs ainda fora da `main` ficam
> logo abaixo: a do telefone obrigatório, de número 206, e a do sorteio sem erro de preenchimento, de número
> 207, que vai até o requisito onze mil cento e quarenta e três, o critério quatro mil novecentos e oito e a
> diretriz dois mil oitocentos e cinco. A pasta `208` não existe em nenhum desses lugares.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela feature. Uma
> decisão de outra feature é citada pelo assunto, nunca pelo número.

---

## Por que esta feature existe

Quem é convocado e não quer a vaga não tem como dizer isso no GPS. A desistência chega por e-mail ou telefone, a
comissão a transcreve, e o sistema guarda quem registrou, mas não a manifestação da pessoa. Enquanto isso, a vaga
fica parada até alguém agir.

Há dois problemas por trás da falta da tela, os dois confirmados na execução do sistema:

- **A desistência vale só na lista em que foi registrada.** Quem concorre na ampla concorrência e numa lista
  reservada pode ser convocado de novo para o curso que recusou.
- **Depois do aceite não há gesto.** O sistema aceita registrar a desistência de quem já tinha aceitado, mas
  nenhuma tela o oferece.

A spec `156` já previa um *pedido* de desistência, que a pessoa podia cancelar até o registro. Esta spec retoma
aquela parte, que não foi implementada, e revê a natureza do ato: a pessoa **formaliza uma renúncia**, e não uma
intenção.

### As palavras desta spec

| Palavra | O que quer dizer |
|---|---|
| **Renúncia à vaga** | O ato da pessoa convocada, confirmado por ela no portal. Definitivo para ela |
| **Registro da renúncia** | O ato da comissão que dá efeito à renúncia na vaga. É o desfecho "desistência expressa", que já existe |
| **Renúncia sem efeito** | A decisão excepcional e motivada da comissão, antes do registro |
| **Passagem ao setor** | O primeiro pacote de documentos ou arquivo de matrícula gerado no GPS que inclui a pessoa |
| **Curso** | O Perfil do Edital: curso, polo ou função. Cada inscrição é para um Perfil |

Nas telas, a porta de entrada diz "Desistir desta vaga", que é a palavra dos Editais. Da página seguinte em
diante, o texto diz que a pessoa está **renunciando** e o que isso significa.

---

## Clarifications

### Session 2026-12-22

Decisões do usuário, que não se reabrem aqui:

- Q: Desistir numa lista vale para todas as listas do mesmo curso? → A: **Sim, no âmbito da mesma inscrição.**
- Q: E as inscrições da pessoa em outros cursos? → A: **Nenhum efeito.**
- Q: A pessoa pode cancelar a renúncia antes do registro pela comissão? → A: **Não, depois da confirmação formal.**
  A comissão pode analisar situações excepcionais. Isto revê a 6ª decisão da `156`.
- Q: Quem já aceitou a vaga pode desistir? → A: **Sim, enquanto estiver no âmbito do processo seletivo e
  respeitadas as regras do Edital.**
- Q: O próximo candidato é convocado automaticamente? → A: **Nunca.** É ato separado da comissão.
- Q: Onde fica o comprovante? → A: **No portal e por e-mail.**
- Q: Pode haver outro mecanismo de confirmação, ao lado do da `190`? → A: **Não.** Reaproveitar o que existe.
- Q: As leituras jurídicas do parecer são definitivas? → A: **Não.** Ficam como pendências de validação
  institucional.

Questões que esta spec resolveu, para o usuário conferir na aprovação:

- Q: Depois de renunciar, a pessoa continua enviando documentos até o registro, como dizia a 7ª decisão da `156`?
  → A: **Não.** Aquela decisão supunha que o pedido podia ser cancelado. Sem cancelamento, receber documentos de
  quem renunciou contradiz o ato. Se a comissão tornar a renúncia sem efeito, os envios voltam.
- Q: Até quando vale "no âmbito do processo seletivo"? → A: **Pelo portal, até a passagem ao setor.** Depois, a
  comissão ainda pode registrar enquanto o Processo aceitar alterações, ciente de que o setor precisa ser avisado.
- Q: E quem é menor de idade? → A: **O portal não oferece a renúncia e indica o atendimento**, até a manifestação
  da Procuradoria.
- Q: O que a comissão pode registrar com uma renúncia à espera? → A: **Só a desistência, ou tornar a renúncia sem
  efeito.** Qualquer outro caminho deixaria a renúncia sem resposta.
- Q: A regra das listas vale para as desistências já registradas? → A: **Não.** Vale daqui em diante; a comissão é
  avisada quando for convocar alguém que desistiu antes.

### Session 2026-12-23 — refinamento de UI/UX

O usuário aprovou o [diagnóstico](../../doc/refinamento-ux-da-renuncia-2026-12-23/comparativo.html) e pediu que ele
entrasse como emenda a esta spec, sem spec nova. **Nenhuma regra, estado, rota ou permissão muda**: mudam a forma e o
texto das telas (UX-2900 e UX-2906 a UX-2910) e o texto do recibo.

- Q: Onde quem não quer a vaga encontra o caminho? → A: **Fácil de achar, sem competir com atender à convocação**: uma
  alternativa contextual e secundária, dentro da hierarquia da página, e não um link em destaque no topo.
- Q: A ação de desistir leva contorno vermelho? → A: **Sim.**
- Q: Na gestão, o cartão diz "Renúncia registrada"? → A: **Sim, quando for esse o estado**, com o nome normativo do
  desfecho preservado no domínio. Entra com a parte da gestão, depois da spec 211.
- Q: E a tela final? → A: Identidade de conclusão, vaga, protocolo, data e hora estruturados, comprovante à vista, e a
  confirmação da pessoa separada do registro da comissão.
- Q: Quando entra a gestão? → A: **Depois da spec 211**, que mexe nas mesmas telas.

---

## User Scenarios & Testing *(mandatory)*

Dados fictícios. **Marina** foi convocada para a Pós em Informática na ampla concorrência, e também concorre na
lista reservada do mesmo curso. Ela tem outra inscrição, na Pós em Educação. **Bruno** já aceitou a vaga dele.
**Rosa** é da comissão.

### User Story 1 - A desistência vale para o curso inteiro (Priority: P1)

Rosa registra a desistência de Marina na ampla concorrência. O GPS mostra, antes de confirmar, que ela sai também
da lista reservada do mesmo curso. Depois do registro, Marina não aparece mais em nenhuma fila daquele curso. A
inscrição em Educação continua como estava.

**Why this priority**: sem isto, a tela da pessoa prometeria algo que o sistema não cumpre. Corrige também a
desistência que a comissão já registra hoje.

**Independent Test**: registrar a desistência pela tela atual da gestão, num Perfil com duas listas, e conferir a
fila, a ocupação e a tentativa de nova convocação.

**Acceptance Scenarios**:

1. **Given** Marina convocada na ampla e classificada na reservada, **When** Rosa registra a desistência, **Then**
   Marina não ocupa vaga nem aparece na fila em nenhuma das duas listas.
2. **Given** o mesmo registro, **When** a ocupação da reservada é apurada, **Then** quem já ocupava vaga ali
   continua ocupando.
3. **Given** Marina convocada na reservada e classificada na ampla, **When** a desistência é registrada, **Then**
   ela também sai da fila da ampla.
4. **Given** convocações de Marina em aberto nas duas listas, **When** a desistência é registrada, **Then** as
   duas se encerram no mesmo ato, cada uma com o próprio desfecho.
5. **Given** a desistência registrada, **When** alguém tenta convocar Marina por qualquer lista do curso, **Then** o
   GPS recusa e diz por quê.
6. **Given** a inscrição de Marina em Educação, **When** a desistência em Informática é registrada, **Then** nada
   muda em Educação.
7. **Given** um não atendimento, uma inércia ou um indeferimento, **When** ele é registrado, **Then** o alcance
   continua sendo só o da lista.

---

### User Story 2 - Marina renuncia à vaga pelo portal (Priority: P1)

No fim da página da convocação, Marina encontra "Desistir desta vaga". A página seguinte diz que ela vai renunciar
à vaga, o que muda, o que não muda e que isso não pode ser desfeito por ela. Marina recebe um código por e-mail,
marca a declaração e confirma. Vê o protocolo, baixa o comprovante e recebe o recibo por e-mail.

**Why this priority**: é o pedido que originou a feature.

**Independent Test**: com uma convocação em aberto, percorrer as telas até o comprovante e conferir que a vaga
ainda não mudou.

**Acceptance Scenarios**:

1. **Given** uma convocação em aberto, **When** Marina abre a página das consequências e volta, **Then** nada foi
   gravado.
2. **Given** o código certo e a declaração marcada, **When** ela confirma, **Then** a renúncia fica gravada com data,
   hora e protocolo, e a página não oferece desfazer.
3. **Given** a declaração desmarcada ou o código errado, **When** ela confirma, **Then** a página diz o que falta e
   que nada foi registrado.
4. **Given** dois cliques no botão ou duas abas, **When** as duas requisições chegam, **Then** existe uma renúncia só,
   com o mesmo protocolo nas duas respostas.
5. **Given** a renúncia confirmada, **When** Marina tenta enviar um documento por uma aba antiga, **Then** o envio é
   recusado com a explicação.
6. **Given** a renúncia confirmada, **When** ela abre a convocação, **Then** lê que a renúncia está confirmada, que
   espera o registro da comissão e com quem falar se não reconhecer o ato.
7. **Given** o prazo vencido e nenhum desfecho, **When** ela abre a convocação, **Then** ainda pode renunciar.
8. **Given** outra pessoa autenticada, **When** ela abre qualquer endereço da renúncia de Marina, **Then** a página não
   existe.
9. **Given** uma pessoa menor de idade, **When** ela abre a convocação, **Then** lê como falar com o atendimento, sem
   o botão.

---

### User Story 3 - A comissão registra a renúncia (Priority: P1)

O cartão de Marina, na condução da convocação, diz que ela renunciou pelo portal. A renúncia também aparece em "O
que fazer agora" e em Minhas atividades. Rosa confere o que muda e registra. A vaga fica livre na lista da
convocação. Convocar a próxima pessoa continua sendo outro ato.

**Why this priority**: sem o registro, a renúncia não produz efeito na vaga.

**Independent Test**: com uma renúncia à espera, registrar pelo cartão e conferir o desfecho, a ocupação e que
ninguém foi convocado.

**Acceptance Scenarios**:

1. **Given** uma renúncia à espera, **When** Rosa abre a condução, **Then** ela é o próximo passo do cartão, com data e
   protocolo.
2. **Given** a renúncia registrada, **When** o desfecho é lido, **Then** ele cita o protocolo, e a pessoa lê no portal
   que o registro foi feito.
3. **Given** a renúncia registrada, **When** a fila é aberta, **Then** a próxima pessoa aparece como próxima, sem
   convocação e sem mensagem.
4. **Given** uma renúncia à espera, **When** Rosa registra o não atendimento em lote, **Then** Marina fica de fora, contada
   à parte.
5. **Given** uma renúncia à espera, **When** Rosa tenta registrar outro desfecho, corrigir a convocação ou convocar
   Marina por outra lista, **Then** o GPS recusa e indica os dois caminhos possíveis.
6. **Given** renúncias à espera, **When** alguém vai encerrar o Edital ou o Processo, **Then** a confirmação avisa
   quantas são, sem impedir.

---

### User Story 4 - A comissão trata uma situação excepcional (Priority: P2)

Marina procura a comissão: não foi ela quem renunciou. Rosa confere a data, o protocolo e o histórico, conclui que
houve uso indevido da conta e torna a renúncia sem efeito, com motivo. A convocação volta como estava, e Marina é
avisada por e-mail.

**Why this priority**: é o contrapeso da irrevogabilidade. Sem ele, um acesso indevido custaria a vaga.

**Independent Test**: com uma renúncia à espera, torná-la sem efeito e conferir o portal, os envios e o histórico.

**Acceptance Scenarios**:

1. **Given** uma renúncia à espera, **When** Rosa a torna sem efeito com hipótese e motivo, **Then** a convocação volta a
   aceitar envios, com o mesmo prazo de antes.
2. **Given** a decisão, **When** Marina abre o portal, **Then** lê o que foi decidido e quando; a renúncia e a decisão
   continuam no histórico.
3. **Given** o motivo vazio, **When** Rosa confirma, **Then** o GPS recusa.
4. **Given** a renúncia já registrada, **When** Rosa procura o gesto, **Then** ele não existe, e a tela diz que a revisão
   depende de decisão administrativa.
5. **Given** a renúncia sem efeito, **When** Marina quer renunciar de verdade, **Then** pode renunciar de novo, com outro
   protocolo.

---

### User Story 5 - A comissão registra a desistência de quem já aceitou (Priority: P2)

Bruno aceitou a vaga e, dias depois, entregou à comissão uma carta de desistência. Rosa abre o cartão dele, já com o
aceite, escolhe "Registrar desistência depois do aceite" e escreve como e quando ele se manifestou. O aceite
continua no histórico, e a vaga fica livre.

**Why this priority**: os Editais preveem suplentes para esse caso, e hoje não há tela. Não depende da US2.

**Independent Test**: com um aceite registrado, registrar a desistência e conferir histórico, ocupação e conjunto a
formalizar.

**Acceptance Scenarios**:

1. **Given** um aceite registrado, **When** Rosa registra a desistência, **Then** o aceite continua legível e a
   desistência passa a valer.
2. **Given** a mesma desistência, **When** o setor abre a formalização, **Then** Bruno não está entre as pessoas a
   formalizar.
3. **Given** documentos de Bruno já passados ao setor, **When** Rosa vai registrar, **Then** a tela diz quando isso
   aconteceu e pede ciência de que o setor precisa ser avisado por fora do GPS.
4. **Given** o Processo encerrado, **When** Rosa abre o cartão, **Then** o gesto não é oferecido.

---

### User Story 6 - Quem já aceitou renuncia pelo portal (Priority: P2)

Bruno aceitou a vaga e mudou de ideia antes de os documentos seguirem ao setor. O portal lhe oferece o mesmo caminho
de Marina, dizendo que ele abre mão de uma vaga já aceita. Depois da passagem ao setor, o portal indica com quem
falar.

**Why this priority**: completa o percurso, e depende da US2 e da US5.

**Independent Test**: com um aceite registrado, renunciar antes da passagem; repetir depois dela.

**Acceptance Scenarios**:

1. **Given** um aceite sem passagem ao setor, **When** Bruno renuncia, **Then** a consequência diz que ele deixa uma vaga
   já aceita, e a renúncia vai à comissão.
2. **Given** a renúncia de Bruno à espera, **When** o setor gera um pacote ou arquivo, **Then** ele não entra, e a tela
   diz por quê.
3. **Given** a passagem já feita, **When** Bruno abre a convocação, **Then** não há botão, e a página diz com quem falar.

---

### Edge Cases

- **A comissão registra outro desfecho enquanto a pessoa confirma.** Vale o primeiro que concluir. O outro recebe a
  explicação, e o código da pessoa não se perde em ato nenhum.
- **A situação muda entre as consequências e a confirmação** (nova convocação em outra lista, prazo corrigido): a
  confirmação é recusada e mostra as consequências de novo.
- **A convocação foi corrigida antes da renúncia**: vale a convocação vigente, e a renúncia guarda a chamada a que ela
  pertence.
- **Aceite numa lista e convocação em aberto em outra**: a desistência encerra as duas, e a tela nomeia as duas antes de
  confirmar. Quem quer ficar com a vaga já aceita não deve renunciar nem ter a desistência registrada: a outra
  convocação se encerra pelo não atendimento, que vale só na lista dela. Trocar de lista continua fora (QC7 do estudo).
- **Recurso pendente da mesma pessoa**: a renúncia não extingue o recurso. A comissão vê os dois.
- **Marina estava à frente na reservada e a convocação ali já saiu para outra pessoa**: essa convocação não se desfaz
  (FR-282 da `019`).
- **O registro moveria vaga para outra lista** pela reversão do Edital: a renúncia é registrada, e a apuração fica à
  espera do ato próprio, como hoje.
- **Conta sem acesso ao e-mail principal**: o portal indica o atendimento; a comissão registra a desistência recebida
  por outro meio.
- **E-mail fora do ar na hora do recibo**: a renúncia vale, o comprovante está no portal, e a falha fica registrada.
- **E-mail fora do ar na hora do código**: nada acontece, e a pessoa pode pedir outro depois.
- **Pessoa sem data de nascimento na inscrição** (enviada antes da `180`): o portal oferece a renúncia.
- **Convocação por publicação que ainda não foi publicada**: não existe para a pessoa, e a renúncia também não.
- **Processo cancelado ou encerrado com renúncia à espera**: nada mais se registra; a renúncia fica no histórico, e o
  portal diz que o processo foi encerrado.
- **Prazo vencido quando a renúncia é tornada sem efeito**: o prazo não volta sozinho. A comissão o corrige pelo gesto
  que já existe (`120`), e a tela lembra disso.

---

## Requirements *(mandatory)*

### O alcance da desistência

- **FR-11200**: A desistência expressa MUST alcançar todas as listas de concorrência da mesma inscrição, no mesmo
  Perfil do Edital, em qualquer marco dele, tenha ela nascido de renúncia pelo portal ou de registro direto da comissão.
- **FR-11201**: A inscrição alcançada MUST deixar de contar como ocupante e de aparecer na fila e entre as pessoas a
  regularizar, em todas as listas do Perfil. A saída MUST NOT fazer nenhuma outra pessoa entrar nem sair de vaga, em lista
  nenhuma. A conta de quem ainda pode ocupar, na declaração de vaga não preenchida (`155`), MUST deixar de fora a pessoa
  alcançada.
- **FR-11202**: Na lista em que a pessoa ocupava, a vaga MUST ficar livre para a próxima pessoa da mesma lista, por
  convocação (FR-275 e FR-280 da `019`).
- **FR-11203**: O registro MUST encerrar, no mesmo ato, toda convocação vigente da inscrição no Perfil que esteja em
  aberto ou com aceite ou regularização, com um desfecho para cada uma (FR-273 da `019`).
- **FR-11204**: O registro MUST NOT mudar nenhuma outra inscrição da pessoa, nem outro Perfil.
- **FR-11205**: Toda convocação nova da inscrição alcançada, no mesmo Perfil, MUST ser recusada, por qualquer caminho e em
  qualquer lista, com a razão.
- **FR-11206**: O alcance da FR-11200 MUST valer só para a desistência expressa. Não atendimento, inércia,
  indeferimento e reclassificação MUST continuar valendo só na lista em que foram registrados.
- **FR-11207**: Desistências registradas antes desta feature MUST manter o alcance que tinham. A conferência de uma
  convocação MUST avisar quando a pessoa tiver uma delas no mesmo Perfil, com a data e a lista, sem impedir.
- **FR-11208**: Quando a desistência for a única mudança desde a última apuração de uma lista alcançada, a apuração
  seguinte MUST sair no mesmo ato. Nos demais casos, a lista MUST ficar obsoleta, com a causa dita. Nenhuma vaga MUST
  mudar de lista por este registro (FR-270 da `019`).
- **FR-11209**: Antes de confirmar qualquer desistência expressa, a tela da gestão MUST nomear as listas e as convocações
  alcançadas. Se uma delas tiver aceite ou regularização em **outra** lista, MUST pedir ciência de que ele também deixa de
  valer.

### A oferta no portal

- **FR-11210**: A página da convocação MUST oferecer "Desistir desta vaga" quando houver, no Perfil, convocação vigente
  visível à pessoa, em aberto ou com aceite ou regularização, sem renúncia válida, e com o Processo aceitando alterações.
- **FR-11211**: Com a convocação em aberto, a oferta MUST valer também depois do vencimento.
- **FR-11212**: Com aceite ou regularização, a oferta MUST valer até a primeira passagem ao setor posterior a esse registro.
- **FR-11213**: Depois da passagem, a página MUST trocar o botão pela orientação de falar com o atendimento, e MUST NOT
  dizer que os documentos foram entregues, encaminhados ou recebidos (FR-6413 da `156`).
- **FR-11214**: À pessoa com menos de 18 anos na data, pela data de nascimento da inscrição, a página MUST NOT oferecer o
  botão, e MUST indicar o atendimento. O comando MUST aplicar a mesma regra.
- **FR-11215**: Para quem não é a pessoa titular da inscrição, todo endereço da renúncia MUST responder como página
  inexistente.
- **FR-11216**: A oferta MUST NOT depender de configuração por Edital.

### A confirmação

- **FR-11220**: A página das consequências MUST dizer, nesta ordem: que a pessoa vai formalizar a renúncia à vaga; o curso,
  as listas e as convocações alcançadas; que ela não será convocada de novo para esse curso neste Edital; que não poderá
  desfazer; o que não muda. Abri-la MUST NOT gravar nada além do que a trilha de leitura já grava.
- **FR-11221**: A página MUST nomear as outras inscrições da pessoa no mesmo Edital, dizendo que continuam. Com aceite
  registrado, MUST dizer que a renúncia é a uma vaga já aceita.
- **FR-11222**: A confirmação MUST exigir um código enviado à credencial principal, de finalidade própria e válido só para
  aquela inscrição, com as validades e os limites do código da `190` (FR-9212 da `190`).
- **FR-11223**: A confirmação MUST exigir, juntos, o código, a declaração marcada pela pessoa e o botão que nomeia o ato. A
  declaração MUST NOT vir marcada.
- **FR-11224**: A renúncia e o cancelamento da inscrição MUST usar o mesmo mecanismo de confirmação. O comportamento do
  cancelamento MUST NOT mudar.
- **FR-11225**: Nenhuma tela MUST pedir motivo nem oferecer texto livre à pessoa.
- **FR-11226**: Se as convocações alcançadas ou o estado delas mudarem depois de mostrados, a confirmação MUST ser
  recusada, sem gastar tentativa do código, e MUST mostrar a situação nova.
- **FR-11227**: O comando MUST conferir de novo titularidade, oferta e código, sob trava, e a repetição MUST devolver a
  renúncia já gravada.
- **FR-11228**: Toda recusa MUST dizer que nada foi registrado e o que a pessoa pode fazer.

### O ato e os seus efeitos

- **FR-11230**: A renúncia MUST ser gravada em registro que não se altera nem se exclui, com a inscrição, a chamada, o
  protocolo, a identidade, o instante, a versão vigente do Edital, o texto da declaração confirmada e a referência ao
  código que a autorizou.
- **FR-11231**: Confirmada a renúncia, o portal MUST NOT oferecer cancelamento, desistência da renúncia nem pedido de
  reconsideração. MUST dizer como falar com a comissão quem não reconhece o ato.
- **FR-11232**: A renúncia MUST NOT mudar, sozinha, a ocupação, a fila nem o desfecho. Esses efeitos nascem do registro
  pela comissão.
- **FR-11233**: Com renúncia válida, o portal e os comandos MUST NOT receber documentos da convocação nem Requerimento da
  chamada, e o aviso de pendência documental (`134`) MUST deixar a pessoa de fora. O já enviado MUST continuar guardado.
- **FR-11234**: Com renúncia à espera de registro, os únicos atos admitidos sobre as convocações alcançadas MUST ser
  registrar a renúncia ou torná-la sem efeito. Outro desfecho, correção, comunicação, publicação entre os convocados, aviso,
  desfecho em lote e convocação nova da mesma inscrição no Perfil MUST ser recusados ou deixá-la de fora, com a razão. O
  relatório do Edital MUST contá-la à parte, e não como quem ainda vai responder.
- **FR-11235**: A página da convocação MUST mostrar a situação da renúncia: confirmada e à espera do registro; registrada;
  sem efeito; ou encerrada sem registro, com o Processo em estado final. A frase MUST trazer data, hora e protocolo, e MUST
  NOT dizer que a comissão já a viu nem prometer que o registro acontecerá.
- **FR-11236**: Com renúncia à espera, a pessoa MUST NOT entrar em pacote da formalização nem em arquivo de matrícula
  novos, e a verificação MUST dizer por quê.

### O comprovante e as mensagens

- **FR-11240**: O portal MUST oferecer o comprovante da renúncia em PDF/A, com protocolo, código de verificação, seleção,
  curso, listas alcançadas, instante e texto da declaração. O arquivo MUST ser o mesmo a cada geração.
- **FR-11241**: O comprovante MUST dizer que a renúncia não pode ser desfeita pela pessoa e que a comissão a registra, e
  MUST NOT mudar depois do registro nem da decisão da comissão.
- **FR-11242**: Depois de gravada a renúncia, o sistema MUST enviar o recibo a toda credencial da conta, com seleção, curso,
  protocolo, data e hora, como baixar o comprovante e com quem falar se a pessoa não reconhecer o ato. MUST NOT levar CPF,
  nome, documento nem link que autentique.
- **FR-11243**: Quando a comissão tornar uma renúncia sem efeito, o sistema MUST avisar toda credencial da conta, dizendo
  que a convocação voltou a valer e onde ver o prazo.
- **FR-11244**: A falha de envio MUST NOT desfazer o ato, e MUST ficar registrada sem endereço de e-mail.
- **FR-11245**: A FR-084 da `010` MUST ser revista para admitir as duas mensagens, com a redação anterior preservada.

### A análise e o registro pela comissão

- **FR-11250**: O cartão da pessoa com renúncia à espera MUST mostrá-la como o próximo passo, antes de qualquer outra
  indicação, com data, hora e protocolo, e oferecer "Registrar a renúncia" a quem pode registrar desfecho.
- **FR-11251**: O registro MUST ser o desfecho de desistência expressa, ligado à renúncia, com fundamento derivado que cita
  data, hora e protocolo, e complemento opcional. MUST passar pela conferência do texto (FR-3993 da `125`).
- **FR-11252**: Nenhuma renúncia MUST virar desfecho sem ato da comissão, e nenhum prazo MUST produzi-lo.
- **FR-11253**: "O que fazer agora" e Minhas atividades MUST trazer "Registrar a renúncia à vaga" para quem pode registrar
  desfecho, enquanto houver renúncia à espera, com a contagem e desde quando (FR-4082 da `127`).
- **FR-11254**: A confirmação de encerrar o Edital e a de encerrar o Processo MUST avisar das renúncias à espera e dizer que,
  encerrado o Processo, elas não poderão mais ser registradas e a vaga continuará contada como ocupada, sem impedir (com a FR-6124 e a FR-6128 da `153`).
- **FR-11255**: Quem pode registrar desfecho MUST poder tornar sem efeito uma renúncia ainda não registrada, escolhendo a
  hipótese numa lista fechada e escrevendo o motivo. As hipóteses são: a pessoa não reconhece o ato; erro do sistema ou
  da comissão; decisão administrativa.
- **FR-11256**: A renúncia sem efeito MUST restabelecer as convocações como estavam, sem mudar o prazo, e MUST manter no
  histórico a renúncia, a decisão, quem decidiu e o motivo. A tela MUST lembrar do gesto de corrigir o prazo quando ele já
  tiver vencido.
- **FR-11257**: Depois do registro, a tela MUST NOT oferecer desfazer, e MUST dizer que a revisão depende de decisão
  administrativa. Nenhuma revisão MUST desfazer convocação já praticada (FR-282 da `019`).
- **FR-11258**: O registro MUST NOT convocar, avisar nem reservar a vaga à próxima pessoa. Convocá-la MUST continuar sendo
  ato próprio, conferido e registrado à parte.

### A desistência recebida pela comissão e depois do aceite

- **FR-11260**: A comissão MUST continuar podendo registrar a desistência recebida por outro meio. O formulário MUST pedir
  que o fundamento diga como e quando a pessoa se manifestou.
- **FR-11261**: No cartão com aceite ou regularização, a gestão MUST oferecer "Registrar desistência depois do aceite", que
  sucede o desfecho anterior e o preserva no histórico.
- **FR-11262**: Se já houve passagem ao setor, o registro MUST exigir ciência de que o que saiu do GPS não volta e de que o
  setor precisa ser avisado por fora dele, com a data da última passagem.
- **FR-11263**: Registrada a desistência, a pessoa MUST deixar de constar entre as aptas à formalização (FR-3669 da `117`) e
  nas duas populações do arquivo de matrícula (`031`), a dos convocados e a do resultado definitivo.
- **FR-11264**: Nenhum gesto desta feature MUST existir com o Processo em estado final, nem alcançar matrícula feita fora
  do GPS.

### Liberação

- **FR-11280**: A regra do alcance, a desistência depois do aceite na gestão e a oferta no portal MUST depender de uma chave da
  implantação, `RENUNCIA_A_VAGA`, **desligada por padrão em produção** e ligada nos outros ambientes.
- **FR-11281**: Em produção, ligar a chave MUST exigir também a referência do registro que comprova as validações marcadas com ●,
  em `RENUNCIA_A_VAGA_VALIDACAO`. Sem ela, o sistema MUST recusar subir, dizendo o que falta.
- **FR-11282**: Com a chave desligada, a desistência registrada pela comissão MUST valer como antes desta feature, só na lista em
  que foi registrada, e nenhum endereço ou gesto novo MUST aparecer.
- **FR-11283**: Desligar a chave MUST NOT desfazer nada: a renúncia já confirmada continua visível, com o comprovante, e a comissão
  MUST continuar podendo registrá-la ou torná-la sem efeito. O alcance já gravado MUST continuar valendo.

### Rastreabilidade e acesso

- **FR-11270**: A renúncia, a decisão que a torna sem efeito e o registro MUST entrar na trilha de auditoria, com quem,
  quando e o identificador do ato, sem e-mail, CPF ou nome, e MUST aparecer na trilha do Edital.
- **FR-11271**: O histórico da convocação, na gestão, MUST mostrar a renúncia, a decisão e o desfecho na ordem em que
  aconteceram.
- **FR-11272**: Registrar e tornar sem efeito MUST exigir a permissão de registrar desfecho e o escopo do Processo.
- **FR-11273**: Nenhuma publicação feita (classificação, convocados, inscrições) MUST mudar por uma renúncia.

### Experiência

- **UX-2900** *(revista em 23/12/2026)*: "Desistir desta vaga" MUST ficar no fim da página da convocação, depois do prazo e das
  pendências, dentro de um bloco recolhido, com contorno vermelho, igual ao de "Cancelar esta inscrição". Com a vaga aceita, o
  bloco MUST NOT oferecer ajuda com documentos ou prazo. *Redação anterior: "'Desistir desta vaga' MUST ficar no fim da página
  da convocação, como ação secundária, depois do prazo e das pendências."*
- **UX-2901**: O caminho MUST ter duas páginas, a das consequências e a da confirmação, e nenhuma etapa a mais. O texto MUST
  informar sem dissuadir nem pressionar.
- **UX-2902**: O texto MUST dizer "renunciar" e explicar a palavra em uma frase. O botão final MUST dizer o que faz:
  "Confirmar minha renúncia à vaga". O caminho de volta MUST vir antes dele na ordem do teclado.
- **UX-2903**: As telas MUST funcionar sem script, a 375 px sem rolagem horizontal, por teclado e por leitor de tela, com o
  erro ligado ao campo, foco na recusa e nenhuma informação dada só por cor.
- **UX-2904**: Na gestão, "Registrar a renúncia" MUST ser a ação principal do cartão, e "Tornar sem efeito", a secundária,
  com a hipótese e o motivo pedidos antes de confirmar.
- **UX-2905**: As telas MUST seguir os wireframes desta pasta na ordem e na hierarquia; o texto final é o do
  [contrato das telas](contracts/telas.md). *Em 23/12/2026, nas telas do portal, os wireframes desta pasta cedem lugar ao
  [comparativo do refinamento](../../doc/refinamento-ux-da-renuncia-2026-12-23/comparativo.html).*
- **UX-2906**: Quando a página da convocação diz a consequência de não atender no prazo, a mesma frase MUST dizer que a pessoa pode
  desistir da vaga, com o caminho para as consequências. MUST ter o peso do texto que a cerca, e MUST NOT ser botão nem vir antes
  da ação principal. Sem documento pedido, quando a página não diz a consequência, a alternativa MUST estar em "O que fazer". A quem
  não pode renunciar pelo portal, ou já aceitou vaga em outra lista do mesmo Perfil, a frase MUST NOT oferecer o caminho.
- **UX-2907**: A página da renúncia e a da convocação de quem renunciou MUST mostrar a mesma composição, de um lugar só, nesta ordem:
  a conclusão; os dados da renúncia (Perfil de Vaga, listas, protocolo, data e hora); o comprovante; o andamento; e com quem falar.
- **UX-2908**: O andamento MUST separar "Sua parte" de "Com a comissão", cada uma com o estado em palavra. A cor MUST NOT ser o único
  sinal. MUST NOT dizer que a comissão já viu a renúncia nem prometer o registro (FR-11235).
- **UX-2909**: Tela, acompanhamento, recibo e comprovante MUST usar os mesmos nomes: a pessoa **confirma** a renúncia, a comissão a
  **registra**, e a vaga é identificada por "Perfil de Vaga".
- **UX-2910**: Se o servidor de correio não aceitou o recibo, a página MUST dizer que ele não saiu e apontar o comprovante. Pedido
  outro código, a página MUST dizer que ele foi enviado.

### Key Entities

- **Renúncia à vaga**: o ato da pessoa. Não muda nem se exclui. A situação (à espera, registrada, sem efeito) se lê dos
  registros que vêm depois.
- **Decisão que torna a renúncia sem efeito**: o ato excepcional da comissão, um por renúncia, com hipótese e motivo.
- **Desfecho de desistência expressa**: já existe. Passa a poder citar a renúncia que o motivou e a alcançar o Perfil.

---

## Pendências de validação institucional

**Nada nesta seção é interpretação jurídica confirmada.** São perguntas a quem tem competência para responder. Nenhuma
bloqueia a implementação; as marcadas com ● devem ser respondidas antes do uso em Edital real, e é a chave da FR-11280 que o
garante.

| | Pergunta | O que esta spec assume até a resposta | Quem responde |
|---|---|---|---|
| ● **PN-1** | A renúncia pode ser definitiva para a pessoa desde a confirmação? A Lei nº 9.784/1999, art. 51, trata de desistência e renúncia por manifestação escrita, e não diz se são irrevogáveis | Sim, com a comissão podendo torná-la sem efeito em caso excepcional | Procuradoria |
| ● **PN-2** | O código por e-mail basta como assinatura deste ato? O Decreto nº 10.543/2020 define níveis de assinatura e não cita renúncia a vaga | Sim, como no cancelamento da inscrição | Procuradoria e TI |
| ● **PN-3** | Quem é menor de idade pode renunciar pelo portal, e com que participação de responsável? | O portal não oferece | Procuradoria |
| ● **PN-4** | O alcance em todas as listas do curso é compatível com as normas de reserva? Os Editais 28, 35 e 57/2026 falam em desistir "de realizar o curso", num item sobre vaga reservada | Sim, por decisão do usuário | Cefor e pós-graduação |
| **PN-5** | A passagem ao setor depois do aceite é o limite certo entre o processo seletivo e a gestão acadêmica? | Sim, para o portal | Cefor e registro acadêmico |
| ● **PN-6** | Os próximos Editais devem dizer como renunciar, por qual canal e com que efeito? Nenhum dos lidos diz | A funcionalidade não depende do texto, mas ele é recomendado | Cefor |
| **PN-7** | Como se cumpre uma decisão que reverta renúncia **já registrada**? | Fora do GPS, sem desfazer convocação feita. Se o caso ocorrer, pede spec própria | Cefor e Procuradoria |

---

## Emendas a outras specs

| Spec | O que muda |
|---|---|
| `156` | A desistência pelo portal (FR-6418 a FR-6427, FR-6443, FR-6444, UX-622, SC-2123, SC-2124 e SC-2130) é substituída por esta. A 6ª e a 7ª decisões são revistas. As tarefas da US5 e da US6 saem da `156`. O resto dela segue |
| `010` | FR-084: décima e décima primeira situações de mensagem |
| `016` | FR-263: a desistência que alcança o Perfil torna obsoletas as apurações das outras listas |
| `019` | FR-275 e FR-279: o próximo da fila exclui quem desistiu por outra lista do mesmo Perfil |
| `050` | FR-878: o lote deixa de fora quem tem renúncia à espera |
| `115` | FR-3578: a renúncia encerra os envios da chamada |
| `029` | FR-373: o envio e a atualização do Requerimento da chamada se recusam com renúncia válida |
| `031` | FR-435: as duas populações deixam de fora quem desistiu ou renunciou |
| `134` | FR-4606: quem renunciou não recebe aviso de pendência |
| `178` | FR-8150: o comprovante da renúncia é o décimo sexto tipo de PDF/A |

As emendas à `156` estão escritas nela desde já, porque revogam decisão. As demais se escrevem na implementação, com a
redação anterior preservada.

O [estudo da concorrência concomitante](../../doc/estudo-concorrencia-concomitante-2026-11-07.md) tem a pergunta QC1
respondida por esta spec. As outras continuam abertas.

---

## Fora do escopo

- Renúncia antes da convocação e desistência de todo o processo seletivo de uma vez.
- Alcance entre listas do não atendimento, da inércia e do indeferimento (QC2 a QC4 do estudo).
- Preferência entre a vaga da ampla e a da reservada, e troca de uma pela outra (QC6 e QC7).
- Gesto para reverter renúncia já registrada (PN-7).
- Assinatura Gov.br, e participação de responsável legal pelo portal.
- Tela para a inércia depois do aceite, que a `152` registrou.
- Aviso por e-mail do desfecho, que continua na `156`.
- Trancamento ou cancelamento de matrícula, que são da gestão acadêmica.

---

## Success Criteria *(mandatory)*

- **SC-5000**: Nenhuma inscrição com desistência expressa registrada depois desta feature volta a ser convocada no mesmo
  Perfil, em 100% dos casos de teste, em qualquer lista e por qualquer caminho de convocação.
- **SC-5001**: Em 100% dos casos, as outras inscrições da pessoa ficam idênticas antes e depois da renúncia e do registro.
- **SC-5002**: Nenhuma renúncia é gravada sem código, declaração e botão; e nenhuma repetição ou concorrência grava duas.
- **SC-5003**: Nenhum registro de renúncia produz convocação nem mensagem a outra pessoa.
- **SC-5004**: Toda renúncia tem uma das quatro situações da FR-11235, nunca duas, e toda registrada é citada por ao menos um
  desfecho.
- **SC-5005**: Todos os testes do cancelamento da inscrição passam sem alteração depois de o mecanismo ser compartilhado.
- **SC-5006**: Num teste com pelo menos cinco pessoas que não conhecem o sistema, ao menos quatro dizem, antes de confirmar,
  que não poderão voltar atrás e o que acontece com as outras inscrições.
- **SC-5007**: Todas as telas novas passam por teclado, leitor de tela e 375 px, sem rolagem horizontal.
- **SC-5008**: Em 100% dos casos de teste, o registro de uma desistência não faz nenhuma outra pessoa entrar nem sair de vaga,
  em nenhuma lista.
- **SC-5009**: O comprovante da mesma renúncia, gerado em momentos diferentes, é o mesmo arquivo.
- **SC-5010**: Com a configuração de produção e sem a referência das validações, nenhuma renúncia pode ser confirmada e nenhuma
  desistência alcança outra lista.

---

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim. Quem registra desfecho passa a registrar a renúncia recebida pelo portal, ou
   a torná-la sem efeito.
2. **Gera pendência para Minhas atividades?** Sim: "Registrar a renúncia à vaga", da natureza `convocacao`, com linha nova na
   matriz de cobertura.
3. **Altera um fluxo existente?** Sim. A desistência registrada pela comissão passa a valer para todas as listas do curso, o
   cartão ganha um passo, e o cartão com aceite ganha um gesto.
4. **Muda tutorial ou ajuda contextual?** Sim. O Guia do GPS e o "Entenda o ato" que tratam do desfecho da convocação são
   conferidos na entrega.
5. **Pede procedimento novo?** Sim, três: levar as perguntas PN à Procuradoria e ao Cefor; avisar o setor quando alguém
   desistir depois da passagem; e rodar o inventário das desistências anteriores na implantação.

---

## Assumptions

- "Mesmo curso" é o Perfil do Edital, e não o nome do curso: dois polos em Perfis diferentes são duas vagas.
- O portal já mostra à pessoa toda convocação que existe para ela; a renúncia segue a mesma visibilidade.
- A credencial principal é a que recebe códigos, como na `190`.
- A data de nascimento da inscrição é a declarada pela pessoa no envio.
- O sistema não sabe se a matrícula foi feita. Sabe só quando gerou o pacote ou o arquivo.
