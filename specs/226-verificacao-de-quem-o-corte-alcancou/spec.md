# Feature Specification: A verificação alcança só quem o corte chamou

**Created**: 2026-12-26

**Status**: Em implementação. Decisão 28 da [`225`](../225-forca-tarefa-de-pendencias/decisoes-para-o-usuario.md), aprovada pelo
usuário em 26/12/2026.

**Input**: *"Pode limitar"*, à proposta: **o GPS limitar a verificação a quem o corte alcançou, com ajuste no texto; só vale quando há
corte antes.**

> Faixa: **FR-12800** e **SC-6400**.

## Por que existe

Para o indeferido sair da vaga reservada, a verificação de PPI e PcD precisa vir antes da Etapa que o corte governa. Ali ela recebe
**todos** os inscritos da cota. A comissão só precisa verificar quem está nas vagas e na suplência, e hoje, verificando só parte, a agenda
não se publica, o resultado da verificação também não, e o Centro cobra os que faltam para sempre.

## Requirements

- **FR-12800**: Na Etapa restrita a Modalidades e eliminatória que vem antes da Etapa governada por um corte, emitido o corte vigente do Perfil da pessoa, só participa quem ele alcançou em **alguma** lista, a ampla inclusive. A faixa seguinte acrescenta quem ela alcança.
- **FR-12801**: Sem corte emitido para o Perfil, sem corte declarado, ou na Etapa que não é restrita e eliminatória, nada muda.
- **FR-12802**: Quem fica de fora por isso não é eliminado, não perde a reserva, não aparece como pendência em tela nenhuma e pode ser alcançado depois. O resultado já registrado de quem foi verificado antes do corte continua valendo.
- **FR-12803**: Distribuição, agenda, avisos, Mesa, ausência, consolidação, publicação do resultado, Centro, Minhas atividades e portal MUST fazer a mesma pergunta, a um dono só.
- **FR-12804**: O candidato que o corte não alcançou MUST NOT ler que falta uma etapa sua, nem que está dispensado da verificação.
- **FR-12805**: Os modelos do GPS de ingresso com reserva MUST dizer no texto que se convoca para a verificação quem está nas vagas e na suplência.

## Success Criteria

- **SC-6400**: Com 30 inscritos na cota, 2 vagas e 15 suplentes, a comissão verifica só os alcançados, publica a agenda e o resultado, e nenhuma tela cobra os demais.
- **SC-6401**: Certame que não tem Etapa restrita antes da governada decide os mesmos participantes, resultados e ocupação que antes.
