# Exportar e importar Editais entre instalações — material do estudo de 30/12/2026

O estudo está em [`../estudo-exportacao-importacao-de-editais-2026-12-30.md`](../estudo-exportacao-importacao-de-editais-2026-12-30.md).
Esta pasta guarda o que ele usou. **Nada aqui é do produto**, e nada do produto foi alterado.

## `prototipo/`

- `index.html` — o protótipo navegável, num arquivo só. Abra no navegador.
- `telas.html` — as doze telas, com a marcação das telas reais.
- `moldura.html` — a barra lateral da gestão, copiada de uma página real.
- `montar.py` — junta tudo e embute as folhas de estilo do produto: `python3 prototipo/montar.py`.

## `poc/`

A prova de conceito. Código descartável, que só chama comandos da aplicação.

| Arquivo | O que faz |
|---|---|
| `pacote.py` | O arquivo `.gps`: empacotar e abrir, com as conferências de integridade. Sem Django. |
| `comum.py` | A ponte com o GPS, e as duas funções que o estudo mede: `exportar` e `importar`. |
| `origem.py` | A "homologação": aplica um modelo do GPS, anexa um PDF, publica, retifica e exporta. |
| `destino.py` | A "produção": outro banco, outra Unidade; tenta as recusas, importa e publica. |
| `comparar.py` | Compara os dois conteúdos publicados e corre os simuladores do GPS nos dois. |
| `test_poc_certame_equivalente.py` | O certame inteiro, pelos comandos, no Edital ensaiado e no importado. |
| `saida/` | Os arquivos `.gps` gerados e os relatórios das comparações. |

### Refazer

A partir de `backend/`, com o PostgreSQL local (no macOS, `export LC_ALL=pt_BR.UTF-8`):

```bash
P=../doc/estudo-exportacao-importacao-de-editais-2026-12-30/poc
for b in ps_poc_exp_hml ps_poc_exp_prd; do
  createdb $b
  DB_NAME=$b DB_USER=$USER DB_RUNTIME_USER=$USER DB_MIGRATION_USER=$USER DB_ROLE=migration uv run python manage.py migrate
  DB_NAME=$b DB_USER=$USER DB_RUNTIME_USER=$USER uv run python manage.py semear_unidades
done
for m in ingresso-por-titulos-com-reserva ingresso-por-sorteio-com-reserva; do
  POC_BANCO=ps_poc_exp_hml DB_NAME=ps_poc_exp_hml DB_USER=$USER DB_RUNTIME_USER=$USER uv run python $P/origem.py $m
  POC_BANCO=ps_poc_exp_prd DB_NAME=ps_poc_exp_prd DB_USER=$USER DB_RUNTIME_USER=$USER uv run python $P/destino.py $m
  POC_BANCO=ps_poc_exp_prd DB_NAME=ps_poc_exp_prd DB_USER=$USER DB_RUNTIME_USER=$USER uv run python $P/comparar.py $m
done
```

O certame completo roda dentro da suíte, porque usa as fixtures dela. O arquivo entra, roda e sai:

```bash
cp $P/test_poc_certame_equivalente.py tests/integration/editais/
POC_SAIDA=$P/saida TEST_DB_ENGINE=postgresql DB_USER=$USER DB_NAME=ps_poc_exp \
  uv run pytest tests/integration/editais/test_poc_certame_equivalente.py -p no:xdist -q
rm tests/integration/editais/test_poc_certame_equivalente.py
```

Os roteiros recusam qualquer banco que não comece por `ps_poc_exp_`. Os dois bancos foram apagados ao
fim da sessão; `comparar.py` precisa dos `*.origem.json` e `*.destino.json`, que `origem.py` e
`destino.py` regravam.
