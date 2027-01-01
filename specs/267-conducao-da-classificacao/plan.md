# Plan: A condução da classificação que orienta sem repetir

Rascunho de 31/12/2026, para a autorização. Nada foi implementado.

## O caminho

A tela passa a ler o que o Centro já calcula, como a Convocação (`263`) e o Sorteio (`264`) fizeram. Não há regra nova.

| Peça | O que faz |
|---|---|
| `interface/agora_na_classificacao.py`, novo | Recebe as providências e as células que a derivação já devolve para aquela classificação. Escolhe a frase, a ação, o que vem depois e o que fica recolhido. Não autoriza, não recusa e não grava. |
| `interface/views.py`, `marco` | Chama a derivação só para aquele Perfil, com `do_edital(perfis=[…])`. O indicador de hoje continua dando os endereços e o alcance dos gestos. |
| `interface/templates/interface/marco.html` e a folha dele | A ordem da UX-5600. |
| `interface/conceitos.py` | O nome do ato conforme haja ou não Etapa seguinte, num lugar só. |

**Por que não um componente comum às três telas.** Convocação, Sorteio e classificação respondem às mesmas perguntas com conteúdos diferentes. A leitura comum já existe, e é a derivação. Um componente genérico de "tela que orienta" seria a arquitetura que o usuário pediu para não criar.

## A troca de nome

"Até onde se chama" aparece em 12 arquivos do código e em 8 de teste. O maior risco é o Centro dizer um nome e a mensagem do comando, outro. Por isso a troca é a primeira tarefa, sozinha num commit, com teste que percorra Centro, Minhas atividades, condução e recusas com e sem Etapa seguinte. As notas já publicadas nas Novidades não mudam.

## O que pode dar errado

| Risco | Como se evita |
|---|---|
| A tela e o Centro divergirem | Teste que compara as duas em cada estado do percurso (SC-10100), sem regra própria na tela |
| Perder uma ação que alguém usa | Lista de destinos por papel, antes e depois (SC-10103) |
| O nome novo esconder uma exceção | O ato que só limita convocação mantém o nome de hoje (FR-17108) |
| Custo | Medir antes de começar, no Edital de treinamento e no de 24 vagas (SC-10105) |

## Ordem do trabalho

1. O nome do ato, num lugar só.
2. A leitura: situação, ação, depois, espera. Com teste por estado e por papel.
3. A tela e a folha, no computador e no celular.
4. Os testes de percurso, os destinos por papel e o custo.
5. Revisão independente, e só então o PR.
6. Guia, treinamento, Novidades e Visão do Sistema, depois do merge.
