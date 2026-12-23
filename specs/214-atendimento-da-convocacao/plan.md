# Implementation Plan: Atendimento da convocação

**Branch**: a criar na implementação, a partir da `main` com a `211` | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

**Input**: [spec.md](spec.md) e as decisões de [research.md](research.md).

## Summary

Uma camada de leitura passa a dizer, com uma estrutura só, o que o convocado faz, dentro ou fora do GPS. Toda
comunicação por publicação passa a criar um aviso por pessoa, enviado pelo despacho que já existe. O ato de convocar ganha
uma orientação opcional, preenchida a partir do Cronograma, que a página, a relação publicada e o e-mail leem.

## Technical Context

**Language/Version**: Python 3.12, Django 5; templates com CSS em arquivo.

**Primary Dependencies**: as do monólito. Nenhuma nova.

**Storage**: PostgreSQL. Entrega A, nada. B, migration em `avisos` (origem) e em
`convocacao` (uma coluna na comunicação). C, migration em `convocacao` (tabela
append-only e coluna nula) e entrada em `TABELAS_APPEND_ONLY`.

**Testing**: pytest contra PostgreSQL (`make test-pg`), com concorrência real no aviso; navegador para as páginas do
candidato, a conferência e os cenários E2E; varreduras de vocabulário, acessibilidade, mensagens e CSP.

**Project Type**: aplicação web monolítica (`backend/`).

**Performance Goals**: consultas constantes com 3 e com 100 convocados (SC-5606). Publicar cem convocações cria cem avisos
em duas inserções em lote.

**Constraints**: CSP sem estilo nem script no template; `ocupacao`, `classificacao` e `resultados` continuam sem conhecer a
convocação; `avisos` lê `convocacao` por import tardio, como hoje; nada de SMTP na requisição da publicação.

**Scale/Scope**: quatro módulos novos, um parcial novo na gestão e três no portal, três migrations, cerca de vinte arquivos
alterados.

## Constitution Check

| Princípio | Como esta feature o atende |
|---|---|
| I. Linguagem ubíqua | *Convocação oficial* e *aviso* têm nomes distintos em toda tela. *Orientação de atendimento* é conceito novo, definido. Nenhum estado novo de atendimento |
| II. Integridade e imutabilidade | Nada gravado muda (FR-11891). A orientação é append-only e do ato. O fim do atendimento não é perguntado, para não divergir do vencimento. Local ou início diferentes do Cronograma são ditos na conferência. O formato da relação sobe de versão e lê o anterior |
| III. Segurança e dados | Nenhuma permissão nova. A origem nova entra na porta de quem conduz, e não na geral de avisos. O aviso não leva modalidade, nome nem CPF. A orientação é pública, e a tela o diz antes |
| IV. Regras explícitas | O alcance do aviso é declarado antes da confirmação (FR-11831). O que o GPS preenche diz de onde veio (FR-11872). Recusas no comando, e não só na tela |
| V. Simplicidade | Reusa a fila, a derivação da `211` e a folha do portal. Sem estado, sem temporizador e sem mecanismo de envio novos |
| VI. Completude de jornada | O cenário E2E-1 vai da publicação ao resultado pelos canais dos dois atores |

**Resultado**: passa, sem exceção. Reconferido depois do desenho: a orientação pública é texto da comissão, o que a FR-5716
da `149` proibia; a emenda é explícita e está em [contracts/emendas.md](contracts/emendas.md).

## Project Structure

### Documentation (this feature)

```text
specs/214-atendimento-da-convocacao/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── cenarios-de-aceite.md · rastreabilidade.md · analise.md
├── contracts/telas.md · mensagens.md · comandos.md · emendas.md
└── checklists/requirements.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── convocacao/domain/o_que_fazer.py                 NOVO  A   as frases, puras (D-002)
├── portal/atendimento.py                            NOVO  A   situação, passos, ação (D-001)
├── portal/{views,situacao,desfecho}.py              A   compõem pela projeção nova
├── portal/templates/portal/convocacao.html          A   uma estrutura só
├── portal/templates/portal/{_o_que_fazer,_onde_voce_esta,_trecho_do_edital}.html   NOVOS  A
├── portal/templates/portal/_oferta_da_renuncia.html A   bloco recolhido
├── portal/static/portal/portal.css                  A
├── convocacao/application/avisar.py                 NOVO  B   preparar e gravar os avisos, e o reenvio
├── avisos/domain/convocacao.py                      NOVO  B   o texto do aviso, puro
├── avisos/{models,domain/nomes}.py e migration      B   a origem
├── avisos/application/{despacho,comando,confirmar}.py   B   a releitura, a porta e a recusa do reenvio geral
├── convocacao/application/{publicar,comunicar,fluxo}.py   B e C  ◆
├── convocacao/templates/convocacao/mensagem/*       B   a mensagem individual
├── interface/{views,conducao_da_convocacao,andamento,cobertura}.py   B e C  ◆
├── interface/templates/interface/{convocacao_conferir,convocacao,publicacao_de_convocados}.html   B e C  ◆
├── convocacao/models.py e migrations                B   a coluna da comunicação · C   a orientação   ◆
├── convocacao/domain/publicacao.py, infrastructure/documento.py   C   a versão 2
├── interface/templates/interface/_orientacao_do_atendimento.html   NOVO  C
└── convocacao/domain/resposta.py                    C   ◆ da `211`
```

◆ compartilhado com a `211`: só depois do merge dela.

**Structure Decision**: o monólito de hoje. Texto e regra em domínio puro; banco na aplicação; template sem regra.

## Coordenação

| Frente | Situação em 23/12/2026 | O que esta spec faz |
|---|---|---|
| `211` | em implementação, sem merge | espera o merge para tudo o que tem ◆; lê a derivação dela |
| `212` | especificada | nada em comum no código; o não atendimento tornado sem efeito devolve a página à situação de antes, sem mudança aqui |
| `213` | especificada | divide a origem de avisos e a FR-084. A que chegar depois refaz os `CHECK` e conta a situação a mais. O texto de prazo mudado é o mesmo |
| Operação de convocar | auditada, sem spec | o conteúdo daqui cabe no quadro *"O que a pessoa recebe"*. O parcial da orientação e a frase de contagem são incluídos por quem desenhar a tela |
| Modelos de Edital | [diagnóstico](../../doc/modelos-e-o-atendimento-da-convocacao-2026-12-23.md) | não depende dela; o E2E-10 usa o modelo de hoje |
| `156` | parte sem código | a Entrega A implementa o próximo passo e o contato dela |

**Pode começar antes da `211`:** `o_que_fazer.py`, os templates e a folha do portal, `avisos/domain/convocacao.py`, a
migration de `avisos` e os testes puros. **Não pode:** o que tem ◆.

## Ordem de entrega

Quatro PRs, cada um útil sozinho:

1. **A — A página que conduz** (US1 e US4). **Entregue** no PR 711.
2. **A2 — O próximo passo** (US1 e US4, emenda de 23/12/2026): título, o que vem depois e nomes dos passos. Sem migration. **Implementada** em 23/12/2026.
3. **B — O aviso** (US2, US5 e a parte do aviso na US6).
4. **C — A orientação**, com o tipo (US3 e o resto da US6).

Depois da C, a [`217`](../217-comunicacao-e-atendimento-da-convocacao/plan.md).

A antes de B porque o e-mail leva à página. Se um certame real convocar por publicação antes da A, a B pode ir primeiro: o
texto dela já depende só de `o_que_fazer.py`.

## Riscos de implementação

| Risco | O que o contém |
|---|---|
| Dezenas de testes prendem as frases da página sem documento | T010 os lista e troca antes de mudar o template |
| Guardiões de texto e de folha | classe nova com regra; arquivos novos entram nas listas literais das varreduras de vocabulário |
| Avisos novos em toda publicação mudam contagens da suíte | a chave dos avisos nos casos que contam correio; T030 mede antes |
| PDF/A | o exemplar da relação entra no lote do veraPDF com a orientação |

## Complexity Tracking

Sem violação a justificar.
