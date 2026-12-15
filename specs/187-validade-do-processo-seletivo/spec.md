# Feature Specification: Validade do processo seletivo

**Feature Branch**: `claude/gps-audit-validity-process-7052e1`, sobre a `main` em `29278f4c`

**Created**: 2026-12-15

**Status**: Draft

**Input**: a auditoria
[`doc/auditoria-validade-do-processo-seletivo-2026-12-15.md`](../../doc/auditoria-validade-do-processo-seletivo-2026-12-15.md)
e as decisões do usuário de 15/12/2026 registradas nela (*Decisões do usuário, de 15/12/2026*).

> **Faixa de identificadores.** Esta spec abre em **FR-8900**, **SC-3100** e **UX-1100**. O teto foi
> medido em 15/12/2026 na `main` (`29278f4c`), nas worktrees desta máquina e nos PRs abertos (nenhum):
> o requisito funcional oito mil oitocentos e trinta e cinco, o critério três mil e cinquenta e a
> diretriz mil e noventa e cinco. A pasta `187` não existe em nenhum desses lugares. As decisões
> começam em `D-001`.
>
> **A ampliação de 15/12** (D-012) continua as mesmas faixas: **FR-8950** a **FR-8962**, **SC-3109** a
> **SC-3112**, **UX-1107** a **UX-1110** e **D-012** a **D-018**, livres na mesma medição.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela
> feature ("a FR-8628 da `184`"). Uma decisão de outra feature é citada pelo assunto e pela feature,
> nunca pelo número.

---

## Por que esta feature existe

Os Editais do Cefor declaram por quanto tempo o certame produz efeito. Os de bolsista dizem *"2 (dois)
anos, a contar da data de publicação da homologação do resultado final, podendo ser prorrogado uma
única vez, por igual período"* (140/2025, 146/2025, 14/2026, 89/2026, 90/2026). O 173/2025 diz o
mesmo prazo, sem prorrogação. Os FIC dizem *"06 (seis) meses, contado a partir da data de publicação
do resultado final, prorrogável por igual período"* (158/2024, 125/2024, 58/2026, 59/2026, 77/2026,
78/2026).

No GPS essa cláusula é só texto. A seção "Prazo de validade" sai no PDF, mas nada a lê. Nenhuma
operação de convocação ou de ocupação confere qualquer limite de tempo do certame. Com o Processo
ativo, o GPS convoca, chama suplente e acrescenta vaga a qualquer tempo, inclusive depois de vencida
a validade que o próprio Edital publicou. A única barreira é encerrar o Processo, e ela corta também
o que ainda vale. A lacuna tem nome desde setembro (P-3) e foi deixada fora de escopo nas specs
`016`, `019`, `097`, `130` e `184`.

Esta feature faz o GPS **respeitar operacionalmente** a validade que o Edital estabelece. Ela tem três
peças:

- **a regra**, declarada na composição e publicada no Edital;
- **os fatos de execução**: o início da validade e as prorrogações, como atos auditáveis;
- **a condição derivada**: não estruturada, aguardando início, vigente ou expirada. Ela é lida pelos
  atos de provimento e pelas telas, e nunca vira estado do Edital ou do Processo.

---

## Clarifications

### Session 2026-12-15

Decisões do usuário sobre a auditoria, que não se reabrem aqui:

- Q: A expiração recusa ou só adverte ato novo de provimento? → A: **Recusa.** Convocação nova,
  chamada de suplente, substituição que é provimento novo e acréscimo de vagas são recusados depois do
  término. Os atos de continuidade seguem: documentos, desfecho, recurso, formalização, requerimento e
  exportação. A vaga não preenchida segue quando é destinação. Isto revê a decisão sobre o prazo
  final das convocações da `097`, cuja justificativa histórica fica preservada (D-002).
- Q: Como se fixa o início? → A: Por **registro explícito** da comissão, com sugestão fundamentada
  pelo GPS. A data é a do fato, e não a do registro. Nunca se deriva da última definitiva nem da data
  planejada no Cronograma. A omissão do registro não pode contornar a regra (D-004).
- Q: Prorrogação depois de expirar? → A: **Não disponível** no fluxo ordinário, sem override. Não é
  interpretação jurídica universal (D-008).
- Q: "Prorrogável por igual período", sem número de vezes? → A: **Preservar a indeterminação.** A
  primeira prorrogação é permitida; as seguintes não, sem definição institucional. A redação nunca
  diz "uma única vez" se o Edital não o disse (D-007).
- Q: Formas sem evidência? → A: **Fora**: data fixa, contagem a partir da publicação do Edital,
  período diferente, validade por Perfil e reuso em nova oferta.
- Q: Alerta, legados e rótulos? → A: Alerta com **60 dias** pelo Centro e pelo Andamento.
  Legados estruturáveis por Retificação. "Não estruturada" nunca é "ilimitada". Rótulos: "Validade do
  processo seletivo", "Início da validade", "Término da validade", "Registrar início da validade",
  "Registrar prorrogação".
- Q: Retificação depois do início? → A: A regra da janela recursal (a Retificação que concede
  alcança, a que encurta não) vale só como referência; investigar caso a caso. A Retificação nunca
  reativa certame expirado nem invalida ato regular (D-009).
- Q: Texto livre × regra? → A: A regra estruturada é a **fonte primária** da redação; o texto é
  complemento, sem duplicar nem contradizer, e sem interpretação automática (D-006).
- Q: Encerrado × validade? → A: Dimensões independentes, e a interface comunica as combinações
  sem coluna nova na lista de Processos.
- Q: Quando a regra está declarada e o início não foi registrado, quando o GPS passa a exigir o
  registro antes de convocar? → A: **Por recorte**: só em ato de provimento num recorte cuja ordem já
  saiu em definitiva (D-004, FR-8923, FR-8924).
- Q: Depois do início registrado, o que fazer com a Retificação que encurta, retira a prorrogação ou
  muda o marco? → A: **Recusar**, nomeando o início; a que concede é aceita e alcança (D-009,
  FR-8937).
- Q: O registro do início gera documento público próprio? → A: **Não.** É registro auditável ligado
  à publicação definitiva ou ao ato externo anexado; o portal mostra o início e o fundamento (D-011,
  FR-8915).

### Session 2026-12-15 — ampliação às superfícies de gestão

Encaminhamento do usuário depois da primeira entrega, que não se reabre aqui. A validade é dimensão
transversal do domínio, e não funcionalidade da convocação; a evolução fica na própria 187 (D-012).

- Q: O que fazer com o Histórico do Edital que não mostra o início nem a prorrogação? → A: **Corrigir
  no PR #604**, como defeito da implementação (FR-8953).
- Q: Relatórios, Lista de Processos e Agenda ficam para specs futuras? → A: **Não.** Entram agora, na
  187: o Relatório do Edital e o PDF dele, a relação de documentos, a Lista de Processos com o sinal e
  um filtro de validade, o Relatório consolidado e a Agenda (FR-8950 a FR-8961).
- Q: Como é o filtro da Lista? → A: **Dimensão independente da situação administrativa**, combinável
  com as abas e a busca, sem coluna nova. Um Edital encerrado com validade vigente tem de ser
  encontrável e compreensível (FR-8951, UX-1108).
- Q: E a vitrine pública? → A: **Sem filtro público** sem evidência de utilidade; avaliar se a
  sinalização basta para distinguir encerramento de expiração (FR-8961, D-018).
- Q: E o Kit de Divulgação? → A: **Inalterado**, salvo inconsistência concreta.
- Q: Onde mora a conta? → A: **Uma fonte só**: término, condição, prorrogações e o limiar de 60 dias
  não se duplicam em nenhuma superfície (FR-8962).

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Declarar a validade na composição e publicá-la no Edital (Priority: P1)

Quem elabora um Edital de bolsista escolhe, na seção da validade, que o prazo conta da publicação da
homologação do resultado final, informa 2 anos e marca "uma única vez, por igual período". A prévia
mostra a frase que sai no Edital. O texto complementar recebe só o fundamento ("conforme art. 14 da
Portaria Capes nº 309/2024"). A Revisão mostra a regra que vai produzir efeito. Publicado, o PDF traz
a cláusula gerada seguida do complemento, e o portal mostra a regra.

**Why this priority**: sem a regra publicada nada mais existe. É também a peça que conserta a
contradição entre o que o Edital diz e o que o GPS faz.

**Independent Test**: compor, publicar e ler a cláusula no PDF, na Revisão, no Centro e no portal, sem
nenhum ato de execução.

**Acceptance Scenarios**:

1. **Given** um Edital em elaboração, **When** quem elabora escolhe "Contada da publicação da
   homologação do resultado final", 2 anos e "uma única vez", **Then** a prévia diz exatamente a frase
   que sai no PDF, com "homologação do resultado final", e não "resultado final".
2. **Given** a opção "Prorrogável por igual período, sem número de vezes declarado", **When** quem
   elabora confere a prévia, **Then** a frase diz "prorrogável por igual período" e **não** diz "uma
   única vez".
3. **Given** a opção "Não estruturada", **When** quem elabora confere, **Then** só o texto livre da
   seção aparece, como hoje, e nenhum campo estruturado é mostrado.
4. **Given** a regra estruturada e um texto complementar que menciona um prazo em meses ou anos,
   **When** a Revisão é aberta, **Then** ela adverte, sem impedir, que o complemento parece repetir o
   prazo, e mostra lado a lado a cláusula gerada e o complemento.
5. **Given** o Edital publicado, **When** o candidato abre a página da seleção, **Then** encontra a
   regra da validade e o aviso de que o término depende do resultado final.

---

### User Story 2 - Registrar o início da validade a partir das publicações definitivas (Priority: P1)

Publicado o resultado definitivo, o Centro do Edital mostra a pendência "Registrar início da
validade". A comissão abre o registro. O GPS lista as publicações definitivas vigentes de cada
recorte, com data, e sugere a data do fato que inicia a contagem. A comissão confirma a sugestão, ou
escolhe outra das publicações listadas, ou informa um ato institucional externo (por exemplo, a
homologação publicada fora do GPS), com data e referência ao documento. A conferência mostra o início, o término
que resulta e a regra que o fundamenta. Confirmado, o Centro passa a "Vigente".

**Why this priority**: sem o início não há término. A decisão do usuário exige que a ausência do
registro não sirva de contorno da regra.

**Independent Test**: num Edital com a regra e com uma publicação definitiva, registrar o início e ver
o término calculado no Centro e no portal.

**Acceptance Scenarios**:

1. **Given** um Edital com regra e sem nenhuma definitiva, **When** a comissão abre o Centro, **Then**
   a validade aparece como "Aguardando o resultado final", sem pendência e sem botão de registro.
2. **Given** uma definitiva publicada em 15/03/2027 e a regra de 2 anos, **When** a comissão registra
   o início sugerido, **Then** o início é 15/03/2027 e o término 15/03/2029, e o registro grava as
   publicações citadas, o autor, o instante do registro e o motivo.
3. **Given** três definitivas em dias diferentes, **When** o registro é aberto, **Then** as três
   aparecem com a data de cada uma, e a sugestão é a mais recente, com o motivo da sugestão escrito.
4. **Given** um ato externo de homologação, **When** a comissão o informa com data e referência,
   **Then** a data não pode ser futura nem anterior à primeira publicação definitiva do Edital.
5. **Given** o início registrado, **When** o registro é aberto de novo, **Then** a ação disponível é
   "Corrigir o início da validade", com motivo, e não um segundo registro.

---

### User Story 3 - O GPS recusa ato novo de provimento fora da validade (Priority: P1)

Com a validade expirada, a comissão tenta chamar um suplente. O GPS recusa e diz por quê: a validade
terminou em 15/03/2029, conforme a regra publicada e o início registrado. A convocada da semana
anterior à expiração continua a enviar documentos. A conferência, o desfecho e a formalização
seguem. A recusa também alcança o acréscimo de vagas e a convocação de titulares.

Antes disso, com a regra estruturada, uma definitiva vigente no recorte e o início ainda não
registrado, a tentativa de convocar é recusada com o encaminhamento "Registrar início da validade".
Nos recortes ainda sem definitiva, a convocação segue como hoje.

**Why this priority**: é o efeito operacional que a decisão do usuário exige.

**Independent Test**: com o relógio depois do término, tentar convocar, chamar suplente e acrescentar
vaga (recusados), e apresentar documento de uma convocação anterior (aceito).

**Acceptance Scenarios**:

1. **Given** a validade expirada, **When** a comissão chama suplente, substitui, convoca titulares,
   acrescenta vagas pela `097` ou pela `184`, ou registra chamada externa com data do ato depois do
   término, **Then** cada ato é recusado com `validade_expirada` e a data do término.
2. **Given** a validade expirada e uma convocação feita durante a validade com prazo ainda aberto,
   **When** a convocada apresenta documento e a comissão confere e desfecha, **Then** tudo é aceito.
3. **Given** a validade expirada, **When** a comissão corrige uma convocação feita durante a validade
   (sucessão da mesma convocação, com motivo), **Then** a correção é aceita.
4. **Given** a validade expirada, **When** a comissão declara uma vaga não preenchida, **Then** a
   declaração é aceita, porque é destinação e não provimento.
5. **Given** a regra estruturada, sem início registrado e com definitiva vigente no recorte, **When**
   a comissão tenta convocar nesse recorte, **Then** o GPS recusa com `inicio_da_validade_nao_registrado`
   e oferece o caminho para o registro.
6. **Given** a regra estruturada, sem início e sem definitiva no recorte, **When** a comissão chama um
   suplente depois de uma desistência anterior ao resultado final, **Then** o ato segue.
7. **Given** um Edital sem regra estruturada, **When** qualquer ato de provimento é feito, **Then** o
   comportamento é o de hoje, e nenhuma tela afirma que a validade é ilimitada.
8. **Given** a expiração às 23h59min59s do dia do término, **When** a convocação é confirmada nesse
   segundo, **Then** é aceita; no segundo seguinte, recusada. O instante que decide é o do ato.

---

### User Story 4 - Prorrogar a validade pelo ato que o Edital autoriza (Priority: P1)

Faltando 45 dias para o término, o Centro mostra "A validade termina em 15/03/2029". A comissão abre
"Registrar prorrogação". A conferência mostra o término vigente, a regra que autoriza, o novo término
(15/03/2031), as prorrogações usadas e as restantes, a autoridade signatária e o motivo. Avisa que o
ato é publicado e não se desfaz. Confirmado, o GPS compõe o documento do ato, publica-o entre os
documentos do Edital, e o término passa a 15/03/2031.

**Why this priority**: os Editais de bolsista dependem da prorrogação para os dois anos seguintes.

**Independent Test**: prorrogar uma vez, ver o término novo, o documento no portal e a segunda
tentativa recusada.

**Acceptance Scenarios**:

1. **Given** a regra "uma única vez" e nenhuma prorrogação, **When** a comissão prorroga, **Then** o
   término novo conta do término anterior, de data a data, e o ato fica na trilha e no portal.
2. **Given** uma prorrogação já feita sob "uma única vez", **When** a comissão tenta outra, **Then** é
   recusada com `prorrogacao_esgotada`.
3. **Given** a regra "vezes não declaradas" e uma prorrogação feita, **When** a comissão tenta outra,
   **Then** é recusada com `prorrogacao_sem_definicao_institucional`, e a tela explica que o Edital não
   diz quantas vezes e que a segunda depende de definição institucional.
4. **Given** a regra "não prevista", **When** a comissão abre o Centro, **Then** não há ação de
   prorrogação, e a validade diz "Prorrogação: não prevista no Edital".
5. **Given** a validade expirada, **When** a comissão procura a prorrogação, **Then** a ação não está
   disponível, e uma tentativa direta é recusada com `validade_expirada`.
6. **Given** duas prorrogações enviadas ao mesmo tempo, **When** o GPS as processa, **Then** uma
   grava e a outra recebe conflito; a mesma chave de idempotência devolve o ato já gravado.
7. **Given** o início em 31/08/2026, 6 meses e uma prorrogação, **When** o término é calculado,
   **Then** é 28/02/2027 e, prorrogado, 31/08/2027. A prorrogação conta do término anterior pela regra
   de data a data, sem herdar o ajuste de fim de mês.

---

### User Story 5 - Ver a validade junto do estado administrativo, na gestão e no portal (Priority: P2)

O Edital 90/2026 está encerrado: as inscrições, as avaliações e o resultado acabaram. A reserva vale
até 15/03/2029. A página do Edital mostra "Encerrado" e, logo abaixo, o bloco "Validade do processo
seletivo": cadastro de reserva vigente, início, término, prorrogação prevista e o limite potencial com
a prorrogação. O candidato da reserva vê, na página da seleção, "Encerrado" e "Validade até
15/03/2029". Quem encerra o Processo é advertido de que a validade vai até 15/03/2029 e de que encerrar
impede as convocações que ela ainda permitiria.

**Why this priority**: sem isso "Encerrado" leva gestor e candidato a crer que a reserva acabou.

**Independent Test**: encerrar um Edital com validade vigente e conferir a página do Edital, o Centro,
o portal e a confirmação do encerramento do Processo.

**Acceptance Scenarios**:

1. **Given** um Edital encerrado com validade vigente, **When** a gestão abre a página do Edital,
   **Then** vê o estado administrativo e a validade como duas informações separadas.
2. **Given** a validade expirada e convocações com prazo em curso, **When** a gestão abre o Centro,
   **Then** vê "Validade expirada em dd/mm" e as providências ainda em aberto.
3. **Given** faltam 60 dias ou menos para o término, **When** a gestão abre o Centro, o Andamento ou a
   lista de Processos, **Then** vê "Validade termina em dd/mm" no lugar de sinal que já existe, sem
   coluna nova.
4. **Given** a validade vigente, **When** a gestão pede para encerrar o Processo, **Then** a
   confirmação diz a data do término e que o encerramento impede convocações que a validade ainda
   permitiria.
5. **Given** a validade expirada, **When** o candidato abre a página da seleção, **Then** continua
   encontrando o Edital, os resultados, as convocações e os atos, e lê "Validade encerrada em dd/mm".

---

### User Story 6 - Estruturar a validade de um Edital já publicado (Priority: P3)

O 89/2026 foi publicado antes desta feature, com a validade só no texto. Por Retificação, quem
elabora acrescenta a regra fiel ao texto publicado, com o mesmo marco, duração e prorrogação. A
Retificação passa pela autoridade e pelo motivo de sempre. Depois, a comissão registra o início pela
definitiva já publicada. Os atos feitos antes continuam válidos.

**Why this priority**: os Editais de bolsista de 2025 e 2026 estão em plena validade, mas é um caminho
de exceção.

**Independent Test**: acrescentar a regra por Retificação a um Edital publicado sem ela e registrar o
início.

**Acceptance Scenarios**:

1. **Given** um Edital publicado sem regra, **When** uma Retificação acrescenta a regra, **Then** a
   versão consolidada a traz, e a publicação original continua legível como era.
2. **Given** uma convocação feita antes da Retificação, **When** o início é registrado e a validade
   resulta expirada, **Then** a convocação anterior não é desfeita nem recusada retroativamente.

---

### User Story 7 - Gerir a validade em escala (Priority: P2)

A gestora acompanha quarenta Editais de bolsistas, cada um com cadastro de reserva válido por dois
anos. Na Lista de Processos, ela escolhe "Validade: termina em até 60 dias" e vê só os Processos com
algum Edital nessa situação, cada Edital com "Validade termina em 20/01/2027" na própria linha. Troca
para "Encerrados" e o filtro continua: são os certames encerrados cuja reserva ainda vale. No relatório
do Edital, a seção da validade diz a regra, o início, o término original e o vigente, e cada
prorrogação com o documento. O consolidado da unidade diz quantos Editais do conjunto estão em cada
condição. A Agenda mostra, no dia 20/01/2027, "Término da validade — Edital 58/2026", marcado como
prazo derivado, e não como Evento do cronograma. Depois de uma prorrogação, a data muda em todas essas
telas ao mesmo tempo.

**Why this priority**: controlar a validade sem os instrumentos para geri-la em escala obriga a abrir
Edital por Edital — exatamente o que o registro estruturado existia para evitar.

**Independent Test**: com Editais em cada condição, conferir o filtro em cada aba e com busca, o
relatório e o PDF de um Edital prorrogado, o consolidado da unidade e a Agenda, antes e depois de uma
prorrogação.

**Acceptance Scenarios**:

1. **Given** Editais em cada condição, **When** a gestão escolhe um valor do filtro de validade,
   **Then** a lista mostra só os Processos com ao menos um Edital, não cancelado, naquela condição, e
   as contagens das abas passam a contar com o filtro.
2. **Given** o filtro "Vigente" e a aba "Encerrados", **When** a lista abre, **Then** mostra os
   Processos encerrados com Edital de validade vigente, com o estado e a validade lidos juntos.
3. **Given** um Edital prorrogado, **When** a gestão emite o relatório do Edital, **Then** a página e o
   PDF dizem a regra, o início com o fundamento, o término original, o vigente, cada prorrogação e o
   documento dela, que também está na relação de documentos.
4. **Given** o Histórico do Edital, **When** a comissão registra, corrige o início ou prorroga,
   **Then** cada registro aparece nele com rótulo próprio.
5. **Given** um Edital com término determinável, **When** a gestão abre a Agenda no mês do término,
   **Then** vê um só marco "Término da validade", com a natureza dita, que leva ao Edital; depois de
   uma prorrogação, o marco muda de dia e não se duplica.
6. **Given** um Edital encerrado na vitrine pública com validade vigente, **When** o candidato o vê,
   **Then** o cartão diz a validade ao lado de "Edital encerrado".

---

### Edge Cases

- **Mês sem o dia equivalente.** 31/08 + 6 meses = 28/02 (29/02 em ano bissexto). 29/02/2028 + 1 ano =
  28/02/2029. A prorrogação conta do término anterior, e não acumula ajustes indevidos: ela é calculada
  sobre o **início** com o dobro do período (D-005).
- **Fuso.** O dia do término é data civil na zona institucional. O fim é o último instante desse dia,
  e nunca um `+N dias` sobre o instante.
- **O resultado final corrigido.** A sucessão de uma definitiva não move o início. A comissão corrige o
  início com motivo, se entender que deve (D-010).
- **O início corrigido depois da prorrogação.** Recusado: a prorrogação citou o término que a
  autoridade assinou.
- **O início corrigido que torna a validade expirada.** Aceito, com a consequência mostrada antes da
  confirmação. Nada feito antes é desfeito.
- **O início corrigido depois de expirada.** Recusado: corrigir não reativa.
- **Retificação da regra.** Os casos estão na D-009.
- **Edital cancelado.** A validade não se aplica. O bloco mostra o cancelamento, e nenhum ato de
  validade é aceito.
- **Processo encerrado.** A barreira do Processo continua valendo antes de qualquer conferência de
  validade.
- **Chamada externa (`184`) registrada depois da expiração.** Confere-se a **data do ato externo**,
  e não o instante do registro: o ato praticado durante a validade é história, e entra.
- **Reaproveitamento.** Copia a regra; nunca o início nem as prorrogações.
- **Importação (`183`).** Aceita a regra; nunca cria início nem prorrogação.
- **"Prazo de validade" e prazo de inscrição prorrogado.** São conceitos distintos, com rótulos
  distintos em toda tela e documento.

---

## Requirements *(mandatory)*

### A regra de validade

- **FR-8900** — O Edital DEVE poder declarar, na composição, a regra de validade do processo
  seletivo, com uma de três formas: **não estruturada**; **contada da publicação do resultado final**;
  **contada da publicação da homologação do resultado final**.
- **FR-8901** — A regra contada DEVE declarar a duração, em número inteiro positivo, com unidade
  **meses** ou **anos**, e a prorrogação, com uma de três formas: **não prevista**; **uma única vez,
  por igual período**; **por igual período, sem número de vezes declarado**.
- **FR-8902** — A regra DEVE pertencer ao Edital, e não ao Processo nem ao Perfil, e DEVE integrar o
  conteúdo publicado, a versão consolidada e o histórico de versões do Edital.
- **FR-8903** — Todo Edital publicado antes desta feature DEVE ser lido como **não estruturado**. A
  leitura não grava nada, não interpreta o texto da seção e não infere regra.
- **FR-8904** — "Não estruturada" NÃO DEVE ser apresentada nem tratada como validade ilimitada. Toda
  tela que mostrar a validade de um Edital não estruturado DEVE remeter à seção "Prazo de validade" do
  documento.
- **FR-8905** — A composição DEVE mostrar só os campos da forma escolhida e uma prévia da cláusula,
  gerada pela mesma regra de redação que o documento publicado usa.
- **FR-8906** — A cláusula gerada DEVE nomear o marco escolhido com fidelidade: "publicação do
  resultado final" ou "publicação da homologação do resultado final". Ela DEVE escrever "uma única
  vez" só na forma que a declara.
- **FR-8907** — Com a regra estruturada, a cláusula gerada DEVE abrir a seção "Prazo de validade" do
  documento, e o texto livre da seção DEVE sair depois dela, como complemento. Sem regra, a seção sai
  como hoje.
- **FR-8908** — A composição DEVE identificar o texto livre, quando há regra, como complemento que não
  repete o prazo. A Revisão DEVE advertir, sem impedir, quando o complemento contiver um número seguido
  de "mês", "meses", "ano" ou "anos", e DEVE mostrar lado a lado a cláusula e o complemento.
- **FR-8909** — A Revisão DEVE apresentar a regra que vai produzir efeito operacional, com a cláusula
  gerada, entre as declarações do Edital.

### O início da validade

- **FR-8910** — A comissão do Processo DEVE poder registrar o **início da validade** de um Edital com
  regra contada, uma vez, depois de existir ao menos uma publicação definitiva vigente no Edital.
- **FR-8911** — O registro DEVE ter como fundamento uma das publicações definitivas vigentes do
  Edital, **ou** um ato institucional externo informado com identificação, data e referência ao
  documento (número do processo, endereço de publicação), sem envio de arquivo. *(Ajustada no plano,
  pelo precedente da chamada externa da `184`.)*
- **FR-8912** — O GPS DEVE apresentar, antes da confirmação, todas as publicações definitivas
  vigentes do Edital, com o recorte e a data de cada uma, e DEVE sugerir a mais recente, dizendo por
  quê. A data do início é a data, na zona institucional, do instante da publicação escolhida ou a data
  do ato externo, e nunca a data do registro.
- **FR-8913** — A data de um ato externo NÃO PODE ser futura nem anterior à primeira publicação
  definitiva do Edital.
- **FR-8914** — A conferência do registro DEVE mostrar o início, o término que resulta, a regra que o
  fundamenta e a consequência, quando o término já tiver passado.
- **FR-8915** — O registro DEVE gravar o fundamento, a versão do Edital citada, o autor, o instante do
  registro e o motivo (obrigatório na correção), e NÃO DEVE ser apresentado como homologação do
  resultado. Ele não compõe documento próprio: o portal mostra o início e o fundamento.
- **FR-8916** — A comissão DEVE poder **corrigir** o início por sucessão, com motivo, enquanto não
  houver prorrogação e a validade não estiver expirada. O registro anterior DEVE continuar legível.

### A condição derivada

- **FR-8917** — O GPS DEVE derivar, a cada leitura, a condição da validade de um Edital:
  **não estruturada**, **aguardando o resultado final** (regra sem definitiva), **início pendente**
  (regra com definitiva e sem início), **vigente** ou **expirada**. A condição NÃO DEVE ser gravada
  como estado nem alterar o estado do Edital ou do Processo.
- **FR-8918** — O término DEVE ser calculado de data a data a partir do início: N meses ou anos depois,
  no mesmo dia do mês; sem esse dia, no último dia do mês. O fim é o último instante do dia, na zona
  institucional. Não há adiamento para dia útil.
- **FR-8919** — O término com prorrogações DEVE ser calculado sobre o início, com a duração
  multiplicada pelo número de períodos (o original mais as prorrogações), e não somando prazos sobre um
  término já ajustado ao fim do mês.
- **FR-8920** — A validade DEVE ser expirada quando o instante considerado for posterior ao fim do dia
  do término.

### Os atos de provimento

- **FR-8921** — São **atos de provimento**, para esta feature: convocar titulares; chamar suplente;
  substituir convocado que desistiu, foi eliminado ou não atendeu; acrescentar vagas (`097` e `184`); e
  registrar chamada externa (`184`).
- **FR-8922** — Com a validade expirada, todo ato de provimento DEVE ser recusado com
  `validade_expirada`, dizendo a data do término, a regra e o início que a fundamentam. Na chamada
  externa, o instante considerado é a data do ato externo; no acréscimo que registra um fato passado,
  o primeiro instante do dia do fato. *(Ajustada na revisão de código de 15/12/2026.)*
- **FR-8923** — Com a condição **início pendente**, todo ato de provimento cujo recorte tenha
  publicação definitiva vigente DEVE ser recusado com `inicio_da_validade_nao_registrado`, e a recusa
  DEVE oferecer o caminho para o registro. No acréscimo de vagas, o recorte é o do Perfil, e a
  condição vale quando qualquer recorte dele tiver definitiva.
- **FR-8924** — Nos recortes sem publicação definitiva, os atos de provimento DEVEM seguir como hoje,
  inclusive com a regra estruturada e sem início.
- **FR-8925** — NÃO são atos de provimento e NÃO DEVEM ser recusados por validade: apresentar e conferir
  documento, registrar desfecho, recurso, formalização, requerimento de matrícula, exportação, publicar
  convocados de chamada feita antes do término, declarar vaga não preenchida e corrigir uma convocação
  por sucessão da mesma convocação.
- **FR-8926** — A conferência de validade DEVE ocorrer na mesma transação do ato, sob a trava do
  Processo que serializa todos os atos da comissão, depois da barreira de estado do Processo, e com o
  instante do próprio ato. *(Ajustada no plano: a trava que serializa é a do Processo.)*
- **FR-8927** — Num Edital sem regra estruturada, nenhum ato DEVE ser recusado por validade.

### A prorrogação

- **FR-8928** — A comissão DEVE poder **registrar a prorrogação** da validade quando a regra a prever,
  o início estiver registrado e a validade estiver vigente.
- **FR-8929** — A prorrogação DEVE ser recusada com `prorrogacao_nao_prevista` quando a regra não a
  prevê; com `prorrogacao_esgotada` quando a regra diz "uma única vez" e já houve uma; e com
  `prorrogacao_sem_definicao_institucional` quando a regra não declara o número de vezes e já houve
  uma.
- **FR-8930** — A prorrogação NÃO DEVE estar disponível nem ser aceita com a validade expirada
  (`validade_expirada`), nem com o Edital cancelado. Não há caminho administrativo que contorne isso.
- **FR-8931** — A conferência da prorrogação DEVE mostrar o término vigente, a regra que autoriza, o
  novo término, as prorrogações usadas, as restantes quando determináveis, a autoridade signatária, o
  motivo e que o ato é publicado e não se desfaz.
- **FR-8932** — A prorrogação DEVE ser ato publicado: composto pelo GPS como documento do Edital,
  assinado pela Autoridade Signatária vigente no instante do ato, com motivo obrigatório, e listado
  entre os documentos do Edital no portal.
- **FR-8933** — A prorrogação DEVE ser idempotente pela chave do pedido, e duas prorrogações
  concorrentes do mesmo Edital NÃO PODEM gravar ambas.

### Registros e auditoria

- **FR-8934** — O início, a correção do início e a prorrogação DEVEM ser registros append-only, com a
  proteção de gatilho e privilégio das demais tabelas append-only, e DEVEM gerar evento de trilha com
  ator, ação, Edital, instante, motivo e versão citada.
- **FR-8935** — A cadeia de registros da validade DEVE permitir reconstruir, para qualquer instante, o
  início, o término e as prorrogações então vigentes.

### Retificação da regra

- **FR-8936** — Antes do início registrado, a regra DEVE ser retificável em todos os campos.
- **FR-8937** — Depois do início, e com a validade vigente, a Retificação DEVE ser aceita só quando
  **concede**: duração maior, prorrogação que não havia, ou de "uma única vez" para "vezes não
  declaradas". A que encurta, retira prorrogação, muda o marco ou volta a "não estruturada" DEVE ser
  recusada, nomeando o início registrado.
- **FR-8938** — Depois de uma prorrogação, a duração NÃO DEVE ser retificável. A forma da prorrogação
  continua sujeita à FR-8937.
- **FR-8939** — Com a validade expirada, a regra NÃO DEVE ser retificável.
- **FR-8940** — Num Edital publicado sem regra, a Retificação DEVE poder acrescentar a regra. Os atos
  anteriores a ela NÃO DEVEM ser recusados nem desfeitos.

### Superfícies

- **FR-8941** — A página do Edital na gestão (Centro) DEVE mostrar o bloco "Validade do processo
  seletivo" com a condição, o início, o término, a prorrogação prevista, as usadas, o limite potencial
  com as prorrogações restantes, e as ações disponíveis ao papel. O bloco é separado do estado
  administrativo.
- **FR-8942** — Com a condição **início pendente**, o Centro DEVE mostrar a pendência "Registrar início
  da validade" entre as providências do Edital, e o Andamento DEVE mostrá-la como providência.
- **FR-8943** — Faltando 60 dias ou menos para o término, o Centro, o Andamento e a faixa da lista de
  Processos DEVEM sinalizar "Validade termina em dd/mm", sem coluna nova.
- **FR-8944** — A confirmação de "Encerrar Processo" DEVE dizer, para cada Edital com validade vigente,
  o término e que o encerramento impede convocações que a validade ainda permitiria.
- **FR-8945** — A página da seleção no portal DEVE mostrar a regra, a condição, o término quando
  determinável, o início e o fundamento, e as prorrogações com o ato de cada uma. Depois de expirada, a
  página DEVE continuar mostrando o Edital, os resultados, as convocações e os atos.
- **FR-8946** — O estado administrativo "Encerrado" NÃO DEVE aparecer, na gestão nem no portal, sem a
  validade ao lado quando ela estiver vigente.

### Integrações

- **FR-8947** — O reaproveitamento de Edital DEVE copiar a regra e NÃO DEVE copiar início nem
  prorrogação.
- **FR-8948** — A importação da configuração (`183`) DEVE aceitar a regra como dado opcional e NÃO DEVE
  criar início nem prorrogação.
- **FR-8949** — O assistente de dúvidas DEVE ter a regra como fonte da seção "Prazo de validade", sem
  pergunta fixa nova.

---

### Ampliação de 15/12: a validade nas superfícies de gestão

Cada requisito abaixo é de uma de três espécies, e a espécie está entre parênteses: **defeito** da
implementação entregue, requisito **aberto** da própria 187, ou **ampliação** autorizada no
encaminhamento de 15/12.

- **FR-8950** *(aberto: FR-8943 e FR-8946)* — Na Lista de Processos, cada Edital da linha DEVE dizer a
  validade numa frase curta, depois do estado administrativo, sem coluna nova: "Validade até
  dd/mm/aaaa"; "Validade termina em dd/mm/aaaa", com destaque, faltando 60 dias ou menos; "Validade
  expirada em dd/mm/aaaa"; "Validade: registrar o início"; "Validade conta do resultado final" ou "da homologação do
  resultado final", conforme o marco da regra. O
  Edital cancelado e o não estruturado não têm frase, salvo o não estruturado sob o filtro que o pede
  (D-014).
- **FR-8951** *(ampliação)* — A Lista de Processos DEVE ter um filtro de validade, independente da
  situação administrativa, com os valores: todas (padrão), vigente, termina em até 60 dias, expirada,
  início a registrar, aguardando o início da contagem e sem validade estruturada. O Processo entra quando
  ao menos um Edital dele, não cancelado, está na condição. O filtro DEVE combinar com as abas e com a
  busca, DEVE ficar no endereço, e as contagens das abas e a frase do recorte DEVEM contar com ele.
- **FR-8952** *(aberto: T040)* — A Lista DEVE ler a validade de todos os Editais da unidade num número
  fixo de consultas, que não cresce com o número de Editais.
- **FR-8953** *(defeito: FR-8934)* — O Histórico do Edital DEVE mostrar o registro do início, a
  correção e cada prorrogação. Os registros posteriores ao desfecho, no relatório do Edital, DEVEM
  contá-los com rótulo próprio, e não como "outros registros".
- **FR-8954** *(ampliação)* — O relatório do Edital (`099`) DEVE ter, na página e no PDF, pela mesma
  derivação, a validade do Edital no instante de referência: a regra, o marco de contagem, o início com
  o fundamento, o término original, o término vigente, a condição, a prorrogação prevista com as usadas
  e as restantes, e cada prorrogação com o número, a data da publicação, o término novo e o documento.
  Sem regra, DEVE dizer que o Edital não estrutura a validade, sem a chamar de ilimitada. No Edital
  cancelado, DEVE dizer que a validade não se aplica.
- **FR-8955** *(ampliação)* — A relação de documentos do relatório do Edital DEVE incluir o documento
  de cada prorrogação, com o resumo criptográfico e o endereço público.
- **FR-8956** *(ampliação)* — O início pendente DEVE ser providência do Edital no relatório, como já é
  no Andamento (FR-8942).
- **FR-8957** *(defeito: FR-8935)* — A leitura da validade num instante DEVE considerar só os registros
  de início e as prorrogações existentes naquele instante. Toda superfície que lê num instante de
  referência DEVE ler por ela.
- **FR-8958** *(ampliação)* — O relatório consolidado (`100`) DEVE dizer quantos Editais do conjunto,
  fora os cancelados, estão em cada condição — vigente, termina em até 60 dias, expirada, início a
  registrar, aguardando o início da contagem, sem validade estruturada —, somando os fatos do relatório
  de cada Edital, e a relação de Editais DEVE trazer a condição de cada um. "Sem validade estruturada"
  NÃO DEVE ser dito como "sem prazo".
- **FR-8959** *(ampliação)* — A Agenda dos Editais (`101`) DEVE mostrar, para cada Edital da Agenda com
  término determinável, um marco "Término da validade" no dia do término vigente, de espécie própria
  no filtro, com a natureza dita ("prazo derivado da validade, e não Evento do cronograma") e o
  caminho para o Edital. Um marco por Edital: a prorrogação muda o dia, sem deixar o término anterior.
- **FR-8960** *(ampliação)* — A Agenda DEVE ler a validade em número fixo de consultas, sem gravar
  nada.
- **FR-8961** *(defeito: FR-8946)* — O cartão da vitrine pública DEVE dizer a validade, pela frase
  pública, quando o término é conhecido (vigente ou expirada) — e é ela que, no Edital encerrado, o
  separa da reserva que acabou. A vitrine NÃO DEVE ganhar filtro de validade (D-018).
- **FR-8962** *(ampliação)* — Toda superfície DEVE ler a condição, o término, as prorrogações e o
  limiar de 60 dias pela mesma derivação do domínio, por Edital ou em lote, e as frases curtas DEVEM
  morar junto das frases da 187. Nenhuma superfície recalcula data.

### Diretrizes de interface

- **UX-1100** — **A validade fica ao lado do texto da seção, na mesma etapa da composição.** Mesma
  matéria, mesmo lugar. A forma é um grupo de rádios; os campos da forma aparecem só depois da escolha.
- **UX-1101** — **A prévia é a frase do documento, e não um resumo.** O texto livre, quando há regra,
  chama-se "Informações complementares sobre a validade (não repita o prazo)".
- **UX-1102** — **Um bloco, e não um cartão novo**, na página do Edital, logo depois do estado
  administrativo, em "rótulo: valor" por linha. As ações ficam no fim do bloco.
- **UX-1103** — **A recusa diz o término e leva ao lugar que resolve.** "A validade deste processo
  seletivo terminou em 15/03/2029. Nenhuma convocação nova pode ser feita." Ou: "Registre o início da
  validade antes de convocar neste recorte." Com o link.
- **UX-1104** — **O registro do início nunca se chama homologação.** "Registrar início da validade",
  "Início da validade", "Fundamento: resultado definitivo de 15/03/2027 (Perfil X, ampla
  concorrência)".
- **UX-1105** — **Expirada não esconde nada.** O portal e a gestão continuam com todos os atos; muda só
  a linha da validade.
- **UX-1106** — **"Prazo de inscrição prorrogado" e "validade prorrogada" nunca se abreviam para
  "prorrogado"** na mesma tela.
- **UX-1107** — **Na Lista, a validade é texto da linha do Edital**, logo depois do estado, e nunca
  coluna: "Encerrado · Validade até 15/03/2028" se lê junto. Só o "termina em" tem destaque.
- **UX-1108** — **O filtro de validade é um seletor ao lado das abas, e não uma quinta aba.** O
  padrão diz "Validade: todas". Com o filtro ativo, a frase do recorte o nomeia, com a aba ("3
  Processos com validade vigente, na aba Encerrados"), e oferece "Limpar o filtro de validade".
- **UX-1109** — **Na Agenda, o término da validade se distingue do Evento** pela espécie e pelo texto,
  e não só pela cor.
- **UX-1110** — **No relatório, a validade é uma seção própria**, em "rótulo: valor", e as
  prorrogações uma tabela; o PDF repete a página.

### Key Entities

- **Regra de validade** — Declaração normativa do Edital: forma (não estruturada; contada do resultado
  final; contada da homologação do resultado final), duração (quantidade e unidade) e prorrogação (não
  prevista; uma única vez; vezes não declaradas). Vive no conteúdo publicado e se retifica.
- **Registro do início da validade** — Fato de execução, append-only: Edital, fundamento (publicação
  definitiva ou ato externo com documento), data do início, versão citada, autor, instante, motivo. A
  correção é sucessão.
- **Prorrogação da validade** — Ato publicado, append-only: Edital, ordem, término anterior, término
  novo, versão citada, Autoridade Signatária, autor, instante, motivo, documento.
- **Condição da validade** — Derivada, nunca gravada: não estruturada, aguardando o resultado final,
  início pendente, vigente, expirada.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-3100** — A equipe compõe, publica e lê a regra de um Edital de bolsista e de um FIC pela
  interface, e a cláusula do PDF é idêntica, caractere a caractere, à prévia da composição.
- **SC-3101** — Num conjunto de testes com os seis Editais FIC e os seis de bolsista da amostra
  configurados, 100% das cláusulas geradas nomeiam o marco que o texto original nomeia, e zero dizem
  "uma única vez" onde o original não diz.
- **SC-3102** — Com a validade expirada, 100% das tentativas de cada ato de provimento da FR-8921 são
  recusadas, e 100% dos atos da FR-8925 são aceitos.
- **SC-3103** — Com a regra estruturada e o início ausente, zero atos de provimento são aceitos em
  recorte com definitiva, e zero atos são recusados em recorte sem definitiva.
- **SC-3104** — Nos testes de calendário, o término está certo em 100% dos casos de fim de mês, 29/02 e
  prorrogação. Nenhum término difere do calculado de data a data.
- **SC-3105** — Em 100 pares de prorrogações concorrentes, exatamente uma grava por par.
- **SC-3106** — A equipe demonstra pela interface, sem shell: compor, publicar, registrar o início,
  prorrogar, ver a recusa depois do término e ver a convocada anterior enviar documento.
- **SC-3107** — Um Edital encerrado com validade vigente mostra, na página do Edital, no Centro e no
  portal, o estado e a validade, e a confirmação do encerramento do Processo diz o término.
- **SC-3108** — Zero Editais publicados antes desta feature passam a recusar qualquer ato, e zero telas
  dizem "validade ilimitada" ou equivalente.
- **SC-3109** — Na Lista de Processos, o número de consultas não muda quando a unidade passa de um
  Edital a cinco, e as consultas da validade são as mesmas quatro.
- **SC-3110** — Com Editais em cada condição, cada valor do filtro de validade devolve exatamente os
  Processos esperados, em cada aba e com busca.
- **SC-3111** — Para o mesmo Edital e o mesmo instante, o término dito pela Lista, pelo Centro, pelo
  relatório e o PDF, pelo consolidado, pela Agenda e pelo portal é o mesmo, antes e depois de uma
  prorrogação.
- **SC-3112** — 100% dos registros de início, correção e prorrogação aparecem no Histórico do Edital.

---

## Assumptions

### D-001 — A regra mora no Edital, no conteúdo publicado

A cláusula diz "este edital terá validade" e "a validade deste processo seletivo". Os Editais de um
mesmo Processo têm cronogramas independentes (Constituição, Restrições do Domínio). O unificado FIC
cobre vários cursos com uma cláusula só, e nenhum Edital da amostra reparte a validade por Perfil. No
conteúdo publicado, a regra se retifica pela gramática que já existe e sai na versão consolidada, como
o método de sorteio comum. O acervo se lê "não estruturado", no molde das conversões sem invenção dos
degraus anteriores.

### D-002 — A decisão do prazo final das convocações da `097` é revista, e a razão dela continua certa

Em 21/10/2026 o usuário decidiu que o sistema não recusaria convocação nem acréscimo por prazo. Pesou
então que nenhuma forma de **data** servia: o 69/2026 só remete ao calendário acadêmico, e a validade
dos Editais de bolsista é **regra**. Escolher uma data arriscaria a spec seguinte ter de desfazê-la. A
razão continua certa: esta spec não cria data; publica a regra e o fato que a inicia. Por decisão de
15/12/2026, a expiração da regra publicada **recusa** ato novo de provimento. A ausência de regra
continua sem efeito, como a `097` decidiu para os Editais que só remetem ao calendário acadêmico.

### D-003 — A condição é derivada, e não estado

Expirar não é transição: ninguém pratica um ato, o tempo passa. A condição se calcula a cada leitura, a
partir da regra citada, do início e das prorrogações. O estado do Edital e o do Processo não mudam. Um
Edital encerrado pode estar vigente; um expirado pode ter atividade pendente.

### D-004 — A omissão do início não contorna a regra: o critério é o recorte com definitiva

O GPS não tem ato de "resultado final" nem de "homologação do resultado". O resultado sai em
publicações definitivas por Perfil, marco e lista, em dias diferentes, e corrigíveis por sucessão.
Nada designa qual marco é o final. Por isso o início não se deriva: é registrado.

Para a omissão não virar contorno, o critério é objetivo e local. **Um ato de provimento num recorte
cuja ordem já foi divulgada em definitiva exige o início registrado.** Antes da definitiva naquele
recorte, a convocação segue como hoje. É o caso do suplente chamado por desistência antes do
resultado final, que o 77/2026 (6.9) prevê. Assim nada que vem antes do resultado é impedido. O
primeiro ato depois dele já pede o registro, que leva um gesto e chega com a sugestão pronta. O
Centro e o Andamento mostram a pendência assim que existe a primeira definitiva.

Alternativas descartadas:

- exigir o início quando existir **qualquer** definitiva no Edital, o que impediria convocações
  intermediárias de outros Perfis;
- exigir só nos atos de cadastro de reserva, o que deixaria a convocação de titulares sem conferência
  de validade.

### D-005 — A contagem é de data a data, e a prorrogação multiplica o período sobre o início

Os prazos em meses ou anos se contam de data a data. Quando o mês do vencimento não tem o dia
equivalente, o prazo termina no último dia do mês. É a regra geral do processo administrativo federal
(Lei 9.784/1999, art. 66, § 3º), e fica registrada para confirmação da área jurídica.

O fim é o último instante do dia, na zona institucional, como na janela recursal. Não há adiamento
para dia útil, porque o Edital não publica calendário de feriados.

A prorrogação "por igual período" é calculada sobre o **início**, com a duração multiplicada: 31/08 +
6 meses = 28/02; prorrogada, 31/08 + 12 meses = 31/08. Somar 6 meses sobre 28/02 daria 28/08, um ajuste
acumulado que nenhum Edital quis.

### D-006 — A regra é a fonte primária da cláusula; o texto é complemento

Sem regra, a seção é o texto, como hoje. Com regra, a cláusula gerada abre a seção, e o texto vem
depois como complemento. Para a contradição não passar em silêncio, a composição diz o que o
complemento é, e a Revisão adverte quando ele contém um número seguido de "mês" ou "ano". A advertência
não impõe nada: é a conferência humana que a Constituição já exige antes da publicação. Nenhuma regra é
extraída do texto.

### D-007 — "Por igual período", sem número de vezes: a primeira, e não as seguintes

A redação gerada repete o que o Edital diz, e nunca acrescenta "uma única vez". Operacionalmente, a
primeira prorrogação é aceita, porque o Edital a autoriza sem dúvida. A segunda é recusada com motivo
próprio, que diz que o número de vezes depende de definição institucional. A pergunta vai ao Cefor
como questão institucional, e a resposta, quando vier, pode virar Retificação ("uma única vez") ou
requisito novo.

### D-008 — A prorrogação é ato de execução publicado, e não Retificação

Exercer a autorização que o Edital já publicou não muda a norma. A versão consolidada continua dizendo
"2 anos, prorrogável uma única vez", e a prorrogação aparece como ato, com o término que produziu. O
ato segue o molde das publicações das inscrições e dos convocados: documento composto pelo GPS,
Autoridade Signatária vigente, cadeia append-only e motivo.

Com a validade expirada, a prorrogação não está disponível. A decisão é conservadora de produto, e não
interpretação jurídica universal: uma hipótese excepcional dependeria de confirmação institucional e
de requisito novo. O registro, depois, de uma prorrogação praticada fora do GPS durante a validade fica
fora desta spec (Out of Scope).

### D-009 — A Retificação da regra, caso a caso

| Momento | Concede | Encurta, retira ou muda o marco |
|---|---|---|
| Antes do início | aceita | aceita: a regra ainda não produziu efeito |
| Depois do início, vigente | aceita, e alcança o certame | **recusada**, nomeando o início |
| Depois de uma prorrogação | aceita só na forma da prorrogação; a duração não se retifica | recusada |
| Expirada | recusada: a Retificação não reativa | recusada |

**Por que recusar, e não "aceitar sem alcançar"** como a janela recursal. Uma Retificação aceita que
não produz efeito deixa o documento dizendo uma coisa e o sistema fazendo outra, e isso é exatamente a
contradição que esta spec existe para eliminar. Os atos anteriores nunca são revistos: cada ato foi
conferido no seu instante.

### D-010 — O início não acompanha sozinho a correção do resultado

A sucessão de uma publicação definitiva não move o início, porque o início é o fato que a comissão
reconheceu, com a origem à vista. Se a correção do resultado mudar o fato, a comissão corrige o início
por sucessão, com motivo, antes de qualquer prorrogação e antes de expirar.

### D-011 — O início não tem documento próprio; a prorrogação tem

O início reconhece um fato que já é público: a publicação definitiva, ou o ato externo, cujo documento
é anexado. Um documento a mais repetiria o que já está publicado. O portal mostra o início e o
fundamento. A prorrogação é decisão nova da autoridade, com efeito externo, e por isso é publicada.

### D-012 — A ampliação fica na própria 187

Decisão do usuário de 15/12: a validade é dimensão transversal, e uma spec por superfície fragmentaria
a funcionalidade. A ampliação separa as três espécies — defeito, requisito aberto e ampliação —, e
cada requisito novo diz a sua. As decisões da `099`, da `100`, da `101` e da `129` continuam valendo; o
que muda nelas é registrado aqui e citado lá.

### D-013 — A Lista mostra Processos; o filtro escolhe o Processo pelo Edital

A linha da Lista é o Processo, e a validade é do Edital. O filtro escolhe o Processo que tem **ao
menos um** Edital não cancelado na condição, e a linha continua mostrando todos os Editais dele, cada
um com a sua frase: esconder os outros Editais faria a linha dizer menos do que o Processo é. O
cancelado não entra em filtro nenhum, porque nele a validade não se aplica.

### D-014 — "Sem validade estruturada" não se escreve em toda linha

Todo Edital publicado antes da 187 é não estruturado. Escrever "Validade não estruturada" em cada
linha repetiria a mesma frase no acervo inteiro e a tornaria ruído. A frase aparece quando o filtro
"sem validade estruturada" está ativo — quando é a resposta à pergunta feita —, e a ausência dela
nunca é lida como validade ilimitada (FR-8904), porque nada na linha a afirma.

### D-015 — A leitura em lote é a mesma derivação

A Lista, a Agenda e a vitrine leem a validade de muitos Editais. A leitura em lote faz quatro
consultas fixas — a regra vigente de cada Edital, os registros de início, as prorrogações e a
existência de definitiva — e entrega cada Edital à mesma função de domínio que a leitura de um Edital
usa. A regra vigente sai pela regra de desempate de `versoes_vigentes`, e não por uma segunda.

### D-016 — O consolidado ganha a distribuição, e não um filtro

O consolidado escolhe Editais por período, e todo número dele tem o mesmo universo (as decisões da
`100`). Um filtro de validade mudaria o universo de todos os outros números. A validade entra como
distribuição do conjunto e como coluna da relação de Editais; quem quer os Editais de uma condição usa
o filtro da Lista.

### D-017 — Na Agenda, o término é prazo derivado

A Agenda projeta o cronograma publicado. O término da validade não é Evento do cronograma: é derivado
da regra e dos registros. Entra como espécie própria, com o texto que diz a natureza, e se lê a cada
abertura, sem tabela nova. Só o término vigente aparece; o término original de um Edital prorrogado
está no relatório e na página da validade.

### D-018 — Na vitrine, a frase basta

Nenhuma evidência mostra candidato procurando seleção por validade, e um filtro público convidaria a
crer que a reserva expirada ainda aceita alguma coisa. O cartão do Edital encerrado com reserva
vigente passa a dizer a validade, que é a informação que distingue encerramento de expiração.

### Outras premissas

- A comissão do Processo, que já conduz a ocupação e a convocação, registra o início e a prorrogação.
  Nenhum papel novo.
- O alerta de 60 dias é lido na hora pelas telas que já mostram prazos. Não há agendador nem aviso
  por tempo.
- A validade de um Edital cancelado não se aplica.

---

## Out of Scope

- Convocação de suplentes para nova oferta ou turma ainda não existente (a outra metade da P-3).
- Validade até data fixa, contada da publicação do Edital, por período diferente, ou por Perfil.
- Ato de homologação do resultado final como workflow próprio.
- Tipagem dos Eventos do Cronograma.
- Ampliação das máquinas de estados do Edital e do Processo.
- Interpretação automática do texto da seção.
- Migração retroativa da validade a partir do texto.
- Avisos por tempo aos candidatos ou à gestão.
- Registro posterior de prorrogação praticada fora do GPS.
- Os limites do calendário acadêmico de 69/2026 e 76/2026, que não são validade.
- Filtro de validade na vitrine pública (D-018) e no relatório consolidado (D-016).
- Mudança no Kit de Divulgação, que não fala de validade do processo seletivo.
