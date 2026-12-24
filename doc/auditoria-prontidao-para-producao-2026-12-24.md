# Auditoria — prontidão para produção e o diagnóstico do ambiente

**Data:** 24/12/2026 · **Base:** `main` em `2e4eab76a` · **Natureza:** auditoria e proposta. Nenhum
arquivo de `backend/` foi alterado; nada foi commitado. Governança é do usuário.

**A pergunta que este documento responde:** *quais evidências o administrador do GPS terá para
decidir, com segurança razoável, que o ambiente está pronto para receber candidatos e executar
processos seletivos reais?*

**Anexos**, em [`auditoria-prontidao-para-producao-2026-12-24/`](auditoria-prontidao-para-producao-2026-12-24/):

| Pasta | O que tem |
|---|---|
| [`prototipo/`](auditoria-prontidao-para-producao-2026-12-24/prototipo/diagnostico-do-ambiente.html) | As duas telas propostas, sobre a moldura real da gestão e as folhas do design system |
| [`capturas/`](auditoria-prontidao-para-producao-2026-12-24/capturas/) | Cinco capturas do protótipo |
| [`poc/`](auditoria-prontidao-para-producao-2026-12-24/poc/sondas.py) | A prova de conceito das sondas e o medidor das recusas de produção. Não é código de produção |
| [`evidencias/`](auditoria-prontidao-para-producao-2026-12-24/evidencias/) | A saída das duas execuções |

---

## Resumo

**O GPS está melhor do que a pergunta supõe em um ponto, e pior em outro.**

Melhor: ele já recusa subir inseguro, já tem verificação de prontidão, já tem um manual de
implantação de 3.400 linhas com teste em níveis para o correio, o LDAP e o Ollama, e já decidiu, na
spec `073`, que a página de diagnóstico viria "depois do B-1". O B-1, a entrada pelo LDAP, teve o
código resolvido pela `186`. Esta auditoria é a continuação prevista, e não uma frente nova.

Pior: **quase toda a evidência de que o ambiente funciona mora fora do sistema**. Ela está no
terminal de quem implantou, em scripts que são texto de um manual e nunca rodaram numa VM, e no
journal do servidor. Depois do dia da implantação, o administrador do GPS não tem como saber, pela
aplicação, se o correio ainda aceita mensagem, se a rotina que envia os avisos está rodando, se o
disco está enchendo ou que versão está no ar.

Os cinco achados que mais pesam:

1. **Nenhuma rotina agendada deixa prova de que rodou** (L-01). Fila vazia e rotina parada são
   indistinguíveis. Com os avisos ligados por padrão e a convocação avisando sozinha desde a `214`,
   um temporizador parado significa convocado que não fica sabendo que foi chamado, e nenhum alerta.
2. **O correio é o único fator de entrada do candidato, e nada o vigia** (L-02). A falha do envio
   do código é invisível para a pessoa por projeto, não fica registrada no banco e não aparece em
   tela nenhuma. Medido: com SMTP e LDAP fictícios e inalcançáveis, o pré-voo passa e a prontidão
   responde "pronto".
3. **As verificações de pós-implantação não são código** (L-03). `ps-verificar`,
   `ps-conferir-documentos`, os temporizadores e os trechos de shell do manual não estão
   versionados nem testados; o próprio manual diz que não pôde ensaiá-los.
4. **A aplicação não sabe que versão é** (L-04).
5. **O pré-voo de produção acusa uma recusa por vez** (L-06). Medido: 20 rodadas até carregar.

**A recomendação** é uma base técnica única de verificações, com três consumidores: um comando para
quem implanta, a página "Diagnóstico do ambiente" para o Administrador institucional e a saída para
o monitoramento. A prova de conceito rodou 17 sondas em 0,8 segundo, sem criar Edital, inscrição nem
mensagem. **Não se recomenda modo de Edital fictício em produção**: o sistema já o recusa, e o
ensaio de ponta a ponta já tem lugar, que são os cenários de treinamento em homologação.

**A resposta à pergunta central está na [seção 12](#12-a-resposta-à-pergunta-central).** Em uma
linha: depois do P0 e do P1 deste roteiro, o administrador terá três evidências distintas e datadas
— o que o sistema verificou sozinho, o que alguém testou por ação controlada, e o que foi ensaiado
em homologação com a mesma versão — e uma lista explícita do que continua sendo da infraestrutura.

---

## 1. Método e o que foi executado

**Lido:** as settings (`base.py`, `production.py`), o `Dockerfile`, o `compose.yaml`, o CI, os 30
comandos de gestão, os endpoints operacionais, o manual de implantação, as specs `073`, `186`, `195`
e `213`, o parecer de armazenamento de 22/12 e as duas auditorias anteriores de prontidão (14/10 e
31/10). Duas varreduras paralelas cobriram tarefas periódicas e correio, e armazenamento, geração
documental e serviços externos. Os trechos citados aqui foram conferidos no código.

**Executado**, num banco próprio (`ps_diag_1eda42`, PostgreSQL 16 local, papéis de nome próprio):

| O que | Resultado |
|---|---|
| Preparação em três passos | `0 de 98` na primeira passada, `98 de 98` na segunda; `Unidades: 1 semeadas` |
| `/health`, `/readiness`, `/metrics` | 200, 200 (`database`, `migrations`, `files` verdadeiros), 401 |
| `/readiness` com a raiz dos arquivos sem escrita | 503, `files: false` |
| Pré-voo com as settings de produção, partindo do zero | 20 recusas sucessivas, uma por rodada ([saída](auditoria-prontidao-para-producao-2026-12-24/evidencias/recusas-de-producao.txt)) |
| `check --deploy` e `/readiness` com LDAP e SMTP **fictícios** | "no issues" e `ready` |
| `verificar_ldap_institucional` contra o endereço fictício | `Endpoint 1: falha em tls; categoria indisponivel`, saída 1 |
| Conexão de correio sem envio (passo 4 da §10.4 do manual) | `socket.gaierror`, como a tabela do manual prevê |
| Prova de conceito das sondas | 17 sondas em 774 ms ([saída](auditoria-prontidao-para-producao-2026-12-24/evidencias/sondas-poc.txt)) |

**Não executado:** nada contra servidor real. Não havia VM Ubuntu, LDAP do Ifes, SMTP
institucional nem Ollama nesta sessão. O que depende deles está marcado como *lido*.

**Não reaberto:** os achados das auditorias anteriores são citados pelo identificador de origem
(`B-1`, `I-2`, `A-02`…), e não renumerados.

---

## 2. O que já existe

### 2.1 Na aplicação

| Mecanismo | O que prova | Onde | Limite |
|---|---|---|---|
| Recusa de subida | Configuração de produção coerente: segredo, hosts, HTTPS, correio que entrega, LDAP, raiz dos arquivos, chaves de demonstração desligadas | `config/settings/production.py` | Prova **configurado**. O próprio arquivo diz que "não prova" que o servidor entregue (`:157-160`) nem que a classe fale com o Ifes (`:14-19`). Uma recusa por vez |
| `/health` | O processo responde | `shared/api/operacional.py:89-96` | Não toca dependência nenhuma, por projeto |
| `/readiness` | Banco responde, nenhuma migration pendente, raiz dos arquivos existe e aceita escrita | `shared/api/operacional.py:99-144` | Não vê correio, LDAP, rotinas, disco cheio nem versão |
| `/metrics` | Contagem de conflitos e recusas | `shared/api/operacional.py:147-152` | Inalcançável em produção (I-1) e em memória, por worker (M-7) |
| Verificação de sistema dos estáticos | Toda folha citada existe | `shared/estaticos.py:115-124` | Roda no `check` e no `migrate` |
| `provisionar_papeis` | `N de M` tabelas append-only sem `UPDATE` nem `DELETE` para o runtime | `seguranca/papeis.py:394-424` | Só na implantação; não conta os gatilhos |
| `verificar_ldap_institucional` | TLS, bind técnico e base acessível, por endereço | `seguranca/provedores/ldap_ifes.py:395` | Não testa o filtro, a busca de pessoa nem os atributos |
| `verificar_servico_de_inferencia` | Versão, modelo, quantização, contexto, GPU e uma conversa sintética | `duvidas/management/commands/` | Sempre faz inferência; não tem modo só conexão |
| `situacao_dos_ceps` | Base presente, idade e falha da última carga; tem `--json` | `requerimentos/management/commands/` | No temporizador do manual, a saída 1 é ignorada (L-10) |
| `situacao_dos_eventos_ao_ifes_ads` | Totais, pendente mais antigo, últimas falhas | `integracao_ifes_ads/management/commands/` | Só lê o banco; não contata o serviço |
| Sinal "o despacho pode não estar processando" | Há destinatário pendente há mais de 10 minutos | `interface/templates/interface/aviso.html:15-18`, `avisos/application/selectors.py:164-167` | Só na página de **um** aviso; some depois de 24 h |
| Página "Assistente do Edital" | Configuração do serviço completa, ou o que falta | `interface/habilitacao_do_assistente.py` | "Completa não é disponível", diz a própria página. **É o precedente** da tela proposta |

### 2.2 No manual de implantação, e só nele

O [`implantacao-em-producao-ubuntu.md`](implantacao-em-producao-ubuntu.md) traz o que mais se
aproxima de um diagnóstico de ambiente. **Nada disto está versionado como código nem é testado pela
suíte**, com exceção dos trechos da §10.4, que a `073` roda a partir do próprio Markdown.

| Peça | O que faz | Seção |
|---|---|---|
| Roteiro em níveis | Ler a configuração, testar conexão e conta, enviar de verdade. É a mesma distinção que este pedido faz | §10.4 |
| Smoke test técnico | Dez `curl` com o resultado esperado | §17.1 |
| Smoke test funcional sem ato normativo | Seis fluxos seguros em produção | §17.2 |
| `ps-verificar` | Serviços, prontidão, disco a 80%, memória, carga, certificado, idade do backup e NTP, a cada 5 min | §21.3 |
| `ps-alerta` | E-mail em falha de unidade do systemd, pelo SMTP da própria aplicação | §21.2 |
| `ps-conferir-documentos` | Cada arquivo registrado contra o disco, por SHA-256, nas cinco origens | §19.4 |
| Temporizadores | `ps-avisos`, `ps-ifes-ads`, `ps-limpeza`, `ps-ceps`, `ps-backup` | §21.4, §18.4 |
| Checklist de GO-LIVE | 54 itens com assinatura | Apêndice B |

O manual declara o próprio limite: nginx, certbot, ufw, systemd, restic e os scripts `ps-*` inteiros
"não puderam ser ensaiados", por falta de VM (§28).

### 2.3 Em homologação

- A suíte, com cerca de 18 mil casos contra PostgreSQL, em três fatias no CI.
- O job `pdfa`, que confere os dezesseis tipos de documento com o veraPDF.
- O job que sobe o `compose` e confere `N de M` e as superfícies.
- Os **cenários de treinamento** (`134`): Editais fictícios completos, carregados por comando, que
  produção recusa (`production.py:129-135`).
- O correio de homologação (`195`): entrega real só a uma lista, e o resto ao coletor.
- A validação guiada do LDAP, aceita em homologação em 14/12/2026 (`186`).

---

## 3. Inventário dos componentes

**O que não existe, e por isso não entra:** Celery, Redis, fila, worker, cache (os contadores vivem
no banco), armazenamento de objetos, antivírus, serviço de CEP (é base local) e biblioteca de PDF (o
escritor é próprio, em Python puro, sem binário nem fonte do sistema).

| # | Componente | Como o GPS o usa | Evidência |
|---|---|---|---|
| 1 | **PostgreSQL** | Tudo, inclusive os PDFs publicados e os anexos do Edital (`BinaryField`), as sessões e os contadores de limite | `base.py:675-684`; `publicacoes/models.py:111`; `editais/models/anexos.py:43` |
| 2 | **Papéis e gatilhos do banco** | 98 tabelas append-only, em duas camadas independentes | `seguranca/papeis.py:35` |
| 3 | **Disco dos documentos** | Tudo o que o candidato envia: inscrição, convocação, evidência de CPF, vídeo. Cópia única | `base.py:597`; `inscricoes/storage.py:28` |
| 4 | **SMTP institucional** | Código de acesso, comprovante, convocação individual, avisos, alerta operacional. Só STARTTLS | `base.py:316-327` |
| 5 | **LDAP do Ifes** | Única entrada da gestão que produção aceita | `production.py:306-442` |
| 6 | **Temporizadores do systemd** | Avisos (a cada minuto), ifes-ads (a cada minuto), limpeza (diária), CEP (mensal), backup (diário) | manual §21.4, não versionado |
| 7 | **Ativos da release** | Edital Sans, perfil sRGB, brasão, 14 fontes do Kit, catálogos de Novidades, Guia e modelos | `publicacoes/infrastructure/fontes/`, `cor/`, `brasao.png` |
| 8 | **Proxy e servidor de aplicação** | nginx e gunicorn, fora do repositório; o gunicorn fora do `uv.lock` (I-2) | manual §12, §14 |
| 9 | **Loteria Federal (Caixa)** | Só por ação do gestor, no sorteio; endereço fixo no código | `sorteios/infrastructure/fontes/loteria_federal.py:24-25` |
| 10 | **Ollama** | Assistente, desligado até ato do Administrador institucional | `base.py:489-557` |
| 11 | **ifes-ads** | Eventos de conversão, desligada por padrão | `base.py:390-409` |
| 12 | **Base de CEP** | Tabela local, carregada de arquivo `.zip`; vazia é estado válido | `requerimentos/models.py:249-282` |
| 13 | **Relógio do servidor** | Prazos, vigências e janelas são calculados na leitura; o ifes-ads tem janela de 5 min | `base.py:19-20`; `inscricoes/domain/periodo.py` |
| 14 | **Segredos em arquivo** | CA e senha do LDAP, segredo do ifes-ads; lidos a cada uso | `production.py:322-336`, `:566-572` |

**Uma boa notícia que o inventário confirma:** nenhuma regra do certame depende de rotina.
Período de inscrições, vigência de Retificação, prazo da convocação e validade são calculados na
leitura. Só dependem de temporizador a saída dos avisos, os eventos ao ifes-ads, a base de CEP e as
limpezas.

---

## 4. Matriz de riscos e impactos

Risco: **crítico** impede o certame ou perde dado; **alto** compromete prazo ou comunicação;
**médio** degrada a operação. "Teste seguro" é o que cabe em produção sem efeito sobre certame.

| Componente | Funcionalidades afetadas | Verificação existente | Risco da falha | Teste seguro em produção | Lacuna |
|---|---|---|---|---|---|
| **SMTP** | Entrada de **todo** candidato; comprovante; convocação; avisos de resultado, chamada, pendência e agenda | Recusa de subida (configurado); roteiro da §10.4 no terminal | **Crítico**: candidato não entra, com a mesma mensagem neutra de sempre; no último dia de inscrições é perda de prazo | Abrir conexão, negociar e autenticar sem enviar; mensagem de teste só à caixa de quem pede | L-02 |
| **Temporizador dos avisos** | Aviso de resultado, de chamada, de pendência, de agenda e da **convocação publicada** (`214`) | Sinal por aviso, se alguém abrir a página; `OnFailure` só se a conexão não abrir | **Alto**: convocado que não fica sabendo da chamada; depois de 24 h o aviso expira e só sai por reenvio humano | Ler o batimento da última execução | L-01 |
| **Disco dos documentos** | Envio de documento na inscrição e na convocação; análise pela comissão; formalização | `/readiness` (existe e aceita escrita); `ps-verificar` a 80%, se instalado | **Crítico**: disco cheio vira erro 500 no envio (reproduzido no parecer de 22/12); arquivo é cópia única | Gravar, reler e apagar em área isolada; ler espaço e inodes; amostra de integridade | L-05, L-07 |
| **PostgreSQL** | Tudo | `/readiness` | **Crítico** | Leitura e gravação em tabela temporária, desfeita | — |
| **Trava append-only** | Imutabilidade dos atos publicados | `N de M` na implantação | **Crítico** e silencioso: uma tabela nova sem a segunda passada aceita alteração | Reler privilégio e gatilho pelo papel de runtime | L-08 |
| **LDAP** | Entrada de toda a equipe na gestão | `verificar_ldap_institucional` | **Alto**: ninguém conduz o certame; atos com prazo param | O próprio comando, que só lê | L-03 |
| **Migrations** | Tudo | `/readiness`; `migrate --check` | **Crítico** | Leitura do plano | — |
| **Composição de PDF** | Publicação de Edital, Retificação, resultados, convocações, comprovantes | Suíte e veraPDF no CI | **Alto**: publicação não sai | Compor documento sintético em memória e descartar | L-08 |
| **Limpeza diária** | Higiene de dado pessoal (sessões, pedidos de código com e-mail, reservas do LDAP) | Nenhuma em tela | **Médio**, com peso de LGPD | Contar o que está vencido | L-01, L-11 |
| **Base de CEP** | Preenchimento do endereço no Requerimento | `situacao_dos_ceps` | **Médio**: a pessoa digita à mão | Ler a carga vigente | L-10 |
| **Backup e restauração** | Recuperação de tudo | Arquivo `ultimo-sucesso` lido pelo `ps-verificar` | **Crítico**, e nunca ensaiado (I-2 do parecer) | Nenhum pela aplicação | L-15 |
| **Relógio** | Prazos, janelas, vigências | NTP no `ps-verificar` | **Alto**: inscrição aceita ou recusada na hora errada | Comparar aplicação e banco; a hora oficial é do servidor | — |
| **Limites de envio** | Documento de até 10 MiB; pacote da formalização de até 400 MB | Nenhuma cruzada | **Médio**: recusa do proxy sem a mensagem do sistema | Nenhum seguro em produção; envio de arquivo no limite em homologação | L-14 |
| **Versão implantada** | Saber o que se está validando | Arquivo `REVISION`, lido à mão | **Médio**: valida-se uma versão e opera-se outra | Ler o arquivo | L-04 |
| **Caixa** | Observação da extração no sorteio | Leitura do último concurso, por clique | **Alto no dia do sorteio**, e só nele | A mesma leitura, sem gravar | L-17 |
| **Ollama, ifes-ads** | Assistente; eventos de conversão | Comando com inferência; nenhum de conexão | **Baixo**: desligados por padrão | Versão e lista de modelos; nenhum para o ifes-ads | L-17 |

---

## 5. Os quatro níveis de evidência, hoje

**C** configurado · **D** disponível · **T** testado por operação controlada · **E** validado de
ponta a ponta. A coluna diz **onde** a evidência existe: `app` (a aplicação mostra a alguém),
`cli` (um comando versionado), `manual` (texto do manual, no terminal), `homol.` (só em homologação),
`—` (não existe).

| Componente | C | D | T | E |
|---|---|---|---|---|
| Banco | subida | `/readiness` | — | homol. |
| Trava append-only | — | — | cli, só na implantação | suíte |
| Disco dos documentos | subida | `/readiness` (permissão) | — | homol. |
| Correio | subida | manual | manual | manual §17.2, item 2 |
| LDAP | subida | cli | cli (bind técnico) | a própria entrada |
| Composição de PDF | — | — | — | suíte e CI |
| Temporizadores | — | — | manual | — |
| Backup | — | manual (`ultimo-sucesso`) | — | **nunca ensaiado** |
| Versão | manual | — | — | — |
| Ollama | app (página do assistente) | manual | cli | cli |

**Nenhuma linha tem `app` na coluna D ou T, salvo a prontidão.** É o tamanho da lacuna que a página
proposta fecha: levar D e T para dentro do sistema, com data, e deixar E em homologação.

---

## 6. Lacunas

Cada uma traz a evidência e diz se é da **aplicação** ou da **infraestrutura**.

### L-01 — Nenhuma rotina deixa prova de que rodou · aplicação · P0

- Não há modelo nem campo de última execução. O que existe é o rastro do trabalho feito
  (`TentativaDeEnvio.iniciada_em`, `CargaDeCep.concluida_em`). Uma execução sem nada a fazer só
  deixa uma linha no journal.
- O sinal de despacho parado é por aviso (`selectors.py:164-167`) e só enxerga destinatário
  *pendente*. Depois de 24 h o aviso expira (`avisos/domain/estado.py`), e o sinal some junto.
- O `ps-verificar` do manual não confere os temporizadores `ps-avisos`, `ps-ifes-ads`, `ps-limpeza`
  nem `ps-ceps`. O manual admite: "um timer desabilitado não alerta nada" (§16.4).
- A spec `213`, dos lembretes, sem código ainda, propõe pendurar mais uma tarefa no mesmo despacho
  e nomeia o risco: "temporizador parado: ninguém é lembrado, e ninguém percebe" (`research.md:63`).

**Por que é P0.** Os avisos vêm ligados por padrão desde 15/11, e desde a `214` a convocação
publicada avisa sozinha cada convocado. Esse aviso é o que diz à pessoa que ela foi chamada, e ele
só sai se o temporizador rodar.

### L-02 — O correio não é vigiado, e é o único fator do candidato · aplicação · P0

- O envio do código é síncrono, a falha é capturada e **invisível à pessoa** por projeto
  (`identidade/application/mensagem.py:142-153`). O registro é uma linha de log,
  `envio_de_codigo_falhou`. O `DesafioDeAcesso` é criado antes do envio e não diz se saiu.
- O despacho só abre a conexão quando há aviso pendente (`avisos/application/despacho.py:425-429`):
  com a fila vazia, SMTP fora do ar sai com 0.
- Nenhuma verificação de prontidão toca o correio. Medido nesta auditoria: com `EMAIL_HOST` e LDAP
  apontando para nomes que não resolvem, `check --deploy` diz "no issues" e `/readiness` diz
  `ready`.
- Não existe comando que teste só a conexão. O manual ensina um trecho de shell (§10.4, passo 4), e
  o `sendtestemail` do Django sempre envia.
- O alerta de falha do manual usa o mesmo SMTP: "se o SMTP estiver fora do ar, o alerta também
  falha" (§21.2).

### L-03 — As verificações de pós-implantação não são código · aplicação e infraestrutura · P0

- `ps-verificar`, `ps-alerta`, `ps-conferir-documentos`, `ps-manage`, `ps-migrar`, `ps-ativar` e
  todas as unidades do systemd existem só como blocos de texto do manual. Passaram em `bash -n` e
  `shellcheck`, e nunca rodaram numa VM (§28 do manual).
- A leitura da configuração sem segredos e os testes de conexão da §10.4 são trechos para colar no
  `manage.py shell`. A `073` decidiu assim de propósito (`D-002`: "o comando agregador
  especifica-se com a página, se ela vier").
- `limpar_terminais` não tem comando: roda por `shell -c` dentro da unidade de limpeza.

### L-04 — A aplicação não sabe que versão é · aplicação · P0

- O `ps-construir` grava `REVISION` ao lado de `backend/`, com o commit e a data (manual §8.3).
  Nenhuma tela, endpoint ou comando o lê. A busca por `REVISION`, `GIT_SHA` e `__version__` no
  código não achou nada, e o `pyproject.toml` diz `0.1.0`.
- Sem etiquetas de release (M-9): implanta-se por SHA.
- Consequência prática: o checklist de GO-LIVE pede "versão registrada = SHA acima", e a
  conferência é um `cat` no servidor. Quem valida em homologação não tem como provar, pela
  aplicação, que produção roda a mesma coisa.

### L-05 — A prontidão é rasa para o disco · aplicação · P1

- `/readiness` confere `isdir` e `os.access` (`operacional.py:138-144`). Volume cheio e inodes
  esgotados passam.
- Nenhum código Python lê espaço em disco. O único alerta é o `df` do `ps-verificar`, a 80%, sem
  inodes.
- O parecer de 22/12 reproduziu: disco cheio vira erro 500 e deixa arquivo parcial (R-1, R-2).

**Não se recomenda engordar o `/readiness`.** Ele é consultado a cada poucos segundos e serve para
tirar a instância do ar; o que é lento ou informativo vai para o diagnóstico.

### L-06 — O pré-voo acusa uma recusa por vez · aplicação · P1

Medido: partindo de um ambiente limpo, são **20 rodadas** de `manage.py check` até as settings de
produção carregarem, cada uma nomeando uma variável
([saída](auditoria-prontidao-para-producao-2026-12-24/evidencias/recusas-de-producao.txt)). A
auditoria de 14/10 já registrava o comportamento. Cada rodada leva segundos, mas quem implanta não
vê o tamanho do que falta.

### L-07 — O titular recebe o próprio documento sem conferência · aplicação · P1 · *lido, não reproduzido*

- Todas as rotas da gestão conferem o SHA-256 antes de entregar e respondem 409 com evento na
  trilha quando o arquivo falta ou diverge (`interface/views.py:7087-7149`, por exemplo).
- A rota do candidato não confere: `entregar_ao_titular` abre o arquivo direto
  (`portal/arquivos.py:33-56`). Arquivo ausente levanta `FileNotFoundError`, que o middleware de
  recusa não trata; a leitura do código indica erro 500, sem evento.
- O mesmo vale para a abertura do arquivo no envio da inscrição
  (`inscricoes/application/submissao.py:580`).

É achado de produto, e não do diagnóstico. Fica registrado porque é o primeiro lugar em que uma
perda de arquivo apareceria, e apareceria como erro genérico para o candidato.

### L-08 — Conferências que existem e ninguém chama em produção · aplicação · P1

- `fonte.conferir()` (`publicacoes/infrastructure/fonte.py:190`) e `pdfa.conferir()`
  (`pdfa.py:62`) conferem as fontes e o perfil de cor contra os resumos do código. Só a suíte as
  chama. O brasão é lido no import: se faltar, o módulo não carrega.
- A contagem `N de M` das tabelas protegidas só é impressa na implantação, e não olha os gatilhos.
  A prova de conceito leu as duas camadas, pelo próprio papel de runtime, em 6 ms.
- O veraPDF só roda no CI. Em produção, a conformidade é herdada da release, e é razoável que seja:
  o escritor é determinístico e não depende do ambiente.

### L-09 — Um erro 500 não chega a ninguém · aplicação e infraestrutura · P1

- Sem `ADMINS`, `mail_admins`, `handler500` nem `500.html` (M-2). O `LOGGING` só escreve JSON no
  stdout (`base.py:699-712`).
- O monitor externo de `/health` não vê um 500 numa rota do candidato.

### L-10 — O alerta da base de CEP está mudo no temporizador · infraestrutura · P1

A unidade do manual chama `ExecStartPost=-/usr/local/sbin/ps-manage situacao_dos_ceps` (linha 2707).
O prefixo `-` faz o systemd ignorar o código de saída: a base ausente ou velha não aciona o
`OnFailure`. E `carregar_ceps --se-mudou` com o mesmo arquivo retorna antes de gravar
(`carregar_ceps.py:77-79`), de modo que a execução sem novidade não deixa rastro.

### L-11 — A limpeza diária é uma corrente · infraestrutura · P1

`ps-limpeza` tem três `ExecStart` numa unidade `oneshot`. Se o primeiro falhar, os outros não rodam.
O terceiro apaga as reservas de tentativa do LDAP, que pedem limpeza diária.

### L-12 — "Documentação do Sistema" quebra em produção · aplicação · P1 · *lido*

O pacote de implantação leva só `backend/` (`git archive … backend`, manual §8.3). A página lê
`docs/visao-sistema`, fora dele, com `read_bytes` sem tratamento (`interface/documentacao.py:25,46`).
O item está na barra lateral de toda a equipe. É o R-7 do parecer de 22/12, ainda aberto.

### L-13 — `/metrics` não serve para monitorar · aplicação · P2

Já registrado como I-1 e M-7: exige autenticação da API, que produção não tem, e os contadores são
por worker e zeram no restart.

### L-14 — Limites de envio em três lugares, sem conferência cruzada · infraestrutura · P1

A aplicação aceita PDF de 10 MiB (`base.py:600-602`) e pacote de formalização de 400 MB
(`base.py:620`). O nginx do manual tem 3, 12 e 60 MB por área. O gunicorn tem 120 s. O roteiro de
medição da exportação (§15.4) não tem registro de execução.

### L-15 — O que o manual não pôde ensaiar · infraestrutura · P0

nginx, certbot, firewall, systemd, restic e os scripts inteiros. O backup externo e a restauração
continuam "abertos" no parecer de 22/12 (I-2), e o ensaio em VM limpa também (I-5).

### L-16 — Falhas de envio sem código de evento · aplicação · P2

O formatador de log só emite campos de uma lista fixa (`shared/observability.py:76-87`). A maior
parte dos envios falha com mensagem de texto e sem `code`. Para o journal isso é procurar por frase.

### L-17 — Serviços externos sem sonda de conexão · aplicação · P2

A Caixa tem uma leitura sem gravação, usada por clique. O Ollama tem duas consultas no manual. O
ifes-ads não tem nenhuma: o comando sempre envia.

### Já registrados, que continuam valendo

| Item | Origem | Situação |
|---|---|---|
| Autorização institucional do LDAP em produção | B-1 do manual | Código resolvido pela `186`; a autorização é externa |
| Política de retenção e descarte | B-2 do manual, I-1 do parecer | Aberta; decisão institucional |
| Sem classe de autenticação institucional para a API admin | I-1 do manual | Aberta; a API fica fechada |
| gunicorn fora do `uv.lock`, sem verificação de hash | I-2 do manual | Aberta |
| Sem `STATIC_ROOT` | I-3 do manual | Aberta, com paliativo no nginx |
| Carga nunca medida em ambiente implantado | I-8 do manual | Aberta |
| Nenhum fluxo roda sob o papel de runtime na suíte | A-02 de 31/10 | Conferir antes de citar como aberto |

---

## 7. Proposta de arquitetura

### 7.1 Uma base, três consumidores

```
                 ┌──────────────────────────────────────────────┐
                 │  diagnostico/  (app novo, só leitura)        │
                 │                                              │
                 │  sondas.py     cada sonda é uma função pura  │
                 │                que devolve um Resultado      │
                 │  catalogo.py   a lista, com grupo, nível,    │
                 │                o que depende e o que fazer   │
                 │  executar.py   roda, mede, limita e grava    │
                 └──────────┬──────────────┬─────────────┬──────┘
                            │              │             │
              manage.py diagnosticar   página da     saída --json
              (quem implanta, sem      gestão        (ps-verificar e
               a gestão no ar)                        monitor externo)
```

**Por que um app próprio, que ninguém importa.** É a regra que a `210` já aplica à integração com o
ifes-ads: o diagnóstico lê os outros apps, e nenhum ato do certame o chama. Uma falha de sonda nunca
desfaz nem atrasa uma inscrição, e um teste de dependência (como o
`tests/test_integracao_ifes_ads_e_ponta.py`) prende a direção.

**O contrato de uma sonda**, no rascunho da prova de conceito:

```python
Resultado(
    estado,          # operacional | atenção | falha | não configurado | não se aplica | não verificado
    nivel,           # C configurado | D disponível | T testado
    evidencia,       # uma frase, sem segredo: o que foi de fato verificado
    depende,         # o que deixa de funcionar
    o_que_fazer,     # orientação, com o comando quando houver
    verificado_em,   # carimbo
    duracao_ms,
)
```

Três regras do contrato:

- **A sonda diz o que provou, e não o que supõe.** "Conectou e autenticou; nada foi enviado" é
  nível D. Só a mensagem de teste é nível T, e nem ela prova entrega.
- **Sem resultado não há verde.** Sonda que não rodou, que estourou o tempo ou cujo resultado
  venceu aparece como "não verificado".
- **Nenhum segredo sai.** Senha, credencial e chave aparecem como "presente" ou "ausente", como a
  `073` já prova por teste (`SC-621`).

### 7.2 As sondas, em três classes

| Classe | O que são | Quem dispara | Exemplos |
|---|---|---|---|
| **Passivas** | Leem configuração, banco e disco. Sem efeito e sem rede | Qualquer consumidor, a qualquer hora | Versão, modo de produção, migrations, trava append-only, espaço, fontes, base de CEP, batimento das rotinas, fila dos avisos |
| **De conexão** | Contatam um serviço sem pedir nada a ele | Comando e página, com tempo-limite curto | Correio (abrir, negociar, autenticar, fechar); LDAP (o `verificar_endpoint` que já existe); gravar, reler e apagar no disco; compor um PDF em memória |
| **Ativas** | Produzem um efeito controlado fora do sistema | Só por gesto de uma pessoa, com confirmação, limite e trilha | Mensagem de teste à caixa de quem pede |

A prova de conceito implementou 17 sondas das duas primeiras classes: **774 ms no total**, a maior
parte na conexão de correio.

### 7.3 O batimento das rotinas

É a única gravação nova que a proposta pede, e é o que fecha a L-01.

- Uma tabela pequena, `ExecucaoDeRotina`, com uma linha por rotina: nome, início e fim da última
  execução, desfecho e um resumo curto.
- **Não é append-only**, e não entra no `M` do provisionamento: é estado operacional, como as
  tabelas da `060`. O histórico continua no journal.
- Cada comando periódico grava ao terminar, inclusive quando não havia nada a fazer. São quatro
  comandos: `despachar_avisos`, `enviar_eventos_ao_ifes_ads`, `carregar_ceps` e a limpeza, que
  ganha comando próprio.
- A sonda compara a idade do batimento com o intervalo esperado da rotina: mais de três intervalos
  é atenção, mais de dez é falha. Rotina desligada por chave é "não se aplica".

O backup fica de fora de propósito. Ele roda como root, fora da aplicação, e a prova dele é a
restauração, que nenhuma sonda alcança.

### 7.4 O envio do código, registrado

Para a L-02, a menor mudança é gravar no próprio pedido de código o desfecho do envio: aceito pelo
servidor ou falhou. É um campo num registro que já existe e já é apagado pela limpeza. Com ele, a
sonda diz "nos últimos 15 minutos, 42 códigos aceitos e 0 falhas", que é a evidência mais direta de
que candidatos estão conseguindo entrar. Não acrescenta dado pessoal.

### 7.5 O que a base **não** faz

- Não edita configuração. Os valores continuam no ambiente; a página só os lê. A regra de
  precedência que a auditoria de 14/10 pediu continua sem resposta, e não é preciso respondê-la.
- Não substitui o `/readiness`, que continua raso e rápido.
- Não guarda série histórica nem desenha gráfico. Isso é monitoramento.
- Não agenda a si mesma. Quem a chama periodicamente é o `ps-verificar`, pelo comando.

---

## 8. Proposta da área administrativa

### 8.1 Quem acessa

Os papéis existentes foram lidos em `seguranca/acessos.py`. O **Administrador institucional** é o
único papel de escopo institucional, é concedido só por comando de implantação, e já acumula, por
três decisões sucessivas, o registro de Unidades (`110`), a habilitação do assistente (`170`) e a
curadoria dos modelos (`188`). As três vezes a razão foi a mesma: um segundo papel pediria um
segundo mecanismo de designação.

**Recomendação:** uma permissão nova, `ambiente:diagnosticar`, por extenso e distinta, acrescentada
ao Administrador institucional pelo mesmo caminho, com a mesma autorização expressa antes do deploy
que as três anteriores exigiram. A permissão distinta permite mudá-la de papel depois sem tocar a
página. **É decisão do usuário** (D-1, seção 14).

Como nas páginas vizinhas, a sessão de demonstração é recusada: a página é da entrada institucional.

### 8.2 A tela

[Protótipo](auditoria-prontidao-para-producao-2026-12-24/prototipo/diagnostico-do-ambiente-v1.html),
com dados ilustrativos sobre componentes reais.

> **Revisto em 24/12/2026, depois do parecer do usuário.** O texto e as capturas desta seção são da
> primeira versão. A [versão revista](auditoria-prontidao-para-producao-2026-12-24/prototipo/diagnostico-do-ambiente.html)
> traz a visão por capacidade no topo, o veredito que não dilui a falha crítica, as evidências da
> infraestrutura e a tolerância de cada rotina, como a spec `222` os define. O que mudou e por quê
> está em [decisao-diagnostico-do-ambiente-2026-12-24.md](decisao-diagnostico-do-ambiente-2026-12-24.md).

![Topo da página](auditoria-prontidao-para-producao-2026-12-24/capturas/01-topo.jpg)

![Correio, banco e arquivos](auditoria-prontidao-para-producao-2026-12-24/capturas/02-correio-banco-e-arquivos.jpg)

![Rotinas e configuração](auditoria-prontidao-para-producao-2026-12-24/capturas/03-rotinas-e-configuracao.jpg)

![O que a página não verifica, e o histórico](auditoria-prontidao-para-producao-2026-12-24/capturas/04-fora-do-alcance-e-historico.jpg)

**Como foi feito.** A moldura é o HTML real da página de Unidades, capturado numa sessão de
Administrador institucional no banco da auditoria. O conteúdo usa só o que a gestão já tem: o
veredito, os indicadores em partes iguais, a tabela rolável, a lista de definição com rótulo e valor
na mesma linha, os botões. A folha própria tem cerca de 30 linhas: seis cores de situação e a largura das
colunas. O item entra na barra ao lado de Unidades e de Assistente do Edital.

**O que a tela decide mostrar:**

- **Um veredito que não arredonda.** "Ambiente no ar, com 1 falha e 2 pontos de atenção", e a frase
  seguinte diz que os não verificados não contam como operacionais.
- **A identificação antes dos números:** ambiente, versão com a data de construção, desde quando
  está no ar e se isso é posterior à última mudança da configuração. É o passo 7 da §10.4 do manual,
  na tela.
- **Seis situações**, com a palavra sempre escrita. "Não verificado" e "não se aplica" são neutros:
  verde só para o que foi verificado.
- **A coluna "O que foi verificado"** é a evidência, e é onde mora a honestidade do nível:
  "Conectou, negociou a segurança e autenticou. Nenhuma mensagem foi enviada."
- **Toda falha e toda atenção dizem o que depende disso e o que fazer**, na própria linha.
- **A seção "O que esta página não verifica"** nomeia backup, certificado, entrega de e-mail,
  capacidade e o certame inteiro. É a defesa contra a falsa sensação de segurança.
- **Histórico curto**: os diagnósticos pedidos por alguém e os testes ativos, com quem e o resultado.

**O relatório exportável** sai pelo compositor de PDF que o sistema já tem, em PDF/A, com a mesma
tabela e sem segredos. Serve de anexo ao checklist de GO-LIVE.

**A 375 px** a página não rola na horizontal; as tabelas rolam dentro da própria caixa, como as
demais da gestão.

### 8.3 O teste ativo

![Mensagem de teste](auditoria-prontidao-para-producao-2026-12-24/capturas/05-mensagem-de-teste.jpg)

A [segunda tela](auditoria-prontidao-para-producao-2026-12-24/prototipo/mensagem-de-teste.html)
segue o molde de confirmação da `110`: mostra a consequência antes do botão.

- **O destinatário não se escolhe.** É o e-mail que o diretório institucional devolveu na entrada
  de quem está pedindo. Não há campo para digitar endereço.
- **Limite de 3 por hora**, para todo o sistema, contado no banco como os demais limites.
- **Fica na trilha**, com autor e resultado.
- **O resultado vence em 7 dias.** Depois disso a linha volta a "não verificado".
- **Aceita não é entregue.** A pessoa confirma o recebimento num segundo gesto, e é esse gesto que
  o histórico guarda como evidência de entrega.

**Uma dependência normativa.** A `FR-084` da `010` enumera as situações em que o sistema envia
mensagem — hoje "exatamente doze", todas nominais. Um envio de teste pela interface é situação nova, e pede emenda com justificativa, como a
`066` fez para os avisos. A auditoria de 14/10 já registrava: "é uma dependência, e não uma
proibição". A suíte cobra a lista em `tests/test_situacoes_de_mensagem.py`.

---

## 9. Segurança dos testes em produção

| Exigência do pedido | Como a proposta a cumpre |
|---|---|
| Não criar Edital fictício | Nenhuma sonda toca `processos`, `editais` nem `publicacoes` para escrita. Os cenários de treinamento continuam recusados em produção (`production.py:129-135`) |
| Não criar inscrição | Idem. A sonda de disco grava em `<raiz>/.diagnostico/`, fora das cinco origens que o `ps-conferir-documentos` lê |
| Não alterar classificação nem convocação | O app é só leitura sobre os outros, com teste de dependência |
| Não gerar publicação oficial | O PDF de teste é composto em memória e descartado; não vira `Publicacao` |
| Não notificar candidato | O único envio vai à caixa institucional de quem pede. Não passa pela fila dos avisos |
| Não contaminar indicadores | Nenhuma linha em tabela que relatório ou painel leia. O batimento e o histórico moram no app do diagnóstico |
| Não expor segredo | "Presente" ou "ausente"; teste que planta segredo e procura na saída, como o `SC-621` da `073` |
| Não gerar carga | Sondas passivas e de conexão somam menos de 1 s na prova de conceito. Tempo-limite por sonda (5 s) e total (30 s). Uma execução por vez, por trava consultiva, como o despacho. Intervalo mínimo entre execuções pela página |
| Trilha | Verificação pedida por pessoa e teste ativo gravam evento, com autor |
| Confirmação explícita | Só o teste ativo pede; as demais não têm efeito a confirmar |

**Sobre o modo de simulação de Edital em produção: não se recomenda, e o motivo é do domínio.**
Publicação é ato imutável e nada se exclui. Um Edital "de teste" em produção ocuparia número,
apareceria na vitrine ou exigiria um filtro em toda leitura pública, e ficaria para sempre na
trilha. O sistema já responde a isso de duas formas: recusa subir com os cenários de treinamento, e
os oferece inteiros em homologação. O que falta não é simular em produção, e sim **provar que
homologação e produção rodam a mesma versão**, que é a L-04.

---

## 10. Estratégia de validação

### Antes da implantação

| O que | Onde | Hoje |
|---|---|---|
| Suíte, lint, PDF/A | CI | Existe |
| Pré-voo que lista **todas** as pendências de configuração | Comando do diagnóstico | Proposto (L-06) |
| Ensaio de ponta a ponta com os cenários de treinamento | Homologação, com a release candidata | Os cenários existem; falta o roteiro que os amarra à release |
| Envio de arquivo no limite e exportação da formalização no limite | Homologação | Roteiro na §15.4 do manual, sem execução registrada |
| Carga do portal | Homologação | `carga_publica.py` existe e nunca rodou contra ambiente implantado (I-8) |
| Restauração em VM descartável | Infraestrutura | Nunca feita (I-2) |

### Logo depois da implantação

1. `ps-manage diagnosticar` no terminal: todas as sondas passivas e de conexão. Substitui a maior
   parte da §17.1 e os passos 3 e 4 da §10.4, os do correio.
2. Conferir, na saída, que a versão é a que foi homologada.
3. Entrar na gestão pelo LDAP e abrir o Diagnóstico do ambiente. Abrir a página já prova a entrada
   institucional de ponta a ponta.
4. Enviar a mensagem de teste e confirmar o recebimento.
5. Pedir um código de acesso no portal com uma caixa da equipe (§17.2, item 2). Fica um registro de
   identidade dessa caixa, que o manual já aceita e documenta.
6. Baixar o relatório e anexá-lo ao checklist de GO-LIVE.

### Durante a operação

| Camada | Quem | O que vê |
|---|---|---|
| Monitor externo | Infraestrutura do Ifes | `/health` e o certificado, de fora. É a única que vê a VM parada |
| `ps-verificar`, a cada 5 min | O servidor | O que só se vê de dentro (serviços, memória, NTP, backup) **e** a saída do comando do diagnóstico, que passa a cobrir correio e rotinas |
| Diagnóstico do ambiente | Administrador institucional | Sob demanda, e antes de cada período crítico |

**Antes de abrir inscrições e antes de convocar**, o roteiro é curto: abrir a página, verificar
tudo, e não seguir com falha em Correio, Documentos e arquivos ou Rotinas agendadas. Vale estudar,
como evolução, um lembrete na própria gestão quando houver período de inscrições abrindo em 48 horas
e o último diagnóstico tiver mais de um dia.

**O painel não substitui o monitoramento.** Ele não acorda ninguém, não vê a máquina parada e não
guarda série. O que ele acrescenta é o que o monitor de infraestrutura não sabe olhar: a fila dos
avisos, a trava das tabelas, a versão, o correio como a aplicação o usa.

---

## 11. Checklist de prontidão

Complementa o Apêndice B do manual, que continua valendo inteiro. Os itens abaixo são os que esta
auditoria acrescenta ou que hoje não têm evidência.

**Evidência da versão**

- [ ] A versão que o diagnóstico mostra em produção é a que passou pelo ensaio em homologação
- [ ] O serviço subiu depois da última mudança do arquivo de ambiente

**Entrada**

- [ ] `verificar_ldap_institucional` sem falha, em todos os endereços
- [ ] Uma pessoa real entrou na gestão pelo LDAP em produção
- [ ] O primeiro Administrador institucional foi concedido por comando, e a lista de quem tem o
      papel foi conferida antes do deploy

**Correio**

- [ ] Conexão, segurança e conta aceitas, sem envio
- [ ] Mensagem de teste recebida na caixa de entrada, e não no spam, com o remetente certo
- [ ] Código de acesso recebido em menos de 1 minuto por uma caixa de **fora** do domínio do Ifes
- [ ] SPF, DKIM e DMARC conferidos com o setor de correio
- [ ] Limite da conta por minuto e por dia conhecido, e `AVISOS_LIMITE_POR_MINUTO` ajustado a ele
- [ ] O setor de correio sabe a data do último dia de inscrições

**Documentos e arquivos**

- [ ] Gravar, reler e apagar na raiz dos documentos, pelo usuário da aplicação
- [ ] Espaço e inodes abaixo de 70%
- [ ] PDF de 10 MiB enviado em homologação, pelo proxy, sem recusa
- [ ] Exportação da formalização no limite concluída abaixo de 120 s em homologação
- [ ] "Documentação do Sistema" abre em produção (L-12)

**Banco**

- [ ] `N de N` tabelas sem `UPDATE` nem `DELETE`, **e** `N de N` com gatilho ativo
- [ ] Nenhuma migration pendente

**Rotinas**

- [ ] Todos os temporizadores `ps-*` instalados e com próxima execução (`systemctl list-timers`)
- [ ] Cada rotina com batimento dentro do intervalo
- [ ] Alerta de teste recebido em `<EMAIL_ALERTA>`
- [ ] O alerta da base de CEP aciona de fato (L-10)

**Recuperação**

- [ ] Backup externo existente e restauração ensaiada numa VM descartável, com tempo medido
- [ ] `ps-conferir-documentos` sem ausente nem divergente na restauração
- [ ] `DJANGO_SECRET_KEY`, senha do restic e conta do SMTP no cofre, conferidos por segunda pessoa

**Ensaio**

- [ ] Um cenário de treinamento percorrido de ponta a ponta em homologação com a release candidata
- [ ] Carga do portal medida em homologação

**Institucional**

- [ ] Autorização do LDAP em produção (B-1)
- [ ] Política de retenção aprovada (B-2)
- [ ] Canal de `PORTAL_ATENDIMENTO` atendido por alguém
- [ ] Calendário de congelamento: sem deploy no último dia de inscrições nem na publicação

---

## 12. A resposta à pergunta central

**Hoje**, a evidência que o administrador do GPS tem, pela aplicação, é uma só: o sistema subiu. A
recusa de subida prova configuração coerente, e a prontidão prova banco, migrations e a existência
da raiz dos arquivos. Todo o resto está no terminal de quem implantou e na memória dessa pessoa.

**Depois do P0 e do P1 deste roteiro**, serão quatro evidências, cada uma dizendo o próprio limite:

| # | Evidência | Quem a produz | O que prova | O que não prova |
|---|---|---|---|---|
| 1 | **O diagnóstico do ambiente**, datado e com a versão | O sistema, a pedido | Cada componente configurado, alcançável e, onde cabe, testado por operação controlada. Rotinas rodando. Trava das tabelas íntegra | Entrega de e-mail, capacidade, recuperação |
| 2 | **O teste ativo confirmado** | Uma pessoa, com trilha | Uma mensagem saiu do sistema e chegou a uma caixa real | Que chega a todo provedor; que aguenta o pico |
| 3 | **O ensaio em homologação**, com a mesma versão | A equipe, com os cenários de treinamento | Um certame inteiro funciona nesta versão | Que a infraestrutura de produção é igual |
| 4 | **O checklist de GO-LIVE assinado** | Infraestrutura, sistema e encarregado | Backup restaurado, certificado, firewall, monitor externo, política de retenção | — |

**"Segurança razoável" é a soma das quatro, e não a primeira.** A página responde "o ambiente está
como deveria estar agora?". Ela não responde "vai aguentar o último dia de inscrições?" nem
"conseguimos voltar se a VM morrer?". Por isso ela nomeia, na própria tela, o que não verifica.

---

## 13. Roteiro priorizado

**Aplicação** é o que muda no repositório, pelo fluxo SDD. **Infraestrutura** é o que se resolve na
VM ou com a CGTI.

### P0 — indispensável para entrar em produção

| # | O que | De quem | Fecha |
|---|---|---|---|
| P0-1 | Base de sondas e o comando `diagnosticar`, com saída legível e `--json`, sem segredos, com as sondas passivas e de conexão | Aplicação | L-03, parte da L-02 |
| P0-2 | Batimento das rotinas, e o comando próprio da limpeza | Aplicação | L-01 |
| P0-3 | A aplicação lê e mostra a versão implantada | Aplicação | L-04 |
| P0-4 | Desfecho do envio gravado no pedido de código | Aplicação | L-02 |
| P0-5 | Scripts `ps-*` e unidades do systemd versionados no repositório, e ensaiados numa VM limpa | Infraestrutura, com a equipe do GPS | L-03, L-15 |
| P0-6 | `ps-verificar` chama o comando do diagnóstico e alerta por ele | Infraestrutura | L-01, L-02 |
| P0-7 | Backup externo e uma restauração ensaiada | Infraestrutura | L-15 |
| P0-8 | Um canal de alerta que não dependa do SMTP da aplicação | Infraestrutura | L-02 |

O P0 **não inclui a página**. Quem implanta precisa do comando antes de a gestão abrir, e o comando
já entrega a evidência 1 no terminal.

### P1 — importante para a operação

| # | O que | De quem | Fecha |
|---|---|---|---|
| P1-1 | A página "Diagnóstico do ambiente", com a permissão e o histórico | Aplicação | a pergunta central |
| P1-2 | A mensagem de teste pela página, com a emenda da `FR-084` | Aplicação | L-02 |
| P1-3 | O relatório exportável em PDF/A | Aplicação | — |
| P1-4 | O pré-voo lista todas as pendências de uma vez | Aplicação | L-06 |
| P1-5 | A rota do titular confere o arquivo e responde como as da gestão | Aplicação | L-07 |
| P1-6 | `docs/visao-sistema` no pacote, ou a página tolera a ausência | Aplicação e infraestrutura | L-12 |
| P1-7 | Página de erro 500 institucional e contagem de 5xx no alerta | Aplicação e infraestrutura | L-09 |
| P1-8 | Corrigir a unidade do CEP e separar a limpeza em unidades | Infraestrutura | L-10, L-11 |
| P1-9 | Medir o envio no limite e a exportação no limite em homologação | Infraestrutura | L-14 |
| P1-10 | Roteiro de ensaio em homologação por release, com os cenários de treinamento | Equipe do GPS | evidência 3 |

### P2 — maturidade

| # | O que | Fecha |
|---|---|---|
| P2-1 | Sondas de conexão para Caixa, Ollama e ifes-ads | L-17 |
| P2-2 | Código de evento em toda falha de envio | L-16 |
| P2-3 | Lembrete na gestão antes de período crítico sem diagnóstico recente | — |
| P2-4 | Métricas que sobrevivam ao restart, se houver quem as opere | L-13 |
| P2-5 | Etiquetas de release, para a versão ter nome além do SHA | M-9 |

### O que se deixou de fora, de propósito

- **Editar configuração pela interface.** Não reduz risco de entrada em produção, e reabre a regra
  de precedência com o ambiente.
- **Série histórica e gráficos.** É monitoramento.
- **Sonda de backup.** A prova do backup é a restauração.
- **Edital fictício em produção.** Seção 9.

### Sobreposição com frentes em andamento

Os quatro PRs abertos em 24/12 (#728 a #731) tratam de formalização, modelos e Novidades, e não
tocam este tema. A spec `213` (lembretes) vai pendurar tarefa nova no despacho dos avisos:
**convém que o P0-2 venha antes dela**, para que o lembrete já nasça com batimento.

---

## 14. Decisões que são do usuário

| # | Pergunta | Recomendação |
|---|---|---|
| D-1 | Quem acessa o diagnóstico: o Administrador institucional, com permissão nova, ou um papel próprio para quem opera o servidor? | Permissão nova no Administrador institucional, pelo precedente da `110`, da `170` e da `188` |
| D-2 | A página mostra o nome do servidor de correio e os endereços do LDAP, ou só "configurado"? | Mostrar o que a página do assistente já mostra para o Ollama: endereço sim, credencial nunca |
| D-3 | A mensagem de teste pela interface justifica emendar a `FR-084`? | Sim; sem ela, a evidência 2 continua no terminal |
| D-4 | O P0 é uma spec só, ou o comando (P0-1 a P0-4) e a página (P1-1 a P1-3) são duas? | Duas. O comando é pré-requisito de implantação; a página depende da gestão no ar |
| D-5 | Os scripts `ps-*` passam a ser versionados no repositório do GPS? | Sim, numa pasta `implantacao/`, com teste de sintaxe no CI |
| D-6 | Quem assina o ensaio em homologação por release? | A definir; hoje ninguém |

---

## 15. O que esta auditoria não fez

- **Não rodou nada contra infraestrutura real.** O LDAP, o SMTP e a VM dos testes eram fictícios ou
  locais.
- **Não reproduziu a L-07 nem a L-12.** As duas são leitura de código, e estão marcadas.
- **Não mediu a suíte.** Nenhum arquivo de `backend/` mudou.
- **Não escreveu spec.** A proposta precisa de validação antes, como o pedido determina.
- **Não reavaliou os achados de 31/10.** Os que aparecem aqui estão citados com a origem; os
  demais podem ter sido resolvidos desde então.

**O que ficou na máquina:** o banco `ps_diag_1eda42` e os papéis `ps_diag_owner` e
`ps_diag_runtime`, no cluster local. Podem ser apagados com `dropdb ps_diag_1eda42` e
`dropuser ps_diag_owner ps_diag_runtime`.
