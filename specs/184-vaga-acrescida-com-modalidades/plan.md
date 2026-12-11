# Implementation Plan: Vaga acrescida em Perfil com modalidades, pela sequência de convocação

**Branch**: `claude/friendly-goldwasser-87da16` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/184-vaga-acrescida-com-modalidades/spec.md`

## Summary

A sequência de convocação entra como **tabela append-only da ocupação**, transcrita pela comissão com o
item do Edital. O acréscimo num Perfil com Modalidade vira um **lote**: uma vaga acrescida da `097` por
recorte destinado, cada uma com as posições que consumiu, sempre as menores livres. A apuração não ganha
conta nova; a concorrência concomitante passa a somar as vagas acrescidas da ampla, que hoje ignora. O
desfazimento cita o lote e devolve as posições dele. A D-007 vira uma recusa nomeada — o ato que faria
titular de um recorte quem já tem chamada noutro —, e a D-009 vira uma frase: o avanço à posição seguinte
não é executado. A chamada feita fora do GPS passa pela `convocar` de sempre, com um registro
complementar da data original e do documento.

A sequência **publicada** no Edital (US6) é o **incremento B** (`T-013`): o alcance medido é o da `016`
inteira, e ela só acrescenta uma fonte à pergunta que o incremento A já responde.

As decisões técnicas estão em [research.md](research.md) (`T-001` a `T-014`, e as quatro conferências
pedidas); o modelo, em [data-model.md](data-model.md); os atos e a tela, em [contracts/](contracts/); o
roteiro, em [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Python 3.13, Django 5.2

**Primary Dependencies**: as do projeto; nenhuma nova

**Storage**: PostgreSQL — três tabelas append-only novas (`ocupacao_sequenciadeconvocacao`,
`ocupacao_historiaexternaregistrada`, `convocacao_registrodechamadaexterna`), quatro colunas em
`ocupacao_acrescimodevagas` (`AddField`, sem `UPDATE` de linha) e uma chave nova no `universo` da
apuração

**Testing**: pytest contra PostgreSQL, banco `ps184`; unidade para as contas puras, integração para os
atos, interface para as telas

**Target Platform**: o monólito, gestão em `/gestao/`

**Project Type**: aplicação web, backend com templates

**Performance Goals**: SC-3005 — custo por recorte do Perfil, constante em acréscimos, posições e pessoas

**Constraints**: CSP sem inline; a seta `convocacao → ocupacao` (a ocupação recebe as chamadas por
argumento); vocabulário da ocupação (`UX-034`); D-007 e D-009 permanecem pendentes

**Scale/Scope**: Perfis com até ~6 linhas no quadro e sequências de até ~50 posições

## Constitution Check

| Princípio | Como o plano o atende | Situação |
|---|---|---|
| **I. Linguagem ubíqua** | "Sequência de convocação", "lote", "chamada externa" são termos novos e distintos de Vaga publicada e de movimento de vaga | ✅ |
| **II. Imutabilidade e temporalidade** | Nada muda no Edital publicado; tabelas append-only; a apuração congela o que leu, inclusive os acréscimos da ampla; a chamada externa guarda a data original **e** a do registro | ✅ |
| **III. Segurança e auditoria** | `comando_de_comissao` em todo ato; trilha com Perfil, posições, recortes, apurações; nenhum dado pessoal novo; documento comprobatório é referência textual, sem upload | ✅ |
| **IV. Regras explícitas e concorrência** | Recusas no domínio, sob a trava do Processo; assinatura da prévia cobre sequência, posições e apurações de todos os recortes; o destino de cada vaga é mostrado antes do ato | ✅ |
| **V. Simplicidade** | Nenhum mecanismo genérico de regras: uma lista de posições e uma regra de fim; a destinação é o único passo novo, e o resto é a conta da `016`/`097` | ✅ |
| **VI. Jornada demonstrável** | Transcrição, acréscimo, desfazimento, história e chamada externa são telas da gestão; a convocação que destravam é a que já existe | ✅ para o incremento A; o B tem a jornada da elaboração |

Re-check depois do desenho: sem violação. **Três correções materiais na spec**, feitas antes da
implementação: FR-8608 e SC-3001 (o líquido não determina a distribuição), FR-8624 (a chamada externa
precisa de registro complementar) e o recorte do que esta entrega faz da FR-8615/FR-8633 (dependem da
D-007) e da FR-8611 (o avanço depende da D-009).

## Project Structure

```text
specs/184-vaga-acrescida-com-modalidades/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/atos.md, contracts/tela.md
├── checklists/requirements.md
├── rastreabilidade.md      # na implementação
└── tasks.md

backend/processo_seletivo/
├── ocupacao/domain/sequencia.py             # nova: contas puras
├── ocupacao/application/sequencia.py        # nova: transcrição e história
├── ocupacao/application/acrescimo_do_perfil.py  # nova: prévia, lote, desfazimento
├── ocupacao/application/selectors.py        # concomitância conta acréscimos da ampla; obsolescência
├── ocupacao/application/emissao.py          # congela acrescimosDaAmplaLidos; reversão transcrita
├── ocupacao/models.py + migrations/0006_…   # tabelas e colunas
├── convocacao/application/externa.py        # nova: chamada externa
├── convocacao/application/selectors.py      # chamadas_do_perfil
├── convocacao/models.py + migrations/…      # RegistroDeChamadaExterna
├── editais/domain/validation.py             # FR-8625: frase da Revisão
├── seguranca/papeis.py                      # três tabelas append-only
└── interface/                               # views, urls, templates, folha da tela

backend/tests/
├── unit/ocupacao/test_sequencia.py
├── integration/ocupacao/test_acrescimo_no_perfil.py
├── integration/convocacao/test_chamada_externa.py
└── interface/test_acrescimo_no_perfil.py
```

**Structure Decision**: o monólito, nos apps donos de cada fato — a sequência e o lote na ocupação, a
chamada externa na convocação.

## Complexity Tracking

| Violação | Por que é necessária | Alternativa mais simples recusada porque |
|---|---|---|
| Registro complementar da chamada externa | A data do ato original não cabe nos atos de hoje, que gravam "agora" | Registrar com a data de hoje faria o prazo correr do registro e recusaria o desfecho |
| Incremento B separado | O campo publicado toca esquema, elaboração, documento e Retificação | Entregar junto atrasaria o núcleo que o 98/2026 precisa |
