# Auditoria — Comunicados do Edital e situações excepcionais

*Auditoria conceitual, funcional e arquitetural de 16/12/2026, feita sobre a `main` em `c10ce4bb`,
depois da `190`. Não havia PR aberto no repositório nessa data. Nada foi implementado nem migrado,
nenhuma spec foi alterada, e o Spec Kit não foi aberto. Os caminhos de código são relativos a
`backend/processo_seletivo/`, salvo quando começam por `backend/`, `specs/`, `doc/` ou `docs/`. As
linhas citadas são as do commit lido. As capturas estão em
[`auditoria-comunicados-2026-12-16/`](auditoria-comunicados-2026-12-16/).*

**A pergunta.** O GPS precisa de uma funcionalidade de *comunicados*, isto é, de publicações
institucionais vinculadas a um Edital que não são Edital, Retificação nem ato estruturado de execução?
Se precisa, como ela deve existir sem virar um caminho informal para alterar o processo seletivo? E o
que os casos reais revelam sobre suspensão, retomada e outras situações excepcionais?

**Origem.** O pedido veio de um usuário da validação do GPS (Alex), com dois exemplos: os Editais
28/2026 e 116/2025 do Cefor. O parecer que encaminhou o pedido propôs uma hipótese: o comunicado é
**declarativo**, e não modifica o estado do processo seletivo. Esta auditoria testa essa hipótese
contra o código e contra 21 comunicados reais, todos lidos na íntegra.

**Convenção.** Cada afirmação leva uma marca:

- **[V] Verificado**: lido no código, num artefato do repositório ou num documento real nesta sessão,
  com a referência.
- **[X] Executado**: reproduzido nesta sessão num banco de demonstração descartável (`ps_comunicados`,
  `seed_demo`), pela interface.
- **[E] Referência externa**: norma ou prática de fora do repositório. Precisa da confirmação da área
  jurídica antes de virar requisito.
- **[I] Inferência**: conclusão tirada do que foi verificado, sem execução que a confirme.
- **[R] Recomendação**: proposta desta auditoria. Não existe no sistema.
- **[Q] Decisão pendente**: cabe ao responsável pelo produto (§15).

Os identificadores `COM-` (achados) e `Q-COM-` (decisões) são desta auditoria. Não são requisitos de
spec, e nenhum usa os prefixos `FR-`, `SC-`, `UX-` ou `D-`, que `tests/test_citacoes_de_requisito.py`
cobra. Quando este texto cita um `FR-` ou um `D-`, é de uma spec existente, com a pasta indicada.

> **Não vira escopo por estar escrito aqui.** Governança é do usuário (`CLAUDE.md`). O que segue é
> diagnóstico e proposta. Decidir se os comunicados serão construídos, em que recorte e em que ordem,
> e o que fazer com a suspensão, cabe ao responsável pelo produto (§15).

## Decisões do responsável pelo produto, de 16/12/2026

*Tomadas sobre esta auditoria. Onde divergem do que vem abaixo, prevalecem; os achados e as
recomendações originais ficam preservados. A funcionalidade **Comunicados do Edital** foi aprovada e
autorizada pelo fluxo SDD até o parecer de prontidão, sem iniciar a implementação.*

**Arquitetura.** Aprovada a **alternativa C** (§7): ato próprio, no molde dos atos publicados, em
especial a Prorrogação da validade (`187`). Não contamina a cadeia normativa de Edital e Retificação
e não introduz abstração genérica de publicações. O comunicado é independente de etapas, marcos,
resultados, convocações e Retificações, e não altera o estado do Edital, do Processo, do Cronograma
nem dos participantes. O GPS não deve reproduzir a prática de usar comunicados como substitutos
informais de Retificações ou de atos estruturados.

| Questão | Decisão |
|---|---|
| Q-COM-1 — conceito | **Aprovada.** Publicação informativa vinculada ao Edital. A regra de efeito nulo fica explícita, no precedente da FR-1242 da `066`. Distinguir **ausência de efeito no sistema** de **inadequação de conteúdo** que anuncie alteração não formalizada |
| Q-COM-2 — permissões | **Aprovada.** Capacidades próprias de elaborar e de publicar, sem homologação nem segregação equivalente à da Retificação, respeitando a matriz de permissões, os escopos e os papéis. A interface precisa distinguir as duas ações, inclusive para quem tem só uma delas |
| Q-COM-3 — autoridade | **Aprovada.** Reusar as Autoridades habilitadas. Nenhum conceito novo de autoridade nem de assinatura coletiva. Distinguir a **identificação** da autoridade responsável de uma assinatura digital, que não existe |
| Q-COM-4 — abrangência | **Aprovada.** Nível do Edital no MVP; o título e o texto podem dizer o público. Abrangência estruturada por Perfil, curso, oferta ou polo é evolução. Nenhuma estrutura artificial para polo |
| Q-COM-5 — estados | **Revista.** Publicar depois do encerramento regular do **Edital** é essencial. **Investigar** a publicação depois do encerramento regular do **Processo**, para que ninguém precise manter um Processo ativo só para divulgar orientação acadêmica. Uma exceção, se houver, fica restrita a comunicados informativos: não reabre o Processo, não altera estado e não flexibiliza as travas em geral. Havendo conflito com a Constituição ou com invariante existente, **apresentar a decisão de governança antes de implementar**. Edital **cancelado**: mantida a restrição, até a auditoria de suspensão e cancelamento |
| Q-COM-6 — correção | **Aprovada.** Tornar sem efeito, com ou sem substituto. Documentos, URLs, hashes e histórico preservados; a situação do anterior fica inequívoca na área pública. Com substituto, o anterior só fica sem efeito **quando o substituto é publicado**, na mesma transação |
| Q-COM-7 — ordem | **Revista.** A spec de Comunicados avança **independentemente** da suspensão, e o desenvolvimento não espera a suspensão. Mas **antes de recomendar produção** deve existir procedimento institucional e operacional seguro para uma suspensão real. Comunicado livre, cancelamento irreversível ou Retificação que apenas simule o fim das inscrições **não são equivalentes** à suspensão. Sem procedimento seguro, a restrição de liberação fica registrada explicitamente |
| Q-COM-8 — links e composição | **Revista.** **Investigar links clicáveis no PDF já no MVP** (AVA, aula inaugural, salas virtuais). Prioridades: parágrafos, listas simples, endereços web e de e-mail, legibilidade no celular, hiperlinks seguros. Nada de editor rico, HTML arbitrário ou dependência nova. Se o link no PDF exigir intervenção desproporcional no compositor, registrar a limitação e garantir o link na página pública |
| Q-COM-9 — upload externo | **Aprovada a exclusão.** O GPS compõe o documento |
| Q-COM-10 — e-mail | **Adiada.** Evolução pela integração com os avisos da `066`, sem mecanismo paralelo de envio |
| Q-COM-11 — dados pessoais | **Aprovada com ressalvas.** Orientação explícita contra dados pessoais desnecessários. Avaliar a identificação determinística de CPF, de preferência distinguindo **CPF válido** (dígitos verificadores) de outra sequência numérica, para não bloquear indevidamente. Essa proteção **não é garantia** de ausência de dados pessoais. **Investigar** o tratamento excepcional de documento publicado com dado pessoal exposto indevidamente, distinguindo **imutabilidade documental**, **preservação no acervo** e **disponibilidade pública**. Nada de exclusão convencional nem de quebra da trilha. Se for preciso uma política excepcional de restrição de acesso público, registrar as decisões institucionais, jurídicas e arquiteturais |
| Q-COM-12 — questões institucionais | **Encaminhar para validação** (competência das autoridades, remissão a norma externa, Libras, natureza vinculante das datas do Cronograma). Comunicados **fora do corpus** do Assistente do Edital no MVP. A implementação técnica não presume a resolução jurídica |

**Escopo do MVP aprovado** (substitui o §12):

1. elaboração vinculada ao Edital;
2. rascunho, edição e descarte;
3. título e texto;
4. PDF institucional composto pelo GPS;
5. prévia e confirmação;
6. identificação da autoridade responsável;
7. declaração do caráter exclusivamente informativo;
8. publicação por usuário autorizado;
9. numeração própria por Edital;
10. lista "Edital e documentos";
11. listagem e detalhe administrativos;
12. correção por substituto ou por ato que torna sem efeito;
13. histórico e trilha;
14. relatórios pertinentes;
15. imutabilidade, consistência transacional e idempotência;
16. PDF/A e cobertura automatizada;
17. exclusão dos comunicados publicados no reaproveitamento, na biblioteca de modelos e na importação
    estruturada.

**Interface.** Porta no cartão "Documentos publicados" do Centro do Edital; nenhuma seção de primeiro
nível na navegação; representação pública em "Edital e documentos", preservando a `024`. Os
wireframes do §9 serão revistos pelo design system, pelos papéis, pelos estados vazios, por muitos
comunicados, por rascunhos concorrentes, pela responsividade, pela acessibilidade e pela marca do
documento sem efeito. **A experiência não deve ser burocrática para uma publicação simples**: a
orientação contextual e a declaração na confirmação bastam como governança inicial, sabendo que não
impedem todo uso indevido. A tela **não sugere ações inexistentes** como se estivessem disponíveis (em
particular, não há suspensão: o §9.10 ilustra a frente B, e não o MVP).

**Frentes e prioridade.**

| Frente | Prioridade | Encaminhamento |
|---|---|---|
| Cronograma de Edital cancelado (D2) | Alta | Correção pontual, sem esperar a suspensão: [`achado-cronograma-de-edital-cancelado.md`](achado-cronograma-de-edital-cancelado.md) |
| Comunicados do Edital (A) | Alta | SDD / Spec Kit, em sessão própria |
| Suspensão e retomada (B) | Alta | Nova auditoria: [`prompt/auditoria-suspensao-retomada-e-cancelamento.md`](prompt/auditoria-suspensao-retomada-e-cancelamento.md) |
| Documento formal de cancelamento | Média/alta | Dentro da auditoria B |
| Simplificação da Retificação de datas (`COM-4`) | Média | Estudo conceitual futuro: toca governança e usabilidade |
| PDF/A da `185` e da `187` (`COM-12`) | Média | Regularização técnica: [`achado-pdfa-da-185-e-da-187-fora-do-verapdf.md`](achado-pdfa-da-185-e-da-187-fora-do-verapdf.md) |
| Prazo recursal adicional | A avaliar | Backlog |
| Remarcação coletiva de entrevistas | A avaliar | Backlog |

**Contagens.** Não assumir contagens fixas de tipos documentais, de tabelas append-only nem de
identificadores: medir de novo na `main` antes da spec. A contagem das classes do §2.3 foi revista
(classe primária × secundária).

---

## 1. Resumo executivo

1. **A lacuna existe, e já tinha nome.** [V] O GPS não tem publicação livre: nenhum modelo, serviço
   ou tela permite à gestão publicar na página do Edital um documento que não seja um dos atos
   estruturados. A matriz de 15/10 registrou a lacuna como **ED-32**, "Comunicados: atos
   complementares que não são Retificação", "identificado e não especificado", P2
   (`doc/auditoria-de-consolidacao-2026-10-15/matriz-pendencias.md:687-707`). A `020` a deixou
   expressamente fora de escopo (`specs/020-anexos-do-edital/spec.md:641-642`). Nos Editais reais, os
   comunicados ficam no Google Drive, fora do acervo institucional (`specs/020-…/spec.md:69`).

2. **Mas a prática real contradiz o uso que a hipótese supõe.** [V] Dos **21 comunicados** lidos em
   oito Editais do Cefor, **só 6 são informativos** (§2.3). **Oito** fazem o papel de uma Retificação
   (prorrogam inscrições, mudam o cronograma, acrescentam condição de matrícula, alteram requisito) e
   **sete** registram uma ação operacional que o sistema de origem não executava (suspendem
   inscrições, suspendem o Edital, dispensam o sorteio, reabrem prazo de recurso, refazem uma
   convocação). Em quase todos, **nenhuma Retificação formal acompanhou** o comunicado. O PDF do
   Edital foi substituído no mesmo endereço, mantendo a data original e sem marca de alteração. Em
   dois casos (09/2026 e 52/2026), a substituição trouxe mudanças de data que **nenhum** ato anunciou.

3. **Por isso a hipótese do parecer está correta, e a fronteira é ainda mais importante do que ele
   supunha.** [I] O comunicado livre deve ser **declarativo**. A razão não é teórica: no Cefor, o
   comunicado é hoje o principal veículo de alteração informal do certame. Um botão "Novo comunicado"
   sem fronteira reproduziria no GPS exatamente a prática que a Constituição proíbe (Princípio II:
   *"Um Edital publicado NÃO PODE ser sobrescrito, apagado ou silenciosamente modificado"*).

4. **O GPS já tem a regra pronta, e para outra coisa.** [V] A `066` definiu que o *aviso por e-mail*
   "NÃO DEVE produzir efeito: não inicia, não suspende nem altera prazo; não altera classificação,
   situação da inscrição, convocação, desfecho nem direito" (`specs/066-avisos-complementares/spec.md`,
   FR-1242). É exatamente a regra conceitual que o parecer propõe para o comunicado. A regra já
   existe; o que falta é a publicação.

5. **A infraestrutura existe e se reutiliza quase inteira.** [V] A `187` acabou de construir o molde
   mais próximo: a **Prorrogação da validade**, um ato de execução publicado, com documento composto
   pelo GPS em PDF/A, Autoridade Signatária, unidade congelada, número sequencial por Edital,
   append-only e listado em "Edital e documentos" na página pública (`divulgacao/models.py:619-689`;
   `divulgacao/application/validade.py:464-602`). Um Comunicado é o mesmo molde, com título e corpo
   no lugar do término.

6. **A suspensão não existe, e a divergência já ocorre hoje, sem comunicado nenhum.** [V][X] O GPS
   não suspende nem retoma inscrições, Edital ou Processo. Há só *encerrar* e *cancelar*, ambos finais
   (`processos/domain/finalizacao.py`). Reproduzido no banco de demonstração: com o Edital cancelado
   no meio do período, a página pública diz **"Edital cancelado em 16/12/2026. Não recebe
   inscrições."**, mas o Cronograma da mesma página continua marcando o período de inscrições como
   **"Acontecendo agora"**. O cancelamento não gera documento, não tem motivo público e não avisa
   ninguém (§4.2, `COM-6`).

7. **Recomendação.** [R] São **duas demandas, e duas especificações**:
   - **A — Comunicados do Edital.** Ato próprio, declarativo, no molde da `187`. Fica dentro de
     "Edital e documentos" na página pública e no cartão "Documentos publicados" do Centro do Edital.
     Está madura para o `/speckit-specify` depois das decisões Q-COM-1 a Q-COM-8.
   - **B — Suspensão e retomada das inscrições (e do Edital).** Precisa de auditoria própria e de
     validação institucional e jurídica. Não está madura. Outras situações excepcionais (documento do
     cancelamento, prazo recursal adicional, dispensa do sorteio, ajuste de data do cronograma) ficam
     registradas (§13), sem virar escopo de A nem de B.

   **A ordem importa** (Q-COM-7): publicar A antes de existir B deixa o gestor com uma única saída
   rápida para "suspender as inscrições", que é escrever um comunicado. E o sistema continuaria
   recebendo inscrições.

---

## 2. Os casos reais

### 2.1 Método

Uma pesquisa documental baixou o HTML das sete páginas pedidas e todos os comunicados delas, e
extraiu o texto com `pdftotext`. Os dois que eram imagem foram vistos como imagem. Para detectar
alterações silenciosas, os PDFs "retificados" foram comparados com as versões originais, pela data
de criação e por *diff* de texto. Os arquivos ficaram fora do repositório, porque contêm listas com
dados pessoais. O Edital 59/2026 vem do acervo do estudo de Libras, que já tinha lido o comunicado
dele (`docs/libras/editais/edital-59-2026/retificacoes.md:16, 36-38`). O Comunicado do 28/2026 também
já havia sido lido e conferido por hash nesse estudo (`docs/libras/editais/edital-28-2026/retificacoes.md:16, 34`).

**Duas correções às premissas do pedido:**

- O **147/2025** não é Edital de alunos. É a seleção de cadastro de reserva de Professor Mediador
  (UnAC-Ifes), na categoria `tutores`.
- O **116/2025** tem **três** comunicados, e não dois: o primeiro, de suspensão temporária (23/08),
  só existe na página como um link de texto vazio, invisível ao leitor.

### 2.2 O que os oito Editais mostram

| Edital | Publicações na página (resumo) | Comunicados | Retificação formal na página |
|---|---|---|---|
| 28/2026 — Especialização em Informática na Educação | Edital "retificado em 24/08", Retificação nº 01 (vagas, 21/07), relações, sorteio, resultados preliminares e de recurso, convocações PPI, resultado final, chamadas de suplentes | 1, listado **duas vezes** | Sim, mas de outro assunto (vagas 280 → 420) |
| 116/2025 — Aperfeiçoamento em Gestão em Educação Especial | Edital, Anexos | 3 | Não |
| 126/2024 — Especialização em Práticas Pedagógicas | Relações, sorteio, resultados, convocações PPI, resultado final, matrículas homologadas, convite da aula inaugural | 2 | Não |
| 128/2024 — FIC Educação Especial | Edital "retificado em 29/11", Retificação de 13/11, relações, resultados | 4 | Sim, uma (prorrogação) |
| 09/2026 — Especializações em rede (EaD) | Edital e Anexo I "retificados em 20/04", relações, sorteio, convocação PP, nova convocação, resultados | 4 | Não |
| 147/2025 — Professor Mediador (tutores) | "Edital retificado", "Cronograma retificado", resultados, convocação PPI, resultado final, seis convocações para atuação | 3 | Não |
| 52/2026 — Técnico em Secretaria Escolar | Edital e Anexo 1 "retificados em 30/06", relações, sorteio, resultados, convocação PP, convite da aula inaugural | 3 | Não |
| 59/2026 (acervo de Libras) | Retificação de 30/07, Anexos | 1 | Sim, de outro assunto |

Três padrões se repetem [V]:

- **"Retificado em dd/mm" quase nunca é Retificação.** O mais comum é o PDF do Edital ou do cronograma
  ter sido **substituído no mesmo endereço**, mantendo a data original no texto e sem marca de
  alteração. No 28/2026, o Edital substituído em 24/08 traz o cronograma novo, mas **ainda diz 280
  vagas**, sem incorporar a Retificação nº 01, de 21/07.
- **A data costuma faltar.** Em 12 dos 20 comunicados das sete páginas, a data só aparece dentro do
  PDF.
- **Quem assina varia:** Diretora do Cefor, Reitora, Comissão do processo seletivo, Coordenação do
  curso, ou só "@ifescefor".

### 2.3 Matriz de aderência

**Classes**, conforme o pedido:

- **INF** — comunicado informativo independente
- **CMP** — comunicado complementar a um ato de execução
- **OPE** — publicação produzida por uma ação operacional
- **RET** — alteração que demanda Retificação ou outro ato formal
- **NC** — situação não contemplada pelo GPS

A coluna "GPS hoje" diz o que o sistema oferece para o **efeito** do comunicado, e não para o
documento.

| # | Edital · comunicado · data | Finalidade e efeito | Classe | GPS hoje | Lacuna | Tratamento recomendado | Validação institucional ou jurídica |
|---|---|---|---|---|---|---|---|
| 1 | 28/2026 · Alteração da data de início do curso · 24/08/2026 | Muda o início de 24/08 para 01/09, cria a aula inaugural (03/09, YouTube) e traz embutido um "Cronograma retificado" de 18 Eventos | **RET** (+ INF na aula) | Retificação do Cronograma: `startAt` é retificável (`editais/domain/mutabilidade.py:469-471`), e um Evento novo entra por Retificação | Nenhuma funcional; o custo da Retificação é o que empurra para o comunicado (`COM-4`) | Retificação do Evento "início das aulas". A aula inaugural pode sair num comunicado separado | Sim: dizer se o início do curso é conteúdo normativo do Edital |
| 2 | 116/2025 · Suspensão das inscrições (1º) · 23/08/2025 | Suspende temporariamente, sem data de retomada | **OPE** | Não existe (§4.1) | `COM-5` | Ato de suspensão, que gera o próprio documento (demanda B) | Sim: competência e forma do ato |
| 3 | 116/2025 · Reabertura das inscrições · 25/08/2025 | Reabre, **sem novas datas** | **OPE** + RET | Não existe | `COM-5` | Ato de retomada. A data nova de término é Retificação ou parte do ato (Q-SUS-3) | Sim |
| 4 | 116/2025 · "Comunicado URGENTE" (suspensão do Edital) · 29/08/2025 | Suspende o Edital e as bolsas; a oferta "não será viável". Na prática, encerra o certame | **OPE** | Só o **cancelamento**, que não gera documento, não tem motivo público e não avisa (`COM-6`) | `COM-5`, `COM-6` | Ato de suspensão do Edital, ou cancelamento com documento (demanda B) | Sim: suspensão, revogação e anulação são figuras distintas |
| 5 | 126/2024 · Manutenção emergencial (imagem) · 27/01/2025 | Aviso genérico de todo o Ifes, sobre sistemas fora do ar. Promete revisar prazos, o que não ocorreu | **INF** (incidente) | Nada | `COM-1` | Comunicado. A revisão de prazo prometida, se viesse, seria Retificação | Não |
| 6 | 126/2024 · Comunicado II – Aula inaugural · 26/02/2025 | Data, hora e link da aula inaugural para os de matrícula homologada. **Complementa o cronograma, não o altera** | **INF** | Nada | `COM-1` | **Comunicado. É o caso-modelo** | Não |
| 7 | 128/2024 · Prorrogação das inscrições · 12/11/2024 | Prorroga até 17/11 | **RET** | Retificação de `endAt` | — | Retificação, que **foi publicada no dia seguinte**. O comunicado é redundante | Não |
| 8 | 128/2024 · Realização do sorteio · 18/11/2024 | Inscritos < vagas: **não haverá sorteio**, e os deferidos se matriculam | **OPE** | Não verificado se o GPS dispensa o sorteio quando não há disputa. A `155` trata a lista reservada sem concorrente (`specs/155-…/spec.md`, D-011) | `COM-9` | Ato ou registro da não realização, no fluxo do sorteio (§13) | Talvez: o Edital costuma prever a hipótese |
| 9 | 128/2024 · Publicação do resultado preliminar · 29/11/2024 | Adia o preliminar para 03/12 | **RET** | Retificação do Evento. No GPS, a data do Cronograma não trava a publicação do resultado (`doc/analise-publicacoes-por-etapa-2026-11-17.md:24-31`) | `COM-4` | Retificação; ou informar, se o Cronograma tratar a data como previsão (Q-COM-12) | Sim: a data prevista vincula? |
| 10 | 128/2024 · Orientações para matrícula · 11/04/2025 | Exige cadastro no AVA Capes **como condição** para confirmar a matrícula, o que o Edital não previa | **RET** | Retificação (requisito ou documento da convocação, `115`) | — | Retificação. Como comunicado, criaria exigência nova | **Sim** |
| 11 | 09/2026 · Prorrogação das inscrições · 13/03/2026 | Prorroga até 16/03 e traz "Retificação do cronograma" embutida, assinada pela Reitora | **RET** | Retificação de `endAt` | — | Retificação | Não |
| 12 | 09/2026 · Reagendamento das entrevistas – Gestão Ambiental · 24/04/2026 | Falha técnica na sala; nova convocação de **um curso** | **CMP** | Agenda da Etapa (`167`): remarcação **individual**, sem remarcação em massa (`agendamento/application/atos_individuais.py`; FR-7240 da `167`) | `COM-10` | Atos da agenda. Um comunicado pode explicar o motivo, que o ato não publica (FR-7246 da `167`) | Não |
| 13 | 09/2026 · Início das aulas · 12/05/2026 | Fixa as aulas em 08/06 e a aula inaugural em 10/06. O Edital dizia "a definir" | **INF** | Nada | `COM-1` | Comunicado: fato acadêmico posterior ao certame, que o Edital deixou em aberto | Não |
| 14 | 09/2026 · Aula inaugural e acesso ao AVA · 09/06/2026 | Confirma a aula e explica atraso no acesso | **INF** | Nada | `COM-1` | Comunicado | Não |
| 15 | 147/2025 · Retificação do resultado parcial · 19/12/2025 | Corrige o **requisito** (Resolução Fapes), indefere inscrições já deferidas e abre prazo adicional de recurso | **RET** + revisão de resultado | Retificação do requisito; publicação sucessora com motivo e prazo próprio (`148`: `motivo_da_sucessao`, `recurso_ate`, `divulgacao/models.py:298-311`; `185`: prazo só para quem mudou, `divulgacao/application/etapas.py:65-81`) | Parcial: reavaliar depois de mudar o requisito não foi verificado | Retificação + publicação sucessora. **Nunca** comunicado | **Sim**: requisito mudado depois das inscrições |
| 16 | 147/2025 · Publicação dos resultados · 31/12/2025 | Adia os resultados para 09/01/2026 | **RET** | Como o #9 | `COM-4` | Como o #9 | Como o #9 |
| 17 | 147/2025 · "Quebra" no link do resultado · 11/01/2026 | Link quebrado; quem foi afetado ganha **prazo adicional de recurso** até 13/01 | **NC** (incidente + prazo) | O incidente não ocorre no GPS: os bytes ficam no banco, e a URL não muda (`COM-11`). Prazo recursal adicional **não existe** como ato (§4.1, item g) | `COM-9` | Prazo recursal adicional seria ato próprio (§13). O incidente, comunicado | **Sim** |
| 18 | 52/2026 · Prorrogação das inscrições · 09/06/2026 | Prorroga até 17/06 e traz cronograma novo, com uma **etapa nova** (envio de documentos de cotas) | **RET** | Retificação | — | Retificação | Não |
| 19 | 52/2026 · Aos estudantes matriculados · 31/07/2026 | Aula inaugural presencial obrigatória; cita o ROD (falta sem justificar = desistência e chamada de suplente) | **INF** (remete a norma externa) | Desistência e chamada de suplente existem na convocação (`desfecho`, `149`) | `COM-1` | Comunicado, desde que **só cite** a norma vigente | Sim: o ROD vincula o candidato do certame? |
| 20 | 52/2026 · Comunicado II – Remanejados · 04/08/2026 | Onde os remanejados de polo assistem às aulas | **INF** + **NC** | O remanejamento de polo não tem ato no GPS e não está no Edital | `COM-9` | Comunicado para a orientação. O remanejamento em si fica registrado (§13) | Sim, para o remanejamento |
| 21 | 59/2026 · Sorteio eletrônico · 27/07/2026 | Inscritos < vagas: não houve sorteio | **OPE** | Como o #8 | `COM-9` | Como o #8 | Como o #8 |

**Contagem, pela classe primária** (corrigida em 16/12, depois da revisão do responsável pelo produto;
a redação anterior contava o #12 dentro de "OPE e CMP 5", listando seis números, e o #20 duas vezes):

| Classe primária | Quantos | Casos |
|---|---|---|
| INF | **6** | 5, 6, 13, 14, 19, 20 |
| RET | **8** | 1, 7, 9, 10, 11, 15, 16, 18 |
| OPE | **5** | 2, 3, 4, 8, 21 |
| CMP | **1** | 12 |
| NC | **1** | 17 |
| **Total** | **21** | |

As três famílias do §1 são **INF 6**, **RET 8** e **OPE + CMP + NC 7** (ação operacional ou situação
excepcional). As classes **secundárias**, que não entram na contagem, são: #1 traz também uma parte
INF (a aula inaugural); #3 também RET (a retomada pede datas); #5 e #17 são, também, incidentes; #15
pede também revisão de resultado; #20 também NC (o remanejamento em si).

Seis dos 21 seriam atendidos por um comunicado livre e mais nada. Seis (1, 6, 13, 14, 19, 20) falam de
aula inaugural ou de início do curso: a **transição para a vida acadêmica** é o terreno natural do
comunicado, e é posterior ao certame.

---

## 3. A hipótese conceitual, revisada

### 3.1 O que se confirma

[I] As **três naturezas** do parecer correspondem a três famílias que já existem no código:

| Natureza | No GPS | O que a caracteriza |
|---|---|---|
| **Normativa** | Edital e Retificação (`publicacoes.Publicacao`) | Muda a fonte autoritativa; tem versão consolidada; passa por elaboração, homologação e publicação com segregação |
| **De execução** | Inscrições (148), resultado (017), resultado da Etapa (185), sorteio (021), convocados (149), agenda (167), prorrogação da validade (187) | Cada uma é um modelo próprio, gerado por um gesto com efeito sobre pessoas ou prazos. Tem prévia, Autoridade Signatária e documento |
| **Informativa** | **Não existe** | — |

A **regra fundamental** também se confirma: o comunicado livre não muda estado. Ela já está escrita
para o aviso da `066` (FR-1242). A Constituição a exige por dois princípios:

- **Princípio II:** *"Cada informação normativa estruturada DEVE possuir uma única fonte
  autoritativa."* Um comunicado que carrega um "cronograma retificado", como o #1, cria uma segunda
  fonte para o Cronograma, que é exatamente a divergência que o Princípio proíbe.
- **Restrições:** *"Alterações após Publicação DEVEM ocorrer por Retificação"* (sobre o Cronograma),
  e *"Cancelamento DEVE ser ato de domínio"*.

### 3.2 O que se ajusta

1. **"Declarativo" não basta como critério: o problema é o conteúdo, não o efeito no banco.** [I]
   Um comunicado nunca *muda estado* no GPS, porque não tem código para isso. O risco é ele *dizer*
   uma alteração que o sistema não fez. A fronteira precisa, portanto, falar do **conteúdo**: o
   comunicado não pode anunciar como vigente o que só um ato formal estabelece. Como o pedido veda
   validação semântica, essa fronteira se sustenta por três camadas não automáticas (§10.2): orientação
   na tela, declaração do operador e transparência posterior (trilha, relatório).

2. **A nomenclatura "Comunicado" precisa ser decidida, e não presumida.** [V] O GPS já tem **"Aviso
   aos candidatos"** (`066`): um e-mail, não público, que exige ato citado. **Comunicado** seria um
   termo novo na linguagem ubíqua (Princípio I). Dois termos para duas coisas é coerente, mas a tela
   de criação precisa dizer a diferença: o aviso é e-mail sobre um ato; o comunicado é publicação.

3. **A natureza do documento pode diferir da natureza do evento.** [V] Isso já acontece:
   - a Prorrogação da validade é ato de execução, e não Retificação, embora o documento a apresente
     junto ao Edital (`specs/187-…/spec.md`, D-008);
   - a Retificação publica como documento o **Edital consolidado inteiro** (`publicacoes/application/retificacoes.py:1484-1493`).

   Um futuro ato de suspensão pode publicar um documento intitulado "Comunicado de suspensão das
   inscrições" sem comprometer o domínio, **desde que** o ato tenha modelo e efeito próprios e não
   seja um Comunicado livre com outro título. [R] O título do documento é apresentação; a origem e o
   efeito são domínio.

4. **A apresentação pública unificada é desejável, mas não como lista cronológica de tudo.** [V] A
   página pública **não** tem lista cronológica única, e isso foi decisão:
   - "Inscrições", "Resultados divulgados", "Convocações", agendas, "Resultados das etapas" e "Sorteio"
     têm seções próprias, com peso que muda conforme o momento do certame (`portal/templates/portal/selecao.html:92`, comentário da `024`);
   - os **documentos do Edital** formam **uma lista só, datada, do mais novo para o mais antigo**
     (`portal/templates/portal/_documentos_do_edital.html:1-15`; `specs/024-…/spec.md`, FR-129 a
     FR-133). Hoje ela reúne Edital de abertura, Retificações, Prorrogações da validade e Anexos.

   [R] O comunicado entra nessa lista, e não numa seção nova nem numa timeline que desmontaria o
   desenho da `024`.

### 3.3 Fronteiras que pedem validação institucional ou jurídica [E][Q]

- Quem tem **competência** para assinar um comunicado: Direção, Reitoria, Comissão, Coordenação de
  curso. Os casos reais mostram os quatro.
- Se um comunicado pode **remeter a norma externa** (ROD, resolução de agência de fomento) com
  consequência para o candidato, como no #19, ou se essa remissão precisa estar no Edital.
- Se a **data prevista** de um Evento (por exemplo, "resultado preliminar em 28/11") vincula a
  instituição. Se vincula, adiar é Retificação (#9, #16); se é previsão, o adiamento é informação.
- **Suspensão, revogação e anulação** do Edital: figuras distintas, com efeitos distintos sobre
  inscrições já feitas (#4).
- **Mudança de requisito** depois das inscrições (#15) e **condição nova** de matrícula (#10).
- **Acessibilidade em Libras:** o art. 30, VII, da LBI fala em tradução "do edital e de suas
  retificações". Os comunicados do 28/2026 não têm tradução listada (`docs/libras/editais/edital-28-2026/retificacoes.md:92-95`).
  Falta dizer se o comunicado também a exige.

---

## 4. Inventário das capacidades existentes

### 4.1 Ações de ciclo de vida

| Ação | Existe? | Como, e com que efeito | Documento público | Aviso | Evidência |
|---|---|---|---|---|---|
| a) Suspender inscrições | **Não** | Nenhum estado nem ato. O recebimento depende só de o Edital estar `PUBLICADO` e o período aberto pelas datas | — | — | `inscricoes/domain/periodo.py:88-101` |
| b) Retomar inscrições | **Não** | Só uma Retificação com datas novas, que o Kit e o relatório leem como "Prazo prorrogado por Retificação" | — | — | `publicacoes/application/selectors.py:543-574`; `interface/kit_textos.py:63-67` |
| c) Prorrogar inscrições | **Parcial** | Só por Retificação: elaborar, homologar e publicar, com segregação (`segregation_of_duties`), Autoridade Signatária e o PDF consolidado inteiro | Sim, o Edital consolidado | Não: nenhuma origem de aviso para Retificação (`avisos/domain/nomes.py:10-24`) | `editais/domain/mutabilidade.py:469-471`; `publicacoes/application/retificacoes.py:1434-1560` |
| d) Suspender o Edital ou o Processo | **Não** | — | — | — | `processos/models.py:7-11, 36-42` (nenhum estado `SUSPENSO`) |
| e) Retomar processo suspenso | **Não** | Nenhum estado final volta | — | — | `processos/domain/finalizacao.py:10-26` |
| f) Cancelar Processo ou Edital | **Sim** | Só o papel Gestor (`edital:cancelar`). Motivo obrigatório, `AtoAdministrativo` append-only, irreversível. Inscrições enviadas não mudam; rascunhos não podem mais ser enviados | **Não**: só a frase de estado com a data, sem motivo nem autor ([X], `COM-6`) | Não | `processos/application/finalizacao.py:301-312`; `processos/models.py:130-162` |
| f′) Cancelar Perfil, oferta ou curso | **Não** | Só a Retificação que remove o Perfil, sem guarda para inscrições existentes | — | — | `specs/041-…/spec.md`, G-003 |
| g) Prazo recursal adicional | **Não** como ato | Só a Retificação da janela, que alcança ato já divulgado (RC-121). Na Etapa (`185`), o prazo fica gravado e a Retificação não o reabre | — | — | `recursos/domain/janela.py:85-107`; `divulgacao/application/etapas.py:65-81` |
| h) Revisar ou republicar resultado | **Sim** | Sucessão append-only, com publicação anterior e motivo | Sim | Manual (`aviso:enviar`) | `divulgacao/models.py:35-66, 298-305, 399-402` |
| i) Alterar datas do Cronograma | **Sim**, só por Retificação | Sem restrição temporal sobre o novo `endAt`: pode reabrir período vencido | Sim | Não | `editais/domain/validation.py` (o achado de período encerrado só vale na publicação) |
| i′) Remarcar a agenda da Etapa | **Sim**, individual | Remarcar, incluir, cancelar, cada ato com documento; sem remarcação em massa | Sim | Remarcar e incluir avisam; cancelar não | `agendamento/application/atos_individuais.py` |
| j) Encerrar o Edital | **Sim** | Recusa com período em curso, prazo recursal em curso, recurso pendente ou Retificação homologada | Não | Não | `processos/application/pendencias_do_edital.py:95-127` |
| j′) Validade (início, prorrogação, término) | **Sim** (`187`) | Início é registro; prorrogação é ato publicado; término é derivado | Só a prorrogação | Não | `divulgacao/application/validade.py:321, 464` |
| k) Publicar depois do encerramento | **Parcial** | Com Processo `ATIVO`, seguem inscrições (148), convocados (149), agenda (167), prorrogação da validade e sorteio. Recusados: Retificação e resultado da Etapa (185). `publicar_resultado` (017) não confere o estado do Edital | — | — | `comissoes/application/__init__.py:75-92` (`ensure_processo_accepts_changes`); `divulgacao/application/publicar.py:98-130` |

**Distinções** [V]:

- **Encerrar** é a conclusão regular, ato final.
- **Cancelar** é a interrupção, ato final e sem documento.
- **Término da validade** é condição derivada, e não ato.
- **Suspender** é inexistente.
- Não confundir com a **suspensão de pessoa** (`107`, acesso de servidor à gestão,
  `seguranca/application/suspensao.py`) nem com o **cancelamento da inscrição** (`190`, ato da
  titular).

### 4.2 Divergências possíveis entre documento público e estado operacional

| # | Situação | Observado |
|---|---|---|
| D1 | A direção decide suspender: o GPS continua recebendo, e a página diz "Aberta — faltam N dias" até que saia uma Retificação ou o cancelamento | [V] `inscricoes/domain/periodo.py:94-101` |
| D2 | **Edital cancelado no meio do período:** o topo da página diz "Não recebe inscrições", e o **Cronograma diz "Acontecendo agora"**, junto com prova e resultado ainda futuros | **[X]** Captura `edital-cancelado-cronograma-acontecendo-agora.jpg`. A situação do Evento vem só das datas e do status do Evento (`portal/templates/portal/_cronograma.html:28`) |
| D3 | Edital cancelado: nenhum documento do ato, nenhum motivo público, nenhum aviso. O ato oficial, se publicado fora do GPS, não aparece em "Edital e documentos" | [V][X] |
| D4 | Depois do cancelamento, recurso, convocação, avaliação e sorteio continuam operáveis. A `113` deixou isso como decisão institucional pendente | [V] `specs/113-…/spec.md:75-76`; `doc/parecer-a11-encerramento-do-edital-2026-11-01.md:61-76` |
| D5 | Retificação que antecipa `endAt` para "suspender": a página diz "Inscrições encerradas", e não "suspensas"; a retomada por nova Retificação aparece como prorrogação | [V] |
| D6 | Mudança de data por Retificação não remarca a agenda da Etapa já publicada nem os prazos gravados nos atos (`recurso_ate`) | [V] |
| D7 | Perfil removido por Retificação: some do portal, e as inscrições continuam `SUBMETIDA`, sem aviso | [V] |

**D2 e D3 são, em pequeno, o caso do 116/2025**, e acontecem sem comunicado nenhum. Um comunicado
livre não as resolveria; poderia agravá-las, se o operador o usasse para dizer o que o sistema não
faz.

### 4.3 Publicações: o que existe

[V] **Não há abstração unificada de publicação.** O app `publicacoes` cobre só Edital e Retificação.
Cada ato de execução é um modelo próprio, no seu app, que segue um mesmo **molde**:

- conteúdo canônico com hash;
- documento PDF/A com `sha256`;
- Autoridade Signatária e unidade congeladas na linha;
- append-only em três camadas: ORM, gatilho e privilégio ausente (`seguranca/papeis.py:35-249`).

Não existe enum global de tipo de publicação. A API pública só conhece `PUBLICACAO`, `RETIFICACAO` e
`VERSAO_CONSOLIDADA` (`publicacoes/application/selectors.py:22-24`).

**Matriz de rastreabilidade** (evento de domínio → publicação → documento → abrangência →
representação pública):

| Evento | Serviço | Modelo | Documento | Abrangência | Página pública | Gestão |
|---|---|---|---|---|---|---|
| Publicar o Edital | `publish_edital` (`publicacoes/application/publish_edital.py:855`) | `Publicacao` + `DocumentoPublicado` | PDF/A, `render_edital_pdf` | Edital | Botão do Edital; "Edital e documentos" | "Documentos publicados" |
| Retificação | `publish_retification` (`retificacoes.py:1434`) | `Publicacao` + `Retificacao` | O Edital consolidado | Edital | "Edital e documentos", com "O que mudou" | Idem |
| Anexo | `anexar` (`editais/application/anexos.py:114`) | `ArtefatoAnexo`, congelado na publicação | O PDF enviado | Edital | "Edital e documentos" (baixar) | Composição |
| Inscrições (148) | `publicar_inscricoes` (`divulgacao/application/inscricoes.py:509`) | `PublicacaoDasInscricoes` | PDF/A na linha | Edital / Etapa | "Inscrições" | "Publicações das inscrições" |
| Resultado do marco (017) | `publicar_resultado` (`divulgacao/application/publicar.py:98`) | `PublicacaoResultado` | `DocumentoDoResultado` | Perfil × marco × lista | "Resultados divulgados" | Telas do marco |
| Resultado da Etapa (185) | `etapas.publicar` (`divulgacao/application/etapas.py:195`) | `PublicacaoDaEtapa` | PDF/A na linha | Etapa | "Resultados das etapas" | Tela da Etapa |
| Sorteio (021) | `publicar_relacao`, `constituir_sorteio` | `RelacaoDeHabilitados`, `Sorteio` | Sem PDF: página, manifesto, verificação | Perfil × marco × lista | "Sorteio público" | Jornada do sorteio |
| Convocados (149) | `publicar_na_transacao` (`convocacao/application/publicar.py:398`) | `PublicacaoDeConvocados` | PDF/A | Edital | "Convocações" | "Publicação das convocações" |
| Agenda (167) | `agendamento/application/publicar.py:131` | `AtoDaAgenda` | PDF/A | Etapa | Agendas | Tela da agenda |
| Prorrogação da validade (187) | `prorrogar` (`divulgacao/application/validade.py:464`) | `ProrrogacaoDaValidade` | PDF/A na linha | Edital | **"Edital e documentos"** | Bloco da validade |
| Encerramento e cancelamento | `close_edital`, `cancel_edital` | `AtoAdministrativo` | **Nenhum** | Edital / Processo | Frase de estado com a data | Centro |
| Vaga acrescida, não preenchida | `ocupacao/application/*` | `AcrescimoDeVagas`, `VagaNaoPreenchida` | **Nenhum**: ato interno | Perfil × marco × lista | — | Ocupação |

**Abrangência por curso, oferta ou polo** [V]: não existe como dimensão em nenhuma publicação. O
eixo é Edital → Etapa → Perfil → marco → lista (modalidade). "Polo" é texto livre
(`PerfilVaga.locality`, `editais/models/perfis.py:26`). Num Edital unificado, "curso" e "oferta"
correspondem a **Perfis**, e "polo" a uma `locality` dentro do Perfil, ou a Perfis distintos quando o
Edital os separa.

**Publicação manual** [V]: não existe. O único upload da gestão que fica público é o **Anexo**
(`020`), que é conteúdo normativo e só se publica junto com Edital ou Retificação. Os "documentos" de
ato externo (`RegistroDeChamadaExterna.documento`, `InicioDaValidade.ato_externo_referencia`) são
referência em texto, e não arquivo.

**Correção e "sem efeito"** [V]: cada família tem o seu jeito.

- Resultado e inscrições: sucessão por `publicacao_anterior`.
- Etapa: `anterior` + `motivo_da_sucessao`.
- Agenda: atos de remarcação e cancelamento.
- Sorteio: "anular é constituir o sucessor".
- Validade: o início se sucede com motivo; a prorrogação não se desfaz.
- Vaga acrescida e não preenchida: espécie `DESFAZIMENTO`.
- **Não existe ato "tornar sem efeito" para publicação nenhuma.**

**Na gestão** [V][X]:

- O cartão "Documentos publicados" do Centro do Edital lista **só** o Edital original e as
  Retificações, mais um link para a publicação das convocações (`interface/views.py:4267-4290`;
  `interface/templates/interface/centro_do_edital.html:334-337`; captura
  `centro-documentos-publicados.jpg`).
- Resultados e inscrições aparecem nas próprias telas.
- **Não há listagem administrativa de tudo o que foi publicado num Edital**, salvo o Relatório do
  Edital, que junta Edital, Retificações, resultados e prorrogações (`interface/relatorio_do_edital.py:1447-1505`).

**Na área do candidato** [V]: o acompanhamento mostra os resultados dele e avisa que "Este Edital foi
atualizado após sua inscrição", com link para a página pública (`portal/templates/portal/acompanhamento.html:92-100`).
Não lista documentos do Edital.

### 4.4 Infraestrutura documental

| Peça | O que existe | Reuso para o Comunicado | Evidência |
|---|---|---|---|
| Compositor | `Composicao(metrica=METRICA_DO_EDITAL)` + `render_documento`, PDF/A-2u, determinístico, sem dependência externa | **Direto**: é o que usam os oito atos da família | `publicacoes/infrastructure/pdf.py:738, 6253` |
| Molde do ato | Cabeçalho, título, corpo, autoridade e integridade (`_timbre`, `_identificacao`, `_autoridade`, `_integridade`) | **Direto**: `documento_da_validade.py` é o exemplo mais curto | `convocacao/infrastructure/documento.py:56-170`; `divulgacao/infrastructure/documento_da_validade.py:86` |
| Identidade institucional | `Unidade` (cabeçalho de 1 ou 2 linhas, local), brasão da República, congelados no ato | **Direto**, por `contexto_do_ato` | `unidades/models.py:25`; `publicacoes/application/contexto_do_ato.py:24-48, 83` |
| Autoridade Signatária | `AutoridadeHabilitada` da unidade, vigente; o primeiro uso congela o cadastro (`usada_em`) | **Direto**. A Comissão ou a Coordenação como signatárias **não** existem (Q-COM-3) | `unidades/models.py:58-83`; `unidades/application/autoridades.py:67` |
| Texto corrido | `escrever` reflui por palavra e **descarta quebras de linha**. Só o Edital preserva parágrafos (`_paragrafos`) | **Ajuste pequeno**: o comunicado precisa de parágrafos (`pdf.py:546`) e de itens (`_item`, `pdf.py:2874`) | `pdf.py:500, 546, 5239` |
| Links no PDF | Só o Edital tem anotações `/Link`, porque só ele recebe navegação. A família não tem link clicável | **Lacuna**: um comunicado de aula inaugural vive do link. No PDF, o endereço sai como texto; clicável, só na página (Q-COM-8) | `pdf.py:5911-5955, 6076` |
| Caracteres | `grafia.normalizar`; fora do cp1252 vira `?` quando `estrito=False`, que é o padrão da família | **Reusar o modo estrito do Edital**, ou o achado `CARACTERE_SEM_GRAFIA`, para recusar em vez de trocar | `publicacoes/domain/grafia.py:83-99`; `pdf.py:453-471`; memória "documento troca caractere por interrogação" (`doc/achado-documento-troca-caractere-por-interrogacao.md`) |
| Sanitização | Não há markdown nem HTML em lugar nenhum. As telas usam autoescape + `linebreaksbr` | **Direto**: texto simples com parágrafos e itens; nada de HTML | `portal/templates/portal/recurso.html:31` |
| Armazenamento | `BinaryField` + `sha256` na linha do ato, append-only | **Direto** (molde da 148 e da 187) | `divulgacao/models.py:619-689` |
| URL pública | Rotas anônimas que leem os bytes gravados, com ETag, sem recompor | **Direto**, mais uma rota (`portal/urls.py:243-247` é o exemplo) | `portal/views.py:5097` |
| Não publicado | Não há linha antes do ato, então a rota pública responde 404 | **Direto** | — |
| Prévia | PDF de prévia só do Edital, marcado "PRÉVIA", sem autoridade nem hash, não PDF/A. Os atos da família têm prévia em HTML com "assinatura da prévia" conferida no POST | **Reusar as duas**: prévia em PDF com marca e confirmação por hash da projeção | `interface/views.py:4236`; `pdf.py:435-441`; `divulgacao/application/publicar.py:70` |
| Assinatura | Não há assinatura digital, por decisão (FR-037 da `008`; FR-8167 da `178`) | Mantida | `specs/008-composicao-institucional/spec.md` |
| Upload de PDF | `shared/arquivos.aceitar`: tamanho, assinatura `%PDF-`, extensão. Sem antivírus nem leitura de conteúdo, por decisão | **Disponível**, se o upload entrar (Q-COM-9) | `shared/arquivos.py:56-96` |
| PDF/A no CI | Job `pdfa` com veraPDF sobre o lote `EXEMPLARES` (dez tipos) | O 11º tipo toca os exemplares, duas contagens nos testes, a emenda à FR-8150 da `178` e as menções em `AGENTS.md` | `backend/tests/pdfa/exemplares.py:201-212`; `backend/tests/pdfa/test_exemplares.py:41`; `backend/tests/unit/publicacoes/test_conformidade_pdfa.py:66-69` |

**Achado lateral (`COM-12`)** [V]: os documentos do resultado da Etapa (`185`,
`divulgacao/infrastructure/documento_da_etapa.py`) e da Prorrogação da validade (`187`,
`documento_da_validade.py`) passam por `render_documento`, mas **não estão no lote `EXEMPLARES`** que
o veraPDF confere no CI. Também não há teste que os chame pelo nome. Fica registrado, sem escopo.

---

## 5. Evidências no código, na documentação e nos testes (síntese)

| Afirmação | Evidência |
|---|---|
| A lacuna é conhecida e não especificada | `doc/auditoria-de-consolidacao-2026-10-15/matriz-pendencias.md:95, 687-707` (ED-32); `specs/020-anexos-do-edital/spec.md:641-642`; `specs/148-…/research.md:24` |
| O aviso é sem efeito e exige ato citado | `specs/066-avisos-complementares/spec.md`, FR-1241 e FR-1242; `avisos/models.py:163-175` (`ck_aviso_ato_da_origem`) |
| O aviso não aparece no portal, não tem anexo nem editor rico | `specs/066-…/spec.md`, *Out of Scope* |
| A prorrogação é ato de execução publicado, no molde da 148 | `specs/187-validade-do-processo-seletivo/spec.md`, D-008; `divulgacao/models.py:619-689` |
| A lista "Edital e documentos" é única, datada, e já inclui ato de execução | `portal/templates/portal/_documentos_do_edital.html:56-61` (prorrogações); `specs/024-…/spec.md`, FR-129 a FR-133 |
| Não há suspensão | `processos/models.py:7-11, 36-42`; `inscricoes/domain/periodo.py:88-101` |
| O cancelamento não gera documento nem aviso | `processos/application/finalizacao.py:301-312`; `doc/analise-publicacoes-por-etapa-2026-11-17.md:213-220` (L6) |
| Cronograma "acontecendo agora" num Edital cancelado | [X] captura; `portal/templates/portal/_cronograma.html:28` |
| Orientação anterior: sem arquitetura paralela de publicações | `doc/proposta-cobertura-de-publicacoes-2026-11-17.md:19` |
| Reaproveitamento copia a regra, nunca os fatos de execução | Decisões de 15/12 na auditoria da validade (`doc/auditoria-validade-do-processo-seletivo-2026-12-15.md:49`) |
| Testes do cancelamento e do desfecho público | `backend/tests/unit/processos/test_finalizacao.py`; `backend/tests/integration/portal/test_desfecho_publico.py` (`test_nem_o_motivo_nem_o_autor_do_ato_aparecem`) |
| Testes da prorrogação por Retificação | `backend/tests/unit/publicacoes/test_prorrogacao.py`; `backend/tests/unit/inscricoes/test_periodo_cancelado.py` |

---

## 6. Lacunas funcionais

| Id | Lacuna | Demanda | Gravidade |
|---|---|---|---|
| `COM-1` | Não há publicação informativa: aula inaugural, início das aulas, orientação, incidente | **A** | Média. Hoje vai para o Drive, fora do acervo, sem data e sem trilha |
| `COM-2` | Não há listagem administrativa unificada do que foi publicado num Edital | A (parcial) | Baixa |
| `COM-3` | Não há "tornar sem efeito" de publicação | A | Baixa no MVP, se o comunicado tiver o mecanismo |
| `COM-4` | A Retificação de uma data de Cronograma custa três pessoas e o PDF consolidado inteiro: o gradiente empurra para o comunicado (#1, #9, #16) | Registro | **Alta como risco de uso indevido**; não é defeito |
| `COM-5` | Não há suspensão nem retomada de inscrições, do Edital ou do Processo | **B** | **Alta**: é o caso do 116/2025 |
| `COM-6` | O cancelamento não gera documento nem aviso, e a página contradiz a si mesma (D2) | B, ou registro | Média |
| `COM-7` | Atos operáveis depois do cancelamento (D4) | Registro (já pendente na `113`) | Média |
| `COM-8` | Abrangência por curso, oferta ou polo não existe em publicação nenhuma | Avaliar em A | Baixa no MVP |
| `COM-9` | Prazo recursal adicional, sorteio dispensado e remanejamento de polo não têm ato | Registro | Média |
| `COM-10` | Agenda sem remarcação em massa (FR-7240 da `167`) | Registro | Baixa |
| `COM-11` | O GPS já elimina duas causas reais de comunicado: link quebrado (bytes no banco, URL estável) e PDF substituído no mesmo endereço (append-only) | — | Positivo |
| `COM-12` | Documentos da `185` e da `187` fora do lote do veraPDF | Registro | Baixa |

---

## 7. Alternativas arquiteturais

### Alternativa A — reutilizar um mecanismo existente

| Candidato | Por que não serve |
|---|---|
| **Anexo do Edital** (`020`) | É conteúdo normativo: só se publica com Edital ou Retificação, e exige o ciclo completo com segregação. Faria do comunicado uma Retificação, o oposto do pretendido |
| **Aviso aos candidatos** (`066`) | É e-mail e não é público. Exige ato citado (FR-1241); não tem documento nem anexo. Torná-lo público mudaria o conceito da 066 |
| **Retificação "só de texto"** | A Retificação exige mudança normativa efetiva (`_no_effective_change`, `retificacoes.py:203-228`) e publica o Edital inteiro |
| **Prorrogação da validade** | É ato com efeito; não comporta texto livre |

Aderência baixa. Nenhum reuso sem desvio conceitual.

### Alternativa B — novo tipo de publicação no app `publicacoes`

Acrescentar um "tipo" a `Publicacao`. **Não serve** [I]: `Publicacao` é a cadeia normativa.

- Tem `VersaoConsolidada`, `effective_at`, `content_hash` do snapshot e `redacao_do_documento`.
- A API pública e o histórico a leem como ato normativo (`publicacoes/application/selectors.py:217-302`).
- A ordem de publicação (`publication_order`) numera Edital e Retificações.

Um comunicado ali contaminaria a vigência, a numeração e a prova da cadeia "dados estruturados →
versão homologada → PDF" que a Constituição exige.

### Alternativa C — ato próprio, no molde dos atos de execução

Um modelo novo, "Comunicado", com o mesmo molde da `148`, da `149` e da `187`:

- número sequencial por Edital;
- título e corpo;
- documento PDF/A na linha;
- Autoridade Signatária e unidade congeladas;
- append-only.

O rascunho fica numa tabela separada e mutável. **É o que o GPS já faz** a cada ato novo. Numa
arquitetura sem abstração unificada, "novo tipo de publicação" (B no sentido do pedido) é
exatamente isto.

| Critério | Avaliação |
|---|---|
| Aderência conceitual | Alta: ato de domínio explícito (Princípio IV), fora da cadeia normativa |
| Complexidade | Baixa a média: um modelo append-only, um de rascunho, um serviço no molde de `prorrogar`, um documento, três telas, uma rota pública |
| Reuso | Compositor, contexto do ato, autoridade, armazenamento, rota, lista pública, trilha (`auditar`), idempotência (`comando_de_comissao`) |
| Acoplamento | Baixo: só lê o Edital; nada lê o comunicado (é declarativo) |
| Impacto no domínio | Um conceito novo na linguagem ubíqua |
| Segurança e governança | Permissão explícita, escopo de unidade, trilha, append-only em três camadas |
| Rastreabilidade | Número, data, autor, signatário, hash do conteúdo e do documento |
| Compatibilidade | Nenhuma publicação existente muda |
| Migrations | Duas tabelas, gatilho append-only e privilégio. O `M` do `provisionar_papeis` sobe de 86 para 87 (`CLAUDE.md`) |
| Regressão | Baixa: guardiões de PDF/A (contagem de tipos), de vocabulário e de acessibilidade das telas novas |
| Gestor e candidato | O gestor publica de onde vê os documentos; o candidato lê na lista que já conhece |
| Manutenibilidade | Igual às outras sete famílias |

### Alternativa D — híbrido (livre + vinculado a ato)

Permitir que um comunicado se **vincule** a um ato estruturado (resultado, convocação, agenda) e que
atos operacionais **produzam** comunicados.

- **Vínculo opcional a um ato:** útil para explicar o motivo de uma remarcação (#12), que a `167`
  não publica. Custa uma FK polimórfica ou uma por família, e o vínculo não acrescenta garantia
  nenhuma. Pode esperar.
- **Ato operacional que produz "Comunicado":** é o caso da suspensão. [R] Recusar como mecanismo
  compartilhado. Cada ato operacional tem modelo e documento próprios, ainda que o documento se
  intitule "Comunicado de …" (§3.2, item 3). Se a suspensão gravasse um Comunicado livre, o efeito
  passaria a depender de o texto dizer a coisa certa.

### Recomendação

[R] **Alternativa C**, com duas peças da D adiadas: o vínculo opcional a ato fica para depois, e a
produção por ação operacional nunca entra. É a de menor complexidade que atende os seis casos
informativos e não abre caminho para os outros quinze. Não cria CMS: não há editor rico, página livre,
árvore de conteúdo, mídia nem agendamento.

---

## 8. Proposta funcional

### 8.1 Capacidades

| Capacidade | Classificação | Observação |
|---|---|---|
| Criar comunicado vinculado ao Edital | **Essencial** | No nível do **Edital**, e não do Processo: a página pública, o Centro e a lista de documentos são do Edital (Princípio I: Processo e Edital não são sinônimos) |
| Título e corpo em texto | **Essencial** | Parágrafos e itens com "•"; sem HTML nem markdown |
| Endereços web e e-mails no corpo | **Essencial** como texto; clicável na página | No PDF, como texto, até o compositor ganhar links fora do Edital (Q-COM-8) |
| PDF institucional gerado pelo GPS | **Essencial** | PDF/A, cabeçalho da unidade, "Comunicado nº N/AAAA — Edital nº X/AAAA", data, Autoridade Signatária, hash |
| Prévia antes de publicar | **Essencial** | PDF marcado "PRÉVIA", como o do Edital, e confirmação pelo hash da projeção, como na 017 |
| Rascunho e publicação separados | **Essencial** | Rascunho mutável e invisível; publicado imutável |
| Publicação explícita por quem tem permissão | **Essencial** | Q-COM-2 |
| Data, autoria e Autoridade Signatária | **Essencial** | Princípio III |
| Disponível na página pública | **Essencial** | Na lista "Edital e documentos" |
| Preservação do publicado | **Essencial** | Append-only |
| Correção rastreável | **Essencial** | Um comunicado novo que **torna sem efeito** o anterior, com motivo; o anterior continua acessível, marcado (Q-COM-6) |
| Declaração do operador sobre o alcance | **Essencial** (recomendada) | §10.2 |
| Publicar com o Edital encerrado | **Essencial** | Sete dos 21 casos são de transição acadêmica (Q-COM-5) |
| Abrangência por Perfil (curso ou oferta) | **Evolução** | Não há dimensão hoje; no MVP, o título e o texto dizem a quem se dirige (Q-COM-4) |
| Upload de PDF externo | **Evolução**, com reserva | §10.3 (Q-COM-9) |
| Aviso por e-mail | **Evolução** | Uma origem `COMUNICADO` na `066` é coerente com a FR-1241 (o comunicado seria o ato citado), mas falta decidir destinatários e finalidade pela LGPD (Q-COM-10) |
| Destaque de comunicado recente | **Desejável** | Uma linha no cabeçalho da página pública durante N dias; molde do aviso de Retificação (`selecao.html:84-88`) |
| Vínculo opcional a ato estruturado | **Evolução** | §7, D |
| Nos relatórios do Edital e consolidado | **Desejável** | Inventário de atos publicados |
| Agendamento da publicação | **Desnecessário** agora | |
| Modelos reutilizáveis de comunicado | **Evolução** | Só como texto-modelo, nunca como comunicado publicado (§11) |
| Editor rico | **Desnecessário** | |

### 8.2 Esboço de dados (não é migration)

- **`ComunicadoEmElaboracao`** — mutável, fora da lista append-only, como a Retificação em elaboração.
  - Campos: `edital`, `titulo`, `corpo`, `criado_por`, `atualizado_em`, `revisao`, `situacao` (`RASCUNHO`, `DESCARTADO`).
  - Descartar não exclui ("Nada é excluído" vale para dado normativo; o rascunho não é, mas descartar
    custa o mesmo que excluir e preserva a trilha).
- **`Comunicado`** — append-only, no molde de `ProrrogacaoDaValidade`.
  - Identificação: `edital`, `numero` (sequencial por Edital), `titulo`.
  - Conteúdo e documento: `conteudo_publico` + hash, `documento` + hash.
  - Publicação: `publicado_por`, `publicado_em`, `signatario_*`, `unidade_*`.
  - Correção: `torna_sem_efeito` (FK para outro `Comunicado`, nula) e `motivo` (obrigatório quando há
    `torna_sem_efeito`).
  - Declaração: `declaracao_do_alcance` (texto fixo, gravado).
  - Constraints: número único por Edital; ninguém torna sem efeito um comunicado de outro Edital;
    nenhum comunicado é tornado sem efeito duas vezes.

### 8.3 Regras

1. Publicar exige o Edital `PUBLICADO` ou `ENCERRADO` e o Processo que aceite mudança. `CANCELADO`
   fica para Q-COM-5.
2. O gesto é idempotente e serializado pela trava do Processo, como em `prorrogar`
   (`comando_de_comissao`, `comissoes/application/__init__.py:75-92`).
3. A prévia conferida tem de ser a publicada (hash da projeção), como na 017.
4. Caracteres fora do repertório da fonte **recusam**, como no Edital, em vez de virar `?`.
5. Tamanho máximo do corpo: um teto simples, com mensagem dizendo o máximo. Comunicado não é Edital.
6. Nenhum outro ato lê o comunicado. **Teste-guardião:** nenhum módulo fora do app do comunicado e das
   leituras de apresentação o importa (molde de `tests/guardiao_de_travas.py`).

---

## 9. Wireframes

*Propostas de composição, no vocabulário das telas existentes (Centro do Edital, cartões, `cc-fraco`,
`imutavel`). A forma final é da spec e do design system (`172`, `175`).*

### 9.1 Onde fica "Novo comunicado": Centro do Edital, camada "Administração e histórico"

Hoje o cartão "Documentos publicados" lista só o Edital e as Retificações (captura
`centro-documentos-publicados.jpg`). Ele vira a porta, sem item novo na barra de navegação.

```
┌─ Documentos publicados ─────────────────────────────┐
│ • Publicação original nº 1            16/12/2026    │
│ • Retificação nº 2  16/12/2026 · o que mudou        │
│ • Comunicado nº 1 — Aula inaugural    24/08/2026    │
│ • Comunicado nº 2 — Orientações AVA   09/06/2026    │
│                                                     │
│ Publicação das convocações — a relação de           │
│ convocados na página pública                        │
│ Nenhuma Retificação em curso.                       │
│ 1 comunicado em rascunho · continuar                │
│                                                     │
│ [ Novo comunicado ]   Comunicados do Edital →       │
│ (só para quem tem a permissão de publicar)          │
└─────────────────────────────────────────────────────┘
```

### 9.2 Elaboração

```
Edital 28/2026 › Comunicados › Novo comunicado

Novo comunicado
Informação aos candidatos que aparece entre os documentos do Edital, na página pública.

┌ Antes de escrever ─────────────────────────────────────────────────────────┐
│ Um comunicado informa. Ele não muda prazo, data do Cronograma, vaga,        │
│ requisito, critério, resultado nem situação de candidato.                   │
│  • Mudar data, prazo, vaga ou requisito → Retificação  [Propor Retificação] │
│  • Corrigir um resultado → publicar o resultado de novo, com o motivo       │
│  • Remarcar entrevista ou prova → Agenda da Etapa                           │
│  • Encerrar ou cancelar o Edital → Atos de fim de ciclo                     │
└─────────────────────────────────────────────────────────────────────────────┘

Título *
[ Aula inaugural                                                            ]
Aparece assim: "Comunicado nº 3 — Aula inaugural"

Texto *
┌───────────────────────────────────────────────────────────────────────────┐
│ A aula inaugural será no dia 03/09/2026, às 19h, pelo canal do Cefor no   │
│ YouTube: https://youtube.com/@cefor                                       │
│                                                                           │
│ • Quem tem matrícula homologada recebe o acesso ao AVA até 02/09.         │
└───────────────────────────────────────────────────────────────────────────┘
Parágrafos e itens com "•". Endereços aparecem por extenso no PDF.  1.240 de 6.000

Quem assina *
( ) Diretora-Geral do Cefor — Fulana de Tal
( ) …                                   (as Autoridades habilitadas da unidade)

[ Ver a prévia ]   [ Guardar rascunho ]   Descartar
```

*Celular:* uma coluna; o quadro "Antes de escrever" fica recolhível depois do primeiro uso; os botões
empilham, com o principal primeiro (memória "fieldset cresce até o conteúdo mínimo": botões sem
`nowrap`).

### 9.3 Abrangência (evolução, Q-COM-4)

```
A quem se dirige
(•) Todo o Edital
( ) Somente a estes cursos/ofertas:  [✓] Gestão Escolar  [ ] Gestão Ambiental
    O comunicado aparece para todos na página; o título diz a quem se dirige.
```

O alcance é **informação**: o candidato de outro Perfil continua vendo o comunicado, porque a página
é pública e uma só.

### 9.4 Prévia

```
Prévia do Comunicado nº 3 — Edital 28/2026

┌ PDF com a marca PRÉVIA, sem data nem hash ┐
│  MINISTÉRIO DA EDUCAÇÃO                   │
│  INSTITUTO FEDERAL DO ESPÍRITO SANTO      │
│  CEFOR                                    │
│  COMUNICADO Nº 3/2026                     │
│  Edital nº 28/2026 — Aula inaugural       │
│  …                                        │
│  Diretora-Geral do Cefor                  │
└───────────────────────────────────────────┘

Na página pública, em "Edital e documentos":
  Comunicado nº 3 — Aula inaugural   (data da publicação)

[ Voltar e editar ]   [ Seguir para publicar ]
```

### 9.5 Confirmação

```
Publicar o Comunicado nº 3

Este ato não pode ser desfeito. O comunicado fica na página pública do Edital, com a data de
hoje e a assinatura de Fulana de Tal, Diretora-Geral. Para corrigir, publique outro que torne
este sem efeito.

[✓] Declaro que este comunicado apenas informa: não altera prazo, data do Cronograma, vaga,
    requisito, critério, resultado nem situação de candidato. *

[ Publicar o comunicado ]   Voltar à prévia
```

O texto da declaração fica gravado na linha (§10.2). A confirmação volta ao Centro com a mensagem
"Comunicado nº 3 publicado" e o link para a página pública.

### 9.6 Listagem administrativa (Comunicados do Edital)

```
Comunicados do Edital 28/2026                           [ Novo comunicado ]

Rascunhos
  Orientações aos remanejados · editado por ana.elaboradora há 2 h   continuar · descartar

Publicados
  nº 3  Aula inaugural                    24/08/2026  Diretora-Geral    PDF · detalhes
  nº 2  Orientações para o AVA            09/06/2026  Diretora-Geral    PDF · detalhes
  nº 1  Manutenção dos sistemas           27/01/2026  sem efeito (nº 2)  PDF · detalhes

Estado vazio: "Nenhum comunicado publicado neste Edital. Comunicados informam os candidatos
sobre o que o Edital não muda — aula inaugural, orientações, indisponibilidade."
```

### 9.7 Detalhe

```
Comunicado nº 1 — Manutenção dos sistemas
Publicado em 27/01/2026 10:42 por carla.publicadora · assina Diretora-Geral do Cefor
Documento: PDF · SHA-256 3f9a…c21
Sem efeito desde 09/06/2026, pelo Comunicado nº 2. Motivo: "Os sistemas voltaram; a
orientação anterior não vale mais."
Declaração registrada: "Declaro que este comunicado apenas informa: …"
[ Tornar sem efeito ] (só se ainda vigora)   Trilha deste ato →
```

### 9.8 Correção: tornar sem efeito, com ou sem substituto

```
Tornar sem efeito o Comunicado nº 1

Motivo * [ O texto citava a data errada da aula inaugural.                       ]

(•) Publicar um comunicado novo no lugar     → abre a elaboração com o texto do nº 1
( ) Só tornar sem efeito                     → publica um comunicado curto, gerado:
                                                "Fica sem efeito o Comunicado nº 1, de …"
```

Nos dois caminhos, o efeito é uma publicação nova. O nº 1 continua no mesmo endereço, com a marca.

### 9.9 Página pública: "Edital e documentos"

Hoje: captura `pagina-publica-edital-e-documentos.jpg`. Com comunicados:

```
Edital e documentos
Comunicado nº 3 — Aula inaugural                              24/08/2026
Comunicado nº 2 — Orientações para o AVA                      09/06/2026
Comunicado nº 1 — Manutenção dos sistemas                     27/01/2026
   sem efeito — veja o Comunicado nº 2
Retificação                                                   21/07/2026
   ▸ O que mudou (2)
Prorrogação da validade nº 1 — até 13/07/2028  (PDF, baixar)  13/07/2027
Edital de abertura                                            07/04/2026
ANEXO I — CRONOGRAMA (PDF, baixar)
```

- Mesma lista, mesma ordem (do mais novo para o mais antigo). A natureza vai no nome do item, e a
  marca é texto, e não cor, como no resto do GPS.
- A seção, que hoje some com ato único (FR-133 da `024`), passa a aparecer também quando há
  comunicado.
- **Destaque (desejável):** no cabeçalho, logo abaixo do aviso de Retificação, durante N dias:
  "Novo comunicado em 24/08/2026: Aula inaugural — ler".

*Área do candidato (evolução):* ao lado de "Este Edital foi atualizado após sua inscrição", a frase
"Há comunicado publicado depois da sua inscrição", com o link.

### 9.10 Documento de uma ação operacional (demanda B, ilustrativo)

```
Edital e documentos
Suspensão das inscrições                                      29/08/2025
   As inscrições estão suspensas desde 29/08/2025. Ato da Diretora-Geral.
```

E no cabeçalho, como marca de situação, no lugar de "Aberta": **Inscrições suspensas**.

O documento se chama "Suspensão das inscrições", e não "Comunicado nº N": é outro ato, com outro
efeito (o GPS deixa de receber) e outro modelo. Se a instituição preferir o título "Comunicado de
suspensão", ele é apresentação; a lista e o efeito não mudam (§3.2, item 3).

---

## 10. Segurança, governança e impactos

### 10.1 Invariantes

| Invariante | Como se garante |
|---|---|
| Isolamento entre unidades e Processos | `institution_scope` do Processo e trava, como em todo comando (`comando_de_comissao`) |
| Permissão para elaborar e publicar | Capacidade explícita (Q-COM-2); recusa com 404 fora do escopo (memória "404 na gestão costuma ser autorização"; inventário das negativas da `033`) |
| Rascunho invisível | Não há rota pública de rascunho; a rota pública só lê `Comunicado`, que nasce publicado |
| Dados pessoais | O corpo é texto livre e pode conter nome ou CPF. Não há validação semântica; a orientação da tela diz "não cite candidatos por nome ou CPF" e a declaração cobre o alcance. **[Q] Q-COM-11**: recusar CPF por padrão (máscara numérica) é simples e determinístico |
| Sanitização | Texto simples; autoescape na página; nada de HTML. Endereços web só são clicáveis na página, e com `rel="noopener"` |
| Validação de PDF externo | Só se o upload entrar: `shared/arquivos.aceitar` |
| Autoria e publicação | `publicado_por`, signatário congelado, `auditar` com motivo |
| Preservação | Append-only em três camadas; `TABELAS_APPEND_ONLY` |
| Publicação duplicada | Idempotência por chave + constraint de número único por Edital, sob a trava do Processo (molde de `uq_prorrogacao_da_validade_numero`) |
| Consistência transacional | Compor, gravar documento e auditar na mesma transação (`prorrogar`, `validade.py:553-602`) |

### 10.2 A fronteira do conteúdo, sem validação semântica

Três camadas, nenhuma automática sobre o sentido do texto:

1. **Orientação antes de escrever**, com um atalho para cada ato formal (§9.2). Ela é o que mais
   reduz o uso indevido, porque nasce do mesmo lugar em que o operador decide.
2. **Declaração do operador** na confirmação, gravada na linha. O molde já existe: a declaração de
   prazo recursal encerrado, gravada com autor e instante na publicação do resultado
   (`prazo_encerrado_declarado_em` e `_por`, `divulgacao/models.py:85-94`). Ela não impede o erro, mas registra a responsabilidade e torna a auditoria possível.
3. **Transparência posterior**: o comunicado entra na trilha, no Relatório do Edital e no
   consolidado. Um comunicado que muda prazo fica visível ao lado da ausência da Retificação.

**Descartado:** detectar datas no texto (expressão regular) e alertar. É simples, mas o caso-modelo
(#6, aula inaugural) é feito de datas; o alarme falso seria a regra, e o operador aprenderia a
ignorá-lo.

### 10.3 Upload de PDF externo

Dos 21 casos, nenhum exige upload: todos são texto, e o único que era imagem (#5) era uma arte de rede
social. Abrir o upload traz custos:

- traz de volta o "cronograma retificado" embutido (#1, #11, #18), invisível a qualquer conferência;
- traz dados pessoais em lista;
- quebra a PDF/A, a identidade institucional e a acessibilidade;
- faz o GPS publicar o que não compôs.

[R] Fora do MVP. Se voltar, como **anexo** de um comunicado composto (o texto continua sendo do GPS),
com o mesmo `aceitar` dos anexos do Edital e com aviso explícito na confirmação.

### 10.4 Integração com o restante

| Área | Impacto | Recomendação |
|---|---|---|
| Trilha e histórico do Edital | Novo evento auditado | No MVP |
| Relatório do Edital e consolidado | Inventário de atos publicados | Desejável no MVP: uma linha por comunicado, com o número e a data |
| Kit de Divulgação (`111`, `119`) | Uma peça a partir de comunicado (aula inaugural) seria natural | Evolução |
| Exportações | Nenhuma | — |
| Portal público | Lista "Edital e documentos" | No MVP |
| Área do candidato | Frase "há comunicado depois da sua inscrição" | Evolução |
| Avisos por e-mail (`066`) | Origem `COMUNICADO`, com o comunicado como ato citado | Evolução (Q-COM-10) |
| Cronograma | **Nenhuma leitura**: o comunicado não muda Evento | Guardião (§8.3, regra 6) |
| Encerramento e validade | Publicar com Edital encerrado; nada lê o comunicado para encerrar | No MVP (Q-COM-5) |
| Assistente do Edital (`071`, `074`) | Se o corpus incluir comunicados, o assistente pode responder a partir de texto que contradiz o Edital | **Fora do corpus no MVP** (Q-COM-12) |
| Libras | Exigência da LBI para comunicado não decidida | Q-COM-12 |
| Biblioteca de modelos (`188`), importação (`183`), reaproveitamento (`A-10`) | **Comunicados nunca são copiados**: são fatos de execução, como os da validade (decisão de 15/12) | Guardião no reaproveitamento e na importação |
| Modelos de texto de comunicado | Útil para aula inaugural recorrente, mas é outra coisa: texto-modelo, como os modelos de aviso da `066` (`ModeloDeAviso`) | Evolução |
| PDF/A e CI | 11º tipo em `EXEMPLARES`, as duas contagens, a emenda à FR-8150 da `178` | No MVP |
| `provisionar_papeis` | Uma tabela append-only a mais (`M` = 87) | Atualizar o `CLAUDE.md` junto |

---

## 11. Cenários

### 11.1 Executados ou verificados nesta sessão

| Cenário | Como | Resultado observado |
|---|---|---|
| Página pública de Edital com Retificação e Anexos | [X] `seed_demo`, Edital 01/2026 | Uma lista "Edital e documentos", do mais novo para o mais antigo, com Retificações e Anexos. As outras publicações ficam em seções próprias, por tipo |
| Página pública de Edital com resultado | [X] Edital 51/2026 | "Resultados divulgados" antes de Vagas, Cronograma e "Edital e documentos"; nenhum comunicado possível |
| Documentos no Centro do Edital (Publicador) | [X] `carla.publicadora` | "Documentos publicados" lista só Edital e Retificação, mais o link da publicação das convocações. Nenhuma ação de publicação livre |
| Ações oferecidas ao Gestor num Edital com inscrições abertas | [X] `gustavo.gestor` | Nenhuma ação de suspender. O caminho de interrupção é `atos/cancelar`, que adverte "põe fim ao recebimento agora" e "não pode ser desfeito" |
| **Suspensão integral (reprodução do 116/2025)** | [X] cancelar o Edital 01/2026 no meio do período | Página pública: "Edital cancelado em 16/12/2026. Não recebe inscrições."; **Cronograma: "Acontecendo agora"** nas inscrições; nenhum documento do ato em "Edital e documentos"; motivo não público (D2, D3) |
| Prorrogação de inscrições | [V] leitura | Só por Retificação, com o ciclo completo |
| Reabertura excepcional de prazo de recurso | [V] leitura | Não há ato; só a Retificação da janela do marco |
| Retomada de processo suspenso | [V] leitura | Não há estado suspenso |
| Publicação de ato depois do encerramento | [V] leitura | Aceita para 148, 149, 167, 187 e sorteio com Processo ativo; recusada para Retificação e 185 |

O banco `ps_comunicados` foi criado só para esta auditoria e pode ser descartado (`dropdb ps_comunicados`).

### 11.2 Cenários de aceitação esperados (para a spec; não executados, porque a funcionalidade não existe)

1. **Comunicado geral antes do início das inscrições:** Edital `PUBLICADO`, período futuro. Publica e
   aparece em "Edital e documentos"; o cabeçalho continua dizendo "Inscrições a partir de …".
2. **Durante as inscrições:** publica e não altera `recebe_inscricoes`, nem a frase do período, nem o
   Cronograma.
3. **Depois do resultado final:** publica; nada nos resultados muda.
4. **Aula inaugural depois do encerramento:** Edital `ENCERRADO`, Processo `ATIVO`: publica. Processo
   `ENCERRADO`: recusa, com a frase do motivo (ou aceita, conforme Q-COM-5).
5. **Dirigido a uma oferta de Edital unificado** (se Q-COM-4 entrar): o título e a marca dizem a
   oferta; todos continuam vendo.
6. **Rascunho não acessível:** a rota pública do rascunho não existe; um identificador de rascunho na
   URL do documento responde 404.
7. **Sem permissão:** elaborador sem permissão de publicar não vê o botão, e o POST é recusado com 404
   fora do escopo ou 403 dentro (conforme o inventário das negativas).
8. **Alteração direta do publicado:** `save` recusa; `UPDATE` pelo papel de runtime falha por
   privilégio; o gatilho recusa mesmo como superusuário.
9. **Correção com histórico:** o nº 2 torna sem efeito o nº 1, com motivo; o nº 1 continua no mesmo
   endereço, marcado; os bytes do nº 1 não mudam (hash).
10. **Falha na geração do PDF** (caractere fora do repertório): recusa antes de gravar, com o
    caractere apontado; nada é publicado; a trilha não registra publicação.
11. **Duplicado ou concorrente:** duas confirmações com a mesma chave devolvem o mesmo comunicado;
    duas chaves concorrentes geram nº 1 e nº 2, nunca dois nº 1.
12. **Prévia divergente:** o texto muda entre a prévia e a confirmação; a publicação é recusada pela
    assinatura da prévia.
13. **Reaproveitamento de Edital com comunicados:** o Edital derivado nasce sem comunicado nenhum.
14. **Suspensão com prazo vigente, suspensão integral, retomada, prorrogação, prazo recursal
    adicional:** fora da demanda A. Na A, a tela de elaboração aponta o caminho formal (§9.2).

---

## 12. Escopo recomendado para o MVP (demanda A)

1. Rascunho do comunicado (criar, editar, descartar), no Centro do Edital.
2. Prévia em PDF marcada, com o aspecto que terá na página pública.
3. Publicação com Autoridade Signatária habilitada, declaração do operador e confirmação pela
   assinatura da prévia.
4. Documento PDF/A composto pelo GPS: cabeçalho da unidade, "Comunicado nº N/AAAA", Edital, título,
   corpo com parágrafos e itens, local e data, autoridade, hash.
5. Lista "Edital e documentos" na página pública, com rota de download que lê os bytes gravados.
6. Tornar sem efeito, com ou sem substituto, com motivo.
7. Listagem e detalhe administrativos dos comunicados do Edital; o cartão "Documentos publicados"
   passa a listá-los.
8. Trilha, Relatório do Edital e guardiões: PDF/A, append-only, nenhum leitor de domínio,
   reaproveitamento sem cópia.

**Fora do MVP:** abrangência por Perfil, upload externo, e-mail, destaque, vínculo a ato, Kit,
modelos de texto, área do candidato, corpus do assistente.

---

## 13. Evoluções futuras e fora de escopo

**Da demanda A, para depois:** os itens "Evolução" do §8.1.

**Demanda B — situações excepcionais**, para auditoria e especificação próprias:

| Tema | Casos reais | O que existe | Pergunta central |
|---|---|---|---|
| **Suspensão e retomada das inscrições** | #2, #3 | Nada (`COM-5`) | Estado ou ato? O que acontece com rascunhos, com o prazo que corria e com a contagem de dias? A retomada redefine o término por Retificação ou pelo próprio ato? |
| **Suspensão do Edital** | #4 | Só o cancelamento | Suspensão sine die, revogação ou anulação? Que atos continuam operáveis (`COM-7`)? |
| **Documento e aviso do cancelamento** | #4; L6 da análise de 17/11 | Frase de estado sem documento (`COM-6`) | Gerar documento no molde dos outros atos? Avisar os inscritos? Corrigir o "Acontecendo agora" do Cronograma (D2)? |
| **Prazo recursal adicional** | #15, #17 | Retificação da janela; prazo próprio só para quem mudou na `185` | Ato próprio, por motivo de incidente, dirigido a quem foi afetado? |
| **Sorteio sem disputa** | #8, #21 | Não verificado para a lista ampla; a `155` trata a reservada | O GPS registra a não realização, com documento? |
| **Remanejamento de polo** | #20 | Nada; não previsto no Edital | É matéria do certame ou da matrícula? |
| **Ajuste de data do Cronograma** | #1, #9, #16 | Só a Retificação completa (`COM-4`) | Uma Retificação de Cronograma mais leve reduziria o incentivo ao comunicado indevido? **Toca a Constituição** (Princípio II) e precisa de decisão de governança |
| **Remarcação em massa da agenda** | #12 | Individual (FR-7240 da `167`) | Já recusada na 167; o caso real reforça a pergunta |

**Fora de qualquer escopo:** CMS, páginas livres, notícias, mídia, editor rico, validação semântica do
texto.

---

## 14. Riscos e dependências

| Risco | Probabilidade | Efeito | Mitigação |
|---|---|---|---|
| Comunicado usado como Retificação informal | **Alta**: é a prática atual (15 de 21) | Divergência pública, como a do Princípio II | Orientação, declaração, transparência (§10.2); a demanda B antes ou junto (Q-COM-7) |
| Comunicado usado para "suspender" antes de existir a suspensão | Alta, se A sair antes de B | O sistema recebe inscrições que a instituição declarou suspensas | Q-COM-7 |
| Texto com dados pessoais | Média | Exposição em PDF imutável, **que não se apaga** | Orientação; recusa de CPF (Q-COM-11); a correção torna sem efeito, mas os bytes ficam: risco a avaliar pela LGPD |
| Assinatura por quem não é Autoridade habilitada (Comissão, Coordenação) | Média | O caso real não cabe | Q-COM-3 |
| Assistente responder a partir do comunicado | Baixa no MVP | Resposta contrária ao Edital | Fora do corpus |
| Inflação de seções na página pública | Baixa | Fragmentação | Lista única de documentos |
| Contagens e guardiões quebrarem (PDF/A, `M`, vocabulário) | Certa | CI vermelho | Atualizar junto, na mesma spec |

**Dependências:** a demanda A não depende de nada que falte no código. A demanda B depende de
validação institucional e jurídica.

---

## 15. Decisões pendentes

| # | Questão | Proposta padrão desta auditoria |
|---|---|---|
| **Q-COM-1** | Adotar "Comunicado" como ato próprio do Edital, declarativo, com a regra de efeito nulo escrita no molde da FR-1242 da `066`? | Sim |
| **Q-COM-2** | Quem elabora e quem publica? Com homologação e segregação, como a Retificação, ou gesto único? | Elaborar: Elaborador ou presidência da comissão. Publicar: Publicador ou presidência, com **capacidade própria** (`comunicado:publicar`), sem homologação. É informação: o ciclo da Retificação seria desproporcional e empurraria de volta para o Drive |
| **Q-COM-3** | Quem assina? Só Autoridade Signatária habilitada, ou também "Comissão do processo seletivo" e "Coordenação do curso", como nos casos reais? | Só Autoridade habilitada no MVP. A Comissão como signatária é questão institucional |
| **Q-COM-4** | Abrangência por Perfil no MVP? | Não: Edital inteiro, com o destinatário dito no título |
| **Q-COM-5** | Em que estados se publica? | Edital `PUBLICADO` ou `ENCERRADO`, Processo `ATIVO`. `CANCELADO`: recusar até a demanda B dizer o que o cancelamento publica |
| **Q-COM-6** | Correção só por "tornar sem efeito" (com ou sem substituto)? | Sim |
| **Q-COM-7** | Ordem entre A e B | Iniciar a **auditoria** de B já; especificar A em seguida; **não pôr A em produção** sem ao menos um roteiro documentado para a suspensão |
| **Q-COM-8** | Links clicáveis no PDF da família? | Não no MVP: endereço por extenso no PDF, clicável na página. Estender `render_documento` com navegação é incremento próprio |
| **Q-COM-9** | Upload de PDF externo? | Fora do MVP (§10.3) |
| **Q-COM-10** | Aviso por e-mail de comunicado? | Evolução, com a regra "e-mail quando o candidato precisa agir" |
| **Q-COM-11** | Recusar CPF no texto? | Sim, por padrão numérico; nome não |
| **Q-COM-12** | Validação institucional e jurídica: remissão a norma externa (#19); data prevista do Cronograma vincula? (#9); Libras para comunicado; comunicado no corpus do assistente | Levar ao setor e à procuradoria antes da spec, sem bloquear o rascunho dela |

**Decisões da demanda B** (para a auditoria própria): Q-SUS-1, suspensão como estado do Edital ou
como ato sobre o período; Q-SUS-2, efeito sobre rascunhos e prazos; Q-SUS-3, a retomada redefine
datas por ato ou por Retificação; Q-SUS-4, documento e aviso obrigatórios; Q-SUS-5, suspensão do
Edital × cancelamento × revogação.

---

## 16. Parecer

**Existe uma lacuna funcional real no GPS?** Sim. Não há publicação informativa, e a matriz de
15/10 já a registrava (ED-32). Seis dos 21 casos reais dependem só dela.

**Faz sentido que Comunicado seja um conceito próprio?** Sim, como **ato de execução declarativo**,
distinto do Aviso (e-mail sobre um ato) e da Retificação (mudança normativa).

**Deve existir independentemente de marcos e etapas?** Sim. Ele se prende ao Edital; nenhum
comunicado informativo real se prende a etapa ou marco.

**Quais exemplos o comunicado livre atende?** #5, #6, #13, #14, #19 e #20 (a orientação), e a parte
de aula inaugural do #1. O 126/2024 (aula inaugural) é o caso-modelo.

**Quais exigem ações estruturadas?** Os oito de Retificação (#1, #7, #9, #10, #11, #15, #16, #18) e
os sete de ação operacional (#2, #3, #4, #8, #12, #17, #21).

**O GPS suporta essas ações?** A **Retificação**, sim, embora pesada para uma data. A **revisão de
resultado** e a **remarcação** individual, também. A **suspensão**, a **retomada**, o **prazo recursal
adicional** e o **documento do cancelamento**, não.

**Um documento de ação operacional pode se chamar "Comunicado"?** Sim, como apresentação, desde que o
ato tenha modelo e efeito próprios. O que não pode é um Comunicado livre produzir efeito.

**É possível reutilizar a infraestrutura?** Quase inteira: compositor, PDF/A, contexto do ato,
autoridade, armazenamento append-only, rota pública e lista "Edital e documentos". Faltam parágrafos e
itens no texto da família, que é ajuste pequeno.

**Melhor localização na gestão?** O cartão "Documentos publicados" do Centro do Edital, com uma página
"Comunicados do Edital". Nada na barra de navegação.

**Como apresentar ao candidato?** Na lista "Edital e documentos" que já existe, datada e única, e não
em seção nova nem numa timeline que desmonte o desenho da `024`.

**Uma feature ou várias?** Duas especificações: **A (Comunicados)** e **B (Suspensão e retomada)**. Os
demais temas ficam registrados (§13).

**A proposta está madura para especificar?** **A, sim**, depois de Q-COM-1 a Q-COM-8. **B, não**:
precisa de auditoria e de validação institucional.

---

## 17. Condução pelo SDD / Spec Kit

1. **Decisões.** O responsável pelo produto responde Q-COM-1 a Q-COM-12, e esta auditoria ganha uma
   seção "Decisões do usuário", como a da validade.
2. **Spec A** — `/speckit-specify` com `--number` próprio (memória "numeração da spec não segue a
   pasta"). Título sugerido: "Comunicados do Edital". O texto de entrada pode ser o §12, as regras
   do §8.3 e as decisões. Cenário de ponta a ponta exigido pelo Princípio VI: o Publicador escreve,
   vê a prévia, publica, o candidato lê na página pública; depois o Publicador torna sem efeito e
   publica o substituto. Tudo pela interface, sem shell.
3. **Na spec A, cobrar explicitamente** (memória "casos-limite são requisitos"):
   - o guardião de "nenhum leitor de domínio";
   - a exclusão no reaproveitamento e na importação;
   - o 11º tipo de PDF/A;
   - o `M` do `provisionar_papeis`;
   - a entrada nas Novidades do GPS, que é anúncio, e não relatório (`doc/curadoria-das-novidades.md`).
4. **Auditoria B** — "Suspensão, retomada e documento do cancelamento", em sessão própria, partindo do
   §4.1, do §4.2 e do §13. Só depois `/speckit-specify`.
5. **Registros sem escopo:** `COM-12` (PDF/A da 185 e da 187), `COM-4` (custo da Retificação de
   data), D2 (Cronograma "acontecendo agora" em Edital cancelado), que pode ser corrigido dentro da B
   ou como achado próprio em `doc/`.
