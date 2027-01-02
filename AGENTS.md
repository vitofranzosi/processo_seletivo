# Instruções para agentes

Este arquivo é para quem chega sem contexto — humano ou agente. Ele registra o que **não se
descobre lendo o código**: as armadilhas que já custaram sessões inteiras. O resto está no
[README](README.md).

`CLAUDE.md` é um symlink para cá. Uma fonte só.

## O que este projeto é

Sistema de Processos Seletivos e Editais do Cefor/Ifes. Monólito Django sobre PostgreSQL,
conduzido por especificação com [GitHub Spec Kit](https://github.com/github/spec-kit).

A [Constituição](.specify/memory/constitution.md) é a autoridade de engenharia e domínio. Em
conflito com qualquer coisa escrita aqui, **ela prevalece**. Três consequências que aparecem no
dia a dia:

- **Publicação é ato imutável.** Não existe corrigir um Edital publicado; existe Retificar. As
  tabelas append-only são protegidas por trigger *e* por privilégio ausente — duas camadas
  independentes, e nenhuma delas é contornável em desenvolvimento.
- **Nada é excluído.** Não escreva migration que apague dado normativo, nem comando que o faça. O
  "nada" é sobre dado normativo: os registros do piloto do assistente (`071`) não são ato do
  certame, e se excluem 90 dias depois do relatório final, por `excluir_registros_do_piloto`.
- **Negar por padrão.** Toda operação exige permissão explícita e verificação de escopo.

## Subir o ambiente

O caminho canônico é `docker compose up --build`, e o README tem os dois — containerizado e
nativo. O que importa saber antes de tentar:

**Nada carrega `backend/.env` sozinho.** O projeto não usa `python-dotenv`. Quem lê o arquivo é o
`docker compose` e são os alvos do `backend/Makefile`. Um `manage.py` chamado à mão fora do `make`
enxerga só o que estiver exportado no ambiente — foi assim que a instrução "copie o `.env.example`"
ficou anos sem efeito nenhum.

**A preparação do banco tem três passos, nesta ordem:** provisionar papéis, migrar, provisionar de
novo. Não é redundância — a segunda passada é a que concede privilégio sobre as tabelas que as
migrations acabaram de criar. O comando informa quantas protegeu, no formato `N de M`; se o
primeiro número vier `0`, a segunda passada não rodou. O `M` cresce a cada tabela append-only nova
— eram 18, depois 34, depois 40 com os avisos da `066`, eram **41** com as vagas acrescidas da `097`, eram **44** com a identidade institucional da `106`, eram **46** com a suspensão de pessoa da `107`, eram **49** com os documentos da convocação da `115`, eram **53** com a entrega documental à formalização da `117`, eram **55** com a publicação das inscrições da `148`, eram **58** com a publicação de convocados da `149`, eram **59** com a vaga não preenchida da `155`, eram **61** com os pareceres da deliberação e a exposição ao parecer da `165`, eram **65** com o vídeo, a abertura, o encaminhamento e a eliminação da verificação por vídeo da `166`, eram **66** com os atos de habilitação do assistente da `170`, eram **69** com o ato, o horário publicado e o documento da agenda da `167`, eram **78** com os nove atos append-only da coincidência de CPF da `182`, eram **81** com a sequência de convocação, a história externa e a chamada externa da `184`, eram **83** com a publicação do resultado da Etapa e os desfechos publicados da `185`, eram **85** com o início e as prorrogações da validade do processo seletivo da `187`, eram **86** com o cancelamento da inscrição da `190`, eram **87** com os comunicados do Edital da `192`, eram **89** com a suspensão e a retomada das inscrições da `194`, eram **91** com a renúncia à vaga e a decisão que a torna sem efeito da `208`, eram **97** com as seis da integração com o ifes-ads da `210`, eram **98** com a orientação de atendimento da `214`, eram **99** com a revisão do não atendimento da `212`, eram **100** com o texto da comissão para depois da vaga confirmada, da `241`, eram **102** com a suspensão na unidade e a reversão dela, da `249`, eram **103** com o histórico do nome social da `243`, são **104** com a configuração do serviço de IA da `252` — e é por isso que a armadilha é o zero,
e não o total.

**Depois dos três, o `make preparar` semeia as Unidades** de
`backend/processo_seletivo/unidades/unidades.json` — **só num banco vazio** (110). Sem isso, a criação
de Processo recusa com `unidade_nao_registrada` e a publicação não tem cabeçalho. A linha que ele
imprime diz o que aconteceu: `Unidades: N semeadas.` num banco novo, e
`Unidades: registro com N unidades; a semente não se aplica.` em todos os outros. **Editar o arquivo
depois não tem efeito**: o registro é da aplicação, pela tela "Unidades" do Administrador
institucional, com motivo e trilha. O comando é `semear_unidades`; `sincronizar_unidades` continua
como apelido, com um aviso no *stderr*. As tabelas da `060`
**não** são append-only — nada se exclui nelas por gatilho, mas elas mudam —, e não contam no `M`.
A suíte não depende do comando: uma fixture `autouse` registra o Cefor em todo caso que toca o banco,
porque os casos transacionais truncam as tabelas e a linha que uma migration criasse sumiria. O caso
que precisa do registro vazio — os da semente — leva o marcador `sem_unidade_da_suite`.

**O mesmo comando cria os modelos iniciais de aviso** de cada unidade (066; 171), e imprime
`Modelos de aviso: C criados` — **quatro** num banco novo, e zero daí em diante, para sempre: a
unidade que editou ou inativou os modelos continua com os dela. São os três da `066` e o do aviso do
passo da `171`, que tem marca própria (`chave_inicial`): num banco que já existia, a primeira passada
depois da migration `avisos/0004` imprime **1** por unidade, e não é defeito. A fixture `autouse`
**não** os cria, de propósito: gravaria quatro modelos e quatro eventos de trilha em todo caso, e os
testes que contam a trilha quebrariam em bloco. Quem precisa deles chama `garantir_modelos_iniciais()`.

**Migration desaplicada contamina a sessão inteira.** O sintoma é `relation ... does not exist` num
arquivo sorteado, longe da causa. Antes de investigar qualquer erro estranho, confira
`manage.py migrate --check`.

## As armadilhas caras

**O modo padrão da suíte não é confiável — rode contra PostgreSQL.** Sem variável nenhuma, a
suíte cai para SQLite: **35 falham, ~8087 passam, 253 são puladas e 1 erro** (medido em
2026-09-28). Todas deveriam ter sido puladas e não foram, e a causa se reparte em três — o achado
original ([doc/achado-suite-em-sqlite.md](doc/achado-suite-em-sqlite.md), de 09/09) nomeava só a
primeira, quando eram 21:

| Quantas | Por que |
|---|---|
| 14 | SQL que só o PostgreSQL entende — `near "DISABLE": syntax error`, de `ALTER TABLE ... DISABLE TRIGGER` |
| 9 | a mensagem do SQLite não nomeia a constraint, e o `pytest.raises(match=...)` não casa |
| 11 | garantia que o SQLite não tem — gatilho ausente (`DID NOT RAISE`, 6), transação que não tranca (3) e erro de constraint que escapa cru (2) |

A 35ª falha e o erro são de outra natureza: conexão do SQLite que ninguém fechou, acusada pelo
`ResourceWarning` — que o `pyproject.toml` promove a erro — no caso que por acaso estiver rodando
quando o coletor de lixo passa. É o acoplamento do parágrafo seguinte.

**O total neste modo não é reprodutível, e o `~` acima é literal**: duas execuções seguidas de um
mesmo commit, em 09/20, deram 7211 e 7212 passando, com 1 e 2 erros. Cinco falhas do `portal` não
se repetiram ao rodar os mesmos arquivos isolados, e não há plugin de ordem aleatória instalado —
de modo que há acoplamento entre casos que só aparece aqui. Não investigue por este caminho: a
repartição acima é o que importa, e nenhuma das três colunas é defeito de produto.

**Ao atualizar estes números, atualize as falhas e os pulados junto — e desconfie se as falhas
mudarem.** As três causas são do vendor e não do produto, e teste novo bem escrito não entra
nelas: falha mexendo é sinal de que alguém escreveu SQL de PostgreSQL num caminho que antes não
tinha. Os pulados são outra coisa: **sobem sempre que entra teste que só o PostgreSQL verifica**, e
é o esperado. Entre 09/21 e 09/28 foram de 243 a 253, e os dez foram conferidos um a um — cinco da
lista exigida da `044` (`test_lista_exigida_imutavel.py` e `test_lista_exigida_concorrencia.py`),
dois em `test_database_permissions.py`, parametrizado por `TABELAS_APPEND_ONLY`, que ganhou uma
tabela, e três em `test_imutabilidade_do_historico.py`, do gatilho que o `ValorDeFato` recebeu.

**Para saber de onde veio uma diferença, compare listas, não totais.** Rode `pytest -q -rs` nos dois
commits e agrupe os `SKIPPED` por arquivo e motivo, sem o número da linha, que muda entre eles. As
falhas se comparam classificando cada uma pela mensagem. Foi assim que se viu que a repartição
anterior desta tabela, de 09/21, dizia 5 e 3 onde o mesmo commit tinha 6 e 2 — erro de
classificação daquela medição, e não mudança de código.

O CI não vê nada disso, porque só roda contra PostgreSQL.

Contra PostgreSQL a suíte fecha em **14638 passando e 14 pulados, sem falha** (medido em 2026-11-02, sobre a `main` em `4dbc5872`, com o grupo `assistente` instalado e **sem** o `navegador`, 4 workers, em 569s). Os 14 são os doze descritos abaixo para quem tem o grupo `assistente` — 10 do vocabulário, a recusa por vendor e o E2E da Caixa —, mais os **dois** arquivos de jornada no navegador — `tests/navegador/test_jornadas_de_acesso.py` (107) e `test_jornada_de_unidades.py` (110) —, que pulam sem o grupo `navegador` (a `192` acrescentou um terceiro, `test_jornada_do_comunicado.py`, e a `194` um quarto, `test_jornada_da_suspensao.py`, que também pulam sem ele e que esta medição, de 02/11, não conta); com os dois grupos, como no CI, são 12. A medição anterior, de 21/10 em `e869d7a2`, dava 12775 e 12, e teve **uma falha, que não é defeito**: o teste de tempo da ocupação, que oscila com 4 workers e passa isolado — ver *Um teste de tempo oscila sob carga*, adiante. Sem o grupo há um pulado a mais, o da `071`: a contagem real de tokens, que pula sem a biblioteca `tokenizers` — ela é do grupo opcional `assistente`, e não de desenvolvimento; com o grupo instalado, ela roda, e o CI o instala desde 14/10 (`uv sync --extra dev --extra assistente`), de modo que lá são doze pulados. **A `097` acrescentou um** — a conferência da vaga acrescida entrou na varredura de vocabulário e não usa «geração» —, e na worktree dela, sem o grupo, a suíte fechou em 12677 passando e 13 pulados (21/10, 4 workers, 437s). Os
treze — doze com o grupo — são deliberados, e se repartem em quatro: **10** são pares *termo × template* que
`test_vocabulario_da_composicao.py` pula quando a tela não usa aquele termo em texto visível; **1**
é a recusa por vendor, que só aparece fora do PostgreSQL; **1** é o E2E contra o serviço real da
Caixa, atrás da chave `SORTEIO_E2E_FONTE_REAL`; e **1** é a contagem real do tokenizer. A recusa por
vendor e o E2E estão nomeados em
[doc/achado-fonte-real-do-sorteio-sem-gatilho.md](doc/achado-fonte-real-do-sorteio-sem-gatilho.md).

Para chegar lá é preciso o **par**:
`TEST_DB_ENGINE=postgresql` **e** `DB_USER`. Só o primeiro cai para SQLite; só o segundo tenta
conectar como a role de runtime, que não pode criar banco de teste. Nenhum dos dois casos avisa. Com
`DB_RUNTIME_USER` no ambiente, as settings o preferem a `DB_USER`, e então é ele que precisa ser o
superusuário — é o que o `make test-pg` faz, a partir do `POSTGRES_USER`.

**A suíte roda em paralelo, e leva ~10 minutos com 4 workers — 600s, contra 1441s em série** (medido
em 2026-10-17, em `a41b67c0`). O `make test-pg` e o CI passam `-n 4 --dist worksteal`; cada worker
cria o seu banco, `test_<DB_NAME>_gwN`, com os seus gatilhos e privilégios. **O `worksteal` é o que
rende**: com a distribuição padrão os mesmos 4 workers deram 1057s, porque três ficavam ~6 minutos
ociosos esperando o quarto. E 8 workers deram 549s — quase nada a mais, porque o WAL e o disco do
cluster são um só, e cada caso transacional fica ~1,8× mais caro em companhia. Para o caso que só
falha junto de outros, `make test-pg PYTEST_WORKERS=0` volta ao serial. As medições estão em
[doc/estudo-paralelizacao-da-suite.md](doc/estudo-paralelizacao-da-suite.md). No CI, o primeiro run
paralelo levou 836s de pytest e 14m35s de job, contra 1729s a 2856s em série — o runner varia muito.

**No CI, a suíte roda em oito fatias, cada uma num runner com o seu PostgreSQL** (três até 29/12).
`tests/fatias.py` reparte pelo hash do nodeid (`-p tests.fatias --fatia=K/N`, chamado por
`python -m pytest`); o lint é job próprio, e o job `test` é só o veredito das fatias. Uma falha que
aparece numa fatia e não na suíte local inteira é acoplamento entre casos: rode a fatia. **Depois do
merge, a `main` só roda a suíte se a árvore dela for diferente da que o PR testou**: atualizada a
branch e verde o PR, o run da `main` fecha em cerca de um minuto, com as fatias puladas, e está
certo — o resumo do job `arvore` aponta a run que verificou. As medições estão em
[doc/estudo-tempo-do-ci-2026-12-29.md](doc/estudo-tempo-do-ci-2026-12-29.md).

**Várias sessões rodando a suíte ao mesmo tempo multiplicam o tempo de todas.** Em 11/11, com outras
três suítes no mesmo cluster, a de uma worktree levou 55 minutos, e quatro casos de menos de um
segundo levaram ~7 minutos cada, parados atrás do `DROP DATABASE` do fim de outra suíte. Sozinha, a
mesma árvore fechou em 8. Enquanto trabalha, rode o diretório que a mudança toca; a suíte inteira, uma
de cada vez, ou o CI.

**Um teste de tempo oscila sob carga.**
`tests/performance/test_ocupacao.py::test_a_apuracao_cabe_no_dobro_do_tempo_da_emissao_da_ordem`
exige que a apuração de um recorte custe no máximo o dobro da emissão da ordem, e os dois tempos são
de poucos milissegundos: com 4 workers dividindo o cluster, um pico qualquer passa do teto. Em 21/10
ele falhou uma vez na suíte paralela (0,0115s contra 0,0038s) e passou seis de seis isolado, com e
sem a `097`. A falha cai justamente quando um PR mexe na ocupação, e parece regressão. Antes de
recusá-lo, meça a razão isolada nos dois commits, várias vezes —
`PYTEST_ADDOPTS="tests/performance/test_ocupacao.py -k dobro" make test-pg PYTEST_WORKERS=0`, e com
`RAZAO_MAXIMA` zerada numa cópia descartável o teste imprime os dois tempos. Ali, oito rodadas deram
razão de 0,88 a 1,49 com a `097` e de 0,64 a 1,06 sem ela, longe do 2,0. Uma rodada sob carga não é
sinal; uma distribuição que se desloca é.

**A preparação do banco não tem nada com o tempo.** Criar o banco de teste e aplicar as 80
migrations — hoje são 108, com a coluna da `121` — custa **~2 segundos**, medido em 2026-09-20, isolando a preparação com
`--reuse-db` sobre um caso só. O custo está nos casos transacionais: **3108 dos 11 468 coletados,
27%, e 79% do tempo em série** (medido em 2026-10-17). Eles não podem terminar em `ROLLBACK`, e o
Django limpa depois de cada um truncando as tabelas e refazendo o `post_migrate` — só essa limpeza
é 44% da suíte serial. A versão de 09/28 deste parágrafo contava 2599 de 8375; a de 09/20 contava as
declarações de `transaction=True` como se fossem casos e concluía "~10%" — uma marca de classe ou de
módulo alcança todos os casos abaixo dela. Não é desleixo de quem os escreveu: é consequência de as
garantias deste sistema morarem no banco — gatilho append-only, privilégio ausente e
`select_for_update` que realmente tranca não são observáveis dentro de uma transação que vai ser
desfeita.

**A limpeza depois de cada caso transacional não é a do Django** desde 10/17. O `tests/conftest.py`
apaga por `DELETE` só as tabelas com linha, com `session_replication_role = replica` naquela
transação — que desliga os gatilhos de chave estrangeira e os append-only só durante a limpeza —, e
só emite o `post_migrate` quando `django_content_type` ou `auth_permission` mudaram. Em 11/11 a suíte
foi de **831s com `TRUNCATE` a 456s e 507s com `DELETE`** (−39% a −45%, mesma máquina livre, mesmo
resultado caso a caso). **O preço é a ordem física das linhas**: num heap que já teve linha apagada,
o PostgreSQL deixa de ler na ordem de inserção, e consulta sem `ORDER BY` completo, que passava por
sorte, falha **no meio da suíte e não sozinha**. É defeito da consulta — foi assim que
`situacoes_do_candidato` ganhou desempate. Desconfiou da limpeza? `LIMPEZA_POR_TRUNCATE=1` volta ao
`TRUNCATE` (e é o caminho sem superusuário); `LIMPEZA_INTEGRAL=1` devolve a do Django. As medições
estão em [doc/estudo-limpeza-dos-casos-transacionais.md](doc/estudo-limpeza-dos-casos-transacionais.md).

**`--reuse-db` não economiza nada, e já foi medido — não repita o experimento.** Duas rodadas com a
bandeira ligada deram 670s e 686s, contra 733s sem ela; e a segunda, que **reusava** o banco, saiu
mais lenta que a primeira, que o **criou**. A variação entre rodadas idênticas é de ~60s, uma ordem
de grandeza acima do que a bandeira poupa. Ela trocaria 2 segundos por um banco que envelhece em
silêncio quando uma migration muda.

**Um banco de teste por worktree.** Suítes paralelas disputam `test_processo_seletivo` e se
derrubam. Passe um `DB_NAME` próprio quando houver mais de uma sessão. Os workers de uma mesma suíte
não precisam disso — o sufixo `_gwN` já os separa —, mas duas suítes com o mesmo `DB_NAME` geram os
mesmos `_gwN` e voltam a se derrubar. Os papéis de conformidade de `test_database_permissions.py`,
que são do cluster e não do banco, levam o worker e o `DB_NAME` no nome desde 10/17: com o nome
fixo, os workers se derrubavam ali — 51 erros em 92 casos com `-n 4`.

**Com o `.env` na worktree, `DB_NAME=x make …` não vale.** O `Makefile` faz `include .env` e
exporta: variável do `.env` vence a do ambiente, e o comando roda contra o `DB_NAME` do arquivo — em
15/11 um `DB_NAME=ps_176_demo make preparar` migrou o banco de desenvolvimento `processo_seletivo`, e
as suítes caíram em `test_processo_seletivo_gwN`, o banco que o parágrafo acima diz para não
disputar. Passe como variável do `make`, que vence o `include`: `make test-pg DB_NAME=ps_176`.

**`/gestao/` não abre sem o seletor de identidade.** Sem `INTERFACE_SELETOR_IDENTIDADE=true` o
runserver local devolve 503. Ele deixa qualquer pessoa declarar quem é, e produção recusa subir com
ele. Desde a `075`, desligá-lo também **derruba a sessão de demonstração já aberta** — ligar de novo
não a traz de volta —, e a vitrine deixa de oferecer "Área de gestão". O portal do candidato **não** precisa de `PORTAL_IDENTIDADE_DEMO`: a tela que a chave
habilitava saiu na `010`, e o candidato entra por código enviado ao e-mail. A chave sobrevive só
como armadilha — `production.py` recusa subir com ela ligada (`portal/identidade.py`,
`provedor_de_demonstracao`, que ninguém chama).

**Integrar a comissão basta para entrar (249), e quem entra só por ela vê só os Processos dela.** O ator vem sem permissão e com
`so_pela_comissao`, lido a cada ação em `acessos.acesso_da_pessoa`: nada é gravado como papel. Quatro armadilhas: **tela nova que liste
Processo ou Edital da unidade** passa por `leitura_do_nao_publicado`, ou mostra a unidade inteira a quem só avalia; `vigentes()` diz o que não foi
revogado, e quem pergunta "essa pessoa atua?" usa `que_valem()`, que tira a suspensa; a suspensão **na unidade** é outra tabela, e não a
institucional; e o seletor de demonstração não tem vínculo nem suspensão, de modo que acesso só se verifica pela entrada institucional
(`tests/homologacao`).

**Um papel vale na unidade ou num Processo só (259), e `vigentes()` só responde pela unidade.** O do Processo sai de `acessos.nos_processos()`, e os dois juntos, de `em_vigor()`. Três
armadilhas: comando novo de um papel de `PAPEIS_NO_PROCESSO` diz o objeto a `require_permission` (`edital_id=…`), ou quem só tem o papel no Processo é recusado, e a suíte reprova; página que mostra
vários Editais pergunta por `ator.no(edital.processo_id)`, porque `ator.can` responde pelo Processo da rota; e formulário da gestão de acessos leva o campo `unidade`, sem o qual o envio é recusado.

**Comissão e Alocação por Etapa são uma página só, a Equipe do Processo (250).** A rota continua se chamando `interface:comissao`, no
endereço `/processos/<id>/equipe`. Quatro armadilhas: a página **não decide**, reúne comandos numa transação (`comissoes/application/equipe.py`,
`avaliacoes/application/substituicao.py`), e avaliação só muda de pessoa pela distribuição, que é quem confere impedimento, exposição e agenda;
os painéis são partes de um formulário reenviado inteiro, e quem o browser diz ter escolhido é reconferido a cada envio, de modo que campo novo do
painel volta no `POST` ou se perde; a consulta da página é presa por `tests/performance/test_comissao_em_escala.py`; e "pessoa apta" é a alocada com conta
e sem suspensão, em `interface/equipe.py::apta`.

**Os avisos aos candidatos (066) não saem no clique.** A confirmação grava o aviso e responde; quem
envia é `manage.py despachar_avisos`, que em produção roda num timer a cada minuto e, em
desenvolvimento, **ninguém roda por você**: rode-o à mão depois de confirmar, e a mensagem sai no
terminal **do comando**, e não no do `runserver`. A chave `AVISOS_AOS_CANDIDATOS` vem **ligada
por padrão em todo ambiente** desde 15/11, por decisão do usuário
([doc/decisao-avisos-ligados-por-padrao-2026-11-15.md](doc/decisao-avisos-ligados-por-padrao-2026-11-15.md));
antes, produção a herdava desligada à espera da validação de LGPD. Ela vale para todas as origens —
resultado, chamada, pendência, agenda e, desde a `214`, a convocação publicada, que avisa sozinha cada convocado —, e quem precisa desligá-la num ambiente sem correio pronto
põe `AVISOS_AOS_CANDIDATOS=false`. **O e-mail do resultado da convocação (156, 225) tem chave própria**,
`AVISOS_DE_DESFECHO`, que só vale com a geral ligada, e vem ligada em todo ambiente desde 26/12
([doc/decisao-aviso-do-desfecho-ligado-2026-12-26.md](doc/decisao-aviso-do-desfecho-ligado-2026-12-26.md)). **O destinatário de um aviso pode não ser um
candidato** (179, 225): no da programação de quem avalia, `DestinatarioDoAviso.inscricao` é nulo e vem o
`membro`; leitor novo que não filtre a origem precisa tratar os dois. **O lembrete da convocação (213) é o
único e-mail sem gesto humano**: o próprio `despachar_avisos` o gera, às 9h do segundo dia antes do
vencimento. O link dos e-mails sem requisição sai do primeiro nome **público** de `DJANGO_ALLOWED_HOSTS`, e
produção recusa subir com os avisos ligados e nenhum nome público.

**Rota nova da gestão com `edital_id`, `processo_id` ou `retificacao_id` nasce fechada a quem não lê o não
publicado (112).** Quem decide é um middleware, `interface/porta_do_nao_publicado.py`, antes da view: sem
`rascunho:ler`, o Edital nunca publicado responde 404, igual ao inexistente. Para a comissão ou o auditor
abrirem a rota antes da publicação, o nome dela entra em `BASTA_A_EXISTENCIA`. A porta só lê o caminho: rota
que receba o Edital por query ou formulário chama `exigir_a_leitura` por si. Teste que abre rascunho com
auditor, julgador ou ninguém recebe 403 ou 404: troque a identidade, não a regra.

**Os comunicados do Edital (192) e a suspensão e a retomada das inscrições (194) estão ligados em
todo ambiente, produção inclusive, desde a liberação de 17/12/2026.** As chaves
`COMUNICADOS_DO_EDITAL` e `SUSPENSAO_DAS_INSCRICOES` nascem `true` em `base.py` **e** em
`production.py`; até ali produção as herdava desligadas, à espera da L-1 (uma **suspensão real**: sem
ela, a saída mais rápida para "suspender as inscrições" seria escrever um comunicado — e o sistema
continuaria recebendo) e da L-2 (o documento publicado com dado pessoal exposto, a G-2). A L-1 se
cumpriu com a `194` (`Q-SUS-10`, decidida na liberação) e a L-2 pelo aceite escrito do risco, que o
usuário estendeu ao motivo da suspensão (`QE-4` da 194); **a G-2 continua sem decisão** — ver
[doc/liberacao-dos-comunicados-2026-12-16.md](doc/liberacao-dos-comunicados-2026-12-16.md). Desligada
num ambiente, a chave dos comunicados tira as ações da gestão (as rotas respondem 404) e deixa os
publicados no portal; a da suspensão **só tira as ações** (FR-9693): uma suspensão já publicada continua
parando o recebimento, e o portal continua dizendo "suspensas". Três armadilhas: o comunicado **não
passa** por `ensure_processo_accepts_changes` — a exceção do Processo encerrado (G-1) mora no guardião
próprio, `comunicados/domain/estado.py`, e nenhum outro ato a herda —; **nenhum app do domínio pode ler
o comunicado** (FR-9402): `tests/test_dependencia_do_comunicado.py` recusa todo import de
`processo_seletivo.comunicados` fora da lista de apresentação; e a régua do período,
`periodo_de_inscricoes`, **exige** a suspensão aberta como parâmetro, sem padrão: um chamador novo que a
esqueça é `TypeError`, e não uma tela dizendo "abertas" com o recebimento parado.

**A renúncia à vaga (208) vem ligada em desenvolvimento e desligada em produção, e ligá-la lá pede
duas variáveis.** `RENUNCIA_A_VAGA=true` sozinha faz produção recusar subir: `RENUNCIA_A_VAGA_VALIDACAO`
precisa citar o registro das respostas institucionais (as perguntas ● da spec). A chave governa o que
se **grava** — o alcance da desistência em todas as listas do curso, a desistência depois do aceite e a
oferta no portal —, e nunca o que se lê: desligá-la não desfaz nada. Três armadilhas: a desistência
expressa grava efeito de alcance `PERFIL`, que `efeitos_do_recorte` devolve em **toda** lista do curso,
e só `ocupantes_da_ampla` o ignora (sem isso a cotista voltaria à reservada e tiraria a vaga de quem a
ocupa); o acervo não é relido, e `manage.py inventariar_desistencias` lista as que valem só na própria
lista; e uma desistência que vale para o curso não se sucede por outro desfecho.

**Os eventos de conversão ao ifes-ads (210) saem de um app que ninguém importa, e a chave vem
desligada em todo ambiente.** `integracao_ifes_ads` **lê** os atos já gravados (edital publicado,
retificado, encerrado ou cancelado; inscrição enviada ou cancelada; convocação; desfecho) e os envia
por `manage.py enviar_eventos_ao_ifes_ads`, que em produção roda no timer `ps-ifes-ads` a cada
minuto. Nenhum ato do GPS chama a integração, e `tests/test_integracao_ifes_ads_e_ponta.py` recusa
qualquer import dela fora do próprio app: uma falha do ifes-ads nunca desfaz uma inscrição. Três
armadilhas: **o marco `INTEGRACAO_IFES_ADS_DESDE` nasce antes da primeira publicação**, e não no dia
em que se liga a chave, porque atos anteriores a ele nunca são enviados; **a descoberta é por
anti-junção** contra as tabelas de origem, sem marca d'água, então um ato novo de um tipo novo pede
uma consulta nova em `application/descoberta.py`, e não um gancho no ato; e **o segredo é lido do
arquivo a cada execução** e nunca vai a log, erro nem registro, de modo que trocá-lo não pede
reinício. Ligada sem URL, segredo ou marco, produção recusa subir. Em desenvolvimento, os testes de
`tests/integration/integracao_ifes_ads/` sobem um servidor do contrato em `127.0.0.1`, com a
assinatura e a janela do ifes-ads (`servidor.py`).

**O diagnóstico do ambiente (222) também é um app que ninguém importa, e toda rotina agendada passa a
ter de dizer que rodou.** `diagnostico` lê as outras apps e roda vinte e oito verificações só de
leitura, consolidadas num veredito e em oito capacidades do GPS; quem as chama é
`manage.py diagnosticar_ambiente [--completo] [--json]`, e o monitor externo lê só o veredito em
`/diagnostico`. Quatro armadilhas: **comando de rotina novo que não chama `diagnostico.rotinas.registrar`
aparece como rotina parada** — "nunca registrou execução" é "não verificado", e sem trabalho a fazer
também se registra; **`diagnostico.rotinas` é o único módulo do app que outro pode importar, e só a
partir de `management/commands/`** (`tests/test_diagnostico_e_ponta.py`), de modo que o que um
comando precisa do diagnóstico entra ali, e não por import do modelo; **nenhum log do app usa
`logger.exception`**, porque a mensagem de uma exceção repete o que o correio ou o diretório
respondeu — use `domain/erro.sem_mensagem`; e **a suíte conecta como superusuário**, que pode alterar
toda tabela, de modo que a verificação dos registros imutáveis dá falha e o veredito dá
"comprometido" fora de `como_producao()`. As tolerâncias, os limites e a dependência das capacidades
são constantes do código, conferidas contra `specs/222-diagnostico-do-ambiente/contracts/verificacoes.md`:
a tabela e o código mudam no mesmo commit. As duas tabelas do app **não** são append-only e não
contam no `M`. Os scripts `ps-*` e as unidades do systemd moram em `implantacao/`, e o manual aponta
para eles: mudou um, mude o outro.

**A tentativa recusada do candidato deixa registro, e é a view que o faz (235).** O ato novo do portal que tenha prazo ou consequência vai dentro
de `with tentativas.observar(...)`: a recusa desfaz a transação do comando, e o registro só sobrevive fora dela. Cinco armadilhas: **nada do
certame lê o app `apoio`** (`tests/test_apoio_nao_decide.py`), porque o registro tem prazo e pode falhar; **mensagem nova fora da
fila, a quem for, sai por `envios.enviar`**, com um tipo e uma frase em `apoio/domain/nomes.py` e uma linha na matriz da `239`: a suíte recusa o envio direto; o registro nunca leva o que a pessoa digitou nem nome de arquivo; o
pedido de código dura até o prazo de guarda, e a limpeza diária só lhe tira os resumos; e o log leva a correlação de toda linha escrita dentro de
uma requisição, com o código de referência da página de erro nas de erro — `raise_request_exception = False` no cliente de teste mostra a página.

**A jornada de inscrição (266) mede do clique em "Inscrever-se" ao envio, e nada do certame a lê.** A app `jornada_de_inscricao` grava pelo portal (`coleta.py`), a limpeza diária tira a ligação com a
pessoa trinta dias depois do último movimento (`fechamento.py`), e só o Relatório do Edital a mostra; em produção nasce desligada, até o encarregado de dados responder. Cinco armadilhas: **quem abriu e quem
enviou se conta pela inscrição**, nunca pela jornada, e a inscrição sem jornada baixa a cobertura (com menos de 95% não há taxa) — cenário de teste que cria inscrição sem clicar mostra o aviso, e não números;
passo novo entre o clique e a inscrição ganha uma chamada em `coleta.py`, fora de qualquer transação, e uma etapa em `models.py::Etapa`, cujos números são gravados; a fechada é **outra** linha, e o banco a recusa com
pessoa, pedido ou instante; "não avançou" só se diz depois do fim das inscrições; e são jornadas, e não pessoas.

**A tela da inscrição diz cada coisa uma vez (288), e frase nova ali precisa de motivo.** O inventário do que fica, com o dano de cada corte, está
em `specs/288-inscricao-enxuta/research.md`. Três armadilhas: o bloco de documentos volta sozinho do servidor (`_bloco_de_documentos`) e leva a
caixa da situação junto, de modo que o que ela mostrar precisa estar nos **dois** contextos; o texto do Edital não se encurta, só se recolhe depois
de anexado; e teste que procura um dado na página não pode casar com o exemplo do campo — um deles passava lendo o telefone do `placeholder`.

**O Requerimento de Matrícula é uma página por parte (246), e `GET` sem parte abre onde falta algo.** Teste que
procura um campo ou a declaração na página abre a parte dela (`?parte=contato`, `renda`, `conferir`) e grava antes o que
a conferência exige; no navegador, `percorrer` e `preencher` (`tests/navegador/test_jornada_do_requerimento.py`) fazem o
caminho. Campo novo entra numa das tuplas de `portal/requerimento.py` e no template da parte. O script pede a resposta em
dados (`X-Sem-Recarregar`): ação nova dessa página que devolva HTML a ele aparece à pessoa como falta de internet.

**A base de CEP vem com o sistema (245), e responde também na suíte.** É o arquivo
`requerimentos/dados/ceps.zip`, lido por faixa a cada consulta: não há tabela, carga nem rotina, e
ninguém roda nada no servidor. Trocar os dados é rodar `backend/scripts/atualizar_base_de_cep.py` na
máquina de quem desenvolve e entregar o arquivo num PR. Duas armadilhas: caso que grava um CEP real tem
o município e a UF **trocados pelos do CEP**, e quem precisa do endereço digitado usa CEP vazio ou
`sem_base(monkeypatch)` (`tests/fixtures/cep.py`); e, na jornada de navegador, município e UF ficam
fechados depois do CEP — `preencher`, de `tests/navegador/test_jornada_do_requerimento.py`, já trata.

**A página do diagnóstico (224) só abre na entrada institucional, e a mensagem de teste é a décima
terceira situação de envio.** "Diagnóstico do ambiente" fica na gestão, ao lado de Unidades e do
Assistente do Edital, com a permissão `ambiente:diagnosticar` do Administrador institucional; com o
seletor de identidade a página recusa, e o caso de uso recusa de novo — os gestos pedem uma pessoa
do registro, e não só um ator com a permissão. **Abrir a página só lê**: o veredito, as capacidades e
o que pesa neles vêm de `leitura.consolidada`, e nem a view nem o template refazem a conta. Cinco
armadilhas: **um módulo só de `interface` importa `diagnostico`**, o `diagnostico_do_ambiente.py`, e
`tests/test_diagnostico_e_ponta.py` o nomeia — um segundo reprova; **`diagnostico/application/mensagem_de_teste.py` é o único módulo do app que envia**, e o
mesmo guardião recusa que o catálogo, as sondas, a execução e as rotinas o importem (a limpeza das
mensagens mora em `rotinas.py` por isso); **o correio da suíte é o `locmem`, que "não entrega a
ninguém"**, e ali o teste nem é oferecido — quem testa o envio usa a fixture `correio_falso`, um
servidor de verdade em `127.0.0.1` (`tests/fixtures/correio_falso.py`); **a entrada institucional
grava o evento dela na trilha**, de modo que o teste de tela que conta eventos filtra por
`operation__startswith="ambiente."`; e **a leitura consolidada traz o catálogo inteiro** — a
verificação que só roda na completa e nunca rodou entra como "não verificado" e pesa no veredito da
página, que por isso pode ser "não comprovado" com a contínua dizendo "pronto" no `/diagnostico`. Os
números da página (5 minutos
entre pedidos, 3 mensagens por hora, 7 dias de validade) foram confirmados pelo usuário em 24/12/2026
(`diagnostico/domain/limites.py`), que no mesmo dia mandou **cortar o relatório em PDF**: o anexo do
checklist é a saída do comando.

**A central de captação (232, 233, 234) tem três portas, e nenhuma é o proxy.** Mora em `/gestao/central-de-captacao/`, na app `captacao`, que ninguém importa (a
rota entra por `include`); vem ligada em desenvolvimento e desligada em produção (`CENTRAL_DE_CAPTACAO`). A pessoa entra com `captacao:consultar`, do papel
Captação e do Gestor, e vê só a unidade dela; a TV, que é um aparelho e não uma pessoa, entra pelo link que o Gestor cria na tela (`captacao/televisoes.py`), cuja
chave vira cookie e sai do endereço, e alcança só a unidade do link; e o convidado entra pelo código que chega ao e-mail dele, e vê todos os Editais em que aquele **e-mail** tem convite vigente, relido no banco a cada consulta (`captacao/convites.py`).
Quem preside vê os Editais do Processo dele, sem convite. Sete armadilhas: teste que lê os dados precisa de uma das três (`entrar_como_televisao`); **a chave da TV só existe na
resposta à criação** — a tela a mostra sem redirecionar, porque a sessão mora no banco, e quem a grava em sessão, log ou trilha quebra a FR-13605 —; a primeira consulta de cada
minuto de uma TV grava o instante dela, a única escrita de uma leitura do painel, e por isso conta uma consulta a mais; a seleção encerrada fica
30 dias no painel, menos no da televisão (`encerradas`, em `leitura.ler`); o retrato só traz agregados, e campo novo nele é dado exposto num
corredor — `tests/captacao/test_central.py` procura nome, CPF, protocolo e instante de envio —; a localidade pequena se soma **no servidor**, com a omissão
complementar do relatório (`100`); e a barra de progresso leva a largura em `data-largura`, porque `style` no texto é recusado pela política de conteúdo e a
barra sai cheia, sem erro no servidor.

**O Apoio ao atendimento (236) só lê, e pergunta às regras do portal em vez de repeti-las.** Mora em `/gestao/apoio-ao-atendimento/`, na app `apoio`, para o Gestor e o papel
próprio (`apoio:consultar`). Cinco armadilhas: **o alcance é a inscrição na unidade**, porque a conta do candidato não tem unidade, e quem só tem inscrição noutra responde 404
igual ao inexistente; o que a pessoa pode fazer sai de `apoio/application/possibilidades.py`, que chama as funções do portal — ato novo do portal com prazo ganha ali uma
linha, e a frase dele, em `apoio/domain/frases.py` (operação da trilha fora de `ATOS_DA_PESSOA` não aparece na linha do tempo, e motivo sem frase aparece como código); a página da
equipe monta o ator da pessoa e chama `atividades.ler`, e não abre sessão em nome dela; o termo da busca fica na sessão, e nunca no endereço; e a folha é
`interface/telas/apoio.css`, porque o nginx só serve as pastas de estáticos que o §14 do manual nomeia, e os templates, `interface/apoio/`, onde os guardiões os leem.

**O Apoio mostra a situação do portal, e não uma tradução dela (247).** O bloco "Sua situação" sai de `ler_a_situacao` (`portal/views.py`), do modelo `portal/_situacao_da_inscricao.html` e da folha
`shared/situacao.css`, os mesmos nas duas telas: no Apoio, com `consulta=True`, link vira texto. Cinco armadilhas: **situação nova no portal** precisa de linha em `portal/situacao.py::TOM` e em `apoio/domain/natureza.py`, e
a suíte reprova a que faltar; link novo no bloco precisa do ramo de `consulta`, ou leva quem atende à conta da pessoa; **o nome da lista reservada não chega ao Apoio** até a instituição autorizar, e texto novo da página
passa por `apoio/domain/exposicao.py`, inclusive o que vem de documento, etapa, aviso e história; `shared/leitura_unica.py` guarda leituras só enquanto a página abre, e **nenhum comando o usa** — função marcada com `uma_vez` recebe
registro ou valor simples, e com conteúdo ela roda sempre —; e a história só mostra ato que a pessoa já vê no portal.

**O e-mail que saiu da conta não a abre mais, e a recuperação de acesso (237) é a única porta sem ele.** A regra mora em
`identidade/application/associacao.py`: o endereço gravado numa inscrição só alcança conta **sem** e-mail provado, ou com recuperação aprovada. Cinco armadilhas: **quem envia ao candidato pergunta a `endereco_da_inscricao`**, e nunca lê
`inscricao.email`, que é o da época (`tests/unit/inscricoes/test_quem_le_o_email.py` reprova o leitor novo); o destino de um aviso na fila se relê a cada tentativa, e o que se mostra é `para_onde_foi`, e não `endereco`; **a sessão do portal guarda
o instante da prova do e-mail**, e `abrir_sessao` o exige — com o de agora, um convite deixado aberto noutro computador entraria depois do corte; todo ato que muda credencial trava a conta **antes** delas; o requerimento assinado (240) é o único arquivo que a recuperação recebe, e a cópia de documento é recusada; e, nos testes,
`identificar` volta a acrescentar o e-mail da fixture à conta que já o perdeu.

**`nome` é como a pessoa é tratada, e `nome_civil` é a exceção (243).** Na conta e na inscrição, `nome` é coluna **calculada pelo banco**: o nome social, ou o civil de
quem não tem. Tela, lista, e-mail e consulta novas leem `nome` e nascem certas; quem lê `nome_civil` declara por quê em `tests/unit/identidade/test_quem_le_o_nome_civil.py`. Cinco
armadilhas: **gravar em `nome` é recusado** (o Django o ignoraria em silêncio), e cenário de teste grava `nome_civil=`; `nome_social` é a única coluna que muda na inscrição enviada, o
gatilho só aceita o valor que a conta tem, e quem a grava é `identidade/application/nome_social.py`; **o que se publica guarda o nome com que saiu** — participante do sorteio, horário da
agenda, conteúdo do ato —, e reler a inscrição para mostrar um publicado muda o publicado; comprovante que mostra o próprio resumo usa o nome que valia no ato (`valia_em`); e o Apoio não
vê o civil, nem a linha do tempo dele diz que há nome social.

**O vencimento não prova que a pessoa deixou de atender (211).** O lote do não atendimento só alcança
quem devia algo **pelo GPS** nesta chamada e nada enviou; o registro um a um é recusado a quem respondeu,
sem marca que dispense, e o aceite, a quem não enviou o Requerimento que o Edital exige. Três armadilhas da
suíte: o cenário comum da convocação (`cenario_do_77`, `montar_cenario_da_convocacao` sem `documentos`) nada
pede pelo sistema, e ali o lote alcança **zero** — teste do lote precisa de `documentos=` com um item na
convocação; não atendimento registrado nesse cenário leva `outros_canais=True`; e quem quer só fechar a
chamada num Edital com requerimento usa o indeferimento, e não o aceite. `manage.py
inventariar_desfechos_sem_lastro` lista, sem gravar, os desfechos anteriores que a regra não deixaria nascer.

**O motivo de uma posição sai do par, e não da marca gravada (228).** `PosicaoNaOrdem.desempate` marca o último critério que separou
alguém **no grupo**; com três empatados, ele pode não ser o que separou a pessoa de quem está à frente. Quem dá o motivo é
`classificacao/domain/explicacao.py`, e tela nova o pede a `classificacao/application/explicacao.py`, em vez de ler a marca. Três
armadilhas: `None` ali quer dizer que a ordem refeita não bateu com a mostrada, e a página avisa em vez de explicar; no ato antigo, tudo
sai da versão e dos resultados que ele citou, e quem não chegou, dos registros até a data dele; e a faixa **prevista** só existe
antes do corte — sobre um ato emitido, só se mostra a faixa que alguém definiu.

**O aceite de quem já teve tudo conferido se registra em lote (251), e uma regra só diz quem entra.** Ela é `o_aceite_em_lote_alcanca`, em
`convocacao/domain/atendimento.py`: o quadro, o índice, "Minhas atividades", a página e o comando perguntam ali. Quatro armadilhas: **"pronta" não
basta**, e o que depende das vagas e das outras listas vem anotado por `leitura_do_recorte` em `impedimentoDoRecorte` — linha montada à mão não o tem —;
a assinatura é por pessoa, e campo novo que a página mostre dela entra em `_resumo`; as caixas de quem está no prazo têm outro nome (`no_prazo`) e só
valem com `incluir_no_prazo`; e, na suíte, semear mais convocadas do que vagas tira todas do lote.

**A vaga reservada e a lista vazia esperam quem falta (265).** A ocupação que cederia vaga pelo saldo é recusada enquanto alguém da lista puder ocupá-la
(`ocupacao/application/pendencias.py`), e a classificação sem ninguém, enquanto alguém puder chegar a ela (`classificacao/application/lista_vazia.py`). Quatro armadilhas:
quem oferece a ocupação pergunta antes a `emissao.conferir_apuracao`, que é a conta do comando sem gravar; quem ficou fora da faixa **não** segura a vaga, porque isso é a
D-015 da `155`, em aberto; `contexto_do_recorte` devolve o empate da última vaga em `empate`, e não em exceção, e quem
pergunta pela ampla a partir de uma reservada usa `quem_ocupa_a_ampla`, e não `ocupantes_da_ampla`, que estoura; e, na suíte, o cenário por saldo precisa de corte e de
resultado de todos os chamados, ou a apuração é recusada. `manage.py inventariar_atos_antes_da_hora` lista, sem gravar, o que ficou de antes.

**Ninguém é chamado por duas listas do mesmo curso (223).** Quem tem convocação em aberto ou aceite por uma lista do Perfil não recebe
convocação nova por outra, e o segundo aceite do par antigo é recusado. A regra mora em `convocacao/application/noutra_lista.py`, e o
contexto do recorte a traz em `noutraLista`. Três armadilhas: a pessoa impedida **continua na fila**, e quem vem depois só é chamado com a
precedência declarada — o GPS não a pula, porque pular decidiria em que lista ela fica, e isso espera a instituição —; o par de chamadas
em aberto não nasce mais pelo comando, e o teste que precisa dele o monta dentro de `antes_da_223()`, em `tests/fixtures/duas_listas.py`;
e a trava **não** alcança a contagem: a vaga que reverte para a ampla ainda pode contar ali quem já ocupa a reservada.

**A condução da classificação lê o Centro, e não decide precedência (267).** A situação, a ação e as células saem de `interface/agora_na_classificacao.py`, que só escolhe onde mostrar o
que a derivação já disse; os gestos e a conferência continuam os da `049`. Três armadilhas: o corte se chama "Definir quem avança" quando alimenta uma Etapa e "Definir até onde se chama" quando
não, e o nome vem de `conceitos.nome_do_corte` na tela e de `faixa.o_que_o_corte_define` na mensagem do comando, nunca escrito à mão; razão nova na derivação aparece nessa tela, e `_espera`
é quem a traduz; e quando `do_edital` devolve `None` a tela é `_marco_sem_andamento.html`, com os botões de antes.

**O Edital que convoca diz onde publica e como a pessoa atende, ou não publica (217).** São três perguntas que não se deduzem umas das
outras: como se comunica (`callForm`), onde se publica (`callVenue`) e como se atende (`callAttendance`), no degrau 32. **Exigir documento
não é pedir envio**: quem lê a lista da convocação pergunta antes a `LeituraDocumental.recebe_arquivo`, e a forma de uma chamada sai de
`convocacao/domain/forma_de_atender.py`, nunca de outra leitura. Quatro armadilhas: a forma é a da versão que a chamada citou, e o local, o da
convocação vigente; `do_edital` na orientação quer dizer que o texto veio do Edital, e não da comissão; o recebimento presencial é uma
conferência **sem arquivo**, com a marca `recebido_pessoalmente`, e ninguém é cobrado por ele; e, na suíte, `levar_a_publicacao` perdoa o
rascunho que **não traz as chaves**, como o acervo — quem submete por outro caminho e prova outra coisa usa a fixture `de_antes_da_217`,
que não é *autouse*, porque o modelo do GPS, a semente e o treinamento têm de declarar.

**O marco que não diz se cabe recurso não publica (209), e a leitura não o perdoa.** O cartão do
marco tem duas respostas — cabe, em N dias corridos; não cabe pelo sistema —, nenhuma marcada, e a
ausência só existe no rascunho. O Edital **e a Retificação** recusam o conteúdo em que algum marco
cala (`appeal_declaration_required`, que nomeia o marco e o Perfil); conteúdo sem resposta que chegue
à leitura — o de homologação anterior à regra — vale como "não cabe": `admite_recurso` responde
`False`, e só se interpõe com prazo aberto. A declaração de encerramento do prazo, que o definitivo
exigia, deixou de existir: enviada, é recusada. Quatro armadilhas da suíte: `levar_a_publicacao` e
`tests/fixtures/legado.py` respondem "não cabe" no marco que **não traz a chave**
(`com_o_recurso_respondido`), mas a chave presente com `None` é recusada, de propósito; o Edital
publicado em silêncio se monta com `publicando_em_silencio()` ou
`montar_marco(janela_recursal=SEM_RESPOSTA)`; o cenário que recorre pelo comando precisa de
`cabe_recurso()`, senão a fixture cai em `appeal_not_provided` no setup; e, com o prazo aberto,
publicar o definitivo depois pede `envelhecer_a_publicacao` — antes, a declaração fazia as vezes do
relógio. A Retificação de um Edital publicado em silêncio precisa declarar o recurso de cada marco,
mesmo que o motivo dela seja outro.

**As jornadas da gestão de acessos (107) rodam num navegador de verdade, e pedem o grupo
`navegador`.** `uv sync --extra dev --extra navegador` traz o Playwright, e `uv run playwright install
chromium` o navegador. Sem a biblioteca, `tests/navegador/test_jornadas_de_acesso.py` e, desde a `110`,
`test_jornada_de_unidades.py` pulam inteiros — **dois pulados a mais**, como o tokenizer sem o
`assistente` —; o CI instala os dois desde a `107`. Os
casos sobem o `live_server` e uma página de provedor servida pelo próprio teste
(`tests/navegador/provedor.py`): o adaptador continua o provedor simulado da `106`, e nada disso
existe fora da suíte. `make test-navegador` os roda com a janela aberta, para assistir. Duas
armadilhas já pagas: a interceptação do Playwright **não** alcança o destino de um redirecionamento —
por isso a página é um servidor, e não um `page.route` —; e o ORM chamado com o Playwright ativo
deixava uma sessão aberta no banco de teste, que travava o `DROP DATABASE` do fim — a fixture do
navegador fecha as conexões ao sair.

**O piloto do design system (172) acrescenta dois pulados em toda configuração.** A fotografia dos
64 estados (`tests/navegador/test_fotografia_do_piloto.py`) e os bancos da validação com a equipe
(`test_banco_da_validacao_do_piloto.py`) rodam só sob demanda, com `PILOTO_DS_FOTOGRAFIA=<pasta>` e
`PILOTO_DS_BANCO=<pasta>`; sem a variável, cada módulo pula inteiro, com ou sem o grupo `navegador`.
Não são guardiões: gravam a fotografia e o inventário que
`doc/auditoria-design-system-2026-11-14/piloto/scripts/comparar.py` compara. **Duas armadilhas já
pagas:** o contêiner `.piloto-ds` das cinco telas do piloto tira o conteúdo de `main>`, e três regras
comuns (a medida do parágrafo, o respiro antes da seção e a medida da confirmação da P0) deixam de
valer em silêncio — no piloto isso é proposital desde a D-012 (o texto ocupa a largura), e a
folha repõe só o respiro; e o `ps_p0_referencia` ficou para trás das
migrations da `167`, da `168` e da `170` — não o migre, restaure a cópia com
`REFERENCIA_DUMP=<dump> piloto/scripts/montar_banco_da_validacao.sh referencia` (o cabeçalho do
roteiro diz como regerar o dump).

**Os documentos que o GPS compõe são PDF/A desde a `178`, e o veraPDF os confere só no CI.** O job
`pdfa` grava um exemplar de cada um dos dezessete tipos (`tests/pdfa/exemplares.py`; os últimos foram o resultado da Etapa da `185` e a prorrogação da `187`, em 22/12, o comprovante da renúncia da `208` e o Requerimento de Matrícula do setor, da `221`), roda o veraPDF uma vez
sobre o lote e compara o relatório com o nível esperado (`scripts/conferir_o_verapdf.py`). Localmente,
o módulo do lote **pula** sem `PDFA_EXEMPLARES=<pasta>` — **um pulado a mais em toda configuração**, como
os dois do piloto da `172` —, e `tests/unit/publicacoes/test_conformidade_pdfa.py` confere os
acréscimos sem o validador. **Duas armadilhas já pagas:** `render_documento` recusa composição medida
pela Helvetica, porque o arquivo embute a Edital Sans — documento novo usa
`Composicao(metrica=METRICA_DO_EDITAL)` —; e o comprovante da inscrição enviada antes da `178` sai de
`_documento_com_a_helvetica`, congelado, porque o resumo dele já foi mostrado ao candidato: mexer ali
muda o comprovante de quem já se inscreveu (`Inscricao.comprovante_em_pdfa`).

**Os cenários de treinamento (134) não rodam sozinhos, e restaurar não apaga.** Os quatro comandos
(`carregar`, `listar`, `verificar` e `restaurar_cenario_de_treinamento`) exigem
`CENARIOS_DE_TREINAMENTO=true` no ambiente **do comando**, e os que gravam exigem `--banco` igual ao
banco conectado. Restaurar cria a rodada seguinte (`SIM-TREINAMENTO-007-R2`) e cancela a anterior:
nada se exclui nesta base, e um "restaurar" que apagasse esbarraria nos gatilhos. Duas armadilhas já
pagas: **o primeiro uso de uma autoridade congela o cadastro dela** (`usada_em`, FR-1121 da `060`), e
por isso o gerador só usa sozinho autoridade já usada — o instantâneo linha a linha da suíte acusou a
alteração; e a página de acesso da demonstração sugere para cada papel **quem mais o exerceu na
trilha**, de modo que os atores `treino.*` precisam ficar fora das sugestões, como `cand:`. **A exceção
ao "o gerador não concede papel" é uma só** (revisão de 12/11): o C16 e o C17 criam a pessoa
`treino.formalizacao`, sem senha e sem identidade institucional, e lhe concedem o papel Formalização
— quem concede, `treino.acessos`, só existe em memória. A equipe entra com ela pelo campo livre da
página de acesso, marcando Formalização. O roteiro está em `doc/cenarios-de-treinamento/`.

**O serviço de IA (252) se configura na página "Assistente do Edital", e não no ambiente.** É o LiteLLM
do Ifes: endereço, chave, modelo e conferência, no app `ia`, que nenhuma função importa de volta e que
não importa quem o usa. A última configuração da interface vence as `ASSISTENTE_*`, que só existem fora
de produção: num banco de desenvolvimento já configurado, mudar a variável não tem efeito. Sete
armadilhas: **o nome do modelo na resposta não prova nada**, porque o LiteLLM o reescreve com o que se
pediu — quem respondeu vem do cabeçalho, e outra instalação **suspende** o serviço até alguém conferir;
trocar a chave ou um limite não tira a suspensão; **todo pedido passa por `ia/infrastructure/transporte.py`**,
que recusa redirecionamento, e é `transporte.abrir` que o teste substitui, e não `urllib.request.urlopen`;
a chave de API nunca entra em `repr`, log, trilha, contexto de template ou mensagem de erro
(`tests/integration/ia/test_servico.py` a procura); a chave de cifra é um arquivo que a subida cria
(`IA_CHAVE_DE_CIFRA_ARQUIVO`), e na suíte só existe com a fixture `cofre_do_caso`; cada pedido da
conferência faz **no máximo uma** conversa com o modelo, por causa dos 120 s do gunicorn; e o tokenizer de
um modelo novo entra em `ia/dados/tokenizers/` — sem ele, a contagem é estimada, e produção reprova o
modelo. O serviço simulado da suíte é `tests/fixtures/servico_de_ia.py`.

**As perguntas da página pública saem em 90 dias, e os números delas ficam (258).** A limpeza diária as apaga e soma em `UsoDoAssistente` e
`ParteConsultada`, numa instrução só. Quatro armadilhas: **quem conta o uso lê `duvidas/application/uso.py`**, e nunca só a `TrocaDoPiloto`, que esquece o que já saiu; a conversa
se conta pela troca de `ordem` 1, e por isso a sessão a encerra antes do corte; o prazo mora em `duvidas/domain/retencao.py` e **é proposta ao encarregado**, não prazo aprovado;
e coluna nova na troca que valha como indicador precisa entrar na soma, ou some com ela.

**"Experimentar" (253) usa o motor do candidato, e a conversa é do administrador que a começou.** As trocas
ficam na `TrocaDoPiloto`, com origem `EXPERIMENTO`, e a chave do `Experimento` **é** a conversa. Cinco
armadilhas: **leitor novo de `TrocaDoPiloto` filtra a origem**, ou mistura experimento com piloto e com
visitante — a da página pública é `PAGINA` desde a `257` —; toda função de `duvidas/application/experimentar.py` começa pelo ator, e a conversa de outro é
404; o corpo do painel é `_corpo_do_painel.html`, comum à página pública — mudou para uma, muda para as
duas; outro modelo se experimenta pela **conferência** dele, e resposta estranha ali derruba só ela, nunca
a configuração em uso; e a resposta que passou na conferência se chama "seria mostrada", em azul, porque o
GPS não sabe se está certa: não troque a palavra nem a cor.

**O piloto do assistente (071) pede três coisas de fora do repositório, e sem elas não chama o
modelo.** O grupo opcional de dependências (`uv sync --extra dev --extra assistente`), que traz a
`tokenizers`; o `tokenizer.json` do modelo, baixado para fora do repositório e apontado em
`ASSISTENTE_TOKENIZER`; e, no OpenRouter, a credencial em `ASSISTENTE_CREDENCIAL`, lida de um arquivo
fora do repositório — **nunca** do `.env`, que um `manage.py` à mão nem lê. Faltando a biblioteca ou
o arquivo, toda pergunta termina em `SEM_TOKENIZER` ("falta o tokenizer do modelo"), sem chamada:
não é o serviço que caiu. O OpenRouter é só do desenvolvimento, e a única barreira de gasto é o
limite da própria chave, no painel dele: sem limite, a verificação de conexão acusa divergência e
não manda a conversa sintética. O corpus da avaliação se publica por
`scripts/publicar_corpus_do_piloto.py`, num banco **sem** `seed_demo`, cujo 01/2026 toma o número do
01/2026 do corpus. O roteiro inteiro está no quickstart da `071`.

**Desde a `170`, ligar o assistente é ato na interface, e não variável.** O ambiente guarda só a
configuração técnica do desenvolvimento — serviço, endereço, modelo, tokenizer, credencial —; quem decide é o
Administrador institucional, na página "Assistente do Edital", ao lado de Unidades, com motivo e
trilha: o piloto da gestão uma vez por implantação, a página pública Edital a Edital. **Fora de
produção, o ato basta**, sem chave nenhuma. `ASSISTENTE_PILOTO` virou atalho de demonstração —
dispensa o ato, e só fora de produção, que recusa subir com ele —, e o `test.py` o deixa ligado para
que as suítes da `071` e da `074` continuem como eram; quem testa a habilitação o desliga por
`settings`. A página diz "configuração completa" ou o que falta, e **não chama o modelo**: completa
não é disponível, e a conexão continua sendo verificada pelo comando da `073`. Habilitar de novo
começa conversa nova, porque a chave da conversa leva a marca do ato.

**A página pública da seleção (074) não abre em produção, nem por ato.** Fora de produção, abre pela
chave `ASSISTENTE_NA_PAGINA_DO_EDITAL` — a entrada `assistente-074` do `.claude/launch.json` a liga —,
para todos os Editais, ou pelo ato, para um. Em produção, a regra lê `AMBIENTE_DE_PRODUCAO` a cada
requisição, e a recusa nomeia os doze requisitos da abertura (`RA-1` a `RA-12`, na spec da `170`),
cujo cadastro é de uma entrega futura. As sugestões não chamam o modelo; a pergunta livre chama, e
custa.

**O Edital exportado (255) é a quarta origem de `copiar_conteudo`, e o arquivo não fica guardado em instalação nenhuma.** Exporta-se a versão vigente
de Edital publicado ou encerrado (`editais/application/exportacao.py`), e importa-se pela porta "Partir de um arquivo", que reconhece o `.gps` pelo
conteúdo e entrega o `.json` à `183`, como sempre. Cinco armadilhas: **o arquivo é enviado duas vezes**, para conferir e para importar, porque nada
fica no servidor entre os dois passos — a conferência é desenhada dentro do formulário do arquivo (`importar-arquivo.js`), e o teste de tela reenvia o
arquivo na confirmação, com o `vinculo` —; **o rascunho recusa fonte de sorteio que a instalação não oferece** (046), de modo que o Edital ensaiado com
a fonte de demonstração só importa em produção com a fonte escolhida na conferência (`fonte_do_sorteio`); **`editais` não lê agenda, convocação nem
formalização**: o que existia depois da publicação é lido por `interface/edital_exportado.py::o_que_existia` e viaja só como nome de Etapa e de Perfil;
**recurso novo que mude o comportamento de um Edital entra em `editais/exportacao/instalacao.py::RECURSOS`** e na tabela de
`specs/255-exportacao-e-importacao-de-editais/contracts/arquivo.md`, no mesmo commit, ou a conferência cala a diferença entre as instalações; e
**coleção nova do conteúdo entra em `retrato.py::itens`**, além de `mapa_de_identidades`, ou a Revisão não diz que ela mudou desde a importação. O
arquivo de versão mais nova que a instalação é recusado na leitura: atualize a produção antes de importar o que a homologação exportou.

**Os modelos do GPS (201) moram no código, e cada um entra com a revisão de domínio dele.**
`editais/referencia/catalogo.py` traz os seis da primeira leva (1, 2, 3, 4, 6 e 8 do estudo de 16/12;
o 5 e o 7 ficaram fora pelos grupos de prioridade da Portaria CAPES nº 309/2024, com o motivo no
registro). O 8, do bolsista, está na versão 2 desde a `209`: a 1 trazia o marco sem resposta sobre o
recurso, e o derivado dela não publica mais. Os dois de ingresso com reserva mudaram na versão 4, de 26/12: nas anteriores, a verificação de PPI e PcD
vinha depois da Etapa que o corte governa, e o indeferido seguia na vaga reservada (164, FR-7027). Desde a decisão 30 da `225`, a Etapa restrita e eliminatória
retém quem ela alcança desde o começo, e não só depois do primeiro resultado dela: teste que analise cotista antes da verificação analisa ninguém. **Desde a `217`, os seis têm versão que declara onde se publica e como se
atende**, gerada sem banco por `scripts/versao_seguinte_do_modelo_de_referencia.py`, que parte da versão lançada e preserva as identidades:
é o caminho para mudar uma resposta sem reescrever o arquivo inteiro. Cada versão nasce de `scripts/gerar_modelo_de_referencia.py`
(compor, `--reescrever`, `--exportar`, `--previa`) e de `scripts/metadados_do_modelo_de_referencia.py`,
num banco descartável; a reescrita, os metadados, a prévia e o registro da revisão ficam em
`doc/revisao-de-dominio-dos-modelos-de-referencia/`. Os casos do código continuam no modelo sintético
de `tests/referencia_sintetica.py`, pela fixture `catalogo_sintetico`, e os que afirmam a biblioteca
vazia usam `catalogo_vazio` — **nenhuma das duas é autouse**: o catálogo da entrega tem modelos, e o
estado vazio só existe por fixture. Quatro armadilhas: **versão lançada não se edita** — "lançada" é
a que está na `main`; mudar um byte dela é lançar `v<N+1>.json`, a suíte falha nomeando chave e
versão, e os dois roteiros recusam regravá-la; na branch do PR, ela ainda se regrava, trocando os dois
resumos no registro —; **o conteúdo de um modelo não se reproduz entre bancos** — a importação gera
identidades novas, e regerar num banco novo muda o resumo do conteúdo sem mudar texto nenhum, de modo
que a versão é o arquivo do PR, e não o roteiro (o mesmo vale para o sintético: regerá-lo muda os dois
resumos, que se copiam para `VERSAO`) —; **o sorteio do derivado pode cair antes da extração** — o
GPS confere a extração contra o fim das inscrições, e não contra o Evento do sorteio, e por isso os
modelos 1 e 2 levaram o sorteio para o quinto dia depois do fim das inscrições
(`doc/conferencia-dos-modelos-de-referencia-2026-12.md`) —; e **a verificação de cada modelo prova
compatibilidade, e não adequação**: verde não quer dizer que o texto ou a Classificação servem ao
certame. O detalhe do modelo entrou na varredura de vocabulário
sem usar nenhum dos três termos: **três pulados a mais** em toda configuração.

**404 na gestão costuma ser autorização, não rota quebrada.** Reproduza com o papel exato do ator
antes de sair caçando URL.

**Estilo e script escritos no template não funcionam: a CSP os recusa.** Desde a `091` e a `092`,
`processo_seletivo/shared/politica_de_conteudo.py` responde todo HTML com `style-src 'self'` e
`script-src 'self'`, sem `unsafe-inline`. Um `style="..."`, um `<style>`, um `<script>` ou um `onclick=` no
template renderiza sem efeito e sem erro no servidor — a única pista é a violação no console do
navegador. Estilo vai para arquivo: a folha comum da gestão em `interface/static/interface/gestao/`
(sete arquivos, na ordem de `FOLHAS_DA_GESTAO`, em `shared/estaticos.py`), o de uma tela só em
`interface/grupos/` ou `interface/telas/`, pelo bloco `estilo_da_pagina`, e a do portal em
`portal/static/portal/portal.css`. Os guardiões que exigem regra para toda classe citada leem esses
arquivos. A página de falha de CSRF do próprio Django, que tem `<style>` embutido, foi a última
exceção: desde a `093` quem responde é `erros.falha_de_csrf`, na recusa da área.

**O GPS recusa o PDF que não abre (285), e teste que anexa arquivo usa um de verdade.** A regra é de `shared/arquivos.py::aceitar`, que atende as
seis entradas de PDF; `b"%PDF-1.4\n"` com um texto atrás é recusado como incompleto. Use `pdf_de`, de `tests/fixtures/arquivo_pdf.py`, ou o `pdf()`
de `tests/fixtures/candidato.py`. Duas armadilhas: o aviso de dúvida se calcula ao mostrar, e a resposta se lembra pelo resumo do arquivo
(`situacao_do_guardado`), de modo que trocar os bytes no disco sem trocar o `content_hash` mostra a resposta antiga; e nenhuma tela diz que o
documento é válido, porque o GPS não sabe.

**O código de acesso do portal sai no terminal do servidor.** Na execução nativa o backend de
e-mail é o de console: a mensagem é impressa onde o `runserver` está rodando, e não há outro lugar
de onde lê-la. No compose há um coletor de SMTP, e ela chega em <http://localhost:8025>.

**`lint` são dois passos.** `ruff check` **e** `ruff format --check`. Rodar só o primeiro declara
verde local e quebra no CI — já aconteceu com quatro checkpoints seguidos.

**PR de documentação também quebra o CI.** `tests/test_citacoes_de_requisito.py` varre
`backend/**/*.{py,html,js}` e `specs/**/*.md` e falha se alguma citação `FR-`, `SC-`, `UX-` ou
`D-` apontar para identificador que nenhuma spec define. Escreveu spec? Rode a suíte.

**No macOS com PostgreSQL do Homebrew, exporte `LC_ALL`.** `createdb` e `pg_ctl` falham sem ele.

## Convenções

- **Tudo em português**, inclusive nomes de módulo, modelo e teste. O domínio é normativo
  brasileiro e o vocabulário do código é o do domínio.
- **Comentário explica por quê, não o quê.** Os comentários deste repositório registram a decisão e
  o custo dela — o defeito que motivou a linha, a alternativa descartada. Siga o tom.
- **O estado de um incremento se escreve em `specs/<pasta>/estado.md`**, e não no README: a tabela
  que havia lá colidia em quase todo PR. Pela mesma razão, a revisão da Visão do Sistema ganha um
  arquivo só dela, `docs/visao-sistema/CHANGELOG-AAAA-MM-DD-<assunto>.md`, em vez de mais uma seção
  no arquivo do mês.
- **Cada incremento é uma pasta em `specs/`**, com spec, plan, tasks e os demais artefatos. Não
  invente requisito fora dela: a rastreabilidade é verificada por teste.
- **Governança é do usuário.** Achado encontrado no meio de uma feature vira registro, não escopo
  da seguinte.
- **Apresente a informação necessária, à pessoa certa, no momento em que ela se torna relevante**
  (decisão do usuário em 31/12/2026). Quem abre uma tela deve achar depressa a situação, o que pode
  fazer, o que impede e o próximo passo. Ao acrescentar ou mudar o que uma tela mostra, confira:
  1. A pessoa identifica rapidamente a situação dela e o próximo passo?
  2. A informação serve ao papel e ao estado atuais?
  3. Ela repete, sem necessidade, o que a página já diz?
  4. Uma organização melhor da tela dispensaria a explicação?
  5. O complemento pode ficar sob demanda?
  6. A ausência dela pode causar erro ou insegurança?

  Prazo, risco, consequência, impedimento e o que alguém precisa para exercer um direito ficam à
  vista. E o silêncio não pode deixar dúvida: não haver pendência, ainda não se aplicar e o sistema
  não saber são três coisas, e a tela não as confunde. São critérios de revisão, e não limites: não
  há teto de palavras, repetir não é proibido, e bloco vazio não se esconde por obrigação.
- **Nota das Novidades do GPS é anúncio, e não relatório** (decisão do usuário em 14/11, `168`).
  Quem escreve ou revisa uma nota em `backend/processo_seletivo/novidades/novidades.toml` segue
  [doc/curadoria-das-novidades.md](doc/curadoria-das-novidades.md): título que promete o ganho,
  duas frases em "você", um exemplo concreto ("Na prática") e nenhuma palavra do sistema. A suíte
  cobra o tamanho, o vocabulário e o exemplo; o tom, só a leitura.

## Verificação

```bash
cd backend && make lint check test-pg
```

`make test` é o mesmo `test-pg` desde a `225`; o que cai para SQLite é o `pytest` chamado à mão, sem
variável — ver *As armadilhas caras* acima. No ambiente containerizado, o mesmo
comando por `docker compose exec app`.
