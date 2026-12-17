# Data Model: CPF coincidente em todo Edital, sem configuração

Nenhuma entidade nova. Uma fica sem leitor, e o estado derivado do caso fica mais curto.

## Fica sem leitor

### RegraDeCpfCoincidente

Nada a lê desde a `193` (T-002). As linhas ficam, pelo "nada é excluído" do AGENTS.md; as duas
chaves para `EventoCronograma` passam a `SET_NULL` (`coincidencias/0003`), para o Evento que um
rascunho apontou poder sair do Cronograma. Nas versões publicadas a regra está no snapshot, que
não muda.

## Muda de significado, sem mudar de esquema

### Snapshot (`coincidentCpfRule`)

Toda versão publicada a partir desta entrega grava `null`. Nas versões antigas, a regra continua no
conteúdo, como texto histórico: nenhum leitor a consulta (T-001).

### SolicitacaoDeEvidencia.evento_id_publicado

Nas solicitações novas, o `id` do Evento designado das inscrições (`isRegistrationPeriod`). Em
nenhuma é lido para o prazo: o prazo é o fim do período da versão vigente (T-005).

### EliminacaoDeEvidencia

Fica, com as eliminações já feitas. Não recebe linha nova: o comando que a escrevia sai (T-009).

## Estado derivado do caso

```text
DETECTADO → AGUARDANDO_EVIDENCIA → EM_ANALISE → DECIDIDO
                                                   │  ▲
                        pedido de revisão registrado│  │decisão sucessora
                                                   ▼  │
                                                EM_REVISAO
qualquer estado → DISSOLVIDO (menos de duas identidades, 190)
DECIDIDO → EM_ANALISE (nova inscrição com o mesmo CPF: a decisão deixa de cobrir o universo)
```

- `AGUARDANDO_EVIDENCIA` só com o período de inscrições aberto e identidade sem documento.
- `DECIDIDO` e `DISSOLVIDO` são os encerrados: não são trabalho e não pendem.
- `DEFINITIVO` sai (T-006).

## Aferição da participação

`AfericaoDaParticipacao` ganha `periodo_encerrado: bool`. A assinatura da aferição não muda: o
período não altera quais inscrições são efetivas, só se o recorte pode ser consumido.
