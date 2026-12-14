# Data Model: Vaga acrescida em Perfil com modalidades

Todas as tabelas novas são **append-only**: gatilho `reject_occupancy_mutation()` (ou o da convocação)
e privilégio ausente, entradas em `seguranca/papeis.py::TABELAS_APPEND_ONLY`. O `M` do `N de M` passa
de 78 para **81**.

## SequenciaDeConvocacao (ocupacao, nova)

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | |
| `edital` | FK Edital | PROTECT |
| `perfil_id` | UUID | identidade publicada |
| `posicoes` | JSON lista de texto | identidade da Modalidade; `""` é a linha geral; não vazia (aplicação) |
| `regra_de_fim` | `RECOMECA` \| `ENCERRA` | CHECK |
| `reversao` | texto | espécie da `016` transcrita, ou vazio; só vale se o Perfil publicado não declarar |
| `fundamento` | texto | obrigatório: o item do Edital |
| `convocacao_externa` | bool | FR-8626 |
| `substitui` | FK self, null | única sucessora por anterior (UNIQUE) |
| `motivo_da_substituicao` | texto | obrigatório quando `substitui` |
| `versao` | FK VersaoConsolidada | a vigente no registro |
| `registrado_por`, `registrado_em` | | |

Vigente: a do Perfil sem sucessora. Substituição preserva a identidade da Modalidade de toda posição
consumida (FR-8605).

## HistoriaExternaRegistrada (ocupacao, nova)

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | |
| `sequencia` | OneToOne SequenciaDeConvocacao | só para sequência com `convocacao_externa` |
| `fundamento` | texto | obrigatório |
| `registrado_por`, `registrado_em` | | |

## AcrescimoDeVagas (ocupacao, colunas novas)

| Campo | Tipo | Regra |
|---|---|---|
| `lote` | UUID, null | o mesmo em todas as linhas de um acréscimo ou desfazimento do Perfil |
| `posicoes` | JSON lista de inteiros, default `[]` | posições consumidas (acréscimo) ou devolvidas (desfazimento); `len == quantidade` quando há `lote` |
| `fato_em` | data, null | quando a vaga surgiu, se o acréscimo registra história externa |
| `sequencia` | FK SequenciaDeConvocacao, null | a vigente no ato |

Linhas da `097` têm `lote` nulo e `posicoes` vazio, e continuam lidas como antes.

## RegistroDeChamadaExterna (convocacao, nova)

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | |
| `convocacao` | OneToOne Convocacao | |
| `ato_em` | datetime | data do ato ou da publicação original; ≤ registro |
| `documento` | texto | documento comprobatório: onde se publicou, número, endereço |
| `registrado_por`, `registrado_em` | | o responsável e o instante do registro |

## ApuracaoDeOcupacao.universo (chave nova)

`acrescimosDaAmplaLidos`: ids dos acréscimos da linha geral que a apuração **reservada** leu para a
concomitância. Ausente nas anteriores.

## Estados e contas (puras, `ocupacao/domain/sequencia.py`)

- `consumidas(registros)` = ∪ posições dos acréscimos − ∪ posições dos desfazimentos.
- `proximas(consumidas, n, comprimento, regra)` = as `n` menores posições livres; `ENCERRA` limita a
  `comprimento`.
- `recorte_da_posicao(k)` = `posicoes[(k−1) mod comprimento]`.
- `devolvidas(lote, quantidade)` = as maiores posições do lote ainda não devolvidas.
- `conflitos(antes, depois, chamadas)` = quem entra nos titulares de um recorte e tem chamada pendente
  ou confirmada noutro.
