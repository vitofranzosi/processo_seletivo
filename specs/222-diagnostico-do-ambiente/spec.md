# Feature Specification: Diagnóstico do ambiente — o núcleo de verificações

**Feature Branch**: `claude/gps-environment-diagnostics-1eda42`, sobre a `main` em `2e4eab76a`

**Created**: 2026-12-24

**Status**: **Implementada em 24/12/2026**, com validação operacional pendente (quickstart C e D, num
servidor de homologação). Especificada a partir da
[auditoria de prontidão para produção](../../doc/auditoria-prontidao-para-producao-2026-12-24.md) e do
[parecer do usuário](../../doc/decisao-diagnostico-do-ambiente-2026-12-24.md), os dois de 24/12/2026.
As tolerâncias, os limites e os nomes do veredito foram confirmados pelo usuário em 24/12/2026. A
dependência de cada capacidade continua proposta, à espera da revisão de quem conhece a operação.

**Input**: o administrador do GPS precisa de evidência de que o ambiente está pronto para receber
candidatos e executar processos seletivos reais, sem criar Edital fictício nem interferir em
certame. A auditoria mostrou que hoje essa evidência mora fora do sistema, e que o GPS pode
responder "pronto" com o correio e o diretório institucional inalcançáveis. O usuário aprovou uma
base técnica única, compartilhada entre o comando de quem implanta, a página administrativa e o
monitoramento, em **duas specs**: esta, do núcleo, e a seguinte, da interface.

> **Faixa de identificadores.** Esta spec abre em **FR-12400** e **SC-6000**, e não define
> diretrizes de interface, porque não tem tela. O teto medido em 24/12/2026, em todas as worktrees
> da máquina, era o requisito doze mil trezentos e quarenta, o critério cinco mil novecentos e
> sessenta e quatro e a diretriz três mil setecentos e cinquenta e dois — os três de specs ainda
> sem merge. A faixa abre na centena seguinte. O número `222` é o primeiro livre: as pastas `218` a
> `221` existem em outras worktrees.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela
> feature. Uma decisão de outra feature é citada pelo assunto, nunca pelo número. As lacunas da
> auditoria são citadas como `L-01` a `L-17`, que é como ela as numera.

---

## Por que esta feature existe

O GPS já recusa subir inseguro, e já responde se o banco está no ar. O que ele não faz é **dizer a
alguém, depois do dia da implantação, se continua funcionando**. Cinco lacunas da auditoria são o
motivo desta spec:

- **Nenhuma rotina agendada deixa prova de que rodou** (`L-01`). Fila vazia e rotina parada são
  indistinguíveis, e a convocação publicada depende de uma rotina para avisar cada convocado.
- **O correio é o único fator de entrada do candidato, e nada o vigia** (`L-02`). A falha do envio
  do código é invisível para a pessoa e não fica registrada.
- **As verificações de pós-implantação não são código** (`L-03`). São trechos de um manual, que o
  próprio manual diz não ter podido ensaiar.
- **A aplicação não sabe que versão é** (`L-04`).
- **A verificação de prontidão é rasa para o disco** (`L-05`).

Esta spec entrega a base que fecha as cinco. A página que o Administrador institucional abre é da
spec seguinte, e lê o que esta calcula.

### As palavras desta spec

| Palavra | O que quer dizer |
|---|---|
| **Verificação** | Uma pergunta sobre o ambiente, com resposta e evidência. Não altera nada do certame |
| **Situação** | A resposta de uma verificação: operacional, atenção, falha, não configurado, não se aplica ou não verificado |
| **Evidência** | A frase que diz o que foi de fato verificado, e o que isso não prova |
| **Nível de evidência** | Até onde a verificação chegou: configurado, disponível, testado ou confirmado por pessoa |
| **Verificação contínua** | O conjunto leve, feito para rodar de poucos em poucos minutos |
| **Verificação completa** | O conjunto inteiro, pedido por alguém |
| **Criticidade** | O peso da verificação na prontidão: crítica, importante ou informativa |
| **Capacidade** | Uma operação do GPS que o ambiente sustenta: inscrição de candidatos, por exemplo |
| **Veredito** | A conclusão consolidada, do ambiente ou de uma capacidade |
| **Registro de execução** | O que uma rotina agendada grava ao terminar, tenha ou não feito trabalho |
| **Evidência da infraestrutura** | Um fato que só o servidor conhece, entregue ao GPS para leitura: a data do último backup, por exemplo |
| **Rotina agendada** | Um comando que o servidor executa periodicamente, sem ninguém pedir |

---

## Clarifications

### Session 2026-12-24

Decisões do usuário no parecer sobre a auditoria:

- **Duas specs.** O núcleo técnico e a interface administrativa são especificados em separado. O
  núcleo vem antes por dependência, e os dois pertencem à preparação para a entrada em produção.
- **Base única.** O comando, a interface e o monitoramento compartilham as mesmas verificações.
- **Por capacidade.** A prontidão é lida também pelas operações do GPS que o ambiente sustenta. A
  leitura deriva das verificações, sem duplicar lógica, e não afirma que um fluxo completo foi
  validado quando só há evidência parcial.
- **Evidências da infraestrutura.** Backup, teste de restauração, certificado e verificação externa
  podem ser mostrados em modo somente leitura. A aplicação não ganha privilégio de infraestrutura.
  O que a infraestrutura forneceu é distinto do que o GPS verificou. Sem evidência confiável, a
  situação é "não verificado".
- **Criticidade.** Uma falha crítica não é diluída pela quantidade de verificações bem-sucedidas.
  Uma verificação crítica ausente ou vencida impede a prontidão integral. Componentes obrigatórios,
  opcionais e necessários só a certos certames são diferenciados.
- **Tolerância por rotina.** Cada rotina tem os seus limites. A regra genérica da auditoria foi
  recusada.
- **Limites absolutos.** Espaço e inodes são avaliados por percentual e por quantidade.
- **Integridade com limite.** A conferência de documentos respeita tempo, volume e carga.
- **Cinco degraus da comunicação.** Configurado, conexão e autenticação, aceita pelo servidor,
  recebimento confirmado, e entrada do candidato concluída. Um degrau não prova o seguinte.
- **Alerta independente.** O alerta de correio fora do ar não depende só do próprio correio.
- **Scripts versionados.** Os scripts e as unidades de infraestrutura passam ao repositório.
- **Tolerâncias, limites e nomes confirmados.** Depois de ler a spec, no mesmo dia, o usuário
  confirmou os números da seção "Tolerâncias e limites" e os nomes do veredito e das capacidades.
- **Sem Edital fictício em produção**, e o certame inteiro se ensaia só em homologação.
- **Endereços de serviço** podem ser mostrados quando pertinente, sem credencial.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Quem implanta comprova o ambiente com um comando (Priority: P1)

A pessoa da TI acabou de ativar uma release. Ela roda um comando e lê, em menos de um minuto, a
versão que está no ar, o veredito do ambiente, a situação de cada capacidade e cada verificação com
a sua evidência. O que não está operacional vem com o que depende disso e o que fazer.

**Why this priority**: é o primeiro uso, e o único que alcança produção antes de a gestão abrir.
Substitui os trechos de código que o manual manda colar no terminal.

**Independent Test**: num ambiente preparado pelo manual, com o correio em branco, o comando sozinho
leva a pessoa a saber o que falta, sem consultar código.

**Acceptance Scenarios**:

1. **Given** um ambiente recém-implantado e correto, **When** a pessoa roda a verificação completa,
   **Then** ela vê a versão implantada, o veredito, as oito capacidades e cada verificação com
   situação, evidência e instante.
2. **Given** o correio e o diretório institucional configurados com endereços que não respondem,
   **When** a verificação roda, **Then** as duas verificações de conexão ficam em falha, o veredito
   é "comprometido", **and** as capacidades que dependem delas ficam "comprometidas".
3. **Given** a senha do correio, a senha do diretório e a chave da aplicação presentes, **When** a
   saída é lida, em qualquer formato, **Then** nenhuma delas aparece, e cada uma consta só como
   presente ou ausente.
4. **Given** uma verificação que não respondeu no tempo, **When** o resultado é lido, **Then** ela
   está como "não verificado", com o motivo, e nunca como operacional.
5. **Given** a verificação completa executada cem vezes, **When** se compara o banco e o disco,
   **Then** nenhum Processo, Edital, inscrição, documento, publicação ou aviso foi criado, alterado
   ou excluído.

---

### User Story 2 — Uma rotina para, e o ambiente acusa (Priority: P1)

O temporizador que despacha os avisos aos candidatos foi desabilitado por engano numa manutenção. A
fila está vazia, e nada falha. Minutos depois, a verificação contínua acusa que a rotina não
registra execução além da tolerância dela, e o monitoramento recebe o veredito.

**Why this priority**: a convocação publicada avisa cada convocado por essa rotina. Parada em
silêncio, a pessoa não fica sabendo que foi chamada.

**Independent Test**: desabilitar a rotina e esperar a tolerância; o veredito muda sem que haja
aviso na fila.

**Acceptance Scenarios**:

1. **Given** uma rotina que executou sem trabalho a fazer, **When** ela termina, **Then** fica o
   registro da execução, com início, fim e desfecho.
2. **Given** o despacho dos avisos sem registro há mais do que a tolerância de falha dele, **When**
   a verificação roda, **Then** a verificação da rotina está em falha, **and** a capacidade
   "Convocação e notificações" está comprometida.
3. **Given** uma rotina desligada por configuração, **When** a verificação roda, **Then** ela está
   como "não se aplica", e não pesa no veredito.
4. **Given** uma rotina que nunca registrou execução, **When** a verificação roda, **Then** ela
   está como "não verificado", e o veredito não é de prontidão integral.
5. **Given** o banco indisponível no instante de gravar o registro, **When** a rotina termina,
   **Then** o desfecho da rotina é o do trabalho dela, e a falha do registro vai só para o log.

---

### User Story 3 — O correio cai, e o alerta não depende dele (Priority: P1)

O servidor de correio institucional recusa a conta do GPS a partir de certa hora. Nenhum candidato
recebe código de acesso. O monitor externo do Ifes, que consulta o GPS de fora, recebe o veredito
"comprometido" e alerta pelo canal dele. Na verificação, a entrada dos candidatos mostra pedidos de
código sem nenhum aceito pelo servidor.

**Why this priority**: o correio é o único fator de entrada do candidato. Um alerta enviado pelo
mesmo correio que caiu não chega.

**Independent Test**: com o servidor de correio de teste recusando a conta, o endereço de
monitoramento passa a responder "comprometido" sem que mensagem alguma precise sair.

**Acceptance Scenarios**:

1. **Given** o correio recusando a autenticação, **When** a verificação contínua roda, **Then** a
   verificação de conexão do correio está em falha, e a capacidade "Inscrição de candidatos" está
   comprometida.
2. **Given** esse estado, **When** o monitor consulta o endereço de monitoramento, **Then** recebe
   o veredito consolidado e a idade dele, **and** nada mais: nem componente, nem endereço, nem
   contagem.
3. **Given** a verificação contínua parada há mais do que a validade do resultado, **When** o
   monitor consulta, **Then** a resposta é "não comprovado", e não o último veredito bom.
4. **Given** dez pedidos de código na última hora, oito aceitos pelo servidor e três entradas
   concluídas, **When** a verificação é lida, **Then** a evidência diz os três números, separados.
5. **Given** nenhum pedido de código na última hora, **When** a verificação é lida, **Then** a
   entrada dos candidatos está como "não verificado": ausência de tráfego não é evidência.

---

### User Story 4 — A prontidão é lida pelas capacidades do GPS (Priority: P2)

Quem lê o diagnóstico quer saber, antes do nome do componente, se os candidatos conseguem se
inscrever. O resultado traz oito capacidades, cada uma com a situação derivada das verificações de
que depende, e a frase que diz que isso é evidência técnica, e não a certificação de um fluxo.

**Why this priority**: é o que torna o resultado legível para quem decide. A regra mora aqui para
que o comando, a página e o monitoramento leiam a mesma conclusão.

**Independent Test**: dada uma tabela de situações das verificações, o veredito e as oito
capacidades saem como a tabela espera, sem consultar o ambiente.

**Acceptance Scenarios**:

1. **Given** trinta verificações operacionais e uma crítica em falha, **When** se consolida,
   **Then** o veredito é "comprometido".
2. **Given** todas as verificações críticas operacionais e uma importante em atenção, **When** se
   consolida, **Then** o veredito é "pronto com ressalvas".
3. **Given** uma verificação crítica vencida, **When** se consolida, **Then** o veredito é "não
   comprovado", ainda que o último resultado dela tenha sido operacional.
4. **Given** nenhuma evidência de backup nem de restauração, **When** se consolida, **Then** a
   capacidade "Recuperação de dados" está "não comprovada".
5. **Given** nenhum Edital vigente com sorteio pela Loteria Federal, **When** se consolida,
   **Then** a verificação da fonte do sorteio está como "não se aplica".

---

### User Story 5 — A infraestrutura entrega evidências que o GPS só lê (Priority: P2)

O script de backup do servidor termina e grava a data do sucesso num local que a aplicação só lê.
A verificação mostra "último backup bem-sucedido", com a data, quem responde por ela e a marca de
que foi fornecida pela infraestrutura. O mesmo vale para o teste de restauração, o certificado e a
verificação externa.

**Why this priority**: o usuário quer visibilidade sobre a recuperação de dados sem dar à aplicação
poder de infraestrutura.

**Independent Test**: gravar, apagar e adulterar o arquivo de evidência muda a situação como a
tabela de casos prevê, sem que o GPS execute backup nem consulte nada fora dele.

**Acceptance Scenarios**:

1. **Given** uma evidência de backup de seis horas atrás, **When** a verificação roda, **Then**
   ela está operacional, com a data, o responsável e a origem "infraestrutura".
2. **Given** nenhuma evidência de restauração, **When** a verificação roda, **Then** ela está como
   "não verificado", e diz quem deve fornecê-la.
3. **Given** uma evidência com data no futuro, malformada, ou num local em que a própria aplicação
   pode gravar, **When** a verificação roda, **Then** ela está como "não verificado", com o motivo.
4. **Given** um certificado que vence em dez dias, **When** a verificação roda, **Then** ela está
   em atenção.

---

### User Story 6 — Os scripts de implantação são código (Priority: P2)

Quem prepara o servidor instala os scripts de operação e as unidades de agendamento a partir de
arquivos do repositório, os mesmos que a conferência automática valida a cada mudança. O manual
deixa de trazer uma cópia que pode divergir.

**Why this priority**: o que não é versionado não é testado, e a auditoria achou duas unidades com
defeito no texto do manual (`L-10`, `L-11`).

**Independent Test**: uma mudança que quebre a sintaxe de um script reprova a conferência
automática antes de chegar ao servidor.

**Acceptance Scenarios**:

1. **Given** um script com erro de sintaxe, **When** a conferência automática roda, **Then** a
   mudança é reprovada.
2. *Substituído pela `245`: a base de CEP vem com o sistema, e quem acusa a falta dela é o
   diagnóstico, e não mais uma rotina.*
3. **Given** a limpeza de sessões falhando, **When** a rotina de limpeza roda, **Then** a limpeza
   dos pedidos de código e a das reservas de entrada rodam mesmo assim.
4. **Given** o backup concluído pelo script versionado, **When** ele termina, **Then** a evidência
   correspondente está gravada no formato que a User Story 5 lê.

---

### Edge Cases

- **Ambiente de desenvolvimento.** O mecanismo de correio que não entrega é "não configurado", e
  não falha. O veredito não é de prontidão integral, e a saída diz que o ambiente não é de produção.
- **Execução simultânea.** A segunda execução não espera nem repete a primeira: termina dizendo que
  há outra em curso, sem gravar resultado.
- **A própria verificação quebra.** Um erro inesperado dentro de uma verificação é "não
  verificado", com a classe do erro. "Falha" é só quando a verificação concluiu que o componente
  não funciona.
- **Banco indisponível.** O comando ainda responde: diz que não pôde ler nem gravar, e sai com o
  código de execução impossível. Nenhuma verificação é mostrada como operacional.
- **Resultado vencido.** Na leitura, um resultado mais velho do que a validade dele é "não
  verificado", com a data do último resultado.
- **Amostra de integridade interrompida pelo tempo.** O resultado diz quantos documentos conferiu
  e quantos ficaram de fora. Se nenhum diverge entre os conferidos, a situação é atenção, e não
  operacional.
- **Nenhum documento registrado.** A amostra de integridade é "não se aplica": não há o que
  conferir, e um sistema recém-implantado não pode ficar sem prontidão por não ter recebido
  documento ainda.
- **Volume declarado que a aplicação não consegue ler.** É "não verificado", com o caminho.
- **Arquivo de versão ausente.** A versão é "não verificado". Em desenvolvimento, isso é esperado.
- **Rotina que falhou.** O registro guarda o desfecho de falha. A verificação da rotina fica em
  atenção na primeira falha e em falha quando a última execução bem-sucedida passa da tolerância.
- **Relógio do servidor errado.** A comparação entre aplicação e banco não o percebe quando os dois
  estão na mesma máquina. A evidência diz isso, e a sincronia com a hora oficial continua sendo da
  verificação local do servidor.
- **Evidência da infraestrutura mais nova que o relógio da aplicação.** É "não verificado": ou o
  arquivo está errado, ou o relógio está.
- **Primeiro dia.** Logo depois da implantação, várias verificações estão como "não verificado" por
  falta de histórico. O veredito é "não comprovado", e é o correto.

---

## Requirements *(mandatory)*

### Functional Requirements

#### Isolamento

- **FR-12400**: Nenhum ato do certame DEVE depender do diagnóstico. Uma verificação que falhe, demore
  ou quebre NÃO PODE impedir, atrasar nem desfazer inscrição, envio de documento, publicação,
  convocação ou qualquer outro ato.
- **FR-12401**: Nenhuma verificação PODE criar, alterar ou excluir Processo, Edital, inscrição,
  documento, publicação, convocação, aviso ou registro da trilha de auditoria. As únicas gravações
  admitidas são os registros desta feature, um arquivo de teste em área isolada e apagado em
  seguida, e uma gravação temporária no banco, desfeita.
- **FR-12402**: Nenhuma verificação desta feature PODE enviar mensagem a ninguém. O envio de teste
  é da feature da interface.
- **FR-12403**: Nenhuma saída, registro ou log desta feature PODE conter senha, credencial, chave
  ou o conteúdo de arquivo de segredo. Cada um aparece só como presente ou ausente.
- **FR-12404**: Nenhuma saída, registro ou log desta feature PODE conter dado pessoal de candidato
  ou de integrante da equipe. Verificações sobre pessoas trazem só quantidades.
- **FR-12405**: O endereço de um serviço PODE aparecer no resultado, reduzido a servidor e porta.
  Usuário, conta técnica, caminho e parâmetros do endereço NÃO aparecem.

#### O resultado de uma verificação

- **FR-12406**: Existe um catálogo único de verificações. Cada uma DEVE declarar: o grupo a que
  pertence, a criticidade, a aplicabilidade, as capacidades que dependem dela, o que deixa de
  funcionar quando ela falha, o que fazer, quem responde por ela, por quanto tempo o resultado vale
  e se pertence à verificação contínua.
- **FR-12407**: Cada resultado DEVE trazer a situação, o nível de evidência, a evidência em uma
  frase, a origem (verificada pelo GPS ou fornecida pela infraestrutura), o instante e a duração.
- **FR-12408**: As situações são seis, e só seis: **operacional**, **atenção**, **falha**, **não
  configurado**, **não se aplica** e **não verificado**.
- **FR-12409**: Os níveis de evidência são **configurado** (os parâmetros estão presentes),
  **disponível** (o componente respondeu), **testado** (uma operação controlada foi concluída) e
  **confirmado por pessoa**. Nenhuma verificação desta feature alcança "validado de ponta a ponta",
  e nenhuma saída o afirma.
- **FR-12410**: A evidência DEVE dizer o que foi feito e, quando houver um degrau seguinte que ela
  não alcança, o que ela não prova.
- **FR-12411** *(revisada em 2026-12-24, na revisão de código)*: Uma verificação que não executou,
  que quebrou por erro inesperado, cujo resultado venceu, ou que concluiu **depois do tempo-limite
  que o componente funciona**, DEVE estar como "não verificado", com o motivo. Ela NUNCA é mostrada
  como operacional. A falha que a verificação constatou vale mesmo quando chega depois do tempo: o
  serviço que não responde é constatado justamente por tempo esgotado. *A redação anterior anulava
  todo resultado atrasado, e com isso um correio que descarta pacotes saía como "não verificado",
  e não como falha.*
- **FR-12412**: "Falha" é reservada ao caso em que a verificação concluiu que o componente não
  funciona. "Não configurado" é reservada ao componente obrigatório sem os parâmetros para
  funcionar.

#### Limites de execução

- **FR-12413** *(revisada em 2026-12-24, na implementação)*: Cada verificação tem tempo-limite de
  5 segundos, salvo a amostra de integridade, que tem o teto próprio da `FR-12424`. A execução
  inteira tem 30 segundos. Esgotado o tempo da execução, as verificações restantes ficam como "não
  verificado". *A redação anterior dava 5 segundos a toda verificação, e contradizia os 10 segundos
  da amostra na tabela de limites.*
- **FR-12414**: Só uma execução acontece por vez em todo o sistema. A que não obtém a vez termina
  sem esperar e sem gravar resultado.
- **FR-12415**: Há dois conjuntos. A **verificação contínua** reúne o que pode rodar de poucos em
  poucos minutos sem ler arquivo de candidato e sem consultar serviço de terceiro. A **verificação
  completa** reúne todas. O veredito de uma execução considera as verificações do conjunto
  executado.

#### As verificações

- **FR-12416**: **Versão implantada.** Mostra o identificador da versão em execução e quando ela
  foi construída, lidos do que a implantação grava junto da release. Ausente, é "não verificado".
- **FR-12417**: **Modo do ambiente.** Diz se o ambiente é de produção, se a depuração está
  desligada, se algum recurso de demonstração está ligado e quais recursos opcionais estão ligados
  ou desligados.
- **FR-12418**: **Banco de dados.** Lê e grava sem deixar dado, e confere que a estrutura está
  atualizada.
- **FR-12419**: **Proteção dos registros imutáveis.** Confere, pelo próprio papel com que a
  aplicação se conecta, as duas camadas de cada tabela protegida: a ausência do privilégio de
  alterar e de excluir, e o gatilho ativo. Uma tabela sem qualquer das duas é falha.
- **FR-12420**: **Data e hora.** Mostra o fuso e o desvio entre o relógio da aplicação e o do
  banco, e declara que isso não prova a sincronia com a hora oficial.
- **FR-12421**: **Gravação de arquivos.** Grava, relê sem diferença e apaga um arquivo de teste na
  raiz dos documentos, numa área separada de todo documento de candidato.
- **FR-12422**: **Espaço e inodes.** Avalia cada volume relevante por percentual de ocupação e por
  quantidade livre, de espaço e de inodes. Vale o pior dos quatro. Os volumes são a raiz dos
  documentos, a área temporária de envios e os que a implantação declarar.
- **FR-12423**: **Integridade dos documentos, por amostra.** Confere os documentos enviados mais
  recentes contra o resumo registrado no envio, em todas as origens de documento de candidato.
  Documento ausente ou divergente é falha, e o resultado traz a quantidade por origem, sem
  identificar pessoa.
- **FR-12424**: A amostra de integridade NÃO pertence à verificação contínua. Na completa, ela tem
  teto de quantidade, de volume lido e de tempo, e um resultado com menos de uma hora é
  reaproveitado em vez de repetido. O resultado diz quantos documentos conferiu e quantos ficaram
  de fora. Interrompida por um dos tetos sem achar divergência, a situação é atenção.
- **FR-12425**: **Composição de documentos.** Confere as fontes e o perfil de cor da release contra
  os resumos esperados, e compõe em memória um documento sintético, que é descartado. O documento
  de teste NUNCA vira publicação, e não é gravado.
- **FR-12426**: **Correio, configuração.** Mostra o servidor, a porta, a segurança, o remetente e
  se há senha. O mecanismo que não entrega mensagem é "não configurado".
- **FR-12427**: **Correio, conexão e conta.** Conecta, negocia a segurança, autentica e encerra,
  sem enviar mensagem. A evidência diz que isso não prova que uma mensagem é aceita nem entregue.
- **FR-12428**: **Entrada dos candidatos.** Mostra, da última hora, quantos códigos de acesso
  foram pedidos, quantos o servidor de correio aceitou, quantos falharam e quantas entradas foram
  concluídas. Os quatro números aparecem separados, porque um degrau não prova o seguinte. Sem
  pedido na janela, a situação é "não verificado".
- **FR-12429**: O pedido de código de acesso DEVE registrar o desfecho do envio: aceito pelo
  servidor ou não enviado. O registro não acrescenta dado pessoal, e é apagado junto com o pedido.
- **FR-12430**: **Diretório institucional.** Reaproveita, por endereço configurado, a verificação
  que já existe: segurança da conexão, conta técnica e acesso à base. Não usa senha de pessoa, e a
  evidência diz que isso não prova a entrada de uma pessoa.
- **FR-12431**: **Fila dos avisos.** Diz, para o sistema inteiro, se há aviso pendente além do
  limite de alerta já configurado, e quantos avisos das últimas 24 horas foram aceitos, estão em
  nova tentativa ou não saíram.
- **FR-12432** *(revisada pela `245`)*: **Base de CEP.** Diz se a base que vem com o sistema abre e
  responde, e de quando são os dados. Base que não pode ser lida é falha: a release está incompleta.
  *A redação anterior tratava a base ausente como "não se aplica", porque ela dependia de alguém
  carregá-la.*
- **FR-12433**: **Fonte pública do sorteio.** Lê, sem gravar, o último concurso da fonte da Loteria
  Federal. Pertence só à verificação completa, e só se aplica quando existe Edital vigente que
  declare sorteio por essa fonte.

#### Rotinas agendadas

- **FR-12434**: Toda rotina agendada DEVE gravar um registro ao terminar: o início, o fim, o
  desfecho e um resumo curto, sem dado pessoal. O registro é gravado também quando não havia
  trabalho a fazer e quando a rotina falha.
- **FR-12435**: A falha ao gravar o registro NÃO PODE mudar o desfecho da rotina nem o trabalho que
  ela fez.
- **FR-12436**: As rotinas com registro são: o despacho dos avisos, o envio dos eventos de
  conversão, a limpeza e a própria verificação contínua. *A atualização da base de CEP saiu com a
  `245`: não há mais rotina.*
- **FR-12437**: Cada rotina tem tolerância própria de atenção e de falha, declarada na seção
  "Tolerâncias e limites". A situação é dada pela idade da última execução bem-sucedida. Quando a
  execução mais recente falhou, a situação é, no mínimo, atenção.
- **FR-12438**: Uma rotina desligada por configuração é "não se aplica". Uma rotina que nunca
  registrou execução é "não verificado".
- **FR-12439** *(revisada em 2026-12-24, na implementação)*: A limpeza DEVE ter comando próprio,
  que apaga as sessões expiradas, os pedidos de código encerrados, as reservas de entrada vencidas
  e as execuções antigas do diagnóstico (`FR-12454`). A falha de uma parte NÃO PODE impedir as
  outras, e o registro diz qual falhou. *A redação anterior falava em três partes e esquecia a
  quarta, que a `FR-12454` já mandava a limpeza fazer.*

#### Evidências da infraestrutura

- **FR-12440**: O sistema DEVE ler, de um local que a implantação declara e em que a aplicação só
  tem leitura, quatro evidências: o último backup bem-sucedido, o último teste de restauração, a
  validade do certificado do endereço público e a última verificação externa de disponibilidade.
- **FR-12441**: Cada evidência traz o que ela atesta, quando foi obtida e quem responde por ela. No
  resultado, ela aparece com a origem "fornecida pela infraestrutura", e nunca como verificação do
  GPS.
- **FR-12442**: A evidência ausente, ilegível, malformada, com data posterior ao relógio da
  aplicação, ou guardada onde a própria aplicação pode gravar, DEVE estar como "não verificado",
  com o motivo e com quem deve fornecê-la.
- **FR-12443**: A aplicação NÃO executa backup nem restauração, NÃO lê o destino do backup, NÃO
  consulta o certificado de fora e NÃO recebe privilégio novo no servidor para ler as evidências.
- **FR-12444**: Cada evidência tem validade própria, declarada na seção "Tolerâncias e limites".
  Vencida, a situação é a que a tabela diz.

#### Consolidação

- **FR-12445**: Cada verificação declara uma criticidade: **crítica**, **importante** ou
  **informativa**.
- **FR-12446**: Cada verificação declara uma aplicabilidade: **obrigatória**; **opcional**, quando
  depende de um recurso que a implantação pode desligar; ou **condicional ao certame**, quando só
  importa se houver Edital vigente que use o recurso. A opcional com o recurso desligado e a
  condicional sem Edital que a exija são "não se aplica".
- **FR-12447**: O veredito do ambiente tem quatro valores, e a regra é esta, na ordem:
  1. **comprometido**, se alguma verificação crítica está em falha;
  2. **não comprovado**, se alguma verificação crítica está como "não verificado" ou "não
     configurado";
  3. **pronto com ressalvas**, se alguma verificação está em atenção, ou se alguma não crítica
     está em falha, "não verificado" ou "não configurado";
  4. **pronto**, nos demais casos.
- **FR-12448**: A quantidade de verificações em cada situação NÃO entra na regra do veredito. "Não
  se aplica" não pesa.
- **FR-12449**: O resultado traz oito capacidades: **Inscrição de candidatos**, **Acesso da equipe
  institucional**, **Submissão de documentos**, **Avaliação e classificação**, **Geração de
  publicações**, **Convocação e notificações**, **Formalização** e **Recuperação de dados**.
- **FR-12450**: A situação de cada capacidade é derivada só das verificações de que ela depende,
  pela mesma regra do veredito, com os nomes **operacional**, **atenção**, **comprometida** e **não
  comprovada**. A dependência de cada capacidade é a do contrato desta feature.
- **FR-12451**: Toda apresentação das capacidades DEVE vir com a declaração de que a situação
  representa a evidência técnica disponível, e não a certificação de um fluxo funcional completo.
- **FR-12452**: O veredito e as capacidades são calculados num lugar só. O comando, o endereço de
  monitoramento e a interface leem o resultado consolidado, e nenhum deles refaz a conta.

#### Registro e validade

- **FR-12453**: Cada execução DEVE ficar registrada: o instante, o conjunto executado, quem a
  originou (comando, rotina ou pessoa), o veredito e o resultado de cada verificação.
- **FR-12454**: O registro das execuções é dado operacional, e não ato do certame. Ele é guardado
  por 90 dias, e o mais antigo é apagado pela limpeza.
- **FR-12455**: Na leitura, o resultado de uma verificação mais velho do que a validade declarada
  para ela é tratado como "não verificado", com a data do último resultado.

#### O comando e o monitoramento

- **FR-12456**: Um comando DEVE executar a verificação contínua ou a completa, sem depender da
  gestão no ar nem de sessão de pessoa.
- **FR-12457**: A saída legível traz, nesta ordem: o ambiente e a versão, o veredito, as oito
  capacidades, e as verificações por grupo. Cada verificação fora de "operacional" e de "não se
  aplica" traz o que depende dela e o que fazer.
- **FR-12458**: O comando oferece a mesma informação em formato estruturado, para ser lido por
  outro programa.
- **FR-12459**: O código de saída do comando distingue quatro casos: pronto ou pronto com
  ressalvas; não comprovado; comprometido; e execução impossível.
- **FR-12460**: A saída DEVE dizer que a configuração lida é a do processo que executou a
  verificação, e que os processos da aplicação que já estavam no ar podem ter lido outra.
- **FR-12461**: Um endereço de monitoramento DEVE responder o veredito da última verificação
  contínua e a idade dele, e nada mais. Ele não executa verificação a pedido: lê o registro.
- **FR-12462**: Quando a última verificação contínua é mais velha do que a validade dela, o
  endereço de monitoramento responde "não comprovado".
- **FR-12463**: O endereço de monitoramento é restrito, na implantação, à origem do monitoramento,
  como o endereço de prontidão que já existe.
- **FR-12464**: O alerta de indisponibilidade do correio NÃO PODE depender só do correio. O
  procedimento de implantação DEVE apontar o monitor externo para o endereço de monitoramento, de
  modo que o veredito "comprometido" chegue à operação por um canal que não passa pelo GPS.

#### Scripts de implantação

- **FR-12465**: Os scripts de operação e as unidades de agendamento que o manual de implantação
  manda instalar DEVEM estar versionados no repositório. O manual passa a apontar para os arquivos,
  e não a trazer cópia deles.
- **FR-12466**: Uma conferência automática de sintaxe DEVE rodar sobre os scripts e as unidades a
  cada mudança.
- **FR-12467**: O pacote de implantação DEVE levar os scripts e as unidades da mesma versão do
  código que ele implanta.
- **FR-12468**: Os scripts versionados gravam as evidências da `FR-12440`: o de backup, ao concluir
  com sucesso; o de verificação local, a validade do certificado e a última consulta externa de
  disponibilidade; e um script próprio registra o teste de restauração, com o nome de quem o fez.
- **FR-12469**: A verificação local do servidor DEVE chamar o comando desta feature e alertar pelo
  código de saída dele.
- **FR-12470** *(substituída pela `245`)*: A rotina da base de CEP deixou de existir. Quem acusa a
  base ausente é a verificação da FR-12432.
- **FR-12471**: O checklist de entrada em produção do manual DEVE trazer os sete critérios do
  parecer de 24/12/2026: ensaio completo em homologação com a mesma release; validação da
  infraestrutura real; teste de restauração de backup; validação das comunicações; validação dos
  limites de envio e de exportação; ensaio dos scripts de implantação; e definição dos responsáveis
  pelas evidências.

### Tolerâncias e limites

**Confirmadas pelo usuário em 24/12/2026.** São regra, e não configuração: o ajuste que a
homologação com a infraestrutura pedir entra por mudança revisada, e esta tabela muda junto.

| Rotina | Frequência esperada | Atenção, sem execução bem-sucedida há | Falha, há | Criticidade |
|---|---|---|---|---|
| Despacho dos avisos | 1 minuto | 5 minutos | 15 minutos | crítica |
| Verificação contínua | 5 minutos | 15 minutos | 30 minutos | crítica |
| Envio dos eventos de conversão | 1 minuto | 15 minutos | 2 horas | importante |
| Limpeza | 1 dia | 26 horas | 74 horas | importante |

| Evidência da infraestrutura | Atenção | Falha | Sem evidência | Criticidade |
|---|---|---|---|---|
| Último backup bem-sucedido | há mais de 26 horas | há mais de 50 horas | não verificado | crítica |
| Último teste de restauração | há mais de 180 dias | — | não verificado | crítica |
| Validade do certificado | vence em menos de 21 dias | vence em menos de 7 dias, ou vencido | não verificado | crítica |
| Última verificação externa | há mais de 15 minutos | há mais de 1 hora | não verificado | importante |

| Volume | Atenção | Falha |
|---|---|---|
| Espaço, em percentual ocupado | 70% ou mais | 85% ou mais |
| Espaço livre, em quantidade | menos de 20 GiB | menos de 5 GiB |
| Inodes, em percentual ocupado | 70% ou mais | 85% ou mais |
| Inodes livres, em quantidade | menos de 200 mil | menos de 50 mil |

| Amostra de integridade | Teto |
|---|---|
| Documentos | os 200 mais recentes, somadas as origens |
| Volume lido | 256 MiB |
| Tempo | 10 segundos |
| Reaproveitamento do resultado | 1 hora |

| Entrada dos candidatos, na última hora | Situação |
|---|---|
| Nenhum pedido | não verificado |
| Pedidos, todos aceitos pelo servidor | operacional |
| Algum pedido não enviado | atenção |
| Cinco pedidos ou mais, e mais da metade não enviada | falha |
| Pedidos, e nenhum aceito | falha |

### Key Entities

- **Verificação**: a entrada do catálogo. Tem nome, grupo, criticidade, aplicabilidade, capacidades
  que dela dependem, o que deixa de funcionar, o que fazer, responsável, validade e a marca de
  contínua. É regra, e não dado: não é editável em execução.
- **Execução do diagnóstico**: uma passada. Tem instante, conjunto (contínuo ou completo), origem,
  veredito e os resultados.
- **Resultado da verificação**: situação, nível de evidência, evidência, origem, instante e
  duração, de uma verificação numa execução.
- **Capacidade**: uma das oito. Tem nome e a lista das verificações de que depende. A situação é
  calculada, e não guardada à parte.
- **Registro de execução de rotina**: por rotina, o início, o fim, o desfecho e o resumo da última
  execução, e o instante da última bem-sucedida.
- **Evidência da infraestrutura**: o que atesta, quando foi obtida, quem responde e, quando couber,
  até quando vale. Mora fora do banco, num local que a aplicação só lê.
- **Desfecho do envio do código**: um atributo do pedido de código de acesso que já existe.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-6000**: Quem implanta chega ao veredito do ambiente com um comando, em menos de um minuto,
  sem colar trecho de código no terminal. A leitura da configuração e o teste de conexão do
  correio, que o manual hoje manda fazer colando código, deixam de ser necessários.
- **SC-6001**: Com o correio e o diretório institucional configurados e inalcançáveis — o cenário
  que a auditoria mediu —, o veredito é "comprometido" em 100% das execuções. Hoje o sistema
  responde "pronto".
- **SC-6002**: Depois de cem execuções da verificação completa, a contagem e o conteúdo de todas as
  tabelas do certame e de todos os arquivos de candidato são idênticos aos de antes.
- **SC-6003**: Um teste com valores-sentinela de senha, credencial, chave, CPF, nome e e-mail não
  os encontra em nenhuma saída, registro ou log desta feature, em nenhuma situação possível.
- **SC-6004**: Uma rotina parada é acusada pelo endereço de monitoramento em até cinco minutos
  depois de vencida a tolerância de falha dela, com o correio fora do ar durante todo o teste.
- **SC-6005**: A verificação contínua termina em até 5 segundos, e a completa em até 30, em 95% das
  execuções, num ambiente com dez mil documentos registrados.
- **SC-6006**: Numa tabela de pelo menos trinta combinações de situações, o veredito e as oito
  capacidades saem como esperado em 100% dos casos, inclusive o de uma falha crítica entre trinta
  verificações operacionais.
- **SC-6007**: A evidência da infraestrutura ausente, vencida, malformada, com data futura ou em
  local gravável pela aplicação resulta em "não verificado" em 100% dos casos.
- **SC-6008**: Em homologação e em produção com a mesma release, a versão que o comando mostra é a
  mesma, e é a do commit que foi construído.
- **SC-6009**: Os scripts e as unidades versionados passam na conferência automática. No ensaio
  numa máquina limpa, seguindo só o manual, nenhuma verificação feita pelo próprio GPS termina em
  falha, e o que resta como "não verificado" são as evidências que dependem de ato da
  infraestrutura, cada uma com o responsável nomeado. As divergências entre o manual e a máquina
  são registradas e corrigidas.

---

## Avaliação de LGPD *(exigida pela Constituição, princípio III)*

- **Dado pessoal novo:** nenhum. O desfecho do envio do código é um atributo de um registro que já
  existe, já guarda o endereço e já é apagado pela limpeza (`FR-12429`).
- **Minimização:** os resultados sobre pessoas são quantidades (`FR-12404`). A amostra de
  integridade conta documentos por origem e não identifica quem os enviou.
- **Segurança:** nenhum segredo sai (`FR-12403`). O endereço de monitoramento responde só o
  veredito, e é restrito na implantação (`FR-12461`, `FR-12463`).
- **Retenção:** o registro das execuções é guardado por 90 dias (`FR-12454`). Ele não contém dado
  pessoal.
- **Efeito sobre a retenção existente:** a limpeza diária, que apaga pedidos de código com endereço
  de candidato, passa a ter execução vigiada (`FR-12436`). É ganho, e não tratamento novo.

---

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim. A operação de TI passa a atender o veredito do
   monitoramento, a gravar as evidências de backup, restauração, certificado e verificação externa,
   e a instalar os scripts a partir do repositório. Nenhum papel do GPS ganha tarefa nesta feature.
2. **Gera pendência para Minhas atividades?** Não. As falhas são de infraestrutura, e quem as
   resolve não é usuário do GPS. Nenhuma linha entra na matriz de cobertura.
3. **Altera um fluxo existente?** Não, para a equipe e para o candidato. Nenhuma tela muda. O
   pedido de código passa a guardar o desfecho do envio, sem efeito visível.
4. **Muda tutorial ou ajuda contextual?** Não. Não há tela nesta feature, e o Guia do GPS não cita
   nada do que ela toca.
5. **Pede procedimento novo?** Sim, cinco, registrados no quickstart e no manual de implantação:
   - instalar os scripts e as unidades a partir do repositório;
   - instalar a rotina da verificação contínua;
   - declarar o local das evidências, sem escrita para a aplicação;
   - apontar o monitor externo para o endereço de monitoramento;
   - registrar o teste de restauração depois de cada ensaio.

---

## O que esta feature não cobre, deliberadamente

- **A página "Diagnóstico do ambiente"**, a permissão do Administrador institucional, a visão por
  capacidade na tela, o histórico, a trilha de quem pediu e o relatório exportável: são da feature
  seguinte.
- **A mensagem de teste** e a emenda da `FR-084` da `010`: são da feature seguinte.
- **Edital, inscrição ou publicação fictícios em produção.** Não existem nesta feature nem na
  seguinte.
- **Edição de configuração.** As verificações leem; nada se altera por aqui.
- **Executar backup ou restauração**, e qualquer privilégio de infraestrutura para a aplicação.
- **Série histórica, gráfico e métrica.** É monitoramento.
- **Verificação de conexão do serviço do assistente e do destino dos eventos de conversão.** Os
  dois nascem desligados e têm comando próprio de situação.
- **O pré-voo que lista todas as recusas de produção de uma vez** (`L-06`), **a entrega de
  documento ao titular sem conferência** (`L-07`), **a "Documentação do Sistema" fora do pacote**
  (`L-12`) e **a página de erro** (`L-09`): são achados registrados na auditoria, sem spec.
- **O ensaio de ponta a ponta de um certame.** Continua em homologação, com os cenários de
  treinamento.

---

## Assumptions

- **Os números da seção "Tolerâncias e limites" foram confirmados pelo usuário em 24/12/2026.** O
  parecer pediu tolerância individual, limite absoluto e teto para a amostra, e não fixou valores.
  Os propostos saíram do que o manual de implantação já usa (26 horas para o backup, 21 dias para o
  certificado, 60 dias para a base de CEP) e do intervalo de cada rotina. A infraestrutura real do
  Ifes ainda não os viu: os roteiros C e D do quickstart são onde isso acontece.
- **Os nomes do veredito e das capacidades foram confirmados no mesmo dia:** "pronto", "pronto com
  ressalvas", "não comprovado" e "comprometido"; "operacional", "atenção", "comprometida" e "não
  comprovada".
- **O alerta independente do correio é um endereço que o monitor externo consulta**, e não um
  segundo canal de envio. O monitor externo já é obrigatório no manual, e tem canal próprio.
- **A dependência de cada capacidade é a do contrato desta feature**, montada a partir da matriz de
  riscos da auditoria. É a parte que mais pede revisão de quem conhece a operação.
- **O teste de restauração vale por 180 dias.** É o intervalo entre ensaios que se supõe razoável;
  a infraestrutura pode ter política própria.
- **A verificação externa de disponibilidade** é evidenciada pelo servidor, que lê no próprio
  registro de acesso a última consulta vinda da origem do monitoramento. O monitor externo não
  precisa gravar nada no GPS.
- **O registro das execuções pode ser apagado** depois de 90 dias porque não é dado normativo, como
  os registros do piloto do assistente.
- **A implantação continua nativa, numa VM**, como o manual descreve. Os scripts versionados são os
  do manual, corrigidos onde a auditoria achou defeito.
- **O GPS ainda não está em produção.** Não há ambiente a migrar, e o primeiro uso é o da primeira
  implantação.
