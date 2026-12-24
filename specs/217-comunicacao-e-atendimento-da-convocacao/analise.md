# Análise de consistência: `217`, com a emenda da `214`

*23/12/2026. Spec, plano, tarefas e contratos entre si, com a Constituição e com o código. As correções já estão nos artefatos.*

## Resultado

| | `217` | `214`, com a emenda |
|---|---|---|
| Requisitos (FR, SC, UX) | 82 | 85 |
| Tarefas | 54 | 68 |
| Requisitos sem tarefa | 0 | 0 (a FR-11885 é cumprida pela `217`) |
| Tarefas sem requisito | só as de aprovação, base e fechamento | idem |
| Críticos em aberto | 0 | 0 |

## Achados

| # | Gravidade | Onde | O que estava errado | Correção |
|---|---|---|---|---|
| C1 | crítica | spec | faltava avaliar a LGPD, que a Constituição exige (Princípio III) | seção própria e FR-12067: quem vê o motivo do que faltou |
| I1 | alta | tarefas | o impeditivo novo pararia a demonstração, os cenários e a verificação dos seis modelos lançados, que só mudariam no PR 3 | T016 no PR 1; a verificação declara as respostas do derivado, como já declara a extração |
| I2 | alta | data-model, `214` e `217` | *Prazo vencido* vencia *Nada a fazer* e *Recebido*: no dia seguinte, a página diria que o prazo terminou a quem nada devia | a ordem foi refeita; P-14 e M-25 mudaram |
| I3 | alta | comandos | condicional não marcado era gravado como recebido, ao contrário da D-007 | só o marcado grava |
| I4 | alta | comandos | recusava *Pessoalmente* no ato de Edital sem declaração, que a `214` aceita como algo além do envio | só *nada a fazer* é recusado |
| I5 | alta | FR-12038 | mandava corrigir a convocação quando a **forma** mudava, e a correção não a muda (FR-12037) | corrigir só o local e o período; da forma, só avisar |
| U1 | média | D-008 | documento aproveitado da inscrição ficaria sem quem o conferisse na entrega pessoal | FR-12058 |
| U2 | média | contratos | início e fim do Evento seriam lidos como horário diário | FR-12075: manda conferir o horário, e não o inventa |
| U3 | média | FR-12072 | não dizia se o prazo aparece no e-mail de *nada a fazer* | aparece nos dados, e não no assunto |
| I6 | média | FR-11885 da `214` | proibia perguntar o tipo mesmo quando o Edital remete ao ato | ressalva acrescida |
| T1 | baixa | contratos | *"o GPS não o recebe"* foi lido como *"o e-mail não chega"* | *"não aparece nesta página"* |

## Constituição

| Princípio | Situação |
|---|---|
| II | A feature **corrige** uma falta: hoje a configuração e o documento podem divergir, e o princípio manda impedir a publicação |
| III | Conforme, depois do C1. Nenhuma permissão nova |
| IV | Conforme: regra no domínio, origem à vista antes do ato, autoria preservada |
| V | Um afrouxamento de restrição, justificado no plano |
| VI | Conforme: E2E-1 e E2E-3 |

## Contra o código

- **O PDF já afirma o envio pelo portal.** É por isso que o ato não muda a forma num Edital que não a declara (D-005).
- **O impeditivo de comunicar é o molde.** Mesmo lugar, mesma regra de só valer na publicação.
- **Uma restrição do banco muda** e uma nasce. Nenhuma tabela nova.
- **Quem lê a lista da chamada** foi levantado por busca, e a T041 percorre todos.

## O que a análise não provou

- **Tamanho do PR 1.** Toca elaboração, publicação, Retificação, convocação e portal. A D-014 explica por que não se parte.
- **Campos da etapa Perfis** perto do limite de envio: a medir na T024.
- **Compreensão por pessoas.** As leituras foram de agente de IA ([seção 6 do estudo](../../doc/estudo-proximo-passo-do-convocado-2026-12-23.md#6-validação)).
