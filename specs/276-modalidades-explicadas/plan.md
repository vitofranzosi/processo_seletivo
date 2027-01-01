# Plano da 276

Sem migration, rota, permissão nem configuração.

| Parte | Onde |
|---|---|
| Os cartões, a frase e a confirmação no lugar | `portal/templates/portal/inscricao.html`, `portal/views.py::_modalidades_ofertadas` |
| Guardar por toque e por teclado | `portal/static/portal/modalidade.js` |
| A consequência na revisão | `portal/views.py::_consequencia_da_modalidade` e `revisao.html` |
| O campo na elaboração | `interface/templates/interface/_modalidade.html` e `compor_perfis.html` |
| A reserva sem explicação | `interface/revisao.py` |
