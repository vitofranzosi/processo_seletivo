# Plano da 284

Sem migration, permissão, configuração nem dependência. O servidor não muda.

| Parte | Onde |
|---|---|
| A foto vira PDF, e a conferência | `portal/static/portal/foto.js` |
| A janela da conferência | `portal/templates/portal/_foto_do_documento.html` |
| "Tirar foto" e os textos que mudam com o script | `portal/templates/portal/_documentos.html` |
| A entrada na fila | `portal/static/portal/anexar.js` |
