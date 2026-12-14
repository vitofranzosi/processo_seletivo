# Prova de conceito — importação estruturada de editais

*Prova de conceito de 10/12/2026, sobre a `main` em `7dafe92f`. Ela continua a
[auditoria de viabilidade](auditoria-importacao-estruturada-2026-12-10.md) e segue as decisões que o
usuário registrou nela no mesmo dia.*

*Nada do domínio foi alterado: nenhuma migration, regra de negócio, tela ou fluxo existente. Nenhuma
spec foi aberta. O código experimental fica isolado em
[`experimentos/importacao-poc/`](../experimentos/importacao-poc/README.md) e **não deve ser
mesclado na `main`**. Os caminhos de código são relativos a `backend/processo_seletivo/`.*

**Convenção.** **[M]** é medido nesta prova. **[E]** é estimado, sempre com a conta à vista. **[I]**
é inferência. **[R]** é recomendação.

> **A prova não autoriza a implementação.** Ela responde às perguntas de viabilidade e lista no
> §13 as decisões que dependem do usuário antes da spec.

---

## 1. Resultado em uma página

**A importação é viável nas duas dimensões, com qualidade acima das metas experimentais.**

| Meta experimental (10/12) | Resultado | Situação |
|---|---|---|
| Cobertura ≥ 80% dos campos elegíveis | **98,1%** (808 de 824) **[M]** | atingida |
| Exatidão ≥ 95% | **99,9%** (807 de 808) **[M]** | atingida |
| Zero alucinações não sinalizadas | **0** inventadas; 1 inventada **e sinalizada** pelo próprio arquivo **[M]** | atingida |
| Redução ≥ 50% do esforço total | **86% a 91%** das interações de digitação **[E]**; a conferência humana **não foi medida** (§7) | provável, **não demonstrada** |
| Preservação integral das invariantes | toda gravação passou por `replace_draft`; nenhuma regra foi contornada **[M]** | atingida |
| Dependência de IA no GPS | nenhuma: o GPS só lê JSON **[M]** | atingida |

**Nas informações críticas**, separadas como foi pedido: **258 de 258 corretas** **[M]**. São 42 de
vagas, 16 de percentuais, 81 de datas e horas, 21 de pontuações e 98 de obrigatoriedade e
aplicabilidade documental, conferidas por um verificador independente. Uma amostra de cerca de 60
delas foi conferida também à mão.

**O que a prova revelou de mais importante não é a extração, e sim o que acontece entre o arquivo
e o rascunho.**

1. **A hora é o maior problema de materialização.** 92 dos 98 instantes do cronograma não têm hora
   no edital, e o GPS não tem Evento "só com data". Sem uma política, só 3 dos 59 Eventos chegam ao
   rascunho. Com a convenção de 00h00/23h59 chegam os 59, mas o PDF passa a imprimir "às 00h" em
   hora que o edital nunca disse (§8).
2. **Documentos condicionais da inscrição não cabem no domínio.** O domínio só admite condição no
   documento obrigatório da convocação (D-004 da `131`). Eram 17 os documentos não materializados na
   primeira rodada. Uma instrução a mais na *skill* (versão 0.2) recuperou 7. Os 10 que restam são
   condições reais: alistamento militar, "só indígenas" dentro da PPI, "servidores do Ifes" (§6.3).
3. **O próprio GPS faz a maior parte da conferência.** Em todos os editais, os Impede e Avisos do
   assistente apontaram, sem nenhum código novo, o que a importação não trouxe ou trouxe com defeito:
   - a numeração digitada;
   - os rótulos que faltam às Etapas decisórias;
   - o caractere sem grafia;
   - o barema que não fecha;
   - o período de inscrição invertido.
4. **A proveniência e as pendências da extração persistem sem entidade nova.** Elas ficam no
   `detalhe` do evento de trilha da importação, o campo JSON *append-only* que a `051` criou para a
   Revisão. E sobrevivem às gravações seguintes das etapas (§9).

**Parecer [R]:** avançar para a especificação, com o escopo revisado do §12 e com uma condição: uma
sessão cronometrada com a equipe (§7.3), que mede a única variável que esta prova não podia medir —
o tempo humano de conferir.

---

## 2. O que foi feito, e como

| Passo | Como | Artefato |
|---|---|---|
| Contrato experimental | JSON Schema 2020-12, `gps.edital.configuracao/0.1-experimental` | `contrato/esquema.json` |
| *Skill* | Núcleo independente de fornecedor, com exemplo e tabela de ambiguidades | `skill/NUCLEO.md`, `skill/exemplos/` |
| Amostra | Cinco editais reais com texto, mais um digitalizado | §3 |
| Extração | **Um agente por edital, isolado**: recebeu só a *skill*, o esquema e o PDF. Não teve acesso ao código do GPS, às auditorias nem aos outros resultados. O agente faz o papel da "LLM do usuário" | `resultados/<e>/extraido.json` |
| Verificação | **Outro agente por edital**: recebeu a rubrica, o arquivo e o PDF, julgou campo a campo e enumerou, a partir do edital, o que faltou. Mais uma amostra de cerca de 60 valores críticos conferida à mão contra `pdftotext` | `verificacao/RUBRICA.md`, `resultados/<e>/verificacao.json` |
| Materialização | Tradutor puro, do contrato para o *payload*, e um comando experimental no molde de `reaproveitar_edital`: trava, idempotência, rascunho vazio, teto, `replace_draft` e trilha com `detalhe`. Banco de demonstração próprio, `ps_poc_importacao` | `ferramentas/tradutor.py`, `materializar.py`, `executar.py` |
| Conferência | A importação inteira num *savepoint* revertido, com contagem de resíduos | `materializar.conferir` |
| Garantias | 12 casos: idempotência, conflito, rascunho cheio, revisão, permissão, escopo, estado, forma, conteúdo hostil, aninhamento, vínculo assinado, trava | `ferramentas/garantias.py`, `resultados/garantias.json` |
| Proveniência | Uma gravação de etapa simulada com os leitores da própria interface; depois, conferência das origens | `ferramentas/proveniencia.py` |
| Telas | Os Editais importados abertos no `runserver`, como Elaborador; a prévia do PDF renderizada | `resultados/evidencias/` |
| Medição | Consolidação das verificações e das materializações | `ferramentas/medir.py`, `resultados/matriz.json` |

**As datas foram transpostas para o futuro depois da extração** (`executar.transpor`): o menor número
de anos inteiros que põe a primeira data a 30 dias de hoje, que deu 1 ano em todos os editais. O
arquivo extraído não muda, e os erros da fonte continuam nele.

**Duas correções da fonte foram simuladas como decisão humana**, e cada uma está escrita no próprio
arquivo, em `fonte.observacao`. Foi preciso corrigir um único campo do 173 (§5).

---

## 3. A amostra

| Edital | Tipo | Páginas | Texto | Perfis | Reserva | Barema | Por que entrou |
|---|---|---:|---|---:|---|---|---|
| 76/2026 | chamada pública de curso técnico, por sorteio, só cadastro de reserva | 7 | sim | 5 polos | não | não | sorteio, polos, "CR" sem número, fonte com 6 polos anunciados e 5 listados |
| 77/2026 | vagas remanescentes de FIC, por sorteio | 9 | sim | 1 | não | não | remanescentes, documento condicional, data fora de ordem na fonte |
| 28/2026 | pós-graduação EaD | 23 | sim | 7 polos | AC/PcD/PPI por polo | não | o maior quadro (21 linhas); ano trocado na fonte; tabelas em várias páginas |
| 14/2026 | seleção de bolsista (orientador de TFC) | 17 | sim, exportado do Google Docs | 7 códigos | "Grupos" de prioridade, que não são cota | títulos + entrevista | barema, faixas qualitativas, caracteres invisíveis |
| 173/2025 | seleção de bolsista (designer educacional) | 18 | sim | 1, só cadastro de reserva | PcD/PPIQ por ordem ordinal | títulos | reserva que o GPS não representa; início das inscrições depois do fim |
| 73/2026 | seleção de bolsista, **digitalizado** | 27 | **não** | 1 | PcD/PPIQ/PTT | títulos + entrevista | sem OCR (§10.3) |

---

## 4. O contrato experimental, e as inconsistências da auditoria resolvidas

O esquema está em `experimentos/importacao-poc/contrato/esquema.json`, com 9 definições de objeto.

**Proveniência: obrigatória, e por objeto** — resolve a contradição entre o §6.2 e o §10.3 da
auditoria. Todo objeto normativo (Perfil, Modalidade, Evento, Etapa, critério, documento, seção,
pendência) exige `origem: {pagina, trecho}`, com `item` opcional. O esquema diz que a origem *"serve
à conferência humana; não é evidência de que o valor está certo"*. Na prova, os cinco extratores
cumpriram a exigência sem nenhuma falha de validação, então o custo para quem produz é baixo.

**Tempo: data e hora separadas, e a hora pode faltar.** `instante = {data, hora}`, em que `hora` é
`"HH:MM"` ou `{"estado": "ausente"}`. Não há fuso no arquivo: o GPS aplica a zona institucional
(`shared/tempo.py:16`). Quem decide a hora ausente é uma política explícita do tradutor (§8).

**Ausente, incerto e não se aplica**, nos campos em que a diferença importa: vagas, cadastro de
reserva, número e ano do Edital, percentual, pontuação, hora. O `incerto` exige `motivo` e
`evidencias`, e os extratores o usaram bem. No 77, o cadastro de reserva ficou incerto entre "até 30
suplentes" para análise e limite de reserva; o verificador aceitou o juízo.

**Versão.** A versão vai no próprio campo `contrato` (`const`), e qualquer outro valor é recusado
pela forma. O contrato é independente de `SCHEMA_VERSION` (26): nada do formato canônico aparece
nele.

**Lacunas do contrato 0.1 que a prova revelou** **[M]**:

| Lacuna | Sintoma | Correção proposta na 0.2 |
|---|---|---|
| Rótulos da Etapa decisória | Impede `field_constraint_violated` (2 por Etapa decisória) no 77 e no 28 | `rotulos: {favoravel, desfavoravel}` na Etapa |
| Documento com a Modalidade repetida como condição | documento descartado sem necessidade (6 casos, mais 1 "quando pertinente") | instrução 0.2 da *skill* (feita, §6.3) |
| Carga horária do curso, comum a todos os Perfis | 12 omissões no 76 e no 28: ficou só no texto | um campo comum no Edital, que o tradutor espalha pelos Perfis, listado como derivado |
| Momento do documento que não é inscrição nem convocação ("até 30 dias após o início do curso") | um encaixe forçado, sinalizado | pendência, sem campo novo: o domínio só tem os dois momentos |

---

## 5. Resultados por edital

Todos os números são **[M]**, salvo a coluna de interações, que é **[E]** (§7).

| | 76 | 77 | 28 | 14 | 173 |
|---|---:|---:|---:|---:|---:|
| Tempo de extração (máquina) | 127 s | 136 s | 204 s | 209 s | 186 s |
| Falhas de validação antes de passar | 0 | 0 | 0 | 0 | 0 |
| Informações elegíveis | 95 | 93 | 280 | 195 | 161 |
| Cobertura | 94,7% | 100% | 97,5% | 97,9% | 100% |
| Exatidão | 100% | 100% | 100% | 99,5% | 100% |
| Críticas corretas | 22/22 | 30/30 | 92/92 | 57/57 | 57/57 |
| Pendências da extração procedentes | 12/12 | 14/16 | 27/27 | 16/17 | 20/20 |
| Sinalizações que faltaram | 1 | 3 | 3 | 2 | 4 |
| Conferência em *savepoint* | 81 ms | 71 ms | 153 ms | 113 ms | 122 ms |
| Importação | 20 ms | 17 ms | 30 ms | 22 ms | 24 ms |
| Objetos não materializados | 0 | 1 | 3 | 3 | 6 |
| Valores completados pelo GPS (e listados) | 11 | 14 | 35 | 25 | 18 |
| Pendências do GPS depois de importar (Impede / total) | 10/21 | 4/30 | 20/83 | 22/53 | 3/44 |
| Interações: manual → com importação | 109 → 9 | 148 → 10 | 303 → 30 | 265 → 21 | 244 → 23 |

**Leitura por edital [I]:**

- **76.** O mais simples. A divergência "6 polos anunciados, 5 listados" foi sinalizada pela *skill*
  e conferida pelo tradutor, pelo campo `contagens`. Os 10 Impede são todos da Classificação, que
  está fora do escopo: falta marco e forma de convocação nos 5 Perfis.
- **77.** Nenhum erro. A condição do alistamento militar foi preservada palavra por palavra, e por
  isso o documento não foi materializado: o domínio não tem onde pô-la.
- **28.** O maior. Chegaram ao rascunho as 280 vagas, as 21 linhas do quadro, as 14 Modalidades com
  fundamento, data e percentual (a data da Resolução estava só no Anexo III, e a *skill* a achou) e os
  18 Eventos. O "07/04/2025 a 06/05/2026" da fonte foi preservado; não bloqueia, porque o início vem
  antes do fim, mas aparece como Aviso.
- **14.** O barema completo, com 10 critérios, pontos por unidade e unidade. Os 7 Impede de
  `caractere_sem_grafia` são o "‒" (U+2012) do Google Docs: pela decisão de 08/10
  (`publicacoes/domain/grafia.py:9-14`), quem reescreve é quem assina, e o tradutor **não** deve
  normalizá-lo.
- **173.** A fonte tem o início das inscrições **depois** do fim ("31/12/2026 a 13/01/2026"). A
  *skill* o preservou, como manda a regra. O GPS recusou a importação inteira (`invalid_schedule`) e
  traduziu a recusa para a referência do arquivo: `ev-02`, campo `endAt`. A pessoa corrigiu um campo
  no arquivo e reimportou. **A correção "óbvia" estaria errada**: o ano trocado é o do início
  (2025), e não o do fim. Só a sequência do cronograma o revela.

---

## 6. Materialização: o que chega ao rascunho

### 6.1 Por coleção (rodada mais recente de cada edital) [M]

| Coleção | Extraídos | Materializados | Perda e causa |
|---|---:|---:|---|
| Perfis | 21 | **21** | — |
| Modalidades | 16 | **16** | — |
| Regra Normativa (fundamento, data e percentual) | 16 | **14** | 2 no 173: o edital não diz a data da norma, que o domínio exige (`perfis.py:111-116`). Uma delas também tinha percentual incerto ("de 5% a 20%") |
| Linhas do quadro | 21 | **21** | — |
| Eventos, com a convenção de hora | 59 | **59** | 68 horas completadas e listadas |
| Eventos, sem completar a hora | 59 | **3** | a hora ausente |
| Etapas | 8 | **8** | — |
| Critérios do barema | 15 | **15** | no 73, recusado (§10.1) |
| Documentos, *skill* 0.1 | 49 | 32 | condição |
| Documentos, *skill* 0.2 | 49 | **39** | 10 condições reais na inscrição |
| Seções (chaves) | 52 | **52** | — |
| Teto de inscrições | 1 | **1** | — |

### 6.2 Por que não materializar, em vez de aproximar [R]

Cada objeto não materializado é **listado** na conferência e guardado na trilha (§9). Nenhum é
descartado em silêncio. O critério é o que a decisão de 10/12 pediu: *"impedir que conceitos não
suportados sejam convertidos em configurações semanticamente incorretas"*.

O estudo de esforço de 21/09 tinha publicado nove documentos condicionais como "(facultativo)",
justamente por aproximação. A prova não repetiu isso.

### 6.3 A iteração da skill: causa antes de escopo [M]

A primeira rodada deixou de fora 17 documentos. Antes de propor reduzir o escopo, a prova
classificou a causa de cada um, como o usuário pediu:

| Causa | Quantos | Exemplo | Correção |
|---|---:|---|---|
| **Skill/contrato**: a Modalidade repetida como condição | 6 | "Para candidatos às vagas reservadas PcD", com `codigo_da_modalidade: PcD` | instrução 0.2 → **recuperados** |
| **Skill**: "quando considerar pertinente" lido como condição | 1 | 14/2026, doc-pontuacao | instrução 0.2 → recuperado |
| **Domínio**: condição real na inscrição | 10 | alistamento militar; "só indígenas" dentro da PPI; "servidores do Ifes" | nenhuma na importação: é achado (§11) |
| **Tradução**: critério sem documento, por causa do documento ausente | 5 | barema do 14 | resolvido junto com o documento |

A rodada 0.2 levou de 6 a 13 segundos por edital, porque mexeu só nos documentos.

---

## 7. Esforço

### 7.1 O que foi medido e o que não foi

**[M]** Os tempos de máquina: de 2 a 3,5 minutos de extração por edital, e milissegundos de
conferência e de importação.

**Não foram medidos** os tempos humanos de conferir, corrigir e configurar à mão. A prova não teve
pessoa da equipe operando a interface, e um número inventado aqui seria pior do que nenhum.

### 7.2 Interações [E]

As interações foram contadas com os custos unitários da reavaliação de 26/09
(`doc/reavaliacao-pos-consolidacao-2026-09-27/anexo-A-composicao.md:27`). O cálculo está em
`ferramentas/medir.py`:

- **Manual**:
  - o primeiro Perfil inteiro, e os irmãos já com a duplicação da `043`;
  - 6 por Modalidade e 1 por linha do quadro;
  - 6 por Evento, 8 por Etapa e 6 por critério;
  - 4 por documento e 2 por seção;
  - 7 da identificação e 1 do teto.
- **Com importação**:
  - 4 para importar;
  - 1 por informação errada ou omitida (pela verificação);
  - o custo manual de cada objeto não materializado;
  - 2 por Etapa decisória, pelos rótulos.
  - Entre parênteses, o pior caso de corrigir também as horas completadas.

| | Manual | Com importação | Redução |
|---|---:|---:|---:|
| Soma dos cinco editais | **1069** | **93** (149) | **91%** (86%) |

A Classificação ficou fora da conta, nos dois lados: ela custa o mesmo com ou sem importação.

### 7.3 O ponto de equilíbrio da conferência [E]

Importar só vale a pena se **conferir** custar menos do que a digitação poupada. Na amostra, a
importação poupa (1069 − 149) = 920 interações sobre 824 informações elegíveis. Ou seja: **conferir
uma informação com o PDF ao lado precisa custar menos do que digitar ~1,1 campo.**

**[I]** É provável que custe menos. Na composição manual a pessoa já lê o PDF para digitar, e a
origem (página e trecho) poupa a busca. Mas "provável" não é medida.

**[R]** Antes da spec, a equipe deve fazer uma sessão cronometrada:
- dois editais da amostra de tamanho parecido;
- um composto à mão e outro importado, conferido e corrigido;
- trocando a ordem entre duas pessoas.

É a última incógnita do valor operacional.

---

## 8. Horas ausentes

**[M]** Dos 98 instantes extraídos, **92 não têm hora no edital**. O início das inscrições não tem
hora em nenhum dos seis. O fim tem "23h59" em três, e a hora vem do corpo do edital (item 5.2), não
da tabela. As únicas outras horas são as dos sorteios ("às 10h").

**[M]** O GPS **não tem Evento sem hora**: `validate_event` exige instante com fuso
(`editais/domain/cronograma.py:25`). E o PDF imprime a meia-noite expressamente, por decisão
documentada (`publicacoes/infrastructure/humano.py:67-70`). Com a convenção, a prévia do PDF do 77
diz: *"Publicação do Edital — 07/08/2027, às 00h"* e *"Classificação Preliminar — 17/09/2027, às
00h"*. São horas que o edital original nunca afirmou (`resultados/evidencias/e77-previa.pdf`).

| Política | Eventos materializados | Efeito no documento | Avaliação [R] |
|---|---|---|---|
| Não completar (o Evento vira pendência) | 3 de 59 | nenhum | inviável: o Cronograma volta a ser digitado |
| Convenção única 00h00/23h59 | 59 de 59 | "às 00h" em publicações e resultados | aceitável **só** com confirmação explícita, e mesmo assim deixa uma afirmação falsa de hora no documento |
| **Convenção por papel, confirmada na conferência** | 59 de 59 | período de inscrições e de recursos: início 00h00 e fim 23h59. Evento de um dia: a convenção que a equipe definir | **recomendada para o MVP**, com a lista "o GPS completou estas 68 horas" na conferência e a pergunta à equipe (§13) |
| Evento "dia inteiro" no domínio | 59 de 59 | "em 07/08/2027", sem hora | a solução certa a longo prazo, mas muda o domínio e o PDF: é **achado**, e não escopo (§11) |

**[I] A convenção da auditoria não serve para todo tipo de Evento**, como o usuário suspeitou. Para
período ela é defensável ("até 23h59" é prática corrente e aparece no corpo dos editais). Para
publicação e resultado, "às 00h" é invenção.

**Não foi possível verificar a prática da equipe** pelo repositório. Os cenários de treinamento e o
`seed_demo` usam horas arbitrárias de teste. É pergunta para a equipe.

---

## 9. Proveniência e pendências da extração

### 9.1 Onde guardar, sem entidade nova [M]

`RegistroAuditoria.detalhe` (`auditoria/models.py:22-26`) é um `JSONField` *append-only*. A `051`
o criou para que *"a Revisão possa dizer de onde veio um valor materializado e se ele ainda é o
gravado"*. A prova grava ali, no evento `IMPORTAR_CONFIGURACAO`:

- a fonte (arquivo, páginas, *hash*), o contrato e quem produziu;
- a política de hora;
- as **origens por identidade** (`uuid → {pagina, item, trecho}`);
- as **pendências da extração**, os **não materializados**, os **valores completados** e os **avisos
  de conferência** (contagem anunciada × extraída, soma do quadro × vagas).

O registro tem de 11 a 34 KB por edital. **Nenhum valor normativo é guardado ali**: a fonte
autoritativa continua sendo o rascunho (Princípio II).

### 9.2 Sobrevive à elaboração? [M]

`ferramentas/proveniencia.py` simula a gravação de uma etapa como a interface a faz: relê as cinco
coleções por `forms.*_persistidos` e regrava por `replace_draft`. Resultado no 28:

- identidades preservadas;
- as **7 de 7** origens de Perfil continuam resolvendo;
- as 27 pendências da extração seguem legíveis.

É o mesmo padrão de `interface/origens.py`. A origem por identidade vale enquanto o objeto existir;
para dizer "ainda é o valor importado", falta guardar o resumo do valor (FR-935 da `051`), o que
fica para a fase 2.

### 9.3 As quatro coisas que a tela precisa separar [R]

Distinção pedida pelo usuário:

| | Onde mora | Quem calcula | Vive até |
|---|---|---|---|
| Pendência do GPS | `validate_for_publication`, recalculada a cada tela | o domínio | ser resolvida |
| Pendência da extração | `detalhe` do evento de importação | quem produziu o arquivo | o Edital sair da elaboração |
| Proveniência | `detalhe`, por identidade | quem produziu o arquivo | o objeto ser removido |
| Valor materializado | o rascunho | a pessoa, a partir da importação | a publicação |

**[R] MVP:** um painel "Da importação", em todas as etapas enquanto o Edital estiver em elaboração.
Ele lista as pendências da extração e os não materializados, cada um com a página do edital. A
pendência da extração **não** entra em "O que falta para submeter", que é do GPS. A origem por campo
na Revisão fica para a fase 2.

---

## 10. Barema

### 10.1 O que se viu [M]

| Edital | Critérios | Resultado |
|---|---:|---|
| 14/2026 | 10 (títulos 5, entrevista 5) | **materializado inteiro**, com pontos por unidade e unidade; 14 pontuações críticas corretas |
| 173/2025 | 5 | **materializado inteiro**; 7 pontuações críticas corretas |
| 73/2026 (digitalizado) | 13 | **recusado pelo domínio**: a Etapa vale 100 e os critérios somam 123, porque só a **maior** titulação conta. `validate_stages` exige que a máxima da Etapa seja a soma das máximas (`etapas.py:478-505`) |

**Não representável, e sinalizado** pela *skill*:
- as faixas qualitativas da entrevista ("Fracos / Bons / Ótimos"), no 14 e no 73;
- a regra "só pontua o que excede o exigido no Perfil", no 14;
- a autopontuação que limita a comissão, no 173.

### 10.2 Avaliação [R]

**Incluir o barema no MVP.** Ele é tabela no edital, a representação da `146` casa com a forma
dos editais, e o custo manual é alto (6 interações por critério). A exatidão medida foi total.

O caso do 73 **não é falha da importação**: é limite do domínio, que hoje não representa critérios
mutuamente exclusivos. A recusa é clara e aponta a Etapa. Nesse caso a pessoa importa sem a
pontuação máxima da Etapa, ou configura o barema à mão. Fica registrado como achado (§11).

### 10.3 O edital digitalizado (73/2026), registrado à parte

**[M]** O PDF não tem camada de texto (`pdftotext` extrai 27 caracteres), e a máquina não tem OCR.
Mesmo assim, o extrator leu as 27 páginas como **imagem**, em quatro chamadas, e produziu um arquivo
válido em cerca de 5 minutos: 1 Perfil, 3 Modalidades, 18 Eventos, 3 Etapas, 13 critérios, 15
documentos e 21 pendências. Nenhuma página ficou ilegível.

A leitura visual achou na fonte:
- um barema que soma 123 para um total de 100;
- faixas de entrevista que se sobrepõem;
- um cabeçalho de anexo de outro curso.

**Não foi verificado campo a campo.** A exatidão do digitalizado não está medida, e os trechos de
origem são **transcrições** da imagem, e não cópias. A importação foi recusada pela regra do barema
(§10.1).

**[I]** É possível, mas mais caro: uma imagem por página consome muito contexto. E o risco de erro de
transcrição não é mensurável pelo próprio extrator. A orientação ao usuário deve dizer isso.

---

## 11. Inventário de erros, ambiguidades e limitações, por causa

| Causa | Achado | Exemplos | Efeito |
|---|---|---|---|
| **Extração** | carga horária comum não propagada | 76, 28 (12 omissões) | baixo; o texto a mantém |
| **Extração** | cautela excessiva | 14: dois capítulos sem chave, quando `informacoes-gerais` os comportava; "classificatória" marcada incerta sem necessidade | baixo |
| **Extração** | sinalizações que faltaram | 13 na amostra: regras secundárias (escolha de polo, desistência em 6 dias, último envio prevalece) | médio; a pessoa não é avisada |
| **Contrato** | rótulos da Etapa decisória | 77, 28 | Impede claro |
| **Contrato** | Modalidade repetida como condição | 6 documentos | corrigido na 0.2 |
| **Tradução** | numeração digitada no texto | todos; Impede `typed_numbering_conflict` | corrigido no tradutor: a retirada é determinística e listada |
| **Tradução** | hora ausente | 92 de 98 instantes | política de hora (§8) |
| **Domínio** | condição de documento na inscrição | 10 documentos | não materializados; **achado** a registrar, não escopo |
| **Domínio** | Evento sem hora | todos | **achado** a registrar |
| **Domínio** | data da norma exigida na Regra Normativa | 173 | 2 regras não materializadas |
| **Domínio** | critérios mutuamente exclusivos no barema | 73 | importação recusada; **achado** |
| **Domínio** | reserva por ordem ordinal de chamada | 173, 73 | sem quadro; pendência |
| **Domínio** | cadastro de reserva sem "não declarado" | 77, 28, 14, 76 | completado como "nenhum" e listado |
| **Fonte** | ano trocado, início depois do fim, contagem que não fecha, remissões erradas | 28, 173, 76, 14, 77 | preservados e sinalizados; o GPS bloqueia ou avisa |
| **Fonte** | caractere fora da grafia | 14 (U+2012) | Impede; quem reescreve é quem assina |
| **GPS (benefício)** | remissões a itens renumerados | todos (até 23 Avisos no 28) | o assistente avisa `cross_reference_*`; a pessoa reescreve |

**Achados de domínio**: pela convenção, o que a prova encontrou vira registro, e não escopo da
importação. Os quatro marcados como **achado** acima são os candidatos a registro em `doc/`, se o
usuário quiser.

---

## 12. Escopo revisado do MVP [R]

**Entra:**
- identificação, para conferência;
- teto de inscrições;
- Perfis (com requisitos, atribuições, carga horária e remuneração);
- Modalidades com Regra Normativa;
- quadro de vagas, com a ampla declarada quando há reserva;
- Cronograma, com a política de hora confirmada;
- Etapas, com forma, caráter, notas, Evento e **rótulos**;
- **barema**;
- documentos (com Perfil, código de Modalidade e condição só onde o domínio a admite);
- seções textuais;
- pendências da extração e proveniência por objeto, **persistentes na trilha**.

**Operação:**
- só em rascunho vazio;
- conferência em *savepoint* revertido, que mostra o que vem, o que não vem, o que o GPS completou,
  as pendências da extração e os Impede e Avisos do GPS;
- confirmação vinculada por assinatura ao conteúdo conferido e à revisão;
- recusa inteira nas camadas de forma, tradução e domínio, com a recusa traduzida para a `ref` do
  arquivo.

**Fica para depois:**
- a origem por campo na Revisão, com o resumo do valor;
- anexos;
- Requerimento de Matrícula;
- fatos declarados;
- alcance, efeito e deliberação da Etapa.

**Fora** (como decidido): Classificação, corte, sorteio, desempate, reversão, convocação, API,
exportação, mesclagem e Retificação.

**A *skill* como recurso oficial** (decisão do usuário):
- a pasta do contrato com a *skill* versionada junto;
- um teste da suíte que passa cada exemplo pelo esquema, pelo tradutor e pelo `replace_draft`;
- a página de orientação na gestão, com o arquivo para baixar.

**O esforço do MVP** fica como a auditoria estimou (§13 dela), com +1 pelos rótulos e pela política
de hora por papel.

---

## 13. Decisões que precisam do usuário antes da spec

| Id | Questão | Recomendação |
|---|---|---|
| PC-D1 | Política de hora ausente | convenção **por papel**, com período 00h00–23h59 e confirmação em lote na conferência; **a equipe diz** qual hora usar em Evento de um dia (publicação, resultado) |
| PC-D2 | Barema no MVP | **sim** |
| PC-D3 | Registrar como achados os quatro limites de domínio do §11 (condição na inscrição, Evento sem hora, data da norma, critérios exclusivos) | sim, como registro; nenhum é pré-requisito do MVP |
| PC-D4 | Sessão cronometrada com a equipe antes da spec (§7.3) | **sim**, é a única métrica de valor que falta |
| PC-D5 | Painel "Da importação" com as pendências da extração durante a elaboração | sim, no MVP |
| PC-D6 | Normalizações no tradutor | só as determinísticas que não mudam a norma (numeração digitada); caracteres fora da grafia continuam Impede, pela decisão de 08/10 |
| PC-D7 | Edital digitalizado | documentar como possível pela *skill*, com a ressalva de transcrição visual; o GPS não faz OCR |

---

## 14. Parecer

**Viabilidade semântica — favorável [M].** Uma *skill* com um núcleo de uma página levou cinco
editais reais a arquivos válidos na primeira tentativa, com 98% de cobertura, 99,9% de exatidão,
nenhum erro crítico e nenhuma invenção não sinalizada. Ela preservou os erros da fonte em vez de
corrigi-los.

**Viabilidade técnica — favorável [M].** O caminho da `023` funcionou sem tocar no domínio:
tradução, `replace_draft`, trilha, idempotência, conferência sem resíduo, confirmação vinculada e
recusa traduzida. As telas existentes mostraram o Edital importado com as pendências certas, e o
PDF da prévia saiu do rascunho importado.

**Valor operacional — alto, a confirmar [E].** O valor provável é de −86% a −91% das interações de
digitação, mas ele depende de conferir ser mais barato do que digitar, o que a sessão com a equipe
(PC-D4) mede.

**Recomendação [R]:** avançar para a especificação depois da PC-D4, com o escopo do §12 e as
decisões do §13. O contrato 0.2 e a *skill* 0.2 saem desta prova quase prontos. O tradutor e o
comando experimentais servem de referência, mas **não** de código a mesclar: a spec os reescreve
com teste.

---

## 15. Limitações desta prova

- **Extrator e verificador são do mesmo fornecedor de modelo.** Erros correlacionados poderiam
  passar pelos dois. Uma amostra de cerca de 60 valores críticos foi conferida à mão e bateu, mas a
  sessão com a equipe deve repetir a conferência com olhos humanos.
- **A *skill* foi executada por um modelo de ponta.** Um modelo menor, ou um assistente sem leitura
  de PDF, deve produzir menos. A medição vale para esta configuração.
- **Cinco editais com texto e um digitalizado** não cobrem todas as famílias. Faltaram, por exemplo,
  o unificado de muitos cursos (57/2026) e o de licença ou afastamento de servidor.
- **O esforço é contado em interações**, com custos unitários de setembro. As telas mudaram desde
  então (`051`, `146`, `175`).
- **A transposição de datas** gera Avisos de ano divergente (`schedule_event_year_mismatch`) que
  são artefato da prova, e não do edital.
