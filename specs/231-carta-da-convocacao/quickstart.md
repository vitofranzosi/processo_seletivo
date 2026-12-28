# Quickstart: A carta da convocação (231)

```bash
cd backend
PYTEST_ADDOPTS="tests/unit/avisos/test_texto_da_convocacao.py tests/unit/test_apresentacao_dos_emails.py tests/interface/test_carta_da_convocacao.py" make test-pg
uv run python scripts/galeria_dos_emails.py --saida ../doc/galeria-dos-emails/depois
```

À mão: num Edital que convoca por publicação no GPS, abra a conferência, leia o texto do e-mail e clique em "Ver o e-mail como ele chega". Confirme,
rode `manage.py despachar_avisos` e abra a convocação no portal com a pessoa convocada.
