# Implementation Plan: O recurso do marco em duas respostas

**Branch**: `claude/recurso-do-marco-duas-opcoes-d7b6f2` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: [spec.md](spec.md) e as decisões de [research.md](research.md).

## Summary

O marco classificatório deixa de poder calar sobre o recurso. A tela pergunta com duas respostas e
nenhuma marcada; a conferência de publicação recusa o marco sem resposta, no Edital e na Retificação; a
leitura trata a ausência como "não cabe pelo sistema", de modo que nenhuma peça nova nasce sem prazo; e a
declaração de encerramento do prazo, que o resultado definitivo exigia, deixa de existir. O modelo de
referência do bolsista ganha a versão 2, e os dados de demonstração passam a declarar.

A mudança é de regra e de tela. Não há migration, tabela, chave de configuração nem versão canônica
nova.

## Technical Context

**Language/Version**: Python 3.12, Django 5; JavaScript sem framework (`classificacao.js`), testado por
`node --test`.

**Primary Dependencies**: as do monólito; htmx na composição.

**Storage**: PostgreSQL. Nenhuma alteração de esquema: `MarcoClassificatorio.janela_recursal` continua
`JSONField` com `{}` como ausência; `Recurso.janela_abriu_em`/`janela_fecha_em` continuam admitindo
vazio, pelas peças anteriores.

**Testing**: pytest contra PostgreSQL (`make test-pg`), `node --test` para o script, e a jornada no
navegador pelo preview.

**Target Platform**: o servidor da aplicação; a gestão e o portal do candidato.

**Project Type**: aplicação web monolítica (`backend/`).

**Performance Goals**: nenhuma consulta nova. A conferência de publicação ganha uma passada pelos marcos
que ela já percorria.

**Constraints**: CSP sem `unsafe-inline` (estilo e script em arquivo); `class="ajuda"` proibida nos
cartões do assistente; toda classe citada em template com regra na folha; publicação imutável — nada do
acervo de homologação é reescrito.

**Scale/Scope**: um cartão de tela, uma regra de publicação, quatro leitores do estado ausente, dois
comandos de publicação de resultado, um modelo de referência, três geradores de dados de demonstração e
as fixtures da suíte.

## Constitution Check

| Princípio | Como esta feature o atende |
|---|---|
| I. Linguagem ubíqua | A pergunta usa "recurso" e "prazo", as palavras do Edital. "Janela recursal", "tempestividade" e "por esta via" saem do cartão (UX-3000). |
| II. Imutabilidade | Nenhuma publicação é reescrita; o modelo lançado não é editado — é `v2` (FR-11340). **Uma tensão, registrada abaixo**: a leitura do conteúdo publicado sem resposta muda (D-003). |
| III. Segurança | Nenhuma permissão nova. A recusa da interposição continua 422 para o titular e 404 para quem não é. |
| IV. Regras explícitas | A obrigatoriedade mora na conferência de publicação, e não no formulário (FR-11310, FR-11311). Nada é inferido da forma de seleção. |
| V. Simplicidade | Uma regra, num lugar: `_validar_janela_recursal` para o que publica, `admite_recurso` para o que lê. Sai mais código do que entra: a terceira opção, a guarda da Retificação, a declaração do definitivo e a advertência do encerramento. |
| VI. Completude de jornada | Composição, Revisão, publicação, Retificação, portal, fila, definitivo e encerramento mudam juntos, e a matriz do achado é reproduzida com as duas respostas (SC-5102). |

Resultado: passa, com a exceção justificada em *Complexity Tracking*. Reavaliado depois do desenho:
continua assim.

## Project Structure

### Documentation (this feature)

```text
specs/209-recurso-do-marco-em-duas-respostas/
├── spec.md · plan.md · research.md · tasks.md
├── rastreabilidade.md · verificacao.md
└── checklists/requirements.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── editais/domain/
│   ├── perfis.py            # _validar_janela_recursal: o modo que exige a declaração
│   └── validation.py        # _coerencia_da_janela_recursal: impeditivo por marco, com código próprio
├── editais/referencia/
│   ├── catalogo.py          # bolsista: versão 2, atual
│   └── modelos/bolsista-por-carta-e-entrevista/v2.json
├── recursos/
│   ├── domain/janela.py     # admite_recurso: a ausência é negativa
│   └── application/interpor.py   # _janela, _no_prazo, situacao_do_prazo: sem prazo, não se interpõe
├── divulgacao/
│   ├── domain/publicabilidade.py # a frase da declaração recusada
│   └── application/publicar.py   # a declaração deixa de ser exigida
├── processos/application/pendencias_do_edital.py  # sai a advertência do prazo não declarado
├── publicacoes/domain/changes.py                  # sai a guarda da negativa que nasce
├── interface/
│   ├── forms.py · revisao.py · retificacao.py · aplicacao_na_retificacao.py
│   ├── conducao_do_marco.py · views.py            # o campo da declaração sai
│   ├── templates/interface/ # _marco, _como_preencher_o_marco, previa_de_publicacao, marco_conferir
│   └── static/interface/    # classificacao.js; a folha do cartão
├── processos/management/commands/seed_demo.py
├── treinamento/construcao.py
└── coincidencias/management/commands/preparar_validacao_cpf_coincidente.py

backend/tests/
├── fixtures/                # os construtores de marco passam a declarar
├── integration/recursos/test_janela.py            # reescrito
├── interface/test_janela_no_assistente.py         # reescrito
├── interface/test_retificar_janela_recursal.py    # reescrito
└── …                        # os casos novos, um por requisito (rastreabilidade.md)

doc/revisao-de-dominio-dos-modelos-de-referencia/
└── bolsista-por-carta-e-entrevista-v2.md · previas/ · metadados/
```

**Structure Decision**: nenhum módulo novo. A regra de publicação fica onde a `026` a pôs; a de leitura,
onde a `018` a pôs. Os leitores não ganham ramo: herdam a resposta de `admite_recurso`.

## Ordem de execução

1. **O domínio primeiro**: a regra de publicação e a leitura, com os testes delas. É o que quebra as
   fixtures em bloco, e a causa é uma — os construtores de marco de `tests/fixtures/`.
2. **As fixtures e os geradores de dados**, até a suíte dos diretórios tocados voltar a verde.
3. **A tela**: cartão, script, ajuda, Revisão e Retificação.
4. **O definitivo**: comando e as duas telas.
5. **O modelo de referência** e o registro da revisão.
6. **A jornada no navegador** com as duas respostas, a documentação e a suíte inteira, uma vez.

## Riscos

| Risco | Tratamento |
|---|---|
| As fixtures publicam marco em silêncio, e a suíte cai em bloco | corrigir nos construtores, e não caso a caso; rodar por diretório antes da suíte inteira |
| Documentos com resumo fixado mudam, porque o marco das fixtures passa a publicar a frase do recurso | regravar o resumo esperado só onde o conteúdo mudou por esta razão, conferindo a diferença |
| Um leitor do estado ausente fica para trás | `admite_recurso` é o ponto único; a varredura por `appealWindow` no código está no research |
| A Retificação de Edital elevado de versão antiga passa a ser recusada | é a regra (D-002); os testes da elevação declaram a resposta no mesmo ato |
| O modelo lançado é tocado por engano | a suíte da `201` falha nomeando chave e versão; a v2 é arquivo novo |

## Complexity Tracking

| Violação | Por que é necessária | Alternativa mais simples rejeitada porque |
|---|---|---|
| A leitura de conteúdo **já publicado** sem resposta muda de "cabe, sem prazo" para "não cabe pelo sistema" (Princípio II: regras atuais não substituem regras históricas) | o pedido é que recurso sem prazo não seja alcançável por nenhum caminho, e o usuário declarou em 22/12/2026 que não há produção nem acervo a preservar | manter a leitura antiga para as versões já publicadas exigiria elevar a versão canônica e sustentar dois regimes para Editais que só existem em homologação — convivência com um legado que o usuário disse não existir |
