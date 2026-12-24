# Contrato dos comandos

Nenhuma permissão nova: cada gesto continua com a base de comissão que já exige.

## Convocar (`convocar_titulares`, `convocar_e_comunicar`, correção)

Parâmetro novo, opcional: `orientacao`, com o tipo e os seis valores. Entra na carga da idempotência e no resumo do texto conferido.

| Recusa | Quando | Código |
|---|---|---|
| 422, campo `o_que_fazer` | *Por outro canal* sem ele | `orientacao_sem_o_que_fazer` |
| 422, campo `tipo` | campo preenchido sem tipo, ou com *Nada a fazer* | `orientacao_sem_tipo` |
| 422, campo `tipo` | *Nada a fazer* com pedido pelo GPS ou para regularizar | `nada_a_fazer_com_pedido` |
| 422, campo `inicio` | início depois do vencimento | `orientacao_inicio_depois_do_prazo` |
| 422, no campo | texto acima do limite | `orientacao_longa_demais` |
| 409 | o texto mudou desde a conferência | a de hoje |

Tudo em branco é sem orientação, e não recusa. A gravação acontece na transação do ato, antes das convocações.

## Publicar e registrar

*(Como ficou, em 23/12/2026.)* Uma função só, `avisar`, em `convocacao/application/avisar.py`: grava os avisos num ponto de salvamento **antes**
da comunicação, e devolve a situação de cada um, que a comunicação guarda. O aviso cita a convocação, e não a comunicação, e por isso pode nascer
primeiro; assim, uma falha ao gravá-lo também fica dita. O texto abaixo é o do plano.

`gravar_publicacao` e `comunicar`, na forma por publicação, preparam os avisos antes de gravar a comunicação e os gravam
depois dela.

```text
preparar_avisos(convocacoes, referencia, endereco_do_portal) → {convocacao: Preparado(texto | None, situacao)}
gravar_avisos(ctx, comunicacoes, preparados)               → {"criados": n, "semEndereco": n, "falhas": n}
```

1. avisos desligados → `DESLIGADO`;
2. convocação que já tem aviso desta origem, ou inscrição que já tem aviso pela mesma publicação ou referência →
   `DISPENSADO`;
3. duas convocações da mesma inscrição no mesmo ato: fica a que a página mostra; a outra, `DISPENSADO`;
4. monta o texto de cada uma, no ponto de salvamento: exceção → `FALHOU`;
5. grava a comunicação com a situação em `aviso_ao_candidato`, e então avisos e destinatários em lote.

A exceção vai ao log técnico sem dado pessoal, e o ato segue. A chamada antiga registrada depois (`184`) não passa por aqui, e
grava a coluna vazia. A chamada vem antes da trilha da publicação, para os números entrarem nela. A resposta do gesto ganha `avisos`, e a trilha da publicação, os três números.

`endereco_do_portal` passa a ir a `publicar_convocados`, `publicar_na_transacao`, `gravar_publicacao` e ao gancho da chamada
individual. Hoje só o caminho da mensagem o recebe.

## Despachar

Para a origem `CONVOCACAO`, antes de cada tentativa e sob a trava do aviso, relê a convocação. Motivos de interrupção:
corrigida; com resultado; renúncia à espera; prazo encerrado; Processo encerrado. É o caminho da pendência (`134`), que não testa o Processo: esta testa. As frases do
resumo e da trilha do despacho, hoje fixas em *aviso de pendência*, passam a nomear a origem.

## Reenviar

`reenviar_aviso_da_convocacao(actor, processo_id, convocacao_id, justificativa, idempotency_key)`: sob a trava do Processo, só o último da
cadeia, só em falha definitiva, expirado ou sem endereço que agora tem um, e só se a convocação ainda admitir aviso. Repete
o texto. Aviso que não chegou a nascer (`FALHOU`): o mesmo gesto o cria. Resultado
indeterminado: exige justificativa, `422` sem ela. O já aceito, `409 aviso_nao_reenviavel`. A tela de reenvio da
`066` não alcança esta origem.

## Autorização por origem

`avisos/application/comando.py` decide a porta pela origem. `CONVOCACAO` entra no grupo da chamada, da pendência e da agenda:
só a base de gestão da comissão lê, interrompe e reenvia. Sem isso, a origem nova cairia na permissão geral de avisos.
`confirmar.py` recusa a origem no reenvio da `066`.

## Corrigir

Com `orientacao` diferente da vigente, a correção passa pela conferência, levando a assinatura da prévia da `120`. Em
convocação sem vencimento, `vencimento` vazio é aceito **só** quando a orientação muda; nos demais casos, vale a recusa de hoje.
