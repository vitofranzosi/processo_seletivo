# Feature Specification: Guia do GPS — "como faço", tarefa a tarefa, conferido pela suíte

**Feature Branch**: `claude/203-guia-do-gps`, sobre a `main` em `97e5371e`

**Created**: 2026-12-21

**Status**: Especificada e clarificada em 21/12/2026; planejada, com tarefas e analisada no mesmo dia
([plano](plan.md), [pesquisa](research.md), [tarefas](tasks.md)), e implementada depois que o usuário
viu o plano, na branch `claude/203-implementacao-guia`, sem merge. **O catálogo da release continua
vazio**; os guardiões se provam no demonstrativo do C08, só na suíte. Sem tutorial nenhum — o catálogo entra vazio, e os tutoriais são o GUIA-2. É o
**GUIA-1** do plano de evolução da auditoria de experiência operacional. As quatro perguntas de produto
(`Q-GUIA-1` a `Q-GUIA-4`) foram respondidas pelo usuário em 21/12, todas na alternativa recomendada (ver
*Clarifications*).

**Número.** A sessão foi aberta para o número 202, mas o 202 foi tomado no mesmo dia pelo instante do
sorteio (`specs/202-instante-do-sorteio-por-seletor`, PR aberto #668). Esta spec é a **203**.

**Input**: o plano de evolução
([`plano-de-evolucao.md`](../../doc/auditoria-experiencia-operacional-2026-12-17/plano-de-evolucao.md):
a decisão 5 da seção 1, a "Onda 5 — Guia do GPS" e a camada 3 da GOV-1, na onda 6); a decisão
quatorze da [`168`](../168-novidades-do-gps/spec.md), que tirou o tour do produto das Novidades e
registrou o Guia como spec própria, com a matriz [`capacidades.md`](../168-novidades-do-gps/capacidades.md)
como matéria-prima; o guia de curadoria das Novidades
([`doc/curadoria-das-novidades.md`](../../doc/curadoria-das-novidades.md)) e o molde delas
(`backend/processo_seletivo/novidades/`: `novidades.toml`, `curadoria.toml` e a suíte que os confere).

A definição do plano, nas palavras dele:

> Catálogo versionado no molde das Novidades, com telas por nome de rota, papéis, rótulos citados e
> cenário de conferência; entrada "Guia do GPS" na barra, com busca e filtro pelo papel; ajuda
> contextual pelos blocos recolhidos que já existem; guardiões de rota, papel, rótulo e cenário. A
> Documentação do Sistema continua como a lente conceitual.

E a decisão 5 do usuário, de 17/12: *tutoriais produzidos depois das interfaces estabilizadas;
separação entre documentação conceitual, tutoriais e ajuda contextual; catálogo versionado, vínculo
com rotas e cenários, verificação automática; **nenhum tutorial de funcionalidade inexistente ou
desligada em produção**.*

As restrições do usuário que valem aqui: cuidado com excesso de engenharia; nenhuma funcionalidade
nova para compensar navegação ou compreensão; nenhuma taxonomia rígida nova sem demonstrar a
necessidade; avanço incremental.

> **Faixa de identificadores.** Esta spec abre em **FR-10700**, **SC-4500** e **UX-2400**. O teto
> medido em 21/12/2026, nas 784 referências locais e remotas (712 commits, 409 árvores de `specs/`) e
> nas worktrees desta máquina, era o requisito dez mil quinhentos e dez, o critério quatro mil
> trezentos e cinco e a diretriz dois mil duzentos e dois, todos da `202` do sorteio (#668), que abriu
> na centena dos dez mil e quinhentos. A centena seguinte (requisito dez mil e seiscentos, critério
> quatro mil e quatrocentos, diretriz dois mil e trezentos) fica **livre**, como folga para os PRs
> abertos (#661, #665, #666, #667, #668) e para quem abrir em paralelo.

## Por que esta feature existe

O GPS já tem três lugares de ajuda, e nenhum responde "como faço isto":

| Lugar | Pergunta que responde | Onde mora |
|---|---|---|
| **Documentação do Sistema** (`105`) | Como o GPS funciona; o que é cada coisa | `docs/visao-sistema/`, aberta pela barra |
| **Novidades** (`168`) | O que mudou desde a última visita | `novidades.toml`, página da gestão |
| **Ajuda na tela** | O que esta tela pede agora | blocos recolhidos: "Entenda o ato", "Termos desta tela", "Como preencher estes campos", "O que este passo pede, e o que vem depois", em dezesseis telas |

Quem precisa convocar os classificados e conferir os documentos, pela primeira vez ou depois de meses,
hoje aprende com quem já fez, ou com um dos guias soltos em `doc/` — escritos fora do produto, com
capturas de tela que envelhecem sem aviso. A auditoria de 17/12 achou o efeito: o operador que criou
uma Etapa de "análise de recurso" por não conhecer o fluxo.

O **Guia do GPS** é o quarto lugar, e o único organizado **por tarefa**: "Convocar os classificados",
"Homologar e publicar o Edital", "Montar a agenda da Etapa". O risco que ele traz é o que justifica
metade desta spec: **um tutorial que descreve um botão que mudou de nome** é pior que nenhum — ensina
errado com a autoridade do sistema. Por isso o Guia nasce com os guardiões (a camada 3 da GOV-1): a
suíte reprova o tutorial que cita tela, papel, rótulo ou cenário que não existe, ou funcionalidade
desligada em produção.

### O que esta spec cobre, e o que fica fora

**Cobre**: a forma do catálogo; a página "Guia do GPS" na barra, com busca e filtro pelo papel; a
ligação dos blocos recolhidos que as telas já têm aos tutoriais; os guardiões; a regra de produção e
como ela se verifica; e a separação entre os quatro lugares.

**Fica fora**:
- **Tutorial nenhum.** O conteúdo é o GUIA-2, leva a leva, depois das interfaces estabilizadas (regra
  do usuário). A implementação desta spec entra com o catálogo vazio, e os guardiões se exercitam com
  tutoriais de teste, fora do arquivo.
- **Componente novo de ajuda** (balão, tour guiado, sobreposição, assistente): a ajuda contextual é a
  que as telas já têm.
- **Edição pela interface** (`Q-GUIA-1`, alternativa B: a equipe redige fora do GPS, e o tutorial
  entra pelo repositório).
- **Captura de tela** (`Q-GUIA-4`): nenhuma nesta primeira versão.
- **O portal do candidato.** O Guia é da gestão.
- **Contagem de "não visto"** na barra, como a das Novidades: tutorial não é novidade.
- **Mudar a Documentação do Sistema** ou as Novidades, além do link de uma para a outra que já existe.

## Clarifications

### Session 2026-12-21 (respostas do usuário)

Nas palavras dele: *"Adoto as recomendações das quatro perguntas: Q-GUIA-1 B; Q-GUIA-2 A; Q-GUIA-3 A;
Q-GUIA-4 sem capturas."* As quatro letras são as alternativas recomendadas da tabela, e o conteúdo
confere com o que a sessão que trouxe a resposta descreveu.

- Q: Quem escreve os tutoriais? (`Q-GUIA-1`) → A: **B.** A equipe redige em texto livre, pelo modelo do
  guia de curadoria; quem desenvolve passa para o catálogo, roda os testes e abre o PR, que quem redigiu
  lê antes do merge (FR-10740, FR-10742).
- Q: O Guia mostra tudo a todos? (`Q-GUIA-2`) → A: **A.** Toda pessoa da gestão vê todos os tutoriais,
  com filtro manual pelo papel, nada pré-selecionado (FR-10722).
- Q: De quem é a curadoria do tom? (`Q-GUIA-3`) → A: **A.** Outra pessoa da equipe, que não redigiu o
  tutorial, lê pela diretriz escrita antes do merge; o usuário resolve as divergências (FR-10743).
- Q: O tutorial traz captura de tela? (`Q-GUIA-4`) → A: **Não**, nesta primeira versão, para reduzir
  manutenção: o catálogo não aceita imagem (FR-10709).

### Session 2026-12-21 (`/speckit-clarify`)

Perguntas que o próprio texto permitia responder, sem decidir produto (as de produto estão abaixo, em
*Perguntas ao usuário*):

- Q: O tutorial cita rótulos de várias telas, ou de uma só? → A: De várias: uma tarefa atravessa telas
  ("convocar" passa pelo Centro, pela convocação e pela conferência). A tela é declarada **por passo**,
  e cada passo confere os rótulos dele na tela dele (FR-10704, FR-10711).
- Q: O cenário de conferência é um por tutorial ou um por passo? → A: Um por tutorial. A tarefa
  acontece num ponto do certame; um passo que precise de outro estado é sinal de que são duas tarefas
  (FR-10703, *Edge Cases*).
- Q: O vocabulário das Novidades ("marco", "recorte", "ato" proibidos) vale no tutorial? → A: Vale no
  texto, e não dentro do rótulo citado: o rótulo é escrito como a tela o escreve, mesmo que a tela use
  um termo do sistema, porque é por ele que a pessoa acha o botão (FR-10706).
- Q: "Desligado em produção" inclui o que depende de configuração não booleana, como o serviço do
  assistente? → A: Inclui. Conta o valor que produção tem quando quem implanta define só o obrigatório;
  serviço sem endereço é desligado (FR-10715).
- Q: A busca entende "mudar uma data" para achar Retificação? → A: Só se o tutorial declarar essas
  palavras. A busca lê o título, o resumo e as palavras de busca que o tutorial declara; não há
  dicionário de sinônimos (FR-10721, `D-007`).
- Q: Numa tarefa de dois papéis (a presidência convoca, quem está alocado à conferência confere), a
  conferência exige que os dois vejam todos os rótulos? → A: Não. O passo PODE declarar quem o pratica,
  entre os papéis do tutorial; sem declaração, são todos. A conferência de rótulo e de alcance de cada
  passo usa os papéis dele (FR-10704, FR-10711, FR-10712).
- Q: O texto do tutorial pode trazer nome ou dado de pessoa? → A: Não. Exemplo inventado e plausível,
  como na nota das Novidades; o cenário de treinamento já tem as pessoas fictícias, e o tutorial as
  chama pelo papel ("a pessoa da presidência"), e não pelo nome do ator do cenário (FR-10706).
- Q: O que acontece com o link de um tutorial que saiu do catálogo? → A: O endereço abre o Guia no topo,
  sem erro; a âncora deixa de existir com o tutorial, e o identificador de um tutorial retirado não se
  reaproveita para outra tarefa (FR-10725).

### Perguntas ao usuário (abertas e respondidas em 21/12/2026)

As respostas estão na primeira sessão acima; as tabelas ficam como registro das alternativas. A
recomendada vem primeiro.

#### Q-GUIA-1 — Quem escreve os tutoriais?

**Contexto.** As Novidades são escritas no repositório por quem desenvolve, e revisadas no PR: a nota
viaja com o código, e a suíte a confere antes do merge. Mas o tutorial é sobre **como a equipe
trabalha**, e quem sabe a ordem real das tarefas, o que costuma dar errado e a palavra que a pessoa
procura é a equipe — duas ou três pessoas, que acumulam papéis.

| Opção | Resposta | O que implica |
|---|---|---|
| **B (recomendada)** | **No repositório, redigido pela equipe.** Quem é da equipe escreve o passo a passo num rascunho de texto livre, num modelo curto que o guia de curadoria traz; quem desenvolve o transcreve no catálogo, roda os guardiões e abre o PR, que quem redigiu lê antes do merge | Os guardiões continuam barrando **antes** de chegar a alguém; a equipe escreve na língua dela sem aprender o formato do arquivo; nenhuma tela nova. Custa um procedimento (o modelo do rascunho e a transcrição) e uma ida e volta por tutorial |
| A | **Só no repositório, por quem desenvolve**, como as Novidades; a equipe lê na validação | O caminho mais curto e o que já funciona nas Novidades; o risco é o tutorial descrever a tela como quem a construiu a vê, e não como quem a usa |
| C | **A equipe escreve na interface**, numa tela de edição, e publica | Exige funcionalidade nova (tela, gravação, versão no banco) e **tira os guardiões do caminho**: a conferência passaria a correr na hora de salvar, contra o código em execução, e um deploy que muda um rótulo quebraria tutoriais já publicados sem nenhum PR que os reprove. Contraria a restrição de não criar funcionalidade para compensar compreensão |

#### Q-GUIA-2 — O Guia mostra tudo a todos, ou só as tarefas dos papéis da pessoa?

**Contexto.** O tutorial declara os papéis que praticam a tarefa. Ler um tutorial não dá acesso a
nada: a tela continua recusando quem não pode. Numa equipe pequena, saber como o outro papel trabalha
é também saber a quem pedir (é o argumento da `Q-OP-1` da `198`). Os papéis da unidade estão na sessão;
os da comissão (presidência, alocação) variam de Processo a Processo e pedem consulta.

| Opção | Resposta | O que implica |
|---|---|---|
| **A (recomendada)** | **Tudo a todos, com filtro manual** pelo papel; nada pré-selecionado | Nenhuma consulta nova; nada escondido; quem vai receber um papel amanhã se prepara hoje. A pessoa que só avalia vê também os tutoriais da publicação — com o catálogo pequeno da primeira leva (cinco a oito tutoriais), isso não pesa |
| B | Tudo a todos, com o filtro **já posto** nos papéis da pessoa, e "Todos os papéis" a um clique | Cada pessoa abre no que é dela; exige ler os papéis da comissão de todos os Processos dela a cada abertura (uma consulta), e decidir o que fazer com quem tem papel só na comissão de um Processo encerrado |
| C | Só as tarefas dos papéis da pessoa | O mesmo custo de B, e esconde: quem vai assumir um papel não aprende antes, e a ajuda contextual (FR-10730) teria de esconder também o link de quem vê a tela sem praticar a tarefa |

#### Q-GUIA-3 — De quem é a curadoria do tom?

**Contexto.** As Novidades têm diretriz escrita (anúncio, "você", exemplo concreto, nenhuma palavra do
sistema), e a suíte cobra o verificável — tamanho, vocabulário, exemplo. O tom, só a leitura. A
pergunta P-1 da `168` (quem cura e quem aprova as notas) continua aberta lá.

| Opção | Resposta | O que implica |
|---|---|---|
| **A (recomendada)** | **A diretriz escrita**, num guia de curadoria do Guia irmão do das Novidades; a suíte cobra o verificável; **e a leitura de uma pessoa da equipe que não escreveu o tutorial**, antes do merge. Você arbitra só a divergência | O tom é conferido por quem usa; você não vira gargalo de cada tutorial; a regra fica escrita e não na memória de quem revisou |
| B | **Você aprova cada tutorial**, como hoje acontece com as Novidades | Uma voz só e um gargalo só; com cinco a oito tutoriais por leva, é viável na primeira e pesa nas seguintes |
| C | Quem desenvolve, sozinho, pela diretriz | O mais rápido; o tom tende ao de quem construiu a tela, que é o defeito que a diretriz das Novidades precisou corrigir em 14/11 |

#### Q-GUIA-4 — O tutorial traz captura de tela?

**Contexto.** Os três guias soltos em `doc/` têm capturas, e elas ajudam a achar o botão. Mas a
captura é a parte que os guardiões **não** conferem: uma imagem não diz que o rótulo mudou, e envelhece
calada — exatamente o defeito que o Guia existe para não ter.

| Opção | Resposta | O que implica |
|---|---|---|
| **A (recomendada)** | **Sem captura.** O texto cita os rótulos exatos, que a suíte confere, e diz onde a tela está; o cenário de treinamento é onde a pessoa vê a tela de verdade | Tudo o que o tutorial afirma é conferido; nenhum arquivo de imagem para manter. Perde a orientação visual, que o cenário substitui com a tela real |
| B | Captura **gerada pela suíte** no cenário declarado, a cada mudança, pelo navegador que as jornadas da `107` já usam | A imagem nunca envelhece; custa tempo de suíte, o grupo `navegador` no CI para isso, e capturas diferentes a cada mudança de estilo, que o PR precisa revisar |
| C | Captura feita à mão, com a data, e um aviso quando a tela citada mudar | Volta o defeito dos guias soltos; o "aviso" seria uma conferência nova, de arquivo de tela contra imagem, sem como saber se a mudança afeta a captura |

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — A pessoa acha "como faço" pela tarefa, e não pela tela (Priority: P1)

Joana preside a comissão do Edital 12/2026 e vai convocar os classificados pela primeira vez. Ela abre
"Guia do GPS" na barra, escreve "convocar" na busca e abre "Convocar os classificados e conferir os
documentos". O tutorial diz quando a tarefa se faz e quem a pratica; o que precisa estar pronto antes;
os passos, cada um com o rótulo exato do botão ou campo, e onde ele está; o que acontece depois e quem
age em seguida; onde praticar sem risco (o cenário C10 do ambiente de treinamento); e, para quem quiser
entender, a seção da Documentação do Sistema.

**Why this priority**: É o valor do Guia. Sem ele, os guardiões conferem um catálogo que ninguém lê.

**Independent Test**: Com um tutorial de teste no catálogo, abrir o Guia como Presidência, buscar pela
palavra do título e pela palavra de busca declarada, filtrar pelo papel e abrir o tutorial; conferir as
seis partes e que nada além delas aparece.

**Acceptance Scenarios**:

1. **Given** o catálogo com tutoriais de papéis diferentes, **When** a pessoa filtra por "Presidência",
   **Then** vê só os tutoriais que declaram esse papel, e o filtro diz quantos são.
2. **Given** um tutorial com as palavras de busca "mudar uma data", **When** a pessoa busca "mudar
   data", **Then** o tutorial aparece, mesmo que o título fale em Retificação.
3. **Given** uma busca sem resultado, **When** a página responde, **Then** diz que nada foi achado e
   oferece limpar a busca e o filtro — e não mostra lista vazia sem explicação.
4. **Given** um tutorial que depende de uma configuração desligada neste ambiente, **When** qualquer
   pessoa abre o Guia, **Then** ele não aparece, nem conta no filtro, nem é achado pela busca.
5. **Given** o catálogo sem tutorial disponível no ambiente, **When** a pessoa olha a barra, **Then** a
   entrada "Guia do GPS" não existe.

---

### User Story 2 — A suíte recusa o tutorial que ensina o que a tela não tem (Priority: P1)

Uma mudança de interface troca o botão "Conferir e publicar o Edital" por "Revisar e publicar". O
tutorial "Homologar e publicar o Edital" cita o rótulo antigo. O PR que trocou o botão não passa: a
suíte diz qual tutorial, qual passo e qual rótulo não está mais na tela, no cenário e para o papel que
o tutorial declara. Quem mudou a tela corrige o tutorial no mesmo PR.

**Why this priority**: É a camada 3 da GOV-1 e a condição para o Guia existir: sem ela, o primeiro
rótulo renomeado transforma o tutorial em instrução errada com o selo do sistema.

**Independent Test**: Com um tutorial de teste válido, mudar, um de cada vez, a rota, o papel, o rótulo,
o cenário e a configuração declarados para valores inexistentes ou desligados em produção; cada
mudança reprova a conferência com uma mensagem que nomeia o tutorial, o passo e o que falta.

**Acceptance Scenarios**:

1. **Given** um tutorial cujo passo declara uma rota que não existe, **When** a suíte roda, **Then**
   reprova nomeando o tutorial, o passo e a rota.
2. **Given** um tutorial que declara um papel fora do vocabulário do GPS, **When** a suíte roda,
   **Then** reprova nomeando o papel.
3. **Given** um passo que cita um rótulo que a tela, renderizada no cenário para a pessoa do papel, não
   mostra, **When** a suíte roda, **Then** reprova nomeando o rótulo.
4. **Given** um tutorial que declara um cenário que o catálogo de treinamento não tem, **When** a suíte
   roda, **Then** reprova nomeando o cenário.
5. **Given** um tutorial que depende de configuração desligada em produção, **When** a suíte roda,
   **Then** reprova — declarada ou não a dependência.
6. **Given** a pessoa do papel declarado que, no cenário, não alcança a tela do passo, **When** a suíte
   roda, **Then** reprova: o tutorial ensina uma tarefa que aquele papel não consegue praticar ali.

---

### User Story 3 — Da tela, a pessoa chega ao passo a passo (Priority: P2)

Na convocação, o bloco recolhido "O que este passo pede, e o que vem depois" ganha uma linha: "Passo a
passo no Guia do GPS: Convocar os classificados e conferir os documentos". Quem está na tela e não sabe
o que fazer chega ao tutorial sem voltar à barra. Nenhuma tela ganha bloco novo.

**Why this priority**: Aproveita o que existe e liga os lugares de ajuda, mas o Guia funciona sem
ela, pela barra.

**Independent Test**: Com um tutorial de teste cujo passo declara a rota de uma tela que tem bloco
recolhido, abrir a tela e achar a linha dentro do bloco; abrir uma tela citada que não tem bloco e
conferir que nada foi acrescentado.

**Acceptance Scenarios**:

1. **Given** uma tela com bloco recolhido de ajuda e um tutorial disponível que a cita, **When** a
   pessoa abre o bloco, **Then** lê o título do tutorial, com link para ele no Guia.
2. **Given** uma tela citada por tutorial que não tem bloco recolhido, **When** a pessoa a abre,
   **Then** a tela é a mesma de antes.
3. **Given** um tutorial que depende de configuração desligada neste ambiente, **When** a pessoa abre o
   bloco da tela citada, **Then** a linha não aparece.

---

### User Story 4 — Escrever um tutorial é um caminho curto e conferido (Priority: P3)

Quem prepara a primeira leva segue o guia de curadoria do Guia: o que vira tutorial, o modelo do
rascunho, o tom, os campos, como marcar o rótulo e a lista da revisão. Roda os guardiões e eles dizem,
um a um, o que corrigir.

**Why this priority**: Sem ela, a primeira leva sai, e a segunda já não segue o padrão. Mas só pesa
quando houver leva.

**Independent Test**: Uma pessoa que não escreveu o guia de curadoria escreve um tutorial de teste
seguindo-o, e chega à suíte verde sem perguntar nada a quem o escreveu.

**Acceptance Scenarios**:

1. **Given** um tutorial com campo obrigatório faltando, **When** o catálogo é lido, **Then** a
   mensagem diz qual tutorial e qual campo, como a das Novidades.
2. **Given** um tutorial com mais passos que o limite, **When** a suíte roda, **Then** reprova e diz que
   a tarefa deve ser dividida.

---

### Edge Cases

- **Passo que precisa de outro estado do certame** (convocar no C10 e conferir no C12): são duas
  tarefas, e viram dois tutoriais, ou o tutorial declara o cenário em que as duas cabem. O guardião não
  aceita cenário por passo (Clarifications).
- **Rota que pede identificador** (o Edital, a Etapa, a convocação): o guardião o resolve no cenário
  declarado. A GUIA-1 resolve o Edital e o Processo, que o cenário determina; os demais entram com o
  primeiro tutorial que os pedir — e, quando o cenário tiver mais de um candidato (duas Etapas), o passo
  diz qual, pelo nome que o cenário dá. Sem como resolver, a conferência reprova dizendo qual
  identificador falta.
- **Rótulo que muda com o estado** ("Publicar a agenda" vira "Agenda publicada"): o tutorial cita o
  que a pessoa vê **no momento do passo**, e o cenário declarado é o desse momento. Um rótulo que só
  aparece depois de um passo anterior executado não se confere: o passo o cita como texto, sem a marca
  de rótulo, e a revisão o lê.
- **Rótulo montado com dado** ("Convocar os 3 titulares"): a marca cita a parte fixa ("Convocar os"),
  e a conferência procura a parte fixa. Número e nome de pessoa nunca entram na marca.
- **Tela alcançada por mais de um papel, com conteúdo diferente** (a Presidência vê o botão; o
  Publicador, não): a conferência renderiza para cada papel do passo, e todos têm de ver o rótulo.
  Papel que só lê a tela não se declara no passo; papel que pratica só outro passo, também não.
- **Configuração ligada em produção e desligada na homologação**: o tutorial existe e aparece em
  produção, e some na homologação, como a nota das Novidades (FR-7410).
- **A tela muda de fluxo sem mudar rótulo** (a ordem dos passos se inverte): o guardião não vê. É a
  pergunta 4 da seção "Operação e ajuda" do modelo de spec (GOV-1, camada 1): a spec que muda uma
  tela citada pelo Guia o declara, e o PR dela revisa o tutorial.
- **Cenário de treinamento que muda de receita** (a versão sobe): o guardião roda contra a receita do
  código, e o tutorial que dependia do estado antigo reprova no próprio PR da receita.
- **Tarefa que a tela ainda vai mudar** (retificar antes do cartão da `198`, incremento B): o guardião
  não sabe o que está planejado; a ordem das levas (*Dependências*) é que impede o tutorial.
- **Sobreposição com a Documentação** ("Monte um processo seletivo" já é um percurso): o Guia não copia
  a seção; o tutorial de composição (leva 3) aponta para ela em "Para entender".
- **Tutorial de funcionalidade só da gestão institucional** (Unidades, acessos institucionais): o papel
  é do catálogo institucional, e a conferência usa a pessoa institucional do cenário — ou, sem cenário
  que a tenha, o tutorial não entra até a CEN-1 ou a revisão dos cenários a criar.

## Requirements *(mandatory)*

### Functional Requirements

#### A. O catálogo

- **FR-10700**: Os tutoriais DEVEM morar num arquivo versionado do repositório, no molde das Novidades
  (`D-001`): empacotado na release com o código, revisado no PR, sem tela de edição e sem gravação no
  banco. Um ambiente mostra os tutoriais do commit que roda.
- **FR-10701**: Cada tutorial DEVE declarar: um identificador estável; o **título**, que nomeia a tarefa
  pelo verbo de quem a pratica ("Convocar os classificados e conferir os documentos"); o **resumo**,
  uma ou duas frases que dizem quando a tarefa se faz; os **papéis** que a praticam (FR-10702); o
  **cenário** de conferência (FR-10703); os **passos** (FR-10704); e, para rastreabilidade, as specs
  que entregaram as telas citadas, que não aparecem na página.
- **FR-10702**: O papel DEVE vir do vocabulário que o GPS já tem (`D-004`): um papel do catálogo de
  papéis concedíveis (os da unidade, os de acesso e os institucionais), ou uma das bases de vínculo que
  o resolvedor da `161` já nomeia — presidência, alocação à Etapa, alocação à conferência e designação
  para a formalização. Nenhuma lista de papéis própria do Guia.
- **FR-10703**: O cenário DEVE ser o código de um cenário do catálogo de treinamento (`134`, hoje C01 a
  C23) em que a tarefa se pratica do primeiro ao último passo, pelos papéis declarados.
- **FR-10704**: Cada passo DEVE ter o texto do que fazer e a **tela** em que acontece, pelo nome da
  rota da gestão — e, quando uma rota desenha várias telas (as etapas da composição), o que a
  distingue; PODE citar **rótulos** — de botão, de campo, de aba, de seção —, marcados no próprio
  texto (`D-002`); e PODE declarar quais dos papéis do tutorial o praticam — sem declaração, são
  todos. O tutorial DEVE ter no máximo dez passos; tarefa maior se divide.
- **FR-10705**: O tutorial PODE declarar: o que precisa estar pronto antes (**Antes de começar**); o
  que acontece depois e quem age em seguida (**Depois**); as **palavras de busca** com que a pessoa
  procura a tarefa sem saber o nome dela (no máximo cinco); a âncora da Documentação do Sistema que
  explica o conceito (**Para entender**); e a **configuração** de que depende (FR-10714).
- **FR-10706**: O texto do tutorial DEVE seguir o vocabulário de quem opera que a diretriz das
  Novidades fixou, **fora** dos rótulos citados; dentro da marca, o rótulo é escrito exatamente como a
  tela o escreve. O texto NÃO DEVE trazer nome nem dado de pessoa real, nem o nome do ator fictício do
  cenário: a pessoa é chamada pelo papel.
- **FR-10707**: A leitura do catálogo DEVE recusar o arquivo malformado dizendo qual tutorial e qual
  campo, como a das Novidades; campo desconhecido também é recusado.
- **FR-10708**: A ordem dos tutoriais na página DEVE ser a do arquivo, decidida por quem cura (a ordem
  em que as tarefas acontecem no certame). Nenhum agrupamento por categoria (`D-007`).
- **FR-10709**: O tutorial NÃO DEVE ter imagem: o catálogo não tem campo para ela, e o texto não aponta
  captura (`Q-GUIA-4`). Onde a pessoa vê a tela de verdade é o cenário de treinamento.

#### B. Os guardiões (camada 3 da GOV-1)

- **FR-10710**: A suíte DEVE reprovar o tutorial cuja **rota** de algum passo não existe, ou não é da
  gestão.
- **FR-10711**: A suíte DEVE reprovar o tutorial cujo **rótulo** citado não aparece na tela do passo,
  renderizada no cenário declarado para a pessoa de cada papel do passo (`D-002`). A conferência é do
  texto visível **do conteúdo da tela** — fora da barra, do título da página, do que está escondido e
  da própria linha do Guia, que traz o título do tutorial —, e não do código do template.
- **FR-10712**: A suíte DEVE reprovar o tutorial em que a pessoa de algum papel de um passo não alcança
  a tela desse passo no cenário declarado — a recusa da autorização ou da configuração conta como não
  alcançar.
- **FR-10713**: A suíte DEVE reprovar o tutorial cujo **papel** está fora do vocabulário (FR-10702), cujo
  **cenário** não existe no catálogo de treinamento, cuja **âncora** da Documentação não existe, ou cuja
  **spec** citada não existe.
- **FR-10714**: A configuração declarada PODE ser uma ou mais; desligada qualquer delas no ambiente, o
  tutorial NÃO DEVE aparecer na página, nem na busca, nem no filtro, nem na ajuda contextual (como a
  FR-7410 das Novidades).
- **FR-10715**: A suíte DEVE reprovar o tutorial que depende de **funcionalidade desligada em produção**
  (`D-003`). "Desligada em produção" é o valor que a configuração de produção dá quando quem implanta
  define só o obrigatório — o mesmo ambiente mínimo com que a suíte já carrega a configuração de
  produção para provar que ela não sobe insegura. Configuração falsa, vazia ou recusada por produção
  conta como desligada.
- **FR-10716**: A conferência de rótulo e de alcance (FR-10711, FR-10712) DEVE renderizar as telas com
  as configurações de funcionalidade **no valor de produção** (FR-10715), e não no da suíte. Ficam de
  fora só as de que a suíte precisa para entrar como o papel e montar o cenário — o transporte, a sessão,
  a entrada da gestão e os cenários de treinamento —, listadas com o motivo; a entrada da gestão de
  produção é o diretório institucional, e a suíte a substitui pela de demonstração. Assim o
  tutorial que depende de configuração desligada em produção sem declará-la também reprova: a tela não
  responde, ou o rótulo não está nela.
- **FR-10717**: Toda reprovação DEVE nomear o tutorial, o passo (quando houver) e o que falta, numa
  linha que quem mudou a tela entende sem abrir o guardião.
- **FR-10718**: O catálogo vazio DEVE passar pelos guardiões; os guardiões DEVEM ser exercitados por
  tutoriais de teste, fora do arquivo, que cobrem cada reprovação desta seção.

#### C. A página "Guia do GPS"

- **FR-10720**: A barra da gestão DEVE ter a entrada **Guia do GPS**, no grupo Ajuda, antes de
  Novidades (que continua colada à Documentação, FR-7413), para toda identidade da gestão — **só quando
  houver ao menos um tutorial disponível no ambiente** (`D-005`).
- **FR-10721**: A página DEVE ter **busca** por palavra, sobre o título, o resumo e as palavras de busca
  do tutorial, sem diferença de maiúscula nem de acento, e um **filtro pelo papel**, com os papéis que
  algum tutorial disponível declara e a contagem de cada um. Busca e filtro se combinam.
- **FR-10722**: A página DEVE abrir com todos os tutoriais disponíveis, para toda identidade da gestão,
  sem filtro posto; o filtro pelo papel é escolha da pessoa (`Q-GUIA-2`, alternativa A). O Guia NÃO DEVE
  ler os papéis da pessoa para escolher o que mostrar.
- **FR-10723**: O tutorial DEVE mostrar as partes que declara, nesta ordem: título e resumo; quem pratica
  (os papéis, pelo nome que o GPS dá); Antes de começar; os passos, cada um com o nome da tela em que
  acontece; Depois; "Pratique no cenário" (o código e o nome do cenário, como texto); e Para entender
  (o link da Documentação). Parte não declarada não aparece.
- **FR-10724**: O passo PODE ter "Abrir a tela" só quando a tela for uma seção da barra que a pessoa
  alcança — a regra do link das Novidades (FR-7412). Tela de um Edital se diz no texto ("no Centro do
  Edital, em …"), sem link, porque o Guia não sabe de qual Edital se trata.
- **FR-10725**: Cada tutorial DEVE ter endereço próprio na página (uma âncora estável pelo
  identificador), para a ajuda contextual e para quem quiser mandar o link a um colega. O identificador
  de um tutorial retirado NÃO DEVE ser reaproveitado; o endereço dele abre o Guia no topo, sem erro.
- **FR-10726**: Abrir o Guia NÃO DEVE gravar nada: nem leitura, nem visita, nem contagem.

#### D. A ajuda contextual

- **FR-10730**: Nas telas que já têm bloco recolhido de ajuda, o bloco DEVE ganhar uma linha "Passo a
  passo no Guia do GPS:" com o título e o link de cada tutorial disponível que cita a tela em algum
  passo, no máximo três, na ordem do catálogo (`D-006`).
- **FR-10731**: Tela sem bloco recolhido de ajuda NÃO DEVE ganhar bloco, link nem componente por causa
  do Guia. A ausência fica registrada no guia de curadoria como lacuna, para a spec da tela decidir.
- **FR-10732**: Tela com mais de um bloco recolhido DEVE receber a linha num só: o que explica o que a
  tela pede ("O que este passo pede, e o que vem depois", "Como preencher estes campos" ou "Entenda o
  ato", nessa preferência), e nunca no de termos.

#### E. Curadoria

- **FR-10740**: DEVE haver um guia de curadoria do Guia, irmão do das Novidades: o que vira tutorial e o
  que não vira; o modelo do rascunho; o tom; os campos; como marcar o rótulo; e a lista da revisão.
- **FR-10741**: A suíte DEVE cobrar do tutorial o que da diretriz é verificável: o tamanho do título e do
  resumo, o número de passos, as palavras de busca e o vocabulário fora dos rótulos (FR-10706).
- **FR-10742**: O tutorial DEVE nascer de um rascunho em texto livre redigido por alguém da equipe, no
  modelo do guia de curadoria; quem desenvolve o transcreve no catálogo, roda os guardiões e abre o PR,
  e quem redigiu lê o PR antes do merge (`Q-GUIA-1`, alternativa B). O PR diz quem redigiu.
- **FR-10743**: Antes do merge, o tutorial DEVE ser lido, pela diretriz, por uma pessoa da equipe que não
  o redigiu; a divergência de tom que as duas não resolvem vai ao usuário (`Q-GUIA-3`, alternativa A).

### Requisitos de experiência

- **UX-2400**: A página DEVE usar a moldura, a tipografia, as cores e os componentes da gestão; nenhum
  componente nem linguagem visual nova. O tutorial é um bloco recolhível como os que as telas já usam.
- **UX-2401**: Busca e filtro DEVEM funcionar sem JavaScript (o formulário responde pela própria página),
  e a página DEVE funcionar sem rolagem horizontal a 375 px, 1.280 px e 1.440 px.
- **UX-2402**: O rótulo citado DEVE se distinguir do texto do passo sempre da mesma forma, e por texto
  (aspas), e não só por cor ou peso: é o que a pessoa procura na tela.
- **UX-2403**: A linha da ajuda contextual DEVE ser texto e link dentro do bloco, sem cor, selo nem ícone
  novo.

### Key Entities

- **Tutorial**: uma tarefa da gestão, ensinada passo a passo. Mora no arquivo versionado, e não no
  banco. Atributos em FR-10701 e FR-10705.
- **Passo**: o que fazer, em que tela (nome da rota), com os rótulos marcados no texto.
- **Rótulo citado**: texto visível de uma tela, escrito como ela o escreve, que a suíte confere.
- **Papel** (existente): do catálogo de papéis concedíveis ou das bases de vínculo do resolvedor da
  `161`. O Guia não cria papel.
- **Cenário de treinamento** (existente, `134`): o estado do certame em que a tarefa se pratica e se
  confere.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-4500**: Mudar o texto de um rótulo citado, a rota de um passo, o papel, o cenário ou a
  configuração de um tutorial reprova a suíte em 100% dos casos, com a mensagem nomeando o tutorial e o
  que falta — verificado por um caso por tipo de reprovação.
- **SC-4501**: Nenhum tutorial do catálogo depende de configuração desligada em produção: zero, conferido
  a cada PR.
- **SC-4502**: Com o catálogo vazio, a barra não tem a entrada "Guia do GPS", e a suíte passa.
- **SC-4503**: Abrir o Guia, buscar e filtrar não acrescenta consulta ao banco além das da moldura da
  gestão.
- **SC-4504**: Nenhuma tela da gestão ganha bloco recolhido novo por causa do Guia: o número de blocos
  recolhidos de ajuda nos templates é o mesmo antes e depois da implementação.
- **SC-4505**: Na validação da primeira leva (GUIA-2, sessão do VAL), cada pessoa da equipe acha o
  tutorial de uma tarefa que lhe é dada em linguagem dela ("preciso chamar os aprovados") em até um
  minuto, pela busca ou pelo filtro, e completa a tarefa no cenário declarado sem ajuda de outra pessoa.
- **SC-4506**: Uma pessoa que não participou desta spec escreve um tutorial de teste seguindo só o guia
  de curadoria, e chega à suíte verde sem perguntar nada.

## Operação e ajuda *(mandatory)*

As cinco perguntas da GOV-1, camada 1 (o modelo de spec as traz desde o #667):

1. **Cria responsabilidade operacional?** Sim: escrever e revisar os tutoriais, e corrigi-los quando a
   tela muda. Redigir é da equipe, transcrever é de quem desenvolve (FR-10742), e ler o tom é de outra
   pessoa da equipe (FR-10743); quem muda uma tela citada corrige o tutorial no mesmo PR, porque a
   suíte não deixa passar.
2. **Gera pendência para Minhas atividades?** Não. Escrever tutorial não é ato do certame, e a suíte é
   quem cobra.
3. **Altera um fluxo existente?** Não. Acrescenta uma entrada na barra (só com tutorial) e uma linha em
   blocos recolhidos que já existem.
4. **Muda tutorial ou ajuda contextual?** Sim, é o assunto da spec: cria o Guia e liga a ajuda
   contextual a ele. Nenhum tutorial nasce aqui.
5. **Pede procedimento novo?** Sim: a curadoria do Guia (FR-10740), com o rascunho redigido pela equipe e
   a leitura por outra pessoa dela (FR-10742, FR-10743). Fica registrada no guia de curadoria, em `doc/`.

## Dependências e a ordem das levas do GUIA-2

**Só como dependência, e não como escopo.** O conteúdo de cada leva é decidido no GUIA-2; o que esta
spec fixa é que nenhum tutorial entra antes da tela dele estar estável, e que os guardiões existem
antes do primeiro tutorial.

| Leva | Tarefas | Quando |
|---|---|---|
| 1 | Convocar e conferir os documentos; homologar e publicar o Edital; montar a agenda da Etapa | Depois da GUIA-1 implementada e das respostas às `Q-GUIA-` |
| 2 | Publicar o resultado; decidir o recurso | Já possíveis: a continuidade depois do ato (`198`, incremento A) está na `main` |
| 2 | Retificar e mudar uma data | Depois do cartão por intenção (`198`, incremento B, PR #661, em rascunho) |
| 3 | Compor o Edital com os modelos de etapa (`199`) | Depois da validação com quem elabora |

**Entram**, por estarem ligadas em produção desde a liberação de 17/12/2026: a suspensão e a retomada
das inscrições (`194`) e os comunicados do Edital (`192`). O plano de 17/12, anterior à liberação, os
deixava de fora; a regra é a mesma, e o fato mudou. **Não entra**: o assistente na página pública da
seleção (`074`), que produção não abre (FR-7519 da `170`) — e que é do portal, fora do Guia de qualquer
forma. O piloto do assistente na gestão também não entra enquanto produção não tiver serviço
configurado (FR-10715).

**Material existente** que a primeira leva vai aproveitar, só citado:
[`doc/guia-documentos-no-gps-2026-11-06`](../../doc/guia-documentos-no-gps-2026-11-06/index.html),
[`doc/guia-jornada-do-sorteio-2026-11-05`](../../doc/guia-jornada-do-sorteio-2026-11-05/index.html),
[`doc/guia-tratamento-de-cpf-coincidente-2026-12-02.md`](../../doc/guia-tratamento-de-cpf-coincidente-2026-12-02.md)
e os textos dos dez cartões da vitrine retirada da `168`, em
[`capacidades.md`](../168-novidades-do-gps/capacidades.md).

---

## Decisões

### D-001 — O catálogo viaja com o código

O tutorial mora num arquivo do repositório, como a nota das Novidades, e pela mesma razão: o ambiente
que roda um commit mostra os tutoriais daquele commit, e o PR que muda uma tela é o mesmo que corrige o
tutorial, porque os guardiões não o deixam passar sem isso. Um cadastro no banco tiraria os guardiões
do caminho — o tutorial publicado não seria conferido pelo deploy que muda o rótulo — e pediria tela,
gravação e versão: funcionalidade nova para compensar compreensão. O formato é o das Novidades, sem
dependência nova. A resposta à `Q-GUIA-1` (alternativa B, 21/12) a confirma: a equipe redige fora do GPS, e o
tutorial entra pelo repositório.

### D-002 — O rótulo se marca no texto, e se confere na tela renderizada

O rótulo é marcado no próprio texto do passo, e não numa lista à parte: uma lista à parte pode
concordar com a tela e discordar do texto. A conferência renderiza a tela no cenário, para a pessoa de
cada papel, e procura o texto visível. A alternativa — procurar o rótulo nos arquivos de template — foi
descartada por três razões: boa parte dos rótulos da gestão sai de constantes em Python ("Montar a
agenda", por exemplo, vem do andamento), e não do template; o texto estar no template não diz que o
papel o vê; e não diz que a tela abre naquele estado. A suíte já carrega cenários de treinamento e
renderiza telas neles (o Centro, Minhas atividades, a chegada e a volta), e o custo é o de um cenário por
tutorial.

### D-003 — "Desligado em produção" se lê da configuração de produção, e a tela se renderiza com ela

A regra do usuário é sobre produção, e não sobre o ambiente da suíte, em que quase tudo está ligado. A
suíte já sabe carregar a configuração de produção com o mínimo que quem implanta é obrigado a definir;
o valor que ela dá a cada configuração de funcionalidade é o que conta. A declaração do tutorial serve
a dois fins: esconder o tutorial no ambiente em que a configuração está desligada (como a nota das
Novidades), e reprovar na suíte se estiver desligada em produção. E como a conferência de rótulo
renderiza com os valores de produção (FR-10716), a dependência **não declarada** também reprova — a
tela não abre, ou o botão não está nela. Sem isso, a regra dependeria de quem escreve lembrar de
declarar.

### D-004 — Nenhuma lista de papéis nova

O filtro precisa de papéis, e o GPS já tem dois vocabulários: o catálogo de papéis concedíveis e as
bases de vínculo que o resolvedor da `161` usa para dizer quem faz o quê. Juntos, cobrem quem pratica
qualquer ato da gestão. Uma lista própria do Guia ("Comissão", "Unidade", "Setor") seria taxonomia nova
sem necessidade demonstrada, e divergiria das outras na primeira mudança. O nome que a página mostra é
o que o GPS já dá ao papel.

### D-005 — Sem tutorial disponível, sem entrada

A implementação entra com o catálogo vazio, e a primeira leva vem depois. Uma entrada na barra que leva
a uma página vazia é a ação oferecida que não existe, que a decisão 3 do usuário proíbe na operação do
Edital; aqui vale a mesma lógica. A entrada aparece com o primeiro tutorial disponível no ambiente.

### D-006 — A ajuda contextual é a que já existe

A ajuda na tela continua sendo o bloco recolhido que a tela já tem; o Guia só acrescenta, dentro dele,
o link para o passo a passo. Tela sem bloco fica sem link: criar um bloco ou um componente para levar
ao Guia seria funcionalidade nova para compensar compreensão, e a decisão de dar ajuda a uma tela é da
spec dela. O limite de três links e a preferência pelo bloco "do que a tela pede" mantêm o bloco
legível.

### D-007 — Busca pelo que o tutorial declara, e nenhum agrupamento

A pessoa procura pela intenção ("mudar uma data"), e o GPS chama a tarefa por outro nome
(Retificação). As palavras de busca, declaradas tutorial a tutorial por quem conhece a equipe, resolvem
isso sem dicionário de sinônimos nem busca semântica. E a página não agrupa por categoria nem por fase:
com cinco a oito tutoriais na primeira leva, um agrupamento seria taxonomia sem necessidade; a ordem do
arquivo, que segue o certame, basta. Se o catálogo crescer a ponto de a lista não caber, a necessidade
estará demonstrada, e a decisão volta.

---

## Assumptions

- O Guia é da gestão; o candidato tem a ajuda do portal, fora desta spec.
- "Bloco recolhido de ajuda" é o que as telas já usam com os títulos "Entenda o ato", "Termos desta
  tela", "Como preencher estes campos", "O que este passo pede, e o que vem depois" e "O que esta prévia
  simula, e o que não"; o plano faz o inventário.
- Os cenários de treinamento continuam montáveis pela suíte, como hoje; a CEN-1 acrescenta cenários, e
  o tutorial pode citar os novos quando entrarem.
- A Documentação do Sistema não muda: o Guia aponta para as âncoras dela, e a nota das Novidades que
  anunciar o Guia é escrita no merge da implementação, pela curadoria de sempre.
- A primeira leva tem de cinco a oito tutoriais; nada nesta spec é dimensionado para centenas.
- O custo dos guardiões na suíte é o de montar um cenário de treinamento por tutorial, como os testes
  dos cenários já fazem; com a primeira leva, isso é da ordem de segundos. O plano mede, e se o
  catálogo crescer a ponto de pesar, tutoriais do mesmo cenário dividem a montagem.
- Ler um tutorial não dá acesso a nada: a tela citada continua recusando quem não pode. Nenhum
  tutorial descreve como contornar uma recusa, nem expõe detalhe de segurança.
- A validação com pessoas da primeira leva usa o protocolo que já existe
  (`doc/teste-com-a-equipe-2026-11-13/`).
