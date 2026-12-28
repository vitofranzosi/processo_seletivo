# Feature Specification: Uma pessoa, do começo ao fim

**Feature Branch**: `claude/230-uma-pessoa-do-comeco-ao-fim`

**Created**: 2026-12-27

**Status**: implementada. É o incremento 3 do [roadmap](../../doc/roadmap-classificacao-explicavel.md). Em 27/12/2026 o usuário o
mandou seguir com as três recomendações do roadmap, registradas na [research](research.md).

> **Faixa de identificadores.** Esta spec abre em **FR-13200** e **SC-6800**; o teto anterior é o da `229`, FR-13107 e SC-6701.

## Por que esta feature existe

A pergunta chega à comissão por um nome: "por que fulana não está na lista?", "por qual lista ela entra?". A resposta estava espalhada
pela página de cada Etapa, de cada classificação em cada lista, da faixa, da ocupação e da convocação. E a página do corte da ampla
dizia só "Fora da faixa" a quem seguia pela reserva (achado A4 do [estudo](../../doc/estudo-classificacao-explicavel-2026-12-27.md)).

**Não muda** nenhum resultado, ordem, faixa, vaga ou convocação. A página só lê.

## User Scenarios & Testing

### User Story 1: responder por uma pessoa (Priority: P1)

A presidência clica no nome na lista, ou em "Quem não chegou a esta classificação". Lê numa frase onde a pessoa está, e abaixo o
percurso, com o motivo de cada passo e o caminho até o ato.

**Independent Test**: explicar uma pessoa eliminada, uma fora da faixa e uma cotista que entra pela ampla, só por esta página.

**Acceptance Scenarios**:

1. **Given** uma pessoa eliminada numa Etapa, **When** se abre o percurso, **Then** a frase do alto nomeia a Etapa, e o passo dela traz
   a nota, a mínima e o motivo.
2. **Given** uma pessoa fora da faixa, **Then** a página diz a posição, até onde a faixa foi e o critério que a separou da vizinha.
3. **Given** uma cotista nas duas faixas que ocupa vaga pela ampla, **Then** a página diz que ela não conta nas vagas da reserva.
4. **Given** uma cotista fora da faixa da ampla e dentro da reserva, **Then** a página diz por qual lista ela segue.

### User Story 2: ler o corte sem engano (Priority: P2)

Na página do corte e na conferência dele, ao lado de "Fora da faixa" aparece a lista pela qual a pessoa segue.

### Edge Cases

- **EC-1** Lista ainda não classificada, faixa não definida ou ocupação não apurada: a página diz o que falta, e não adivinha.
- **EC-2** Classificação desatualizada: a página diz que ela precisa ser refeita.
- **EC-3** Sorteio que ainda não aconteceu: a página diz isso e nada antecipa. Depois dele, diz a posição e o número na relação.
- **EC-4** Etapa que não alcança a pessoa, como a heteroidentificação para quem é só da ampla: não aparece.
- **EC-5** Quem parou não "espera" as listas seguintes: não terá posição nelas.
- **EC-6** Inscrição cancelada ou sem efeito pela análise de CPF: é o que a frase do alto diz.
- **EC-7** Empate na última vaga: a página diz que não dá para afirmar quem a ocupa.
- **EC-9** Resultado posterior à convocação, que elimina ou tira da reserva: é ele que a frase do alto diz, e não o aceite.
- **EC-10** Convocação que terminou sem vaga, como a reclassificação: a página diz também a fila em que a pessoa espera.
- **EC-11** Lista reclassificada com a faixa ainda não refeita: a faixa em vigor vale, e a página diz que ela leu a ordem anterior.
- **EC-8** Rascunho, e inscrição de outro Edital: não existem para esta página.

## Requirements

- **FR-13200**: A página MUST mostrar o percurso de uma inscrição enviada na ordem do certame: cada Etapa que a alcança, cada
  classificação nas listas em que concorre, a faixa, a ocupação e a convocação.
- **FR-13201**: MUST abrir pela porta da classificação: presidência, gestão da comissão ou auditoria.
- **FR-13202**: MUST NOT mostrar CPF, data de nascimento, contato, documento nem os valores de outra pessoa além do que o motivo da
  posição já diz. MUST NOT gravar nada.
- **FR-13203**: No alto, MUST dizer numa frase onde a pessoa está agora: o fato mais adiantado, ou o que falta.
- **FR-13204**: Para quem concorre em duas listas, MUST dizer em quais faixas está, por qual segue, e por qual ocupa vaga. Quem ocupa
  pela ampla MUST aparecer como fora da conta da reserva.
- **FR-13205**: O motivo da posição e a conta da nota MUST ser os da página do ato, pela versão e pelos dados que ele congelou.
- **FR-13206**: O nome na lista, no ato, no corte e entre quem não chegou MUST levar ao percurso; cada passo de classificação e de
  convocação MUST levar à página do ato.
- **FR-13207**: Na página do corte e na conferência dele, quem ficou fora da faixa e está na de outra lista do mesmo marco MUST ter a
  lista dita ao lado. Quem saiu da reserva MUST NOT aparecer como seguindo por ela.
- **FR-13208**: A página é de consulta. MUST NOT se apresentar como peça da instrução de recurso.

## Success Criteria

- **SC-6800**: Os três casos do teste da User Story 1 são respondidos pela página, num Edital com cotas.
- **SC-6801** *(pessoas)*: Quem preside responde pelos três casos sem ajuda.
