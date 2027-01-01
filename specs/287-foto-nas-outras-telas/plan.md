# Plano da 287

Sem migration, permissão, configuração nem dependência. O servidor não muda.

| Parte | Onde |
|---|---|
| A foto que fica no campo, sem a fila da inscrição | `portal/static/portal/foto.js` |
| O envio em curso e o fim dele | `portal/static/portal/varios.js` |
| Os textos e o botão da convocação | `portal/templates/portal/_cartao_do_documento_da_convocacao.html`, `_instrucao_do_envio.html`, `_envio_dos_documentos.html`, `_o_que_se_assina.html` |
| A identificação | `portal/templates/portal/_envio_da_identificacao.html`, `portal/forms.py` |
| A instrução e a recusa da identificação, sem "em PDF" | `coincidencias/application/evidencias.py`, `portal/views.py` |
| A janela, com o botão de cada tela | `portal/templates/portal/_foto_do_documento.html` |
