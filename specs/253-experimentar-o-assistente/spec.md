# Feature Specification: Experimentar o assistente, dentro da administração

**Feature Branch**: `claude/253-experimentar`, sobre a `claude/252-servico-de-ia-1c`

**Created**: 2026-12-30

**Status**: aprovada pelo usuário em 30/12/2026, com refinamentos, a partir da [proposta](../../doc/proposta-experimentar-o-assistente-2026-12-30.md) e do
[protótipo](../../doc/estudo-servico-de-ia-institucional-2026-12-30/prototipo-experimentar.html).

**Input**: o administrador quer conversar com o assistente sobre um Edital publicado, com o modelo do Ifes, e ver por que cada resposta seria mostrada ou barrada, **sem
habilitar o assistente para ninguém**.

> Faixa: FR-15700 a FR-15731, SC-8700 a SC-8706, UX-4600 a UX-4603. Tetos medidos na branch da `252`: FR-15642, SC-8606, UX-4502.

## As decisões do usuário (30/12/2026)

1. As conversas de experimento ficam 30 dias, com exclusão automática, acesso restrito e isolamento entre administradores.
2. A resposta barrada aparece só ali, na conversa do próprio administrador, com o motivo.
3. Experimenta-se modelo já conferido sem mudar o que está em uso, e versão anterior do Edital.
4. Repetir a pergunta em outro modelo é ato explícito. Comparar dois modelos ao mesmo tempo fica para depois.
5. A experimentação e a avaliação dos 95 casos ficam separadas.
6. Resposta aprovada nas verificações não pode parecer correta por isso.

## Fora do escopo

- abertura pública em produção, avaliação formal, nota às respostas, comparação simultânea;
- rascunho de Edital: as fontes do assistente são o texto publicado;
- mudar a forma de recuperar as fontes (RAG, seleção, reaproveitamento de contexto): estudo próprio, depois do primeiro teste real.

## User Scenarios

### US1 — Conversar e entender a resposta (P1)

1. **Given** um serviço configurado e ninguém habilitado, **When** o administrador escolhe um Edital e pergunta, **Then** vê à esquerda o que o candidato veria e, à direita, se a
   resposta seria mostrada ou barrada, por quê, e os trechos do Edital.
2. **Given** uma resposta barrada, **Then** a direita mostra o que o modelo escreveu e cada motivo; a esquerda, a frase que o candidato leria.
3. **Given** uma resposta que passou, **Then** a página diz que ela ainda pode estar errada e o que conferir.

### US2 — Repetir em outro modelo (P1)

1. **Given** uma pergunta feita, **When** ele escolhe outro modelo conferido e confirma, **Then** a mesma pergunta vai a esse modelo com o mesmo Edital, a mesma versão, o mesmo instante e
   o mesmo histórico anterior, numa conversa nova.
2. **Then** a análise da pergunta lista os resultados de cada modelo, recolhidos, com o caminho para cada conversa.

### US3 — Voltar a um experimento (P1)

1. **Given** conversas dos últimos 30 dias, **When** ele abre Experimentar, **Then** vê data, Edital, modelo e pergunta inicial de cada uma, e continua de onde parou.
2. **Given** as conversas de outro administrador, do piloto ou de visitantes, **Then** nenhuma aparece, e o endereço de uma delas responde como inexistente.

### US4 — Saber se o Edital cabe (P1)

1. **Given** um Edital e um modelo escolhidos, **Then** a página diz se cabe, quanto ocupa e quanto sobra para a conversa, antes de qualquer pergunta.
2. **Given** um que não cabe, **Then** ela diz por quê e, se houver, qual modelo conferido o atende; a conversa não começa.
3. **When** ele abre a compatibilidade, **Then** vê os Editais publicados contra os modelos conferidos, sem nenhuma chamada ao modelo.

## Functional Requirements

### A conversa

- **FR-15700**: A experimentação MUST usar a mesma função que responde ao candidato, com a mesma montagem, a mesma conferência e os mesmos limites. MUST NOT haver segunda implementação.
- **FR-15701**: O painel da esquerda MUST ser o mesmo trecho de tela da página pública.
- **FR-15702**: Ela MUST funcionar com o assistente desabilitado para a equipe e para todos os Editais, e MUST NOT habilitá-lo.
- **FR-15703**: Só Edital publicado MUST poder ser escolhido, na versão vigente ou numa que já vigorou.
- **FR-15704**: Na versão anterior, o instante da consulta MUST ser o último em que ela valeu. A página MUST dizer que o candidato só conversa sobre a vigente.
- **FR-15705**: MUST exigir `ia:administrar`, pela entrada institucional.
- **FR-15706**: As perguntas de experimento MUST ocupar as mesmas vagas simultâneas das demais.

### Os modelos

- **FR-15707**: MUST poder experimentar o modelo em uso e todo modelo com conferência aprovada cuja chave ainda esteja guardada, inclusive antes de o serviço ter um modelo em uso.
- **FR-15708**: Experimentar outro modelo MUST NOT mudar a configuração vigente, nem suspendê-la: resposta de instalação estranha num modelo em experimento invalida só a conferência dele.
- **FR-15709**: Modelo que deixou de estar disponível MUST deixar a conversa só para leitura, com a explicação.

### A análise

- **FR-15710**: Cada resposta MUST ter uma de quatro situações, escrita e não só em cor: seria mostrada, barrada, resposta pronta sem modelo, sem resposta.
- **FR-15711**: A que seria mostrada MUST NOT usar a cor nem a palavra de "certo", e MUST vir com o aviso de que passou em verificações automáticas e com o que a pessoa precisa conferir.
- **FR-15712**: A barrada MUST mostrar o que o modelo escreveu, quando houve texto, com o aviso de que o candidato não vê, e cada motivo em palavras.
- **FR-15713**: Os trechos do Edital usados MUST aparecer com o lugar e o ato de origem.
- **FR-15714**: Os detalhes técnicos MUST vir recolhidos: modelo, instalação, tempo, tokens lidos e escritos, ocupação do contexto, versão das instruções e situação gravada.

### Repetir

- **FR-15715**: A repetição MUST preservar Edital, versão, instante e as trocas anteriores à pergunta, e MUST fazer uma chamada só, por ato da pessoa.
- **FR-15716**: Ela MUST abrir conversa nova, ligada à de origem, e MUST NOT alterar a de origem.
- **FR-15717**: A análise MUST listar os resultados da mesma pergunta nos outros modelos.

### O histórico e a guarda

- **FR-15718**: O administrador MUST ver só as próprias conversas, e MUST poder retomá-las e apagá-las.
- **FR-15719**: Conversa de outro administrador, do piloto ou da página pública MUST responder 404.
- **FR-15720**: As conversas MUST ser apagadas 30 dias depois de começadas, pela limpeza diária. A página MUST dizer a data.
- **FR-15721**: As trocas de experimento MUST ficar fora da avaliação, da exportação das sessões do piloto e da exclusão dos registros do piloto.
- **FR-15722**: CPF, e-mail e telefone MUST ser mascarados, como nas demais trocas.

### A compatibilidade

- **FR-15723**: O cálculo MUST somar instruções, fontes, uma pergunta do tamanho máximo, a margem e a reserva da resposta, com o contador do próprio modelo.
- **FR-15724**: MUST NOT chamar o modelo.
- **FR-15725**: Sem caber, a página MUST dizer quanto falta, indicar outro modelo conferido que caiba, se houver, e não começar a conversa.
- **FR-15726**: O histórico MUST ser tratado como o que é: sem espaço, saem os turnos mais antigos. A página MUST dizer quanto sobra para ele.
- **FR-15727**: A visão consolidada MUST mostrar os Editais publicados mais recentes contra cada modelo conferido, com o contexto que cada Edital pede.

### Nas outras specs

- **FR-15728**: A FR-1461 da `071` ganha uma exceção, e só esta: a tela mostra ao administrador as próprias trocas de experimento.
- **FR-15729**: A FR-15639 da `252` continua: a página do assistente não chama o serviço.
- **FR-15730**: Nenhuma configuração, variável ou permissão nova.
- **FR-15731**: O roteiro do primeiro teste real MUST ser todo pela interface e MUST NOT depender de habilitar o assistente para ninguém.

## Experiência

- **UX-4600**: À esquerda, o que o candidato veria; à direita, o que só a administração vê. No celular, um embaixo do outro, nessa ordem.
- **UX-4601**: A espera usa as mesmas frases do painel do candidato, sem prometer prazo.
- **UX-4602**: A comparação entre modelos fica recolhida até ser pedida.
- **UX-4603**: Sem script, tudo funciona por formulário.

## Success Criteria

- **SC-8700**: Com ninguém habilitado, o percurso passa no navegador: escolher, perguntar, analisar, repetir em outro modelo, voltar pelo histórico e ver a compatibilidade.
- **SC-8701**: A mesma pergunta pela experimentação e pela página pública leva ao modelo as mesmas mensagens, byte a byte.
- **SC-8702**: Um administrador recebe 404 em toda rota da conversa de outro, do piloto e de visitante.
- **SC-8703**: Repetir faz uma chamada, com as mesmas mensagens da original.
- **SC-8704**: Abrir a página, escolher Edital e ver a compatibilidade faz zero conversas com o modelo.
- **SC-8705**: Trinta dias depois, a limpeza deixa zero trocas de experimento, e nenhuma das outras é tocada.
- **SC-8706**: O usuário faz o primeiro teste real pelo roteiro, sem terminal e sem habilitar Edital. *Humano.*
