# Plano: a retenção e a página "Dúvidas dos visitantes" (258)

Dois PRs, uma migration (`duvidas/0007`), duas tabelas de contagem que **não** são append-only. Nenhuma permissão, variável, serviço ou rotina agendada.

| Entrega | Onde |
|---|---|
| 1. A retenção | `duvidas/domain/retencao.py` (prazos), `duvidas/models.py` (`UsoDoAssistente`, `ParteConsultada`), `duvidas/application/uso.py` (soma, exclusão e leitura), `limpar_registros_expirados`, a validade da conversa em `portal/assistente.py`, a situação do `RA-12` |
| 2. A página e as mensagens | `interface/duvidas_dos_visitantes.py`, o template e a folha dela, o link na linha do assistente, as duas frases do painel |

**Constituição:** nada disto é dado normativo. As contagens mudam, e por isso não entram em `TABELAS_APPEND_ONLY`.
