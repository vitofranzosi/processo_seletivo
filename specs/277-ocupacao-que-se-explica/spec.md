# Feature Specification: A ocupação de vagas que se explica

**Feature Branch**: `claude/277-ocupacao-que-se-explica`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, com os refinamentos abaixo. É a quarta entrega do redesenho da Classificação, em dois PRs: a leitura, e a conferência com os nomes antes de definir, autorizada no mesmo dia.

> **Faixa de identificadores.** Abre em **FR-18200**, **SC-11200** e **UX-6700**. Em 01/01/2027, com as branches abertas, os maiores em uso eram os da `276`.

## As decisões do usuário

O porquê de cada uma está em [research.md](research.md).

- **D-001 — Uma tabela no lugar dos cartões**, com "Vagas", "Com ocupante" e "A ocupar". O que foi publicado, recebido, acrescido ou declarado não preenchido aparece só quando muda a conta.
- **D-002 — A vaga que mudou de lista e ainda não foi contada tem coluna própria**, "Aguardando atualização", para o total fechar. Nenhuma previsão aparece como se estivesse registrada.
- **D-003 — Pessoas e participações são contas diferentes.** Quando quem espera está em mais de uma lista, a tela diz quantas pessoas são.
- **D-004 — Com resultado pendente, a ação principal é a avaliação.** "Definir mesmo assim" fica entre as outras ações, só onde o GPS já aceita, com a consequência dita.
- **D-005 — Depois de definir, o próximo passo é o do Centro.**
- **D-006 — Só leitura, apresentação e orientação.** Nada de regra, permissão, critério ou estado novo, e nada da `268`.

## Por que esta feature existe

Medido em 01/01/2027, em Editais fictícios de 44 inscrições e 21 vagas em quatro listas:

- A tela é idêntica com a análise em curso e com ela concluída, e oferece quatro botões. Apertar cedo registra "0 ocupadas, 10 a ocupar".
- Com 2 vagas abertas e 3 suplentes habilitados, ela diz que "o que fazer com ela é o que o Edital disser".
- Depois de uma desistência, as ocupadas passam de 8 para 7 sem explicação.
- Com vagas passadas à ampla concorrência e ainda não contadas nela, os cartões somam 18, e o Edital tem 21.

O GPS já sabe cada resposta, e a mostra em outras telas.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Entender os números (Priority: P1)

Helena abre a ocupação e lê quantas vagas há, quantas têm ocupante, quantas faltam e por quê, lista a lista.

**Why this priority**: é a pergunta que leva à tela.

**Independent Test**: um Edital com quatro listas definidas, com pessoa não habilitada, desistência e cotista que ocupa pela ampla.

1. **Given** as listas definidas, **When** abre, **Then** a soma das colunas fecha com o total de vagas.
2. **Given** uma vaga aberta, **When** lê a linha, **Then** sabe o que a deixou aberta e quantos suplentes habilitados há na fila.
3. **Given** vagas recebidas e ainda não contadas, **When** abre, **Then** elas aparecem como "Aguardando atualização", e a ação leva a atualizar aquela lista.

### User Story 2 — Não definir cedo demais (Priority: P1)

**Why this priority**: o registro não se apaga, e corrigir pede motivo.

**Independent Test**: quem avançou ainda sem resultado na Etapa seguinte.

1. **Given** 23 pessoas sem resultado, **When** abre, **Then** lê quantas são, em que Etapa, e a ação principal leva à avaliação.
2. **Given** que o GPS aceita definir assim mesmo, **When** procura, **Then** encontra "Definir mesmo assim" com a consequência.
3. **Given** que o GPS recusa, **Then** a ação não é oferecida, e a razão aparece.

### User Story 3 — Saber o próximo passo (Priority: P1)

1. **Given** tudo definido, **When** abre, **Then** a ação é a que o Centro indica: publicar, convocar ou outra.
2. **Given** quem só consulta, **Then** nenhum botão aparece, e a tela diz a quem pedir.

### User Story 4 — Conferir antes de definir (Priority: P1)

Helena lê quem ocupará cada vaga, quem fica de fora e por quê, e só então define. O que grava é o que leu.

**Why this priority**: a definição não se apaga, e a passagem de vaga à ampla não se desfaz.

**Independent Test**: abrir a conferência, trocar um ocupante por outro, e confirmar.

1. **Given** uma lista pronta, **When** escolhe defini-la, **Then** lê os nomes antes do botão, sem gravar nada.
2. **Given** que uma pessoa saiu e outra entrou depois da leitura, com a mesma quantidade, **When** confirma, **Then** nada é gravado, e a tela diz quem entrou e quem saiu.
3. **Given** várias listas, **When** a definição de uma muda a conta da seguinte, **Then** a seguinte não é gravada, e volta com os nomes.

### Edge Cases

- **Listas parcialmente definidas.** O total separa as vagas sem definição.
- **Lista única.** Não há tabela: os números ficam no alto.
- **Ninguém concorre pela lista.** Dito assim, sem zero.
- **Cadastro de reserva sem vaga.** Dito assim, e não que ninguém concorre.
- **Vaga retirada ou remanejada por Retificação.** "1 a menos", na lista que perdeu.
- **Edital sem quadro de vagas.** A razão e o caminho, como hoje.
- **Classificação intermediária.** O aviso e o link da que define as vagas.
- **Sorteio.** A mesma tela.
- **A leitura do próximo passo falha.** A tabela e as ações continuam.
- **Empate que atravessa a última vaga.** Cada lista diz a causa, e a explicação inteira aparece uma vez, no alto. Com parte das listas pronta, o botão diz quantas.

## Requirements *(mandatory)*

- **FR-18200**: A tela MUST mostrar, por lista, "Vagas", "Com ocupante" e "A ocupar", e o total delas. Com uma lista só, MUST mostrar só o total.
- **FR-18201**: A soma de com ocupante, a ocupar, não preenchidas, aguardando atualização, sem definição e sem quem concorra, menos as retiradas depois da definição, MUST ser igual às vagas, em cada lista e no total. Da terceira em diante, MUST aparecer só quando existem.
- **FR-18202**: "Vagas" MUST ser a quantidade de hoje. Quando difere da publicada, a linha MUST dizer a conta: do Edital, recebidas ou passadas a outra lista, acrescidas.
- **FR-18203**: Sem definição registrada, MUST NOT haver número em "Com ocupante" nem em "A ocupar". Zero, sem definição e espera MUST se distinguir por texto, e não só por cor.
- **FR-18204**: Na lista definida e em dia com vaga a ocupar, a linha MUST dizer o que os registros comprovam: quem não foi habilitado, quem desistiu ou deixou a vaga, quem ocupa pela ampla, e quantos suplentes habilitados há na fila. A fila MUST ser a da convocação, e o suplente já chamado se diz à parte. Ocupar pela ampla MUST ser dito só de quem a ocupa no registro dela em dia.
- **FR-18205**: Na lista desatualizada, a linha MUST dizer o que mudou, e MUST NOT explicar a vaga com dados posteriores ao registro.
- **FR-18206**: Com pessoas sem resultado na Etapa que decide as vagas, a tela MUST dizer quantas por lista e quantas ao todo, sem repetir quem está em mais de uma, e MUST explicar a diferença quando houver.
- **FR-18207**: Recurso ou reavaliação sem resposta de alguém da lista MUST aparecer na linha.
- **FR-18208**: A tela MUST ter uma ação principal, nesta ordem: atualizar a lista desatualizada; ir à Etapa com resultado pendente; conferir e definir; o próximo passo do Centro. Sem gesto a praticar nesta classificação, o que se resolve no detalhe de uma lista vem antes do passo noutra tela. Quem não pratica MUST NOT ver ação, nem ninguém com o Processo encerrado.
- **FR-18209**: "Definir mesmo assim" MUST aparecer só quando o comando aceitaria, entre as outras ações, com a consequência.
- **FR-18210**: A tela MUST dizer que ter ocupante indica quem pode ser convocado, e que a confirmação da vaga e a matrícula vêm depois. MUST NOT afirmar que alguém foi convocado, confirmou ou se matriculou.
- **FR-18211**: Toda ação e todo registro que a tela oferecia MUST continuar nela, com as mesmas condições e permissões, no detalhe de cada lista ou em "Precisa fazer outra coisa?".
- **FR-18212**: Nenhum cálculo de ocupação, cessão, destinação ou fila MUST mudar.
- **FR-18215**: Quando a conta de hoje difere da registrada sem que a definição tenha ficado desatualizada, a linha MUST dizer. A tela MUST apontar a atualização só quando ela não passa vaga a outra lista; quando passa, MUST dizer a consequência, sem a oferecer como próximo passo. Na lista que ficou desatualizada, atualizar é necessário: a consequência MUST ser dita junto da ação.
- **FR-18213**: O que impede definir MUST ser dito por inteiro uma vez só no alto da tela, e resumido à causa em cada linha.
- **FR-18214**: A abertura da tela MUST ler cada ato uma vez, pela memória da página que a `247` criou. Nenhum comando MUST usá-la.

### A conferência antes de definir

- **FR-18220**: Definir, atualizar e definir de novo MUST passar pela conferência, numa lista ou em todas. Abrir MUST NOT gravar.
- **FR-18221**: A conferência MUST dizer, antes dos nomes, quantas vagas terão ocupante e quantas ficam a ocupar, numa soma que fecha, e quantas passam à ampla, de que listas, e que isso não se desfaz. MUST dizer que definir não convoca nem confirma matrícula.
- **FR-18222**: O que se grava MUST ser o que se leu, pessoa por pessoa: quem ocupa, a fila de suplentes, quem fica de fora e por quê, e as quantidades. A assinatura MUST ser feita do próprio conteúdo mostrado, e não de outra leitura. Qualquer diferença MUST impedir a gravação daquela lista, conferida sob a trava do comando, e a tela MUST nomear quem passou a ocupar e quem deixou, e dizer se a lista foi definida, classificada de novo ou se o Edital foi retificado no meio.
- **FR-18223**: Por lista, MUST haver os nomes de quem ocupa, com lugar, protocolo e nota; de quem teria a vaga e não a ocupa, com a causa; de quem é contado na ampla, com a causa quando não a ocupa; e dos suplentes, pela fila da convocação, com os já chamados e os que ainda não podem ser chamados à parte. Os grupos depois do segundo vêm recolhidos. Ninguém contado MUST ficar sem nome.
- **FR-18224**: Em várias listas, cada uma MUST ser gravada à parte, na ordem de antes. A que mudou por causa da anterior MUST NOT ser gravada, e a tela MUST avisar disso antes.
- **FR-18225**: Definir de novo MUST continuar pedindo motivo, na conferência, e o motivo escrito MUST NOT se perder quando a conferência volta.

- **FR-18226**: Com titular sem resultado, o botão principal MUST ser o que leva à Etapa pendente, e definir mesmo assim MUST continuar disponível, como ação secundária, com as mesmas regras e permissões.
- **FR-18227**: Depois de praticar em várias listas, a tela MUST dizer quantas foram feitas ("3 de 4 listas foram definidas"), quais ficaram pendentes e por quê, e quais já estão feitas. A que só mudou depois da conferência MUST ter o caminho direto à conferência dela. Vale também para classificar, definir quem avança e publicar, que usam a mesma mensagem.

### Requisitos de experiência

- **UX-6700**: Ordem: situação e ação; números; listas; outras ações. O detalhe da lista MUST abrir sozinho quando há o que fazer nele.
- **UX-6701**: No celular, cada lista vira um cartão com os mesmos rótulos, sem rolagem lateral.

## Requisitos revistos

| Requisito | De | O que muda |
|---|---|---|
| UX-031 | `016` | Os quatro números juntos viram três colunas e a conta. A quantidade publicada aparece quando difere. |
| FR-258, UX-034 | `016` | Continua proibido afirmar que alguém foi convocado, aceitou ou se matriculou. Passa a ser dito que isso é outra coisa (FR-18210), e a desistência registrada. |
| FR-1000 | `055` | Os blocos de números ficam no alto e no histórico. Por lista, a tabela. |
| FR-424 | `030` | "Termos desta tela" sai: a tela deixa de usar "recorte" e "faixa". |
| D-006 | `247` | A memória da página vale também na ocupação, e reconhece dois instantes iguais como a mesma pergunta. |
| FR-12761 | `225` | O convite para transcrever a sequência vai para "Precisa fazer outra coisa?". Registrada, ela continua à vista. |
| UX-093 | `049` | A contagem deixa de ser "3 feitos, 1 recusado". As pendentes continuam antes das feitas. |
| FR-4010, FR-4011 | `126` | O motivo de definir de novo sai da tela da ocupação e vai para a conferência da lista. |

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não.
2. **Gera pendência para Minhas atividades?** Não.
3. **Altera um fluxo existente?** Não: muda a ordem e o lugar das ações.
4. **Muda tutorial ou ajuda contextual?** Sai o glossário da tela.
5. **Pede procedimento novo?** Não.
6. **Acrescenta ou muda o que uma tela mostra?** Sim. Entram o motivo de cada vaga aberta, a espera e o próximo passo. Saem os cartões por lista.

## Success Criteria *(mandatory)*

- **SC-11200**: Em todo cenário testado, as colunas somam as vagas do Edital mais as acrescidas.
- **SC-11201**: Os números por lista são os da última definição registrada, e os suplentes são os da fila da convocação.
- **SC-11202**: Com quatro listas, a tela cai a menos de dois terços da altura de hoje, a 1280 e a 390, sem rolagem lateral. Com uma lista a atualizar, cujo formulário abre sozinho, a menos de três quartos.
- **SC-11203**: O número de consultas não cresce com as pessoas, e o custo com muitas inscrições e muitas listas é medido e declarado.
- **SC-11204**: Nenhuma ação, destino, aviso ou registro que a tela oferecia a cada papel se perde.

- **SC-11205**: Com uma pessoa trocada por outra e a mesma quantidade, nada é gravado, numa lista e em todas.
- **SC-11206**: Com 900 inscrições e nove listas, a conferência de todas abre em menos de um segundo.

## Fora do escopo

A `268`; a ordem em que as listas são gravadas; a automação de chamadas; o encerramento de suplências; a repartição de vagas novas; a palavra "faixa" em outras telas.
