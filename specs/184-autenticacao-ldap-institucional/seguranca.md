# Revisão de segurança do plano — autenticação LDAP institucional

**Escopo da decisão**: spec, pesquisa e desenho da feature 184. Não é revisão de implementação nem
autorização de produção.

**Baseline**: Constituição, OWASP ASVS 5.0 nível 2, OWASP LDAP Injection Prevention, NIST SSDF e
checklist de implantação do Django. API, CORS, JWT, webhook, upload e recuperação de senha são não
aplicáveis: a superfície nova é formulário web same-origin, sessão por cookie e LDAP de saída.

## Inventário

| Tipo | Itens |
|---|---|
| Ativos | senha institucional em trânsito/memória; segredo técnico; sessão; estado de entrada; identificador estável; nome/e-mail; CA; vínculos; reservas; logs |
| Atores | visitante, servidor sem vínculo, servidor autorizado, administrador de acessos, administrador institucional, aplicação, proxy, conta de serviço, diretório e operação |
| Fronteiras | navegador→proxy→Django; Django→PostgreSQL; Django→arquivos de segredo; Django→LDAP por TLS; CI→slapd descartável |
| Entradas | login, senha, CSRF, estado, destino, origem de rede, configuração, arquivos, resposta/atributos/exceções LDAP |
| Modos de falha | inválida, vazia, conta ausente/bloqueada; estado repetido; limite; TLS; timeout; ambiguidade; atributo ausente; segredo rotacionado; diretório fora; concorrência |

## Ameaças, controles e provas

| ID | Ameaça | Controle do plano | Evidência antes do QA |
|---|---|---|---|
| T-01 | credential stuffing/força bruta | reserva persistente por HMAC de login e origem, advisory locks, cotas antes do bind | concorrência PostgreSQL e contagem de chamadas ao cliente |
| T-02 | bloqueio deliberado de conta | teto maior por origem, moderado por login, abaixo do lockout; nenhuma repetição automática | valores homologados e teste de que uma ação produz no máximo um bind de pessoa |
| T-03 | enumeração de conta/estado | mesmo status/template/mensagem para ausente, senha, bloqueio e desativação | matriz comparando resposta e ausência de efeitos |
| T-04 | LDAP injection | normalização, NUL/controles recusados, `filter_format`, base/filtro só da configuração | metacaracteres contra cliente falso e slapd local |
| T-05 | bind anônimo por senha vazia | recusa antes de reserva/conexão | teste prova zero chamadas LDAP |
| T-06 | roubo de senha em trânsito | HTTPS já obrigatório; LDAPS/StartTLS com CA/hostname; sem downgrade | CA inválida, hostname divergente e canal claro recusados |
| T-07 | login CSRF/replay | CSRF + estado 256 bits ligado à sessão, TTL fixo de 10 minutos, comparação constante e consumo antes do LDAP | ausente, divergente, expirado, outra sessão e repetido, todos sem reserva/bind |
| T-08 | downgrade/fallback | escolha explícita; produção aceita só classe LDAP; guarda por requisição; sessão de demo inválida | matriz de settings e navegador em homologação/produção |
| T-09 | vazamento de senha/PII | não persistir; categorias fechadas; sem `repr` LDAP; HMAC; sentinelas | busca em banco, sessão, HTML, log, auditoria e diagnóstico |
| T-10 | colisão/troca de identidade | atributo estável único; bytes opacos; constraints existentes; ambiguidade fecha | renome/login/e-mail; atributo vazio/duplicado; primeira entrada concorrente |
| T-11 | escalada por grupo | cliente nem solicita grupos; backend resolve papéis só dos vínculos locais | conta privilegiada no AD sem vínculo vê “Sem acesso” |
| T-12 | excesso de privilégio técnico | conta somente leitura e quatro atributos; escrita fora do app; segredo por arquivo | quatro atributos exatos e escrita recusada no `slapd`; declaração institucional de leitura mínima/sem escrita, sem ensaio real de alteração |
| T-13 | exaustão de worker | deadline monotônico único, timeouts por etapa limitados ao restante, cotas, duas conexões curtas e sem retry | total ≤10 s com todos os endpoints indisponíveis e carga concorrente local limitada |
| T-14 | indisponibilidade do diretório | novas entradas 503; sessões locais continuam; LDAP fora do readiness | queda do slapd/cliente falso e operação com sessão aberta |
| T-15 | proxy/IP forjado | helper compartilhado; XFF somente atrás de proxy declarado que sobrescreve | cabeçalho forjado ignorado sem a marca; origens separadas com a marca |
| T-16 | segredo em configuração/evidência | senha técnica apenas por arquivo; exemplos sintéticos; diagnóstico ordinal | scanners, permissões, rotação e revisão manual de artefatos |
| T-17 | dependência comprometida/build não reprodutível | versão/lock/hash, pacote estável, toolchain removida, auditoria de dependências | revisão de `uv.lock`, imagem, SBOM/scanner disponível no CI |
| T-18 | tabela virar histórico de presença | somente HMAC/instante, sem resultado/pessoa; janela lógica e limpeza diária pós-aceite | teste de expiração/limpeza, inspeção do esquema e gate que exige timer/alerta no plano posterior de implantação |

## Requisitos operacionais de segurança

- A configuração segura é o único default de produção; falta de CA, timeout, limite ou segredo
  recusa iniciar.
- O serviço não recebe endpoint de usuário, portanto a saída LDAP não abre SSRF. URI é configuração
  restrita e validada por esquema.
- Cookies continuam `Secure`, `HttpOnly` e `SameSite=Lax`; logout e login são POST/CSRF quando
  carregam mutação/credencial.
- A conta técnica e as contas de teste pertencem a owners institucionais identificados no roteiro
  de ativação; rotação e revogação têm procedimento.
- Eventos administrativos de entrada/saída continuam append-only. Falhas técnicas ficam em log
  estruturado sanitizado, porque não existe ator autenticado nem ato administrativo a registrar.
- O comando de limpeza pode apagar apenas dados efêmeros não normativos e exige banco explícito.
- A implementação e os testes guiados não criam timer de produção. Depois do aceite, a liberação de
  tráfego exige plano separado com limpeza diária e alerta de falha/crescimento.
- O monitor de LDAP é separado do readiness para não derrubar sessões nem provocar reinício em ciclo.

## Plano de verificação

| Fase | Evidência | Bloqueia |
|---|---|---|
| implementação | testes unitários, configuração, PostgreSQL concorrente e slapd TLS | merge se falhar |
| pré-QA | diff, settings, Dockerfile, lock, CI, migrations, logs sentinela e `check --deploy` | QA com P0/P1 ou evidência ausente |
| homologação | diagnóstico de endpoints, atributo único/estável, declaração de não reutilização, menor privilégio, lockout, contas designadas, rename, failover e rotação | produção |
| produção | configuração igual à homologada, seletor recusado, segredos próprios, monitor/limpeza ativos | liberação de tráfego |

Testes externos usam uma tentativa por cenário e não tentam força bruta, carga, bloqueio deliberado,
varredura, escrita ou leitura excedente. Qualquer ampliação exige autorização explícita.

## Findings e riscos residuais

| Prioridade | Finding/risco | Owner | Tratamento e prazo |
|---|---|---|---|
| P2 | Conta desativada somente no AD pode conservar sessão por até 8 h. | Administração institucional/operação | risco declarado na spec; suspensão local para corte imediato; reavaliar com MFA/SSO futuro |
| P2 | Biblioteca nativa amplia build e supply chain. | Desenvolvimento/CI | versão e lock revisados; dependências de build removidas; scanner antes do QA |
| P2 | Privilégio da conta de serviço pode crescer fora do repositório. | Infraestrutura/gestor do diretório | prova de leitura mínima antes de produção e após cada mudança/rotação |
| P2 | Política de lockout e esquema podem mudar sem mudança de código. | Infraestrutura/operação | diagnóstico e homologação após alteração; configuração expressa; monitor de limite |
| P3 | Alertas podem confundir abuso com erro coletivo de digitação. | Operação/segurança | calibrar por agregados na homologação e revisar após 30 dias de uso |
| P3 | Rotação de `SECRET_KEY` reinicia a janela de throttle em curso. | Operação | executar em janela, observar picos e registrar no roteiro de rotação |

Não há P0/P1 aberto no desenho. Os parâmetros reais de ativação são gates obrigatórios, não risco
aceito nem valor presumido.

## Decisão

**APROVAR o plano para implementação.** O desenho mapeia as ameaças essenciais a controles e testes,
nega por padrão e não amplia autorização. Esta decisão não aprova QA ou produção: ambos permanecem
condicionados às evidências acima. Qualquer implementação que repita bind automaticamente, aceite
TLS não validado, grave credencial, use grupo como papel ou permita fallback reabre P1 e deve ser
segurada.

## Revisão da implementação — 09/12/2026

**Escopo revisto**: diff da feature, dependência e lock, imagem, CI, settings, migration, privilégios,
cliente LDAP, formulário, sessão, logs, comandos, testes PostgreSQL, `slapd` e navegador. A revisão
foi feita antes da suíte integral e não acessou o LDAP institucional.

### Resultado por prioridade

| Prioridade | Quantidade aberta | Decisão |
|---|---:|---|
| P0 | 0 | nenhum vazamento, bypass de autorização ou escrita destrutiva identificado |
| P1 | 0 | nenhum bloqueador para QA automatizado; produção e teste institucional continuam bloqueados |
| P2 | 4 | riscos institucionais mantidos como gate explícito da validação guiada |
| P3 | 2 | riscos operacionais documentados, sem ampliar a superfície de autenticação |

Os quatro P2 são os já previstos no desenho: sessão de até oito horas após desativação apenas no
diretório; supply chain nativa do `python-ldap`; possível crescimento externo do privilégio da conta
técnica; e mudança da política de lockout/esquema. Não foram aceitos silenciosamente: menor
privilégio, limites, cadeia de CA e estabilidade/não reutilização do `objectGUID` permanecem itens
obrigatórios de `validacao-guiada.md`.

Os P3 são a calibração de alertas e o reinício da janela de limitação quando `SECRET_KEY` gira. No
Docker Desktop, o compartilhamento 9p pode anunciar bits amplos para o arquivo secreto; a aplicação
exige que a montagem seja efetivamente somente leitura, e o Compose a monta com `:ro`.

### Evidências conferidas

- `python-ldap` está limitado a `>=3.4.8,<3.5`, com resolução e hashes no lock; headers e toolchain
  saem da imagem, enquanto `libldap` e SASL de runtime permanecem.
- Produção admite somente o caminho exato de `ProvedorLDAPIfes`, um único backend institucional,
  canal LDAPS/StartTLS validado, CA e segredo por arquivos não vazios, `objectGUID`, prazos e limites
  explícitos. A mesma barreira é relida em cada requisição.
- Senha da pessoa e segredo técnico não entram em sessão, banco, auditoria, resposta ou log. Login e
  origem viram HMAC-SHA-256 com contextos distintos antes da persistência.
- Reserva ocorre antes do LDAP sob dois advisory locks ordenados. A role de runtime tem apenas
  `INSERT`, `SELECT` e `DELETE` na tabela efêmera; `UPDATE` é recusado.
- O cliente usa LDAPv3, desliga referrals, escapa o filtro, limita a busca a duas linhas e três
  atributos, não repete bind da pessoa, compartilha deadline monotônico de dez segundos e fecha as
  conexões em `finally`.
- O formulário é same-origin, CSRF, estado aleatório de uso único ligado à sessão e TTL de dez
  minutos. Respostas não ecoam login/senha e não fazem fallback para demonstração.
- Testes com `slapd` descartável provaram LDAPS, StartTLS, CA recusada, ACL de leitura/escrita negada,
  busca ambígua, escape e identidade estável após renome. O Chromium provou a jornada LDAP completa,
  coexistência isolada, CSP e 375 px.
- Busca no conteúdo versionado não encontrou endpoint, DN ou senha fornecidos para o ambiente local;
  `.env` e o arquivo de senha estão ignorados, e o exemplo versionado permanece sintético.

### Decisão pós-implementação

**APROVAR para QA automatizado e preparação do teste guiado.** Não há P0/P1 aberto. Esta decisão
não autoriza conexão com o LDAP institucional, implantação ou tráfego de produção. O próximo gate é
T061: apresentar o roteiro e obter autorização explícita; qualquer falha de confiança, identidade
estável, menor privilégio ou lockout reabre P1 e interrompe a validação.

## Revisão da validação guiada — 14/12/2026

O usuário autorizou somente o teste guiado em homologação, sem implantação. O primeiro diagnóstico
oficial encerrou na etapa TLS com a categoria sanitizada `confianca_recusada`. A raiz usada pelo
servidor foi conferida criptograficamente contra a loja `Root` institucional do Windows, onde está
vigente até 2035, e exportada como certificado público para arquivo ignorado. A repetição aprovou
StartTLS, cadeia, validade e hostname, mas encerrou em `bind_tecnico/configuracao_recusada`. Depois
de o usuário atualizar o arquivo local de segredo, o diagnóstico oficial pelo Compose aprovou TLS,
bind técnico e acesso à base. Não houve credencial de pessoa ou tentativa de contornar a validação.

| Prioridade | Finding | Owner | Tratamento |
|---|---|---|---|
| Resolvido | Cadeia da CA institucional não estava disponível no contêiner. | Operação | Raiz obtida da loja confiável da máquina institucional, correspondência criptográfica verificada e bundle público montado somente para leitura. |
| Resolvido | Bind da conta técnica foi inicialmente recusado porque o arquivo de segredo montado ainda não tinha sido atualizado. | Responsável pela conta técnica | Segredo atualizado localmente sem exposição; diagnóstico oficial aprovou bind e acesso à base. |

Em 14/12/2026, o usuário confirmou a estabilidade/não reutilização do `objectGUID`, a leitura mínima
da conta técnica, a compatibilidade dos limites com a política de lockout e a existência das duas
contas designadas, sem expor identificadores ou credenciais.

**APROVAR a continuação dos casos guiados da T062 em homologação.** Não há P0/P1 aberto para esse
escopo. Produção, implantação e liberação de tráfego continuam fora do escopo e sem autorização.

