# Feature Specification: Envio dos eventos de conversão ao ifes-ads

**Feature Branch**: `210-eventos-de-conversao-ao-ifes-ads`, sobre a `main` em `dbc7644f`

**Created**: 2026-12-23

**Status**: Especificada a partir do estudo de 22 e 23/12/2026 e das decisões do usuário registradas em
"Clarifications", inclusive a resposta sobre a transparência ao candidato. Pronta para planejamento.

**Input**: o usuário quer saber, no ifes-ads (o sistema de campanhas de divulgação do Ifes), quais pessoas
alcançadas por uma campanha se inscreveram no GPS, foram convocadas e ocuparam a vaga. O ifes-ads cria uma API
segura para receber esses eventos, e o GPS a chama. **Uma falha nessa chamada não pode afetar a inscrição.** O que
liga um lead do ifes-ads a um candidato do GPS é o CPF e, na falta dele, o e-mail.

> **Faixa de identificadores.** Esta spec abre em **FR-11400** e **SC-5200**, e não define diretrizes de
> interface, porque não tem tela. O teto medido em 23/12/2026 na `main` (`dbc7644f`) era o requisito onze mil
> trezentos e quarenta e três, o critério cinco mil cento e cinco e a diretriz três mil e três. A faixa abre na
> centena seguinte, como as specs anteriores fizeram. O número `210` é o primeiro livre na `main` e nas branches
> remotas.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela feature. Uma
> decisão de outra feature é citada pelo assunto, nunca pelo número.

---

## Por que esta feature existe

O ifes-ads mede hoje o funil das campanhas até o clique: enviado, aberto e clicado. O que importa para a instituição vem depois, e mora no GPS: a inscrição, a convocação e a ocupação da vaga. Sem esse dado, as campanhas não podem ser comparadas pelo resultado.

Do lado do ifes-ads, a demanda **H17** cria a API de recebimento, a ligação entre campanha e edital e o funil. Esta spec é a outra metade: o GPS **envia** os eventos dos seus atos, sem que o envio jamais interfira nos atos.

O contrato entre os dois sistemas é único e está em [contracts/ifes-ads-eventos.md](contracts/ifes-ads-eventos.md). É uma cópia do contrato v1 congelado na H17 do ifes-ads.

### As palavras desta spec

| Palavra | O que quer dizer |
|---|---|
| **Evento de conversão** | O aviso, ao ifes-ads, de que um ato aconteceu no GPS: edital atualizado, inscrição enviada, inscrição cancelada, convocação ou desfecho da convocação |
| **Entrega** | O ifes-ads respondeu que registrou o evento, como novo ou como já recebido |
| **Tentativa** | Uma chamada ao ifes-ads para entregar um evento |
| **Falha temporária** | Uma tentativa sem entrega que vale repetir: ifes-ads fora do ar, lento, desligado ou com o relógio fora de sincronia |
| **Falha definitiva** | Uma tentativa recusada por motivo que a repetição não corrige (credencial errada, conteúdo recusado), ou um evento que passou do prazo de entrega |
| **Marco de início** | O instante configurado a partir do qual os atos geram evento. Os anteriores nunca são enviados |

---

## Clarifications

### Session 2026-12-23

Decisões do usuário no estudo, nos dois repositórios:

- **Envio só pelo GPS e fora do ato.** Um processo agendado, separado, lê os atos já gravados e os envia. Nenhum ato espera o ifes-ads ou depende dele.
- **Chaves.**
  - A inscrição enviada leva o CPF e os e-mails confirmados do candidato. Muitos leads não terão CPF, e o e-mail é chave obrigatória.
  - Os demais eventos **não** levam CPF nem e-mail; o ifes-ads os liga pela inscrição. O usuário perguntou se valeria mandar CPF e e-mails em todos os eventos, para análises futuras. Aceitou a avaliação de que o ganho é marginal e o custo de LGPD não se justifica.
- **Funil até a vaga.**
  - Entram a convocação (só a original, para vaga ou suplência) e todo desfecho da convocação, inclusive o que sucede outro.
  - Indeferimento e reclassificação vão agrupados como "outros", para não revelar modalidade de concorrência.
- **Sem envio histórico.** O GPS ainda não está em produção, e a integração entra junto com ele.
- **Todos os editais.** O GPS envia os eventos de todos os editais, com ou sem campanha no ifes-ads. Quem decide o que fazer com eles é o ifes-ads, que usa os editais sem campanha como grupo de comparação. O GPS não precisa saber de campanhas.
- **Transparência ao candidato (FR-11427).** Pela política de privacidade institucional do Ifes, fora do GPS (opção A, escolhida pelo usuário em 23/12/2026). As alternativas eram uma frase na revisão da inscrição ou os dois lugares.
- **Segurança da chamada.** Cada requisição é assinada com um segredo compartilhado. O ifes-ads recusa requisições com mais de 5 minutos de diferença de horário, o que exige relógios sincronizados.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — A inscrição chega ao ifes-ads sem que o candidato perceba (Priority: P1)

Uma candidata envia a inscrição no Edital 12/2026. Ela recebe o protocolo como sempre. Em até alguns minutos, o ifes-ads sabe que aquela inscrição existe e a liga ao lead dela, se houver. A candidata não vê nada diferente.

**Why this priority**: é a conversão que motivou a feature, e o primeiro elo do funil depois do clique.

**Independent Test**: com a integração ligada contra um ifes-ads de teste, enviar uma inscrição. Conferir que o envio não demorou mais que sem a integração e que, na execução seguinte do processo agendado, o ifes-ads recebeu o evento com o CPF e os e-mails confirmados.

**Acceptance Scenarios**:

1. **Given** a integração ligada, **When** uma inscrição é enviada, **Then** o envio é concluído sem nenhuma chamada ao ifes-ads, e a execução seguinte do processo agendado entrega o evento `inscricao_enviada`.
2. **Given** uma inscrição enviada e entregue, **When** a titular a cancela, **Then** a execução seguinte entrega `inscricao_cancelada` sem dado pessoal.
3. **Given** a candidata tem três e-mails confirmados na conta, **When** o evento é montado, **Then** ele leva o e-mail da inscrição e os confirmados da conta, sem repetição e com o principal primeiro.

---

### User Story 2 — O ifes-ads cai, e nada no GPS acontece (Priority: P1)

Durante as inscrições, o ifes-ads fica três dias fora do ar. No GPS, inscrições, cancelamentos, convocações e desfechos continuam normalmente. Quando o ifes-ads volta, o GPS entrega o que acumulou, sem duplicar nada lá.

**Why this priority**: é a condição que o usuário impôs à integração.

**Independent Test**:

1. Com o endereço do ifes-ads apontando para um destino que não responde, praticar todos os atos cobertos. Conferir que nenhum falha nem fica mais lento.
2. Restaurar o destino e conferir que todos os eventos pendentes são entregues uma vez só.

**Acceptance Scenarios**:

1. **Given** o ifes-ads não responde, **When** uma inscrição é enviada, **Then** ela é concluída com protocolo, no mesmo tempo de quando o ifes-ads responde.
2. **Given** o ifes-ads não responde, **When** o processo agendado executa, **Then** cada tentativa termina no tempo limite, é registrada como falha temporária e ganha uma próxima tentativa, em intervalo crescente.
3. **Given** eventos pendentes há três dias, **When** o ifes-ads volta, **Then** todos são entregues nas execuções seguintes, e um evento entregue duas vezes por causa de uma tentativa interrompida não aparece duplicado lá.
4. **Given** uma tentativa ficou sem resultado porque o processo foi interrompido no meio, **When** a próxima execução começa, **Then** essa tentativa é tratada como falha temporária e o evento é tentado de novo. Isso é seguro, porque o ifes-ads ignora eventos repetidos.

---

### User Story 3 — Convocação e desfecho completam o funil (Priority: P2)

A comissão convoca a candidata e, dias depois, registra o aceite. Uma semana depois, registra o cancelamento de matrícula por inércia. O ifes-ads recebe os três atos e mostra a candidata como convocada e, ao fim, como saída por inércia.

**Why this priority**: é o que leva o funil de "inscrito" a "matriculado", pedido explícito do usuário.

**Independent Test**: convocar, registrar aceite e depois inércia. Conferir os três eventos entregues, com o desfecho anterior indicado no terceiro e sem CPF nem e-mail em nenhum deles.

**Acceptance Scenarios**:

1. **Given** uma convocação original para vaga, **When** ela é registrada, **Then** um evento `convocada` é entregue.
2. **Given** uma convocação corrige outra, **When** ela é registrada, **Then** nenhum evento novo é gerado.
3. **Given** uma convocação para regularizar, **When** ela é registrada, **Then** nenhum evento `convocada` é gerado.
4. **Given** cada um dos sete desfechos, **When** ele é registrado, **Then** o evento leva o resultado e o motivo da tabela do contrato, com indeferimento e reclassificação como `outros`.
5. **Given** um desfecho que sucede outro, **When** ele é registrado, **Then** o evento indica o desfecho anterior.

---

### User Story 4 — O edital aparece no ifes-ads para ser ligado à campanha (Priority: P2)

Quando um edital é publicado, retificado, encerrado ou cancelado, o ifes-ads recebe o retrato dele: número, ano, título, unidade e situação. Assim, quem cria a campanha encontra o edital digitando o nome.

**Why this priority**: sem o edital no ifes-ads, não há como ligar campanha e edital, e a atribuição perde a precisão.

**Independent Test**: publicar, retificar o título e encerrar um edital. Conferir os três retratos entregues, cada um com a situação e o título vigentes no ato.

**Acceptance Scenarios**:

1. **Given** um edital publicado, **When** o processo agendado executa, **Then** o evento `edital_atualizado` é entregue com situação `PUBLICADO`.
2. **Given** uma retificação publicada que muda o título, **When** ela é publicada, **Then** um novo retrato é entregue com o título novo.
3. **Given** um edital encerrado ou cancelado, **When** a situação muda, **Then** um retrato com a nova situação é entregue.

---

### User Story 5 — A operação vê o que falhou e trata (Priority: P3)

O segredo foi trocado no ifes-ads e esquecido no GPS. As tentativas passam a ser recusadas por assinatura inválida. A operação recebe um alerta, corrige a configuração e libera os eventos recusados para nova tentativa, com motivo registrado.

**Why this priority**: falha definitiva sem alerta seria perda silenciosa do funil.

**Independent Test**: configurar um segredo errado. Conferir o alerta e a situação do envio. Corrigir, liberar com motivo e conferir a entrega.

**Acceptance Scenarios**:

1. **Given** uma resposta de falha definitiva, **When** a execução termina, **Then** ela sinaliza falha ao agendador, que dispara o alerta da operação.
2. **Given** eventos com falha definitiva, **When** a operação consulta a situação, **Then** vê totais por tipo e por resultado e o evento pendente mais antigo, sem dado pessoal.
3. **Given** a causa corrigida, **When** a operação libera os eventos com motivo, **Then** eles voltam a ser tentados, e a liberação fica registrada com quem, quando e por quê.

---

### Edge Cases

- **A inscrição foi cancelada antes de o evento de envio ser entregue.** Os dois eventos são entregues, na ordem dos atos. O ifes-ads aceita em qualquer ordem, mas a ordem natural é preferida.
- **O candidato tem mais de dez e-mails confirmados.** Vão o da inscrição, o principal e os demais, até dez.
- **A identidade não tem e-mail confirmado** (identidade criada por reconciliação). O evento vai só com o CPF e a lista de e-mails vazia.
- **O candidato confirmou um e-mail depois da inscrição, e o evento ainda não foi entregue.** O evento é montado no momento do envio, com os e-mails confirmados naquele momento.
- **Ato anterior ao marco de início.** Nunca gera evento, mesmo que a integração seja ligada depois.
- **O ifes-ads responde `horario_fora_da_janela`.** É falha temporária com alerta: o relógio de algum dos servidores está errado, e repetir resolve quando ele for corrigido.
- **Evento tentado sem sucesso por mais de 7 dias.** Ele passa a falha definitiva por expiração, com alerta. A operação pode liberá-lo de novo.
- **A integração é desligada com eventos pendentes.** Nada é enviado enquanto estiver desligada. Ao religar, os pendentes seguem, respeitado o marco de início.
- **Duas execuções do processo agendado se sobrepõem.** Só uma envia, a outra termina sem fazer nada.
- **Um ato é praticado enquanto o processo agendado lê.** O processo não trava as tabelas dos atos. O ato novo é visto na execução seguinte.

---

## Requirements *(mandatory)*

### Functional Requirements

#### Isolamento dos atos

- **FR-11400**: Nenhum ato do GPS (publicação, retificação, encerramento e cancelamento de edital, envio e cancelamento de inscrição, convocação e registro de desfecho) PODE chamar o ifes-ads, esperar por ele ou depender da resposta dele. Esses atos NÃO DEVEM ser alterados por esta feature.
- **FR-11401**: O envio DEVE ser feito por um processo agendado próprio, executado a cada minuto, que só **lê** os atos já gravados. Ele NÃO DEVE travar as tabelas desses atos nem gravar nelas.
- **FR-11402**: Só uma execução do processo agendado PODE enviar de cada vez. Uma execução que encontre outra em curso DEVE terminar sem enviar e sem sinalizar falha.
- **FR-11403**: Cada tentativa DEVE ter tempo limite de 5 segundos. Cada execução DEVE ter um teto configurável de eventos, para não se estender além do minuto.

#### Quais atos geram evento

- **FR-11404**: DEVEM gerar evento, a partir do marco de início:
  - a publicação do edital, cada retificação publicada, o encerramento e o cancelamento (`edital_atualizado`);
  - o envio da inscrição (`inscricao_enviada`);
  - o cancelamento da inscrição pela titular, da `190` (`inscricao_cancelada`);
  - a convocação original para vaga inicial ou suplência (`convocada`);
  - cada desfecho da convocação, inclusive o sucessor (`desfecho_da_convocacao`).
- **FR-11405**: As convocações que corrigem outra e as convocações para regularizar NÃO DEVEM gerar `convocada`. Os desfechos delas DEVEM gerar evento.
- **FR-11406**: Atos anteriores ao marco de início NÃO DEVEM gerar evento em hipótese alguma. Não há envio histórico.
- **FR-11407**: Os eventos de todos os editais DEVEM ser enviados, sem distinguir os que têm campanha no ifes-ads.

#### Conteúdo

- **FR-11408**: O conteúdo de cada evento DEVE seguir o contrato v1 ([contracts/ifes-ads-eventos.md](contracts/ifes-ads-eventos.md)) e NÃO DEVE incluir nenhum campo além dos que ele define.
- **FR-11409**: Só `inscricao_enviada` PODE levar dado pessoal: o CPF normalizado da inscrição e até dez e-mails. Os e-mails são o da inscrição e os confirmados da conta da titular, sem repetição, em minúsculas, com o principal primeiro.
- **FR-11410**: NUNCA DEVEM ser enviados: nome, data de nascimento, telefone, modalidade de concorrência, lista de concorrência, documentos, respostas do formulário, pontuação, motivo de cancelamento declarado ou fundamento de desfecho.
- **FR-11411**: O resultado e o motivo do desfecho DEVEM seguir a tabela do contrato. Indeferimento e reclassificação DEVEM ir como `outros`.
- **FR-11412**: O `id_evento` DEVE ser o mesmo em todas as tentativas do mesmo fato, derivado da identidade do ato. Assim o ifes-ads reconhece repetições.
- **FR-11413**: O conteúdo DEVE ser montado **no momento de cada tentativa**, a partir dos atos gravados, e NÃO DEVE ser guardado.

#### Entrega, falhas e novas tentativas

- **FR-11414**: Cada requisição DEVE ser assinada com o segredo compartilhado e com o horário do envio, como o contrato define. O segredo DEVE ser lido de um arquivo fora do repositório, indicado por configuração, e NUNCA DEVE aparecer em log, mensagem de erro ou registro.
- **FR-11415**: As respostas DEVEM ser classificadas como o contrato define:
  - **entregue:** `202 aceito` ou `200 ja_recebido`;
  - **falha temporária:** `401 horario_fora_da_janela`, `503`, outro `5xx`, tempo esgotado ou sem conexão;
  - **falha definitiva:** `400`, `401 assinatura_invalida`, `413` ou qualquer resposta que o contrato não preveja.
- **FR-11416**: Uma falha temporária DEVE agendar nova tentativa em intervalos crescentes (1, 5, 15 e 30 minutos, depois 1, 2 e 6 horas, e a cada 6 horas daí em diante), até 7 dias depois da primeira tentativa, ou da última liberação (FR-11425). Passado esse prazo, o evento DEVE ir para falha definitiva por expiração. *(Emenda do planejamento, 23/12/2026: o prazo contava "depois do ato", o que expiraria tudo ao religar uma integração desligada por uma semana, contra a FR-11421. A decisão está no research, D-006.)*
- **FR-11417**: Uma tentativa iniciada e sem resultado registrado, por exemplo por interrupção do processo, DEVE ser tratada como falha temporária na execução seguinte. Diferente dos avisos aos candidatos da `066`, aqui repetir é seguro, porque o ifes-ads ignora eventos repetidos.
- **FR-11418**: Os eventos DEVEM ser enviados na ordem dos atos, sem que um evento em falha impeça os seguintes.
- **FR-11419**: Toda tentativa e todo resultado DEVEM ser registrados de forma **append-only**, protegida por gatilho e por privilégio ausente, como as demais tabelas desse tipo. O registro guarda:
  - o `id_evento`, o tipo e a identidade do ato de origem;
  - o número da tentativa;
  - os instantes de início e de fim;
  - a classificação, o código HTTP e o código de erro do contrato.
- **FR-11420**: O registro de tentativas NÃO DEVE conter o conteúdo enviado nem dado pessoal. Os logs do processo DEVEM ter apenas identificadores, tipos, classificações e quantidades.

#### Configuração e operação

- **FR-11421**: A integração DEVE ter uma chave liga/desliga, **desligada por padrão**. Desligada, nenhum evento é enviado e nenhum é perdido: os atos continuam elegíveis a partir do marco de início.
- **FR-11422**: Ligar a integração DEVE exigir o endereço do ifes-ads, o arquivo do segredo e o marco de início. Faltando algum, o processo agendado DEVE recusar a execução com mensagem que nomeia o item ausente, sem mostrar o valor.
- **FR-11423**: A execução DEVE sinalizar falha ao agendador do sistema, disparando o alerta da operação já usado pelo despacho de avisos, quando:
  - registrar ao menos uma nova falha definitiva, ou uma falha temporária por `horario_fora_da_janela`;
  - houver evento pendente há mais de 24 horas. Neste caso, no máximo uma vez por dia.

  Estados normais não sinalizam falha: desligada, nada a fazer, outra execução em curso, falha temporária comum.
- **FR-11424**: A operação DEVE ter um comando de **situação** que mostra, sem dado pessoal:
  - totais por tipo e por classificação;
  - o evento pendente mais antigo;
  - as últimas falhas definitivas, com código.
- **FR-11425**: A operação DEVE ter um comando para **liberar** eventos em falha definitiva para novas tentativas, por tipo ou por identificador, com motivo obrigatório. A liberação é registrada (quem, quando, motivo e quantos eventos), de forma append-only, e o prazo de 7 dias recomeça a contar a partir dela.

#### LGPD

- **FR-11426**: A finalidade do envio DEVE estar declarada como "medir a eficácia da divulgação institucional dos processos seletivos". Os dados enviados DEVEM se limitar ao que a finalidade exige (FR-11409 e FR-11410).
- **FR-11427**: O candidato DEVE ser informado do envio ao sistema de divulgação do Ifes **pela política de privacidade institucional do Ifes**, fora do GPS (decisão do usuário, 23/12/2026). Nenhuma tela do GPS muda por esta feature. A integração NÃO DEVE ser ligada em produção antes de a política publicada mencionar esse uso.

### Key Entities

- **Tentativa de entrega**:
  - uma chamada ao ifes-ads para um evento: `id_evento`, tipo, ato de origem, número da tentativa e início;
  - append-only;
  - sem conteúdo e sem dado pessoal.
- **Resultado da tentativa**:
  - o que a chamada produziu: classificação, código HTTP, código de erro do contrato e fim;
  - append-only, no máximo um por tentativa.
- **Liberação para nova tentativa**:
  - o ato da operação que devolve eventos em falha definitiva à fila: quem, quando, motivo e quais eventos;
  - append-only.
- **Os atos de origem** (sem mudança):
  - Edital e as versões publicadas dele;
  - Inscrição e o ato de cancelamento da `190`;
  - Convocação;
  - Desfecho da convocação;
  - a identidade da titular e os e-mails confirmados dela.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-5200**: Com o ifes-ads fora do ar, 100% dos atos cobertos são concluídos. O tempo do envio da inscrição não muda em relação à integração desligada (diferença dentro da variação normal, em 30 envios de cada).
- **SC-5201**: Com o ifes-ads disponível, 95% dos eventos são entregues em até 3 minutos depois do ato.
- **SC-5202**: Depois de 3 dias de indisponibilidade simulada, todos os eventos acumulados são entregues em até 1 hora depois do retorno, e nenhum aparece duplicado no ifes-ads.
- **SC-5203**: Um teste com valores-sentinela de CPF e e-mail não os encontra em nenhuma tabela de registro desta feature nem nos logs do processo, em nenhum dos resultados possíveis.
- **SC-5204**: Na homologação de ponta a ponta com a H17, os totais de um edital de teste no ifes-ads batem com o GPS: inscrições enviadas, canceladas, convocadas e que ocuparam a vaga.
- **SC-5205**: Uma falha definitiva provoca o alerta da operação na mesma execução em que é registrada.

---

## Avaliação de LGPD *(exigida pela Constituição, princípio III)*

- **Finalidade:** medir a eficácia da divulgação institucional dos processos seletivos (FR-11426). É compatível com a finalidade original do dado, porque a seleção é política pública do Ifes, e a divulgação dela também.
- **Base legal sugerida:** execução de política pública e de competência legal do órgão (art. 7º, III, e art. 23 da LGPD). **Cabe ao encarregado de dados confirmá-la antes de a integração ser ligada em produção.**
- **Necessidade e minimização:**
  - só o CPF e os e-mails, e só no evento de inscrição;
  - no ifes-ads, eles servem para encontrar o lead e são descartados, como manda a H17;
  - convocação e desfecho vão sem dado pessoal;
  - indeferimento e reclassificação são agrupados para não revelar a modalidade, que é dado sensível por associação (cota racial, PcD).
- **Transparência:** pela política de privacidade institucional do Ifes (FR-11427). A política publicada tem de mencionar o uso antes de a integração ser ligada em produção.
- **Segurança:**
  - HTTPS, assinatura com segredo em arquivo fora do repositório e janela de horário;
  - IP liberado só para o GPS, no ifes-ads;
  - registros e logs sem dado pessoal.
- **Retenção:**
  - no GPS, os registros de tentativa não têm dado pessoal e seguem a regra das demais tabelas append-only;
  - no ifes-ads, a H17 define o prazo de guarda dos editais sem campanha (12 meses, configurável).
- **Compartilhamento:** entre dois sistemas do mesmo controlador (Ifes). Não há transferência a terceiros.

---

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim. A operação de TI passa a atender o alerta de falha definitiva e de pendência antiga, e a liberar eventos depois de corrigir a causa. Nenhum papel do GPS ganha tarefa.
2. **Gera pendência para Minhas atividades?** Não. As falhas são de infraestrutura e são tratadas pelo alerta e pelos comandos de operação. Nenhum usuário do GPS pode resolvê-las, e por isso não entra linha na matriz de cobertura.
3. **Altera um fluxo existente?** Não. O envio acontece por fora dos atos, e a transparência ao candidato fica na política de privacidade institucional, não numa tela do GPS (FR-11427).
4. **Muda tutorial ou ajuda contextual?** Não. Nenhuma tela, rótulo ou bloco "Entenda o ato" muda.
5. **Pede procedimento novo?** Sim, quatro, fora do GPS, registrados no quickstart e no guia de implantação:
   - criar e guardar o segredo compartilhado;
   - instalar o timer do systemd com o alerta;
   - garantir NTP no servidor;
   - levar a finalidade e a base legal ao encarregado de dados e pedir a atualização da política de privacidade institucional do Ifes (FR-11427), antes de ligar em produção.

---

## Assumptions

- O ifes-ads entrega a H17 com o contrato v1 antes da homologação desta feature. Até lá, os testes usam um servidor falso que segue o contrato.
- "Curso" é o Perfil do edital. O nome enviado é o nome publicado do Perfil.
- A unidade enviada no retrato do edital é a unidade responsável pelo edital, como publicada.
- O volume esperado é de algumas dezenas de milhares de eventos por ano, e o teto por execução comporta os picos de fim de inscrição.
- O alerta da operação reaproveita o mecanismo já documentado para o despacho de avisos (`OnFailure` do systemd).
