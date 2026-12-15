# Data Model: Cancelamento da inscrição pela titular

## Inscricao (existente, `inscricoes`)

| Mudança | Antes | Depois |
|---|---|---|
| `Status` | `RASCUNHO`, `SUBMETIDA` | + `CANCELADA` (FR-9204) |
| `uq_inscricao_identidade_edital_perfil` | em qualquer estado | em todo estado **exceto** `CANCELADA` (FR-9208) |
| `ck_inscricao_submetida_completa` | `SUBMETIDA` exige instante, versão aceita, declarações e protocolo | `SUBMETIDA` **ou** `CANCELADA` exigem o mesmo |
| `ck_inscricao_submetida_com_cpf` | `RASCUNHO` ou CPF de 11 dígitos | sem mudança (vale para a cancelada) |
| `Inscricao.save()` | recusa se a linha está `SUBMETIDA` | recusa se está `SUBMETIDA` ou `CANCELADA` |

**Transições**

```text
RASCUNHO ──envio──▶ SUBMETIDA ──cancelamento da titular (dentro do período)──▶ CANCELADA (terminal)
```

### Gatilho `inscricao_enviada_imutavel` (refeito)

- Dispara `BEFORE UPDATE OR DELETE` quando `OLD.status IN ('SUBMETIDA', 'CANCELADA')`.
- Admite **uma** forma: `UPDATE` de `SUBMETIDA` para `CANCELADA` em que `NEW` é igual a `OLD` salvo
  `status = 'CANCELADA'` e `revision = OLD.revision + 1`, **e** existe ato de cancelamento para a
  Inscrição. Qualquer outra coisa é recusada (FR-9206).

### Gatilho `documento_da_enviada_imutavel` (refeito)

- A Inscrição-mãe `SUBMETIDA` **ou** `CANCELADA` recusa `INSERT`, `UPDATE` e `DELETE` de documento.

## CancelamentoDaInscricao (novo, `inscricoes`, append-only)

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | — |
| `inscricao` | 1:1 → `Inscricao`, `PROTECT` | um ato por Inscrição (FR-9205) |
| `identity_subject` | texto | a titular; igual ao `identity_subject` da Inscrição |
| `cancelada_em` | instante | o do servidor, no ato |
| `versao_vigente` | → `VersaoConsolidada`, `PROTECT` | a versão do Edital vigente no ato |
| `motivo` | texto, lista fechada | `PERFIL_ERRADO`, `CORRIGIR_DADOS`, `DESISTENCIA`, `NAO_INFORMADO` (FR-9216) |
| `desafio_id` | UUID | o desafio que autorizou (sem chave: o desafio é descartável, FR-033 da `010`) |

Append-only em três camadas, como as demais: o modelo recusa `save` de linha existente e `delete`;
gatilho `BEFORE UPDATE OR DELETE` sempre recusa; e a tabela entra em `TABELAS_APPEND_ONLY`
(o total do provisionamento sobe de 83 para **84**).

## DesafioDeAcesso (existente, `identidade`)

| Mudança | Regra |
|---|---|
| `Finalidade.CANCELAR_INSCRICAO` | finalidade nova; não vale como nenhuma outra (FR-9212) |
| `alvo_id` (UUID, anulável) | a Inscrição-alvo do código de cancelamento; a validação filtra por ele (D-013) |

## CasoDeCpfCoincidente (existente, `coincidencias`)

Sem mudança de esquema. O estado `DISSOLVIDO` é **derivado**: o universo vigente — inscrições
`SUBMETIDA` com o CPF do caso no Edital — tem menos de duas identidades (FR-9226, D-012).

## Trilha

`record_event` com a operação `CANCELAR`, estado anterior `SUBMETIDA` e posterior `CANCELADA`
(FR-9207).
