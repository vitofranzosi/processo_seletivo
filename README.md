# Processo Seletivo e Editais — Cefor/IFES

Sistema de gestão de Processos Seletivos e seus Editais: elaboração, homologação, Publicação
imutável, Retificações com vigência temporal e consulta pública histórica — com a interface
administrativa que conduz o fluxo e o portal por onde o candidato se inscreve e acompanha.

O projeto é conduzido por especificação, com [GitHub Spec Kit](https://github.com/github/spec-kit).
A [Constituição](.specify/memory/constitution.md) é a autoridade de engenharia e domínio; em
conflito, ela prevalece.

Para subir o sistema, vá direto a [Como rodar com Docker Compose](#como-rodar-com-docker-compose).
Quem for **mexer** no código — pessoa ou agente — comece por [`AGENTS.md`](AGENTS.md), que registra
as armadilhas que não se descobrem lendo o código.

## O que o sistema garante

- **Publicação é ato imutável.** Um Edital publicado nunca é sobrescrito. Correções ocorrem por
  Retificação, que preserva a Publicação original, cada ato e todas as versões consolidadas.
- **O passado é reproduzível.** A consulta informa o conteúdo vigente em qualquer instante, aplicando
  apenas as Retificações cuja vigência já havia iniciado. A precedência é determinada pelo início da
  vigência, não pela ordem de Publicação.
- **Nada é excluído.** Encerramento e cancelamento são atos de domínio motivados e auditados;
  preservam Publicações, documentos e histórico.
- **Negar por padrão.** Toda operação exige permissão explícita e verificação de escopo
  institucional. Quem elabora um Edital não conclui sozinho elaboração, homologação e Publicação.
- **Auditoria inviolável.** Operações críticas gravam ator, ato, estados anterior e posterior, motivo
  e correlação, em registros que nem a aplicação nem a role de runtime conseguem alterar.

## Arquitetura

Monólito modular em Python 3.13 / Django 5.2 LTS / DRF, sobre PostgreSQL. Cada módulo em
`backend/processo_seletivo/` separa domínio, aplicação, API e persistência:

| Módulo | Responsabilidade |
|---|---|
| `processos` | Processo Seletivo, Edital, atos administrativos e desfecho |
| `editais` | Perfis de Vaga, quadro de vagas, Modalidades, Cronograma, Etapas, documentos exigidos, Anexos e validação |
| `publicacoes` | Publicação, Retificação, versões consolidadas, documento publicado e consulta pública |
| `identidade` | Identidade do candidato, acesso sem senha por código enviado ao e-mail e reconciliação com a participação anterior |
| `inscricoes` | Inscrição, período de inscrições, documentos enviados e fatos declarados pelo candidato |
| `comunicados` | Os comunicados do Edital (`192`): o rascunho, a publicação informativa append-only com documento PDF/A, o sem efeito derivado e a página pública. Sem efeito nenhum no certame: nenhum app do domínio o importa (`tests/test_dependencia_do_comunicado.py`), e a chave `COMUNICADOS_DO_EDITAL` vem desligada em produção |
| `coincidencias` | Detecção de CPF coincidente em todo Edital, solicitação de evidência até o fim das inscrições, manifestação, decisão colegiada e gate institucional (período encerrado e nenhum caso pendente) antes das etapas que concedem vantagem |
| `comissoes` | Comissão do Processo e alocação dos membros às Etapas |
| `avaliacoes` | Distribuição das atribuições, Mesa de avaliação, impedimento e conclusão |
| `resultados` | Resultado da Etapa: consolidação, Ocorrência e progressão entre Etapas |
| `verificacao` | Verificação da autodeclaração por vídeo (166), só em desenvolvimento: envio em partes, vídeo, abertura, encaminhamento à entrevista ao vivo e retenção |
| `classificacao` | Ordenação, corte entre Etapas e o ato de classificação |
| `sorteios` | Relação de habilitados congelada, ocorrência da fonte externa e o sorteio auditável |
| `ocupacao` | Apuração da ocupação e movimento de vagas entre listas de concorrência |
| `divulgacao` | Publicação de resultado, a porta da definitividade, a situação individual divulgada e o documento dela |
| `recursos` | Recurso, juízo de admissibilidade, instrução e decisão |
| `convocacao` | Convocação, chamada, suplência e desfecho |
| `requerimentos` | Requerimento de Matrícula e a base de CEP que vem com o sistema |
| `matriculas` | Exportação para o Registro Acadêmico — registra a geração, e não guarda o arquivo |
| `formalizacao` | Entrega documental ao setor que formaliza: a definição dos documentos por Edital, a designação do setor e o registro de cada pacote exportado, montado das fontes num temporário sem nome e nunca guardado |
| `agendamento` | Agenda da Etapa: a configuração dos horários de atendimento (dias, janelas, duração, intervalo, bancas) e quem está em que horário agora. Os horários são derivados, e não gravados; a participação é lida da prontidão a cada vez, sem lista própria |
| `treinamento` | Cenários de treinamento e homologação: o manifesto do que o gerador criou e os quatro comandos que carregam, listam, verificam e restauram Editais fictícios pelos comandos da aplicação. Nenhum app do domínio o importa; desligado por padrão e recusado em produção |
| `novidades` | As Novidades do GPS: as notas do que mudou no produto, num arquivo versionado do próprio app (`novidades.toml`), e o que cada identidade da gestão já viu. Nenhum app do domínio o importa, e nada do certame é lido ou gravado |
| `integracao_ifes_ads` | O envio dos eventos de conversão ao ifes-ads (`210`): lê os atos já gravados (edital, inscrição, cancelamento, convocação, desfecho), monta cada evento na hora da tentativa, assina e envia por um timer próprio, com registro append-only de tentativas, resultados e liberações. Nenhum app do domínio o importa (`tests/test_integracao_ifes_ads_e_ponta.py`), e a chave `INTEGRACAO_IFES_ADS` vem desligada em todo ambiente |
| `diagnostico` | O diagnóstico do ambiente (`222`): vinte e sete verificações só de leitura — banco, proteção dos registros imutáveis, arquivos, composição de documentos, correio, diretório institucional, rotinas agendadas — com criticidade, consolidadas num veredito e em oito capacidades do GPS. O comando `diagnosticar_ambiente` é de quem implanta, e o endereço `/diagnostico` é do monitor externo. Lê as evidências que a infraestrutura fornece (backup, restauração, certificado) e o registro de execução que cada rotina agendada passa a gravar. Nenhum ato do certame a importa, e nenhuma verificação envia mensagem ou grava dado de certame |
| `apoio` | O apoio ao atendimento (`235`): as tentativas do candidato que não se concluíram — recusadas por uma regra ou por falha do sistema — e o registro das mensagens que saem fora da fila dos avisos, com o endereço e a resposta do servidor de correio. Tem prazo (`APOIO_RETENCAO_DIAS`, `APOIO_RETENCAO_SEM_CONTA_DIAS`) e não é append-only; nenhuma regra do certame o lê (`tests/test_apoio_nao_decide.py`). Traz também a página do erro interno, com o código de referência. E as telas do Apoio ao atendimento (`236`), só de leitura e só na unidade, em `/gestao/apoio-ao-atendimento/`: a permissão é `apoio:consultar`, e reenviar a confirmação da inscrição pede `apoio:reenviar`, do Gestor. Traz também a página de recuperar o acesso (`237`), cujos atos moram em `identidade`: `recuperacao:pedir`, do Apoio e do Gestor, e `recuperacao:aprovar`, do Gestor |
| `jornada_de_inscricao` | A medição da jornada de inscrição (`266`): do clique em "Inscrever-se" ao envio, onde se para. O portal grava, a limpeza diária tira a ligação com a pessoa, e só o Relatório do Edital lê |
| `captacao` | A central de captação (`232`): uma página de televisão, no menu da gestão, com as inscrições das seleções em andamento, e a leitura agregada que ela consulta a cada 10 segundos. Entra a pessoa com a permissão `captacao:consultar`, que vê a unidade dela, a TV com o link que o Gestor cria na tela (`234`), ou quem foi convidado por e-mail para acompanhar um Edital (`233`), com um código; nenhum dado de pessoa sai, e a localidade com menos de 5 inscrições é somada sem nome. Nenhum app a importa (`tests/test_captacao_e_ponta.py`), e os únicos modelos são o convite e a TV |
| `guia` | O Guia do GPS: os tutoriais "como faço", tarefa a tarefa, num arquivo versionado do próprio pacote (`tutoriais.toml`), vazio até a primeira leva. Não é app: não tem modelo nem grava nada; a página e a linha da ajuda contextual moram na interface, e os guardiões que conferem o tutorial na tela, em `tests/guia/` |
| `unidades` | Unidades institucionais e autoridades habilitadas: o que o documento diz da unidade e quem pode responder pelos atos dela |
| `avisos` | Avisos complementares aos candidatos sobre atos publicados: destinatários tirados do ato, modelos da unidade e o despacho periódico, que registra o que o servidor de correio aceitou |
| `duvidas` | Fonte de consulta do assistente de dúvidas: respostas às perguntas sugeridas sobre o Edital vigente, com a versão, a natureza e o ato de origem de cada informação, só de leitura. E o piloto interno do assistente: a pergunta livre ao modelo sobre essas fontes, conferida pela aplicação antes de aparecer, com as trocas registradas para a avaliação numa tabela que se exclui por prazo |
| `ia` | A conexão institucional de IA: o serviço do Ifes configurado pela administração, com a chave cifrada, a conferência do modelo, a contagem de tokens e a suspensão quando outra instalação responde. Não conhece quem a usa; o assistente do Edital é o primeiro |
| `interface` | Interface administrativa, em `/gestao/`: composição, Retificação e condução do Processo |
| `portal` | Consulta pública e área do candidato, em `/selecoes/`: vitrine, inscrição, acompanhamento e recurso |
| `seguranca` | Ator autenticado, permissões, autorização por objeto e papéis do banco |
| `auditoria` | Registro append-only e idempotência |
| `shared` | Serialização canônica, concorrência otimista, Problem Details e observabilidade |

Operações de workflow são commands explícitos e transacionais. O controle otimista usa `ETag` /
`If-Match`; commands irreversíveis exigem `Idempotency-Key`. Erros usam `application/problem+json`.

## Requisitos

Há duas formas de subir o sistema. A containerizada é a canônica: roda igual em **macOS, Windows e
Linux**, e é a única que o CI verifica a cada push — o que significa que ela não pode apodrecer sem
alguém notar. A nativa continua válida e é mais rápida no dia a dia de quem já a tem montada.

| Caminho | Precisa de | Onde |
|---|---|---|
| **Docker Compose** | Docker Desktop (macOS, Windows) ou Docker Engine com o plugin `compose` (Linux) | as três plataformas |
| **Nativo** | Python 3.13, [uv](https://docs.astral.sh/uv/), PostgreSQL 16+ (a CI valida contra 18), `make` | macOS e Linux — no Windows, dentro do WSL2 |

## Como rodar com Docker Compose

```bash
cp backend/.env.example backend/.env
docker compose up --build
```

No PowerShell do Windows os dois comandos são exatamente estes: `cp` é apelido de `Copy-Item` e a
barra normal funciona como separador. No `cmd.exe`, troque o primeiro por
`copy backend\.env.example backend\.env`.

O que acontece nessa ordem, e por que ela é essa: o PostgreSQL sobe e é esperado até responder;
então a aplicação **provisiona os papéis, aplica as migrations e provisiona de novo**. A segunda
passada não é redundância — papel e privilégio padrão precisam existir antes de qualquer tabela, e
privilégio *sobre* tabela só pode ser concedido depois que ela existe. Ela é a que tranca. O
terminal mostra `N de N tabelas append-only estão sem UPDATE nem DELETE para o runtime`, com os dois
números iguais, quando deu certo. O total cresce a cada tabela append-only nova — por isso nenhum
número vai escrito aqui —, e o que denuncia a segunda passada que não rodou é o primeiro vir `0`.

Quando o terminal parar, o sistema está em <http://localhost:8000>. Prefira `localhost`: o
`.env.example` aceita também `127.0.0.1`, mas o padrão do código, sem `.env`, aceita só o primeiro —
e é `localhost` que o `seed_demo` imprime. Em <http://localhost:8025> fica a caixa de entrada do
coletor de e-mail, por onde se lê o código de acesso do portal do candidato.

Para ter o que olhar, popule a demonstração (o container já está de pé, então `exec`):

```bash
docker compose exec app python manage.py seed_demo
```

Editar o código no seu editor recarrega o servidor: a árvore `backend/` é montada de dentro do
host. Para começar do zero — banco, volumes e tudo —, `docker compose down --volumes`.

**Isto é ambiente de desenvolvimento.** Segredo fraco, `DEBUG` ligado e três substitutos de
demonstração: o seletor de identidade da gestão e o provedor de identidade do portal, que deixam
qualquer pessoa declarar quem é, e a fonte de sorteio de semente fixa. `config.settings.production`
desliga o `DEBUG` e recusa iniciar com a chave fraca ou com qualquer um dos três substitutos.

## Como rodar nativamente

```bash
cd backend && make install
cp .env.example .env
```

Ajuste o `.env`: no mínimo `POSTGRES_USER`, que é o superusuário do seu PostgreSQL — em instalação
por Homebrew ele costuma ser o seu próprio usuário do sistema, e não `postgres`.

> **Este arquivo não é lido por mágica.** O projeto não usa `python-dotenv`; quem o carrega são os
> alvos do `Makefile` e o `docker compose`. Um `manage.py` chamado à mão fora do `make` enxerga só
> o que estiver exportado no ambiente.

Crie o banco e prepare-o. No macOS com PostgreSQL do Homebrew, exporte `LC_ALL` antes — sem ele o
`createdb` falha:

```bash
export LC_ALL=en_US.UTF-8
createdb processo_seletivo
cd backend && make preparar
```

`make preparar` faz os três passos na mesma ordem do compose e pela mesma razão, e depois semeia o
registro de Unidades a partir de `unidades/unidades.json` — só num banco vazio; num banco que já tem
unidade, o registro é da aplicação (110). Os quatro são idempotentes: rodar de novo sobre banco já
preparado não faz mal.

O projeto separa a role de migração da de runtime: a de runtime não recebe `UPDATE` nem `DELETE`
sobre os registros append-only, garantia verificada em
`tests/integration/test_database_permissions.py`. A política vive em
`processo_seletivo/seguranca/papeis.py` e é a mesma que os testes de conformidade verificam. É a
segunda camada da imutabilidade, independente das triggers: a trigger recusa a mutação mesmo de
quem tem privilégio; o privilégio ausente recusa antes, mesmo que a trigger seja removida.
`make provisionar` aceita `--dry-run` pelo comando subjacente, que imprime a política sem
aplicá-la e oculta as senhas.

```bash
cd backend && make runserver
```

A base de CEP, que o Requerimento de Matrícula consulta, vem com o sistema: não há nada a carregar.
Quem a troca por dados mais novos roda `backend/scripts/atualizar_base_de_cep.py` na própria máquina
e entrega o arquivo num PR.

### Ver o sistema no ar

Há duas superfícies. O **portal**, em `/selecoes/`, é onde o público consulta Editais, resultados
e sorteios sem autenticação, e onde o candidato entra com código enviado ao e-mail para se
inscrever, recorrer e requerer matrícula. A **interface administrativa** fica em `/gestao/` e conduz
o fluxo inteiro — criar Processo e Edital, compor Perfis e Cronograma, submeter, homologar,
publicar, retificar, avaliar, classificar, divulgar resultados, julgar recursos, convocar, exportar
matrículas e consultar a auditoria.

A interface exige identidade. Enquanto o diretório institucional não está integrado, o seletor de
identidade a substitui — e **só existe fora de produção**, onde `config.settings.production` recusa
iniciar com ele ligado. Ele vem ligado no `.env.example`; sem ele, `/gestao/` devolve 503.

Para ter o que olhar, popule uma demonstração que percorre o fluxo normativo real, com atores
distintos em cada etapa:

```bash
cd backend && make seed
```

O comando imprime os identificadores criados e as URLs prontas. Cada Edital mostra um momento do
certame, porque inscrição aberta e resultado divulgado não cabem no mesmo:

- o **primeiro**, publicado e com inscrições abertas, traz Anexos, o Requerimento de Matrícula
  declarado e duas Retificações — uma já vigente e outra com vigência futura —, para que a consulta temporal tenha o
  que mostrar;
- o **segundo**, com inscrições encerradas, percorre avaliação, classificação, resultado
  divulgado, corte, ocupação, convocação e Requerimento de Matrícula;
- o **terceiro** ordena por sorteio, com a relação congelada, a ocorrência observada e o sorteio
  verificável;
- o **quarto**, reaproveitado do segundo num Processo do ano seguinte, fica em elaboração: o
  Cronograma copiado já venceu, e o sistema recusa publicá-lo.

`--dias-atras N` roda a demonstração como se tivesse ocorrido há N dias, para exibir um prazo
recursal já encerrado. Não há como recriá-la sobre o mesmo código: apagar a demonstração exigiria
excluir Publicações, o que a Constituição proíbe e as triggers de imutabilidade recusam. Use outro
`--codigo` — e, para o quarto Edital, outro `--numero` ou `--ano`.

O portal do candidato envia código de acesso por e-mail. No compose há um coletor de SMTP junto:
a mensagem chega em <http://localhost:8025>, e é de lá que se lê o código. Nativamente o backend de
e-mail é o de console — **a mensagem é impressa no terminal onde o servidor está rodando**, e é
preciso garimpá-la no log.

Os avisos complementares aos candidatos (066) **não saem no clique**. A confirmação grava o aviso e
responde; quem envia é `manage.py despachar_avisos`, que em produção roda num timer a cada minuto e
em desenvolvimento ninguém roda por você. Depois de confirmar um aviso, rode-o à mão. O `make` não
tem alvo para ele, e o `.env` precisa ser exportado antes:

```bash
cd backend && set -a && . ./.env && set +a && uv run python manage.py despachar_avisos
```

No compose, `docker compose exec app python manage.py despachar_avisos`. Nativamente a mensagem sai
no terminal **do comando**, e não no do servidor; no compose, chega em <http://localhost:8025>.

## Antes de receber dado pessoal real

A `009` abriu o sistema para inscrições, e com elas entram nome, CPF, e-mail, telefone e documentos
comprobatórios; a `029` acrescentou endereço e os dados do Requerimento de Matrícula, e a `031` os
entrega ao Registro Acadêmico num arquivo que o sistema monta e não guarda. Precondições, nenhuma
delas de código:

- **política institucional de retenção e descarte** — o sistema minimiza a coleta e não implementa
  expurgo automático; sem a política, o acervo só cresce, inclusive com rascunhos que ninguém
  enviou;
- **autenticação institucional real** na gestão, no lugar do seletor de identidade, que deixa
  qualquer pessoa declarar quem é (produção recusa subir com ele ligado). O candidato já não se
  declara: desde a `010`, prova o controle do endereço de e-mail — o que exige um servidor de
  correio que entregue;
- **raiz privada de arquivos** declarada, absoluta, fora da árvore do código, com backup e
  restrição de acesso no sistema operacional.

## Produção

`config.settings.production` trata cada pressuposto de segurança como precondição de
inicialização, e recusa subir com mensagem que nomeia a variável a corrigir:

- chave secreta fraca ou ausente, `DJANGO_ALLOWED_HOSTS` vazio ou `*`, HTTPS ou HSTS desligados,
  banco sem senha;
- qualquer substituto de demonstração ligado — seletor de identidade da gestão, provedor de
  identidade do portal, fonte de sorteio de semente fixa;
- raiz de arquivos do candidato ausente, relativa ou dentro da árvore do código;
- backend de e-mail que não entrega (console, arquivo, memória ou nulo), remetente vazio, ou o
  backend SMTP sem `EMAIL_HOST` — sem entrega, o código de acesso iria para o log do servidor, e sem
  servidor só o primeiro envio acusaria;
- `PORTAL_ATRAS_DE_PROXY` não declarado, porque o limite de solicitações por origem depende da
  topologia;
- `API_AUTHENTICATION_CLASSES` ausente ou apontando para o adaptador provisório.

O adaptador `InstitutionalBearerAuthentication` aceita `subject|escopo|permissões` sem assinatura
— qualquer cliente declara a própria identidade **e as próprias permissões**. Por isso
`API_AUTHENTICATION_CLASSES` é obrigatória e recusa o módulo de autenticação de desenvolvimento
inteiro, os esquemas do DRF que autenticam contra esta aplicação em vez do diretório, e nomes que
não sejam importáveis.

O que a barreira **não** faz: provar que a classe declarada fale com o diretório do Ifes. Nenhuma
configuração prova isso. Ela garante que a escolha seja explícita, exista, e não seja um dos
caminhos conhecidamente inseguros — a responsabilidade pela escolha continua de quem implanta.

```bash
cd backend && DJANGO_SETTINGS_MODULE=config.settings.production uv run python manage.py check --deploy
```

**Configurar o correio e o Ollama, e comprovar que funcionam**, é a §10.4 do
[guia de implantação](doc/implantacao-em-producao-ubuntu.md#104-configurar-verificar-e-testar-o-correio-e-o-ollama).
Ela usa só o que a release já traz, em níveis que não se confundem:

- ler a configuração, sem imprimir segredo;
- conexão, segurança e conta do correio, sem enviar;
- versão e modelo do Ollama, sem inferência;
- o envio de teste e a inferência efetiva.

Os mesmos exemplos rodam em desenvolvimento por `uv run python manage.py shell -v 0 -c '…'`. Lá a
primeira linha diz `config.settings.development`, o correio é o de console (ou o coletor do
compose) e o OpenRouter é admitido. A troca entre OpenRouter e Ollama na máquina da equipe está em
[`doc/troca-do-servico-do-assistente.md`](doc/troca-do-servico-do-assistente.md).

O passo a passo de implantação numa VM Ubuntu — arquitetura, hardening, backup e restauração,
atualização, rollback, runbook e checklist de go-live —, com os bloqueadores que ainda impedem a
entrada em produção, está em [`doc/implantacao-em-producao-ubuntu.md`](doc/implantacao-em-producao-ubuntu.md).

## Verificação

```bash
cd backend && make lint check test-pg
```

No ambiente containerizado, o mesmo de dentro dele, com o banco que já está de pé:

```bash
docker compose exec app make lint check test-pg
```

**A suíte precisa do PostgreSQL**, e `make test` roda o mesmo que `test-pg`. O `pytest` chamado à mão,
sem variável nenhuma, cai para SQLite, e nesse modo não é confiável — uma parte dos casos falha, em vez de ser pulada: uns executam
SQL que só o PostgreSQL entende, outros esperam mensagem de constraint que o SQLite não escreve,
outros ainda contam com gatilho e trancamento de linha que ele não tem. O CI não enxerga isso,
porque só roda contra PostgreSQL. O achado original está em
[`doc/achado-suite-em-sqlite.md`](doc/achado-suite-em-sqlite.md).

Contra PostgreSQL a suíte fecha sem falha, e os pulados são deliberados. **As contagens medidas dos
dois modos, e a repartição das causas, ficam num lugar só: o [`AGENTS.md`](AGENTS.md).** Este
arquivo as repetia com números de semanas antes, e o README, o `Makefile` e as instruções dos
agentes chegaram a dizer três coisas diferentes ao mesmo tempo.
O alvo `test-pg` monta a conexão a partir do `POSTGRES_USER` do seu `.env`; à mão, fora do `make`,
são necessárias as **duas** variáveis — sem `TEST_DB_ENGINE=postgresql` a suíte cai para SQLite, e
sem `DB_USER` ela tenta conectar como a role de runtime, que não pode criar banco de teste. Isso vale
com `DB_RUNTIME_USER` fora do ambiente: quando ele está definido, as settings o preferem a `DB_USER`
(`config/settings/base.py`), e é ele que precisa apontar para o superusuário — é o que o `make` faz:

**As jornadas da gestão de acessos rodam num navegador de verdade** (107): os testes de
`backend/tests/navegador/` sobem o servidor da suíte e dirigem um Chromium pelo Playwright, do grupo
opcional `navegador` — sem ele, pulam. Para assistir a elas, com o navegador na tela:

```bash
cd backend && uv sync --extra dev --extra navegador && uv run playwright install chromium && make test-navegador
```

```bash
cd backend && TEST_DB_ENGINE=postgresql DB_NAME=processo_seletivo_test DB_USER=postgres DB_PASSWORD=postgres DB_HOST=localhost DB_PORT=5432 uv run pytest
```

Se houver mais de uma worktree rodando a suíte ao mesmo tempo, dê a cada uma seu próprio `DB_NAME`:
elas disputam o mesmo banco de teste e se derrubam.

Suítes por marcador: `acceptance` (cenários rastreados), `contract` (conformidade HTTP/OpenAPI),
`integration` (persistência, locks e concorrência), `authorization` (autorização e anti-IDOR) e
`performance` (custo de consulta e escalabilidade).

O SLO de carga do `plan.md` depende de serviço implantado e não é verificado pela suíte. Meça-o com:

```bash
cd backend && uv run python scripts/carga_publica.py --base-url https://host/api/v1 --edital <uuid> --workers 50 --duracao 60
```

As rodadas de avaliação e as medições do piloto do assistente (`071`) também ficam fora da suíte,
contra o serviço real: o roteiro está no
[quickstart da `071`](specs/071-piloto-assistente-do-edital/quickstart.md).

## API

O contrato é [`specs/001-processo-seletivo-editais/contracts/openapi.yaml`](specs/001-processo-seletivo-editais/contracts/openapi.yaml),
em OpenAPI 3.1. `tests/contract/test_openapi_conformance.py` falha se alguma operação especificada
ficar sem rota, se alguma rota for exposta fora do contrato ou se uma resposta divergir do schema.

- `/api/v1/admin/…` — commands administrativos, exigem autorização
- `/api/v1/public/…` — consulta pública anônima, somente conteúdo publicado

A autenticação atual é um adaptador de desenvolvimento: `Bearer <subject>|<escopo>|<permissões>`.
A integração institucional será definida em incremento próprio.

### Endpoints operacionais

Ficam fora de `/api/v1` por não serem contrato institucional:

| Rota | Uso |
|---|---|
| `GET /health` | Liveness — responde sem tocar no banco |
| `GET /readiness` | Readiness — `503` se o banco não responder, houver migration pendente ou a pasta `ARQUIVOS_CANDIDATOS_RAIZ` não existir ou não aceitar escrita |
| `GET /metrics` | Contadores de conflito e recusa; exige `observabilidade:consultar` |

Os logs saem em JSON, uma linha por evento, com o `correlationId` que liga log e auditoria. Nenhum
campo carrega token, permissão ou conteúdo normativo.

## Estado do projeto

As sete histórias da feature `001-processo-seletivo-editais` estão implementadas e rastreadas.

- [`traceability.md`](specs/001-processo-seletivo-editais/traceability.md) — 38 requisitos ativos, 29
  cenários e 10 critérios de sucesso, com as lacunas conhecidas
- [`validation-report.md`](specs/001-processo-seletivo-editais/validation-report.md) — execução dos 15
  cenários do quickstart

Todas as tarefas de `tasks.md` estão fechadas e os 38 requisitos ativos estão implementados. Restam
dois pontos antes de declarar a feature concluída: o SLO de carga precisa ser medido em ambiente
implantado, e a Regra Normativa é registrada mas ainda não aplicada — detalhes nos dois artefatos
acima.

O projeto seguiu bastante além dela: a interface administrativa, o portal do candidato, a inscrição,
a avaliação, a classificação, a publicação de resultados, os recursos, o sorteio, a convocação, o
Requerimento de Matrícula e a condução do Processo publicado são incrementos próprios, listados
abaixo. O estado de cada um está na pasta do incremento, e não aqui — este parágrafo descreve a
`001`. Auditorias, achados e decisões que atravessam incrementos ficam em [`doc/`](doc/).

**O sistema não está em produção.** A gestão não tem autenticação institucional — sem o seletor de
identidade de desenvolvimento, `/gestao/` responde 503 — e ainda não existe a política de retenção que
a seção [Antes de receber dado pessoal real](#antes-de-receber-dado-pessoal-real) exige. O retrato
mais recente do que está pronto, do que falta e do que depende de decisão é a
[auditoria de consolidação de 15/10/2026](doc/auditoria-de-consolidacao-2026-10-15.md), com a matriz
de pendências, o roadmap proposto e as decisões pendentes.

## Documentação

**Para quem usa o sistema:** a [Visão do Sistema](docs/visao-sistema/index.html) é o material de uso
vigente. A página de entrada é a visão do produto — propósito, públicos, princípios, jornadas,
capacidades e onde o GPS está —; as demais são tutorial, papéis, o que se configura e perguntas
frequentes, revisadas por ciclos. Dentro do
sistema, ela abre pelo item "Documentação do Sistema" da barra da gestão, em `/gestao/documentacao/`
(`105`): servida sob a política de conteúdo, ela não pode ter estilo nem script embutidos, e todo
arquivo novo que pedir precisa entrar na lista de `interface/documentacao.py`. O manual
de operação por papel está planejado em [`doc/manual/`](doc/manual/00-arquitetura-do-manual.md) e
ainda não foi produzido. A implantação está em
[`doc/implantacao-em-producao-ubuntu.md`](doc/implantacao-em-producao-ubuntu.md).

**Para quem desenvolve:**

O projeto usa [GitHub Spec Kit](https://github.com/github/spec-kit). Cada incremento tem sua pasta
em `specs/`, com os mesmos artefatos:

| Artefato | Conteúdo |
|---|---|
| `spec.md` | Requisitos, cenários e critérios de sucesso |
| `plan.md` | Decisões técnicas e verificação constitucional |
| `research.md` | O que foi investigado e o que foi descartado |
| `data-model.md` | Entidades, invariantes e regras |
| `tasks.md` | Tarefas por história |
| `quickstart.md` | Guia de validação |
| `checklists/requirements.md` | Análise de consistência entre os artefatos |

O que cada incremento entregou, e em que pé está, fica em `specs/<incremento>/estado.md`, ao lado da
spec. Para ler todos em ordem, na raiz do repositório:

```bash
tail -n +3 specs/*/estado.md | less
```

**Não há mais uma tabela aqui, de propósito.** Todo PR acrescentava uma linha no mesmo ponto, e o
README colidia em quase metade dos merges com conflito: cada colisão custava outro merge da `main` e
outra rodada do CI. Um arquivo por incremento não colide.

A [Constituição](.specify/memory/constitution.md) prevalece sobre todos.

### Spec Kit com dois agentes

Os comandos do Spec Kit vivem em **um lugar só**, `.agents/skills/speckit-*/`, instalados pela
integração `codex`. O Claude Code os enxerga por symlinks relativos em `.claude/skills/`, que
apontam para lá — mesma fonte, sem duplicação e sem risco de as duas cópias divergirem.

Depois de `specify integration upgrade`, refaça os symlinks caso alguma skill tenha sido
acrescentada:

```bash
for d in .agents/skills/*/; do n=$(basename "$d"); ln -sfn "../../.agents/skills/$n" ".claude/skills/$n"; done
```

Os scripts auxiliares estão em `.specify/scripts/bash/`. `.specify/scripts/powershell/` continua
no manifesto da ferramenta e é ignorado nesta plataforma — removê-lo à mão faria o
`specify integration status` acusar arquivo gerenciado ausente.

`.specify/feature.json` aponta para a feature ativa e é **por checkout**: não entra no git, e cada
worktree tem o seu.
