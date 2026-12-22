# Implementation Plan: Município do candidato na inscrição

**Branch**: `claude/gps-address-collection-config-18d4f4` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/205-municipio-do-candidato/spec.md`

## Summary

O Edital ganha uma escolha booleana de raiz: solicitar ou não o município e o estado do candidato. Com "Sim", a
pergunta aparece em "Sua inscrição", ou o dado vem do Requerimento quando ele é pedido na inscrição. A resposta
fica em quatro colunas da inscrição. Uma função única acha a declaração mais recente da pessoa e a usa nos dois
sentidos, para não perguntar de novo. O Relatório do Edital mostra a distribuição, no Edital e por Perfil.

## Technical Context

**Language/Version**: Python 3.13, Django (o monólito de sempre)

**Primary Dependencies**: nenhuma nova; a lista de municípios do IBGE entra como arquivo versionado

**Storage**: PostgreSQL; uma coluna em `Edital`, quatro em `Inscricao`, nenhuma tabela

**Testing**: pytest contra PostgreSQL (`make test-pg`); uma jornada no navegador

**Target Platform**: portal no celular (375 px) e no computador; gestão no computador

**Project Type**: aplicação web monolítica

**Performance Goals**: uma consulta a mais no relatório do Edital com "Sim"; nenhuma nas listagens. A lista de
municípios é lida uma vez por processo do servidor

**Constraints**: CSP sem `unsafe-inline`; dado pessoal fora de endereços; nada muda em conteúdo já publicado

**Scale/Scope**: 5.571 municípios; Editais com até dezenas de Perfis e milhares de inscrições

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Como esta feature o atende |
|---|---|
| I. Domínio | "Residência", "município" e "oferta" são palavras do candidato e da gestão. O Perfil continua a unidade de oferta (D-005 da spec). |
| II. Imutabilidade e temporalidade | A escolha entra no conteúdo publicado e não se retifica. Os Editais antigos são lidos como "não solicita", sem reescrita. A resposta congela com a inscrição. |
| III. Dados pessoais e auditoria | Município em vez de endereço, finalidade no ponto da coleta, saída "Prefiro não informar", leitura somada com limiar de 5. A trilha diz que a escolha mudou, e nunca a resposta de alguém. |
| IV. Regras explícitas | O servidor confere o município e exige a resposta. O preenchimento automático diz a origem antes do envio. A gravação da escolha confere a revisão. |
| V. Simplicidade | Um booleano, quatro colunas, um arquivo. Sem tabela, serviço externo, chave de ambiente nem construtor de formulário. |
| VI. Completude de jornada | Coleta, reuso e leitura saem juntos: a coleta sozinha guardaria dado sem uso. |

Resultado: passa, sem exceção a justificar. Reavaliado depois do desenho: continua passando. Pendência externa, que
não é do código: a confirmação do encarregado de dados, antes do primeiro Edital real com "Sim".

## Project Structure

### Documentation (this feature)

```text
specs/205-municipio-do-candidato/
├── spec.md
├── plan.md
├── research.md          # R-001 a R-010
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── conteudo-publicado.md
│   └── telas.md
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── shared/
│   ├── municipios.py                      # novo: leitura, normalização e busca
│   └── static/shared/municipios.json      # novo: a lista do IBGE
├── processos/models.py                    # solicita_municipio + migration
├── editais/
│   ├── domain/residencia.py               # novo: onde_se_pergunta e a frase publicada
│   ├── application/residencia.py          # novo: o comando da escolha
│   ├── domain/{mutabilidade,validation,reaproveitamento}.py
│   └── application/reaproveitamento.py
├── publicacoes/                           # publish_edital, elevacao, alteracoes, pdf, apresentacao
├── shared/canonical.py                    # SCHEMA_VERSION
├── duvidas/domain/{cobertura,respostas}.py
├── inscricoes/
│   ├── models.py                          # quatro colunas, restrição + migration
│   ├── domain/residencia.py               # novo: ler e conferir a resposta
│   └── application/{rascunho,submissao}.py
├── requerimentos/application/
│   ├── residencia.py                      # novo: declaracao_mais_recente
│   └── preencher.py                       # _copiar_para_a_frente
├── portal/
│   ├── views.py, requerimento.py
│   ├── templates/portal/{inscricao,revisao,requerimento}.html
│   └── static/portal/{municipio.js,portal.css}
└── interface/
    ├── forms.py, views.py, revisao.py, relatorio.py
    ├── distribuicao_geografica.py         # novo: a leitura
    ├── relatorio_do_edital.py, relatorio_pdf.py
    └── templates/interface/{compor_inscricao,reaproveitar,reaproveitar_confirmar,
        modelo_de_edital_confirmar,relatorio_do_edital,inscricao_detalhe}.html
```

**Structure Decision**: a regra "onde se pergunta" fica em `editais/domain`, porque se lê do conteúdo publicado. A
leitura fica em `interface/`, ao lado do relatório que ela serve.

## Entrega

Um PR com três blocos, nesta ordem: escolha e publicação; pergunta e reuso; leitura. Podem ser dois PRs, desde que
o segundo entre antes da próxima implantação em produção: a coleta sem a leitura guardaria dado sem uso.

## Complexity Tracking

Nenhuma violação a justificar.
