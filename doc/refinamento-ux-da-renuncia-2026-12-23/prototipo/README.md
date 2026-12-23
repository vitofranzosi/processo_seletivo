# O protótipo da parte da gestão, e o roteiro das capturas

O portal já está implementado (T054 a T059 da [spec 208](../../../specs/208-renuncia-a-vaga/tasks.md)), e o protótipo dele saiu
daqui. O que resta é o da **gestão** (T060 a T062), que espera o merge da spec 211. Nada desta pasta roda no produto.

| Arquivo | O que é |
|---|---|
| `templates/interface/` | os três templates da gestão com a proposta, no mesmo caminho dos originais. Compare com `diff` |
| `convocacao.css` | as regras que se somariam à folha da convocação |
| `captura.py` | o roteiro que fotografa os estados, a 1280 e a 375 px, e confere no portal 320 px, títulos, nomes e CSP |

Para refazer as capturas, com o grupo `navegador` instalado:

```bash
cp doc/refinamento-ux-da-renuncia-2026-12-23/prototipo/captura.py backend/tests/navegador/test_zz_renuncia_ux.py
```

```bash
cd backend && TEST_DB_ENGINE=postgresql DB_USER=$USER DB_NAME=ps_ux208 RENUNCIA_UX_SAIDA=/tmp/ux/proposta RENUNCIA_UX_PROTOTIPO=$PWD/../doc/refinamento-ux-da-renuncia-2026-12-23/prototipo uv run pytest tests/navegador/test_zz_renuncia_ux.py -n 3
```

Sem `RENUNCIA_UX_PROTOTIPO`, o roteiro fotografa o código como está. Apague a cópia depois. O nome da pessoa na conferência da
comissão é injetado pelo roteiro: é o único dado que a tela de hoje não recebe.

As telas de "Antes" do comparativo são da `main` em `bf3e8c20`.
