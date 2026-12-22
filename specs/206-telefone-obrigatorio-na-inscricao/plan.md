# Implementation Plan: Telefone obrigatório no envio da inscrição

**Branch**: `claude/candidate-phone-required-c43b3e` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

## Summary

O comando `enviar_inscricao` ganha uma recusa: sem telefone válido na inscrição, o envio não
acontece (`phone_required`, 422). Ela vem logo depois da recusa da data de nascimento da `180` e
antes das de documentos, e é a única barreira que decide. Não há migration: a coluna
`Inscricao.telefone` existe desde a `009`, e a regra não vira restrição de banco porque alcançaria as
enviadas de antes.

A validação fica onde já está, em `inscricoes/domain/pessoais.py`, e aperta: DDD existente, o 9 do
celular e a recusa do número de dígitos repetidos. `telefone_valido` continua querendo dizer "vazio
ou válido", que é o que o rascunho aceita; `telefone_serve_para_enviar` é a pergunta do envio.

No portal, "Sua inscrição" troca o rótulo, diz a finalidade e marca o campo como obrigatório. Seguir
para a revisão sem telefone grava o resto, mantém a pessoa na tela e põe o foco no campo. A revisão
mostra a linha do telefone sempre, com "Falta informar" e o caminho de volta, e não oferece o envio
enquanto ele faltar.

O rascunho novo nasce com o telefone da inscrição mais recente da mesma identidade. O rascunho que
não tem telefone — os de antes desta mudança, e os que passaram primeiro pelo Requerimento — recebe
na tela um ponto de partida, sem gravar nada até a pessoa seguir.

Na gestão, o detalhe da inscrição passa a dizer "Não informado". Os geradores de dados e as fixtures
da suíte passam a informar telefone.

## Technical Context

**Language/Version**: Python 3.13, Django 5 (monólito existente)
**Primary Dependencies**: nenhuma nova
**Storage**: PostgreSQL; **nenhuma migration**
**Testing**: pytest contra PostgreSQL (`make test-pg`); as histórias pelo cliente de teste do Django
e pelos comandos; verificação da tela no navegador do painel
**Target Platform**: servidor Linux; portal e gestão no navegador, celular incluído
**Project Type**: web, renderização no servidor; um script estático alterado (`telefone.js`)
**Performance Goals**: uma consulta a mais ao abrir um rascunho novo; uma ou duas a mais ao abrir a
tela de um rascunho sem telefone; nenhuma nas telas da gestão
**Constraints**: CSP sem inline; a enviada é imutável pelo gatilho da `inscricoes/0007`, e nada aqui
escreve nela; a ordem e o texto das recusas existentes do envio não mudam (FR-11005); a escolha de
modalidade continua sendo guardada com o telefone em branco (FR-11002)
**Scale/Scope**: um comando, um módulo de domínio, duas telas do portal, uma da gestão, um script;
três geradores de dados; cerca de quarenta arquivos de teste que enviam inscrição pelo comando

## Constitution Check

| Princípio | Como esta feature o respeita |
|---|---|
| I. Linguagem ubíqua | "telefone", "enviar a inscrição", "não informado"; nenhum termo novo |
| II. Imutabilidade | nenhuma inscrição enviada é escrita; sem `CHECK` e sem preenchimento retroativo (FR-11015, *D-002*); o comprovante das enviadas não muda (FR-11017) |
| II. Nada é excluído | nada sai; a FR-036 da `009` recebe nota com a redação anterior preservada (FR-11018) |
| III. Proteção de dados | finalidade dita na coleta (FR-11019); o telefone continua fora de aviso, mensagem, publicação e relatório (FR-11020); nenhum acesso novo (FR-11021); o pré-preenchimento segue a identidade, e não o CPF (FR-11012) |
| III. Negar por padrão | nenhuma rota nova, nenhuma permissão nova; o detalhe da gestão continua sob a mesma consulta |
| IV. Regras explícitas | a recusa é do comando; a tela e a revisão só a antecipam (FR-11001) |
| V. Rastreabilidade | `rastreabilidade.md` cobre FR-11000 a FR-11024, SC-4800 a SC-4806, UX-2700 a UX-2703 e cada caso-limite |
| VI. Completude de jornada | falta o telefone → a tela diz onde → informa → segue; o rascunho antigo tem o mesmo caminho pela revisão |

Sem violação.

## Project Structure

### Documentation (this feature)

```text
specs/206-telefone-obrigatorio-na-inscricao/
├── spec.md
├── plan.md               # este arquivo
├── research.md           # as escolhas técnicas
├── data-model.md         # nenhuma coluna; as regras
├── contracts/
│   ├── portal.md         # "Sua inscrição", a revisão e o comando de envio
│   └── gestao.md         # o detalhe da inscrição
├── quickstart.md         # o roteiro de verificação
├── tasks.md              # (speckit-tasks)
├── rastreabilidade.md    # (na implementação)
└── checklists/requirements.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── inscricoes/
│   ├── domain/pessoais.py                # DDDs, telefone_valido, telefone_serve_para_enviar
│   └── application/
│       ├── rascunho.py                   # abrir_inscricao nasce com o telefone; telefone_de_partida
│       └── submissao.py                  # a recusa phone_required
├── portal/
│   ├── views.py                          # inscricao (POST e ponto de partida), _pendencias_da_revisao
│   ├── templates/portal/inscricao.html   # rótulo, finalidade, obrigatório, recusa no campo
│   ├── templates/portal/revisao.html     # a linha do telefone e a pendência
│   ├── static/portal/telefone.js         # as duas frases; a marca de erro é do servidor
│   └── static/portal/portal.css          # o campo curto num bloco de largura normal
├── interface/templates/interface/inscricao_detalhe.html   # "Não informado"
├── treinamento/construcao.py             # telefone fictício no envio
└── processos/management/commands/seed_demo.py             # telefone fictício
backend/scripts/semear_cancelamento.py    # telefone fictício
backend/tests/
├── fixtures/candidato.py                 # TELEFONE, a constante de toda a suíte
├── unit/inscricoes/test_pessoais.py      # a validação nova
├── integration/inscricoes/test_envio_sem_telefone.py      # a recusa e a ordem
├── integration/inscricoes/test_telefone_de_partida.py     # o nascimento e a identidade
├── integration/portal/test_telefone_na_inscricao.py       # a tela, a revisão e o passado
└── …                                     # os que enviam pelo comando passam a informar telefone
specs/009-inscricao-simples-documentos/spec.md   # a nota na FR-036 e no SC-UX-001
```

**Structure Decision**: nenhum módulo novo. A regra entra nos três lugares em que a inscrição já
decide — domínio, comando e tela — e os testes novos ficam ao lado dos da `180`, que tem a mesma
forma.

## Complexity Tracking

Nenhuma violação a justificar.
