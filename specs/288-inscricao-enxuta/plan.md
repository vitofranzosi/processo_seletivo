# Plano da 288

Sem migration, rota, permissão nem configuração. Mudam textos e a folha do portal.

- `backend/processo_seletivo/portal/templates/portal/`: as telas da inscrição. Duas partes novas: `_situacao_do_envio.html`, a situação e o prazo, e `_o_que_o_edital_pede.html`, o texto do Edital de um documento.
- `backend/processo_seletivo/portal/views.py`: o limite de inscrições e a concorrência que falta chegam às telas, e o bloco dos documentos leva a seleção.
- `backend/processo_seletivo/portal/static/portal/`: as frases de `guardar.js` e `reenvio.js`, a pergunta de `trocar-vaga.js`, e as regras da lista em `portal.css`.
