# Feature Specification: Os dados do Edital no rascunho, e a revisão só para conferir

**Feature Branch**: `claude/280-dados-do-edital-no-rascunho`, sobre as da `276`, `278` e `279`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, depois da auditoria da inscrição (`doc/auditoria-excelencia-da-inscricao-2027-01-01.md`): guardar esses dados no rascunho, com a mudança no banco, e tirá-los da revisão.

> **Faixa de identificadores.** Abre em **FR-18500**, **SC-11500** e **UX-7000**.

## Por que esta feature existe

Alguns Editais pedem dados que entram na classificação, como meses de experiência. A revisão os pedia no fim de uma lista longa, e só os guardava no envio. Quem recarregava a página, tocava em "Editar" ou ia a outro aplicativo os perdia.

Agora eles ficam com os outros dados, em "Sua inscrição", e se guardam ao sair do campo. A revisão serve para conferir, declarar e enviar.

## User Scenarios

### US1 — O que respondo fica guardado (P1)

1. **When** a pessoa preenche um dado e sai do campo, ou vai a outro aplicativo, **Then** ele fica guardado, e a tela o diz.
2. **Given** um dado guardado, **When** recarrega, sai e volta noutro dia, ou edita outra coisa, **Then** ele continua lá.
3. **Given** a conexão caiu, **Then** a tela diz que ainda não guardou, e guarda quando ela volta.

### US2 — A revisão é para conferir (P1)

1. **When** a pessoa chega à revisão, **Then** lê cada dado com o valor, e um caminho para corrigir.
2. **Given** um dado que falta, **Then** a revisão diz qual, leva até ele e não oferece o envio.

### Edge Cases

- **Valor que não serve** (negativo, pela metade, antes de 1900): não se guarda, não apaga o anterior, e a tela diz o que conferir.
- **Campo limpo**: ao avançar, apaga o que havia, e a falta é dita. Sair do campo vazio não apaga.
- **Duas abas**: cada uma guarda só o que mudou nela, também ao avançar e ao trocar de modalidade, e um pedido atrasado não vence o mais novo.
- **Dado corrigido noutra aba com a revisão aberta**: o envio é recusado, e a revisão mostra o valor novo para conferir.
- **Trocar a modalidade**: os dados ficam, inclusive quando a troca descarta documentos e pede confirmação.
- **Retificação que corrige o nome do dado**: a resposta fica. **Que o retira ou troca por outro**: a resposta sai, e o novo aparece em branco, ainda que tenha o mesmo nome.
- **Página aberta antes de uma Retificação**: o dado que ela não mostrava não é apagado por ela. O que ela mostra e o Edital já trocou não se guarda, e a tela manda recarregar.
- **Sem JavaScript**: os dados se gravam em "Revisar inscrição".
- **Formulário de revisão aberto antes desta entrega**: o que ele trouxer não conta, e a revisão diz o que falta.
- **Inscrição cancelada e refeita**: começa em branco.

## Requirements

- **FR-18500**: Os dados exigidos pelo Edital MUST ser pedidos em "Sua inscrição" e guardados no rascunho, ao sair do campo e ao avançar.
- **FR-18501**: O que está pela metade ou não passa na conferência MUST NOT ser guardado, e MUST NOT apagar o que havia.
- **FR-18502**: Guardar um dado MUST NOT tocar nos outros campos. Um pedido atrasado MUST NOT substituir um mais novo.
- **FR-18503**: A revisão MUST mostrar cada dado com o valor e o caminho para corrigir, e MUST NOT pedir nenhum. Faltando um, MUST dizer qual e não oferecer o envio.
- **FR-18504**: Mudada a norma, só MUST permanecer a resposta ao mesmo dado, do mesmo tipo. O nome MUST NOT decidir.
- **FR-18505**: O envio MUST conferir de novo e congelar o que está no rascunho, na mesma transação, e esvaziá-lo. O pedido de envio MUST NOT trazer valores. A inscrição enviada MUST NOT mudar.
- **FR-18506**: A revisão, o envio e o Apoio ao atendimento MUST usar a mesma leitura do que falta.
- **FR-18507**: A trilha MUST registrar a gravação sem o valor. Nada MUST ser guardado no navegador.
- **FR-18508**: O envio MUST congelar o que a revisão mostrou. Mudado um dado depois dela, MUST recusar, mostrar o valor novo e pedir de novo a declaração de veracidade.
- **UX-7000**: A recusa MUST aparecer junto do campo, e o foco MUST ir ao primeiro recusado.
- **UX-7001**: No dado em meses, a tela MUST ajudar a converter de anos e dizer o que escrever quando não há nenhum.

## Success Criteria

- **SC-11500**: Recarregar, sair, editar, trocar de modalidade ou de aplicativo não perde nenhum dado já dito como guardado.
- **SC-11501**: A revisão não tem campo para preencher, além das duas declarações.

## Dados pessoais

- **O que se guarda**: as respostas aos dados que o Edital publicou, e nada além.
- **Para quê**: a classificação, como antes. Nenhuma finalidade nova.
- **Quem lê**: a titular. A comissão continua a ler só o valor congelado. O Apoio vê que falta, e não o valor.
- **Por quanto tempo**: no envio, o rascunho se esvazia. No rascunho nunca enviado, o dado fica com o telefone e os documentos, que já ficavam. **O GPS ainda não apaga rascunho nenhum**: o prazo espera a política da instituição (pendência B-2 do manual de implantação). Esta entrega não cria prazo nem rotina, e a registra no manual.

## Fora do escopo

A data de nascimento vinda do cadastro (`281`). Mostrar esses dados no comprovante (`282`). O prazo de descarte dos rascunhos, que é da instituição.

## O que muda na 278

A UX-6800, que mandava avisar da perda, deixa de valer: não há mais perda. O resto da `278` continua.
