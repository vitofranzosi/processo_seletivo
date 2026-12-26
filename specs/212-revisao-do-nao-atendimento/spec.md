# Feature Specification: Revisão do não atendimento registrado indevidamente

**Feature Branch**: a criar, depois da `211`

**Created**: 2026-12-23

**Status**: Implementada em 26/12/2026, depois de o usuário aprovar no mesmo dia as recomendações das cinco
perguntas (Q-RNA-1 a Q-RNA-5). Desenho em [research.md](research.md) e [plan.md](plan.md); prova em
[rastreabilidade.md](rastreabilidade.md). A SC-5403 depende de pessoas e não foi medida.

**Input**: a aprovação da [`211`](../211-seguranca-do-nao-atendimento-e-do-aceite/spec.md) (Q-6): "aprovo a
criação de uma especificação independente para revisão de não atendimento registrado indevidamente, com
preservação do histórico".

> **Faixa de identificadores.** Esta spec abre em **FR-11600**, **SC-5400** e **UX-3200**, a centena
> seguinte à da `211`.

## Por que esta feature existe

A `211` impede que um não atendimento indevido nasça. Ela não conserta o que já nasceu, nem o que nascer por
outro engano: a comissão que não viu a entrega em papel, o registro na pessoa errada, a decisão de recurso.

Hoje não há conserto pela tela, e o que o domínio admite **não basta**. Ele aceita que um aceite suceda o não
atendimento, com motivo; mas o aceite exige documentos conferidos, e a conferência é recusada em convocação
que já tem desfecho. Para a pessoa que entregou tudo e não foi conferida, que é o caso mais comum da
auditoria (41 de 97), a sucessão não tem como acontecer. **Falta reabrir a chamada.**

### O que esta spec cobre, e o que fica fora

**Cobre** tornar sem efeito um não atendimento, com motivo e hipótese; a chamada voltar ao ponto em que
estava; o que acontece com a vaga; o que a pessoa e a comissão leem; e a lista dos registros a rever.

**Fica fora:** os outros desfechos (indeferimento, desistência, inércia); a renúncia, que tem regra própria
na `208`; o recurso contra o desfecho, que o sistema não tem; e o e-mail à pessoa, que é da Frente 3.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A comissão reabre a chamada de quem foi dado como ausente por engano (Priority: P1)

Quem conduz abre a chamada com não atendimento registrado, lê o que constava da pessoa naquele dia e torna o
registro sem efeito, com a hipótese e o motivo. A chamada volta a estar em aberto, com os documentos e o
requerimento como estavam, e a comissão confere e decide.

**Why this priority**: é a feature. Sem ela, o erro só se desfaz fora do sistema.

**Independent Test**: registrar um não atendimento sobre uma entrega completa, como antes da `211`; torná-lo
sem efeito; conferir, aceitar e ver a pessoa ocupando a vaga, com os três registros no histórico.

**Acceptance Scenarios**:

1. **Given** um não atendimento vigente e a vaga ainda livre, **When** ele é tornado sem efeito com motivo,
   **Then** a chamada volta a estar em aberto, e a contagem da vaga volta ao que era antes dele.
2. **Given** a chamada reaberta, **When** a comissão confere e aceita, **Then** o aceite é registrado, e o
   histórico mostra o não atendimento, a decisão que o tornou sem efeito e o aceite.
3. **Given** a chamada reaberta, **When** o vencimento de antes já passou, **Then** a pessoa não pode enviar
   nada novo, a menos que a comissão corrija a convocação.
4. **Given** um não atendimento já tornado sem efeito, **When** alguém tenta de novo, **Then** o ato é
   recusado.

---

### User Story 2 - A vaga que já tem outra pessoa não é tomada dela (Priority: P1)

Entre o não atendimento e a revisão, a próxima da fila pode ter sido chamada. Quem revê lê isso antes do
botão: quem foi chamado, em que situação está e o que acontece com cada uma.

**Why this priority**: reparar um erro criando outro é pior que o erro. É a pergunta que a tela precisa
responder antes de qualquer clique.

**Independent Test**: registrar o não atendimento, chamar a suplente, e tentar rever com ela em cada uma das
situações: convocada, aceita e já enviada ao setor.

**Acceptance Scenarios**:

1. **Given** que a vaga voltou à fila e ninguém foi chamado, **When** a revisão é conferida, **Then** a tela
   diz que a pessoa volta a ocupar a vaga.
2. **Given** que outra pessoa foi chamada para a vaga, **When** a revisão é conferida, **Then** a tela a
   nomeia pelo protocolo, diz a situação dela, e diz que ela **não perde** a vaga.
3. **Given** o caso anterior, **When** a revisão é confirmada, **Then** a chamada reabre, e o recorte mostra
   uma ocupação a mais do que as vagas até a decisão administrativa (Q-RNA-2).

---

### User Story 3 - A comissão encontra os registros a rever (Priority: P2)

Existindo não atendimento de quem consta ter respondido, "Minhas atividades" mostra a providência, com o
caminho até cada chamada.

**Why this priority**: o inventário da `211` é de quem implanta. A comissão não roda comando.

**Independent Test**: com um registro anterior à regra da `211`, conferir que a providência aparece para quem
conduz e some depois da revisão ou de outro desfecho.

**Acceptance Scenarios**:

1. **Given** dois não atendimentos de quem tinha enviado documento, **When** a lista é montada, **Then** ela
   traz "Rever 2 não atendimentos de quem enviou algo".
2. **Given** a comissão conclui que um deles estava certo, **When** ela o confirma com motivo, **Then** ele
   sai da lista sem mudar de efeito.

---

### User Story 4 - A pessoa lê o que aconteceu (Priority: P2)

Na página da convocação, a pessoa lê que o não atendimento foi tornado sem efeito, quando, e o que acontece
agora. O motivo aparece como aparece o fundamento dos outros desfechos.

**Why this priority**: ela leu "o prazo terminou sem que ela fosse atendida". Precisa ler que isso mudou.

**Independent Test**: abrir o portal antes e depois da revisão, e depois do novo desfecho.

**Acceptance Scenarios**:

1. **Given** a chamada reaberta, **When** a pessoa abre a página, **Then** ela lê que o registro foi revisto
   e que a comissão vai decidir, sem promessa de vaga.

---

### Edge Cases

- **Processo encerrado ou cancelado.** Nenhuma revisão: recusada, como todo ato da comissão.
- **Validade do processo seletivo terminada.** Reabrir não é convocar; a revisão é admitida, e a correção que
  daria prazo novo é recusada pela regra da `187`.
- **Pessoa que depois renunciou ou desistiu.** A revisão é recusada: a última palavra é dela.
- **Convocada de novo em outra lista e aceita lá.** A revisão é recusada, com o motivo: a pessoa já ocupa.
- **Dois membros revendo ao mesmo tempo.** Um grava; o outro lê que já foi revisto.
- **Não atendimento que sucedeu um aceite.** Tornado sem efeito, volta a valer o aceite.
- **Reversão de vaga para a ampla feita depois do não atendimento.** Não se desfaz: a tela diz que a vaga
  mudou de lista, e o caso segue a US2.

---

## Requirements *(mandatory)*

### A. O ato

- **FR-11600**: Quem pode registrar desfecho MUST poder tornar sem efeito um não atendimento **vigente**,
  num ato próprio, com hipótese e motivo obrigatórios.
- **FR-11601**: As hipóteses MUST ser: *a pessoa tinha respondido*; *erro de registro*; e *decisão
  administrativa ou de recurso*. A primeira MUST ser oferecida só quando o sistema registra resposta na
  chamada, pela situação da resposta da `211`.
- **FR-11602**: O ato MUST ser acréscimo: o não atendimento, o efeito dele e a apuração que ele provocou
  MUST continuar existindo e legíveis. Nada MUST ser alterado nem excluído.
- **FR-11603**: Com o ato, a chamada MUST voltar a não ter desfecho vigente, ou voltar ao desfecho que o não
  atendimento tinha sucedido.
- **FR-11604**: O vencimento MUST continuar o de antes. Prazo novo MUST ser só o da correção da convocação,
  que já existe.
- **FR-11605**: O ato MUST ser recusado com o Processo em estado final, com renúncia ou desistência válida da
  pessoa no curso, com a pessoa ocupando vaga por outra lista do curso, e quando o registro já foi revisto.
- **FR-11606**: A trilha MUST guardar autor, instante, hipótese, motivo, o registro revisto e a situação da
  resposta lida no ato.

### B. A vaga

- **FR-11610**: Tornado sem efeito o registro, o efeito dele na ocupação MUST deixar de contar. A pessoa MUST
  voltar a ser contada como antes do registro: ocupando, se era titular; chamada em aberto, se era suplente.
- **FR-11611**: O ato MUST NOT encerrar, suceder nem alterar convocação de outra pessoa.
- **FR-11612**: Antes de confirmar, a tela MUST dizer quem foi chamado para o recorte depois do não
  atendimento, a situação de cada um e se há vaga para todos.
- **FR-11613**: Sem vaga para todos, o ato MUST exigir a ciência de quem revê, e a tela MUST indicar os
  caminhos que já existem: a vaga acrescida (`097`) e a espera pela próxima vaga. O sistema MUST NOT escolher.
- **FR-11614**: A apuração seguinte MUST ser emitida no mesmo ato quando nada além dele tiver mudado, como nos
  desfechos (FR-882 da `050`).

### C. A lista e o portal

- **FR-11620**: Os não atendimentos vigentes de quem consta ter respondido MUST gerar a providência "Rever",
  de quem conduz, na natureza Convocação.
- **FR-11621**: Quem conduz MUST poder confirmar que o registro está certo, com motivo, e tirá-lo da
  providência sem mudar o efeito.
- **FR-11622**: A página da convocação no portal MUST dizer que o registro foi tornado sem efeito e que a
  comissão vai decidir, e MUST NOT prometer vaga.
- **FR-11623**: O histórico da convocação MUST mostrar os três atos em ordem.

### D. A chamada reaberta e as outras leituras *(acrescida em 26/12/2026, na revisão da entrega)*

- **FR-11624**: Entre as convocações vigentes de uma pessoa, o portal, a formalização e a planilha de matrícula MUST ler a mais
  recente, salvo quando ela se encerrou sem incluir e outra lista tem convocação em aberto, ou aceite registrado ou devolvido por
  revisão **depois** desse encerramento: então vale essa outra. Dentro de uma lista, MUST valer sempre a mais recente dela.
  O instante do encerramento e o do aceite MUST ser o do registro que **primeiro** deu à chamada esse sentido: corrigir o texto
  depois, sem mudar o sentido, não conta. **Emenda a FR-3669 e a FR-3670 da `117`**, cuja redação anterior está preservada lá. O aceite **anterior** ao encerramento da outra
  lista MUST continuar como estava: o alcance do indeferimento sobre ele é declarado por quem o registra, por decisão do usuário
  de 24/12/2026 que ainda espera entrega.
- **FR-11625**: A convocação reaberta MUST ficar fora do registro em conjunto do não atendimento e da contagem dele, e pedir decisão
  individual, até que a comissão a corrija ou registre outro desfecho. A reaberta sem vencimento MUST pedir essa decisão já.
- **FR-11626**: Com o Processo em estado final ou o Edital cancelado, o portal MUST NOT anunciar análise da comissão.

### Diretrizes de texto e de tela

- **UX-3200** — **"Tornar sem efeito"**, e não "desfazer" nem "excluir": o registro continua lá.
- **UX-3201** — **As duas pessoas na mesma tela**: quem volta e quem foi chamada no lugar, com a consequência
  de cada uma, antes do botão.
- **UX-3202** — **Sem promessa** no portal: "A comissão vai analisar", e não "Sua vaga foi devolvida".

### Key Entities

- **Revisão do não atendimento** (nova, append-only): aponta o desfecho revisto, com hipótese, motivo, autor e
  instante. No molde da decisão de renúncia sem efeito da `208`.
- **Confirmação do registro**: o motivo de quem leu e manteve. *(26/12/2026: é a outra decisão da mesma
  tabela da revisão, e não uma tabela própria.)*

## Success Criteria *(mandatory)*

- **SC-5400**: Uma pessoa com entrega completa, dada como ausente antes da `211`, chega ao aceite sem nenhum
  passo fora do sistema.
- **SC-5401**: Nenhuma revisão tira, reduz ou altera a convocação ou a vaga de outra pessoa.
- **SC-5402**: A contagem de linhas do não atendimento, do efeito e das apurações nunca diminui, e o conteúdo
  delas não muda.
- **SC-5403** *(com pessoas)*: quem conduz responde, lendo só a conferência, o que acontece com cada uma das
  duas pessoas.

## Perguntas ao usuário

**Respondidas em 26/12/2026: as cinco, pela recomendação.**

> **Aprovado pelo usuário em 26/12/2026**: as cinco perguntas seguem a recomendação escrita ao lado de cada uma.

| # | Pergunta | Recomendação |
|---|---|---|
| Q-RNA-1 | Quem revê pode ser quem registrou? | Pode, com a trilha. Com duas ou três pessoas na equipe, exigir outra trava o conserto |
| Q-RNA-2 | Com a vaga já ocupada por outra, a revisão é admitida? | Sim, com ciência. A pessoa volta a poder ser aceita, e a vaga que falta é decisão administrativa, por ato próprio. A alternativa é recusar até haver vaga, e deixar o erro de pé |
| Q-RNA-3 | Há limite de tempo para rever? | Não há, enquanto o Processo estiver em andamento |
| Q-RNA-4 | A confirmação de que o registro está certo (FR-11621) é necessária? | Sim: sem ela, a providência nunca some da lista de quem já conferiu |
| Q-RNA-5 | A regra vale só para o não atendimento, ou também para o indeferimento registrado por engano? | Só o não atendimento agora. O indeferimento tem fundamento de mérito, e revê-lo se parece com recurso |

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim: rever, ou confirmar, os não atendimentos de quem consta ter
   respondido. Com a `211` em vigor, só os anteriores a ela.
2. **Gera pendência para Minhas atividades?** Sim: "Rever N não atendimentos de quem enviou algo", natureza
   Convocação, de quem conduz. Linha nova na matriz de cobertura.
3. **Altera um fluxo existente?** Acrescenta uma ação ao cartão da chamada com não atendimento, que hoje não
   tem nenhuma.
4. **Muda tutorial ou ajuda contextual?** Sim: o guia da convocação, na parte dos desfechos.
5. **Pede procedimento novo?** Rodar o inventário da `211` antes, para saber quantos casos há.

## Assumptions

- **A `211` está implementada**: a situação da resposta é a leitura desta spec.
- **Não há produção.** O inventário da `211` diz se há caso em homologação.
- **Regra nova de banco.** Diferente da `211`, esta pede tabela append-only, com gatilho e privilégio.
