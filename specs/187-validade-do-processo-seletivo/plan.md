# Implementation Plan: Validade do processo seletivo

**Branch**: `claude/gps-audit-validity-process-7052e1` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/187-validade-do-processo-seletivo/spec.md`

## Summary

A regra de validade é uma coluna JSON do Edital. Ela sai na raiz do conteúdo publicado como
`validity`, no degrau 29, e o acervo se lê `null`. Uma única função de redação produz a cláusula para
o PDF, nas duas apresentações, e para a prévia da composição.

O início e a prorrogação são duas tabelas append-only novas, no app `divulgacao`:

- o **início** cita a publicação definitiva, ou um ato externo por referência;
- a **prorrogação** é ato publicado, com Autoridade Signatária e documento PDF/A, no molde da
  publicação de convocados da `149`.

A condição da validade é derivada a cada leitura por um selector só. Esse selector alimenta:

- a conferência de provimento, em quatro funções, sob a trava do Processo;
- a Retificação, que recusa o que encurta depois do início;
- o Centro, o Andamento, o encerramento do Processo e o portal.

**Dois incrementos**, cada um demonstrável:

- **A — a regra publicada**: coluna, composição, prévia, PDF, Revisão, elevação, mutabilidade,
  Retificação (campos e nascimento), reaproveitamento, importação, assistente, e as linhas de leitura
  no Centro e no portal.
- **B — os atos e o efeito**: os registros, a conferência de provimento, a prorrogação com documento,
  a Retificação depois do início e as superfícies de operação.

As decisões técnicas estão em [research.md](research.md) (`T-001` a `T-016`). O modelo está em
[data-model.md](data-model.md), os atos e as telas em [contracts/](contracts/), e o roteiro em
[quickstart.md](quickstart.md).

## Incremento C — a validade nas superfícies de gestão (ampliação de 15/12)

O encaminhamento do usuário de 15/12 (D-012) leva a validade às superfícies que a gestão usa em
escala. Nada de modelo novo, migration nova nem tabela nova: tudo é leitura derivada. As decisões
técnicas estão em [research.md](research.md) (`T-017` a `T-023`); as tarefas, na fase 10 de
[tasks.md](tasks.md).

- **Uma leitura em lote** (`leituras_em_lote`, em `divulgacao/application/validade.py`), quatro
  consultas fixas, que entrega cada Edital à mesma `conta.condicao`. A Lista, a Agenda e a vitrine a
  usam; o relatório do Edital lê pela leitura de um Edital, que passa a respeitar o instante
  (FR-8957).
- **As frases curtas** moram com as da 187 (`frase_da_lista`), e o filtro tem as condições como
  constantes do mesmo módulo.
- **Os defeitos** (FR-8953, FR-8957, FR-8961) e os requisitos abertos (FR-8950, FR-8952) vêm antes
  das ampliações.
- **Um PR só**, o #604: a 187 ainda não está na `main`, e entregar a validade sem os instrumentos de
  gestão seria a fragmentação que o encaminhamento recusa. Um commit por superfície mantém a revisão
  legível.

## Technical Context

**Language/Version**: Python 3.13, Django 5.2

**Primary Dependencies**: as do projeto; nenhuma nova. A aritmética de meses usa `calendar`, da
biblioteca padrão (T-013).

**Storage**: PostgreSQL.

- Uma coluna em `processos_edital` (`validade`, JSON anulável; migration `processos/0006`).
- Duas tabelas append-only em `divulgacao`, com gatilho e privilégio. O `M` vai de 83 a 85.
- Uma chave nova na raiz do conteúdo canônico (degrau 29).

**Testing**: pytest contra PostgreSQL, no banco `ps_187`.

- **Unidade**: contas de calendário, condição, cláusula e conferência da Retificação.
- **Integração**: atos, recusas, concorrência e append-only.
- **Contrato**: elevação do degrau 29 e mutabilidade.
- **Interface**: composição, Centro, registros e portal.

**Target Platform**: o monólito: gestão em `/gestao/`, portal público.

**Project Type**: aplicação web, backend com templates.

**Performance Goals**: no máximo três consultas a mais por Edital lido nas telas (T-011), e nenhuma
leitura por Edital na lista de Processos (T-012).

**Constraints**:

- CSP sem inline;
- folha comum da gestão em arquivo;
- guardiões de vocabulário e de classe sem regra;
- datas civis na zona institucional;
- nenhum dado pessoal novo.

**Scale/Scope**: um registro de início e no máximo poucas prorrogações por Edital.

## Constitution Check

| Princípio | Como o plano o atende | Situação |
|---|---|---|
| **I. Linguagem ubíqua** | "Validade", "início da validade", "prorrogação da validade" e "condição" são termos novos e distintos de vigência normativa, cronograma, encerramento e cancelamento. A prorrogação das inscrições guarda o seu nome (UX-1106) | ✅ |
| **II. Integridade e temporalidade** | Fonte única da regra, no conteúdo publicado. A cláusula do PDF deriva dela, e a prévia é a mesma função. O acervo eleva a `null` sem invenção. Os fatos são append-only com a versão citada. A data é civil na zona institucional, e o instante do ato decide | ✅ |
| **III. Segurança e auditoria** | Os atos passam por `comando_de_comissao` (nega por padrão, trava, idempotência). A trilha tem ator, motivo, antes e depois. A prorrogação registra a Autoridade Signatária. Nenhum dado pessoal novo | ✅ |
| **IV. Regras explícitas e concorrência** | A recusa é no domínio, sob a trava do Processo. A condição é derivada e não estado, sem máquina nova (D-003). O valor derivado (a sugestão do início) é mostrado com a origem antes do ato. A prorrogação mostra o alcance (novo término, restantes) antes da confirmação | ✅ |
| **V. Simplicidade e rastreabilidade** | Sem dependência, sem agendador, sem módulo autônomo. Duas tabelas pequenas, uma coluna, um selector. A rastreabilidade FR → teste vai em `rastreabilidade.md` na implementação | ✅ |
| **VI. Jornada demonstrável** | A composição, o registro do início, a prorrogação, a recusa e as telas são todos de interface (quickstart) | ✅ |

**Princípio II e o texto complementar (analyze, C1).** Um texto complementar que contradiga a regra gera
advertência, e não impedimento (FR-8908). Impedir exigiria interpretar o texto, o que o usuário vetou em
15/12/2026. A conformidade se sustenta assim: o efeito operacional e a cláusula do documento derivam
**só** da regra estruturada, e a advertência põe a contradição diante de quem confere antes da
publicação.

**Restrições do domínio**: o Cronograma não muda; a Retificação não reescreve a publicação; o
cancelamento continua ato próprio; o PDF deriva do dado estruturado.

**Re-check depois do desenho: sem violação.** Duas correções na spec, feitas no plano, ambas
documentadas nela:

- a FR-8911: o ato externo é referência, sem upload (T-007);
- a FR-8926: a trava que serializa é a do Processo (T-008).

## Project Structure

```text
specs/187-validade-do-processo-seletivo/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/atos.md, contracts/tela.md
├── checklists/requirements.md
├── rastreabilidade.md          # na implementação
└── tasks.md

backend/processo_seletivo/
├── processos/models.py + migrations/0006_validade.py        # coluna
├── editais/application/validade.py                          # gravar a regra (elaboração)
├── editais/domain/validade.py                               # forma e normalização da regra
├── editais/domain/{validation,mutabilidade,secoes,reaproveitamento}.py
├── editais/application/reaproveitamento.py
├── editais/importacao/{recursos/esquema.json,traducao.py,NUCLEO.md}
├── publicacoes/application/publish_edital.py                # snapshot
├── publicacoes/application/retificacoes.py                  # T-009
├── publicacoes/domain/elevacao.py; shared/canonical.py      # degrau 29
├── publicacoes/infrastructure/{pdf,apresentacao}.py         # cláusula
├── divulgacao/domain/validade.py                            # calendário, condição (puro)
├── divulgacao/application/validade.py                       # selector, conferência, atos
├── divulgacao/infrastructure/validade.py                    # documento da prorrogação
├── divulgacao/models.py + migrations/00NN_validade.py       # duas tabelas + gatilhos
├── convocacao/application/{convocar,externa}.py             # conferência de provimento
├── ocupacao/application/{acrescimo,acrescimo_do_perfil}.py  # idem
├── seguranca/papeis.py                                      # 85 tabelas
├── duvidas/domain/{cobertura,fontes}.py
├── interface/{forms,views,urls,revisao,retificacao,centro_do_edital,andamento,encerramento}.py
├── interface/templates/interface/{compor_conteudo,centro_do_edital,inicio_da_validade,
│   prorrogacao_da_validade,processo_confirmar}.html
├── interface/static/interface/…                             # folha
└── portal/{views,urls}.py + templates/portal/{_periodo,_documentos_do_edital}.html

backend/tests/
├── unit/divulgacao/test_validade_calendario.py
├── unit/editais/test_clausula_da_validade.py
├── contract/test_elevacao_degrau_29.py
├── integration/divulgacao/test_inicio_e_prorrogacao.py
├── integration/convocacao/test_provimento_e_validade.py
├── integration/publicacoes/test_retificacao_da_validade.py
├── interface/test_compor_validade.py
└── interface/test_validade_na_operacao.py
```

**Structure Decision**: o monólito, nos apps donos de cada fato. A regra mora na elaboração e na
publicação (`editais`, `publicacoes`); os fatos da validade, junto das publicações de resultado que
eles citam (`divulgacao`); as conferências, nos atos que protegem.

## Complexity Tracking

| Violação | Por que é necessária | Alternativa mais simples recusada porque |
|---|---|---|
| Duas tabelas, e não uma com natureza | O início e a prorrogação não compartilham colunas obrigatórias nem constraints | Uma tabela teria metade das colunas nula e constraints condicionais |
| Nascimento de objeto na raiz da Retificação (T-016) | A História 6 (legados) exige acrescentar a regra a Edital publicado | Sem ele, os Editais de bolsista em validade ficariam sem caminho, e é a decisão do usuário |
