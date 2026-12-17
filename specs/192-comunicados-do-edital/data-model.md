# Data Model: Comunicados do Edital

App `comunicados`. Nenhuma coluna nova em tabela existente; nenhum estado novo de Edital ou Processo.

## RascunhoDeComunicado

`comunicados.RascunhoDeComunicado`. **Mutável**, fora de `TABELAS_APPEND_ONLY`. Não é dado normativo.

| Campo | Tipo | Nota |
|---|---|---|
| `id` | UUID | |
| `edital` | FK `Edital`, PROTECT | |
| `titulo` | texto ≤ 150 | pode estar vazio enquanto rascunho |
| `texto` | texto ≤ 6.000 (sem as pontas) | idem |
| `autoridade_id` | UUID, nulo | a `AutoridadeHabilitada` escolhida; conferida de novo na publicação |
| `alvo` | FK `Comunicado`, nula, PROTECT | o comunicado a substituir, quando é substituto |
| `motivo_do_sem_efeito` | texto ≤ 1.000 | obrigatório com `alvo` |
| `revisao` | inteiro ≥ 1 | incrementa a cada gravação (T-012) |
| `situacao` | `RASCUNHO` \| `DESCARTADO` | |
| `criado_por`, `criado_em` | texto, instante | |
| `alterado_por`, `alterado_em` | texto, instante | o que a lista mostra |
| `descartado_por`, `descartado_em` | texto, instante, nulos | |
| `publicado_como` | FK `Comunicado`, nula, PROTECT | o ato que o publicou |

**Constraints**

- `ck_rascunho_motivo`: `motivo_do_sem_efeito` não vazio ⇒ `alvo` não nulo. O substituto pode ficar sem
  motivo enquanto rascunho (FR-9418); a publicação o recusa com `motivo_invalido` (revisão de código, 16/12).
- `ck_rascunho_descarte`: `situacao = DESCARTADO` ⇔ `descartado_em` não nulo.

**Transições**

```text
RASCUNHO ──gravar (revisão+1)──▶ RASCUNHO
RASCUNHO ──desligar do alvo───▶ RASCUNHO sem alvo nem motivo   (FR-9458)
RASCUNHO ──descartar──────────▶ DESCARTADO    (final; não volta)
RASCUNHO ──publicar───────────▶ RASCUNHO com publicado_como   (sai das listas)
```

Um rascunho publicado não volta a ser editável: `publicado_como` não nulo recusa gravação. O
`DESCARTADO` e o publicado saem das listas, mas não da tabela.

O "Só tornar sem efeito" **não tem rascunho**: o ato nasce direto da prévia e da confirmação, com o
texto gerado (`contracts/atos.md`). O rascunho existe só para o que alguém escreve.

## Comunicado

`comunicados.Comunicado`. **Append-only** nas três camadas: `save`/`delete` recusam, gatilho e privilégio
ausente. Entra em `TABELAS_APPEND_ONLY` (o `M` vai a 87, medido de novo na implementação).

| Campo | Tipo | Nota |
|---|---|---|
| `id` | UUID | |
| `edital` | FK `Edital`, PROTECT | |
| `numero` | inteiro ≥ 1 | sequencial por Edital |
| `titulo` | texto ≤ 150 | o dado; o gerado, quando `so_sem_efeito` |
| `conteudo_publico` | bytes | JSON canônico; dele saem página e PDF |
| `conteudo_publico_hash` | sha256 hex | |
| `documento` | bytes | PDF/A |
| `documento_hash` | sha256 hex | |
| `publicado_por` | texto | a pessoa da operação; não aparece no portal (FR-9465) |
| `publicado_em` | instante | |
| `signatario_id`, `_nome`, `_cargo`, `_ato_de_nomeacao` | texto | congelados |
| `unidade_codigo`, `_sigla`, `_nome`, `_cabecalho`, `_local` | texto / JSON | congelados |
| `declaracao` | texto | o texto exato marcado (FR-9428) |
| `torna_sem_efeito` | FK `Comunicado`, nula, PROTECT | o alvo |
| `motivo_do_sem_efeito` | texto ≤ 1.000 | |
| `so_sem_efeito` | booleano | |
| `processo_encerrado` | booleano | `true` quando publicado com o Processo encerrado (G-1, FR-9432) |

**Constraints**

- `uq_comunicado_numero` (`edital`, `numero`).
- `ck_comunicado_numero`: `numero ≥ 1`.
- `uq_comunicado_torna_sem_efeito`: único onde `torna_sem_efeito` não é nulo (FR-9445).
- `ck_comunicado_motivo`: `torna_sem_efeito` não nulo ⇔ `motivo_do_sem_efeito` não vazio.
- `ck_comunicado_so_sem_efeito`: `so_sem_efeito` ⇒ `torna_sem_efeito` não nulo.
- `uq_comunicado_edital_id` (`edital_id`, `id`) e a FK composta
  `fk_comunicado_alvo_do_mesmo_edital` (`edital_id`, `torna_sem_efeito_id`) → (`edital_id`, `id`), por
  SQL (T-002).
- Índice (`edital`, `publicado_em`).

**No serviço, sob a trava** (sem constraint): o alvo não pode ter `so_sem_efeito`
(FR-9446).

## Conteúdo público canônico

O JSON gravado em `conteudo_publico`, de onde saem a página e o documento (determinístico):

```text
{
  "cabecalho": {
    "unidade": {cabecalho, local, sigla, nome},
    "edital": "Edital nº 28/2026 — …",
    "processo": "…",
    "numero": 3,
    "titulo": "Comunicado nº 3",
    "publicadoEm": "2026-08-24T10:42:00-03:00",
    "signatario": {nome, cargo, atoDeNomeacao}
  },
  "tituloDado": "Aula inaugural",
  "blocos": [{"paragrafo": "…"}, {"item": "…"}, …],
  "semEfeito": null | {"numero": 1, "titulo": "…", "publicadoEm": "…", "motivo": "…", "so": false},
  "caraterInformativo": "Este comunicado tem caráter exclusivamente informativo …"
}
```

O texto entra já partido em `blocos` (T-007): a página não repete a análise, e o que se lê é o que foi
assinado pelo resumo.

## Situação do comunicado (derivada, nunca gravada)

`comunicados.domain.situacao`:

| Situação | Quando |
|---|---|
| `PUBLICADO` | nenhum `Comunicado` aponta para ele em `torna_sem_efeito` |
| `SEM_EFEITO` | existe um; dele vêm número, data e motivo |

## Autorização

| Capacidade | Papel | Também |
|---|---|---|
| `comunicado:elaborar` | Elaborador | presidência da comissão do Processo, pelo vínculo |
| `comunicado:publicar` | Publicador | idem |

## Disponibilidade

`settings.COMUNICADOS_DO_EDITAL`: `true` por padrão; `false` por padrão em produção (T-011).
