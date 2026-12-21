# Research: O instante do sorteio por data e hora

Nenhum `NEEDS CLARIFICATION` ficou no contexto técnico. As cinco questões abaixo são as escolhas de
desenho que o plano tomou, com a alternativa descartada.

## R-001 — Onde a conversão mora

**Decision**: um ajudante público em `interface/forms.py`, `instante_do_sorteio(digitado, gravado="")`,
chamado por `_metodo_de_sorteio` (gravação dos dois métodos) e pelo fragmento "Conferir na Caixa".

**Rationale**: a gravação e a conferência precisam da mesma leitura; duas cópias divergiriam na
primeira mudança. O `_instante` que já existe no mesmo módulo devolve `datetime` e recusa o que não
lê; o método precisa de texto e precisa deixar o ilegível passar à validação de domínio, que é quem
diz o que falta (FR-10510).

O ajudante:

| entrada | saída |
|---|---|
| vazio | `""` |
| ilegível | o texto como veio (a validação de domínio o recusa) |
| com deslocamento (`…T20:00:00-03:00`) | o texto como veio — é o que a importação, o assistente e os testes de hoje enviam |
| sem deslocamento (`2026-11-20T20:00`), e `gravado` no mesmo minuto no fuso institucional | `gravado`, intacto (D-001 da spec) |
| sem deslocamento, nos demais casos | o instante no fuso institucional, `isoformat(timespec="seconds")` |

**Alternatives considered**: converter no domínio (o domínio não conhece o formulário, e o conteúdo
continua RFC 3339 com fuso); converter no navegador (exigiria script, e a CSP o pediria em arquivo,
para uma conta que o servidor já faz no Cronograma).

## R-002 — Como saber o valor gravado ao gravar

**Decision**: um campo oculto `‹prefixo›-occurrenceAtGravado` (o prefixo é o do contrato: `edital-draw` ou `marco-‹i›-‹s›-draw`), com o valor gravado quando ele
não veio de um Evento oferecido.

**Rationale**: o formulário da Classificação monta o método inteiro a partir do POST — o método é
validado antes da gravação, e a reexibição depois da recusa também lê do POST
(`metodo_comum_digitado`). Ler o gravado do banco dentro de `_metodo_de_sorteio` mudaria a
assinatura de uma função que serve a quatro chamadores e acrescentaria uma consulta. O oculto viaja
com o resto: na gravação, na recusa que reexibe e no rascunho local.

Forjar o oculto não abre nada: o ajudante só o devolve quando o minuto coincide com o digitado, e o
que ele devolve passa pela mesma validação de domínio que qualquer valor digitado.

**Alternatives considered**: normalizar sempre ao fuso institucional (mais simples, e reescreve o
rascunho sem ninguém tocar — recusado pela D-001 da spec); comparar com o snapshot, como a
Retificação faz (a Retificação tem o snapshot na mão; a composição não).

## R-003 — Onde as frases de recusa mudam

**Decision**: no domínio, em `editais/domain/perfis.py`, para as três frases do instante: ausente,
ilegível e sem fuso.

**Rationale**: a composição mostra `exc.detail` como veio (`views._recusa`); traduzir por
comparação de texto na interface quebraria na primeira revisão da frase. As frases novas nomeiam o
campo pelo rótulo da tela e dizem o que fazer, e servem também à Retificação, que usa o mesmo rótulo
num campo de data e hora. A frase da ausência mantém o trecho "o instante publicado em que a
ocorrência acontece", que `test_metodo_sem_a_extracao.py` confere.

**Custo aceito**: quem monta o arquivo de configuração à mão perde o exemplo RFC 3339 na recusa de
formato. O formato do arquivo é documentado pelo contrato da importação, e a recusa continua dizendo
qual campo e que ele precisa de data, hora e fuso.

**Alternatives considered**: um código por recusa e tradução na interface (infraestrutura nova para
três frases); mudar só a frase genérica de ausência dos sete campos (alcançaria campos que esta spec
não toca).

## R-004 — O que o campo mostra

**Decision**: `_metodo_para_exibicao` ganha `drawOccurrenceAtNoCampo`: o gravado no fuso
institucional, ao minuto (`%Y-%m-%dT%H:%M`), ou vazio quando não há valor ou ele não é legível. O
`drawOccurrenceAt` continua sendo o texto gravado, usado para marcar o Evento escolhido e para o
campo oculto.

**Rationale**: o valor do `datetime-local` com segundos diferentes de zero reprova o `step` padrão de
60 s, e o navegador impede o envio do formulário inteiro (SC-4302). Mostrar ao minuto evita isso, e
o oculto preserva os segundos (R-002). O mesmo achatamento serve à exibição do gravado e à
reexibição depois da recusa, porque as duas passam por ele.

**Alternatives considered**: `step="1"` (o navegador passaria a mostrar e pedir segundos, que é o
contrário do pedido).

## R-005 — A conferência na Caixa

**Decision**: o fragmento lê `‹prefixo›-occurrenceAt` pelo ajudante (sem `gravado`) e, vazio, usa
`‹prefixo›-occurrenceEvent`; o botão passa a incluir o seletor do Evento no `hx-include`.

**Rationale**: `conferencia._dia_declarado` descarta instante sem fuso, e o valor do `datetime-local`
não o tem. A escolha do Evento já não chegava ao fragmento antes desta feature, porque o
`hx-include` não a nomeava. Quando a tela não oferece Eventos, o seletor não existe e o htmx o
ignora.

**Alternatives considered**: ler também o oculto (a conferência só precisa do dia, e o dia do
digitado é o do gravado quando o minuto é o mesmo).
