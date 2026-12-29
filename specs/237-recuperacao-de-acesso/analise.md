# Análise de consistência: Recuperação de acesso (237)

28/12/2026, antes da implementação. Duas passadas do analisador e duas de um revisor independente, que leu os artefatos e o código sem o contexto de quem os escreveu.

## Resultado

| | Primeira passada | Depois das correções |
|---|---|---|
| Críticos | 0 | 0 |
| Altos | 3 | 0 |
| Médios | 8 | 0 |
| Baixos | 5 | 0 |
| Requisitos sem tarefa | 0 de 32 | 0 de 32 |
| Violação da Constituição | 0 | 0 |

A segunda passada deu 15 dos 16 por fechados e apontou mais cinco acertos de redação e de ordem de trava, já feitos. Ninguém reconferiu estes cinco.

## Os três altos, e o que mudou

1. **Quem já tinha entrado com o e-mail novo não veria o convite.** A retomada fazia a própria consulta. Agora ela pergunta à mesma regra da entrada (D-001).
2. **Um convite deixado aberto noutro computador entraria na conta depois da recuperação, sem código nem CPF.** A sessão passa a nascer com o instante da prova do e-mail, e não com o de agora (D-003).
3. **Um segundo e-mail da conta vazia viraria o principal, sem ninguém o ter aprovado.** Só o e-mail aprovado passa (FR-13931).

## Conferido à mão

- **Requisitos que se contradizem:** um, entre a FR-13931 e a FR-054 da `010`; resolvido, e na tabela da spec.
- **Casos de borda sem tarefa:** EC-1, EC-2 e EC-7, de propósito. São organização da equipe, procedimento e risco assumido.
- **Specs anteriores:** `010`, `066`, `181` e `236` mudam, todas na tabela da spec. A `182` não muda de regra, só de endereço do aviso.
- **Inscrições, convocações e comunicações:** nenhuma inscrição, ordem ou prazo é tocado. As comunicações mudam só de destino, e só quando o e-mail saiu da conta.
- **Complexidade:** o revisor não achou excesso na tabela, nas permissões nem nas duas colunas. Saiu do plano o código do PR #768 que perde a função com a D-001.
- **Números:** a faixa da `237` está livre na `main`, nas branches e em todas as worktrees.

## Depois da implementação

Uma revisão independente do código, em 28/12/2026, não achou caminho de tomada de conta em uso normal. Achou sete pontos:

- **Um alto, corrigido:** a trilha da unidade não mostrava quem pediu, aprovou ou encerrou uma recuperação. Os eventos eram gravados, e a tela os filtrava.
- **Três janelas de corrida, de milissegundos, corrigidas:** a sessão, o e-mail que entra e o instante do corte se releem com a conta travada.
- **Dois de tela, corrigidos:** a aprovação vencida aparecia como pedido em aberto, e o comprovante podia nomear o e-mail errado.
- **Um deixado para o procedimento:** a pessoa que acrescenta o e-mail novo de dentro, por um aparelho ainda aberto, entra por ele sem efetivar o pedido. Os e-mails antigos ficam, e a orientação na tela manda removê-los.

## O que a análise não cobre

- O PR #768 está em homologação e pode mudar. Reconferido em `3360dca76`: nenhuma função usada mudou de forma, três linhas citadas foram corrigidas, e a página passou a aproveitar o aviso de segunda conta que ele trouxe. A T001 reconfere de novo.
- O conteúdo jurídico.
