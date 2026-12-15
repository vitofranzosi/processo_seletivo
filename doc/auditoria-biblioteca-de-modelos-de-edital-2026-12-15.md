# Auditoria — Biblioteca de Modelos de Editais Reutilizáveis

*Auditoria arquitetural, funcional, de domínio e de UX de 15/12/2026, feita sobre a `main` em
`29278f4c`, depois da `186`. Nada foi implementado nem migrado, nada foi aberto no Spec Kit e
nenhuma spec foi alterada. Os caminhos de código são relativos a `backend/processo_seletivo/`, salvo
quando começam por `backend/`, `specs/`, `doc/` ou `.specify/`. As linhas citadas são as do commit
lido.*

**A demanda.** Uma biblioteca de configurações de processos seletivos, preparadas para reutilização,
que sirva de ponto de partida para novos Editais. A motivação declarada vai além de poupar
digitação: padronização, memória organizacional, autonomia de novas Unidades e, no horizonte,
distribuição do GPS para outras instituições da Rede Federal. O encaminhamento pede crítica, e não
validação: a proposta é hipótese.

**Convenção.** Cada afirmação leva uma marca, como na
[auditoria da importação](auditoria-importacao-estruturada-2026-12-10.md):

- **[V] Verificado**: lido no código ou num artefato do repositório nesta sessão, com a referência.
- **[I] Inferência**: conclusão tirada do que foi verificado, sem execução que a confirme.
- **[H] Hipótese**: plausível, ainda não validada. A prova de conceito do §11 existe para isso.
- **[R] Recomendação**: proposta desta auditoria. Não existe no sistema.

Os identificadores `BM-`, `Q-BM-` e `PC-BM-` são desta auditoria. Não são requisitos de spec, e
nenhum usa os prefixos `FR-`, `SC-`, `UX-` ou `D-` que `tests/test_citacoes_de_requisito.py` cobra.

> **Não vira escopo por estar escrito aqui.** Governança é do usuário (`CLAUDE.md`). O que segue é
> diagnóstico e proposta. Decidir se a biblioteca será construída, em que recorte e quando cabe ao
> responsável pelo produto (§13).

---

## 1. Sumário executivo

**Resposta curta: o mecanismo da biblioteca já existe quase inteiro. Falta a curadoria, e falta o
alcance entre Unidades. A "biblioteca" como capacidade nova e grande não se justifica hoje. Uma
evolução pontual do reaproveitamento resolve a maior parte do problema.**

1. **[V] A Constituição já prevê a figura.** *"Modelos reutilizáveis DEVEM ser apenas origem
   controlada. Alterá-los NÃO PODE modificar retroativamente instâncias incorporadas por Edital;
   estas DEVEM preservar independência e versão"* (`.specify/memory/constitution.md:283-284`). A
   proposta não pede exceção a princípio nenhum. Ela pede que se construa algo que a Constituição
   já delimitou.

2. **[V] A operação de "aplicar um modelo" é a do `023`, palavra por palavra.**
   `reaproveitar_edital` (`editais/application/reaproveitamento.py:281-418`) faz quatro coisas:
   - lê um conteúdo canônico;
   - gera identidades novas para as dez posições que são identidade (`editais/domain/reaproveitamento.py:41-89`);
   - remapeia toda referência, e falha alto diante de uma que não conhece (`:92-313`);
   - descarta o que é execução (status do Evento, extração do sorteio, campos sem tela) e grava o
     resultado no rascunho vazio por `replace_draft` (`editais/application/draft.py:222`), numa
     transação, com idempotência e trilha.

   A `183` já reaproveitou o molde para uma segunda origem, o arquivo
   (`editais/application/importacao.py:1-22`). Uma terceira origem, o modelo, não precisa de motor
   novo.

3. **[V] As quatro propriedades que o encaminhamento exige no §8 já são provadas por teste no
   `023`:**
   - independência (`tests/integration/editais/test_reaproveitamento.py:356`, `:860`, `:871`);
   - nenhum dado operacional (`:462`, `:657`);
   - rastreabilidade da versão (`:900`, `:977`);
   - elevação de esquema antigo (`:736`).

4. **[V] O que o reaproveitamento não oferece, e a biblioteca ofereceria, é pouco e é preciso:**
   - **alcance entre Unidades**: a origem precisa ser do mesmo `institution_scope` do ator
     (`reaproveitamento.py:121-137`), que é o código da Unidade (`processos/models.py:46`). Uma
     Unidade nova não parte de nada que outra já publicou;
   - **curadoria**: a lista de origens é "todo Edital publicado ou encerrado", do mais recente ao
     mais antigo (`:127-133`), sem dizer qual é bom exemplo de quê;
   - **versão fixada**: a cópia lê a versão **vigente** (`:351`), e uma Retificação da origem muda
     o que a próxima cópia entrega;
   - **descrição funcional**: a lista conta Perfis, Eventos, Etapas, documentos e anexos
     (`:140-178`), mas não diz "sorteio com cotas" nem "barema com entrevista".

5. **[V] O conteúdo descontextualizado, que seria a promessa mais forte de um "modelo", esbarra no
   domínio.** O Evento exige instante (`editais/models/cronograma.py:28`, `start_at` sem `null`), e o
   Evento "de data", sem hora, é o achado A-1 da importação, ainda não decidido
   ([achados](achados-importacao-estruturada-2026-12-10.md)). Um modelo "sem datas" não cabe no
   rascunho sem evolução estrutural do cronograma. E um modelo cujo texto foi limpo exige um
   editor. Hoje o único editor de configuração é a composição de um Edital real.

**Recomendação [R]: reformular.** No lugar de uma biblioteca com conteúdo próprio, a recomendação
tem três partes:

- um **Modelo de Edital como referência curada a uma versão publicada**: um registro pequeno, com
  nome, finalidade, características e situação, que aponta uma `VersaoConsolidada`, imutável,
  *append-only* e com *hash* (`publicacoes/models_retificacao.py:8-33`);
- a aplicação pela porta do `023`, com uma mudança: a versão é a do modelo, e não a vigente;
- o modelo visível em todas as Unidades da instituição (§7, Alternativa D).

Nenhum conteúdo normativo é duplicado (Princípio II), nenhum motor novo, nenhum editor paralelo. A
biblioteca distribuída com o GPS e o modelo com conteúdo editável ficam **adiados**, com o gatilho
dito no §12.

**Sobre iniciar o SDD.** A evidência técnica basta. A evidência de **demanda** ainda não: há uma
Unidade semeada (`unidades/unidades.json`, só `cefor`), e a equipe inicial é de duas a três pessoas.
Para essa equipe, o `023` com busca já resolve "partir do anterior". O valor que justifica a spec
aparece quando uma segunda Unidade passa a compor Editais, ou quando o usuário decidir que a
curadoria tem valor por si só. Três decisões precedem a spec (§13).

---

## 2. Diagnóstico do estado atual

### 2.1 As quatro capacidades do encaminhamento, no código

| Capacidade | Estado | Onde |
|---|---|---|
| Reaproveitamento de Edital anterior | **[V] implementado** (`023`, ampliado por A-10, `115`, `116`, `146`, `162`, `182`, `184`, `185`) | `editais/application/reaproveitamento.py`, `editais/domain/reaproveitamento.py` |
| Importação estruturada | **[V] implementada** (`183`, mergeada em 10/12, #593). Sem tabela nova | `editais/importacao/`, `editais/application/importacao.py`, `interface/importacao.py` |
| Biblioteca de cenários de treinamento | **[V] implementada** (`134`). Cenários em código Python, só com `CENARIOS_DE_TREINAMENTO=true` | `treinamento/catalogo.py`, `treinamento/construcao.py` |
| Biblioteca de modelos de Edital | **[V] inexistente**. Prevista pela Constituição (`constitution.md:283`) e adiada duas vezes: na reavaliação de 27/09 (`doc/reavaliacao-pos-consolidacao-2026-09-27.md:445-447`) e no Out of Scope da `051` (`specs/051-padroes-e-aplicar-a-todos/spec.md:563`) | — |
| Exportação da configuração | **[V] inexistente**. `edital_snapshot` monta o conteúdo, mas nada o oferece para baixar. A `183` a pôs fora do escopo (`specs/183-importacao-de-configuracao/spec.md:497-499`) | — |

### 2.2 Os pontos de partida que a tela já oferece

**[V]** A etapa Identificação de um Edital vazio já mostra o cartão "Como começar este Edital"
com três pontos de partida (`interface/templates/interface/compor_identificacao.html:15-35`, UX-1050
da `183`):

- Compor do zero;
- Partir de um Edital anterior (`pode_reaproveitar`, `interface/views.py:2126`);
- Partir de um arquivo de configuração (`pode_importar`, `:2132`).

**A visão do encaminhamento, com quatro origens convergindo para a mesma composição, já é a
arquitetura do sistema.** Falta o quarto item. A condição dos três é a mesma: rascunho vazio e
`edital:elaborar`.

### 2.3 Precedentes de "modelo" no GPS

**[V]** O repositório já tem três tipos de artefato reutilizável, cada um com uma governança. A
biblioteca deve escolher um deles, e não inventar um quarto.

| Precedente | Onde mora | Escopo | Ciclo de vida | Lição para a biblioteca |
|---|---|---|---|---|
| Modelos de aviso (`066`, `171`) | tabela `avisos.ModeloDeAviso` (`avisos/models.py:42-89`) | Unidade (`institution_scope`) | mutável, nunca excluído (`delete()` recusa, mais o gatilho), inativável, trilha `AVISO_MODELO` com antes e depois (`avisos/application/modelos.py:73`, `:112-178`) | **É o molde certo para os metadados**. *"Ponto de partida, e não padrão institucional"*: corrigir o modelo inicial no código não alcança a Unidade que já tem os dela |
| Templates do Kit (`111`, `119`) | código Python (`interface/kit_familias/`), liberado por *setting* com resumo SHA-256 (`config/settings/base.py:383`) | GPS inteiro | "mudam por PR, nunca pela tela" | **É o molde certo para modelos distribuídos com o GPS**, se um dia existirem |
| Cenários de treinamento (`134`) | código Python (`treinamento/catalogo.py`), com moldes de `seed_demo` | banco de treinamento | versão constante no código | **Não se mistura**: o cenário cria inscrições e resultados fictícios, e o modelo não pode criar nada além do rascunho |

### 2.4 O que um conteúdo canônico carrega, e o que fica fora dele

**[V]** O conteúdo canônico (`edital_snapshot`, `publicacoes/application/publish_edital.py:200`, na
versão de esquema 28, `shared/canonical.py:203`) é o que o reaproveitamento copia. **Fora dele**, e
portanto fora de qualquer modelo baseado nele, ficam:

- a agenda da etapa (`agendamento.AgendaDaEtapa`, configurada depois da publicação);
- a comissão e as alocações (por Processo e por Edital);
- a autoridade signatária, escolhida no ato de publicar (`publish_edital.py:850-856`);
- a definição dos documentos da formalização (`formalizacao/models.py:42`);
- os modelos de aviso, que são da Unidade;
- as ligas de vídeo, que vêm do ambiente.

Ficar fora não é defeito. Todos esses dependem de pessoas ou de atos posteriores à publicação, e é
justamente o que um modelo não deve carregar.

### 2.5 Escopo e permissões

- **[V]** O ator tem **um** `institution_scope`, e para quem compõe ele é o código da Unidade.
  Reaproveitar, importar e ler modelos de aviso são operações filtradas por ele.
- **[V]** `administrador-institucional` atua no escopo `institucional`, é concedido só pelo comando
  de implantação e, **de propósito**, não tem permissão sobre Processo, Edital ou resultado
  (`seguranca/acessos.py:15`, `:27`, `:40-57`).
- **[V]** Não existe papel nem permissão para curar modelos de Edital.
- **[I]** O conteúdo de um Edital publicado já é público, pela consulta pública e pelo PDF. O `023`
  usa esse fato para dispensar permissão nova de leitura (D-008 daquela spec,
  `reaproveitamento.py:59-64`). **Expor uma versão publicada a outra Unidade não revela nada que o
  portal já não revele.** A questão de alcance entre Unidades é de governança, e não de sigilo.

---

## 3. Referências concretas

| Assunto | Referência |
|---|---|
| A frase que governa a cópia | `editais/application/reaproveitamento.py:1-21` |
| Origens elegíveis e escopo | `reaproveitamento.py:64`, `:121-137` |
| Rascunho vazio | `reaproveitamento.py:72-96` |
| Resumo da origem pelo conteúdo vigente | `reaproveitamento.py:140-178` |
| Cópia dos anexos como artefato próprio | `reaproveitamento.py:237-278` |
| Fonte da cópia (vigente) e trilha da versão | `reaproveitamento.py:351`, `:401-416` |
| Mapa, remapeamento, conversão, payload | `editais/domain/reaproveitamento.py:41`, `:92`, `:316`, `:409` |
| Campos sem tela, que não viajam | `editais/domain/reaproveitamento.py:24` |
| Extração do sorteio, que não viaja | `editais/domain/reaproveitamento.py:374-391` |
| Escritor único do rascunho | `editais/application/draft.py:222` |
| Conteúdo canônico | `publicacoes/application/publish_edital.py:200` |
| Versão consolidada, *append-only* | `publicacoes/models_retificacao.py:8-33` |
| Elevação de esquema | `publicacoes/domain/elevacao.py:333` (desde a versão 4, `:242`) |
| Versão de esquema atual | `shared/canonical.py:203` (28) |
| Conferência pela importação desfeita | `editais/application/importacao.py:241` |
| Painel e marca de conferência da importação | `editais/application/importacao.py:305`, `:377` |
| Banner de origem na composição | `interface/templates/interface/compor_base.html:81-121` |
| Pontos de partida | `interface/templates/interface/compor_identificacao.html:15-35` |
| Eventos vencidos e ano divergente (`028`) | `editais/domain/validation.py:3545`, `:3603`, `:3655` |
| Duplicar Perfil reusa o mapa do `023` | `editais/domain/duplicacao.py:30` |
| Testes do `023` | `backend/tests/integration/editais/test_reaproveitamento.py` (≈40 casos), `backend/tests/authorization/test_reaproveitamento.py` |

---

## 4. Matriz de cobertura funcional

**Legenda da coluna "No modelo":** **C** copiar integralmente · **R** reinicializar (vem, mas o
estado de execução é zerado) · **V** vem, mas é dado de contexto que a pessoa precisa revisar ·
**E** excluir · **—** o domínio não representa.

"No `023`" diz se o reaproveitamento de hoje já transporta o elemento. Onde a resposta é sim, o
modelo da Alternativa D o transporta pelo mesmo caminho, sem trabalho novo.

| # | Elemento | Representação atual | No `023` | No modelo | Dependências, riscos e adaptações |
|---|---|---|---|---|---|
| 1 | Identificação e estrutura | `Edital.number`, `year`, `title`, `description`, `processo` | **não**, por decisão (FR-007 do `023`) | **E** | número, ano e Processo são identidade com unicidade (`uq_edital_scope_number_year`). Continua assim |
| 2 | Seções textuais | `SecaoEdital`, catálogo de 22 (`editais/domain/secoes.py`) | sim, só as textuais redigidas (`reaproveitamento.py:437-442`) | **V** | **o maior risco de contexto**: endereço, telefone, e-mail e nome de campus aparecem em texto livre. Nenhuma regra os detecta. Sem editor de modelo, o texto da origem vem como está |
| 3 | Requisitos de participação | `PerfilVaga.requirements` (JSON) | sim | **C** | — |
| 4 | Cursos, ofertas e vagas | `PerfilVaga` (código, nome, localidade, `immediate_vacancies`), `LinhaDoQuadroDeVagas` | sim | **V** (estrutura C, quantidades V) | as quantidades são da oferta anterior. Hoje nada as acusa: o número diferente é válido |
| 5 | Modalidades de concorrência | `ModalidadeConcorrencia` com `RegraNormativa` (fundamento, versão, percentual, cálculo, arredondamento) | sim | **C**, com a vigência da regra **V** | a regra normativa muda por lei. Um modelo antigo pode trazer percentual revogado, e nada o acusa |
| 6 | Ações afirmativas | as mesmas Modalidades, mais o quadro, a sequência de convocação (`184`) e a ampla declarada | sim (`reaproveitamento.py:134-168`) | **C** | — |
| 7 | Formulário de inscrição | **—**. Não há construtor, por recusa deliberada (`editais/models/perfis.py:207-222`) | — | — | limitação explícita do domínio. A biblioteca não deve ampliá-lo |
| 8 | Campos personalizados | `FatoDeclarado` por Perfil (só `DATA` e `INTEIRO`, consumido por regra) | sim | **C** | — |
| 9 | Documentos exigidos | `DocumentoExigido` (recorte, momento, condição, aproveitamento, anexo) | sim | **C** | o anexo vinculado é um arquivo da oferta anterior (ver 23) |
| 10 | Taxas e isenções | **—**. Só texto de seção | — | — | limitação explícita. O texto, se existir, vem como **V** na seção |
| 11 | Cronograma | `EventoCronograma` com instante obrigatório (`cronograma.py:28`) | sim, com o status reinicializado (`reaproveitamento.py:426`) | **R** + **V** | **as datas são absolutas e da oferta anterior.** A `028` as acusa na publicação (vencido, ano divergente e o IMPEDE do período de inscrição encerrado). Um modelo sem data exigiria o A-1 |
| 12 | Etapas de seleção | `EtapaAvaliacao` (forma, peso, notas, caráter, alcance, efeitos) | sim | **C** | — |
| 13 | Métodos de classificação | `MarcoClassificatorio` (forma da ordem, operação, normalização, arredondamento, corte) | sim | **C** | **a importação não traz isto, e o modelo traz**. É a parte que mais custa compor e mais se erra (§7) |
| 14 | Sorteio eletrônico | `drawMethod` comum e por marco | sim, **sem a extração** (`:374-391`, `116`) | **C** + **R** | a publicação cobra a extração de novo. É o comportamento certo |
| 15 | Análise curricular | Etapa com forma e barema | sim | **C** | — |
| 16 | Baremas e critérios | `CriterioAvaliacao` (`146`), com identidades novas | sim (`:80-84`, `:275-285`) | **C** | — |
| 17 | Entrevistas | Etapa (no rascunho), mais a agenda (`167`, fora dele) | a Etapa sim, a agenda não | Etapa **C**, agenda **E** | a agenda depende de comissão e de janela. É operação |
| 18 | Critérios de desempate | `CriterioDesempate` com parâmetros que apontam Etapa e fato | sim, remapeados (`:207-220`) | **C** | — |
| 19 | Recursos | janela recursal por marco, Eventos do tipo `RECURSO`, seção `recursos` | sim | **C**, Eventos **V** | — |
| 20 | Convocações | `callForm`, `convocationSequence`, documentos `AT_CALL` | sim | **C** | o fluxo de convocação é operação, e fica fora |
| 21 | Documentação na convocação | `documentRequirements` com momento `AT_CALL` (`115`), Requerimento de Matrícula (A-10) | sim | **C** | a definição da formalização (`117`) é por Edital e fora do rascunho: **E** |
| 22 | Notificações | `ModeloDeAviso`, da Unidade | não | **E** | já é reutilizável por conta própria (§2.3) |
| 23 | Anexos | `AnexoEdital` mais artefato congelado | sim, artefato próprio em rascunho (`:237-278`) | **V** | o arquivo é da oferta anterior: formulário de recurso com o número velho, por exemplo. Excluir quebraria os documentos que o apontam |
| 24 | Configurações de publicação | `shownInPdf`, `ownResultPublication`, papel do Evento no resultado | sim | **C** | autoridade e motivo são do ato: **E** |
| 25 | Vigência, validade e prorrogação | **—** como dado. Só a seção textual `prazo-de-validade` (`secoes.py:119`) | a seção sim | **V** | limitação explícita. Não ampliar o domínio por causa da biblioteca |
| 26 | Limite de inscrições e regra de CPF coincidente | colunas do `Edital`, `RegraDeCpfCoincidente` (`182`) | sim | **C**, com o e-mail institucional **V** | o e-mail é de contato da Unidade de origem |
| 27 | `classificationInformation`, `callInformation` | JSON opaco por Perfil, sem tela | **não** (`CAMPOS_SEM_TELA`) | **E** | o mesmo critério do `023`: o que não tem tela não se revisa |

**Leitura da matriz [I].** Dos 27 elementos:

- **15** viajam íntegros pela porta do `023`;
- **8** viajam, mas são dado de contexto que precisa de revisão. Datas, quantidades, textos, anexos,
  vigência da regra normativa e contatos são justamente o que o encaminhamento queria fora de um
  modelo;
- **4** o domínio não representa: formulário, taxas, vigência estruturada e as opções de vídeo
  fora do rascunho.

**A biblioteca não precisa de capacidade de cópia nova.** Precisa decidir o que fazer com os 8
elementos de contexto.

---

## 5. Dados variáveis e contextualização

### 5.1 O que já existe para acusar contexto

**[V]** Três mecanismos já orientam a revisão do que veio de outra oferta, sem motor novo:

1. **As advertências e o IMPEDE da `028`**: Evento vencido, ano divergente do Edital e período de
   inscrição encerrado (`validation.py:3545-3700`). Nascem só no ato de publicação, e alcançam
   todo Edital, não só o copiado.
2. **O banner de origem** da composição (`compor_base.html:81-111`). Ele diz de onde veio, qual
   versão e o que veio, e que *"datas e prazos, vagas"*, o teto, o Requerimento e o texto das
   seções *"são da oferta anterior até que alguém os revise"*.
3. **O painel da importação** (`183`). Ele guarda, no `detalhe` do evento de trilha, os itens que
   a pessoa precisa conferir, e permite marcá-los como conferidos com outro evento
   (`importacao.py:305`, `:377`). **Isso responde, sem entidade nova, à pergunta "o que falta
   revisar"**, e é reaproveitável para qualquer origem.

### 5.2 O que nenhum mecanismo acusa

**[V]** Quatro tipos de contexto atravessam sem aviso:

- as quantidades de vagas;
- o texto livre das seções;
- a versão e a vigência da regra normativa da Modalidade;
- o conteúdo dos anexos.

### 5.3 Proposta mínima de identificação [R]

**Uma lista determinística do que revisar, derivada das chaves do conteúdo**, gravada no `detalhe`
do evento de aplicação e exibida pelo mesmo painel da `183`. Sem linguagem de template, sem
variável, sem marcação no texto.

A regra é fechada e cabe em uma função pura:

- todo Perfil com vagas maior que zero gera "conferir vagas";
- toda seção textual redigida gera "conferir o texto";
- todo anexo gera "substituir ou confirmar o arquivo";
- toda Regra Normativa gera "conferir fundamento e percentual vigentes";
- uma regra de CPF coincidente com e-mail gera "conferir o contato".

As datas não entram na lista. A `028` já as cobra, e duplicar o aviso é o que o repositório evita.

**[H]** Um "deslocar o cronograma" com uma data de referência — a pessoa informa o novo início das
inscrições, e todos os Eventos andam o mesmo intervalo — seria a única automação que de fato poupa
trabalho com datas. **Não é recomendado no MVP:**

- a `028` decidiu, na FR-351, que a conferência não desloca nem sugere data;
- o deslocamento é ato da pessoa, e não da conferência, mas vale spec própria, porque vale para o
  `023` também;
- e ele não resolve o feriado nem o dia útil.

---

## 6. Diferenciação conceitual

| | Edital anterior (`023`) | Modelo (proposto) | Importação (`183`) | Cenário de treinamento (`134`) |
|---|---|---|---|---|
| O que é | a experiência de um certame real | uma origem **escolhida e descrita** para reutilização | uma configuração vinda de fora | um certame fictício num estado |
| Origem do conteúdo | versão **vigente** de um Edital do escopo | versão **fixada** de um Edital publicado | arquivo `gps.edital.configuracao/1` | código Python |
| Escopo | Unidade do ator | **instituição** (Q-BM-1) | qualquer | banco de treinamento |
| Classificação | vem | vem | **não vem** (`183`, Out of Scope) | vem |
| Dados operacionais | nunca | nunca | nunca | **sim, de propósito** |
| Gravação | `replace_draft` | `replace_draft` | `replace_draft` | comandos de domínio, até a publicação |

**[I] Compartilham mecanismo sem se confundirem.** Os três primeiros são uma função só, com três
leitores de origem: `effective_version`, versão fixada e tradução do arquivo. O quarto não se
mistura: grava inscrições e resultados, e só existe com a chave de treinamento.

**[I] O modelo não é uma quarta forma de compor.** É uma forma de **encontrar** a origem certa e de
garantir que ela não mude por baixo de quem a escolheu.

---

## 7. Alternativas arquiteturais

### A — Catálogo sobre o reaproveitamento, sem entidade

A biblioteca seria só uma lista de Editais destacados, numa configuração ou num arquivo.
**Insuficiente:**

- não fixa versão;
- não tem descrição nem ciclo de vida;
- não atravessa Unidades;
- o destaque mudaria por PR, mas quem conhece os Editais é a gestão, e não o código.

### B — Entidade própria com conteúdo próprio

`ModeloDeEdital` com versões que guardam uma **cópia** do conteúdo canônico, criadas a partir de um
Edital e eventualmente editadas. Custos:

- **duplica conteúdo normativo** (Princípio II, e a mesma razão que levou a `183` a não guardar o
  arquivo, Q-IMP-4);
- **exige um editor de modelo**: ou um segundo assistente de composição (vetado pelo
  encaminhamento e pelo histórico do repositório) ou um "Edital de trabalho" que polui listas,
  agenda, relatórios e numeração;
- **envelhece com o esquema**: 11 commits mudaram a versão entre 03/11 e 11/12 (`git log -G "^SCHEMA_VERSION = "`).
  `elevar` cobre a forma desde a versão 4, mas não cobre regra que endureceu. Um modelo gravado sob
  regra mais frouxa recusa a cópia inteira (`reaproveitamento.py:353-357`).

É a alternativa que entregaria conteúdo **descontextualizado**, e é a mais cara.

### C — Modelo no contrato da importação

A biblioteca guardaria arquivos `gps.edital.configuracao/1`. **Não serve como está:**

- o contrato é orientado à extração de PDF: exige `fonte`, `produzido_por` e proveniência;
- deixa a Classificação de fora, e ela é exatamente o que um modelo tem de mais valioso;
- exige instante absoluto em todo Evento.

Ampliar o contrato até cobrir a Classificação é a `183` fase 3, com o risco que a auditoria da
importação já mediu: vocabulários fechados que o sistema executa.

**[I]** Para modelos **portáteis** entre instituições, o formato natural é o próprio conteúdo
canônico, com `schemaVersion` e `elevar`, e não um segundo contrato. Fica para quando houver
exportação (§12).

### D — Referência curada a uma versão publicada (recomendada)

`ModeloDeEdital` guarda **só metadados**, no molde do `ModeloDeAviso`: mutável, nunca excluído,
inativável e auditado. Os metadados são:

- nome e finalidade ("quando usar");
- categoria;
- situação (disponível ou descontinuado);
- a **versão consolidada** a que aponta (FK protegida para `VersaoConsolidada`);
- quem criou e quem alterou.

Aplicar é `reaproveitar_edital` com a versão do modelo no lugar de `effective_version`. A mudança
no comando é de um parâmetro, e a elegibilidade passa a ser "a versão de um modelo disponível no
escopo institucional".

| Critério | A | B | C | **D** |
|---|---|---|---|---|
| Aderência ao domínio | média | baixa (cópia de norma) | baixa (perde Classificação) | **alta** (Constituição §IV, "origem controlada … independência e versão") |
| Reutilização de código | alta | média | alta | **máxima** (`023` inteiro, painel da `183`, molde do `066`) |
| Complexidade | mínima | alta | média | **baixa** |
| Acoplamento | ao código | ao esquema | ao contrato | **à versão consolidada, que é imutável** |
| Segurança e integridade | boa | risco de segunda fonte | boa | **boa**: a fonte é a mesma que o portal publica, com *hash* |
| Evolução de esquema | `elevar` | **frágil** (conteúdo congelado envelhece) | versionar o contrato | `elevar`, como o `023` (testado, `:736`) |
| Compatibilidade retroativa | — | migração de modelos | — | **nada a migrar** |
| Governança | por PR | precisa de editor e de aprovação | — | metadados na tela, trilha |
| UX | lista | a mais rica, se houver editor | a da `183` | cartão novo, lista, prévia pelo resumo |
| Esforço | P | **G** | M | **P–M** |
| Risco de longo prazo | baixo valor | manutenção dupla do domínio | dois formatos | o contexto vem junto (§5) |

**A troca principal da D, dita sem rodeio.** Ela não entrega modelo "limpo": entrega um Edital real
escolhido como exemplo, com as datas, as vagas e os textos dele. A mitigação é a lista do §5.3 mais
a `028`. Se a curadoria de conteúdo, e não só de escolha, for requisito, a resposta é a B. A B
precisa de um editor que hoje não existe, e esse é o ponto em que a proposta deixa de ser pequena.

---

## 8. Independência, rastreabilidade e governança

### 8.1 As propriedades do §8 do encaminhamento, na Alternativa D

| Propriedade | Como é garantida | Estado |
|---|---|---|
| Configuração independente | identidades novas para tudo (`mapa_de_identidades`), anexo como artefato próprio | **[V]** testada |
| Relacionamentos reconstruídos | `remapear` falha alto em referência desconhecida | **[V]** testada (`test_reaproveitamento.py:532-656`) |
| Mudar o modelo não muda derivados | o modelo aponta versão imutável; trocar o apontamento só afeta as próximas aplicações | **[I]**, por construção |
| Mudar o derivado não muda o modelo | o derivado é rascunho de outro Edital | **[V]** testada (`:860`) |
| Sem dados operacionais | a fonte é só a versão consolidada; inscrição, resultado e convocação nunca são lidos | **[V]** testada (`:462`) |
| Origem rastreável | evento de trilha com a versão (`reason`), como no `023`, mais o id do modelo no `detalhe` | **[V]** para a versão, **[R]** para o modelo |
| Versão identificável | `VersaoConsolidada.content_hash` | **[V]** |
| Descontinuar sem perder histórico | situação "descontinuado"; nada se exclui; a trilha guarda a versão | **[R]**, no molde do `066` |
| Regras vigentes respeitadas | a gravação é `replace_draft`; a publicação é `validate_for_publication` de hoje | **[V]** |

### 8.2 Mudança de domínio sobre modelos antigos

**[I]** O modelo D herda o comportamento do `023`:

- o conteúdo é elevado na leitura;
- um valor que a regra nova recusa derruba a aplicação inteira, com a mensagem do domínio.

**[R]** A conferência da `183` — aplicar dentro de transação desfeita e ler as pendências,
`importacao.py:241` — serve para mostrar, **antes** de usar, se o modelo ainda passa. E pode rodar
na tela de detalhe do modelo como "este modelo ainda é aplicável". Custo medido na `183`: de 70 a
170 ms, e ~1,9 s com as pendências de um arquivo grande.

### 8.3 Escopo de compartilhamento

| Conceito | Recomendação |
|---|---|
| Modelo privado | **não**. Quem quer um ponto de partida pessoal já tem o `023` |
| Modelo da Unidade | **não como categoria própria**. O `023` já é "da Unidade" |
| Modelo institucional | **sim, é o único escopo do MVP**. É o que o `023` não alcança |
| Oficial ou recomendado | **não** como selo. A curadoria já é a recomendação, e um segundo nível pede aprovação |
| Distribuído com o GPS | **adiar**. Pede formato portátil e exportação (§12) |
| Entre instituições | **adiar**. Mesma dependência, mais acordo institucional |

### 8.4 Quem pode o quê (Q-BM-2)

| Ação | Proposta | Razão |
|---|---|---|
| Usar um modelo | `edital:elaborar`, no rascunho vazio | a mesma regra do `023` e da `183` |
| Criar modelo a partir de Edital publicado | permissão nova, `modelo:curar` | negar por padrão: nenhuma permissão existente diz "falar pela instituição" |
| Editar metadados, descontinuar, trocar a versão | `modelo:curar` | — |
| Ver a biblioteca | quem elabora, em qualquer Unidade | o conteúdo é público |

**[I] Quem recebe `modelo:curar` é decisão do usuário.**

- O `administrador-institucional` tem o escopo certo, mas foi desenhado sem permissão sobre Edital,
  e o motivo foi segregação.
- O `gestor` tem a permissão sobre Edital, mas é de Unidade.
- A saída mais simples é um papel novo, concedido no escopo `institucional` por quem administra
  acessos. Com uma equipe de duas a três pessoas, isso é um vínculo a mais, e não uma pessoa a
  mais.

**[R] Disponibilizar um modelo não é aprovar edital.** A tela diz que o modelo é ponto de partida, e
o Edital derivado passa por submissão, homologação e publicação como qualquer outro. Nenhum fluxo de
aprovação do modelo no MVP.

---

## 9. Experiência do usuário

### 9.1 Onde aparece

**[R]** A biblioteca tem duas portas, e só elas.

1. **Na composição**, como quarto item de "Como começar este Edital", com a mesma condição dos três
   (`compor_identificacao.html:15`): *"Partir de um modelo da instituição"*. É ali que o
   encaminhamento põe a escolha, e a tela já existe.
2. **Na navegação da gestão**, uma página "Modelos de Edital", visível a quem elabora (leitura) e a
   quem cura (escrita). Ela ensina o que o GPS sabe fazer, que é o "facilitar a compreensão das
   possibilidades" pedido no §10.

**Não** entra na criação do Processo. A `183` já registrou a razão: criar é do Gestor e compor é do
Elaborador (`auditoria-importacao-estruturada-2026-12-10.md`, §9.1).

### 9.2 Wireframes de baixa fidelidade

**W1 — Composição, etapa Identificação, Edital vazio**

```text
┌ Como começar este Edital ───────────────────────────────────────────────┐
│ Este Edital está vazio. Escolha um ponto de partida; em todos, você     │
│ confere e completa tudo nas etapas antes de submeter.                   │
│                                                                         │
│ • Compor do zero — preencha as etapas a partir desta.                   │
│ • Partir de um modelo da instituição — configurações escolhidas como    │
│   exemplo, com Classificação, barema e documentos.   [Ver os modelos]   │
│ • Partir de um Edital anterior — da sua unidade.     [Partir de um …]   │
│ • Partir de um arquivo de configuração.              [Partir de um …]   │
└─────────────────────────────────────────────────────────────────────────┘
```

**W2 — Biblioteca (lista)**

```text
Modelos de Edital                                       [Buscar______] 🔍
Filtrar: (Todos) (Estudantes) (Bolsistas) (Tutores) (Servidores)

┌──────────────────────────────────┐ ┌──────────────────────────────────┐
│ Ingresso em cursos técnicos      │ │ Seleção de tutores EaD           │
│ Sorteio · Cotas (Lei 12.711)     │ │ Análise curricular · Entrevista  │
│ 3 Perfis · 2 Etapas · 9 docs     │ │ 1 Perfil · 2 Etapas · barema     │
│ Base: Edital 12/2026 — Cefor     │ │ Base: Edital 40/2026 — Cefor     │
│                   [Conhecer]     │ │                   [Conhecer]     │
└──────────────────────────────────┘ └──────────────────────────────────┘
```

As características ("Sorteio · Cotas", "barema") são **derivadas do conteúdo** por regra fechada:

- forma da ordem do marco;
- existência de Modalidade com Regra Normativa;
- existência de critério de barema;
- forma das Etapas.

Elas não são escritas pelo curador e por isso não mentem. A categoria (Estudantes, Bolsistas…) é
metadado escrito.

**W3 — Detalhe do modelo (a prévia)**

```text
Ingresso em cursos técnicos                            [Usar este modelo]
Quando usar: oferta de curso técnico com ingresso por sorteio público e
reserva de vagas.

O que vem        3 Perfis, 9 Modalidades, 12 Eventos, 2 Etapas, 9 documentos,
                 6 seções, sorteio (sem a extração), regra de corte
O que você revisa  vagas de cada Perfil · datas (vêm da oferta-base) · texto
                 de 6 seções · 2 anexos · fundamento das cotas
O que não vem    número, ano, Processo, comissão, agenda, autoridade
Base             Edital 12/2026, versão de 03/03/2026 · sha256 3f9a…
Situação         Aplicável hoje ✓   (ou: "Não aplicável: <motivo do domínio>")
```

A prévia é o resumo do `023` (`com_resumo_da_origem`), mais a lista do §5.3, mais a conferência
desfeita do §8.2. **Não** é uma renderização do Edital: a auditoria da importação já mostrou o
custo de uma segunda Revisão (§11 daquele documento). Para ver o texto inteiro há um link para a
consulta pública da versão-base, que já existe.

**W4 — Curadoria, a partir de um Edital publicado**

```text
Edital 12/2026 · Publicado                      [Disponibilizar como modelo]
  → Nome ____________   Categoria [Estudantes ▾]
    Quando usar ____________________________________________
    Versão-base: a vigente hoje (03/03/2026)
    [Disponibilizar]   Vai para a trilha com o seu nome.
```

**Estados e mensagens.**

- **Biblioteca vazia**: *"A instituição ainda não disponibilizou modelos. Você pode partir de um
  Edital anterior da sua unidade ou de um arquivo."*, com os dois links.
- **Modelo descontinuado**: some da lista de uso e continua no histórico. O Edital derivado mantém
  o banner com o nome que o modelo tinha.
- **Recusa na aplicação**: a mensagem do domínio, como hoje no `023`.
- **Rascunho não vazio**: a mesma confirmação de substituição do `023` (D-009 daquela spec).
- **Responsividade**: grade de cartões que colapsa em uma coluna, os componentes do design system
  da `172`/`175`, sem estilo inline (CSP, `shared/politica_de_conteudo.py`).

---

## 10. Modelo conceitual e ciclo de vida (Alternativa D)

```text
VersaoConsolidada (existe, append-only, com hash)
        ▲ 1
        │ aponta (PROTECT)
        │ N
ModeloDeEdital ─ nome, finalidade, categoria, situação, criado/alterado por/em
        │                      (mutável, nunca excluído, trilha antes/depois)
        │ aplicado em
        ▼
Edital (rascunho) ← reaproveitar_edital(versao=modelo.versao)
        RegistroAuditoria: APLICAR_MODELO_DE_EDITAL
        { modelo, versão, itens a revisar }   ← painel no molde da 183
```

**Ciclo:**

```text
disponível ⇄ descontinuado
```

Trocar a versão-base é uma alteração auditada, e nunca reescreve derivados. Não há rascunho de
modelo nem aprovação.

**O escopo do registro** é `institucional`, um só por instalação, como o das Unidades da `060`.

---

## 11. Prova de conceito

**[R]** Curta, isolada e não destrutiva, no padrão da `183`: código descartável que não
entra no PR, banco de teste próprio (`make test-pg DB_NAME=…`), nada promovido ao produto.

**Montagem.** Usar o helper `levar_a_publicacao` dos testes para publicar quatro a seis Editais de
famílias diferentes, conforme o suporte efetivo:

- curso técnico com sorteio e cotas;
- seleção por barema com análise curricular;
- seleção com duas Etapas (barema e entrevista);
- bolsista com cadastro de reserva;
- FIC por ordem simples;
- um Edital com Retificação publicada.

Fixar a versão de cada um e aplicá-la em **duas Unidades diferentes**, em rascunhos vazios, pela
função do `023` com a versão como parâmetro.

**Critérios de sucesso, objetivos:**

| Id | Critério | Medida |
|---|---|---|
| PC-BM-1 | aplicação íntegra | 100% das coleções do conteúdo-base no destino, contadas como `com_resumo_da_origem` conta |
| PC-BM-2 | independência | nenhum UUID do conteúdo-base no destino; alterar o destino e retificar a base não mudam o outro lado |
| PC-BM-3 | versão fixada | depois de uma Retificação da base, a aplicação seguinte entrega a versão fixada, e não a vigente |
| PC-BM-4 | entre Unidades | o destino de outra Unidade nasce íntegro, e o `institution_scope` do destino é o do destino em toda linha criada (anexos inclusive) |
| PC-BM-5 | sem dado operacional | com inscrições, resultados e convocações na base, nada disso existe no destino |
| PC-BM-6 | o que revisar | a lista do §5.3 nomeia 100% dos Perfis com vaga, das seções redigidas e dos anexos |
| PC-BM-7 | aplicabilidade | a conferência desfeita prevê corretamente aplicável ou recusa, inclusive numa base de esquema antigo, forçada como no teste `:736` |
| PC-BM-8 | economia | para cada família, os campos que a pessoa ainda edita até a publicação, contra os do estudo de esforço de 21/09. **Sucesso**: pelo menos 60% menos campos editados que compor do zero |

**PC-BM-8 é o critério que decide.** Se a economia vier abaixo da meta por causa dos campos de
contexto, a resposta é a B, com editor, ou o deslocamento de datas, e não a D.

---

## 12. MVP, esforço e evolução

### 12.1 Indispensável (se a decisão for avançar)

- a entidade de metadados D, com permissão própria e trilha;
- o comando de aplicação: o `023` com a versão como parâmetro, e a elegibilidade pelo modelo;
- o quarto ponto de partida (W1), a biblioteca (W2) e o detalhe (W3), com resumo, características
  derivadas, o que revisar e aplicabilidade;
- disponibilizar a partir de Edital publicado (W4), descontinuar e trocar a versão;
- os itens a revisar no painel da `183`, generalizado para "da origem";
- testes: os do `023` parametrizados pela origem, autorização entre Unidades, trilha.

### 12.2 Desejável, mas postergável

- deslocar o cronograma por uma data de referência. Spec própria, porque vale para o `023`;
- filtros e busca além de categoria e texto;
- "este modelo foi usado em N Editais", lido da trilha;
- o aviso de Regra Normativa com vigência superada.

### 12.3 Não implementar

Pelas razões do encaminhamento, confirmadas aqui:

- marketplace, avaliação, ranking;
- herança entre modelos, sincronização de derivados;
- IA;
- motor de variáveis ou DSL;
- workflow de aprovação;
- editor alternativo;
- modelos privados.

### 12.4 Adiar, com gatilho

| O quê | Gatilho para reabrir |
|---|---|
| Modelo com conteúdo próprio editável (B) | o PC-BM-8 falha por contexto, **ou** a curadoria de texto vira requisito explícito |
| Modelos distribuídos com o GPS, ou entre instituições | segunda instituição real, mais a exportação do conteúdo canônico |
| Evento sem hora (A-1) | decisão já pendente da `183`. Ela também libera um modelo sem datas |

### 12.5 Pré-requisitos

- **[V]** Nenhum técnico: tudo o que a D usa está na `main`.
- As decisões Q-BM-1 a Q-BM-3.

### 12.6 Esforço relativo

| Componente | Esforço |
|---|---|
| Entidade, migração, permissão, papel | P |
| Comando (parâmetro de versão, elegibilidade institucional, evento próprio) | P |
| Lista do que revisar mais o painel generalizado | P–M |
| Telas W1–W4 | M |
| Características derivadas | P |
| Testes (parametrizar os ~40 do `023`, autorização, entre Unidades) | M |
| **Total** | **M**, menor que a `183` (que tinha contrato, tradução, conferência e *skill*) |

---

## 13. Riscos, dependências e decisões pendentes

### 13.1 Riscos

| Risco | Probabilidade | Efeito | Mitigação |
|---|---|---|---|
| Contexto da base vai para o Edital novo (vagas, texto, contato) | **alta** | norma errada publicada | a lista do §5.3, a `028`, homologação humana |
| Modelo vira "recomendação oficial" e é lido como aprovação jurídica | média | responsabilidade difusa | texto na tela, nenhum selo |
| Base com Regra Normativa revogada | média | cota errada | aviso desejável (§12.2), revisão na lista |
| Biblioteca vazia ou abandonada | **alta** com uma Unidade | custo sem uso | não construir antes do gatilho (§1) |
| Endurecimento de regra torna a base inaplicável | média | modelo morto | aplicabilidade no detalhe (§8.2) |

### 13.2 Decisões do usuário

| Id | Questão | Opções |
|---|---|---|
| **Q-BM-1** | Escopo dos modelos | (a) institucional, recomendado: é o único ganho real sobre o `023`; (b) só da Unidade: aí o `023` com destaque basta, e a biblioteca não se justifica |
| **Q-BM-2** | Quem cura | (a) papel novo `curador-de-modelos` no escopo institucional, recomendado; (b) estender o `administrador-institucional`, contra a segregação dele; (c) o `gestor` de qualquer Unidade, mas publicaria para todas |
| **Q-BM-3** | Modelo é Edital real escolhido (D) ou conteúdo curado (B)? | (a) D agora, e B só se o PC-BM-8 falhar, recomendado; (b) B direto, com o custo do editor |
| Q-BM-4 | Quando | (a) depois da segunda Unidade compondo, recomendado; (b) já, se a curadoria tiver valor para o Cefor sozinho |
| Q-BM-5 | Formato portátil futuro | conteúdo canônico com `elevar`, recomendado, contra um contrato `183` v2 |
| Q-BM-6 | Deslocar o cronograma | spec própria, para `023` e modelo juntos, ou nunca |

### 13.3 O que ainda pede experimentação

- **A economia real (PC-BM-8).** É a única pergunta que a leitura do código não responde.
- **Se as características derivadas descrevem bem os modelos.** Testar com a equipe: os cartões do
  W2 dizem o bastante para escolher?
- **Se aplicar entre Unidades produz alguma pendência própria da Unidade de destino.** O cabeçalho
  vem da Unidade no ato de publicar, e não do conteúdo **[V]** (`publish_edital.py:850-856`), mas os
  anexos e os textos citam a origem **[H]**.

---

## 14. Parecer

**[R] Reformular, e só depois avançar.**

- **Não é capacidade nova.** Copiar, garantir independência, excluir operação e rastrear versão já
  estão construídos, testados e usados por três origens (`023`, `043`, `183`).
- **É capacidade pequena e real.** Curadoria, versão fixada e alcance institucional. A Alternativa D
  a entrega com uma entidade de metadados no molde do `ModeloDeAviso` e um parâmetro no comando do
  `023`. Não duplica norma, não cria editor e não depende do contrato da importação.
- **A promessa mais ambiciosa do encaminhamento não cabe sem evolução de domínio.** Modelos sem
  dados de contexto, distribuídos pelo GPS à Rede Federal, dependem do Evento sem hora (A-1), de um
  editor de conteúdo e de exportação. Nenhum desses deve nascer por causa da biblioteca.
- **O momento é bom para decidir, e não necessariamente para construir.** A proximidade com a `183`
  já rendeu a conclusão que importava: **não há mecanismo redundante a evitar**. Os três pontos de
  partida e o modelo são uma função com três leitores de origem. O que falta é demanda medida: uma
  segunda Unidade, ou a decisão de que curar já vale para o Cefor.

**Evidência para iniciar o SDD:**

- **técnica, suficiente**;
- **de produto, insuficiente até Q-BM-1, Q-BM-3 e Q-BM-4**;
- **de valor, pendente do PC-BM-8**, que se mede numa prova de conceito curta antes da spec, como
  foi feito com a importação.
