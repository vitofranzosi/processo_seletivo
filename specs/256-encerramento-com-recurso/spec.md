# Feature Specification: O encerramento espera o que se deve a quem recorreu

**Feature Branch**: `claude/256-encerramento-com-recurso`

**Created**: 2026-12-30

**Status**: autorizada pelo usuário em 30/12/2026, com o escopo fechado: sem tabela, estado, tela, reabertura ou exceção de acesso.

> **Faixa de identificadores.** Abre em **FR-16000** e **SC-9000**. As da `254` e da `255` são as anteriores.

## Por que esta feature existe

O Edital encerra com o resultado por divulgar. Divulgado depois, ele abre prazo, e a pessoa recorre. O Processo encerra. A decisão favorável chega, e não há como cumpri-la: com o Processo em estado final, o GPS recusa redistribuir, consolidar, refazer a ordem e publicar.

Reproduzido em 30/12/2026, pelos comandos. Com o Processo ativo, mesmo com o Edital encerrado, toda decisão se cumpre. Quem trava é o fim do Processo.

A tela já listava as pendências de recurso, como advertência (D-003 da `130`). E não enxergava uma: o recurso julgado com a nota corrigida, cuja classificação ninguém refez nem publicou.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — A decisão favorável não fica sem cumprimento (Priority: P1)

Gabi tenta encerrar o Processo. Um recurso foi deferido com a nota corrigida, e a classificação publicada ainda é a antiga. A tela diz o que falta, leva a quem resolve e não oferece o Confirmar.

**Independent Test**: deferir com correção direta, com reavaliação e com providência; tentar encerrar em cada degrau até o prazo do resultado corrigido vencer.

1. **Given** um recurso sem decisão, **When** Gabi encerra o Processo, **Then** o ato é recusado, com o Edital e a pendência nomeados.
2. **Given** a nota corrigida em recurso, **When** a ordem não foi refeita ou não foi publicada, **Then** o ato é recusado.
3. **Given** a classificação corrigida publicada e o prazo dela vencido, **Then** o Processo encerra.

### Edge Cases

- **O Edital foi cancelado.** O Processo encerra, e o recurso continua como estava, dito como advertência.
- **O resultado próprio da Etapa.** Só se publica com o Edital em andamento. Por isso segura o Edital, e não o Processo: ali a recusa não teria como ser resolvida.
- **O marco não admite recurso.** O resultado por divulgar não impede, e pode ser divulgado depois, como hoje.
- **O recorte que saiu da operação.** Não se divulga mais, e não impede.

## Requirements *(mandatory)*

- **FR-16000**: Encerrar o Processo MUST ser recusado enquanto algum Edital **encerrado** dele tiver prazo de recurso em curso, recurso sem decisão, reavaliação ou providência pendente, correção por publicar ou resultado por divulgar que abra prazo. A recusa MUST nomear o Edital e a pendência, com as frases do encerramento do Edital. Revê a FR-4353 e a D-003 da `130`.
- **FR-16001**: O prazo de recurso e a reavaliação da análise das inscrições (`148`) e do resultado próprio da Etapa (`185`) MUST contar como os dos marcos, nos dois encerramentos.
- **FR-16002**: O Resultado corrigido em recurso, por correção direta ou por reavaliação, MUST impedir os dois encerramentos até o que foi publicado refleti-lo. Se a ordem precisa ser refeita, quem diz é a regra da classificação.
- **FR-16003**: O resultado pronto cuja divulgação abriria prazo MUST impedir o encerramento em que ainda se resolve: o do marco, o do Processo; o próprio da Etapa, o do Edital.
- **FR-16004**: O cancelamento MUST continuar aceito, com as advertências que tinha. O Edital cancelado MUST NOT impedir o encerramento do Processo, e nenhum recurso muda por isso.
- **FR-16005**: Com o Processo em estado final, a divulgação que abriria prazo de recurso MUST ser recusada. A que não abre continua aceita.
- **FR-16006**: A confirmação MUST mostrar os impedimentos antes das advertências, com o caminho ou a quem pedir, e MUST NOT oferecer o Confirmar.

## Success Criteria *(mandatory)*

- **SC-9000**: Nenhuma das três decisões que deferem um recurso deixa encerrar o Processo antes de cumprida e publicada.
- **SC-9001**: O Processo concluído, sem pendência de recurso, encerra como antes.

## Fora do escopo

- Reabrir Processo encerrado, ou dar acesso depois do fim.
- Convocação, apuração de vagas, definitiva por publicar e renúncia por registrar: continuam advertência.
