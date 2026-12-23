# Implementation Plan: O quadro do atendimento à convocação

**Branch**: `claude/216-quadro-do-atendimento` | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

## Summary

A pilha de cartões da convocação vira três telas: o quadro, com cinco grupos e a matriz; a página de cada pessoa, com os
atos do cartão; e a conferência do lote, com a lista e o botão juntos. Muda a apresentação e o endereço das coisas. Os
comandos, as travas, as tabelas e as regras da `211` ficam. O que se acrescenta ao domínio é uma função que diz, numa
fonte só, em que grupo e em que passo cada convocação está.

## Technical Context

**Language/Version**: Python 3.13, Django 5.2, modelos do servidor.

**Primary Dependencies**: as de hoje. Nenhuma nova.

**Storage**: PostgreSQL. **Sem migration**: grupo, passo e situação do item são derivados.

**Testing**: pytest contra PostgreSQL; Playwright para rolagem, painel à vista, largura e teclado.

**Constraints**: CSP sem estilo nem script embutido; tudo funciona sem script; número fixo de consultas por recorte;
nenhum nome de pessoa em sessão.

**Scale/Scope**: referência de 100 convocadas por recorte e 11 documentos. Três telas, dois módulos novos, a derivação das
providências, o índice da `143` e a frase da vaga da `155`. 39 arquivos de teste abrem a tela da convocação; 14 leem o
cartão ou as âncoras dele.

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| I. Linguagem ubíqua | *não atendimento*, *entrega incompleta* e *documentação desconforme* continuam com um sentido cada; *enviado* nunca é *conforme* (FR-12114) |
| II. Integridade normativa | nada publicado nem gravado muda; o nome do documento vem da versão da lista da pessoa (R-005) |
| III. Segurança e auditoria | as portas são as de hoje; a relação que viaja no endereço não autoriza nada e é conferida no servidor (R-004); o nome das pessoas do lote deixa a sessão (R-008); abrir documento continua deixando rastro |
| IV. Regras explícitas | o alcance do lote sai da mesma partição que o comando usa (R-001); a conferência mostra alcance, origem e consequência antes do ato |
| V. Simplicidade | sem tabela, sem dependência, sem script obrigatório; a página da pessoa reusa a leitura do recorte (R-003) |
| VI. Jornada demonstrável | cada entrega tem percurso completo na tela, no [quickstart](quickstart.md) |

Sem violação a justificar. **Reavaliado depois do desenho: o mesmo.** O ponto de atenção é o princípio V: a página da
pessoa lê o recorte inteiro para mostrar uma linha. É custo fixo em consultas e evita uma segunda derivação do passo, que
já divergiu uma vez entre a tela e a página dos documentos.

## Project Structure

### Documentation (this feature)

```text
specs/216-quadro-do-atendimento/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/telas.md         # textos, ordem e estados das três telas
├── contracts/enderecos.md     # rotas, parâmetros, destinos e âncoras
├── checklists/requirements.md
└── tasks.md                   # a gerar pelo speckit-tasks
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── convocacao/domain/
│   ├── atendimento.py                     # novo: grupo e passo de uma convocação (puro)
│   └── alcance.py                         # `vencidas` passa a usar a mesma condição
├── ocupacao/domain/destinacao.py          # a razão da vaga com pessoas chamadas (FR-12154)
├── interface/
│   ├── quadro_da_convocacao.py            # novo: consulta do endereço, contagens, colunas, sinais, página e vizinhas
│   ├── conducao_da_convocacao.py          # o índice leva a consulta, e não a âncora
│   ├── andamento.py, providencias.py      # destinos das providências; a junção de listas
│   ├── destinacao_da_vaga.py              # o prazo de cada pessoa chamada
│   ├── conferencia_do_texto.py            # perde o lote, que ganha página
│   ├── views.py, urls.py                  # quadro, pessoa, conferência do lote, retorno dos atos
│   ├── templates/interface/
│   │   ├── convocacao.html                # os cartões e a seção do lote saem
│   │   ├── _quadro_do_atendimento.html, _matriz_do_atendimento.html,
│   │   │   _o_que_falta.html, _sem_nenhum_envio.html, _sinal_do_item.html   # novos
│   │   ├── convocacao_pessoa.html, _atos_da_convocacao.html                  # novos: o cartão vira página
│   │   ├── nao_atendimento_conferir.html                                     # novo
│   │   └── convocacao_documentos.html, _situacao_dos_documentos.html, _resposta_da_convocacao.html
│   └── static/interface/telas/
│       ├── quadro-do-atendimento.css, nao-atendimento-conferir.css           # novos
│       └── convocacao.css                 # as regras do cartão vão para a página da pessoa
backend/tests/
├── unit/convocacao/test_atendimento.py, unit/interface/test_quadro_da_convocacao.py
├── interface/test_quadro_do_atendimento.py, test_pagina_da_pessoa_convocada.py, test_conferencia_do_lote.py
├── performance/test_convocacao.py         # acréscimos
└── navegador/test_jornada_do_quadro.py
```

**Structure Decision**: o que decide *em que grupo a pessoa está* é domínio, porque o comando do lote e a tela precisam da
mesma resposta. O que decide *como se consulta e se desenha* é da interface, num módulo próprio, no molde de
`lista_de_processos.py`: `views.py` já tem mais de 15 mil linhas.

## Entregas

Três PRs, nesta ordem. A spec propunha a página da pessoa antes do quadro; a pesquisa mostrou que os destinos das
providências precisam da classificação, e ela vem primeiro (R-010).

| PR | O que entrega | Requisitos | O que se demonstra |
|---|---|---|---|
| **1. A pessoa e os caminhos** | grupo e passo derivados; uma relação simples, por grupo, passo e pendência, com página; os sinais dos itens; a página da pessoa com todos os atos; providências, índice e página dos documentos com destino novo | A, D, F (sem a FR-12154 e a FR-12155), FR-12110, FR-12113, FR-12114, FR-12117 a FR-12119, FR-12121 a FR-12124, G | de "Minhas atividades" à pessoa, o ato, a próxima e a volta |
| **2. O quadro** | matriz, "o que falta", cabeçalho que filtra, demais filtros, a versão estreita; a frase da vaga | FR-12111, FR-12112, FR-12115, FR-12116, FR-12120, FR-12154, FR-12155 | quem não enviou o histórico, em um acionamento, com 5 e com 11 documentos |
| **3. A conferência do lote** | a página própria; a sessão deixa de levar nomes | E | 15 e 100 pessoas, com o botão à vista até o fim |

A parte H vale em todos. No PR 1, a seção do lote continua na tela da convocação, com a conferência da FR-11518 da `211`, e deixa de listar as
vencidas uma a uma, que passam à relação. Cada PR deixa a suíte verde e a tela utilizável.

> **O que mudou na implementação (23/12/2026).** As três entregas foram feitas na mesma branch, em commits separados, e
> direto no estado final: a relação simples do PR 1, que o PR 2 substituiria, não chegou a existir. Os requisitos são os
> mesmos.

## Riscos

| Risco | Contenção |
|---|---|
| Um ato do cartão se perder na mudança de página | teste que enumera, por papel e estado, os formulários do cartão **antes** da mudança e os compara com os da página (SC-5906); escrito primeiro |
| Providência que conta umas pessoas e mostra outras | a contagem e o destino saem da mesma função; teste parametrizado por providência (SC-5905) |
| O grupo *sem nenhum envio* divergir do lote | uma condição só, em `atendimento.py`; `alcance.vencidas` a chama (R-001) |
| A próxima pessoa mudar depois do ato, na ordem por documentos | a próxima é fixada ao abrir e conferida no retorno (R-004) |
| Encontro com as entregas B e C da `214`, que mexem no cartão | a página da pessoa é o lugar delas; quem entrar depois leva o bloco para `_atos_da_convocacao.html` |
| Guardiões de vocabulário, botões e folha que citam os templates | as listas literais ganham os arquivos novos na mesma tarefa: tela fora da lista escapa da regra em silêncio |
| Tabela larga em tela estreita | uma marcação só, com o CSS escondendo o que não falta; medida em quatro larguras (SC-5904) |

## Complexity Tracking

Nenhuma violação.
