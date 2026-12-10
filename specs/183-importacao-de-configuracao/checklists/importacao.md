# Checklist de qualidade dos requisitos: Importação da configuração do Edital por arquivo

**Purpose**: "Testes unitários" da redação dos requisitos da 183 — clareza, consistência, completude,
verificabilidade, segurança, integridade transacional, UI/UX, erros e preservação semântica
**Created**: 2026-12-10
**Feature**: [spec.md](../spec.md) · [plan.md](../plan.md) · [ui.md](../ui.md)

**Ownership**: checklist do revisor do PR. `[x]` significa que o revisor julgou o critério de
qualidade **dos requisitos** satisfeito — não que a implementação esteja pronta. O `$speckit-implement`
lê o estado das marcas, mas não as altera.

## Requirement Completeness

- [ ] CHK001 - Estão definidas as condições de disponibilidade da importação (estado, Processo, rascunho vazio, permissão, escopo) e a resposta fora delas? [Completeness, Spec §FR-8500, §FR-8501]
- [ ] CHK002 - Todo componente do escopo aprovado (encaminhamento §6) tem requisito de tradução próprio — identificação, limite, Perfis, Modalidades, quadro, Cronograma, Etapas, barema, documentos, seções? [Completeness, Spec §FR-8514–§FR-8526]
- [ ] CHK003 - Estão enumerados todos os valores exigidos pelo domínio que o edital pode não declarar, e para cada um se é decisão, não importação ou recusa? [Completeness, Spec §FR-8529, contracts/contrato-do-arquivo.md]
- [ ] CHK004 - Está especificado o que o painel mostra a quem só lê o rascunho (submeter, homologar)? [Completeness, Spec §Clarifications, §FR-8547]
- [ ] CHK005 - Estão definidos os conteúdos mínimos do pacote da *skill* e a regra de identidade do esquema com o do GPS? [Completeness, Spec §FR-8552, §FR-8553]
- [ ] CHK006 - Os requisitos cobrem o que acontece com o limite de inscrições ausente ou incerto? [Gap, contracts/contrato-do-arquivo.md]
- [ ] CHK007 - Está especificado o que a importação registra na trilha, e o que ela explicitamente não registra (valor normativo, arquivo inteiro)? [Completeness, Spec §FR-8513, §FR-8546]

## Requirement Clarity

- [ ] CHK008 - "Rascunho vazio" está definido por referência a uma regra única, e não por descrição livre? [Clarity, Spec §FR-8500]
- [ ] CHK009 - "Origem no edital" tem forma definida (página física, item, trecho) e limite de tamanho? [Clarity, Spec §FR-8505]
- [ ] CHK010 - A diferença entre ausente, incerto e não aplicável está definida com exemplos que não deixam dupla leitura? [Clarity, Spec §FR-8506, §Vocabulário]
- [ ] CHK011 - "Não importado" está distinguido de "recusado" em todos os requisitos que usam os dois termos? [Clarity, Spec §FR-8536, §FR-8544]
- [ ] CHK012 - O "vínculo que o cliente não consegue forjar" tem componentes e validade enumerados? [Clarity, Spec §FR-8538]
- [ ] CHK013 - O limite de profundidade e de tamanho estão quantificados, com o padrão e a possibilidade de configuração? [Clarity, Spec §FR-8511]
- [ ] CHK014 - "Derivado" está restrito a uma lista fechada de derivações? [Clarity, Spec §FR-8514, §FR-8518, §FR-8523, §D-011]

## Requirement Consistency

- [ ] CHK015 - A regra "ausente nunca vira negativa" (D-007) é coerente com todos os FRs de tradução, sem exceção não declarada? [Consistency, Spec §D-007, §FR-8516, §FR-8522, §FR-8528]
- [ ] CHK016 - A proveniência é obrigatória por objeto em todos os lugares (spec, contrato, *skill*), sem a contradição que a auditoria tinha? [Consistency, Spec §FR-8505, contracts/contrato-do-arquivo.md]
- [ ] CHK017 - Os estados de UX-1058 batem com os caminhos de recusa de FR-8540 e com os estados de ui.md? [Consistency, Spec §UX-1058, ui.md §Estados]
- [ ] CHK018 - O painel "enquanto não publicado" (FR-8547) e "deixa de ser oferecido depois da publicação" (FR-8551) são coerentes com a marca exigir "em elaboração" (FR-8550)? [Consistency]
- [ ] CHK019 - O tratamento da hora decidida como norma (Clarifications) é coerente com a proibição de publicar hora convencional? [Consistency, Spec §D-006]

## Acceptance Criteria Quality

- [ ] CHK020 - Cada SC é verificável sem saber a implementação, com número ou condição objetiva? [Measurability, Spec §SC-2960–§SC-2969]
- [ ] CHK021 - Os SCs que dependem de pessoas (SC-2967, SC-2968) deixam claro que são validação operacional e o que vale enquanto não executados? [Measurability, Spec §SC-2967, §SC-2968]
- [ ] CHK022 - "Sem resíduo" (SC-2962) enumera o que é medido (linhas, trilha, reservas, revisão, trava)? [Measurability, Spec §FR-8534]

## Scenario Coverage

- [ ] CHK023 - Estão especificados os fluxos alternativos: decisão de não importar Evento, data de fundamento em branco, atalhos que não sobrescrevem? [Coverage, Spec §FR-8530, §FR-8531]
- [ ] CHK024 - Estão especificados os fluxos de exceção na confirmação: expirada, revisão obsoleta, rascunho que deixou de estar vazio, conteúdo adulterado? [Coverage, Spec §FR-8538–§FR-8540]
- [ ] CHK025 - Há requisito de recuperação para falha no meio da gravação (atomicidade) e para reenvio (idempotência)? [Coverage, Recovery, Spec §FR-8542, §FR-8543]
- [ ] CHK026 - O ciclo completo depois da importação (submeter, homologar, publicar) está coberto por cenário de aceitação? [Coverage, Spec §US1-3, §SC-2965]

## Edge Case Coverage

- [ ] CHK027 - Estão cobertos JSON com chave repetida, `NaN`, BOM, `ref` repetida e alvo de tipo errado? [Edge Case, Spec §FR-8507, §FR-8511, §Edge Cases]
- [ ] CHK028 - Estão cobertos o barema com critérios exclusivos e o documento condicional, sem aproximação? [Edge Case, Spec §Edge Cases, §FR-8520, §FR-8522]
- [ ] CHK029 - Está coberto o arquivo cuja identificação diverge do Edital de destino? [Edge Case, Spec §FR-8525]
- [ ] CHK030 - Está coberto o objeto importado e depois removido, na proveniência? [Edge Case, Spec §FR-8549]

## Non-Functional Requirements

- [ ] CHK031 - Os requisitos de segurança cobrem autorização, escopo, IDOR, conteúdo hostil, escape, limites e auditoria? [Security, Spec §FR-8501, §FR-8511, §FR-8557, §FR-8558]
- [ ] CHK032 - Há requisito explícito de que a importação não dispara comunicação nem ato posterior à elaboração? [Security, Spec §FR-8545]
- [ ] CHK033 - Acessibilidade e responsividade estão especificadas com critério verificável (375 px, teclado, leitor de tela, não só cor)? [Accessibility, Spec §UX-1057]
- [ ] CHK034 - Desempenho da conferência tem limite e ambiente definidos? [Performance, Spec §SC-2963]
- [ ] CHK035 - A independência de IA é requisito verificável, e não só intenção? [Spec §FR-8556]

## Dependencies & Assumptions

- [ ] CHK036 - A dependência de `jsonschema` em execução e de mecanismos existentes (`replace_draft`, trilha, idempotência) está declarada? [Dependency, plan.md §Technical Context]
- [ ] CHK037 - A premissa de que identidades sobrevivem às gravações de etapa está validada por evidência citada? [Assumption, Spec §D-009]

## Ambiguities & Conflicts

- [ ] CHK038 - Os limites de domínio que a feature não resolve estão separados do escopo, com registro próprio e sem autorização implícita? [Conflict, Spec §Out of Scope, doc/achados-importacao-estruturada-2026-12-10.md]
- [ ] CHK039 - A relação com o reaproveitamento (`023`) — mesma etapa, mesma regra de rascunho vazio — está livre de conflito de UI? [Conflict, Spec §Requisitos vigentes afetados, ui.md §1]

## Notes

- Gerado em 10/12/2026 para revisão do PR. As marcas são do revisor.
- Autoavaliação do autor antes do `/speckit-tasks`, sem marcar itens. Três lacunas foram corrigidas
  na spec:
  - **CHK006**: o limite ausente ou incerto passou a estar escrito em FR-8524.
  - **CHK014**: as derivações ficaram fechadas em FR-8527 e D-011.
  - **CHK011**: "recusa" e "não importado" foram uniformizados.
