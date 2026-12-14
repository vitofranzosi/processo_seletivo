# Estudo pré-SDD e auditoria — demanda 184 — autenticação institucional por LDAP

*Estudo de 08/12/2026 sobre a `main` em `7dafe92f`. A demanda **184** foi reservada por este
documento e sua [especificação](../specs/184-autenticacao-ldap-institucional/spec.md) foi aberta na
mesma data. O objetivo deste estudo é separar o que o GPS já resolveu do adaptador LDAP direto que
ainda precisa ser implementado.*

Marcas usadas no documento:

- **[F]** fato conferido no repositório ou em fonte institucional;
- **[I]** inferência técnica apoiada nos fatos;
- **[P]** premissa ainda não confirmada;
- **[D]** decisão necessária antes ou durante a especificação.

## Resposta curta

O sistema **já está preparado para receber uma identidade institucional**, mas **não está
integrado ao LDAP**. As entregas `106` e `107` já implementaram pessoa institucional, identidade
externa, vínculos por unidade, revogação, suspensão, administração de acessos, sessão com prazo,
troca de unidade e o `Actor` recalculado a cada requisição. O que falta é a prova real de identidade.

A demanda `184` não deve reconstruir esse núcleo. Seu menor escopo útil é:

1. implementar um provedor real que autentique no diretório por LDAP direto e devolva a
   `IdentidadeAutenticada` já aceita pelo GPS;
2. usar a conta de serviço já disponível para localizar a pessoa e os atributos necessários, e
   conferir a credencial da pessoa por bind próprio;
3. acrescentar a tela POST de login, limitação persistente de
   tentativas, TLS validado, tempos-limite, tratamento de indisponibilidade e configuração segura;
4. provar a integração pela rede em que a aplicação será executada e manter a autorização no GPS,
   sem espelhar grupos do AD em papéis do sistema;
5. preservar, em homologação, o seletor de identidade atual ao lado da autenticação LDAP; em
   produção, admitir somente a autenticação LDAP.

**Recomendação.** Implementar um adaptador próprio sobre `python-ldap`, preservando
`BackendInstitucional` e a identidade interna. Não instalar `django-auth-ldap` como backend do
Django: a conta de serviço serve à busca no diretório; a autorização continua nos vínculos locais.

**Parecer de segurança neste estágio: a demanda está pronta para ser especificada, mas não para ser
implementada sem os controles da seção 7.** Não há vulnerabilidade nova aberta hoje: sem provedor,
a gestão falha fechada com 503. LDAP direto, conta de serviço e conectividade da aplicação já estão
decididos. Endpoint, TLS, base, atributos e filtro são parâmetros técnicos a confirmar numa prova
controlada e registrar no plano, não dependências institucionais para abrir a spec.

## 1. Escopo auditado

### Dentro

- entrada da área `/gestao/` para servidores;
- contrato do adaptador institucional e backend do Django;
- pessoa, identidade externa, vínculos, revogação e suspensão;
- sessão, logout, troca de unidade e trilha;
- configuração de produção, contêiner e dependências;
- integração LDAP direta com conta de serviço e conectividade já disponíveis;
- ameaças próprias de LDAP direto e do fluxo de login.

### Fora

- portal do candidato, que autentica por código enviado ao e-mail e é outro eixo de identidade;
- autorização funcional, já mantida pelo GPS por vínculo pessoa × unidade × papel;
- autenticação da API administrativa, que continua sendo uma entrega própria;
- teste de carga, força bruta ou qualquer ensaio intrusivo contra o LDAP institucional;
- armazenamento ou exposição da credencial da conta de serviço no repositório ou nas evidências.

## 2. O que já estava especificado

| Artefato | O que decidiu | Situação em 08/12/2026 |
|---|---|---|
| `002`, spec e T056 | o login institucional seria LDAP do Ifes, adiado para incremento próprio; sem ele a gestão não era implantável | decisão histórica válida; a tarefa foi parcialmente absorvida pelas `106` e `107`, mas a conexão real continua faltando |
| `075` | página de acesso, destino seguro, logout por POST e 503 quando não há método | implementado; a entrada institucional aparece como outro método |
| estudo pré-SDD de 30/10 | comparou OIDC, proxy e bind LDAP; recomendou provedor delegado e autorização local | a autorização local permanece válida; esta revisão decide LDAP direto porque a conta de serviço e a conectividade já existem |
| `106` | `auth.User` como pessoa, identidade externa imutável, vínculo local, adaptador institucional, backend exclusivo e provedor simulado | implementado; excluiu expressamente SSO/LDAP real |
| `107` | telas de acesso, unidade ativa, prazos de 8 h/30 min, suspensão e encerramento das sessões | implementado; excluiu expressamente AD/LDAP/OIDC/SAML real |
| roteiro de ativação | lista o adaptador e as configurações que faltam; deixa provedor e portão do diretório em aberto | deve ser atualizado para LDAP direto quando a `184` for implementada |

### Conclusão de rastreabilidade

**[F] A necessidade e a forma de integração estão decididas, mas ainda não foram transformadas em
incremento implementável.** A gestão usará o LDAP institucional diretamente; há conta de serviço e
a aplicação rodará numa rede que alcança o diretório. Endpoint, TLS, base, atributos e filtro não
devem ser inventados na spec: são configuração e pesquisa técnica do plano.

**[F] A arquitetura deixou uma fronteira real.** O provedor entrega:

```text
IdentidadeAutenticada(
    provedor: str,
    identificador: str,
    nome: str,
    email: str,
)
```

O `BackendInstitucional` localiza ou cria a pessoa pelo par `(provedor, identificador)`, atualiza
nome e e-mail, abre a sessão do Django e deixa toda autorização para os vínculos do GPS. O
identificador gravado nos atos é o `pessoa-<uuid>` interno, não o login nem o DN do diretório.

### Requisito obrigatório da futura spec — métodos por ambiente

**Homologação DEVE permitir as duas formas de entrada simultaneamente:**

1. o seletor de identidade de demonstração, com o mesmo comportamento disponível hoje, para
   percorrer jornadas com identidades e papéis declarados;
2. a autenticação LDAP real, para verificar conta, sessão, pessoa, vínculos, revogação e operação
   com identidade institucional.

Uma forma não pode contaminar a outra: entrar pelo seletor não cria `auth.User`,
`IdentidadeExterna` nem vínculo institucional; entrar pelo LDAP não guarda papéis na sessão nem
passa pelo seletor. A página de acesso de homologação deve oferecer os dois métodos quando ambos
estiverem configurados. A indisponibilidade do LDAP não transforma uma tentativa institucional em
entrada pela demonstração; o seletor continua sendo uma escolha explícita e separada.

**Produção DEVE admitir somente autenticação LDAP.** O seletor de demonstração continua recusado na
inicialização e indisponível em execução, mesmo se a configuração for alterada depois do boot. Uma
sessão de demonstração criada em outro ambiente ou antes de uma mudança de configuração não pode
ser aceita em produção. Falha ou indisponibilidade do LDAP fecha a entrada com resposta neutra; não
há fallback para demonstração, usuário local, senha do Django ou identidade declarada pelo cliente.

## 3. Estado atual do código

### O que pode ser reutilizado integralmente

- `seguranca/autenticacao.py`: `IdentidadeAutenticada`, `resolver_pessoa` e
  `BackendInstitucional`;
- `interface/identidade.py`: entrada, sessão, `Actor`, unidade ativa, prazos, saída e trilha;
- `seguranca/models.py`: `IdentidadeExterna`, `VinculoDeAcesso` e revogação;
- telas e regras das `106` e `107`: concessão, revogação, suspensão e administração institucional;
- recusas de produção ao seletor e ao provedor de teste;
- destino seguro depois da autenticação e rotação da sessão pelo `login()` do Django;
- padrão do portal para limites persistentes, atômicos e por origem, sem guardar endereço de rede
  em claro.

### O que não atende LDAP direto

1. **O contrato HTTP é de redirecionamento.** `entrar_institucional` e
   `retorno_institucional` aceitam somente GET. O fluxo cria `state`, redireciona ao provedor e
   espera o retorno — forma adequada a OIDC/SAML, não a um formulário de usuário e senha.
2. **Não existe formulário institucional.** Nenhum template recebe senha, e isso foi deliberado.
3. **Não existe cliente LDAP nem dependência correspondente.** `pyproject.toml` não contém
   `python-ldap`, `django-auth-ldap` ou `ldap3`.
4. **Não existe limitação de tentativa na entrada da gestão.** O portal tem mecanismo próprio,
   mas o modo institucional nunca recebeu credencial repetível.
5. **A configuração não conhece LDAP.** Faltam URI, TLS, CA, base de busca, atributos, portão,
   tempos-limite e eventual segredo de busca.
6. **A disponibilidade externa não é diagnosticada.** A barreira de produção prova que a classe é
   importável, não que ela alcança o diretório — e está certo não depender de rede no boot.

### Fluxo preservado

```mermaid
flowchart LR
    N[Navegador] -->|usuário e senha por HTTPS| G[Provedor LDAP da 184]
    G -->|TLS e bind| L[AD/LDAP do Ifes]
    L -->|atributo estável, nome e e-mail| G
    G --> I[IdentidadeAutenticada]
    I --> B[BackendInstitucional existente]
    B --> P[Pessoa e IdentidadeExterna existentes]
    P --> A[Actor pelos vínculos locais]
    A --> O[Operações da gestão]
```

O diretório autentica. O GPS autoriza. Grupo do AD não vira papel do GPS.

## 4. Premissas confirmadas e parâmetros técnicos

O usuário confirmou em 08/12/2026:

- a integração será **LDAP direto**;
- já existe **conta de serviço** que se conecta ao LDAP institucional;
- a aplicação rodará numa **rede com conectividade** até o diretório.

Esses três pontos deixam de ser riscos ou dependências da demanda. A conta de serviço e a
conectividade devem ser exercitadas numa prova técnica controlada, sem copiar segredo ou dado
pessoal para o repositório. A prova precisa registrar, com valores sensíveis mascarados:

- URI e redundância dos endpoints;
- LDAPS ou StartTLS, cadeia da CA e validação do hostname;
- base DN, filtro, formato do login e normalização;
- atributo imutável que identifica a pessoa;
- atributos de nome e e-mail;
- base, grupo ou filtro que limita a população da gestão;
- política observada de bloqueio, timeouts e indisponibilidade.

Esses são parâmetros de implementação e implantação. A spec pode exigir suas propriedades — TLS
validado, identificador estável, menor privilégio, falha fechada — sem publicar os valores.

## 5. Alternativas de implementação do LDAP direto

| Alternativa | Encaixe no GPS | Custo e risco | Parecer |
|---|---|---|---|
| **A. Provedor próprio sobre `python-ldap`** | preserva `IdentidadeAutenticada`, `BackendInstitucional` e os vínculos locais | exige formulário POST, limitação, TLS e build nativo; mantém pequena a mudança no domínio | **recomendada** |
| **B. `django-auth-ldap` como backend** | substitui o backend exclusivo e passa a resolver `auth.User` segundo o login LDAP | reabre identidade imutável, grupos/permissões e guardas de produção | **rejeitada** |
| **C. Provedor próprio sobre `ldap3`** | preserva a arquitetura e evita dependência nativa | stable antiga e linha atual em pré-lançamento para uma fronteira de credencial | não recomendada sem nova avaliação |

### Por que não instalar `django-auth-ldap` como solução pronta

`django-auth-ldap` é uma biblioteca madura, mas resolve outra arquitetura: seu ponto de extensão é
`AUTHENTICATION_BACKENDS`, cria ou atualiza usuários conforme o identificador LDAP e pode espelhar
grupos. O GPS já decidiu e testou que:

- só `BackendInstitucional` autentica uma `IdentidadeAutenticada`;
- o usuário tem identificador interno opaco e imutável;
- grupos e permissões do Django não autorizam nada;
- papéis são vínculos locais, por unidade, com motivo e trilha;
- produção recusa backend adicional.

Substituir o backend reabriria as decisões mais sensíveis da `106` sem ganho funcional. A parte
útil é o cliente LDAP subjacente, não o backend de autenticação.

### Biblioteca recomendada para LDAP direto

**`python-ldap`**, encapsulada pelo provedor da `184`.

- versão estável consultada: 3.4.8, com suporte declarado ao Python 3.13;
- usa as bibliotecas do OpenLDAP, com opções explícitas de TLS, CA, busca, bind e tempos-limite;
- fornece escape de filtro e exceções específicas;
- é a dependência subjacente de `django-auth-ldap`.

Custos que a spec deve assumir:

- não há wheel oficial: o `python:3.13-slim-bookworm` precisa compilar a extensão;
- o Dockerfile atual instala apenas `make`; serão necessários, na etapa de build, pelo menos
  compilador, headers do Python, `libldap2-dev` e `libsasl2-dev`, mantendo somente as bibliotecas
  de runtime na imagem final;
- o desenvolvimento nativo no Windows não tem binário oficial. A integração deve ser desenvolvida
  e testada por Docker ou WSL, sem introduzir artefato binário de terceiro no repositório.

`ldap3` é portável e puro Python, mas a versão estável pública continua em 2.9.1 e a linha 2.10 está
em pré-lançamento. Para uma fronteira de credencial institucional, a portabilidade não compensa
adotar release candidate ou uma stable antiga sem decisão explícita.

## 6. Desenho mínimo para LDAP direto

### 6.1 Contrato de tela

1. `GET /gestao/entrar/institucional` cria o estado de uso único e renderiza a tela de login do
   provedor LDAP.
2. O formulário faz `POST /gestao/entrar/institucional/retorno`, com CSRF, `state`, login e senha.
3. A gestão remove e confere o `state` antes do bind, preservando a proteção contra login CSRF e
   replay das `106` e `107`.
4. O provedor valida entrada, consulta e autentica no LDAP, e devolve
   `IdentidadeAutenticada("ifes-ad", identificador_estavel, nome, email)`.
5. A senha não entra em sessão, modelo, trilha, log, exceção, métrica nem resposta; referências a
   `request.POST` não sobrevivem à chamada.
6. Credencial inválida, usuário inexistente e pessoa fora da população admitida respondem com a
   mesma mensagem. Diretório indisponível é falha operacional distinta, sem revelar endpoint.
7. O sucesso continua em `entrar_institucional`, que roda a sessão, resolve a unidade e grava
   `ENTRADA` na trilha.

### 6.2 Forma do bind

O fluxo usa a conta de serviço já existente:

1. abrir conexão TLS e autenticar a conta de serviço;
2. localizar exatamente uma pessoa pelo login normalizado, com filtro escapado;
3. ler somente DN, identificador estável, nome, e-mail e o dado necessário ao portão;
4. abrir uma segunda conexão e fazer bind com o DN encontrado e a senha informada pela pessoa;
5. somente depois do bind bem-sucedido produzir `IdentidadeAutenticada`.

A conta de serviço deve ter somente leitura sobre a base e os atributos necessários. Seu segredo é
montado por arquivo, fora do repositório, com origem e rotação documentadas. A aplicação não usa a
conta de serviço para autorizar nem para se passar pela pessoa.

Nunca construir DN ou filtro por interpolação crua. Senha vazia é recusada antes de qualquer
chamada — há servidores que aceitam bind anônimo/restrito e isso não prova identidade.

### 6.3 Identificador e autorização

- `provedor` deve ter nome estável decidido antes do primeiro uso, por exemplo `ifes-ad`; trocar o
  nome cria outra identidade externa.
- `identificador` deve vir de atributo imutável e não reutilizável conferido na prova técnica. Para
  AD, `objectGUID` é candidato, não decisão. Login, e-mail, DN e nome podem mudar e não servem.
- o LDAP não concede `PAPEIS`, `PAPEIS_DE_ACESSO`, presidência nem participação em comissão;
  continua valendo a gestão local das `106` e `107`.
- um grupo/base LDAP pode funcionar apenas como **portão de entrada** para servidores aptos. Não
  vira autorização funcional.

### 6.4 Configuração proposta

Os nomes são candidatos para a futura spec, não contrato aberto:

```text
GESTAO_PROVEDOR_INSTITUCIONAL=processo_seletivo.seguranca.provedores.ldap_ifes.ProvedorLDAPIfes
LDAP_IFES_URIS=ldaps://...[,ldaps://...]
LDAP_IFES_MODO_TLS=ldaps|starttls
LDAP_IFES_CA_ARQUIVO=/run/secrets/ca-ifes.pem
LDAP_IFES_BASE_DN=...
LDAP_IFES_ATRIBUTO_LOGIN=...
LDAP_IFES_ATRIBUTO_IDENTIFICADOR=...
LDAP_IFES_ATRIBUTO_NOME=...
LDAP_IFES_ATRIBUTO_EMAIL=...
LDAP_IFES_FILTRO_PORTAO=...
LDAP_IFES_TIMEOUT_CONEXAO_SEGUNDOS=...
LDAP_IFES_TIMEOUT_OPERACAO_SEGUNDOS=...
LDAP_IFES_BIND_DN=...                 # somente se a busca exigir
LDAP_IFES_BIND_SENHA_ARQUIVO=...      # nunca o valor no repositório
```

Produção deve recusar iniciar quando a configuração declarada for contraditória: LDAP sem TLS,
CA ausente, verificação de certificado desabilitada, atributo estável vazio, senha técnica em claro
na configuração ou tempos-limite ausentes. Não deve fazer conexão no import nem no boot.

| Ambiente | Seletor atual | LDAP direto | Regra |
|---|---:|---:|---|
| desenvolvimento | opcional | opcional | cada método aparece somente quando configurado |
| homologação | **permitido** | **permitido** | os dois podem coexistir e devem ser testáveis separadamente |
| produção | **proibido** | **único método admitido** | sem LDAP configurado, a gestão permanece 503; nunca há fallback |

### 6.5 Disponibilidade

- conexão e operação precisam de tempos-limite curtos e separados;
- a configuração deve declarar endpoint redundante ou ordem de failover, se houver;
- falha do diretório bloqueia novas entradas e responde 503 neutro;
- sessões institucionais já abertas continuam funcionando até suspensão local, 30 minutos de
  inatividade ou 8 horas de duração máxima. Isso evita que uma queda do AD derrube a operação em
  curso, mas uma conta desativada somente no AD pode continuar por até 8 horas. A spec deve tornar
  esse risco residual explícito; a suspensão local continua imediata;
- LDAP não deve entrar no `/readiness`: uma indisponibilidade externa não torna banco e aplicação
  incapazes de atender sessões abertas e não deve causar ciclo de reinício;
- criar um comando de diagnóstico seguro que confira DNS, TCP/TLS, cadeia do certificado e, se
  houver conta de busca, um bind técnico, sem imprimir segredo nem dados de pessoa.

## 7. Auditoria de segurança

### Ativos, atores e fronteiras

| Tipo | Inventário |
|---|---|
| Ativos | senha institucional em trânsito e memória; sessão; atributo estável; nome e e-mail; conta técnica; CA; vínculos e trilha |
| Atores | visitante, servidor sem acesso local, servidor com papel, administrador de acessos, administrador institucional, aplicação, proxy, conta de serviço e diretório |
| Fronteiras | navegador → proxy HTTPS → Django; Django → AD/LDAP por TLS; Django → PostgreSQL; segredos montados no processo |
| Entradas | login, senha, `state`, origem de rede, configuração, resposta LDAP e atributos do diretório |
| Falhas | credencial inválida, conta bloqueada, fora do portão, TLS inválido, timeout, diretório indisponível, atributo ausente/duplicado e configuração incorreta |

### Ameaças e controles necessários

| Ameaça | Controle exigido | Evidência futura |
|---|---|---|
| força bruta e credential stuffing | limite persistente e atômico por resumo do login e por origem confiável; atraso/limite compatível com a política de bloqueio do AD | concorrência contra PostgreSQL e casos por login/origem |
| bloqueio deliberado de contas | teto por origem, teto moderado por login e alinhamento com a política observada do diretório; nunca repetir bind automaticamente | teste de que pedidos concorrentes não excedem reserva |
| enumeração de contas | mesma mensagem, status e forma para inexistente, senha errada e fora do portão | matriz de respostas indistinguíveis |
| LDAP injection | normalização mínima, allowlist de formato e escape de filtro da biblioteca; nada de interpolação | payloads controlados em teste local |
| bind anônimo por senha vazia | recusa local antes de conectar | cliente falso prova zero chamadas |
| roubo de senha em trânsito | HTTPS navegador→GPS; LDAPS ou StartTLS GPS→AD; hostname e CA validados; sem opção de ignorar certificado | teste de configuração e homologação com CA inválida |
| replay/login CSRF | `state` aleatório, ligado à sessão e de uso único, mais CSRF no POST | ausente, divergente e repetido recusados |
| downgrade para demonstração | método escolhido explicitamente; origem da sessão conferida; produção recusa seletor no boot e em execução; falha LDAP não faz fallback | matriz de configuração e jornadas separadas em homologação e produção |
| vazamento em log/erro | redigir `password`, login bruto, DN, URI com segredo e exceção LDAP; correlação sem PII | sentinelas sintéticas ausentes de log, auditoria e resposta |
| identidade trocada ou colidida | atributo imutável confirmado; unicidade `(provedor, identificador)` já no banco; ausência/duplicidade fecha | homologação e casos de atributo vazio/duplicado |
| escalada por grupo do AD | grupos não geram papel; autorização continua nos vínculos locais | pessoa autenticada sem vínculo vê “sem acesso” |
| serviço de busca excessivo | conta técnica de mínimo privilégio, atributos mínimos, segredo por arquivo e rotação | prova de que a conta não escreve nem lê atributos excedentes |
| exaustão dos workers | timeouts, limite de tentativas e nenhuma repetição automática irrestrita | testes de timeout e falha rápida |
| indisponibilidade do diretório | falha fechada em novas entradas, sessões existentes preservadas, monitor próprio | teste de 503 e operação com sessão já aberta |
| dependência comprometida | versão fixada no lock, scanner de dependência, imagem construída de forma reproduzível | CI e revisão do `uv.lock`/imagem |

### Findings

| ID | Severidade | Achado | Situação |
|---|---|---|---|
| S-184-01 | P0 de implantação, não vulnerabilidade exposta | não existe provedor real; `/gestao/` permanece 503 sem o seletor, que produção recusa | aberto; é o objetivo da demanda |
| S-184-02 | P1 de implementação | o identificador estável do AD é irreversível na associação com atos; o atributo precisa ser provado antes da primeira entrada real | critério obrigatório do plano e da homologação |
| S-184-03 | P1 de implementação | LDAP direto coloca a senha no processo e exige limitação, TLS, higiene de log e política de falhas que ainda não existem | controles obrigatórios da spec; bloqueia código incompleto, não a abertura da spec |
| S-184-04 | P2 | uma conta desativada apenas no AD pode manter sessão por até 8 h | risco residual explícito; suspensão local continua imediata |
| S-184-05 | P2 | `python-ldap` altera build, imagem e suporte de desenvolvimento no Windows | tratar no plano técnico e no CI |
| S-184-06 | P2 fora do escopo | a API administrativa continua sem autenticação institucional real mesmo depois do login LDAP da gestão | manter fechada ou abrir demanda própria; não mascarar como resolvida pela 184 |

Não há P0/P1 explorável no estado atual porque o sistema nega entrada sem provedor. Os P1 acima
devem virar requisitos e testes da `184`; impedem liberar uma implementação incompleta, não abrir a
spec.

## 8. Verificação proposta para a futura spec

### Unidade e integração local

- cliente LDAP atrás de uma interface pequena, substituível por falso sem rede;
- credencial correta, incorreta, vazia, usuário inexistente e fora do portão;
- atributo estável ausente, inválido ou duplicado;
- filtro com metacaracteres e login fora do formato;
- TLS, CA, timeout e indisponibilidade;
- senha sentinela ausente de log, sessão, banco, trilha e resposta;
- limite por login e origem sob concorrência real no PostgreSQL;
- GET não aceita credencial; POST exige CSRF e `state` de uso único;
- sucesso produz a mesma pessoa na segunda entrada mesmo que nome, e-mail ou login mudem;
- grupo LDAP não concede papel; revogação e suspensão locais continuam imediatas;
- em homologação, a mesma página oferece seletor e LDAP quando os dois estão configurados;
- a jornada atual pelo seletor continua funcionando em homologação sem criar identidade
  institucional;
- a jornada LDAP funciona em homologação sem ler papéis do seletor;
- produção recusa iniciar com o seletor ligado e o ignora se for ligado depois do boot;
- sessão de demonstração nunca vale em produção;
- falha do LDAP em produção não cai para seletor, usuário local ou outro backend.

### Contrato e navegador

- jornada real da página de acesso até a tela “sem acesso” e, depois da concessão, até uma operação
  autorizada;
- teclado, leitores de senha, autocomplete apropriado e mensagens que não enumeram conta;
- logout por POST encerra a sessão no servidor;
- CSP continua sem estilo ou script inline.

### Validação contra o LDAP institucional

Executar pela rede destinada à aplicação, usando a conta de serviço já disponível e contas de
teste designadas. A conectividade autorizada não autoriza teste de carga, força bruta ou bloqueio
deliberado:

- TLS e cadeia reais;
- dois controladores/endpoint de failover;
- login válido, inválido, bloqueado, desativado e fora do portão;
- mudança de nome/e-mail/login sem mudança do identificador estável;
- política de lockout e efeito dos limites do GPS;
- indisponibilidade e tempos de recuperação;
- abertura e rotação do eventual segredo técnico;
- evidência mascarada, sem senha, login pessoal, DN completo ou atributos excedentes.

Não automatizar senha real da instituição no CI. Um diretório descartável local pode provar
protocolo, TLS e filtros; não substitui a homologação do esquema e das políticas do AD do Ifes.

## 9. Impacto estimado no repositório

### Arquivos/módulos prováveis

- `backend/processo_seletivo/seguranca/provedores/ldap_ifes.py` — adaptador e cliente encapsulado;
- `backend/processo_seletivo/interface/views.py` — retorno também por POST e tratamento neutro;
- `backend/processo_seletivo/interface/urls.py` — preserva os caminhos, muda o método admitido;
- template e CSS da entrada institucional — sem estilo/script inline;
- `backend/processo_seletivo/seguranca/models.py` e migration — tentativas de entrada, caso o
  desenho final use tabela própria;
- `backend/config/settings/base.py` e `production.py` — configuração e recusas;
- `backend/pyproject.toml`, `uv.lock` e `Dockerfile` — dependência e build nativo;
- `.env.example` e guia de implantação — nomes sem valores secretos;
- testes de segurança, configuração, navegador e integração;
- roteiro de ativação — registrar LDAP direto e a configuração efetiva.

### O que não deve mudar

- formato do `Actor`;
- `PAPEIS`, papéis de acesso e permissões;
- modelos de vínculo, revogação e suspensão;
- identificador interno dos atos;
- telas de concessão e revogação;
- portal do candidato;
- seletor de demonstração e seus testes fora de produção.

## 10. Verificação técnica antes da implementação

A conta de serviço e a rede já resolvem a dependência externa. A prova controlada deve responder
estas perguntas sem registrar segredo ou dado pessoal em claro:

1. Quais URI, portas e ordem de failover funcionam a partir da rede da aplicação?
2. O canal efetivo é LDAPS ou StartTLS? Qual CA valida o certificado e o hostname confere?
3. Qual é a base DN e qual atributo/filtro localiza univocamente o login informado?
4. Quais atributos disponíveis correspondem ao identificador estável, nome e e-mail?
5. O `objectGUID` é imutável, único e não reutilizável neste diretório, ou há atributo mais
   apropriado?
6. Qual base, grupo ou filtro restringe a busca à população da gestão?
7. A conta de serviço lê somente a base e os atributos necessários e não possui escrita?
8. Qual política de bloqueio deve limitar as tentativas por login e por origem?
9. Quais timeouts produzem falha rápida sem transformar oscilação breve em indisponibilidade?
10. Há contas de teste para provar credencial válida, inválida, bloqueada e desativada sem afetar
    pessoa real?
11. Como o segredo da conta de serviço é montado e rotacionado fora do repositório?

As respostas entram no `research.md` e no plano da futura spec; valores secretos ficam somente no
mecanismo de segredos do ambiente.

## 11. Decisões registradas e pontos do plano

| ID | Item | Situação |
|---|---|---|
| D-184-01 | modo de integração | **decidido**: LDAP direto |
| D-184-02 | conta de busca | **decidido**: conta de serviço já existente; mínimo privilégio deve ser provado |
| D-184-03 | conectividade | **decidido**: a rede da aplicação alcança o LDAP; TLS e failover serão conferidos |
| D-184-04 | biblioteca | recomendação: provedor próprio sobre `python-ldap`, sem trocar `BackendInstitucional` |
| D-184-05 | identificador externo | pesquisa do plano: atributo imutável; `objectGUID` é candidato |
| D-184-06 | portão | pesquisa do plano: base/grupo/filtro só restringe entrada; papéis continuam no GPS |
| D-184-07 | sessão após desativação no AD | preservar 8 h/30 min como risco residual explícito, salvo decisão de produto em contrário |
| D-184-08 | métodos por ambiente | **decidido**: homologação testa seletor atual e LDAP; produção aceita somente LDAP, sem fallback |

Nenhum desses pontos exige coordenação institucional para abrir a spec. `D-184-04` a `D-184-07`
devem ser confirmados no research/plano antes da implementação; `D-184-08` já é requisito fechado.

## 12. Parecer final

### Eficiência

A solução eficiente não é “ligar `django-auth-ldap`”. É usar o núcleo já entregue e trocar apenas
a origem da identidade:

- uma classe de provedor;
- um cliente LDAP encapsulado;
- uma tela POST para o acesso direto;
- um controle de tentativas;
- configuração, diagnóstico e testes;
- nenhuma mudança na autorização do domínio.

### Segurança

O desenho atual é uma boa base: nega por padrão, mantém papéis locais com trilha, usa identificador
interno, roda a sessão, limita sua duração e recusa mecanismos de teste em produção. A integração
LDAP direto só é aceitável com TLS validado, atributo estável confirmado, limite persistente,
mensagem neutra, timeouts, higiene de segredo e validação controlada contra o diretório.

### Próximo passo

Este estudo considerou a demanda `184` **pronta para abrir a spec de integração LDAP direta**. A
[spec `184`](../specs/184-autenticacao-ldap-institucional/spec.md) parte das premissas confirmadas da
seção 4 e transforma os controles da seção 7 em critérios verificáveis. Este artefato permanece como
evidência pré-SDD e insumo técnico para o `research.md` e o plano.

Até a implementação, o comportamento correto de produção continua sendo o atual: gestão
indisponível sem autenticação institucional real.

## Fontes externas consultadas

- [documentação do `django-auth-ldap`](https://django-auth-ldap.readthedocs.io/en/stable/)
  — backend, criação de usuário, grupos, TLS e dependência de `python-ldap`;
- [referência do `python-ldap`](https://www.python-ldap.org/en/latest/reference/ldap.html) e
  [requisitos de instalação](https://www.python-ldap.org/en/latest/installing.html) — API de bind,
  TLS/CA, suporte e bibliotecas nativas;
- [OWASP — LDAP Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LDAP_Injection_Prevention_Cheat_Sheet.html)
  — escape de filtro, senha vazia e menor privilégio;
- [RFC 4513 — LDAP Authentication Methods and Security Mechanisms](https://www.rfc-editor.org/rfc/rfc4513)
  — proteção do bind por TLS e propriedades de segurança do protocolo.
