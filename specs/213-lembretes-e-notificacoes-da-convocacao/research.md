# Research: Lembretes e notificações da convocação

Lido no código em 23/12/2026. É proposta, até as respostas às perguntas da [spec](spec.md).

## O que já existe, e serve

| Peça | Onde | Serve a |
|---|---|---|
| Fila com até três tentativas, limite por minuto e estado por mensagem | `avisos/application/despacho.py` | tudo |
| Releitura da situação sob trava, antes de cada tentativa, com interrupção motivada | `_iniciar` e `pendencias.motivo_para_nao_enviar` | lembrete e recebimento |
| Um aviso por pessoa, por chamada, por dia | `pendencias._raizes_avisadas_hoje` | o limite comum |
| Regra de não revelar modalidade pelo nome do documento | `avisos/domain/pendencia.py` | lembrete e recebimento |
| Quem deve o quê, por recorte, em consultas fixas | `convocacao/application/resposta.py` (`211`) | quem recebe |
| Histórico de avisos na gestão | telas da `066` | comissão |

## D-001 — O lembrete é gravado pelo mesmo temporizador que envia

**Decisão.** O comando que já roda a cada minuto ganha um passo antes do envio: gravar os lembretes devidos.
Eles entram na fila como qualquer aviso.

**Por quê.** Um segundo temporizador seria mais uma coisa a instalar e a esquecer. Gravar antes de enviar dá
ao lembrete tudo o que a `066` já faz.

**Alternativa descartada.** Agendar na hora de convocar: o prazo muda, a pessoa responde, e a fila ficaria
cheia de mensagens a cancelar.

## D-002 — A chave é a convocação, porque corrigir cria outra

**Decisão.** Um lembrete por convocação, com unicidade no banco.

**Por quê.** Corrigir o prazo **sucede** a convocação: a nova tem outro identificador e outro vencimento.
"Uma vez por vencimento" sai da estrutura, sem comparar datas.

## D-003 — Reler e recompor, e não só interromper

**Decisão.** O lembrete cujo conteúdo mudou é recomposto. A `134` interrompe, porque alguém pediu aquele
texto; aqui ninguém pediu, e interromper deixaria a pessoa sem lembrete por ter enviado um documento de cinco.

**O cuidado.** O texto do aviso é append-only. Recompor é interromper aquele e gravar outro, e a unicidade da
D-002 precisa contar só o que não foi interrompido pelo próprio despacho.

## D-004 — O recebimento nasce no ato que completa

**Decisão.** Na transação que recebe o documento ou o requerimento, a situação é relida; se a entrega acabou
de se completar, o aviso é gravado. O envio é do despacho.

**Por quê.** O fato tem instante certo. Descobri-lo por varredura mandaria comprovante de entrega antiga no
dia em que a feature entrasse.

**O cuidado.** A trava da inscrição, que o envio já toma, é o que impede dois comprovantes.

## D-005 — A regra das mensagens é revista entrega a entrega

A FR-084 da `010` lista onze situações e diz que "lembrete" e "aviso disparado sem decisão humana" ficam fora.
O lembrete e o recebimento contrariam as duas palavras. A revisão precisa dizer **por que** estes cabem: o
lembrete decorre de prazo que a comissão fixou, e o recebimento é recibo de ato da própria pessoa, como a
confirmação da inscrição. O guardião `tests/test_situacoes_de_mensagem.py` conta as situações e falha até lá.

## Riscos

| Risco | O que o contém |
|---|---|
| Temporizador parado: ninguém é lembrado, e ninguém percebe | o cartão diz "previsto para"; vencida a data sem envio, diz que não saiu |
| Mensagem lida como intimação ou como nova contagem de prazo | FR-11708, FR-11750 |
| Excesso de e-mails | limite comum por dia (FR-11732) e um por vencimento |
| Revelar modalidade pelo nome do documento | a regra da `134`, reutilizada |
