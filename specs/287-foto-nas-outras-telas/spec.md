# Feature Specification: A foto vira PDF também na convocação e na identificação

**Feature Branch**: `claude/287-foto-nas-outras-telas`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, como continuação da `284`.

> **Faixa de identificadores.** Abre em **FR-19300**, **SC-12300** e **UX-7700**.

## Por que esta feature existe

Na inscrição, a pessoa já fotografa o documento, confere e anexa (`284`). Convocada, ela encontra outra tela, que volta a pedir só PDF, e é ali que o prazo é mais curto e a vaga está em jogo. O pedido de identificação, de quem tem o CPF em mais de uma inscrição, também só aceita PDF.

## Quais telas

Três telas do portal recebem arquivo. A inscrição é a da `284`. Faltam duas:

- **os documentos da convocação**, e entre eles o **Requerimento de Matrícula assinado**, que é um dos cartões da lista, sem tela própria;
- **a identificação da inscrição**.

## User Scenarios

### US1 — Fotografar os documentos da convocação (P1)

1. **Given** um celular, **When** a pessoa toca em "Tirar foto" num documento, fotografa e confirma, **Then** o cartão mostra o PDF escolhido e diz que ele ainda não foi enviado.
2. **When** ela envia pelo botão do fim da lista, **Then** as fotos e os PDFs seguem juntos, e a confirmação é a de sempre.

### US2 — O Requerimento assinado (P1)

1. **Given** um Requerimento assinado à mão, **When** a pessoa fotografa todas as páginas, **Then** elas vão num PDF só.
2. **Given** uma assinatura digital, **Then** o cartão diz, antes da escolha, que se envia o PDF original, porque a foto perde a assinatura.

### US3 — A identificação (P1)

1. **When** a pessoa fotografa o documento e confirma, **Then** a tela diz que falta tocar em "Enviar documento".

### Edge Cases

- **Confirmar a foto não é enviar.** Nas duas telas, o envio continua sendo outro toque, e a tela diz isso.
- **Cancelar a foto com um arquivo já escolhido**: o que estava escolhido continua.
- **A mesma foto para dois documentos**: o aviso de arquivo repetido vale para o PDF montado quando os bytes são os mesmos.
- **Envio em curso**: não se começa uma foto.
- **A internet caiu no meio do envio**: na convocação, o PDF da foto continua escolhido, para tentar de novo. Na identificação, que envia como qualquer formulário, o navegador mostra a página de erro dele, e a foto se tira de novo.
- **Baixar um arquivo da própria página, ou tocar no e-mail de atendimento, com foto escolhida**: abre, sem perguntar.
- **Envio da identificação interrompido pela pessoa**: depois de um minuto, a tela volta a aceitar foto e a perguntar antes de sair.
- **Sair com uma foto escolhida e não enviada**: o navegador pergunta. Depois de enviar, não pergunta.
- **Recusa do servidor**: a página recarrega, e a foto precisa ser tirada de novo, como o arquivo precisa ser escolhido de novo.
- **Substituir um documento já enviado**: também aceita foto.
- **Sem JavaScript, ou navegador sem os recursos**: as duas telas ficam como eram.
- **Documento entregue no local ou por outro canal**: nada muda, porque a tela não recebe arquivo.

## Requirements

- **FR-19300**: Em tela de toque, cada documento da convocação que se pode enviar, e a identificação, MUST oferecer "Tirar foto".
- **FR-19301**: A conferência MUST ser a da `284`, com as mesmas ações e o mesmo PDF. O servidor MUST continuar a receber só PDF.
- **FR-19302**: Confirmar a foto MUST NOT enviar nada. O PDF MUST ficar escolhido no documento, e MUST seguir pelo envio que a tela já tem.
- **FR-19303**: A foto escolhida no campo de arquivo MUST passar pela mesma conferência. Cancelar MUST devolver o arquivo que estava escolhido.
- **FR-19304**: O PDF que a pessoa escolhe MUST seguir sem nenhuma alteração.
- **FR-19305**: Sair da página com foto escolhida e não enviada MUST perguntar antes. Enviar MUST NOT perguntar.
- **FR-19306**: Durante o envio, "Tirar foto" MUST ficar indisponível.
- **FR-19307**: Sem JavaScript, ou sem os recursos no navegador, as duas telas MUST ficar como eram.
- **UX-7700**: O botão da conferência MUST NOT dizer "anexar" onde ainda falta enviar.
- **UX-7701**: O cartão do Requerimento assinado MUST dizer que a assinatura digital vai no PDF original.

## Success Criteria

- **SC-12300**: Quem só tem o papel envia os documentos da convocação pelo celular, sem sair do GPS e sem outro aplicativo.
- **SC-12301**: A política de segurança de conteúdo do portal não muda, e nenhuma biblioteca entra.

## Fora do escopo

O recorte automático. O que a gestão recebe no lugar da pessoa. Conferir se o documento assinado tem assinatura digital.
