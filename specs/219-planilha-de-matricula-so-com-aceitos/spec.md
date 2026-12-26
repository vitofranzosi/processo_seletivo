# Feature Specification: A planilha de matrícula só com quem foi aceito

**Feature Branch**: `claude/219-planilha-aceitos-9adfab`

**Created**: 2026-12-24

**Status**: Especificada, planejada, com tarefas, analisada e implementada em 24/12/2026. Duas premissas esperam
validação com quem opera a planilha, **antes de levar a produção** (P-1 e P-2).

**Input**: pedido do usuário de 24/12/2026, *"corrija todos seguindo fluxo sdd"*, sobre a auditoria da formalização do
mesmo dia (R2, R6 e o lado da planilha no R15). A regra é a alternativa B, com a frase da D, do
[estudo de 23/12](../../doc/estudo-exportacao-de-matriculas-e-convocacao-em-aberto-2026-12-23.md).

> **Faixa de identificadores.** Esta spec abre em **FR-12260**, **SC-5940** e **UX-3740**, faixa reservada em 24/12/2026
> para não colidir com a 218 e a 220, escritas em paralelo.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela feature. Uma decisão
> de outra feature, pelo assunto e pela feature.

## Por que esta feature existe

A planilha de matrícula leva ao Registro Acadêmico quem vai se matricular. Hoje ela leva também quem ainda não foi
aceito. Na auditoria, o pacote de documentos de um curso tinha 2 pessoas, e a planilha do mesmo curso, 4: uma com
documento pendente e outra sem decisão nenhuma. A tela não avisava.

O efeito contrário também acontece: basta **uma** pessoa em aberto sem Requerimento de Matrícula para a planilha do curso
inteiro ser recusada. A turma espera o prazo do último convocado.

As duas coisas têm uma causa só. A `031` diz "os convocados de uma chamada" (FR-433 dela) e não define se a chamada em
aberto conta. O código contou. É de setembro, anterior à conferência de documentos (`115`) e ao conjunto dos aptos para
formalização (`117`), que só tem quem foi aceito.

**Esta entrega faz a planilha e o pacote de documentos terem as mesmas pessoas**, e diz na tela quem ficou de fora.

### O que fica fora

- **A população do resultado definitivo.** Ela não olha convocação, e continua como está (P-3).
- **Um arquivo só com os novos.** Se a importação repetida duplicar gente no sistema acadêmico, ele passa a ser
  necessário, e pede especificação própria (P-2).
- **As telas da formalização**, que são da 218, e o pacote de documentos, que é da 220.
- **Levar o Requerimento ao setor da formalização**, decidido em 24/12 para uma especificação própria.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — O arquivo tem quem foi aceito, e ninguém mais (Priority: P1)

Quem exporta escolhe os convocados de um marco e recebe um arquivo com quem foi aceito ou regularizado.

**Why this priority**: é o defeito mais grave. A matrícula de quem não foi aceito pode ser feita com base no arquivo.

**Independent Test**: um curso com uma pessoa aceita, uma com documento pendente e uma sem decisão, as três com
Requerimento enviado. O arquivo tem uma linha.

**Acceptance Scenarios**:

1. **Given** uma pessoa aceita, uma com documento pendente e uma sem decisão, todas com Requerimento enviado, **When** o
   arquivo é gerado, **Then** ele traz só a aceita.
2. **Given** uma pessoa aceita e outra em aberto que não enviou o Requerimento, **When** o arquivo é pedido, **Then** ele
   sai com a aceita, sem recusa.
3. **Given** uma pessoa aceita sem Requerimento enviado, **When** o arquivo é pedido, **Then** ele é recusado e a recusa
   nomeia a pessoa, como hoje (FR-435 da `031`).
4. **Given** uma aceita que teve o aceite corrigido para indeferimento, **When** o arquivo é gerado de novo, **Then** ela
   não está nele.

---

### User Story 2 — Quem ficou de fora é dito antes do download (Priority: P1)

A tela diz quantas pessoas não vão no arquivo, quais são, pelo protocolo, e por quê.

**Why this priority**: com a US1, gerar um arquivo com parte da turma vira o caso normal. Sem a frase, um arquivo parcial
parece completo.

**Independent Test**: abrir a prévia no mesmo cenário e ler as duas pessoas de fora, com a razão, sem marca a confirmar.

**Acceptance Scenarios**:

1. **Given** duas convocações sem decisão, **When** a prévia abre, **Then** ela diz *"2 convocações ainda sem decisão não
   vão neste arquivo"*, com os dois protocolos, e o botão de baixar continua disponível.
2. **Given** uma pessoa que renunciou e espera o registro da comissão, **When** a prévia abre, **Then** o protocolo dela
   aparece com essa razão, e não como convocação sem decisão.
3. **Given** ninguém aceito e três convocações em aberto, **When** o arquivo é pedido, **Then** ele é recusado, e a
   recusa diz que ninguém pode ir no arquivo agora e quem está sem decisão.
4. **Given** um arquivo gerado com duas pessoas de fora, **When** alguém lê o registro da geração depois, **Then** o
   registro diz que duas ficaram de fora, sem dizer quem.

---

### User Story 3 — O nome do arquivo tem a hora certa (Priority: P2)

O arquivo gerado às 07:47 se chama `…-0747`, e não `…-1047`.

**Independent Test**: gerar o arquivo à noite, quando o dia em UTC já virou, e conferir a data e a hora do nome.

**Acceptance Scenarios**:

1. **Given** uma geração às 22:30 de 24/12 em Vitória, **When** o arquivo é baixado, **Then** o nome traz `20261224-2230`.
2. **Given** um resultado definitivo divulgado às 22:30 de 23/12, **When** a tela lista as populações, **Then** o rótulo
   diz 23/12.

---

### User Story 4 — Onde estão os documentos (Priority: P3)

Quem abre a planilha procurando os documentos das pessoas lê, ali mesmo, por onde eles saem.

**Independent Test**: abrir a tela e ler que os documentos saem por *Documentos para formalização*.

**Acceptance Scenarios**:

1. **Given** um Edital que pede o Requerimento, **When** a tela abre, **Then** ela diz que a planilha não traz os
   documentos e que eles saem pela página *Documentos para formalização*, do setor designado.

### Edge Cases

- **Aceita numa convocação e chamada depois por outra lista ou outro marco.** *(Desde a FR-11624 da `212`, 26/12/2026, a chamada
  aceita depois de a mais recente se encerrar também vale; o texto a seguir é o anterior.)* Vale a chamada mais recente, como na
  formalização (FR-3669 da `117`). Se a mais recente não terminou em aceite, a pessoa fica fora dos dois destinos, e a
  tela diz isso (FR-12263).
- **Convocação corrigida.** Vale a correção vigente, e a pessoa entra uma vez.
- **Renúncia tornada sem efeito pela comissão.** O aceite volta a valer, e a pessoa volta ao arquivo.
- **Aceite registrado ou desfeito entre a prévia e o download.** O arquivo mudaria, e o download é recusado, como já é
  com qualquer mudança no conteúdo (UX-060 da `031`).
- **Decisão que não muda o arquivo entre a prévia e o download**, como indeferir quem estava em aberto. O download segue,
  porque o arquivo é o que foi conferido; o registro guarda a contagem do instante da geração.
- **Certame grande, com dezenas em aberto.** Os protocolos aparecem agrupados por razão, e não um por linha.

## Requirements *(mandatory)*

### Quem entra

- **FR-12260**: Na população dos convocados de um marco, o arquivo MUST levar exatamente as pessoas **aptas para
  formalização** (FR-3669 da `117`) cuja chamada vale por aquele marco: desfecho vigente de aceite ou regularização, na
  convocação vigente da chamada mais recente, e nenhuma renúncia à espera de registro. A leitura MUST ser feita na hora.
- **FR-12261**: Quem tem convocação sem decisão MUST NOT entrar no arquivo, tenha ou não enviado o Requerimento, e MUST
  NOT impedir a geração para os aceitos.
- **FR-12262**: A recusa por falta de Requerimento enviado (FR-435 da `031`) MUST continuar valendo para quem vai no
  arquivo.

### Quem fica fora

- **FR-12263**: Antes do download, a tela MUST dizer quem não vai no arquivo, pelo protocolo e com a razão, que é uma de
  três: convocação ainda sem decisão; renúncia à vaga à espera de registro; aceite que não vale mais por este marco,
  porque a convocação mais recente é outra. Quem saiu do certame por desfecho MUST NOT ser listado, como hoje.
- **FR-12264**: A tela MUST NOT pedir confirmação por haver gente de fora.
- **FR-12265**: Se ninguém pode entrar e há gente de fora, a geração MUST ser recusada dizendo quem ficou de fora e por
  quê, e MUST NOT dizer que a população é vazia.
- **FR-12266**: O registro da geração MUST guardar quantas pessoas ficaram de fora, quando houver alguma, e MUST NOT
  guardar quem são.

### O que não muda, e o que se corrige junto

- **FR-12267**: A população de um resultado definitivo MUST continuar com a definição de hoje (FR-11263 da `208`).
- **FR-12268**: O nome do arquivo e a data no rótulo do resultado divulgado MUST usar a hora institucional, e não UTC.
- **FR-12269**: A tela MUST dizer que a planilha não traz os documentos das pessoas e que eles saem pela página
  *Documentos para formalização*, do setor designado. MUST NOT oferecer atalho para ela: quem exporta a planilha pode não
  ter a designação, e o atalho terminaria em recusa.

### Diretrizes de experiência

- **UX-3740**: A frase principal conta as convocações sem decisão no número certo, singular ou plural, e diz o que esperar:
  depois que a comissão registrar a decisão, gerar de novo. Quem exporta costuma não ser quem decide.
- **UX-3741**: A tela diz que o arquivo seguinte traz **todos** os aceitos, e não só os novos: é o que quem importa
  precisa saber antes da segunda importação.
- **UX-3742**: Os protocolos aparecem agrupados por razão, sem empurrar o resumo e o botão para o fim de uma lista longa.

### Key Entities

Nenhuma nova. A geração de arquivo (`031`) ganha a contagem no texto que já guarda sobre a população.

## Success Criteria *(mandatory)*

- **SC-5940**: No cenário com uma pessoa aceita, uma com documento pendente e uma sem decisão, a planilha aberta tem uma
  linha de dados, e a tela mostra os outros dois protocolos.
- **SC-5941**: A união das planilhas dos marcos de um Edital é igual ao conjunto dos aptos para formalização em todos os
  casos exercitados: aceite, regularização, em aberto, indeferimento, correção do aceite, correção da convocação, chamada
  posterior no mesmo marco, em outra lista e em outro marco, renúncia à espera e renúncia tornada sem efeito.
- **SC-5942**: Uma geração às 22:30 em Vitória produz nome com a data e a hora locais.
- **SC-5943**: O registro da geração diz quantas pessoas ficaram de fora e não contém protocolo nem nome.
- **SC-5944**: Uma pessoa em aberto sem Requerimento não impede o arquivo dos aceitos; uma aceita sem Requerimento impede.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim, para quem hoje exporta sem registrar o aceite no GPS: o aceite passa a vir
   antes da planilha (P-1). Registrar o aceite já era da comissão.
2. **Gera pendência para Minhas atividades?** Não. As convocações a decidir já aparecem lá, desde a `211`.
3. **Altera um fluxo existente?** Sim, o de exportar para matrícula. O arquivo pode sair antes de a turma toda ser
   decidida, e a tela diz quem falta.
4. **Muda tutorial ou ajuda contextual?** Muda a ajuda do campo *Quem entra no arquivo*. A Visão do Sistema descreve a
   planilha e fica por atualizar: está fora do alcance desta entrega.
5. **Pede procedimento novo?** Sim, a validar: gerar um arquivo com os primeiros aceitos e outro depois (P-2).

## Assumptions

- **P-1 — Ninguém exporta hoje sem registrar o aceite no GPS.** *Em aberto.* Se alguém o faz, a planilha dessa pessoa
  passa a ser recusada até o aceite ser registrado. A validar com quem opera a planilha.
- **P-2 — O sistema acadêmico aceita importar mais de uma vez.** *Em aberto.* O segundo arquivo repete quem foi no
  primeiro. Se a importação repetida duplicar gente, é preciso um arquivo só dos novos, que não existe. A validar com o
  Registro Acadêmico.
- **P-3 — A população do resultado definitivo fica como está.** Decidido no pedido.
- As duas premissas em aberto **não param a implementação**: o usuário mandou corrigir sabendo delas. Elas param a ida a
  produção.
