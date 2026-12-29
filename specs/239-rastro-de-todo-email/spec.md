# Feature Specification: Todo e-mail do GPS deixa rastro

**Feature Branch**: `claude/239-rastro-de-todo-email`

**Created**: 2026-12-29

**Status**: pedida pelo usuário em 29/12/2026, especificada e implementada no mesmo dia

**Input**: "Todo envio de e-mail realizado pelo sistema deve possuir rastreabilidade, independentemente de seu conteúdo ser armazenado ou disponibilizado para consulta. [...] O histórico deve contemplar também falhas, tentativas interrompidas e reenvios, inclusive quando a conexão com o servidor de correio não for estabelecida. [...] Não criar estruturas redundantes."

**Depende de**: `235` e `236`, na `main` desde 29/12/2026.

> **Faixa de identificadores.** Abre em **FR-14100** e **SC-7500**, depois da `238`, ainda em PR. Decisões de outras features são citadas pelo assunto.

## Por que esta feature existe

A `235` registrou as mensagens **ao candidato** fora da fila, e a `066` já registrava as da fila. A pergunta do usuário foi se isso cobre todo e-mail. Não cobre. Cinco lacunas, achadas lendo cada envio do código:

| # | Lacuna | O que se perde hoje |
|---|---|---|
| L-1 | O aviso de novo caso de CPF coincidente, à presidência ou aos Gestores | Tudo: a falha vai só ao log, e o que saiu não deixa nada |
| L-2 | O convite para acompanhar as inscrições | A falha, os reenvios e o identificador. Fica só o último instante aceito |
| L-3 | O código de quem foi convidado a acompanhar | O motivo da falha e o identificador. Fica só se foi aceito |
| L-4 | A fila dos avisos, quando a conexão não abre | O aviso fica "na fila" e depois "não saiu no prazo", sem dizer por quê |
| L-5 | A confirmação da inscrição, se o processo cai no meio | O registro nasce dentro da transação e some com ela |

A matriz com todas as mensagens está em [contracts/matriz.md](contracts/matriz.md).

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Nenhum envio some (Priority: P1)

A presidência diz que não recebeu o aviso do caso de CPF coincidente. O Gestor abre a página dela no Apoio ao atendimento e lê que o servidor recusou o endereço.

**Independent Test**: enviar cada tipo de mensagem com o servidor aceitando, recusando e fora do ar, e conferir o registro dos três.

1. **Given** qualquer mensagem do GPS, **When** ela sai, é recusada ou o servidor não atende, **Then** há registro com o tipo, o endereço, o instante, o resultado e o identificador.
2. **Given** um convite enviado de novo, **When** o segundo envio falha, **Then** há dois registros, e o primeiro não se perde.
3. **Given** o processo derrubado no meio da confirmação da inscrição, **When** se lê o histórico, **Then** há uma mensagem de que não se sabe se saiu.

### User Story 2 — O aviso parado diz por quê (Priority: P1)

O servidor de correio ficou fora do ar das 14h às 16h. Quem abre o aviso, ou a página de uma pessoa que o espera, lê que o GPS tentou e não conseguiu conexão.

**Independent Test**: despachar com o servidor fora do ar, ler a página do aviso e a da pessoa, religar e conferir que o aviso sai.

1. **Given** avisos na fila, **When** a conexão não abre, **Then** cada aviso guarda desde quando, uma vez por queda, **and** nenhuma tentativa se gasta.
2. **Given** a queda, **When** o servidor volta, **Then** o aviso sai, **and** o registro da queda continua.
3. **Given** o aviso que venceu sem sair, **When** se abre a pessoa, **Then** a mensagem diz que não saiu no prazo e que faltou conexão.

### User Story 3 — Ler o que a pessoa recebeu (Priority: P2)

Ana escreve "recebi um e-mail e não entendi". Lúcia abre a mensagem no Apoio e lê o mesmo texto.

**Independent Test**: abrir um aviso da fila e comparar com o que saiu; abrir um código de acesso e conferir que não há texto.

1. **Given** um aviso da fila, **When** se abre a mensagem, **Then** há o assunto e o texto que o GPS guarda, com o nome da pessoa.
2. **Given** o aviso do horário de uma entrevista remota, **When** se abre o texto, **Then** o endereço da sala não aparece.
3. **Given** uma mensagem sem texto guardado, **When** se abre, **Then** a tela diz em uma frase o que ela leva, **and** nunca o código.

### User Story 4 — A próxima mensagem já nasce com rastro (Priority: P1)

Uma feature futura cria um e-mail novo e chama o Django direto. A suíte falha e diz por onde enviar.

**Independent Test**: pôr um envio direto num módulo e ver a suíte recusar.

### Edge Cases

- **EC-1 O registro não grava.** A mensagem sai do mesmo jeito, como na `235`: sem isso, uma tabela com defeito impediria todo mundo de entrar. Fica a linha de erro no log, com código próprio.
- **EC-2 A mensagem nem se compõe.** Não houve envio. Fica no log e, na convocação, na confirmação e no código, também no registro do próprio ato.
- **EC-3 O convidado também é candidato.** O convite não aparece na página dele: conta que ele acompanha um Edital, que pode ser de outra unidade.
- **EC-4 O correio cai duas vezes durante o mesmo aviso.** São dois registros, porque houve envio entre as quedas.
- **EC-5 A queda no meio de uma execução da fila.** A mensagem em curso fica como "não se sabe se saiu", como já era; as seguintes esperam.
- **EC-6 O envio de teste pelo terminal (`sendtestemail`).** É ferramenta do Django, da infraestrutura, e não mensagem do GPS. Quem quer rastro usa a mensagem de teste do diagnóstico.

## Requirements *(mandatory)*

### A. A regra

- **FR-14100**: Todo e-mail que o GPS envia, a candidato, à equipe ou a convidado, MUST deixar registro do envio, seja qual for o resultado, e mesmo que a conexão com o servidor não se abra.
- **FR-14101**: O registro MUST nascer antes do envio. Se o processo cair no meio, MUST ficar que não se sabe se a mensagem saiu.
- **FR-14102**: Cada reenvio MUST deixar registro próprio, e MUST NOT apagar o anterior.
- **FR-14103**: O registro MUST ser um dos três que já existem: o da fila dos avisos (`066`), o de envios (`235`) ou o da mensagem de teste (`224`). MUST NOT haver cópia entre eles nem tabela nova.
- **FR-14104**: Os prazos aprovados na `235` MUST valer para os tipos novos do registro de envios. Nenhum registro MUST guardar código de acesso, e o de envios MUST continuar sem assunto e sem corpo (`FR-13733`).

### B. As lacunas

- **FR-14110**: O aviso de caso de CPF coincidente à equipe, o convite para acompanhar e o código de quem acompanha MUST passar pelo registro de envios.
- **FR-14111**: Quando a conexão da fila não se abre, cada aviso que esperava MUST guardar na trilha que não houve conexão e desde quando, uma vez por queda. MUST NOT gastar tentativa nem mudar quando o aviso sai. O registro MUST NOT trazer endereço nem a resposta do servidor.
- **FR-14112**: O registro da confirmação da inscrição MUST sobreviver à queda do processo. A regra que impede a mensagem dupla (`181`) MUST NOT mudar.

### C. O que se vê

- **FR-14120**: No Apoio, a mensagem da fila MUST mostrar o assunto e o texto que o aviso guarda, com o nome da pessoa. O endereço da sala virtual MUST NOT aparecer.
- **FR-14121**: A mensagem sem texto guardado MUST dizer em uma frase o que leva. O GPS MUST NOT recompor o texto: o modelo pode ter mudado.
- **FR-14122**: A mensagem da fila que espera ou que não saiu no prazo MUST dizer que faltou conexão, quando foi o caso, no Apoio e na página do aviso.
- **FR-14123**: O convite e o código de quem acompanha MUST NOT aparecer na página de um candidato (EC-3), nem mudar o que ela diz do acesso dele.
- **FR-14124**: A página de alguém da equipe, no Apoio, MUST mostrar as mensagens que o GPS enviou a ela, só as de Edital da unidade de quem consulta.

### D. O futuro

- **FR-14130**: A suíte MUST recusar envio que não passe por um dos três registros, inclusive pelos atalhos do Django que hoje ninguém usa.
- **FR-14131**: A suíte MUST recusar tipo de mensagem que não esteja na matriz ou que não tenha a frase do que leva.

## Success Criteria *(mandatory)*

- **SC-7500**: 100% dos tipos do registro de envios têm teste com o servidor aceitando, recusando e fora do ar.
- **SC-7501**: Nenhuma tabela nova.
- **SC-7502**: Uma queda de duas horas com a fila cheia gera um registro por aviso, e não um por minuto.
- **SC-7503**: Quem atende lê o texto de um aviso com um clique a mais na mensagem.

## O que fica de fora

Recibo de leitura ou de entrega: o servidor aceitar é o que o GPS sabe. Tela única com todos os e-mails: cada um se lê onde a dúvida aparece. Reenviar por aqui o que hoje não se reenvia.

## Avaliação de LGPD *(exigida pela Constituição, princípio III)*

- **Finalidade:** a mesma da `235`, responder a quem não recebeu.
- **Dado novo:** o e-mail de quem é da equipe e de quem foi convidado, no registro de envios, com o prazo dele: 365 dias, ou 30 para o endereço que nunca concluiu a entrada. O GPS já guardava os dois.
- **Acesso novo:** o Apoio passa a ler o texto dos avisos. Ele não traz CPF, telefone nem documento; o endereço da sala é tirado.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. Só mostra mais a quem já atende.
2. **Gera pendência para Minhas atividades?** Não.
3. **Precisa de ajuda na tela?** Não. As frases são da própria linha.
4. **Muda a Documentação do Sistema?** Sim, a seção do Apoio, depois do merge.
5. **Vira nota nas Novidades?** Sim, uma incremental, depois do merge.
