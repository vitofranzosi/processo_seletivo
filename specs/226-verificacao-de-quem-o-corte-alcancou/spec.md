# Feature Specification: Quem passa pela verificação, declarado no Edital

**Created**: 2026-12-26

**Status**: **Fora da entrega, por decisão do usuário em 26/12/2026.** Ele aprovou o limite, pediu que fosse escolha do Edital e, depois
da revisão independente, ficou com **todos**: *"Fica com todos, deixa o limite de fora"*. A verificação de todos já funciona sem esta spec, e
é uma chamada, uma agenda, um resultado e um prazo de recurso só. O trabalho está em `claude/226-limite-da-verificacao`: a conta de quem
participa e ocupa foi conferida, e as correções do caminho de quem é chamado depois estão escritas, com teste, mas sem
a rodada final nem nova revisão. Um limite ficou: quem é chamado depois do resultado definitivo não tem prazo de recurso. **Volta se** um Edital
tiver cotistas demais para entrevistar. O que segue é o desenho, e nada dele está na `main`. Decisão 28 da [`225`](../225-forca-tarefa-de-pendencias/decisoes-para-o-usuario.md), de início aprovada pelo
usuário.

**Input**: *"Pode limitar"*, à proposta: **o GPS limitar a verificação a quem o corte alcançou, com ajuste no texto; só vale quando há
corte antes.** E, no mesmo dia: *"daria pra deixar para o usuário decidir isso na configuração do edital? todos ou limitar?"* A escolha passa
a ser do Edital.

> Faixa: **FR-12800** e **SC-6400**.

## Por que existe

Para o indeferido sair da vaga reservada, a verificação de PPI e PcD precisa vir antes da Etapa que o corte governa. Ali ela recebe
**todos** os inscritos da cota. A comissão só precisa verificar quem está nas vagas e na suplência, e hoje, verificando só parte, a agenda
não se publica, o resultado da verificação também não, e o Centro cobra os que faltam para sempre.

## Requirements

- **FR-12806**: Na Etapa restrita a Modalidades e eliminatória, quem compõe o Edital MUST poder escolher quem passa por ela: **todos os inscritos** da reserva, ou **só quem o corte alcançar**. A escolha é conteúdo publicado: sai no documento, na Revisão e na página pública, e se retifica enquanto nenhum resultado da Etapa existir. O que não a declara vale como **todos**, que é o de hoje.
- **FR-12807**: "Só quem o corte alcançar" MUST exigir um corte que governe Etapa posterior a ela; sem ele, a publicação recusa e diz o que falta.
- **FR-12800**: Declarado "só quem o corte alcançar", emitido o corte vigente do Perfil da pessoa, só participa quem ele alcançou em **alguma** lista, a ampla inclusive. A faixa seguinte acrescenta quem ela alcança.
- **FR-12801**: Declarado "todos", ou sem declaração, nada muda. Declarado o limite e ainda sem corte emitido para o Perfil, ninguém dele é chamado, e a tela diz que falta emitir o corte.
- **FR-12802**: Quem fica de fora por isso não é eliminado, não perde a reserva, não aparece como pendência em tela nenhuma e pode ser alcançado depois. O resultado já registrado de quem foi verificado antes do corte continua valendo.
- **FR-12803**: Distribuição, agenda, avisos, Mesa, ausência, consolidação, publicação do resultado, Centro, Minhas atividades e portal MUST fazer a mesma pergunta, a um dono só.
- **FR-12804**: O candidato que o corte não alcançou MUST NOT ler que falta uma etapa sua, nem que está dispensado da verificação.
- **FR-12805**: Os modelos do GPS de ingresso com reserva MUST declarar o limite, e dizer no texto que se convoca para a verificação quem está nas vagas e na suplência.

## Success Criteria

- **SC-6400**: Com 30 inscritos na cota, 2 vagas e 15 suplentes, a comissão verifica só os alcançados, publica a agenda e o resultado, e nenhuma tela cobra os demais.
- **SC-6401**: Certame que não declara o limite decide os mesmos participantes, resultados e ocupação que antes.
