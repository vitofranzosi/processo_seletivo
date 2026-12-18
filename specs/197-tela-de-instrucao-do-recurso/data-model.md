# Data Model: Tela própria de instrução do recurso

**Feature**: [spec.md](spec.md) · **Data**: 2026-12-18

**Nenhuma entidade, coluna, migration ou tabela append-only nova.** O `M` da
preparação do banco (as tabelas append-only protegidas) não muda.

## O que a feature lê

| Entidade | Origem | Para quê |
|---|---|---|
| `Recurso` | `018` | protocolo, objeto atacado, inscrição, fundamentação (só a quem pode anexar documento) |
| `JuizoDeAdmissibilidade` | `018` | a situação da peça, e se ela está em curso. O motivo não é lido para a tela |
| `DecisaoRecurso` | `018` | se a peça teve desfecho. Espécie, motivação e efeito não são lidos para a tela |
| `AtoDeInstrucao` | `036` | o que já foi anexado: espécie, documento, razão, `instruido_por`, `instruido_em` |
| `DocumentoSubmetido` | `009` | os documentos da inscrição ainda não anexados, pelo nome (só a quem pode anexar documento) |
| `MembroComissao` | `011` | a presidência, para a base |

## O que a feature grava

| O quê | Quando | Como |
|---|---|---|
| `AtoDeInstrucao` | no envio | como hoje, pelo `instruir` da `036`, sem mudança |
| `RegistroAuditoria`, operação `RECURSO_INSTRUIR` | no envio | como hoje, um por ato |
| `RegistroAuditoria`, operação **`RECURSO_INSTRUCAO_LER`** (nova) | em cada abertura da tela de instrução de recurso em curso | `permission` = a base; `aggregate` = o recurso; `new_state=""`, `new_revision=None`; `reason` = escopo, sem conteúdo (R-005) |

A operação nova não é coluna nem tabela: é um valor novo no campo `operation`, com rótulo no mapa
de operações da interface.

## Estados derivados (nada persistido)

```text
em curso      = sem DecisaoRecurso  e  sem JuizoDeAdmissibilidade(admitido=False)
com desfecho  = o contrário  (o predicado `encerrado` da 036)

pode anexar documento = base da gestão  e  inscricao:consultar  e  em curso      (Q-INS-1 A, Q-INS-2 A)
parecer anexável      = em curso  e  nenhum ato PARECER  e  razao_sem_parecer(peca) == ""
documentos anexáveis  = documentos da inscrição − documentos já anexados   (se pode anexar documento)
```

A situação mostrada é a de `recursos/application/selectors.py::SITUACOES`: aguardando
admissibilidade, admitido aguardando julgamento, não admitido, julgado.
