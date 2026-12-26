# Tasks: Lembretes e notificações da convocação

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md)

## Fase 1 — A norma e o banco

- [ ] T001 Revisar a FR-084 da `010` para as duas situações novas, com a redação da `179` preservada
- [ ] T002 As origens `LEMBRETE` e `RECEBIMENTO` em `avisos/domain/nomes.py`, os CHECKs, o índice único parcial e a migration `avisos/0011`
- [ ] T003 `tests/test_situacoes_de_mensagem.py`: dezesseis situações, e o caso da revisão da `213`
- [ ] T004 `ENDERECO_DO_PORTAL` nas settings, com o caso da configuração de produção

## Fase 2 — O lembrete (US1, US2)

- [ ] T005 [US1] `avisos/domain/lembrete.py`: o horário previsto, o último instante útil, quando não cabe, e o texto; casos de virada de dia e de vencimento de madrugada
- [ ] T006 [US1] `avisos/application/lembretes.py`: quem recebe, a gravação idempotente e a releitura
- [ ] T007 [US1] `despacho.py` e `despachar_avisos`: gerar antes de selecionar, com a falha no registro da rotina
- [ ] T008 [US2] Casos do prazo corrigido, curto, sem vencimento, do despacho parado e de duas execuções simultâneas
- [ ] T009 [US1] A tela: a situação do lembrete na página da pessoa e o que vai sair na tela da convocação

## Fase 3 — O recebimento (US3)

- [ ] T010 [US3] `avisos/domain/recebimento.py` e `avisos/application/recebimentos.py`, chamados por `documentos.apresentar` e por `requerimentos.preencher.enviar`
- [ ] T011 [US3] Casos: só no último item, sem o Requerimento, de novo depois da pendência, sem palavra de aprovação, falha que não desfaz o envio

## Fase 4 — O que se completa (US4, US5)

- [ ] T012 [US4] A frase do já enviado na mensagem individual da correção
- [ ] T013 [US5] O aviso da `134` com o que não chegou, e o limite do dia comum ao lembrete

## Fase 5 — Verificação

- [ ] T014 A entrega real por SMTP, com duas execuções concorrentes, e as telas no navegador
- [ ] T015 `rastreabilidade.md` e o Status da spec
