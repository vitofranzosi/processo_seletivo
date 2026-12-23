# Implementation Plan: Segurança do não atendimento e do aceite

**Branch**: a criar na implementação, a partir da `main` | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

**Input**: [spec.md](spec.md) e as decisões de [research.md](research.md).

**Aprovado pelo usuário em 23/12/2026**, com as decisões da spec.

## Summary

Uma leitura nova, derivada — o que a pessoa enviou diante do que lhe foi pedido —, passa a governar o
lote do não atendimento, a decisão individual, o passo da chamada e as providências. O aceite ganha um
predicado, o do Requerimento de Matrícula. O rascunho troca palavras. Um comando de leitura inventaria os
casos anteriores.

Sem migration, tabela, papel, permissão nem chave de configuração.

## Technical Context

**Language/Version**: Python 3.12, Django 5; templates com CSS em arquivo.

**Primary Dependencies**: as do monólito.

**Storage**: PostgreSQL. **Nenhuma alteração de esquema.** O retrato da resposta vai para o registro de
auditoria do ato, que já aceita texto (ver [data-model.md](data-model.md)).

**Testing**: pytest contra PostgreSQL (`make test-pg`), com dois casos de concorrência reais; navegador
para o rascunho e para a tela da convocação.

**Project Type**: aplicação web monolítica (`backend/`).

**Performance Goals**: número fixo de consultas por recorte (FR-11558). São quatro leituras por conjunto:
raízes, itens com apresentações e conferências (já feitas pela tela), requerimentos vigentes e versões
citadas.

**Constraints**: CSP sem estilo nem script no template; `convocacao` pode importar `requerimentos`, e o
inverso já existe em `preencher.py` por import tardio — a leitura nova usa `requerimentos.application.
exigencia`, que não importa `convocacao.application`; `ocupacao`, `classificacao` e `resultados`
continuam sem conhecer a convocação.

**Scale/Scope**: um módulo de domínio e um de leitura novos; cinco módulos de regra e leitura alterados;
três templates da gestão, cinco do portal; um comando.

## Constitution Check

| Princípio | Como esta feature o atende |
|---|---|
| I. Linguagem ubíqua | "Não atendimento", "aceite", "Requerimento de Matrícula" e "convocação" continuam. "Anexado" e "enviado" passam a dizer coisas diferentes, como no Edital. |
| II. Imutabilidade | Nenhum desfecho anterior muda (FR-11542). Tudo o que nasce é append-only. O lote passa a registrar menos atos, e não outros. |
| III. Segurança | Nenhuma permissão nova. O inventário não imprime dado pessoal (FR-11541). |
| IV. Regras explícitas | As regras moram no domínio e são reconferidas sob a trava; a tela lê os mesmos predicados. O lote declara alcance e exclusões. |
| V. Simplicidade | Reusa a leitura documental, o predicado dos desfechos e os desfechos que já existem. A reabertura auditada **não** é construída sem caso (D-007). |
| VI. Completude de jornada | A pessoa que sai do lote tem caminho: conferir, aceitar, indeferir ou corrigir. O recorte de 100 é reproduzido no fim. |

Resultado: passa, sem exceção.

## Project Structure

### Documentation (this feature)

```text
specs/211-seguranca-do-nao-atendimento-e-do-aceite/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── impacto.md · testes-de-regressao.md · rastreabilidade.md
├── contracts/telas.md · contracts/comandos.md
└── checklists/requirements.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── convocacao/domain/resposta.py                 NOVO  situação da resposta, pura
├── convocacao/application/resposta.py            NOVO  insumos do recorte, por conjunto
├── convocacao/domain/alcance.py                  vencidas(): exclusão por situação, com razões
├── convocacao/domain/desfechos_cabiveis.py       inclusao_sem_requerimento; nao_atendimento_com_resposta
├── convocacao/domain/fundamento.py               texto do não atendimento em lote
├── convocacao/domain/nomes.py                    três códigos de recusa
├── convocacao/application/fluxo.py               prévia e gesto dos vencidos: travas e retrato
├── convocacao/application/desfechar.py           as duas guardas e a trilha
├── convocacao/application/documentos.py          atalho do indeferimento com o requerimento
├── convocacao/management/commands/inventariar_desfechos_sem_lastro.py   NOVO
├── interface/andamento.py                        ordem, repartição e a providência nova
├── interface/conducao_da_convocacao.py           passo, índice, linha do requerimento
├── interface/cobertura.py                        linhas da matriz
├── interface/views.py                            insumos, declaração, conferência do texto
├── interface/templates/interface/convocacao.html, _requerimento_da_chamada.html (NOVO), _conferir_o_texto.html
│   e _situacao_dos_documentos.html
└── portal/templates/portal/{_resumo_documentos,_documentos,_ajuda_da_acao,revisao}.html
```

## Ordem de entrega

Três entregas: o **lote e a lista de trabalho** (Histórias 1, 3 e 4), o **aceite e o inventário** (2 e 6) e o
**rascunho** (5). O plano previa um PR para cada uma. As duas primeiras se cruzam nos mesmos arquivos, porque a
leitura da resposta governa as duas, e foram num commit só; o rascunho vai em outro. **Um PR.**

## Riscos

| Risco | O que o contém |
|---|---|
| Os testes atuais do lote usam convocação que nada pede, e passariam a alcançar zero | A tarefa T004 dá documentos às fixtures antes de mudar a regra, e a suíte fica verde nesse ponto |
| A tela da convocação já tem orçamento de consultas apertado | FR-11558 o teste mede uma e duas chamadas; o cenário dos 100, 3 e 100 |
| Duas leituras do requerimento divergirem | uma função só, e um teste que cruza aceite e exportação |
| A comissão estranhar o aceite sumir do seletor | a nota do seletor diz o que falta, com a frase da recusa |

## Complexity Tracking

Sem violação a justificar.
