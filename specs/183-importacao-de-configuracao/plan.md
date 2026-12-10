# Implementation Plan: Importação da configuração do Edital por arquivo

**Branch**: `claude/183-importacao-de-configuracao` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/183-importacao-de-configuracao/spec.md`

## Summary

Uma nova origem para o ponto de partida da composição. O Elaborador envia um arquivo no contrato
`gps.edital.configuracao/1` e o GPS:

1. **Lê**: limites, UTF-8, chave repetida, profundidade, JSON Schema e referências locais.
2. **Traduz** para o *payload* do rascunho, listando o que não importa, o que deriva e as decisões
   que pede.
3. **Confere** executando a importação real num *savepoint* desfeito, e mostra as pendências do GPS.
4. **Confirma** por assinatura vinculada ao conteúdo, às decisões, ao Edital, à revisão e à pessoa.
5. **Grava** pelo molde de `reaproveitar_edital` (`replace_draft` + teto + evento de trilha com
   `detalhe`).

O painel "Da importação" lê a trilha durante a elaboração. A *skill* oficial sai dos mesmos recursos
que o GPS usa para validar.

Nenhuma tabela, migration ou regra de domínio nova; uma dependência sai do extra de desenvolvimento
para a execução (`jsonschema`).

## Technical Context

**Language/Version**: Python 3.13, Django (versão do `uv.lock`)

**Primary Dependencies**: Django, DRF (não usado aqui), `jsonschema` 4.23+ (passa a ser de
execução), `django.core.signing`

**Storage**: PostgreSQL. Tabelas existentes do rascunho, `RegistroAuditoria` e `IdempotencyRecord`.

**Testing**: pytest + pytest-django contra PostgreSQL (`make test-pg`); testes puros da leitura e da
tradução sem banco; Playwright opcional para as jornadas (grupo `navegador`)

**Target Platform**: servidor Linux (produção) e macOS (desenvolvimento)

**Project Type**: monólito web Django, telas server-side com htmx pontual

**Performance Goals**: conferência de arquivo de 1 MiB abaixo de 5 s (SC-2963); a prova mediu de 70 a
170 ms para arquivos de 30 a 106 KB

**Constraints**:
- CSP sem `unsafe-inline`;
- corpo de requisição limitado a 2,5 MB (o conteúdo de 1 MiB em base64 cabe, com ~1,4 MB);
- nenhuma dependência de IA;
- nada guardado entre conferência e confirmação.

**Scale/Scope**: até 300 Perfis, 200 Eventos, 30 Etapas com 60 critérios, 300 documentos e 100
seções por arquivo (limites do contrato)

## Constitution Check

*GATE: avaliado antes da Fase 0 e de novo depois da Fase 1.*

| Princípio | Como a feature cumpre | Situação |
|---|---|---|
| I. Linguagem ubíqua | contrato e telas em vocabulário do domínio (Perfil, Modalidade, Evento, Etapa); código em português | ok |
| II. Integridade normativa | fonte única: o rascunho. O arquivo não é guardado; o `detalhe` não traz valor normativo. A hora decidida é norma por decisão humana, e não convenção (D-006) | ok |
| III. Segurança e auditoria | `edital:elaborar` + escopo da Unidade no comando e nas rotas (404 indistinguível); entrada não confiável com limites; texto escapado; evento de trilha com ator, revisão, resumo do arquivo e motivo | ok |
| III. LGPD | o arquivo é o texto do edital, público por natureza. O `detalhe` guarda trechos de até 400 caracteres, que podem citar nomes já publicados no edital, e nenhum dado de candidato. Nenhum dado pessoal novo é coletado | ok |
| IV. Regras explícitas | domínio intocado; a gravação é a de `replace_draft`; a Classificação continua cobrada na publicação; o que o sistema deriva ou materializa aparece antes do ato (conferência) e depois (painel) | ok |
| IV. Consistência operacional | uma transação; idempotência; revisão otimista; trava do Edital; revalidação na confirmação | ok |
| V. Rastreabilidade | matriz requisito → tarefa → teste (`rastreabilidade.md`); guardiões de contrato × exemplos × tradução × domínio | ok |
| V. Simplicidade | sem entidade, migration, framework de importação nem pipeline genérico; módulo pequeno ao lado do reaproveitamento | ok |
| VI. Jornada | o Elaborador importa pela interface administrativa, sem shell, e o Edital segue até a publicação | ok |

**Nenhuma violação a justificar.**

## Project Structure

### Documentation (this feature)

```text
specs/183-importacao-de-configuracao/
├── spec.md
├── plan.md
├── research.md                       # T-001 a T-010
├── data-model.md
├── ui.md                             # fluxo, rotas, layout e estados
├── quickstart.md                     # roteiros 1 a 7
├── contracts/
│   ├── contrato-do-arquivo.md        # regras e versão; o esquema mora em editais/importacao/recursos/
│   └── detalhe-da-importacao.md
├── checklists/
│   ├── requirements.md
│   └── importacao.md                 # checklist de qualidade dos requisitos (speckit-checklist)
├── rastreabilidade.md                # FR/SC/UX → tarefas → testes
├── evidencias.md                     # capturas, resultados das suítes e da sessão com a equipe
└── tasks.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── editais/
│   ├── importacao/                        # NOVO — puro, sem ORM
│   │   ├── __init__.py
│   │   ├── leitura.py                     # camada 1
│   │   ├── traducao.py                    # camada 2 + decisões
│   │   ├── pacote.py                      # o zip da skill
│   │   └── recursos/
│   │       ├── esquema.json               # o contrato (fonte única)
│   │       ├── NUCLEO.md, LEIA-ME.md, ambiguidades.md
│   │       ├── exemplos/validos/*.json
│   │       ├── exemplos/invalidos/*.json + LEIA-ME.md
│   │       └── embalagens/skill/SKILL.cabecalho.md
│   └── application/
│       └── importacao.py                  # NOVO — conferir, importar, marcar, ler a trilha
├── interface/
│   ├── importacao.py                      # NOVO — views
│   ├── urls.py                            # + 5 rotas
│   ├── views.py                           # compor_etapa: contexto do cartão e do painel
│   ├── templates/interface/
│   │   ├── compor_identificacao.html      # cartão "Como começar este Edital"
│   │   ├── compor_base.html               # inclui o painel
│   │   ├── importar.html, importar_conferencia.html   # NOVOS
│   │   ├── _painel_da_importacao.html     # NOVO
│   │   └── arquivo_de_configuracao.html   # NOVO
│   └── static/interface/telas/importacao.css   # NOVO
└── config/settings/base.py                # limites (bytes, profundidade, validade)

backend/tests/
├── unit/editais/importacao/               # leitura, tradução, pacote (sem banco)
├── importacao/                            # comando, conferência, trilha, segurança, fluxo (PostgreSQL)
│   └── arquivos/                          # e76, e77, e28, e14, e173 no contrato 1
└── interface/test_importacao*.py          # telas, permissões, estados
```

**Structure Decision**: módulo de domínio puro (`editais/importacao`) + aplicação ao lado do
reaproveitamento (`editais/application/importacao.py`) + telas em módulo próprio da interface, como
`interface/unidades.py`. Os recursos da *skill* ficam dentro do pacote Python porque a aplicação
os serve e valida com eles.

## Incrementos

| Incremento | Entrega | Demonstrável |
|---|---|---|
| **A** — contrato, leitura, tradução, comando | esquema, `leitura.py`, `traducao.py`, `application/importacao.py` com `conferir` e `importar`, os arquivos de regressão | testes: os cinco editais importam com decisões; as recusas por camada; conferência sem resíduo |
| **B** — telas e painel | cartão da Identificação, Importar, Conferência com decisões, confirmação assinada, painel com marca de conferência | Roteiros 1, 3, 4 e 5 do quickstart no navegador |
| **C** — *skill* e orientação | núcleo, exemplos válidos e inválidos, embalagem, pacote zip, página de orientação | Roteiro 6; guardião esquema × pacote × exemplos |

## Estratégia de testes

| Nível | O que cobre | Onde |
|---|---|---|
| Unidade (sem banco) | leitura: limites, UTF-8, chave repetida, profundidade, NaN, versão, propriedade desconhecida, refs, ampla. Tradução: cada campo, cada ausente/incerto, decisões pedidas e aplicadas, não importados, derivados, numeração | `tests/unit/editais/importacao/` |
| Contrato | todo exemplo válido passa pelo esquema e pela tradução; todo inválido é recusado na camada e com a mensagem do `LEIA-ME`; o esquema do pacote é idêntico ao do GPS; o `NUCLEO.md` cita só as chaves do esquema (guardião de deriva) | `tests/unit/editais/importacao/test_recursos.py` |
| Integração (PostgreSQL) | os cinco arquivos de regressão importam; recusa de domínio traduzida para `ref`; conferência sem resíduo (contagem de tabelas, trilha, reservas, revisão, trava); idempotência; conflito de chave; revisão obsoleta; rascunho cheio; escopo; estado; atomicidade com falha injetada; `detalhe` sem valor normativo | `tests/importacao/` |
| Proveniência | origens resolvem depois de gravar uma etapa pelos leitores da interface; removido aparece como removido; marca de conferência | `tests/importacao/test_proveniencia.py` |
| Interface | rotas e 404s; cartão de três opções só no rascunho vazio; estados da conferência; decisões e atalhos; confirmação adulterada, expirada, obsoleta; painel por papel; escape do conteúdo hostil; downloads | `tests/interface/test_importacao*.py` |
| Fluxo | importar → completar a Classificação → submeter → homologar → publicar | `tests/importacao/test_fluxo_completo.py` |
| Guardiões existentes | acessibilidade (classe × folha), estáticos, vocabulário, inventário de negativas (`033`), citações de requisito, dado pessoal da amostra | a suíte |
| Navegador | Roteiros 1, 3, 4 e 5 no preview, a 1280 e 375 px | `evidencias.md` |

## Complexity Tracking

Nenhuma violação constitucional a justificar.
