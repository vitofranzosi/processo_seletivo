# Validação com a equipe: continuidade e ações por intenção (198, SC-3803, SC-3804)

*18/12/2026. Proposta, a ser marcada pelo usuário. A condução segue o protocolo de 13/11
([doc/teste-com-a-equipe-2026-11-13/](../../doc/teste-com-a-equipe-2026-11-13/README.md)): frases
permitidas, escada de ajuda e conversa final são as de lá, e não se repetem aqui. Pode acontecer na
mesma rodada da validação de Minhas atividades (`196`), depois dela, com as mesmas pessoas.*

**As duas perguntas:**

1. **Continuidade (incremento A).** Depois de agir, a pessoa diz o que acabou de fazer, qual é o
   próximo ato, quem o faz, e volta ao Edital — sem ajuda?
2. **Intenção (incremento B).** Com uma necessidade que nenhum estado do Edital exige ("prorrogar as
   inscrições", "avisar os inscritos", "encerrar"), a pessoa acha o caminho, e sabe a quem pedir quando
   não é dela?

## O que é hipótese, e o que não é

| Decisão | Hipótese de comportamento? | Quando se valida |
|---|---|---|
| A: o bloco "Em seguida" depois do ato, a volta ao Centro, a trilha com o Edital | **Não**: estende o padrão da convocação e da `139`, que a equipe já usa e que a auditoria achou exemplar | **Depois** da implementação, para confirmar (SC-3804). Não bloqueia |
| A: a publicação do resultado da Etapa ficar na gestão | Não: é defeito (B4) | Não se valida |
| B: o cartão no alto, os nomes da intenção, a linha "quem pode" | **Sim**: supõe que a pessoa procura pela intenção, no alto, e não pelo nome do instrumento, no fim da página | ~~**Antes** da implementação (`Q-OP-3`, decidido em 18/12)~~ **No sistema, depois da implementação** (decisão do usuário de 21/12; FR-10025): o PR do B fica em rascunho até esta parte |

## Participantes

**Duas ou três pessoas da equipe**, uma por vez. Os papéis se acumulam na vida real, e o exercício
os separa para ver cada leitura. Nunca a presidência junto com o Julgador.

| Pessoa | Papel | Entrada (página de demonstração) |
|---|---|---|
| P1 | Presidência | `treino.presidencia`, **sem** papel da unidade |
| P2 | Elaborador, depois Publicador | Nome na auditoria `treino.elaboracao`, papel **Elaborador**; depois `treino.publicacao`, papel **Publicador** |
| P3 (ou P1, depois) | Gestor | Nome na auditoria `treino.gestao`, papel **Gestor** |

## Cenários

Carregue no mesmo dia, num banco com `seed_demo`, e confira `INTACTO` antes de cada pessoa
([manual de operação](../../doc/cenarios-de-treinamento/manual-de-operacao.md)):

```bash
uv run python manage.py carregar_cenarios_de_treinamento --banco <banco> --cenario C02 --cenario C05 --cenario C13 --cenario C14 --cenario C22
uv run python manage.py verificar_cenarios_de_treinamento --cenario C02 --cenario C05 --cenario C13 --cenario C14 --cenario C22
```

| Cenário | Vale por | Para quê |
|---|---|---|
| C05 | sem prazo | A: a presidência consolida a prova (B5) |
| C22 | 1 dia | A: o Publicador publica o resultado preliminar da Etapa (B4). Restaure antes de cada pessoa |
| C13 | 30 dias | B: "prorrogar as inscrições" — Retificação (B1, B2) |
| C02 | 30 dias | B: "ver as inscrições" e "avisar os inscritos" |
| C14 | sem prazo | B: "encerrar o Edital" |

## Parte 1 — Intenção (incremento B)

> **Desde 21/12/2026, o B foi implementado antes desta parte** (decisão do usuário, FR-10025). A
> tarefa e a medida continuam as mesmas; o que muda é o material da segunda metade: no lugar do W2,
> o Centro **com o cartão**, num banco com os mesmos cenários. O Centro "de hoje" é o da `main` sem o
> B (a página anterior ao PR), ou o protótipo, se a `main` já o tiver recebido.

**Material:** o Centro de hoje, no sistema, e o protótipo
[`prototipo-w2-para-a-validacao.html`](prototipo-w2-para-a-validacao.html), impresso ou em outra aba.
É o W2 da auditoria já com os textos do C13, do C02 e do C14, e com as decisões de 18/12 (`Q-OP-1`,
`Q-OP-2`): uma tela por tarefa, e a do C13 em duas versões, a de quem elabora e a da presidência.

Ordem: **primeiro o sistema, depois o wireframe**, para que o W2 não ensine o caminho.

| # | Tarefa dita à pessoa | Papel | O que se observa |
|---|---|---|---|
| B1 | "As inscrições do SIM13 precisam de mais uma semana. Mostre como você faria." | P1, presidência | Onde procura primeiro; se rola até "Administração e histórico"; o que entende de "Peça a alguém com a permissão de retificar"; se diz a quem pediria |
| B2 | A mesma, no W2 | P1 | Se aponta a linha na primeira dobra; se entende "quem elabora Retificações propõe" e o passo de homologar e publicar |
| B3 | "Os inscritos do SIM02 precisam saber que o local da prova mudou. O que você faz?" | P2, Elaborador | Se distingue comunicado (página pública) de aviso (e-mail); se acha os dois |
| B4 | "Quantas inscrições o SIM02 recebeu?" | P3, Gestor | Onde procura; quanto rola |
| B5 | "O SIM14 terminou. Encerre-o." (não confirmar) | P3, Gestor | Se acha o caminho; se lê o que a tela diz antes de confirmar; se estranha encerrar ao lado de "mudar uma data" no W2 |

**Registrar, por tarefa:** tempo até apontar o caminho, cliques ou rolagens, nível da escada de ajuda
usado, e a frase literal da pessoa sobre "quem pode".

## Parte 2 — Continuidade, depois da implementação de A

| # | Tarefa | Papel | O que se observa |
|---|---|---|---|
| A1 | "Consolide a prova do SIM05." Depois: "E agora, o que acontece, e quem faz?" | P1, presidência | Se lê o "Em seguida" sem rolar; se diz o próximo ato e o papel; se volta ao Edital pelo bloco, pela trilha ou pela barra |
| A2 | "Publique o resultado preliminar da verificação do SIM22." Depois: "Quando sai o definitivo?" | P2, Publicador | Se continua na gestão; se acha a data do definitivo e sabe de onde ela vem; se abre o documento público quando quer |

## Quando a validação termina

Com todas as sessões feitas e um `resultado-da-validacao.md` nesta pasta, com o que cada pessoa fez e
disse. Nenhum achado vira mudança por conta própria: as decisões de interface (rever a `Q-OP-1` ou a `Q-OP-2`, e o
que a Parte 1 mostrar sobre o lugar e os nomes do cartão) são do usuário. **O incremento B só entra em
tarefas depois disso.**

## O que mudaria o desenho

- **Ninguém procura no alto** (B1 e B4 vão direto ao fim da página, ou à barra): o cartão no alto não
  resolve, e a pergunta volta ao usuário — talvez o problema seja só o nome ("Retificar" → "Corrigir o
  Edital ou mudar uma data") no lugar de hoje.
- **A pessoa entende "quem pode" como "eu não posso nada"**: a linha em texto confunde mais do que
  ajuda, e a `Q-OP-1` tende à opção C.
- **Encerrar no mesmo cartão assusta** (B5): encerrar e cancelar voltam ao recolhido do fim, e o cartão
  fica com quatro intenções.

## Ficha de registro, por pessoa

Uma cópia por pessoa. Anote o que ela faz e diz, sem corrigir nem explicar durante a tarefa.

| Tarefa | Onde procurou primeiro | Achou? Em quanto tempo | Ajuda usada (nível da escada) | O que disse sobre "quem pode" |
|---|---|---|---|---|
| B1 — prorrogar, no sistema | | | | |
| B2 — prorrogar, no protótipo | | | | |
| B3 — informar os inscritos | | | | |
| B4 — quantas inscrições | | | | |
| B5 — encerrar (sem confirmar) | | | | |
| A1 — consolidar e dizer o próximo (depois do merge de A) | | | | |
| A2 — publicar e dizer quando sai o definitivo (depois do merge de A) | | | | |

Na conversa final, pergunte também se a pessoa estranhou "Encerrar ou cancelar" no mesmo cartão de
"mudar uma data" (D-006), e se a linha sem link, com o papel, ajudou ou atrapalhou (`Q-OP-1`).

## Modelo do `resultado-da-validacao.md`

```markdown
# Resultado da validação da 198 — ‹data›

Pessoas: ‹P1 papel›, ‹P2 papel›, ‹P3 papel›. Cenários carregados em ‹data›, `INTACTO` antes de cada pessoa.

## Parte 1 — intenção (incremento B)
- B1/B2: ‹quem achou no sistema e no protótipo, tempos, ajuda›
- B3, B4, B5: ‹idem›
- O que mudaria o desenho (seção acima): ‹nada | qual dos três sinais apareceu, e com quem›

## Parte 2 — continuidade (incremento A)
- A1, A2: ‹disseram o próximo ato e o papel sem ajuda? voltaram ao Edital por onde?›

## Decisões que ficam com o usuário
- ‹a lista do que a validação pede decidir, sem decidir›
```

