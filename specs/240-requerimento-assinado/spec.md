# Feature Specification: O requerimento assinado entra na recuperação de acesso

**Feature Branch**: `claude/240-requerimento-assinado`

**Created**: 2026-12-29

**Status**: pedida pelo usuário em 29/12/2026, especificada e implementada no mesmo dia

**Input**: "Vi que não tem como o operador anexar o requerimento no GPS. Talvez possa ser útil isso como comprovação."

**Depende de**: `237`, na `main` desde 29/12/2026. Revê a `FR-13922` dela.

> **Faixa de identificadores.** Abre em **FR-14200** e **SC-7600**. A `239` parou em FR-14131 e SC-7503.

## Por que esta feature existe

A `237` aceita duas provas: o documento mostrado pessoalmente e o requerimento com assinatura eletrônica. E proíbe receber arquivo, para o GPS não guardar documento pessoal. Na prova por requerimento, isso deixa dois buracos:

- **Quem aprova não vê a prova.** Lê o que o colega escreveu no motivo. A segunda pessoa existe para conferir, e não tem o que conferir.
- **A comprovação fica fora do GPS**, na caixa de e-mail de quem atendeu. Se alguém contestar, é preciso achá-la.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Quem aprova vê a prova (Priority: P1)

Lúcia, do Apoio, confere a assinatura de Ana no validador, anexa o PDF e registra o pedido. Paulo, Gestor, abre o requerimento na mesma página, compara o e-mail novo e aprova.

**Independent Test**: pedir com o arquivo por uma pessoa, abri-lo e aprovar por outra, e comparar os bytes com os do original.

1. **Given** a prova por requerimento, **When** se registra sem arquivo, **Then** é recusado, e o que foi digitado fica na página.
2. **Given** o pedido registrado, **When** Paulo abre a página, **Then** o requerimento está antes do botão de aprovar, para abrir e para baixar.
3. **Given** o arquivo baixado, **When** se leva ao validador do ITI, **Then** é o original, byte a byte.
4. **Given** a prova presencial, **When** se tenta anexar algo, **Then** é recusado: cópia de documento não entra no GPS.

### User Story 2 — A comprovação fica (Priority: P2)

Meses depois, alguém contesta. O Gestor abre a página da pessoa e encontra o requerimento no pedido concluído.

**Independent Test**: concluir e encerrar pedidos e abrir o requerimento de cada um; conferir na trilha quem abriu.

### Edge Cases

- **EC-1 O arquivo errado foi anexado.** Não se troca: encerra-se o pedido, com motivo, e registra-se outro. O arquivo do encerrado continua lá, e só quem pede ou aprova o lê.
- **EC-2 Outro campo é recusado.** O navegador não devolve o arquivo escolhido. A página diz para escolhê-lo de novo.
- **EC-3 O pedido é de antes desta entrega.** Diz que não há arquivo. Se ainda espera aprovação, encerra-se e registra-se outro.
- **EC-4 O arquivo sumiu do disco ou mudou.** Não é entregue, a página diz que a falha foi registrada, e ela vai à trilha.
- **EC-5 Alguém pede por outra pessoa.** O requerimento é o assinado por quem pede. Procuração e documentos do representante continuam fora: o nome e o fundamento vão no motivo.
- **EC-6 A assinatura vem num arquivo à parte (`.p7s`).** Não serve: pede-se o PDF com a assinatura dentro, que é o que o gov.br entrega.

## Requirements *(mandatory)*

- **FR-14200**: O pedido cuja prova é o requerimento MUST trazer o arquivo dele, em PDF, no limite dos documentos do candidato. O que não é PDF, está vazio ou passa do limite MUST ser recusado com o que fazer, e o conselho MUST NOT ser converter nem reduzir o arquivo: a assinatura se perderia.
- **FR-14201**: O pedido cuja prova é presencial MUST NOT receber arquivo. A página MUST dizer que cópia de documento nunca se anexa.
- **FR-14202**: O arquivo MUST ser guardado como chegou, sem alteração, com tamanho e resumo criptográfico, na área privada dos documentos. O nome original MUST NOT ser guardado.
- **FR-14203**: O arquivo MUST NOT ser trocado nem apagado pela página.
- **FR-14204**: Só quem pode pedir ou aprovar, na unidade do pedido e com a conta ao alcance, MUST poder abrir o arquivo. Fora disso, a resposta MUST ser a de inexistente, ou a de falta de permissão, como na página.
- **FR-14205**: Cada abertura e cada falha ao abrir MUST ir à trilha, com quem e quando, sem e-mail, CPF nem nome do arquivo.
- **FR-14206**: Antes de sair um byte, o arquivo MUST ser conferido com o resumo guardado; se não confere, MUST NOT ser entregue.
- **FR-14207**: Quem aprova MUST encontrar o requerimento antes do botão de aprovar, com o que comparar: o e-mail novo, o nome e os números visíveis do CPF. O pedido por requerimento sem arquivo MUST NOT ser aprovado (EC-3).
- **FR-14208**: O GPS MUST NOT validar a assinatura nem dizer que ela é válida. Quem confere é a pessoa, no validador do ITI.
- **FR-14209**: O diagnóstico, o inventário de arquivos e a conferência depois de uma restauração MUST alcançar o requerimento, como alcançam os outros documentos.

### Key Entities

- **Recuperação** (`237`): ganha o arquivo, o tamanho e o resumo do requerimento.

## Success Criteria *(mandatory)*

- **SC-7600**: Nenhum pedido por requerimento é aprovado sem que o arquivo esteja na página de quem aprova.
- **SC-7601**: O arquivo baixado é idêntico, byte a byte, ao recebido.
- **SC-7602**: Os papéis sem relação com a recuperação, e a outra unidade, não abrem nenhum requerimento.

## O que muda em outras specs

| Onde | O quê |
|---|---|
| `237`, `FR-13922` | "O GPS MUST NOT receber arquivo" passa a valer para tudo, menos o requerimento assinado |
| `237`, procedimento | Anexar, em vez de guardar à parte; quem aprova abre o arquivo |

A `FR-090` da `010` não muda: foto e cópia de documento continuam proibidas como prova.

## O que fica de fora

- Validar a assinatura por programa, e receber o requerimento direto da pessoa, pelo portal.
- Obrigar quem aprova a abrir o arquivo: a trilha diz se abriu, e abrir não prova que leu.
- Descarte automático: depende do prazo que a instituição der.

## O que depende da instituição, antes da produção

Some da lista da `237` o "onde" e o "quem lê" da guarda. **Fica o "por quanto tempo".** Até haver resposta, o requerimento dura o que durar o registro da recuperação, que não tem prazo.

## Avaliação de LGPD *(exigida pela Constituição, princípio III)*

- **Finalidade:** comprovar que a titular pediu a troca do e-mail que abre a conta, e permitir que a segunda pessoa confira.
- **Dado novo:** um PDF com nome, CPF, e-mail e assinatura. O GPS já tinha os três primeiros.
- **Minimização:** só o requerimento; nem documento de identidade nem o nome do arquivo.
- **Acesso:** Apoio e Gestor da unidade, com registro de cada abertura. **Retenção:** à espera da instituição.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. Troca guardar o arquivo à parte por anexá-lo.
2. **Gera pendência para Minhas atividades?** Não, pelo motivo da `237`.
3. **Altera um fluxo existente?** Sim: o registro do pedido ganha um campo, e a aprovação, um link.
4. **Muda tutorial ou ajuda contextual?** Não. Nenhum tutorial cita a página.
5. **Pede procedimento novo?** Não. O da `237` muda em três passos.
