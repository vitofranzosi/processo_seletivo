# Implementation Plan: Ajustes na Área do Candidato

**Branch**: `feat/191-ajustes-na-area-do-candidato` | **Date**: 2026-12-16 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/191-ajustes-na-area-do-candidato/spec.md`

## Summary

Duas mudanças no portal do candidato, sem modelo nem migration novos.

1. **Pendência de identificação (182).** A tela "Identificação da inscrição" passa a abrir com um
   bloco de ação que diz o motivo, o que fazer, o prazo e o envio. Os estados sem pendência ficam
   neutros, e o cancelamento da `190` aparece como saída durante a janela dele. "Minhas inscrições"
   redireciona para a pendência uma vez por acesso, e depois mostra as pendências num bloco no
   topo. O selo, a ação do cartão e o link do comprovante passam a nomear a ação.
2. **Data de nascimento (180).** Um script novo, `data.js`, acrescenta máscara e um calendário que
   começa pela década ao campo de "Seus dados". Os limites vêm do servidor. Sem script, o campo é o
   de hoje.

As decisões de desenho estão em [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 (Django 5), templates Django, JavaScript sem build (ES5+ com `<dialog>`)

**Primary Dependencies**: Django; nenhuma dependência nova

**Storage**: PostgreSQL, sem alteração de esquema. Uma chave nova na sessão do Django.

**Testing**: pytest + pytest-django contra PostgreSQL, rodando só os arquivos tocados (decisão do
usuário em 16/12); Playwright (grupo `navegador`) para o calendário e a máscara

**Target Platform**: navegador do candidato, do celular de 375 px ao computador

**Project Type**: monólito web Django (`backend/processo_seletivo`)

**Performance Goals**: o redirecionamento não acrescenta consulta à lista; reusa as ações já lidas

**Constraints**: CSP sem `unsafe-inline` (script e estilo só em arquivo); nada gravado no
armazenamento local do navegador; vocabulário da UX-1161

**Scale/Scope**: 4 templates, 2 views, 1 serviço, 1 módulo de sessão, 1 script novo, 1 folha de
estilo

## Constitution Check

| Princípio | Situação |
|---|---|
| Publicação imutável e append-only | Não toca. Nenhum ato novo, nenhuma tabela nova. |
| Nada é excluído | Não toca. O cancelamento é o da `190`, por ato. |
| Negar por padrão; escopo | A tela da pendência continua em `contexto_do_titular`, que devolve 404 a quem não é titular (FR-9325). O redirecionamento lê só as inscrições da identidade da sessão. |
| Privacidade (LGPD) | A emenda à FR-8461 da `182` é decisão do usuário, com o risco registrado na spec. O teste de vocabulário e de não exposição (D-004) cobra a FR-9301. A data continua fora de log e do armazenamento local (FR-9348). |
| Interfaces claras, acessíveis, com prevenção de erro | É o objeto da feature: UX-1160 a UX-1163. O cancelamento mantém confirmação e consequências da `190`. |
| Rastreabilidade | Requisitos citados nos templates, views e testes; o teste de citações passa. |

Sem violação. Recheck depois do desenho: sem mudança.

## Project Structure

### Documentation (this feature)

```text
specs/191-ajustes-na-area-do-candidato/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/telas.md
├── checklists/requirements.md
└── tasks.md
```

### Source Code

```text
backend/processo_seletivo/
├── coincidencias/application/evidencias.py   # rótulos; pendencias_de_identificacao (D-001)
├── portal/
│   ├── identidade.py                          # a marca do acesso zera em abrir_sessao/encerrar (D-002)
│   ├── views.py                               # inscricoes (D-003), identificacao_da_inscricao (D-006), meus_dados (limites)
│   ├── templates/portal/
│   │   ├── identificacao.html                 # bloco de ação, motivo, estados neutros, cancelamento
│   │   ├── inscricoes.html                    # bloco do topo, selo e ação
│   │   ├── comprovante.html                   # texto do link (FR-9305)
│   │   └── meus_dados.html                    # atributos do campo e o script
│   └── static/portal/
│       ├── data.js                            # máscara e calendário (D-007)
│       └── portal.css                         # acao-da-pessoa, situacao-da-identificacao, calendário

backend/tests/
├── portal/test_pendencia_de_identificacao.py  # US1, US2, US3 (novo)
├── portal/test_evidencia_de_identificacao.py  # ajustes de rótulo e da primeira abertura
├── integration/identidade/test_campo_da_data.py   # atributos, limites e sem script (novo)
└── navegador/test_campo_da_data.py            # máscara e calendário no Chromium (novo)

specs/182-cpf-coincidente-comissao/spec.md     # notas de emenda (FR-8461, UX-1041)
specs/180-data-de-nascimento-no-cadastro/spec.md  # nota de emenda (UX-1000)
README.md                                      # linha da 191
```

**Structure Decision**: tudo no portal existente. O único arquivo de domínio tocado é o serviço de
evidências da `182`, para os rótulos e a ordenação das pendências.

## Complexity Tracking

Nenhuma exceção à Constituição a justificar.
