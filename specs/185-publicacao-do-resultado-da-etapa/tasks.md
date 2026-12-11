# Tarefas — Publicação do resultado da Etapa de Avaliação

## Preparação e fundação

- [x] T001 Implementar a declaração normativa e migração aditiva em `backend/processo_seletivo/editais/models/etapas.py`, `editais/application/draft.py` e `publicacoes/application/publish_edital.py`, com validação e compatibilidade histórica (FR-8700, FR-8701).
- [x] T002 Criar cadeia, linhas e documento da divulgação própria em `backend/processo_seletivo/divulgacao/models.py`, com migração, gatilhos e provisionamento em `backend/processo_seletivo/seguranca/papeis.py` (FR-8709).

## História 1 — Compor e convocar

- [x] T003 [US1] Oferecer Sim e Não na composição, expor a previsão na revisão e no Edital e validar Cronograma e Retificação em `backend/processo_seletivo/interface/forms.py` e `backend/processo_seletivo/editais/domain/validation.py` (FR-8700, FR-8701).
- [x] T004 [US1] Expor a relação congelada dos convocados na página pública com a orientação e projeção mínima, integrando `backend/processo_seletivo/agendamento/application/publicar.py` ao portal (FR-8702, FR-8710).

## História 2 — Publicar a preliminar e abrir o recurso

- [x] T005 [US2] Projetar e confirmar a preliminar com recorte de convocados, validação da prévia, PDF/A e trilha em `backend/processo_seletivo/divulgacao/application/` (FR-8703, FR-8704, FR-8709, FR-8710).
- [x] T006 [US2] Expor a confirmação na gestão, o ato público e seu histórico em `backend/processo_seletivo/interface/` e `backend/processo_seletivo/portal/` (FR-8703, FR-8709).
- [x] T007 [US2] Ancorar a janela, visibilidade e protocolo da contestação na linha publicada em `backend/processo_seletivo/recursos/application/interpor.py` e `backend/processo_seletivo/portal/views.py` (FR-8705).

## História 3 — Comunicar e publicar a definitiva

- [x] T008 [US3] Expor a decisão individual no portal e aferir julgamentos e reavaliações pendentes em `backend/processo_seletivo/recursos/application/selectors.py` e `backend/processo_seletivo/portal/` (FR-8706, FR-8707).
- [x] T009 [US3] Publicar a definitiva completa e sucessão motivada com histórico pela gestão em `backend/processo_seletivo/divulgacao/application/` e `backend/processo_seletivo/interface/` (FR-8707, FR-8709).
- [x] T010 [US3] Usar a definitiva nos atos dependentes em `backend/processo_seletivo/classificacao/application/emissao.py`, `backend/processo_seletivo/divulgacao/domain/publicabilidade.py` e `backend/processo_seletivo/convocacao/application/convocar.py`, incluindo convocação em lote (FR-8708).

## Verificação e convergência

- [x] T011 Cobrir configuração, publicação, proteção do histórico, autorização, concorrência e regressão nos recortes legados em `backend/tests/` (SC-3020, SC-3021, SC-3022, SC-3025).
- [x] T012 Demonstrar o fluxo completo de duas Etapas, retorno à reserva e consumo da definitiva conforme `specs/185-publicacao-do-resultado-da-etapa/quickstart.md` (SC-3023, SC-3024).
- [ ] T013 Executar lint, checks e suíte PostgreSQL pelo `backend/Makefile` e confrontar a entrega com todos os requisitos.

Os fundamentos precedem as três histórias. A convocação publicada é a referência da preliminar,
e a preliminar abre o prazo da fase que precede a definitiva. A verificação final depende da
integração das três histórias.

## Convergência

- [x] T014 Mostrar os vínculos do Cronograma na revisão e no documento do Edital e identificar a convocação de origem e o prazo na prévia em `backend/processo_seletivo/interface/revisao.py`, `backend/processo_seletivo/publicacoes/infrastructure/` e `backend/processo_seletivo/interface/templates/interface/resultados_da_etapa.html` (FR-8701, FR-8709).
- [x] T015 Conferir a definitiva quando o marco usa sorteio cuja Etapa de habilitação lê o desfecho da verificação, preservando a referência da ordem em `backend/processo_seletivo/sorteios/application/relacao.py` e `backend/processo_seletivo/sorteios/application/sorteio.py` (FR-8708).

## Verificação local de 26/11/2026

- PostgreSQL isolado, quatro workers: 780 testes passaram nos componentes afetados, incluindo
  a jornada da verificação e as regressões de divulgação, classificação, sorteio e recursos.
- PostgreSQL isolado, verificação de privilégios: quatro testes passaram para as duas novas
  tabelas append-only.
- O Ruff passou nos arquivos alterados e o check do Django passou. A verificação global
  continua aberta. O lint e a conferência de migrações sinalizaram pendências que abrangem
  modelos de Processo, Comissão e Perfil fora das alterações da Spec 185. A suíte global
  apresentou falhas e foi interrompida antes do fim. A reprodução em série parou na
  distribuição de avaliações de uma agenda datada em 23/11, com 707 testes aprovados
  e 15 pulados até a primeira falha.
