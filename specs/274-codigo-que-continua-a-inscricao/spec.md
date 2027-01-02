# Feature Specification: O código que continua a inscrição

**Feature Branch**: `claude/274-codigo-que-continua`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, sobre a auditoria de simplificação da inscrição (`doc/auditoria-simplificacao-da-inscricao-2027-01-01.md`).

> **Faixa de identificadores.** Abre em **FR-17900**, **SC-10900** e **UX-6400**. A spec 273, de outra sessão, usa o bloco de dezessete mil e setecentos.

## Por que esta feature existe

Quem já tinha cadastro completo e estava desconectado clicava em "Inscrever-se nesta vaga", informava o e-mail, confirmava o código, **voltava à página da vaga e precisava clicar em "Inscrever-se nesta vaga" outra vez**. A `269` resolveu isso para quem ainda preenche "Seus dados", e deixou este caso à espera da medição. O usuário decidiu não esperar.

A proteção não muda: abrir inscrição continua a exigir um gesto que diga o que vai acontecer. O gesto passa a ser o botão do código.

## User Scenarios

### US1 — Confirmar o código já leva à inscrição (P1)

1. **Given** quem tem cadastro completo, sem sessão, a caminho de uma vaga que recebe inscrição, **When** chega à tela do código, **Then** lê em que vaga vai continuar, e que nada será enviado ainda.
2. **When** digita o código e toca em "Confirmar código e continuar a inscrição", **Then** a inscrição daquela vaga aparece aberta.
3. **Given** quem ainda não tem cadastro, **Then** o mesmo botão leva a "Seus dados", e a tela do código é a mesma.

### Edge Cases

- **Endereço compartilhado**: leva até a tela do código, com a vaga nomeada, e não passa dali.
- **Código errado, vencido ou esgotado**: nada se abre, e a tela continua na mesma vaga.
- **Duas abas, duas vagas**: cada tela abre a vaga que ela nomeia, inclusive a do e-mail.
- **Já entrou por outra aba**: o código daquela não se confere mais. Nada se abre, e a página da vaga diz com qual conta se entrou.
- **Toque duplo, inclusive na conexão lenta**: um pedido só, uma inscrição só, e a pessoa chega a ela. Sem JavaScript, o segundo pedido ainda pode derrubar a sessão, como antes.
- **Recarregar a página ao voltar do aplicativo de e-mail**: a tela é a mesma.
- **Já havia rascunho**: continua o mesmo; com o prazo encerrado, a página não diz que ele está aberto. **Já foi enviada**: a página diz que já foi.
- **Limite atingido, prazo encerrado ou suspenso com a tela aberta**: nada se abre, e a página da vaga explica.
- **Vaga que não recebe quando a tela abre**: o botão continua "Entrar".
- **Participação anterior a confirmar pelo CPF** (`010`): a pessoa ainda vai dizer qual conta é a dela. Depois disso, volta à página da vaga, como antes.
- **Acrescentar e-mail à conta, e ir à convocação**: o botão continua "Entrar".

## Requirements

- **FR-17900**: A caminho de uma vaga que recebe inscrição, o botão do código MUST confirmar o acesso e continuar a inscrição: abri-la, para quem tem o cadastro completo, ou levar a "Seus dados".
- **FR-17901**: A tela MUST nomear a vaga, e MUST dizer junto do botão que ela segue para a inscrição e que nada será enviado ainda.
  *(Emendada pela `288` em 01/01/2027, por decisão do usuário: a tela nomeia a vaga no alto, e o botão diz “Continuar a inscrição”. Que nada foi enviado, quem diz é a tela seguinte.)*
- **FR-17902**: A vaga MUST ser a que a tela nomeou, levada pelo formulário, e MUST NOT ser a que outra aba deixou na sessão. Vale também para a tela do e-mail e para o reenvio do código.
- **FR-17903**: A tela MUST ser idêntica para quem tem e para quem não tem conta, e MUST NOT depender do e-mail informado.
- **FR-17904**: Nada MUST ser aberto sem o código certo, conferido nesta sessão, e o toque no botão que o diz.
- **FR-17905**: A vaga que o formulário traz MUST ser conferida como endereço deste site e como vaga do Edital vigente.
- **FR-17906**: Quando a vaga não abre, a pessoa MUST ir à página dela com a explicação, e a recusa MUST ser registrada como a do clique na vaga (`235`).
- **FR-17907**: A página da inscrição MUST dizer que ela está aberta, ou que já tinha sido enviada.
  *(Emendada pela `288` em 01/01/2027, por decisão do usuário: aberta, a página diz “Inscrição ainda não enviada”. A que já tinha sido enviada continua anunciada.)*
- **FR-17908**: A medição da jornada (`266`) MUST continuar certa, inclusive para quem chega sem clique gravado.
- **UX-6400**: No celular, o campo, a consequência e o botão MUST caber na mesma tela.
  *(Emendada pela `288` em 01/01/2027, por decisão do usuário: a vaga, o campo e o botão cabem na mesma tela.)*
- **UX-6401**: O leitor de tela MUST ouvir a consequência como descrição do botão.
  *(Emendada pela `288` em 01/01/2027, por decisão do usuário: não há mais frase a ouvir: o botão diz tudo.)*

## Success Criteria

- **SC-10900**: Do clique em "Inscrever-se" à inscrição aberta, quem tem cadastro e está desconectado faz um toque e uma tela a menos.

## Fora do escopo

Entrar sozinho ao digitar o sexto dígito: economizaria um toque, e tiraria o gesto que autoriza abrir a inscrição.
