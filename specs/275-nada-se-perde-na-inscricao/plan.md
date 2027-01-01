# Plano da 275

Sem migration, permissão nem configuração. Uma rota nova, `portal:guardar-campos`.

| Parte | Onde |
|---|---|
| Anexar ao escolher, esperar e tentar de novo | `portal/static/portal/anexar.js` |
| Guardar ao sair do campo | `portal/static/portal/guardar.js`, `views.guardar_campos` e `rascunho.guardar_campos` |
| Cada item volta sozinho | `portal/templates/portal/_documentos.html` |
| Esperar antes de recarregar | `portal/static/portal/modalidade.js` |
