# Contrato: o grupo "Aguardando outros responsáveis"

O que a página mostra, para quem e como. A forma da linha é a da UX-1506 da `196`, com as três
diferenças da UX-2000.

## Quem recebe

| Pessoa | Recebe o grupo? |
|---|---|
| Presidência ativa do Processo | Sim, com as linhas dos Editais desse Processo |
| Gestor da unidade, Processo **sem** presidência ativa | Sim, com as linhas desse Processo |
| Gestor da unidade, Processo **com** presidência ativa | Não para esse Processo |
| Avaliador, membro alocado à conferência, Publicador, Julgador, Elaborador, Homologador, setor da formalização (sem conduzir) | Não, nem o número no resumo |

## O grupo

- `<details id="com_outros" class="grupo-de-atividades com-outros">`, depois de "Aguardando prazo",
  antes das Etapas de avaliação; aberto quando "Requerem sua ação" está vazio, ou com o filtro
  `situacao=com_outros` ou `mostrar=com_outros`.
- Título: "Aguardando outros responsáveis · N · o que você conduz e está com outro papel".
- Sem linha, não é desenhado. Mais de 8 linhas: "Mostrar mais N", como os outros grupos.
- Desenhado também com "Agrupar por Edital": o agrupamento não desfaz este grupo.

## A linha, coluna a coluna

| Coluna | Conteúdo |
|---|---|
| Situação | `↦ Com outro papel` (o sinal é `aria-hidden`; a palavra é o que se lê) |
| O que | o ato da derivação, **sem link**; "Edital NN/AAAA" ou "N Editais"; o lugar; a fase. Fundida: "Ver os N", com cada Edital, o lugar, quem tem a mão nele e o seu "Ver no Centro" |
| Com quem | pílula neutra "com ‹papel›" (`andamento.PAPEIS`, inicial minúscula) e os nomes, separados por "; ". Sem ninguém: `! ‹frase da ausência›`. Ato com os nomes já escritos, ou papel sem base: só a pílula |
| Quando | `termina em DD/MM` ou `terminou em DD/MM`, com a origem; sem data, `—` |
| Ação | link secundário **"Ver no Centro"** → `/gestao/editais/‹id›/?quem=1#qf-‹fase›`: o Centro desenha o bloco aberto (linha de um Edital só) |

## O que a linha nunca diz

"Vencida", "até", "atrasad", "seu prazo", "prazo da comissão", "parado", "há N dias" (SC-4106); o
identificador interno de uma pessoa (UX-2003); botão de ato (FR-10312).

## O resumo e os filtros

- O resumo ganha "N com outros responsáveis", link do filtro `situacao=com_outros`; não aparece com
  N = 0.
- Filtro por Edital: vale para o grupo. Filtro por papel: o grupo fica sob "Presidência" (ou
  "Gestão").
- A opção de Edital diz os atos da pessoa, ou "só em espera", e depois "N com outros
  responsáveis" quando o Edital tem linhas no grupo; o Edital só com linhas no grupo diz só "N com
  outros responsáveis".
- A opção de papel da condução que só tem linhas no grupo diz "só com outros responsáveis".
- O grupo não conta para a base única do título, para a pílula das linhas nem para o limiar de
  "Agrupar por Edital": a MA-1 continua como a `196` a deixou. O **número** de linhas que decide se o
  resumo aparece soma o grupo, como a FR-9850 da `196` diz ("somados todos os grupos").
