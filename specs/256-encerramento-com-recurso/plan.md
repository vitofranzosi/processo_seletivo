# Implementation Plan: O encerramento espera o que se deve a quem recorreu

**Input**: [spec.md](spec.md) · **Decisões**: [research.md](research.md)

Sem migration, tela, permissão ou comando novo.

| Parte | Onde |
|---|---|
| Os impedimentos que faltavam, e quais valem para o Processo | `processos/application/pendencias_do_edital.py` |
| A recusa, sob a trava do Processo | `processos/application/finalizacao.py`, `processos/domain/finalizacao.py` |
| A confirmação | `interface/encerramento.py`, `processo_confirmar.html` |
| A divulgação que abriria prazo depois do fim | `divulgacao/application/publicar.py`, `inscricoes.py` |

Reaproveitado: `estado_do_marco`, `prazos_da_analise`, `janela_do_ato`, `reavaliacoes_pendentes` e as frases da `113`.
