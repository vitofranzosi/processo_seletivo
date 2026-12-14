# Auditoria — Importação estruturada da configuração de um Edital

*Auditoria técnica e de viabilidade de 10/12/2026, feita sobre a `main` em `7dafe92f`, depois da
`182`. Nada foi implementado, migrado nem aberto no Spec Kit, e nenhuma spec foi alterada. Os
caminhos de código são relativos a `backend/processo_seletivo/`, salvo quando começam por
`backend/`, `specs/`, `doc/` ou `.specify/`. As linhas citadas são as do commit lido.*

**A demanda.** Criar o ponto de partida da configuração de um processo seletivo a partir de um
arquivo estruturado — de preferência JSON —, produzido por qualquer origem: uma *skill* externa que
lê o PDF do edital com uma LLM escolhida pelo usuário, outro sistema, um script ou uma pessoa. O GPS
valida, mostra o diagnóstico e cria a configuração **em rascunho**. A pessoa revisa e completa nas
telas que já existem. O GPS não depende de LLM, de provedor de IA nem de serviço externo.

**Convenção.** Cada afirmação leva uma marca:

- **[V] Verificado**: lido no código ou num artefato do repositório nesta sessão, com a referência.
- **[I] Inferência**: conclusão tirada do que foi verificado, sem execução que a confirme.
- **[H] Hipótese**: plausível, mas ainda não validada — a prova de conceito do §14 existe para isso.
- **[R] Recomendação**: proposta desta auditoria. Não existe no sistema.

Os identificadores `IMP-`, `Q-IMP-` e `PC-` são desta auditoria. Não são requisitos de spec, e
nenhum deles usa os prefixos `FR-`, `SC-`, `UX-` ou `D-` que `tests/test_citacoes_de_requisito.py`
cobra.

> **Não vira escopo por estar escrito aqui.** Governança é do usuário (`CLAUDE.md`). O que segue é
> diagnóstico e proposta. Decidir se a importação será construída, em que recorte e em que ordem
> cabe ao responsável pelo produto (§17).

## Decisões do usuário, de 10/12/2026

*Tomadas sobre a primeira versão deste relatório. Onde divergem do que vem abaixo, prevalecem. A
direção arquitetural foi aprovada **para continuidade da investigação**, e não para a
implementação: o próximo passo autorizado é a prova de conceito.*

| Questão | Decisão |
|---|---|
| Q-IMP-1 — entrada | Na composição do Edital, preservando a separação entre Gestor e Elaborador. Três pontos de partida no rascunho vazio: do zero, de um Edital anterior, de um arquivo de configuração |
| Q-IMP-2 — quantidades | Validar na prova de conceito. Se a meta não for atingida, **investigar a causa** (*skill*, contrato, PDF ou tradução) antes de reduzir o escopo |
| Q-IMP-3 — formato | Contrato próprio, em JSON e JSON Schema, independente do formato canônico |
| Q-IMP-4 — armazenamento | O *hash* e os metadados operacionais necessários, sem duplicar o conteúdo normativo |
| Q-IMP-5 — importação parcial | Não, no MVP |
| Q-IMP-6 — validador | `jsonschema` |
| Q-IMP-7 — *skill* | **Recurso oficial do GPS**: mantida junto do contrato, versionada, testada com editais reais, documentada para não técnicos e baixável na interface. Núcleo independente de fornecedor, sem compromisso de suporte a cada provedor |
| Q-IMP-8 — proveniência | **Proveniência básica e pendências da extração persistentes no MVP**, consultáveis durante a elaboração. Granularidade por campo, depois |
| Q-IMP-9 — API externa | Fora do MVP |
| Q-IMP-10 — fornecedores | Núcleo agnóstico, com instruções práticas de uso |
| Q-IMP-11 — hora ausente | Testar uma convenção explícita, configurada ou confirmada pelo usuário. Não presumir que 00h00/23h59 serve para todo tipo de Evento |
| Nova — substituição | A importação fica **restrita ao rascunho vazio** no MVP. Substituição, mesclagem e atualização incremental, depois |
| Nova — barema | O barema entra **na prova de conceito**. A participação dele no MVP se decide pelo resultado |
| Nova — vínculo da confirmação | A confirmação se vincula ao **mesmo conteúdo do arquivo e à mesma revisão do rascunho** que foram conferidos, com nova validação no momento da gravação |

**Inconsistência apontada pelo usuário:** o §6.2 trata a proveniência como opcional, e o §10.3 a
torna obrigatória na `v1` para mitigar a alucinação. A prova de conceito resolve a questão no
contrato experimental.

**Priorização dos componentes, pelo usuário:**
- muito alta — Perfis e vagas, Modalidades, Cronograma, Documentos;
- alta — barema, Etapas, seções textuais;
- posterior — Classificação e corte, desempate, convocação.

---

## 1. Resumo executivo

**Resposta à questão central: sim, é viável, e mais barato do que a demanda supõe.** Mas só num
recorte menor do que "criar o processo seletivo a partir do edital". O recorte viável é *preencher o
rascunho vazio de um Edital em elaboração a partir de um arquivo*. As razões são estas:

1. **[V] O GPS já faz exatamente essa operação, a partir de outra origem.** `reaproveitar_edital`
   (`editais/application/reaproveitamento.py:281-418`, spec `023`) pega um conteúdo estruturado —
   a versão vigente de um Edital publicado —, gera identidades novas, converte os tipos e grava tudo
   no rascunho vazio do destino por meio de `replace_draft`. É uma transação só, com idempotência,
   trilha e confirmação de substituição. Um importador é o mesmo comando com outra origem: o arquivo
   em vez de `effective_version`. A frase que governa o `023` — *"um Edital anterior pode ser o ponto
   de partida de um novo Edital; nunca sua continuação"* — serve palavra por palavra a um arquivo.
2. **[V] Todas as invariantes do rascunho passam por uma porta só.** `replace_draft`
   (`editais/application/draft.py:222`) é o único escritor das coleções do rascunho. A interface
   (`interface/views.py:2729`, `_gravar_etapa`), a API (`PUT …/editais/{id}/rascunho`,
   `editais/api/views.py:10`) e o reaproveitamento passam por ele. Um importador que também passe
   não cria caminho paralelo: a recusa do arquivo é a mesma da tela.
3. **[V] O rascunho aceita configuração incompleta, e a publicação é que a cobra.** Um rascunho com
   um Perfil sem Modalidade, sem marco e com o Cronograma vazio é aceito
   (`editais/domain/perfis.py:886`, `editais/domain/cronograma.py`, `EditalDraftSerializer`). O que
   falta aparece como **Impede** ou **Aviso** em `validate_for_publication`
   (`editais/domain/validation.py:2182`), a mesma lista que o assistente de composição já exibe etapa
   a etapa e na Revisão (`interface/views.py:1143`, `_pendencias`). As três categorias que a demanda
   pede — *estruturalmente inválido*, *incompatível com o domínio* e *válido porém incompleto* — já
   existem como três camadas distintas do código (§7).
4. **[V] O valor é medido, e está onde a demanda supõe.** O estudo de esforço de 21/09 e a
   reavaliação de 26/09 contaram de ~116 campos (78/2026) a ~730 campos e ~95 "Acrescentar"
   (140/2025) por Edital. Os Perfis, o Cronograma e os Documentos são a maior parte da digitação
   (`doc/reavaliacao-pos-consolidacao-2026-09-27/anexo-A-composicao.md:24-27, 315-325`). E a
   [decisão sem carga retroativa](decisao-sem-carga-retroativa.md) registra que *"a primeira oferta
   de cada família é sempre composta do zero"*, porque o reuso exige origem publicada no GPS. **A
   importação é o que falta para essa primeira oferta.**

**O que não é viável no MVP, e por quê.** A Classificação — marco, regra de corte, método do
sorteio, desempate, reversão, forma de convocação — é a parte em que o edital em PDF é menos
explícito, a representação no GPS é mais rica e o erro é mais caro. São cerca de 13 códigos só de
`cut_rule_*`, com vocabulários fechados que o sistema *executa*. Importá-la exige do arquivo
decisões que o PDF não toma. Ela fica para a pessoa, na tela que já existe, e o Edital importado
chega à Revisão com o Impede *"Perfil sem marco"* (`profile_without_milestone`). Esse Impede é o
comportamento correto, não um defeito.

**Recomendação de arquitetura [R]:** uma *Alternativa B′*, híbrida entre a A e a B do enunciado.
Primeiro, uma conferência do arquivo sem gravar nada. Depois, a confirmação e a gravação no rascunho
pela mesma porta do reaproveitamento. A revisão do conteúdo acontece nas telas da composição, que já
mostram pendências por etapa. **Não** se recomenda uma entidade intermediária persistida
(Alternativa C) nem uma segunda interface de revisão (§11).

**Parecer [R]:** avançar para a especificação, com o MVP do §12 e **antes dela** uma prova de
conceito curta (§14), que mede o aproveitamento em 4 a 6 editais reais. A spec só se justifica se a
prova mostrar que o arquivo poupa digitação de fato, e não só a transfere para a conferência.

---

## 2. Diagnóstico da arquitetura e do domínio

### 2.1 Os agregados e a ordem em que nascem

| Ordem | Entidade | Onde | Escritor único | Permissão |
|---|---|---|---|---|
| 0 | Unidade, autoridade signatária | `unidades/models.py`, `unidades/application/autoridades.py` | tela "Unidades" (110) | Administrador institucional |
| 1 | `ProcessoSeletivo` (código institucional, título; `institution_scope`) | `processos/models.py:6` | `create_process_with_first_edital` (`processos/application/commands.py:14`) | `processo:criar` (Gestor) |
| 1 | `Edital` (número, ano, título, descrição) — o primeiro nasce com o Processo | `processos/models.py:35` | o mesmo comando; os seguintes por `add_edital` (`:84`) | `processo:criar` / `edital:criar` |
| 2 | Identificação do Edital (título, descrição) | — | `update_edital_identification` (`editais/application/identificacao.py:21`) | `edital:elaborar` (Elaborador) |
| 3 | **Rascunho**: Perfis (com Modalidades, Regra Normativa, quadro de vagas, fatos declarados, marcos, desempate), Cronograma, Etapas (com barema), Seções textuais, Documentos exigidos, método comum do sorteio | `editais/models/*.py` | **`replace_draft`** (`editais/application/draft.py:222`) | `edital:elaborar` |
| 3 | Teto de inscrições por candidato | `Edital.max_inscricoes_por_candidato` | `atualizar_teto_de_inscricoes` (`editais/application/teto.py:34`) | `edital:elaborar` |
| 3 | Requerimento de Matrícula (momento, declaração) | `Edital.requerimento_*` | `atualizar_requerimento_de_matricula` (`editais/application/requerimento.py:55`) | `edital:elaborar` |
| 3 | Regra de CPF coincidente (182) | `coincidencias/models.py` | `atualizar_regra` (`coincidencias/application/regra.py:70`) | `edital:elaborar` |
| 3 | Anexos (PDF) | `editais/models/anexos.py` | `anexar` e demais (`editais/application/anexos.py:114`) | `edital:elaborar` |
| 4 | Submissão → Revisão → Homologação → Publicação | `publicacoes/application/publish_edital.py:586, 668, 820` | comandos próprios | `edital:submeter`, `edital:homologar`, `edital:publicar` |
| 5+ | Comissão, alocações, distribuição, agenda, inscrições, avaliações, recursos, classificação, sorteio, convocação, formalização | `comissoes/`, `agendamento/`, `inscricoes/`, `avaliacoes/`, `recursos/`, `classificacao/`, `sorteios/`, `convocacao/`… | comandos próprios, sobre o Edital **publicado** ou o Processo | papéis da condução |

**[V]** As permissões por papel estão em `interface/identidade.py:31-70`. `processo:criar` é do
Gestor e `edital:elaborar` é do Elaborador: são papéis distintos.

**[I]** Isso já desloca a hipótese de UX do enunciado. Oferecer "Criar manualmente × Importar" na
criação do Processo juntaria num gesto só dois papéis que o sistema separa. O ponto de entrada
natural é o rascunho vazio do Edital (§10).

### 2.2 Ciclo de vida

**[V]** `ProcessoSeletivo.Status`: EM_ELABORACAO → ATIVO (na primeira publicação,
`publish_edital.py:971`) → ENCERRADO / CANCELADO. `Edital.Status`: EM_ELABORACAO → EM_REVISAO
(submissão, que congela um snapshot em `RevisaoEdital`) → HOMOLOGADO → PUBLICADO → ENCERRADO /
CANCELADO (`processos/models.py:7-42`). Só o Edital EM_ELABORACAO aceita `replace_draft`
(`draft.py:316`). A publicação exige segregação de funções (`publish_edital.py:852`), o *hash* do
snapshot igual ao homologado (`:858`), nova conferência no instante do ato e uma autoridade
signatária válida para a Unidade (`unidades/application/autoridades.py:26-64`).

**[I] O estado de rascunho é suficiente para a configuração parcial.** Nenhuma restrição de
banco ou de domínio do rascunho exige o que a publicação exige. As exceções são as poucas invariantes
de forma do §7.2, que qualquer arquivo bem formado satisfaz. Não é preciso estado novo.

### 2.3 Identidade e referências

- **[V] Todo objeto do rascunho tem `id` UUID escolhido por quem grava.** O serializer o exige
  (`editais/api/serializers.py:15-27`): *"Quem cria a regra escolhe o identificador dela"*. As
  referências internas são por esse `id`: linha do quadro → Modalidade, Etapa → Evento do
  Cronograma, marco → Etapas, documento → Perfil/Modalidade/Anexo, critério do barema → documento.
- **[V] Esses identificadores são globais.** Repetir o UUID de outro Edital é recusado com
  `identifier_belongs_to_another_edital` (`draft.py:136-171`). O reaproveitamento sempre gera
  identidades novas (`editais/domain/reaproveitamento.py:41`, `mapa_de_identidades`) e reescreve as
  referências por `remapear` (`:92`), que falha alto diante de referência que não conhece.
- **[V] Há identidades derivadas.** A linha geral do quadro é `uuid5` do Perfil
  (`editais/domain/perfis.py:317-327`) e a seção é `uuid5(edital, key)`
  (`editais/domain/secoes.py:206-210`). O arquivo não deve declará-las.
- **[V] As únicas referências a cadastros preexistentes no rascunho são a Unidade, implícita no
  `institution_scope` do ator, e os Anexos.** Modalidades e Regras Normativas **não** apontam para
  um catálogo institucional: são declaradas por Perfil, com fundamento, versão e percentual em
  texto (`editais/models/perfis.py:118-131, 384-396`). A autoridade signatária só entra na
  publicação, como contexto do ato, e não no conteúdo.

**[I] Consequência central para o contrato:** um arquivo importável **não precisa resolver nenhuma
referência externa**, a não ser a Unidade, que o ator já fixa. Basta resolver as referências
internas ao próprio arquivo, por identificadores locais que o importador troca por UUIDs novos —
exatamente o que o `023` faz. A demanda temia a "resolução de referências a cadastros
preexistentes" como o problema difícil. No recorte do rascunho, ela não existe.

### 2.4 Regras de negócio que atravessam o rascunho

**[V]** Três propriedades de `replace_draft` determinam o desenho do importador:

1. **Substituição integral.** Ele apaga e recria as cinco coleções (`draft.py:352-363, 477, 502,
   569, 583`): *o que não vem é apagado*. É a classe de perda que o próprio comando nomeia várias
   vezes (`draft.py:612-621`), e a razão de o reuso exigir `rascunho_vazio`
   (`reaproveitamento.py:72-96`) ou a confirmação explícita `substituindo`.
2. **Derivação antes de validar.** A linha geral do quadro é materializada (`derivar_linha_geral`,
   `draft.py:252-255`) e os zeros à esquerda do concurso saem (`:259-260`). O importador não precisa
   produzir a linha geral.
3. **Concorrência otimista.** `expected_revision` com `compare_and_swap` (`draft.py:320, 617`), sob
   `select_for_update`. A importação herda isso de graça.

**[V] A Constituição tem duas cláusulas que se aplicam diretamente.** O Princípio II exige *"uma
única fonte autoritativa"* para o conteúdo normativo (`.specify/memory/constitution.md:128-132`): o
arquivo importado não pode ficar guardado como segunda fonte do que o rascunho diz. O Princípio IV
exige que o que o sistema *"inferir, derivar ou materializar"* em nome do operador apareça, antes do
ato irreversível, com o resultado e a origem (`:200-205`). A Revisão já cumpre isso para os valores
derivados e para os gestos em lote (`interface/origens.py:1-21`). Um valor importado é desse tipo.

### 2.5 O que existe e o que não existe

| Capacidade | Situação |
|---|---|
| Reaproveitar Edital publicado como ponto de partida (`023`) | **[V] existe**, com tela (`interface/views.py:2113`, `reaproveitar.html`, `reaproveitar_confirmar.html`) |
| Duplicar Perfil dentro do Edital (`043`) | **[V] existe** (`editais/domain/duplicacao.py:30`) |
| API JSON de gravação do rascunho | **[V] existe**, só `PUT`, sem `GET` (`editais/api/urls.py`) |
| Contrato OpenAPI do rascunho | **[V] existe e está defasado**: `EditalDraftRequest` (`specs/001-processo-seletivo-editais/contracts/openapi.yaml:608-616`) não tem `documentRequirements` nem `drawMethod`, que o serializer aceita (`editais/api/serializers.py:391-396`). O teste de conformidade valida respostas e rotas, não a completude do corpo de entrada |
| Versão do formato canônico com escada de elevação | **[V] existe**: `SCHEMA_VERSION = 26` (`shared/canonical.py:193`), `elevar` sobe de 4 a 26 (`publicacoes/domain/elevacao.py:231, 322`) |
| Exportação da configuração em JSON | **[V] não existe**. `edital_snapshot` (`publish_edital.py:182`) monta o conteúdo canônico, mas nenhuma tela o oferece para baixar |
| Importação de arquivo de configuração | **[V] não existe** |
| `jsonschema` | **[V]** só como dependência de desenvolvimento (`backend/pyproject.toml:34`), usado no teste de contrato |
| LLM no GPS | **[V]** só no piloto do assistente do Edital (`071`/`074`/`170`), atrás do grupo opcional `assistente` (`backend/pyproject.toml:41-43`), que produção não instala. Nada da importação deve tocá-lo |

---

## 3. Inventário dos componentes

Os nomes são os do GPS. "Coleção" é a chave no payload do rascunho
(`EditalDraftSerializer`, `editais/api/serializers.py:378`).

| # | Componente da demanda | Entidade no GPS | Escritor | Fase em que vive |
|---|---|---|---|---|
| C1 | Identificação e informações gerais | `ProcessoSeletivo` + `Edital` (número, ano, título, descrição) | `create_process_with_first_edital`, `update_edital_identification` | criação |
| C2 | Editais e documentos associados | `AnexoEdital` + `ArtefatoAnexo` (PDF ≤ 5 MiB, `config/settings/base.py:490`) | `anexos.anexar` | rascunho |
| C3 | Vagas e quantitativos | `PerfilVaga` (`immediateVacancies`, `reserveType`, `locality`, `duties`, `workload`, `compensation`, `requirements`) + `LinhaDoQuadroDeVagas` | `replace_draft` · `profiles` | rascunho |
| C4 | Modalidades e reservas | `ModalidadeConcorrencia` + `RegraNormativa` (fundamento, versão, percentual) + `generalCompetitionModalityId` | `replace_draft` · `profiles[].competitionModalities` | rascunho |
| C5 | Requisitos de participação | `PerfilVaga.requirements` (lista de linhas de texto) e `FatoDeclarado` (data ou inteiro) | `replace_draft` | rascunho |
| C6 | Formulários e campos de inscrição | **[V] não há formulário configurável.** A inscrição coleta o fixo, mais as Modalidades, os fatos declarados e os documentos | — | — |
| C7 | Documentos e comprovantes | `DocumentoExigido` (chave, nome, instruções, obrigatório, Perfil/Modalidade/código, momento, condição, aproveitamento, finalidade de identificação) | `replace_draft` · `documentRequirements` | rascunho |
| C8 | Cronograma e marcos | `Cronograma` + `EventoCronograma` (tipo, descrição, início, fim, período de inscrição, local, exibição no PDF) | `replace_draft` · `schedule` | rascunho |
| C9 | Etapas | `EtapaAvaliacao` (nome, ordem, peso, eliminatória, classificatória, nota mínima e máxima, forma, rótulos, Evento, alcance, efeitos, deliberação, vídeo) | `replace_draft` · `stages` | rascunho |
| C10 | Baremas, critérios e pontuações | `CriterioAvaliacao` (146) | `replace_draft` · `stages[].criteria` | rascunho |
| C11 | Classificação, aprovação e eliminação | `MarcoClassificatorio` (produção da ordem, operação, normalização, arredondamento, corte, janela recursal, sorteio) + efeitos da Etapa | `replace_draft` · `profiles[].classificationMilestones` | rascunho |
| C12 | Desempate | `CriterioDesempate` (ordem, tipo, parâmetros, ausência) | idem | rascunho |
| C13 | Recursos | `appealWindow` do marco (norma) + `recursos/` (operação) | idem / operação | rascunho / pós-publicação |
| C14 | Convocações | `callForm` do Perfil, `vacancyReversion`, documentos `AT_CALL` (norma) + `convocacao/` (operação) | idem / operação | rascunho / pós-publicação |
| C15 | Procedimentos complementares | Requerimento de Matrícula, verificação da autodeclaração, regra de CPF coincidente, agenda | comandos próprios | rascunho / pós-publicação |
| C16 | Bancas, atribuições e responsáveis | `MembroComissao` (do Processo), `AlocacaoEtapa`, distribuição, `BancaDaAgenda` | `comissoes/`, `agendamento/` | operação |
| C17 | Publicação | autoridade signatária, `Publicacao`, `VersaoConsolidada` | `publish_edital` | publicação |
| C18 | Texto normativo do edital | `SecaoEdital`: 22 seções do catálogo da `069`, das quais 17 são textuais e 5 geradas (`editais/domain/secoes.py:133-160`) | `replace_draft` · `sections` (`{key, content}`) | rascunho |
| C19 | Limite de inscrições | `Edital.max_inscricoes_por_candidato` | `atualizar_teto_de_inscricoes` | rascunho |
| C20 | Sorteio (método comum) | `Edital.metodo_de_sorteio_comum` | `replace_draft` · `drawMethod` | rascunho |

---

## 4. Matriz de viabilidade

A presença no edital vem das avaliações de capacidade (`doc/avaliacao-de-capacidade-editais-*`), da
reavaliação de 26/09 e da leitura dos PDFs do §10.2.

Classes: **D** importável diretamente · **R** com resolução de referências (internas ao arquivo) ·
**P** parcialmente, com complementação · **H** dependente de decisão humana · **N** não recomendado
para a importação inicial · **X** não suportado pelo GPS.

Complexidade relativa: **P** pequena · **M** média · **G** grande.

| Componente | Entidade no GPS | Presença no edital | Viabilidade | Dependências | Reaproveitamento | Risco de importação errada | Complexidade | Recomendação |
|---|---|---|---|---|---|---|---|---|
| C1 Identificação | `Edital` número/ano/título/descrição | sempre, no cabeçalho | **D** | nenhuma; o número e o ano já são dados na criação | `update_edital_identification` | baixo; o conflito de número é recusado com 409 | P | **MVP**, como *conferência*: o arquivo traz e a tela mostra a divergência; ele não sobrescreve o número |
| C3 Perfis e vagas | `PerfilVaga` | sempre; tabela quando há vários polos | **D/P** | nenhuma | `replace_draft` + `validate_profiles` | médio: vagas trocadas entre polos passam pela forma e só a conferência humana pega | M | **MVP**. É o maior custo medido (~530 interações no 140/2025) |
| C4 Modalidades e reserva | `ModalidadeConcorrencia`, `RegraNormativa`, quadro | nos cursos, em tabela de quantidades por polo (28 e 57/2026, pela Resolução CS 10/2017); também em seleção de bolsista (173/2025), mas por **ordem ordinal de chamada**, que não cabe em quadro + percentual | **R/P** | quadro → Modalidade, por referência local | idem; `derivar_linha_geral` | **alto**: percentual, arredondamento e soma do quadro são norma. A conferência barra as somas que não fecham (`vacancy_*`), mas não o fundamento errado | M | **MVP**, com Modalidade, Regra Normativa e quadro. **Sem** `generalCompetitionModalityId` e sem reversão, que ficam para a tela |
| C5 Requisitos | `requirements`, `FatoDeclarado` | sempre, em prosa | **D** (texto) / **H** (fatos) | fato → critério de desempate | idem | baixo para o texto; médio para os fatos, que são operáveis | P | **MVP** só o texto, uma linha por item. Fatos na fase 2 |
| C6 Formulário de inscrição | — | sempre | **X** | — | — | — | — | Fora: o GPS não tem formulário configurável |
| C7 Documentos | `DocumentoExigido` | sempre, em lista | **R/P** | Perfil/Modalidade por referência local; Anexo-modelo | `validate_document_requirements` | **alto nos condicionais**: "só para homens", "para servidores", "indígena" dentro da PPI não se escrevem como Perfil × Modalidade (§10.2); importá-los como obrigatórios ou facultativos inverte o sentido | M | **MVP**: chave, nome, instruções, obrigatoriedade, momento, Perfil ou código de Modalidade. **Documento com condição que o GPS não representa vai para `pendencias`**, não para um "facultativo". Condição (`requiredWhen`), aproveitamento e finalidade na fase 2 |
| C8 Cronograma | `EventoCronograma` | sempre, em tabela (em 12 de 15 editais é o Anexo I, `secoes.py:108-110`) | **D/P** | Etapa → Evento | `validate_schedule` | médio: **a hora não vem no edital** (§10.2); ano trocado na fonte; linha que junta dois eventos; período de inscrição ambíguo é Impede. O tipo é texto livre, sem risco | P | **MVP**, com a política de hora da Q-IMP-11. Nunca presumir hora em silêncio |
| C9 Etapas | `EtapaAvaliacao` | frequente nos editais de pontuação; ausente nos de sorteio | **R/P** | Evento por referência local | `validate_stages` | médio: eliminatória × classificatória, peso, nota mínima | M | **MVP** só a forma básica (nome, ordem, eliminatória, classificatória, peso, notas, Evento). Alcance, efeitos, deliberação e vídeo na fase 2 |
| C10 Barema | `CriterioAvaliacao` | frequente nas pós e nos de bolsista, em tabela | **R/P** | critério → documento | `validate_stages` (barema × documentos) | médio: "pontos por unidade" × "pontuação máxima" | M | **Fase 2**. Alto valor nos editais de títulos |
| C11 Classificação | `MarcoClassificatorio` + corte + sorteio | em prosa, distribuída por várias seções | **H** | Etapas, Modalidades, fatos, sorteio | o domínio inteiro | **alto**: vocabulários fechados que o sistema executa (corte, sorteio); um erro muda quem é convocado | G | **Não recomendado** para a importação inicial. A tela da Classificação já tem o "aplicar a todos" (`051`) |
| C12 Desempate | `CriterioDesempate` | quase sempre, em lista | **H** | Etapa ou fato | idem | alto: a ordem **é** a norma | M | **Fase 3**, junto com a C11 |
| C13 Recursos | `appealWindow` + operação | sempre, em prosa | **P** (prazo) / **X** (operação) | marco | idem | médio | P | O prazo vai com a C11. A operação não se importa |
| C14 Convocação | `callForm`, reversão, `AT_CALL` | sempre, em prosa | **H** | marco que corta | idem | alto | M | Os documentos `AT_CALL` podem ir na fase 2; a forma e a reversão ficam na tela |
| C15 Procedimentos | Requerimento, verificação, CPF, agenda | variável | **H** | Eventos, documentos | comandos próprios | médio | M | Fora do MVP. O Requerimento pode entrar na fase 2 (dois campos) |
| C16 Bancas | `MembroComissao`, alocações | raramente nominal | **N** | pessoas e acessos | — | **inaceitável**: criaria pessoa ou concederia papel | — | **Nunca**. A demanda o proíbe, e o sistema também |
| C17 Publicação | autoridade, ato | o signatário está no PDF | **N** | cadastro de autoridades | — | alto | — | Nunca. O signatário é escolhido no ato |
| C18 Texto (seções) | `SecaoEdital` | sempre, é o corpo do edital | **R/P** | o capítulo precisa casar com uma das 17 chaves textuais | `_validar_secoes` (`draft.py:173`) | médio: o texto é norma publicada; caractere sem grafia na fonte do PDF é Impede (`caractere_sem_grafia`) | P | **MVP**, opcional por seção; o capítulo que não casa vai para revisão, não para uma chave escolhida à força |
| C19 Teto | `max_inscricoes_por_candidato` | às vezes ("uma inscrição por candidato") | **D** | nenhuma | `teto_declarado` | baixo | P | **MVP** opcional |
| C20 Sorteio comum | `metodo_de_sorteio_comum` | nos de sorteio, em prosa | **H** | a C11 | `validate_common_draw_method` | alto | M | Com a C11 |
| C2 Anexos | `AnexoEdital` (PDF) | comum (requerimento, modelos) | **P** | bytes de PDF | `anexos.anexar`, `shared/arquivos.aceitar` | baixo | M | **Fase 2**, como arquivos à parte. Nunca embutidos no JSON |

**[I] Leitura.** Somando os custos unitários da reavaliação de 26/09 — Perfil, Modalidade, Evento,
Documento —, as linhas classificadas como MVP cobrem a maior parte das interações de **digitação**
de um Edital de cursos, e quase toda a de um de bolsistas. A Classificação é o maior custo
restante, mas a `051` (aplicar a todos) e a `043` (duplicar Perfil com marcos) já o reduzem na tela.
O número exato é o que a prova de conceito mede (§14).

---

## 5. Mecanismos existentes e o quanto se reaproveitam

| Mecanismo | Onde | Reaproveitamento pelo importador |
|---|---|---|
| `replace_draft` | `editais/application/draft.py:222` | **integral**: é a porta da gravação. Valida Perfis, Cronograma, Etapas, Documentos e seções; recusa identidade alheia; deriva a linha geral; avança a revisão; grava `ALTERAR_RASCUNHO` com `area` |
| `reaproveitar_edital` | `editais/application/reaproveitamento.py:281` | **molde do comando novo**: trava, chave de idempotência antes das precondições mutáveis (FR-017a do `023`), `rascunho_vazio` + `substituindo`, teto e Requerimento pelas regras dos comandos deles, uma transação, um evento de trilha com a origem em `reason` |
| `mapa_de_identidades`, `remapear`, `converter_valores` | `editais/domain/reaproveitamento.py:41, 92, 285` | **integral ou quase**: o arquivo usa identificadores locais, e o importador os troca por UUIDs novos. `converter_valores` resolve o `TypeError` de datas e decimais em texto (comentário em `:26-32`) |
| `rascunho_vazio`, `o_que_sera_descartado` | `reaproveitamento.py:72, 197` | **integral**: a mesma precondição e a mesma tela de confirmação |
| `validate_for_publication` | `editais/domain/validation.py:2182` | **integral**, sobre o snapshot do rascunho gravado. Ela aceita um dicionário, mas montá-lo exige o banco (`edital_snapshot`) — ver §11 |
| `_pendencias`, `_destino`, `mensagem_legivel` | `interface/views.py:1143, 1004, 1082` | **integral**: a lista "O que falta para submeter" com o link para a etapa |
| `origens.py` (origem do valor na Revisão, lida da trilha enquanto o valor não mudar) | `interface/origens.py:1-21, 144-240` | **padrão** para a proveniência (fase 2): "veio do arquivo X" enquanto o valor for o importado |
| Tela do reaproveitamento | `reaproveitar.html`, `reaproveitar_confirmar.html`, banner em `compor_base.html:81-111` | **molde da UX**: "o que vem junto / o que não vem", a confirmação da substituição e o aviso permanente de origem |
| Upload com limite e conferência do conteúdo | `shared/arquivos.aceitar`, `anexos.py:58-75`; `EnvioAcimaDoLimiteMiddleware` (`interface/erros.py:109`) | **padrão**: limite por *setting*, conteúdo conferido sem confiar no tipo declarado, 413 amigável |
| Idempotência | `shared/idempotency.py` (`reserve`, `finish`) | **integral**: a mesma chave com outro arquivo dá `idempotency_conflict`; a repetição devolve o mesmo Edital |
| Trilha | `auditoria.application.record_event` | **integral**: operação nova, com o *hash* do arquivo e a versão do contrato em `reason` |
| Autorização e escopo | `require_permission`; `Edital.objects…get(institution_scope=…)` | **integral**: 404 indistinguível fora do escopo |
| `complete_draft`, `marco_minimo`, `levar_a_publicacao` | `backend/tests/fixtures/edital.py:101`, `tests/fixtures/publicacao.py:51` | **testes**: rascunho mínimo publicável como referência. Atenção à armadilha de `levar_a_publicacao` sem `draft=`, que regrava o mínimo |
| Contrato OpenAPI e `jsonschema` | `specs/001…/openapi.yaml`, `backend/tests/contract/test_openapi_conformance.py` | **parcial**: o `jsonschema` é só de `dev`; para validar em produção ele precisa ir para as dependências de execução (Q-IMP-6) |

**[I] Limitações encontradas.**

- **Nenhuma regra relevante está presa à interface.** As que a tela aplica antes de chamar o
  comando — por exemplo `_vazios` e `_excedidos` (`views.py:651, 664`) — repetem limites de campo
  que o comando também cobra. **Não há refatoração necessária para o MVP.**
- **O dicionário de entrada é o do *payload*, com chaves em camelCase e tipos Python.** O importador
  precisa entregá-lo com `datetime` e `Decimal`, e não com texto. `converter_valores` já faz isso
  para o formato canônico.
- **O contrato OpenAPI do rascunho está defasado** (§2.5). Se a importação reusasse o formato da
  API como contrato externo, herdaria essa defasagem. É um argumento para um contrato próprio,
  testado contra o importador (§6).

---

## 6. Proposta conceitual do contrato de interoperabilidade

### 6.1 Três opções de formato

| Opção | O que é | A favor | Contra |
|---|---|---|---|
| **F1** — o payload do `PUT /rascunho` | o formato interno de entrada | zero tradução | UUIDs obrigatórios; chaves e semântica internas (`reserveLimit` que não se digita, `callForm`, `cutRule` em JSON livre); muda a cada spec (26 versões canônicas em três meses); o OpenAPI já diverge |
| **F2** — o snapshot canônico (`schemaVersion`) | o que `edital_snapshot` produz | tem versão e escada de elevação (`elevar`); a exportação sairia de graça; o pipeline do `023` já o consome | é o formato **publicado**, com todos os campos exigidos (`PERFIL_PUBLICADO`, `validation.py:108`); expõe a persistência normativa inteira; a LLM teria de produzir vocabulários fechados que não estão no PDF |
| **F3** — um contrato próprio, pequeno e versionado | o "o que o edital diz", com referências locais | estável; independente da persistência; cabe numa *skill*; representa o "ausente / desconhecido / não se aplica" e a proveniência | exige um tradutor (o único código novo de verdade) e testes que mantenham o tradutor e o contrato juntos |

**[R] F3.** O tradutor é pequeno: produz o payload do rascunho, o mesmo que `payload_do_conteudo`
entrega ao `replace_draft`. A exportação no mesmo contrato (§12.4) é a tradução inversa, sobre o
conteúdo canônico.

### 6.2 Princípios do contrato

1. **Representa a intenção do edital, não as tabelas.** "Perfil", "Modalidade", "Evento",
   "Documento", "Etapa", "Seção" são vocabulário do domínio, e cada objeto mapeia para um único
   objeto do rascunho.
2. **Referências locais, nunca UUIDs.** Todo objeto referenciável tem `ref` (texto livre, único no
   arquivo). O importador gera os UUIDs. O arquivo não consegue apontar para conteúdo de outro
   Edital, e a recusa `identifier_belongs_to_another_edital` deixa de ser alcançável.
3. **Três estados para a ausência**, por objeto `{"estado": …}` nos campos em que a diferença
   importa, e não por `null`:
   - `"ausente"` — o edital não diz. O campo fica vazio no rascunho e vira pendência se a publicação
     o exigir.
   - `"incerto"` — o edital diz algo que o produtor não conseguiu estruturar. Vai para a lista de
     revisão com o trecho de origem, e o campo fica vazio.
   - `"nao_se_aplica"` — o edital diz que não há (ex.: "não haverá cadastro de reserva").
   Isso segue a regra que o próprio domínio já pratica: *"ausência é declarada, nunca inferida"*
   (`TiebreakerSerializer`, `editais/api/serializers.py:56-62`), e *"silêncio não é negativa"*
   (`appealWindow`, `:92-95`).
4. **Vocabulários fechados como enumerações do contrato.** `reserva` ∈ {`nenhum`, `limitado`,
   `ilimitado`}; `momento` ∈ {`inscricao`, `convocacao`}; `secao` ∈ as 17 chaves textuais do
   catálogo. O tradutor converte para os valores internos (`NONE`/`LIMITED`/`UNLIMITED`,
   `AT_ENROLLMENT`/`AT_CALL`). Um valor fora da lista é **erro estrutural**, e não um palpite.
5. **Data e hora separadas, e a hora pode faltar.** O domínio exige instante com fuso
   (`editais/domain/cronograma.py:25`), e a Constituição exige instantes sem dependência do fuso do
   servidor (`.specify/memory/constitution.md:146-148`). Mas os editais reais **não dão a hora**
   (§10.2). Inventá-la é o defeito que o estudo de 21/09 já viu: o PDF imprimiu "às 00h" para hora
   que o edital nunca disse. O contrato aceita, portanto, `{"data": "2027-02-01", "hora": {"estado":
   "ausente"}}`. Quem decide a hora é a política da Q-IMP-11, e o diagnóstico mostra cada hora que o
   GPS completou, como manda o Princípio IV.
6. **Nenhuma expressão executável.** Nada de fórmula, regex ou *template*. Regras condicionais que o
   GPS não representa vão para `pendencias` como texto, nunca para um campo que o sistema executaria.
7. **Proveniência por objeto, opcional e não normativa** (`origem: {pagina, item, trecho}`). Serve à
   conferência e **não é gravada no rascunho**. No MVP ela aparece só no diagnóstico. Na fase 2 pode
   ir para a trilha, no padrão de `origens.py`.
8. **Versão explícita** (`"contrato": "gps.edital.configuracao/1"`). Versão maior nova = quebra; as
   menores só acrescentam campos opcionais. O importador aceita uma janela de versões maiores e
   recusa as outras com uma mensagem que diz qual versão ele espera. O contrato fica **desacoplado**
   de `SCHEMA_VERSION`: uma versão canônica nova só muda o contrato se mudar o que se importa.
9. **Campo desconhecido = erro estrutural**, como o `EditalDraftSerializer` já faz
   (`serializers.py:397-405`): *"Aceitar e descartar em silêncio faria parecer que o conteúdo foi
   guardado."* A extensão legítima vai em `extensoes`, que é ignorada e listada no diagnóstico.

### 6.3 Exemplo conceitual (não é o contrato definitivo)

Inspirado num edital de curso de aperfeiçoamento com dois polos e reserva de vagas, com datas
futuras, como manda a decisão sem carga retroativa.

```json
{
  "contrato": "gps.edital.configuracao/1",
  "produzido_por": { "ferramenta": "skill-edital-gps", "versao": "0.3.0", "em": "2027-01-10T14:02:00-03:00" },
  "fonte": { "arquivo": "edital-12-2027.pdf", "sha256": "9f2c…", "paginas": 18 },

  "identificacao": {
    "numero": "12", "ano": 2027,
    "titulo": "Processo seletivo para o curso de aperfeiçoamento em Educação Inclusiva",
    "descricao": { "estado": "ausente" },
    "origem": { "pagina": 1, "item": "preâmbulo" }
  },

  "limite_de_inscricoes_por_candidato": { "valor": 1, "origem": { "pagina": 3, "item": "3.7" } },

  "perfis": [
    {
      "ref": "polo-vitoria",
      "codigo": "VIT",
      "nome": "Polo Vitória",
      "localidade": "Vitória/ES",
      "vagas_imediatas": 40,
      "cadastro_de_reserva": { "estado": "nao_se_aplica" },
      "requisitos": ["Ser professor da rede pública de ensino.", "Possuir graduação concluída."],
      "carga_horaria": "180 horas",
      "modalidades": [
        { "ref": "vit-ac", "codigo": "AC", "nome": "Ampla concorrência" },
        { "ref": "vit-ppi", "codigo": "PPI", "nome": "Pretos, pardos e indígenas",
          "regra_normativa": { "fundamento": "Resolução CS nº 10/2017", "versao": "10/2017", "percentual": "25.0000" } },
        { "ref": "vit-pcd", "codigo": "PcD", "nome": "Pessoa com deficiência",
          "regra_normativa": { "fundamento": "Resolução CS nº 10/2017", "versao": "10/2017", "percentual": "5.0000" } }
      ],
      "quadro_de_vagas": [
        { "modalidade": "vit-ppi", "vagas": 10 },
        { "modalidade": "vit-pcd", "vagas": 2 }
      ],
      "origem": { "pagina": 4, "item": "Quadro 1", "trecho": "Polo Vitória … 40 vagas" }
    }
  ],

  "cronograma": [
    { "ref": "insc", "tipo": "INSCRICAO", "descricao": "Período de inscrições",
      "inicio": "2027-02-01T09:00:00-03:00", "fim": "2027-02-15T23:59:00-03:00",
      "periodo_de_inscricao": true, "local": "Sistema de inscrições", "origem": { "pagina": 17, "item": "Anexo I" } },
    { "ref": "anal", "tipo": "AVALIACAO", "descricao": "Análise curricular",
      "inicio": { "data": "2027-02-20", "hora": { "estado": "ausente" } },
      "fim": { "data": "2027-02-27", "hora": { "estado": "ausente" } },
      "origem": { "pagina": 17, "item": "Anexo I, linha 4" } }
  ],

  "etapas": [
    { "ref": "e1", "nome": "Análise curricular", "ordem": 1, "eliminatoria": false, "classificatoria": true,
      "peso": "1", "nota_maxima": "100", "evento": "anal", "origem": { "pagina": 8, "item": "7.1" } }
  ],

  "documentos": [
    { "ref": "d-rg", "chave": "identidade", "nome": "Documento de identidade com foto",
      "obrigatorio": true, "momento": "inscricao" },
    { "ref": "d-ppi", "chave": "autodeclaracao-ppi", "nome": "Autodeclaração étnico-racial",
      "obrigatorio": true, "momento": "inscricao", "codigo_da_modalidade": "PPI" }
  ],

  "secoes": [
    { "chave": "apresentacao", "texto": "O Centro de Referência em Formação …", "origem": { "pagina": 1, "item": "1" } },
    { "chave": "recursos", "texto": "Caberá recurso contra o resultado preliminar …", "origem": { "pagina": 12, "item": "10" } }
  ],

  "pendencias": [
    { "assunto": "classificacao", "texto": "O desempate usa idade e tempo de docência; o edital não define o tempo de docência.",
      "origem": { "pagina": 9, "item": "8.4" } },
    { "assunto": "secao", "texto": "O capítulo 'Da bolsa' não corresponde a nenhuma seção do catálogo.",
      "origem": { "pagina": 11, "item": "9" } }
  ]
}
```

**[R]** O que o exemplo deliberadamente não tem: marco, corte, sorteio, desempate, reversão, forma
de convocação, Requerimento, regra de CPF, anexos, `generalCompetitionModalityId`. Tudo isso fica
para a pessoa, nas telas. O que o edital disser sobre esses temas vai para `pendencias` como texto,
para ser lido, e não como estrutura a ser executada.

**[I]** Duas regras do domínio aparecem no exemplo e precisam constar do contrato, porque são
armadilhas para um produtor externo:

- **o número do cadastro de reserva limitado não se digita** (`perfis.py:198-209`, `162`): o
  contrato aceita `limitado` sem número, e o número vem do corte;
- **a linha geral do quadro só é derivada quando o Perfil não tem lista reservada**
  (`derivar_linha_geral`, `editais/domain/perfis.py:357-405`). Com reserva, a quantidade da ampla
  concorrência **é declarada**: o contrato precisa trazê-la. *(Corrigido em 10/12, na prova de
  conceito: a primeira versão deste parágrafo dizia que a linha geral nunca se declara.)*

---

## 7. Validação e tratamento de inconsistências

### 7.1 Quatro camadas, e quem responde por cada uma

| Camada | Pergunta | Onde mora | Resultado para quem importa |
|---|---|---|---|
| **1. Estrutural** | é um JSON do contrato, na versão aceita, com os tipos e as referências locais resolvidas? | **[R] novo**: JSON Schema do contrato + conferência das `ref` | **arquivo inválido**: recusa inteira, lista de erros com o caminho no arquivo; nada é gravado |
| **2. Tradução** | os valores cabem nos vocabulários e nos limites do GPS (código ≤ 100, nome ≤ 255, decimal com 4 casas…)? | **[R] novo**: o tradutor | **arquivo inválido**, com a mesma lista |
| **3. Invariantes do rascunho** | o domínio aceita gravar? | **[V] existente**: `validate_profiles`, `validate_schedule`, `validate_stages`, `validate_document_requirements`, `_validar_secoes` (`draft.py:261-299`) | **incompatível com o domínio**: `DomainError` 422 com `campo` e `identidade`, que o importador traduz de volta para a `ref` do arquivo |
| **4. Completude para publicar** | o que falta para submeter? | **[V] existente**: `validate_for_publication` (`validation.py:2182`); ~115 códigos, entre 122 impeditivos e 27 avisos por ponto de chamada | **válido porém incompleto**: Impede e Aviso, na lista que o assistente já mostra. **Não impede a importação** |

**[I]** A distinção pedida — arquivo inválido × incompatível × incompleto — cai exatamente nas
camadas 1+2, 3 e 4. A camada 4 é a razão de o MVP ser barato: **o GPS já sabe dizer o que falta**,
em português, com o link para a etapa.

### 7.2 O que é recusado na importação e o que só vira pendência

**[V] Recusado na gravação** (camada 3; o arquivo inteiro volta):

- nenhum Perfil;
- código de Perfil repetido;
- vagas negativas;
- número digitado no cadastro de reserva limitado;
- código de Modalidade repetido no Perfil;
- percentual fora da faixa;
- Regra Normativa sem fundamento ou sem versão;
- linha do quadro apontando Modalidade inexistente;
- Evento com fim antes do início, ou sem fuso;
- Etapa com Evento que não está no arquivo;
- nota mínima maior que a máxima;
- documento com chave repetida, ou com Perfil ou Modalidade inexistente;
- seção fora do catálogo.

**[V] Aceito na gravação e cobrado só depois** (camada 4; pendência visível):

- Perfil sem marco (`profile_without_milestone`, Impede);
- Perfil sem regra de corte;
- Cronograma vazio (`schedule_required`);
- soma do quadro que não fecha (`vacancy_*`);
- período de inscrição ambíguo ou encerrado;
- denominação divergente para o mesmo código de Modalidade (`modality_code_name_divergent`);
- caractere sem grafia na fonte do PDF (`caractere_sem_grafia`);
- Evento no passado e ano divergente (Avisos);
- seção universal vazia (Aviso).

**[R] Três pontos de atenção do desenho:**

1. **Recusa inteira, não parcial, nas camadas 1 a 3.** Importar "o que deu" e descartar o resto em
   silêncio repetiria o defeito que o `EditalDraftSerializer` nomeia. Se um Perfil não passa, a
   pessoa corrige o arquivo ou o remove. Uma opção de "importar sem este item" é tentação de
   fase 2, e só se o diagnóstico disser claramente o que ficou de fora.
2. **Traduzir as recusas para o arquivo.** `DomainError` traz `campo` e `identidade` (UUID). O
   importador conhece o mapa `ref → UUID`, e devolve "Perfil `polo-vitoria`, campo
   `vagas_imediatas`". É o mesmo cuidado de `mensagem_legivel` (`views.py:1082`).
3. **As pendências do arquivo** (`pendencias`, `estado: incerto`) **não são findings do GPS.** Elas
   aparecem no diagnóstico da importação e na tela de confirmação, separadas das do domínio, com o
   rótulo de origem. Misturá-las faria um palpite de LLM parecer recusa do sistema.

---

## 8. Persistência e segurança

### 8.1 Materialização

**[R]** Um comando `importar_configuracao(*, actor, edital_id, expected_revision, arquivo,
idempotency_key, correlation_id, substituindo=False)`, irmão de `reaproveitar_edital`, com a mesma
ordem:

1. `require_permission(actor, "edital:elaborar")`;
2. o Edital no escopo, `select_for_update`, senão 404;
3. a reserva da chave de idempotência **antes** das precondições mutáveis, com o *hash* canônico do
   arquivo no payload. O mesmo arquivo reenviado devolve o mesmo Edital, e outro arquivo com a mesma
   chave dá `idempotency_conflict`;
4. o Processo aceita mudanças, o Edital está EM_ELABORACAO, a revisão é a esperada, e o rascunho
   está vazio ou `substituindo`;
5. camadas 1 e 2 (§7). Elas podem rodar antes da trava, porque não leem o banco;
6. o teto pela regra de `teto_declarado`, como o reuso faz;
7. `replace_draft(…, area="Importação de arquivo de configuração")`;
8. `record_event(operation="IMPORTAR_CONFIGURACAO", reason=<sha256 do arquivo + versão do contrato>)`.

Uma transação só (`command_context`). Qualquer recusa desfaz tudo. Não há rollback manual a
escrever, e não há estado parcial possível.

**[I] O "reenvio acidental" já tem duas proteções.** A chave de idempotência cobre o clique duplo.
`rascunho_vazio` cobre o reenvio depois de a primeira importação ter dado certo: a segunda tentativa
pede a confirmação explícita de substituição, com a lista do que se perde (`o_que_sera_descartado`).
Não é preciso detecção de duplicidade por conteúdo entre Editais distintos. Importar o mesmo
arquivo em dois Editais é legítimo, pela mesma razão que reaproveitar a mesma origem duas vezes é.

### 8.2 O que a importação não faz, e o que garante isso

| Proibição da demanda | Garantia |
|---|---|
| Publicar automaticamente | **[V]** o comando só escreve em Edital EM_ELABORACAO, e a publicação exige três atos de pessoas distintas (`publish_edital.py:852`) |
| Disparar comunicações | **[V]** `replace_draft` não toca `avisos/` nem correio. O aviso só nasce de ato publicado (`066`) |
| Criar usuários ou conceder permissões | **[V]** o contrato não tem campo de pessoa nem de papel. Comissão e alocação são de outros módulos (C16) |
| Alterar cadastros institucionais | **[V]** nenhuma referência a Unidade ou autoridade no conteúdo. A Unidade é a do ator |
| Executar instruções do arquivo | **[R]** nenhum campo executável (§6.2, princípio 6). O texto entra como texto: o PDF o compõe por fonte embutida, e a tela o escapa pelo *template* do Django |
| Contornar regras | **[V]** a gravação é a do `replace_draft`; a publicação continua com as ~115 conferências |

### 8.3 Entrada não confiável

**[R]**

- **Tamanho.** Um limite próprio por *setting*, no padrão de `EDITAL_ANEXOS_LIMITE_BYTES`. A ordem de
  grandeza é **1 MiB**: o 140/2025, o maior medido, tem ~730 campos, o que dá algumas dezenas de KiB
  de JSON com texto.
- **Forma.** Limites de profundidade, de itens por coleção (ex.: 200 Perfis, 100 Modalidades por
  Perfil, 500 Eventos) e de tamanho de texto por seção. O *parser* padrão do Python não tem limite de
  profundidade útil contra JSON aninhado de propósito, então a profundidade deve ser medida, ou o
  arquivo recusado acima do tamanho.
- **Conteúdo.** Recusar caracteres de controle fora de `\n` e `\t`; conferir `\r\n` nos
  `requirements`, que o serializer já recusa (`RegexField(r"^[^\r\n]*$")`). O texto das seções passa
  pela mesma conferência de grafia que a publicação faz (`caractere_sem_grafia`), mas como Aviso
  antecipado.
- **Tipo do arquivo.** Conferir o conteúdo, e não a extensão nem o `Content-Type`, como
  `shared/arquivos.aceitar` já faz para PDF.
- **O arquivo não é guardado.** Basta o *hash* na trilha. Guardar os bytes criaria um segundo
  registro do conteúdo normativo, contra o Princípio II. Se a equipe quiser o arquivo para auditoria,
  ele é artefato da operação, e não do Edital (Q-IMP-4).

---

## 9. Experiência do usuário

### 9.1 Ponto de entrada

**[V]** Hoje, um rascunho vazio mostra, no passo Identificação, o cartão "Partir de um Edital
anterior" (`compor_identificacao.html:9-16`, condição `pode_reaproveitar`, `views.py:2104`).

**[R]** A importação entra **no mesmo lugar e com a mesma condição**, como uma segunda forma de
partir de algo pronto: *"Partir de um arquivo de configuração"*. Duas razões:

- **Papel.** Quem compõe é o Elaborador (`edital:elaborar`). A criação do Processo é do Gestor
  (`processo:criar`), em formulário de seis campos (`processo_criar.html:11-93`). Pôr a importação
  ali obrigaria o Gestor a ter as duas permissões ou a escolher por outro papel.
- **Os dados de criação continuam humanos.** Código institucional, número e ano do Edital são
  identidade com unicidade (`uq_processo_scope_institutional_code`, `uq_edital_scope_number_year`).
  O arquivo os traz para **conferência**: se o arquivo diz 12/2027 e o Edital é 13/2027, o
  diagnóstico avisa, e quem decide é a pessoa.

**[I]** A hipótese "Criar manualmente × Importar" da demanda pode existir como *texto* na criação
do Processo ("depois de criar, você poderá importar a configuração"), sem mudar o comando de
criação. Q-IMP-1 pergunta se isso basta.

### 9.2 O fluxo

**[R]** Três telas, todas moldadas nas do reaproveitamento:

1. **Escolher o arquivo.** Um `input type=file` e um parágrafo com o link para a orientação de como
   obter o arquivo (§9.4). O formulário é *multipart*, como `compor_anexos.html:158-175`. **Sem
   script inline** (CSP, `shared/politica_de_conteudo.py:39-51`).
2. **Conferência do arquivo**, depois de um POST que **não grava** nada (§11, B′). A tela mostra:
   - **o que vem junto**, em contagens e listas curtas: "3 Perfis (VIT, SER, CAC), 9 Modalidades,
     12 Eventos, 1 Etapa, 14 Documentos, 6 Seções";
   - **o que não vem**: "a Classificação, os Anexos, o Requerimento… complete nas etapas";
   - os **erros**, quando há: o arquivo não pode ser importado, e a lista diz o que corrigir nele,
     por `ref` e pela página do edital, se a proveniência veio;
   - os **avisos do arquivo**: as `pendencias` e os campos `incerto`, com o trecho de origem;
   - a **divergência de identificação** (número, ano, título);
   - quando o rascunho não está vazio, o aviso de substituição com `o_que_sera_descartado`;
   - os botões "Voltar" e "Importar para o rascunho".
3. **Depois de importar**, o redirecionamento para `compor/identificacao?salvo=importacao`, com um
   banner permanente como o do reaproveitamento (`compor_base.html:81-111`): *"Este Edital foi
   iniciado a partir do arquivo edital-12-2027.pdf.json, em 10/01/2027. Confira cada etapa."* O
   *stepper* e as pendências por etapa (`_progresso`, `_pendencias_da_etapa`) passam a funcionar
   sozinhos.

### 9.3 Revisão das informações importadas

**[V]** Cada etapa já lista as pendências dela (`views.py:1235`), e a Revisão tem "O que falta para
submeter", com "Ir para <etapa>" (`compor_revisao.html:17-20`, `_pendencia.html:5-13`).

**[R]** Não construir revisão paralela. As pendências **do arquivo** (os `incerto` e as
`pendencias`), que o GPS não sabe recalcular, ficam disponíveis enquanto o Edital estiver em
elaboração. No MVP, só na tela de conferência e num texto que o banner do passo 3 oferece para
copiar. Na fase 2, na trilha, como o "gesto" de `origens.py`.

**[I]** A proveniência por campo na Revisão ("importado da p. 4, Quadro 1") é o recurso de maior
valor de conferência, mas pede guardar o mapa `UUID → origem` na trilha do evento de importação.
Pelo padrão da FR-935 que `origens.py` segue, a origem só vale enquanto o valor atual for o
importado. É trabalho de fase 2, e não pede entidade nova.

### 9.4 Orientação para obter o arquivo

**[R]** Uma página estática da ajuda da gestão, com:

- o que o arquivo é ("a configuração inicial; você revisa tudo");
- o link para o contrato (o JSON Schema servido como estático);
- dois exemplos;
- a *skill* para baixar (§10).

A página **não** recomenda fornecedor de IA, e deixa claro que o arquivo pode ser escrito à mão.

---

## 10. Viabilidade da skill externa

### 10.1 A distribuição

**[R]** Uma pasta versionada no repositório, junto do contrato, por exemplo
`backend/processo_seletivo/importacao/contrato/v1/`, com:

- `schema.json` — o JSON Schema (Draft 2020-12, o mesmo do teste de contrato);
- `exemplos/*.json` — exemplos válidos, e alguns inválidos com a recusa esperada;
- `instrucoes.md` — o **núcleo independente de fornecedor**: os conceitos do GPS (Perfil, Modalidade,
  linha geral derivada, cadastro de reserva sem número, as 17 seções textuais), as regras de não inventar, de
  marcar `incerto` e `ausente`, de citar a página, de não estruturar a Classificação, e de não
  escrever fuso presumido;
- `embalagens/` — o que é específico de cada plataforma (o `SKILL.md` de uma, as instruções de
  sistema de outra), gerado a partir do núcleo.

**[R] Os testes da suíte amarram os quatro:** todo exemplo valida contra o schema; todo exemplo
válido passa pelo tradutor e pelo `replace_draft` num banco de teste; todo inválido é recusado com o
código esperado. É o que impede a deriva que já aconteceu entre o OpenAPI e o serializer (§2.5).

**[R] A *skill* deve conferir a própria saída contra o schema** antes de entregar o arquivo, quando a
plataforma permitir executar código. Isso é conveniência. A validação que conta é a do GPS.

### 10.2 O que os editais reais permitem esperar

**[V]** Os PDFs da amostra **não estão no repositório**: ficam com a equipe, com os nomes de origem.
Nesta auditoria foram extraídos por `pdftotext -layout` e lidos sete. As contagens abaixo são da
leitura; a coluna "importável" é estimativa **[I]**.

| Edital | Páginas | Texto extraível | Perfis e vagas | Reserva | Barema | Desempate |
|---|---:|---|---|---|---|---|
| 76/2026, chamada pública, cadastro de reserva | 7 | sim | 5 polos, todos "CR" | não | não | não |
| 77/2026, vagas remanescentes FIC | 9 | sim | 1 Perfil, 39 vagas | só ampla | não | não |
| 28/2026, pós EaD | 23 | sim | 7 polos × 40 | AC 28 / PcD 2 / PPI 10 por polo, em tabela | não | não |
| 57/2026, unificado de aperfeiçoamento | 23 | sim | 2 cursos × 80 | AC 56 / PcD 4 / PPI 20, em tabela | não | não |
| 14/2026, orientador de TFC | 17 | sim (exportado do Google Docs, com `U+200B`) | 7 códigos, 1 vaga cada | 3 "Grupos" com prioridade em cascata, que não são cota | títulos + entrevista | sim |
| 173/2025, designer educacional | 18 | sim | 1 Perfil, cadastro de reserva | AC / PPIQ / PcD por ordem ordinal de chamada (30 posições) | títulos | sim |
| 73/2026, assistente pedagógico | 27 | **não**: impresso como imagem, 27 caracteres extraídos | — | — | — | — |

**O que a leitura mostra:**

- **O Cronograma é sempre tabela** (5 a 18 linhas), mas a posição varia: corpo, Anexo I ou
  Anexo II. **As datas não têm hora.** A única hora explícita é a do sorteio ("às 10h"). O tipo do
  Evento nunca é declarado. Isso não bloqueia: o `type` é texto livre que *"nada o valida"*
  (`editais/models/cronograma.py:33-35`), e só o período de inscrição precisa ser marcado. Há
  linhas que juntam dois eventos ("Resultado Final e Homologação das Matrículas").
- **As fontes têm erros.**
  - **Ano trocado nas datas:** o 28/2026 tem "07/04/2025 a 06/05/2026", e o 173/2025 tem
    "31/12/2026 a 13/01/2026".
  - **Contagem que não fecha:** o 76/2026 anuncia 6 polos, e a tabela tem 5.
  - **Referência cruzada inexistente:** o 28 e o 57 citam um "item 9.13" que não existe.

  O GPS pega parte disso sozinho: o fim antes do início é recusado na gravação, o ano divergente é
  um Aviso (`schedule_event_year_mismatch`) e a referência cruzada também (`cross_reference_*`). A
  contagem de polos, só a pessoa pega.
- **As quantidades de vagas e de reserva vêm em tabela, e batem com os percentuais** (10/40, 2/40,
  20/80, 4/80). A Lei 12.711 não aparece em nenhum dos seis editais do escopo: os cursos usam a
  Resolução CS 10/2017, e o 173/2025 usa a Lei 15.142/2025. **Quadro e percentual são o que mais se
  presta à importação**, com uma exceção que não cabe no GPS: a ordem ordinal de chamada do 173.
- **O barema é tabela e casa bem com o critério da `146`.** No 14/2026, os itens têm pontuação
  máxima e pontos por unidade ("5 pontos por certificado", "1 ponto por mês"). As faixas qualitativas
  da entrevista ("Fracos / Bons / Ótimos") não têm onde morar.
- **Os documentos vêm em lista com letras, e as condições são o problema.** O alistamento militar
  "para todos" vale, na verdade, só para homens; há itens "para servidores do Ifes" ou "conforme a
  vaga"; e indígena é subgrupo da PPI, sem Modalidade própria. Nada disso se escreve como Perfil ×
  Modalidade. O estudo de 21/09 publicou nove documentos condicionais como "(facultativo)" pela
  mesma razão.
- **Os requisitos são prosa com lógica** ("graduação E experiência OU especialização"). Entram como
  texto, uma linha por item, sem estrutura.
- **O "retificado" do nome do arquivo** é o texto consolidado. O PDF não marca o que mudou.
- **O catálogo de seções absorve os editais de cursos quase por inteiro** (7 de 7 capítulos no 76;
  11 de 11 no 77; 14 a 15 de 14 a 15 no 28 e no 57). Os de bolsista deixam capítulos sem chave ("Da
  mobilidade entre perfis", "Vinculação à UAB"). **[I]** Não há chave textual para a prosa do
  capítulo de vagas — reversão, concorrência concomitante —, porque a seção `perfis` é gerada.

**[I] Leitura para a importação.** Identificação, Cronograma, quadro de vagas e barema são tabela, e
portanto os mais extraíveis. Documentos condicionais, regras de reserva e reversão, lógica de
requisitos e citações legais em texto livre continuam manuais. Coincidem com os pontos em que o
estudo de 21/09 viu sentido perdido ou invertido. Um em cada sete PDFs precisa de OCR, que fica fora
do GPS.

### 10.3 Limitações da extração

**[I]**, a confirmar na prova de conceito:

| Limitação | Efeito no arquivo | Mitigação |
|---|---|---|
| Edital longo (pós, unificado) | omissão de Perfis do fim do quadro | a *skill* declara a contagem esperada ("o Quadro 1 tem 16 linhas"); o diagnóstico compara a contagem com o arquivo |
| PDF digitalizado | texto ausente | fora do escopo do GPS; a *skill* recusa ou exige OCR, e o arquivo diz `fonte.ocr: true` |
| Tabela quebrada entre páginas | linha duplicada ou perdida | o mesmo controle de contagem; código de Perfil repetido é recusado pelo domínio |
| Anexos | o cronograma costuma estar no Anexo I | instrução explícita na *skill* |
| Retificação | o PDF "retificado" da amostra é o texto consolidado, sem marcar o que mudou | **a *skill* parte do texto consolidado**; se receber só o original e um ato de retificação, declara em `pendencias` |
| Hora ausente no Cronograma | a hora de quase todo Evento falta | a política da Q-IMP-11, sempre visível no diagnóstico |
| Erro na própria fonte (ano trocado, contagem que não fecha) | o arquivo reproduz o erro fielmente | parte é recusada ou avisada pelo domínio (§10.2); o resto, só a conferência humana pega |
| Lógica nos requisitos ("E", "OU") | estrutura que o GPS não tem | texto, uma linha por item |
| Referência cruzada ("conforme item 4.2") | texto de seção que cita numeração que o GPS renumera | a publicação já tem os Avisos `cross_reference_*`; aparecem como pendência |
| Regra condicional | "quando não houver inscritos PcD, a vaga…" | vai para `pendencias`, como texto. É reversão (C14), que não se importa |
| Contradição interna | dois números de vagas | a *skill* não escolhe: marca `incerto` com os dois trechos |
| Alucinação | Perfil, percentual ou data inventados | **o maior risco, e o GPS não o detecta pela forma.** Mitigação: proveniência obrigatória por objeto na `v1`, e a conferência humana com o PDF ao lado |

**[I] A *skill* não é fonte normativa.** O que ela produz é tão confiável quanto a digitação de uma
pessoa apressada: precisa ser conferido. O ganho é o tempo de digitação, não o de conferência.

---

## 11. Alternativas arquiteturais

| Critério | **A** — importação direta | **B** — prévia não persistida | **C** — sessão de importação persistida | **B′** — conferência sem gravar + gravação no rascunho (recomendada) |
|---|---|---|---|---|
| O que é | valida e grava no rascunho em um POST | processa, mostra o conteúdo inteiro numa prévia e só grava na confirmação | uma entidade `SessaoDeImportacao` guarda o arquivo e o diagnóstico até a confirmação | POST 1 valida (camadas 1 e 2) e mostra um resumo; POST 2 grava (camadas 3 e 4) |
| Complexidade | baixa | **alta**: a prévia do conteúdo inteiro é uma segunda tela de leitura do Edital, ou uma renderização da Revisão sobre dados não gravados | alta | baixa a média |
| Reaproveitamento | máximo | médio; `_pendencias` e `revisao.blocos` leem o banco | baixo | máximo |
| Impacto no domínio | nenhum | nenhum | entidade nova, migração, limpeza, retenção | nenhum |
| Segurança e integridade | boa; o risco é a substituição, coberta por `rascunho_vazio` | boa | o arquivo guardado vira segunda fonte do conteúdo normativo (Princípio II); dado de quem não confirmou | boa |
| UX | a pessoa não vê nada antes; um arquivo errado ocupa o rascunho | a melhor *em tese*; na prática, duas revisões do mesmo conteúdo | revisão retomável, que ninguém pediu | vê o resumo, os erros e o que não vem; revisa o detalhe onde já revisaria |
| Manutenção | baixa | **alta**: cada campo novo do Edital precisa aparecer em duas telas | alta | baixa |
| Adequação ao MVP | boa | ruim | ruim | **a melhor** |

**[I] Por que não a B pura.** O GPS já tem a leitura completa do rascunho (`revisao.blocos`,
`interface/revisao.py:1296`) e as pendências, mas as duas leem do banco (`edital_snapshot`). Uma
prévia completa sem gravar exigiria montar o snapshot em memória, ou duplicar a Revisão. O próprio
`023` não tem prévia do conteúdo: mostra o resumo da origem e grava.

**[H] Variante a testar na prova de conceito.** Para mostrar já na conferência os Impede e Avisos da
camada 4, sem gravar, dá para executar a importação **dentro de um *savepoint* revertido**: gravar
por `replace_draft`, chamar `_pendencias(edital, snapshot=edital_snapshot(edital))` e desfazer a
transação. É código existente, sem entidade nova. Os riscos: o `select_for_update` segura a trava
enquanto a conferência roda; `record_event` e a reserva de idempotência precisam estar dentro do que
se desfaz; e efeito fora do banco não pode existir. Pela leitura, nenhum ocorre em `replace_draft`
(`draft.py:650` registra só um `on_commit` vazio). Se a prova confirmar, a B′ ganha a melhor parte
da B a custo de A.

**[R] B′, com a variante do *savepoint* condicionada à prova de conceito.**

---

## 12. Delimitação do MVP

### 12.1 Escopo recomendado para o MVP

**[R]**

- **O contrato `gps.edital.configuracao/1`** com: identificação (para conferência), limite de
  inscrições, Perfis (código, nome, descrição, localidade, vagas imediatas, tipo de cadastro de
  reserva, requisitos, atribuições, carga horária, remuneração), Modalidades com Regra Normativa,
  quadro de vagas reservadas, Cronograma, Etapas na forma básica, Documentos exigidos na forma
  básica, seções textuais, `pendencias` e proveniência.
- **O comando `importar_configuracao`**, no molde do `023` (§8.1), só para Edital EM_ELABORACAO, com
  rascunho vazio ou substituição confirmada.
- **As duas telas** da B′ e o banner de origem.
- **A pasta do contrato** com schema, exemplos, instruções e uma embalagem de *skill* de referência.
  O GPS não executa a *skill*.
- **Testes**: contrato × exemplos × tradutor × `replace_draft`; recusas por camada; idempotência;
  substituição; autorização e escopo (§14).

### 12.2 Segunda fase

- barema (C10);
- alcance, efeitos e deliberação das Etapas;
- documentos com condição, aproveitamento e finalidade de identificação;
- fatos declarados (C5);
- Requerimento de Matrícula;
- anexos como arquivos que acompanham o JSON, num ZIP ou em envios separados;
- proveniência por campo na Revisão, pelo padrão de `origens.py`.

### 12.3 Possibilidades futuras

- a Classificação (C11, C12, C20), quando houver evidência de que a *skill* acerta o corte e o
  desempate. Mesmo então, só como proposta revisada pela tela de Classificação;
- a **exportação** da configuração no mesmo contrato, a partir do conteúdo vigente — útil para levar
  um Edital de uma Unidade a outra, ou para testes. O reuso dentro do GPS já faz isso sem arquivo,
  então a exportação não é requisito do MVP;
- a API (`POST …/importacoes`) para outros sistemas, que é o mesmo comando atrás de outro canal.

### 12.4 Fora da proposta

- comissão, avaliadores, agenda, inscrições, candidatos, resultados — qualquer coisa
  pós-publicação;
- a autoridade signatária e a Publicação;
- carga de Edital histórico (vetada pela [decisão sem carga retroativa](decisao-sem-carga-retroativa.md));
- importar **para** um Edital publicado, ou gerar Retificação a partir de arquivo. A Retificação
  tem comando, mutabilidade e conferência próprios (`publicacoes/application/retificacoes.py`), e
  outra natureza: é ato público;
- extrair PDF dentro do GPS, ou qualquer dependência de IA.

---

## 13. Esforço relativo por componente

Estimativa relativa em pontos, onde 1 equivale a um incremento pequeno de spec da casa. **[I]**

| Peça | Pontos | Observação |
|---|---:|---|
| Contrato v1 (schema, exemplos, instruções) | 3 | o maior custo é decidir o vocabulário e escrever as instruções da *skill* |
| Tradutor contrato → payload, com mapa de `ref` | 3 | Perfis e Modalidades concentram o trabalho; reaproveita `converter_valores` |
| Comando `importar_configuracao` | 2 | cópia estrutural do `reaproveitar_edital` |
| Tradução das recusas para `ref` | 1 | |
| Telas (escolher, conferir, banner) | 3 | moldadas no `023`; CSP e guardiões de folha (`classe-no-template-exige-regra-na-folha`) |
| Variante do *savepoint* (se a prova aprovar) | 1 | |
| Testes de contrato, de camada e de segurança | 3 | |
| *Skill* de referência e embalagem | 2 | fora do GPS, mas no repositório |
| **MVP** | **~16–18** | da ordem de duas a três specs médias da casa |
| Fase 2 (barema, Etapas completas, documentos completos, Requerimento) | +6 | |
| Fase 2 (proveniência por campo) | +4 | |
| Fase 2 (anexos) | +3 | |
| Classificação | +10 ou mais | a parte de maior risco e menor evidência |

---

## 14. Estratégia de testes e prova de conceito

### 14.1 Prova de conceito, antes da spec

**[R]** O objetivo é responder a uma pergunta só: *o arquivo poupa trabalho de verdade, depois de
descontada a conferência?*

- **PC-1 — Escopo.** Um script fora da aplicação, sem tela e sem migração, que lê um JSON no formato
  do §6.3, traduz e chama `replace_draft` num banco de demonstração, em Edital EM_ELABORACAO.
  Depois, `_pendencias` é aberto no *runserver* local e o resultado é medido na tela. Em paralelo, a
  *skill* de referência é rodada sobre os PDFs.
- **PC-2 — Amostra.** De 4 a 6 editais da amostra, de complexidades diferentes:
  - um de bolsista simples (sem cotas);
  - um técnico por sorteio (69/2026 ou 76/2026);
  - uma pós com barema (28/2026 ou 35/2026);
  - um unificado com muitos Perfis e polos (57/2026 ou 58/2026);
  - um de vagas remanescentes (77/2026 ou 78/2026).
  Com datas transpostas para o futuro.
- **PC-3 — Indicadores.** Por edital, contra a mesma configuração composta à mão por quem conhece o
  sistema:
  - **cobertura**: campos do MVP presentes no arquivo ÷ campos do MVP presentes no edital;
  - **exatidão**: campos importados corretamente ÷ campos importados;
  - **alucinação**: objetos sem correspondente no PDF;
  - **correções**: quantas edições a pessoa fez depois de importar;
  - **tempo**: importar + conferir + corrigir, contra o tempo de compor à mão, nas etapas do MVP;
  - **natureza dos erros**: forma (camada 3) × conteúdo (só a pessoa pega).
- **PC-4 — Critérios de sucesso** (para decisão do produto; os números são propostas):
  - exatidão ≥ 95% nos campos numéricos (vagas, percentuais, datas);
  - zero alucinação não marcada;
  - tempo total ≤ 50% do manual nas etapas do MVP, em pelo menos três dos editais.
  Se a exatidão numérica falhar, a recomendação passa a ser importar **só o texto e as listas**
  (Perfis sem números, Documentos, seções), e não as quantidades.
- **PC-5 — A variante do *savepoint*** (§11): confirmar que reverter a importação não deixa rastro
  (trilha, idempotência, linhas) e não segura trava além do POST.

### 14.2 Testes da implementação

**[R]**, no padrão da suíte, contra PostgreSQL:

- contrato: todo exemplo válido passa pelo schema, pelo tradutor e por `replace_draft`; todo
  inválido é recusado com o código esperado; o schema e o tradutor não divergem (um guardião que
  compara as propriedades do schema com as que o tradutor lê, como `test_forma_publicada.py` faz com
  o OpenAPI);
- camadas: um caso por classe de recusa estrutural, de tradução e de domínio, com a mensagem
  traduzida para a `ref`;
- incompleto: o arquivo mínimo (um Perfil) grava, e `_pendencias` lista `profile_without_milestone`
  e `schedule_required`;
- persistência: falha no meio (ex.: documento inválido no fim) não deixa Perfil gravado;
  idempotência (mesma chave e arquivo devolve o mesmo Edital; mesma chave e outro arquivo dá 409);
  rascunho não vazio sem confirmação dá `draft_not_empty`;
- concorrência: revisão obsoleta dá 412; importação simultânea no mesmo Edital é serializada pela
  trava (caso transacional);
- autorização: sem `edital:elaborar` dá 404 na tela e 403 no comando, como no reuso; Edital de outra
  Unidade dá 404 indistinguível; Edital EM_REVISAO dá 409;
- segurança: arquivo acima do limite dá 413; profundidade excessiva, caractere de controle, campo
  desconhecido e versão do contrato fora da janela são recusados;
- compatibilidade: um arquivo `v1` continua importando depois de uma versão canônica nova. Esse é o
  teste que cobra o desacoplamento do §6.2;
- fluxo: o importado publica depois de completado na tela (marco, corte, signatário), com
  `levar_a_publicacao(draft=…)` e a armadilha já registrada em mente;
- inventário de negativas: toda `Http404` nova entra no inventário da `033`.

---

## 15. Evolução incremental

**[R]**

1. **Prova de conceito** (§14.1), sem código na aplicação. Saída: os números do PC-3 e a decisão
   Q-IMP-2.
2. **Incremento 1 — contrato e comando.** Schema `v1`, tradutor, `importar_configuracao`, testes. O
   canal é um comando de gestão (`manage.py importar_configuracao --edital … arquivo.json`) para a
   equipe usar já. **Nenhuma tela.**
3. **Incremento 2 — telas** da B′, o banner e a página de orientação.
4. **Incremento 3 — *skill* de referência** publicada a partir da pasta do contrato, e medição com a
   equipe num Edital real futuro.
5. **Fase 2**, priorizada pelo que a medição do incremento 3 mostrar.

---

## 16. Dependências, riscos e limitações

| Id | Risco ou limitação | Prob. | Impacto | Mitigação |
|---|---|---|---|---|
| IMP-1 | Alucinação ou troca de números passa pela forma e chega ao rascunho | alta | alto; corrigível até a publicação, depois só por Retificação | proveniência obrigatória; conferência com o PDF ao lado; o Impede da Classificação força a pessoa a passar pelos Perfis |
| IMP-2 | A conferência humana fica mais leve porque "veio pronto" | média | alto | o banner permanente; a Revisão inalterada; segregação de funções na publicação |
| IMP-3 | Contrato e domínio divergem com o tempo (26 versões canônicas em três meses) | alta | médio | contrato pequeno e desacoplado; os testes do §14.2 |
| IMP-4 | A semântica de "omitido = apagado" do `replace_draft` atinge o importado | baixa | alto | só rascunho vazio ou substituição confirmada; o comando sempre envia as cinco coleções |
| IMP-5 | O arquivo guardado vira segunda fonte normativa | baixa | alto (Princípio II) | guardar só o *hash* |
| IMP-6 | `jsonschema` sai de `dev` para a execução | certa | baixo | é uma biblioteca pura e já usada nos testes (Q-IMP-6) |
| IMP-7 | O mapeamento de capítulos para as 17 seções textuais é ambíguo | alta | baixo | `pendencias` em vez de forçar a chave |
| IMP-8 | A pessoa espera um edital "pronto para publicar" | alta | médio (frustração) | a tela diz "o que não vem" antes de importar |
| IMP-9 | Edital de família nova com conceito que o GPS não representa | média | médio | `pendencias`; registro como achado, e não como escopo (`CLAUDE.md`) |
| IMP-10 | Dados pessoais no texto do edital (nomes de comissão) | baixa | baixo | o contrato não tem campo de pessoa; o texto das seções é o mesmo que se publicaria |

**Dependências.** Nenhuma externa ao repositório. A *skill* depende de a pessoa ter uma LLM
própria, e isso fica fora do GPS por desenho.

---

## 17. Questões para decidir antes da spec

| Id | Questão | Opções | Recomendação desta auditoria |
|---|---|---|---|
| Q-IMP-1 | Onde a importação entra | (a) no rascunho vazio, junto do "Partir de um Edital anterior"; (b) na criação do Processo; (c) as duas | **(a)**; (b) só como texto que aponta para (a) |
| Q-IMP-2 | O MVP importa quantidades (vagas, percentuais) ou só texto e listas | (a) tudo do §12.1; (b) só o texto | decidir **depois** da prova de conceito |
| Q-IMP-3 | Formato do contrato | F1, F2 ou F3 (§6.1) | **F3** |
| Q-IMP-4 | Guardar o arquivo importado | (a) só o *hash*; (b) o arquivo, como artefato da operação, com retenção | **(a)** |
| Q-IMP-5 | Importação parcial ("importar sem os itens recusados") | sim / não | **não** no MVP |
| Q-IMP-6 | `jsonschema` em produção ou validação estrutural escrita à mão | | **`jsonschema`**: o schema é o contrato, e escrever o validador à mão duplicaria a fonte |
| Q-IMP-7 | A *skill* é produto do Cefor (mantida, distribuída e documentada) ou exemplo de referência | | **referência**, versionada com o contrato, sem promessa de suporte por fornecedor |
| Q-IMP-8 | Proveniência por campo na Revisão já no MVP | sim / fase 2 | **fase 2** |
| Q-IMP-9 | Canal da API para outros sistemas | MVP / futuro | **futuro**; o comando de gestão cobre a equipe |
| Q-IMP-10 | A orientação ao usuário nomeia ferramentas de IA | sim / não | **não**: "qualquer ferramenta, ou à mão" |
| Q-IMP-11 | Evento cuja hora o edital não diz | (a) recusar o Evento; (b) importar com uma convenção institucional explícita — início às 00h00 e fim às 23h59 —, listada no diagnóstico como "completado pelo GPS"; (c) não importar o Evento e listá-lo como pendência | **(b)**, se a equipe confirmar que a convenção é a que ela já usa; senão **(c)**. A (a) recusaria quase todo edital real |

---

## 18. Parecer

**[R] Avançar para a especificação, condicionada à prova de conceito do §14.1.**

**É possível transformar um edital em um ponto de partida estruturado para a configuração no GPS,
preservando as invariantes, a arquitetura e a independência tecnológica?** Sim. A arquitetura já
tem o caminho, e ele já foi pago uma vez pelo `023`: conteúdo estruturado → identidades novas →
`replace_draft` → rascunho com pendências visíveis. O importador acrescenta um contrato, um tradutor
e duas telas. Não acrescenta entidade, estado, migração, dependência de IA nem segunda porta para as
regras.

**A redução de esforço é significativa?** Provavelmente sim nas etapas que mais custam em
digitação — Perfis, Modalidades, Cronograma, Documentos e texto —, que são as que o MVP cobre. Não
está demonstrado, e por isso a prova de conceito vem antes da spec. A redução real é o tempo de
digitar menos o tempo de conferir, e o tempo de conferir cresce com a desconfiança no arquivo. Se a
*skill* errar números com frequência, o MVP deve encolher para texto e listas (Q-IMP-2), e mesmo
assim valeria a pena.

**O que esta auditoria recomenda não fazer:**

- importar a Classificação na primeira versão;
- prometer um edital "pronto para publicar";
- guardar o arquivo como registro do Edital;
- construir uma segunda tela de revisão;
- pôr a importação na criação do Processo.
