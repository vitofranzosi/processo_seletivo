# Achado — a mesma pessoa ocupa duas vagas do curso

**Data**: 24/12/2026 · **Prioridade**: alta, por decisão do usuário nesta data, com tratamento próprio · **Estado**: respondido em parte

> **Atualizado em 24/12/2026, depois do merge do #733.** O usuário escolheu recusar a segunda chamada, e a
> [`223`](../specs/223-uma-vaga-por-pessoa-no-curso/spec.md) a implementou, com a recusa do segundo aceite para os pares antigos. Continua
> aberta a pergunta de em qual lista a pessoa fica, que é da instituição. O texto abaixo é o do achado, de antes da correção.

Uma pessoa aceita na lista reservada e, depois, na ampla (ou o contrário, com as duas chamadas já em aberto) passa a
ocupar **uma vaga em cada lista**. As duas apurações a contam, e nenhuma fica obsoleta nem acusa conflito.

## Quem perde

A próxima pessoa da reserva, conforme a tela que a comissão ler. Depois do segundo aceite, a apuração da reservada diz "0 a
ocupar", e quem para aí fecha a turma com uma pessoa a menos do que o quadro. A fila, porém, já oferece a próxima como
titular, e o GPS deixa chamá-la. Se ela aceitar, a reservada fica com **dois aceites para uma vaga** e continua contando uma.

*Corrigido em 24/12/2026: a primeira versão dizia que a próxima nunca é chamada. A medição da sessão que trata deste achado
mostrou o contrário, e a conferência aqui, nas duas ordens de chamada, confirmou.*

## A norma

A Resolução CS nº 10/2017 diz que o cotista aprovado dentro das vagas da ampla não é computado nas reservadas (arts. 1º e 2º,
§ 2º). Vale para a pós-graduação. Concorrer nas duas listas não é ocupar duas vagas.

O GPS aplica isso quando as duas listas são apuradas juntas (`016`). Falha quando o aceite da reservada vem antes: a
exclusão corre antes da janela de titulares, e o aceite registrado depois devolve a pessoa à conta (`ocupantes`, em
`backend/processo_seletivo/ocupacao/domain/apuracao.py`).

## Reprodução

- `test_aceita_nas_duas_ela_ocupa_as_duas_vagas_e_vai_uma_vez`, em
  `backend/tests/integration/formalizacao/test_aptidao_em_duas_listas.py`.
- O cenário B2 do [estudo da concorrência concomitante](estudo-concorrencia-concomitante-2026-11-07.md), de 07/11, que
  encontrou o mesmo defeito no banco de demonstração.

## O que falta decidir

**Em qual das duas a pessoa fica.** Nenhuma norma lida responde ao caso sucessivo. A pergunta para a instituição está no
[estudo da aptidão por lista](estudo-aptidao-por-lista-2026-12-24.md), seção 4 das normas. É a QC7 de 07/11 e a D-007 da
`184`.

## O que dá para fazer antes da resposta

| Saída | O que faz | O custo |
|---|---|---|
| **Avisar** | a tela de convocar diz que a pessoa já foi aceita noutra lista, e a ocupação acusa o conflito | a dupla ocupação continua possível |
| **Recusar o segundo aceite** | o GPS não registra o aceite enquanto o primeiro valer, e diz o porquê | a comissão precisa encerrar um dos dois para seguir, o que já é escolher a lista |
| **Recusar a segunda chamada** | como a `184` já faz com a vaga acrescida (`prevalencia_pendente`) | a fila da outra lista para nessa pessoa até haver resposta |

Pular a pessoa na segunda lista não é neutro: faria a ordem dos atos decidir em que lista ela fica. O estudo de 07/11 já
registrou isso, e a escolha entre as três saídas é do usuário.
