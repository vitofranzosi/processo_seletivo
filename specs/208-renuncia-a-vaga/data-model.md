# Data Model: Renúncia à vaga pela área do candidato

Duas tabelas novas e uma coluna em `convocacao`, uma coluna em `ocupacao`, uma finalidade em `identidade`. Nenhuma linha
gravada muda.

## `convocacao.RenunciaAVaga` *(nova, append-only)*

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | chave |
| `protocolo` | texto, 12 | `REN-` + 8 hexadecimais; único |
| `inscricao` | FK `Inscricao`, `PROTECT` | a da pessoa titular; dela vêm Edital e Perfil |
| `chamada` | FK `Convocacao`, `PROTECT` | a convocação raiz da chamada mostrada na página |
| `alcancadas` | JSON | `[{convocacao, lista, estado}]`, como a página as mostrou; estado é `EM_ABERTO` ou `COM_INCLUSAO` |
| `identity_subject` | texto, 255 | quem confirmou |
| `confirmada_em` | instante | o do comando |
| `versao_vigente` | FK `VersaoConsolidada`, `PROTECT` | a norma do dia |
| `declaracao` | texto | a declaração confirmada, palavra por palavra (D-012) |
| `desafio_id` | UUID | referência simples: o desafio é descartável por rotina |

`CHECK` de declaração e protocolo não vazios. Índice em `(inscricao, confirmada_em)`. Sem motivo, e-mail, CPF ou nome.

## `convocacao.RenunciaSemEfeito` *(nova, append-only)*

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | chave |
| `renuncia` | um para um com `RenunciaAVaga`, `PROTECT` | uma decisão por renúncia |
| `hipotese` | texto, 24 | `NAO_RECONHECIDA`, `ERRO`, `DECISAO_ADMINISTRATIVA` |
| `motivo` | texto | `CHECK` não vazio |
| `decidida_por` | texto, 255 | o ator |
| `decidida_em` | instante | o do comando |

## `convocacao.DesfechoDaConvocacao.renuncia` *(coluna nova)*

FK para `RenunciaAVaga`, `PROTECT`, nula, `related_name="desfechos"`. `CHECK`: só `DESISTENCIA_EXPRESSA` a preenche. Uma
renúncia pode ter vários desfechos, um por convocação encerrada (D-007).

## `ocupacao.EfeitoDeOcupacao.alcance` *(coluna nova)*

Texto, 8: `RECORTE` (padrão, e o valor de toda linha existente) ou `PERFIL`. `CHECK` dos dois valores, e `CHECK` de que
`PERFIL` só acompanha `EXCLUSAO`. Índice em `(edital, perfil_id)` com condição `alcance = 'PERFIL'`.

`registrar_efeito` recebe `alcance` com padrão `RECORTE`. O mapa em `convocacao/domain/nomes.py`, ao lado de
`EFEITO_POR_DESFECHO`, diz que só `DESISTENCIA_EXPRESSA` grava `PERFIL`.

O alcance `PERFIL` vale em todas as listas e em todos os marcos do Perfil (D-003, D-004).

## `ocupacao.ApuracaoDeOcupacao.universo`

Sem chave nova. `efeitosLidos` passa a trazer também os ids dos efeitos `PERFIL` das outras listas que a apuração leu (D-006).

## `identidade.DesafioDeAcesso.Finalidade`

Valor novo `RENUNCIAR_A_VAGA`, com `alvo_id` na inscrição.

## A situação da renúncia *(derivada, nunca gravada)*

```text
sem efeito               há RenunciaSemEfeito
registrada               senão, há desfecho que a cita
encerrada sem registro   senão, o Processo está em estado final
à espera                 senão
```

**Válida** é a que não está sem efeito. Garantias do comando, sob trava (D-013):

- no máximo uma renúncia válida por inscrição;
- nenhuma decisão de tornar sem efeito depois de registrada;
- com renúncia à espera, nenhum outro desfecho, correção ou convocação da inscrição no Perfil.

## Transições

```mermaid
stateDiagram-v2
  [*] --> AEspera: a pessoa confirma
  AEspera --> Registrada: a comissão registra
  AEspera --> SemEfeito: a comissão decide, com motivo
  AEspera --> SemRegistro: o Processo se encerra
  SemEfeito --> [*]: a pessoa pode renunciar de novo
  Registrada --> [*]
  SemRegistro --> [*]
```

## Migrations e proteção

| App | Migration | O que faz |
|---|---|---|
| `ocupacao` | `0007_alcance_do_efeito` | a coluna, os `CHECK` e o índice |
| `convocacao` | `0009_renuncia_a_vaga` | as duas tabelas, a coluna do desfecho, o `CHECK` e os gatilhos, no molde da `0007` |
| `identidade` | `0007_renunciar_a_vaga` | o valor da finalidade |

Os números são os livres em 22/12/2026; conferir na `main` ao começar. Acrescentar coluna com padrão constante não
dispara os gatilhos das tabelas append-only.

`TABELAS_APPEND_ONLY` ganha as duas tabelas: hoje 89, passa a 91. Atualizam-se `tests/seguranca/test_homologacao_preservada.py`,
`tests/unit/convocacao/test_append_only.py`, `TRIGGERS_POR_APP` em `tests/migrations/test_migrations.py`, e a citação do número no
README, no `AGENTS.md` e em `doc/implantacao-em-producao-ubuntu.md`.
