# Feature Specification: A organização do pacote da formalização

**Feature Branch**: `claude/220-pacote-da-formalizacao-14f91c`, sobre a `main` em `2e4eab76a`

**Created**: 2026-12-24

**Status**: Especificada, planejada e implementada em 24/12/2026, por ordem do usuário: *"corrija todos seguindo fluxo
sdd"*. **O formato ainda não foi visto pelo Registro Acadêmico** (P-1): é a premissa a validar antes de tratá-lo como
definitivo.

**Input**: a recomendação R11 da auditoria da formalização de 24/12/2026 (seções 6, 10 e 11), feita sobre o ZIP que o
setor recebe. O relatório está no commit local `4e48f0903`, em `doc/auditoria-formalizacao-2026-12-24.md`.

> **Faixa de identificadores.** Reservada a esta spec: os requisitos de **FR-12280** a doze mil trezentos e nove, os
> critérios de **SC-5950** a cinco mil novecentos e cinquenta e nove e as diretrizes de **UX-3745** a três mil
> setecentos e quarenta e nove. As decisões começam em `D-001`.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela feature; uma decisão
> de outra feature, pelo assunto e pela feature.

## Por que esta feature existe

O setor da formalização recebe um ZIP com os documentos de quem foi aceito (`117`). A auditoria baixou um e abriu. **O
conteúdo está certo; a organização dá trabalho:**

| O que se viu | O que custa a quem recebe |
|---|---|
| As pastas começam pelo protocolo, que é aleatório | procurar a pessoa uma a uma |
| Pessoas de cursos diferentes misturadas | separar à mão antes de distribuir |
| `historico.pdf` em toda pasta | fora da pasta, o arquivo não diz de quem é |
| No download avulso, o nome traz só o protocolo | abrir para saber |
| `manifesto.csv` junta o que serve ao trabalho com SHA-256 e identificadores | onze colunas para ler quatro |
| O Excel em português abre esse arquivo numa coluna só | importar à mão, ou desistir da relação |
| Dois pacotes no mesmo minuto têm o mesmo nome | um vira "(1)", e ninguém sabe qual é qual |

**Esta entrega muda a organização, e não o conteúdo.** Quem entra no pacote, quais documentos saem, quem pode baixar, a
verificação antes do download, o registro e a trilha continuam os da `117`.

### O que fica fora

- **As telas do setor**, a frase do resultado e o texto do histórico: são da `218`.
- **O Requerimento de Matrícula no pacote**: será da `221`. Aqui só se garante que ele caiba (FR-12302).
- **A planilha de matrícula**: é da `219`.
- **Quem está apto e a ordem da página**: continuam os da `117`.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Achar a pessoa e o documento sem abrir nada (Priority: P1)

Quem formaliza extrai o pacote e vê uma pasta por curso. Dentro dela, as pessoas estão pelo nome, em ordem alfabética.
Dentro de cada uma, o arquivo diz de quem é e o que é.

**Why this priority**: é o trabalho de todo dia. O setor atende por curso e procura por nome.

**Independent Test**: exportar pessoas de dois Perfis, extrair e localizar um documento lendo só os nomes.

**Acceptance Scenarios**:

1. **Given** um Edital com dois Perfis e aptos nos dois, **When** o setor exporta todos, **Then** o ZIP tem uma pasta por
   Perfil, com uma pasta `‹Nome› (‹protocolo›)` por pessoa, e cada arquivo se chama `‹Nome› - ‹documento›.pdf`.
2. **Given** um Edital com um Perfil só, **When** o setor exporta, **Then** as pastas das pessoas ficam na raiz.
3. **Given** um Edital com dois Perfis, **When** o setor exporta **uma pessoa só**, **Then** ela sai na mesma pasta em que
   sairia num pacote de todos.
4. **Given** duas pessoas com o mesmo nome no mesmo Perfil, **When** saem no pacote, **Then** cada uma tem a sua pasta,
   distinguida pelo protocolo.

---

### User Story 2 - Trabalhar com a relação no Excel (Priority: P1)

Quem formaliza abre a relação com dois cliques e vê uma linha por pessoa e uma coluna por documento: o que está no pacote
tem um ✓, e o que falta diz por quê. Dá para filtrar por curso e por quem não apresentou cada documento.

**Why this priority**: sem isso, a relação não é usada, e o setor confere arquivo por arquivo.

**Independent Test**: abrir a relação no Excel em português, sem importar.

**Acceptance Scenarios**:

1. **Given** a relação do pacote, **When** é aberta no Excel em português, **Then** cada campo cai na sua coluna, com os
   acentos certos.
2. **Given** um pacote parcial, **When** a relação é aberta, **Then** ela diz *parcial* e *N de M* no alto e traz as
   pessoas que ficaram de fora, com o motivo no documento que a tirou.
3. **Given** cinco pessoas com seis documentos definidos, **When** a relação é aberta, **Then** ela tem cinco linhas, e o
   nome de cada pessoa aparece uma vez.
4. **Given** a relação, **When** alguém procura SHA-256 ou identificador, **Then** não acha: eles estão na conferência
   técnica.

---

### User Story 3 - Conferir a integridade depois (Priority: P2)

Quem precisa provar que um arquivo é o que o GPS entregou abre a conferência técnica e encontra o caminho, o SHA-256 e os
identificadores que levam ao registro e à trilha.

**Why this priority**: é a garantia da `117`, que muda de arquivo e não pode se perder.

**Independent Test**: calcular o SHA-256 de cada PDF extraído e comparar com a conferência técnica.

**Acceptance Scenarios**:

1. **Given** um pacote, **When** se calcula o SHA-256 de cada PDF, **Then** todos conferem com a conferência técnica, pelo
   caminho.
2. **Given** o nome do arquivo baixado, **When** se compara com a conferência técnica, **Then** o fim do nome é o começo do
   identificador da exportação.

---

### User Story 4 - Guardar vários pacotes sem confundir (Priority: P2)

Quem baixa dois pacotes seguidos os guarda na mesma pasta, e nenhum toma o nome do outro.

**Independent Test**: exportar duas vezes no mesmo minuto e comparar os nomes.

**Acceptance Scenarios**:

1. **Given** duas exportações do mesmo Edital no mesmo minuto, **When** são baixadas, **Then** os nomes são diferentes, e
   nenhum traz nome, protocolo ou CPF de pessoa.

### Edge Cases

- **Dois Perfis cujos nomes ficam iguais depois de normalizados.** O segundo, na ordem do Edital, recebe `-2` (FR-12283).
- **Perfil com o nome de um dos arquivos da raiz.** Também recebe `-2`: pasta e arquivo não podem ter o mesmo nome.
- **Nome de Perfil longo.** O corte é no meio, porque o fim é o que distingue ("— Noturno", "— Vespertino") (FR-12291).
- **Nome de pessoa longo ou vazio.** O protocolo sai sempre inteiro; o nome se encurta, ou vira `sem-nome`.
- **Nome de documento longo.** Nos Editais do Cefor passa de cem caracteres. Ele se encurta no fim, com `…`; o nome
  inteiro está na relação.
- **Dois documentos que ficam iguais depois do corte.** Recebem `-2`, `-3`… na ordem do requisito, como na `117`.
- **Homônimos no download avulso.** Os dois arquivos se chamariam igual, porque o nome não traz mais o protocolo. No
  pacote, a pasta os distingue. É custo aceito do formato pedido, e um ponto da P-1.
- **Uma Retificação renomeia o Perfil entre dois pacotes.** O segundo sai com o nome novo.
- **Uma Retificação acrescenta o segundo Perfil.** Dali em diante o nível do Perfil aparece.
- **Dois requisitos com o mesmo nome** — um por curso, ou um na inscrição e outro na convocação. Viram uma coluna só, e a
  célula junta o que os dois dizem (FR-12304).
- **O arquivo da inscrição aproveitado na convocação.** Ele sai uma vez, pelo documento da convocação. A coluna do documento
  da inscrição diz onde ele está, e não *não se aplica* (FR-12304).
- **Excel em outro idioma.** Com separador regional de vírgula, a relação abre numa coluna. O caso do setor é o português.

---

## Requirements *(mandatory)*

### A. As pastas

- **FR-12280**: No pacote, os documentos de cada pessoa MUST ficar em `‹Perfil›/‹Nome› (‹protocolo›)/`.
- **FR-12281**: O nível do Perfil MUST aparecer quando o **Edital** tem mais de um Perfil, contadas todas as versões
  publicadas, e MUST NOT aparecer quando tem um só. O número de Perfis **do pacote** MUST NOT contar (D-001).
- **FR-12282**: O protocolo MUST sair inteiro no nome da pasta. O nome da pessoa é que se encurta.
- **FR-12283**: Perfis cujas pastas ficariam iguais, sem distinguir caixa, MUST receber `-2`, `-3`… na ordem dos Perfis do
  Edital. Nenhuma pasta de Perfil MUST ter o nome de um arquivo da raiz.

### B. Os arquivos

- **FR-12284**: Cada documento MUST se chamar `‹Nome› - ‹documento›.pdf`, no pacote e no download avulso, com o nome do
  documento que o Edital publica. O nome do arquivo que o candidato enviou MUST NOT ser usado (D-002).
- **FR-12285**: Quando os dois não couberem, o nome da pessoa e o do documento MUST ser encurtados, com `…` no ponto do
  corte, e nenhum dos dois MUST sumir. A colisão entre arquivos da mesma pessoa segue a FR-3712 da `117`.

### C. Os nomes são seguros

- **FR-12290**: As normalizações da FR-3712 da `117` MUST valer para os três níveis: Perfil, pessoa e arquivo. Além
  delas, caractere fora do plano básico do Unicode MUST ser trocado por `-`, porque o Windows o conta em dobro.
- **FR-12291**: Nome de Perfil acima do limite MUST ser cortado no meio, preservando o começo e o fim.
- **FR-12292**: O caminho inteiro dentro do pacote MUST ter no máximo **160 caracteres**, e o nome do pacote, sem `.zip`,
  no máximo **58**. Juntos, cabem nos 259 do Windows quando o pacote é extraído em *Downloads* de um usuário de até 20
  caracteres (D-003).
- **FR-12293**: Nenhuma entrada MUST sair da pasta da pessoa, qualquer que seja o conteúdo dos nomes. Só os dois arquivos
  da FR-12294 ficam na raiz além das pastas.

### D. Os dois arquivos da raiz

- **FR-12294**: O pacote MUST trazer na raiz `Relação de pessoas e documentos.csv` e `Conferência técnica.csv`, no lugar
  do `manifesto.csv`.
- **FR-12295**: A **relação** MUST ter um cabeçalho curto — Edital, resultado com *"N de M"*, alcance, quando e por quem foi
  gerado, e o que o ✓ quer dizer —, uma linha em branco e **uma linha por pessoa** considerada, **inclusive as não
  incluídas**, com: Perfil, nome, protocolo, *No pacote* (sim ou não) e **uma coluna por documento** (D-007). MUST NOT ter
  SHA-256, identificador, caminho, nome de arquivo nem data.
- **FR-12296**: As pessoas da relação MUST sair por Perfil, na ordem do Edital, e em ordem alfabética dentro dele, sem que
  acento ou caixa mude a posição.
- **FR-12297**: A **conferência técnica** MUST ter o cabeçalho completo da FR-3687 da `117` — com a versão da definição e o
  identificador da exportação — e uma linha por documento de cada pessoa da relação, na mesma ordem de pessoas, com:
  protocolo, chamada, requisito, momento, situação, caminho no pacote, SHA-256, envio, conferência, identificador do
  requisito e identificador do documento.
- **FR-12298**: Os dois MUST ser UTF-8 com BOM, separados por **ponto e vírgula**, com as aspas da RFC 4180 (D-004). Toda
  célula que comece por caractere de fórmula MUST ser neutralizada, como na FR-3713 da `117`.
- **FR-12299**: Nenhum dos dois MUST trazer CPF, contato, modalidade, nome original do arquivo ou motivo da conferência.

- **FR-12303**: Na relação, a célula de um documento MUST dizer **✓** só quando o arquivo está no pacote e a comissão o
  conferiu, e **✓ sem conferência** quando está no pacote e veio da inscrição. O Requerimento de Matrícula, que ninguém
  confere, diz **✓ declarado** (`221`, FR-12332). Em qualquer outro caso MUST dizer a situação
  por extenso, a mesma da conferência técnica. Nenhuma célula MUST ficar vazia.
- **FR-12304**: As colunas de documento MUST ser as dos documentos que se aplicam a alguém da relação, na ordem do Edital,
  com os da inscrição antes. Requisitos de mesmo nome MUST dividir a coluna. O arquivo da inscrição que a convocação
  aproveitou MUST apontar, na coluna dele, o documento em que saiu.

### E. O nome do pacote

- **FR-12300**: O arquivo baixado MUST se chamar `formalizacao-‹edital›-‹AAAAMMDD-HHMM›-‹exportação›.zip`, ou
  `…-parcial.zip`, em que `‹exportação›` são os seis primeiros caracteres do identificador da exportação (D-005). MUST NOT
  trazer dado pessoal.

### F. O que não muda

- **FR-12301**: Duas exportações do mesmo alcance, sem mudança, MUST produzir entradas de documento idênticas, em nome,
  ordem, data e bytes. O resumo e o comprovante da verificação MUST continuar conferindo como na `117`.
- **FR-12302**: A montagem do nome e a inclusão no pacote MUST NOT supor que o documento foi enviado pelo candidato: um
  documento gerado pelo sistema entra pelos mesmos passos, sem mecanismo novo (D-006).

### Diretrizes de texto

- **UX-3745** — **Título de coluna em português de quem trabalha**: *No pacote* e o nome do documento, como o Edital o
  publica. O vocabulário técnico (*requisito*, *SHA-256*, *identificador*) fica na conferência técnica.
- **UX-3746** — **O nome do arquivo da raiz diz para que ele serve**, e não o formato: *Relação de pessoas e documentos*, e
  não *manifesto*.
- **UX-3747** — **O ✓ quer dizer a mesma coisa na tela e no arquivo.** Ele é só do que a comissão conferiu, como na tela do
  setor (`218`), e a falta se escreve: uma célula vazia confundiria a pendência com o que não se pede à pessoa.

### Key Entities

Nenhuma nova, e nenhuma mudança de banco.

## Success Criteria *(mandatory)*

- **SC-5950**: Num pacote com dois Perfis, todo arquivo diz, só pelo nome, a pessoa e o documento; e toda pasta de pessoa
  está sob o Perfil dela.
- **SC-5951**: A relação abre no Excel em português com cada campo na sua coluna, sem importação.
- **SC-5952**: O SHA-256 de cada arquivo confere com a conferência técnica pelo caminho, e toda entrada de documento tem
  exatamente uma linha nela.
- **SC-5953**: Com nomes hostis de Perfil, de pessoa e de documento, nenhuma entrada sai da pasta da pessoa, nenhum caminho
  passa de 160 caracteres, nenhum se repete e nenhuma célula começa uma fórmula.
- **SC-5954**: Duas exportações iguais dão entradas de documento idênticas; no mesmo minuto, dão nomes de pacote diferentes.
- **SC-5955** *(com pessoas)*: um servidor do Registro Acadêmico acha o documento de uma pessoa e filtra a relação por curso
  sem ajuda.

## Decisões

### D-001 — O nível do Perfil depende do Edital, e não do pacote

Se dependesse do pacote, a mesma pessoa sairia em `Logística/Heitor (…)` numa leva e em `Heitor (…)` na outra, e o setor
que extrai as duas no mesmo lugar teria duas organizações. Pelo Edital, o caminho é o mesmo em toda exportação. Com um
Perfil só no Edital, a pasta seria um clique a mais sem informação. **Rejeitado:** mostrar sempre.

### D-002 — O nome do documento, e não a chave

A `117` usava a chave do requisito. Ela é o nome do documento sem acento, com hífens, e nos Editais do Cefor chega a cem
caracteres: não é mais curta, e se lê pior. O nome também é o que a tela, a relação e o Edital mostram. Continua sendo
valor do sistema.

### D-003 — 160 para o caminho, 58 para o nome do pacote

O Windows aceita 259 caracteres no caminho completo. `C:\Users\` (9), o usuário (até 20), `\Downloads\` (11), a pasta do
pacote (58), a barra (1) e o caminho interno (160) somam 259. A `117` chegava a 161 com um nível a menos.

Os limites por nível são 50 para o Perfil e 60 para a pasta da pessoa; o arquivo fica com o que sobra, até 80 e nunca menos
de 48. Assim o corte só acontece quando o caminho precisa. **O que isso não cobre:** extrair numa pasta mais funda, como a
do OneDrive institucional, ainda pode passar do limite com nomes longos.

### D-004 — Ponto e vírgula, testado

Em 24/12/2026, no Excel para Mac em português (Brasil), o mesmo conteúdo foi aberto com os dois separadores: com
[vírgula](capturas/excel-com-virgula.jpg), tudo caiu na coluna A; com [ponto e vírgula](capturas/excel-com-ponto-e-virgula.jpg),
cada campo na sua, com acentos e datas certos. O Excel para Windows usa o mesmo separador regional, e **não foi testado**.

**Rejeitados:** a linha `sep=;`, que aparece como dado nos outros programas; e o `.xlsx`, que resolveria o separador, mas
traria um segundo formato para neutralizar e para manter idêntico entre exportações.

### D-005 — O identificador da exportação no nome, e não os segundos

Segundos ainda repetem quando duas pessoas do setor exportam juntas. O começo do identificador não repete na prática — uma
chance em dezesseis milhões, e só no mesmo minuto — e leva do arquivo à conferência técnica, que o traz inteiro.

### D-006 — O Requerimento cabe sem abstração

O nome do arquivo se monta de pares *(identificador, nome do documento)*, e o pacote aceita qualquer conteúdo com caminho,
data e tamanho. A `221` acrescenta um par e um conteúdo. Criar agora um tipo "documento gerado" seria adivinhar o que ela
precisa.

### D-007 — A relação em matriz, com uma linha por pessoa

A primeira redação desta spec dava à relação uma linha por documento, com datas e nome do arquivo. O usuário pediu a matriz em
24/12/2026: o nome não se repete, e quem está incompleto se vê de uma vez. No pacote de exemplo, são cinco linhas em vez de
trinta. **O que sai da relação** — envio, conferência e nome do arquivo — continua na conferência técnica, com uma linha por
documento.

**Custo aceito:** o nome do documento vira título de coluna, e o CSV não guarda largura nem quebra de linha. Com nomes longos,
o setor alarga a coluna à mão. É um ponto da P-1, e o motivo que justificaria rever o `.xlsx` da D-004.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não.
2. **Gera pendência para Minhas atividades?** Não.
3. **Altera um fluxo existente?** Não muda passo nenhum: muda o que há dentro do arquivo baixado e o nome dele.
4. **Muda tutorial ou ajuda contextual?** Não há ajuda que descreva o interior do pacote. O histórico da página diz *"com o
   manifesto"*, texto que é da `218`.
5. **Pede procedimento novo?** Avisar o setor de que as pastas mudaram, e fazer a validação da P-1.

## Assumptions

- **P-1 — O formato serve ao Registro Acadêmico.** Ninguém do setor o viu. O usuário mandou seguir em 24/12/2026. A validar:
  a pasta por Perfil, o nome antes do protocolo, o corte dos nomes longos, o homônimo no download avulso, a relação em matriz
  e a largura das colunas dela.
- **P-2 — O setor usa Excel em português.**
- **Não há produção**, e nenhum pacote antigo é relido pelo sistema: o ZIP não é guardado.

## Requisitos da `117` que esta spec revê

Emendados no arquivo dela, com a redação anterior preservada: FR-3677, FR-3686, FR-3687, FR-3712 e FR-3713. Onde outro
texto da `117` diz *manifesto*, leem-se os dois arquivos da FR-12294.
