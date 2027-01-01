# Feature Specification: A jornada do Edital com poucas inscrições

**Feature Branch**: `claude/271-jornada-com-poucas-inscricoes`

**Created**: 2027-01-01

**Status**: direção aprovada pelo usuário em 01/01/2027, sobre o [estudo](../../doc/estudo-jornada-em-edital-com-poucas-inscricoes-2026-12-31.md), que esta spec também corrige. **A coleta em produção continua à espera do encarregado de dados** ([parecer da 266](../266-jornada-de-inscricao/dados-pessoais.md)).

> **Faixa de identificadores.** Abre em **FR-17500**, **SC-10500** e **UX-6000**. A de número 270 é de outra sessão, que usa os blocos imediatamente abaixo destes.

## Por que esta feature existe

Com 120 jornadas iniciadas e 4 inscrições enviadas, a seção "Jornada de inscrição" (`266`) só dizia que omitia. O Edital que mais precisa de explicação era o que menos a tinha.

## As contas que se confundem

| Palavra | O que conta |
|---|---|
| **Inscrição ativa** | enviada e não cancelada. É o "inscrições enviadas" do alto do relatório |
| **Jornada concluída** | chegou ao envio, ainda que cancelada depois. Pode passar das ativas: 4 ativas e 9 concluídas |
| **Cancelada** | enviada, e cancelada pela titular |
| **Reinscrição** | cancelou e enviou de novo. É uma jornada só, e está ativa |
| **Refazendo** | cancelou e está com rascunho novo. Está entre as iniciadas e não enviadas |

## Fora do escopo

O tempo de utilização, que é estudo à parte. O limite de cinco, que é da `099`. As telas de trabalho da gestão (Supervisão e a lista de inscrições), que mostram as canceladas a quem já vê os nomes. O PDF, que não traz a jornada.

## User Scenarios

### US1 — O Edital com poucas inscrições mostra onde as pessoas pararam (P1)

1. **Given** 120 jornadas iniciadas, 70 formulários abertos e 4 inscrições ativas, **When** o Gestor abre o relatório, **Then** lê quantas chegaram a cada etapa, quantas não avançaram e as 4 ativas.
2. **Given** nenhuma ou uma inscrição ativa, **Then** lê o mesmo.
3. **Given** uma vaga com 3 inscrições ativas e 30 desistências num Edital grande, **Then** a linha dela aparece.

### US2 — Do relatório não se deduz nada sobre os poucos inscritos (P1)

1. **Given** um Edital com menos de cinco inscrições ativas, **When** três pessoas se inscrevem e cancelam, **Then** a página do relatório continua **idêntica**, da primeira à última linha.
2. **Given** o mesmo Edital, **Then** nenhum tempo, começo, retomada ou cancelamento aparece, e a página diz por quê.

### Edge Cases

- **Quatro ativas e nove concluídas**: a página fala das quatro ativas, e não diz "menos de cinco concluídas", que seria falso.
- **Só houve quem cancelou**: a seção diz o mesmo que diria se ninguém tivesse vindo, "nenhuma jornada a mostrar", e não que ninguém clicou, que seria falso.
- **Cancelada sem o clique medido, ou numa vaga sem outro movimento**: a página não muda.
- **Menos de cinco ativas e menos de cinco que pararam**: a seção só diz que omite.
- **Cinco ativas**: tudo volta a aparecer, inclusive os cancelamentos.
- **Medição que falhou no Edital pequeno**: a página o diz, sem números.
- **Quem compara a página de ontem com a de hoje** vê o total de ativas cair. Isso já acontecia com o alto do relatório, e continua.

## Requirements

- **FR-17500**: Com menos de cinco inscrições ativas no Edital, a seção MUST mostrar as jornadas iniciadas, as etapas e quantas não avançaram, quando pelo menos cinco jornadas não têm inscrição ativa. Abaixo disso, MUST dizer só que omite.
- **FR-17501**: Nesse Edital, a seção MUST contar as inscrições ativas, e MUST NOT falar em jornadas concluídas.
- **FR-17502**: Nesse Edital, quem cancelou e não refez MUST ficar fora de todas as contas da seção, e a página MUST dizê-lo sempre, ainda que não haja ninguém nesse caso.
- **FR-17503**: Nesse Edital, a seção MUST NOT mostrar tempos, começos, cancelamentos, reinscrições nem retomadas.
- **FR-17504**: Quem decide entre a seção inteira e a reduzida MUST ser o número de inscrições ativas, que a página já mostra, e MUST NOT ser o de concluídas.
- **FR-17505**: Com menos de cinco inscrições ativas, o relatório, na página e no PDF, MUST NOT dizer quantas inscrições foram canceladas, e MUST dizer que não o diz, haja ou não cancelamento, salvo antes de as inscrições abrirem. Emenda a FR-9225 da `190`.
- **FR-17506**: A tabela por perfil de vaga MUST contar inscrições ativas, sem quem cancelou e não refez, em todo Edital. MUST omitir só o perfil com menos de cinco ativas **e** menos de cinco que pararam, com o complemento da FR-2587 da `100`.
- **FR-17507**: No Edital pequeno, a suficiência da medição MUST ser conferida sem quem cancelou e não refez, e a insuficiência MUST ser dita sem números.
- **UX-6000**: O motivo de a seção dizer menos MUST vir antes dos números.

## Success Criteria

- **SC-10500**: Com zero, uma e quatro inscrições ativas, acrescentar pessoas que se inscrevem e cancelam, em qualquer vaga, com o clique medido ou não, não muda um caractere da página nem do PDF, com as inscrições abertas, encerradas ou o Edital cancelado, e com as jornadas já fechadas.
- **SC-10501**: Com cinco ativas, a mesma seção volta a dizer concluídas, canceladas e tempos.
