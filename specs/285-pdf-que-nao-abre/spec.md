# Feature Specification: O PDF que não abre é recusado na hora

**Feature Branch**: `claude/285-pdf-que-nao-abre`

**Created**: 2027-01-01

**Status**: decidida pelo usuário em 01/01/2027: recusar o PDF que não abre ou que pede senha. O aviso na dúvida é a recomendação do estudo (`doc/estudo-integridade-dos-pdfs-2027-01-01.md`, no PR #877). **Conferir de novo o que já está nos rascunhos (FR-19103) ele não decidiu em separado**: entrou por ser a mesma regra, e está à vista para ele poder discordar.

> **Faixa de identificadores.** Abre em **FR-19100**, **SC-12100** e **UX-7500**.

## Por que esta feature existe

O GPS olhava só o começo do arquivo. Aceitava um PDF cortado ao meio, um com senha e um de 17 bytes, e a pessoa enviava a inscrição achando que estava tudo certo. A comissão descobria depois do prazo, quando já não havia o que fazer.

## User Scenarios

### US1 — Sei na hora que o arquivo não serve (P1)

1. **When** a pessoa anexa um PDF incompleto, **Then** ele é recusado ao lado do campo, com o que fazer.
2. **When** o PDF pede senha para abrir, **Then** ele é recusado, com dois caminhos para obter um sem senha.
3. **Given** já havia um arquivo ali, **Then** o anterior continua valendo.

### US2 — Na dúvida, sou chamada a olhar (P1)

1. **When** o arquivo tem defeito e algum leitor talvez o abra, **Then** ele é guardado, e a tela pede que a pessoa o abra e confira.
2. **Then** o aviso continua na inscrição e na revisão até o arquivo ser trocado.

### Edge Cases

- **PDF que só proíbe imprimir ou copiar**: abre, e passa sem aviso.
- **PDF assinado, do celular, do gov.br, sem a última linha**: passa. Nenhum dos 198 bons da amostra é recusado.
- **Proteção que o GPS não sabe conferir**, ou não soube ler inteira: avisa, e não recusa.
- **PDF comum com um protegido anexado dentro**: passa.
- **PDF escrito de um jeito incomum**, que o GPS não reconhece e o leitor talvez: avisa, e não recusa.
- **Página em branco, foto ilegível, documento trocado, estrago no miolo**: o GPS não percebe. Só a pessoa vê, abrindo.
- **Rascunho com arquivo recebido antes da regra**: a tela diz que ele não abre, e o envio é recusado com o nome do arquivo.
- **Inscrição já enviada**: nada muda, e nenhum aviso aparece.
- **Arquivo feito para travar**: nada é descomprimido, e a conferência termina em menos de um segundo.
- **Requerimento assinado da recuperação de acesso**: a recusa manda pedir o original, e nunca imprimir, que apagaria a assinatura.

## Requirements

- **FR-19100**: Toda entrada de PDF MUST recusar o arquivo sem página, sem o que é preciso para abri-lo ou com senha de abertura: inscrição, convocação, identificação, consulta cadastral, recuperação de acesso e anexo do Edital.
- **FR-19107**: O que o GPS não soube ler MUST ser dúvida, e MUST NOT ser recusa nem erro de página.
- **FR-19108**: A equipe MUST poder contar, só lendo e sem dado pessoal, quantos arquivos de rascunho não abrem.
- **FR-19101**: A recusa MUST dizer o que houve e o que fazer, e MUST NOT apagar o arquivo anterior.
- **FR-19102**: O arquivo duvidoso MUST ser aceito. Na inscrição e na convocação, a tela MUST pedir que a pessoa o abra, com o link, enquanto ele puder ser trocado.
- **FR-19103**: O envio da inscrição MUST recusar o que não abre, ainda que tenha sido recebido antes da regra. Inscrição enviada MUST NOT mudar.
- **FR-19104**: O arquivo aceito MUST ser guardado byte a byte como veio.
- **FR-19105**: A conferência MUST NOT descomprimir nada nem seguir referência, e MUST NOT usar biblioteca nova.
- **FR-19106**: O Apoio ao atendimento MUST dizer em palavras por que o arquivo foi recusado.
- **UX-7500**: Nenhuma tela MUST dizer que o documento é válido, legível ou autêntico.

## Success Criteria

- **SC-12100**: Dos 198 PDFs legítimos da amostra do estudo, nenhum é recusado nem recebe aviso. Dos 137 que nenhum leitor mostra, 132 são recusados ou recebem aviso. O PDF que a foto do celular produz (`284`) passa sem aviso.

## Fora do escopo

Aceitar o PDF com poucos bytes de lixo antes do começo, que o GPS recusa hoje e os leitores abrem. O aviso de dúvida nas entradas da gestão e na identificação. Os anexos que vêm dentro de um Edital exportado, já publicados em outra instalação. Conferir o que já foi enviado.
