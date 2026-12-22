# Implementation Plan: Configurar o sorteio sem erro de preenchimento

**Branch**: `claude/sorteio-configuracao-audit-5c5858` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/207-sorteio-sem-erro-de-preenchimento/spec.md`

## Summary

A tela passa a dizer, enquanto se preenche, o que o Edital vai declarar sobre o sorteio. Uma leitura única no
servidor recebe o sorteio como está na tela e devolve cinco coisas: a data que vale e a origem, o estado, a frase
das regras, o texto do documento e o caminho com a janela para congelar. A página a usa ao abrir, e um fragmento
a usa a cada mudança. Nada é gravado a mais.

Os nomes saem de uma tabela só, no domínio, lida por todas as telas. A redação do documento deixa de depender
dela.

## Technical Context

**Language/Version**: Python 3.13, Django (o monólito)

**Primary Dependencies**: htmx, já carregado pela gestão; nada novo

**Storage**: PostgreSQL; nenhuma tabela, coluna ou migration

**Testing**: pytest contra PostgreSQL; `node --test` para as regras da tabela dos Perfis

**Target Platform**: navegador da gestão, 375 px e 1280 px

**Project Type**: aplicação web monolítica

**Performance Goals**: nenhuma consulta a mais ao abrir a etapa; o fragmento monta o conteúdo do rascunho uma vez,
como a prévia da `094`

**Constraints**: CSP sem `unsafe-inline`; nenhuma consulta à Caixa fora do botão; nomes dos campos do formulário
inalterados; documento publicado idêntico

**Scale/Scope**: um módulo de leitura, um de nomes, um fragmento, dois templates da etapa, a Revisão, a
Retificação, a tela do sorteio, "O que mudou" e o assistente de dúvidas

## Constitution Check

| Princípio | Como esta feature o atende |
|---|---|
| I. Linguagem ubíqua | Um nome por dado, em fonte única, com guardião (FR-11140, FR-11141). A palavra "extração" substitui "ocorrência", que já nomeava outro conceito, o da Etapa. |
| II. Imutabilidade | O documento, em toda redação reproduzível, não muda (FR-11143, R-002). Nada é regravado. |
| III. Segurança | O fragmento usa a porta dos demais da composição: escopo e permissão de compor, com 404 e 403 (R-004). |
| IV. Regras explícitas | A viabilidade continua uma regra só, da `102`: a tela pergunta a ela, e não a reescreve (R-003). |
| V. Simplicidade | Sem entidade, sem chave de configuração. A conta é do servidor; o script só repete texto pronto. |
| VI. Completude de jornada | Composição, Revisão, Retificação, condução e portal mudam juntos. |

Resultado: passa, sem exceção. Reavaliado depois do desenho: continua passando.

## Project Structure

### Documentation (this feature)

```text
specs/207-sorteio-sem-erro-de-preenchimento/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── contracts/leitura-do-sorteio.md   # o fragmento e as cinco leituras
├── rastreabilidade.md · verificacao.md
└── checklists/requirements.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── editais/domain/
│   ├── nomes_do_sorteio.py          # novo: a tabela "Os nomes" e os rótulos das opções
│   ├── perfis.py                    # frases das recusas; de qual sorteio falam
│   └── validation.py                # prefixos; fim_das_inscricoes() e limite_inviavel() extraídos
├── interface/
│   ├── leitura_do_sorteio.py        # novo: data, estado, regras, documento e caminho
│   ├── views.py · urls.py           # contexto da etapa e fragmento
│   ├── revisao.py · retificacao.py · forms.py · andamento.py · previa_do_sorteio.py
│   ├── templates/interface/         # compor_classificacao, _marco, _campos_do_sorteio (novo),
│   │                                #   _leitura_do_sorteio (novo), _como_preencher_o_marco, sorteio
│   └── static/interface/            # classificacao.js; grupos/mapa-do-certame.css; telas/compor-classificacao.css
├── sorteios/                        # só frases: extração no lugar de ocorrência
├── publicacoes/domain/alteracoes.py # nomes
└── duvidas/domain/respostas.py      # nomes
```

**Structure Decision**: a leitura mora na interface, porque é da tela; os nomes moram no domínio dos Editais,
porque sorteios, publicações e dúvidas também os leem, e nenhum deles pode importar a interface (R-001).

## Complexity Tracking

Nenhuma violação a justificar.
