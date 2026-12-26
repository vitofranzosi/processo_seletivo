# Research: Lembretes e notificações da convocação

Lido no código em 23/12/2026. O usuário respondeu às perguntas da [spec](spec.md) em 26/12/2026, pelas
recomendações, e a implementação é do mesmo dia: as decisões D-006 a D-011 são dela.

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

**Revista na implementação (D-006).** Corrigir só o texto, com a mesma data, também sucede a convocação, e a
chave pela convocação lembraria duas vezes do mesmo vencimento.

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

## D-006 — A chave é a inscrição com o vencimento, e o índice único é parcial

**Decisão.** O lembrete leva em `idempotency_key` a inscrição, o vencimento em minutos e um número; o
comprovante, o identificador do ato que completou a entrega. `uq_aviso_automatico` recusa a repetição, só nas
duas origens novas. O número só cresce quando o próprio despacho interrompeu o anterior sem enviar, ou quando
ele expirou sem tentativa (FR-11703, FR-11706).

**Por quê.** Nenhuma coluna nova, e a garantia é do banco. O que uma pessoa interrompeu, o que falhou em
definitivo e o que pode ter saído não se repetem.

## D-007 — O endereço do portal sai de `DJANGO_ALLOWED_HOSTS`

**Decisão.** `ENDERECO_DO_PORTAL` é o primeiro nome da lista, por HTTPS em produção; em desenvolvimento,
`http://localhost:8000`. Sem variável nova. *(Revista na revisão independente)* É o primeiro nome **público**:
IPs, curingas, nomes sem ponto e sufixos internos (`localhost`, `local`, `interno`, `lan`…) não contam, e produção recusa subir com os avisos ligados e nenhum.

**Por quê.** O despacho não tem requisição de onde ler o endereço, e os scripts da implantação já tomam esse
primeiro nome como o domínio.

## D-008 — A comunicação do prazo é de dia anterior ao do lembrete

**Decisão** *(da coordenação, na revisão independente)*. Além das 48 horas de prazo da Q-LN-4, o prazo precisa
ter sido comunicado antes do dia do lembrete, no fuso de Brasília. Corrigir só o texto, com o mesmo vencimento,
não o comunica de novo: vale a primeira mensagem que o disse.

**Por quê.** Convocada às 8h57 do próprio dia, a pessoa era lembrada três minutos depois.

**Alternativa descartada.** Vinte e quatro horas corridas, que chegaram a ser implementadas: deixavam sem
lembrete toda convocação de três dias comunicada depois das 9h.

## D-009 — Quem passa a dever dentro da janela é lembrado ali

**Decisão.** A comissão registra uma pendência na véspera, e a pessoa ainda não tinha recebido lembrete: ele sai.

**Por quê.** É um só por vencimento, e ela passou a precisar agir com o prazo no fim. O limite de um e-mail por
dia vale com o aviso da comissão (FR-11732): depois dele, o lembrete espera as 9h do dia seguinte.

## D-010 — O que se leva ao balcão não é dito por enviar

**Decisão.** Na entrega pessoal (`217`), só entra no lembrete o documento que a comissão registrou que faltou, e o
Requerimento, que só existe no GPS. A quem a comissão orientou a atender noutro lugar (`214`), o lembrete diz
*"Pelo portal ainda não recebemos"*, com *"se você já entregou como a comissão indicou, desconsidere esta
parte"*: calar deixaria a lista pela metade. O
Requerimento enviado não gera comprovante enquanto a entrega pessoal não estiver registrada.

**Por quê.** Do balcão o sistema nada sabe, e *"falta enviar"* seria falso para quem já entregou.

## D-011 — O comprovante no portal é a página que já existe

**Decisão.** A FR-11724 é atendida por *"O que você já apresentou"*, na página da convocação: cada documento com
a data e a hora do recebimento, o arquivo, e a frase de que a comissão vai conferir. Nenhuma página nova.

## D-012 — O aviso de pendência diz o que faltava quando foi pedido

**Decisão.** *"Quando este aviso foi pedido, também faltava enviar"*. O despacho só interrompe o aviso se a
pendência mudou, como antes da `213`.

**Por quê.** Interromper porque a pessoa mandou outro documento a deixaria sem saber da pendência, que continua.

## D-013 — O erro de uma pessoa não para as outras, e aparece na fila do diagnóstico

**Decisão.** A geração relê uma a uma quando o lote não se lê, e a releitura do despacho é isolada por aviso. O
que deu erro não conta no limite do minuto e entra no resumo, *"N aviso(s) com erro"*. O log leva o tipo do
erro, sem a mensagem, que pode trazer o dado.

**A rotina não falha por isso.** Um dado estranho a deixaria sem sucesso por dias, e esconderia a parada de
verdade. O aviso que não se relê fica sem tentativa, e por isso já aparece como parado na fila dos avisos do
diagnóstico. Só a geração inteira que falha é falha da rotina.

## D-014 — O Edital cancelado para os dois e-mails; o encerrado, não

**Decisão.** Cancelado o Edital, nem o lembrete nem o comprovante nascem ou saem. Encerrado, a convocação segue
pela validade do processo seletivo (`187`). A releitura do aviso da convocação publicada (`214`) é a mesma, e
ganha a mesma parada. O aviso de pendência (`134`) também: não se oferece na tela nem sai da fila.

## Riscos

| Risco | O que o contém |
|---|---|
| Temporizador parado: ninguém é lembrado, e ninguém percebe | o cartão diz "previsto para"; vencida a data sem envio, diz que não saiu |
| Mensagem lida como intimação ou como nova contagem de prazo | FR-11708, FR-11750 |
| Excesso de e-mails | limite comum por dia (FR-11732) e um por vencimento |
| Revelar modalidade pelo nome do documento | a regra da `134`, reutilizada |
