# Feature Specification: Comunicados do Edital

**Feature Branch**: `claude/spec-comunicados-do-edital-9160c3`, sobre o commit da auditoria (`e53f4b49`),
que está sobre a `main` em `c10ce4bb`

**Created**: 2026-12-16

**Status**: Especificada a partir da auditoria de 16/12 e das decisões do responsável pelo produto
registradas nela. Das duas decisões de governança (§ *Decisões de governança*), a G-1 foi **aprovada
pelo usuário em 16/12/2026**; a G-2 continua aberta, e o risco dela foi **aceito por escrito pelo
usuário em 17/12/2026**, o que cumpre a L-2 sem decidi-la. A L-1 se cumpriu com a spec 194, e a
funcionalidade foi **liberada em produção em 17/12/2026** ([`doc/liberacao-dos-comunicados-2026-12-16.md`](../../doc/liberacao-dos-comunicados-2026-12-16.md)).

**Input**: a auditoria
[`doc/auditoria-comunicados-2026-12-16.md`](../../doc/auditoria-comunicados-2026-12-16.md), cuja
seção *"Decisões do responsável pelo produto, de 16/12/2026"* prevalece sobre o resto do relatório.

> **Faixa de identificadores.** Esta spec abre em **FR-9400**, **SC-3200** e **UX-1200**. O teto foi
> medido em 16/12/2026: na `main` (`c10ce4bb`), o requisito nove mil duzentos e trinta, o critério três
> mil cento e sessenta e seis e a diretriz mil cento e cinquenta e três, todos da `190`; no PR #610 (a
> `191`, aberto), o requisito nove mil trezentos e quarenta e oito, o critério três mil cento e setenta e
> seis e a diretriz mil cento e sessenta e três. Nenhuma worktree desta máquina tinha pasta acima da
> `190`. A faixa começa numa centena redonda acima do teto, para não colidir com ampliação da `191`. As
> decisões começam em `D-001`.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela
> feature ("a FR-1242 da `066`"). Uma decisão de outra feature é citada pelo assunto e pela feature,
> nunca pelo número. Os identificadores `Q-COM-` e `COM-` são da auditoria; `G-` (decisão de
> governança pendente) e `L-` (condição de liberação) são desta spec.

---

## Por que esta feature existe

O GPS não tem publicação informativa. Tudo o que vai para "Edital e documentos" é Edital, Retificação,
Anexo ou ato de execução com efeito. Os Editais do Cefor publicam, além disso, **comunicados**: aula
inaugural, início das aulas, acesso ao AVA, indisponibilidade de sistema. Hoje eles ficam no Google
Drive, fora do acervo, quase sempre sem data e sem trilha. A matriz de 15/10 já registrava a lacuna
(ED-32), e a `020` a deixou expressamente fora.

A auditoria leu 21 comunicados reais de oito Editais. **Só 6 são informativos.** Oito fazem papel de
Retificação (prorrogam inscrições, mudam cronograma, criam condição de matrícula) e sete registram ação
operacional que o sistema de origem não executava (suspensão, dispensa de sorteio, prazo de recurso
reaberto). No Cefor, o comunicado é hoje o principal veículo de **alteração informal** do certame.

Por isso esta feature tem duas metades, e as duas são o produto:

- **a capacidade**: quem conduz o Edital escreve, confere e publica um comunicado em minutos, num
  documento institucional composto pelo GPS, e o candidato o lê na página da seleção, inclusive no
  celular e com os links clicáveis;
- **a fronteira**: o comunicado é **declarativo**. Ele não produz efeito sobre nada no GPS, e a tela,
  o documento e a declaração de quem publica dizem isso antes do ato. A fronteira não depende de
  interpretar o texto, o que a decisão de 16/12 veda.

O molde é o da Prorrogação da validade da `187`: ato próprio do Edital, append-only, com documento
PDF/A composto pelo GPS, Autoridade Signatária e unidade congeladas, e número sequencial por Edital.
Nada na cadeia normativa (Edital, Retificação, versão consolidada) muda, e não se cria abstração
genérica de publicações.

---

## Clarifications

### Session 2026-12-16 — decisões do responsável pelo produto (não se reabrem aqui)

Registradas na auditoria, na seção que prevalece. Resumo do que esta spec incorpora:

- Q: Conceito (Q-COM-1)? → A: **Publicação informativa vinculada ao Edital**, com a regra de efeito
  nulo explícita, no precedente da FR-1242 da `066`. A spec distingue **ausência de efeito no sistema**
  (garantida por construção e por guardião) de **inadequação de conteúdo** (sustentada por orientação,
  declaração e transparência) (FR-9400 a FR-9404).
- Q: Permissões (Q-COM-2)? → A: **Duas capacidades próprias**, elaborar e publicar, sem homologação nem
  segregação equivalente à da Retificação, na matriz de papéis e escopos. A interface distingue as duas
  ações, inclusive para quem tem só uma (FR-9410 a FR-9414, UX-1203).
- Q: Autoridade (Q-COM-3)? → A: **As Autoridades habilitadas da unidade.** Nenhum conceito novo de
  autoridade nem de assinatura coletiva. A identificação da autoridade responsável não é assinatura
  digital, e nada o sugere (FR-9425, FR-9426).
- Q: Abrangência (Q-COM-4)? → A: **O Edital inteiro.** Título e texto dizem o público (FR-9405).
- Q: Estados (Q-COM-5, revista)? → A: Publicar com o Edital `ENCERRADO` é **essencial**. A publicação
  depois do encerramento regular do **Processo** foi investigada aqui e virou a decisão de governança
  **G-1**, aprovada (FR-9432). Edital cancelado: recusa mantida (FR-9433).
- Q: Correção (Q-COM-6)? → A: **Tornar sem efeito, com ou sem substituto.** Com substituto, o anterior
  só fica sem efeito quando o substituto é publicado, na mesma transação (FR-9440 a FR-9449).
- Q: Ordem com a suspensão (Q-COM-7, revista)? → A: O desenvolvimento **não espera** a suspensão; a
  liberação em produção espera um procedimento seguro para uma suspensão real (L-1, FR-9480).
- Q: Links e composição (Q-COM-8, revista)? → A: Investigado: **o link clicável no PDF é proporcional e
  entra no MVP** (D-004). Parágrafos, listas simples, endereços web e de e-mail; nada de editor rico,
  HTML nem dependência nova (FR-9418 a FR-9423).
- Q: Upload externo (Q-COM-9)? → A: **Fora.** O GPS compõe o documento.
- Q: E-mail (Q-COM-10)? → A: **Adiado**; publicar comunicado não dispara aviso (FR-9403).
- Q: Dados pessoais (Q-COM-11)? → A: Orientação explícita e **detecção de CPF válido** (dígitos
  verificadores), apresentada como proteção complementar, e não como garantia (FR-9460 a FR-9463). O
  tratamento de documento publicado com dado pessoal exposto foi investigado e virou a decisão de
  governança **G-2**, condição de liberação (L-2).
- Q: Questões institucionais (Q-COM-12)? → A: **Encaminhadas** (§ *Questões institucionais
  encaminhadas*). Comunicados fora do corpus do Assistente do Edital (FR-9474).

### Session 2026-12-16 — esclarecimentos desta spec

- Q: Aprova a exceção G-1: publicar comunicado com o Processo encerrado regularmente? → A: **"Aprovar a
  G-1"** (o usuário, em 16/12/2026). A exceção é a restrita da FR-9432: só comunicado, só Processo
  encerrado regularmente, por guardião próprio, sem mudar estado nem afrouxar a recusa dos demais atos.
- Q: Abre a exceção para uma linha no topo da página pública com o comunicado recente (R4 do refinamento
  de UI/UX)? → A: **"Manter sem sinal"** (o usuário, em 16/12/2026). A FR-9472 fica como está: o
  comunicado vive só em "Edital e documentos". O risco de quem procura a aula inaugural no celular rolar
  a página inteira fica registrado para avaliar depois do uso real, e não vira escopo.
- Q: O número do comunicado leva o ano? → A: **Não.** A numeração é por Edital, e não por ano: "Comunicado
  nº 3", sempre ao lado do Edital ("Comunicado nº 3 — Edital nº 28/2026"). Um ano no número sugeriria
  série anual da unidade, que não existe (D-002).
- Q: O link fica clicável no PDF e na página? → A: **Nos dois.** No PDF, o endereço que cabe numa linha;
  o que não cabe sai como texto, e a prévia avisa. Na página, todo endereço web ou de e-mail (D-004,
  FR-9421, FR-9422).
- Q: A funcionalidade sai ligada em produção? → A: **Não.** Vem desligada em produção até que as
  condições de liberação estejam registradas como cumpridas, e ligada nos demais ambientes (D-008,
  FR-9481).

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Escrever, conferir e publicar um comunicado, e o candidato o ler na página (Priority: P1)

A presidente da comissão do Edital 28/2026, com as permissões de elaborar e de publicar comunicados,
abre o Centro do Edital e, no cartão "Documentos publicados", escolhe **Novo comunicado**. A tela diz,
antes do primeiro campo, o que um comunicado não faz e qual é o caminho formal de cada alteração. Ela
escreve o título "Aula inaugural" e três parágrafos, um deles uma lista de dois itens, com o endereço do
canal no YouTube e o e-mail da coordenação. Escolhe a Diretora-Geral entre as autoridades habilitadas,
e escolhe "Guardar e ver a prévia". Na mesma página, abaixo do texto, aparecem a prévia do "Comunicado
nº 1", com o link para o PDF marcado "PRÉVIA", e como o item aparecerá em "Edital e documentos". Logo
abaixo, ela marca a declaração de que o comunicado apenas informa, e publica. Volta ao Centro com "Comunicado nº 1 publicado" e o link para a
página pública.

Um candidato abre a página da seleção no celular. Em "Edital e documentos", o primeiro item é
"Comunicado nº 1 — Aula inaugural", com a data. Ele abre a página do comunicado, lê o texto com os
parágrafos e a lista, toca no endereço do YouTube, que abre, e baixa o PDF, onde o endereço também é
clicável. O cabeçalho da página continua dizendo "Inscrições encerradas", o Cronograma não mudou, e
nenhuma inscrição, resultado ou convocação foi tocada.

**Why this priority**: é a capacidade inteira. Sem ela, os seis casos informativos continuam no Drive.

**Independent Test**: com o Edital publicado, elaborar, ver a prévia, publicar e ler na página pública,
tudo pela interface, e conferir que nenhuma leitura de estado do Edital, do período, do Cronograma, das
inscrições ou dos resultados mudou.

**Acceptance Scenarios**:

1. **Given** um Edital `PUBLICADO` e uma pessoa com as duas permissões no escopo, **When** ela cria o
   rascunho com título, texto e autoridade e pede a prévia, **Then** a prévia mostra o documento marcado
   "PRÉVIA", com o número que o comunicado receberá, e o item como aparecerá na página pública.
2. **Given** a prévia conferida, **When** a pessoa marca a declaração e publica, **Then** o comunicado
   nasce com o número 1, a data e a hora da publicação, a autoridade, a unidade e o documento, e aparece
   em "Edital e documentos" no topo da lista.
3. **Given** o comunicado publicado, **When** um visitante anônimo abre a página do comunicado, **Then**
   lê título, data, autoridade responsável, texto com parágrafos e itens, endereços clicáveis, a frase do
   caráter informativo e o link para o PDF.
4. **Given** o mesmo Edital antes e depois da publicação, **When** se comparam o estado do Edital e do
   Processo, a frase do período de inscrições, o Cronograma, as inscrições, os resultados, as convocações,
   a validade e os avisos, **Then** nada difere.
5. **Given** um Edital com um único ato publicado (só o Edital de abertura), **When** se publica o
   primeiro comunicado, **Then** a seção "Edital e documentos" passa a aparecer na página pública.
6. **Given** a página pública com o comunicado, **When** a largura é de celular (375 px), **Then** o texto
   reflui sem rolagem horizontal e os endereços longos quebram dentro da coluna.

---

### User Story 2 - Tornar sem efeito, com ou sem substituto (Priority: P1)

O Comunicado nº 1 saiu com a data errada da aula inaugural. A presidente abre o detalhe dele e escolhe
**Tornar sem efeito**. Escreve o motivo e escolhe "Publicar um comunicado novo no lugar". Abre-se a
elaboração com o texto do nº 1, que ela corrige. Na prévia, o documento novo diz que torna sem efeito o
Comunicado nº 1, de que data, e por quê. Ela publica o nº 2. Na página pública, o nº 2 aparece no topo;
o nº 1 continua no mesmo endereço, com o mesmo PDF, e com a marca "Sem efeito — substituído pelo
Comunicado nº 2". Em outro Edital, um comunicado sobre manutenção perdeu o sentido; o publicador escolhe
"Só tornar sem efeito", e o GPS compõe um comunicado curto, "Fica sem efeito o Comunicado nº 4", que ele
confere e publica.

**Why this priority**: o publicado é imutável. Sem correção rastreável, o primeiro erro levaria de volta ao
Drive ou a pedido de alteração no banco.

**Independent Test**: publicar o nº 1, torná-lo sem efeito pelo substituto, e conferir que o nº 1 manteve
endereço, bytes e hash, que a marca aparece na lista pública, na página dele e na gestão, e que o rascunho
do substituto, antes de publicado, não mudou nada.

**Acceptance Scenarios**:

1. **Given** o nº 1 publicado e um rascunho de substituto com motivo, **When** o rascunho ainda não foi
   publicado, **Then** o nº 1 não tem marca nenhuma, na gestão nem no portal.
2. **Given** o substituto publicado, **When** se lê o nº 1, **Then** o PDF, o resumo e o endereço são os
   mesmos, e a lista pública, a página dele e a gestão dizem "Sem efeito", com o número do substituto, a
   data e o link.
3. **Given** "Só tornar sem efeito", **When** o publicador confere a prévia, **Then** o texto gerado
   nomeia o comunicado, a data e o motivo, e o ato passa pela mesma confirmação e declaração.
4. **Given** dois pedidos concorrentes de tornar sem efeito o mesmo comunicado, **When** os dois
   confirmam, **Then** exatamente um publica; o outro é recusado dizendo qual comunicado já o tornou sem
   efeito.
5. **Given** um comunicado que só tornou outro sem efeito, **When** alguém tenta torná-lo sem efeito,
   **Then** a ação não é oferecida e o pedido é recusado.

---

### User Story 3 - Ver e acompanhar os comunicados na gestão (Priority: P2)

O publicador abre o Centro do Edital. O cartão "Documentos publicados" lista, além do Edital e das
Retificações, os três comunicados mais recentes, com a marca de "sem efeito" quando houver, a linha
"1 rascunho de comunicado · continuar" e o link "Comunicados do Edital (7)". A página dos comunicados tem
os rascunhos, com quem os alterou por último e quando, e os publicados, com número, título, data,
autoridade e situação. O detalhe mostra o resumo do documento, a declaração gravada, quem publicou e o
link para a trilha. O Relatório do Edital e o PDF dele listam os comunicados entre os documentos, e o
Histórico do Edital mostra cada publicação e cada "sem efeito".

**Why this priority**: o que se publica sem aparecer onde a gestão confere vira o Drive de novo. É também
a terceira camada da fronteira: o comunicado que anuncia o que só uma Retificação faria fica visível ao
lado da ausência dela.

**Independent Test**: com rascunhos e publicados em vários estados, conferir o cartão, a página, o
detalhe, o relatório, o PDF do relatório e o histórico, para cada combinação de permissões.

**Acceptance Scenarios**:

1. **Given** um Edital sem comunicado nem rascunho, **When** quem pode elaborar abre a página dos
   comunicados, **Then** vê o estado vazio, que diz para que serve um comunicado e oferece "Novo
   comunicado"; quem só pode publicar vê o mesmo estado sem o botão.
2. **Given** dois rascunhos de pessoas diferentes, **When** a página é aberta, **Then** os dois aparecem,
   cada um com o autor e o instante da última alteração.
3. **Given** trinta comunicados publicados, **When** o Centro é aberto, **Then** o cartão mostra os três
   mais recentes e o link com o total, sem crescer com o número de comunicados.
4. **Given** um comunicado publicado e outro sem efeito, **When** se emite o Relatório do Edital, **Then**
   os dois aparecem, com número, título, data, resumo, endereço e a situação.

---

### User Story 4 - Publicar depois do encerramento (Priority: P2)

O Edital 52/2026 foi encerrado em julho; o Processo continua ativo por causa de outros Editais. Em agosto,
a coordenação precisa avisar os matriculados sobre a aula inaugural presencial. A presidente publica o
comunicado normalmente, e a página pública, que diz "Edital encerrado", passa a listá-lo. Num terceiro
Edital, cujo Processo já foi encerrado regularmente, o mesmo gesto também é aceito (G-1, aprovada).

**Why this priority**: seis dos 21 casos reais são da transição para a vida acadêmica, posterior ao
certame. Sem isso, o setor manteria Editais abertos só para poder informar.

**Independent Test**: publicar com Edital `ENCERRADO` e Processo `ATIVO`; conferir que o Edital continua
encerrado e nada foi reaberto; conferir a recusa com Edital cancelado; publicar com o Processo
`ENCERRADO` e conferir que nenhum outro ato passou a ser aceito.

**Acceptance Scenarios**:

1. **Given** Edital `ENCERRADO` e Processo `ATIVO`, **When** se publica um comunicado, **Then** ele é
   aceito, e o estado do Edital, as pendências e as ações de fim de ciclo continuam as mesmas.
2. **Given** Edital `CANCELADO`, **When** alguém abre a página dos comunicados, **Then** não há "Novo
   comunicado", e um pedido direto é recusado com a frase do motivo.
3. **Given** Processo `ENCERRADO` e Edital `ENCERRADO`, **When** se publica, **Then** o comunicado é
   aceito, o detalhe diz "Publicado com o Processo encerrado", e o Processo e o Edital continuam
   encerrados.
4. **Given** o mesmo Processo encerrado, **When** se tenta uma Retificação, uma prorrogação da validade ou
   um aviso aos candidatos, **Then** cada um continua recusado como antes.

---

### User Story 5 - Proteção contra dado pessoal no texto (Priority: P2)

Ao escrever um comunicado para os remanejados, o elaborador cola uma linha com o nome e o CPF de uma
candidata. Ao guardar, a tela avisa que o texto parece conter um CPF, na linha tal. A prévia repete o
aviso, e a publicação é recusada enquanto o CPF estiver lá. Um número de telefone com onze dígitos,
escrito com parênteses e hífen, não dispara nada.

**Why this priority**: o documento publicado é imutável e não se apaga. Um CPF publicado por descuido fica
no acervo para sempre (G-2).

**Independent Test**: textos com CPF válido em várias grafias, com sequência numérica que não é CPF válido,
com CNPJ, com telefone e com data; conferir aviso, prévia e recusa.

**Acceptance Scenarios**:

1. **Given** o texto com "123.456.789-09" válido, **When** se guarda o rascunho, **Then** ele é guardado
   com o aviso, que nomeia a ocorrência sem repeti-la por inteiro.
2. **Given** o mesmo texto, **When** se tenta publicar, **Then** a publicação é recusada com
   `comunicado_com_cpf`.
3. **Given** "123.456.789-00", cujos dígitos verificadores não conferem, ou um CNPJ, ou um telefone
   "(27) 99999-0000", **When** se guarda e se publica, **Then** nada é apontado.
4. **Given** qualquer texto, **When** a tela orienta sobre dados pessoais, **Then** ela diz que a
   detecção é de CPF e não garante a ausência de outros dados pessoais.

---

### User Story 6 - O comunicado não vaza para onde não deve (Priority: P3)

Quem reaproveita o Edital 28/2026 para a oferta seguinte, ou aplica um modelo da biblioteca feito a partir
dele, ou importa a configuração de um arquivo, recebe um Edital sem comunicado e sem rascunho de
comunicado. O Assistente do Edital não responde a partir de comunicado. Nenhuma regra de inscrição, prazo,
classificação, convocação, validade ou encerramento lê comunicado, e um teste o garante.

**Why this priority**: é a fronteira por construção. Barata, e sem ela a regra de efeito nulo dependeria de
ninguém nunca escrever a leitura errada.

**Independent Test**: reaproveitar, aplicar modelo e importar a partir de um Edital com comunicados, e
contar zero comunicados no derivado; rodar o guardião de importações.

**Acceptance Scenarios**:

1. **Given** um Edital com comunicados e rascunhos, **When** é reaproveitado, aplicado como modelo ou tem a
   configuração exportada e importada, **Then** o Edital derivado tem zero comunicados e zero rascunhos.
2. **Given** a base de código, **When** o guardião de importações roda, **Then** nenhum módulo fora da
   lista permitida lê os comunicados.

---

### Edge Cases

*Os casos-limite são cobertos como requisitos (FR-9450 a FR-9459), porque nenhuma ferramenta cobra esta
seção. A lista abaixo é o índice deles.*

- Dois rascunhos do mesmo Edital publicados ao mesmo tempo → números distintos, nunca dois nº 1
  (FR-9450).
- A mesma confirmação enviada duas vezes → um comunicado só (FR-9451).
- Texto, autoridade ou número diferentes entre a prévia e a confirmação → recusa (FR-9452).
- Duas pessoas editando o mesmo rascunho → a segunda gravação é recusada sem perder o texto dela
  (FR-9453).
- Caractere fora do repertório da fonte → recusa nomeando o caractere (FR-9454).
- Falha ao compor o documento → nada se grava, nenhuma trilha de publicação (FR-9455).
- Autoridade escolhida deixou de estar habilitada → recusa na publicação (FR-9456).
- Unidade sem autoridade habilitada → a tela diz o que falta e a quem pedir (FR-9456).
- Endereço longo demais para uma linha do PDF → sem link no PDF, com aviso na prévia (FR-9422).
- Endereço com esquema que não é web nem e-mail → texto simples (FR-9421).
- Rascunho num Edital que é cancelado → fica, só pode ser descartado (FR-9457).
- Rascunho de substituto cujo alvo foi tornado sem efeito por outro → recusa; o rascunho fica (FR-9458).
- Encerrar ou cancelar o Edital ou o Processo com rascunho aberto → não impede (FR-9459).
- Identificador de rascunho na rota pública → 404 (FR-9416).

---

## Requirements *(mandatory)*

### O conceito e a regra de efeito nulo

- **FR-9400** — O sistema DEVE oferecer o **Comunicado do Edital**: publicação informativa, vinculada a
  um Edital, composta pelo GPS, numerada por Edital, imutável depois de publicada. Comunicado é conceito
  distinto de Edital, Retificação, Anexo, ato de execução e Aviso aos candidatos (`066`).
- **FR-9401** — O comunicado NÃO DEVE produzir efeito: não inicia, não suspende, não prorroga nem altera
  prazo ou período; não altera Evento do Cronograma, vaga, requisito, critério, documento exigido,
  classificação, resultado, situação de inscrição, convocação, desfecho, validade nem direito; e não
  altera o estado do Edital nem do Processo. Rascunho, publicação e "sem efeito" de comunicado também não.
- **FR-9402** — Nenhuma regra, leitura de estado ou ato de domínio fora da própria funcionalidade DEVE
  ler comunicado. Só as leituras de apresentação (página pública, telas da gestão, relatório, histórico)
  e a trilha DEVEM fazê-lo, e um guardião automatizado DEVE recusar qualquer outra importação.
  - *Nota de 18/12/2026 (ajuste autorizado pelo usuário, spec `196`, FR-9824, linha 87 da matriz de
    cobertura):* **Minhas atividades** passou a contar entre as leituras de apresentação. Ela mostra o
    rascunho aberto a quem pode continuá-lo — quem elabora comunicado na unidade, ou a presidência do
    Processo, pelo vínculo (FR-9411) — e leva à tela dele; desligada a chave (FR-9481), não lê nada. A
    linha não entra em regra nenhuma do certame, e a derivação do andamento continua sem ler o
    comunicado. O guardião (`tests/test_dependencia_do_comunicado.py`) lista
    `interface/atividades.py`, com o porquê. O texto da FR-9402 não muda: é a lista das leituras de
    apresentação que cresce. O registro está no R-022 do research da `196`.
- **FR-9403** — Publicar ou tornar sem efeito um comunicado NÃO DEVE disparar aviso aos candidatos, nem
  e-mail de qualquer espécie.
- **FR-9404** — A fronteira de **conteúdo** (um comunicado não deve anunciar como vigente o que só um ato
  formal estabelece) NÃO DEVE depender de interpretar o texto. Ela se sustenta por três camadas: a
  orientação antes de escrever (FR-9415), a declaração de quem publica (FR-9428) e a transparência
  posterior (FR-9466 a FR-9469).
- **FR-9405** — O comunicado DEVE ser do Edital inteiro. NÃO DEVE existir abrangência estruturada por
  Perfil, curso, oferta ou polo; o título e o texto dizem a quem se dirige.

### Permissões e escopo

- **FR-9410** — Elaborar (criar, alterar e descartar rascunho) DEVE exigir a capacidade própria de
  **elaborar comunicado**, e publicar (inclusive tornar sem efeito) a capacidade própria de **publicar
  comunicado**, ambas no escopo da unidade do Processo. NÃO DEVE haver homologação.
- **FR-9411** — A capacidade de elaborar DEVE ir ao papel Elaborador, e a de publicar ao papel Publicador.
  A presidência da comissão do Processo DEVE ter as duas pelo vínculo, como já tem o aviso aos candidatos.
  Nenhum outro papel as ganha.
- **FR-9412** — Ver os rascunhos de um Edital DEVE exigir uma das duas capacidades. Os rascunhos são do
  Edital, e não de quem os criou: qualquer pessoa com a capacidade de elaborar, no escopo, pode continuar
  ou descartar um rascunho.
- **FR-9413** — Quem só publica DEVE poder abrir um rascunho, ver a prévia e publicá-lo, e NÃO DEVE poder
  alterar o texto. Quem só elabora DEVE poder guardar e ver a prévia, e NÃO DEVE ver ação de publicar.
- **FR-9414** — Fora do escopo, toda rota da gestão dos comunicados DEVE responder como recurso
  inexistente, segundo o inventário de negativas da `033`, e cada recusa nova DEVE ganhar a sua linha
  nele.

### O rascunho e a elaboração

- **FR-9415** — A elaboração DEVE mostrar, antes do primeiro campo, o que um comunicado não faz e o
  caminho formal de cada alteração que ele não faz: data, prazo, vaga, requisito ou critério, por
  Retificação; resultado, por nova publicação do resultado com motivo; entrevista ou prova, pela Agenda da
  Etapa; fim do Edital, por encerramento ou cancelamento. A orientação DEVE dizer que o GPS não tem ato
  de suspensão e que um comunicado não interrompe o recebimento de inscrições. *(Emendada pela FR-9690
  da `194`: desde ela o GPS tem o ato, e a orientação aponta a suspensão das inscrições.)* Ela NÃO DEVE oferecer ação
  inexistente, e o atalho a um ato existente só é link quando quem lê o alcança.
- **FR-9416** — O rascunho DEVE ser invisível fora da gestão: nenhuma rota pública o lê, e um
  identificador de rascunho em rota pública DEVE responder 404.
- **FR-9417** — Um Edital PODE ter vários rascunhos ao mesmo tempo. O rascunho NÃO DEVE ter número; o
  número nasce na publicação.
- **FR-9418** — O rascunho DEVE ter título (de 3 a 150 caracteres, sem quebra de linha), texto (de 1 a
  6.000 caracteres, sem contar espaços nas pontas) e, para publicar, autoridade. Título ou texto vazios,
  ou só com espaços, DEVEM ser recusados na publicação; o rascunho PODE ser guardado incompleto.
- **FR-9419** — O texto DEVE ser texto simples. Linha em branco separa parágrafos; linha que começa com
  "•" ou "-" seguido de espaço é item de lista. NÃO DEVE haver HTML, marcação, editor rico, imagem nem
  arquivo anexado. Qualquer marcação escrita sai como texto.
- **FR-9420** — Descartar um rascunho DEVE retirá-lo das listas, preservar o registro com quem descartou
  e quando, e gerar evento de trilha. O descarte NÃO DEVE ser desfeito, e NÃO DEVE consumir número.
- **FR-9421** — Endereços web (`http://`, `https://`) e de e-mail no texto DEVEM virar link na página
  pública. Nenhum outro esquema vira link. Os links DEVEM abrir sem dar à página de destino acesso à
  página do GPS.
- **FR-9422** — No PDF, o endereço web ou de e-mail que cabe inteiro numa linha DEVE ser link clicável. O
  que não cabe DEVE sair como texto, e a prévia DEVE avisar quais endereços ficaram sem link no PDF,
  lembrando que na página eles são clicáveis.
- **FR-9423** — No PDF e na página, parágrafos e itens DEVEM ser preservados como o texto os declara, com
  o marcador e o recuo dos itens.

### O documento, a prévia e a publicação

- **FR-9424** — O documento DEVE ser composto pelo GPS, em PDF/A, com: o cabeçalho da unidade, o título
  "Comunicado nº N", o Edital por extenso, o título dado, o texto, a frase do caráter informativo (FR-9427),
  o local e a data, a autoridade responsável e a linha de integridade com o resumo do conteúdo publicado.
- **FR-9425** — A autoridade DEVE ser escolhida entre as Autoridades habilitadas e vigentes da unidade do
  Processo no instante da publicação, e DEVE ficar congelada no ato, com a unidade.
- **FR-9426** — O conceito é a Autoridade Signatária da Constituição; o rótulo, no documento e nas telas, é
  **autoridade responsável** pelo comunicado (decisão Q-COM-3). O documento e as telas DEVEM apresentá-la assim, e NÃO DEVEM dizer nem sugerir que o documento tem assinatura digital ou eletrônica.
- **FR-9427** — Todo documento de comunicado DEVE trazer, fixa, a frase: "Este comunicado tem caráter
  exclusivamente informativo e não altera o Edital, o seu Cronograma nem os atos do processo seletivo."
- **FR-9428** — A publicação DEVE exigir a marcação da declaração: "Declaro que este comunicado apenas
  informa: não altera prazo, data do Cronograma, vaga, requisito, critério, resultado nem situação de
  candidato." O texto da declaração, quem declarou e o instante DEVEM ser gravados no ato.
- **FR-9429** — A prévia DEVE mostrar o documento marcado "PRÉVIA", com o número que o comunicado
  receberia naquele instante, e o item como apareceria em "Edital e documentos".
- **FR-9430** — A confirmação DEVE dizer que o ato não se desfaz, que o comunicado fica na página pública
  com a data de hoje e a autoridade escolhida, e que a correção é tornar sem efeito.
- **FR-9431** — A elaboração e a publicação DEVEM ser aceitas com o Edital `PUBLICADO` ou `ENCERRADO` e o
  Processo `ATIVO`, e o comunicado publicado DEVE ficar disponível na página pública no mesmo instante.
- **FR-9432** — Com o Processo `ENCERRADO` por encerramento regular **e** o Edital `ENCERRADO` (um Edital
  `CANCELADO` de Processo encerrado continua sob a FR-9433), a elaboração e a publicação (inclusive tornar sem efeito) **DEVEM ser aceitas**, como exceção restrita aos
  comunicados (G-1, aprovada em 16/12/2026): sem reabrir o Processo nem o Edital, sem mudar estado, sem
  afrouxar a recusa de qualquer outro ato, e com o ato e a trilha dizendo que o Processo estava encerrado.
- **FR-9433** — Com o Edital `CANCELADO` ou o Processo `CANCELADO`, a elaboração e a publicação DEVEM ser
  recusadas, e a interface NÃO DEVE oferecê-las. Num Edital ainda não publicado, a funcionalidade NÃO
  DEVE estar disponível.
- **FR-9434** — A publicação DEVE compor, gravar o ato com o documento e os resumos, e registrar a trilha
  numa transação só, serializada pela trava do Processo do Edital.
- **FR-9435** — O comunicado publicado DEVE ser append-only, com as três camadas das demais tabelas
  append-only: recusa na aplicação, gatilho no banco e privilégio ausente para o papel de execução.
- **FR-9436** — O número DEVE ser sequencial por Edital, começando em 1, sem lacuna, e único por Edital
  por constraint.

### Tornar sem efeito

- **FR-9440** — Um comunicado publicado DEVE poder ser **tornado sem efeito**, com motivo obrigatório (de
  10 a 1.000 caracteres), por um de dois caminhos: com substituto ou sem substituto.
- **FR-9441** — Com substituto, quem elabora DEVE abrir um rascunho que nasce com o texto e o título do
  comunicado a corrigir, ligado a ele e com o motivo. O alvo só DEVE ficar sem efeito quando o substituto
  é publicado, na mesma transação da publicação.
- **FR-9442** — Sem substituto, o GPS DEVE compor um comunicado de texto gerado, intitulado "Fica sem
  efeito o Comunicado nº N", que nomeia o número, o título, a data e o motivo. Ele DEVE passar pela mesma
  prévia, autoridade, declaração e confirmação. Este caminho NÃO DEVE gravar rascunho: exige só a
  capacidade de publicar, e desistir antes da confirmação não deixa nada para trás.
- **FR-9443** — O documento de um substituto DEVE dizer, antes do texto, que torna sem efeito o
  Comunicado nº N, de que data, e o motivo.
- **FR-9444** — Tornar sem efeito NÃO DEVE alterar o comunicado anterior: os bytes, os resumos, o endereço
  e o registro ficam como estavam. A situação "sem efeito" DEVE ser derivada da existência do ato que o
  tornou sem efeito.
- **FR-9445** — Um comunicado DEVE ser tornado sem efeito no máximo uma vez, por constraint. O alvo DEVE
  ser do mesmo Edital.
- **FR-9446** — Um comunicado que só tornou outro sem efeito (sem substituto) NÃO DEVE ser tornado sem
  efeito. Um substituto PODE ser, e isso NÃO DEVE restabelecer o comunicado que ele substituiu.
- **FR-9447** — Na lista pública, na página do comunicado e na gestão, o comunicado sem efeito DEVE
  continuar listado no mesmo lugar e com o mesmo endereço, com a marca em texto "Sem efeito", o número e
  o link do ato que o tornou sem efeito, e a data.
- **FR-9448** — A página pública do comunicado sem efeito DEVE abrir com a marca, antes do texto. O link
  do PDF DEVE dizer que o documento é o original, sem efeito.
- **FR-9449** — Tornar sem efeito DEVE seguir as mesmas regras de estado (FR-9431 a FR-9433), de
  permissão (FR-9410) e de publicação (FR-9434 a FR-9436) da publicação de um comunicado.

### Concorrência, idempotência e falhas (os casos-limite)

- **FR-9450** — Publicações concorrentes no mesmo Edital DEVEM receber números distintos e consecutivos;
  nunca dois comunicados com o mesmo número.
- **FR-9451** — A confirmação DEVE ser idempotente pela chave do pedido: a repetição devolve o comunicado
  já publicado, sem gravar outro.
- **FR-9452** — A confirmação DEVE conferir a **assinatura da prévia** (título, texto, autoridade, alvo e
  motivo do sem efeito, número e data). Se algo mudou desde a prévia (inclusive outro comunicado publicado
  no meio, que muda o número), a publicação DEVE ser recusada com `previa_desatualizada`, pedindo nova
  prévia.
- **FR-9453** — A gravação do rascunho DEVE conferir a revisão lida. Se outra pessoa gravou antes, a
  gravação DEVE ser recusada, dizendo quem e quando, e o texto enviado DEVE voltar à tela, sem se perder.
- **FR-9454** — Caractere fora do repertório da fonte do documento DEVE ser apontado ao guardar e na
  prévia, e DEVE recusar a publicação com `caractere_sem_grafia`, nomeando o caractere e a posição. Nunca
  vira "?".
- **FR-9455** — Se a composição do documento falhar, nada DEVE ser gravado, e a trilha NÃO DEVE registrar
  publicação.
- **FR-9456** — Se a autoridade escolhida deixou de estar habilitada, a publicação DEVE ser recusada
  nomeando-a. Se a unidade não tem autoridade habilitada, a elaboração DEVE dizer isso e que quem mantém as
  autoridades da unidade resolve, sem ação inexistente.
- **FR-9457** — Rascunho de um Edital que passa a cancelado DEVE continuar visível na gestão e só poder ser
  descartado.
- **FR-9458** — Se o alvo de um rascunho de substituto foi tornado sem efeito por outro ato, a publicação
  do rascunho DEVE ser recusada com `comunicado_ja_sem_efeito`, nomeando o ato; o rascunho DEVE continuar
  disponível para ser desligado do alvo e publicado como comunicado comum, ou descartado.
- **FR-9459** — Rascunho de comunicado NÃO DEVE ser pendência de encerramento ou de cancelamento do
  Edital ou do Processo.

### Dados pessoais

- **FR-9460** — A elaboração DEVE orientar a não incluir dados pessoais desnecessários, e em especial nome
  ou CPF de candidato, e dizer que o documento publicado não se apaga.
- **FR-9461** — O GPS DEVE detectar, no título, no texto e no motivo, sequências que sejam **CPF válido**
  pelos dígitos verificadores, escritas com ou sem pontuação de CPF, e NÃO DEVE apontar sequência cujos
  dígitos verificadores não conferem, nem sequência de onze dígitos repetidos, nem número que faça parte
  de sequência maior de dígitos.
- **FR-9462** — CPF válido detectado DEVE gerar aviso ao guardar e na prévia, sem repetir o número
  inteiro, e DEVE recusar a publicação com `comunicado_com_cpf`.
- **FR-9463** — A tela DEVE dizer que a detecção é de CPF e é complementar: não garante a ausência de
  outros dados pessoais, que são responsabilidade de quem escreve e de quem publica.
- **FR-9464** — A trilha NÃO DEVE gravar o texto do comunicado nem do rascunho. Ela grava o resumo do
  conteúdo, que já está no documento público.
- **FR-9465** — A página pública e a lista de comunicados NÃO DEVEM exibir quem publicou (a pessoa da
  operação). Exibem a autoridade responsável, como os demais atos.

### Superfícies

- **FR-9466** — O cartão "Documentos publicados" do Centro do Edital DEVE listar os três comunicados mais
  recentes, com a marca de sem efeito, o total com link para "Comunicados do Edital", a linha de rascunhos
  para quem pode vê-los e, para quem pode elaborar, a ação "Novo comunicado". O cartão NÃO DEVE crescer
  com o número de comunicados.
- **FR-9467** — A página "Comunicados do Edital" DEVE listar os rascunhos (título, autor e instante da
  última alteração, continuar, descartar) e os publicados (número, título, data, autoridade, situação, PDF,
  detalhe), com estado vazio que diz para que serve um comunicado. NÃO DEVE haver item novo na barra de
  navegação.
- **FR-9468** — O detalhe de um comunicado publicado DEVE mostrar número, título, data e hora, quem
  publicou, a autoridade, o resumo do documento, a declaração gravada, a situação, o motivo e o ato do
  sem efeito quando houver, as ações disponíveis ao papel e o link para a trilha.
- **FR-9469** — O Relatório do Edital, na página e no PDF, DEVE listar os comunicados entre os documentos,
  com número, título, data, resumo, endereço e situação. O Histórico do Edital DEVE mostrar cada
  publicação e cada sem efeito.
- **FR-9470** — Na página pública da seleção, os comunicados DEVEM entrar na lista única "Edital e
  documentos", na ordem do mais novo para o mais antigo, como "Comunicado nº N — Título", com a data. A
  seção DEVE aparecer quando houver comunicado, ainda que o Edital tenha um único ato normativo; isto
  emenda a FR-133 da `024`, cujo critério continua valendo na ausência de comunicado.
- **FR-9471** — Cada comunicado publicado DEVE ter página pública própria, legível no celular, com título,
  número, Edital, data, autoridade responsável, texto, a frase do caráter informativo, a marca de sem
  efeito quando houver e o link do PDF. O PDF DEVE ser servido pelos bytes gravados, sem recompor.
- **FR-9472** — Nenhuma seção nova, faixa de destaque, linha no cabeçalho da página pública nem frase na
  área do candidato DEVE anunciar comunicado nesta feature. Confirmado pelo usuário em 16/12/2026, diante
  do refinamento de UI/UX ("Manter sem sinal").

### Integrações e exclusões

- **FR-9473** — O reaproveitamento de Edital, a aplicação de modelo da biblioteca (`188`) e a importação de
  configuração (`183`) NÃO DEVEM copiar nem criar comunicado nem rascunho de comunicado. A importação NÃO
  DEVE aceitar comunicado no arquivo.
- **FR-9474** — O Assistente do Edital NÃO DEVE ter comunicado no corpus, nem nas respostas fixas nem nas
  perguntas livres.
- **FR-9475** — A trilha DEVE registrar, com ator, ação, Edital, instante e contexto: criação e descarte de
  rascunho; publicação (número, resumos, autoridade, alvo e motivo do sem efeito, e se o Processo estava
  encerrado).
- **FR-9476** — O documento do comunicado DEVE entrar no lote de conformidade PDF/A conferido no CI, com a
  presença de link clicável cobrada, e a lista normativa da FR-8150 da `178` DEVE ser emendada para
  incluí-lo.
- **FR-9477** — A tabela dos comunicados publicados DEVE entrar na lista das tabelas append-only protegidas
  pelo provisionamento de papéis, e a contagem documentada para quem prepara o banco DEVE ser atualizada
  na mesma entrega, medida na hora.
- **FR-9478** — A funcionalidade DEVE ter nota nas Novidades do GPS, escrita segundo a curadoria (anúncio, e
  não relatório), publicada **junto com a liberação em produção** (FR-9480), e não com a entrega do código:
  com a chave desligada, a nota anunciaria o que não existe em produção. *Nota publicada com a liberação,
  em 17/12/2026.*
- **FR-9479** — A página pública da seleção e a página do comunicado DEVEM continuar exibindo os
  comunicados depois do encerramento ou do cancelamento do Edital e do Processo.

### Liberação

- **FR-9480** — A funcionalidade NÃO DEVE ser liberada em produção antes de cumpridas as condições L-1 e
  L-2 (§ *Condições de liberação em produção*), registradas por escrito em `doc/`.
- **FR-9481** — A funcionalidade DEVE poder ficar indisponível num ambiente sem mudança de código, e DEVE
  vir indisponível em produção e disponível nos demais ambientes. Indisponível, nenhuma ação de comunicado
  aparece na gestão e as rotas da gestão recusam; os comunicados já publicados continuam na página
  pública. *Liberada em 17/12/2026 (FR-9480 cumprida): desde então a chave vem disponível também em
  produção, e continua podendo ficar indisponível num ambiente sem mudança de código.*

---

### Diretrizes de interface

- **UX-1200** — **A porta é o cartão "Documentos publicados"**, e não a barra. "Novo comunicado" é botão
  secundário no fim do cartão; "Comunicados do Edital (N)" é link. A página dos comunicados é filha do
  Edital na trilha de navegação.
- **UX-1201** — **A orientação cabe em quatro linhas à vista, e o resto recolhe.** À vista: o que um
  comunicado não muda; que o GPS não tem ato de suspensão e que um comunicado não interrompe as
  inscrições (como fato, sem botão; emendada pela FR-9690 da `194`, que aponta o ato); e que nome e CPF de candidato não entram, porque o publicado não se
  apaga. Recolhidos em "Qual é o caminho de cada alteração", os caminhos formais, um por linha, cada um
  com link quando quem lê alcança o ato. Uma orientação de dez linhas seria pulada inteira.
- **UX-1202** — **A diferença entre comunicado e aviso cabe numa frase**, no subtítulo da elaboração:
  "Fica na página pública do Edital, entre os documentos. Não é e-mail: para avisar candidatos de um
  resultado ou chamada, use o aviso."
- **UX-1203** — **Quem só elabora vê onde a publicação acontece, e não um botão morto**: no lugar da ação
  de publicar, "A publicação é feita por quem tem a permissão de publicar comunicados neste Edital." Quem
  só publica vê o texto em leitura e a frase "Só quem elabora comunicados altera o texto."
- **UX-1204** — **Os contadores de caracteres são texto, anunciados com educação** (região viva educada) e
  só quando faltam menos de 10%; o limite está escrito junto do campo.
- **UX-1205** — **"Sem efeito" é palavra, nunca só cor**, e nenhum comunicado se diz "vigente", "em vigor",
  "retificado", "revogado" ou "cancelado". Os que valem não levam marca.
- **UX-1206** — **Escrever, conferir e publicar numa página só**, no padrão do aviso aos candidatos e
  das telas de conferir da gestão: o texto; a prévia abaixo, depois de "Guardar e ver a prévia"; e, para
  quem publica, o quadro das consequências irreversíveis (número, título, data, autoridade), a declaração
  obrigatória e "Publicar o comunicado". Texto mudado depois da prévia desabilita a publicação até nova
  prévia. Três telas seriam o fluxo mais longo da gestão para o ato mais simples.
- **UX-1207** — **Tornar sem efeito começa pelo motivo**, e a escolha entre os dois caminhos diz o que cada
  um publica. "Publicar um comunicado novo no lugar" abre a elaboração; "Só tornar sem efeito" mostra o
  texto que será gerado.
- **UX-1208** — **No celular, uma coluna, e os botões empilham com o principal primeiro**, sem largura
  mínima que estoure a página de 375 px.
- **UX-1209** — **Na página pública, o comunicado é leitura**: o texto na medida do parágrafo do portal, os
  itens como lista, os links sublinhados e com o endereço visível, o PDF como link de download nomeado
  ("Baixar o PDF do Comunicado nº 3").
- **UX-1211** — **Comunicado e aviso, lado a lado, dizem o canal.** No cartão "Ações e consultas do
  Edital", onde já está "Avisos aos candidatos", entra "Comunicados do Edital", e cada link leva a sua
  frase: "e-mail sobre um resultado ou chamada" e "informação na página pública". A linha "Conteúdo
  imutável. Correções ocorrem por Retificação" NÃO cita o comunicado: quem a lê quer corrigir.
- **UX-1210** — **Os avisos de CPF e de caractere apontam o lugar**: o campo, a linha e o que fazer ("Retire
  o CPF ou, se for outro número, escreva-o com a pontuação habitual dele"), em lista ligada aos campos, com
  o foco movido para ela.

### Key Entities

- **Rascunho de comunicado** — Mutável e invisível ao público: Edital, título, texto, autoridade escolhida,
  alvo e motivo quando é substituto, revisão, criado por e em, alterado por e em, situação (rascunho ou
  descartado), descartado por e em. Não é dado normativo; o descarte preserva o registro.
- **Comunicado** — Append-only: Edital, número, título, conteúdo público e resumo, documento e resumo,
  publicado por e em, autoridade (identificador, nome, cargo, ato de nomeação), unidade (código, sigla,
  nome, cabeçalho, local), declaração (texto, por, em), alvo do sem efeito e motivo quando houver, e se é
  só de sem efeito.
- **Situação do comunicado** — Derivada, nunca gravada: publicado, ou sem efeito (pelo comunicado tal, em
  tal data).

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-3200** — A equipe demonstra pela interface, sem shell nem banco: elaborar, ver a prévia, publicar, o
  candidato ler no celular e abrir o link, tornar sem efeito com substituto e publicá-lo, e o candidato ver
  o nº 1 marcado e o nº 2 no topo.
- **SC-3201** — Uma pessoa que nunca publicou comunicado escreve e publica um comunicado de três parágrafos
  com um link em menos de 5 minutos, a partir do Centro do Edital.
- **SC-3202** — Para cada um dos estados do Edital e do Processo da FR-9431 à FR-9433, 100% das
  tentativas têm o resultado da regra, e nenhum estado do Edital, do Processo, do período, do Cronograma,
  das inscrições, dos resultados, das convocações e da validade difere antes e depois de publicar.
- **SC-3203** — Em 100 pares de publicações concorrentes no mesmo Edital, os números são sempre distintos
  e consecutivos; em 100 pares de "sem efeito" concorrentes sobre o mesmo alvo, exatamente um grava por
  par.
- **SC-3204** — Os bytes e o resumo do documento de um comunicado são os mesmos antes e depois de ele ser
  tornado sem efeito, e o endereço público responde o mesmo arquivo.
- **SC-3205** — Num conjunto de prova com 1.000 CPFs válidos gerados e 1.000 sequências de onze dígitos com
  dígitos verificadores errados, 100% dos válidos são apontados e zero dos inválidos; zero CNPJs, telefones
  com pontuação e datas são apontados.
- **SC-3206** — O documento do comunicado passa no validador de PDF/A do CI, com links clicáveis, e o que
  cabe numa linha é link em 100% dos casos do conjunto de prova.
- **SC-3207** — Zero comunicados e zero rascunhos em Editais derivados por reaproveitamento, por modelo e
  por importação, a partir de Editais com comunicados.
- **SC-3208** — O guardião de importações encontra zero leitores de comunicado fora da lista permitida.
- **SC-3209** — As telas novas passam nos guardiões de acessibilidade, de vocabulário, de classe com regra
  e de política de conteúdo, e a página pública do comunicado não tem rolagem horizontal a 375 px.
- **SC-3210** — Cada combinação de permissões (nenhuma, só elaborar, só publicar, as duas, fora do escopo)
  vê exatamente as ações da FR-9410 à FR-9414, na interface e no servidor.

---

## Assumptions

### D-001 — Ato próprio do Edital, no molde da Prorrogação da validade

A alternativa C da auditoria, aprovada em 16/12. Um modelo append-only para o publicado e um mutável para o
rascunho, no molde de `ProrrogacaoDaValidade` e da Retificação em elaboração. Nada na cadeia normativa:
um comunicado dentro de `Publicacao` contaminaria a vigência, a numeração e a prova da cadeia "dados
estruturados → versão homologada → PDF" (Princípio II). O comunicado não cita versão consolidada: ele não
exerce nem interpreta regra do Edital, ao contrário da prorrogação.

### D-002 — "Comunicado nº N", por Edital, sem ano

A numeração é a do Edital, como a da prorrogação. Os casos reais usam "Comunicado II" e "Comunicado
URGENTE", sem série. Pôr o ano sugeriria uma série anual da unidade, que o GPS não mantém, e dois
comunicados "nº 1/2026" de Editais diferentes se confundiriam. O número sempre aparece com o Edital.

### D-003 — O "sem efeito" é publicação nova, e a situação é derivada

O publicado é append-only: marcar o anterior seria alterá-lo. O ato que torna sem efeito é um comunicado
(com texto escrito, o substituto, ou com texto gerado), que aponta o alvo; a situação do alvo é derivada.
Isto dá à correção número, data, autoridade e documento, como qualquer ato, e nenhum caminho de exceção.
Tornar sem efeito o ato que só tornou outro sem efeito é vedado, porque o "restabelecimento" de um
comunicado não tem significado no domínio e não apareceu nos casos reais.

### D-004 — O link no PDF entra no MVP (Q-COM-8)

Investigado em 16/12 no compositor. Toda a parte difícil já existe e já passa no veraPDF no Edital em
PDF/A-2u: os endereços são coletados inteiros antes do refluxo, o retângulo considera a justificação, a
ação é `/URI` em ASCII, a anotação é imprimível e não se exige estrutura marcada. A família de atos não
tem link só porque o caminho sem navegação não chega às anotações. A mudança é pequena e opt-in (para não
mudar os bytes de documento já composto de outros atos), e os parágrafos e itens reusam as funções do
Edital sem tocar o compositor. O único limite é o endereço maior que uma linha, que se parte e por isso
não vira link; a prévia avisa (FR-9422), e a página pública o mostra clicável.

### D-005 — A detecção de CPF recusa, e não só adverte

O documento publicado não se apaga e não há, hoje, caminho para restringir o acesso a ele (G-2). O custo
da recusa é baixo, porque a detecção só aponta CPF **válido** em forma de CPF: entre sequências de onze
dígitos ao acaso, cerca de uma em cem tem os dígitos verificadores certos, e um telefone com a pontuação
habitual não é lido como CPF. A saída para o falso positivo está na própria mensagem (UX-1210). Nome não
se detecta: não há regra determinística, e a orientação o cobre.

### D-006 — As capacidades vão ao Elaborador e ao Publicador, e à presidência pelo vínculo

É a proposta padrão da auditoria para a Q-COM-2. Do aviso aos candidatos vem só a ideia de a presidência
entrar pelo vínculo; o resto difere, porque lá o Gestor também avisa e aqui não publica. A equipe inicial é de duas ou três pessoas, que
acumulam papéis; quem tem os dois publica sozinho, e é o que a decisão quer ("a experiência não deve ser
burocrática"). O Gestor não ganha: conduzir o Processo não é publicar.

### D-007 — A página pública própria, e não só o PDF

A prioridade de 16/12 é a legibilidade no celular e o link seguro. O PDF é o documento oficial, mas é a
página que se lê no celular. A página é composta do conteúdo público gravado no ato, e não do rascunho;
ela e o PDF dizem a mesma coisa.

### D-008 — Desligada em produção até as condições de liberação

A Q-COM-7 manda não liberar em produção sem procedimento seguro para uma suspensão real, e o risco é
concreto: publicada a funcionalidade, a saída mais rápida para "suspender as inscrições" é escrever um
comunicado, e o sistema continuaria recebendo. Uma condição só escrita em documento depende de alguém
lembrá-la no dia da implantação. A chave por ambiente torna a condição verificável e reversível, no
precedente dos avisos aos candidatos e do assistente na página. Ligá-la em produção é ato de quem implanta,
depois do registro de L-1 e L-2.

### D-009 — O relatório consolidado não muda

O consolidado agrega números da ocupação, das inscrições e da validade; não lista documentos. Um
comunicado não muda número nenhum. O Relatório do Edital, que lista documentos, é o lugar (FR-9469).

### D-010 — Comunicado fora da API pública de publicações

A API pública conhece só a cadeia normativa (publicação, Retificação, versão consolidada). Pôr o comunicado
nela faria leitores automáticos o tratarem como ato normativo, o contrário da FR-9401. O canal do
candidato é a página pública (Princípio VI).

### Outras premissas

- Nenhuma mudança nos estados do Edital nem do Processo, e nenhuma máquina de estados nova.
- O rascunho não tem prazo nem expira.
- A data do comunicado é a data civil da publicação na zona institucional.

---

## Decisões de governança

### G-1 — Comunicado depois do encerramento regular do Processo (Q-COM-5) — **aprovada em 16/12/2026**

**Decisão do usuário**, em 16/12/2026, diante da pergunta *"Aprova a exceção G-1: publicar comunicado com
o Processo encerrado regularmente?"*: **"Aprovar a G-1"**. Vale a exceção restrita descrita na
recomendação abaixo, e a FR-9432 a encoda. O texto a seguir é o fundamento, preservado.

**O que se investigou.** Hoje todo ato da gestão sobre o Edital passa por uma recusa única quando o
Processo está em estado final: "O Processo Seletivo está em estado final e não admite alteração de seus
Editais" (`processos/domain/finalizacao.py`, que cita a FR-035 da `001`). O encerramento do Processo exige
todos os Editais em estado final. A FR-1244 da `066` aplicou a mesma recusa ao aviso aos candidatos, embora
ele não tenha efeito.

**Não há conflito com a Constituição.** Ela não fala de Processo encerrado; trata de Publicação imutável,
de não excluir e de cancelamento como ato. Um comunicado depois do encerramento não reescreve publicação
nem exclui nada.

**Há tensão com invariante existente**, e por isso é decisão de governança, e não do plano:

- a FR-035 da `001` diz que o encerramento DEVE impedir "novas transições incompatíveis, mantendo
  disponíveis as consultas históricas autorizadas". Um comunicado não é transição de estado; a leitura que o
  código fez (nenhuma alteração nos Editais) é mais ampla que o texto;
- a FR-1244 da `066` é precedente de aplicar a recusa a um ato sem efeito;
- já há gravações com o Processo encerrado: a eliminação das evidências de CPF coincidente (`182`) age
  justamente sobre Processos em estado final.

**Recomendação.** Aprovar a exceção, restrita (FR-9432): elaborar e publicar comunicado com o Processo
encerrado **regularmente**, nunca cancelado, por um guardião próprio do comunicado, que não altera a recusa
dos demais atos, não reabre nem muda estado, e deixa na trilha que o Processo estava encerrado. A
alternativa (recusar) obriga a manter o Processo ativo para informar o início das aulas, o que mantém
abertos, sem necessidade, os atos de provimento que o encerramento existe para fechar.

**Alcance da aprovação.** Aprova a exceção para comunicados, e só para eles. Não reinterpreta a FR-035 da
`001` para outro ato, nem revê a FR-1244 da `066`: o aviso aos candidatos continua recusado com o Processo
em estado final.

### G-2 — Documento publicado com dado pessoal exposto (Q-COM-11) — **pendente; risco aceito por escrito em 17/12/2026**

**O que se investigou.** Não há, no GPS, nenhum precedente de tirar da página pública um documento
publicado: a `017` diz que a publicação "não é editada, não é excluída e não é despublicada"; a `148`, que
"não há despublicar". A detecção de CPF (FR-9461) reduz o risco e não o elimina: nome, endereço, telefone,
condição de saúde e lista de pessoas passam.

**Três coisas distintas**, que a decisão de 16/12 manda separar:

- **imutabilidade documental**: os bytes e o resumo do documento não mudam. Nada aqui a toca;
- **preservação no acervo**: o documento continua guardado e acessível a quem tem autorização na gestão,
  com a trilha;
- **disponibilidade pública**: a rota anônima serve o documento. É só esta que um tratamento excepcional
  alteraria.

**Arquitetura proposta (não implementada nesta feature).** Um ato próprio, append-only, de **restrição da
disponibilidade pública** de um comunicado: motivo, fundamento, quem decidiu, autoridade, instante. Efeito:
a lista pública mantém o item com a frase "Documento indisponível ao público desde dd/mm/aaaa, por proteção
de dados pessoais", e a página e o PDF respondem a mesma frase no lugar do conteúdo; os bytes, o resumo e a
trilha ficam; a gestão continua lendo. A correção do texto é o substituto de sempre (FR-9441). O desenho
desta feature não impede o ato: a página, a lista e o PDF públicos leem o comunicado por um ponto só (ver
o plano).

**Decisões institucionais e jurídicas necessárias** (área jurídica e encarregado de dados):

1. Se restringir o acesso público a um ato publicado é compatível com o dever de publicidade do certame e
   com o Princípio II, ou se exige emenda à Constituição (a imutabilidade se preserva; a disponibilidade
   muda).
2. Quem decide a restrição (encarregado de dados, autoridade da unidade, ambos) e com que fundamento.
3. Se o resumo SHA-256 continua público depois da restrição.
4. Se o incidente exige comunicação ao titular e à autoridade nacional, e quem a faz.
5. Por quanto tempo os bytes restritos se guardam, e se o tratamento vale também para outros documentos
   do GPS com texto livre (Edital e Retificação também têm seções redigidas).

**Até a decisão**, a funcionalidade não sai em produção (L-2), salvo aceite explícito e escrito do risco
pelo responsável pelo produto.

**Aceite escrito do risco, em 17/12/2026.** O usuário escreveu: *"aceito o risco da G-2 por escrito."* O
aceite cumpre a L-2 e não decide a G-2: as cinco perguntas continuam abertas, e o ato de restrição
continua só desenhado. O registro, com o risco aceito e o que o reduz, está em
[`doc/liberacao-dos-comunicados-2026-12-16.md`](../../doc/liberacao-dos-comunicados-2026-12-16.md).

---

## Condições de liberação em produção

- **L-1 (Q-COM-7)** — Existir procedimento institucional e operacional documentado para uma **suspensão
  real** das inscrições ou do Edital, que interrompa de fato o recebimento. Comunicado, cancelamento
  irreversível e Retificação que apenas simule o fim das inscrições **não são equivalentes**: o primeiro
  não interrompe nada; o segundo não volta; o terceiro diz "encerradas" onde se quis "suspensas" e faz a
  retomada parecer prorrogação. O procedimento é tema da auditoria de suspensão e retomada (frente B).
- **L-2 (Q-COM-11)** — G-2 decidida, ou o risco aceito por escrito pelo responsável pelo produto.
  **Cumprida em 17/12/2026, pelo aceite escrito.**

Cumpridas as duas, o registro em `doc/` e a chave ligada em produção (D-008) liberam a funcionalidade.

---

## Questões institucionais encaminhadas (Q-COM-12)

A implementação não presume a resposta a nenhuma delas, e nenhuma bloqueia a implementação:

1. **Competência**: quem pode ser autoridade responsável por comunicado (Direção, Reitoria, Comissão,
   Coordenação de curso). A feature usa as Autoridades habilitadas; Comissão e Coordenação como
   signatárias não existem.
2. **Remissão a norma externa**: se um comunicado pode remeter a norma com consequência para o candidato
   (o ROD, no caso real), ou se a remissão tem de estar no Edital.
3. **Data prevista do Cronograma**: se vincula a instituição. Se vincula, adiar é Retificação; se é
   previsão, o adiamento é informação, e cabe em comunicado.
4. **Libras**: se a tradução que a lei exige para o Edital e as retificações alcança o comunicado.
5. **Assistente**: comunicados fora do corpus nesta feature (FR-9474); incluí-los é decisão futura.

---

## Out of Scope

- Abrangência estruturada por Perfil, curso, oferta ou polo.
- Upload de PDF externo, anexo, imagem, editor rico, HTML, marcação.
- Aviso por e-mail de comunicado (Q-COM-10), destaque no cabeçalho da página pública, frase na área do
  candidato.
- Vínculo opcional de comunicado a ato estruturado; ato operacional que produza comunicado.
- Modelos de texto de comunicado; peça do Kit de Divulgação a partir de comunicado.
- Agendamento de publicação.
- Suspensão, retomada, documento do cancelamento, prazo recursal adicional, sorteio dispensado,
  remanejamento de polo, Retificação mais leve de data: frente B e registros da auditoria.
- O ato de restrição da disponibilidade pública (G-2): só desenhado.
- A correção do Cronograma de Edital cancelado (`doc/achado-cronograma-de-edital-cancelado.md`) e a
  inclusão dos documentos da `185` e da `187` no lote PDF/A
  (`doc/achado-pdfa-da-185-e-da-187-fora-do-verapdf.md`): trabalhos próprios, coordenados no plano.
- Validação semântica do texto, ou detecção de datas.
