# Data Model: Suspensão e retomada das inscrições

Os dois atos moram em `inscricoes` (T-001). Os nomes são os do código; os requisitos estão entre
parênteses.

## SuspensaoDasInscricoes

Append-only nas três camadas: o modelo (`save`/`delete` levantam `TypeError`), o gatilho de recusa de
`UPDATE`/`DELETE` e o privilégio ausente (`TABELAS_APPEND_ONLY`) (FR-9683).

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | chave |
| `edital` | FK `processos.Edital`, `PROTECT` | — |
| `numero` | inteiro positivo | por Edital, `max + 1` sob a trava do Processo; `UniqueConstraint(edital, numero)` (FR-9641) |
| `desde` | instante | o instante em que o recebimento parou = o da publicação do ato (FR-9601) |
| `motivo` | texto | 10 a 1.000 caracteres sem contar espaços nas pontas; sem CPF válido (FR-9603, FR-9684) |
| `inicio_publicado`, `termino_publicado` | instante, nulo | o período da versão vigente no instante do ato, para o documento e para a comparação da retomada (T-014) |
| `versao_vigente` | FK `VersaoConsolidada`, `PROTECT` | a versão sob a qual o ato foi praticado |
| `signatario_*` | texto | autoridade congelada (identificador, nome, cargo, ato de nomeação), por `contexto_do_ato` |
| `unidade_codigo`, `_sigla`, `_nome`, `_cabecalho`, `_local` | texto | unidade congelada, por `colunas_da_unidade` |
| `documento`, `documento_hash` | bytes, SHA-256 | o PDF/A composto e o resumo (FR-9640) |
| `rascunhos_alcancados`, `inscricoes_alcancadas`, `avisos_criados` | inteiros | o alcance gravado (FR-9605, FR-9682) |
| `publicado_por` | texto | `identity_subject` do Gestor |
| `publicado_em` | instante | = `desde` |

**Invariantes no banco**:

- `UniqueConstraint(edital, numero)`;
- gatilho `BEFORE INSERT`: recusa a suspensão de um Edital que já tem suspensão sem retomada (FR-9602, T-002);
- `CHECK (char_length(btrim(motivo)) BETWEEN 10 AND 1000)`.

## RetomadaDasInscricoes

Append-only nas três camadas.

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | chave |
| `suspensao` | `OneToOneField` `SuspensaoDasInscricoes`, `PROTECT` | **uma retomada por suspensão**, pelo banco (FR-9610). O número do documento é o da suspensão (FR-9641) |
| `desde` | instante | o instante em que o recebimento voltou |
| `termino_que_vale` | instante, nulo | o término da versão vigente no instante da retomada (FR-9611); nulo se o Evento não declara término |
| `retificacao_citada` | FK `publicacoes.Retificacao`, nula, `PROTECT` | a Retificação que mudou o período durante a suspensão (FR-9613, T-014) |
| `motivo`, `versao_vigente`, `signatario_*`, `unidade_*`, `documento`, `documento_hash`, `publicado_por`, `publicado_em` | — | como na suspensão (FR-9614) |
| `rascunhos_alcancados`, `avisos_criados` | inteiros | o alcance gravado (FR-9615) |

O Edital da retomada é o da suspensão: não há coluna `edital`, para não haver duas fontes.

## A suspensão aberta (derivada, nunca gravada)

`Suspensao(desde, numero)` — valor de domínio. É a suspensão do Edital **sem** retomada; no máximo uma
(FR-9602). Lida por `suspensao_aberta(edital_id)` e, em lote, por `suspensoes_abertas(edital_ids)` (T-004).

## Situação do período (derivada, nunca gravada)

`Periodo` em `inscricoes/domain/periodo.py`, com dois campos novos e um estado novo (T-003):

| Estado | Quando | `recebe` | conjunto fechado | admite cancelamento da titular |
|---|---|---|---|---|
| `futuro` | antes do início, sem suspensão aberta | não | não | não |
| `aberto` | entre início e término, sem suspensão aberta | sim | não | sim |
| **`suspenso`** | suspensão aberta e término vigente não passado | **não** | **não** | **sim** (FR-9634) |
| `encerrado` | término vigente passado, ou período declarado cancelado | não | sim | não |
| `nao-designado` | sem Evento designado | não | sim | não |

Campos novos: `suspensa_desde` (preenchido em `suspenso` e, pela `QE-2`, em `encerrado` quando o término
passou com a suspensão aberta) e `antes_da_abertura` (a suspensão nasceu antes do início publicado, FR-9672).

**Transições** (todas derivadas dos atos e do relógio, nenhuma gravada):

```text
futuro ──suspender──▶ suspenso (antes da abertura) ──retomar antes do início──▶ futuro
aberto ──suspender──▶ suspenso ──retomar──▶ aberto
suspenso ──término vigente passa──▶ encerrado (com suspensa_desde)
encerrado (com suspensa_desde) ──Retificação estende o término──▶ suspenso ──retomar──▶ aberto
qualquer ──cancelar o Edital──▶ (o desfecho do Edital vence nas superfícies; retomada recusada)
```

## Aviso (066), acréscimos

- `origem`: mais `SUSPENSAO` e `RETOMADA` (T-010).
- `ato_da_suspensao`: UUID nulo; preenchido se, e só se, a origem é uma das duas. Aponta para a suspensão
  ou para a retomada, por referência simples.
- Destinatários: rascunhos e, na suspensão, inscrições `SUBMETIDA` do Edital, um por `identity_subject`.

## Autorização

- Capacidade `inscricoes:suspender`, só no papel Gestor (T-007, `QE-1`).
- Fora do escopo do Edital: 404; dentro, sem a capacidade: 403.

## Disponibilidade

- Chave `SUSPENSAO_DAS_INSCRICOES`: `true` fora de produção, `false` em produção (FR-9692, T-011).
- A chave **só** esconde as ações. A régua do período, o portal, os documentos e o histórico não passam
  por ela (FR-9693).
