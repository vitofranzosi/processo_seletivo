# Plano da 279

Sem migration, rota, permissão nem configuração. O script do toque único (`uma-vez.js`, da `274`) passa a servir também à revisão. Muda `inscricao`, `revisao`, `acompanhamento` e `_de_volta_a_vaga`, em `backend/processo_seletivo/portal/views.py`; as telas da inscrição e da revisão; e a página de recusa do portal, em `backend/processo_seletivo/interface/erros.py`. As decisões estão em [research.md](research.md).
