# Feature Specification: O prazo à vista, e a volta à própria inscrição

**Feature Branch**: `claude/279-prazo-e-volta`

**Created**: 2027-01-01

**Status**: correção de defeitos reproduzidos na auditoria da jornada de inscrição de 01/01/2027, dentro da autorização do usuário para PRs pequenos.

> **Faixa de identificadores.** Abre em **FR-18400**, **SC-11400** e **UX-6900**.

## Por que esta feature existe

Percorrendo a inscrição num navegador, quatro coisas deixavam a pessoa sem saber onde estava:

1. **O prazo não aparecia para quem preenche.** "Sua inscrição" dizia que os dados ficam guardados "enquanto as inscrições estiverem abertas", sem a data. A revisão não dizia nada.
2. **Quem recarregava a inscrição depois de a sessão acabar lia "Recurso não encontrado".** Parecia que a inscrição tinha sumido. O mesmo no acompanhamento e na revisão.
3. **O link do e-mail de confirmação não chegava ao comprovante.** A `181` promete essa volta (FR-8357, SC-2924). Depois do código, a pessoa caía em "Minhas inscrições".
4. **O toque em "Enviar inscrição" parecia não funcionar.** Numa conexão lenta, a tela passou cinco segundos igual, e o segundo toque mandou outro pedido.

## User Scenarios

### US1 — Sei até quando posso enviar (P1)

1. **Given** um rascunho com as inscrições abertas, **When** a pessoa abre "Sua inscrição" ou a revisão, **Then** lê a data e a hora em que as inscrições terminam, e que a dela ainda não foi enviada.

### US2 — Volto para onde estava (P1)

1. **Given** quem não tem sessão, **When** abre ou recarrega uma página da própria inscrição, **Then** vai ao acesso e, depois do código, volta à mesma página.
2. **Given** a mensagem de confirmação, **When** segue o link e informa o código, **Then** chega ao comprovante.

### US3 — Sei que o envio está em curso (P1)

1. **When** a pessoa toca em "Enviar inscrição", **Then** a tela diz que está enviando, e outro toque não manda outro pedido.

### Edge Cases

- **A sessão acaba com a revisão aberta, e a pessoa toca em "Enviar inscrição"**: nada é enviado. Ela entra e volta à revisão, que diz que a inscrição ainda não foi enviada.
- **Inscrição de outra pessoa, ou que não existe**: sem sessão, o mesmo redirecionamento; com sessão, a mesma recusa, que agora lembra de conferir o e-mail usado.
- **Inscrições encerradas ou suspensas, ou Edital cancelado**: vale o aviso de sempre, e nenhuma data convida a enviar.
- **Limite de inscrições atingido**: "Sua inscrição" diz quando as inscrições terminam, e a revisão não convida a enviar.
- **Destino deixado por outra aba**: não desvia quem corrige "Seus dados".
- **Prorrogação por Retificação**: a data é a da versão em vigor.
- **Endereço de outro site, ou de rota que pratica ato**: continua a levar a "Minhas inscrições".

## Requirements

- **FR-18400**: "Sua inscrição", a revisão e o acompanhamento, abertos sem sessão, MUST levar ao acesso com a volta para a mesma página, como já fazem o comprovante e a convocação.
- **FR-18401**: A resposta sem sessão MUST NOT depender de a inscrição existir nem de quem é o titular.
- **FR-18402**: Depois do código, a pessoa MUST voltar à página da inscrição que pediu: inscrição, revisão, comprovante, acompanhamento ou convocação. Nenhuma outra rota entra na lista.
- **FR-18403**: O envio feito sem sessão MUST NOT enviar nada, nem antes nem depois do acesso.
- **FR-18404**: Com as inscrições abertas, "Sua inscrição" e a revisão MUST dizer a data e a hora do término em vigor.
- **FR-18405**: A revisão MUST dizer que a inscrição ainda não foi enviada, enquanto puder ser.
- **FR-18406**: Depois do toque em "Enviar inscrição", a tela MUST dizer que está enviando até a resposta chegar, e um segundo toque MUST NOT mandar outro pedido. Com o formulário incompleto, MUST NOT dizê-lo.
- **UX-6900**: A recusa de uma página da inscrição MUST lembrar a pessoa de conferir o e-mail com que entrou, com a mesma frase para a alheia e para a inexistente, e levar a "Minhas inscrições". Nas outras rotas MUST NOT aparecer.

## Success Criteria

- **SC-11400**: Sem sessão, a inscrição, a revisão, o comprovante, o acompanhamento e a convocação nunca terminam em "Recurso não encontrado" para a titular.
- **SC-11401**: O link da confirmação chega ao comprovante só com o e-mail e o código.

## Fora do escopo

A duração da sessão, que é revisão com a TI (`121`). As rotas de recurso, de identificação e de arquivo, que continuam como estavam. O Requerimento de Matrícula, que já leva ao acesso e volta a "Minhas inscrições".
