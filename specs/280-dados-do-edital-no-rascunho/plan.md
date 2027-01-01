# Plano da 280

Uma migration (`inscricoes/0015`): coluna `fatos_do_rascunho`, com padrão vazio, e a restrição que a mantém vazia fora do rascunho. Sem rota, permissão nem configuração nova.

Reaproveita o salvamento da `275` (`guardar_campos` e `guardar.js`). A regra do que cabe e do que ainda vale fica em `backend/processo_seletivo/inscricoes/domain/fatos.py`. As decisões estão em [research.md](research.md).
