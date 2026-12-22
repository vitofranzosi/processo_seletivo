# Contrato: os comandos

Todos em `backend/processo_seletivo/convocacao/application/`: a renúncia e as leituras em `renuncia.py`, o registro e a decisão que a torna sem efeito em `registro_da_renuncia.py`, salvo indicação. Códigos de recusa em minúsculas,
como os da app. Toda recusa deixa o banco como estava, salvo a tentativa do código, que é contada.

## `admissao(inscricao, *, agora)` — a mesma pergunta para a tela e para o comando

Devolve se a oferta vale, o motivo quando não vale, e as convocações alcançadas. Motivos, na ordem em que se conferem:

| Motivo | Quando | O que a tela faz |
|---|---|---|
| `sem_convocacao` | nenhuma convocação visível, em aberto ou com inclusão, no Perfil | nada mostra |
| `renuncia_existente` | há renúncia válida | mostra a situação dela |
| `processo_encerrado` | o Processo não aceita alterações | nada oferece |
| `depois_da_passagem` | há inclusão, e a pessoa saiu em pacote ou arquivo depois dela | orienta ao atendimento |
| `menor_de_idade` | menos de 18 anos na data local | orienta ao atendimento |

## `pedir_codigo(*, conta, inscricao, origem)`

Confere a admissão antes de enviar. Finalidade `RENUNCIAR_A_VAGA`, alvo na inscrição, destino na credencial principal.
Limites e recibo iguais aos do cancelamento.

## `renunciar(*, identidade, conta, inscricao, codigo, ciente, assinatura, idempotency_key, correlation_id, ao_concluir)`

Ordem, dentro de uma transação:

1. titularidade; quem não é a pessoa titular recebe 404;
2. idempotência: repetição devolve a renúncia gravada;
3. travas: Processo compartilhado, depois Inscrição exclusiva;
4. renúncia válida existente: devolve a existente, sem ato novo;
5. admissão, de novo;
6. assinatura do que foi mostrado;
7. declaração; depois código vazio; depois código conferido;
8. grava a renúncia e o evento da trilha; agenda o recibo para depois do commit.

| Resultado | Código | HTTP |
|---|---|---|
| gravada, ou já existente | — | 302 para a página da renúncia |
| declaração desmarcada, código vazio ou recusado | recusa que não é erro | 422, na mesma página |
| a situação mudou | `renuncia_situacao_mudou` | 409, de volta às consequências |
| não admitida | `renuncia_nao_admitida` | 409, com a frase do motivo |

## `registrar_renuncia(*, actor, processo_id, renuncia_id, complemento, ciencia, idempotency_key, correlation_id)`

Pelo `comando_de_comissao`, com a permissão do desfecho. Para cada convocação vigente da inscrição no Perfil, em aberto ou com
inclusão, chama `desfechar.registrar` com `DESISTENCIA_EXPRESSA`, a renúncia e o fundamento:

> Renúncia à vaga confirmada pela pessoa convocada no portal, em ‹data e hora›, protocolo ‹protocolo›. ‹complemento›

Onde havia inclusão, o motivo da sucessão é "Renúncia à vaga posterior ao registro de ‹espécie› de ‹data›.". No fim, emite as
apurações das listas alcançadas (D-006) e devolve o declarado: desfechos, apurações emitidas e pendentes.

| Recusa | Quando | HTTP |
|---|---|---|
| `renuncia_ja_registrada` | já há desfecho que a cita | 409 |
| `renuncia_sem_efeito` | já foi tornada sem efeito | 409 |
| `ciencia_da_passagem_obrigatoria` | houve passagem, em qualquer momento, e a ciência não veio | 409 |

Ninguém é convocado nem avisado por este comando.

## `tornar_sem_efeito(*, actor, processo_id, renuncia_id, hipotese, motivo, idempotency_key, correlation_id, ao_concluir)`

Pelo `comando_de_comissao`, com a permissão do desfecho. Recusa: `renuncia_ja_registrada`, `renuncia_sem_efeito`,
`hipotese_invalida` (422) e `motivo_obrigatorio` (422). Agenda o aviso à pessoa.

## Mudanças em comandos que já existem

| Comando | Mudança |
|---|---|
| `desfechar.desfechar` com `DESISTENCIA_EXPRESSA` | alcança todas as convocações e listas, pelo mesmo caminho de `registrar_renuncia`; aceita suceder inclusão; pede a ciência da passagem e a do aceite em outra lista (`ciencia_do_aceite_obrigatoria`) |
| `desfechar.desfechar`, qualquer espécie | recusa `renuncia_aguardando_registro`, salvo quando vem do registro |
| `convocar.convocar`, a correção, os lotes de titulares e da sequência, a chamada para regularizar | recusam `renuncia_aguardando_registro` ou `desistencia_no_perfil`, nomeando a pessoa |
| `fluxo.registrar_nao_atendimento_dos_vencidos` | deixa de fora, contada em `renunciaAguardando` |
| `documentos.apresentar` e o preenchimento do Requerimento da chamada | recusam `renuncia_confirmada`; o Requerimento passa a travar a Inscrição |
| `comunicar`, individual e em lote | recusa `renuncia_aguardando_registro` |
| `convocacao.publicar` e os avisos a convocados | deixam de fora, com a razão |
| relatório do Edital | conta à parte, "renúncia à espera de registro" |
| escolha de pessoa na chamada externa (`184`) | não oferece quem o comando recusa |
| pacote da formalização e arquivo de matrícula, nas duas populações | deixam de fora, com a razão; conferem de novo sob trava antes de gravar |
| `ocupacao.efeitos.registrar_efeito` | aceita `alcance` |

## Trilha

| Operação | Ator | Conteúdo |
|---|---|---|
| `CONVOCACAO_RENUNCIAR` | a pessoa | inscrição, chamada, protocolo |
| `CONVOCACAO_DESFECHAR` (existente) | a comissão | como hoje, mais o protocolo da renúncia |
| `CONVOCACAO_RENUNCIA_SEM_EFEITO` | a comissão | renúncia, hipótese |

Os agregados `RenunciaAVaga` e `RenunciaSemEfeito` entram na lista de `auditoria/selectors.py` e nos rótulos de
`interface/views.py`; as duas listas são literais, e sem isso os eventos existiriam sem aparecer.

Sem e-mail, CPF ou nome. O motivo da decisão fica no ato, e não na trilha.
