# Quickstart: validar a vaga acrescida com modalidades

## Suíte, em banco isolado

```bash
cd backend && uv sync --extra dev
TEST_DB_ENGINE=postgresql LC_ALL=en_US.UTF-8 DB_USER=$USER DB_RUNTIME_USER=$USER \
  POSTGRES_USER=$USER POSTGRES_PASSWORD= DB_NAME=ps184 \
  uv run pytest -q tests/unit/ocupacao/test_sequencia.py tests/integration/ocupacao/test_acrescimo_no_perfil.py \
  tests/integration/convocacao/test_chamada_externa.py tests/interface/test_acrescimo_no_perfil.py
```

Os cenários cobertos, cada um com teste nomeado em `rastreabilidade.md`:

1. Acréscimo único de 5 e acréscimos de 1 + 4 dão as mesmas efetivas por recorte (SC-3001).
2. Desfazer 1 vaga de um acréscimo anterior devolve a posição dele; o acréscimo seguinte a consome; as
   convocações do acréscimo posterior continuam (D-005, FR-8620).
3. Desistência devolve a vaga ao mesmo recorte e não consome posição (FR-8610).
4. Cotista 1ª da ampla, sem chamada: titular da ampla pela vaga acrescida e fora da PPIQ (FR-8613).
5. A mesma cotista já convocada na PPIQ: o acréscimo na ampla é recusado com `prevalencia_pendente`,
   nomeando-a; acréscimo que não a alcança segue (FR-8632).
6. Vaga destinada à PcD sem ninguém na ordem: fica faltando, a prévia cita a D-009; com reversão
   declarada, a apuração a cede pela regra da `016` (FR-8611).
7. Chamada externa com data passada: o prazo corre da data do ato, o desfecho de não atendimento é
   aceito, nada é enviado; a segunda chamada da mesma pessoa noutro recorte é recusada (FR-8624).
8. Perfil só com a linha geral: o acréscimo da `097` funciona como antes (FR-8618).
9. Sem permissão, repetição pela mesma chave e prévia vencida (FR-8621, FR-8617).

## Pela interface, num banco de demonstração descartável

1. Subir o `runserver` contra um banco próprio (`DB_NAME=ps184_demo`), com o seletor de identidade.
2. Publicar um Edital de cadastro de reserva com quadro ampla + PcD + PPIQ, zero vagas, inscrições e
   ordem vigente nos três recortes (helpers dos testes num shell, como o `levar_a_publicacao`).
3. Ocupação do marco → *Transcrever a sequência do Edital* → `AMPLA`, `PCD`, `AMPLA`, `PPIQ`, `AMPLA`,
   regra *recomeça*, fundamento *"item 10.5"* → conferir → registrar.
4. *Acrescentar vagas* → 5, origem e fundamento → conferir as cinco linhas → confirmar.
5. Convocação de cada recorte: o titular aparece e é convocável.
6. Desfazer 1 vaga do lote; acrescentar 1 de novo e ver a posição devolvida voltar.

Nada disso toca dado real, publica ato ou envia comunicação: a chamada externa não envia, e a
convocação por publicação não publica no site.
