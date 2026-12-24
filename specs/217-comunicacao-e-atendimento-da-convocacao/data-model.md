# Data Model: Comunicação e atendimento da convocação

Entrega 1: três colunas de composição, um degrau de esquema e um valor a mais no tipo da orientação. Entrega 2: uma coluna e duas restrições. Entrega 3: nada.

## O conteúdo publicado, versão 32

Na raiz:

```json
"callVenue": null
"callVenue": {"kind": "GPS", "address": ""}
"callVenue": {"kind": "OTHER", "address": "https://cefor.ifes.edu.br/processo-seletivo"}
```

Em cada item de `profiles`, ao lado de `callForm`:

```json
"callAttendance": null
"callAttendance": {"mode": "IN_PERSON", "eventId": "…"}
```

| `mode` | Resposta | `eventId` | O portal recebe documento da convocação? |
|---|---|---|---|
| `VIA_GPS` | Pelo GPS | nulo | sim |
| `IN_PERSON` | Pessoalmente | opcional | não |
| `OTHER_CHANNEL` | Por outro canal | opcional | não |
| `NOTHING` | Nada a fazer | nulo | nada é pedido |
| `STATED_IN_CALL` | A comissão diz em cada convocação | nulo | sim |

`null` é *não declarado*: comporta-se como `VIA_GPS` para os documentos e não afirma nada.

**Elevação.** Degrau 32: `callVenue: null` na raiz, `callAttendance: null` no Perfil. Nada se infere do texto.

**Mutabilidade.** `callVenue/*` e `callAttendance/*`: retificáveis. A referência ao Evento segue a regra das outras
referências do conteúdo: Evento apontado não sai do Cronograma sem o apontamento sair junto.

## Composição (`editais`, `processos`)

| Onde | Campo | Tipo |
|---|---|---|
| `Edital` | `lugar_da_convocacao` | JSON, `{}` é ausência |
| Perfil de Vaga | `atendimento_da_convocacao` | texto curto, vazio é ausência |
| Perfil de Vaga | `evento_do_atendimento` | FK opcional para o Evento, com a regra de exclusão que o rascunho já usa para referência a Evento |

## `OrientacaoDeAtendimento` (`214`, Entrega 1)

O tipo ganha o valor `DO_EDITAL`: a forma é a que o Edital declara, e a linha guarda só o complemento. Com ele, `o_que_fazer` é
opcional. As restrições da `214` valem para os outros tipos. Sem complemento nenhum, não há linha.

Em `STATED_IN_CALL` e na regularização de `NOTHING`, o tipo é `PRESENCIAL` ou `OUTRO_CANAL`, com `o_que_fazer`.

## `ConferenciaDeDocumento` (Entrega 2)

| Campo | Tipo | Regra |
|---|---|---|
| `recebido_pessoalmente` | booleano, falso | gravado no `INSERT` |

| Restrição | Antes | Depois |
|---|---|---|
| `ck_conferencia_conforme_com_apresentacao` | *conforme* exige apresentação | *conforme* exige apresentação **ou** a marca |
| `ck_conferencia_pessoal_sem_arquivo` | — | a marca exige apresentação nula |

A tabela é append-only: a coluna entra com padrão, sem reescrever linha. O total de tabelas protegidas não muda.

O estado do item ganha uma regra: conferência *conforme* com a marca e sem apresentação é `ITEM_CONFORME`.

## Derivado, e nunca gravado

### A forma efetiva de uma chamada

`atendimento(conteudo_da_raiz, conteudo_vigente, perfil, especie, vencimento, orientacao)`

| Passo | Resultado |
|---|---|
| 1. forma | a do Perfil na versão da raiz |
| 2. regularização com `NOTHING` | vale `STATED_IN_CALL` |
| 3. local | do Evento, na versão da convocação vigente; sem ele, da orientação |
| 4. período | do Evento, se o vencimento for o fim dele; senão, o início da orientação |
| 5. acréscimos | da orientação |
| 6. `recebe_arquivo` | `VIA_GPS`, `STATED_IN_CALL` e `null` |

Cada campo sai com a origem: *Edital*, *Cronograma* ou *comissão*.

### A situação da página

A primeira que valer. Refaz a ordem da `214`, porque duas situações novas não dependem do prazo:

| # | Situação | Quando |
|---|---|---|
| 1 a 3 | `RENUNCIADA`, `RESULTADO`, `FECHADA` | como na `214` |
| 4 | `NADA_A_FAZER` | `NOTHING`, **com ou sem prazo decorrido** |
| 5 | `RECEBIDA` | entrega pessoal com recebimento sem pendência e nada a enviar pelo GPS, **com ou sem prazo decorrido** |
| 6 | `VENCIDA` | vencimento decorrido; com pendência registrada, diz o que faltou |
| 7 | `TAREFA_NO_GPS` | há tarefa no portal; documento só conta se `recebe_arquivo` |
| 8 | `A_LEVAR` | entrega pessoal com pendência registrada |
| 9 | `ORIENTADA` | a forma do Edital ou a orientação dizem o que fazer fora do GPS |
| 10 | as demais | como na `214` |

### A resposta (`211`)

A tabela da [D-008](research.md#d-008--resposta-e-desfecho-quando-o-gps-não-vê), depois da linha *à espera da comissão* de hoje, que
continua valendo para o aproveitado sem conferência (FR-12058). Situação nova: `NADA_A_ATENDER`, que recusa o
não atendimento.

## A relação publicada

`VERSAO_DO_CONTEUDO` já é 2 com a Entrega C da `214`. O bloco *Como atender* do grupo passa a guardar o texto efetivo, com o
que veio do Edital. O formato não muda.
