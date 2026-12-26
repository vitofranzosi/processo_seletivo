# Implementation Plan: Revisão do não atendimento registrado indevidamente

**Date**: 2026-12-26 | **Spec**: [spec.md](spec.md) | **Research**: [research.md](research.md)

## Summary

Um ato novo torna sem efeito um não atendimento, e outro confirma que ele está certo. Os dois são linhas de **uma** tabela
append-only, `RevisaoDoNaoAtendimento`, no molde de `RenunciaSemEfeito` (`208`). O efeito do registro na vaga é negado por uma linha
nova na porta de efeitos, que já existe. Nada gravado muda.

## Como cada coisa volta ao lugar

- **A chamada.** `selectors.desfecho_de` é a leitura única da vigência: passa a saltar o desfecho tornado sem efeito, e a chamada volta
  a não ter desfecho, ou ao aceite que o não atendimento sucedeu. A última revisão vem anotada em cada desfecho pelo *manager* do
  modelo, numa subconsulta: nenhum leitor paga consulta a mais. O desfecho seguinte continua a cadeia, e o histórico mostra os três.
- **A vaga.** `EfeitoDeOcupacao` ganha a espécie `NEGACAO`, com `nega` apontando o efeito negado. `efeitos_lidos_por`, por onde toda
  conta passa, descarta o par. Por ser efeito novo, a apuração vigente fica obsoleta sozinha, também nas reservadas quando o ato é na
  ampla, e a seguinte sai no mesmo ato pelo caminho de hoje. Apuração antiga relida devolve o número dela.
- **O excesso.** As ocupadas gravadas não passam das vagas (há trava no banco). O que passa fica em `universo["alemDasVagas"]`, e as
  telas da ocupação, do histórico e da convocação o dizem. A conferência conta quem ocuparia, somado a quem tem chamada em aberto,
  contra as vagas menos as declaradas não preenchidas.
- **O prazo.** O de antes (FR-11604). Vencido, a pessoa não envia nada novo; a comissão confere e decide, ou corrige a convocação.

## Leitores do desfecho fora de `desfecho_de` (inventário da D-002)

| Leitor | O que muda |
|---|---|
| `relatorio_do_edital._desfecho_vigente` | passa a usar `desfecho_de` |
| `fluxo._travar_as_inscricoes` | trava também a chamada reaberta |
| `inventariar_desfechos_sem_lastro` | sai o tornado sem efeito e o confirmado |
| `desistencias_na_lista`, `inventariar_desistencias` | só leem desistência: nada muda |
| `renuncia.desfechos` | só desistência: nada muda |
| `integracao_ifes_ads` | continua enviando o não atendimento; a revisão não tem evento no contrato (registro na rastreabilidade) |

## Constitution Check

| Princípio | Como se cumpre |
|---|---|
| II. Integridade normativa | tudo é acréscimo; gatilho e privilégio na tabela nova; o sistema não escolhe quem fica com a vaga |
| III. Segurança e auditoria | a base de quem desfecha, sob a trava do Processo; trilha com hipótese, motivo e situação da resposta |
| IV. Regras explícitas | recusas no comando; a ciência é exigida sob a trava, e não só na tela |
| V. Simplicidade | uma tabela, uma espécie de efeito, a conferência e o quadro que já existem; nenhum painel |

**Migrations**: `convocacao/0014` (tabela e gatilho) e `ocupacao/0008` (espécie e coluna). O total de tabelas protegidas vai de 98 a 99.
