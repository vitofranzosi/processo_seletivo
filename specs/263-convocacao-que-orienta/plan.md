# Implementation Plan: A Convocação que orienta sem repetir

**Input**: [spec.md](spec.md)

Sem migration, permissão, script nem rota nova.

| Parte | Onde |
|---|---|
| A frase da situação e as ações | `interface/agora_na_convocacao.py`, sobre o índice da `143` |
| O que a vaga sem candidato pede | `interface/conducao_da_convocacao.py`, `_situacao_da_vaga` |
| Os nomes dos atos | `interface/andamento.py` e `interface/conceitos.py` |
| A página | `convocacao.html` e uma parte por formulário; `telas/centro.css`, reaproveitada, e `telas/convocacao.css` |
| O quadro das pessoas | `interface/quadro_da_convocacao.py`, `_quadro_do_atendimento.html` |

As decisões estão em [research.md](research.md).
