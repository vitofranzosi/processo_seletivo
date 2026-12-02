# Revisão de segurança — spec 182

**Data**: 2026-11-25

**Escopo**: detecção de CPF coincidente, documento privado, consulta manual, decisão/revisão,
comunicação e gates.

**Decisão pré-implementação**: **aprovar o plano para tarefas e implementação local**. Não aprova
produção.

## Inventário

### Ativos

Identidades e e-mails verificados; CPF, nome e nascimento congelados; documentos; referência da
consulta; manifestações e motivos; decisões e efeitos; códigos, sessões, logs, auditoria, storage e
backups.

### Atores

Candidato; pessoa tentando enumerar ou usar CPF alheio; membro conferente; responsável por decidir;
gestão fora do escopo; despachante; público; comando administrativo de retenção.

### Fronteiras e entradas

Navegador do candidato e gestão; formulários e uploads; armazenamento privado; correio; consulta
manual; banco; auditoria; documentos e módulos consumidores.

## Ameaças, controles e testes

| Ameaça | Controle | Prova obrigatória |
|---|---|---|
| Terceiro usa CPF do titular | envio sempre aceito; nenhuma decisão automática | jornada com ambos e sem acesso cruzado |
| Enumeração de CPF/conta/caso | texto neutro, porta por Inscrição própria, redaction | mensagens e respostas com sentinelas |
| IDOR/BOLA | capacidade + escopo em cada leitura | matriz negativa por ator/objeto |
| PDF ativo/trocado/excessivo | validação, hash, storage privado, sandbox | tipos, tamanho, hash e navegador |
| Vazamento em aviso/log/trilha | IDs opacos e conteúdo mínimo | varredura de sentinelas sintéticas |
| Corrida/replay | locks, únicas, revisão, assinatura, idempotência | testes concorrentes PostgreSQL |
| Consumidores divergentes | porta única de participação | contrato parametrizado por cadeia |
| Grupos distintos com o mesmo CPF permanecem simultaneamente efetivos | compatibilidade explícita, no máximo um grupo compatível e terceiro efeito na porta central | validação negativa, publicação e consumidores sem vantagem |
| Gate como negação em massa | fila priorizada, recorte separável, métricas agregadas | carga e continuidade de recorte |
| Retenção excessiva | prazo publicado e eliminação só de bytes | dry-run, repetição e falha do storage |
| Falha de e-mail presumida como ciência | portal como fonte; falha visível; reenvio | despacho falho sem alterar prazo |
| Receita tratada como autenticação | consulta manual e eixo separado | caso não conclui controle de e-mail |
| CSRF/sequestro/repetição | POST, CSRF, sessão e chave idempotente | negativas de método/CSRF e repetição |
| Revisão reescreve publicação | atos sucessores e assinatura | reprodução antes/depois |

## Findings

### P0/P1

Nenhum aberto no planejamento. Qualquer consumidor que formar vantagem diretamente de
`Inscricao.objects` sem passar pela projeção central reabre P1 e bloqueia o merge.

### P2-01 — retenção e backup dependem de política institucional

**Owner**: proteção de dados e administração. **Prazo**: antes de dados reais/produção. O código
preserva prazo estruturado, dry-run, banco explícito e ato de eliminação; não resolve cópias de
backup por si.

### P2-02 — volume pode pressionar prazo da comissão

**Owner**: produto/operação. **Prazo**: antes do primeiro Edital real. Provar paginação/consulta para
10.000 inscrições e 500 casos; monitorar por contagem sem CPF; contingência normativa, sem bypass.

### P2-03 — isolamento de PDF depende do navegador

**Owner**: desenvolvimento/segurança. **Prazo**: antes do merge. Se o ensaio mostrar execução apesar
do sandbox, entregar como `attachment`.

### P2-04 — revisão tardia atravessa cadeias diferentes

**Owner**: domínio. **Prazo**: antes do QA. Cada cadeia deve demonstrar bloqueio e sucessor próprio.

### P3-01 — vocabulário de “efetiva”

**Owner**: produto/desenvolvimento. “Efetiva” é apenas aptidão nesta dimensão; não significa
habilitada, deferida ou contemplada.

## Decisão

O plano rastreia ameaças a controles e testes, minimiza dados, nega por padrão e não adiciona
dependência externa. `seguranca_avaliada_no_plano: sim` pode permanecer no plano. O próximo gate
ocorre depois da implementação, antes do QA, com revisão de diff, migrations, configuração,
dependências, CI e evidências. Produção permanece fora do escopo e bloqueada pelos P2 operacionais.

## Gate pós-implementação — 2026-11-24

**Decisão**: aprovada para suíte integral e QA local guiado. **Produção não aprovada.** Não há P0 ou
P1 aberto.

### Achados resolvidos

- **P1-R01 — adulteração entre prévia e confirmação**: a assinatura anterior cobria apenas o
  universo de inscrições. Um POST autorizado poderia trocar grupos ou efeitos depois da prévia.
  Resolvido com HMAC, usando a chave da implantação, sobre caso, revisão, universo, versão,
  conclusões, efeitos e fundamentação. A confirmação e a revisão recusam conteúdo diferente com
  `case_preview_outdated`; há teste negativo específico.
- **P1-R02 — escopo aplicado depois da paginação**: a contagem da fila poderia incluir casos fora
  da cobertura integral de Perfis de um conferente. Resolvido com `Exists` no banco antes do
  `Paginator`; a autorização por objeto continua repetida no detalhe e na entrega do arquivo.
- **P2-R03 — CPF em busca administrativa**: o selector aceitava CPF embora a tela anunciasse busca
  por protocolo. A busca agora consulta somente protocolo e remove tentativa de CPF da resposta e
  dos links de paginação.
- **P2-03 — PDF ativo**: resolvido para o gate local. PDFs privados usam `no-store`, `nosniff` e
  `Content-Security-Policy: sandbox`; o teste em Chromium passou sem violação de CSP.
- **P2-04 — revisão tardia**: resolvido no código. Testes demonstram decisão sucessora, preservação
  dos atos e bloqueio das cadeias com assinatura divergente.

### Evidências do gate

- lint, formatação, `manage.py check` e deriva de migrations: verdes;
- núcleo da feature: 134 testes PostgreSQL verdes;
- regressão de nascimento, privacidade e migrations: 108 verdes depois da declaração explícita do
  novo leitor autorizado; o guardião isolado ficou com 14 verdes;
- carga de 10.000 inscrições e 500 casos: verde;
- jornada Playwright candidato/comissão: verde;
- rastreabilidade de requisitos: 6 verdes;
- revisão direcionada das correções de segurança: 24 verdes;
- papéis do banco: **78 de 78** tabelas append-only sem `UPDATE` ou `DELETE` para o runtime;
- `pyproject.toml`, `uv.lock` e CI não receberam dependência ou alteração nesta feature.

### Pendência que continua bloqueando produção

- **P2-01** permanece aberto: a instituição precisa aprovar prazo de retenção, tratamento das cópias
  em backup e operação do comando de eliminação antes de usar documentos reais. Owner: proteção de
  dados e administração. Prazo: antes do primeiro Edital real.

### Fechamento do gate automatizado — 2026-11-25

- **P2-02 — volume**: resolvido no escopo de implementação. A carga com 10.000 inscrições, 500
  casos e página de 50 passou sem N+1; a suíte completa também preservou os orçamentos dos
  relatórios de Editais legados.
- A otimização final evita reler versão e universo quando o Edital não publica a regra; quando a
  regra existe, o gate reutiliza o conteúdo normativo já resolvido e continua obrigatório.
- Suíte PostgreSQL final: **22.164 passaram, 21 pulados e nenhuma falha**. Lint, formatação, check do
  Django e deriva de migrations também estão verdes.
- O veredito permanece **aprovado para QA local guiado e não aprovado para produção**, em razão do
  P2-01 e do aceite manual ainda pendente.

## Revisão incremental — atribuição sem presidência e aviso operacional (2026-11-26)

**Escopo**: descoberta da fila, autorização do Gestor de contingência e mensagem institucional da
abertura. Ativos: dados civis e documentos do caso; atores: presidência, Gestor e processo de e-mail;
fronteiras: sessão da gestão, banco e SMTP. Configuração, dependências, migrations e CI não mudaram.

**Ameaças verificadas**:

- enumeração/IDOR: “Minhas atividades” e Centro só oferecem a fila depois da mesma autorização por
  objeto; a própria fila repete a barreira e escopo alheio permanece 404;
- elevação de privilégio: publicação, sozinha, não concede acesso; o fallback exige
  `comissao:gerir` no mesmo escopo e deixa de ser atribuição pessoal quando há presidência ativa;
- vazamento por correio/log: assunto e corpo não carregam CPF, nascimento, nome, e-mail de candidato,
  Perfil, protocolo, documento nem ID/URL do caso; a falha não registra endereço destinatário;
- disponibilidade e atomicidade: o envio ocorre após commit, não desfaz Inscrição e tenta os demais
  destinatários quando um falha. A fila autenticada continua sendo a fonte operacional.

**Evidências**: 24 testes PostgreSQL direcionados verdes (atribuição, autorização, regra de publicação,
destinatários e governança de mensagens), mais 2 de detecção concorrente e aviso único; 6 testes de citações verdes; Ruff, `manage.py check` e
`makemigrations --check --dry-run` verdes. Não foi repetida a suíte integral de 22 mil casos porque
esta revisão não altera schema nem consumidores e o usuário pediu evitar ciclos extensos de teste.

**Decisão**: `aprovar` para continuar o QA local guiado. Nenhum P0/P1 novo. O P2-01 de retenção e a
proibição de produção permanecem exatamente como antes.

## Revisão incremental — decisão sucessora pela ficha (2026-11-27)

**Escopo**: confirmação de caso em `EM_REVISAO`, seleção do pedido tempestivo e preservação da
decisão originária. Ativos: decisão imutável, manifestação e evidências privadas; atores: Gestor
ou presidência com `comissao:gerir`; fronteiras: formulário autenticado, aplicação e PostgreSQL.

**Controles verificados**:

- autorização e escopo continuam revalidados no serviço de revisão, sob bloqueio do Processo e
  do caso; ocultar ou exibir o botão não é usado como controle;
- a prévia assinada cobre revisão, universo, conclusões, efeitos, fundamentação e evidências;
  versão obsoleta fecha com recusa e não grava ato;
- a revisão cria sucessora append-only, aponta para a antecessora e inclui o pedido tempestivo
  entre as evidências consideradas; a decisão anterior não recebe `UPDATE` ou `DELETE`;
- nenhuma nova PII passa a aviso, log, fila ou resposta do candidato; configuração, dependências,
  migrations e CI não mudaram.

**Evidências**: 13 testes PostgreSQL da ficha e da revisão, 7 de autorização/operações
sensíveis, Ruff, `manage.py check`, deriva de migrations e `git diff --check` verdes.

**Decisão**: `aprovar` para retomar o QA local guiado. Nenhum P0/P1 novo. O P2-01 de retenção e
a proibição de produção permanecem.

## Revisão incremental — compatibilidade da identificação (2026-11-30)

**Escopo**: conclusão institucional, efeitos e porta única de participação. Ativos: identidade civil,
CPF declarado, documentos, decisão e atos dependentes; atores: candidato, possível terceiro,
presidência/Gestor e consumidores; fronteiras: formulário autenticado, PostgreSQL, portal e cadeias
de vantagem.

**Achado P1-R03**: o teste guiado demonstrou que grupos distintos eram tratados como independentes
e podiam permanecer simultaneamente efetivos para o mesmo CPF, inclusive quando uma conclusão era
`INFORMADO_INCORRETAMENTE` ou `POSSIVEL_USO_INDEVIDO`. A situação categórica descrevia o caso, mas
não controlava a aptidão da inscrição para sorteio, avaliação, classificação ou convocação.

**Controle definido**: a decisão passa a registrar compatibilidade da identificação separadamente;
no máximo um grupo pode ser compatível, integrantes do mesmo grupo precisam concordar e situações
confirmada/incorreta/possível uso indevido têm combinações válidas explícitas. Inscrição incompatível
permanece enviada e imutável, mas recebe efeito `SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL`, assinado,
revisável e consumido pela porta central. Não se persiste um CPF “corrigido”, não se conclui fraude e
não se fundem contas ou históricos.

**Provas obrigatórias antes de novo QA**: migration e invariantes da aplicação; rejeição de dois grupos
compatíveis e de combinações contraditórias; cálculo com um grupo compatível e grupos incompatíveis;
publicação de recebidas completa; preliminar/homologação e todas as cadeias sem vantagem para a
inscrição incompatível; portal isolado; decisão sucessora; sentinelas de PII e autorização.

**Evidência da correção**: o domínio rejeita combinações incompatíveis entre situação e
compatibilidade, mais de um grupo compatível e divergência dentro do mesmo grupo. O efeito
`SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL` atravessa a porta central de participação, preserva a
relação de recebidas e é excluído dos atos que geram vantagem. O portal apresenta somente o efeito
da própria inscrição, e os avisos continuam neutros. A migration foi aplicada apenas no banco local;
o provisionamento confirmou 78 de 78 tabelas append-only protegidas. Lint e check fecharam sem
achados, e a regressão PostgreSQL direcionada fechou com 125 testes aprovados.

**Decisão**: `aprovar para novo QA local guiado`. O P1-R03 está mitigado no código e será encerrado
após repetir S3, S4 e S5 pela decisão sucessora. A decisão anterior permanece íntegra na trilha;
nenhum CPF corrigido, conclusão de fraude ou dado de outra identidade é exposto. Produção continua
proibida, também pelos P2 já registrados.

## Gate final incremental — encerramento dos retestes (2026-12-01)

**Escopo**: retestes S3, S4 e S5, formulário indexado da decisão, cálculo de efeitos, avisos e Área
do Candidato. Ativos: identidade civil, CPF, documentos privados, manifestação, decisão imutável e
efeito individual; fronteiras: sessão autenticada da gestão, aplicação, PostgreSQL, SMTP local e
portal autenticado.

**Achado P1-R04 — reassociação por ordem instável**: no primeiro reteste de S3, a prévia podia
receber as identidades em ordem física diferente daquela usada para montar o formulário. Como os
campos são indexados, isso podia atribuir grupo, situação e compatibilidade ao protocolo errado e
produzir uma decisão institucional incorreta. A prévia afetada não foi confirmada.

**Correção e controles**: a lista de identidades passou a ter uma única ordenação determinística
por data de envio, protocolo e identificador, reutilizada na exibição e no POST. A regressão inverte
deliberadamente a ordem da consulta e comprova que os valores continuam ligados à identidade
original. A prévia corrigida foi conferida visualmente antes da confirmação.

**Evidências do gate**:

- S3, S4 e S5 foram repetidos por decisões sucessoras; em cada cenário somente a identidade
  compatível permaneceu efetiva e a incompatível ficou sem efeito, enviada e auditável;
- cada sessão do portal mostrou somente o próprio protocolo e efeito, e os avisos de decisão e
  revisão permaneceram neutros;
- os casos decididos saíram das ações imediatas e ficaram apenas em espera durante o prazo de
  revisão;
- os 12 testes PostgreSQL do arquivo da interface passaram, incluindo a regressão de ordem;
- Ruff check e format check dos arquivos alterados, `manage.py check`,
  `makemigrations --check --dry-run` e `git diff --check` ficaram verdes;
- a correção anterior de compatibilidade já havia fechado com 125 testes PostgreSQL direcionados e
  provisionamento local de 78 de 78 tabelas append-only;
- configuração, dependências e CI não mudaram neste ajuste.

**Achados abertos**: nenhum P0 ou P1. P1-R03 e P1-R04 estão encerrados. Permanece o **P2-01** sobre
retenção, cópias em backup e operação da eliminação, sob responsabilidade de proteção de dados e
administração, com prazo anterior ao primeiro Edital real.

**Decisão**: `aprovar` o incremento para continuidade e encerramento do QA funcional local. A
aprovação não autoriza produção; documentos reais e publicação produtiva continuam bloqueados pelo
P2-01 e pela decisão expressa do usuário de validar localmente antes de qualquer implantação.

## Gate final pós-validação guiada — 2026-12-02

**Escopo revisado**: diff integral da feature contra a base, configuração, dependências, migrations,
CI, dados pessoais, autorização, documentos privados, decisão/revisão, notificações e portas de
participação. Não houve alteração de dependências ou de CI no incremento final; nenhuma migration
foi executada nesta rodada.

**Evidências**:

- S1 a S6 e os gates de publicação, avaliação, classificação, sorteio, resultado e convocação foram
  exercitados com dados sintéticos no ambiente local;
- os caminhos de presidência e Gestor, o isolamento entre identidades, o download privado, a
  concorrência da prévia e a revisão append-only foram conferidos;
- a suíte PostgreSQL dirigida fechou com 104 testes aprovados, incluindo autorização, operações
  sensíveis, imutabilidade, avisos e todos os gates da feature;
- Ruff check e format check, `manage.py check` e `makemigrations --check --dry-run` ficaram verdes;
- não houve uso de dados reais, deploy, migration ou publicação em produção.

**Classificação final**:

- **P0**: nenhum achado aberto;
- **P1**: nenhum achado aberto; P1-R03 e P1-R04 permanecem encerrados;
- **P2**: permanece o P2-01, sobre política operacional de retenção, eliminação e cópias em backup,
  a concluir antes do primeiro Edital real;
- **P3**: nenhum achado impeditivo novo.

**Decisão**: `aprovar para revisão e pull request`, sem autorização para produção. O P2-01 não
invalida os testes locais, mas continua sendo condição de prontidão operacional para uso real.
