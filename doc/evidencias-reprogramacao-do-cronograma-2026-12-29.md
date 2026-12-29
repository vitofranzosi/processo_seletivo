# Evidências: a reprogramação do Cronograma implementada (244, entrega 1A)

Capturas das jornadas de teste, no produto, com as extrações reais. Os números de Edital são fictícios, e os campos de data saem em mês/dia por causa do navegador de teste.

| Passo | Captura |
|---|---|
| A pergunta na importação, com "reprogramar" escolhido | [1](evidencias-reprogramacao-do-cronograma-2026-12-29/1-pergunta-na-importacao.png) |
| O Cronograma do 154/2025 importado, antes | [2](evidencias-reprogramacao-do-cronograma-2026-12-29/2-cronograma-antes.png) |
| A prévia, com uma data mudada à mão | [3](evidencias-reprogramacao-do-cronograma-2026-12-29/3-previa.png) · [a 375 px](evidencias-reprogramacao-do-cronograma-2026-12-29/3-previa-375.png) |
| O Cronograma, depois | [4](evidencias-reprogramacao-do-cronograma-2026-12-29/4-cronograma-depois.png) |
| O ano errado do 28/2026: a tela pede resposta | [5](evidencias-reprogramacao-do-cronograma-2026-12-29/5-partida-suspeita.png) |
| O mesmo, corrigido | [6](evidencias-reprogramacao-do-cronograma-2026-12-29/6-partida-corrigida.png) |

O fluxo de antes desta entrega está nas capturas `hoje-*` da [auditoria](auditoria-reprogramacao-do-cronograma-2026-12-29.md).

**Integridade.** `backend/tests/interface/test_reprogramar_cronograma.py` tira o retrato de todas as linhas de todas as tabelas antes e depois. Em seis modelos do GPS, sete extrações reais, um derivado de modelo da instituição, um reaproveitado e um composto à mão, só mudam: início e término dos Eventos, a revisão do Edital, quem o editou por último e os dois registros novos da trilha.
