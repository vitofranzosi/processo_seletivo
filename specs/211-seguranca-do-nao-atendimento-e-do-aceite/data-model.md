# Data Model: Segurança do não atendimento e do aceite

**Nenhuma tabela, coluna ou migration.** Tudo é derivado de registros que já existem.

## Situação da resposta

Função pura de uma convocação vigente sem desfecho.

| Entrada | De onde vem |
|---|---|
| itens pedidos na chamada, com apresentações, conferências e a condição | `LeituraDocumental` da raiz da chamada |
| a lista está completa diante da versão citada? | a condição da FR-4401 |
| o Edital pede requerimento na convocação? | o momento declarado na versão da raiz |
| requerimento vigente: status | `RequerimentoDeMatricula`, o que ninguém sucedeu |
| envios do requerimento: instantes | todos os `ENVIADO` da inscrição, sucedidos ou não |
| instante em que a chamada foi praticada | `criado_em` da raiz |

Avaliada nesta ordem; a primeira que vale decide:

| # | Situação | Condição |
|---|---|---|
| 1 | `ENVIOU` | algum item com apresentação própria nesta chamada, **ou** algum envio do requerimento igual ou posterior ao da chamada, ainda que sucedido |
| 2 | `NA_COMISSAO` | algum item com documento aproveitado e sem conferência |
| 3 | `INDETERMINADA` | a lista está incompleta |
| 4 | `SEM_RESPOSTA` | algum obrigatório sem condição *a apresentar*; ou algum obrigatório *pendente*; ou requerimento pedido na convocação e não enviado |
| 5 | `NA_COMISSAO` | algum obrigatório condicional *a apresentar*, ou "não se aplica" sem condição publicada |
| 6 | `ATENDIDA` | há ao menos uma exigência obrigatória, e nenhuma em aberto |
| 7 | `SEM_EXIGENCIA` | nenhuma das anteriores |

| Situação | Lote | Não atendimento individual |
|---|---|---|
| `SEM_RESPOSTA` | entra | cabe |
| `ENVIOU`, `NA_COMISSAO`, `ATENDIDA` | fora | recusado |
| `INDETERMINADA`, `SEM_EXIGENCIA` | fora | cabe, com a declaração dos outros canais |

**`ENVIOU` vem antes de tudo**: quem enviou algo respondeu, esteja a lista completa ou não.

**A natureza do caso**, na chamada vencida em `ENVIOU`: *entrega incompleta*, com obrigatório a apresentar
ou requerimento pedido e não enviado; *documentação desconforme*, com obrigatório pendente. Podem coexistir.

## Onde cada convocação vencida aparece

Partição da SC-5303. A primeira linha que vale fica com a convocação.

| # | Condição | Providência |
|---|---|---|
| 1 | renúncia à espera | Registrar a renúncia |
| 2 | documento recebido ou reenviado, sem conferência | Conferir os documentos |
| 3 | obrigatórios atendidos e requerimento exigido enviado, com documento obrigatório pedido ou o requerimento enviado nesta chamada | Registrar o desfecho das prontas |
| 4 | `SEM_RESPOSTA` | Registrar o não atendimento |
| 5 | o resto | Decidir, uma a uma |

As linhas são disjuntas por construção: quem tem documento à espera de conferência está em `ENVIOU` ou em
`NA_COMISSAO`, e nunca em `SEM_RESPOSTA`. Por isso a contagem da providência do não atendimento é, sempre,
a do lote.

## O que a trilha do ato ganha

No registro de auditoria do desfecho, que já existe:

| Ato | Acréscimo |
|---|---|
| não atendimento em lote | a situação `SEM_RESPOSTA` e o que era devido |
| não atendimento individual e indeferimento | a situação, e a declaração dos outros canais quando houver |
| aceite e regularização, com requerimento exigido | o identificador do requerimento lido |

Identificadores e estados; nunca nome de arquivo nem dado pessoal.
