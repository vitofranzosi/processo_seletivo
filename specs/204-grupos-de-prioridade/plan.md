# Implementation Plan: Grupos de prioridade

**Branch**: `claude/204-grupos-de-prioridade` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/204-grupos-de-prioridade/spec.md`, clarificada em
21/12/2026 (Q-GP-1 a Q-GP-5, todas na recomendada).

## Summary

Os grupos de prioridade entram como **eixo próprio** do Edital e da inscrição, e a prioridade age
**na ordem** do marco, e não no corte: uma partição pelo grupo antes da partição pela nota
(`research.md`, T-001). É a escolha que faz o resto sair de graça — o corte completa com o grupo
seguinte na mesma emissão, a vaga esgota o Grupo 1 antes do 2, cada lista de Modalidade tem a sua
ordem e a sequência da `184` escolhe a lista antes do grupo, a prévia da `094` acompanha. Cinco peças:

1. **Os grupos no Edital**: tabela `GrupoDePrioridade`, comando de raiz na etapa Classificação,
   degrau 30 do conteúdo publicado, validação, Retificação e cláusula gerada no documento.
2. **A escolha na inscrição**: `Inscricao.grupo_id`, congelado no envio; rádios com a definição no
   portal; a linha no comprovante, sem tocar o comprovante de quem já se inscreveu.
3. **A ordem com grupo**: `prioridade_por_grupo` no marco; o grupo efetivo no `universo` do ato, para
   a obsolescência; `grupo_id` na posição; obrigatório no marco terminal (T-007).
4. **As publicações e a convocação**: listas por grupo; o motivo do corte ("pela prioridade", "para
   completar"); o fundamento da convocação com o grupo.
5. **A comprovação**: `ResultadoEtapa.grupo_comprovado_id`, na consolidação da Etapa marcada —
   herdando append-only, recurso, pejus e obsolescência (T-006).

Mais o segundo modelo sintético da `201`, com grupos (T-012). Quatro migrations, nenhuma tabela
append-only nova: o `M` do `make preparar` continua 89.

## Technical Context

**Language/Version**: Python 3.13, Django (versão do `uv.lock`)

**Primary Dependencies**: Django; nada novo.

**Storage**: PostgreSQL. Uma tabela nova de rascunho (`editais_grupodeprioridade`) e cinco colunas
(data-model.md). Migrations `editais/0039`, `inscricoes/0012`, `classificacao/0008`,
`resultados/0009`.

**Testing**: pytest + pytest-django contra PostgreSQL (`make test-pg`):
- puros, sem banco: a partição por grupo em `ordenar_com_trajetoria` (grupo antes da nota, empate só
  dentro do grupo, posição 1,1,3 contínua), o corte completando (SC-4600), o degrau 30;
- integração: composição e publicação com grupos, Retificação, inscrição e envio, consolidação com
  grupo comprovado, obsolescência da ordem e do corte, recurso provido, convocação com sequência
  (SC-4606);
- contrato: degrau 30, mutabilidade, forma do snapshot (Edital máximo);
- interface: composição, portal, publicações, CSP e folha; acessibilidade dos rádios;
- autorização: as telas que ganham campos mantêm os negativos que têm (nenhuma rota nova);
- não regressão: as suítes listadas no quickstart, §6, sem alteração de asserção (SC-4601).

**Target Platform**: servidor Linux (produção), macOS (desenvolvimento)

**Project Type**: monólito web Django, telas server-side

**Performance Goals**: a partição por grupo é uma passada a mais sobre o universo do recorte; o
orçamento de consultas da ordem e do corte não muda (o grupo efetivo vem de uma consulta aos
Resultados vigentes da Etapa da comprovação, por recorte, e não por inscrição).

**Constraints**:
- num Edital sem grupos, tudo idêntico ao de hoje — ordem, corte, publicação, comprovante (FR-10816,
  FR-10823);
- conteúdo publicado antes da `204` elevado com `priorityGroups: []`, sem reescrita;
- CSP sem estilo nem script inline; classe nova exige regra na folha;
- o comprovante da inscrição enviada antes não muda um byte.

**Scale/Scope**: dois ou três grupos por Edital; dezenas de inscritos por código nos editais UAB.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Como o plano cumpre |
|---|---|
| I. Linguagem ubíqua | "Grupo de prioridade" é conceito próprio, distinto de Modalidade (Q-GP-1); a tela, o código e o documento usam o mesmo nome. Constraint de unicidade de posição e nome no banco |
| II. Integridade normativa | Os grupos e a prioridade derivam do conteúdo publicado, versionado (degrau 30); a ordem guarda o grupo efetivo no universo, e o estado vigente em cada ato é reproduzível. Publicado não se reescreve: mudança é Retificação, com as recusas da T-009 |
| III. Segurança e LGPD | Nenhuma rota nova; os campos entram em telas com autorização existente. O grupo é dado pessoal não sensível, publicado só pelo nome; o motivo do rebaixamento fica no Resultado, com o acesso dele (T-014) |
| IV. Regras explícitas | Toda regra no domínio: partição, validação, recusas. O que o GPS deriva aparece antes do ato: a prévia mostra o grupo e "para completar"; a prioridade do marco terminal é declarada, e não derivada em silêncio (T-007) |
| V. Qualidade e simplicidade | A prioridade age num ponto só (a ordem), e os consumidores a herdam; a comprovação reusa o Resultado em vez de ato novo. Rastreabilidade por `rastreabilidade.md` (nas tarefas) |
| VI. Jornada | Cenário de ponta a ponta pela interface (quickstart §2 a §5): compor, inscrever pelo portal, consolidar, cortar, publicar, convocar |

**Re-check depois do desenho**: passa. Nenhuma violação a justificar.

## Project Structure

### Documentation (this feature)

```text
specs/204-grupos-de-prioridade/
├── spec.md
├── plan.md              # este arquivo
├── research.md          # T-001 a T-014
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── conteudo-publicado.md
│   └── telas.md
├── checklists/requirements.md
├── tasks.md             # $speckit-tasks
└── rastreabilidade.md   # $speckit-tasks
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── shared/canonical.py                       # SCHEMA_VERSION 30
├── publicacoes/
│   ├── domain/elevacao.py                    # degraus 30 (raiz, marco, Etapa)
│   ├── application/publish_edital.py         # serialização
│   ├── application/retificacoes.py           # _recusar_grupos_mudados_apos_envio
│   └── infrastructure/pdf.py                 # cláusula dos grupos
├── editais/
│   ├── models/                               # GrupoDePrioridade; dois booleanos
│   ├── migrations/0039_grupos_de_prioridade.py
│   ├── application/grupos.py                 # atualizar_grupos (novo)
│   ├── application/draft.py                  # booleanos no replace_draft
│   ├── application/reaproveitamento.py       # copiar_conteudo
│   ├── domain/reaproveitamento.py            # remapear a identidade dos grupos
│   ├── domain/validation.py                  # T-008
│   └── domain/mutabilidade.py                # T-009
├── inscricoes/
│   ├── models.py, migrations/0012_grupo_da_inscricao.py
│   └── application/rascunho.py, submissao.py
├── classificacao/
│   ├── domain/desempate.py                   # a partição por grupo
│   ├── domain/universo_classificavel.py      # o grupo efetivo no preparar
│   ├── domain/universo.py                    # participantGroups no comparar
│   ├── application/calculo.py, emissao.py, reproducao.py, corte.py, previa.py
│   ├── domain/cenarios_da_previa.py
│   └── migrations/0008_grupo_na_posicao.py
├── resultados/
│   ├── models.py, migrations/0009_grupo_comprovado.py
│   └── application/consolidacao.py
├── recursos/application/julgar.py            # o sucessor carrega o grupo
├── convocacao/application/convocar.py        # fundamento com o grupo
├── divulgacao/domain/inscricoes.py, conteudo.py
├── interface/ (forms.py, views.py, templates, static/interface/…)
└── portal/ (views.py, templates/portal/inscricao.html, static/portal/portal.css)

backend/tests/
├── unit/classificacao/test_prioridade_por_grupo.py
├── contract/test_elevacao_degrau_30.py
├── integration/grupos/…                      # composição, inscrição, corte, comprovação, convocação
├── referencia_sintetica.py                   # segundo modelo, com grupos
└── migrations/test_migrations.py             # contagens
```

**Structure Decision**: o monólito existente; nenhum app novo. O comando dos grupos mora em
`editais/application/`, ao lado de `anexos.py` e `validade.py`.

## Fases

1. **Incremento A — a regra (P1: histórias 1, 2 e 3)**: grupos no Edital (tabela, comando, degrau 30,
   validação, Retificação, documento); escolha na inscrição; a partição na ordem, o grupo na posição e
   no universo; o marco terminal obrigatório; motivo do corte; listas por grupo; prévia. Com ele, o
   modelo 5 já pode ser composto — falta só a comprovação.
2. **Incremento B — a reserva (P2: história 4)**: o fundamento da convocação com grupo e sequência; a
   frase da precedência no documento; o cenário SC-4606 e os de reversão. Quase só prova e texto: a
   precedência já sai da T-001.
3. **Incremento C — a comprovação e os modelos (P3: histórias 5 e 6)**: a coluna do Resultado, a
   consolidação, o recurso, a obsolescência; o modelo sintético com grupos.
4. **Depois, fora desta feature**: a volta dos modelos 5 e 7 ao catálogo, cada um no PR próprio, com a
   revisão de domínio respondida (a M5-6 já respondida por esta spec); e a confirmação, pela
   procuradoria, da precedência da reserva (FR-10829).

## Complexity Tracking

Nenhuma violação da Constituição a justificar.
