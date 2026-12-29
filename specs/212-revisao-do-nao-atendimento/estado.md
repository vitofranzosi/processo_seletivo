# Estado da 212

**Especificada em 23/12; respondida e implementada em 26/12, sem merge.** Aprovada como spec independente na Q-6 da `211`. A **revisão do não atendimento registrado indevidamente**: um ato append-only, com hipótese e motivo, torna o registro sem efeito e reabre a chamada, porque a sucessão que o domínio já admite não alcança quem entregou tudo e não foi conferido. A vaga de quem foi chamado no lugar não se mexe. Faixa: FR-11600 a 11623, SC-5400 a 5403, UX-3200 a 3202.
