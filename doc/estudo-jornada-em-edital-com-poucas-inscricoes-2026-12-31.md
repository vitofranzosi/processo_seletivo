# Estudo: a jornada em Edital com menos de cinco inscrições enviadas

*31/12/2026. Só estudo: a regra de hoje continua valendo na [spec 266](../specs/266-jornada-de-inscricao/spec.md).*

## O paradoxo

Com 120 jornadas iniciadas, 70 inscrições abertas e 4 enviadas, a seção "Jornada de inscrição" só diz que omite. Quanto pior a conclusão, maior a chance de o relatório esconder o que ajudaria a entendê-la.

## De onde vem a regra, e o que ela protege

A `099` (D-006) e a `100` (FR-2587) omitem o que não é público quando há menos de cinco inscrições **enviadas**. A razão é que quem enviou costuma ter o nome publicado: em quatro inscrições, "uma foi cancelada" quase aponta alguém.

Na jornada há **dois públicos diferentes**, e a regra os trata como um:

| | Quem são | Têm nome publicado? | No exemplo |
|---|---|---|---:|
| Quem enviou | os inscritos | em geral, sim | 4 |
| Quem parou no caminho | quem nunca se inscreveu | não | 116 |

O número de quem parou fala de 116 pessoas que nenhum documento nomeia. O risco está no que se diz sobre as 4.

## O que já se vê hoje

O mesmo relatório mostra, nesse Edital, "4 inscrições enviadas" e "outras 66 iniciadas e não enviadas". Quantas abriram a inscrição, portanto, já se sabe. A seção omitida esconde só o que veio **antes**, que é a parte menos sensível.

## As alternativas

| | O que mostra no exemplo | Problema |
|---|---|---|
| A. Manter | nada | o paradoxo |
| B. Trocar "enviadas" por "iniciadas" na regra | tudo | expõe cancelamento, tempo e começo das 4 |
| **C. Uma regra para cada público** | **as etapas de quem parou, e das 4 só o que já é público** | **mais uma condição a manter** |

## Recomendo a C

**Aparece** quando pelo menos cinco jornadas não se concluíram:
- jornadas iniciadas;
- a tabela até "Abriram a inscrição";
- o principal ponto de interrupção.

**Não aparece** enquanto houver menos de cinco concluídas:
- canceladas, refeitas e ativas;
- tempos;
- novos e recorrentes;
- retomadas.

**As concluídas viram "menos de 5"**, e a taxa, um teto: "menos de 5 de 120 jornadas, abaixo de 5%".

### O cuidado com a subtração

"Concluídas" inclui as canceladas; o "4 inscrições enviadas" do alto da página, não. Mostrar as duas contas exatas revelaria, pela diferença, quantas das poucas cancelaram. Por isso o "menos de 5", e por isso a última linha da tabela também não pode dizer quantas não avançaram: 70 menos 66 devolveria o número.

**Por vaga**, a mesma regra, com o complemento da `100`: omitida uma vaga, a soma das outras não pode entregá-la.

## O que ficaria na tela

| Etapa | Jornadas | Não avançaram |
|---|---:|---:|
| Clicaram em "Inscrever-se" | 120 | 15 |
| Informaram o e-mail | 105 | 10 |
| Confirmaram o código | 95 | 13 |
| Completaram "Seus dados" | 82 | 12 |
| Abriram a inscrição | 70 | a maioria |
| Enviaram a inscrição | menos de 5 | — |

*Os números que não estavam no exemplo são fictícios.*

## O que decidir, e quando

1. **Encarregado de dados:** se o limite de cinco serve também a quem parou, ou se deve ser maior. Vale perguntar junto com o [parecer da 266](../specs/266-jornada-de-inscricao/dados-pessoais.md).
2. **Você:** se a mudança entra antes ou depois do primeiro Edital medido. Recomendo depois: não perde dado nenhum, porque a coleta é a mesma, e o primeiro Edital dirá se o caso acontece.
