# Implementation Plan: CPF coincidente em todo Edital, sem configuração

**Branch**: `feat/193-cpf-coincidente-em-todo-edital` | **Date**: 2026-12-16 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/193-cpf-coincidente-em-todo-edital/spec.md`

## Summary

Tirar a configuração do tratamento de CPF coincidente e manter a proteção. A regra por Edital
(`RegraDeCpfCoincidente`, a seção da composição, os dois Eventos, o e-mail, as orientações e a
guarda) sai; toda leitura que dependia dela passa a valer para todo Edital. O prazo do envio do
documento passa a ser o período de inscrições vigente, a decisão vale na confirmação e o pedido de
revisão registrado reabre o caso. A porta da participação passa a exigir também o período
encerrado. Coincidências antigas em Editais sem a regra viram caso por comando idempotente. As
decisões técnicas estão em [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13; HTML/CSS do monólito existente

**Primary Dependencies**: Django 5.2, psycopg/PostgreSQL, pytest/xdist; nenhuma dependência nova

**Storage**: PostgreSQL; uma migration (`coincidencias/0003`) que remove a tabela da regra

**Testing**: `make lint check test-pg`; localmente, os diretórios tocados contra o PostgreSQL do
compose (`DB_NAME=ps_193`), e a suíte inteira no CI

**Target Platform**: servidor Linux; portal e gestão em navegador

**Project Type**: monólito modular Django com páginas server-rendered

**Performance Goals**: a aferição universal não pode estourar os orçamentos de consulta já
verificados por teste (T-003)

**Constraints**: snapshot publicado imutável; nada normativo se apaga; CSP sem inline; negar por
padrão

**Scale/Scope**: ~30 arquivos de produção, ~20 de teste, 5 documentos

## Constitution Check

*GATE: aprovado antes da pesquisa e reavaliado depois do desenho.*

| Princípio | Atendimento | Resultado |
|---|---|---|
| I. Linguagem e domínio | Caso, decidido, dissolvido e efeito mantêm as definições da `182`; "decidido" passa a ser terminal. | Aprovado |
| II. Imutabilidade e temporalidade | Versões publicadas e documentos não mudam; a regra antiga fica nas versões antigas, só sem governar. A mudança de comportamento em Edital já publicado é decisão do usuário (D-004), num sistema fora de produção. | Aprovado com registro |
| III. Segurança, dados e auditoria | Nenhuma permissão nova; a remoção do e-mail reduz destinatário; a trilha antiga mantém o rótulo. | Aprovado |
| IV. Regras e consistência | A porta única continua única; a trava ganha uma condição, com código próprio e mensagem própria. | Aprovado |
| V. Qualidade e simplicidade | Remove um modelo, um comando, uma seção de tela e uma validação; acrescenta um comando de manutenção. | Aprovado |
| VI. Jornada demonstrável | Publicar sem configurar, enviar documento no período, decidir e ver a Etapa liberar — tudo pela interface. | Aprovado |

**"Nada é excluído"**: a `0003` remove configuração de rascunho, e não dado normativo — o publicado
vive no snapshot, intacto (T-002). As eliminações de evidência já feitas ficam (T-009).

## Desenho por área

### 1. Composição, publicação e Edital (FR-9500 a FR-9506)

- Sai `coincidencias/application/regra.py`, a seção de `compor_inscricao.html`, `regra_cpf` de
  `forms.py` e `views.py` (contexto, comando, âncora do achado), a validação
  `_coerencia_da_regra_de_cpf_coincidente` e o `Campo` da regra em `validation.py`.
- `publish_edital.py` grava `coincidentCpfRule: None`.
- `draft.py` deixa de preservar e recriar a regra; `reaproveitamento.py` (domínio e aplicação)
  deixa de remapeá-la e recriá-la.
- `revisao.py` deixa de compor a conferência da regra; `retificacao.py` deixa de oferecer os campos
  dela; `modelos.py` deixa de listar o e-mail da regra entre os contatos; `alteracoes.py` fica com os
  rótulos (versões antigas ainda podem ser comparadas).
- `finalidade_de_identificacao` dos documentos exigidos fica (FR-9506).
- Migration `coincidencias/0003_regra_de_cpf_coincidente_sem_leitor` (T-002, emendada na revisão do #625).

### 2. Detecção e caso (FR-9510, FR-9511)

- `casos.atualizar_apos_submissao` sem a condição da regra; a solicitação grava o `id` do Evento
  designado das inscrições.
- Comando `abrir_casos_de_cpf_coincidente --banco [--dry-run]` (T-010), com parâmetro na detecção
  para não preparar aviso ao candidato quando o período já terminou.

### 3. Envio do documento (FR-9520 a FR-9525)

- `evidencias.prazo_da_solicitacao(solicitacao, agora)` lê o período da versão vigente; `enviar`
  recusa fora do período `ABERTO`; `pede_documento` usa a mesma régua.
- `instrucao.solicitar_complementacao` recusa com o período encerrado.
- O texto de orientação é fixo.

### 4. Decisão e revisão (FR-9530 a FR-9533)

- `participacao`: sai `_fim_da_revisao`; `_decisao_vigente_e_completa` sem prazo; revisão pendente é
  manifestação `REVISAO` recebida depois da decisão; `_regra_que_afeta_efeitos` só com o teto.
- `estados.py`: sai `DEFINITIVO` e o sinal `revisao_encerrada`; `ENCERRADOS = {DECIDIDO,
  DISSOLVIDO}`.
- `selectors.py`: sai `_fim_da_revisao` e o "em espera"; `prazo_do_caso` só durante a instrução.
- `revisao.py` (da aplicação): sai a tempestividade e a admissão tardia.
- `atividades.py`, `fila.html` e `acompanhamento.html` acompanham.

### 5. Trava (FR-9540 a FR-9542)

- `AfericaoDaParticipacao.periodo_encerrado`; `exigir_estavel` recusa `PERIODO_ABERTO` antes dos
  casos.
- `andamento.py` trata `PERIODO_ABERTO` como espera.
- `classificacao/calculo.py` e `resultados/prontidao.py` sem a condição da regra.
- Relação do sorteio: o período é conferido antes da porta, para manter a mensagem própria.

### 6. Comunicação e guarda (FR-9550 a FR-9561)

- `notificacoes.py` sem e-mail institucional; textos de `avisos.py` sem canal.
- Sai `eliminar_evidencias_de_cpf_coincidente` e o teste dele.
- `submissao.py`: o teto volta a valer no envio em todo Edital (T-004).

### 7. Documentação (FR-9570 a FR-9572)

- `doc/guia-tratamento-de-cpf-coincidente-2026-12-02.md` reescrito para o fluxo novo.
- README: linha da `182` com a nota da `193`, e linha da `193`.
- `docs/visao-sistema/index.html` (seção `pg-coincidencias-cpf`, avisos e menções aos Eventos da
  regra) e `CHANGELOG-2026-12.md`.
- Nota das Novidades em `novidades.toml`, pela curadoria.
- Notas "Emendado pela `193`" na spec da `182`.
- `preparar_validacao_cpf_coincidente` sem declarar a regra; roteiros da `182` que mandam
  configurá-la.

## Project Structure

### Documentation (this feature)

```text
specs/193-cpf-coincidente-em-todo-edital/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── participacao-e-envio.md
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── coincidencias/
│   ├── application/{casos,evidencias,instrucao,notificacoes,avisos,participacao,revisao,selectors}.py
│   ├── application/regra.py                      # sai
│   ├── domain/estados.py
│   ├── management/commands/abrir_casos_de_cpf_coincidente.py      # novo
│   ├── management/commands/eliminar_evidencias_de_cpf_coincidente.py  # sai
│   ├── management/commands/preparar_validacao_cpf_coincidente.py
│   ├── migrations/0003_regra_de_cpf_coincidente_sem_leitor.py   # novo
│   └── models.py
├── editais/{application/draft.py,application/reaproveitamento.py,domain/reaproveitamento.py,domain/validation.py,domain/modelos.py}
├── inscricoes/application/submissao.py
├── classificacao/application/calculo.py
├── resultados/application/prontidao.py
├── sorteios/application/relacao.py
├── publicacoes/application/publish_edital.py
├── interface/{andamento,atividades,forms,views,revisao,retificacao}.py
├── interface/templates/interface/{compor_inscricao.html,coincidencias/fila.html}
└── portal/templates/portal/acompanhamento.html

backend/tests/
├── builders/coincidencias.py
├── unit/coincidencias/, integration/coincidencias/, contract/test_participacao_efetiva.py
├── interface/test_compor_regra_de_cpf.py          # sai ou vira guarda de ausência
├── unit/editais/test_regra_de_cpf_coincidente.py  # sai
└── unit/editais/test_regra_cpf_publicacao_e_reaproveitamento.py
```

**Structure Decision**: nenhum módulo novo; a mudança fica nos módulos que já leem a regra.

## Complexity Tracking

Sem violação a justificar.
