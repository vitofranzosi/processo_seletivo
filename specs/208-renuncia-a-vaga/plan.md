# Implementation Plan: Renúncia à vaga pela área do candidato

**Branch**: `claude/gps-voluntary-vacancy-waiver-5d89a3` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/208-renuncia-a-vaga/spec.md`

## Summary

A desistência expressa passa a alcançar todas as listas do Perfil, pela porta de efeitos da ocupação. A pessoa convocada
renuncia pelo portal com o mecanismo de confirmação da `190`, num registro definitivo para ela. A comissão registra a
renúncia pelo desfecho que já existe, ou a torna sem efeito com motivo. Quem já aceitou entra no mesmo caminho até a
passagem ao setor. A próxima convocação continua sendo ato à parte.

## Technical Context

**Language/Version**: Python 3.13, Django (o monólito de sempre)

**Primary Dependencies**: nenhuma nova

**Storage**: PostgreSQL; duas tabelas append-only e duas colunas

**Testing**: pytest contra PostgreSQL (`make test-pg`); casos transacionais para trava, gatilho e concorrência; uma jornada no
navegador; o exemplar novo no lote do veraPDF

**Target Platform**: portal no celular (375 px) e no computador; gestão no computador

**Project Type**: aplicação web monolítica

**Performance Goals**: uma consulta a mais por recorte na condução e uma na página da convocação; nenhuma na lista de
inscrições nem na obsolescência das apurações

**Constraints**: CSP sem `unsafe-inline`; telas sem script; nada excluído; `ocupacao` sem conhecer `convocacao`

**Scale/Scope**: recortes de até 1.000 participantes (`SC-090` da `019`); renúncias em unidades por Edital

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Como esta feature o atende |
|---|---|
| I. Domínio | "Renúncia" é o ato da pessoa, e "desistência expressa" continua sendo o desfecho da comissão. A tabela de palavras da spec separa os dois. A `ocupacao` fala em alcance e exclusão, e não em renúncia. |
| II. Imutabilidade e temporalidade | Atos em tabelas append-only, por gatilho e privilégio. O aceite sucedido continua legível. O acervo não é relido pela regra nova. Nenhuma publicação muda. |
| III. Dados pessoais e auditoria | Sem motivo e sem texto livre da pessoa. Recibo sem CPF nem nome. Quem renuncia para de enviar documentos e não sai em pacote novo. Trilha com ator e instante, sem e-mail. |
| IV. Regras explícitas | Confirmação reforçada com consequência mostrada antes; tudo conferido de novo sob trava; idempotência; negativa por padrão. Nenhum prazo produz desfecho. |
| V. Simplicidade | Um mecanismo de confirmação para dois atos, um efeito com alcance em vez de N linhas, o desfecho existente em vez de um novo. |
| VI. Completude de jornada | O alcance entra antes da tela, para a tela não prometer o que o sistema não cumpre. Pessoa e comissão saem na mesma entrega. |

Resultado: passa, sem exceção a justificar. Reavaliado depois do desenho: continua passando. As pendências PN-1 a PN-7 são
institucionais e estão na spec.

## Project Structure

### Documentation (this feature)

```text
specs/208-renuncia-a-vaga/
├── spec.md
├── plan.md
├── research.md            # D-001 a D-021
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── comandos.md        # entradas, recusas e trilha
│   ├── telas.md           # rotas e textos
│   └── mensagens-e-comprovante.md
├── wireframes/
├── checklists/requirements.md
├── tasks.md
└── rastreabilidade.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── ocupacao/
│   ├── domain/nomes.py                       # alcance; `apuracao.py` não muda
│   ├── models.py + migration
│   └── application/{efeitos,selectors}.py    # a leitura dos efeitos
├── convocacao/
│   ├── models.py + migration                 # as duas tabelas e a coluna do desfecho
│   ├── domain/{nomes,renuncia}.py            # novo: renuncia.py, admissão e situação, puro
│   ├── application/
│   │   ├── renuncia.py                       # novo: renunciar e as leituras; o registro e a decisão sem efeito em registro_da_renuncia.py
│   │   └── {desfechar,convocar,comunicar,publicar,fluxo,selectors,documentos}.py
│   └── management/commands/inventariar_desistencias.py
├── identidade/
│   ├── models.py + migration                 # a finalidade
│   └── application/{confirmacao,mensagem}.py # novo: confirmacao.py, extraído da 190
├── inscricoes/
│   ├── application/{cancelamento,mensagem}.py
│   ├── domain/autenticidade.py
│   ├── infrastructure/comprovante_pdf.py
│   └── templates/inscricoes/mensagem/renuncia{,_sem_efeito}.{txt,html}
├── requerimentos/{domain/disponibilidade,application/preencher}.py
├── formalizacao/application/{conjunto,exportar,saida_da_pessoa}.py  # o último é novo
├── matriculas/application/{populacao,exportar}.py
├── avisos/application/{pendencias,destinatarios}.py                 # quem renunciou fica de fora
├── auditoria/selectors.py                    # os dois agregados na trilha do Edital
├── seguranca/papeis.py
├── portal/
│   ├── renuncia.py                           # novo: as telas
│   ├── {urls,views,desfecho,situacao,obrigacoes}.py
│   ├── templates/portal/{renunciar,renunciar_confirmar,renuncia,_renuncia_da_convocacao,convocacao}.html
│   └── static/portal/portal.css
└── interface/
    ├── {urls,views,conducao_da_convocacao,andamento,encerramento,cobertura,relatorio_do_edital,views_da_sequencia}.py
    └── templates/interface/{convocacao,_renuncia_registrar,_renuncia_sem_efeito,_desistencia_apos_aceite}.html
```

**Structure Decision**: a renúncia mora em `convocacao`, porque é sobre a chamada e quem lhe dá efeito é o desfecho. As telas
do portal ficam em módulo próprio, como as do cancelamento. Os nomes dos arquivos de `avisos` e dos templates se conferem ao
implementar.

## Entrega

Quatro PRs, nesta ordem. Cada um é utilizável sozinho.

| PR | Conteúdo | Histórias |
|---|---|---|
| 1 | O alcance entre as listas, a prévia dele na gestão e o inventário | US1 |
| 2 | A desistência depois do aceite, na gestão | US5 |
| 3 | A renúncia pelo portal, com comprovante e recibo; o registro; a decisão sem efeito | US2, US3, US4 |
| 4 | A renúncia de quem já aceitou, pelo portal | US6 |

A US2 não entra sem a US3 e a US4: uma renúncia que a comissão não vê, ou que ninguém pode corrigir, não é entregável.

## Complexity Tracking

Nenhuma violação a justificar.
