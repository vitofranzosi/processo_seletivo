# Como rodar a prova

As pessoas são fictícias. O pytest cria e apaga o próprio banco; nada do produto é alterado.

Pede o PostgreSQL local, os grupos `dev`, `navegador` e `assistente` do `uv sync`, e o Chromium do Playwright.

```bash
DB_USER=<superusuário local> PROVA_SAIDA=/tmp/prova ./rodar.sh
```

- `prova_da_jornada.py`: as 26 pessoas pelas telas. Leva cerca de um minuto e grava `resultado.json`.
- `prototipo_da_secao.py`: a seção proposta dentro da página real. Rode com `ARQUIVO=prototipo_da_secao.py`.
