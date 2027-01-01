# Plano da 275

Sem migration, permissão nem configuração. Uma rota nova, `portal:guardar-campos`.

| Parte | Onde |
|---|---|
| Anexar ao escolher, esperar e tentar de novo | `portal/static/portal/anexar.js` |
| Guardar ao sair do campo | `portal/static/portal/guardar.js`, `views.guardar_campos` e `rascunho.guardar_campos` |
| Onde o foco volta, e o aviso de que escolher já anexa | `portal/templates/portal/_documentos.html` |
| Esperar antes de recarregar | `portal/static/portal/modalidade.js` |
