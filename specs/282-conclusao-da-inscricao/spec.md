# Feature Specification: A conclusão da inscrição

**Feature Branch**: `claude/282-conclusao-da-inscricao`, sobre a da `281`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, sobre o protótipo da auditoria (`doc/auditoria-excelencia-da-inscricao-2027-01-01.md`).

> **Faixa de identificadores.** Abre em **FR-18700**, **SC-11700** e **UX-7200**.

## Por que esta feature existe

Depois de enviar, a pessoa caía num documento: cinco telas de celular no Edital com dez arquivos, um código de 64 letras por arquivo, o sucesso numa linha pequena e o botão do PDF no fim. A informação certa estava lá, e não era a primeira coisa que se via.

## User Scenarios

### US1 — Sei que enviei, e o que fazer (P1)

1. **When** a inscrição é enviada, **Then** a primeira coisa que se lê é "Sua inscrição foi enviada", com a vaga, o local, o processo, o Edital, o protocolo, a hora e a modalidade.
2. **Then** há duas ações: "Baixar comprovante em PDF", a principal, e "Acompanhar minha inscrição".
3. **Then** lê o que vem depois naquele Edital: a convocação aberta, o passo que falta ou a próxima data.

### US2 — A prova continua inteira (P1)

1. **When** abre "Ver dados, documentos e códigos de conferência", **Then** vê o comprovante completo de sempre.
2. **When** imprime pelo navegador, **Then** sai o comprovante completo, e só ele.

### Edge Cases

- **Voltar meses depois**: a próxima data é a do Edital em vigor naquele dia. Sem data adiante, a tela só diz onde acompanhar.
- **Voltar depois de a seleção andar** (renúncia, eliminação, resultado, vaga confirmada): a tela diz que a seleção andou e leva à situação. Não diz que enviar não garante a vaga, nem oferece convocação já respondida.
- **Passo que ainda não começou** (a verificação de uma reserva, por exemplo): a tela diz que não há nada a fazer por enquanto, e qual é o passo. "Falta um passo seu" só quando ele já pode ser cumprido.
- **Edital terminado**: a tela diz se ele foi cancelado ou encerrado, e leva à situação.
- **Inscrição que perdeu o efeito** por decisão sobre o CPF: o destaque é "Inscrição sem efeito", com o caminho para a decisão.
- **Inscrição cancelada**: o destaque é "Inscrição cancelada", com os dois comprovantes. Nada diz que ela foi enviada.
- **Inscrição refeita depois de cancelar**: tem a própria conclusão e o próprio protocolo.
- **Mensagem que não saiu**: o aviso e o botão de tentar de novo continuam, logo abaixo.
- **CPF que coincide com o de outra inscrição**: o aviso de identificação continua.
- **Sem JavaScript**: o comprovante vem aberto.
- **Enviada antes desta entrega**: o PDF e o código dela continuam os mesmos.

## Requirements

- **FR-18700**: A página MUST abrir dizendo que a inscrição foi enviada, com vaga, local quando houver, processo, Edital, protocolo, data e hora e modalidade quando houver escolha.
- **FR-18701**: MUST oferecer baixar o PDF, como ação principal, e acompanhar, como secundária.
- **FR-18702**: O comprovante completo MUST continuar na página, recolhido, e MUST sair inteiro na impressão. Sem JavaScript, MUST estar aberto.
- **FR-18703**: O que vem depois MUST sair do que aquele Edital configurou, na versão em vigor. Sem nada adiante, MUST NOT inventar.
- **FR-18704**: A cancelada e a que perdeu o efeito MUST NOT dizer que foram enviadas em destaque.
- **FR-18705**: Os avisos de mensagem não enviada e de identificação MUST continuar à vista.
- **FR-18706**: O comprovante MUST trazer os dados que o Edital exigiu, e o código de verificação MUST protegê-los. O de quem enviou antes MUST NOT mudar. A mensagem de confirmação MUST NOT levá-los.
- **FR-18707**: O que a tela diz sobre a situação da pessoa MUST sair da mesma leitura do acompanhamento.
- **FR-18708**: O comprovante MUST NOT mostrar a data de nascimento que vem do cadastro, como a `180` decidiu. O código de verificação MUST protegê-la, e a conferência da inscrição MUST dizê-la à titular.
- **UX-7200**: No celular de 375 por 812, o sucesso, o protocolo e as duas ações MUST caber na primeira tela.
- **UX-7201**: Nenhuma frase MUST sugerir aprovação, classificação, convocação ou matrícula.

## Success Criteria

- **SC-11700**: A página cai de mais de cinco para menos de duas telas de celular no Edital com mais documentos.

## Fora do escopo

Mudar o PDF além dos dados exigidos. O aspecto do acompanhamento.
