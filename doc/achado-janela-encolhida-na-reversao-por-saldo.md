# Achado — por saldo, a cessão encolhe a janela e pode tirar a vaga de quem habilitou

**Encontrado em**: 26/12/2026, na segunda revisão independente da destinação da vaga
([`155`](../specs/155-destinacao-da-vaga-sem-concorrente/spec.md)), nas sondas V21 e V25.

**Estado**: **registrado, não decidido.** O defeito é anterior à `155` e só existe na reversão **por saldo**,
cuja condição espera a escolha do usuário (D-015 da `155`). Nada foi mudado nela.

## O cenário

A PPI tem 2 vagas. Na ordem dela, X é o 1º e foi eliminado; Y é a 2ª e está habilitada.

1. A apuração dá 2 vagas, 1 ocupada (Y) e 1 a ocupar. Por saldo, ela cede essa vaga à ampla na mesma hora,
   e fica com 1 vaga.
2. Quem é titular se decide pelas primeiras posições da ordem, tantas quantas as vagas. Com 1 vaga, a única
   posição de titular é a de X, que não ocupa nada.
3. Y deixa de ocupar. A apuração gravada continua dizendo "1 ocupada", mas a convocação já não a chama como
   titular; e, se a lista for reapurada por qualquer motivo, a vaga de Y também é cedida à ampla.

## Por que não apareceu antes

O número gravado na primeira apuração está certo, e só a reapuração, ou a chamada, usa a janela encolhida.

## A correção sugerida pelo revisor

Recortar a janela sobre as vagas **antes** das cedidas, e não sobre as que sobraram: a vaga cedida é a que
ninguém ocupava, e quem ocupa a outra continua no lugar dele. É o que a `155` faz com a vaga que a comissão
destina por ato próprio, na reversão por esgotamento (`ApuracaoDeOcupacao.janela`).

Aplicá-la por saldo muda quem ocupa vaga em Edital já publicado, e por isso vai junto da resposta à D-015.
