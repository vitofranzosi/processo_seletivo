# Tasks: Envio real de e-mail na homologação, com cópia no coletor

**Input**: [plan.md](plan.md), [research.md](research.md)

Caminhos relativos à raiz do repositório. `[P]` = arquivo diferente, sem dependência de tarefa
aberta. A entrega veio antes da spec (ver o Status da [spec](spec.md)); as tarefas registram o que
foi feito, na ordem em que foi feito, e a fase 3 traz os achados da revisão de código.

## Phase 1: O correio de homologação (US1, P1)

- [x] T001 [US1] `backend/processo_seletivo/shared/correio_de_homologacao.py`: o backend que compõe
  coletor e real, com a decisão por mensagem e a cópia em melhor esforço (FR-9700 a FR-9703,
  FR-9710 a FR-9712, FR-9723)
- [x] T002 [P] [US1] `backend/config/settings/base.py`: `CORREIO_COLETOR_HOST`,
  `CORREIO_COLETOR_PORTA`, `CORREIO_REAL_PERMITIDOS` (FR-9730)
- [x] T003 [US1] `compose.yaml`: o `app` usa o correio de homologação e deixa de sobrescrever os
  `EMAIL_*` (FR-9732)
- [x] T004 [P] [US1] `backend/.env.example`: a lista vazia e o comentário (FR-9740)
- [x] T005 [US1] `backend/tests/unit/test_correio_de_homologacao.py`: a lista, o destino, o
  resultado e a configuração, sem rede

## Phase 2: Produção (US3, P2)

- [x] T010 [US3] `backend/config/settings/production.py`: recusa o correio de homologação (FR-9733)
- [x] T011 [P] [US3] `backend/tests/test_configuracao_producao.py`: o caso da recusa

## Phase 3: Achados da revisão de código (US2, US3)

- [x] T020 [US2] `open()` abre também o real quando há lista, e fecha o coletor se o real falhar
  (FR-9720 a FR-9722; D-004)
- [x] T021 [US2] `backend/tests/integration/avisos/test_despacho_falhas.py`: o real que não abre
  vira `ConexaoNaoAbriu`, sem tentativa (SC-3501)
- [x] T022 [P] [US2] testes da sessão única e da abertura que falha (SC-3502); conferido que falham
  sem a T020
- [x] T023 [US3] `base.py`: recusa na carga o coletor ausente e a lista sem `EMAIL_HOST`; porta
  vazia vale 1025, inválida nomeia a variável (FR-9730, FR-9731; D-005)
- [x] T024 [P] [US3] `.env.example`: os `EMAIL_*` valem também fora do compose (FR-9740)

## Phase 4: Spec e documentação

- [x] T030 `specs/195-correio-real-em-homologacao/`: spec, plan, research, quickstart, tasks,
  rastreabilidade e checklist
- [x] T031 [P] `backend/tests/test_compose_do_correio.py`: o compose e o `.env.example` (FR-9732,
  FR-9740)
- [x] T032 [P] citações da `195` no código, nos testes e no compose
- [x] T033 [P] `README.md`: a linha da `195` na tabela de incrementos
- [x] T034 `doc/estudo-envio-real-de-email-2026-12-17.md`: a §5 aponta a spec (FR-9741)

## Validação

- [x] T040 Prova contra o SMTP institucional no compose local: conexão, STARTTLS, conta e
  `sendtestemail` aceitos, cópia no Mailpit, mensagem recebida na caixa (SC-3500)
- [x] T041 Atualização da homologação pela ordem do [quickstart](quickstart.md), e a jornada do
  código de acesso com um endereço da lista e um fora dela no CEF-GPS — feita em 17/12, depois do
  merge (#630): configuração carregada e conexão aceitas no servidor; o código pedido no portal
  chegou na caixa de entrada institucional, fora do spam, e no Mailpit; o de um endereço fora da
  lista, só no Mailpit; o despacho dos avisos roda sem erro, ainda sem aviso pendente que exercite
  a conexão real
