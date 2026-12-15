# Quickstart — o Requerimento de Matrícula dentro da jornada

## Rodar os testes da feature

```bash
cd backend && uv sync --extra dev --extra navegador && uv run playwright install chromium
```

```bash
cd backend && TEST_DB_ENGINE=postgresql DB_USER=$USER DB_RUNTIME_USER=$USER DB_NAME=ps_189 uv run pytest tests/integration/requerimentos tests/interface/test_requerimento_na_jornada.py tests/navegador/test_jornada_do_requerimento.py -n 4 --dist worksteal
```

## Ver no navegador

Um banco de demonstração com o `seed_demo`: o Edital 01/<ano> pede o Requerimento *na inscrição*.
Registre a candidata das fixtures (`registrar(MARIA)` de `tests.fixtures.candidato`), entre com
`m@ex.br` (o código sai no log do servidor) e percorra: *Inscrever-se nesta vaga* → anexar os
documentos → *Preencher o requerimento* → *Guardar e voltar à inscrição* → *Continuar o
requerimento* → aceite → *Enviar requerimento* → *Revisar inscrição* → *Enviar inscrição*.

## Diagnóstico dos registros legados (somente leitura)

```bash
cd backend && uv run python manage.py diagnosticar_atualizacoes_nao_enviadas
```

Lista, por Edital, as cadeias cujo vigente é um sucessor em rascunho de um Requerimento enviado, com
o estado da convocação que o autorizou. Não grava nada. O resultado alimenta a Q-1 da spec.
