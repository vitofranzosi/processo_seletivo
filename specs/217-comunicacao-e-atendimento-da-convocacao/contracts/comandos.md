# Contrato dos comandos

Nenhuma permissão nova.

## Convocar e corrigir

A carga da idempotência e a assinatura da conferência passam a levar a forma, o local e o período efetivos.

| Recusa | Quando | Código |
|---|---|---|
| 422, campo `o_que_fazer` | `STATED_IN_CALL` ou regularização sem dizer o que fazer | `atendimento_sem_o_que_fazer` |
| 422, campo `tipo` | o ato declara forma, e o Edital já a declara | `atendimento_definido_no_edital` |
| 422, campo `tipo` | Edital sem declaração pede documento pelo GPS, e o ato diz nada a fazer | a da `214`, `nada_a_fazer_com_pedido` |
| 422 | complemento em `NOTHING` | `atendimento_sem_complemento` |
| 409 | a versão do Edital mudou desde a conferência | a da `215` |

Edital sem declaração, com documento pelo GPS e ato que diz *Pessoalmente*: aceito, como algo **além** do envio (FR-11883 da `214`).

`lugar_vigente` responde pelo Edital quando ele declara. A confirmação que traz lugar diferente do declarado é recusada com
`lugar_definido_no_edital`.

## Apresentar documento

Depois da titularidade e da visibilidade, antes do prazo: forma que não recebe arquivo → 409
`documento_nao_e_enviado_pelo_portal`: *Este documento é entregue pessoalmente. Veja onde e até quando na sua convocação.*

## Registrar recebimento

`registrar_recebimento(actor, convocacao_id, faltaram: {item: motivo}, condicionais_recebidos: [item], motivo_da_substituicao,
idempotency_key, correlation_id)`. Trava o Processo e a Inscrição, na ordem de `conferir`, e usa `pode_conferir_documentos`.

| Item | Grava |
|---|---|
| incondicional sem apontamento | *conforme*, com a marca |
| em `faltaram` | *pendente*, com o motivo e a marca |
| condicional em `condicionais_recebidos` | *conforme*, com a marca |
| condicional fora das duas listas | **nada**: quem recebe não sabe se era devido |
| aproveitado da inscrição | nada: confere-se em `conferir`, com o arquivo |
| já recebido, sem mudança | nada |

| Recusa | Código |
|---|---|
| 404, sem base | a de hoje |
| 409, forma que não é `IN_PERSON` | `recebimento_fora_da_entrega_pessoal` |
| 409, com desfecho ou renúncia à espera | as de hoje |
| 409, Processo em estado final | a de hoje |
| 422, item faltante sem motivo | `motivo_da_conferencia_obrigatorio` |
| 422, muda registro anterior sem motivo | `motivo_da_substituicao_obrigatorio` |

Um evento de trilha por gesto, com a contagem e os itens, sem o texto dos motivos. `conferir` recusa item de entrega pessoal **sem arquivo**: a
porta é uma só.

## Desfechar

Aceite e regularização: em `IN_PERSON` e `OTHER_CHANNEL`, só item *pendente* impede; o Requerimento exigido continua impedindo.
Não atendimento em `NOTHING`: 409 `nada_a_atender`. O lote não a inclui e a conta na prévia: *nada era pedido*.
