# Pesquisa: autenticação institucional por LDAP direto

As decisões abaixo fecham a pesquisa técnica da feature. URI, base, conta de serviço, cadeia de
confiança, formato do login e limites reais não são decisões de código: são parâmetros da
implantação, cuja evidência mascarada é obrigatória antes da primeira entrada institucional.

## D-001 — Provedor próprio sobre `python-ldap`

**Decisão**: implementar `ProvedorLDAPIfes` sobre `python-ldap>=3.4.8,<3.5`, encapsulado atrás do
contrato de identidade institucional já existente. O `BackendInstitucional` continua sendo o único
backend do Django e continua recebendo apenas `IdentidadeAutenticada`.

**Por quê**:

- a versão 3.4.8 é estável, declara Python 3.13 e contém as correções de escape das versões 3.4.5+;
- a biblioteca expõe diretamente TLS, timeout de rede, timeout de operação, busca com limite e
  escape de filtro;
- a integração precisa de um cliente LDAP, não de outro modelo de usuário, grupos ou permissões;
- o adaptador pequeno preserva a identidade interna opaca e toda a autorização local das `106` e
  `107`.

**Alternativas consideradas**:

- `django-auth-ldap` 5.4.0: rejeitado como backend. Ele autentica diretamente no Django, atualiza o
  usuário e oferece espelhamento de grupos/permissões, reabrindo as decisões mais sensíveis da
  `106`; sua dependência útil continua sendo `python-ldap`;
- `ldap3` 2.9.1: rejeitado. É portátil e puro Python, mas a versão estável pública permanece de
  2021; para uma fronteira de senha institucional, a portabilidade não compensa a linha estável
  antiga;
- implementação de LDAP no projeto: rejeitada; protocolo, BER, TLS e escape não são escopo do GPS.

Fontes: [PyPI — python-ldap](https://pypi.org/project/python-ldap/),
[documentação do python-ldap](https://www.python-ldap.org/en/latest/),
[PyPI — django-auth-ldap](https://pypi.org/project/django-auth-ldap/),
[permissões do django-auth-ldap](https://django-auth-ldap.readthedocs.io/en/stable/permissions.html)
e [PyPI — ldap3](https://pypi.org/project/ldap3/).

## D-002 — Busca pela conta de serviço e prova por bind da pessoa

**Decisão**: cada tentativa admitida usa duas conexões curtas e independentes:

1. conexão protegida, bind da conta de serviço e busca de exatamente uma conta pelo login;
2. nova conexão ao mesmo endpoint e bind simples com o DN retornado e a senha informada.

Somente depois do segundo bind o provedor produz `IdentidadeAutenticada`. As conexões são sempre
fechadas em `finally`; não há pool, conexão global nem senha conservada. A conta técnica lê apenas
DN, identificador estável, nome e e-mail. Ela nunca autentica em nome da pessoa.

**Por quê**: construir DN a partir do login é frágil a renome e injeção; buscar com privilégio
somente de leitura resolve o DN real. Separar as conexões impede que um bind de pessoa altere o
estado autenticado de uma conexão compartilhada e simplifica rotação e concorrência.

**Alternativas consideradas**:

- bind direto com UPN: rejeitado como único desenho; não entrega os atributos estáveis necessários
  e depende do formato exato do login;
- conexão persistente da conta de serviço: adiada; economiza um bind só na entrada, mas cria estado
  compartilhado entre threads, reconexão, rotação e risco de uso depois de bind parcial;
- uma conexão que troca da conta técnica para a pessoa: rejeitada; mistura estados e deixa mais
  difícil provar limpeza e concorrência.

## D-003 — Sem repetição automática da senha; failover somente antes do bind da pessoa

**Decisão**: usar conexão simples, não `ReconnectLDAPObject`. Os endpoints configurados são
tentados em ordem somente durante a fase técnica de conexão, TLS, bind de serviço e busca. Escolhido
um endpoint e iniciado o bind da pessoa, timeout, queda ou resposta inconclusiva encerram a
tentativa; a senha não é repetida automaticamente em outro controlador.

**Por quê**: uma repetição invisível pode consumir duas tentativas da política de bloqueio do AD e
contradiz a FR-8483. O failover continua útil para indisponibilidade detectada antes de usar a senha.

**Alternativas consideradas**:

- reconexão automática da biblioteca: rejeitada porque também pode repetir operação de bind;
- repetir o bind da pessoa em todos os controladores: rejeitado por risco de bloqueio e por tornar
  uma ação humana em várias provas de senha.

Fonte: [referência de `ReconnectLDAPObject`](https://www.python-ldap.org/en/latest/reference/ldap.html).

## D-004 — TLS obrigatório, configuração aplicada por conexão e timeouts separados

**Decisão**: aceitar `ldaps` ou `starttls`, sempre com LDAPv3, validação obrigatória da cadeia e do
hostname e arquivo de CA declarado. Cada conexão aplica CA, exigência de certificado e novo contexto
TLS antes do bind. Referências automáticas são desabilitadas. Há timeout positivo de conexão e
timeout positivo de operação; busca usa limite de dois resultados e solicita somente os quatro
atributos necessários.

Cada submissão cria um deadline monotônico único de 10 segundos. Todas as conexões, negociações,
binds, buscas e tentativas de endpoint anteriores ao bind da pessoa recebem no máximo o tempo ainda
restante. O timeout individual configurado pode encurtar uma etapa, nunca ampliar o prazo total.

Produção recusa: URI sem o modo protegido correspondente, CA ausente, validação desabilitada,
timeout ausente/não positivo ou mistura de esquemas incompatíveis. O boot valida estrutura e
arquivos, mas não acessa a rede.

**Por quê**: `python-ldap` não materializa todas as opções TLS até `OPT_X_TLS_NEWCTX`; deixar os
timeouts ilimitados permite que uma oscilação ocupe os workers. Duas linhas da busca são suficientes
para distinguir resultado único de ambíguo.

Fontes: [TLS no python-ldap](https://www.python-ldap.org/en/latest/reference/ldap.html),
[instalação do python-ldap](https://www.python-ldap.org/en/latest/installing.html) e
[RFC 4513](https://www.rfc-editor.org/rfc/rfc4513).

## D-005 — Filtro escapado, login normalizado e senha vazia recusada localmente

**Decisão**: normalizar o login por remoção de espaços externos, NFKC e `casefold`, impor tamanho e
rejeitar controles/NUL. O filtro configurado contém exatamente um marcador de login e é composto
somente por `ldap.filter.filter_format`, nunca por interpolação livre. Base, nomes de atributos e
filtro vêm da configuração validada, não do pedido. Senha vazia é recusada antes de reservar conexão.

**Por quê**: filtros LDAP não têm parâmetros no sentido de SQL; o escape de RFC 4515 é a fronteira.
Um bind com nome não vazio e senha vazia pode estabelecer autorização anônima em alguns servidores
e não prova identidade.

**Alternativas consideradas**:

- allowlist ASCII rígida: rejeitada até a homologação provar o formato institucional; o escape
  correto e a rejeição de controles protegem sem recusar login legítimo;
- DN construído do login: rejeitado; exigiria escape distinto de RFC 4514 e quebraria com renome.

Fontes: [filtros do python-ldap](https://www.python-ldap.org/en/latest/reference/ldap-filter.html) e
[OWASP LDAP Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LDAP_Injection_Prevention_Cheat_Sheet.html).

## D-006 — Identidade externa é o valor binário estável, codificado de forma opaca

**Decisão**: o atributo de identidade é configurado e precisa ser demonstrado como único, estável e
não reutilizável. Para o AD institucional, a candidata é `objectGUID`. O provedor transforma os bytes
exatos do atributo em Base64 URL-safe sem preenchimento e usa o provedor fixo `ifes-ad`; não grava
login, DN, nome ou e-mail como chave. A configuração do atributo e o nome do provedor tornam-se
imutáveis depois da primeira ativação.

Homologação mantém o nome do atributo configurável para a prova. Depois do teste guiado, produção
aceita somente `objectGUID` como constante do provedor; se ele não for aprovado, spec e desenho são
revistos antes da implantação. Uma mudança futura exige código, migração analisada e revisão de
segurança — não uma variável trocada em execução nem consulta ao banco no import de settings.

**Por quê**: codificar os bytes evita erro de endianess e mantém o identificador opaco. A Microsoft
documenta que `objectGUID` é único, somente leitura e permanece ao renomear ou mover o objeto. A
prova no diretório do Ifes continua obrigatória porque a aplicação não deve inferir o esquema local.

**Alternativas consideradas**:

- UPN, `sAMAccountName`, e-mail ou DN: rejeitados porque são nomes mutáveis;
- `objectSid`: rejeitado como primeira opção porque pode mudar em movimentação entre domínios;
- texto UUID convertido por endianess: rejeitado; não entrega ganho para o GPS e cria mais uma
  interpretação do valor binário.

Fontes: [Object Names and Identities](https://learn.microsoft.com/en-us/windows/win32/ad/object-names-and-identities),
[comportamento de `objectGUID`](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-adts/dd4dc725-021b-4c8c-a44a-49b3235836b7)
e [atributo `objectGUID`](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-ada3/937eb5c6-f6b3-4652-a276-5d6bb8979658).

## D-007 — Formulário direto como modo do adaptador existente

**Decisão**: acrescentar ao contrato do provedor o modo `credenciais`. Para esse modo:

- `GET /gestao/entrar/institucional` cria o estado e renderiza o formulário;
- `POST` na mesma rota recebe CSRF, estado, login e senha;
- a gestão remove e compara o estado antes do LDAP;
- falha de credencial renderiza o formulário com novo estado; sucesso chama
  `identidade.entrar_institucional` já existente.

O modo de redirecionamento e `/retorno` permanecem para os provedores simulados da suíte e para a
regressão das `106`/`107`; produção admite somente a classe LDAP. A view nova fica em módulo próprio,
e a página de escolha existente apenas aponta para ela.

**Por quê**: mantém o contrato e a suíte existentes, sem fazer o provedor renderizar template nem
trocar o backend. POST na própria rota evita chamar de “retorno” uma submissão local de senha.

**Alternativas consideradas**:

- substituir todo o contrato pelo LDAP: rejeitado por regressão desnecessária na fronteira já
  provada;
- renderizar a tela dentro do provedor: rejeitado por misturar integração e interface;
- enviar senha a `authenticate(username=..., password=...)`: rejeitado porque reabre backend local.

## D-008 — Limite atômico por reservas efêmeras e advisory locks

**Decisão**: criar `ReservaDeTentativaInstitucional(login_resumo, origem_resumo, reservada_em)`,
não append-only e sem resultado da autenticação. Os dois resumos usam HMAC-SHA-256 com a chave
secreta da aplicação e finalidades distintas. Antes do LDAP, uma transação:

1. adquire dois advisory locks derivados dos resumos, em ordem determinística;
2. conta reservas na janela para login e origem;
3. insere uma reserva somente quando ambos ainda têm cota.

Os limites e a janela têm defaults conservadores fora de produção e são obrigatórios em produção,
alinhados à política real de bloqueio. Registros fora da janela deixam de contar imediatamente e
são eliminados por comando idempotente. Pedidos recusados pelo teto geram log estruturado, não linha
com identificador bruto.

**Por quê**: o cache padrão do Django é por processo e não impõe limite entre workers. Contar e
inserir sem serialização perde a corrida. Uma linha por reserva permite janela deslizante e limpeza
sem manter histórico de presença.

**Alternativas consideradas**:

- reutilizar `DesafioDeAcesso` do candidato: rejeitado; finalidade, dados e ciclo de vida são outros;
- contador em cache: rejeitado sem serviço compartilhado e atomicidade demonstrável;
- contador único por login: rejeitado porque permite abuso distribuído ou bloqueio deliberado;
- SHA-256 sem chave: rejeitado; logins e endereços têm espaço pequeno e seriam reversíveis por
  dicionário.

## D-009 — A origem confiável reutiliza a decisão de proxy do portal

**Decisão**: extrair a leitura da origem para módulo compartilhado. Sem proxy confiável, usar
`REMOTE_ADDR` e ignorar `X-Forwarded-For`; com a marca já obrigatória de proxy, usar o primeiro valor
normalizado do cabeçalho que o proxy sobrescreve. O portal passa a chamar o mesmo helper sem mudar
comportamento.

**Por quê**: criar uma segunda interpretação de proxy permitiria que o portal e a gestão vissem
origens diferentes. Confiar no cabeçalho sem a marca permitiria contornar o teto.

**Alternativas consideradas**:

- confiar sempre em `X-Forwarded-For`: rejeitado por forja direta;
- usar somente `REMOTE_ADDR`: rejeitado porque concentraria todos atrás do proxy numa origem.

## D-010 — Segredo por arquivo e configuração validada sem conexão no boot

**Decisão**: o DN técnico pode vir da configuração; a senha vem exclusivamente de arquivo montado,
lido no momento da conexão, sem cache permanente. Arquivo ausente, vazio, amplo demais ou ilegível
recusa a configuração/uso. Valores estruturais são validados no boot de produção; rede, TLS e bind
são verificados pelo comando `verificar_ldap_institucional`, nunca pelo import, boot ou `/readiness`.

**Por quê**: arquivo montado permite rotação sem valor no ambiente, log de processo ou repositório.
Não acoplar readiness ao diretório preserva sessões abertas e evita ciclo de reinício quando o AD
oscila.

**Alternativas consideradas**:

- senha no `.env`: rejeitada; o repositório já trata arquivos de credencial como origem externa;
- ler uma vez no import: rejeitado por rotação e por falhar antes de diagnóstico compreensível;
- consultar LDAP no boot/readiness: rejeitado por transformar dependência externa em reinício.

## D-011 — Dependência nativa construída de forma reproduzível

**Decisão**: o lock fixa `python-ldap` e transitivas. O Docker instala compilador e headers somente
na mesma camada que executa o primeiro `uv sync`, preserva `libldap`/`libsasl` de runtime e remove
pacotes de build e índices antes de fechar a camada. O CI instala os pré-requisitos antes de cada
`uv sync`; a fatia de integração também instala `slapd` e `ldap-utils` para o ensaio local.

Desenvolvimento nativo no Windows não é caminho suportado para o cliente LDAP; usar Docker ou WSL.

**Por quê**: o projeto publica somente sdist, sem wheel oficial; Debian exige compilador,
`libldap2-dev`, `libsasl2-dev` e headers do Python. Deixar toolchain na imagem aumenta tamanho e
superfície sem necessidade em execução.

Fonte: [instalação do python-ldap](https://www.python-ldap.org/en/latest/installing.html).

## D-012 — Três níveis de prova, sem credencial real no CI

**Decisão**:

1. cliente falso prova categorias, limpeza, redaction, fluxo e todos os casos sem rede;
2. `slapd` local e descartável, com CA/certificado sintéticos, prova TLS, escape, busca única, binds,
   deadline global, fechamento da conexão, solicitação exata dos quatro atributos e ACL que recusa
   escrita no CI;
3. homologação na rede da aplicação prova esquema e política do AD do Ifes com contas designadas.

No terceiro nível não se tenta escrever nem excluir conta. O responsável institucional fornece
evidência mascarada de leitura mínima, ausência de escrita, unicidade e não reutilização do
identificador; a conta designada prova presença e estabilidade após renome/movimento.

Nenhuma senha real entra no repositório, CI ou captura. Ensaios de força bruta, carga ou bloqueio
deliberado não são executados.

**Por quê**: mock não prova protocolo/TLS; OpenLDAP local não prova `objectGUID`, lockout ou esquema
do Ifes. Os três níveis têm finalidades distintas e complementares.

## D-013 — Observabilidade por categorias e diagnóstico sem PII

**Decisão**: logs estruturados registram correlação, operação, categoria (`credencial_recusada`,
`limite`, `indisponivel`, `tls`, `configuracao`) e prefixos de resumos quando necessário. Nunca
registram login, origem, DN, nome, e-mail, senha, segredo, filtro efetivo ou exceção integral.

`verificar_ldap_institucional` visita cada endpoint, confere TLS e bind técnico e faz busca de base
sem atributos de pessoa. A saída nomeia somente “endpoint 1”, etapa e categoria. O comando retorna
código não zero se qualquer requisito falhar.

**Por quê**: a operação precisa distinguir credencial ruim de infraestrutura sem transformar logs
em diretório paralelo. O diagnóstico separado permite evidência segura e não muda readiness.

## Parâmetros de ativação, não clarificações de desenho

O plano está fechado. Estes valores serão obtidos e comprovados em homologação; produção não inicia
com o provedor LDAP sem todos eles:

| Parâmetro | Evidência exigida |
|---|---|
| endpoints e ordem | DNS/TCP/TLS a partir da rede da aplicação; cada endpoint testado |
| modo TLS e CA | cadeia e hostname válidos; CA inválida recusada |
| base e filtro | login de teste retorna exatamente uma conta; caracteres especiais não mudam filtro |
| identificador | valor presente e imutável a renome/movimento na conta designada; documentação/declaração institucional de unicidade e não reutilização sem varredura/exclusão |
| nome e e-mail | atributos mínimos correspondem à conta de teste |
| conta de serviço | quatro atributos exatos e escrita recusada no `slapd`; declaração institucional de leitura mínima e ausência de escrita, sem ensaio real |
| bloqueio e limites | teto do GPS fica abaixo da política institucional e funciona sob concorrência |
| timeouts | falha total com todos os endpoints em até 10 segundos sem repetir senha |
| rotação | arquivo trocado sem valor em log/repositório e sem alterar identidade |

