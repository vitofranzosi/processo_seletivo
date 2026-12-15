# Data model — Validade do processo seletivo

## Regra de validade (normativa)

**Elaboração**: `processos.Edital.validade`, JSON anulável (migration `processos/0006`).
**Publicação**: `validity`, na raiz do conteúdo canônico, sempre presente (degrau 29).

| Campo | Valores | Regra |
|---|---|---|
| `anchor` | `FINAL_RESULT`, `FINAL_RESULT_HOMOLOGATION` | obrigatório |
| `duration.amount` | inteiro | 1–120 em `MONTHS`; 1–10 em `YEARS` |
| `duration.unit` | `MONTHS`, `YEARS` | obrigatório |
| `extension` | `NONE`, `ONCE`, `UNSPECIFIED_TIMES` | obrigatório |

`null` é "não estruturada". O acervo se eleva a `null` (FR-8903).

**Mutabilidade** (`editais/domain/mutabilidade.py`):

- `(RAIZ, "validity/anchor")`, `(RAIZ, "validity/duration/amount")`, `(RAIZ, "validity/duration/unit")`
  e `(RAIZ, "validity/extension")` são retificáveis. A conferência de domínio da T-009 vale para eles.
- `PODE_PASSAR_A_EXISTIR[(RAIZ, "validity")]` é verdadeiro (FR-8940).

## Registro do início da validade

`divulgacao.InicioDaValidade`, append-only (`save` e `delete` recusados, gatilho e privilégio ausente).

| Campo | Tipo | Nota |
|---|---|---|
| `id` | UUID | |
| `edital` | FK `processos.Edital`, PROTECT | |
| `versao` | FK `publicacoes.VersaoConsolidada`, PROTECT | a regra citada |
| `fundamento` | `PUBLICACAO` \| `ATO_EXTERNO` | |
| `publicacao` | FK `divulgacao.PublicacaoResultado`, PROTECT, nula | obrigatória se `PUBLICACAO` |
| `ato_externo_identificacao` | texto | obrigatório se `ATO_EXTERNO` |
| `ato_externo_referencia` | texto | idem |
| `data_do_inicio` | data | o fato, na zona institucional |
| `anterior` | FK self, PROTECT, nula | a correção aponta a corrigida |
| `motivo` | texto | obrigatório na correção |
| `registrado_por` | texto | sujeito do ator |
| `registrado_em` | instante | `ctx.now` |

**Constraints**

- `uq_inicio_da_validade_raiz`: uma raiz por Edital (`anterior IS NULL`).
- `uq_inicio_da_validade_sucessora`: no máximo uma sucessora por `anterior`.
- `ck_inicio_da_validade_fundamento`: `PUBLICACAO` ⇒ `publicacao` não nula; `ATO_EXTERNO` ⇒
  identificação e referência não vazias.

O **vigente** é o registro sem sucessora.

## Prorrogação da validade

`divulgacao.ProrrogacaoDaValidade`, append-only, com as mesmas três camadas.

| Campo | Tipo | Nota |
|---|---|---|
| `id` | UUID | |
| `edital` | FK, PROTECT | |
| `numero` | inteiro positivo | 1, 2…, sequencial por Edital |
| `inicio` | FK `InicioDaValidade`, PROTECT | o início vigente no ato |
| `versao` | FK `VersaoConsolidada`, PROTECT | a regra que autoriza |
| `termino_anterior` | data | |
| `termino_novo` | data | |
| `motivo` | texto, não vazio | |
| `publicado_por` | texto | |
| `publicado_em` | instante | |
| `signatario_*` | 4 colunas de texto | `id`, nome, cargo, ato de nomeação |
| `unidade_*` | 5 colunas de texto | cabeçalho do documento |
| `documento` | bytes | PDF/A |
| `documento_hash` | sha256 hex | |

**Constraints**: `uq_prorrogacao_da_validade_numero` (`edital`, `numero`).

## Condição da validade (derivada, nunca gravada)

`divulgacao.domain.validade.Situacao`:

| Campo | Significado |
|---|---|
| `condicao` | `NAO_ESTRUTURADA`, `AGUARDANDO_RESULTADO`, `INICIO_PENDENTE`, `VIGENTE`, `EXPIRADA` |
| `regra` | o objeto da regra vigente, ou `None` |
| `inicio` | a data, ou `None` |
| `registro_do_inicio` | o registro vigente, ou `None` |
| `termino` | a data, ou `None` |
| `fim` | o último instante do término, na zona institucional |
| `prorrogacoes` | tupla dos atos |
| `restantes` | inteiro, ou `None` quando indeterminável (`UNSPECIFIED_TIMES`) |
| `limite_potencial` | o término com as restantes determináveis, ou `None` |
| `dias_restantes` | inteiro, ou `None` |
| `proxima_do_fim` | `dias_restantes ≤ 60` |

**Como a condição se decide** (FR-8917):

1. sem regra → `NAO_ESTRUTURADA`;
2. com regra, sem início:
   - existe definitiva no Edital → `INICIO_PENDENTE`;
   - não existe → `AGUARDANDO_RESULTADO`;
3. com início: `agora > fim` → `EXPIRADA`; caso contrário, `VIGENTE`.

**Cálculo** (FR-8918, FR-8919):

- `termino = somar_meses(inicio, meses × (1 + n))`, em que `meses = amount × (12 se YEARS)` e `n` é o
  número de prorrogações;
- `fim = datetime.combine(termino, time.max, ZONA)`.

**Edital cancelado**: a condição não se aplica. O selector devolve `None`, e as telas mostram o
cancelamento.

## Atos de provimento e de continuidade

Nenhum dado novo. A classificação é a da FR-8921 e da FR-8925, aplicada nos pontos da T-008.
