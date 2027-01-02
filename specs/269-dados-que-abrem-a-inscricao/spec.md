# Feature Specification: "Seus dados" abre a inscrição da vaga escolhida

**Feature Branch**: `claude/269-dados-que-abrem-a-inscricao`, empilhada sobre a da `266`

**Created**: 2026-12-31

**Status**: alternativa B do [estudo](../../doc/estudo-segundo-clique-2026-12-31.md), aprovada pelo usuário em 31/12/2026 para antes da produção, com o texto do botão dele.

> **Faixa de identificadores.** Abre em **FR-17300**, **SC-10300** e **UX-5800**. Os tetos medidos em 31/12/2026, em todas as worktrees, eram dezessete mil duzentos e onze, dez mil duzentos e três e cinco mil setecentos e um.

## Por que esta feature existe

Quem se inscreve pela primeira vez clicava em "Inscrever-se nesta vaga", confirmava o e-mail, completava "Seus dados" e voltava à página da vaga, onde precisava clicar em "Inscrever-se nesta vaga" outra vez. O pedido era o mesmo, com as mesmas palavras.

O segundo clique existia por uma boa razão: abrir inscrição é ato registrado, e um endereço compartilhado não pode praticá-lo em nome de quem só se identificou. O que protege é o gesto explícito, e não o lugar dele. O gesto passa para o botão que a pessoa já ia tocar.

## User Scenarios

### US1 — Um toque em vez de dois (P1)

1. **Given** quem confirmou o código a caminho de uma vaga e não tem o cadastro completo, **When** abre "Seus dados", **Then** lê para qual vaga está se inscrevendo, que o botão abre a inscrição e que ela ainda não será enviada.
2. **When** toca em "Salvar dados e continuar a inscrição", **Then** os dados ficam guardados e a inscrição daquela vaga aparece aberta.

### Edge Cases

- **Duas abas, duas vagas**: cada botão abre a vaga que a tela dele nomeia.
- **Toque repetido ou reenvio**: leva à mesma inscrição.
- **O prazo acaba, as inscrições são suspensas, a vaga sai ou o limite é atingido com a tela aberta**: os dados ficam guardados, nada se abre, e a página da vaga explica.
- **Isso já aconteceu quando a tela abre**: o botão é o de antes, "Continuar", e não promete.
- **Computador compartilhado**: a aba de quem saiu da conta não grava nada na conta de quem entrou depois. A tela recarrega e diz por quê.
- **Quem encontra na tela uma vaga que não escolheu**: há um link para as vagas do Edital, e nada se salva por ele.
- **Inscrição já enviada na mesma vaga** (conta antiga, sem data de nascimento): o botão não promete abrir.
- **Dado recusado**: nada se guarda nem se abre, e a tela volta com o que foi digitado e o mesmo botão.
- **Quem veio corrigir um dado**, com o cadastro completo: o botão só guarda, ainda que a sessão lembre de uma vaga.
- **Volta dias depois**: a tela e o botão são os mesmos, enquanto a sessão durar.
- **Endereço forjado no formulário**: os dados são guardados, e nada se abre.
- **Formulário aberto antes da mudança**: funciona como antes.
- **Quem já tem o cadastro completo** não passa por esta tela: para essas, é o botão do código que continua a inscrição (`274`).

## Requirements

- **FR-17300**: O botão de "Seus dados" MUST guardar o cadastro e abrir a inscrição, quando a pessoa está a caminho de uma vaga que a recebe e ainda não tinha o cadastro completo.
- **FR-17301**: A tela MUST dizer, junto do botão, a vaga, que a inscrição será aberta e que ela não será enviada. O botão MUST dizer que salva e que continua a inscrição.
  *(Emendada pela `288` em 01/01/2027, por decisão do usuário: a tela nomeia a vaga no alto, e o botão diz “Salvar e continuar”. Que nada foi enviado, quem diz é a tela seguinte.)*
- **FR-17302**: A vaga aberta MUST ser a que a tela nomeou, levada pelo formulário, e MUST NOT ser a que outra aba deixou na sessão.
- **FR-17303**: Abrir a tela MUST NOT abrir a inscrição. Só o envio do formulário, na sessão da pessoa, o faz.
- **FR-17304**: O envio repetido MUST levar à mesma inscrição.
- **FR-17305**: Quando a vaga deixa de receber, os dados MUST ser guardados mesmo assim, e a pessoa MUST ir à página da vaga com a explicação: prazo, suspensão ou limite, cada um com a sua. Se a vaga saiu do Edital, MUST ir à lista das inscrições dela, com essa frase.
- **FR-17306**: O botão MUST NOT prometer o que o toque não cumpriria: vaga que não recebe, limite atingido, inscrição já enviada ou cadastro já completo ficam com "Continuar".
- **FR-17307**: A vaga que o formulário traz MUST ser conferida como endereço deste site e como vaga do Edital vigente. A que não é MUST NOT abrir nada nem levar para fora.
- **FR-17309**: O formulário MUST valer só para a conta que o abriu. Enviado noutra conta, nada MUST ser gravado nem aberto, e a tela MUST dizer isso.
- **FR-17310**: "Seus dados" MUST mostrar as mensagens que a esperavam, antes de o toque poder tirá-las de validade.
- **FR-17308**: A recusa MUST ser registrada como a de quem clica na página da vaga (`235`), e a medição da jornada (`266`) MUST continuar certa, inclusive para quem chega sem clique gravado.

- **UX-5800**: No celular, a vaga e a consequência MUST caber na mesma tela que o botão.
  *(Emendada pela `288` em 01/01/2027, por decisão do usuário: a vaga, os campos e o botão cabem na mesma tela.)*
- **UX-5801**: O leitor de tela MUST ouvir a consequência como descrição do botão.
  *(Emendada pela `288` em 01/01/2027, por decisão do usuário: não há mais frase a ouvir: o botão diz tudo.)*
- **UX-5802**: A página da inscrição MUST dizer que os dados foram salvos e que a inscrição está aberta, e MUST continuar dizendo que não foi enviada.
  *(Emendada pela `288` em 01/01/2027, por decisão do usuário: os dados na própria página mostram que foram salvos. Continua dizendo que não foi enviada.)*

## Success Criteria

- **SC-10300**: De "Seus dados" à inscrição aberta há um toque, e não dois.
- **SC-10301**: Nenhum endereço compartilhado abre inscrição sem que a pessoa toque no botão que o diz.

## Fora do escopo

Quem já tem o cadastro completo, que continuava a clicar na página da vaga. Resolvido na [274](../274-codigo-que-continua-a-inscricao/spec.md).
