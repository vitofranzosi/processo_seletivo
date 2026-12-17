# Contrato: a porta da participação e o envio do documento

## Porta da participação (`coincidencias.application.participacao`)

`exigir_estavel(afericao, operacao=...)` recusa, nesta ordem:

| Condição | Código | Status | Frase |
|---|---|---|---|
| Período de inscrições `FUTURO` ou `ABERTO` | `periodo_de_inscricoes_aberto` | 409 | "A operação {operacao} aguarda o fim do período de inscrições." |
| Caso pendente no recorte | `coincidencia_de_cpf_pendente` | 409 | a de hoje, com a quantidade e o caminho para a fila |

- Edital sem período designado não é recusado pela primeira linha.
- Caso pendente: sem decisão vigente que cubra o universo, ou com pedido de revisão registrado
  depois dela. Decidido e dissolvido não pendem.
- A leitura do andamento (`interface/andamento.py`) trata os dois códigos como espera; só o segundo
  leva à fila.

## Envio do documento (`coincidencias.application.evidencias.enviar`)

| Situação | Resultado |
|---|---|
| Período `ABERTO`, solicitação própria, caso vigente | aceita (ou devolve a folha vigente, se o arquivo é o mesmo) |
| Período `ENCERRADO` (término ou Evento cancelado) | `evidence_period_closed`, 409 |
| Caso dissolvido | `case_dissolved`, 409 |
| Solicitação de outra identidade | `not_found`, 404 |

`prazo_da_solicitacao` devolve o fim do período da versão vigente, ou `None` se o Evento não tem
término.

## Complementação (`coincidencias.application.instrucao.solicitar_complementacao`)

Recusa com `evidence_period_closed`, 409, fora do período `ABERTO`.

## Comando `abrir_casos_de_cpf_coincidente`

```text
manage.py abrir_casos_de_cpf_coincidente --banco <nome do banco conectado> [--dry-run]
```

Imprime `Casos de CPF coincidente: N abertos, M já existiam.` (`--dry-run`: `N a abrir`). Recusa se
`--banco` não for o conectado. Idempotente.
