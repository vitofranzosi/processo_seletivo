# Implantação em produção numa VM Ubuntu Server

Manual de primeira implantação, arquitetura de produção, atualização, backup e restauração, runbook
e checklists do Sistema de Processos Seletivos e Editais do Cefor/Ifes. É escrito para quem conhece
Linux, mas não conhece o projeto por dentro.

**Como ler.** Cada afirmação sobre o sistema traz a **Evidência** — arquivo e linha do repositório.
O que é **constatado** vem com essa evidência. O que é **recomendado** para produção vem marcado como
recomendação. **Os scripts `ps-*` e as unidades do systemd estão versionados** desde a `222`, na
pasta [`implantacao/`](../implantacao/LEIAME.md): este documento diz o que cada um faz e aponta para
o arquivo, e não traz mais cópia deles. **A configuração do nginx e a do gunicorn não existem no
repositório**: são criadas na VM, pelos comandos daqui.

**Ensaiado, e não só escrito.** Em 29/09/2026 o caminho de produção foi executado contra PostgreSQL
local, com as dependências travadas do `uv.lock` e as settings de produção. Foram ensaiados a
preparação do banco em três passos, o `check --deploy`, o gunicorn atrás de proxy simulado, o CSRF,
o backup com `pg_dump` e a restauração num banco novo. Os resultados estão citados onde servem de
prova. O que **não** pôde ser ensaiado — nginx, certbot, ufw e systemd, por falta de uma VM Ubuntu —
está dito em cada seção. Os scripts e as unidades de `implantacao/` passam pela conferência de
sintaxe da suíte e pelo `shellcheck` do CI, e **continuam nunca ensaiados numa VM** (§28).

Os comandos indicam quem os executa:

- **[admin]** — usuário administrativo pessoal, com `sudo`;
- **[app]** — usuário da aplicação, sempre por meio do `ps-manage`, que troca de usuário sozinho.

Os placeholders:

| Placeholder | Significado |
|---|---|
| `<DOMINIO>` | ex.: `processoseletivo.exemplo.edu.br` |
| `<IP_DO_SERVIDOR>` | IP público fixo da VM |
| `<ADMIN>` | login do administrador |
| `<REDE_ADMINISTRATIVA>` | CIDR de onde o SSH é aceito |
| `<REPOSITORIO>` | `org/repo` no GitHub |
| `<SHA>` | commit a implantar |
| `<SMTP_HOST>`, `<SMTP_USUARIO>` | servidor e conta de envio |
| `<REMETENTE>` | endereço remetente das mensagens |
| `<HOST_BACKUP>` | servidor de backup fora da VM |
| `<EMAIL_ALERTA>` | quem recebe os alertas |
| `<IP_MONITORAMENTO>` | origem do monitoramento externo |
| `<ifes-ads>` | domínio do ifes-ads do mesmo ambiente (§21.5) |

---

## Sumário

1. [Resumo executivo](#1-resumo-executivo)
2. [Arquitetura encontrada no projeto](#2-arquitetura-encontrada-no-projeto)
3. [Arquitetura proposta para produção](#3-arquitetura-proposta-para-produção)
4. [Pré-requisitos](#4-pré-requisitos)
5. [Preparação da VM](#5-preparação-da-vm)
6. [Hardening](#6-hardening)
7. [Instalação das dependências](#7-instalação-das-dependências)
8. [Código e releases](#8-código-e-releases)
9. [Banco de dados](#9-banco-de-dados)
10. [Configuração e segredos](#10-configuração-e-segredos)
11. [Migrations e bootstrap](#11-migrations-e-bootstrap)
12. [Serviço da aplicação](#12-serviço-da-aplicação)
13. [HTTPS/TLS](#13-httpstls)
14. [Reverse proxy](#14-reverse-proxy)
15. [Static, documentos e arquivos privados](#15-static-documentos-e-arquivos-privados)
16. [E-mail](#16-e-mail)
17. [Smoke test](#17-smoke-test)
18. [Backup](#18-backup)
19. [Restore](#19-restore)
20. [Logs e auditoria](#20-logs-e-auditoria)
21. [Monitoramento](#21-monitoramento)
22. [Atualização](#22-atualização)
23. [Rollback](#23-rollback)
24. [Runbook de incidentes](#24-runbook-de-incidentes)
25. [Checklist de segurança e LGPD](#25-checklist-de-segurança-e-lgpd)
26. [Gaps encontrados no projeto](#26-gaps-encontrados-no-projeto)
27. [Possíveis evoluções futuras](#27-possíveis-evoluções-futuras)
28. [Auditoria cruzada](#28-auditoria-cruzada)
- [Apêndice A — Deploy Cheat Sheet](#apêndice-a--deploy-cheat-sheet)
- [Apêndice B — GO-LIVE (imprimível)](#apêndice-b--go-live--processo-seletivo)

A ordem segue a execução, e por isso difere num ponto da ordem pedida: migrations (§11) vêm antes do
serviço (§12), porque o serviço não fica pronto com migration pendente, e o certificado (§13) vem
antes do proxy completo (§14), porque o nginx não carrega um `server` TLS sem certificado.

---

## 1. Resumo executivo

**O sistema ainda não pode entrar em produção institucional.** Há dois bloqueadores (§26):

1. **A entrada da gestão pelo LDAP do Ifes está pronta no código, e não autorizada em produção.**
   A `186` a entregou e a validou em homologação; ativá-la em produção pede autorização e os dados do
   diretório. Sem a configuração do LDAP, `config.settings.production` **recusa subir** (§10.1).
2. **Não existe política institucional de retenção e descarte** de dados pessoais. O README a
   declara precondição para receber dado real.

**O que este documento entrega.** Uma VM endurecida, com a aplicação no ar sob as settings de
produção, que já recusam subir inseguras, e com backup, restauração, monitoramento e atualização
prontos.

**A arquitetura, em uma linha:** nginx (TLS) → gunicorn (systemd, usuário sem privilégio) →
PostgreSQL local, mais um diretório privado de documentos. Não há fila, worker, cache nem
agendador, porque o sistema não os tem (§2). Os únicos jobs são manutenção e backup, por timers do
systemd.

**Os riscos operacionais mais caros, se ignorados:**

- **`DJANGO_SECRET_KEY` é segredo persistente.** Ela assina os códigos de verificação dos
  comprovantes de inscrição. Perdê-la, ou trocá-la, invalida todos os comprovantes já emitidos (§10).
- **O e-mail é o único fator de autenticação do candidato.** SMTP fora do ar significa candidato sem
  acesso (§16).
- **Publicação é imutável e nada é excluído.** Um teste que publique em produção fica público para
  sempre. Nunca rode `seed_demo` em produção (§11, §17).
- **O HSTS de um ano é obrigatório pelo código.** Um certificado vencido torna o site inacessível,
  sem contorno, para quem já o visitou (§13).

---

## 2. Arquitetura encontrada no projeto

Tudo nesta seção é **constatado**.

| Componente | O que existe | Evidência |
|---|---|---|
| Linguagem e framework | Python `>=3.13,<3.14`, Django 5.2.17, DRF 3.16.1, psycopg 3.3 (binary), openpyxl 3.1.5 | `backend/pyproject.toml:9-24`, `backend/uv.lock` |
| Gerenciador de dependências | `uv`, com lock versionado; o Dockerfile fixa o uv 0.9 | `backend/uv.lock`, `Dockerfile:15` |
| SGBD | **Somente PostgreSQL**; SQLite só na suíte. O CI valida contra o PostgreSQL 18 | `config/settings/base.py:503-512`, `config/settings/test.py`, `.github/workflows/backend.yml` |
| Papéis do banco | Dois papéis: migração (dono do esquema) e runtime (DML). O runtime **não** tem `UPDATE`/`DELETE` em 97 tabelas append-only, que também têm gatilhos | `processo_seletivo/seguranca/papeis.py:22-194`, `seguranca/management/commands/provisionar_papeis.py` |
| Preparação do banco | provisionar → migrar → provisionar de novo; a segunda passada é a que tranca. Depois, o registro das Unidades (060), com a role de runtime | `backend/Makefile` (`preparar`), `scripts/docker/entrypoint.sh` |
| Settings | `base`, `development`, `test` e `production`. `production` **recusa subir** com qualquer pressuposto inseguro | `config/settings/production.py` |
| Entrada WSGI | `config.wsgi` usa `production` por padrão; o **`manage.py` usa `development`** | `config/wsgi.py:14`, `manage.py:7` |
| Servidor de aplicação | **Nenhum** entre as dependências. O Dockerfile roda `runserver` e se declara só de desenvolvimento | `pyproject.toml:9-24`, `Dockerfile:8-10,60` |
| Workers, filas, agendador | **Não existem.** Prazos, fases do Cronograma e vigência de Retificação são calculados na leitura | ausência de celery, rq, huey, dramatiq e apscheduler; `inscricoes/domain/periodo.py`, `publicacoes/application/selectors.py` |
| E-mail | SMTP **síncrono**, dentro da requisição: código de acesso, comprovante e convocação. O aviso aos candidatos (066) sai **fora** da requisição, por timer (§16.4). Só STARTTLS (`EMAIL_USE_TLS`), sem `EMAIL_USE_SSL`; `EMAIL_TIMEOUT` desde a 066 | `config/settings/base.py:255-266`, `identidade/application/mensagem.py`, `convocacao/application/comunicar.py` |
| Cache | Nenhum `CACHES`. O limite de pedidos de código é contado **no banco** | `identidade/application/desafio.py:14-16` |
| Sessões | Backend de banco padrão, cookie único `sessionid`, validade de 2 semanas. Nada limpa sessões expiradas | ausência de `SESSION_ENGINE` e `SESSION_COOKIE_AGE`; `production.py:342-347` |
| Documentos do candidato | Disco, em `ARQUIVOS_CANDIDATOS_RAIZ`, como `inscricoes/<uuid>/<uuid>.pdf`. O arquivo nunca tem URL, e todo download passa pela aplicação | `inscricoes/storage.py:27-72`, `portal/arquivos.py` |
| Anexos do Edital e PDFs publicados | Bytes **no banco**, em `BinaryField`. O PDF é gerado em Python puro, com fontes base-14, sem dependência de sistema | `editais/models/anexos.py:43`, `publicacoes/infrastructure/pdf.py`, `divulgacao/models.py` |
| Exportação de matrículas | `.xlsx` montado em memória e **não guardado**; fica só o registro da geração | `matriculas/infrastructure/planilha.py`, `matriculas/models.py` |
| Arquivos estáticos | 22 arquivos JS em `interface/static/interface/` e `portal/static/portal/`; desde a `089`, a folha comum da gestão — por área desde a `091`, em `interface/static/interface/gestao/` — e os tokens dos dois canais (`shared/static/shared/tokens.css`, por `STATICFILES_DIRS`); desde a `091`, o estilo de cada tela (`interface/telas/`, `interface/grupos/`) e o da página de erro (`shared/erro.css`). Só o portal ainda tem CSS no documento. **Não há `STATIC_ROOT`** — o `collectstatic` falha (ensaiado) | `config/settings/base.py` (`STATIC_URL`, `STATICFILES_DIRS`) |
| Integrações externas | SMTP. Loteria Federal (`https://servicebus2.caixa.gov.br/...`), chamada **só por ação do gestor**. A base de CEP vem com o sistema, e nenhuma consulta sai do servidor | `sorteios/infrastructure/fontes/loteria_federal.py:24`, `requerimentos/dados/ceps.zip` |
| Saúde | `/health` (não toca o banco), `/readiness` (banco, migrations pendentes e raiz dos documentos gravável; 503 se falhar), `/metrics` (exige autenticação da API) | `processo_seletivo/shared/api/operacional.py` |
| Logs | JSON, uma linha por evento, no **stdout**, com `correlationId`. Não há arquivo de log | `config/settings/base.py:527-540`, `shared/observability.py` |
| Correlação | `X-Correlation-ID` de entrada é aceito (ASCII até 100 caracteres), ecoado na resposta e gravado na auditoria | `shared/api/middleware.py` |
| Auditoria funcional | `RegistroAuditoria`, append-only em três camadas (modelo, gatilho, privilégio), consultável em `/gestao/.../auditoria` e na API | `processo_seletivo/auditoria/` |
| Autenticação da gestão | **LDAP do Ifes** (`186`), único método que produção aceita; o seletor de identidade é só de desenvolvimento | `seguranca/provedores/ldap_ifes.py`, `production.py:306-442` |
| Autenticação do candidato | Sem senha: código de 6 dígitos por e-mail, validade de 10 min, 5 tentativas, 5 pedidos por hora por endereço e 30 por hora por origem | `identidade/domain/codigo.py`, `identidade/application/desafio.py:38-53` |
| Autenticação da API admin | Adaptador de desenvolvimento, que produção recusa; **não há classe institucional** | `seguranca/api/authentication.py`, `production.py:298-328` |
| CORS | Não existe, e não é necessário: a mesma origem serve tudo | ausência de `django-cors-headers` |
| Seeds e fixtures obrigatórias | **Nenhuma.** `seed_demo` é só demonstração | `processos/management/commands/seed_demo.py:1-6` |
| Docker | `Dockerfile` e `compose.yaml` **só para desenvolvimento** | `Dockerfile:8-10`, `compose.yaml:11-13` |

**Conflitos com o cenário pedido:**

- **"Acesso público à aplicação pela Internet"** vale para o portal (`/selecoes/`) e para a API
  pública. Para a gestão, avalie restringir o acesso à rede institucional ou VPN (§27).
- **"Criar o primeiro usuário administrativo"** é um comando da implantação, e não o
  `createsuperuser` (§11.4). O `django.contrib.admin` não está instalado.

---

## 3. Arquitetura proposta para produção

Recomendação. Nada disto está no repositório.

```
                         Internet
                            │
                ┌───────────▼────────────┐
                │ ufw: 22 (só <REDE_ADM>)│
                │      80, 443           │
                └───────────┬────────────┘
                            │ :443 (TLS) / :80 (ACME e 301)
                ┌───────────▼────────────┐   /static/interface/, /static/portal/, /static/shared/
                │ nginx (www-data)       │── alias para a release ativa (JS e CSS)
                │ TLS · limites de corpo │
                │ X-Forwarded-* · manut. │
                └───────────┬────────────┘
                            │ http://127.0.0.1:8000  (loopback, nunca exposto)
                ┌───────────▼────────────┐
                │ gunicorn (systemd)     │  processoseletivo.service
                │ usuário processoseletivo, sem shell, sistema de arquivos só leitura
                └──┬──────────┬──────────┘
                   │          │
   127.0.0.1:5432  │          │  leitura e escrita só aqui
┌──────────────────▼──┐   ┌───▼──────────────────────────────┐
│ PostgreSQL 18       │   │ /var/lib/processoseletivo/arquivos│
│ (postgres)          │   │ documentos dos candidatos (0700)  │
└─────────────────────┘   └───────────────────────────────────┘
        saída: SMTP :587 · servicebus2.caixa.gov.br :443 (dia do sorteio) · backup (sftp)
        timers: ps-backup (diário) · ps-verificar (5 min) · ps-limpeza (diário) · certbot
```

| Componente | Porta | Exposição | Processo e unit | Usuário |
|---|---|---|---|---|
| SSH | 22/tcp | só `<REDE_ADMINISTRATIVA>` | `ssh.service` | root, com login só por chave |
| nginx | 80/tcp, 443/tcp | pública | `nginx.service` | master root; workers `www-data` |
| gunicorn | 127.0.0.1:8000 | **interna** | `processoseletivo.service` | `processoseletivo` |
| PostgreSQL | 127.0.0.1:5432 e socket | **interna** | `postgresql@18-main.service` | `postgres` |
| Backup, verificação e limpeza | — | — | `ps-*.timer` | root, e `processoseletivo` via `ps-manage` |
| certbot | — | — | `certbot.timer` | root |

| Caminho | Conteúdo | Dono e modo | Backup |
|---|---|---|---|
| `/opt/processoseletivo/repo.git` | espelho do repositório | root, 0755 | não: é reconstruível |
| `/opt/processoseletivo/releases/<data>-<sha12>/` | `backend/` do commit, com `venv` próprio, `REVISION` e `PACOTES` | root, só leitura | não: é reconstruível pelo SHA |
| `/opt/processoseletivo/current` | symlink para a release ativa | root | — |
| `/opt/processoseletivo/python/` | CPython 3.13 gerenciado pelo uv | root, 0755 | não |
| `/etc/processoseletivo/app.env` | ambiente de runtime, **com segredos** | root:root, 0600 | **não**: fica no cofre (§10) |
| `/etc/processoseletivo/migracao.env` | credencial do papel de migração | root:root, 0600 | **não**: fica no cofre |
| `/etc/processoseletivo/ia.chave` | a chave que cifra, no banco, a chave de API do serviço de IA (252); o `ps-ativar` a cria | processoseletivo, 0400 | **não**: fica no cofre; perdida, recadastra-se a chave de API |
| `/etc/processoseletivo/restic.env`, `restic.senha` | acesso ao repositório de backup | root:root, 0600 | **não**: fica no cofre |
| `/etc/processoseletivo/integracao-ifes-ads.segredo` | o segredo da integração com o ifes-ads, se ela for ligada (§21.5) | processoseletivo, 0400 | **não**: fica no cofre |
| `/etc/processoseletivo/alerta.env` | destinatário dos alertas | root:root, 0600 | sim |
| `/etc/processoseletivo/gunicorn.conf.py` | configuração do gunicorn | root, 0644 | sim |
| `/var/lib/processoseletivo/arquivos/` | **documentos dos candidatos** | processoseletivo, 0700 | **sim** |
| `/var/lib/processoseletivo/implantacoes.log` | histórico de versões ativadas | root, 0644 | sim |
| `/var/lib/postgresql/18/main/` | dados do PostgreSQL | postgres | sim, via `pg_dump` |
| `/var/backups/processoseletivo/` | dumps locais (7 dias) e marca do último backup | root, 0700 | vai para o restic |
| `/var/log/nginx/processoseletivo.*.log` | acesso e erro do proxy | www-data/adm | não; rotação local |
| journald (`journalctl -u processoseletivo`) | log da aplicação e dos timers | root | não; retenção local |
| `/var/log/postgresql/` | log do banco | postgres/adm | não |

Não há `/var/log/processoseletivo/`: a aplicação só escreve no stdout (`base.py:527-540`), e o
journald já coleta, carimba a hora e rotaciona. Um arquivo à parte duplicaria dado pessoal em log
sem ganho.

---

## 4. Pré-requisitos

| Item | Valor sugerido | Premissa e justificativa |
|---|---|---|
| Sistema | **Ubuntu Server 24.04 LTS**, x86_64 | Suporte padrão até 2029. É a série em que os caminhos abaixo foram pensados: nginx 1.24, systemd 255, timesyncd. Com a 26.04, confira as versões dos pacotes |
| PostgreSQL | **18**, do repositório oficial PGDG | É a versão que o CI valida (`backend.yml`). O README aceita 16+, mas só a 18 é verificada a cada push |
| Python | **3.13**, instalado pelo `uv` | `requires-python = ">=3.13,<3.14"`. O Ubuntu 24.04 traz 3.12 |
| vCPU | 2 no mínimo, **4 recomendadas** | Workers síncronos (2×vCPU+1), PDF gerado em Python puro, PostgreSQL no mesmo host |
| RAM | 4 GB no mínimo, **8 GB recomendados** | ~90 MB por worker ocioso (medido); ~150–250 MB com upload; `shared_buffers` de 1 GB; o resto é cache de página para PDFs |
| Disco do sistema | 40 GB | SO, releases (~150 MB cada, 5 guardadas), logs |
| Disco de dados | pelo cálculo abaixo, **em disco separado do sistema**, dividido em volumes (§5.5) | Crescer o volume de documentos sem mexer no sistema |
| DNS | registro `A` (e `AAAA`, se houver IPv6) de `<DOMINIO>` para `<IP_DO_SERVIDOR>` | Exigido pelo HTTP-01 do Let's Encrypt |
| Portas de entrada | 22 (restrita), 80, 443 | — |
| Saída | 53, 123/udp, 80/443 (apt, PGDG, PyPI, GitHub, ACME, Caixa), 587 para `<SMTP_HOST>`, 22 para `<HOST_BACKUP>` | Alinhe com o firewall institucional |
| Certificado | Let's Encrypt, ou certificado institucional (§13) | Veja se há registro CAA no domínio |
| SMTP | conta institucional com STARTTLS na 587, remetente autorizado (SPF, DKIM) | É o único canal de autenticação do candidato |
| Backup | servidor ou storage **fora da VM**, de preferência append-only | Regra 3-2-1 (§18) |
| Cofre de senhas institucional | obrigatório | Guarda `DJANGO_SECRET_KEY`, a senha do restic e o SMTP |
| Acesso ao console da VM | pelo hipervisor | É o caminho de volta se o SSH falhar (§6) |

**Estimativa de disco para documentos** (premissa a confirmar com o setor):

```
documentos ≈ inscrições por ano × documentos por inscrição × tamanho médio × anos retidos
exemplo: 5.000 × 5 × 1,5 MB × 2 anos ≈ 75 GB   (teto por arquivo: 10 MiB, base.py:435-437)
banco    ≈ 5–20 GB  (Editais, anexos e PDFs publicados em bytea, auditoria)
backup local ≈ 7 dumps × tamanho do dump
```

Comece com o dobro da estimativa e alerta em 80% (§21). Os documentos **só crescem**: não há
expurgo implementado (§26, B-2).

**O SLO de carga não foi medido** (p95 ≤ 2 s nas consultas públicas; RC-96 em
`doc/auditoria-de-consolidacao-2026-09-26.md`). Meça em homologação, com o mesmo dimensionamento,
antes do go-live:

```bash
# de uma máquina externa, contra homologação
cd backend && uv run python scripts/carga_publica.py --base-url https://<DOMINIO_HOMOLOGACAO>/api/v1 --edital <uuid> --workers 50 --duracao 60
```

---

## 5. Preparação da VM

**[admin]** Parta de uma VM recém-instalada, com um usuário administrativo pessoal (`<ADMIN>`) no
grupo `sudo` e a chave SSH dele já autorizada.

### 5.1 Atualização e identidade

```bash
sudo apt update && sudo apt full-upgrade -y
sudo hostnamectl set-hostname processoseletivo
[ -f /var/run/reboot-required ] && sudo reboot
```

### 5.2 Fuso horário e relógio — antes de instalar o PostgreSQL

O relógio decide a validade de 10 minutos do código de acesso, a abertura e o encerramento de
inscrições, a vigência de Retificações, o instante gravado em cada registro de auditoria e o da
publicação de resultados. Relógio errado é ato com data errada.

O banco guarda instantes em UTC (`USE_TZ = True`) e a instituição lê em `America/Sao_Paulo`
(`base.py:17-18`). O fuso do SO define a hora dos logs e dos timers.

```bash
sudo timedatectl set-timezone America/Sao_Paulo
sudo mkdir -p /etc/systemd/timesyncd.conf.d
printf '[Time]\nNTP=a.st1.ntp.br b.st1.ntp.br c.st1.ntp.br d.st1.ntp.br\n' \
  | sudo tee /etc/systemd/timesyncd.conf.d/processoseletivo.conf
sudo systemctl restart systemd-timesyncd
```

Havendo NTP institucional, ponha-o primeiro na lista. Os servidores `*.st1.ntp.br` são os públicos
do NTP.br.

**Como verificar:**

```bash
timedatectl                          # Time zone: America/Sao_Paulo (-03); System clock synchronized: yes
timedatectl timesync-status          # Server: um dos configurados; Offset na casa dos ms
```

### 5.3 Locale para o banco

```bash
sudo locale-gen pt_BR.UTF-8
locale -a | grep -i pt_BR            # pt_BR.utf8
```

### 5.4 Atualizações automáticas de segurança

O Ubuntu Server já vem com `unattended-upgrades` para a origem de segurança.

```bash
cat /etc/apt/apt.conf.d/20auto-upgrades     # as duas linhas com "1"
sudo unattended-upgrade --dry-run -d 2>&1 | tail -3
```

Duas ressalvas de operação:

- O reboot automático fica desligado (`Unattended-Upgrade::Automatic-Reboot "false"`, o padrão).
  Reinicie na janela de manutenção quando existir `/var/run/reboot-required`, e **nunca** no último
  dia de inscrições nem durante a publicação de resultado.
- Os pacotes do PGDG **não** são atualizados automaticamente, porque não são origem de segurança do
  Ubuntu. Confira `apt list --upgradable | grep postgresql` todo mês e aplique na janela.

### 5.5 Discos e pontos de montagem

**Antes de criar diretórios (§6.1) e de instalar o PostgreSQL (§7.2).** O disco de dados vira três
volumes, para que um não encha o outro:

| Ponto de montagem | Conteúdo | Ponto de partida |
|---|---|---|
| `/var/lib/processoseletivo` | documentos dos candidatos | 300 GB |
| `/var/lib/postgresql` | banco | 50 GB |
| `/var/backups/processoseletivo` | dumps locais | 50 GB |

Os tamanhos são os do cenário intermediário de
[`parecer-armazenamento-de-arquivos-2026-12-22.md`](parecer-armazenamento-de-arquivos-2026-12-22.md),
que supõe 500 GB e deixa 100 GB livres para expandir. **Não monte o disco em `/var/lib` inteiro**: ali
também mora o estado do próprio sistema, como os pacotes e o systemd.

**[admin]** `<DISCO>` é o disco de dados **vazio**; confira com `lsblk` antes, porque o `pvcreate` o
apaga.

```bash
sudo apt install -y lvm2
sudo pvcreate /dev/<DISCO> && sudo vgcreate dados /dev/<DISCO>
montar() {                                       # montar <volume> <tamanho> <ponto de montagem>
  sudo lvcreate -n "$1" -L "$2" dados && sudo mkfs.ext4 -q "/dev/dados/$1" && sudo mkdir -p "$3"
  echo "/dev/dados/$1 $3 ext4 defaults,nodev,nosuid 0 2" | sudo tee -a /etc/fstab
}
montar arquivos 300G /var/lib/processoseletivo
montar banco     50G /var/lib/postgresql
montar backup    50G /var/backups/processoseletivo
sudo systemctl daemon-reload && sudo mount -a
```

Se a virtualização entregar um disco para cada finalidade, dispense o LVM e monte cada um no mesmo
ponto. Para crescer um volume, com o serviço no ar: `sudo lvextend -r -L +100G /dev/dados/arquivos`.

**Como verificar**, inclusive depois de reiniciar a VM:

```bash
findmnt /var/lib/processoseletivo; findmnt /var/lib/postgresql; findmnt /var/backups/processoseletivo   # três linhas
```

---

## 6. Hardening

### 6.1 Usuários, grupos e donos

| Usuário | Para quê | Login |
|---|---|---|
| `<ADMIN>` (um por pessoa) | administrar, via `sudo` | SSH por chave |
| `processoseletivo` | roda o gunicorn e o `manage.py` | **nenhum**: `nologin`, sem senha |
| `postgres` | o PostgreSQL, e o provisionamento de papéis por *peer* | nenhum |
| `www-data` | os workers do nginx | nenhum |

Contas pessoais, e não uma conta `admin` compartilhada, porque o `sudo` registra quem fez o quê
(`journalctl _COMM=sudo`), e o `ps-ativar` grava `SUDO_USER` no histórico de implantação.

**[admin]**

```bash
sudo groupadd --system acesso-ssh
sudo usermod -aG acesso-ssh <ADMIN>                    # repita para cada administrador

sudo useradd --system --user-group --home-dir /var/lib/processoseletivo --no-create-home \
  --shell /usr/sbin/nologin processoseletivo

sudo install -d -o root -g root -m 0755 /opt/processoseletivo /opt/processoseletivo/releases
sudo install -d -o root -g processoseletivo -m 0750 /etc/processoseletivo /var/lib/processoseletivo
sudo install -d -o processoseletivo -g processoseletivo -m 0700 /var/lib/processoseletivo/arquivos
sudo install -d -o root -g root -m 0700 /var/backups/processoseletivo /var/backups/processoseletivo/banco
sudo install -d -o root -g root -m 0755 /var/cache/processoseletivo /var/www/letsencrypt /var/www/processoseletivo/_erro
sudo touch /var/lib/processoseletivo/implantacoes.log
```

Por que estes modos:

- `/etc/processoseletivo` é 0750 com grupo da aplicação, porque o gunicorn precisa ler o
  `gunicorn.conf.py`. Os `.env` dentro dele são 0600 root: o **systemd** os lê como root antes de
  trocar de usuário, e a aplicação nunca lê o arquivo.
- `arquivos/` é 0700 da aplicação. Os arquivos dos candidatos nascem 0640 (`225`), e o
  diretório é a primeira barreira.

**Como verificar:**

```bash
id processoseletivo                   # uid de sistema, grupo próprio
getent passwd processoseletivo        # termina em /usr/sbin/nologin
sudo namei -l /var/lib/processoseletivo/arquivos
```

### 6.2 SSH

> ⚠️ **Antes de aplicar, garanta que o login por chave funciona e mantenha uma sessão aberta.**
> Teste numa **segunda** sessão antes de fechar a primeira, e tenha o console do hipervisor à mão.
> Desligar a senha sem chave funcionando, ou pôr `AllowGroups` sem estar no grupo, tranca você
> para fora.

**[admin]**

```bash
ssh-keygen -lf ~/.ssh/authorized_keys          # a sua chave está aqui?
id -nG <ADMIN> | grep -w acesso-ssh            # você está no grupo? (refaça o login se acabou de entrar)

sudo tee /etc/ssh/sshd_config.d/10-processoseletivo.conf >/dev/null <<'CONF'
# Arquivo 10-*: o sshd usa o PRIMEIRO valor encontrado, e este vem antes do 50-cloud-init.conf,
# que em imagens de nuvem religa PasswordAuthentication.
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
AuthenticationMethods publickey
AllowGroups acesso-ssh
MaxAuthTries 3
LoginGraceTime 30
X11Forwarding no
ClientAliveInterval 300
ClientAliveCountMax 2
CONF

sudo sshd -t && sudo systemctl restart ssh
```

**Como verificar** (sem fechar a sessão atual):

```bash
sudo sshd -T | grep -Ei '^(permitrootlogin|passwordauthentication|kbdinteractiveauthentication|allowgroups)'
# permitrootlogin no · passwordauthentication no · kbdinteractiveauthentication no · allowgroups acesso-ssh
# numa SEGUNDA janela:  ssh <ADMIN>@<IP_DO_SERVIDOR>  → entra
#                       ssh -o PubkeyAuthentication=no <ADMIN>@<IP_DO_SERVIDOR>  → Permission denied (publickey)
```

### 6.3 Firewall

**[admin]** A regra do SSH entra **antes** do `enable`.

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from <REDE_ADMINISTRATIVA> to any port 22 proto tcp comment 'SSH administrativo'
#   sem rede administrativa fixa (desaconselhado):  sudo ufw limit 22/tcp comment 'SSH'
sudo ufw allow 80/tcp comment 'HTTP: ACME e redirecionamento'
sudo ufw allow 443/tcp comment 'HTTPS'
sudo ufw show added          # confira antes de ligar
sudo ufw enable
```

O PostgreSQL (5432) e o gunicorn (8000) **não** entram no firewall: escutam só em loopback. O
firewall é a segunda camada, não a primeira.

**Como verificar:**

```bash
sudo ufw status verbose       # Default: deny (incoming); 22 só da rede; 80 e 443 ALLOW
# depois das §9 e §12:
sudo ss -tulpn                # 0.0.0.0/[::] só em :22, :80 e :443; 127.0.0.1:5432 e 127.0.0.1:8000
# de OUTRA máquina:
nmap -Pn -p 1-65535 <IP_DO_SERVIDOR>   # abertas: 80 e 443 (e 22 só se a máquina estiver na rede adm.)
```

### 6.4 Fail2ban — avaliação

Com login só por chave, força bruta de senha no SSH não tem o que adivinhar, e restringir a porta
22 à rede administrativa (§6.3) elimina a exposição — o que é mais forte do que banir depois de N
tentativas. Para o portal, a aplicação já limita os pedidos de código por endereço e por origem, no
banco (`desafio.py:38-53`).

**Recomendação: dispensável com o SSH restrito por origem.** Se o SSH precisar ficar aberto à
Internet, ele reduz ruído no log:

```bash
sudo apt install -y fail2ban
printf '[sshd]\nenabled = true\nbackend = systemd\nmaxretry = 5\nfindtime = 10m\nbantime = 1h\n' \
  | sudo tee /etc/fail2ban/jail.d/sshd.local
sudo systemctl restart fail2ban && sudo fail2ban-client status sshd
```

### 6.5 Superfície restante

```bash
systemctl list-units --type=service --state=running    # nada além do esperado: ssh, nginx, postgresql,
                                                       # processoseletivo, systemd-*, cron, unattended-upgrades…
```

Desligue o que não for usado, como servidores de impressão ou de arquivos herdados da imagem.

---

## 7. Instalação das dependências

O `python-ldap`, da entrada da gestão, só é distribuído como código-fonte: o `ps-construir` o compila,
e por isso a VM precisa do compilador e dos cabeçalhos do OpenLDAP e do SASL. O resto dispensa pacote
do sistema:

- o `psycopg[binary]` traz a `libpq` na própria wheel (`uv.lock`);
- o `openpyxl` é Python puro;
- o PDF é escrito em Python puro, com fontes base-14 (`publicacoes/infrastructure/pdf.py:57-58`).

### 7.1 Pacotes do sistema

**[admin]**

```bash
sudo apt install -y git curl ca-certificates nginx certbot restic dnsutils \
  build-essential libldap2-dev libsasl2-dev      # python-ldap
sudo rm -f /etc/nginx/sites-enabled/default      # o default_server é o deste projeto (§14)
```

### 7.2 PostgreSQL 18 (PGDG)

```bash
sudo apt install -y postgresql-common
sudo /usr/share/postgresql-common/pgdg/apt.postgresql.org.sh     # adiciona o repositório oficial; confirme
sudo apt install -y postgresql-18
```

**Como verificar:**

```bash
pg_lsclusters                                        # 18  main  5432 online postgres …
sudo -u postgres psql -Atc 'show server_version'     # 18.x
```

### 7.3 uv e Python 3.13

Uma versão fixa do `uv`, verificada por checksum, em vez de `curl | sh`. O Dockerfile usa a série
0.9; use uma versão estável igual ou superior, e registre-a.

```bash
UV_VERSAO=<VERSAO_UV>            # ex.: a última 0.9.x ou mais nova, de github.com/astral-sh/uv/releases
cd /tmp
curl -fsSLO "https://github.com/astral-sh/uv/releases/download/${UV_VERSAO}/uv-x86_64-unknown-linux-gnu.tar.gz"
curl -fsSLO "https://github.com/astral-sh/uv/releases/download/${UV_VERSAO}/uv-x86_64-unknown-linux-gnu.tar.gz.sha256"
sha256sum -c uv-x86_64-unknown-linux-gnu.tar.gz.sha256        # deve dizer: OK
tar -xzf uv-x86_64-unknown-linux-gnu.tar.gz
sudo install -m 0755 uv-x86_64-unknown-linux-gnu/uv uv-x86_64-unknown-linux-gnu/uvx /usr/local/bin/

sudo env UV_PYTHON_INSTALL_DIR=/opt/processoseletivo/python uv python install 3.13
sudo chmod -R a+rX /opt/processoseletivo/python
```

**Como verificar:**

```bash
uv --version
sudo env UV_PYTHON_INSTALL_DIR=/opt/processoseletivo/python uv python find 3.13   # caminho sob /opt/processoseletivo/python
```

**Não remova versões antigas do Python** enquanto houver release que as use: o venv de cada release
aponta para o interpretador com que foi criado.

---

## 8. Código e releases

### 8.1 Princípios

- **Produção só recebe commit que está na `main`** e passou no CI (workflow *Backend*: lint,
  formatação, `makemigrations --check` e a suíte contra PostgreSQL 18). O `ps-construir` recusa o
  que não descende da `main`.
- **O repositório não tem tags hoje** (`git tag` vazio). Implanta-se pelo **SHA completo**.
  Recomendação ao projeto: criar uma tag anotada por release (`vAAAA.MM.N`). O script aceita tag
  também, e registra os dois.
- **Cada release é um diretório imutável, com venv próprio.** Rollback de código é trocar um
  symlink (§23).
- **Segredo não entra na release:** ele vive em `/etc/processoseletivo`. O `.dockerignore` e o
  `.gitignore` já excluem `.env`.

### 8.2 Acesso de leitura ao repositório

Use uma *deploy key* só de leitura, e não um token pessoal.

**[admin]**

```bash
sudo ssh-keygen -t ed25519 -N '' -C 'deploy@processoseletivo' -f /root/.ssh/deploy_processoseletivo
sudo cat /root/.ssh/deploy_processoseletivo.pub
# GitHub → repositório → Settings → Deploy keys → Add (sem "Allow write access")
sudo tee -a /root/.ssh/config >/dev/null <<'CONF'
Host github-processoseletivo
  HostName github.com
  User git
  IdentityFile /root/.ssh/deploy_processoseletivo
  IdentitiesOnly yes
CONF
sudo ssh -T github-processoseletivo              # aceite a chave do host; "successfully authenticated"
sudo git clone --mirror git@github-processoseletivo:<REPOSITORIO>.git /opt/processoseletivo/repo.git
```

### 8.3 Scripts de operação

Todos ficam em `/usr/local/sbin`, com dono root e modo 0750. Cada um faz uma coisa.

**Os scripts e as unidades do systemd são arquivos do repositório**, na pasta
[`implantacao/`](../implantacao/LEIAME.md): `sbin/` traz os `ps-*`, e `systemd/`, a unidade da
aplicação e as dos temporizadores. A suíte confere a sintaxe de cada script e as referências de um
arquivo a outro, e o CI roda o `shellcheck`. **Nenhum deles foi ensaiado numa VM.**

**Na primeira vez, instale-os a partir do espelho**, no commit que vai implantar. O `git` roda com
`sudo` porque o espelho é do root; o `tar` extrai num diretório seu.

**[admin]**

```bash
T=$(mktemp -d)
sudo git -C /opt/processoseletivo/repo.git archive --format=tar <SHA> implantacao | tar -x -C "$T"
sudo install -o root -g root -m 0750 "$T"/implantacao/sbin/ps-* /usr/local/sbin/
sudo install -o root -g root -m 0644 "$T"/implantacao/systemd/*.service "$T"/implantacao/systemd/*.timer \
  /etc/systemd/system/
sudo systemctl daemon-reload
rm -rf "$T"
```

As unidades ficam instaladas e **desligadas**. Cada seção adiante liga a sua: a da aplicação na
§12.2, a do backup na §18.4 e as demais na §21.4.

**Como verificar:**

```bash
ls -l /usr/local/sbin/ps-*                                   # dez arquivos, root root, -rwxr-x---
for f in /usr/local/sbin/ps-*; do sudo bash -n "$f" || echo "SINTAXE: $f"; done   # nenhuma linha
ls /etc/systemd/system/processoseletivo.service /etc/systemd/system/ps-*
```

**Daí em diante, quem instala é o `ps-ativar`.** O `ps-construir` leva `implantacao/` para dentro
da release, ao lado de `backend/`, e o `ps-ativar` instala os scripts e as unidades da release que
ativa, e recarrega o systemd: a versão deles é sempre a do código no ar. Cinco consequências:

- **Não edite um script nem uma unidade no servidor.** A ativação seguinte regrava o arquivo, sem
  aviso. O ajuste local de uma unidade vai num *drop-in* (`sudo systemctl edit <unidade>`), que o
  `ps-ativar` não toca; o de um script, na variável de ambiente que ele lê, dita na seção dele.
- **Unidade nova de uma release não se liga sozinha.** O `ps-ativar` grava o arquivo, e
  `sudo systemctl enable --now <nome>.timer` é de quem implanta, uma vez.
- **O que roda antes da ativação é o da release que está no ar.** O `ps-construir` e o `ps-migrar`
  de uma atualização (§22) são os instalados, e não os da release nova. Quando uma release muda um
  dos dois, instale-os antes, pelos comandos acima, com o `<SHA>` novo.
- **Uma release construída antes da `222` não traz a pasta.** O `ps-ativar` avisa, e deixa os
  scripts e as unidades como estão (§23.1).
- **Num servidor instalado antes da `222`**, os scripts em uso ainda são os copiados à mão deste
  manual. Repita a instalação acima, com o `<SHA>` novo, **antes** de construir a primeira release
  que traz a pasta: o `ps-construir` antigo não a leva para a release, e o `ps-ativar` antigo não
  instala nada. A unidade que mudou, a de limpeza (§21.4), entra no mesmo passo. Crie também o diretório das evidências (§10.2).

**`ps-construir`** — constrói uma release a partir de um commit, **sem ativá-la**. Recusa o commit
que não descende da `main`; extrai `backend/`, `implantacao/` e `docs/visao-sistema/`, que é o manual
da tela "Documentação do Sistema"; cria o venv com as dependências travadas do `uv.lock`, inclusive o
gunicorn, do grupo `producao` do `pyproject.toml`; e grava, na raiz da release,
`PACOTES` e `REVISION` — o commit, a referência pedida, quando e por quem foi construída. Imprime o
diretório criado. Arquivo: [`implantacao/sbin/ps-construir`](../implantacao/sbin/ps-construir).

```bash
sudo ps-construir <sha-ou-tag>
```

**`ps-manage`** — o `manage.py` de uma release, com o ambiente de produção, **como o usuário da
aplicação**. É o único jeito de chamar o `manage.py` em produção: sem ele, o `manage.py` cai em
`config.settings.development` (`manage.py:7`) e não enxerga variável nenhuma. O projeto não usa
`python-dotenv`.

Lê o `app.env`, troca para o usuário `processoseletivo` e chama o `manage.py` da release ativa, ou
da que `--release` indicar. Com `--migracao`, lê também o `migracao.env` e conecta como o papel de
migração — só para o `migrate`. Arquivo:
[`implantacao/sbin/ps-manage`](../implantacao/sbin/ps-manage).

```bash
sudo ps-manage [--release DIR] [--migracao] <comando> [argumentos]
```

**`ps-migrar`** — provisionar, migrar, provisionar de novo e semear as Unidades, **sem senha de
superusuário em lugar nenhum**. O provisionamento conecta como `postgres`, por *peer*, pelo socket
local, e usa as settings `base`: o comando só precisa do banco, e as barreiras de `production` não
têm o que dizer sobre ele. As senhas dos papéis vêm do ambiente, nunca da linha de comando, onde
apareceriam no `ps`. Sequência ensaiada em 29/09: `0 de 34`, as migrations, e `34 de 34`; em
23/12/2026 o total é 97.

O quarto passo veio com a `060`, depois do ensaio, e **não foi executado numa VM**: é o
`semear_unidades` que o `make preparar` e o `entrypoint.sh` do compose já rodam
(`scripts/docker/entrypoint.sh`). **Desde a `110` ele é semente, e não sincronização**: num banco
vazio registra as unidades do `unidades.json`; num banco que já tem unidade, não lê o arquivo nem
grava unidade — o registro é da aplicação, pela tela "Unidades" do Administrador institucional. Sem
ele, um banco novo sobe sem Unidade registrada, a criação de Processo recusa com
`unidade_nao_registrada`, a publicação sai sem cabeçalho, e a unidade fica sem os quatro
modelos iniciais de aviso (`066`, `171`), que o mesmo comando garante. **O nome anterior, `sincronizar_unidades`,
continua aceito como apelido**: um `ps-migrar` instalado antes da `110` não falha — a semente roda,
e uma linha no *stderr* pede para atualizar o roteiro. O apelido sai quando nenhum *log* de
implantação tiver mais esse aviso. Roda com a role de runtime e
depois da segunda passada pela mesma razão do `Makefile`: é dado, e não esquema, e só então a role
tem privilégio sobre as tabelas que a migration criou. Fica fora do `--so-provisionar`, usado na
restauração, porque o dump já traz as Unidades.

Na segunda passada o script lê o "N de M" que o provisionamento imprime, e **falha** quando os dois
números diferem: é tabela append-only sem a trava do privilégio. Arquivo:
[`implantacao/sbin/ps-migrar`](../implantacao/sbin/ps-migrar).

```bash
sudo ps-migrar [--so-provisionar] [DIR_DA_RELEASE]      # padrão: a release ativa
```

**`ps-ativar`** — instala os scripts e as unidades da release, aponta `current` para ela, reinicia,
espera o `/readiness` e **registra**. A instalação vem antes da troca do `current`: se falhar, a
release antiga segue no ar. O reinício é `restart`, e não HUP, porque o master do gunicorn manteria
o venv e o diretório da release antiga. Cada ativação, bem-sucedida ou não, ganha uma linha em
`/var/lib/processoseletivo/implantacoes.log`. Arquivo:
[`implantacao/sbin/ps-ativar`](../implantacao/sbin/ps-ativar).

```bash
sudo ps-ativar /opt/processoseletivo/releases/<nome>
```

### 8.4 Construir a primeira release

**[admin]** Escolha o commit: o último da `main` com o workflow *Backend* verde, conferido na aba
*Actions* do GitHub ou com `gh run list --branch main --workflow Backend`.

```bash
sudo git -C /opt/processoseletivo/repo.git log --oneline -5 main
R=$(sudo ps-construir <SHA> | tail -1); echo "$R"
```

**Como verificar:**

```bash
cat "$R/REVISION"                                   # commit=<SHA>
grep -Ei '^(django|gunicorn|psycopg)==' "$R/PACOTES"  # django==5.2.x, gunicorn==26.2.0, psycopg==3.3.x
"$R/venv/bin/python" --version                      # Python 3.13.x
```

**Qual versão estava em produção no dia X?** Consulte o histórico de ativações. Ele entra no
backup (§18).

```bash
cat /var/lib/processoseletivo/implantacoes.log      # data · estado · commit · release · anterior · quem
cat /opt/processoseletivo/current/REVISION          # a de agora
```

---

## 9. Banco de dados

### 9.1 Configuração

**[admin]** O Ubuntu inclui `conf.d/` no `postgresql.conf`, e por isso a configuração do projeto
fica num arquivo próprio:

```bash
sudo tee /etc/postgresql/18/main/conf.d/processoseletivo.conf >/dev/null <<'CONF'
# Só loopback: a aplicação está no mesmo host. Nunca '*'.
listen_addresses = 'localhost'
password_encryption = 'scram-sha-256'
timezone = 'America/Sao_Paulo'          # para quem usa psql; a aplicação conecta em UTC (USE_TZ)
log_timezone = 'America/Sao_Paulo'

# 8 GB de RAM dividida com o gunicorn e com o cache de página dos documentos.
shared_buffers = 1GB
effective_cache_size = 4GB
work_mem = 16MB
maintenance_work_mem = 256MB

# Logs sem valores de parâmetro: consultas carregam CPF, e-mail e nome.
log_min_duration_statement = 2000
log_parameter_max_length = 0
log_parameter_max_length_on_error = 0
log_lock_waits = on
log_line_prefix = '%m [%p] %q%u@%d '
CONF
```

O `pg_hba.conf` é substituído por uma versão mínima: o superusuário só por *peer*, e os dois papéis
da aplicação só pelo loopback, com senha:

```bash
sudo cp /etc/postgresql/18/main/pg_hba.conf /etc/postgresql/18/main/pg_hba.conf.original
sudo tee /etc/postgresql/18/main/pg_hba.conf >/dev/null <<'CONF'
# TYPE  DATABASE           USER                                                ADDRESS        METHOD
local   all                postgres                                                           peer
host    processo_seletivo  processo_seletivo_runtime,processo_seletivo_owner   127.0.0.1/32   scram-sha-256
host    processo_seletivo  processo_seletivo_runtime,processo_seletivo_owner   ::1/128        scram-sha-256
CONF
sudo systemctl restart postgresql@18-main
```

### 9.2 O banco

O locale é explícito, para não herdar o do instalador. Os papéis **não** são criados aqui: quem os
cria é o `provisionar_papeis`, na §11, com a política versionada em `seguranca/papeis.py`.

```bash
sudo -u postgres createdb --encoding=UTF8 --locale=pt_BR.UTF-8 --template=template0 processo_seletivo
# Ninguém conecta por herança de PUBLIC; o provisionar_papeis concede CONNECT aos dois papéis.
# Ensaiado: a aplicação conecta normalmente depois deste REVOKE.
sudo -u postgres psql -c 'REVOKE CONNECT ON DATABASE processo_seletivo FROM PUBLIC;'
```

**Nota sobre o collation.** O CI roda com o locale padrão da imagem `postgres:18` (`en_US.utf8`),
cuja ordenação de texto latino é equivalente à de `pt_BR`. Numa **troca de versão do Ubuntu**, a
glibc pode mudar a ordenação e invalidar índices de texto: rode `REINDEX DATABASE` na janela de
manutenção dessa troca.

**Como verificar:**

```bash
sudo ss -ltnp | grep 5432                                     # só 127.0.0.1:5432 e [::1]:5432
sudo -u postgres psql -Atc "select datname, pg_encoding_to_char(encoding), datcollate from pg_database where datname='processo_seletivo'"
#   processo_seletivo|UTF8|pt_BR.UTF-8
sudo -u postgres psql -Atc 'select count(*) from pg_hba_file_rules where error is not null'   # 0
```

---

## 10. Configuração e segredos

### 10.1 Variáveis

Os nomes são os que o código lê (`config/settings/base.py`, `config/settings/production.py`).
"Recusa" significa que `production.py` **impede o processo de iniciar** sem ela, com mensagem que
nomeia a variável.

| Variável | Classe | Valor em produção | Evidência e observação |
|---|---|---|---|
| `DJANGO_SETTINGS_MODULE` | obrigatória, comum | `config.settings.production` | O `manage.py` cai em `development` sem ela (`manage.py:7`); o `wsgi.py` já usa `production` |
| `DJANGO_SECRET_KEY` | **obrigatória, segredo persistente** | `<GERAR_SEGREDO_ALEATORIO>` | Recusa se tiver menos de 50 caracteres ou for valor de desenvolvimento (`production.py:75-85`). **Assina os códigos de verificação dos comprovantes** (`inscricoes/domain/autenticidade.py:17,61`) |
| `DJANGO_ALLOWED_HOSTS` | obrigatória, comum | `<DOMINIO>` | Recusa se vazio ou `*` (`production.py:87-92`). O primeiro nome público, que não seja local nem IP, vai no link do lembrete e do comprovante da convocação (`213`) e no do convite para acompanhar as inscrições (`233`); com os avisos ou a central de captação ligados e nenhum, recusa |
| `DB_NAME`, `DB_HOST`, `DB_PORT` | comum | `processo_seletivo`, `127.0.0.1`, `5432` | `base.py:503-512` |
| `DB_ROLE` | comum | `runtime` | `migration` só via `ps-manage --migracao` (`base.py:494-502`) |
| `DB_RUNTIME_USER` | comum | `processo_seletivo_runtime` | — |
| `DB_RUNTIME_PASSWORD` | **obrigatória, segredo** | `<GERAR_SEGREDO_ALEATORIO>` | Recusa se vazia (`production.py:330-334`) |
| `DB_MIGRATION_USER`, `DB_MIGRATION_PASSWORD` | segredo | `processo_seletivo_owner`, `<GERAR_SEGREDO_ALEATORIO>` | **Só** em `migracao.env`: a aplicação em serviço não enxerga |
| `ARQUIVOS_CANDIDATOS_RAIZ` | obrigatória, comum | `/var/lib/processoseletivo/arquivos` | Recusa se ausente, relativa ou dentro do código (`production.py:134-147`) |
| `DJANGO_EMAIL_BACKEND` | obrigatória, comum | `django.core.mail.backends.smtp.EmailBackend` | Recusa console, arquivo, memória e nulo (`production.py:149-172`) |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS` | `EMAIL_HOST` obrigatória com o backend SMTP; as outras, comuns | `<SMTP_HOST>`, `587`, `true` | Recusa `EMAIL_HOST` vazio com o backend SMTP (`production.py:179-187`). Só STARTTLS: uma porta de SSL implícito, como costuma ser a 465, **não funciona** (`base.py:255-266`) |
| `EMAIL_HOST_USER` | comum | `<SMTP_USUARIO>` | Trocar de servidor: §16.5; testar: §10.4 |
| `EMAIL_HOST_PASSWORD` | segredo | do cofre | Rotação: §16.5; testar: §10.4 |
| `DEFAULT_FROM_EMAIL` | obrigatória, comum | `<REMETENTE>` | Recusa se vazio (`production.py:173-178`) |
| `PORTAL_ATRAS_DE_PROXY` | obrigatória, comum | `true` | Recusa sem declaração (`production.py:189-207`). Com `true`, o portal e a entrada LDAP da gestão leem o **último** item do `X-Forwarded-For`, o que o proxy declarado escreveu (`shared/origem.py`) |
| `API_AUTHENTICATION_CLASSES` | obrigatória, comum | `rest_framework.authentication.RemoteUserAuthentication` | **Provisório, e nega tudo.** Passa na barreira (`production.py:302-327`) e **não autentica ninguém**, porque não há `RemoteUserBackend`: a API admin e o `/metrics` respondem 403 (ensaiado). Troque pela classe institucional quando existir |
| `GESTAO_PROVEDOR_INSTITUCIONAL` | obrigatória, comum | `processo_seletivo.seguranca.provedores.ldap_ifes.ProvedorLDAPIfes` | Produção não aceita outro (`production.py:306-319`) |
| `GESTAO_SESSAO_DURACAO_MAXIMA_MINUTOS`, `GESTAO_SESSAO_INATIVIDADE_MINUTOS` | obrigatórias, comuns | `480` e `30` | Decisão de 30/10/2026; recusa sem declaração (`production.py:444-456`) |
| `LDAP_IFES_URIS` | obrigatória, comum | `ldaps://<HOST_LDAP>` | Vários endpoints separados por vírgula. O prefixo acompanha o modo TLS |
| `LDAP_IFES_MODO_TLS` | comum | `ldaps` | Ou `starttls`, com `ldap://` nas URIs. Não há modo sem TLS |
| `LDAP_IFES_CA_ARQUIVO` | obrigatória, comum | `/etc/processoseletivo/ldap-ca.pem` | Cadeia de CA do diretório (§10.2) |
| `LDAP_IFES_BASE_DN`, `LDAP_IFES_BIND_DN` | obrigatórias, comuns | fornecidas por quem administra o diretório | A conta técnica só lê |
| `LDAP_IFES_BIND_SENHA_ARQUIVO` | obrigatória, comum | `/etc/processoseletivo/ldap-bind-senha` | **O caminho**, e não a senha (§10.2) |
| `LDAP_IFES_FILTRO_CONTA` | comum | `"(&(objectClass=user)(sAMAccountName=%s))"` | Um só `%s`. **Entre aspas**: sem elas, o shell dos scripts `ps-*` não lê o arquivo |
| `LDAP_IFES_ATRIBUTO_NOME`, `LDAP_IFES_ATRIBUTO_EMAIL` | obrigatórias, comuns | `displayName`, `mail` | Recusa se não declaradas |
| `LDAP_IFES_ATRIBUTO_IDENTIFICADOR`, `LDAP_IFES_TIMEOUT_*`, `LDAP_IFES_LIMITE_*`, `LDAP_IFES_JANELA_SEGUNDOS` | opcionais | os padrões | `base.py:239-261`. O limite por login precisa ficar abaixo do bloqueio de conta do diretório |
| `DJANGO_SECURE_SSL_REDIRECT` | obrigatória `true` | `true` | `production.py:337,350-355` |
| `DJANGO_SECURE_HSTS_SECONDS` | obrigatória, pelo menos 1 ano | `31536000` | idem |
| `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS` | opcional | **`false`** | O padrão do código é `true`. Veja §13.4 |
| `DJANGO_SECURE_HSTS_PRELOAD` | opcional | **`false`** | O padrão do código é `true`. Veja §13.4 |
| `DJANGO_TRUST_PROXY_SSL_HEADER` | obrigatória **nesta topologia** | `true` | Sem ela, `request.is_secure()` é falso atrás do nginx: o redirecionamento HTTPS entra em laço e o CSRF recusa todo POST (`production.py:358-359`) |
| `RENUNCIA_A_VAGA` | opcional | **ausente**, até as validações | A renúncia à vaga (`208`) nasce desligada em produção. Ligada (`true`), exige a variável abaixo |
| `RENUNCIA_A_VAGA_VALIDACAO` | obrigatória com a anterior | o número do processo ou do documento com as respostas às perguntas PN-1 a PN-4 e PN-6 da `208` | Recusa ligar sem ela. Antes de ligar, rode `ps-manage inventariar_desistencias`: ele lista, sem nomes, quem desistiu quando a desistência valia só numa lista |
| `JORNADA_DE_INSCRICAO` | opcional | **ausente**, até a resposta do encarregado de dados | A medição da jornada de inscrição (`266`), que mostra no Relatório do Edital onde as pessoas param. Ligue **antes** de abrir as inscrições: o clique não gravado não se recupera. Ligada (`true`), exige a variável abaixo |
| `JORNADA_DE_INSCRICAO_VALIDACAO` | obrigatória com a anterior | o número do processo ou do documento com a resposta às perguntas de `specs/266-jornada-de-inscricao/dados-pessoais.md` | Recusa ligar sem ela |
| `INTEGRACAO_IFES_ADS` | opcional | **`false`**, até o encarregado de dados e a política de privacidade | O envio dos eventos de conversão ao ifes-ads (`210`) nasce desligado. Ligado (`true`), envia o que acontecer a partir do marco, e exige as três variáveis abaixo **e o mesmo segredo no servidor do ifes-ads**. O passo a passo, na ordem, é a §21.5 |
| `INTEGRACAO_IFES_ADS_URL` | obrigatória com a anterior | `https://<ifes-ads>/api/v1/processo-seletivo/eventos/` | Recusa sem `https://`, com credencial, consulta ou fragmento |
| `INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO` | obrigatória com a anterior | `/etc/processoseletivo/integracao-ifes-ads.segredo` | **O caminho**, e não o segredo. O arquivo tem 32 bytes ou mais, é lido a cada execução e nunca aparece em log |
| `INTEGRACAO_IFES_ADS_DESDE` | obrigatória com a anterior | **a data do dia em que se liga a integração**, ISO 8601 com fuso: `2027-01-04T00:00:00-03:00` | O marco: atos anteriores a ele nunca são enviados. Fica vazia até lá, e o passo 10 da §21.5 a preenche |
| `CENTRAL_DE_CAPTACAO` | opcional | **ausente**, até a resposta a P-3 da spec `232` | A página de televisão com as inscrições em andamento, no menu da gestão, para quem tem o papel Captação ou Gestor, e para quem for convidado a acompanhar um Edital (`233`). O link de uma TV, o Gestor cria pela própria tela, em "Mostrar numa TV" (`234`): nada se configura aqui. TV, só em lugar de acesso restrito à equipe. Ligada sem o bloco `/static/captacao/` do §14, abre sem desenho |
| `CENTRAL_DE_CAPTACAO_INSCRICOES_POR_VAGA` | opcional | `4` | A meta da central: quantas inscrições por vaga imediata se deseja. De 2 em diante |
| `ARQUIVOS_CANDIDATOS_LIMITE_BYTES` | opcional | padrão, 10 MiB | Se mudar, ajuste o `client_max_body_size` de `/selecoes/` (§14) |
| `EDITAL_ANEXOS_LIMITE_BYTES` | opcional | padrão, 5 MiB | Se mudar, ajuste o de `/gestao/` |
| `EDITAL_EXPORTADO_LIMITE_BYTES` | opcional | padrão, 32 MiB | O arquivo de Edital exportado de outra instalação (`255`), com os anexos. Cabe nos 60 MB de `/gestao/` (§14); se subir, ajuste lá |
| `EDITAL_EXPORTADO_LIMITE_DESCOMPRIMIDO_BYTES`, `EDITAL_EXPORTADO_LIMITE_DO_CONTEUDO_BYTES` | opcional | padrão, 64 MiB e 4 MiB | O que o arquivo pode ocupar depois de aberto, e a parte dele que não é anexo. Protegem a memória do servidor: não suba sem medir |
| `SORTEIO_FONTE_TIMEOUT_SEGUNDOS`, `SORTEIO_FONTE_TENTATIVAS` | opcional | padrão, 10 e 3 | `base.py:160-161` |
| `DIAGNOSTICO_EVIDENCIAS_DIR` | comum | `/var/lib/processoseletivo/evidencias` | De onde o diagnóstico do ambiente (`222`) lê o último backup, o ensaio de restauração, a validade do certificado e a verificação externa, que os scripts gravam (§21.3). **Não é exigida na subida**: sem ela, as quatro aparecem como "não verificado". A aplicação só lê o diretório (§10.2) |
| `DIAGNOSTICO_VOLUMES` | opcional | ausente | Caminhos a mais para a verificação de espaço do diagnóstico, separados por vírgula. A raiz dos documentos e a área temporária entram sempre |

**Proibidas em produção** — ausentes, ou `false`:

- `INTERFACE_SELETOR_IDENTIDADE`, `PORTAL_IDENTIDADE_DEMO` e `SORTEIO_FONTE_DE_DEMONSTRACAO`
  (recusam o boot);
- `DB_USER` e `DB_PASSWORD`, fallback que mascararia um `DB_RUNTIME_*` ausente;
- `TEST_DB_ENGINE`.

Não existe `DJANGO_DEBUG`: código nenhum o lê, e `production` fixa `DEBUG = False`
(`production.py:62`). O `.env.example` o trazia até 14/10/2026 (M-8). As `POSTGRES_*` só servem ao `compose.yaml`.

### 10.2 Onde ficam e como se geram

| Arquivo | Conteúdo | Quem lê |
|---|---|---|
| `/etc/processoseletivo/app.env` (0600 root) | tudo da tabela, **menos** `DB_MIGRATION_*` | systemd, como root, antes de trocar de usuário; os scripts `ps-*` |
| `/etc/processoseletivo/migracao.env` (0600 root) | `DB_MIGRATION_USER`, `DB_MIGRATION_PASSWORD` | só `ps-manage --migracao` e `ps-migrar` |
| `/etc/processoseletivo/evidencias.env` (0600 root) | `IP_MONITORAMENTO`, `RESPONSAVEL_INFRAESTRUTURA`, `RESPONSAVEL_MONITORAMENTO` — nenhum segredo | só os scripts que gravam evidência: `ps-backup`, `ps-verificar` e `ps-registrar-restauracao` |

**Formato:** o mesmo arquivo é lido pelo systemd (`EnvironmentFile=`) e pelo shell dos scripts
(`set -a; . arquivo`). Por isso: uma variável por linha, no formato `CHAVE=valor`, e aspas duplas
se o valor tiver espaço. **Nada de `$`, crase ou barra invertida.** Os segredos abaixo saem de
`token_urlsafe`, que só usa `A–Z a–z 0–9 - _`.

**Gerar sem deixar o valor em lugar nenhum além do arquivo.** As **aspas simples** fazem a geração
acontecer dentro do shell do root: o histórico do shell e o registro do `sudo` (`auth.log`) guardam o
comando, e não o valor. Com aspas duplas, o valor seria expandido antes e iria para os dois.

**[admin]**

```bash
sudo install -m 0600 -o root -g root /dev/null /etc/processoseletivo/app.env
sudo install -m 0600 -o root -g root /dev/null /etc/processoseletivo/migracao.env
sudo sh -c 'g() { python3 -c "import secrets; print(secrets.token_urlsafe(64))"; }
  echo "DJANGO_SECRET_KEY=$(g)"                     >> /etc/processoseletivo/app.env
  echo "DB_RUNTIME_PASSWORD=$(g)"                   >> /etc/processoseletivo/app.env
  echo "DB_MIGRATION_USER=processo_seletivo_owner"  >> /etc/processoseletivo/migracao.env
  echo "DB_MIGRATION_PASSWORD=$(g)"                 >> /etc/processoseletivo/migracao.env'
sudo -e /etc/processoseletivo/app.env        # complete com o modelo abaixo; a senha do SMTP é digitada aqui
```

Modelo do restante do `app.env`:

```
DJANGO_SETTINGS_MODULE=config.settings.production
DJANGO_ALLOWED_HOSTS=<DOMINIO>
DB_NAME=processo_seletivo
DB_HOST=127.0.0.1
DB_PORT=5432
DB_ROLE=runtime
DB_RUNTIME_USER=processo_seletivo_runtime
ARQUIVOS_CANDIDATOS_RAIZ=/var/lib/processoseletivo/arquivos
DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=<SMTP_HOST>
EMAIL_PORT=587
EMAIL_USE_TLS=true
EMAIL_HOST_USER=<SMTP_USUARIO>
EMAIL_HOST_PASSWORD=<SMTP_SENHA>
DEFAULT_FROM_EMAIL=<REMETENTE>
PORTAL_ATRAS_DE_PROXY=true
API_AUTHENTICATION_CLASSES=rest_framework.authentication.RemoteUserAuthentication
GESTAO_PROVEDOR_INSTITUCIONAL=processo_seletivo.seguranca.provedores.ldap_ifes.ProvedorLDAPIfes
GESTAO_SESSAO_DURACAO_MAXIMA_MINUTOS=480
GESTAO_SESSAO_INATIVIDADE_MINUTOS=30
LDAP_IFES_URIS=ldaps://<HOST_LDAP>
LDAP_IFES_MODO_TLS=ldaps
LDAP_IFES_CA_ARQUIVO=/etc/processoseletivo/ldap-ca.pem
LDAP_IFES_BASE_DN="<BASE_DN>"
LDAP_IFES_BIND_DN="<DN_DA_CONTA_TECNICA>"
LDAP_IFES_BIND_SENHA_ARQUIVO=/etc/processoseletivo/ldap-bind-senha
LDAP_IFES_FILTRO_CONTA="(&(objectClass=user)(sAMAccountName=%s))"
LDAP_IFES_ATRIBUTO_NOME=displayName
LDAP_IFES_ATRIBUTO_EMAIL=mail
DJANGO_SECURE_SSL_REDIRECT=true
DJANGO_SECURE_HSTS_SECONDS=31536000
DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=false
DJANGO_SECURE_HSTS_PRELOAD=false
DJANGO_TRUST_PROXY_SSL_HEADER=true
DIAGNOSTICO_EVIDENCIAS_DIR=/var/lib/processoseletivo/evidencias
INTEGRACAO_IFES_ADS=false
INTEGRACAO_IFES_ADS_URL=https://<ifes-ads>/api/v1/processo-seletivo/eventos/
INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO=/etc/processoseletivo/integracao-ifes-ads.segredo
INTEGRACAO_IFES_ADS_DESDE=
```

**As quatro linhas do ifes-ads entram já, com a chave em `false`.** Desligada, nenhuma das outras três é
exigida: o arquivo do segredo ainda nem existe, e o marco (`_DESDE`) fica vazio até o dia de ligar. Não
mude a chave para `true` aqui: o passo a passo, que envolve também o servidor do ifes-ads, é a §21.5.

**Os dois arquivos do LDAP.** A aplicação os lê a cada entrada, e por isso eles são legíveis pelo grupo
dela, e só por ele. A senha é digitada no editor, e o arquivo não tem mais nada:

```bash
sudo install -m 0640 -o root -g processoseletivo <CADEIA_DE_CA>.pem /etc/processoseletivo/ldap-ca.pem
sudo install -m 0640 -o root -g processoseletivo /dev/null /etc/processoseletivo/ldap-bind-senha
sudo -e /etc/processoseletivo/ldap-bind-senha
```

A rotação da senha e a interrupção de emergência estão em
[`ativacao-do-sso-institucional.md`](ativacao-do-sso-institucional.md).

**O diretório das evidências, e quem responde por elas** (`222`). O diagnóstico do ambiente mostra
quatro fatos que só a infraestrutura conhece: o último backup, o último ensaio de restauração, a
validade do certificado e a última consulta do monitor externo. Os scripts os gravam num diretório
(§18.4, §19.5 e §21.3), e a aplicação **lê e não grava**: dono `root`, grupo da aplicação, modo
`0750`. Não é formalidade. Um diretório ou um arquivo que o usuário da aplicação pudesse gravar não
seria evidência da infraestrutura, e a aplicação o recusa, com o motivo na tela.

```bash
sudo install -d -o root -g processoseletivo -m 0750 /var/lib/processoseletivo/evidencias
sudo install -m 0600 -o root -g root /dev/null /etc/processoseletivo/evidencias.env
sudo -e /etc/processoseletivo/evidencias.env
```

```
IP_MONITORAMENTO=<IP_MONITORAMENTO>
RESPONSAVEL_INFRAESTRUTURA="<SETOR_DA_INFRAESTRUTURA>"
RESPONSAVEL_MONITORAMENTO="<SETOR_DO_MONITORAMENTO>"
```

- **`IP_MONITORAMENTO`** é a origem do monitor externo, a mesma do `allow` da §14.4: um endereço, ou
  vários separados por vírgula, sem faixa em CIDR. É por ele que o `ps-verificar` acha a consulta do
  monitor no registro de acesso do nginx. Sem ele, a verificação externa fica "não verificado".
- **Os dois responsáveis são um setor ou uma função, e nunca o nome de uma pessoa**: aparecem na
  tela do diagnóstico. Sem o arquivo, os scripts gravam "Infraestrutura".

```bash
sudo stat -c '%a %U:%G' /var/lib/processoseletivo/evidencias          # 750 root:processoseletivo
sudo -u processoseletivo test -w /var/lib/processoseletivo/evidencias && echo "GRAVÁVEL: corrija" || echo ok
```

**Copie para o cofre institucional de senhas, agora:**

- `DJANGO_SECRET_KEY` — **insubstituível**;
- `DB_RUNTIME_PASSWORD` e `DB_MIGRATION_PASSWORD` — regeneráveis na restauração, mas é mais simples
  ter;
- a senha do SMTP e a da conta técnica do LDAP;
- o segredo da integração com o ifes-ads, quando for gerado (§21.5);
- mais tarde, a senha do restic (§18) — **insubstituível**: sem ela, o backup é ilegível.

**Como verificar:**

```bash
sudo stat -c '%a %U:%G %n' /etc/processoseletivo/*.env        # 600 root:root
sudo grep -cE '^[A-Z_]+=' /etc/processoseletivo/app.env        # ~40 linhas
sudo grep -nE '\$|`|\\' /etc/processoseletivo/*.env && echo "CARACTERE PROIBIDO" || echo ok
```

### 10.3 Ambientes

| | Desenvolvimento | Homologação | Produção |
|---|---|---|---|
| Como sobe | `docker compose up` ou `make runserver` (README) | **Esta mesma receita**, em outra VM | esta receita |
| Settings | `config.settings.development` (`DEBUG` ligado, sorteio de demonstração) | `config.settings.production` | `config.settings.production` |
| Identidade | seletor e demo ligados | **a mesma barreira de produção**: só LDAP | só LDAP |
| Domínio | `localhost` | `<DOMINIO_HOMOLOGACAO>`, com certificado próprio | `<DOMINIO>` |
| Banco | local, descartável | próprio, **só com dado sintético** | próprio |
| E-mail | console ou mailpit | SMTP real, só com caixas de teste da equipe | SMTP institucional |
| Documentos | `/tmp/...` ou volume | raiz própria | `/var/lib/processoseletivo/arquivos` |
| Segredos | fracos, do `.env.example` | **gerados, e diferentes dos de produção** | cofre |
| Logs | terminal | journald | journald, com retenção definida |
| `seed_demo` | sim | só se o banco for descartável | **nunca** |

**Nunca copie o banco de produção** para desenvolvimento ou homologação: ele tem CPF, endereço,
documentos e dados de matrícula, e o projeto não tem ferramenta de anonimização (§26). Uma
homologação com a **mesma `DJANGO_SECRET_KEY`** de produção validaria comprovantes de produção, então
não reuse.

#### Levar um Edital de uma instalação a outra — pela tela, e não pelo banco

Desde a `255`, a configuração de um Edital publicado ou encerrado sai de uma instalação e entra em
outra por um arquivo, pela própria gestão: **Exportar a configuração**, na página do Edital, e
**Partir de um arquivo**, na composição do Edital de destino. O arquivo leva o que o Edital publicou
e os anexos, e nada de candidatos nem da equipe. Não há comando de servidor, e nenhuma das duas
instalações guarda o arquivo.

Três cuidados de quem opera os ambientes:

- **A produção nunca atrás da homologação na hora de importar.** O arquivo exportado por uma versão
  mais nova do GPS é recusado pela mais antiga, com essa orientação na tela. Atualize a produção
  antes de importar o que a homologação exportou.
- **As duas instalações não se comportam igual.** A renúncia à vaga, a central de captação e a fonte
  de demonstração do sorteio diferem entre os ambientes (as chaves desta seção). A conferência da importação mostra as
  diferenças que alcançam o Edital; ela não as resolve, e não muda configuração nenhuma.
- **O arquivo fica com a pessoa.** Entre o ensaio e a publicação, quem o guarda é quem o baixou. Ele
  não tem dado de candidato, e tem os textos e os anexos como foram publicados.

#### Homologação funcional antes do SSO — outro ambiente, e não esta VM

Para que pessoas da equipe validem as telas da gestão sem o LDAP, há um **quarto ambiente**, ao
lado dos três da tabela, e **não** no lugar da homologação: a VM de homologação continua com as
settings de produção, porque o valor dela é ensaiar esta receita. A decisão e a comparação
com o seletor estão na D-017 e na D-018 da spec `110`; o roteiro é o G do quickstart dela.

| Item | Homologação funcional |
|---|---|
| Onde | a máquina de quem conduz a sessão, ou um *host* próprio; **nunca** a VM de homologação |
| Como sobe | o `compose.yaml` do repositório (imagem de desenvolvimento, `runserver`, um processo só) |
| Settings | `config.settings.development`, sem mudança |
| Identidade | no `backend/.env` do ambiente: `INTERFACE_SELETOR_IDENTIDADE=false` e `GESTAO_PROVEDOR_INSTITUCIONAL=tests.homologacao.provedor.ProvedorDeHomologacao` |
| Quem entra | as pessoas que a implantação cadastrar com `--provedor homologacao`, pelos comandos de administração institucional; a página do provedor lista só elas |
| Banco | novo, só com dado sintético; nunca cópia de produção |
| Segredos | `DJANGO_SECRET_KEY` gerada para ele, diferente da de produção e da desta VM |
| Perímetro | só `localhost`, até o usuário decidir a exposição (P-6 da spec `110`). Aprovada a rede: rede fechada (VPN ou *firewall* restrito a quem valida) **e** um *proxy* com autenticação básica, uma credencial por pessoa |
| *Proxy* | **não** termina TLS: as settings de desenvolvimento não confiam no `X-Forwarded-Proto`, e a conferência de origem do CSRF recusaria todo POST; o transporte cifrado é o da VPN. Preserva o `Host`, e `DJANGO_ALLOWED_HOSTS` traz o nome usado |
| Vida | sobe para a sessão de validação; o banco se descarta depois |

**O provedor não é autenticação.** Dentro do perímetro, quem chega à página escolhe como qual
pessoa cadastrada entrar. A barreira é o perímetro e o dado sintético. Em produção ele não existe:
`production.py` recusa subir com adaptador do pacote `tests.` e com adaptador que se declara de
teste, e a gestão o recusa em execução sob a marca de produção.

### 10.4 Configurar, verificar e testar o correio e o Ollama

O caminho inteiro, do `app.env` ao correio e ao Ollama comprovados, só com o que a release já
traz. Vale na implantação e em cada troca: de servidor de correio, de conta, de senha, de endereço
ou de modelo do Ollama.

**Os níveis não se confundem**, e cada passo diz o que prova:

- **Ler a configuração** (passo 3) não contata ninguém.
- **Conexão e conta** (passos 4 a 6) contatam o serviço sem efeito: nada é enviado, e nada é
  inferido.
- **Ação real** (passos 8 e 9) envia uma mensagem ou carrega o modelo na GPU.

Não pule de nível: uma falha no 4 explica uma falha no 8 melhor do que o contrário.

**[admin]**

#### 1. Preencher

```bash
sudo -e /etc/processoseletivo/app.env
```

O bloco do correio, com os valores do setor de correio (§16.2). A senha é digitada aqui, e nunca na
linha de comando:

```
DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=<SMTP_HOST>
EMAIL_PORT=587
EMAIL_USE_TLS=true
EMAIL_TIMEOUT=20
EMAIL_HOST_USER=<SMTP_USUARIO>
EMAIL_HOST_PASSWORD=<SMTP_SENHA>
DEFAULT_FROM_EMAIL=<REMETENTE>
```

**Só STARTTLS.** O sistema não fala SSL implícito: `EMAIL_USE_TLS=true` negocia a segurança
**depois** de conectar, e não há variável para o contrário. Se o setor de correio só oferecer uma
porta com SSL implícito — a 465 costuma ser essa —, a conexão não se completa. Peça uma porta com
STARTTLS, a 587 por convenção.

**O serviço de IA de produção não tem variável** (252). Ele é o LiteLLM do Ifes, e se configura na
página "Assistente do Edital" da administração institucional: endereço, chave, modelo e conferência.
Produção recusa subir com `ASSISTENTE_SERVICO`. Só uma variável pode ser precisa, e só se o serviço
não atender num endereço terminado em `ifes.edu.br`: `IA_DESTINOS_AUTORIZADOS=<servidor>`.
A chave que cifra a chave de acesso no banco é criada pelo `ps-ativar` (`/etc/processoseletivo/ia.chave`).
**Antes do deploy da `252`**, liste quem tem o papel de Administrador institucional: ele passa a administrar o
serviço de IA, como aconteceu com o assistente e o diagnóstico.

O bloco abaixo, e os passos deste roteiro que falam do Ollama, são de **uma máquina de avaliação**,
fora de produção, que converse direto com um Ollama:

```
ASSISTENTE_SERVICO=ollama
ASSISTENTE_ENDERECO=http://<HOST_DO_OLLAMA>:11434
ASSISTENTE_MODELO=<MODELO>
ASSISTENTE_QUANTIZACAO=<QUANTIZACAO>
ASSISTENTE_CONTEXTO_TOKENS=<CONTEXTO>
ASSISTENTE_TEMPO_LIMITE_SEGUNDOS=90
ASSISTENTE_TETO_SIMULTANEO=2
ASSISTENTE_TOKENIZER=/var/lib/processoseletivo/assistente/tokenizer.json
```

- **`ASSISTENTE_SERVICO` é `ollama`, em minúsculas.** O OpenRouter também é só do desenvolvimento.
- **`ASSISTENTE_ENDERECO` vai na raiz**, sem `/api` no fim: o sistema acrescenta o caminho.
- **`ASSISTENTE_MODELO`** é o nome exato que `ollama list` mostra na L4, e
  **`ASSISTENTE_QUANTIZACAO`** é a quantização como o Ollama a escreve, por exemplo `Q4_K_M`. Os
  dois vêm de quem opera a L4.
- **`ASSISTENTE_TEMPO_LIMITE_SEGUNDOS` fica em no máximo 110**: abaixo dos 120 s do gunicorn
  (§12.1), para que a pessoa receba "tempo esgotado", e não um erro do servidor.
- **Nenhuma variável numérica fica vazia.** Vazia, a carga das settings quebra antes de qualquer
  comando. Ou se preenche, ou se omite a linha, e vale o padrão.
- **O `tokenizer.json`** é o publicado com o modelo, copiado para o caminho acima com dono
  `processoseletivo`. A biblioteca que o lê vem em toda release desde a `252`. Para o serviço
  configurado pela interface, o tokenizer vem com o sistema, e nada se copia.
- **Nenhuma variável liga o assistente.** Com o bloco completo, o assistente continua desligado até o
  Administrador institucional habilitá-lo na página "Assistente do Edital" da gestão, com motivo. É
  decisão institucional, e não da implantação: os passos 5, 6 e 9 funcionam sem ela. A página diz
  se a configuração está completa, mas não testa a conexão — isso é deste roteiro. A página pública
  da seleção não abre em produção. **`ASSISTENTE_PILOTO=true` é recusado**: era a chave que ligava o
  piloto, e passou a ser um atalho só da máquina de desenvolvimento. Se o arquivo de ambiente de uma
  instalação antiga a tiver, apague a linha.
- **Antes do deploy desta versão**, liste quem tem o papel de Administrador institucional: ele passa
  a poder habilitar o assistente. Se houver alguém, a ampliação precisa de autorização expressa, ou
  o papel é retirado antes, como na passagem do registro de Unidades.

#### 2. Pré-voo

```bash
sudo ps-manage check --deploy
```

O mesmo da §11.1. Cada recusa nomeia a variável. Corrija e repita: cada repetição leva segundos e
não reinicia nada. Com o backend SMTP, `EMAIL_HOST` vazio é recusado aqui.

**Os passos 3 e 4, para o correio, num comando só** (`222`):

```bash
sudo ps-manage diagnosticar_ambiente
```

O diagnóstico do ambiente confere que servidor, porta, remetente e segurança do correio estão
declarados, e abre a conexão, negocia o STARTTLS e autentica a conta, **sem enviar nada**. No grupo
"Correio" da saída, cada linha diz a situação, o que depende dela e o que fazer. Ele confere também
o banco, os documentos, as rotinas agendadas e as evidências da infraestrutura (§21.3): numa
máquina que ainda não ligou os temporizadores nem fez o primeiro backup, essas linhas vêm como "não
verificado", o veredito é "não comprovado", e nada disso fala do correio.

**Os passos 3 e 4 continuam aqui, como o caminho manual**, e não são redundantes. O 3 é o único que
**mostra cada valor** lido: é nele que um nome de variável digitado errado aparece. O 4 mostra o
erro cru da etapa em que a conexão parou, que é o que a tabela do fim desta seção interpreta. O
diagnóstico não cobre o Ollama: os passos 5, 6 e 9 não mudam.

Como eles, o comando lê a configuração que **este processo** carregou, e não a dos workers que já
estavam no ar. A própria saída diz isso, e é o passo 7 que liga as duas coisas.

#### 3. Ler a configuração

```bash
sudo ps-manage shell -v 0 -c '
import os
from django.conf import settings as s
print(os.environ["DJANGO_SETTINGS_MODULE"])
for nome in ("EMAIL_BACKEND", "EMAIL_HOST", "EMAIL_PORT", "EMAIL_USE_TLS", "EMAIL_TIMEOUT",
             "EMAIL_HOST_USER", "DEFAULT_FROM_EMAIL",
             "AVISOS_AOS_CANDIDATOS", "AVISOS_LIMITE_POR_MINUTO",
             "ASSISTENTE_PILOTO", "ASSISTENTE_SERVICO", "ASSISTENTE_ENDERECO", "ASSISTENTE_MODELO",
             "ASSISTENTE_QUANTIZACAO", "ASSISTENTE_CONTEXTO_TOKENS",
             "ASSISTENTE_TEMPO_LIMITE_SEGUNDOS", "ASSISTENTE_TETO_SIMULTANEO", "ASSISTENTE_TOKENIZER"):
    print(f"{nome} = {getattr(s, nome)!r}")
for nome in ("EMAIL_HOST_PASSWORD", "ASSISTENTE_CREDENCIAL"):
    print(f"{nome} presente: {bool(getattr(s, nome))}")
'
```

- **A primeira linha tem de ser `config.settings.production`.** Outra coisa é o ambiente de
  desenvolvimento.
- **Os segredos aparecem só como "presente".** Não use `diffsettings` no lugar deste exemplo: ele
  imprime a chave da aplicação e a senha do correio.
- **Confira cada valor.** Um nome de variável digitado errado no `app.env` some sem aviso, e a
  aplicação usa o padrão. É aqui que isso aparece.

**O que isto prova, e o que não prova.** Prova a configuração que **este processo de diagnóstico**
carregou ao ler o `app.env` agora. **Não** prova a dos workers do gunicorn que já estavam
executando: eles leram o arquivo quando subiram. O mesmo vale para os passos 4 a 6, 8 e 9. É o
passo 7 que liga as duas coisas.

#### 4. Correio: conexão, segurança e conta, sem enviar

```bash
sudo ps-manage shell -v 0 -c '
from django.core.mail import get_connection
conexao = get_connection()
conexao.open()
conexao.close()
print("conexão, segurança e conta aceitas; nada foi enviado")
' 2>&1 | tail -n 1
```

Abre a conexão, negocia o STARTTLS e autentica com a conta, e fecha sem mandar mensagem. A última
linha é a frase acima, ou o erro da etapa em que parou: veja a tabela no fim desta seção.

#### 5. Ollama: conexão

```bash
sudo ps-manage shell -v 0 -c '
import json, urllib.request
from django.conf import settings as s
with urllib.request.urlopen(s.ASSISTENTE_ENDERECO + "/api/version", timeout=10) as resposta:
    print("o Ollama responde em", s.ASSISTENTE_ENDERECO, "- versão", json.load(resposta)["version"])
' 2>&1 | tail -n 1
```

**A versão, sozinha, não demonstra que o modelo está disponível, nem que consegue executar.** Ela
prova que há um Ollama naquele endereço, alcançável desta máquina e como o usuário da aplicação.

#### 6. Ollama: o modelo configurado está instalado

```bash
sudo ps-manage shell -v 0 -c '
import json, urllib.request
from django.conf import settings as s
with urllib.request.urlopen(s.ASSISTENTE_ENDERECO + "/api/tags", timeout=10) as resposta:
    nomes = [modelo["name"] for modelo in json.load(resposta)["models"]]
if s.ASSISTENTE_MODELO in nomes:
    print(s.ASSISTENTE_MODELO, "instalado")
else:
    print(s.ASSISTENTE_MODELO, "NÃO instalado; instalados:", ", ".join(nomes) or "nenhum")
' 2>&1 | tail -n 1
```

Prova que o nome confere com um modelo baixado. Ainda **não** prova que ele cabe na GPU nem que
responde: isso é o passo 9.

#### 7. Reiniciar e confirmar que o serviço adotou o arquivo

```bash
sudo systemctl restart processoseletivo
systemctl show -p ActiveEnterTimestamp processoseletivo
sudo stat -c '%y' /etc/processoseletivo/app.env
curl -s -H 'Host: <DOMINIO>' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8000/readiness
```

- **O instante em que o serviço subiu tem de ser posterior à última mudança do arquivo.** Só assim
  os workers leram o que os passos 3 a 6 mostraram.
- **A readiness responde `"status":"ready"`.**
- **O timer dos avisos não precisa de reinício.** O `ps-avisos` relê o `app.env` a cada minuto
  (§16.4). Entre a edição e este passo, os avisos já saem pela configuração nova, e o código de
  acesso ainda pela antiga. Por isso este passo vem logo depois do 6.

#### 8. Envio de teste

```bash
sudo ps-manage sendtestemail <CAIXA_DA_EQUIPE>
journalctl -u processoseletivo --since "10 min ago" | grep -i 'Falha ao enviar' || echo "sem falha registrada"
```

**Aceita pelo servidor não é entregue.** Confira a caixa de entrada **e** o spam, e o remetente.

Como os anteriores, este envio sai do processo de diagnóstico. **Em homologação**, a prova de que os
workers entregam é pedir o código de acesso no portal com uma caixa da equipe. É envio real, para
uma caixa nossa.

#### 9. Inferência efetiva

```bash
sudo ps-manage verificar_servico_de_inferencia
```

A conversa sintética, sem conteúdo de Edital. Ela carrega o modelo na GPU e confere:

- a quantização e o contexto contra o configurado;
- a ocupação da GPU;
- a contagem de tokens.

A última linha é `Divergências: nenhuma`. Com divergência, o comando sai com código 1, e o
assistente não deve ser ligado até a correção. Rode-o fora do horário de uso da L4: ele disputa a
GPU.

#### Quando algo falha

A última linha do passo diz o que aparece. **Nenhuma linha da tabela é um diagnóstico.** Ela lista
as causas possíveis e como separar uma da outra.

| O que aparece | Causas possíveis | Como distinguir e agir |
|---|---|---|
| `ConnectionRefusedError` | porta errada; serviço de correio parado; firewall que rejeita | `nc -vz <SMTP_HOST> <PORTA>` desta máquina; confira a porta com o setor de correio |
| `socket.gaierror` | nome do servidor digitado errado; DNS desta máquina | `getent hosts <SMTP_HOST>`; confira o nome com o setor de correio |
| `TimeoutError: timed out` | rede ou firewall que descarta; endereço ou porta errados; servidor fora do ar | a conexão nem abriu. `nc -vz -w 5 <SMTP_HOST> <PORTA>`: sem resposta, peça a liberação à rede; com resposta, confira o endereço |
| `SMTPServerDisconnected: Connection unexpectedly closed: timed out` | a porta espera TLS desde o início (SSL implícito, que o sistema não suporta); a porta é de outro serviço; servidor travado | a conexão abriu, e a saudação SMTP não veio. `openssl s_client -connect <SMTP_HOST>:<PORTA>`: se negociar TLS, é SSL implícito, e a ação é pedir a porta com STARTTLS. Se não negociar, confira a porta |
| `SMTPNotSupportedError: STARTTLS extension not supported` | a porta não oferece STARTTLS; o servidor só cifra em outra porta | `openssl s_client -starttls smtp -connect <SMTP_HOST>:<PORTA>`; peça ao setor de correio a porta com STARTTLS |
| `SMTPAuthenticationError` | usuário ou senha errados; conta sem permissão de envio por esse servidor | confira a conta no cofre e com o setor de correio. A senha nunca aparece na saída, e não precisa aparecer |
| `URLError` … `Connection refused` (Ollama) | porta errada; Ollama parado; firewall | `nc -vz <HOST_DO_OLLAMA> 11434`; confira com quem opera a L4 |
| `URLError` … `timed out` (Ollama) | rede ou firewall entre esta máquina e a L4; endereço errado | `nc -vz -w 5 <HOST_DO_OLLAMA> 11434`; peça a liberação à rede |
| `HTTPError: HTTP Error 404` (Ollama) | `ASSISTENTE_ENDERECO` com `/api` ou outro caminho no fim | deixe só esquema, host e porta |
| `NÃO instalado` (passo 6) | nome diferente do que `ollama list` mostra; modelo não baixado | compare com a lista impressa; peça a quem opera a L4 |
| `serviço desconhecido` (passo 9) | `ASSISTENTE_SERVICO` com maiúscula, espaço ou outro valor | escreva `ollama` |
| `sem tokenizer` (passo 9) | release construída sem `--extra assistente`; `tokenizer.json` fora do caminho ou sem permissão | veja o passo 1 |
| `a quantização servida é` / `o contexto do modelo é` (passo 9) | o servidor serve outra versão do modelo; o valor configurado está errado | confirme com quem opera a L4 qual dos dois está certo, e corrija o outro |
| `o modelo está` …`% na CPU` (passo 9) | o modelo não coube inteiro na GPU; outro serviço ocupa a GPU | `nvidia-smi` e `ollama ps` na L4, com quem a opera |

---

## 11. Migrations e bootstrap

### 11.1 Pré-voo das settings, antes de tocar o banco

**[admin]**

```bash
R=/opt/processoseletivo/releases/<nome>          # a construída na §8.4
sudo ps-manage --release "$R" check --deploy
```

**Sucesso** é terminar sem `ERRORS`. Com os valores da §10, o esperado são exatamente dois avisos,
`security.W005` (subdomínios) e `security.W021` (preload), consequência deliberada do §13.4 — foi o
resultado do ensaio. Um `ImproperlyConfigured` é a barreira de `production.py` nomeando o que falta
— **todas as variáveis de uma vez**, uma por linha (`225`): corrija o `app.env` e repita. A exceção é
o valor que não se lê, como texto onde se espera um número, que interrompe a leitura ali mesmo.

### 11.2 Provisionar, migrar, provisionar

```bash
sudo ps-migrar "$R"
```

Saída esperada. As três primeiras seções são as do ensaio, com o total de hoje; as linhas das
Unidades são as que o comando imprime (`unidades/management/commands/semear_unidades.py`), num banco
novo,
e não vieram de VM:

```
== provisionar (1/2)
Papéis provisionados. 0 de 97 tabelas append-only estão sem UPDATE nem DELETE para o runtime.
As demais ainda não existem neste banco. Aplique as migrations e execute este comando outra vez…
== migrate
  Applying … OK
== provisionar (2/2)
Papéis provisionados. 97 de 97 tabelas append-only estão sem UPDATE nem DELETE para o runtime.
== unidades
Unidades: 1 semeadas.
Modelos de aviso: 4 criados.
```

O `97` cresce a cada tabela append-only nova. O que importa é o **N igual ao M** na segunda
passada; o script falha se não for. Os três passos são idempotentes
(`seguranca/papeis.py:11-16`), e o quarto também: numa atualização ele diz
`Unidades: registro com N unidades; a semente não se aplica.`, e `Modelos de aviso: 0 criados` para
sempre depois da primeira vez — a unidade que editou ou inativou os modelos continua com os dela. O
`1` é o Cefor, a única unidade da semente em `backend/processo_seletivo/unidades/unidades.json`.
**As demais entram pela aplicação**, e não por esse arquivo: o Administrador institucional as
cadastra na tela "Unidades", com motivo e trilha (`110`). Editar o arquivo depois da instalação não
tem efeito nenhum.

**A unidade da semente nasce sem canal de atendimento**, e o Administrador institucional o preenche na
mesma tela, antes de abrir o sistema ao público (`238`). É o canal que as mensagens e as telas dizem
quando o Edital não declara o próprio, e o da conta do candidato. Enquanto faltar, o Diagnóstico do
ambiente mostra "Canal de atendimento das unidades" em atenção. Numa atualização a partir de versão
anterior à `238`, copie para lá o valor que estava em `PORTAL_ATENDIMENTO`: a variável deixou de ser lida
e pode sair do `app.env`.

**Como verificar:**

```bash
sudo ps-manage --release "$R" migrate --check; echo $?      # 0: nenhuma migration pendente
sudo -u postgres psql -d processo_seletivo -Atc \
  "select rolname, rolsuper, rolcreaterole, rolcreatedb from pg_roles where rolname like 'processo_seletivo_%'"
#   processo_seletivo_owner|f|f|f
#   processo_seletivo_runtime|f|f|f          ← nenhum dos dois é superusuário
sudo -u postgres psql -d processo_seletivo -Atc \
  "select has_table_privilege('processo_seletivo_runtime','auditoria_registroauditoria','DELETE')"   # f
sudo -u postgres psql -d processo_seletivo -Atc "select codigo, sigla from unidades_unidade"
#   cefor|Cefor                              ← sem linha, a criação de Processo recusa
```

**O LDAP**, que o pré-voo não alcança. Este comando confere TLS, conta técnica e base, sem buscar
ninguém. Ele consulta o banco, e por isso vem depois das migrations:

```bash
sudo ps-manage --release "$R" verificar_ldap_institucional    # "configuração válida."; falha sai com código ≠ 0
```

### 11.3 Base de CEP: nada a fazer

Ela vem com o sistema desde a `245`: não há arquivo a baixar, comando a rodar nem rotina a ligar. A
atualização do GPS leva os dados novos junto. Quem acusa uma base que não pôde ser lida é a
verificação "Base de CEP" do diagnóstico do ambiente.

### 11.4 O que **não** existe para fazer

- **`createsuperuser`:** não serve, porque o admin do Django não está instalado e a gestão só aceita a
  entrada pelo LDAP. O primeiro Administrador institucional nasce assim, com a aplicação no ar:

  1. A pessoa designada entra em `/gestao/` com a conta do Ifes e vê "Sem acesso".
  2. Leia o identificador que a entrada gravou:

     ```bash
     sudo -u postgres psql -d processo_seletivo -c "select u.email, i.identificador from seguranca_identidadeexterna i join auth_user u on u.id = i.pessoa_id where i.provedor = 'ifes-ad'"
     ```

  3. Conceda, citando o ato que a designou. **Confira o identificador antes**: o comando aceita
     qualquer texto.

     ```bash
     sudo ps-manage conceder_administracao_institucional --provedor ifes-ad --identificador='<IDENTIFICADOR>' --motivo "<ATO_DE_DESIGNACAO>"
     ```

  Daí em diante, os papéis se concedem na tela de acessos da gestão.
- **Cadastro institucional inicial:** Processo, Edital, Comissão e demais dados nascem na gestão,
  pela interface.
- **As autoridades que assinam, antes da primeira publicação.** Sem uma autoridade vigente na
  unidade, o sistema não publica Edital, e isso só apareceria no dia da publicação. Quem tem o papel
  Gestor abre "Autoridades da unidade", na gestão, e cadastra o cargo, o nome, o ato de nomeação e o
  início da vigência de cada uma. Confira antes de publicar: **depois do primeiro ato assinado, o
  registro da autoridade não se altera mais**.
- **Fixtures obrigatórias:** nenhuma.
- **`seed_demo`: NUNCA em produção.** Ele **publica** Editais de demonstração. Publicação é
  imutável, e as tabelas append-only recusam `DELETE` por gatilho e por privilégio: os Editais
  falsos ficariam públicos para sempre. **O comando recusa**, antes de qualquer escrita, quando a
  configuração carregada é a de produção — a marca `AMBIENTE_DE_PRODUCAO`, que só
  `config/settings/production.py` liga. A recusa não alcança quem o rodar com outro módulo de
  settings contra o banco de produção: a regra continua sendo não rodá-lo ali.

---

## 12. Serviço da aplicação

### 12.1 Configuração do gunicorn

Recomendação, com os valores do ensaio.

```bash
sudo tee /etc/processoseletivo/gunicorn.conf.py >/dev/null <<'CONF'
# Configuração do gunicorn do Processo Seletivo (não versionada no repositório).
wsgi_app = "config.wsgi:application"
# Só loopback: quem fala com a aplicação é o nginx.
bind = ["127.0.0.1:8000"]
# Workers síncronos: 2 × vCPU + 1. Cada um tem ~90 MB ocioso (medido) e pode passar de 150 MB
# durante uma Retificação com anexos, que são lidos inteiros em memória. Confira a RAM antes de subir.
workers = 5
worker_class = "sync"
# 120 s porque há atos síncronos pesados, como a consolidação e a exportação, e o e-mail sai dentro
# da requisição — limitado a EMAIL_TIMEOUT (20 s) desde a 066. Um worker preso além disso é morto, e
# o pedido recebe 502.
timeout = 120
graceful_timeout = 30
keepalive = 2
# Recicla workers aos poucos, contra acúmulo de memória.
max_requests = 1000
max_requests_jitter = 100
# Carrega a aplicação no master: settings inválidas falham antes de abrir a porta, com a mensagem
# de production.py no journal. Nenhum AppConfig.ready() abre conexão com o banco.
preload_app = True
forwarded_allow_ips = "127.0.0.1"
# Acesso é registrado pelo nginx. Registrar aqui também só duplicaria IP em log.
accesslog = None
errorlog = "-"
loglevel = "info"
CONF
sudo chmod 0644 /etc/processoseletivo/gunicorn.conf.py
```

### 12.2 Unit do systemd

A unidade é
[`implantacao/systemd/processoseletivo.service`](../implantacao/systemd/processoseletivo.service),
instalada em `/etc/systemd/system/` na §8.3. O que ela decide:

- **`Type=notify` é seguro**: o gunicorn envia `READY=1` ao terminar de subir
  (`gunicorn/arbiter.py:211`).
- **Sem o volume dos documentos o serviço não sobe**, e para se ele for desmontado
  (`RequiresMountsFor`, §5.5).
- **O `reload` (HUP) recarrega os workers da mesma release.** Deploy é `restart`, pelo `ps-ativar`.
- **Endurecimento**: o sistema de arquivos é só leitura, exceto a raiz dos documentos, e o `/tmp` é
  privado. O `/tmp` recebe uploads acima de 2,5 MB e cópias verificadas de documento acima de
  2 MiB, e o systemd o apaga quando o serviço para.

```bash
systemctl cat processoseletivo.service | head -3     # a unidade instalada na §8.3
```

**Ativar pela primeira vez.** O `ps-ativar` cria o symlink `current`, reinicia o serviço e espera o
readiness:

```bash
sudo systemctl daemon-reload
sudo systemctl enable processoseletivo
sudo ps-ativar "$R"                     # ativada: <nome>  (anterior: -)
```

**Como verificar:**

```bash
systemctl is-active processoseletivo                        # active
systemctl status processoseletivo --no-pager                # "Gunicorn arbiter booted"; 1 master + 5 workers
ps -o user,pid,ppid,rss,cmd -C gunicorn                     # todos como processoseletivo
sudo ss -ltnp | grep 8000                                   # 127.0.0.1:8000 apenas
journalctl -u processoseletivo -n 50 --no-pager             # sem ImproperlyConfigured
curl -s -H 'Host: <DOMINIO>' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8000/readiness
#   {"status":"ready","checks":{"database":true,"migrations":true,"files":true}}
systemd-analyze security processoseletivo | tail -1         # exposição baixa ("OK"/"MEDIUM" já é bom)
```

Os cabeçalhos no `curl` local não são opcionais. Sem `X-Forwarded-Proto: https` a resposta é **301**
para HTTPS; sem o `Host` do domínio, **400**. Os dois comportamentos foram ensaiados.

**Prove a proteção do volume antes de haver candidato**, uma vez:

```bash
sudo systemctl stop processoseletivo && sudo umount /var/lib/processoseletivo
sudo ls -A /var/lib/processoseletivo              # vazio: `arquivos` existe só dentro do volume
sudo mount /var/lib/processoseletivo && sudo systemctl start processoseletivo
```

Se o `ls` mostrar `arquivos`, os diretórios da §6.1 foram criados antes de o volume ser montado. Remova
essa cópia, **vazia**, com `rmdir`: com ela no lugar, o `/readiness` não perceberia a falta do volume.

Comandos do dia a dia:

```bash
sudo systemctl restart processoseletivo      # reinício: ~2–5 s sem resposta (o nginx mostra a página de indisponível)
sudo systemctl stop processoseletivo         # parada graciosa: termina as requisições em curso, até 30 s
journalctl -u processoseletivo -f            # acompanhar
journalctl -u processoseletivo --since "1 hour ago" -p warning
```

---

## 13. HTTPS/TLS

### 13.1 Qual certificado

- **Let's Encrypt**, se o domínio institucional permitir. Confira o CAA:
  `dig +short CAA exemplo.edu.br`. Vazio, ou contendo `letsencrypt.org`, permite. Uma lista de CAA
  sem ele bloqueia a emissão. Emitir implica aceitar os termos de assinante do Let's Encrypt, e
  aceitá-los pela instituição é decisão de quem implanta.
- **Certificado institucional** (ICPEdu/RNP ou a AC contratada), se a política do domínio exigir.
  Veja §13.5.

### 13.2 nginx provisório, só HTTP, para o desafio ACME

O `server` TLS não carrega sem certificado, então primeiro um nginx que só responde ao desafio:

```bash
sudo tee /etc/nginx/sites-available/processoseletivo >/dev/null <<'CONF'
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    server_name _;
    location ^~ /.well-known/acme-challenge/ { root /var/www/letsencrypt; }
    location / { return 444; }
}
CONF
sudo ln -sfn /etc/nginx/sites-available/processoseletivo /etc/nginx/sites-enabled/processoseletivo
sudo nginx -t && sudo systemctl reload nginx
```

Se a VM não tiver IPv6, remova as linhas `listen [::]:…`, aqui e na §14.

### 13.3 Emissão e renovação

```bash
sudo certbot certonly --webroot -w /var/www/letsencrypt -d <DOMINIO> \
  --email <EMAIL_RESPONSAVEL> --no-eff-email --agree-tos \
  --deploy-hook 'systemctl reload nginx'
```

O `--deploy-hook` fica gravado em `/etc/letsencrypt/renewal/<DOMINIO>.conf`, e cada renovação
recarrega o nginx.

**Como verificar:**

```bash
sudo ls -l /etc/letsencrypt/live/<DOMINIO>/                # fullchain.pem, privkey.pem
systemctl list-timers certbot.timer                        # próxima execução agendada
sudo certbot renew --dry-run                               # "Congratulations, all simulated renewals succeeded"
```

### 13.4 HSTS: o que o código obriga e o que se escolhe

`production.py` **exige** `SECURE_SSL_REDIRECT` e HSTS de pelo menos um ano (`production.py:350-355`).
O cabeçalho sai da aplicação, pelo `SecurityMiddleware`, e só em resposta HTTPS — ensaiado:
`Strict-Transport-Security: max-age=31536000`.

**Consequência:** depois da primeira visita, o navegador **se recusa** a falar HTTP com `<DOMINIO>`
por um ano, e não oferece o botão "continuar assim mesmo" para um certificado inválido. Certificado
vencido é site fora do ar para todo candidato que já o visitou. Por isso o monitoramento de validade
(§21) não é opcional.

Os dois ajustes que o código deixa escolher, e que vêm **ligados por padrão**:

- `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=false`. Com `true`, todo subdomínio de `<DOMINIO>` herda a
  exigência. É inofensivo se não houver nenhum, mas é compromisso sem necessidade.
- `DJANGO_SECURE_HSTS_PRELOAD=false`. O *preload* se pede para o domínio registrável, e não para um
  subdomínio. Ligá-lo aqui não inscreve nada e sinaliza um compromisso que a instituição não tomou.
  A inscrição no preload é decisão do domínio `exemplo.edu.br` inteiro e é difícil de desfazer.

### 13.5 Certificado institucional

```bash
sudo install -d -m 0750 /etc/ssl/processoseletivo
sudo install -m 0644 <CADEIA_COMPLETA>.pem /etc/ssl/processoseletivo/fullchain.pem   # certificado + intermediárias
sudo install -m 0600 <CHAVE_PRIVADA>.pem   /etc/ssl/processoseletivo/privkey.pem
```

Na §14, troque os dois caminhos `ssl_certificate*` por estes. A renovação é manual: agende o lembrete
30 dias antes do vencimento. O `ps-verificar` alerta com 21 dias. A chave privada vai para o cofre,
e não para o backup.

---

## 14. Reverse proxy

nginx do Ubuntu 24.04 (1.24). A configuração não pôde ser ensaiada fora de uma VM: valide com
`nginx -t` a cada passo.

### 14.1 Formato de log e cabeçalhos globais

O `$request_id` do nginx vai para a aplicação como `X-Correlation-ID`, que a grava no log e **na
auditoria** (`shared/api/middleware.py`). Uma linha do log de acesso leva, pelo `rid=`, ao registro
de auditoria do mesmo pedido. O `$uri`, sem query string, e a ausência de `Referer` são
minimização.

```bash
sudo tee /etc/nginx/conf.d/processoseletivo.conf >/dev/null <<'CONF'
server_tokens off;
log_format processoseletivo '$remote_addr [$time_iso8601] "$request_method $uri $server_protocol" '
                            '$status $body_bytes_sent $request_time rid=$request_id';

# Limite de requisições por endereço de origem (225, FR-12707). A segunda zona conta só o POST: a
# chave vazia dos outros métodos não entra na contagem.
map $request_method $origem_do_envio {
    POST    $binary_remote_addr;
    default "";
}
limit_req_zone $binary_remote_addr zone=ps_paginas:10m rate=20r/s;
limit_req_zone $origem_do_envio    zone=ps_envios:10m  rate=60r/m;
limit_req_status 429;
CONF
```

**O limite é folgado de propósito.** Um polo inteiro, ou uma rede do Ifes, chega ao servidor por um
IP só: 20 páginas por segundo e 60 envios por minuto, com folga de 100 e de 30, cabem numa sala de
informática no último dia de inscrição, e não cabem num robô. O que ele protege são os workers, que
são poucos e síncronos: cada envio de documento e cada pedido de código ocupa um deles até o fim. **Os
números são ponto de partida, e não foram medidos**: confira-os em homologação com o
`carga_publica.py`. Se a aplicação estiver atrás de outro proxy da instituição, todo pedido chega
com o IP dele: configure antes o `set_real_ip_from` e o `real_ip_header`, ou o limite recusará todo
mundo de uma vez. O limite de códigos de acesso por origem, da aplicação, continua valendo.

### 14.2 Proxy para a aplicação

```bash
sudo tee /etc/nginx/snippets/processoseletivo-proxy.conf >/dev/null <<'CONF'
# Modo de manutenção: existe o arquivo, a aplicação sai do ar com página própria (§22).
if (-f /etc/nginx/processoseletivo.manutencao) { return 503; }

proxy_pass http://127.0.0.1:8000;
proxy_http_version 1.1;
proxy_set_header Connection "";
proxy_set_header Host $host;
proxy_set_header X-Forwarded-Proto $scheme;
# SOBRESCREVE, e não acrescenta: o limite de pedidos por origem do portal e da entrada LDAP lê o
# ÚLTIMO item deste cabeçalho (shared/origem.py), que é o deste proxy nas duas formas. Sobrescrever
# continua sendo o recomendado: atrás de mais de um proxy que acrescenta, o último item seria o do
# proxy intermediário, e o limite passaria a valer para todos os que passam por ele.
proxy_set_header X-Forwarded-For $remote_addr;
proxy_set_header X-Real-IP $remote_addr;
# Correlação escolhida pelo proxy, e não pelo cliente: é ela que vai para a auditoria.
proxy_set_header X-Correlation-ID $request_id;
proxy_redirect off;
proxy_connect_timeout 5s;
proxy_send_timeout 130s;
proxy_read_timeout 130s;    # acima do timeout do gunicorn (120 s)
CONF
```

### 14.3 Páginas de erro do proxy

Só os erros que o **nginx** gera: 502 e 504 quando a aplicação não responde, 503 na manutenção, e 429
quando o limite de requisições (§14.1) recusa o pedido.
Os erros da aplicação passam intactos, porque `proxy_intercept_errors` fica desligado: o erro interno
tem página própria (`shared/templates/500.html`). Isso inclui o 503 de `/gestao/identificar`, que explica a falta de um método de entrada.

```bash
sudo tee /var/www/processoseletivo/_erro/indisponivel.html >/dev/null <<'HTML'
<!doctype html><html lang="pt-br"><meta charset="utf-8"><title>Indisponível</title>
<body style="font-family:sans-serif;max-width:40rem;margin:4rem auto;padding:0 1rem">
<h1>Sistema temporariamente indisponível</h1>
<p>O sistema de processos seletivos não respondeu. Tente novamente em alguns minutos.</p></body></html>
HTML
sudo tee /var/www/processoseletivo/_erro/manutencao.html >/dev/null <<'HTML'
<!doctype html><html lang="pt-br"><meta charset="utf-8"><title>Em manutenção</title>
<body style="font-family:sans-serif;max-width:40rem;margin:4rem auto;padding:0 1rem">
<h1>Sistema em manutenção</h1>
<p>Uma atualização está em andamento. O sistema volta em alguns minutos.</p></body></html>
HTML
sudo tee /var/www/processoseletivo/_erro/muitos-pedidos.html >/dev/null <<'HTML'
<!doctype html><html lang="pt-br"><meta charset="utf-8"><title>Muitos pedidos</title>
<body style="font-family:sans-serif;max-width:40rem;margin:4rem auto;padding:0 1rem">
<h1>Muitos pedidos em pouco tempo</h1>
<p>O sistema recebeu muitos pedidos seguidos desta rede e não processou este. Espere um minuto, volte
e tente de novo.</p></body></html>
HTML
```

### 14.4 O site

```bash
sudo tee /etc/nginx/sites-available/processoseletivo >/dev/null <<'CONF'
# Cache dos estáticos (089). As folhas de estilo vêm com `?v=<resumo do conteúdo>`, que muda quando o
# arquivo muda: com o endereço versionado, o navegador pode guardá-las sem perguntar de novo, e cada
# página deixa de esperar duas revalidações antes de desenhar. Sem `v` — os scripts, que não têm
# versão —, "no-cache": revalida sempre, ou o navegador usaria o JS da release anterior.
map $arg_v $cache_do_estatico {
    ""      "no-cache";
    default "public, max-age=31536000, immutable";
}

# Host desconhecido: recusa sem responder. ALLOWED_HOSTS já devolveria 400, mas assim a varredura
# não chega à aplicação.
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    server_name _;
    return 444;
}
server {
    listen 443 ssl http2 default_server;
    listen [::]:443 ssl http2 default_server;
    server_name _;
    ssl_reject_handshake on;
}

# HTTP do domínio: só o desafio ACME e o redirecionamento.
server {
    listen 80;
    listen [::]:80;
    server_name <DOMINIO>;
    location ^~ /.well-known/acme-challenge/ { root /var/www/letsencrypt; }
    location / { return 301 https://<DOMINIO>$request_uri; }
}

server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name <DOMINIO>;

    ssl_certificate     /etc/letsencrypt/live/<DOMINIO>/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/<DOMINIO>/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305;
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:processoseletivo:10m;
    ssl_session_timeout 1d;
    ssl_session_tickets off;

    access_log /var/log/nginx/processoseletivo.access.log processoseletivo;
    error_log  /var/log/nginx/processoseletivo.error.log warn;

    # Corpo: 3 MB no geral (o Django limita campos a 2,5 MB). O corpo é bufferizado pelo nginx
    # antes de chegar ao gunicorn, e por isso um upload lento não prende um worker síncrono.
    client_max_body_size 3m;
    client_body_timeout 60s;
    send_timeout 60s;

    error_page 502 504 /_erro/indisponivel.html;
    error_page 503     /_erro/manutencao.html;
    error_page 429     /_erro/muitos-pedidos.html;
    location ^~ /_erro/ { internal; root /var/www/processoseletivo; }

    # Estáticos: o projeto não tem STATIC_ROOT (gap I-3), e o collectstatic falha. Servem-se direto
    # da release ativa: JS, e desde a 089 a folha comum da gestão e os tokens (desde a 091, por
    # área e com o estilo de cada tela, nos subdiretórios — este `alias` já os cobre; desde a 092, a
    # folha do portal, em `/static/portal/`, que o bloco do portal já cobre). O cache vem
    # do `map` do topo: imutável para o que é pedido com `?v=` (as folhas), "no-cache" para o resto
    # (os scripts, cujos nomes não são versionados).
    #
    # Nenhum `add_header Content-Security-Policy` aqui (091): a política sai da aplicação
    # (`shared/politica_de_conteudo.py`), igual no runserver e em produção, e muda junto com as
    # páginas que protege. Duas políticas no mesmo documento se somam, e a mais restrita venceria em
    # silêncio. Num estático ela não teria efeito.
    location ^~ /static/interface/ {
        alias /opt/processoseletivo/current/backend/processo_seletivo/interface/static/interface/;
        add_header Cache-Control $cache_do_estatico always;
        add_header X-Content-Type-Options "nosniff" always;
        access_log off;
    }
    location ^~ /static/portal/ {
        alias /opt/processoseletivo/current/backend/processo_seletivo/portal/static/portal/;
        add_header Cache-Control $cache_do_estatico always;
        add_header X-Content-Type-Options "nosniff" always;
        access_log off;
    }
    # Os tokens visuais dos dois canais (089). Sem este bloco, o `return 404` abaixo os recusa, e a
    # gestão, o portal e a página de erro perdem a paleta inteira.
    location ^~ /static/shared/ {
        alias /opt/processoseletivo/current/backend/processo_seletivo/shared/static/shared/;
        add_header Cache-Control $cache_do_estatico always;
        add_header X-Content-Type-Options "nosniff" always;
        access_log off;
    }
    location ^~ /static/captacao/ {
        alias /opt/processoseletivo/current/backend/processo_seletivo/captacao/static/captacao/;
        add_header Cache-Control $cache_do_estatico always;
        add_header X-Content-Type-Options "nosniff" always;
        access_log off;
    }
    location ^~ /static/ { return 404; }

    # Operacionais: /readiness revela o estado do banco e das migrations, e fica restrito. /metrics
    # não autentica ninguém hoje (API_AUTHENTICATION_CLASSES provisória), e fica fechado.
    location = /readiness {
        allow 127.0.0.1;
        allow ::1;
        # allow <IP_MONITORAMENTO>;
        deny all;
        include snippets/processoseletivo-proxy.conf;
    }
    # O veredito da última verificação do diagnóstico do ambiente, para o monitor externo (222,
    # §21.1). Restrito como o /readiness: só a origem do monitoramento e o loopback. O `include`
    # traz o proxy_pass e os mesmos cabeçalhos. Responde 503 até a primeira verificação e as
    # evidências existirem: aponte o monitor para cá só depois (§17.1).
    location = /diagnostico {
        allow <IP_MONITORAMENTO>;
        allow 127.0.0.1;
        allow ::1;
        deny all;
        include snippets/processoseletivo-proxy.conf;
    }
    location = /metrics { deny all; }

    # Portal do candidato: um PDF de até 10 MiB por envio (ARQUIVOS_CANDIDATOS_LIMITE_BYTES).
    location ^~ /selecoes/ {
        client_max_body_size 12m;
        limit_req zone=ps_paginas burst=100 nodelay;
        limit_req zone=ps_envios burst=30 nodelay;
        include snippets/processoseletivo-proxy.conf;
    }
    # Gestão: a Retificação envia vários anexos de até 5 MiB num POST só (interface/views.py, _artefatos_enviados).
    # A central de captação: o link da TV traz a chave no endereço (234), e o log de erros grava o pedido
    # inteiro, com ela, a cada GPS fora do ar ou limite atingido. `crit` cala esses dois só nesta página; o
    # status e a hora continuam no log de acesso, que não traz a consulta do endereço.
    location = /gestao/central-de-captacao/ {
        error_log /var/log/nginx/processoseletivo.error.log crit;
        limit_req zone=ps_paginas burst=100 nodelay;
        include snippets/processoseletivo-proxy.conf;
    }
    location ^~ /gestao/ {
        client_max_body_size 60m;
        limit_req zone=ps_paginas burst=100 nodelay;
        include snippets/processoseletivo-proxy.conf;
    }
    location / {
        limit_req zone=ps_paginas burst=100 nodelay;
        include snippets/processoseletivo-proxy.conf;
    }
}
CONF
sudo nginx -t && sudo systemctl reload nginx
```

`location` e `alias` terminam os dois em `/`, e não é detalhe: com a barra só num deles, o `alias`
abre caminho para `../`.

**Como verificar:**

```bash
curl -sI http://<DOMINIO>/selecoes/ | head -3                         # 301 → https://<DOMINIO>/selecoes/
curl -sI https://<DOMINIO>/health                                      # 200
curl -s -o /dev/null -w '%{http_code}\n' https://<DOMINIO>/readiness   # 403 de fora; 200 de 127.0.0.1
curl -s -o /dev/null -w '%{http_code}\n' https://<DOMINIO>/metrics     # 403
curl -s -o /dev/null -w '%{http_code}\n' https://<DOMINIO>/diagnostico # 403 de fora; 200 ou 503 da origem do monitoramento
curl -sI https://<DOMINIO>/static/interface/htmx.min.js | grep -Ei '^(HTTP|content-type|cache-control)'
#   HTTP/2 200 · application/javascript · no-cache
curl -sI 'https://<DOMINIO>/static/interface/gestao/base.css?v=1' | grep -Ei '^(HTTP|content-type|cache-control)'
#   HTTP/2 200 · text/css · public, max-age=31536000, immutable
curl -sI 'https://<DOMINIO>/static/interface/telas/visao-geral.css?v=1' | grep -Ei '^(HTTP|content-type)'
#   HTTP/2 200 · text/css
curl -sI https://<DOMINIO>/gestao/identificar | grep -i '^content-security-policy'
#   Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; … (091)
curl -sI https://<DOMINIO>/selecoes/ | grep -i '^content-security-policy'
#   Content-Security-Policy: … — o portal em recusa desde a 092, como a gestão; nenhum -Report-Only
curl -sI 'https://<DOMINIO>/static/portal/portal.css?v=1' | grep -Ei '^(HTTP|content-type|cache-control)'
#   HTTP/2 200 · text/css · public, max-age=31536000, immutable
curl -sI 'https://<DOMINIO>/static/shared/tokens.css?v=1' | grep -Ei '^(HTTP|content-type|cache-control)'
#   HTTP/2 200 · text/css · public, max-age=31536000, immutable
curl -sI --path-as-is https://<DOMINIO>/static/interface/../../../config/settings/base.py | head -1   # 400 ou 404, nunca 200
curl -sk -o /dev/null -w '%{http_code}\n' -H 'Host: outro.exemplo' https://<IP_DO_SERVIDOR>/   # falha no handshake (000)
curl -sI https://<DOMINIO>/selecoes/ | grep -Ei 'strict-transport|x-frame|x-content-type|referrer|cross-origin|server'
#   Strict-Transport-Security: max-age=31536000 · X-Frame-Options: DENY · nosniff · same-origin · Server: nginx (sem versão)
openssl s_client -connect <DOMINIO>:443 -servername <DOMINIO> </dev/null 2>/dev/null | grep -E 'Protocol|Cipher'
# o limite de requisições: 200 pedidos de uma vez, e parte deles volta 429
seq 200 | xargs -P 50 -I{} curl -s -o /dev/null -w '%{http_code}\n' https://<DOMINIO>/health | sort | uniq -c
```

Recomenda-se também um teste externo de TLS, como o SSL Labs, com nota A esperada.

---

## 15. Static, documentos e arquivos privados

### 15.1 STATIC não é MEDIA

| | O que é | Onde mora | Como é servido | Público? |
|---|---|---|---|---|
| **Static** | 22 arquivos JS e, desde a `089`, duas folhas de estilo | na release, `.../static/interface/`, `.../static/portal/` e `.../static/shared/` | nginx, por `alias` (§14) | sim, e é código |
| **Documentos do candidato** | PDFs de inscrição, os mais sensíveis | `/var/lib/processoseletivo/arquivos/inscricoes/<uuid-inscrição>/<uuid>.pdf` | **só pela aplicação**, com autorização | **nunca** |
| **Requerimento de recuperação de acesso** (240) | PDF assinado, com nome, CPF e e-mail | `/var/lib/processoseletivo/arquivos/recuperacoes/<uuid>/<uuid>.pdf` | **só pela aplicação**, com autorização | **nunca** |
| **Anexos do Edital** | PDFs publicados pela instituição | banco (`ArtefatoAnexo.bytes`) | `/api/v1/public/anexos/<uuid>`, só depois de congelado na publicação | sim, por decisão normativa |
| **PDFs do Edital e do resultado** | documento oficial | banco (`DocumentoPublicado`, `DocumentoDoResultado`) | API pública e portal | sim |
| **Comprovante, prévia do Edital e `.xlsx` de matrícula** | gerados a cada pedido | não são guardados | pela aplicação, com `no-store` | não |

**Não há `MEDIA_URL` nem `MEDIA_ROOT`**, e **não se deve criar** `location` no nginx para
`/var/lib/processoseletivo/arquivos`. É exatamente o que a barreira de `production.py:134-147`
existe para impedir.

### 15.2 Auditoria do acesso aos documentos (constatado)

- **URL pública:** nenhuma. O `ArmazenamentoPrivado.url()` sempre lança exceção
  (`inscricoes/storage.py:50-61`).
- **Nome no disco:** UUID gerado pelo servidor. O nome enviado pela pessoa vira só metadado
  (`nome_original`) e **nunca** decide caminho (`storage.py:64-72`, `inscricoes/models.py:346`).
- **Path traversal:** o caminho é todo gerado pelo servidor, e o Django ainda o passa por
  `safe_join`.
- **Tipo aceito:** só PDF, conferido pelos *magic bytes* `%PDF-`, até 10 MiB, e arquivo vazio é
  recusado (`shared/arquivos.py:56-93`). **Não há antivírus** (§27).
- **Integridade:** SHA-256 gravado no upload (`content_hash`), reconferido no envio da inscrição e
  a cada leitura da equipe. Divergência dá 409 e fica registrada na auditoria
  (`interface/views.py:6250-6263`).

Autorização de download, rota a rota:

| Quem | Rota | Regra |
|---|---|---|
| Candidato | `/selecoes/inscricoes/<uuid>/documentos/<uuid>/arquivo` | titularidade; 404 para quem não é o titular (`portal/views.py:2511-2524`) |
| Comissão | `/gestao/inscricoes/<uuid>/documentos/<uuid>` | permissão `inscricao:consultar` e escopo institucional; o acesso é auditado |
| Avaliador | `/gestao/minhas-etapas/.../documentos/<uuid>` | exige Atribuição; auditado |
| Julgador de recurso | `/gestao/recursos/<uuid>/instrucao/<uuid>` | permissão, e o ato de instrução precisa alcançar o documento; auditado |
| Apoio e Gestor | `/gestao/apoio-ao-atendimento/pessoas/<uuid>/recuperar/<uuid>/requerimento` | pedir ou aprovar a recuperação, na unidade do pedido; auditado (240) |

**Temporários:** uploads acima de 2,5 MB passam pelo `/tmp`, e a cópia verificada acima de 2 MiB
também (`portal/arquivos.py:24`). A unit usa `PrivateTmp=yes`, e esses arquivos ficam num `/tmp`
só do serviço, apagado quando ele para. O nginx também bufferiza os corpos grandes em
`/var/lib/nginx/body`, legível só pelo `www-data`, e apaga ao fim da requisição.

**Descarte:** os documentos só são apagados enquanto a inscrição é rascunho, por substituição ou
remoção (`inscricoes/application/rascunho.py`). Depois do envio são imutáveis. **Não há expurgo**
(B-2), e documentos de quem nunca enviou a inscrição ficam para sempre.

**Os dados que o Edital exige** (meses de experiência, datas) também ficam no rascunho desde a `280`,
na coluna `fatos_do_rascunho`. No envio ela se esvazia, e o valor passa a ser o congelado. No rascunho
nunca enviado, ele fica com o resto: o prazo de guarda é o mesmo que a B-2 espera da instituição.

### 15.3 Como verificar

```bash
sudo stat -c '%a %U:%G %n' /var/lib/processoseletivo/arquivos        # 700 processoseletivo:processoseletivo
sudo -u www-data ls /var/lib/processoseletivo/arquivos 2>&1 | head -1 # Permission denied
curl -s -o /dev/null -w '%{http_code}\n' https://<DOMINIO>/var/lib/processoseletivo/arquivos/   # 404
# Depois de haver documentos: um UUID válido de documento, sem sessão, não pode dar 200
curl -s -o /dev/null -w '%{http_code}\n' https://<DOMINIO>/selecoes/inscricoes/<uuid>/documentos/<uuid>/arquivo   # 302 (login) ou 404
```

### 15.4 A exportação de documentos à formalização: limite e validação de capacidade

A `117` deixa o setor que formaliza (Registro Acadêmico, Coordenação UAB) exportar um ZIP com os
documentos definidos dos aptos. O pacote é montado **na requisição**, num temporário sem nome no
`/tmp` privado do serviço (`PrivateTmp=yes`, §12.2), e nunca é guardado: some ao fim da resposta, na
desconexão do cliente, numa exceção ou na morte do worker.

**O limite é configurável, e 400 MB é o valor inicial — não a capacidade da VM.** Acima dele a
exportação é recusada antes de ler qualquer arquivo, mostrando o tamanho por pessoa para dividir a
seleção:

```bash
# /etc/processoseletivo/app.env
EXPORTACAO_DE_FORMALIZACAO_LIMITE_MB=400
```

**O que o desenho presume, e o que não presume.** Presume o pior caso: o worker síncrono fica ocupado
durante toda a transferência, e o `--timeout 120` do gunicorn (§12.1) vale para a requisição inteira.
**Não presume buffering do nginx** nem liberação antecipada do worker: a configuração do §14 não liga
nem desliga `proxy_buffering` para esta rota, e o comportamento com resposta grande não foi ensaiado.
Uma transferência que passe do tempo-limite é cortada; o ZIP truncado é inválido por construção, e o
registro da exportação, gravado antes da transferência, continua dizendo só *"gerado e
disponibilizado para download"*.

**Roteiro de validação (homologação, item 5 da spec da `117`)**, com um pacote **no limite
configurado**, a partir de um operador na rede do setor:

1. **Verificação e montagem, medidas em separado.** Na página *Formalização* do Edital de
   homologação, *Verificar e exportar as N pessoas a exportar* mede a verificação; *Baixar pacote* mede a
   montagem até o primeiro byte. Anote os dois tempos (o CI mede os mesmos dois passos com 200
   arquivos de 1,5 MB: `tests/performance/test_exportacao_de_formalizacao.py`).
2. **Transferência**, medida no operador, do primeiro ao último byte:

   ```bash
   curl -s -o /dev/null -w 'primeiro byte %{time_starttransfer}s · total %{time_total}s · %{size_download} bytes\n' \
     -X POST -b 'sessionid=<sessão do operador>' -H 'X-CSRFToken: <token>' \
     --data-urlencode 'comprovante=<valor do formulário da verificação>' \
     https://<DOMINIO>/gestao/formalizacao/editais/<uuid>/baixar
   ```

   Verificação, montagem e transferência somadas precisam caber nos 120 s do worker, com folga.
3. **Disco**, com duas exportações simultâneas de operadores diferentes:

   ```bash
   sudo du -sh /tmp/systemd-private-*-processoseletivo.service-*/tmp   # o temporário não tem nome: o
   sudo lsof -p "$(pgrep -d, -f 'gunicorn.*processoseletivo')" | grep deleted   # aparece como (deleted)
   sudo du -sh /var/lib/nginx/proxy 2>/dev/null   # o que o nginx bufferizou, se bufferizou
   ```

4. **Tempo-limite forçado**: com `--timeout` reduzido numa cópia de teste do serviço, corte uma
   transferência e confira que o ZIP recebido é inválido, que o registro da exportação existe e diz
   só *disponibilizado*, que nada sobrou no `/tmp` privado e que uma nova exportação do mesmo
   operador não é recusada como *"em andamento"* (a trava é de transação e sai com a conexão).

**Se a medição não couber**, a primeira resposta é **reduzir o limite**: a seleção menor resolve. A
segunda é ajustar o proxy, e é decisão da TI. Geração assíncrona não entra por esta via — só por
decisão nova do usuário (D-019 da `117`).

---

## 16. E-mail

### 16.1 O que envia e quando

Constatado: três fluxos, todos **síncronos, dentro da requisição**. Todos capturam a exceção, gravam
no log e **não** desfazem a ação do usuário.

| Fluxo | Evidência | Efeito de SMTP fora do ar |
|---|---|---|
| **Código de acesso** (entrar, adicionar credencial, retomar) | `identidade/application/mensagem.py:94-149` | o candidato **não entra**; a tela mostra a mesma mensagem neutra de sempre |
| Comprovante de inscrição, depois do commit | `inscricoes/application/mensagem.py:77-107` | a inscrição vale; o e-mail não chega |
| Comunicação da convocação | `convocacao/application/comunicar.py:554-614` | registrada como `FALHA` |
| Aviso complementar aos candidatos (066), **fora da requisição** | `avisos/application/despacho.py`, pelo timer `ps-avisos` (§16.4) | a tentativa fica em falha temporária e é retentada; nada se perde |

**Não há recuperação de senha:** o candidato não tem senha. O código tem 6 dígitos, vale 10 minutos,
aceita 5 tentativas e fica guardado só em hash PBKDF2 (`identidade/domain/codigo.py`). O código e o
endereço **não** são registrados em log. Ensaiado: numa falha de SMTP, o log trouxe o traceback da
conexão recusada, e **nenhuma** ocorrência do e-mail de teste.

### 16.2 Requisitos do SMTP

- STARTTLS na porta 587 (`EMAIL_USE_TLS=true`). **A 465, com SSL implícito, não é suportada** (gap).
- Conta de envio própria do sistema, com `DEFAULT_FROM_EMAIL` autorizado a enviar por ela.
- SPF, DKIM e DMARC do domínio remetente cobrindo o servidor, senão o código cai no spam.
- **Timeout na aplicação**: `EMAIL_TIMEOUT` (padrão 20 s), desde a 066, vale para os quatro envios. O
  gap I-4 está fechado quanto ao timeout. Peça mesmo assim ao setor de correio um servidor que
  responda rápido, e redundante: é o único fator de autenticação do candidato (RC-93).
- **Dia de pico** (último dia de inscrições): confira limite de envio por minuto e por dia da conta.
- **Limite da conta para os avisos**: obtenha do setor de correio quantas mensagens por minuto e por
  dia a conta aceita, e ajuste `AVISOS_LIMITE_POR_MINUTO` (padrão 60) **antes** de ligar os avisos.

### 16.3 Teste

Na §10.4, em dois níveis que não se confundem:

- o **passo 4** conecta, negocia o STARTTLS e autentica, sem enviar;
- o **passo 8** envia para uma caixa da equipe.

A tabela no fim da §10.4 diz o que cada erro pode significar.

**Sucesso** é a mensagem chegar na caixa de entrada, e não no spam, com o remetente certo.

### 16.4 Avisos aos candidatos (066)

**Ligados por padrão desde 15/11/2026**, por decisão do usuário
([decisão](decisao-avisos-ligados-por-padrao-2026-11-15.md)). Até então ficavam desligados à espera de
duas validações, a de LGPD com o encarregado de dados e a da infraestrutura de correio; a do correio
continua sendo pré-requisito prático: **antes de subir, confira que o servidor de correio está
configurado (§10.4) e que `AVISOS_LIMITE_POR_MINUTO` cabe no limite da conta**. Um ambiente sem correio
pronto desliga os avisos com `AVISOS_AOS_CANDIDATOS=false`: ninguém confirma aviso e o despacho não
envia nada; o histórico e os modelos continuam acessíveis.

O despacho é um comando periódico, e não um worker: `manage.py despachar_avisos`, a cada minuto,
com no máximo `AVISOS_LIMITE_POR_MINUTO` mensagens por execução. Ele sai com código diferente de 0
**só** quando a conexão com o servidor de correio não abre — é isso que aciona o `OnFailure`.

| Variável | Padrão | Uso |
|---|---|---|
| `AVISOS_AOS_CANDIDATOS` | `true` | liga a confirmação e o despacho; `false` desliga os dois |
| `AVISOS_DE_DESFECHO` | `true` | liga o e-mail de que há resultado registrado na convocação, a pedido de quem registra; só vale com a de cima também ligada |
| `AVISOS_LIMITE_POR_MINUTO` | 60 | mensagens por execução, uma execução por minuto |
| `AVISOS_MAX_TENTATIVAS` | 3 | tentativas de uma falha temporária |
| `AVISOS_INTERVALOS_DE_RETENTATIVA` | `5,15` | minutos antes da 2ª e da 3ª tentativa |
| `AVISOS_ALERTA_DE_PENDENTE_MIN` | 10 | o histórico avisa que o despacho pode estar parado |
| `AVISOS_JANELA_DE_DESPACHO_HORAS` | 24 | aviso mais velho que isto expira sem envio — religar a chave não dispara mensagem antiga |

A unidade systemd está na §21.4. **Um timer desabilitado não alerta nada**: o histórico do aviso
mostra "o despacho pode não estar processando", e a conferência de `systemctl list-timers` da §21.4
é a que pega o caso antes de alguém olhar a tela.

**`AVISOS_DE_DESFECHO` vem ligada desde 26/12/2026**, por
[decisão do usuário](decisao-aviso-do-desfecho-ligado-2026-12-26.md), antes da validação de LGPD. As
pendências institucionais PI-1 a PI-6 da [spec 156](../specs/156-comunicacao-do-desfecho/spec.md)
continuam recomendadas: obtida a validação, registre aqui quem a emitiu e a data. Para desligar só este
e-mail, `AVISOS_DE_DESFECHO=false`: a opção de avisar não aparece, e o resultado continua na área do
candidato.

### 16.5 Trocar o servidor de correio

Quando o setor de correio trocar o servidor ou a conta. Os valores antigos ficam no cofre (§10.2) até
o teste passar: são eles o caminho de volta.

1. **Peça ao setor de correio:**
   - o servidor e uma porta com STARTTLS, a 587 por convenção — o sistema não fala SSL implícito
     (I-4);
   - a conta, a senha e o remetente autorizado;
   - o limite de envio por minuto e por dia, que vai em `AVISOS_LIMITE_POR_MINUTO` (§16.2);
   - se SPF, DKIM e DMARC já cobrem o servidor novo.
2. **Siga a §10.4 inteira**, do passo 1 ao 8, com os valores novos. Só depois do passo 8 ponha a
   senha nova no cofre.

A rotação só da senha é o mesmo procedimento, sem o item 1.

---

## 17. Smoke test

**Em produção, teste não se desfaz.** Publicação é imutável e nada é excluído. Os fluxos que criam
Processo, Edital, inscrição ou resultado se testam em **homologação**, com a mesma release e dado
sintético. Em produção, só o que não deixa ato normativo para trás.

### 17.1 Técnico, em produção

```bash
D=<DOMINIO>
systemctl is-active processoseletivo nginx postgresql@18-main       # active ×3
curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' -H 'Accept: text/html' https://$D/   # 302 → /selecoes/
curl -s -o /dev/null -w '%{http_code}\n' https://$D/selecoes/                 # 200: vitrine pública
curl -s -o /dev/null -w '%{http_code}\n' https://$D/selecoes/acesso           # 200: tela de acesso
curl -s -H 'Accept: application/json' https://$D/ | head -c 200; echo         # JSON do serviço
curl -s -o /dev/null -w '%{http_code}\n' https://$D/gestao/identificar        # 200: página de entrada pelo LDAP
curl -s -o /dev/null -w '%{http_code}\n' https://$D/api/v1/admin/processos    # 403 — API admin fechada
curl -s -o /dev/null -w '%{http_code}\n' https://$D/nao-existe                # 404
curl -s https://$D/nao-existe | grep -c 'URLconf'                             # 0: não é a página técnica do DEBUG
curl -s -o /dev/null -w '%{http_code}\n' https://$D/static/portal/envio.js    # 200
sudo ps-manage diagnosticar_ambiente --completo; echo "código de saída: $?"   # o veredito e cada verificação
curl -s -H "Host: $D" -H 'X-Forwarded-Proto: https' http://127.0.0.1:8000/diagnostico; echo   # {"veredito": …, "idade_segundos": …}
```

**O diagnóstico do ambiente** (`222`) diz, numa saída só, o veredito, a situação de cada capacidade
do sistema e cada verificação que a sustenta, com o que depende dela e o que fazer. O código de
saída é `0` para "pronto" e "pronto com ressalvas", `1` para "não comprovado", `2` para
"comprometido" e `3` quando ele não pôde executar. O cabeçalho da saída traz a versão: confira-a
contra o SHA implantado.

**Num servidor recém-implantado o veredito é "não comprovado", e é o esperado.** Faltam o primeiro
backup (§18.4), o ensaio de restauração registrado (§19.5), a primeira consulta do monitor externo
ao `/health` (§21.1) e o histórico das rotinas (§21.4). O `/diagnostico`, que o `curl` acima lê
pelo loopback, responde 503 enquanto isso, **de propósito**.

**Só então aponte o monitor externo também para `https://<DOMINIO>/diagnostico`** (§21.1): depois
que o comando sair com `0` e o `/diagnostico` responder 200. Antes disso o monitor alertaria desde
o primeiro minuto, por falta de evidência, e ensinaria a operação a ignorá-lo. O `/health` continua
sendo o endereço de disponibilidade, e é para ele que o monitor aponta desde o primeiro dia.

**A página "Diagnóstico do ambiente"** (`224`) mostra o mesmo diagnóstico a quem administra a
instituição, sem terminal: o veredito, as oito capacidades, cada verificação com o que depende
dela, e as evidências da infraestrutura à parte. Ela fica na gestão, ao lado de "Unidades" e de
"Assistente do Edital", só para o papel Administrador institucional e só pela entrada
institucional. **Abrir a página não executa nada.** Depois do comando acima, peça a quem exerce o
papel que faça, nesta ordem:

1. abra a página e confira que o veredito e a versão são os que o comando imprimiu;
2. peça "Verificar tudo agora" — é a mesma verificação completa, registrada com o nome da pessoa;
3. abra "Enviar mensagem de teste", confira o destinatário (a caixa institucional dela, sem campo
   para digitar outro) e envie. **É o primeiro envio real deste servidor**: o terceiro degrau, "aceita
   pelo servidor", só se prova assim, porque nenhuma verificação envia mensagem;
4. quando a mensagem chegar, volte e informe o recebimento — caixa de entrada, lixo eletrônico, ou
   não chegou. Lixo eletrônico é atenção: confira o SPF e o DKIM do domínio do remetente (§16.4).

A mensagem de teste e o recebimento **não entram no veredito** nem no `/diagnostico`: dependem de
um gesto de pessoa e valem por 7 dias. O limite é de 3 mensagens por hora, para o sistema inteiro.
A caixa institucional não prova a entrega a outros provedores: o teste com caixa externa continua
sendo o deste roteiro, pelo portal do candidato.

**Antes do deploy da versão que traz a página**, liste quem tem o papel Administrador
institucional: ele passa a ver o endereço dos servidores e o que está quebrado, a pedir a
verificação e a enviar a mensagem de teste à própria caixa. Se houver alguém,
a ampliação precisa de autorização expressa, registrada com a data e os nomes, ou o papel é
retirado antes — como na passagem do registro de Unidades, do assistente e dos Modelos de Edital.

**Erro 500.** Não há rota que o provoque de propósito, e não se deve criar uma. O projeto também
não tem `500.html`, então o Django responde o texto genérico "Server Error (500)", sem traceback,
porque `DEBUG` é `False`. Um 500 real aparece no journal como `django.request` `ERROR`.

**Erro 502 e página de indisponível:**

```bash
sudo systemctl stop processoseletivo
curl -s -o /dev/null -w '%{http_code}\n' https://$D/selecoes/     # 502, com a página "temporariamente indisponível"
sudo systemctl start processoseletivo
```

### 17.2 Funcional em produção, sem ato normativo

| # | Fluxo | Como | Sucesso |
|---|---|---|---|
| 1 | Página inicial e vitrine | abrir `https://<DOMINIO>/` | redireciona à vitrine, e os estilos e scripts carregam (DevTools sem 404) |
| 2 | OTP e e-mail | `/selecoes/acesso` com a caixa de teste da equipe | o código chega em menos de 1 min; digitado, entra. Fica um registro de identidade dessa caixa, aceitável e documentado |
| 3 | Área do candidato | depois de entrar | abre, e "Sair" encerra |
| 4 | CSRF atrás do proxy | o próprio item 2 (é um POST) | não dá 403. Com `DJANGO_TRUST_PROXY_SSL_HEADER` errado, daria |
| 5 | Espera de reenvio | pedir um segundo código para a mesma caixa em menos de 60 s | nenhum código novo chega, e a tela mostra a mesma mensagem neutra (`desafio.py:40`) |
| 6 | Consulta a resultados e Editais | `/selecoes/` e a API pública | respondem, vazias até a primeira publicação |

### 17.3 Funcional em homologação

A lista pedida — administração, autenticação da gestão, criação de Processo, publicação, inscrição
com upload, download autorizado pela comissão, operações da comissão, PDF, resultados — depende da
gestão, com o LDAP configurado e o primeiro Administrador institucional concedido (§11.4):

- rode em homologação o roteiro de `doc/roteiro-teste-operacional-assistido-28-2026.md`;
- confira, em especial, que o avaliador **sem** Atribuição recebe 404 ao abrir um documento, e que
  o acesso da comissão aparece na trilha de auditoria;
- em produção, o primeiro Edital real é o teste.

---

## 18. Backup

### 18.1 O que precisa sobreviver à destruição da VM

| Dado | Onde | Como entra no backup |
|---|---|---|
| Banco inteiro: atos, auditoria, inscrições, anexos, PDFs publicados | PostgreSQL | `pg_dump -Fc`, diário |
| **Documentos dos candidatos** | `/var/lib/processoseletivo/arquivos` | restic, diário, **depois** do dump |
| Histórico de implantações | `/var/lib/processoseletivo/implantacoes.log` | restic |
| Configuração sem segredo: nginx, units, scripts, `gunicorn.conf.py` | `/etc/...`, `/usr/local/sbin/ps-*` | restic |
| **Segredos**: `app.env`, `migracao.env`, senha do restic, segredo do ifes-ads, chave TLS institucional | `/etc/processoseletivo`, `/etc/ssl` | **fora do backup: no cofre institucional** |
| Código | GitHub e `repo.git` | reconstruível pelo SHA do `implantacoes.log` |

**Por que o banco antes dos arquivos.** Os arquivos copiados depois do dump são um **superconjunto**
dos que o dump referencia: pode sobrar arquivo, mas não faltar. Na ordem inversa, uma inscrição
enviada no intervalo apontaria para um documento que não está no backup. A exceção é um rascunho
cujo documento seja substituído exatamente nesse intervalo. A conferência da §19.4 aponta esses
casos como `AUSENTE`, e eles são de rascunho, não de inscrição enviada — documento enviado é
imutável (`inscricoes/models.py:369-389`).

**Por que os segredos ficam fora.** O backup costuma ter retenção mais longa e mais gente com acesso
do que a VM. Os segredos têm ciclo próprio, de rotação e revogação. O que é insubstituível — a
`DJANGO_SECRET_KEY` e a senha do restic — fica no cofre, desde a §10.

### 18.2 Regra 3-2-1

| Cópia | Onde | Independente da VM? |
|---|---|---|
| 1 — operacional | o próprio banco e o disco | não |
| 2 — local | `/var/backups/processoseletivo/banco` (7 dias de dumps) | **não**: o mesmo disco. Serve para restaurar rápido, não para desastre |
| 3 — externa | repositório **restic** em `<HOST_BACKUP>`, cifrado, com retenção | **sim** |
| extra | snapshot da VM no hipervisor, antes de cada deploy | não substitui backup: mesma infraestrutura, sem retenção controlada |

Para o "2 mídias, 1 fora do local", o `<HOST_BACKUP>` deve ficar em outro storage, e de preferência
outro prédio. **Destino append-only é fortemente recomendado** (rest-server com `--append-only`, ou
snapshots do lado do servidor). Uma VM comprometida com credencial de escrita **apaga** o próprio
backup.

### 18.3 Repositório restic

**[admin]**

```bash
sudo ssh-keygen -t ed25519 -N '' -C 'backup@processoseletivo' -f /root/.ssh/backup_processoseletivo
# autorize a chave pública em <USUARIO_BACKUP>@<HOST_BACKUP>, restrita a sftp
sudo tee -a /root/.ssh/config >/dev/null <<'CONF'
Host <HOST_BACKUP>
  User <USUARIO_BACKUP>
  IdentityFile /root/.ssh/backup_processoseletivo
  IdentitiesOnly yes
CONF
sudo sh -c 'umask 077; python3 -c "import secrets; print(secrets.token_urlsafe(48))" > /etc/processoseletivo/restic.senha'
sudo install -m 0600 /dev/null /etc/processoseletivo/restic.env
sudo tee /etc/processoseletivo/restic.env >/dev/null <<'CONF'
RESTIC_REPOSITORY=sftp:<HOST_BACKUP>:/<CAMINHO_NO_SERVIDOR>/processoseletivo
RESTIC_PASSWORD_FILE=/etc/processoseletivo/restic.senha
CONF
sudo bash -c 'set -a; . /etc/processoseletivo/restic.env; set +a; restic init'
sudo cat /etc/processoseletivo/restic.senha     # → COFRE, agora. Sem ela o backup é ilegível.
```

### 18.4 Script e agendamento

O script é [`implantacao/sbin/ps-backup`](../implantacao/sbin/ps-backup), e as unidades,
[`ps-backup.service`](../implantacao/systemd/ps-backup.service) e
[`ps-backup.timer`](../implantacao/systemd/ps-backup.timer), os três instalados na §8.3. O que o
script faz, nesta ordem:

1. **O banco.** `pg_dump` em formato *custom* para `/var/backups/processoseletivo/banco`. O dump só
   ganha o nome final depois de o `pg_restore --list` conseguir lê-lo, e leva um resumo SHA-256 com
   o nome relativo, para conferir com `sha256sum -c` em qualquer diretório da restauração.
2. **O envio.** `restic backup` do dump, dos documentos, do histórico de implantações e da
   configuração sem segredo: gunicorn, unidades, nginx, PostgreSQL e `/usr/local/sbin`.
3. **A retenção remota**: `restic forget`, e, aos domingos, `prune` e `check`.
4. **A retenção local**: apaga os dumps com mais de 7 dias.
5. **O registro**: grava `ultimo-sucesso` e, por último, a **evidência `backup`** no diretório da
   §10.2, que o diagnóstico do ambiente lê. Ela só existe depois do envio ao destino externo, e é
   isso que atesta — **não** que o backup pode ser restaurado.

**Com destino append-only**, a retenção é do servidor de backup: declare `PS_BACKUP_SEM_RETENCAO=1`
no `restic.env`, e o passo 3 não roda. Não apague as linhas do script: o `ps-ativar` o regrava a
cada ativação (§8.3).

Ligar o temporizador, diário, às 02:30. O alerta de falha (o `ps-alerta`) está na §21.2:

```bash
sudo systemctl enable --now ps-backup.timer
```

**Frequência, retenção e o RPO:**

| | Valor | Justificativa |
|---|---|---|
| Frequência | diária, às 02:30 | RPO de até 24 h fora dos períodos críticos |
| **Durante inscrições abertas e publicação de resultado** | a cada 4 h: `OnCalendar=*-*-* 00/4:30:00`, por *drop-in* (abaixo) | um dia de inscrições perdidas é irrecuperável: o candidato não reenvia o que não sabe que se perdeu |
| Retenção remota | 14 diários, 8 semanais, 12 mensais | ~1 ano de pontos de restauração. **Ajuste à política de retenção (B-2)**: backup também guarda dado pessoal, inclusive o que já foi descartado da produção |
| Retenção local | 7 dias | restauração rápida; o disco é o mesmo |
| Compressão | a do `pg_dump -Fc` e a deduplicação do restic | — |
| Criptografia | AES-256 do restic, com a chave no cofre | o dump local, 0600 root, fica em claro no disco da VM, e é por isso que ele vive só 7 dias |

**A frequência de 4 h vai num *drop-in*, e não no arquivo do temporizador**, que o `ps-ativar`
regrava. A linha vazia apaga o horário diário antes de declarar o novo:

```bash
sudo systemctl edit ps-backup.timer        # abre o editor; grave as três linhas abaixo
#   [Timer]
#   OnCalendar=
#   OnCalendar=*-*-* 00/4:30:00
sudo systemctl restart ps-backup.timer && systemctl list-timers ps-backup.timer   # a próxima execução, em até 4 h
# no fim do período, de volta ao diário:
sudo systemctl revert ps-backup.timer && sudo systemctl restart ps-backup.timer
```

O *drop-in* é configuração local e não entra no backup: numa VM restaurada durante um período
crítico, refaça-o.

**Como verificar:**

```bash
sudo systemctl start ps-backup.service && systemctl status ps-backup.service --no-pager   # status=0/SUCCESS
sudo ls -l /var/backups/processoseletivo/banco/ && cat /var/backups/processoseletivo/ultimo-sucesso
sudo cat /var/lib/processoseletivo/evidencias/backup    # obtida_em=<agora, com fuso> · responsavel=<o setor>
sudo bash -c 'set -a; . /etc/processoseletivo/restic.env; set +a; restic snapshots --host processoseletivo | tail -5'
systemctl list-timers ps-backup.timer
```

**Backup sem restauração testada não conta.** A §19 é obrigatória antes do go-live, e depois
trimestral. **E ensaio sem registro não aparece**: quem termina a restauração a registra com o
`ps-registrar-restauracao` (§19.5). Sem o registro, o diagnóstico do ambiente mostra a capacidade
"Recuperação de dados" como não comprovada; e, por ser verificação crítica, o veredito não chega a
"pronto".

---

## 19. Restore

### 19.1 Quando usar cada caminho

| Situação | Caminho |
|---|---|
| Deploy com migration falhou, janela de manutenção ainda fechada | dump `pre-deploy` local (§23) |
| Banco corrompido ou apagado, VM íntegra | último dump local ou do restic → §19.3 |
| VM perdida | VM nova → §19.2 → §19.3 → §19.4 |
| Teste trimestral de restauração | VM **descartável** → o caminho completo, e o registro em §19.5 |

### 19.2 VM nova até a aplicação instalada

Execute as §§ 5 a 9 e a §10, com estas diferenças:

- **`DJANGO_SECRET_KEY` do cofre**, a mesma de antes. Uma nova invalida os comprovantes emitidos.
- As senhas dos papéis do banco podem ser novas: o `provisionar_papeis` as redefine.
- **O mesmo commit** que estava em produção, tirado do `implantacoes.log` restaurado:
  `ps-construir <SHA>`, **sem ativar** ainda.
- **Com a integração do ifes-ads ligada** (`INTEGRACAO_IFES_ADS=true`), recrie antes o arquivo do
  segredo, com o valor do cofre (§21.5, passo 4). Sem ele, a aplicação não sobe.
- Num **teste** de restauração, use `<DOMINIO_DE_TESTE>` e outra caixa de SMTP. Deixe
  `DJANGO_EMAIL_BACKEND` apontando para uma caixa de teste, para que nenhuma mensagem chegue a
  candidato real, e **`INTEGRACAO_IFES_ADS=false`**, para que nada chegue ao ifes-ads de produção.

### 19.3 Banco

```bash
sudo bash -c 'set -a; . /etc/processoseletivo/restic.env; set +a; restic snapshots --host processoseletivo'
sudo bash -c 'set -a; . /etc/processoseletivo/restic.env; set +a; restic restore <ID_DO_SNAPSHOT> --target /srv/restauracao'
sudo sh -c 'cd /srv/restauracao/var/backups/processoseletivo/banco && sha256sum -c processo_seletivo-*.sha256'   # …: OK

R=/opt/processoseletivo/releases/<nome-construído>
# Se o banco "processo_seletivo" já existir e estiver corrompido, renomeie-o — não o apague:
#   sudo -u postgres psql -c 'ALTER DATABASE processo_seletivo RENAME TO processo_seletivo_avariado_<data>'
sudo -u postgres createdb --encoding=UTF8 --locale=pt_BR.UTF-8 --template=template0 processo_seletivo
sudo -u postgres psql -c 'REVOKE CONNECT ON DATABASE processo_seletivo FROM PUBLIC;'
sudo ps-migrar --so-provisionar "$R"                       # 1ª passada: cria os papéis — "0 de 97"
sudo sh -c "runuser -u postgres -- pg_restore --exit-on-error --single-transaction -d processo_seletivo \
  < /srv/restauracao/var/backups/processoseletivo/banco/<ARQUIVO>.dump"
sudo ps-migrar --so-provisionar "$R"                       # 2ª passada — "97 de 97"
sudo ps-manage --release "$R" migrate --check; echo $?     # 0
```

Esta sequência foi ensaiada. O `pg_restore` roda numa transação única e aborta no primeiro erro. A
posse das tabelas volta ao papel de migração, os 46 gatilhos voltam, e o papel de runtime continua
**sem** `DELETE` na auditoria (`permission denied for table auditoria_registroauditoria`).

Se `migrate --check` sair com 1, o dump é mais antigo que a release. Rode `sudo ps-migrar "$R"`, que
aplica as migrations que faltam.

### 19.4 Documentos e integridade

```bash
sudo rsync -a --delete-after /srv/restauracao/var/lib/processoseletivo/arquivos/ /var/lib/processoseletivo/arquivos/
sudo chown -R processoseletivo:processoseletivo /var/lib/processoseletivo/arquivos
sudo chmod 0700 /var/lib/processoseletivo/arquivos
sudo cp /srv/restauracao/var/lib/processoseletivo/implantacoes.log /var/lib/processoseletivo/implantacoes.log
```

Conferência de cada arquivo que o banco cita contra o disco, pelo SHA-256 gravado no upload. São
**cinco origens**: documentos da inscrição, documentos da convocação, evidências e comprovantes dos
casos de CPF coincidente, e vídeos ainda não eliminados. **Funcionalidade nova que grave arquivo entra
na consulta do script**, ou a restauração parecerá íntegra sem estar. O script é
[`implantacao/sbin/ps-conferir-documentos`](../implantacao/sbin/ps-conferir-documentos), instalado
na §8.3. A consulta roda fora do laço, para que uma falha dela interrompa o script em vez de
conferir zero arquivos, e a saída é diferente de zero quando há ausente ou divergente.

```bash
sudo ps-conferir-documentos        # arquivos: N · ausentes: 0 · divergentes: 0
```

Um `AUSENTE` é perda real: investigue antes de abrir o sistema. A exceção é `inscricao` em
**rascunho**: é o intervalo entre o dump e a cópia dos arquivos (§18.1).

O caminho inverso, o arquivo que nenhum registro cita, é do inventário (`225`). Ele só lista, e não
apaga: depois de uma restauração, o arquivo sem registro costuma ser o que chegou entre o dump e a
cópia. Rode-o também de tempos em tempos, porque é dado pessoal que ninguém alcança pela tela.

```bash
sudo ps-manage inventariar_arquivos   # SEM ARQUIVO … · SEM REGISTRO … · e os totais
```

### 19.5 Subir, testar e registrar

```bash
sudo ps-ativar "$R"
# nginx e certificado: §13 e §14 (numa VM de teste, com <DOMINIO_DE_TESTE>)
# smoke test: §17.1
sudo rm -rf /srv/restauracao
echo "$(date --iso-8601=seconds) restauração de teste · snapshot <ID> · duração <MIN> min · resultado <OK/FALHA> · por <ADMIN>" \
  | sudo tee -a /var/lib/processoseletivo/restauracoes.log
```

A duração medida é o **RTO real**. Registre-a no checklist de go-live.

**O ensaio de restauração se registra também para a aplicação**, com o
[`ps-registrar-restauracao`](../implantacao/sbin/ps-registrar-restauracao). **No servidor de
produção, e não na VM do ensaio**: é em produção que a aplicação lê.

```bash
# NO SERVIDOR DE PRODUÇÃO, depois de um ensaio que terminou bem:
sudo ps-registrar-restauracao "restauração em VM descartável, snapshot <ID>, <MIN> min, conferência de documentos sem divergência"
sudo cat /var/lib/processoseletivo/evidencias/restauracao     # obtida_em · responsavel · registrada_por · resumo
```

- **O resumo é uma frase de até 200 caracteres**, sem segredo e sem dado pessoal: ele aparece na
  tela do diagnóstico.
- **Quem registrou fica no arquivo, e não vai à tela**: é o login do `sudo`, e serve à
  infraestrutura.
- **O instante gravado é o do registro**, e não o do ensaio. Registre no mesmo dia.
- **Só registre ensaio que terminou bem.** A evidência não tem campo de resultado: um ensaio que
  falhou vai para o `restauracoes.log`, acima, e não para cá.
- **O diagnóstico avisa quando o último registro passa de 180 dias.** O ensaio trimestral (§18.4)
  o mantém em dia.

O `restauracoes.log` continua sendo o histórico, permanente e com todos os ensaios; a evidência
guarda só o último.

---

## 20. Logs e auditoria

### 20.1 Onde está cada coisa

| Log | Onde | Rotação e retenção |
|---|---|---|
| Aplicação: JSON com `level`, `logger`, `message`, `correlationId`, `code`, `status`, `actor` — e `operation`, `origin`, `retryAfter` nas recusas de código de acesso | `journalctl -u processoseletivo` | journald (§20.2) |
| Timers: backup, verificação, limpeza | `journalctl -u ps-backup -u ps-verificar -u ps-limpeza` | journald |
| Proxy (acesso, com `rid=`) | `/var/log/nginx/processoseletivo.access.log` | `/etc/logrotate.d/nginx` (padrão: diário, 14) |
| Proxy (erro) | `/var/log/nginx/processoseletivo.error.log` | idem |
| Banco | `/var/log/postgresql/postgresql-18-main.log` | logrotate do pacote |
| Sistema, SSH e sudo | `journalctl`, `journalctl -u ssh`, `journalctl _COMM=sudo` | journald |
| Implantações e restaurações | `/var/lib/processoseletivo/implantacoes.log`, `restauracoes.log` | permanentes, e vão para o backup |
| **Trilha de auditoria funcional** | tabela `auditoria_registroauditoria`, append-only | **permanente**; é dado, não log |

**Log técnico não é trilha de auditoria.** O log diz o que o **software** fez: erro, recusa,
falha de SMTP. A auditoria diz o que uma **pessoa** fez: quem, qual ato, sobre o quê, estado antes e
depois, motivo, instante. Ela é imutável em três camadas, e nenhuma política de retenção de log a
alcança.

### 20.2 Retenção

```bash
sudo mkdir -p /etc/systemd/journald.conf.d
printf '[Journal]\nStorage=persistent\nSystemMaxUse=2G\nMaxRetentionSec=180day\n' \
  | sudo tee /etc/systemd/journald.conf.d/processoseletivo.conf
sudo systemctl restart systemd-journald
sudo sed -i 's/^\(\s*rotate\s\+\)[0-9]\+/\1180/' /etc/logrotate.d/nginx    # 180 arquivos diários
```

**180 dias é uma proposta, não uma norma.** Os logs de acesso guardam IP, instante e caminho, que
contém UUIDs de inscrição. Defina o prazo com o encarregado de dados (LGPD). Avalie também, com a
área jurídica, se o art. 15 do Marco Civil da Internet (guarda de registros de acesso a aplicações)
se aplica à instituição.

### 20.3 Investigar

```bash
# Erros da aplicação na última hora
journalctl -u processoseletivo --since "1 hour ago" -o cat | grep -E '"level": "(ERROR|CRITICAL)"'
# Recusas de operação (4xx de domínio), com o ator
journalctl -u processoseletivo --since today -o cat | grep operacao_recusada
# Workers mortos por timeout
journalctl -u processoseletivo --since today | grep -E 'WORKER TIMEOUT|Worker .* was sent'
# Falhas de envio de e-mail
journalctl -u processoseletivo --since today -o cat | grep -i 'Falha ao enviar'
# Códigos de acesso não enviados, por motivo (010, FR-031c): limite_por_origem, limite_por_endereco,
# espera_de_reenvio — e envio_de_codigo_falhou, que é o correio
journalctl -u processoseletivo --since today -o cat \
  | grep -E 'codigo_de_acesso_nao_enviado|envio_de_codigo_falhou' \
  | grep -oE '"code": "[a-z_]+"' | sort | uniq -c
# A rede de um polo bateu no teto? `origin` é o começo do sha256 do IP público dela
printf '%s' '<IP_DO_POLO>' | sha256sum | cut -c1-12
journalctl -u processoseletivo --since today -o cat | grep limite_por_origem | grep '<12_PRIMEIROS>'
# Tudo o que aconteceu num pedido, do proxy à auditoria, pelo rid
grep 'rid=<RID>' /var/log/nginx/processoseletivo.access.log
journalctl -u processoseletivo -o cat | grep '<RID>'
# O código de referência que a pessoa leu na página de erro (235): leva à linha do erro, e ela, ao rid
journalctl -u processoseletivo -o cat | grep '"reference": "<CODIGO>"'
```

**O que aconteceu com uma pessoa** (`235`, `236`). A tela é o Apoio ao atendimento, no menu da gestão, para o Gestor
e para quem tem o papel do mesmo nome, que se concede em Acessos da unidade a quem lê o e-mail do Edital. Quem escreve
para a infraestrutura com o código de referência já o consultou ali, e manda o identificador da requisição. No banco, os três
registros têm prazo (`APOIO_RETENCAO_DIAS`, 365; `APOIO_RETENCAO_SEM_CONTA_DIAS`, 60, para o endereço
que nunca entrou) e saem na limpeza diária:

- `apoio_tentativanaoconcluida` — o que ela mandou fazer e o GPS recusou ou não concluiu, com o motivo;
- `apoio_enviodemensagem` — as mensagens fora da fila dos avisos, o endereço, a resposta do servidor
  de correio e o `Message-ID`, por onde o setor de correio acha a mensagem;
- `identidade_desafiodeacesso` — os pedidos de código: se saíram, quantas vezes erraram e se foram
  usados. O código usado é também o registro da entrada.

O que não chegou à aplicação não está em nenhum: a conexão que caiu, a página fechada antes do envio e
o arquivo acima do limite do nginx. **A ausência de registro não prova que a pessoa não tentou.**

**Inscrição presencial em polo, laboratório ou telecentro.** O portal aceita até **30 pedidos de
código de acesso por hora por rede** (`LIMITE_POR_ORIGEM`), e todos os computadores de um polo
costumam sair pela internet com o mesmo endereço. O limite fica em 30 por decisão do produto
(01/11/2026, D-034 da `010`); a orientação aos polos é:

- **Escalonar a sala**: até ~25 pessoas por hora pedindo código, deixando folga para reenvios. A
  janela é deslizante — cada pedido deixa de contar uma hora depois de feito.
- **Pedir o código uma vez** e usar o mais recente; ele vale 10 minutos. Depois de entrar, a
  inscrição não pede código de novo.
- **Ter outra conexão à mão**: os dados móveis do celular resolvem na hora. É o que a tela diz a
  quem passa do limite, junto com o tempo real de espera e o atendimento.
- **No dia**, quem acompanha confere pelo `origin` acima se a rede do polo bateu no teto. Todas as
  recusas vindo de uma origem só, e de polos diferentes, é sinal de proxy mal declarado
  (`PORTAL_ATRAS_DE_PROXY`): aí o teto vale para a instituição inteira.

**Quem fez o quê, quando.** A trilha é a fonte:

- pela interface, em `/gestao/editais/<id>/auditoria` e `/gestao/processos/<id>/auditoria`, com o
  papel Auditor (`auditoria:consultar`);
- os atos administrativos da unidade — o registro e a alteração dela pela sincronização, as
  autoridades, os modelos de aviso, os avisos confirmados e interrompidos e os acessos concedidos e
  revogados —, em `/gestao/trilha-da-unidade` ("Trilha da unidade", na barra), com o mesmo papel
  (`108`). **Use a página, e não o banco, para esses atos**;
- pela API, em `GET /api/v1/admin/auditoria?aggregateType=&aggregateId=`.

Ficam só no banco: as entradas e saídas de sessão, as suspensões de pessoa e a administração
institucional (o escopo `institucional`), que a trilha da unidade não mostra (`108`, pendências P1 e
P2). Enquanto a identidade institucional não estiver ativa, a gestão inteira só abre com o seletor
de demonstração, que produção recusa; até lá, consulte pelo banco. **Esse acesso direto não é
auditado pela aplicação**: restrinja-o a quem precisa e registre o motivo fora do sistema.

```bash
sudo -u postgres psql -d processo_seletivo -c "
  select occurred_at, actor_subject, operation, aggregate_type, aggregate_id, previous_state, new_state, reason
  from auditoria_registroauditoria
  where correlation_id = '<RID>'            -- ou: aggregate_id = '<uuid>' / occurred_at between … and …
  order by occurred_at"
```

Publicação de resultado:

- `divulgacao_publicacaoresultado` — o ato, com autoridade e instante;
- `divulgacao_documentodoresultado` — o PDF publicado;
- `publicacoes_publicacao` e `publicacoes_versaoconsolidada` — o Edital.

Todas são append-only.

### 20.4 Lacunas da trilha (constatado)

Registradas em §26, I-7. **Não** são auditados:

- a entrada do candidato por código (desde a `235`, no pedido de código, com prazo);
- o download do próprio documento pelo candidato;
- os eventos de credencial, gravados com escopo vazio e por isso invisíveis na consulta da gestão.

A exportação de matrículas fica em `matriculas_geracaodearquivo`, e não em `RegistroAuditoria`.
Para esses casos, o que resta é o log de acesso do nginx (IP, instante, caminho) — daí a
importância de definir a retenção dele.

---

## 21. Monitoramento

### 21.1 Três camadas, sem Prometheus

| Camada | O que cobre | Por quê |
|---|---|---|
| **Externa** (obrigatória): monitor institucional (Zabbix, Nagios…) ou serviço de uptime, de **fora** da VM | `https://<DOMINIO>/health` a cada 1–5 min; validade do certificado; e, depois da primeira verificação, `https://<DOMINIO>/diagnostico` | uma VM parada não avisa que parou, e um correio parado não envia o próprio alerta |
| **Local**: `ps-verificar` a cada 5 min, com alerta por e-mail | serviços, readiness, disco, memória, carga, certificado, idade do backup, NTP, respostas 5xx, e o diagnóstico do ambiente | é o que só se vê de dentro |
| **Aplicação** | `/readiness` (banco e migrations), `/diagnostico` (o veredito da última verificação), journal | `shared/api/operacional.py`, e o diagnóstico do ambiente (`222`) |

**O monitor externo consulta dois endereços, e eles respondem a perguntas diferentes.**

- **`/health` é disponibilidade**: a aplicação responde. É o endereço do primeiro dia.
- **`/diagnostico` é o veredito** da última verificação que o `ps-verificar` executou: 200 quando
  é "pronto" ou "pronto com ressalvas", 503 quando é "comprometido" ou "não comprovado". O corpo
  traz só o veredito e a idade dele em segundos, sem o nome do que falhou: quem quer saber roda
  `sudo ps-manage diagnosticar_ambiente`. O endereço só lê o resultado gravado, e uma consulta não
  executa verificação nenhuma. No nginx ele é restrito à origem do monitoramento, como o
  `/readiness` (§14.4).

**É por esse caminho que o correio fora do ar chega à operação sem depender do correio.** O alerta
local (§21.2) sai pelo SMTP da própria aplicação, e não sai quando é o SMTP que parou. O veredito
"comprometido" vira 503 no `/diagnostico`, e quem avisa é o monitor, pelo canal dele.

**O silêncio também alerta.** Se o `ps-verificar` parar, o resultado envelhece: com mais de 15
minutos, o `/diagnostico` responde 503. O mesmo acontece numa janela de manutenção (§22.3b) que
passe de 15 minutos — nela o `/health` também responde 503, e o monitor já está avisado.

**Aponte o monitor para o `/diagnostico` só depois que ele responder 200** (§17.1). Num servidor
recém-implantado ele responde 503 até existirem a primeira verificação e as evidências, de
propósito.

**O que o monitor prova, e o que não prova.** O `ps-verificar` grava a última consulta do monitor
que acha no registro de acesso do nginx (§21.3), e o diagnóstico a mostra. Isso prova que o monitor
**consultou**, e não que ele **alertaria**: teste o alerta do monitor pelo menos uma vez, parando
a aplicação numa janela combinada.

O `/metrics` existe, mas não serve para isso hoje: exige autenticação da API (fechada, I-1), e os
contadores são por processo e zeram no restart.

### 21.2 Alerta por e-mail

Usa o SMTP da própria aplicação, sem instalar MTA:

```bash
printf 'ALERTA_PARA=<EMAIL_ALERTA>\n' | sudo tee /etc/processoseletivo/alerta.env && sudo chmod 0600 /etc/processoseletivo/alerta.env
```

O script é [`implantacao/sbin/ps-alerta`](../implantacao/sbin/ps-alerta), e a unidade,
[`ps-alerta@.service`](../implantacao/systemd/ps-alerta@.service), os dois instalados na §8.3. As
outras unidades o chamam por `OnFailure=ps-alerta@%n.service`, e ele envia a `ALERTA_PARA` as
últimas 40 linhas do journal da unidade que falhou.

Se o SMTP estiver fora do ar, o alerta também falha. É a razão de o monitor externo consultar o
`/diagnostico` (§21.1): esse aviso não passa pelo correio.

### 21.3 Verificação local

O script é [`implantacao/sbin/ps-verificar`](../implantacao/sbin/ps-verificar), e as unidades,
[`ps-verificar.service`](../implantacao/systemd/ps-verificar.service) e
[`ps-verificar.timer`](../implantacao/systemd/ps-verificar.timer), a cada 5 minutos, os três
instalados na §8.3. Ele sai com 1, listando os problemas, quando algo precisa de atenção, e a
unidade aciona o `ps-alerta`. **Na janela de manutenção (§22.3b) ele não verifica nada**: o 503 é
esperado.

**O que ele confere por conta própria**, e é o que só se vê de dentro do servidor:

- os três serviços ativos; o `/readiness` pelo loopback; o `/health` pelo domínio;
- os quatro pontos de montagem, e o disco abaixo de 80%;
- memória disponível de pelo menos 10%, e a carga média;
- o certificado em uso, com pelo menos 21 dias de validade;
- o último backup concluído há no máximo 26 horas;
- o relógio sincronizado;
- **os erros internos** (`225`): as respostas 5xx no registro de acesso do nginx desde a verificação
  anterior. O alerta diz quantas foram, o status e o `rid` da última, e nunca o endereço nem o
  conteúdo da exceção: com o `rid`, a §20.3 leva à linha do journal. O 503 não conta: é a manutenção,
  o `/diagnostico` e a entrada indisponível, que têm alerta próprio.

**O que ele grava para a aplicação ler** (`222`), no diretório das evidências (§10.2), por meio do
[`ps-gravar-evidencia`](../implantacao/sbin/ps-gravar-evidencia):

| Evidência | De onde vem | Quando não grava |
|---|---|---|
| `certificado` | a data de expiração do certificado em uso, lida com `openssl` | quando não consegue ler o certificado. A evidência anterior vale por uma hora |
| `verificacao-externa` | a última consulta de `IP_MONITORAMENTO` ao `/health` ou ao `/diagnostico`, no registro de acesso do nginx (o atual e o da rotação anterior) | sem `IP_MONITORAMENTO` no `evidencias.env`, ou sem consulta achada. A evidência anterior envelhece, e é a aplicação que diz que o monitor parou |

As outras duas evidências têm outro autor: a do backup, o `ps-backup` (§18.4); a do ensaio de
restauração, o `ps-registrar-restauracao` (§19.5).

**E então ele executa o diagnóstico do ambiente**, `ps-manage diagnosticar_ambiente --origem rotina`,
depois das evidências, que o diagnóstico lê. É esta chamada que executa a verificação contínua e alimenta o
`/diagnostico`: **não há temporizador próprio para ela**, porque dois disputariam a vez. A completa
tem o seu, uma vez por dia (§21.4). O alerta
segue o código de saída:

| Código | Veredito | Alerta |
|---|---|---|
| `0` | pronto, ou pronto com ressalvas | não |
| `1` | não comprovado | só quando persiste por mais de 24 horas |
| `2` | comprometido | na hora |
| `3` | não executou: banco fora do ar, ou outra verificação em curso | só na segunda execução seguida |

- **O `1` espera 24 horas** porque, no primeiro dia, tudo o que depende de histórico está "não
  verificado". Um e-mail a cada cinco minutos por isso ensinaria a operação a ignorá-lo.
- **O `3` espera a repetição** porque um só pode ser a verificação completa que alguém pediu na
  mesma hora.
- **Um `1` ou um `2` sem veredito na saída conta como `3`**: é o comando que morreu antes de
  responder — uma release sem o comando, settings recusadas, um argumento que ele não aceita —, e
  não um ambiente sem evidência nem comprometido.
- **A memória entre execuções** fica em `/var/lib/processoseletivo/ps-verificar.estado`: o último
  código, o instante do primeiro `1`, que volta a zero quando o veredito volta a `0`, e até onde o
  registro de acesso foi lido em busca de erros. Apagar o arquivo recomeça a contagem.

```bash
sudo ps-verificar; echo "código de saída: $?"               # "ok" e 0, ou as linhas PROBLEMA e 1
sudo cat /var/lib/processoseletivo/evidencias/certificado   # obtida_em · responsavel · valida_ate
sudo cat /var/lib/processoseletivo/ps-verificar.estado      # ultimo_codigo= · nao_comprovado_desde= · erros_lidos_ate=
```

Um problema persistente gera um e-mail a cada 5 minutos, de propósito, até ser tratado.

### 21.4 Manutenção periódica

As unidades estão em [`implantacao/systemd/`](../implantacao/systemd/), instaladas na §8.3. Todas
têm `OnFailure=ps-alerta@%n.service`.

| Unidade | Quando | O que executa |
|---|---|---|
| `ps-verificar` | a cada 5 minutos | a verificação local e o diagnóstico do ambiente (§21.3) |
| `ps-diagnostico` | diária, às 05:47 | `ps-manage diagnosticar_ambiente --completo --origem rotina` |
| `ps-limpeza` | diária, às 03:30 | `ps-manage limpar_registros_expirados --banco processo_seletivo` |
| `ps-avisos` | a cada minuto | `ps-manage despachar_avisos` (§16.4) |
| `ps-ifes-ads` | a cada minuto | `ps-manage enviar_eventos_ao_ifes_ads` |

**A verificação completa roda uma vez por dia** (`225`). A contínua, do `ps-verificar`, não abre
documento de candidato nem consulta serviço de fora; a completa confere a amostra dos documentos e a
fonte pública do sorteio, que antes só rodavam quando alguém pedia. Ela falha, e aciona o alerta,
quando o veredito é "não comprovado" ou "comprometido". **A fonte do sorteio sozinha não alerta**: é
importante, e não crítica, e aparece como ressalva na página "Diagnóstico do ambiente".

**A limpeza é um comando só** (`222`), o `limpar_registros_expirados`. Ele apaga as sessões
expiradas, os desafios de acesso terminais, que guardam e-mails, as reservas de tentativa de
entrada pelo LDAP, que pedem limpeza **diária** (`ativacao-do-sso-institucional.md`), e as
execuções do próprio diagnóstico com mais de 90 dias. Eram três `ExecStart` encadeados na unidade,
e a falha do primeiro impedia os outros dois. No comando, a falha de uma parte não impede as
outras; a saída diz qual falhou, e o comando sai com erro, para o alerta tocar. É o paliativo do gap
I-5: sessões e desafios não têm outra rotina no projeto.

Desde a `258`, ele também apaga as perguntas feitas ao assistente na página pública, 89 dias depois de
cada uma, e guarda só as contagens. O prazo de 90 dias que se diz ao candidato é proposta ao encarregado
de dados. **As cópias de segurança não entram nisso**: um dump ou um ponto de restauração guarda o texto
pelo tempo dele, e uma restauração traz de volta o que já tinha saído, até a limpeza seguinte. Alinhe as
duas retenções (B-2).

**Os avisos aos candidatos** (`066`, §16.4): o despacho envia desde a primeira execução, porque
`AVISOS_AOS_CANDIDATOS` vem ligada por padrão.

**Os eventos de conversão ao ifes-ads** (`210`): a unidade pode ser ligada já. Com
`INTEGRACAO_IFES_ADS` ausente ou `false`, cada execução sai com 0 sem enviar nada nem gravar nada.
**Ligar a unidade não liga a integração**: isso é a §21.5.

```bash
sudo systemctl enable --now ps-verificar.timer ps-diagnostico.timer ps-limpeza.timer ps-avisos.timer ps-ifes-ads.timer
```

A limpeza dos desafios apaga, por estado e não por idade, só desafio consumido, expirado ou
esgotado, e preserva a reconciliação pendente (`limpar_terminais`,
`identidade/application/desafio.py:369-394`). Não há comando equivalente para documentos e
rascunhos antigos: o descarte deles depende da política (B-2).

**O `ps-ifes-ads` só alerta quando alguém precisa agir** (`210`, FR-11423): falha definitiva nova,
relógio fora da janela de 5 minutos do ifes-ads, ou evento pendente há mais de 24 horas (este, uma
vez por dia). Integração desligada, outra execução em curso e o ifes-ads fora do ar por pouco tempo
são estados normais, e o evento segue sozinho até o prazo de 7 dias. Diante de um alerta, `ps-manage
situacao_dos_eventos_ao_ifes_ads` mostra, sem dado pessoal, o que falhou e por quê, e a tabela "Quando
algo falha" da §21.5 diz o que fazer. **O NTP é requisito**: o `ps-verificar` (§21.3) já alerta relógio
sem sincronia, e é ele que evita o `fora_da_janela`.

**Como verificar:**

```bash
systemctl list-timers 'ps-*' certbot.timer        # todos com próxima execução — ps-avisos inclusive
sudo systemctl start ps-avisos.service;    journalctl -u ps-avisos -n 3 --no-pager      # "Despacho de avisos: ..."
sudo systemctl start ps-ifes-ads.service;  journalctl -u ps-ifes-ads -n 3 --no-pager    # "…desligada: nada a enviar" até ligar
sudo systemctl start ps-verificar.service; journalctl -u ps-verificar -n 3 --no-pager   # "ok"
sudo systemctl start ps-limpeza.service;   journalctl -u ps-limpeza -n 3 --no-pager     # "Limpeza: removidos: …"
# teste do alerta: deve chegar um e-mail em <EMAIL_ALERTA>
sudo systemctl start ps-alerta@teste.service
```

### 21.5 Ligar a integração com o ifes-ads

**Para que serve.** O ifes-ads é o sistema de campanhas de divulgação do Ifes. Com a integração
ligada, o GPS avisa a ele cada Edital publicado, inscrição enviada ou cancelada, convocação e
desfecho, e a equipe de divulgação passa a ver quantas inscrições e vagas confirmadas cada campanha
gerou. **Vaga confirmada não é matrícula feita**: o GPS envia o aceite que a comissão registra, e a
matrícula é lançada no sistema acadêmico.

**É opcional, e não bloqueia o go-live.** Desligada, o GPS funciona inteiro, e o ifes-ads só fica sem
as inscrições e as vagas confirmadas de cada campanha. **Nenhuma inscrição espera o ifes-ads**: com ele
fora do ar, o candidato não percebe nada.

**O envio começa no dia em que se liga.** O que aconteceu antes não é enviado. Hoje não há processo
seletivo em produção, e nada fica de fora. O melhor momento para ligar é antes da primeira publicação de
Edital: a equipe de divulgação precisa vê-lo no ifes-ads para associar a campanha a ele.

**A chave é uma só, e mora nos dois servidores.** Cada aviso vai assinado com um segredo que os dois
lados conhecem. O GPS assina com ele, e o ifes-ads confere com ele. **Configurar só um lado não
funciona**, e os dois valores têm de ser idênticos:

| | No GPS | No ifes-ads |
|---|---|---|
| Servidor | esta VM | o da aplicação, com Apache. O do Celery não precisa do segredo |
| Onde fica o segredo | num arquivo só dele: `/etc/processoseletivo/integracao-ifes-ads.segredo` | numa linha do `.env` da aplicação: `INTEGRACAO_PROCESSO_SELETIVO_HMAC_SEGREDO=` |
| O que liga | `INTEGRACAO_IFES_ADS=true` no `app.env` | a presença do segredo no `.env`. Sem ele, a rota responde `503` |
| Depois de mudar o segredo | nada: é lido a cada execução | reiniciar o Apache |

**A ordem importa: primeiro o ifes-ads fica pronto para receber, e só depois o GPS começa a enviar.**
Na ordem inversa, o GPS fica tentando e alertando. E, se os segredos forem diferentes, os envios caem em
falha definitiva e só voltam à fila liberados à mão.

| Passo | O que | Onde |
|---|---|---|
| 1 | Autorização institucional | fora dos servidores |
| 2 | Conferir que a rota existe no ifes-ads | ifes-ads, conferido do GPS |
| 3 | Liberar a rede e conferir os relógios | os dois |
| 4 | Gerar o segredo, **uma vez só** | GPS |
| 5 | Levar o segredo pelo cofre | do GPS para o ifes-ads |
| 6 | Gravar o segredo e reiniciar o Apache | ifes-ads |
| 7 | Conferir que os dois segredos são iguais | os dois |
| 8 | Preencher o `app.env`, **ainda desligado** | GPS |
| 9 | Testar a chamada assinada, sem enviar dado nenhum | GPS |
| 10 | Ligar | GPS |
| 11 | Confirmar a entrega | os dois |

Os passos 1 a 9 não enviam nada, e podem ser feitos com dias de antecedência. O roteiro da equipe do
ifes-ads está no repositório dela, em `docs/implantacao-h17-integracao-processo-seletivo.md`: os
passos 2, 3 e 6 daqui são as fases A e B de lá. **Homologação tem o segredo dela**, e aponta para o
ifes-ads de homologação: nunca reuse o segredo nem o endereço de produção.

**[admin]** nos dois servidores.

#### 1. Autorização institucional

**Sem os dois itens, pare aqui.** A inscrição enviada leva o CPF e os e-mails do candidato, para o
ifes-ads achar a campanha que o alcançou; ele não os guarda.

- O **encarregado de dados** respondeu sobre a finalidade (medir a eficácia da divulgação
  institucional dos processos seletivos) e a base legal, e a resposta está registrada.
- A **política de privacidade institucional do Ifes**, já publicada, menciona esse uso.

#### 2. Conferir que a rota existe no ifes-ads

**No GPS.** Troque `<ifes-ads>` pelo domínio do ambiente:

```bash
curl -s -w ' HTTP %{http_code}\n' -X POST -H 'Content-Type: application/json' -d '{}' \
  https://<ifes-ads>/api/v1/processo-seletivo/eventos/
```

| Resposta | Significado |
|---|---|
| `{"erro": "integracao_desligada"} HTTP 503` | **o esperado aqui**: a rota existe, e falta o segredo |
| `HTTP 404` | a versão do ifes-ads em produção ainda não tem a integração: peça a fase A do roteiro dele |
| `HTTP 403` | o Apache já restringe a rota, e o IP desta VM não está na lista: passo 3 |
| `HTTP 401` | já há um segredo lá. Descubra qual é antes de gerar outro |
| `HTTP 000` | sem conexão: DNS, firewall ou certificado. Repita com `curl -v` |

#### 3. Liberar a rede e conferir os relógios

**No ifes-ads.** A rota só pode aceitar o servidor do GPS, e só por HTTPS. No *virtual host* HTTPS:

```apache
<Location "/api/v1/processo-seletivo/">
    Require ip <IP_DE_SAIDA_DO_GPS>
    LimitRequestBody 65536
</Location>
```

E no da porta 80:

```apache
<Location "/api/v1/processo-seletivo/">
    Require all denied
</Location>
```

```bash
sudo apachectl configtest && sudo systemctl reload apache2
```

- **O IP de saída pode não ser o `<IP_DO_SERVIDOR>`**, se a VM sair por NAT. O valor certo é o que o
  registro de acesso do Apache mostrou para o `curl` do passo 2.
- **Com proxy ou balanceador na frente do Apache**, o `Require ip` vê o IP do proxy. O roteiro do
  ifes-ads diz como tratar (`mod_remoteip`).

**Nos dois servidores**, o relógio. Com mais de 5 minutos de diferença, toda chamada é recusada:

```bash
timedatectl | grep -i synchronized     # System clock synchronized: yes
```

**Como verificar:** o `curl` do passo 2 continua respondendo `503` a partir do GPS, e responde `403` a
partir de qualquer outra máquina.

#### 4. Gerar o segredo, uma vez só

**No GPS.** São 32 bytes aleatórios, em 64 caracteres hexadecimais. O valor nasce dentro do arquivo:
não aparece na tela, nem no histórico do shell, nem no registro do `sudo`.

```bash
sudo sh -c 'f=/etc/processoseletivo/integracao-ifes-ads.segredo
  if [ -s "$f" ]; then echo "JÁ EXISTE: não gere outro"; exit 1; fi
  install -m 0400 -o processoseletivo -g processoseletivo /dev/null "$f"
  openssl rand -hex 32 > "$f" && echo "segredo gravado"'
sudo stat -c '%a %U:%G %n' /etc/processoseletivo/integracao-ifes-ads.segredo   # 400 processoseletivo:processoseletivo
```

- **Um lado só gera.** O roteiro do ifes-ads também ensina a gerar o segredo (B4). Se a equipe de lá
  já gerou, não rode o bloco acima: crie o arquivo vazio com a linha do `install`, trocando `"$f"`
  pelo caminho, e cole o valor do cofre com
  `sudo -e /etc/processoseletivo/integracao-ifes-ads.segredo`.
- **Não invente o valor nem use gerador de senha de site.** Os dois lados recusam segredo com menos
  de 32 bytes.

#### 5. Levar o segredo pelo cofre

O caminho entre os dois servidores é o **cofre institucional de senhas** (§10.2). **No GPS**, sem
compartilhar nem gravar a tela:

```bash
sudo cat /etc/processoseletivo/integracao-ifes-ads.segredo     # → COFRE, agora
clear
```

- Dê ao item um nome que diga o ambiente, por exemplo "GPS ↔ ifes-ads — PRODUÇÃO", e acesso só a quem
  administra os dois servidores.
- **Nunca por e-mail, chat, chamado, documento ou captura de tela**, e nunca num repositório. Segredo
  que passou por um desses é segredo vazado: gere outro.
- **O arquivo não entra no backup** (§18.1). A cópia do cofre é a que serve na restauração.

#### 6. Gravar o segredo no ifes-ads

**No servidor da aplicação do ifes-ads.** Abra o arquivo no editor e cole o valor do cofre. Não use
`echo` com o valor: ele ficaria no histórico.

```bash
sudo -e /var/www/html/ifes-ads/.env
```

```
INTEGRACAO_PROCESSO_SELETIVO_HMAC_SEGREDO=<o valor do cofre>
```

Uma linha só, sem aspas e sem espaço em volta do `=`. Se a linha já existir vazia, preencha-a em vez
de criar outra. Depois:

```bash
sudo grep -c '^INTEGRACAO_PROCESSO_SELETIVO_HMAC_SEGREDO=' /var/www/html/ifes-ads/.env    # 1
sudo stat -c '%a %U:%G' /var/www/html/ifes-ads/.env    # o último dígito é 0: ninguém de fora do grupo lê
curl -s -o /dev/null -w '%{http_code}\n' https://<ifes-ads>/.env    # 403 ou 404, e NUNCA 200
sudo systemctl restart apache2
```

**Um `200` na terceira linha é incidente**: o `.env` está público, com este e todos os outros segredos
do ifes-ads. Pare, bloqueie o acesso e troque todos.

**Como verificar:** o `curl` do passo 2, **no GPS**, passa de `503` para
`{"erro": "assinatura_invalida"} HTTP 401`. O 401 é o certo: a rota já tem o segredo, e recusou uma
chamada sem assinatura. Se continuar `503`, o Apache não foi reiniciado, ou o segredo é curto.

#### 7. Conferir que os dois segredos são iguais

Compare a impressão digital, que não revela o valor e pode ser dita por telefone ou chat.

```bash
# no GPS
sudo sh -c 'tr -d "\r\n" < /etc/processoseletivo/integracao-ifes-ads.segredo | sha256sum | cut -c1-16'
# no ifes-ads
sudo sh -c 'sed -n "s/^INTEGRACAO_PROCESSO_SELETIVO_HMAC_SEGREDO=//p" /var/www/html/ifes-ads/.env | tr -d "\r\n" | sha256sum | cut -c1-16'
```

As duas saídas têm de ser idênticas. Se forem diferentes, houve erro na cópia: cole de novo no
ifes-ads e reinicie o Apache. **`e3b0c44298fc1c14` é a impressão de um texto vazio**: o segredo não
está lá.

#### 8. Preencher o app.env, ainda desligado

**No GPS**, com `sudo -e /etc/processoseletivo/app.env`. Se as linhas já vieram do modelo da §10.2, só
confira:

```
INTEGRACAO_IFES_ADS=false
INTEGRACAO_IFES_ADS_URL=https://<ifes-ads>/api/v1/processo-seletivo/eventos/
INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO=/etc/processoseletivo/integracao-ifes-ads.segredo
INTEGRACAO_IFES_ADS_DESDE=
```

- **O `app.env` leva o caminho do arquivo, e nunca o segredo.**
- **A URL termina com barra.** Só `https://`, sem usuário, `?` ou `#`.
- **O `_DESDE` fica vazio por enquanto.** Ele recebe a data do dia em que se liga, no passo 10.

#### 9. Testar a chamada assinada

**No GPS.** Este comando assina uma mensagem **vazia** com o segredo do arquivo e a manda ao endereço
do `app.env`. Não leva dado de ninguém, não grava nada no banco de nenhum dos lados e funciona com a
integração desligada.

```bash
sudo ps-manage shell -v 0 -c '
from pathlib import Path
from django.conf import settings
from processo_seletivo.integracao_ifes_ads.infrastructure.cliente import enviar
segredo = Path(settings.INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO).read_text().strip().encode()
print(enviar(url=settings.INTEGRACAO_IFES_ADS_URL, segredo=segredo, corpo_bruto=b"{}", tempo_limite=5))
'
```

**O resultado certo é este `400`:**

```
Resposta(resultado='recusado', codigo_http=400, codigo_erro='payload_invalido')
```

A assinatura foi aceita, e só a mensagem vazia foi recusada, como deve ser. **Qualquer outra resposta
impede o passo 10**: procure-a na tabela "Quando algo falha", abaixo.

#### 10. Ligar

**No GPS**, com os passos 1 e 9 cumpridos, e fora do horário de pico, por causa do reinício:

```bash
# o marco: a data de hoje, por exemplo 2027-01-04T00:00:00-03:00
sudo sed -i "s/^INTEGRACAO_IFES_ADS_DESDE=.*/INTEGRACAO_IFES_ADS_DESDE=$(date +%FT00:00:00%:z)/" /etc/processoseletivo/app.env
# a chave
sudo sed -i 's/^INTEGRACAO_IFES_ADS=.*/INTEGRACAO_IFES_ADS=true/' /etc/processoseletivo/app.env
sudo grep '^INTEGRACAO_IFES_ADS' /etc/processoseletivo/app.env    # as quatro linhas, com a data de hoje; nenhuma é segredo
sudo ps-manage check --deploy                                     # sem recusa
```

**Se o `check` recusar, volte a chave para `false` na mesma hora** e corrija o item que ele nomeou. Com
a chave ligada e um item faltando, a aplicação inteira não sobe no próximo reinício. Sem recusa:

```bash
sudo systemctl restart processoseletivo                           # a página "Diagnóstico do ambiente" passa a mostrá-la ligada
curl -s -H 'Host: <DOMINIO>' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8000/readiness   # "status":"ready"
sudo systemctl enable --now ps-ifes-ads.timer                     # sem efeito se já estava ligado (§21.4)
```

O envio começa em até um minuto, sozinho. **O marco se grava uma vez, na primeira vez que se liga.** Para
religar depois de uma pausa, mude só a chave: com uma data nova, o que aconteceu durante a pausa ficaria
de fora.

#### 11. Confirmar a entrega

**No GPS:**

```bash
journalctl -u ps-ifes-ads -n 5 --no-pager                         # "… evento(s) descoberto(s); … tentativa(s): aceito …"
sudo ps-manage situacao_dos_eventos_ao_ifes_ads                   # "ligada."; falhas definitivas: nenhuma
```

**No ifes-ads**, em *Relatórios → Conversões por edital*, os Editais publicados aparecem em poucos
minutos. Se já houver muitos atos desde o marco, a fila leva mais: são até 200 envios por minuto.
Sem Edital publicado ainda, "0 evento(s) descoberto(s)" é o certo, e a confirmação fica para a primeira
publicação.

#### Quando algo falha

O que aparece está na saída do passo 9 ou na `situacao_dos_eventos_ao_ifes_ads`.

| O que aparece | Causa | O que fazer |
|---|---|---|
| `401` `assinatura_invalida` | os segredos são diferentes, ou o Apache não foi reiniciado | passos 6 e 7 |
| `401` `horario_fora_da_janela` | relógio fora de sincronia num dos servidores | passo 3. Os eventos seguem sozinhos depois do acerto |
| `503` `integracao_desligada` | o ifes-ads está sem o segredo, ou com um de menos de 32 bytes | passo 6 |
| `403` `resposta_fora_do_contrato` | o Apache barrou o IP desta VM | passo 3 |
| `301`, `302` ou `404` `resposta_fora_do_contrato` | endereço errado, ou sem a barra do fim | passo 8 |
| `URLError:gaierror` | o nome do ifes-ads não resolve nesta VM | `getent hosts <ifes-ads>` |
| `URLError:ConnectionRefusedError`, `URLError:TimeoutError` ou `TimeoutError` | firewall, ou o ifes-ads fora do ar | `nc -vz -w 5 <ifes-ads> 443` |
| `URLError:SSLCertVerificationError` | certificado vencido, sem a cadeia ou de uma CA que esta VM não conhece | `openssl s_client -connect <ifes-ads>:443 -servername <ifes-ads>`. Corrija o certificado: a verificação não se desliga |
| `400` `payload_invalido` **num evento de verdade** (no passo 9 é o esperado) | os dois sistemas divergem no formato | abra defeito com o `id_evento`; não libere antes da correção |
| `expirado` | 7 dias tentando sem conseguir | resolva a causa e libere |

**Liberar.** Os eventos `recusado`, `nao_montado` e `expirado` não voltam sozinhos. Resolvida a causa,
um comando para cada tipo que a situação listar em `em_falha_definitiva`:

```bash
sudo ps-manage liberar_eventos_ao_ifes_ads --tipo <tipo> --motivo "<a causa corrigida>" --por "<seu login>"
```

O ifes-ads reconhece a repetição, e liberar a mais não duplica nada.

#### Desligar

**Sempre pelo GPS**: troque a chave para `false` no `app.env`, rode o `check --deploy` e reinicie a
aplicação, como no passo 10. **Não mexa no marco**: com ele igual, o que acontecer na pausa segue quando
a integração for religada. Tirar o segredo do
ifes-ads também interrompe, mas o GPS fica tentando, alerta e desiste de cada evento em 7 dias.

#### Trocar o segredo

Na saída de quem tinha acesso ao cofre, ou no prazo da política de senhas. Nada para no caminho,
porque durante a troca o ifes-ads aceita os dois.

1. **No GPS**, gere o novo **num arquivo à parte** e leve-o ao cofre, com os cuidados do passo 5:
   ```bash
   sudo sh -c 'f=/etc/processoseletivo/integracao-ifes-ads.segredo.novo
     install -m 0400 -o processoseletivo -g processoseletivo /dev/null "$f"
     openssl rand -hex 32 > "$f" && echo "segredo novo gravado"'
   sudo cat /etc/processoseletivo/integracao-ifes-ads.segredo.novo     # → COFRE
   clear
   ```
2. **No ifes-ads**, no `.env`, o valor atual passa para
   `INTEGRACAO_PROCESSO_SELETIVO_HMAC_SEGREDO_ANTERIOR=`, e o novo entra em
   `INTEGRACAO_PROCESSO_SELETIVO_HMAC_SEGREDO=`. Reinicie o Apache.
3. **No GPS**, ponha o novo no lugar, sem reiniciar nada, e repita os passos 7 e 9:
   ```bash
   sudo mv /etc/processoseletivo/integracao-ifes-ads.segredo.novo /etc/processoseletivo/integracao-ifes-ads.segredo
   ```
4. **No ifes-ads**, com o passo 9 dando `payload_invalido`, apague a linha do `_ANTERIOR` e reinicie o
   Apache. Apague o valor antigo do cofre.

**Se o segredo vazou**, não há convivência dos dois: desligue o GPS, gere o novo, grave-o no ifes-ads
**sem** o `_ANTERIOR`, reinicie o Apache, ponha o novo no lugar no GPS, repita os passos 7 e 9 e
religue. E siga a §24, "Suspeita de acesso indevido".

---

## 22. Atualização

### 22.1 Antes

- O commit está na `main`, com o workflow *Backend* verde.
- **Não é período crítico**: último dia de inscrições, prazo recursal no fim, publicação de
  resultado agendada. Atualização entra fora desses momentos.
- O backup do dia terminou (`cat /var/backups/processoseletivo/ultimo-sucesso`).
- Snapshot da VM no hipervisor, se disponível.

### 22.2 Construir e conferir, sem tocar o que está no ar

```bash
cat /opt/processoseletivo/current/REVISION                          # versão atual
R=$(sudo ps-construir <SHA> | tail -1)
sudo ps-manage --release "$R" check --deploy                          # sem ERRORS
sudo ps-manage --release "$R" --migracao migrate --plan               # quais migrations entram
```

Leia as notas do PR ou da release. **Variável nova exigida** por `production.py` aparece aqui, no
`check --deploy`, como `ImproperlyConfigured`: acrescente-a ao `app.env` antes de seguir.

### 22.3a Sem migrations — segundos de indisponibilidade

Sem migration o `ps-migrar` não roda, e com ele não rodaria a semente das Unidades. Numa instalação
existente ela não grava nada — desde a `110` uma unidade nova entra pela tela, e não pelo arquivo —,
mas continua aqui para garantir os modelos iniciais de aviso.

```bash
sudo ps-manage --release "$R" semear_unidades   # "Unidades: registro com N unidades; a semente não se aplica."
sudo ps-ativar "$R"          # ativada: …; o nginx mostra "indisponível" nos ~2–5 s do restart
```

### 22.3b Com migrations — janela de manutenção

Migration com o sistema recebendo escrita disputa lock com as requisições, e o código antigo pode
não entender o esquema novo. A janela fecha as duas coisas.

```bash
sudo touch /etc/nginx/processoseletivo.manutencao          # nginx passa a devolver 503 (manutenção); sem reload
sudo systemctl stop processoseletivo
sudo sh -c 'umask 077; runuser -u postgres -- pg_dump -Fc processo_seletivo > /var/backups/processoseletivo/banco/pre-deploy-$(date +%Y%m%d-%H%M%S).dump'
sudo ps-migrar "$R"                                        # "N de N" na segunda passada
sudo ps-ativar "$R"                                        # readiness pelo loopback, com o nginx ainda em manutenção
# smoke test pelo loopback, antes de reabrir:
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: <DOMINIO>' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8000/selecoes/   # 200
sudo rm /etc/nginx/processoseletivo.manutencao             # reabre
```

**Se algo falhar antes do `rm`**, a janela continua fechada e ninguém escreveu nada: vá para a
§23.2.

### 22.4 Depois

```bash
tail -1 /var/lib/processoseletivo/implantacoes.log         # a linha "ativada" com o SHA novo
sudo ps-manage diagnosticar_ambiente --completo            # a versão do cabeçalho é o SHA novo; o veredito, o de antes
systemctl list-timers 'ps-*'                               # unidade nova da release? ligue-a (§8.3)
# §17.1 completo, e a §17.2 itens 1–3
journalctl -u processoseletivo --since "15 min ago" -p warning --no-pager
# Limpeza: manter as 5 releases mais recentes. Nunca apague a ativa nem a imediatamente anterior.
ls -1dt /opt/processoseletivo/releases/* | tail -n +6
#   confira a lista e então:  ls -1dt /opt/processoseletivo/releases/* | tail -n +6 | sudo xargs rm -rf
```

Apagar releases antigas remove código reconstruível, e não dado. Os dumps `pre-deploy-*` saem sozinhos
em 7 dias.

---

## 23. Rollback

**Rollback de código e rollback de banco são coisas diferentes.** O primeiro é trocar um symlink. O
segundo é voltar o banco a um instante anterior, e **perde tudo o que foi escrito depois dele**.

### 23.1 Só código — nenhuma migration aplicada

```bash
cat /var/lib/processoseletivo/implantacoes.log | tail -5            # a coluna "anterior="
sudo ps-ativar /opt/processoseletivo/releases/<release-anterior>
```

O `ps-ativar` reinstala os scripts e as unidades **da release a que se volta** (§8.3). **Se ela foi
construída antes da `222`**, não traz a pasta `implantacao/`: o `ps-ativar` avisa, e os scripts e as
unidades continuam os da release nova. A limpeza e a verificação local passam então a chamar
comandos que o código antigo não tem, e as duas alertam: a limpeza, uma vez por dia, e o
`ps-verificar`, a cada 5 minutos, pelo diagnóstico que não existe. Pare o `ps-limpeza.timer`
(`sudo systemctl stop ps-limpeza.timer`) enquanto durar o rollback. O alerta do `ps-verificar` é o
custo de voltar para antes da `222`, e mais uma razão para corrigir para frente (§23.3).

### 23.2 Código e banco — migration aplicada, janela ainda fechada

Nada foi escrito depois do dump `pre-deploy` (§22.3b), então voltar a ele não perde dado.

```bash
A=/opt/processoseletivo/releases/<release-anterior>
sudo systemctl stop processoseletivo
sudo -u postgres psql -c "ALTER DATABASE processo_seletivo RENAME TO processo_seletivo_falho_$(date +%Y%m%d%H%M)"
sudo -u postgres createdb --encoding=UTF8 --locale=pt_BR.UTF-8 --template=template0 processo_seletivo
sudo -u postgres psql -c 'REVOKE CONNECT ON DATABASE processo_seletivo FROM PUBLIC;'
sudo ps-migrar --so-provisionar "$A"
sudo sh -c "runuser -u postgres -- pg_restore --exit-on-error --single-transaction -d processo_seletivo \
  < /var/backups/processoseletivo/banco/pre-deploy-<carimbo>.dump"
sudo ps-migrar --so-provisionar "$A"                          # "97 de 97" (ou o M da release anterior)
sudo ps-manage --release "$A" migrate --check; echo $?        # 0
sudo ps-ativar "$A"
sudo rm /etc/nginx/processoseletivo.manutencao
```

O banco falho é **renomeado, e não apagado**: é a evidência para entender o que deu errado. Apague-o
só depois, deliberadamente.

### 23.3 Depois de reabrir — há dado novo

Se o sistema já recebeu escrita depois da migration — inscrições, atos, auditoria —, voltar ao dump
**apaga essas escritas**, inclusive registros de auditoria. Nesta ordem de preferência:

1. **Corrigir para frente:** uma release nova com a correção, pela §22.
2. Se o defeito é só de código e a versão anterior é compatível com o esquema novo, o que é raro e
   precisa ser **confirmado com quem desenvolveu**: §23.1.
3. Voltar ao dump só com decisão institucional registrada, sabendo o que se perde.

**Não reverta migrations com `migrate <app> <anterior>`.** Das migrations do projeto, 33 têm
`RunPython`, e várias criam gatilhos de imutabilidade. Reverter pode apagar coluna com dado, falhar
no meio contra uma tabela append-only, ou desligar uma garantia sem aviso. "Nada é excluído" vale
também aqui.

---

## 24. Runbook de incidentes

Para cada caso: o que verificar, onde está o log, os comandos, e o que **não** fazer por impulso.

**Aplicação fora do ar** (o site não abre)

- Verificar: `systemctl status processoseletivo nginx postgresql@18-main --no-pager`.
- Log: `journalctl -u processoseletivo -n 100 --no-pager` e `/var/log/nginx/processoseletivo.error.log`.
- Causa comum: `ImproperlyConfigured: <VAR>` no journal. Uma variável foi removida ou alterada.
  Corrija o `app.env` e rode `sudo systemctl restart processoseletivo`.
- Não fazer: ligar `DEBUG`, apontar para `config.settings.development` ou ligar o seletor "para
  ver o erro". É exatamente o que as barreiras existem para impedir.

**HTTP 502 ou 504**

- 502 é o gunicorn sem responder; 504 é uma requisição que passou de 130 s.
- `journalctl -u processoseletivo --since "30 min ago" | grep -E 'WORKER TIMEOUT|Booting worker|Exception'`
- Timeouts em série costumam ser SMTP lento (I-4) ou uma operação pesada. Confira o SMTP (§10.4, passo 4) e
  `ps -o pid,etime,rss,cmd -C gunicorn`.
- Não fazer: aumentar os workers sem olhar a memória (`free -m`). Um OOM derruba o PostgreSQL junto.

**HTTP 503**

- Página de **manutenção**: o arquivo `/etc/nginx/processoseletivo.manutencao` existe. Esquecido
  depois de um deploy?
- 503 no `/readiness`: `curl -s -H 'Host: <DOMINIO>' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8000/readiness`.
  `"migrations": false` é migration pendente (uma release ativada sem `ps-migrar`); `"database": false`
  é o caso seguinte; `"files": false` é o volume dos documentos fora do ar ou só leitura: confira com
  `findmnt /var/lib/processoseletivo` e `sudo dmesg | tail`. Não crie o diretório à mão: isso esconderia
  o problema.

**Banco indisponível**

- `systemctl status postgresql@18-main`, `pg_lsclusters`,
  `tail -100 /var/log/postgresql/postgresql-18-main.log`.
- Disco cheio é a causa mais comum (caso seguinte). Depois, `max_connections`: confira com
  `sudo -u postgres psql -c 'select count(*) from pg_stat_activity'`.
- Não fazer: `pg_resetwal`, apagar arquivos de `pg_wal`, ou `DROP` de qualquer coisa. Restaure pela
  §19 se o cluster não voltar.

**Disco cheio**

- `df -h`, e depois
  `sudo du -xh --max-depth=2 /var | sort -h | tail -15`.
- Candidatos legítimos a limpeza:
  - `journalctl --vacuum-size=1G`;
  - dumps locais antigos, em `/var/backups/processoseletivo/banco`, desde que o restic os tenha;
  - releases antigas (§22.4).
- Não fazer: apagar nada em `/var/lib/processoseletivo/arquivos` nem em `/var/lib/postgresql`.
  Cresça o volume.

**Certificado expirando ou expirado**

- `sudo certbot certificates` e `sudo certbot renew --dry-run`.
- Falhas comuns: a porta 80 bloqueada no firewall institucional, DNS alterado, CAA novo.
- `journalctl -u certbot -n 50`. Com o certificado institucional: §13.5.
- Não fazer: desligar o HSTS "para os usuários conseguirem entrar". O navegador já guardou a
  exigência por um ano: resolva o certificado.

**Timer ou "worker" parado.** Não há worker de fila (§2); os jobs são timers.

- `systemctl list-timers 'ps-*'` e `systemctl --failed`.
- `journalctl -u ps-backup -n 50`. Um backup falhando é o mais grave: o RPO cresce a cada dia.

**Erro após deploy**

- `tail -3 /var/lib/processoseletivo/implantacoes.log`.
- `journalctl -u processoseletivo --since "<hora do deploy>"`.
- Decida entre a §23.1, a §23.2 e a §23.3 conforme houve migration e se a janela já reabriu.

**E-mail não sendo enviado** (candidato diz que o código não chega)

- `journalctl -u processoseletivo --since today -o cat | grep -c 'Falha ao enviar'`.
- `sudo ps-manage sendtestemail <CAIXA_DE_TESTE>`.
- Se o envio funciona, peça ao candidato para olhar o spam e confira SPF/DKIM do remetente.
- Os limites do próprio sistema também parecem "não chegou": 60 s entre pedidos, 5 por hora por
  endereço, 30 por hora por origem. A mensagem é neutra de propósito.
- Não fazer: mudar para o backend de console "para ler o código no log". `production.py` recusa,
  e seria entregar a autenticação de qualquer candidato a quem lê log.

**Upload falhando**

- 413 no navegador ou no log do nginx: passou do `client_max_body_size` (§14).
- Recusa pela aplicação: só PDF, até 10 MiB, e arquivo vazio é recusado. A mensagem aparece na tela.
- 500 com `PermissionError` no journal: donos de `/var/lib/processoseletivo/arquivos` (§6.1). Um
  restore com `rsync` sem `chown` é a causa típica.
- `OSError: [Errno 28]`: disco cheio.
- Não fazer: `chmod 777` no diretório de documentos.

**Suspeita de acesso indevido**

- Preserve antes de investigar:
  - `sudo cp /var/log/nginx/processoseletivo.access.log* /root/incidente-$(date +%F)/`;
  - `journalctl --since … > …`.
- A trilha de auditoria é imutável: consulte-a (§20.3).
- Acione o CSIRT e o encarregado de dados da instituição. Incidente com dado pessoal tem
  comunicação obrigatória à ANPD e aos titulares, conforme o caso.

---

## 25. Checklist de segurança e LGPD

### 25.1 Auditoria da VM — comandos e resultado esperado

| Item | Comando | Esperado |
|---|---|---|
| Portas expostas | `sudo ss -tulpn` | públicas só `:22`, `:80`, `:443`; `5432` e `8000` só em `127.0.0.1`/`::1` |
| Firewall | `sudo ufw status verbose` | deny por padrão; 22 só da rede administrativa |
| Varredura externa | `nmap -Pn -p- <IP_DO_SERVIDOR>`, de fora | 80 e 443 |
| Processos como root | `ps -eo user,comm \| sort -u \| grep -v '^root'` e revise os de root | gunicorn como `processoseletivo`; workers do nginx como `www-data`; PostgreSQL como `postgres` |
| Segredos | `sudo stat -c '%a %U %n' /etc/processoseletivo/*.env /etc/processoseletivo/restic.senha` | `600 root` |
| Segredo no Git | `git -C /opt/processoseletivo/repo.git log --all -p -S 'DJANGO_SECRET_KEY=' --oneline \| grep -v change-me \| head` | nada além do `.env.example` |
| Segredo no histórico | `sudo grep -hE 'SECRET_KEY=\|PASSWORD=' /root/.bash_history ~<ADMIN>/.bash_history` | nada |
| Diretórios graváveis pela aplicação | `sudo -u processoseletivo find / -writable -type d 2>/dev/null \| grep -vE '^/(proc\|sys\|dev\|run\|tmp\|var/tmp)'` | só `/var/lib/processoseletivo/arquivos` (e, fora do serviço, o que o SO dá a todo usuário) |
| Código só leitura | `sudo find /opt/processoseletivo -perm -o+w` | vazio |
| SSH | `sudo sshd -T \| grep -Ei 'permitroot\|passwordauth\|allowgroups'` | `no`, `no`, `acesso-ssh` |
| TLS | SSL Labs, ou `openssl s_client` (§14) | TLS 1.2 e 1.3 apenas; nota A |
| Banco | `sudo -u postgres psql -c 'show listen_addresses'`; `select … from pg_hba_file_rules` | `localhost`; só as 3 regras da §9 |
| Papéis do banco | §11.2 | nenhum superusuário; runtime sem `DELETE` na auditoria |
| Cabeçalhos | `curl -sI https://<DOMINIO>/selecoes/` | HSTS, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy: same-origin`, COOP |
| Cookies | DevTools, depois de entrar no portal | `sessionid` e `csrftoken` com `Secure`, `HttpOnly`, `SameSite=Lax` (`production.py:342-347`) |
| CSRF | §17.2, item 4; `Origin` forjado → 403 (ensaiado) | — |
| CORS | `curl -sI -H 'Origin: https://evil.example' https://<DOMINIO>/api/v1/public/editais/…` | nenhum `Access-Control-Allow-Origin` |
| Documentos privados | §15.3 | sem URL; `www-data` não lê |
| Exportação à formalização | §15.4 | limite medido na VM; verificação, montagem e transferência em separado |
| `/metrics` e `/readiness` | §14 | 403 de fora |
| Dependências | numa estação ou no CI: `cd backend && uv export --locked --no-dev --format requirements-txt > /tmp/req.txt && uvx pip-audit -r /tmp/req.txt` | nenhuma vulnerabilidade sem tratamento |
| Pacotes do SO | `apt list --upgradable`; `pro security-status` | sem atualização de segurança pendente há mais de uma semana |
| Backup | `restic snapshots`; o `restauracoes.log` | snapshot de hoje; restauração testada há menos de 3 meses |
| Dado pessoal em log | `sudo grep -cE '[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}' /var/log/nginx/processoseletivo.access.log` | 0 (CPF não trafega em URL) |
| Porta do correio (I-4) | Pergunte ao setor de correio: **o servidor aceita STARTTLS na 587?** Confirme com o passo 4 da §10.4 e com o `openssl s_client` da tabela de lá | sim. Se só aceitar a 465, o correio não funciona — o código não tem `EMAIL_USE_SSL` (I-4) —, e o candidato fica sem como entrar |
| Avisos aos candidatos (066) | `sudo grep AVISOS_AOS_CANDIDATOS /etc/processoseletivo/*.env` | ausente ou `true` (o padrão, desde 15/11); `false` só enquanto o correio não estiver pronto (§16.4) |
| Eventos ao ifes-ads (210) | `sudo grep INTEGRACAO_IFES_ADS= /etc/processoseletivo/*.env`; `sudo stat -c '%a %U' /etc/processoseletivo/integracao-ifes-ads.segredo` | ausente ou `false` até o encarregado de dados e a política de privacidade; ligada, segredo `400 processoseletivo`, e a impressão digital igual à do ifes-ads (§21.5, passo 7) |

### 25.2 LGPD — implicações operacionais

Não é parecer jurídico. É o que a operação precisa garantir, ou decidir com o encarregado de dados.

| Tema | Situação constatada | O que a operação faz |
|---|---|---|
| **Acesso aos documentos** | Autorizado por titularidade ou por permissão com escopo; o acesso da equipe é auditado (§15.2) | Conceder papel é ato de gestão: revise os papéis a cada Processo. O banco e a raiz de arquivos só são acessíveis a administradores da VM, que devem ser poucos e nominais (§6.1) |
| **Arquivos temporários** | Uploads e cópias acima de ~2 MB passam por `/tmp`; o `openpyxl` escreve a planilha em `/tmp` enquanto a monta | `PrivateTmp=yes` isola e apaga esses arquivos (§12.2). Os buffers do nginx ficam em `/var/lib/nginx`, só para `www-data` |
| **Logs** | A aplicação não registra CPF, e-mail nem código (`identidade/application/mensagem.py:113-123`). Um traceback de SMTP pode conter o destinatário. O nginx registra IP e caminho. O PostgreSQL pode registrar valores em erro de constraint | `log_parameter_max_length = 0` (§9). Retenção definida (§20.2). Acesso aos logs só para administradores |
| **Nunca em log** | senha (não existe), código de acesso (só hash), token (a API não tem) | não ligue `DEBUG`, o backend de e-mail de console, nem `log_statement = 'all'` no PostgreSQL |
| **Backups** | Cifrados (restic). O dump local fica em claro, 0600, por 7 dias | a retenção do backup é também retenção de dado pessoal: alinhe à política (B-2). Descarte na produção **não** descarta nos backups até expirarem |
| **Retenção e descarte** | **Não implementados** (B-2). Rascunhos, documentos, desafios com e-mail e sessões crescem sem limite | a limpeza de sessões e desafios é diária (§21.4); para documentos e rascunhos, a política institucional é precondição |
| **Contas administrativas** | a entrada é pela conta do Ifes; papel e suspensão são da gestão, com motivo e trilha | contas nominais, com o menor papel necessário, revogadas no fim do Processo |
| **Exportação de matrículas** | o `.xlsx` não é guardado; a geração é registrada | o arquivo baixado sai do controle do sistema: o destino (Registro Acadêmico) precisa de canal e guarda próprios |
| **Envio ao ifes-ads** (`210`) | desligado por padrão. Ligado, a inscrição enviada leva o CPF e os e-mails do candidato, por HTTPS e com assinatura; o GPS não os grava no registro do envio | só se liga com a resposta do encarregado e a menção na política de privacidade (§21.5, passo 1) |
| **Cópias para outros ambientes** | não existe anonimização | nunca copie produção para desenvolvimento ou homologação (§10.3) |
| **Incidente** | — | §24, "Suspeita de acesso indevido": preservar, acionar CSIRT e encarregado |

---

## 26. Gaps encontrados no projeto

A classificação segue a regra do pedido: **BLOQUEADOR** não deveria entrar em produção antes da
correção; **IMPORTANTE** entra com risco conhecido; **MELHORIA** fica para depois. Cada item traz a
evidência. Nenhum foi corrigido neste documento: governança é do usuário.

### BLOQUEADOR

**B-1 — A entrada pelo LDAP não está autorizada em produção.** *O código foi resolvido pela `186`.*

- Evidência: `production.py:306-442` exige o provedor LDAP e recusa subir sem ele; a validação guiada foi
  aceita em homologação em 14/12/2026 (`specs/186-autenticacao-ldap-institucional/validacao-guiada.md`),
  e registra que a implantação pede nova autorização.
- Efeito: sem a autorização e os dados do diretório — endpoints, CA, base e conta técnica —, a
  aplicação não sobe em produção.
- Correção: a autorização institucional e a configuração da §10.

**B-2 — Não há política de retenção e descarte.**

- Evidência:
  - o README, § "Antes de receber dado pessoal real", a lista como precondição;
  - não há comando de expurgo de dado pessoal (os comandos são `provisionar_papeis`, `semear_unidades`, `despachar_avisos`, `seed_demo`,
    `avaliar_assistente`, `verificar_servico_de_inferencia` e `excluir_registros_do_piloto` — e o
    último só alcança as trocas do piloto do assistente, da `071`, e não o dado do candidato);
  - `DesafioDeAcesso.email_canonico` guarda qualquer endereço digitado (`identidade/models.py`).
- Efeito: dado pessoal acumulado sem prazo, na produção e nos backups.
- Correção: decisão institucional e, depois dela, rotina no código.

### IMPORTANTE

**I-1 — Não há classe de autenticação institucional para a API admin.**

- Evidência: `production.py:298-328`; a única subclasse de `BaseAuthentication` é o adaptador de
  desenvolvimento (`seguranca/api/authentication.py`).
- Paliativo: `RemoteUserAuthentication`, que passa na barreira e **não autentica ninguém**. A API
  admin e o `/metrics` ficam fechados (ensaiado: 403).

**I-2 — O servidor WSGI está nas dependências.** *Resolvido pela `225`: o gunicorn é o grupo
opcional `producao` do `pyproject.toml`, travado com hash no `uv.lock`, e o `ps-construir` instala por
ele (§8.3). O Dockerfile, que é de desenvolvimento, continua no `runserver`.*

**I-3 — Não há `STATIC_ROOT`.**

- Evidência: `base.py:191-195`; o `collectstatic` falha (ensaiado).
- Paliativo: `alias` do nginx para os diretórios `static/` da release (§14).
- Correção: `STATIC_ROOT` e `collectstatic`, idealmente com nomes versionados (`ManifestStaticFilesStorage`).
- Desde a `089`, as duas folhas de estilo levam a versão no endereço (`?v=` com o resumo do conteúdo,
  `shared/estaticos.py`), sem coleta: a lacuna continua, mas o CSS não depende de fechá-la.

**I-4 — Não há `EMAIL_TIMEOUT` nem `EMAIL_USE_SSL`.** *O timeout foi resolvido pela 066
(`EMAIL_TIMEOUT`, padrão 20 s); falta o `EMAIL_USE_SSL`.*

- Evidência: `base.py:255-266`.
- Efeito: um SMTP lento prendia o worker até 120 s, e a porta 465 continua inutilizável.
- Correção: o `EMAIL_TIMEOUT` já está no `base.py`; falta o `EMAIL_USE_SSL`.

**I-5 — Sessões e desafios sem limpeza.**

- Evidência: não há `SESSION_*` nem agendamento de `clearsessions`; `limpar_terminais`
  (`identidade/application/desafio.py:369`) só é chamada por teste.
- Paliativo: timer diário (§21.4).
- Relacionado: a sessão vale 2 semanas, e o "Sair" do portal remove a chave da sessão sem descartar a
  sessão (`portal/identidade.py:123-124`). Correção: `SESSION_COOKIE_AGE` explícito, e `flush()` no
  logout.

**I-6 — HSTS com subdomínios e preload ligados por padrão.**

- Evidência: `production.py:338-340`; o `.env.example` também traz `true`.
- Paliativo: `false` no `app.env` (§13.4).

**I-7 — Lacunas na trilha de auditoria.**

- Não são auditados: a entrada do candidato por código (`identidade/application/desafio.py`) e o
  download do próprio documento (`portal/views.py:2511-2524`).
- Os eventos de credencial são gravados com escopo vazio e ficam invisíveis na consulta
  (`identidade/application/credenciais.py`).
- A exportação de matrículas fica fora de `RegistroAuditoria` (`matriculas/models.py`).

**I-8 — SLO de carga não medido.**

- Evidência: RC-96; `backend/scripts/carga_publica.py` existe e nunca rodou contra ambiente
  implantado.
- Ação: medir em homologação (§4).

**I-9 — `DJANGO_SECRET_KEY` é segredo persistente.**

- Evidência: `inscricoes/domain/autenticidade.py:17,61`.
- Efeito: rotacionar a chave, por rotina ou após incidente, invalida os comprovantes emitidos.
- Tratamento operacional: cofre (§10). Correção de projeto: chave própria para esse HMAC, separada
  da do Django.

**I-10 — O e-mail é o único fator do candidato** (RC-93). SMTP fora do ar significa candidato sem
acesso, sem alternativa. Ação: SMTP institucional com redundância e monitorado.

### MELHORIA

- **M-1 — Não há Content-Security-Policy.** *Resolvido para a gestão em 18/10/2026 (`091`): a política
  sai da aplicação, em recusa sob `/gestao/` e em observação (`Report-Only`) no portal, que ainda tinha
  a folha no documento. Resolvido para o portal no mesmo dia (`092`): a folha dele virou arquivo, e a
  política vale em recusa em toda resposta HTML.* O texto de antes: teste em modo *Report-Only* antes de aplicar: há `<style>`
  inline e htmx.
- **M-2 — Não há `500.html` institucional.** *Resolvido pela `225`: `shared/templates/500.html`, sem
  banco nem sessão, e o `ps-verificar` alerta as respostas 5xx (§21.3).*
- **M-3 — Arquivos gravados com `0644`.** *Resolvido pela `225`: os arquivos dos candidatos nascem
  0640, em pastas 0750, sob a raiz 0700.*
- **M-4 — Arquivo órfão possível** se a gravação cair antes do commit (`inscricoes/application/rascunho.py:467-521`).
  Desde a `225`, o `inventariar_arquivos` o lista (§19.4); quem decide o que fazer é uma pessoa.
- **M-5 — Nome de anexo de rascunho em cabeçalho, via f-string sem escape** (`interface/views.py:1664`).
  Só a equipe alcança, e o Django recusa quebra de linha em cabeçalho.
- **M-6 — Não há antivírus nos uploads.** Mitigado por: só PDF por *magic bytes*, servido como
  `application/pdf`, nunca executado no servidor.
- **M-7 — Métricas em memória, por worker.** Zeram no restart.
- **M-8 — `DJANGO_DEBUG` no `.env.example` não é lido por código nenhum.** *Resolvido em 14/10/2026:
  a linha saiu do `.env.example`.*
- **M-9 — Não há tags de release no repositório.** Implanta-se por SHA.
- **M-10 — Não há ferramenta de anonimização** para gerar base de homologação a partir de
  produção.

---

## 27. Possíveis evoluções futuras

Nenhuma é requisito inicial. Cada uma tem um gatilho objetivo.

| Evolução | Quando se justifica |
|---|---|
| Restringir `/gestao/` e `/api/v1/admin/` à rede institucional ou VPN, no nginx | quando a comissão trabalhar da rede institucional |
| PITR, com arquivamento de WAL (pgBackRest ou `archive_command`) | se um RPO de 4 h no período de inscrições for insuficiente |
| PostgreSQL em VM própria | quando a medição de carga (I-8) mostrar disputa de CPU ou memória |
| Segunda VM de aplicação e balanceador | quando indisponibilidade de minutos no último dia de inscrições for inaceitável e medida como risco |
| Armazenamento de objetos para documentos | quando o volume de documentos não couber com folga num volume da VM |
| Antivírus (ClamAV) nos uploads | se a política institucional exigir, ou se os documentos passarem a ser abertos fora do navegador |
| Egress restrito no firewall (SMTP, DNS, NTP, apt, PyPI e GitHub no deploy, Caixa, backup) | se a instituição exigir contenção de exfiltração |
| Logs centralizados (SIEM institucional) | se a instituição já tiver um: envie journald e nginx |
| Métricas (Prometheus e afins) | depois de M-7 e com equipe para operar |

---

## 28. Auditoria cruzada

O tutorial foi confrontado com o repositório, pergunta a pergunta.

1. **Todos os serviços necessários foram contemplados?** Sim. PostgreSQL, a aplicação (gunicorn),
   o proxy e o SMTP, externo, são tudo o que o código usa (§2). As tarefas periódicas que o projeto
   pede e não agenda, como a limpeza de sessões e desafios, viraram timers (§21.4).
2. **Algum serviço mencionado não existe?** Não. Não há Redis, fila, Celery nem worker. O nginx, o
   gunicorn, o restic e os timers são **recomendações**, marcadas como tal. Os scripts e as
   unidades dos timers estão no repositório, em `implantacao/`, desde a `222`; a configuração do
   nginx e a do gunicorn, não.
3. **Todas as variáveis obrigatórias foram configuradas?** Sim. As barreiras de
   `production.py` estão cobertas pela §10. O ensaio de 29/09 subiu com o conjunto daquela data, anterior
   ao LDAP. A
   `DJANGO_TRUST_PROXY_SSL_HEADER`, que o código não exige mas a topologia sim, está marcada.
4. **Os diretórios persistentes estão protegidos e em backup?** Documentos (0700, restic), banco
   (`pg_dump`, restic), histórico de implantação (restic). Os segredos estão protegidos (0600) e
   **deliberadamente** fora do backup, no cofre.
5. **Algum dado seria perdido se a VM fosse destruída hoje?** Só o escrito depois do último backup
   (RPO de 24 h, ou de 4 h em período crítico) e os logs locais. E **tudo**, se a
   `DJANGO_SECRET_KEY` ou a senha do restic não estiverem no cofre: a §10 e a §18.3 mandam copiá-las
   no momento em que são geradas.
6. **Alguma porta desnecessária exposta?** Não. 5432 e 8000 só em loopback (verificado na §6.3), e
   o SSH restrito por origem.
7. **Algum processo roda como root sem necessidade?** O master do nginx, por projeto, para abrir as
   portas 80 e 443. Os scripts `ps-*` rodam como root só para ler os `.env` 0600, e trocam de
   usuário (`setpriv`) antes de executar código da aplicação. A aplicação nunca roda como root.
8. **Algum segredo pode parar no Git ou no histórico?** O `.gitignore` e o `.dockerignore` excluem
   `.env`, e os segredos nunca estão no diretório do código. A geração usa aspas simples, para que
   nem o histórico do shell nem o `auth.log` do `sudo` vejam o valor (§10.2). As senhas dos papéis
   não aparecem em linha de comando: o `ps-migrar` as passa pelo ambiente.
9. **Documentos dos candidatos podem ser acessados sem autorização?** Pelo servidor web, não: não
   há `location` nem URL, e o `www-data` não lê o diretório. Pela aplicação, as regras são as da
   §15.2. Pela VM, só root e o usuário da aplicação.
10. **O backup cobre banco e arquivos?** Sim, na mesma execução e na ordem que garante um
    superconjunto (§18.1), com conferência por hash na restauração (§19.4).
11. **O restore reconstrói o ambiente?** Sim, desde que exista o cofre (`DJANGO_SECRET_KEY`, restic,
    SMTP) e o repositório (o código pelo SHA). A configuração sem segredo volta do restic, e o
    certificado se reemite.
12. **A atualização tem rollback?** Sim: de código, pelo symlink (§23.1); de banco, pelo dump
    `pre-deploy` com a janela fechada (§23.2). Depois de reaberta a janela, a regra é explícita, e
    não há reversão de migration (§23.3).
13. **Algum ponto obriga a adivinhar o próximo passo?** Três dependem de decisão externa, e estão
    nomeados:
    - a autorização para usar o LDAP em produção (B-1): sem ela, a aplicação não sobe;
    - a política de retenção (B-2);
    - as escolhas do domínio (Let's Encrypt ou certificado institucional, §13.1).

    O resto tem comando e resultado esperado.

**O que não pôde ser ensaiado**, por falta de uma VM Ubuntu nesta sessão: nginx, certbot, ufw,
systemd, timesyncd, restic e os scripts `ps-*` inteiros.

**Os scripts e as unidades estão versionados em `implantacao/` desde a `222` (24/12/2026), e
continuam nunca ensaiados numa VM.** Os oito scripts `ps-*` e as catorze unidades que este documento
trazia foram extraídos dele sem mudança. Este parágrafo registrava que os oito, ainda como blocos de
texto, tinham passado em `bash -n` e no `shellcheck -S warning` sem aviso. Sobre essa base a `222`
mudou cinco coisas, e **nenhuma delas rodou num servidor**:

- o `ps-construir` leva `implantacao/` para a release, e o `ps-ativar` instala os scripts e as
  unidades da release que ativa;
- o `ps-backup` e o `ps-verificar` gravam as evidências que o diagnóstico do ambiente lê, por meio
  de dois scripts novos, o `ps-gravar-evidencia` e o `ps-registrar-restauracao`;
- o `ps-verificar` executa o diagnóstico do ambiente e alerta pelo código de saída;
- a unidade de limpeza passou a um comando, e a da base de CEP deixou de existir na `245`;
- a retenção remota do `ps-backup` se desliga por variável, e não mais apagando linhas do script.

O que se confere a cada mudança é a sintaxe (`bash -n`, na suíte), as referências de um arquivo a
outro, o que os dois scripts novos gravam num diretório temporário, e o `shellcheck -S warning`, no
CI. Isso não substitui o ensaio: é o sexto critério do parecer de 24/12/2026, no Apêndice B. A
configuração do nginx e a do gunicorn continuam só aqui, criadas à mão na VM.

O primeiro deploy numa VM real deve seguir este documento **com os "Como verificar"**, e corrigi-lo
— e à pasta `implantacao/`, no mesmo PR — onde divergir.

---

## Apêndice A — Deploy Cheat Sheet

Para quem já leu o tutorial uma vez. **[admin]**, sempre com `sudo`.

### Primeira implantação

```bash
# VM
sudo apt update && sudo apt full-upgrade -y
sudo timedatectl set-timezone America/Sao_Paulo              # + NTP (§5.2) → timedatectl: synchronized yes
sudo locale-gen pt_BR.UTF-8
# Discos e montagem: §5.5 → findmnt
# Usuário, diretórios, SSH, firewall: §6.1, §6.2 (sshd -t; teste numa 2ª sessão!), §6.3
sudo ufw status verbose
# Pacotes
sudo apt install -y git curl ca-certificates nginx certbot restic dnsutils build-essential libldap2-dev libsasl2-dev && sudo rm -f /etc/nginx/sites-enabled/default
sudo apt install -y postgresql-common && sudo /usr/share/postgresql-common/pgdg/apt.postgresql.org.sh && sudo apt install -y postgresql-18
# uv (checksum) + Python: §7.3
sudo env UV_PYTHON_INSTALL_DIR=/opt/processoseletivo/python uv python install 3.13
# Código: deploy key + mirror (§8.2)
sudo git clone --mirror git@github-processoseletivo:<REPOSITORIO>.git /opt/processoseletivo/repo.git
# Scripts ps-* e unidades, de implantacao/ no espelho (§8.3) → ls -l /usr/local/sbin/ps-*
R=$(sudo ps-construir <SHA> | tail -1)
# Banco: conf.d + pg_hba (§9.1)
sudo -u postgres createdb --encoding=UTF8 --locale=pt_BR.UTF-8 --template=template0 processo_seletivo
sudo -u postgres psql -c 'REVOKE CONNECT ON DATABASE processo_seletivo FROM PUBLIC;'
# Segredos: app.env + migracao.env (§10.2) → COFRE · diretório das evidências + evidencias.env (§10.2)
sudo ps-manage --release "$R" check --deploy                 # só W005 e W021
sudo ps-migrar "$R"                                          # 0 de 97 … 97 de 97 · Unidades: 1 semeadas
# Serviço: gunicorn.conf.py + unit (§12)
sudo systemctl daemon-reload && sudo systemctl enable processoseletivo && sudo ps-ativar "$R"
# TLS: nginx provisório (§13.2) → certbot (§13.3) → certbot renew --dry-run
# Proxy completo (§14) → sudo nginx -t && sudo systemctl reload nginx
sudo ps-manage sendtestemail <CAIXA_DE_TESTE>
# Backup (§18) → sudo systemctl start ps-backup.service → restic snapshots
# Monitoramento e limpeza (§21) → systemctl list-timers 'ps-*'
# Integração com o ifes-ads (opcional, nos DOIS servidores): §21.5, na ordem dos 11 passos
# Smoke test (§17.1) · restauração testada em VM descartável (§19) → sudo ps-registrar-restauracao "<resumo>"
sudo ps-manage diagnosticar_ambiente --completo              # veredito "pronto" → monitor externo em /diagnostico (§21.1)
# GO-LIVE (Apêndice B)
```

### Atualização

```bash
cat /opt/processoseletivo/current/REVISION && cat /var/backups/processoseletivo/ultimo-sucesso
R=$(sudo ps-construir <SHA> | tail -1)
sudo ps-manage --release "$R" check --deploy
sudo ps-manage --release "$R" --migracao migrate --plan
# SEM migrations:
sudo ps-manage --release "$R" semear_unidades
sudo ps-ativar "$R"
# COM migrations:
sudo touch /etc/nginx/processoseletivo.manutencao
sudo systemctl stop processoseletivo
sudo sh -c 'umask 077; runuser -u postgres -- pg_dump -Fc processo_seletivo > /var/backups/processoseletivo/banco/pre-deploy-$(date +%Y%m%d-%H%M%S).dump'
sudo ps-migrar "$R"
sudo ps-ativar "$R"
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: <DOMINIO>' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8000/selecoes/   # 200
sudo rm /etc/nginx/processoseletivo.manutencao
# depois: §17.1 · tail -1 /var/lib/processoseletivo/implantacoes.log · sudo ps-manage diagnosticar_ambiente --completo
```

### Rollback

```bash
sudo ps-ativar /opt/processoseletivo/releases/<anterior>                 # só código
# código + banco, com a janela ainda fechada: §23.2 (renomear banco → createdb → provisionar → pg_restore pre-deploy → provisionar → ativar)
```

### Diagnóstico rápido

```bash
systemctl status processoseletivo nginx postgresql@18-main --no-pager
journalctl -u processoseletivo -n 100 --no-pager
curl -s -H 'Host: <DOMINIO>' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8000/readiness
sudo ps-verificar
sudo ps-manage diagnosticar_ambiente                 # o veredito, e o que fazer em cada verificação
tail -50 /var/log/nginx/processoseletivo.error.log
df -h; free -m
```

---

## Apêndice B — GO-LIVE — PROCESSO SELETIVO

```
GO-LIVE — PROCESSO SELETIVO (Cefor/Ifes)              Data: ____/____/______
Responsável: ______________________   Versão (SHA): ____________________________

PRECONDIÇÕES DE PROJETO (sem elas, NÃO há go-live)
[ ] B-1 resolvido: LDAP autorizado em produção; verificar_ldap_institucional sem falha
[ ] B-2 resolvido: política de retenção e descarte aprovada pelo encarregado de dados
[ ] Carga medida em homologação com carga_publica.py (p95 ≤ 2 s) — resultado: ________

CRITÉRIOS DO PARECER DE 24/12/2026 (os sete, cada um com a evidência; sem eles, NÃO há go-live)
[ ] 1. Ensaio completo em homologação com a MESMA release (o SHA acima) — data: ______ por: ________
[ ] 2. Infraestrutura real validada: esta VM, este domínio e certificado, este correio, este
       diretório institucional e este destino de backup — e não os de homologação
[ ] 3. Restauração de backup testada (§19) e registrada com ps-registrar-restauracao
       — data: ______ RTO: ______ min
[ ] 4. Comunicações validadas: código de acesso, aviso ao candidato e alerta da operação
       recebidos em caixas da equipe; o monitor externo alertou num teste combinado
[ ] 5. Limites validados com os setores: de envio (AVISOS_LIMITE_POR_MINUTO contra o teto da
       conta de correio, §16.4) e de exportação (EXPORTACAO_DE_FORMALIZACAO_LIMITE_MB, §15.4)
[ ] 6. Scripts e unidades de implantacao/ ensaiados em ambiente adequado, uma VM como a de
       produção: instalação, ps-construir, ps-migrar, ps-ativar, ps-backup, ps-verificar e
       cada temporizador — VM: ____________ data: ______ divergências corrigidas no manual
[ ] 7. Responsáveis pelas evidências definidos, por setor ou função, e gravados no
       evidencias.env (§10.2): backup e restauração ____________ certificado ____________
       monitoramento ____________ quem assina o ensaio do item 1 ____________
[ ] Saída de `sudo ps-manage diagnosticar_ambiente --completo` ANEXADA a este checklist
       — veredito: ______________ ; a versão impressa na saída confere com o SHA acima
[ ] Mensagem de teste enviada pela página "Diagnóstico do ambiente" (§17.1)
       — aceita em ____/____ ; recebimento informado: ______________
[ ] Ampliação do papel Administrador institucional AUTORIZADA antes do deploy (§17.1)
       — por: ______________ em ____/____ ; pessoas com o papel: ______________

INFRAESTRUTURA
[ ] DNS de <DOMINIO> aponta para <IP_DO_SERVIDOR> (A/AAAA)
[ ] ufw: deny por padrão; 22 só da rede administrativa; 80 e 443 abertas
[ ] nmap externo: só 80 e 443 (e 22 da rede administrativa)
[ ] Limite de requisições do nginx ativo (§14.1): 200 pedidos de uma vez devolvem parte em 429
[ ] SSH: root desligado, senha desligada, AllowGroups acesso-ssh, testado em 2ª sessão
[ ] Relógio: America/Sao_Paulo, NTP sincronizado
[ ] Atualizações de segurança automáticas ativas; nenhum reboot pendente
[ ] Console do hipervisor acessível à equipe
[ ] Volumes da §5.5 montados depois de um reboot; proteção do volume provada (§12.2)

APLICAÇÃO
[ ] Versão registrada: /opt/processoseletivo/current/REVISION = SHA acima, na main, CI verde
[ ] implantacoes.log com a linha "ativada"
[ ] check --deploy sem ERRORS (só W005/W021, se HSTS conservador)
[ ] DEBUG desligado: /nao-existe sem "URLconf"
[ ] Settings de produção: seletor, identidade demo e sorteio demo ausentes
[ ] Migrations aplicadas: migrate --check = 0; readiness = ready
[ ] Provisionamento: "N de N tabelas append-only" na 2ª passada
[ ] Unidades: "Unidades: 1 semeadas." no primeiro ps-migrar ("registro com N unidades" nos seguintes); o Cefor em unidades_unidade
[ ] gunicorn como processoseletivo, em 127.0.0.1:8000; systemd-analyze security revisado
[ ] Estáticos: /static/interface/htmx.min.js = 200; /static/interface/gestao/base.css e /static/shared/tokens.css = 200, text/css
[ ] CSP: /gestao/identificar e /selecoes/ com Content-Security-Policy, nenhum -Report-Only (091, 092)

SEGURANÇA
[ ] HTTPS válido; http → 301 https; SSL Labs A
[ ] certbot renew --dry-run OK (ou lembrete do certificado institucional agendado)
[ ] HSTS decidido (subdomínios/preload) e registrado
[ ] PostgreSQL só em localhost; pg_hba com 3 regras; papéis sem superusuário
[ ] Runtime sem DELETE em auditoria_registroauditoria
[ ] /readiness, /diagnostico e /metrics = 403 de fora
[ ] Documentos: diretório 0700; www-data sem leitura; nenhuma URL pública
[ ] Segredos 0600 root, fora do Git, fora do histórico
[ ] DJANGO_SECRET_KEY, senha do restic e SMTP NO COFRE (conferido por 2ª pessoa)
[ ] pip-audit sem pendência

DADOS
[ ] Backup completo realizado hoje (ultimo-sucesso) e visível em restic snapshots
[ ] Cópia fora da VM confirmada (e append-only, se disponível)
[ ] Restauração testada em VM descartável — data: ______ RTO: ______ min
[ ] Evidências em /var/lib/processoseletivo/evidencias: backup, restauracao, certificado e
    verificacao-externa presentes; o diretório é 750 root:processoseletivo
[ ] ps-conferir-documentos sem AUSENTE/DIVERGENTE na restauração
[ ] Frequência de 4 h agendada para o período de inscrições

FUNCIONAL
[ ] Autoridades do Cefor cadastradas em "Autoridades da unidade", conferidas por quem publica (§11.4)
[ ] Vitrine /selecoes/ abre, com estilos e scripts
[ ] Código de acesso chega em < 1 min (fora do spam) e o login funciona
[ ] Área do candidato abre; "Sair" encerra
[ ] sendtestemail recebido
[ ] Em homologação: Processo → Edital → publicação → inscrição com upload
    → download pela comissão (auditado) → avaliação → resultado → PDF
[ ] Avaliador sem Atribuição recebe 404 no documento
[ ] 502 mostra a página "indisponível"; 503 de manutenção funciona

OPERAÇÃO
[ ] Logs acessíveis: journalctl -u processoseletivo; nginx; postgresql
[ ] Retenção de logs definida com o encarregado: ______ dias
[ ] Monitoramento externo de /health e do certificado, alertando a: ____________
[ ] Monitoramento externo de /diagnostico, apontado DEPOIS de ele responder 200 (§21.1)
[ ] ps-verificar ativo; alerta de teste recebido
[ ] Timers ativos: ps-backup, ps-verificar, ps-diagnostico, ps-limpeza, ps-avisos, ps-ifes-ads, certbot
[ ] Integração com o ifes-ads (opcional; não bloqueia o go-live): ( ) fica desligada, chave em false
    ( ) ligada pela §21.5 — encarregado de dados em ____/____ ; política de privacidade publicada em
    ____/____ ; marco (INTEGRACAO_IFES_ADS_DESDE) com a data do dia em que se ligou: ____/____ ;
    mesmo segredo nos dois servidores e no cofre; passo 9 = payload_invalido; passo 11 conferido
[ ] Procedimento de atualização e de rollback lido pela equipe (§22, §23)
[ ] Runbook (§24) acessível fora da VM
[ ] Canal de atendimento de cada unidade ativa preenchido na tela "Unidades", e atendido por alguém
[ ] Recuperação de acesso (237): provas, representantes, prazo de guarda do requerimento e regra do prazo validados pela instituição; procedimento lido
    (specs/237-recuperacao-de-acesso/procedimento.md); em cada unidade, alguém que registre o pedido e OUTRA pessoa com o papel de Gestor
[ ] Calendário de congelamento: sem deploy no último dia de inscrições nem na publicação

Assinaturas:  Infraestrutura ______________   Sistema ______________   Encarregado de dados ______________
```
