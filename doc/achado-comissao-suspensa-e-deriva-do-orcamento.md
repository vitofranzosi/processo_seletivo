# Dois achados da revisão do PR #660 (spec 161), anteriores a ele

Registrados em 21/12/2026, durante a correção dos achados do code review independente do #660
("Quem faz o quê"). Os dois já estavam na `main` (`2ba04624`) antes do PR e **não** foram corrigidos
nele: governança é do usuário, e achado encontrado no caminho vira registro, e não escopo.

## A-1 — A leitura da comissão não considera a pessoa suspensa

**O que acontece.** A derivação do andamento (`127`) lê a presidência por vínculo ativo, e só:
`andamento._presidentes_ativos` filtra `MembroComissao` por `ativo=True, funcao=PRESIDENTE`, e
`Alcance.de` (que decide `responde_pela_conducao`) e `_Leitor._presidencia_ativa` (que usa
`funcoes.tem_presidente`) leem o mesmo. A suspensão de pessoa (`107`, FR-3139) não entra. O mesmo
vale para as alocações à Etapa e à conferência, que a derivação e as telas de distribuição leem
pelo vínculo de comissão ativo.

**Consequência.** Com o único presidente suspenso, a pessoa não tem ator e não consegue praticar
nada, mas:
- o Gestor da unidade continua vendo a condução como "de outro papel", e não como sua: para a
  derivação, o Processo tem presidência ativa (Q-MA-1 da `196`);
- Minhas atividades e o Centro não dizem que a comissão está, na prática, sem presidência.

**O que o #660 fez.** No começo, o resolvedor de responsáveis (`interface/responsaveis.py`) tirava o
presidente suspenso, seguindo a FR-6916 da `161` ("pessoa não suspensa"). Assim o bloco dizia
"Comissão sem presidência" ao lado de um "O que fazer agora" que tratava a condução como da
presidência. Por decisão do usuário, o resolvedor foi **alinhado à leitura atual da derivação**:
na comissão, ele também não tira a pessoa suspensa. Nos papéis da unidade, continua tirando, porque
a tela do ato lê o ator, e a pessoa suspensa não tem ator.

**O que corrigir, quando for decidido.** As duas leituras juntas, num lugar só: `_presidentes_ativos`,
`funcoes.tem_presidente`, a leitura das alocações e o resolvedor. Corrigir uma só reabre a
divergência.

**Resolvido em 26/12/2026 (`227`, FR-12900 e FR-12901), quanto à presidência.** São duas perguntas, e
só uma mudou. **Quem conduz** passou a ter um dono, `funcoes.quem_conduz`, que tira a pessoa sem acesso, e
o leem o Centro, Minhas atividades, "Quem faz o quê", os casos de CPF, o aviso deles e a página do setor;
a tela da comissão diz a suspensão. **A composição** (`funcoes.tem_presidente`: remover, trocar a função, alocar)
continua lendo o vínculo. As alocações à Etapa e à conferência também continuam pelo vínculo, fora da
decisão.

## A-2 — O orçamento do detalhe do Edital subiu sem origem investigada

**O que acontece.** `tests/performance/test_andamento_em_escala.py` prende o número de consultas do
detalhe do Edital nos certames S1 (sorteio) e P1 (pontuação):

| Quando | S1 | P1 | Fonte |
|---|---|---|---|
| 06/11/2026 (R-011 da `127`) | 46 | 57 | o comentário do teste |
| depois da `160` (`1cc1d063`) | 44 | 56 | o comentário do teste |
| `main` em `2ba04624`, 21/12/2026 | **55** | **67** | medido no #660, sem o bloco da `161` |
| com o bloco da `161` (#660) | 60 | 73 | medido no #660 |

Entre a `160` e 21/12, a `main` subiu **11 consultas em cada certame** sem que os tetos (55 e 70)
fossem revistos. No sorteio, já estava **no teto**. O teste prende que o número não cresce com as
inscrições, e isso continua valendo. O que não se sabe é de onde vieram as 11: nenhuma feature
registrou o acréscimo.

**O que o #660 fez.** Subiu os tetos para 72 e 88, que é a medição com o bloco mais a folga de ~20%
que o arquivo usa. O comentário do teste diz o que é do bloco (5 e 6, fixas, com teste próprio) e o
que é deriva anterior, ainda sem origem.

**O que investigar.** Comparar `CaptureQueriesContext` do detalhe nos dois certames entre `1cc1d063`
e `2ba04624`, agrupando as consultas por tabela, para achar as features que acrescentaram leitura:
as candidatas são a `185` a `199`, que acrescentaram naturezas à derivação.

### Investigado em 26/12/2026 (`225`)

Medido consulta a consulta, com a origem de cada uma, sobre a base da `225`:

| Certame | Consultas | Repetidas (o mesmo SQL, com os mesmos parâmetros) | Teto |
|---|---|---|---|
| S1 (sorteio) | 63 | 0 | 75 |
| P1 (pontuação) | 76, e 75 depois do acerto | 7, e 6 depois do acerto | 90 |
| convocação | **185** | 65 | **185** |

**No sorteio e na pontuação, a deriva é leitura nova, e não repetição.** Aparecem entre a `160` e o #660,
no S1: a suspensão das inscrições (`194`), 6 consultas, das quais 5 para saber se a ação cabe; os
comunicados (`192`), 2; o assistente na página pública (`170`), 1; os casos de coincidência de CPF
(`182`), 1. São 10 das 11; a que falta não se atribuiu. Depois delas vieram o bloco da `161` (5) e o "há o que
avisar?" da `198` (2), já registrados. Nenhuma cresce com as inscrições.

**O que se acertou.** As ações do Edital perguntavam duas vezes se a pessoa gere a comissão; perguntam
uma. As outras quatro repetições dessa pergunta, no P1, são de módulos diferentes, e evitá-las pediria um
cache por requisição, que não vale quatro consultas de chave.

**O que ficou, e onde se evita.** Na convocação, `leitura_do_recorte` lê a apuração vigente e as causas de
obsolescência em `contexto_do_recorte`, e `ocupacao_do_recorte` as lê outra vez, na mesma chamada: 17
consultas. Basta `ocupacao_do_recorte` aceitar as duas já lidas. Não se fez na `225` porque o arquivo
estava com outra frente. As demais repetições são da ordem e do corte, relidos por módulos diferentes.
Os tetos não baixaram: a folga do S1 e do P1 é a de ~20% que o arquivo usa, e a da convocação é zero.
