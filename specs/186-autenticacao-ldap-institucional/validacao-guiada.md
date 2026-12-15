# Validação guiada — LDAP institucional

**Estado:** concluída em 14/12/2026 com **aceite** do usuário: casos 1 a 6 e 8 a 10 aprovados;
caso 7 aprovado na presença do identificador, com o renome/movimento real como pendência
registrada; achado A-186-01 corrigido. Sem implantação.  
**Gate:** nenhuma chamada ao LDAP institucional pode ocorrer antes de autorização explícita do
usuário depois da apresentação deste roteiro. Nenhuma implantação ou liberação de tráfego integra
esta validação.

## Responsáveis e pré-condições

- [x] Responsável funcional pela homologação identificado: usuário responsável pela demanda.
- [x] Responsável pelo diretório e pela conta técnica identificado por declaração do usuário.
- [x] Operador da aplicação e pessoa que interromperá o ensaio identificados: usuário e agente.
- [x] Ambiente de homologação na rede autorizada, sem tráfego de produção.
- [x] Seletor de demonstração e LDAP visíveis como métodos distintos: “Entrar com a conta
  institucional” e “Acessar ambiente de demonstração”, conferidos em captura do usuário.
- [x] CA institucional confiável e segredo montados por arquivo somente leitura; a raiz foi
  exportada da loja `Root` institucional do Windows para arquivo ignorado e validou cadeia,
  validade e hostname no cliente da aplicação.
- [x] Limites por login/origem e janela confirmados abaixo da política de lockout institucional.
- [x] Duas contas designadas: uma válida e uma impedida, sem usar conta privilegiada cotidiana.

Antes da primeira entrada, o responsável pelo diretório deve fornecer declaração ou documentação
mascarada de que o atributo candidato é único, não reutilizável e preservado em renome/movimento;
e de que a conta técnica possui somente leitura da base e dos atributos mínimos. Não se fará
varredura, escrita, exclusão ou ensaio de alteração no diretório real.

## Casos autorizáveis

Cada caso usa no máximo uma tentativa, salvo nova autorização. A evidência registra horário,
categoria/resultado e identificadores mascarados, nunca login integral, senha, DN ou resposta LDAP.

1. Rodar o diagnóstico não intrusivo e confirmar TLS, hostname, bind técnico e base por posição.
2. Entrar pelo seletor atual e confirmar que nenhuma identidade institucional é criada.
3. Entrar com a conta válida pelo LDAP e confirmar nome/e-mail, identificador opaco e “Sem acesso”.
4. Conceder um vínculo local pela interface, repetir uma entrada e praticar uma operação permitida.
5. Confirmar que grupo/atributo do diretório não concede papel ou unidade.
6. Fazer uma tentativa com credencial inválida e uma com a conta impedida; comparar resposta neutra.
7. Confirmar presença do atributo estável e, em janela coordenada, renome/movimento preservando-o.
8. Revogar o vínculo e confirmar efeito na requisição seguinte; testar suspensão local e logout.
9. Indisponibilizar somente o endpoint de homologação de forma coordenada, sem carga, e confirmar
   falha em até 10 segundos e continuidade de uma sessão já aberta.
10. Confirmar uma recusa por limite sem aproximar-se do lockout, apenas se os valores tiverem sido
    aprovados pelo responsável do diretório.

## Critérios de interrupção

Interromper sem repetir a tentativa se houver canal sem TLS, certificado/hostname recusado, prazo
acima de 10 segundos, busca ambígua, atributo ausente/mutável, escrita disponível à conta técnica,
lockout, papel vindo do diretório, fallback para demonstração, segredo/PII em log ou qualquer efeito
fora das contas designadas. Retirar o LDAP da homologação preservando o seletor e abrir achado.

## Registro da decisão

- Autorização para iniciar: **concedida somente para a validação guiada em homologação; sem
  implantação ou liberação de tráfego**.
- Data/responsável: **14/12/2026; usuário responsável pela demanda, por autorização explícita
  nesta conversa**.
- Bootstrap de homologação: **autorizado explicitamente em 14/12/2026. O banco estava sem
  Administrador institucional e sem Administrador de acessos vigente. O usuário declarou dispor
  de três contas válidas; a conta já autenticada será a pessoa-alvo, a segunda receberá a
  Administração institucional pelo comando oficial e a terceira receberá, pela interface, a
  Administração de acessos da unidade. A segunda conta entrou pelo LDAP, elevou a contagem
  agregada de identidades de uma para duas e recebeu a Administração institucional pelo comando
  oficial, com motivo auditável; existe exatamente um vínculo institucional vigente. Nenhum
  identificador ou credencial foi registrado. A terceira conta entrou pelo LDAP, elevou a contagem
  para três e permaneceu sem vínculo; a segunda conta confirmou visualmente a Administração de
  acessos. Antes da concessão pela interface havia um Administrador institucional e nenhum
  Administrador de acessos. Pela interface, a segunda conta concedeu à terceira a Administração de
  acessos do Cefor com motivo; a verificação agregada encontrou um vínculo institucional, um
  vínculo de unidade, escopo não institucional e motivo presente. A terceira conta confirmou
  visualmente “Acessos da unidade” e concedeu, pela interface, Elaborador à primeira conta. A
  verificação agregada encontrou exatamente um Elaborador no Cefor, ligado à primeira identidade e
  com motivo auditável. Na entrada LDAP seguinte, a primeira conta viu o papel Elaborador e abriu
  Processos Seletivos normalmente, sem criar ou alterar Processo/Edital; o caso 4 foi aprovado. A
  terceira conta revogou o vínculo com motivo pela interface; a verificação encontrou zero
  Elaboradores vigentes para a primeira identidade, uma revogação e histórico preservado. Na entrada LDAP seguinte, a primeira conta voltou a “Sem
  acesso vigente”, sem nova tentativa; a revogação vale na requisição seguinte (parte do caso 8
  aprovada). A segunda conta suspendeu a terceira pela interface, com motivo; a verificação
  encontrou uma suspensão aberta e o vínculo de Administrador de acessos da terceira preservado,
  sem revogação. Numa única tentativa, a entrada LDAP da terceira foi recusada por suspensão, sem
  sessão e sem nova identidade. A segunda conta reativou a terceira com motivo; a verificação
  encontrou zero suspensões abertas, uma reativação e o vínculo parado de volta, com a revogação
  anterior preservada. Na entrada LDAP seguinte, a terceira voltou a ver “Acessos da unidade”; ao
  sair, o acesso direto à gestão levou à página de entrada. O caso 8 foi aprovado. No caso 6, uma
  tentativa com senha incorreta e uma com a conta impedida designada receberam a mesma mensagem
  neutra e o mesmo HTTP 422, sem identidade nova, ambas contadas pelo limitador e sem credencial no
  log; o caso 6 foi aprovado. No caso 5, os três vínculos das pessoas LDAP nasceram depois da
  associação da identidade, todos com autor e motivo locais, e cada conta entrou primeiro sem
  acesso: nenhum papel ou unidade veio do diretório; o caso 5 foi aprovado. No caso 7, o
  identificador estável está presente, único e opaco nas três identidades; o renome/movimento
  depende de janela coordenada com o responsável pelo diretório e permanece pendente. No caso 9,
  o endpoint foi trocado por endereço não roteável apenas na aplicação local, por arquivo Compose
  temporário; a sessão já aberta continuou válida, as novas entradas falharam com a mensagem de
  indisponibilidade em 5 a 6 segundos, sem fallback para a demonstração, e a configuração original
  foi restaurada com o diagnóstico oficial aprovado; o caso 9 foi aprovado com o achado A-186-01.
  No caso 10, um mesmo login recebeu cinco recusas neutras e a sexta tentativa foi recusada pelo
  limitador antes do diretório, com espera de cerca de 882 segundos, sem reserva nem chamada LDAP;
  o caso 10 foi aprovado**.
- Achado A-186-01 (diagnosticabilidade, sem efeito sobre a pessoa): com o endereço inalcançável, o
  log registrou a categoria `confianca_recusada`, embora a mensagem diga “indisponível”. Em
  `_abrir`, toda `LDAPError` do StartTLS vira `CONFIANCA_RECUSADA`, inclusive `SERVER_DOWN` e
  `TIMEOUT`, porque a conexão TCP só acontece no `start_tls_s`. O operador não distingue queda de
  rede de CA/hostname recusados — e o diagnóstico oficial também reportaria `tls/confianca_recusada`
  numa queda. A resposta à pessoa (503, indisponível) está correta. **Decidido pelo usuário em
  14/12/2026: corrigir na 186. Corrigido:** `_categoria_da_abertura` classifica `SERVER_DOWN` e
  `TIMEOUT` como `indisponivel` e mantém `CONNECT_ERROR` e qualquer outra recusa como
  `confianca_recusada`; a mensagem do log deixou de afirmar a causa. Regressão em
  `tests/seguranca/test_cliente_ldap.py` (entrada e diagnóstico, quatro erros cada), que falha com
  o comportamento anterior; com o python-ldap real e endereço não roteável, o diagnóstico passou a
  dizer `tls/indisponivel`. Fora do achado, registrados sem escopo: no modo LDAPS a recusa de
  certificado surge no bind e continua como `indisponivel`; e a conexão iniciada não é encerrada
  quando o StartTLS falha.
- Resultado mascarado dos casos: **diagnóstico não intrusivo iniciado em 14/12/2026. DNS e TCP
  responderam. A primeira execução encerrou em `tls/confianca_recusada`; uma raiz vigente, já
  confiada pela máquina institucional e criptograficamente correspondente à cadeia do servidor,
  foi então exportada para arquivo público ignorado. A segunda execução validou StartTLS, cadeia,
  validade e hostname, avançou ao bind técnico e encerrou em
  `bind_tecnico/configuracao_recusada`. Após nova autorização e ajuste informado no `.env`, uma
  terceira execução em 14/12/2026 repetiu a mesma recusa. A conferência somente de metadados
  mostrou que o arquivo de segredo efetivamente montado não havia sido alterado; por desenho, a
  senha técnica não é lida do `.env`. Depois de o segredo ser atualizado pelo usuário, o comando
  oficial executado pelo Compose aprovou TLS, bind técnico e acesso à base. Não houve senha de
  pessoa ou autenticação de pessoa**.
- Pendências e aceite/recusa: **o diagnóstico foi aceito. Antes da primeira entrada de pessoa,
  o usuário confirmou em 14/12/2026 que o `objectGUID` é único, não reutilizável e preservado em
  renome/movimento; que a conta técnica tem somente leitura da base e dos atributos mínimos; que
  os limites de 5 tentativas por login e 30 por origem em 15 minutos ficam abaixo da política de
  lockout; e que existem contas válida e impedida designadas. Permanecem pendentes os casos de
  jornada e o aceite final. A primeira conta válida foi autenticada antes do ensaio isolado do
  seletor: a aplicação criou uma identidade LDAP, apresentou somente nome/e-mail e respondeu “Sem
  acesso vigente”, sem conceder papel ou unidade. A captura fornecida pelo usuário foi conferida,
  mas nenhum dado pessoal foi transcrito. Como a ordem misturou os casos 2 e 3, o seletor será
  repetido com baseline agregado de uma identidade para provar que não cria outra. Na repetição
  isolada, a entrada pela demonstração manteve a contagem em uma identidade LDAP; o caso 2 foi
  aprovado**.
- Aceite (T063): **aceito pelo usuário em 14/12/2026**. Casos 1, 2, 3, 4, 5, 6, 8, 9 e 10
  aprovados; caso 7 aprovado quanto à presença, unicidade e opacidade do identificador.
- Pendência registrada (caso 7, renome/movimento): a verificação real — alterar
  `sAMAccountName`, `displayName` e `mail` de uma conta de teste e movê-la de OU, em janela
  coordenada com o responsável pelo diretório, e comprovar a mesma pessoa, os mesmos vínculos e a
  mesma autoria — não foi executada. Por decisão do usuário, o aceite se apoia, para esse ponto,
  na declaração institucional de preservação do `objectGUID` e no ensaio automatizado de renome
  contra o `slapd` descartável (10/12/2026). A verificação real deve integrar o plano de
  implantação.
- A concessão da Administração institucional continua exigindo o identificador opaco no comando
  de implantação, mantida como está por decisão do usuário em 14/12/2026.
- Revisão de código do PR #601 (14/12/2026), tratada por decisão do usuário: a origem passou a ser
  a última entrada do `X-Forwarded-For`; o StartTLS ganhou prazo (`OPT_TIMEOUT`) e a conexão que
  falha na abertura é encerrada; a sessão aberta passou a depender só da configuração declarada, e
  não da CA e do segredo legíveis (rotação); no LDAPS, a recusa de certificado passou a ser
  identificada por sondagem TLS própria, inclusive no diagnóstico; o boot de produção aplica as
  mesmas regras do provedor e exige o python-ldap; a rota de retorno da 106 recusa no modo de
  credenciais; três ou mais contas para o login são recusa, e não queda; o nome de atributo não
  distingue caixa; e `retry_after` virou `espera_segundos`. Os dois itens antes registrados sem
  escopo — LDAPS e conexão não encerrada — ficaram resolvidos nessa revisão.
- Achado A-186-02, registrado sem escopo: o `JsonFormatter` publica só uma lista fixa de campos, e
  `endpoint`, `stage` e `duration_ms`, que a 186 grava nos eventos do LDAP, não chegam ao log; o
  diagnóstico registra a categoria, mas não a etapa nem a posição do endpoint. O tempo de espera
  do limite passou a usar o campo já publicado, `retryAfter`.
- Achado A-186-03, corrigido em 15/12/2026: na homologação com o seletor e o LDAP juntos, quem
  entrava pelo LDAP via na lista o aviso "Ambiente de demonstração. A identidade acima foi
  escolhida manualmente…", e o selo de demonstração em "Sem acesso". O aviso dependia do ambiente,
  e não da origem da sessão. Agora ele aparece só para sessão de demonstração ou sem sessão
  (`aviso_de_demonstracao`), como pede a sessão institucional "identificável como origem distinta
  da demonstração".
- Achado A-186-04, registrado sem escopo: o `conceder_administracao_institucional` aceita qualquer
  texto como identificador. Na homologação, uma captura de shell errada gravou a administração para
  uma pessoa inexistente, corrigida pelo `substituir_administracao_institucional`. Para o provedor
  `ifes-ad`, o comando poderia recusar o que não tem o formato do identificador opaco.
- Autorização de implantação: **fora do escopo e inexistente**. Qualquer ação de produção exige
  nova autorização e plano separado, com diagnóstico pré-tráfego, timer diário da limpeza de
  reservas e alerta de falha/crescimento.

