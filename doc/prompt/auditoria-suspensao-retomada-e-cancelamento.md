# Auditoria — suspensão, retomada e cancelamento do processo seletivo

Roteiro de investigação. Escrito em 16/12/2026, a partir da
[auditoria dos comunicados](../auditoria-comunicados-2026-12-16.md) (§4.1, §4.2, §13 e decisões do
responsável pelo produto) e lido contra a `main` em `c10ce4bb`. É a **frente B**. Ela não entra na spec
dos Comunicados e roda em sessão própria.

**Frase que governa:**

> Quando a instituição decide interromper um certame, o GPS deve **fazer** o que o documento público
> diz, e o documento público deve dizer o que o GPS faz.

**Nesta fase, não:** implementar, criar migration, alterar spec ou abrir o Spec Kit. O entregável é um
relatório em `doc/`, no formato das auditorias recentes (marcas [V]/[X]/[E]/[I]/[R]/[Q], identificadores
próprios fora de `FR-`, `SC-`, `UX-` e `D-`, e a seção de decisões pendentes).

---

## 1. Ponto de partida (verificado em 16/12; meça de novo)

- **Estados:**
  - Processo: `EM_ELABORACAO`, `ATIVO`, `ENCERRADO`, `CANCELADO`;
  - Edital: `EM_ELABORACAO`, `EM_REVISAO`, `HOMOLOGADO`, `PUBLICADO`, `ENCERRADO`, `CANCELADO`
    (`backend/processo_seletivo/processos/models.py:7-11, 36-42`).
  - **Não há suspensão**, e nenhum estado final volta atrás (`processos/domain/finalizacao.py`).
- **Recebimento de inscrições:** `recebe_inscricoes` exige Edital `PUBLICADO` e o período aberto pelas
  datas (`inscricoes/domain/periodo.py:88-101`).
- **Prorrogar ou reabrir:** só por Retificação, com o ciclo completo e o PDF consolidado
  (`editais/domain/mutabilidade.py:469-473`; o `status` do Evento é derivado e não endereçável).
- **Cancelar:** só o papel Gestor (`edital:cancelar`, `processo:cancelar`). É irreversível, grava um
  `AtoAdministrativo` com motivo e:
  - **não** gera documento;
  - **não** torna público o motivo;
  - **não** avisa ninguém;
  - deixa recurso, convocação, avaliação e sorteio operáveis (`processos/application/finalizacao.py:301`;
    `specs/113-encerramento-seguro-do-edital/spec.md:75-76`;
    `doc/parecer-a11-encerramento-do-edital-2026-11-01.md:61-76`).
- **Prazo recursal adicional:** não há ato. Só a Retificação da janela do marco (`recursos/domain/janela.py:85-107`).
- **Defeito já registrado, e com correção própria:** o Cronograma de Edital cancelado diz "Acontecendo
  agora" ([`achado-cronograma-de-edital-cancelado.md`](../achado-cronograma-de-edital-cancelado.md)).
  Não refaça: cite-o e diga se a suspensão muda a correção.

## 2. Casos reais (lidos na íntegra em 16/12)

| Caso | O que aconteceu | O que a auditoria precisa responder |
|---|---|---|
| 116/2025, 23/08/2025 | A direção suspende as inscrições "temporariamente", sem data de retomada | Estado ou ato? O que vê quem está com rascunho aberto? |
| 116/2025, 25/08/2025 | Reabre, **sem datas novas** | A retomada devolve o período original, um período novo, ou exige Retificação? |
| 116/2025, 29/08/2025 | "Comunicado URGENTE": suspende o Edital e as bolsas, porque a oferta "não será viável" | É suspensão, revogação, anulação ou cancelamento? Com inscrições enviadas, o que acontece com elas? |
| 147/2025, 11/01/2026 | Link quebrado; prazo adicional de recurso só para os afetados | Ato de prazo recursal adicional, dirigido a quem? |
| 128/2024 e 59/2026 | "Não haverá sorteio": inscritos < vagas | O GPS registra a não realização? (A `155` trata a lista reservada; e a ampla?) |

A matriz completa está no §2.3 da auditoria dos comunicados.

## 3. Perguntas

1. **Suspensão das inscrições.** É estado do Edital, estado do período ou ato sobre o período? Que
   efeito tem sobre:
   - o recebimento;
   - os rascunhos;
   - o cancelamento da inscrição pela titular (`190`);
   - a frase e a marca do período no portal;
   - a contagem de "faltam N dias";
   - a Agenda (`101`);
   - o Kit de Divulgação?
2. **Retomada das inscrições.** O término volta a ser o publicado? Se já passou, a retomada exige data
   nova por Retificação, ou o próprio ato fixa a data? O que vale a Constituição, para a qual "alterações
   [do Cronograma] após Publicação DEVEM ocorrer por Retificação"?
3. **Suspensão do Edital inteiro** (e do Processo, se aplicável). Que atos ficam recusados durante a
   suspensão:
   - avaliação, recurso, julgamento;
   - publicação de resultado, convocação, sorteio;
   - validade (`187`)?

   Como a suspensão conversa com a validade: suspende a contagem?
4. **Retomada do Edital.** Que atos voltam? Há prazo que precise ser devolvido?
5. **Distinções.** Suspensão, cancelamento, encerramento, revogação e anulação: quais existem no GPS,
   quais existem no direito administrativo aplicável [E], e quais o Cefor pratica. Não presuma a
   equivalência.
6. **Documento formal.** Suspensão, retomada e cancelamento geram documento publicado, no molde dos
   atos (prorrogação da validade, `187`), em "Edital e documentos"? O documento pode se intitular
   "Comunicado de …" sem ser o Comunicado livre (decisão do produto de 16/12: a natureza do documento
   pode diferir da do evento, mas o ato tem modelo e efeito próprios).
7. **Notificação.** Avisar os inscritos e os com rascunho? Por qual origem da `066`? A regra da casa é
   "e-mail quando o candidato precisa agir".
8. **Atividades depois do cancelamento** (pendente desde a `113`): o que deve continuar operável e o que
   deve ser recusado.
9. **Prazo recursal adicional** e **sorteio não realizado:** entram nesta frente ou ficam no backlog?
10. **Procedimento seguro enquanto nada disso existe.** A decisão Q-COM-7 exige, antes de liberar os
    Comunicados em produção, um procedimento institucional e operacional seguro para uma suspensão real.
    Comunicado livre, cancelamento irreversível ou Retificação que apenas simule o fim das inscrições
    **não são equivalentes**. Responda:
    - existe hoje algum caminho seguro? Se existe, qual é, passo a passo e com os limites;
    - se não existe, diga isso com clareza, porque será a restrição de liberação dos Comunicados.

## 4. Método

- Leitura do código, das specs `113`, `187`, `190`, `066`, `024` e `047`, do parecer A-11 e das auditorias
  de 17/11 (`analise-publicacoes-por-etapa`, `proposta-cobertura-de-publicacoes`) e de 16/12.
- **Reprodução pela interface** num banco descartável próprio (`createdb`, `migrate`, `semear_unidades`,
  `seed_demo`), com um `DB_NAME` exclusivo passado como variável do `make` ou exportado, **nunca** o
  `processo_seletivo` de desenvolvimento. Para cada caso real, tente o caminho que o GPS oferece hoje
  e registre o que a página pública passa a dizer.
- Cenários mínimos:
  - suspender com período vigente;
  - suspender o Edital inteiro;
  - retomar;
  - prorrogar por Retificação;
  - reabrir prazo recursal;
  - cancelar com inscrições enviadas e com rascunhos;
  - cancelar com recurso pendente.
- O que não existe vira **cenário de aceitação esperado**, nunca resultado inventado.

## 5. Entregável

`doc/auditoria-suspensao-retomada-e-cancelamento-<data>.md`, com:

1. resumo executivo;
2. inventário com evidência;
3. matriz caso real × GPS;
4. distinções conceituais;
5. alternativas de modelagem (estado × ato × derivado), comparadas pela Constituição (Princípio IV:
   "Flags booleanas dispersas NÃO DEVEM representar workflows complexos");
6. UI e copy (Centro do Edital, página pública, cabeçalho, Cronograma);
7. documento e notificação;
8. riscos;
9. o procedimento seguro (ou a declaração de que não existe);
10. decisões pendentes;
11. recomendação de recorte para o SDD.

**Não inclua os Comunicados no escopo.** Se a investigação encontrar algo que a spec dos Comunicados
precise saber, registre como nota para ela.
