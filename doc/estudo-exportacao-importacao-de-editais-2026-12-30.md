# Estudo de viabilidade — exportar e importar Editais entre instalações do GPS

**Data:** 30/12/2026 · **Árvore estudada:** `main` em `e0510967c` · **Natureza:** estudo, prova de conceito e
protótipo. Nada do produto foi alterado, nenhuma spec foi aberta, nenhum PR.

Material de apoio em [`estudo-exportacao-importacao-de-editais-2026-12-30/`](estudo-exportacao-importacao-de-editais-2026-12-30/LEIA-ME.md):
o protótipo navegável (`prototipo/index.html`) e a prova de conceito (`poc/`).

---

## Resumo

**A ideia é viável e pequena, porque o GPS já tem quase tudo.** Reaproveitar um Edital anterior, partir
de um modelo da instituição e partir de um modelo do GPS já são a mesma operação por dentro: ler o
*conteúdo canônico* de um Edital, trocar todas as identidades por novas e gravar no rascunho pela única
porta que existe. Os modelos do GPS já são, hoje, arquivos com esse conteúdo, lidos do código. Exportar e
importar é dar a essa mesma operação uma quarta origem: um arquivo que a pessoa baixa numa instalação e
envia na outra.

**A prova de conceito confirmou.** Dois bancos, duas Unidades, duas autoridades. Um Edital composto,
publicado e retificado no primeiro foi exportado para um arquivo de 20 kB e importado no segundo em 0,06 s.
Os dois conteúdos publicados ficaram iguais em tudo, salvo o que as regras já escritas mandam não levar.
Nenhuma das 133 identidades da origem chegou ao destino. O certame inteiro, conduzido pelos comandos nos
dois Editais com as mesmas pessoas e decisões, deu o mesmo resultado pessoa a pessoa na seleção por
títulos. No sorteio a ordem é outra, por desenho: o ensaio não prevê o sorteio real.

**O que falta construir é pouco:** a tela de exportar, a leitura do arquivo, a origem dos bytes dos
anexos e uma regra de compatibilidade (recusar arquivo de versão mais nova). Sem migration, sem tabela,
sem papel novo.

**Recomendação: implementar, na versão mínima, numa spec só.** E cortar cinco partes da ideia original:
exportar em qualquer situação, levar agenda e equipe, tela de associação de referências institucionais,
assistente próprio de revisão e ligação com a biblioteca. Os motivos estão na seção 12. Há sete decisões
que dependem de você, na seção 11.

**O limite que precisa ficar claro:** o arquivo garante que a *configuração* publicada em produção é a que
foi ensaiada. Não garante que o *ambiente* é igual. Hoje a homologação e a produção diferem em chaves que
mudam o comportamento do mesmo Edital (seção 4, risco R-1).

---

## 1. Diagnóstico da arquitetura atual

### 1.1 O conteúdo canônico é a representação comum que a pergunta procura

Todo Edital publicado tem o seu conteúdo inteiro num JSON versionado, o *conteúdo canônico*, guardado em
`VersaoConsolidada.content` (`backend/processo_seletivo/publicacoes/models_retificacao.py:8`). Quem o monta
é `edital_snapshot` (`publicacoes/application/publish_edital.py:185`), que também funciona sobre um
rascunho: é o que a prévia do PDF, a Revisão e a reprogramação já usam.

Três propriedades dele resolvem, de saída, três itens da seção 5 do pedido:

| Pergunta do pedido | O que já existe |
|---|---|
| Compatibilidade entre versões do GPS | `schemaVersion` (hoje 34, em `shared/canonical.py:232`) e a escada `elevar` (`publicacoes/domain/elevacao.py:364`), que converte conteúdo antigo para a forma vigente sem inventar nada. É o que permite retificar um Edital publicado antes de uma atualização. |
| Integridade | `canonical_sha256` e `content_hash`: o resumo do conteúdo de cada versão publicada já é gravado. |
| Independência dos identificadores do banco | O conteúdo não tem chave de banco nenhuma além de UUIDs próprios, e a cópia os troca todos (1.2). |

O conteúdo **não tem** identificador de Unidade, de autoridade nem de pessoa. A Unidade vem do escopo de
quem age; a autoridade entra por parâmetro no ato de publicar e fica na `Publicacao`
(`publicacoes/application/contexto_do_ato.py:83`). É por isso que não há "referência institucional" a
remapear.

### 1.2 A cópia com identidades novas já é uma só, e já recebe conteúdo sem banco

`copiar_conteudo` (`editais/application/reaproveitamento.py:312`) é o núcleo. Recebe um conteúdo já
elevado e:

1. calcula o mapa origem → destino das identidades (`mapa_de_identidades`, `editais/domain/reaproveitamento.py:44`) — Perfis, Modalidades, regras, fatos, linhas do quadro, marcos, critérios, Eventos, Etapas, critérios do barema, documentos, anexos e grupos;
2. troca cada identidade e cada referência, **falhando alto** se alguma escapar (`remapear`, linha 100);
3. retira o que não deve ir: identificação, situação dos Eventos, extração do sorteio (`payload_do_conteudo`, linha 415);
4. grava por `replace_draft`, onde moram as regras do rascunho.

Quem o chama hoje:

| Origem | Spec | De onde vem o conteúdo |
|---|---|---|
| Edital anterior | 023 | versão vigente do Edital de origem, no mesmo banco |
| Modelo da instituição | 188 | versão fixada pelo modelo (`ModeloDeEdital.versao`), no mesmo banco |
| Modelo do GPS | 201 | **arquivo JSON do código** (`editais/referencia/modelos/<chave>/v<N>.json`) |

A 201 já partiu `copiar_versao` em `copiar_conteudo` justamente para aceitar conteúdo que não vem de uma
`VersaoConsolidada`. O arquivo de um modelo do GPS é, na prática, uma exportação: o roteiro
`backend/scripts/gerar_modelo_de_referencia.py --exportar` grava o `edital_snapshot` de um rascunho em
JSON. Só que é roteiro de desenvolvimento, e o arquivo entra por PR.

### 1.3 A importação por arquivo (183) é outra coisa, e empresta a tela

A 183 importa um arquivo no contrato `gps.edital.configuracao/1`, feito para quem **lê um edital em PDF**
(uma *skill* de IA, um script, uma pessoa). Por decisão (D-002), esse contrato é independente do conteúdo
canônico: exige página e trecho de origem em cada objeto e **não leva a Classificação**, nem fatos,
Requerimento, grupos de prioridade ou anexos. Um Edital exportado nesse contrato chegaria sem marco, corte,
sorteio e desempate. Não serve para o que se quer.

O que a 183 deixa pronto e reaproveitável:

- a leitura defensiva de arquivo (`editais/importacao/leitura.py`): tamanho antes de abrir, UTF-8 estrito, profundidade, chave repetida;
- a **conferência antes de gravar**: a importação inteira é executada e desfeita (D-004), e a tela mostra o que entra, o que não entra e o que o GPS ainda cobraria;
- a confirmação presa ao que foi conferido, a idempotência, o evento de trilha com a origem;
- a pergunta "manter ou reprogramar as datas", ligada à tela da 244.

### 1.4 O que as specs já disseram sobre levar configuração para fora

Nenhuma spec trata de homologação → produção. O que existe é "portabilidade", sempre adiada, e com uma
direção registrada:

- Auditoria da biblioteca, 15/12 (`doc/auditoria-biblioteca-de-modelos-de-edital-2026-12-15.md:364`): "para modelos portáteis entre instituições, o formato natural é o próprio conteúdo canônico, com `schemaVersion` e `elevar`, e não um segundo contrato". Gatilho para reabrir (linha 670): "segunda instituição real, mais a exportação do conteúdo canônico".
- Auditoria da importação, 10/12 (`doc/auditoria-importacao-estruturada-2026-12-10.md:842`): a exportação é "útil para levar um Edital de uma Unidade a outra, ou para testes", e ficou fora do MVP.
- Lacuna B-2 do estudo de 16/12 (`doc/biblioteca-de-modelos-2026-12-16/06-lacunas-do-gps.md:60`): "a biblioteca não viaja entre instalações". Continua aberta.
- 188, 201 e 183 listam "exportação" em *Out of Scope*.

O gatilho escrito era outro (segunda instituição). Homologação → produção é uma necessidade diferente e
se justifica por mérito próprio: é o que este estudo avalia.

### 1.5 Mecanismos de simulação

- **Prévia da classificação** (`classificacao/application/previa.py::simular`) e **simulação do sorteio** (`sorteios/application/simulacao.py::simular_sorteio`): trabalham sobre o conteúdo, sem inscrição real. A 201 os usa para verificar cada modelo contra o efeito que ele declara.
- **Cenários de treinamento** (134): executam certames inteiros pelos comandos, mas sobre moldes fixos. Não conduzem um Edital qualquer.
- A suíte tem um roteiro que conduz um derivado de modelo até a ocupação (`tests/integration/editais/test_verificacao_antes_da_analise_nos_modelos.py`). A prova de conceito o usou.

---

## 2. Capacidades existentes e o que se reaproveita

| Necessidade | Já existe | Reuso |
|---|---|---|
| Representação da configuração | conteúdo canônico | integral |
| Ler a configuração que vale num publicado | `effective_version` + `elevar` | integral |
| Ler a de um rascunho | `edital_snapshot` | integral |
| Gravar noutro Edital com identidades novas | `copiar_conteudo` | integral, com um parâmetro novo (anexos) |
| Converter arquivo de versão anterior | `elevar` | integral |
| Recusar arquivo de versão posterior | — | **a construir** (uma comparação) |
| Integridade | `canonical_sha256`, `content_hash` | integral |
| Conferir antes de gravar | conferência desfeita (183, 188, 201) | o padrão; a tela da 183 com outra ficha |
| Dizer o que revisar | `itens_a_revisar` (188, FR-9032) e a faixa de origem na composição | integral |
| Adaptar o Cronograma | tela "Reprogramar o Cronograma" (244), para qualquer origem | integral |
| Trilha | evento com resumo, esquema e origem (molde da 201) | o molde |
| Ponto de entrada | cartão "Como começar este Edital" | a porta "Partir de um arquivo" passa a aceitar dois tipos |
| Baixar o arquivo | — | **a construir** (uma tela) |
| Anexos entre bancos | `_copiar_anexos` lê do mesmo banco | **a adaptar** |

---

## 3. Inventário: o que constitui a configuração de um Edital

A linha que separa tudo: **configuração é o que a comissão decide antes de publicar e o Edital publica;
execução é o que acontece depois, com pessoas.** O conteúdo canônico é exatamente a primeira.

### 3.1 No conteúdo canônico — viaja

| Elemento | Chave | Tratamento |
|---|---|---|
| Perfis de Vaga: nome, requisitos, atribuições, carga, remuneração | `profiles[]` | Exportar e exigir revisão (vagas) |
| Modalidades e regra normativa de cada reserva | `competitionModalities[].normativeRule` | Exportar e exigir revisão (fundamentos e percentuais) |
| Quadro de vagas por lista | `vacancyTable[]` | Exportar e exigir revisão |
| Ampla concorrência, cadastro de reserva, reversão | `generalCompetitionModalityId`, `reserveType`… | Exportar integralmente |
| Sequência de convocação publicada | `convocationSequence` | Exportar integralmente |
| Como se comunica, onde se publica e como se atende a convocação | `callForm`, `callVenue`, `callAttendance` | Exportar integralmente |
| Fatos declarados pelo candidato | `declaredFacts[]` | Exportar integralmente |
| Marco classificatório, corte, recurso, desempate | `classificationMilestones[]` | Exportar integralmente |
| Método do sorteio (algoritmo, fonte, derivação, normalização) | `drawMethod` | Exportar; **a extração não vai** |
| Cronograma | `schedule[]` | Exportar e exigir revisão (ou reprogramar) |
| Etapas: forma, alcance, efeito, deliberação, peso, nota | `stages[]` | Exportar integralmente |
| Barema | `stages[].criteria[]` | Exportar integralmente |
| Documentos exigidos, momento, condição, aproveitamento | `documentRequirements[]` | Exportar integralmente |
| Teto de inscrições, pergunta do município | `maxInscricoesPorCandidato`, `requestsResidenceMunicipality` | Exportar integralmente |
| Requerimento de Matrícula | `matriculationRequest` | Exportar integralmente |
| Regra de validade | `validity` | Exportar; o início e as prorrogações não vão |
| Grupos de prioridade | `priorityGroups[]` | Exportar integralmente |
| Texto das seções | `sections[]` | Exportar e exigir revisão |
| Anexos (rótulo, ordem, resumo) | `attachments[]` | Exportar e exigir revisão; **os bytes precisam ir junto** |

### 3.2 No conteúdo canônico — não viaja, por regra já escrita

| Elemento | Regra | Tratamento |
|---|---|---|
| Número, ano, título, descrição, Processo | 023, FR-007 | Não exportar: são do Edital de destino |
| Contato do Edital | 238, FR-14007 | Não exportar: é o do destino |
| Extração do sorteio (concurso e instante) | 116, FR-3715 | Não exportar: é de cada certame |
| Situação de cada Evento | 023, FR-008a | Reconstruir: volta a "planejado" |
| Regra de CPF coincidente | 193, FR-9505 | Não exportar |

### 3.3 Fora do conteúdo — decisão de organização, feita depois de publicar

São as "configurações que só passam a existir após a publicação". Todas apontam identidades da versão
publicada (Etapa, Perfil, documento), e quase todas levam data, lugar ou pessoa.

| Elemento | Onde | Guarda | Tratamento recomendado |
|---|---|---|---|
| Agenda da Etapa (167) | `agendamento/models.py:26` | forma, duração, intervalo, orientações; **janelas com dia e hora; bancas com nome e link da sala** | Não exportar |
| Comissão e alocação por Etapa (250) | `comissoes/models.py:31, 76` | pessoas; a comissão é do Processo | Não exportar |
| Quem confere documentos da convocação | `comissoes/models.py:109` | pessoas | Não exportar |
| Orientação de atendimento (214) | `convocacao/models.py:86` | texto por chamada | Não exportar |
| Texto para depois da vaga confirmada (241) | `convocacao/models.py:149` | texto por Perfil | Não exportar |
| Sequência de convocação transcrita pela comissão (184) | `ocupacao/models.py:550` | só quando o Edital não a publicou | Não exportar (ver L-4) |
| Documentos que vão ao setor de formalização (117) | `formalizacao/models.py:42` | lista de documentos exigidos | Não exportar |
| Designação para a formalização | `formalizacao/models.py:83` | pessoas | Não exportar |
| Habilitação do assistente por Edital (170) | `duvidas/models.py:72` | ato do Administrador | Não exportar |
| Convites e TVs da captação (233, 234) | `captacao/models.py` | e-mails de convidados, segredo da TV | Não exportar |

Motivo comum: são decisões **sobre a execução de um certame**, tomadas com o certame andando. Um rascunho
importado não tem onde recebê-las (os comandos exigem versão publicada), e levá-las pediria um mecanismo
novo de "configuração pendente". Ver a evolução E-3, na seção 10.

### 3.4 Fora do conteúdo — cadastro da instalação

| Elemento | Tratamento |
|---|---|
| Unidade (cabeçalho, local, canal de atendimento) | Não exportar. Vale a de quem importa. |
| Autoridades habilitadas | Não exportar. Escolhida ao publicar. |
| Modelos de aviso da unidade (066) | Não exportar. **O texto dos e-mails testado em homologação não é o de produção** (R-2). |
| Papéis, vínculos, identidades | Não exportar. |
| Modelos de Edital da instituição (188) | Não exportar. São ponteiros para versões locais. |
| Contexto dos modelos de etapa (199) | Não exportar. Só existe no rascunho (L-3). |

### 3.5 Execução — nunca viaja

Cerca de 117 modelos: inscrições, documentos enviados, avaliações, resultados, sorteios, ordens, cortes,
recursos, convocações, desfechos, requerimentos, matrículas, avisos, comunicados, trilha, identidade de
candidatos. Também os atos sobre o próprio Edital: Retificações (o que viaja é o *resultado* delas, a
versão vigente), suspensão das inscrições, início e prorrogação da validade, vagas acrescidas,
encerramento e cancelamento.

### 3.6 Dado pessoal no que viaja

O conteúdo não tem nome de membro, CPF, conta nem autor. Pode haver nome de pessoa em **texto livre**
(seções, instruções de documento, local de Evento) e nos **PDFs anexos**, porque são conteúdo que a
comissão escreveu. É o mesmo texto que o Edital publica, portanto já público. Credenciais e segredos:
nenhum.

---

## 4. Lacunas e riscos

### Lacunas técnicas (o que falta de fato)

- **L-1 Anexos.** `_copiar_anexos` busca os bytes em `ArtefatoAnexo` no mesmo banco (`reaproveitamento.py:261`). Entre bancos, falha com `origin_artifact_missing`. A prova resolveu levando os bytes no arquivo e trocando a função; no produto, é um parâmetro.
- **L-2 Arquivo de versão mais nova.** `elevar` só sobe. Conteúdo com `schemaVersion` maior que o da instalação atravessa intacto (`elevacao.py:380`) e só seria recusado na publicação. Homologação atualizada antes de produção é o caso normal. Falta recusar na leitura.
- **L-3 Exportar rascunho perde as confirmações dos modelos de etapa.** O contexto da 199 mora fora do conteúdo. Um rascunho com decisão crítica por confirmar chegaria ao destino como se estivesse resolvida. Não afeta o publicado, que só publica com tudo confirmado.
- **L-4 Sequência de convocação transcrita.** Se o Edital não publicou a sequência e a comissão a transcreveu na ocupação, ela não está no conteúdo e não iria. Caso raro; o destino avisa na Revisão que a sequência não foi declarada.
- **L-5 Conferir e confirmar com arquivo binário.** A 183 devolve o arquivo ao servidor num campo oculto, porque decidiu não guardar nada entre os passos (D-005), e por isso o limita a 1 MiB. Com anexos, o arquivo não cabe nesse desenho. Saídas: conferir e importar na mesma página, com o arquivo ainda selecionado no campo; ou não levar os bytes (decisão 3).

### Riscos

- **R-1 Configuração igual não é comportamento igual.** O mesmo conteúdo se comporta diferente conforme chaves do ambiente. Hoje diferem entre as configurações de desenvolvimento — com que a homologação do Cefor roda (`treinamento/ambiente.py`) — e as de produção:

  | Chave | Homologação | Produção | Efeito |
  |---|---|---|---|
  | `RENUNCIA_A_VAGA` | ligada | desligada | alcance da desistência e oferta no portal |
  | `CENTRAL_DE_CAPTACAO` | ligada | desligada | painel de captação |
  | `SORTEIO_FONTE_DE_DEMONSTRACAO` | ligada | proibida | Edital que declara a fonte de demonstração não publica |
  | `VERIFICACAO_POR_VIDEO` | pode ser ligada | proibida | a Etapa que admite vídeo só publica com a chave ligada |
  | Assistente, seletor de identidade, cenários | disponíveis | proibidos | — |

  Uma comissão que ensaia a renúncia em homologação não a terá em produção. Exportar a configuração não muda isso, e pode dar a impressão contrária. Mitigação barata: evolução E-2.
- **R-2 Avisos.** Os modelos de aviso são da unidade e editáveis. O e-mail visto no ensaio pode não ser o de produção.
- **R-3 Datas e rede.** Submeter e publicar conferem datas vencidas e consultam a fonte do sorteio. O que passou em homologação pode ser recusado em produção — corretamente.
- **R-4 Falsa segurança.** "Foi testado em homologação" não dispensa a homologação em produção. A importação termina no rascunho, e a spec deve dizer isso com todas as letras.
- **R-5 Arquivo como vetor.** É entrada não confiável: zip malformado, arquivo enorme, caminho forjado, conteúdo adulterado. A leitura em camadas da 183 é o molde. O resumo prova integridade, **não autoria**: quem tem `edital:elaborar` pode montar um arquivo à mão. Isso não concede nada que ela já não possa compor na tela.
- **R-6 Uso indevido como carga retroativa.** A decisão de 25/09 (`doc/decisao-sem-carga-retroativa.md`) continua valendo: o Edital importado com inscrições encerradas não publica.

---

## 5. Alternativas arquiteturais

| | O que é | Prós | Contras |
|---|---|---|---|
| **A** Não construir | Ensaiar em homologação; em produção, partir do mesmo modelo do GPS e refazer à mão o que mudou | Custo zero | Retrabalho a cada Edital; nada prova que as duas configurações são iguais; o erro mais caro é o da Classificação, que é onde mais se mexe |
| **B** Roteiro de desenvolvimento | Usar `gerar_modelo_de_referencia.py --exportar` e levar o arquivo por PR | Já existe | Exige terminal e desenvolvedor; cada Edital viraria versão de modelo no código |
| **C** Estender o contrato da 183 | Acrescentar Classificação e o resto ao `gps.edital.configuracao` | Um formato só | Reescreve um contrato feito para outro fim; duplicaria o conteúdo canônico com outros nomes; exigiria tradução nos dois sentidos |
| **D** Arquivo com o conteúdo canônico, como nova origem de `copiar_conteudo` | O que a prova de conceito fez | Reuso máximo; sem segunda representação; sem tabela; a compatibilidade entre versões já existe | O conteúdo canônico passa a ser lido fora do banco (ver nota) |
| **E** Copiar dados entre bancos | *dump* seletivo de tabelas | — | Viola "nunca copie o banco de produção" (`doc/implantacao-em-producao-ubuntu.md:1048`); leva identidades e execução; quebra com qualquer migration |
| **F** Biblioteca que recebe arquivos | Enviar o arquivo para virar modelo da instituição | Reuso entre Editais | `ModeloDeEdital` aponta uma versão publicada local; guardar conteúdo de arquivo é a alternativa B da 188, recusada por duplicar norma |

**Recomendada: D.** Nota sobre o contra: a Constituição diz que "entidades de persistência não devem ser
contratos públicos". O conteúdo canônico não é tabela — é a forma publicada, com versão declarada e
conversão testada —, e a 201 já o usa como arquivo. Ainda assim, exportá-lo cria um compromisso novo:
**todo arquivo exportado precisa continuar legível**. Hoje isso já é verdade para os Editais publicados
(senão não se retificam), então o compromisso não é novo de fato; passa a ter mais um interessado.

### Formato

- **Extensão `.gps`: sim, como nome.** Por dentro, um zip com `manifesto.json`, `conteudo.json` e `anexos/<resumo>`. A extensão própria evita confusão com o `.json` da 183 e deixa a porta "Partir de um arquivo" reconhecer o tipo.
- **`conteudo.json` fiel, e não limpo.** Na prova, o arquivo leva o conteúdo exatamente como a origem publicou. Vantagem: o resumo dele é o `content_hash` da versão publicada, conferível nos dois ambientes. O que não deve entrar no destino é retirado pela cópia, como já é. Alternativa: limpar na exportação, para o arquivo não carregar o contato e a extração da origem (decisão 5).
- **Manifesto:** contrato (`gps.edital.exportacao/1`), versão de esquema, resumo do conteúdo, de onde veio (ambiente, unidade, Edital, situação, instante) e a lista de anexos com resumo e tamanho. Sem nome de pessoa.

### Permissões, trilha e atomicidade

- **Exportar:** `edital:elaborar`, na unidade do Edital. O conteúdo de um publicado já é público; não há o que proteger com papel novo.
- **Importar:** `edital:elaborar`, como as outras três origens (201, FR-10420).
- **Trilha:** um evento na origem (quem exportou, quando, resumo) e um no destino (resumo, esquema do arquivo e o aplicado, origem declarada). O arquivo não é guardado (183, FR-8513).
- **Atomicidade:** uma transação, como hoje. Na prova, nenhuma das quatro recusas gravou linha.

### Impacto no que existe

O único código existente que muda é `_copiar_anexos`, que passa a receber de onde vêm os bytes, e a view de
"Partir de um arquivo", que passa a reconhecer dois tipos. Reaproveitamento, biblioteca e modelos do GPS
não mudam de comportamento. Nenhuma tabela nova: o `N de M` do provisionamento não muda.

---

## 6. Relação com a biblioteca de modelos

A sua hipótese se confirma em parte: **exportar e importar é extensão natural do que a biblioteca já usa,
mas não da biblioteca em si.**

- O que se compartilha é o **núcleo** (`copiar_conteudo`), a **representação** (conteúdo canônico), a **faixa de origem** na composição e os **itens a revisar**. Duplicação, modelo da instituição, modelo do GPS e arquivo exportado são quatro origens do mesmo caminho.
- O que **não** convém é fazer o arquivo entrar *na biblioteca*. O modelo da instituição é um ponteiro para uma versão publicada local (188, alternativa D), escolhido assim para não haver segunda cópia da norma. Um modelo vindo de arquivo exigiria guardar o conteúdo — a alternativa B, que a 188 recusou.
- Os modelos do GPS continuam entrando por PR, com revisão de domínio. A exportação pela tela **não** substitui isso: ela leva um Edital, e não cria modelo.

Relação prática que nasce de graça: quem ensaia em homologação e importa em produção, depois de publicar
em produção, pode **disponibilizar** aquele Edital como modelo da instituição pela 188, sem nada novo.

---

## 7. Prova de conceito

Código em `poc/`, saídas em `poc/saida/`. Dois bancos criados para isto (`ps_poc_exp_hml`,
`ps_poc_exp_prd`) e apagados ao fim. Dois modelos do GPS: títulos com reserva e sorteio com reserva.

### O que foi feito

1. **Origem ("homologação", unidade Cefor).** Edital criado; modelo do GPS aplicado; um anexo PDF ligado ao documento exigido que o cita; publicado; **retificado** (término das inscrições +3 dias; Polo P01 +2 vagas).
2. **Exportação**, duas vezes: do rascunho, antes de submeter, e do publicado, depois da Retificação.
3. **Destino ("produção", outra Unidade, outra autoridade).** Quatro arquivos ruins tentados; depois Edital criado, arquivo importado, extração do sorteio declarada, publicado.
4. **Comparação** dos dois conteúdos publicados, e os simuladores do GPS nos dois.
5. **Certame inteiro**, pelos comandos, no Edital ensaiado e no importado.

### Resultados estruturais

| Medida | Títulos | Sorteio |
|---|---|---|
| Tamanho do arquivo | 20 263 bytes | 21 582 bytes |
| Tempo da importação | 0,064 s | 0,04 s |
| Perfis / Eventos / Etapas / seções / documentos / anexos | 5/16/4/22/12/1 nos dois | iguais nos dois |
| Identidades mapeadas origem → destino | 133 | 118 |
| Identidades da origem que chegaram ao destino | **0** | **0** |
| Diferenças esperadas | 5 (identificação e contato) | 6 (as mesmas e a extração) |
| **Diferenças inesperadas** | **0** | **0** |
| Vagas do P01: tabelas da origem / versão vigente / destino | 36 / 38 / **38** | 40 / 42 / **42** |
| Impeditivos depois de importar | nenhum | 1: a extração do sorteio |

Três achados:

- **A Retificação viajou.** As tabelas do Edital de origem ainda dizem 36 vagas; a versão vigente e o destino dizem 38. Exportar das tabelas levaria a configuração errada, exatamente como a 023 previu (D-003). Isso responde à pergunta "qual versão prevalece": **a vigente**.
- **O rascunho também se exporta**, mas chega com as vagas de antes da Retificação (36), como esperado: ele é anterior a ela.
- **O anexo chegou com os mesmos bytes** e foi congelado na publicação do destino, como artefato próprio.

### Recusas, antes de qualquer gravação

| Arquivo | Resposta |
|---|---|
| Uma vaga alterada sem refazer o resumo | recusado: adulterado |
| Esquema de uma versão futura do GPS, com o resumo refeito | recusado: versão mais nova |
| Um PDF qualquer | recusado: não é do GPS |
| O anexo retirado do zip | recusado: adulterado |

### Resultados funcionais

**Simuladores do GPS.** O cenário que cada modelo declara (201) foi corrido sobre a origem e sobre o
destino, com a Retificação do ensaio: configuração, ordem e corte conferem nos 5 Perfis dos títulos e nos
7 do sorteio, dos dois lados.

**Sorteio, lado a lado.** Mesmos candidatos fictícios, mesmo material sorteado, 21 recortes:

| | Recortes |
|---|---|
| Mesmo alvo e mesmo tamanho do corte | 21 de 21 |
| Mesma ordem na origem e no destino | **0 de 21** |
| Mesma ordem quando o destino usa as identidades da origem | **21 de 21** |

A ordem muda porque a chave do sorteio leva a identidade do Perfil e da lista
(`sorteios/domain/chave.py:120`), que o Edital importado tem novas. O controle prova que essa é a
**única** causa. É propriedade desejável: o sorteio ensaiado não antecipa o real.

**Certame inteiro pelos comandos** (comissão, 9 inscrições, ordem, corte, verificação com um
indeferimento e uma ausência, análise documental, apuração, faixa seguinte):

| | Ensaiado | Importado |
|---|---|---|
| Títulos — ordem da ampla | 0,1,2,3,4,5,6,7,8 | 0,1,2,3,4,5,6,7,8 |
| Títulos — fila da PPI depois da faixa seguinte | 3,4,5,6 | 3,4,5,6 |
| Títulos — ocupadas ampla / PPI | 3 / 0 | 3 / 0 |
| **Títulos — retrato inteiro igual** | | **sim** |
| Sorteio — ordem da ampla | 6,0,2,7,8,3,1,4,5 | 7,5,2,1,0,8,4,3,6 |
| Sorteio — tamanho das filas e vagas ocupadas | iguais | iguais |
| Sorteio — garantias do roteiro (indeferido e ausente fora da PPI; a vaga vai ao seguinte) | valem | valem |

### O que a prova ensinou sem ter sido perguntado

- **A extração do sorteio é de cada certame, e o GPS cobra isso sozinho.** O segundo certame tentou usar a extração do primeiro e foi recusado (`occurrence_precedes_freeze`): a relação dele foi congelada depois de a extração ser observada. A regra de não levar a extração está certa também entre ambientes.
- **Quem conduz o ensaio até o fim exporta datas vencidas.** O Edital importado com inscrições encerradas não publica. A saída é a reprogramação da 244, que já existe.

### O que a prova não cobriu

- A interface: nada foi construído no produto. O fluxo de conferir e confirmar com arquivo binário (L-5) não foi exercitado.
- Arquivo exportado por esquema anterior. A conversão em si é exercitada pela suíte e pela aplicação dos modelos (arquivos no esquema 33, aplicados no 34), mas não com um arquivo exportado.
- Anexos grandes ou muitos; o PDF do destino não foi comparado ao da origem, e o cabeçalho é o da outra Unidade.
- Recurso, convocação com documentos, matrícula e encerramento não foram conduzidos nos dois lados.
- Equivalência estrutural e funcional foram medidas separadamente, e a segunda só nos dois modelos testados.

---

## 8. Protótipo

`prototipo/index.html`, doze telas sobre a moldura e as folhas de estilo reais da gestão. A barra escura
no topo é do protótipo; o tracejado laranja marca o que é novo; cada tela tem uma "Nota do estudo" dizendo
o que já existe e o que se construiria.

| Cenário | Telas | O que mostra |
|---|---|---|
| 1. Exportar | Edital publicado → Exportar a configuração → Arquivo baixado | Um botão no cartão "Ações e consultas do Edital"; uma tela sem formulário, que diz o que vai e o que não vai |
| 2. Importar sem incompatibilidades | Como começar → Escolha o arquivo → Conferir → Revisão → Conclusão | A porta "Partir de um arquivo" aceitando o `.gps`; a conferência da 183 com outra ficha |
| 3. Importar com pendências | Conferir → Reprogramar o Cronograma → Revisão → Conclusão | Ensaio já encerrado, de versão anterior do GPS e de outra unidade: seis pontos, nenhum impede a importação |
| 4. Incompatibilidade impeditiva | Conferir | Arquivo de versão mais nova; as outras recusas; e o que não é recusa (rascunho com conteúdo) |
| 5. Revisão e conclusão | Reprogramar → Revisão → Conclusão | A importação termina no rascunho; submeter, homologar e publicar são atos do destino |

Quatro escolhas de desenho que divergem do seu ponto de partida, e por quê:

1. **Não há tela de "associar referências institucionais".** Não há o que associar: o conteúdo não aponta unidade, autoridade nem pessoa. O que muda de uma instalação para outra aparece como aviso ("o arquivo veio de outra unidade; 6 trechos citam Cefor").
2. **Não há quinta porta no "Como começar".** A porta "Partir de um arquivo" reconhece o tipo.
3. **Não há assistente de revisão.** Rever o importado é compor: as nove etapas, com a faixa que diz o que veio de fora.
4. **A exportação não pergunta nada.** A versão que vale é uma só.

---

## 9. Complexidade e abrangência

Sem migration, sem tabela, sem papel, sem chave de configuração obrigatória.

| Parte | Tamanho estimado | Observação |
|---|---|---|
| Arquivo: empacotar, abrir, conferir | ~200 linhas | Na prova, 152. Função pura, sem banco. |
| Exportar: comando e evento | ~100 linhas | Na prova, ~55. |
| Importar e conferir: comandos e evento | ~200 linhas | Molde: `modelos_de_referencia.py` (441 linhas, com leitura da biblioteca). |
| `_copiar_anexos` com origem dos bytes | ~20 linhas | A única mudança em código que outras origens usam. |
| Tela de exportar | ~150 linhas | Nova. |
| "Partir de um arquivo" com os dois tipos; ficha; conferir e importar numa página | ~250 linhas | **A parte maior**, e a que mais repete o que existe. A conferência da 183 tem 525 linhas de view; a proposta é parametrizá-la, e não cloná-la. |
| Faixa de origem e itens a revisar | ~80 linhas | Mais uma frase num mecanismo que já tem três. |
| Testes | ~700 a 900 linhas | Remapeamento entre bancos, recusas, esquema, anexos, autorização, tela. |
| Documentos: spec, Novidades, Visão do Sistema, manual | — | Uma spec. |

**Ordem de grandeza: 800 a 1 000 linhas de produto e outro tanto de teste.** Para comparar: a 183 somou
cerca de 2 300 linhas só em leitura, tradução e tela, mais a *skill*. Esta é menor porque não traduz nada.

**Onde mora o risco de regressão:** em `_copiar_anexos` e na view de "Partir de um arquivo". As duas têm
teste hoje. Quem não usar a função nova não vê mudança.

---

## 10. Escopo mínimo e evoluções

### Entrega 1 — o mínimo que entrega o objetivo

1. **Exportar** a configuração vigente de um Edital **publicado ou encerrado**, com os anexos, pela tela do Edital.
2. **Importar** o arquivo num rascunho vazio, pela porta "Partir de um arquivo", com conferência antes de gravar.
3. **Recusar** arquivo adulterado, de versão mais nova, que não é do GPS ou acima do limite.
4. **Dizer o que revisar** (itens da 188) e o que impede a submissão (o que a Revisão já calcula).
5. **Perguntar das datas** e levar à reprogramação da 244.
6. **Registrar** exportação e importação na trilha, com o mesmo resumo dos dois lados.

Isso cobre os dois sentidos: homologação → produção e produção → homologação.

### Em três listas

**Essencial:** os seis itens acima.

**Procedimento, e não sistema:** a ordem de atualização dos ambientes (produção nunca atrás da homologação
na hora de importar); quem guarda o arquivo entre o ensaio e a publicação; conferir os modelos de aviso da
unidade em produção.

**Pode esperar:**

- **E-1 Exportar rascunho, homologado ou cancelado.** Pede tratar o contexto dos modelos de etapa (L-3) e decidir se de ato desfeito se parte.
- **E-2 Aviso de diferença de ambiente.** O manifesto leva meia dúzia de chaves da origem (renúncia, captação, vídeo, fonte de demonstração), e a conferência diz "esta instalação difere da de origem em…". Barato, e ataca o R-1. Eu o poria logo depois da Entrega 1.
- **E-3 Levar parte da configuração de depois da publicação.** Da agenda, só forma, duração, intervalo e orientações; o texto para depois da vaga confirmada. Exige um lugar para guardar "o que aplicar quando publicar". Só com demanda comprovada.
- **E-4 "O que mudou desde o ensaio".** Comparar o rascunho do destino com o conteúdo do arquivo antes de submeter. O GPS já sabe comparar conteúdos (a Retificação faz isso).
- **E-5 Arquivo como modelo da biblioteca; biblioteca entre instituições.** Continua esperando o gatilho de 15/12.

---

## 11. Decisões que dependem de você

Cada uma com a minha recomendação primeiro.

1. **De que situações se exporta?**
   *Recomendo: só publicado e encerrado.* São as mesmas que hoje servem de origem ao reaproveitamento, e é onde a configuração foi de fato exercitada. Consequência: quem só compôs em homologação precisa publicar lá antes de exportar. Alternativa: também rascunho — exige resolver L-3.

2. **Com Retificação, qual versão vai?**
   *Recomendo: a vigente no momento da exportação*, como no reaproveitamento. Exemplo: Edital retificado com vigência a partir de 10/02, exportado em 05/02, leva a versão de antes. Alternativa: a mais recente publicada, mesmo com vigência futura.

3. **Os anexos viajam dentro do arquivo?**
   *Recomendo: sim.* O formulário anexo faz parte do que foi validado. Custo: o arquivo vira zip, o limite sobe (propus 32 MB) e conferir e importar passam a ser uma página só (L-5). Alternativa mais barata: o arquivo leva só a lista de anexos com o resumo; a pessoa reenvia os PDFs na etapa Anexos, e o GPS diz se cada um é o mesmo do ensaio. Com ela, o arquivo é um JSON pequeno e a tela da 183 serve quase sem mudança.

4. **O contato e a extração do sorteio continuam fora, mesmo sendo "o mesmo Edital" mudando de ambiente?**
   *Recomendo: sim, continuam fora.* As regras (238, FR-14007; 116, FR-3715) foram escritas pensando em nova oferta, mas valem aqui: o contato de homologação costuma ser de teste, e a prova mostrou o GPS recusando a extração reutilizada. Consequência: todo Edital de sorteio importado tem ao menos uma pendência.

5. **O arquivo leva o conteúdo fiel ou limpo?**
   *Recomendo: fiel.* O resumo do arquivo fica igual ao da versão publicada na origem, e isso se confere nos dois ambientes. Consequência: o arquivo carrega o e-mail de contato e a extração da origem, que não são aplicados. Alternativa: limpar na exportação, perdendo essa conferência.

6. **Quem pode exportar e importar?**
   *Recomendo: quem tem `edital:elaborar`*, sem papel novo. Alternativa: restringir a exportação ao Gestor.

7. **Quando?**
   *Recomendo: depois do primeiro Edital em produção, salvo se você quiser usá-la nele.* Nada depende dela: o TMD pode ser composto em produção a partir do modelo do GPS. O ganho começa quando houver o hábito de ensaiar antes.

Fora da lista, para registrar: a E-2 (aviso de diferença de ambiente) não é decisão de escopo da Entrega 1,
mas eu pediria o seu sim para especificá-la junto.

---

## 12. Recomendação final

**Implementar, simplificada.** Pelas suas três perguntas de antes da produção:

- **A ausência impede a operação?** Não. Dá para ensaiar em homologação e recompor em produção.
- **Reduz risco relevante?** Sim. Hoje nada garante que o Edital publicado é o que foi ensaiado, e a parte que mais se ajusta num ensaio — corte, reversão, efeito de cada Etapa, sequência de convocação — é a que erra em silêncio e custa mais caro. O arquivo fecha essa lacuna com um resumo conferível dos dois lados.
- **O benefício justifica o risco de regressão?** Sim. É uma quarta origem num caminho que já tem três, com uma mudança pequena em código compartilhado.

**O que eu não construiria, da ideia original:**

| Parte da ideia | Por que cortar |
|---|---|
| Exportar em qualquer situação (rascunho, com inscrições abertas, cancelado) | "Com inscrições abertas", "com etapas executadas" e "com convocações" são o mesmo caso para a exportação: Edital publicado, de que se leva a versão vigente e nada da execução. Rascunho e cancelado pedem regras próprias e não servem ao objetivo. |
| Levar agenda, equipe e demais configurações de depois da publicação | São decisões sobre um certame em andamento, com datas e pessoas. Não há onde recebê-las num rascunho. |
| Associação de referências institucionais | Não existem no conteúdo. |
| Assistente de revisão | A composição já é a revisão. |
| Ligação com a biblioteca (arquivo vira modelo) | Reabre uma alternativa que a 188 recusou. |
| Formato próprio além de zip e JSON | Sem ganho. |

**O que eu acrescentaria, e que não estava na ideia:** o aviso de diferença de ambiente (E-2). Sem ele, a
função promete mais do que entrega: a configuração chega igual, mas a produção não se comporta como a
homologação em pontos como a renúncia à vaga.

**Se a decisão for adiar,** nada se perde: a prova de conceito mostra que a porta continua aberta enquanto
a cópia for uma só e o conteúdo canônico continuar versionado. O que não convém é resolver a necessidade
por fora — copiando banco, ou com roteiro de terminal —, porque os dois caminhos contrariam regras já
escritas.
