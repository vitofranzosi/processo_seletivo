# Data Model: Atendimento da convocação

Entregas A e A2: **nada**. Entrega B: uma origem de aviso e uma coluna. Entrega C: uma tabela e uma coluna.

## Entrega B — A origem `CONVOCACAO` no aviso (`avisos`)

| Campo do `Aviso` | Valor |
|---|---|
| `origem` | `CONVOCACAO` |
| `motivo` | `PRIMEIRO_AVISO`; no reenvio, `REENVIO_DE_FALHAS`, com o anterior |
| `perfil_id`, `marco_id`, `lista_id` | os da convocação |
| `etapa_id`, `natureza` | vazios |
| `referencia_da_publicacao` | a da comunicação, obrigatória |
| `assunto`, `corpo` | finais, com o link da pessoa, escapados |
| `solicitado_por` | quem confirmou a publicação ou o registro |

`DestinatarioDoAviso`: **um**, com `convocacao` preenchida e o endereço do instante. Sem endereço, o aviso nasce com ele
vazio, para a pessoa aparecer como *sem endereço*, e não sumir.

**Migration** `avisos`: altera as escolhas de `origem` e refaz `ck_aviso_origem_conhecida` e `ck_aviso_ato_da_origem`. As
outras restrições já admitem a origem, porque ela tem Perfil e marco. Nenhuma linha existente muda.

**`ComunicacaoEmitida.aviso_ao_candidato`** (`convocacao`), texto curto, gravado no `INSERT`:

| Valor | Quando |
|---|---|
| vazio | mensagem individual, chamada antiga (`184`) e tudo o que é anterior a esta feature |
| `CRIADO` | há aviso, com ou sem endereço |
| `FALHOU` | o texto não pôde ser montado |
| `DISPENSADO` | a convocação já foi avisada, ou a inscrição já recebeu mensagem desta publicação |
| `DESLIGADO` | os avisos estavam desligados na instalação |

Só `FALHOU` é falha. A ausência de aviso, sozinha, não quer dizer nada: há três casos legítimos dela.

## Entrega C — `OrientacaoDeAtendimento` (`convocacao`), append-only

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | |
| `edital` | FK, `PROTECT` | |
| `perfil_id` | UUID | identidade publicada |
| `tipo` | `PRESENCIAL`, `OUTRO_CANAL` ou `NADA_A_FAZER` | obrigatório; `NADA_A_FAZER` exige os demais campos vazios |
| `o_que_fazer` | texto, até 120 | o título do próximo passo; exigido em `OUTRO_CANAL` |
| `local` | texto, até 255 | o tamanho do local do Evento |
| `inicio` | instante, nulo | não posterior ao vencimento do ato; conferido no comando |
| `horario` | texto, até 255 | |
| `o_que_levar` | texto, até 2.000 | |
| `outras_instrucoes` | texto, até 2.000 | |
| `evento_id` | UUID, nulo | o Evento escolhido como prazo; mantido se local ou início forem mudados, para a conferência comparar |
| `versao` | FK para a versão consolidada | a que o ato citou |
| `criado_por`, `criado_em` | | |

**Restrições no banco:** tipo conhecido; `OUTRO_CANAL` com `o_que_fazer`; `NADA_A_FAZER` sem campo nenhum *(emenda de
23/12/2026: eram só `o_que_fazer` não vazio, com até 500 caracteres)*. **Gatilho** que recusa `UPDATE` e `DELETE`, e entrada em
`TABELAS_APPEND_ONLY` (`seguranca/papeis.py`): o total protegido sobe um, e o `AGENTS.md` registra.

**`Convocacao.orientacao`**: FK nula, `PROTECT`. Gravada no `INSERT`. Nula nas anteriores e em quem não a usa.

A sucessora por correção cita a **sua** orientação: outra linha, mesmo quando o texto é igual, porque é outro ato. Correção
que esvazia a orientação grava nulo, e a página volta à regra sem orientação.

## O conteúdo público da relação (`149`), versão 2

No grupo, `orientacao`: `null`, ou

```json
{"oQueFazer": "…", "local": "…", "inicio": "2026-12-24T12:00:00+00:00", "horario": "…", "oQueLevar": "…", "outrasInstrucoes": "…"}
```

O grupo passa a ser recorte, efeito **e** orientação, na ordem de hoje e, no mesmo recorte, na do ato. Conteúdo da versão 1 é lido como sem orientação.

## Derivado, e nunca gravado

### A situação da página

A primeira linha que vale.

| # | Situação | Condição |
|---|---|---|
| 1 | `RENUNCIADA` | renúncia válida (`208`) |
| 2 | `RESULTADO` | desfecho vigente |
| 3 | `FECHADA` | Processo em estado final |
| 4 | `VENCIDA` | vencimento decorrido |
| 5 | `TAREFA_NO_GPS` | há documento a corrigir ou enviar, ou Requerimento pedido na convocação e não enviado |
| 6 | `ORIENTADA` | há orientação do ato, de tipo `PRESENCIAL` ou `OUTRO_CANAL` |
| 3a | `NADA_A_FAZER` | orientação desse tipo, **antes** de `VENCIDA`: não havia prazo a cumprir. Os passos são os de `PARTE_FEITA`, e o segundo diz *Nada pedido* |
| 7 | `SO_NO_EDITAL` | nada foi pedido pelo GPS |
| 8 | `PARTE_FEITA` | o resto: nada obrigatório pendente do que foi pedido pelo GPS |

`TAREFA_NO_GPS` com orientação mostra as duas. O prazo não iniciado não é situação: é uma frase no cartão do prazo, e vale
com as linhas 5 a 8.

### Os quatro passos

| Situação | Convocação | Com a comissão | Resultado |
|---|---|---|---|
| `TAREFA_NO_GPS` | feito | em paralelo, se há algo recebido; senão, depois | depois |
| `ORIENTADA`, `SO_NO_EDITAL` | feito | depois | depois |
| `PARTE_FEITA`, `VENCIDA` | feito | **agora** | depois |
| `FECHADA` | feito | Processo encerrado, ou cancelado | sem registro no GPS |
| `RESULTADO` | feito | feito | **agora**, com o rótulo do desfecho |

**Sua parte**, pela primeira que valer:

| Condição | Estado | Marca |
|---|---|---|
| aberta, em `TAREFA_NO_GPS`, `ORIENTADA` ou `SO_NO_EDITAL` | **agora** | atual |
| tudo o que era obrigatório veio pelo GPS, e não há orientação | feito | verde |
| havia obrigatório, e algo não chegou | prazo encerrado; em `FECHADA` e `RESULTADO`, envio encerrado | neutra |
| só opcional foi pedido, sem orientação | nada obrigatório | neutra |
| há orientação, ou nada foi pedido | sem registro no GPS | neutra |

Em `FECHADA`, nenhum passo é o atual: com o Processo em estado final ninguém confere nem registra, e *agora* prometeria
um ato que o sistema recusa.

`RENUNCIADA` não mostra passos: vale a página da `208`.

### A situação do aviso, na gestão

| O que a tela diz | De onde sai |
|---|---|
| na fila | sem tentativa, em envio ou falha temporária |
| aceito pelo servidor de correio em ‹data› | tentativa aceita |
| não saiu: ‹razão› | falha definitiva, expirado, sem endereço, ou `FALHOU` |
| não se sabe se saiu | resultado indeterminado |
| não precisou sair: ‹razão› | interrompido pelo despacho, porque a convocação deixou de estar em curso |

A providência conta as linhas *não saiu* e *não se sabe*.

**Os nomes dos passos** (A2): o segundo é a ação do título; o terceiro, *Análise pela comissão*. A matriz acima não muda.

## A leitura da resposta (`211`)

*(Emenda de 23/12/2026)* Com `NADA_A_FAZER`, a situação é `NADA_A_ATENDER`, nova, que recusa o não atendimento. A `217` a reusa.

Onde a derivação concluiria `SEM_RESPOSTA`, e só ali, a convocação com orientação resulta `INDETERMINADA`. As outras situações
não mudam. A que mais importa é `ATENDIDA`: ela recusa o não atendimento, e trocá-la por `INDETERMINADA` tiraria a proteção.
