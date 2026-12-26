# Feature Specification: Autenticação institucional por LDAP direto

**Feature Branch**: `feat/186-autenticacao-ldap-institucional`

**Created**: 2026-12-08

**Status**: Implementada; validação guiada em homologação aceita em 2026-12-14, com o renome real
do caso 7 como pendência registrada em `validacao-guiada.md`. Mergeada (#601), sem implantação em produção.

**Input**: Integrar a entrada da gestão ao LDAP institucional por conexão direta, usando a conta de
serviço e a conectividade já disponíveis. Em homologação, preservar o seletor de identidade atual e
permitir que ele e a autenticação real sejam testados separadamente. Em produção, admitir somente a
autenticação LDAP, sem fallback. Esta especificação deriva do
[estudo pré-SDD e auditoria da demanda 186](../../doc/estudo-186-autenticacao-ldap-institucional-2026-12-08.md).

> **Identificadores definidos.** Esta spec define **FR-8800 a FR-8835**, **SC-3040 a SC-3050** e
> **UX-1090 a UX-1095**. Escrita como `184`, foi renumerada em 2026-12-14: o número já era da
> vaga acrescida e as faixas antigas (8475 a 8510 nos FR, 2951 a 2961 nos SC e 1046 a 1051 nos
> UX) colidiam com as da `183`. As novas ficam acima das maiores em uso na `main` (FR-8716,
> SC-3028 e UX-1084), sem sobrepor a reserva da `185`.

## Por que esta feature existe

A gestão já possui pessoa institucional, identidade externa estável, vínculos por unidade, papéis
locais, revogação, suspensão, troca de unidade e sessões com duração máxima e inatividade. O que
falta para uso em produção é provar, de forma real, que a pessoa é titular de uma conta
institucional.

As specs `002`, `075`, `106` e `107` prepararam essa fronteira e mantiveram a gestão fechada quando
não existe provedor institucional. Esta feature conclui a jornada: a pessoa informa sua credencial
na entrada da gestão, o LDAP institucional prova a identidade e o GPS continua decidindo o acesso
exclusivamente pelos vínculos locais já existentes.

LDAP não concede papel. Uma conta institucional válida sem vínculo pode entrar, mas encontra a tela
“Sem acesso”. Depois que uma pessoa autorizada concede um vínculo pela interface existente, a nova
permissão vale na requisição seguinte. Essa separação mantém a negação por padrão e evita transformar
grupos ou atributos do diretório em autorização implícita.

## Escopo e limites

### Dentro desta entrega

- entrada da gestão com login e senha institucionais, verificados por LDAP direto;
- associação da identidade autenticada à pessoa institucional já existente;
- coexistência explícita entre demonstração e LDAP em homologação;
- exclusividade do LDAP em produção, inclusive contra alteração de configuração em execução;
- proteção contra enumeração, repetição, força bruta, injeção, vazamento de credenciais e
  indisponibilidade do diretório;
- configuração segura, diagnóstico operacional e evidência de homologação contra o diretório real;
- preservação integral dos vínculos, papéis, suspensão, revogação e prazos de sessão já vigentes.

### Fora desta entrega

- autenticação do portal do candidato, que continua por código enviado ao e-mail;
- autenticação da API administrativa;
- autorização por grupos, unidades organizacionais ou atributos do LDAP;
- criação, recuperação, troca ou desbloqueio de senha institucional;
- autenticação multifator, OIDC, SAML, login único ou redirecionamento para provedor externo;
- administração do diretório, sincronização em lote de pessoas ou importação preventiva de contas;
- alteração dos papéis, telas de concessão, revogação ou suspensão já entregues;
- testes de carga, força bruta, bloqueio deliberado ou qualquer ensaio intrusivo contra o LDAP
  institucional.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — A pessoa entra com a conta institucional e recebe somente o acesso local concedido (Priority: P1)

Uma pessoa abre a gestão, escolhe a entrada institucional e informa seu login e sua senha. Se o
diretório confirmar a credencial, o GPS reconhece a pessoa pela identidade externa estável, inicia a
sessão e calcula os papéis pelos vínculos locais. Quem tem vínculo chega ao seu escopo; quem ainda não
tem vínculo vê “Sem acesso” e a orientação já existente.

**Why this priority**: é a capacidade que falta para a gestão sair do modo de demonstração e poder
ser usada em produção sem reabrir o modelo de autorização entregue pelas `106` e `107`.

**Independent Test**: em homologação, uma conta institucional ainda sem vínculo entra e vê “Sem
acesso”; um administrador concede o papel pela interface; na requisição seguinte, a mesma pessoa
entra no escopo concedido e pratica uma operação autorizada, sem manipulação de banco ou shell.

**Acceptance Scenarios**:

1. **Given** uma conta institucional válida e uma pessoa com vínculo vigente, **When** ela informa a
   credencial correta, **Then** entra na gestão com os papéis e o escopo calculados somente pelos
   vínculos locais.
2. **Given** uma conta institucional válida sem vínculo vigente, **When** ela entra, **Then** a
   identidade é reconhecida, mas nenhuma permissão é concedida e a tela “Sem acesso” é apresentada.
3. **Given** que um administrador concede um vínculo pela interface à pessoa sem acesso, **When** a
   pessoa faz a requisição seguinte, **Then** o novo vínculo passa a valer sem mudança no LDAP.
4. **Given** login inexistente, senha incorreta, conta sem condição de autenticar ou entrada
   malformada, **When** a pessoa tenta entrar, **Then** nada é autenticado e a resposta não revela
   qual condição ocorreu.
5. **Given** uma conta pertencente a grupos privilegiados no diretório, mas sem vínculo local,
   **When** ela entra, **Then** continua sem permissão no GPS.

---

### User Story 2 — A equipe homologa o comportamento atual e o LDAP no mesmo ambiente (Priority: P1)

Em homologação, a página de acesso oferece duas escolhas independentes quando ambas estiverem
configuradas: o seletor de identidade de demonstração, exatamente como funciona hoje, e a entrada
real pelo LDAP. A equipe usa o seletor para percorrer jornadas com identidades e papéis declarados e
usa o LDAP para validar conta, sessão, pessoa, vínculo, revogação e suspensão reais.

**Why this priority**: a equipe precisa continuar homologando todas as jornadas atuais enquanto
valida a autenticação que irá para produção. Misturar os dois modos tornaria o resultado inconclusivo.

**Independent Test**: no mesmo ambiente e pela mesma página de acesso, concluir uma jornada pelo
seletor e outra pelo LDAP; comprovar que a primeira não cria pessoa institucional e que a segunda não
herda nenhum papel declarado na demonstração.

**Acceptance Scenarios**:

1. **Given** homologação com seletor e LDAP configurados, **When** alguém abre a página de acesso,
   **Then** encontra as duas formas de entrada como escolhas explícitas.
2. **Given** uma entrada pelo seletor, **When** a jornada termina, **Then** o comportamento atual é
   preservado e nenhuma pessoa, identidade externa ou vínculo institucional é criado por esse modo.
3. **Given** uma entrada pelo LDAP, **When** a pessoa é autenticada, **Then** nenhum papel declarado
   pelo seletor é lido ou incorporado à sessão institucional.
4. **Given** que o LDAP está indisponível em homologação, **When** uma tentativa institucional falha,
   **Then** ela não muda de modo nem entra pela demonstração; o seletor permanece disponível apenas
   como escolha separada.
5. **Given** que somente um dos métodos está configurado em homologação, **When** a página abre,
   **Then** apenas esse método é oferecido e o outro não é simulado.

---

### User Story 3 — Produção aceita somente identidade provada pelo LDAP (Priority: P1)

Em produção, a única origem admitida para uma nova sessão de gestão é o LDAP institucional. O
seletor de demonstração, provedores de teste, senhas locais e qualquer outro caminho permanecem
fechados. Se o LDAP não estiver configurado de forma segura, a gestão continua indisponível.

**Why this priority**: manter a demonstração no código só é seguro se nenhuma configuração, sessão
antiga ou falha externa puder transformá-la em entrada de produção.

**Independent Test**: exercitar a matriz de produção com ausência do LDAP, seletor ligado, método de
teste, método local adicional, sessão de demonstração preexistente e configuração segura de LDAP;
somente o último caso permite autenticação.

**Acceptance Scenarios**:

1. **Given** produção com LDAP seguro configurado, **When** a pessoa abre a gestão, **Then** somente a
   entrada institucional é oferecida.
2. **Given** produção sem LDAP configurado, **When** alguém abre a gestão, **Then** recebe a
   indisponibilidade já prevista e nenhum método alternativo autentica.
3. **Given** produção com seletor, método de teste ou autenticação local habilitados, **When** a
   aplicação é iniciada, **Then** a configuração é recusada com diagnóstico operacional sem segredo.
4. **Given** uma sessão criada pela demonstração em outro ambiente, **When** ela chega a produção,
   **Then** é encerrada e não confere identidade nem permissão.
5. **Given** uma alteração de configuração depois da inicialização, **When** ela tenta habilitar a
   demonstração em produção, **Then** a requisição continua recusada.

---

### User Story 4 — Falhas de credencial ou do diretório são seguras e tratáveis (Priority: P2)

Quem erra a credencial recebe orientação neutra, sem descobrir se o login existe, está bloqueado ou
não pertence à população esperada. Repetições excessivas são limitadas antes de pressionar o
diretório. Se o LDAP estiver indisponível, novas entradas falham rapidamente e sem fallback, mas as
sessões institucionais já abertas continuam até o limite normal da sessão ou até suspensão local.

**Why this priority**: LDAP direto leva a senha institucional até a aplicação e pode bloquear contas
ou ocupar toda a capacidade do serviço se falhas e repetição não forem tratadas na fronteira.

**Independent Test**: comparar as respostas de conta inexistente, senha incorreta e conta impedida;
exceder o limite com pedidos concorrentes; tornar o diretório indisponível; conferir que nenhuma
senha ou identificador bruto aparece e que uma sessão já aberta ainda executa uma operação permitida.

**Acceptance Scenarios**:

1. **Given** conta inexistente, senha incorreta ou conta impedida, **When** a entrada é recusada,
   **Then** conteúdo, estado externo e orientação são equivalentes e não enumeram contas.
2. **Given** tentativas concorrentes acima do limite, **When** elas chegam, **Then** somente a
   quantidade admitida alcança o diretório e as demais recebem a mesma proteção de forma consistente.
3. **Given** diretório indisponível ou certificado inválido, **When** uma nova pessoa tenta entrar,
   **Then** a entrada falha em tempo limitado, sem revelar endereço, estrutura ou exceção do LDAP.
4. **Given** uma sessão institucional válida e o LDAP indisponível, **When** a pessoa usa a gestão,
   **Then** a sessão continua obedecendo aos vínculos, à suspensão e aos prazos locais.
5. **Given** uma saída solicitada pela própria pessoa, **When** ela confirma a ação, **Then** a sessão
   é invalidada no servidor e não pode ser reutilizada.

---

### User Story 5 — Mudanças cadastrais no diretório não trocam a autoria da pessoa (Priority: P2)

A pessoa pode ter login, nome ou e-mail alterados no diretório sem perder seus vínculos nem mudar a
autoria dos atos anteriores. O GPS a reconhece por um identificador institucional estável. Se esse
identificador não puder ser obtido de forma única, a entrada falha antes de criar ou associar pessoa.

**Why this priority**: uma associação errada é irreversível para a trilha dos atos administrativos;
nome, e-mail, login e endereço no diretório são atributos mutáveis e não podem definir identidade.

**Independent Test**: autenticar uma conta, alterar login, nome e e-mail mantendo o identificador
estável, autenticar de novo e comprovar a mesma pessoa, os mesmos vínculos e a mesma autoria; repetir
sem identificador ou com resultado ambíguo e comprovar a recusa sem gravação parcial.

**Acceptance Scenarios**:

1. **Given** uma pessoa que já entrou, **When** login, nome ou e-mail mudam e o identificador estável
   permanece, **Then** a entrada resolve a mesma pessoa, atualiza os dados correntes permitidos e
   preserva vínculos e autoria.
2. **Given** duas contas com o mesmo e-mail, **When** ambas entram, **Then** o e-mail não as associa e
   cada identificador estável resolve sua própria pessoa.
3. **Given** busca sem resultado único ou sem todos os atributos obrigatórios, **When** a credencial é
   apresentada, **Then** a entrada falha fechada e nenhuma associação parcial é criada.
4. **Given** duas tentativas simultâneas da primeira entrada da mesma identidade, **When** ambas
   terminam, **Then** existe uma só pessoa e uma só associação externa.

### Edge Cases

- Senha vazia é recusada antes de qualquer contato com o diretório; bind anônimo não prova identidade.
- Login com caracteres especiais, espaços, caixa diferente ou formato não admitido não altera o
  critério de busca nem permite injeção.
- Busca sem resultado, com mais de um resultado, com identificador ausente, repetido ou malformado
  falha antes do bind da pessoa e sem gravação parcial.
- Nome ou e-mail ausente não produz identidade incompleta; a resposta externa continua neutra.
- A conta de serviço pode autenticar e a credencial da pessoa falhar, ou o primeiro passo pode falhar;
  nenhum caso revela em qual etapa ocorreu o problema.
- O diretório pode ficar indisponível entre a localização da conta e a prova da senha; a tentativa
  inteira falha e não é repetida automaticamente.
- Certificado expirado, hostname divergente, cadeia não confiável ou tentativa de canal sem proteção
  são tratados como indisponibilidade segura, nunca como permissão para reduzir a proteção.
- Pedidos concorrentes para o mesmo login ou a mesma origem não ultrapassam o limite reservado.
- Conta desativada no LDAP depois da entrada pode conservar a sessão até o limite vigente; suspensão
  local continua encerrando todas as sessões imediatamente.
- Alterar grupos no LDAP não muda papéis no GPS, nem durante a sessão nem na entrada seguinte.
- A rotação da credencial da conta de serviço não muda identidades externas nem exige alteração de
  código ou de dados de pessoa.
- Uma sessão institucional aberta continua funcional durante indisponibilidade do LDAP; uma nova
  sessão não pode ser criada por fallback.
- O estado de entrada perde a validade dez minutos depois de emitido; expiração, repetição, ausência
  ou uso em outra sessão falham antes de qualquer contato com o diretório.
- Destino posterior à entrada só é aceito quando é interno e permitido; destino externo ou
  malformado leva à página segura padrão.
- Repetir o estado de uma entrada já concluída, usar estado de outra sessão ou omiti-lo não autentica.

## Requirements *(mandatory)*

### Functional Requirements

#### Entrada institucional e prova da credencial

- **FR-8800**: A página de acesso à gestão DEVE oferecer a entrada institucional quando o ambiente
  admitir o LDAP e a configuração necessária estiver completa.
- **FR-8801**: A entrada institucional DEVE receber login e senha pela própria página da gestão e
  comprovar a credencial diretamente no LDAP institucional; o GPS NÃO DEVE tratar senha local como
  alternativa nem encaminhar a credencial a outro método.
- **FR-8802**: A conta de serviço DEVE localizar exatamente uma conta institucional e ler somente os
  atributos necessários; a senha informada pela pessoa DEVE provar a titularidade dessa conta, e a
  conta de serviço NÃO PODE autenticar em nome da pessoa.
- **FR-8803**: Login e senha DEVEM ser enviados somente por operação de entrada protegida contra
  falsificação de requisição; cada tentativa DEVE usar estado imprevisível, ligado à sessão e de uso
  único, válido por no máximo 10 minutos desde a emissão. Estado ausente, divergente, expirado ou
  repetido NÃO PODE autenticar nem produzir contato com o LDAP.
- **FR-8804**: Senha vazia, login vazio ou formato não admitido DEVEM ser recusados antes de qualquer
  contato com o LDAP. Valores usados em busca DEVEM ser tratados como dados e NÃO PODEM alterar o
  critério da consulta.
- **FR-8805**: A busca DEVE produzir exatamente uma conta com identificador estável, nome e e-mail
  válidos. Resultado ausente, múltiplo, incompleto ou ambíguo DEVE falhar fechado, sem criar pessoa,
  identidade ou sessão parcial.
- **FR-8806**: Login inexistente, senha incorreta, conta impedida e conta que não possa ser admitida
  DEVEM produzir a mesma resposta externa, sem revelar existência, estado, base, grupo ou etapa da
  falha.
- **FR-8807**: Indisponibilidade, timeout ou falha de confiança no LDAP DEVE recusar nova entrada em
  tempo limitado, sem fallback e com mensagem operacional compreensível que não exponha endereço,
  estrutura, conta técnica ou exceção interna. Conexão, proteção do canal, bind técnico, busca,
  eventual failover anterior à prova da senha e bind da pessoa DEVEM compartilhar um único prazo
  total de no máximo 10 segundos por ação humana.
- **FR-8808**: O sistema NÃO DEVE repetir automaticamente uma prova de senha que falhou ou ficou sem
  resposta. Eventual nova tentativa depende de nova ação da pessoa e obedece aos mesmos limites.

#### Identidade, autorização e sessão

- **FR-8809**: A identidade externa DEVE usar um identificador do diretório demonstrado como estável,
  único e não reutilizável. Login, nome, e-mail e endereço da conta no diretório NÃO PODEM associar
  pessoas. Em produção, o atributo aprovado na homologação NÃO PODE ser trocado apenas por
  configuração; qualquer troca exige nova especificação, análise de migração e revisão de segurança.
- **FR-8810**: Entradas posteriores com o mesmo identificador estável DEVEM resolver a mesma pessoa,
  preservar vínculos e autoria e atualizar somente nome e e-mail correntes conforme as regras já
  existentes. Primeiras entradas concorrentes NÃO PODEM criar duplicidade.
- **FR-8811**: O LDAP DEVE somente autenticar. Grupo, unidade organizacional, cargo ou qualquer outro
  atributo do diretório NÃO PODE conceder, revogar, ampliar ou reduzir papel no GPS.
- **FR-8812**: Toda autorização DEVE continuar derivada dos vínculos locais vigentes, no backend e no
  escopo da unidade. Pessoa autenticada sem vínculo DEVE ver “Sem acesso”; revogação e suspensão
  locais DEVEM continuar valendo na requisição seguinte.
- **FR-8813**: A entrada bem-sucedida DEVE trocar o identificador da sessão, descartar o estado de
  entrada, registrar a origem institucional e obedecer à duração máxima de 8 horas e ao limite de 30
  minutos de inatividade já vigentes.
- **FR-8814**: Uma sessão institucional já aberta NÃO DEVE depender de consulta ao LDAP a cada
  requisição. Desativação apenas no diretório pode valer no máximo até o fim da sessão vigente;
  suspensão local DEVE continuar encerrando todas as sessões imediatamente.
- **FR-8815**: Sair DEVE continuar sendo operação confirmada, protegida contra falsificação de
  requisição e capaz de invalidar a sessão no servidor.

#### Modos por ambiente

- **FR-8816**: Homologação DEVE permitir que o seletor de identidade atual e o LDAP real estejam
  disponíveis simultaneamente na mesma página, quando ambos estiverem configurados, como escolhas
  explícitas e independentes.
- **FR-8817**: A entrada por demonstração em homologação DEVE preservar o comportamento atual e NÃO
  PODE criar pessoa, identidade externa ou vínculo institucional. A entrada por LDAP NÃO PODE ler
  identidade, papel ou unidade declarados pelo seletor.
- **FR-8818**: Falha ou indisponibilidade do LDAP NÃO PODE transformar uma tentativa institucional em
  entrada pela demonstração, por senha local, por método de teste nem por qualquer outro fallback.
- **FR-8819**: Produção DEVE admitir somente LDAP institucional com configuração segura. A aplicação
  DEVE recusar iniciar com seletor de demonstração, provedor de teste, autenticação local adicional,
  canal LDAP sem proteção, validação de certificado desabilitada ou configuração obrigatória ausente.
- **FR-8820**: As barreiras de produção DEVEM valer também em cada requisição. Habilitar o seletor em
  execução, apresentar sessão de demonstração preexistente ou remover o LDAP NÃO PODE produzir
  identidade válida.
- **FR-8821**: Produção sem LDAP institucional disponível como método configurado DEVE manter a
  gestão indisponível e NÃO PODE liberar outro caminho de entrada.

#### Proteção de credenciais, diretório e operação

- **FR-8822**: O canal até o LDAP DEVE proteger a credencial, validar a cadeia de confiança e o nome
  do serviço e recusar redução de proteção. O canal do navegador até a gestão DEVE permanecer
  protegido pela configuração de produção já exigida.
- **FR-8823**: A conta de serviço DEVE possuir somente leitura sobre a população e os atributos
  necessários à autenticação. Ela NÃO PODE autorizar ações, alterar o diretório nem ler atributos
  sem finalidade nesta feature. A entrega DEVE provar localmente a recusa de escrita e a lista exata
  de atributos solicitados; no diretório institucional, o menor privilégio DEVE ser confirmado por
  evidência do responsável, sem ensaio de escrita.
- **FR-8824**: O segredo da conta de serviço DEVE ter origem externa ao repositório, separação por
  ambiente, rotação documentada e acesso restrito. Seu valor NÃO PODE aparecer em interface, sessão,
  banco, log, auditoria, diagnóstico ou evidência.
- **FR-8825**: A senha da pessoa NÃO PODE ser persistida, copiada para sessão, incluída em exceção,
  log, auditoria, métrica, diagnóstico, resposta ou evidência. Depois da tentativa, ela NÃO PODE ser
  usada para nenhuma finalidade além da prova de identidade em curso.
- **FR-8826**: Tentativas de entrada DEVEM ter limitação persistente e atômica, simultaneamente por
  resumo não reversível do login normalizado e por origem de rede confiável, com parâmetros alinhados
  à política de bloqueio do diretório. Login e origem brutos NÃO PODEM ser guardados nesse controle.
- **FR-8827**: Pedidos concorrentes DEVEM reservar o limite antes do contato com o LDAP, de modo que
  a quantidade de provas de senha nunca exceda a cota disponível. Cabeçalho de origem não confiável
  NÃO PODE contornar nem concentrar indevidamente o limite.
- **FR-8828**: Os registros mínimos usados para limitar tentativas DEVEM expirar automaticamente
  quando perderem sua finalidade e NÃO PODEM ser usados para histórico de presença ou perfil de uso.
  A consulta DEVE ignorá-los imediatamente ao fim da janela, e a liberação de produção DEVE ficar
  bloqueada até existir limpeza diária agendada e alerta para falha ou crescimento anormal.
- **FR-8829**: Entradas bem-sucedidas, bloqueios pelo limite, indisponibilidade do diretório e falhas
  de configuração DEVEM ser observáveis com instante e correlação suficientes, sem senha, segredo,
  login bruto, endereço bruto, nome, e-mail, DN completo ou resposta integral do LDAP.
- **FR-8830**: Erros vindos do LDAP DEVEM ser traduzidos para categorias controladas. Resposta ao
  usuário e registro técnico NÃO PODEM expor endpoint, base, filtro, DN, atributo, stack trace ou
  conteúdo injetável devolvido pelo serviço.
- **FR-8831**: A implantação DEVE poder verificar conectividade, proteção do canal e autenticação da
  conta de serviço sem usar senha de pessoa real e sem imprimir segredo ou dado pessoal. A
  indisponibilidade do LDAP NÃO DEVE declarar indisponíveis as sessões já abertas.

#### Validação da integração e compatibilidade

- **FR-8832**: Antes da primeira entrada real, a homologação DEVE comprovar, com dados mascarados, que
  o atributo escolhido para identidade é estável, único e não reutilizável e que nome e e-mail
  correspondem à pessoa esperada. Presença e estabilidade DEVEM ser exercitadas com conta designada;
  unicidade e não reutilização DEVEM ser sustentadas por documentação do esquema ou declaração do
  responsável institucional pelo diretório, sem varrer o diretório, excluir ou recriar conta.
- **FR-8833**: A homologação contra o LDAP institucional DEVE usar contas de teste designadas para os
  casos válido, credencial inválida, conta impedida e alteração de login, nome ou e-mail, sem guardar
  credencial real em código, automação, CI ou evidência.
- **FR-8834**: A validação externa DEVE respeitar os limites autorizados: NÃO PODE executar carga,
  força bruta, bloqueio deliberado, varredura de diretório ou leitura de atributos além dos exigidos.
- **FR-8835**: A entrega DEVE preservar sem regressão o seletor de homologação, a administração de
  acessos, a suspensão, a revogação, a troca de unidade, a trilha e todas as recusas de produção das
  specs `075`, `106` e `107`.

### Requisitos de experiência

- **UX-1090**: A página de acesso DEVE distinguir “Entrar com conta institucional” de “Acessar
  ambiente de demonstração” e explicar, em homologação, a finalidade de cada escolha sem apresentar
  a demonstração como alternativa a uma falha do LDAP.
- **UX-1091**: O formulário institucional DEVE ter rótulos programaticamente associados, ordem de
  teclado lógica, indicação de campo obrigatório, foco no primeiro erro e suporte ao preenchimento
  seguro por gerenciador de senhas.
- **UX-1092**: A senha DEVE permanecer mascarada por padrão e NÃO PODE reaparecer no formulário,
  URL, histórico, confirmação, mensagem ou página de erro.
- **UX-1093**: Erros de login DEVEM usar mensagem neutra e acionável, sem dizer se a conta existe,
  está bloqueada, desativada, fora de grupo ou com senha incorreta.
- **UX-1094**: Indisponibilidade do serviço institucional DEVE ser distinguida de erro de digitação
  apenas para orientar nova tentativa posterior, sem revelar detalhe do diretório e sem oferecer
  fallback.
- **UX-1095**: A entrada institucional, seus erros e a escolha entre métodos em homologação DEVEM ser
  utilizáveis exclusivamente por teclado, sem rolagem horizontal a 375 px e sem depender apenas de
  cor, ícone ou posição para comunicar estado.

### Key Entities

- **Pessoa institucional**: identidade interna opaca que pratica atos e conserva vínculos e autoria;
  já existe e não recebe senha local utilizável.
- **Identidade externa**: associação imutável entre a pessoa, o provedor institucional e o
  identificador estável do diretório. Login, nome, e-mail e DN não formam sua chave.
- **Vínculo de acesso**: autorização local por pessoa, unidade e papel, com vigência e trilha. Não é
  criado nem alterado pelo LDAP.
- **Sessão institucional**: sessão originada por autenticação LDAP, sujeita aos prazos, à suspensão e
  à revogação locais e identificável como origem distinta da demonstração.
- **Estado de entrada**: prova temporária, imprevisível e de uso único que liga o formulário à sessão
  que iniciou a autenticação e impede repetição ou troca de contexto.
- **Reserva de tentativa**: registro mínimo e temporário que limita contatos com o diretório por
  login resumido e origem confiável, sem conservar credencial nem identificador bruto.

### Avaliação de proteção de dados

A finalidade é autenticar pessoas que usam a gestão e impedir abuso dessa fronteira. O LDAP fornece
somente identificador estável, nome e e-mail, dados que a pessoa institucional já possui no GPS; a
feature não sincroniza o diretório nem coleta contas que nunca tentaram entrar. Senhas não são
retidas. O controle de tentativas conserva apenas resumos mínimos e temporários. Logs e evidências
usam correlação sem identificador pessoal bruto. O acesso a nome, e-mail, vínculos e trilha continua
limitado pelas permissões locais já especificadas.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-3040**: Em 100% da matriz de autenticação exercitada — credencial válida, inválida, vazia,
  conta inexistente, impedida, resposta ambígua e atributo obrigatório ausente — somente a conta
  válida e completa inicia sessão.
- **SC-3041**: Em homologação, as duas jornadas completas, demonstração e LDAP, partem da mesma página
  e terminam com suas origens corretas, sem criação ou leitura cruzada de identidade e papéis.
- **SC-3042**: Em 100% das configurações de produção exercitadas, somente o LDAP seguro autentica;
  seletor, sessão de demonstração, método de teste, senha local e backend adicional produzem zero
  entradas válidas.
- **SC-3043**: Uma pessoa com credencial válida e vínculo vigente chega da página de acesso ao seu
  escopo em uma única submissão de credencial e sem ação externa à interface.
- **SC-3044**: Uma pessoa com credencial válida e sem vínculo chega à tela “Sem acesso”, recebe um
  vínculo pela interface existente e passa a ter a nova permissão na primeira requisição seguinte.
- **SC-3045**: Senha institucional, segredo da conta de serviço, login bruto e endereço de rede bruto
  aparecem zero vezes em banco, sessão, log, auditoria, diagnóstico, resposta e evidência de teste.
- **SC-3046**: Sob tentativas concorrentes, 100% dos contatos com o diretório respeitam a cota
  disponível; nenhuma corrida produz tentativa adicional nem bloqueio perdido.
- **SC-3047**: Quando o LDAP não responde, uma nova entrada recebe orientação segura em no máximo 10
  segundos desde a submissão, inclusive com todos os endpoints configurados indisponíveis, e 100%
  das sessões institucionais ainda válidas continuam operando segundo os controles locais.
- **SC-3048**: Em 100% dos casos de mudança de login, nome ou e-mail com identificador estável, a
  segunda entrada resolve a mesma pessoa e preserva vínculos e autoria.
- **SC-3049**: A jornada completa pelo navegador prova entrada LDAP, “Sem acesso”, concessão local,
  acesso autorizado, revogação, suspensão e saída sem banco, shell ou canal alheio ao usuário.
- **SC-3050**: A suíte de regressão das specs `075`, `106` e `107` permanece integralmente aprovada,
  incluindo as recusas de produção e a jornada atual do seletor.

## Assumptions

- A integração é LDAP direto. Já existe conta de serviço e a rede destinada à aplicação alcança o
  diretório institucional; esses pontos foram confirmados pelo usuário em 08/12/2026.
- Endpoint, modo de canal protegido, cadeia de confiança, bases, filtros, formato do login, atributo
  estável, atributos de nome/e-mail, redundância, tempos-limite e política de bloqueio serão
  comprovados no `research.md` e definidos no plano, sem publicar valores sensíveis.
- `objectGUID` é o atributo candidato para produção. Ele só se torna a constante admitida depois da
  prova guiada; se a prova falhar, a especificação e o desenho devem ser revistos antes de qualquer
  implantação.
- Toda conta institucional capaz de concluir a autenticação pode ser reconhecida como pessoa; ter
  acesso à gestão continua dependendo exclusivamente de vínculo local vigente.
- A conta de serviço possui ou receberá leitura somente sobre a base e os atributos mínimos; nenhuma
  ampliação de privilégio está autorizada por esta spec.
- A aplicação continuará atrás do canal web seguro exigido para produção. Configuração do proxy e
  certificados do navegador não muda nesta feature.
- Permanecem os prazos já adotados pela `107`: 8 horas de duração máxima e 30 minutos de inatividade.
  Por isso, uma conta desativada somente no LDAP pode conservar uma sessão por até 8 horas; suspensão
  local é o controle imediato.
- A escolha de biblioteca, empacotamento, imagem, nomes de configuração e estrutura de módulos é
  decisão do plano técnico, não desta especificação.

