# Implementation Plan: Autenticação institucional por LDAP direto

**Branch**: `feat/186-autenticacao-ldap-institucional` | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

**Security review**: `seguranca_avaliada_no_plano: sim`

**Input**: [spec da feature](spec.md), [estudo pré-SDD](../../doc/estudo-186-autenticacao-ldap-institucional-2026-12-08.md)
e decisões D-001 a D-013 do [research.md](research.md).

## Summary

Acrescentar um provedor próprio sobre `python-ldap` à fronteira institucional já entregue. A conta
de serviço localiza exatamente uma conta e lê os atributos mínimos; outra conexão prova a senha da
pessoa; somente então o `BackendInstitucional` existente resolve ou cria a pessoa e abre a sessão.
Grupos do diretório não participam da autorização.

Homologação mantém, na mesma página, o seletor atual e a entrada LDAP como caminhos independentes.
Produção admite somente o provedor LDAP seguro e rejeita seletor, provedor de teste, backend local,
configuração incompleta e sessão de demonstração. Uma reserva efêmera no PostgreSQL impõe, antes do
LDAP e sob concorrência, limites por resumo do login e por origem confiável.

O desenho preserva sessões, vínculos, revogação, suspensão e auditoria das `106`/`107`. A única
entidade persistente nova é operacional e descartável; nenhuma tabela normativa muda.

## Technical Context

**Language/Version**: Python 3.13; HTML/CSS server-rendered

**Primary Dependencies**: Django 5.2; `python-ldap>=3.4.8,<3.5`; OpenLDAP client libs; psycopg

**Storage**: PostgreSQL 18 para reservas efêmeras e os modelos existentes; segredo técnico e CA em
arquivos montados fora do repositório

**Testing**: pytest/pytest-django contra PostgreSQL; `slapd` descartável para integração TLS;
Playwright/Chromium para a jornada demonstrável

**Target Platform**: servidor Linux; desenvolvimento LDAP por Docker ou WSL; navegador responsivo a
partir de 375 px

**Project Type**: monólito modular Django, páginas same-origin e sessão por cookie

**Performance Goals**: cada submissão falha ou conclui em até 10 segundos por um deadline monotônico
único, inclusive com todos os endpoints indisponíveis; nenhum acesso ao LDAP depois da sessão aberta;
resolução do ator continua no teto de duas consultas das `106`/`107`; limite concorrente nunca
ultrapassa a cota

**Constraints**: TLS e hostname sempre validados; senha nunca persistida; sem fallback; PostgreSQL é
obrigatório para os locks; CSP sem estilo/script inline; produção não consulta rede no boot nem no
readiness; nenhuma credencial real no CI

**Scale/Scope**: volume de entrada administrativa, muito menor que o portal; dois binds e uma busca
por tentativa admitida; janela deslizante por login/origem; endpoints LDAP ordenados sem
repetição do bind da pessoa

## Constitution Check

*Gate aprovado antes da pesquisa e reavaliado depois do desenho.*

| Princípio | Atendimento no desenho | Resultado |
|---|---|---|
| I. Linguagem e identidade estável | Pessoa, Identidade externa, Vínculo e Sessão mantêm os significados das `106`/`107`; o identificador vem de atributo estável e nunca de login/e-mail/DN. | Aprovado |
| II. Integridade normativa | A feature não altera ato normativo nem publicação. Reservas são dados operacionais temporários; vínculos e trilha existentes permanecem íntegros. | Aprovado |
| III. Segurança, proteção de dados e auditoria | Nega por padrão; LDAP só autentica; TLS, menor privilégio, HMAC, redaction, segredo externo e falha fechada; avaliação LGPD e matriz em [seguranca.md](seguranca.md). | Aprovado |
| IV. Regras e concorrência | Estados de entrada e categorias de falha são explícitos; estado é de uso único; advisory locks serializam os dois limites antes do diretório. | Aprovado |
| V. Qualidade, rastreabilidade e simplicidade | Um cliente encapsulado, um provedor e uma tabela efêmera; testes falsos, protocolo local, PostgreSQL e navegador; sem trocar backend nem autorização. | Aprovado |
| VI. Jornada demonstrável | Pela interface, conta LDAP entra sem vínculo, recebe acesso local, opera, perde acesso, é suspensa e sai; homologação também prova o seletor atual. | Aprovado |

Não há violação constitucional nem complexidade excepcional a justificar. A dependência nativa é o
cliente maduro do protocolo escolhido; o custo de build fica contido no empacotamento e no CI.

## Desenho técnico

### 1. Provedor e cliente LDAP

- `seguranca/provedores/ldap_ifes.py` contém `ProvedorLDAPIfes` e um cliente pequeno, sem modelo ou
  autorização.
- O provedor fixo se chama `ifes-ad`, declara modo `credenciais` e devolve somente
  `IdentidadeAutenticada` ou categoria interna controlada.
- A primeira conexão aplica TLS, autentica a conta de serviço e busca exatamente uma conta com
  `sizelimit=2`, pedindo DN, identificador, nome e e-mail.
- A segunda conexão, no mesmo endpoint, aplica a mesma proteção e faz bind com o DN encontrado e a
  senha informada. Não há reconexão/repetição automática depois de iniciar esse bind.
- Cada conexão usa LDAPv3, referências desabilitadas, timeout de rede e operação positivos e
  `unbind` em `finally`.
- A submissão cria um deadline monotônico de 10 segundos. Conexão, TLS, bind técnico, busca,
  failover anterior ao bind da pessoa e bind da pessoa recebem no máximo o tempo ainda restante;
  timeout configurado nunca amplia esse prazo global.
- O filtro usa `filter_format`; login não forma DN. Senha vazia e login inválido param antes do
  cliente.
- O identificador externo é Base64 URL-safe dos bytes do atributo estável; nome e e-mail são
  decodificados estritamente e precisam estar presentes.

### 2. Fluxo HTTP e sessão

- A página `/gestao/identificar` continua listando métodos de `metodos_disponiveis()`.
- `GET /gestao/entrar/institucional` cria estado de 256 bits, guarda valor, instante de emissão e
  destino seguro na sessão e renderiza `entrar_institucional.html` quando o provedor é de
  credenciais. O estado expira em 10 minutos, prazo fixo e não configurável.
- `POST` na mesma rota exige CSRF, remove o estado antes de compará-lo e nunca aceita credencial por
  GET. Estado ausente, divergente, repetido ou expirado recebe a recusa institucional existente sem
  reservar cota nem tocar o LDAP; o instante usa relógio controlável nos testes.
- Formato inválido/credencial recusada retorna 422 com a mesma mensagem; limite retorna 429 e
  orientação temporal independente da existência da conta; LDAP indisponível/TLS retorna 503.
- Depois de falha recuperável, um estado novo é emitido para nova ação humana; a senha nunca volta
  no HTML. Sucesso chama `identidade.entrar_institucional`, que troca a sessão e preserva os prazos.
- O modo redirecionado e `/retorno` permanecem para o provedor simulado e regressões existentes.
  `production.py` aceita somente a classe LDAP.
- Sessões abertas não consultam LDAP. Origem institucional continua sendo revalidada pela presença
  do provedor, pelos prazos, pelo `is_active`, pela suspensão e pelos vínculos locais.

### 3. Limitação persistente e atômica

- `ReservaDeTentativaInstitucional` guarda UUID, `login_resumo`, `origem_resumo` e `reservada_em`.
- Resumos são HMAC-SHA-256 com `SECRET_KEY` e contextos diferentes; nenhuma consulta ou log recebe o
  valor bruto.
- `seguranca/application/tentativas_institucionais.py` normaliza, resume e reserva dentro de
  `transaction.atomic()`.
- Dois `pg_advisory_xact_lock`, derivados dos resumos e adquiridos em ordem, serializam tentativas
  que compartilham login ou origem. Depois dos locks, as duas contagens são refeitas e uma linha é
  inserida somente se ambas têm cota.
- A janela e os tetos são configuração obrigatória em produção. O teto por login deve ficar abaixo
  da política de lockout comprovada; o de origem é maior para não bloquear uma unidade inteira.
- Linhas fora da janela deixam de contar pela consulta e são removidas pelo comando idempotente
  `limpar_reservas_de_entrada`. O plano posterior de implantação, criado somente depois do aceite
  guiado, precisa agendá-lo diariamente e alertar falha ou crescimento anormal antes de liberar
  tráfego.
- A origem vem do helper compartilhado já decidido para proxy; cabeçalho direto não confiável é
  ignorado.

### 4. Configuração e segredos

Configuração proposta e validada no boot de produção, sem conexão:

```text
GESTAO_PROVEDOR_INSTITUCIONAL=processo_seletivo.seguranca.provedores.ldap_ifes.ProvedorLDAPIfes
LDAP_IFES_URIS=ldaps://...[,ldaps://...]
LDAP_IFES_MODO_TLS=ldaps|starttls
LDAP_IFES_CA_ARQUIVO=/run/secrets/ca-ifes.pem
LDAP_IFES_BASE_DN=...
LDAP_IFES_FILTRO_CONTA=(&(objectClass=user)(sAMAccountName=%s))
LDAP_IFES_ATRIBUTO_IDENTIFICADOR=objectGUID
LDAP_IFES_ATRIBUTO_NOME=displayName
LDAP_IFES_ATRIBUTO_EMAIL=mail
LDAP_IFES_BIND_DN=...
LDAP_IFES_BIND_SENHA_ARQUIVO=/run/secrets/ldap-ifes-senha
LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS=...
LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS=...
LDAP_IFES_LIMITE_LOGIN=...
LDAP_IFES_LIMITE_ORIGEM=...
LDAP_IFES_JANELA_SEGUNDOS=...
```

- O filtro precisa ter exatamente um `%s`; nomes de atributos obedecem allowlist de nome LDAP.
- Todas as URIs precisam concordar com o modo TLS. Não existe chave para ignorar certificado.
- Os timeouts de conexão/operação são positivos e não superiores ao deadline global; cada chamada
  recebe o menor valor entre sua configuração e o tempo monotônico restante.
- O arquivo da senha é lido a cada conexão e nunca exibido. Permissão ampla demais é diagnóstico e
  bloqueio de produção quando observável no sistema operacional.
- Homologação permite configurar o atributo candidato. Depois da prova guiada, produção aceita
  somente `objectGUID` como constante do `ProvedorLDAPIfes`; se o atributo não for aprovado, a spec e
  o código são revistos antes da implantação. Trocar a constante depois da ativação exige nova spec,
  análise de migração e revisão de segurança, não uma consulta ao banco no import de settings.
- O comando de verificação confere a configuração efetiva e a existência de identidades antes da
  ativação; `production.py` permanece restrito à validação estrutural e não consulta o banco.
- Valores reais e segredos não entram em `.env.example`; ele contém nomes, valores sintéticos e
  comentários de montagem.

### 5. Produção, homologação e disponibilidade

| Ambiente | Seletor | LDAP | Comportamento |
|---|---:|---:|---|
| desenvolvimento | opcional | opcional | cada método aparece quando configurado; LDAP por Docker/WSL |
| homologação | permitido | permitido | ambos podem coexistir e são provados separadamente |
| produção | proibido | obrigatório | somente `ProvedorLDAPIfes`; sem ele, gestão 503 |

- Falha do LDAP nunca cai no seletor ou em outro backend.
- A guarda por requisição continua encerrando sessão de origem não admitida; sessão de demonstração
  não vale em produção mesmo que tenha sido criada antes.
- `/readiness` continua conferindo aplicação, migrations e banco, não LDAP.
- `verificar_ldap_institucional` visita cada endpoint, confere TLS, bind técnico e busca da base sem
  atributos pessoais; saída por posição e categoria, sem URI/DN/segredo.
- O `slapd` local prova ACL de leitura dos quatro atributos e recusa de escrita. No diretório real,
  a equipe não tenta escrever: anexa evidência mascarada do responsável sobre base, atributos e
  ausência de privilégio de escrita.
- Alerta operacional diferencia indisponibilidade, TLS, configuração e limite por métricas/logs
  sanitizados. Credencial inválida não vira auditoria com PII.

### 6. Build e supply chain

- `pyproject.toml` declara `python-ldap>=3.4.8,<3.5`; `uv.lock` fixa versão e hashes.
- O Dockerfile instala `build-essential`, `libldap2-dev` e `libsasl2-dev` apenas na camada de
  dependências; preserva somente bibliotecas runtime e `make`.
- Jobs que executam `uv sync` instalam os headers; a fatia de testes instala também `slapd` e
  `ldap-utils` para o diretório descartável.
- Auditoria de dependências e revisão do lock fazem parte do gate de segurança antes do QA.
- Windows nativo não recebe binário não oficial; o caminho suportado é a imagem canônica ou WSL.

### 7. Estratégia de testes

| Nível | Prova |
|---|---|
| unidade com cliente falso | normalização, filtro, categorias, senha vazia, redaction, estado, respostas |
| integração PostgreSQL | reservas por login/origem, HMAC, janela, limpeza e corrida com locks |
| integração `slapd` local | CA/hostname, LDAPS/StartTLS, serviço, quatro atributos exatos, escrita recusada, busca única/ambígua, bind válido/inválido, escape, deadline com vários endpoints e unbind |
| configuração | matriz desenvolvimento/homologação/produção; arquivo/CA/timeouts/deadline/limites; backend e atributo de produção exclusivos |
| navegador | LDAP sem vínculo → sem acesso → concessão → operação → revogação/suspensão/logout; seletor separado |
| homologação Ifes | endpoints, esquema, presença/estabilidade de `objectGUID` na conta designada, declaração de unicidade/não reutilização, privilégio mínimo, conta bloqueada/desativada, renome, lockout, failover e rotação |
| regressão | specs `075`, `106`, `107`, produção, CSP, sessão e autorização |

A validação externa usa contas designadas e uma tentativa por caso; não automatiza senha real nem
executa força bruta. A evidência informa ambiente, caso e resultado com sentinelas, nunca valores.

## Segurança e privacidade

A revisão completa está em [seguranca.md](seguranca.md). O desenho trata senha institucional,
segredo técnico, sessão, identificador estável, nome/e-mail, origem de rede e respostas LDAP como
ativos. As fronteiras são navegador/proxy/aplicação, aplicação/PostgreSQL, arquivos de segredo e
aplicação/LDAP.

Controles centrais: CSRF e estado de uso único; TLS forte; escape e busca limitada; conta técnica de
leitura mínima; bind sem repetição; throttle persistente/atômico; HMAC; autorização exclusivamente
local; configuração segura por default; redaction por categoria; dependência fixada; teste real de
concorrência e protocolo.

Nenhum P0/P1 permanece aberto no plano. Os riscos P2/P3 têm owner, condição de fechamento e prazo no
artefato de segurança. A aprovação é do plano; QA e produção continuam bloqueados até as provas
automatizadas e a evidência de homologação do diretório.

## Project Structure

### Documentation

```text
specs/186-autenticacao-ldap-institucional/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── seguranca.md
├── checklists/requirements.md
└── contracts/
    ├── entrada-institucional.md
    └── configuracao-e-operacao.md
```

### Source Code

```text
backend/processo_seletivo/seguranca/
├── autenticacao.py                         # contrato atual; reconhece modo do provedor
├── models.py                               # ReservaDeTentativaInstitucional
├── provedores/
│   ├── __init__.py
│   └── ldap_ifes.py                        # cliente e ProvedorLDAPIfes
├── application/
│   └── tentativas_institucionais.py        # HMAC, locks, janela e reserva
├── management/commands/
│   ├── verificar_ldap_institucional.py
│   └── limpar_reservas_de_entrada.py
└── migrations/0003_reserva_de_tentativa_institucional.py

backend/processo_seletivo/interface/
├── entrada_institucional.py                # GET/POST e tradução das categorias
├── identidade.py                           # lista de métodos e sessão preservadas
├── urls.py
├── templates/interface/entrar_institucional.html
└── static/interface/grupos/acesso.css

backend/processo_seletivo/shared/origem.py   # origem confiável reutilizada pelo portal
backend/processo_seletivo/portal/views.py    # delega ao helper sem mudar comportamento
backend/config/settings/base.py
backend/config/settings/production.py
backend/.env.example
backend/pyproject.toml
backend/uv.lock
Dockerfile
.github/workflows/backend.yml
doc/ativacao-do-sso-institucional.md

backend/tests/
├── seguranca/
│   ├── test_cliente_ldap.py
│   ├── test_entrada_ldap.py
│   └── test_configuracao_ldap.py
├── integration/seguranca/
│   └── test_limite_da_entrada_institucional.py
├── ldap/
│   ├── conftest.py
│   └── test_protocolo_ldap.py
├── navegador/test_jornada_ldap.py
└── test_configuracao_producao.py
```

**Structure Decision**: manter o monólito e as fronteiras já existentes. O cliente de integração
fica em `seguranca/provedores`; o fluxo HTTP em módulo pequeno de `interface`; o controle
persistente na aplicação de segurança; nenhuma nova aplicação Django ou serviço externo é criado.

## Reavaliação constitucional pós-desenho

O data model mantém identidade e autorização já vigentes, o contrato HTTP fecha credenciais em
POST/CSRF/estado, o contrato operacional nega configuração insegura e a quickstart demonstra valor
pelo navegador. Nenhum artefato introduziu autorização por grupo, persistência de senha, alteração
normativa, fallback de produção ou dependência de shell para a jornada do usuário. O gate permanece
**aprovado**.

