# Especificação da funcionalidade — Publicação do resultado da Etapa de Avaliação

**Criada em** 2026-11-25  
**Estado** Implementação em validação; revisão do regime da publicação própria em 11/12/2026;
revisão da associação dos Eventos em 16/12/2026  
**Origem** Auditoria do fluxo de avaliação e decisões acordadas sobre as entrevistas PPI e PcD.

A faixa desta spec começa em FR-8700 e SC-3020, reservada após o espaço da spec 184.

**Revisão de 11/12/2026.** A análise do PR #598 mostrou que a declaração aparecia em toda Etapa
e que os quatro vínculos com o Cronograma eram escolhidos à mão entre quaisquer Eventos, com a
ordem como única conferência. Também mostrou que uma Retificação podia mudar o regime da Etapa
depois de o resultado dela ter sido divulgado de outro modo. O usuário decidiu: a opção aparece
só nas Etapas admitidas; o GPS cria os Eventos vinculados à Etapa e quem elabora define os
períodos; a Retificação não muda o regime quando já há ato dependente; os Editais existentes
ficam como estão. A revisão altera a FR-8700 e a FR-8701 e acrescenta da FR-8711 à FR-8714 e os
SC-3026 e SC-3027. As decisões de desenho estão na [pesquisa](research.md), da D-001 à D-005.

**Revisão de 16/12/2026.** Uma auditoria sobre um Edital em elaboração no Cefor
([relatório](../../doc/auditoria-publicacoes-da-etapa-e-cronograma-2026-12-16.md)) mostrou que a
publicação própria duplicava o Cronograma. O passo Cronograma vem antes das Etapas, e quem elabora
já tinha cadastrado a convocação, a preliminar, o recurso e a definitiva; o GPS criava outros
quatro Eventos, no fim da tabela. No caso reproduzido, 7 Eventos viraram 11. O modelo continua
certo — a marca da Etapa e do papel no Evento (D-001) é a associação explícita —; o que muda é
**quem escolhe o Evento**. O usuário decidiu: quem elabora adota um Evento do Cronograma para cada
papel, ou cria um pela própria Etapa, como o passo Inscrição já faz com o período de inscrições;
declarar Não, remover a Etapa ou trocar o Evento desvincula e nunca exclui; a Retificação oferece a
mesma escolha; o prazo de recurso ganha grupo próprio e orientação permanente sobre o fluxo de
recursos; os quatro papéis continuam obrigatórios na publicação, e o rascunho incompleto continua
gravável; uma Etapa por Evento. A revisão altera a FR-8700, a FR-8711, a FR-8712 e a FR-8713,
acrescenta da FR-8717 à FR-8721, reescreve o SC-3026 e acrescenta do SC-3029 ao SC-3031. As
decisões estão na [pesquisa](research.md), da D-009 à D-016; a redação anterior dos quatro
requisitos alterados está registrada na D-009.

O GPS já consolida decisões de verificação por modalidade e distingue a retirada da reserva da
eliminação do certame. Hoje, a publicação de resultado depende de um ato de ordenação de um
marco. A homologação de inscrições, por sua vez, abrange todas as inscrições. A equipe precisa
publicar o desfecho da entrevista no momento previsto para a própria Etapa, inclusive quando ela
é não classificatória.

## Cenários de uso e testes

### História 1 — Prever os atos no Edital e convocar para a verificação (P1)

Quem elabora configura a Etapa de verificação para as modalidades previstas no Edital, habilita a
publicação própria e confere no Cronograma as datas de convocação, entrevistas, resultado
preliminar, recurso e resultado definitivo. Antes das entrevistas, a equipe publica a lista de
convocados e o candidato encontra as orientações.

**Teste independente** — Compor e publicar um Edital com uma Etapa PPI e outra PcD. Publicar a
convocação de PPI e consultar a lista a partir da página pública.

1. **Dada** uma Etapa em elaboração, **quando** a pessoa seleciona **Sim** em **Publicações
   próprias da etapa**, **então** a declaração aparece na revisão e no Edital
   publicado com o cronograma da Etapa.
2. **Dadas** as duas Etapas, **quando** sai a convocação de PPI, **então** a lista identifica a
   Etapa e as inscrições convocadas para ela e informa onde consultar horário e orientações.
3. **Dado** um Edital anterior à funcionalidade, **quando** a equipe opera suas Etapas,
   **então** o fluxo de publicação existente segue disponível.
4. **Dada** uma Etapa pontuada, ou uma que alcança todas as inscrições, **quando** a pessoa a
   compõe, **então** a opção **Publicações próprias da etapa** não aparece.
5. **Dada** uma Etapa decisória restrita por modalidade e um Cronograma que já tem a convocação,
   o resultado preliminar, o prazo de recurso e o resultado definitivo, **quando** a pessoa
   seleciona **Sim** e escolhe esses Eventos, **então** eles passam a ser os da Etapa, sem data
   redigitada e sem nenhum Evento novo no Cronograma. *(Revisado em 16/12/2026.)*
6. **Dado** um Edital publicado cuja Etapa já teve resultado divulgado pela publicação de um
   marco, **quando** uma Retificação tenta ligar ou desligar a publicação própria dela,
   **então** o GPS recusa a Retificação e nomeia o ato que a impede.
7. **Dado** um Cronograma sem o Evento de um dos papéis, **quando** a pessoa escolhe **Novo
   Evento** e informa o período, **então** o Evento nasce no Cronograma, na posição da data dele,
   já associado à Etapa. *(16/12/2026.)*
8. **Dada** uma Etapa com **Sim** e Eventos associados, **quando** a pessoa declara **Não**,
   troca o Evento de um papel ou remove a Etapa, **então** os Eventos deixam de ser da Etapa,
   continuam no Cronograma, e a tela diz quais são e onde removê-los. *(16/12/2026.)*

### História 2 — Publicar a decisão preliminar e abrir o recurso (P1)

A comissão conclui as entrevistas. O Publicador confere a prévia e publica o resultado preliminar.
Uma candidata que segue apenas na ampla concorrência consulta o próprio desfecho e o prazo
para recorrer pelo acompanhamento da inscrição.

**Teste independente** — Partir de uma Etapa não classificatória com convocação publicada e
resultados consolidados. Publicar a preliminar e conferir a lista pública e o acesso ao recurso.

1. **Dada** uma inscrição com retirada da reserva, **quando** a preliminar é publicada,
   **então** a lista informa que a inscrição segue apenas na ampla concorrência, sem nota ou
   posição produzida pela verificação.
2. **Dado** um resultado consolidado para a candidata, **quando** sai a preliminar,
   **então** ela pode consultar seu desfecho, o prazo e o caminho para recorrer da Etapa.
3. **Dada** uma inscrição convocada ainda sem desfecho consolidado, **quando** o Publicador
   tenta publicar a preliminar, **então** o GPS impede o ato e indica a pendência.

### História 3 — Comunicar cada decisão e publicar uma lista definitiva por Etapa (P1)

Quem julga registra a decisão de cada recurso, que fica disponível à pessoa interessada.
Encerrada a fase recursal, o Publicador publica a lista definitiva da Etapa, incluindo cada
resultado alterado por recurso e cada resultado mantido.

**Teste independente** — Usar uma preliminar com uma retirada da reserva, uma manutenção e um
recurso deferido que restaure a reserva. Confirmar o desfecho individual e a lista definitiva.

1. **Dado** um recurso julgado, **quando** o candidato consulta sua inscrição,
   **então** encontra a decisão individual. A lista pública vigente segue sendo a preliminar
   até a publicação da definitiva.
2. **Dado** um prazo aberto, um julgamento pendente ou uma reavaliação determinada ainda em curso,
   **quando** o Publicador tenta publicar a definitiva, **então** o GPS impede o ato e informa
   a pendência.
3. **Dada** uma Etapa PPI com a fase recursal concluída e uma Etapa PcD ainda com recursos
   pendentes, **quando** são conferidas as duas publicações, **então** PPI pode ter sua definitiva
   e PcD continua aguardando a própria fase recursal.
4. **Dada** a definitiva publicada com a reserva restaurada por recurso, **quando** são realizadas
   novas classificações e convocações que dependem desse desfecho, **então** elas usam a reserva
   restaurada. A preliminar e os atos anteriores seguem consultáveis com o conteúdo original.

### Casos de borda

- **Ausência na entrevista** — Aplicar o efeito previsto para a ausência no Edital e apresentar
  o desfecho correspondente na lista.
- **Prazo encerrado sem recurso** — Permitir a definitiva com todos os desfechos da preliminar.
- **Publicação atrasada** — A preliminar deve abrir um prazo efetivo. O candidato deve ver
  a data aplicável quando consultar o resultado.
- **Resultado alterado entre a prévia e a confirmação** — Exigir nova conferência. Confirmações
  repetidas ou simultâneas do mesmo ato devem produzir uma única publicação.
- **Etapa que deixa de ser admitida** — Trocar a forma para pontuada, ou o alcance para todas
  as inscrições, faz a composição descartar a declaração e desvincular os Eventos, que continuam
  no Cronograma. *(Revisado em 16/12/2026; antes, os Eventos eram removidos.)*
- **Evento vinculado no Cronograma** — Ele aparece no Cronograma com a Etapa e o papel. As datas
  e o local se editam ali; o vínculo se troca no cartão da Etapa, e a remoção isolada não é
  oferecida nem aceita enquanto ele estiver associado. *(Revisado em 16/12/2026.)*
- **Mesmo Evento em dois papéis** — Recusado, ao lado do segundo seletor: um Evento cumpre um
  papel de uma Etapa só. *(16/12/2026.)*
- **Rascunho com Eventos duplicados de antes da revisão** — Nada se funde, exclui ou desvincula
  sozinho. O cartão mostra os Eventos associados; quem elabora troca cada papel pelo Evento que
  cadastrou e remove o anterior no Cronograma. *(16/12/2026.)*
- **Uma Etapa de "análise de recurso"** — O GPS não a recusa nem a reconhece pelo nome. A
  orientação junto ao prazo de recurso diz que os recursos já são recebidos e julgados pelo fluxo
  de recursos. *(16/12/2026.)*
- **Duas Etapas decisórias restritas na mesma Modalidade** — Legítimas (por exemplo, análise
  documental seguida de entrevista). Cada uma associa os próprios Eventos. *(16/12/2026.)*
- **Correção de lista já publicada** — Publicar ato sucessor motivado, mantendo o ato e o
  documento anteriores acessíveis.

## Requisitos

### Requisitos funcionais

- **FR-8700** — A composição da Etapa deve oferecer **Publicações próprias da etapa**,
  com **Sim** e **Não** e padrão **Não**, **somente nas Etapas admitidas**: decisórias e
  restritas por modalidade. Nas demais a opção não aparece; a composição descarta a declaração
  que chegar delas, e nenhum outro canal a grava. O valor é independente do caráter
  classificatório. Etapas anteriores à funcionalidade devem ser lidas como **Não**.
  *(Revisada em 11/12/2026; rótulo revisto em 16/12/2026: convocação não é resultado.)*
- **FR-8701** — A revisão e o Edital publicado devem mostrar a previsão dos atos da Etapa, com
  os períodos dos Eventos vinculados a ela pela FR-8711, incluindo o de recurso. A alteração
  dessa previsão após publicação do Edital exige Retificação. Cada ato deve citar a versão
  normativa que o rege. *(Revisada em 11/12/2026.)*
- **FR-8702** — A equipe autorizada deve poder publicar, antes da realização da verificação,
  a lista das inscrições convocadas para aquela Etapa, com as orientações de comparecimento
  ou indicação de onde consultá-las. A seleção deve respeitar o alcance e as regras do Edital.
- **FR-8703** — Após a conclusão da verificação, o Publicador da unidade deve poder publicar a
  preliminar a partir dos resultados consolidados das inscrições convocadas. A lista deve
  identificar Etapa, Perfil, inscrições e desfechos. Pendência de resultado impede o ato.
- **FR-8704** — A lista de verificação deve distinguir manutenção da reserva, retirada com
  continuidade na ampla e eliminação quando prevista e aplicada. A retirada preserva a
  modalidade originalmente declarada na inscrição para fins de histórico. A publicação
  da verificação deve prescindir de ato de ordenação.
- **FR-8705** — A publicação preliminar deve abrir o prazo de recurso da Etapa. O candidato
  deve encontrar no acompanhamento seu desfecho, o prazo efetivo e o acesso ao recurso.
  A publicação posterior de marco classificatório deve reconhecer a fase recursal da Etapa
  e preservar o prazo já aberto para aquele desfecho.
- **FR-8706** — Cada decisão registrada em recurso deve ser comunicada individualmente pelo
  acompanhamento da inscrição, com indicação de reavaliação quando determinada. O acesso
  individual exige autorização para consultar a inscrição.
- **FR-8707** — O Publicador da unidade deve poder publicar uma definitiva por Etapa depois de
  encerrado o prazo e concluídos todos os julgamentos e reavaliações. A lista deve incluir
  todos os desfechos vigentes das inscrições convocadas, inclusive os mantidos. Uma correção
  posterior segue por ato sucessor.
- **FR-8708** — A definitiva vigente da Etapa deve ser referência para novas classificações
  e convocações que dependam do desfecho da reserva. Enquanto ela estiver pendente, o GPS deve
  impedir a conclusão desses atos dependentes e informar qual Etapa aguarda publicação.
- **FR-8709** — Cada publicação deve exigir prévia com origem, alcance e conteúdo, confirmação
  explícita, verificação de vigência e autorização no escopo. O ato deve registrar operador,
  autoridade signatária, momento, versão do Edital e documento oficial imutável. A página
  pública deve oferecer o ato vigente e seu histórico.
- **FR-8710** — As listas públicas devem usar o protocolo para identificar a inscrição,
  com os dados mínimos para comunicar o ato. Pareceres, motivos individuais, laudos,
  condições de deficiência e documentos comprobatórios devem ficar fora das listas públicas
  e disponíveis apenas por acesso autorizado, conforme a finalidade da consulta.
- **FR-8711** — Ao declarar **Sim**, quem elabora associa a cada papel da publicação própria —
  convocação para a verificação, resultado preliminar, prazo de recurso e resultado definitivo —
  um Evento do Cronograma do mesmo Edital, adotando um existente ou criando um novo pela própria
  Etapa. A associação é a marca da Etapa e do papel no Evento (D-001). O GPS não deduz o papel do
  tipo, da descrição ou da data, nem cria Evento que quem elabora não pediu. Um Evento cumpre um
  papel de uma Etapa só, e uma Etapa tem um Evento por papel. Os Eventos oferecidos são os do
  Cronograma em ordem cronológica, menos os que já cumprem outra função estrutural: o período de
  inscrições, o Evento de execução de qualquer Etapa e o Evento associado a outra Etapa ou a outro
  papel. Essas exclusões são conferidas também na gravação, por qualquer canal.
  *(Revisada em 16/12/2026.)*
- **FR-8712** — Enquanto a Etapa declarar **Sim**, a associação não se retira pelo Cronograma:
  a remoção isolada do Evento associado é recusada, com a indicação de onde trocá-lo. Declarar
  **Não**, deixar de ser admitida, remover a Etapa ou trocar o Evento de um papel retira a marca e
  mantém o Evento no Cronograma, adotado ou criado, e a tela nomeia os Eventos que ficaram sem
  vínculo e onde removê-los. Evento associado a Etapa inexistente, ou a Etapa com **Não**, deve ser
  recusado. *(Revisada em 16/12/2026.)*
- **FR-8713** — A Retificação não pode mudar o regime de publicação da Etapa — ligar ou
  desligar a publicação própria, ou trocar o Evento associado a um papel — quando já existir ato
  que dependa do regime vigente: a publicação do resultado de um marco que leia a Etapa, uma ordem
  de classificação emitida ou uma relação de habilitados publicada para marco que a leia, um
  recurso interposto contra resultado da Etapa, uma publicação das inscrições da Etapa ou uma
  publicação própria da Etapa. A recusa deve nomear o ato que a impede, na gravação e na
  publicação da Retificação. Sem ato dependente, a Retificação oferece a mesma escolha da
  FR-8711 — adotar ou criar —, e desligar desvincula como na FR-8712. Com ato dependente, só as
  datas dos Eventos associados se retificam. *(Revisada em 16/12/2026.)*
- **FR-8714** — Editais já publicados e rascunhos existentes devem permanecer como estão:
  nenhum conteúdo publicado é reescrito, a ausência da declaração continua lida como **Não**, e
  nenhum Evento existente passa a ser vinculado a uma Etapa sem ato de quem elabora.
- **FR-8715** — O mapa do Edital deve tratar a Etapa com publicação própria como Etapa de que o
  GPS depende: ela entra na fase de Avaliação, com distribuir, avaliar e consolidar, e não é
  apresentada como "sem efeito no GPS". Quem publica resultado deve ver, como providência, a
  publicação da preliminar quando ela puder sair, e a da definitiva, em espera enquanto o prazo de
  recurso correr ou houver recurso ou reavaliação por concluir, com a data ou a razão. A
  providência leva à tela de publicação da Etapa e repete a recusa dela. *(Acrescentado em
  11/12/2026, depois do teste pela tela.)* Enquanto a agenda que convoca para a Etapa não estiver
  configurada, quem conduz deve ver, como providência, montá-la, porque sem ela o resultado não se
  publica. *(Acrescentado em 27/12/2026, depois da simulação do Edital com cotas.)*
- **FR-8716** — A preliminar corrigida não deve reabrir o prazo de recurso para todas as
  inscrições: o prazo de cada uma é o da primeira preliminar que publicou o resultado dela. O
  documento, a página pública e a prévia da correção dizem a quem o prazo se aplica.
  *(Decisão do usuário em 11/12/2026, D-008.)*
- **FR-8717** — A associação de cada papel deve mostrar o período do Evento escolhido, só para
  leitura e sem repeti-lo fora do seletor, e oferecer **Salvar e editar o cronograma**, que grava o
  que foi preenchido no passo antes de abrir o Cronograma. O rascunho com **Sim** e papel sem
  Evento é gravável; o papel que falta aparece como aviso ao lado do seletor dele, e a publicação
  o recusa. A ordem fora do lugar aparece como aviso no cartão, nomeando os períodos que a violam,
  e continua impedindo a publicação. *(16/12/2026.)*
- **FR-8718** — O cartão deve seguir a sequência dos atos: Evento de execução, convocação,
  resultado preliminar, o prazo de recurso num grupo próprio de **Recursos administrativos** e o
  resultado definitivo. Junto ao prazo de recurso, uma orientação permanente e discreta diz que os
  recursos contra o resultado preliminar desta Etapa são recebidos e julgados pelo fluxo de
  recursos do GPS, sem Etapa de avaliação adicional. A orientação não bloqueia nada, não decorre
  do nome da Etapa e não se repete na revisão do Edital. *(16/12/2026.)*
- **FR-8719** — Na composição, o Evento criado pela Etapa deve entrar no Cronograma na posição da
  data de início dele: antes do primeiro Evento que começa depois, sem mover os demais entre si. A
  ordem manual que quem elabora deu ao Cronograma se preserva. Na Retificação, ele entra no fim,
  como todo Evento acrescentado, porque a posição dos Eventos publicados não se retifica.
  *(16/12/2026.)*
- **FR-8720** — O rascunho que já tem Eventos associados não muda sozinho: nada se funde, se
  exclui, se desvincula ou se corrige por correspondência de nome, descrição ou data. O cartão mostra
  os Eventos associados, permite trocá-los por outro existente e diz que o anterior continua no
  Cronograma para ser removido lá. Editais publicados não são reescritos (FR-8714).
  *(16/12/2026.)*
- **FR-8721** — Escolher **Novo Evento** exige o início do período; a falta é recusada ao lado do
  campo, e a tela reexibe o que foi escolhido. O término do prazo de recurso, novo ou adotado, é
  conferido pela ordem da FR-8717. O
  mesmo Evento escolhido para dois papéis, um Evento inexistente ou de outro Edital, e um Evento
  excluído pela FR-8711 são recusados na gravação, ao lado do seletor, independentemente da tela.
  *(16/12/2026.)*

### Entidades principais

- **Etapa de Avaliação** — Define alcance, forma de conclusão, efeitos do desfecho e previsão de
  publicação própria.
- **Evento associado à Etapa** — Evento do Cronograma que cumpre um papel da publicação própria
  de uma Etapa, adotado por quem elabora ou criado pela própria Etapa. Leva a Etapa e o papel; o
  período se edita no Cronograma. Perder a associação não o exclui. "Associado" e "vinculado",
  nos requisitos de 11/12, nomeiam a mesma marca. *(Revisado em 16/12/2026.)*
- **Convocação para verificação** — Ato que identifica as inscrições chamadas para a Etapa e
  as orientações de comparecimento.
- **Resultado da Etapa** — Desfecho consolidado da inscrição, com as sucessões decorrentes de
  recurso ou reavaliação.
- **Publicação do resultado da Etapa** — Ato preliminar, definitivo ou sucessor. Identifica a
  Etapa, o conteúdo divulgado, a autoria, a versão normativa e o momento da publicação.
- **Recurso da Etapa** — Contestação individual do desfecho divulgado e registro da sua decisão.

## Critérios de sucesso

- **SC-3020** — Em um Edital com verificação não classificatória, a equipe realiza pela
  interface os três atos previstos e encontra cada um na página pública da seleção.
- **SC-3021** — Todas as inscrições convocadas da Etapa com desfecho consolidado aparecem na
  preliminar completa e na definitiva. Zero inscrições fora do recorte aparecem nas listas.
- **SC-3022** — Em cenários com prazo aberto, recurso pendente ou reavaliação pendente, zero
  definitivas são publicadas. Com a fase concluída, é possível publicar inclusive sem recursos.
- **SC-3023** — No cenário com PPI e PcD, 100% das decisões de recurso são consultáveis
  individualmente e a definitiva de uma Etapa pode sair enquanto a outra aguarda.
- **SC-3024** — A equipe demonstra um recurso que restaura a reserva, uma lista definitiva
  com a mudança, um ato posterior que a aplica e a consulta à preliminar original.
- **SC-3025** — A conferência das listas públicas de teste encontra zero pareceres, motivos
  individuais, laudos ou documentos comprobatórios e zero atos publicados por pessoa sem
  a autorização exigida.
- **SC-3026** — Na composição, por qualquer canal, zero Etapas fora do recorte admitido gravam
  **Sim**, e 100% das Etapas publicadas com **Sim** têm exatamente quatro Eventos associados, um
  por papel. No caso de referência, com os sete Eventos cadastrados antes das Etapas, a composição
  termina com sete Eventos. *(Revisado em 16/12/2026.)*
- **SC-3027** — Em cenários com cada um dos atos dependentes da FR-8713, 100% das Retificações
  que mudam o regime da Etapa são recusadas com o nome do ato; sem ato dependente, a mudança é
  aceita e os Eventos vinculados acompanham o regime.

- **SC-3028** — No Edital com publicação própria, a presidência encontra a avaliação da Etapa
  em "O que fazer agora", e quem publica encontra a preliminar e a definitiva no mesmo lugar, sem
  passar por outra tela; nenhuma Etapa com publicação própria aparece como "sem efeito no GPS".
- **SC-3029** — Em nenhum cenário de teste a mudança de regime, a troca de Evento ou a remoção da
  Etapa exclui um Evento do Cronograma, na composição ou na Retificação. *(16/12/2026.)*
- **SC-3030** — Quem elabora associa os quatro papéis a Eventos existentes sem digitar data
  nenhuma, e o bloco da publicação própria com os quatro adotados ocupa menos altura que o de oito
  campos de data que ele substitui, a 1280 px e a 375 px. *(16/12/2026.)*
- **SC-3031** — As mesmas escolhas — adotar, criar, trocar e desligar — produzem as mesmas marcas
  na composição e na Retificação, e a Retificação com ato dependente continua recusada em 100%
  dos casos da FR-8713. *(16/12/2026.)*

## Premissas e limites

- O primeiro recorte abrange verificações decisórias restritas por modalidade, como PPI e
  PcD. O alcance e os efeitos da decisão ou da ausência seguem o que foi publicado no Edital.
- O protocolo é o identificador público proposto para minimizar a exposição. A decisão
  individual é comunicada no acompanhamento autenticado. Como a homologação das inscrições
  publica protocolo e nome, a lista da Etapa expõe o desfecho de quem pode ser identificado; a
  manutenção dessa lista, com os desfechos negativos, é decisão registrada (D-007). Outros canais de aviso podem ser
  avaliados no planejamento conforme os mecanismos já disponíveis.
- A publicação de agenda da Etapa é a referência a examinar no planejamento do ato anterior
  à entrevista. A convocação para ocupar uma vaga é um ato posterior e tem finalidade própria.
- O fluxo preserva a apuração de notas, posições, desempates e ocupação de vagas e as
  permissões já exigidas para avaliar e julgar. A classificação pode prosseguir nos recortes
  que independem da definitiva da verificação.
- **Questão em aberto, registrada em 11/12/2026** — Se toda verificação restrita por modalidade
  deve ter publicação e recurso próprios, sem opção de **Não**. O usuário registrou que ocorrer
  depois da classificação não significa dispensar publicação e recurso próprios. A
  obrigatoriedade fica para decisão posterior; até lá, a opção permanece nas Etapas admitidas.
  Em 16/12/2026 o usuário manteve **Sim** e **Não**, e os quatro papéis obrigatórios na publicação,
  salvo cenário concreto que justifique rever (D-015).
- **Uma Etapa por Evento (16/12/2026)** — Um Evento não serve a duas Etapas, nem uma publicação
  consolida duas Etapas. A investigação não encontrou Edital com duas verificações de procedimentos
  próprios que dividam os quatro atos; os casos reais de linha compartilhada cabem numa Etapa
  restrita a várias Modalidades (D-012). Se a demanda aparecer no uso, é ampliação de domínio.
- **Sem aviso por heurística (16/12/2026)** — Duas Etapas decisórias restritas na mesma
  Modalidade, em sequência, não disparam aviso de "análise de recurso": o sinal aparece em casos
  legítimos, como análise documental seguida de entrevista (D-011).
- Referências do fluxo atual: [alcance por modalidade](../163-alcance-da-etapa-por-modalidade/spec.md),
  [efeito do desfecho](../164-efeito-do-desfecho-por-lista/spec.md),
  [deliberação](../165-regras-de-deliberacao/spec.md) e
  [agendamento da Etapa](../167-agendamento-da-etapa/spec.md).
