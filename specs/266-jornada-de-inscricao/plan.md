# Plano da 266

**Input**: [spec.md](spec.md). Uma app nova, `jornada_de_inscricao`, com duas tabelas que **não** são append-only, a da jornada e a dos passos que não se gravaram; uma migration; uma chave. Nenhuma permissão, rota, rotina agendada nem script.

| Parte | Onde |
|---|---|
| A linha e o que a fechada não pode ter | `jornada_de_inscricao/models.py` |
| Os quatro passos do portal | `jornada_de_inscricao/coleta.py`, chamado em `portal/views.py`: `inscrever`, `acesso`, `_entrar`, `meus_dados` e `sair` |
| A conta | `jornada_de_inscricao/leitura.py` |
| O esquecimento | `jornada_de_inscricao/fechamento.py`, na limpeza diária |
| As frases e as omissões | `interface/jornada_de_inscricao.py`, `_jornada_de_inscricao.html` e a folha do relatório |
| A chave | `JORNADA_DE_INSCRICAO` e, em produção, `JORNADA_DE_INSCRICAO_VALIDACAO` |

**Constituição:** nada disto é dado normativo. O Princípio III é o assunto de [dados-pessoais.md](dados-pessoais.md). As decisões estão em [research.md](research.md).
