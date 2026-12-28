# Roadmap da classificação explicável

*De 27/12/2026, a partir do [estudo](estudo-classificacao-explicavel-2026-12-27.md) e da decisão do usuário no mesmo dia. Os três
incrementos ficam no planejamento. Cada um tem aprovação própria, e nenhum autoriza código do seguinte.*

| Ordem | Incremento | Estado | Depende de |
|---|---|---|---|
| 1 | **A lista se explica** | aprovado em 27/12/2026 e implementado na spec [`228`](../specs/228-classificacao-que-se-explica/spec.md); [evidências](evidencias-classificacao-explicavel-2026-12-27.md) | — |
| 2 | **O que mudou** | implementado em 27/12/2026 na spec [`229`](../specs/229-o-que-mudou-no-calculo/spec.md); [evidências](evidencias-o-que-mudou-2026-12-27.md) | 1 na `main` |
| 3 | **Uma pessoa, do começo ao fim** | implementado em 27/12/2026 na spec [`230`](../specs/230-uma-pessoa-do-comeco-ao-fim/spec.md); [evidências](evidencias-uma-pessoa-2026-12-27.md) | 1, e o que a comissão disser ao usá-lo |

Os desenhos dos três estão nos [protótipos](estudo-classificacao-explicavel-2026-12-27/prototipos.html).

## Incremento 2 — O que mudou

**A pergunta.** "O cálculo mudou desde que você abriu a ordem": mudou o quê, e com que efeito?

**Hoje.** O GPS recusa a gravação do cálculo que mudou, e não diz quem entrou, quem saiu da faixa nem por quê. No teste de
27/12, uma nota consolidada no meio da conferência tirou uma pessoa da faixa, e a página não citou ninguém.

**O que entra**
- Na conferência e na recusa, quem mudou de nota, entrou ou saiu, e quem mudou de lado na faixa prevista. O resto, em contagem.
- A causa: resultado consolidado, recurso, inscrição cancelada ou Retificação.
- O mesmo no gesto de todas as listas.
- Na ordem obsoleta, o efeito na faixa. O incremento 1 já lhe deu os nomes.

**Como.** O formulário leva um retrato da leitura, assinado pelo servidor (2 KB com 62 pessoas, 77 KB com 2.000). Ele só mostra a
diferença; quem decide se grava continua sendo a assinatura de hoje. Sem tabela nova e sem rascunho.

**Pronto quando** o teste de 27/12 for refeito e a página nomear as duas pessoas e o motivo.

## Incremento 3 — Uma pessoa, do começo ao fim

**A pergunta.** "Por que fulana não está na lista?", "por qual lista ela entra?". É como o candidato e o recurso perguntam.

**O que entra**
- O percurso de uma inscrição: cada Etapa, cada classificação em cada lista, a faixa, a ocupação e a convocação.
- O cruzamento pessoa a pessoa entre a reserva e a ampla: quem está nas duas faixas e por qual lista entra.
- Na página do corte, por qual outra lista segue quem está "Fora da faixa" (achado A4 do estudo).
- A ordem sorteada, explicada **só depois do sorteio**: a spec 021 proíbe prévia da ordem com a semente conhecida.

**Decisões a tomar antes**
1. **Quem abre.** A ficha da inscrição pede a permissão do Gestor, e quem só preside não a tem. A recomendação do estudo é abrir o
   percurso pela lista, com a porta da classificação.
2. **Que dados aparecem.** O percurso junta numa página o que hoje está em várias.
3. **Se serve de base à instrução do recurso**, e com que limite para quem julga.

**Pronto quando** a comissão responder, pela página e sem ajuda, por que uma pessoa eliminada, uma fora da faixa e uma cotista
que entra pela ampla estão onde estão.
