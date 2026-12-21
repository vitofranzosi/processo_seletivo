# Quickstart: verificar o instante do sorteio por data e hora

## Pré-requisitos

- Banco de desenvolvimento migrado (`make preparar`) e um Edital em elaboração com ao menos um Perfil
  e um marco que sorteia — o `seed_demo` serve, ou o helper `levar_a_publicacao` parado antes da
  publicação.
- Servidor com o seletor de identidade (`INTERFACE_SELETOR_IDENTIDADE=true`), na entrada
  `processo-seletivo` do `.claude/launch.json`.

## Testes

```bash
cd backend
uv run python -m pytest tests/unit/interface/test_instante_do_sorteio.py \
  tests/interface/test_instante_do_sorteio_na_composicao.py \
  tests/interface/test_metodo_do_marco.py tests/interface/test_padroes_da_composicao.py \
  tests/interface/test_conferencia_sob_demanda.py tests/unit/editais/test_metodo_sem_a_extracao.py
```

Contra PostgreSQL, como manda o `CLAUDE.md`: `make test-pg` com `PYTEST_ADDOPTS` apontando os mesmos
arquivos.

## Roteiro na tela

1. Abrir a etapa Classificação do Edital. Em "Método do sorteio comum", "Quando a ocorrência
   acontece" é um campo de data e hora, sem exemplo em RFC 3339 (US1, FR-10500, FR-10501).
2. Escolher "outro instante", informar 20/11/2026 20:00 e gravar. O rascunho declara
   `2026-11-20T20:00:00-03:00` (FR-10502).
3. Reabrir: o campo mostra 20/11/2026 20:00 (FR-10503). Gravar sem tocar: o valor continua igual
   (FR-10504).
4. Gravar pelo shell um instante `2026-11-20T21:00:00-02:00`, reabrir — o campo mostra 20:00 — e
   gravar sem tocar: o texto gravado continua com `-02:00` (SC-4302).
5. Clicar em "Conferir na Caixa" com o instante no campo e, depois, com um Evento escolhido e o campo
   vazio: as duas mensagens consideram a data (FR-10507).
6. Apagar o instante com o concurso preenchido e gravar: a recusa nomeia «Quando a ocorrência
   acontece» e não cita `occurrenceAt` nem RFC 3339 (FR-10509).
7. Repetir 1 a 3 no método próprio de um marco.
8. A 375 px, o campo cabe sem rolagem horizontal (UX-2200).
