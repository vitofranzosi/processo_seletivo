# Análise de consistência: Atendimento da convocação

*De 23/12/2026, no molde do `/speckit-analyze`. Duas passadas: cobertura por programa, e uma leitura independente, feita por
quem não escreveu a spec, contra o código e as specs anteriores. É leitura estática: a suíte inteira não foi rodada, porque não há
código.*

## Resultado

| | Antes | Depois das correções |
|---|---|---|
| Críticos | 0 | 0 |
| Altos | 10 | 0 |
| Médios | 12 | 0 |
| Baixos | 3 | 0 |
| Requisitos, critérios e diretrizes sem tarefa | 0 | 0 |
| Violação da Constituição | 0 | 0 |

**Os 25 achados foram tratados nos artefatos.** As correções foram conferidas por quem as escreveu, e não por uma segunda
leitura independente.

## O que mudou por causa dela

| # | Achado | Tratamento |
|---|---|---|
| A1 | a desistência seria a única ação em *nada a fazer* e *prazo vencido* | link secundário em todo estado sem ação principal (FR-11801, FR-11811) |
| A2, A3, A6, A12 | a página contradizia a `118`, a `121` e a `154` sem emendá-las | emendas escritas; as frases da `154` ficam; etapa e *Andamento* são absorvidos pelos passos |
| A4, A5 | a `066` proíbe aviso disparado por convocar, e a `121` diz *sem e-mail nenhum* na publicação | emendas à `066` (cinco requisitos) e à `121` (quatro) |
| A7 | deduzir a falha da ausência do aviso criaria providência falsa, que nunca sumiria | a comunicação grava o que houve com o aviso (FR-11848) |
| A8 | orientação errada em convocação sem prazo não teria conserto | correção admitida quando a orientação muda, com emenda à `120` |
| A9 | aviso de resultado indeterminado cobrado sem ter como tratar | reenvio com justificativa, como na `066` (FR-11843) |
| A10 | o e-mail diria *envie documentos* a quem já enviou, e *nada a enviar* a quem só tem opcional | linhas próprias no contrato |
| A11, A14 | conferência da correção, e a frase obrigatória junto do campo | seguem a regra da `125`, emendada |
| A13 | data de prazo que ainda não começou, dentro da orientação | FR-11810 |
| A15 | quem só tem a permissão geral de avisos poderia interromper este | a porta é a de quem conduz a convocação, com teste (CA-C11) |
| A16 | a proteção do lote tiraria outra proteção da `211` | só a conclusão *não enviou, e devia* muda |
| A17, A25 | passos e precedência ambíguos | duas tabelas no data-model; vale a primeira linha |
| A18, A24 | proibições que o texto da comissão e o leitor de e-mail não permitem garantir | limitadas ao texto do sistema e às telas |
| A19, A22 | duas listas em publicação externa; correção do que nunca foi comunicado | regras por referência e por cadeia |
| A20, A21, A23 | rótulos, endereço do link em quatro caminhos, divergência com o Cronograma | contratos e tarefas |

## O que se confirmou no código

- `comunicar` e `gravar_publicacao` gravam sob a trava do Processo, e a unicidade por ela se sustenta.
- O ponto de salvamento já é usado do mesmo modo no despacho.
- O aviso da `066` comporta um por pessoa, texto congelado, endereço vazio e releitura antes de cada tentativa.
- A correção aceita prazo mantido.
- O Evento publicado tem local e início.

## Cobertura

| | Total | Com tarefa |
|---|---|---|
| Requisitos funcionais | 52 | 52 |
| Diretrizes de tela | 9 | 9 |
| Critérios de sucesso | 10 | 10 |
| Critérios de aceite | 28 | 28 |
| Cenários de ponta a ponta | 10 | 10 |

60 tarefas, 14 delas à espera da `211`. Nenhuma ambiguidade em aberto nem requisito duplicado.

## O que continua dependendo de fora

- **O merge da `211`**: 14 das tarefas trazem ◆. A leitura da resposta foi conferida na worktree dela, e pode mudar.
- **A `213`**: também emenda a FR-084 da `010` e acrescenta origens de aviso. Quem chegar depois ajusta a contagem e os `CHECK`.
- **A frente da operação de convocar**: a conferência pode mudar de forma. O conteúdo exigido aqui não depende dela.
- **Os modelos de Edital**: a `214` protege a pessoa do lote, mas **não** destrava o aceite de quem entregou em papel um documento
  configurado para o GPS. Isso é da correção do modelo.

## Conclusão

A spec está pronta para a sua aprovação. A Entrega A pode começar antes da `211`, menos uma tarefa. As Entregas B e C esperam por
ela.
