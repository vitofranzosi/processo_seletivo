# Tasks: Cancelamento da inscrição pela titular

**Input**: [spec.md](spec.md), [plan.md](plan.md), [data-model.md](data-model.md),
[research.md](research.md)

## Fase 1 — Domínio e banco

- [x] T001 `Inscricao.Status.CANCELADA`; constraints (unicidade parcial, CHECK com a cancelada);
  `save()` recusa a cancelada (FR-8904, FR-8906, FR-8908)
- [x] T002 `CancelamentoDaInscricao` append-only no modelo (FR-8905)
- [x] T003 Migration `inscricoes/0010`: esquema, gatilho da Inscrição refeito com a transição exata,
  gatilho dos documentos com a cancelada, gatilho append-only do ato (FR-8906)
- [x] T004 `TABELAS_APPEND_ONLY` + 1; AGENTS.md com o total 84
- [x] T005 `cpf_congelado` considera a cancelada (FR-8910)
- [x] T006 `inscricoes/application/cancelamento.py`: admissibilidade (FR-8900–FR-8903, FR-8929),
  pedido de código (FR-8912), `cancelar` com idempotência, travas e revalidação (FR-8901, FR-8902,
  FR-8907, FR-8914, FR-8915, FR-8916)
- [x] T007 Rascunho: abrir inscrição no Perfil da cancelada cria rascunho novo; a busca da
  existente ignora a cancelada (FR-8908, FR-8921)

## Fase 2 — Desafio

- [x] T008 `DesafioDeAcesso.Finalidade.CANCELAR_INSCRICAO` e `alvo_id`; migration `identidade/0006`
- [x] T009 `desafio.solicitar/validar/estado_atual` aceitam o alvo (FR-8912, D-013). `bloqueio_atual`
  continua por endereço e finalidade, de propósito: a espera entre envios e o teto protegem o endereço,
  e não a inscrição — pedir códigos para duas inscrições não pode dobrar o limite.
- [x] T010 Texto do código de cancelamento (FR-082a da `010`)

## Fase 3 — Portal

- [x] T011 Rotas: consequências (GET/POST pede código), confirmação (GET/POST efetiva), resultado e
  comprovante de cancelamento
- [x] T012 Templates com UX-1100–UX-1103 e estilo em `portal.css`
- [x] T013 Ramos da cancelada: conferência, revisão, vitrine, convite, acompanhamento, recurso,
  comprovante, "Minhas inscrições" (FR-8928)
- [x] T014 Convite para cancelar quando o teto impede (FR-8922)
- [x] T015 Ajuda do portal (FR-8930). O portal não tem página de ajuda; a regra é explicada onde a
  pessoa decide — na conferência da inscrição enviada (quem, até quando, o que acontece, como refazer)
  e na tela de consequências.

## Fase 4 — Efeitos

- [x] T016 Caso dissolvido na aferição e na fila da comissão; cancelamento atualiza o caso (FR-8926)
- [x] T017 Lista da gestão com a seção das canceladas (FR-8924)
- [x] T018 Painéis: `visao_geral`, `supervisao`, ações e andamento (FR-8924)
- [x] T019 Relatório do Edital conta as canceladas à parte (FR-8925)

## Fase 5 — Mensagem e documento

- [x] T020 Aviso de cancelamento a todas as credenciais; FR-084 da `010` revisada; guardião de
  situações (FR-8917, FR-8918)
- [x] T021 Comprovante de cancelamento PDF/A; exemplar no lote da `178` (FR-8919, SC-3105)

## Fase 6 — Emendas

- [x] T022 Notas de emenda em `009`, `010`, `012`, `015`, `148`, `178`, `181`, `182`

## Ajustes do teste manual (15/12/2026)

O roteiro (`roteiro-de-testes-manuais.md`) foi percorrido no ambiente local; o que ele mostrou entrou
nesta mesma entrega:

- [x] T023 Português das telas: "perfil" minúsculo no texto corrido; hora no formato `12h49` nas telas
  e na recusa do prazo, como o comprovante e o aviso
- [x] T024 Gestão: canceladas em ordem de cancelamento; plural do relatório; coluna "Canceladas pela
  titular" na Supervisão por Edital, quando houver
- [x] T025 Caso dissolvido só de leitura (FR-8926): a comissão não instrui nem decide — tela e
  servidor —, a candidata que ficou não é mais cobrada por identificação, a fila não mostra prazo;
  outro envio com o mesmo CPF devolve o caso, sem ato de reabertura
- [x] T026 Situação do caso com nome legível na fila e no detalhe (a `182` mostrava o valor cru), e o
  caminho do Edital até a fila também sem caso em aberto
- [x] T027 O atalho de teste `caso_com_solicitacao` monta o caso com duas identidades, como a
  detecção o abre: com uma só, desde a FR-8926, ele é lido como dissolvido e recusa todo ato. As
  decisões dos testes passam a concluir também sobre a outra pessoa (`conclusao_da_outra`); os
  testes que medem o universo exato, ou a própria dissolução, pedem `outra_identidade=None`

## Testes (rastreabilidade)

| Requisitos | Onde |
|---|---|
| FR-8904–FR-8906, SC-3100 | `tests/integration/inscricoes/test_cancelamento_no_banco.py` |
| FR-8900–FR-8903, FR-8907–FR-8916, FR-8929, SC-3102, SC-3106 | `tests/integration/inscricoes/test_cancelamento.py` |
| FR-8911, FR-8913, FR-8917–FR-8922, FR-8928, FR-8930, SC-3103 | `tests/portal/test_cancelamento_no_portal.py` |
| FR-8923, FR-8926, SC-3101, SC-3104 | `tests/integration/inscricoes/test_cancelamento_efeitos.py`, `tests/integration/coincidencias/test_caso_dissolvido.py` |
| FR-8924, FR-8925, FR-8927 | `tests/integration/inscricoes/test_cancelamento_efeitos.py` |
| FR-8919, SC-3105 | `tests/pdfa/exemplares.py`, `tests/unit/inscricoes/test_comprovante_de_cancelamento.py` |

## Fora desta entrega

- A nota das Novidades do GPS (`novidades/novidades.toml`) entra depois do merge, com o número do PR:
  a regra da `168` é não anunciar o que a `main` ainda não tem.
