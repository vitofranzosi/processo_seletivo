# Contrato: os campos do instante no formulário da Classificação

`‹prefixo›` é `edital-draw` no método comum e `marco-‹i›-‹s›-draw` no método de cada marco.

| Nome | Controle | Valor enviado | Presente quando |
|---|---|---|---|
| `‹prefixo›-occurrenceEvent` | `select` | o instante do Evento, RFC 3339 com fuso; vazio = "Outro instante, informado abaixo" | o Cronograma tem Eventos |
| `‹prefixo›-occurrenceAt` | `datetime-local` | `AAAA-MM-DDTHH:MM`, no fuso institucional; vazio | sempre |
| `‹prefixo›-occurrenceAtGravado` | `hidden` | o texto gravado, quando não veio de um Evento oferecido | há valor gravado fora dos Eventos |

## Precedência na gravação

1. `occurrenceAt` preenchido → `instante_do_sorteio(occurrenceAt, occurrenceAtGravado)` (R-001).
2. Vazio → `occurrenceEvent`, como veio.
3. Os dois vazios → `""`.

O campo `occurrenceAt` continua aceitando texto com deslocamento, que passa como veio: é a forma que
a importação, o assistente e as fixtures enviam.

## Precedência na conferência ("Conferir na Caixa")

A mesma, sem o oculto. O `hx-include` do botão nomeia os três campos de fonte, concurso e instante,
e o seletor do Evento.

## Frases de recusa (domínio)

Nenhuma das três cita `occurrenceAt`, "RFC 3339" nem um deslocamento de fuso (SC-4304). Todas
nomeiam «Quando a ocorrência acontece».

| Situação | O que a frase diz |
|---|---|
| ausente, com o concurso declarado | o trecho "o instante publicado em que a ocorrência acontece", o rótulo do campo e o que fazer: informar a data e a hora da extração ou escolher o Evento do Cronograma |
| ilegível | que o valor não é uma data e hora, e o mesmo "o que fazer" |
| sem fuso | que o instante precisa dizer em que fuso horário está (inalcançável pela tela) |
