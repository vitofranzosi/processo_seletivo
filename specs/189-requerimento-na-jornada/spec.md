# Especificação da funcionalidade — O Requerimento de Matrícula dentro da jornada do candidato

**Branch** `claude/189-requerimento-na-jornada`  
**Criada em** 2026-12-15  
**Estado** Implementação em validação  
**Origem** A [auditoria de 15/12/2026](../../doc/auditoria-requerimento-na-jornada-2026-12-15/README.md)
do Requerimento de Matrícula na jornada do candidato, analisada e aprovada pelo usuário, com as três
decisões de governança da §2.

**Faixa de identificadores.** A spec abre em **FR-9101**, **SC-3151** e **UX-1141**. Teto medido em
todas as worktrees e no PR #604 antes de escrever: a `188`, ainda em outra worktree, vai até 9049 nos
requisitos funcionais, 3130 nos critérios e 1129 na experiência, e a folga é dela. O número `189` vem de `--number`: a `187` está no PR #604 e a
`188` existe só numa worktree.

## 1. O problema

A auditoria reproduziu o relato no navegador: no Edital que pede o Requerimento **na inscrição**,
quem clica em *Enviar requerimento* fica na mesma página, que diz "Enviado", não tem botão nem link
para continuar e não diz que a inscrição ainda não foi enviada. Voltar exige três toques no Voltar do
navegador — e o primeiro cai na página de reenvio de formulário quando houve uma recusa no caminho.

A investigação mostrou que o problema não é um redirecionamento: o Requerimento foi feito como tela
autônoma, que volta sempre para si mesma e não sabe de onde a pessoa veio. E achou dois defeitos de
estado que não dependem da navegação, confirmados por execução em 15/12/2026:

- **A atualização desfaz uma obrigação cumprida.** *Conferir e atualizar* → *Salvar a atualização*
  cria um sucessor **em rascunho**, que passa a ser o vigente. A convocação volta a pedir "Preencher
  Requerimento de Matrícula", o dossiê diz que não há requerimento enviado, a exportação de
  matrículas lista a pessoa como faltando — e, vencido o prazo, ela não consegue mais enviar.
- **O Requerimento na inscrição não tem fim de escrita.** Depois do período, gravar e enviar são
  aceitos, e a inscrição em seguida é recusada: fica um requerimento enviado de uma inscrição que
  nunca poderá ser enviada.

Os 431 testes da `029` passavam: eles afirmavam o que foi gravado, e nunca para onde a pessoa foi
levada.

> **A frase que governa:** *a modularidade da arquitetura não deve ser percebida como fragmentação
> da experiência.* O Requerimento é uma tarefa dentro de uma atividade — a inscrição ou a
> convocação —, e é a atividade que diz quando ele abre, quando fecha e para onde a pessoa volta.

## 2. Decisões de governança recebidas

As três foram tomadas pelo usuário em 15/12/2026 e **não são reabertas por esta spec**.

### D-001 — A atualização é um ato único

*Conferir e atualizar* apresenta os dados, a declaração e o aceite, e a ação primária **envia** a
atualização. O sucessor nasce já enviado, com o aceite, numa transação: ou a atualização inteira
acontece, ou o enviado anterior continua sendo o vigente. Abrir, alterar, cancelar, abandonar ou ter
a tentativa recusada não muda nada.

*Alternativa recusada*: redefinir a vigência para "o último enviado" (opção B da auditoria). Ela
mexeria na leitura do dossiê, da exportação e da convocação para manter um estado — o sucessor em
rascunho — que o ato único torna desnecessário. Tampouco se cria infraestrutura de rascunhos de
atualização.

### D-002 — A escrita encerra com a atividade

O Requerimento respeita a janela da atividade a que pertence, e não tem ciclo próprio:

| Contexto | Escrita admitida enquanto |
|---|---|
| *Na inscrição*, antes do envio dela | a inscrição está em rascunho e o Edital recebe inscrições |
| *Na convocação* | as regras da convocação (FR-373, FR-374, FR-411 da `029`) |
| Atualização de requerimento enviado | as regras da convocação que a autoriza (FR-408 da `029`) |
| Processo em estado final | nunca: somente leitura |

O fim do período de inscrições **não** fecha a atualização sob uma convocação válida. A leitura e o
histórico ficam sempre.

### D-003 — Depois de enviar na inscrição, a pessoa volta à inscrição

Sem tela intermediária de sucesso. A página *Sua inscrição* diz que o requerimento foi enviado, que a
inscrição ainda não foi, e qual é o próximo passo; *Revisar inscrição* é a ação principal. Na
convocação, a conclusão da `118` se preserva (a página do enviado com *Voltar à convocação*).

## Clarifications

### Session 2026-12-15

- Q: Atualização do Requerimento enviado — rascunho de atualização ou ato único? → A: **ato único**
  (D-001). Decisão do usuário, recebida com o pedido.
- Q: A escrita do Requerimento tem janela própria? → A: **não; encerra com a atividade** (D-002).
- Q: Para onde a pessoa vai depois de enviar *na inscrição*? → A: **de volta à *Sua inscrição***
  (D-003).
- Nenhuma outra ambiguidade passou do limiar de pergunta: as demais escolhas estão na pesquisa, com
  a razão (D-004 a D-008), e a única decisão nova de governança ficou como Q-1.

## 3. Atores

| Ator | O que faz aqui |
|---|---|
| **Candidato** | preenche, guarda, envia, confere e atualiza o próprio Requerimento, e conclui a inscrição |
| **Quem conduz** | lê o Requerimento no dossiê e gera a exportação de matrículas |
| **Quem opera a implantação** | roda o diagnóstico dos registros legados, somente leitura |

## 4. Cenários de uso e testes

### História 1 — Continuidade da jornada (P1)

A pessoa entra pela vitrine, abre a inscrição, preenche e envia o Requerimento e é devolvida à
inscrição, que diz o que falta; revisa e envia a inscrição e recebe o comprovante — sem o Voltar do
navegador, sem o cabeçalho e sem digitar endereço.

**Por que P1**: é o relato, e é a jornada obrigatória dos Editais 77 e 58.

**Teste independente**: num Edital *na inscrição*, ir da vitrine ao comprovante só por links e
botões das páginas, a 375, 768 e 1280 px.

1. **Dada** a inscrição em rascunho com o Requerimento pendente, **quando** a pessoa abre o
   Requerimento, **então** vê a etapa em que está, o Edital e a vaga, e um caminho de volta à
   inscrição.
2. **Dado** o formulário parcialmente preenchido, **quando** ela aciona *Guardar e voltar à
   inscrição*, **então** volta à inscrição, que diz que o Requerimento foi guardado e ainda não foi
   enviado.
3. **Dado** o formulário completo sem o aceite, **quando** ela envia, **então** a recusa aparece no
   Requerimento, com o que foi preenchido, e atualizar a página não pede reenvio de formulário.
4. **Dado** o formulário completo com o aceite, **quando** ela envia, **então** volta à *Sua
   inscrição*, que diz que o Requerimento foi enviado e a inscrição ainda não, e oferece *Revisar
   inscrição* como ação principal, na mesma área da mensagem.
5. **Dado** o Requerimento pendente, **quando** ela abre a revisão, **então** a revisão diz "Falta
   enviar: Requerimento de Matrícula", leva até ele, e não oferece o envio da inscrição.
6. **Dada** a inscrição enviada sem convocação, **quando** ela abre a inscrição enviada, **então**
   encontra o caminho para conferir o Requerimento, e da conferência volta à inscrição.
7. **Dada** uma convocação com o Requerimento a preencher, **quando** ela abre o formulário,
   **então** há caminho de volta à convocação; guardar a devolve à convocação; enviar mantém a
   conclusão da `118`.

### História 2 — Integridade da atualização (P1)

Quem já enviou e tem convocação em aberto confere o que declarou, muda o endereço e envia a
atualização com novo aceite. Em nenhum momento a obrigação volta a ficar pendente.

**Por que P1**: um defeito que desfaz obrigação cumprida e trava a exportação é mais grave,
operacionalmente, do que o relato.

**Teste independente**: convocar, enviar o Requerimento, abrir *Conferir e atualizar*, sair sem
enviar e ler a convocação, o dossiê e a exportação; depois atualizar de fato e ler os três de novo.

1. **Dado** o Requerimento enviado com convocação em aberto, **quando** a pessoa abre *Conferir e
   atualizar*, altera um campo e sai (por *Cancelar* ou fechando a página), **então** nada foi
   gravado e a convocação continua dizendo que o Requerimento foi enviado.
2. **Dada** a conferência, **quando** ela envia sem o aceite, sem mudar nada ou com campo faltando,
   **então** a recusa vem com o que ela digitou e nenhuma linha nasce.
3. **Dada** a conferência com uma mudança e o aceite, **quando** ela envia a atualização, **então**
   nasce o sucessor já enviado, o anterior continua legível, e a convocação, o dossiê e a exportação
   leem o novo.
4. **Dadas** duas abas enviando atualizações do mesmo enviado, **quando** as duas chegam, **então**
   só uma vence, e a outra diz que o Requerimento foi atualizado em outra janela.

### História 3 — Disponibilidade contextual (P2)

A escrita do Requerimento abre e fecha com a atividade dele.

**Por que P2**: o dado escrito fora da janela não decide nada, mas a tela que o aceita contradiz a
inscrição fechada e induz a pessoa a achar que ainda pode concluir.

**Teste independente**: encerrar o período com a inscrição em rascunho e tentar gravar e enviar o
Requerimento pela tela e pelo comando.

1. **Dada** a inscrição em rascunho e o período encerrado, **quando** a pessoa tenta gravar ou
   enviar, **então** os dois são recusados com a frase do encerramento, e a leitura do que ela
   guardou continua disponível.
2. **Dada** a mesma situação, **quando** ela abre a inscrição, **então** o cartão do Requerimento
   não oferece *Preencher* nem diz que ela não consegue enviar a inscrição sem ele.
3. **Dada** uma Retificação que prorroga o período, **quando** ela vigora, **então** a escrita
   reabre sem passo adicional.
4. **Dado** o Requerimento declarado na inscrição, enviado, e uma convocação em aberto depois do
   fim das inscrições, **quando** a pessoa atualiza, **então** a atualização é admitida.
5. **Dado** o Processo encerrado ou cancelado, **quando** qualquer escrita é tentada, em qualquer
   momento declarado, **então** ela é recusada, e a leitura continua.

### Casos-limite

- **Período encerra entre abrir o formulário e enviar** — o envio é recusado com a frase do
  encerramento, nada é gravado, e a tela passa a dizer que o envio foi encerrado.
- **Prazo da convocação vence durante a conferência** — a atualização é recusada como prazo
  decorrido (FR-374 da `029`); o enviado anterior continua vigente.
- **Desfecho registrado durante a conferência** — idem, pela FR-411 da `029`.
- **Edital retificado durante a conferência** — recusa "releia a declaração", sem linha nova.
- **Duplo clique em *Enviar atualização*** — uma atualização só; o segundo pedido não cria segunda
  linha (restrição de um sucessor por requerimento).
- **Cadeia legada com sucessor em rascunho** (anterior a esta feature) — ver FR-9122 e FR-9123.
- **Sessão expirada no meio do formulário** — fora do escopo (RM-11): o comportamento do portal não
  muda aqui.
- **Edital sem Requerimento** — nada muda: a rota continua inexistente (FR-371 da `029`).
- **JavaScript bloqueado** — todo caminho de continuidade é link ou formulário; nada depende de
  script.

## 5. Requisitos

### 5.1 Continuidade (História 1)

- **FR-9101**: O destino de volta do Requerimento MUST ser derivado do estado que o sistema já
  conhece, e MUST NOT vir de parâmetro de endereço ou de formulário: com convocação vigente, a
  convocação; *na inscrição*, com a inscrição em rascunho, a *Sua inscrição*; com a inscrição
  enviada e sem convocação, a inscrição enviada. Uma regra só responde aos links, aos
  redirecionamentos e aos rótulos.
- **FR-9102**: *Na inscrição*, com a inscrição em rascunho, o envio bem-sucedido do Requerimento MUST
  levar à *Sua inscrição*, e ali a pessoa MUST ler, junto do cartão do Requerimento e da ação
  *Revisar inscrição*, que o Requerimento foi enviado, que a inscrição ainda não foi, e que o próximo
  passo é revisá-la e enviá-la.
- **FR-9103** *(revista pela `246` em 2026-12-29: o botão é *Salvar e sair*, e a mensagem diz "salvo")*: *Guardar* MUST gravar e levar ao destino de volta (FR-9101), dizendo que o Requerimento
  foi guardado e ainda não foi enviado. O rótulo MUST nomear o destino: *Guardar e voltar à
  inscrição* ou *Guardar e voltar à convocação*.
- **FR-9104**: A recusa de envio que acontece **depois** de o preenchimento ter sido gravado MUST
  voltar ao Requerimento por redirecionamento, com a recusa e o que foi gravado, de modo que
  atualizar a página ou voltar não peça reenvio de formulário. A recusa que impede a própria gravação
  continua respondendo à requisição, com o que a pessoa digitou nos campos.
- **FR-9105**: A página do Requerimento MUST oferecer, no topo e em todo estado, um caminho de volta
  ao destino de FR-9101, rotulado por ele. O caminho de volta MUST NOT gravar nada.
- **FR-9106**: *Na inscrição*, com a inscrição em rascunho, a página do Requerimento MUST mostrar o
  indicador de etapas da inscrição na etapa *Seus dados e documentos* — sem etapa nova —, o
  Processo, o Edital e a vaga, como a *Sua inscrição*, e dizer que o Requerimento faz parte da
  inscrição e que a inscrição ainda precisará ser enviada.
- **FR-9107**: O estado *enviado*, com a inscrição ainda em rascunho, MUST dizer que falta enviar a
  inscrição, e MUST oferecer *Voltar à sua inscrição* como ação principal. Com a inscrição enviada e
  sem convocação, MUST dizer que o enviado não é alterado, sem falar de convocação futura.
- **FR-9108**: O cartão do Requerimento na *Sua inscrição* MUST dizer o estado em palavras — a
  preencher, guardado e não enviado, enviado, envio encerrado — e oferecer a ação do estado:
  *Preencher o requerimento*, *Continuar o requerimento* ou *Conferir o que você enviou*; encerrado,
  nenhuma ação de escrita. O cartão MUST NOT disputar com *Revisar inscrição* a condição de ação
  principal da tela.
- **FR-9109**: A revisão da inscrição MUST contar o Requerimento exigido e não enviado entre as
  pendências que impedem o envio, com caminho até ele, e MUST NOT mostrar o formulário de envio
  enquanto ele faltar — como já faz com os documentos. Enviado, o Requerimento MUST aparecer no
  resumo da revisão, com caminho para conferi-lo.
- **FR-9110**: Com a inscrição enviada, a tela da inscrição enviada MUST oferecer o caminho para
  conferir o Requerimento enviado *na inscrição*, haja ou não convocação.
- **FR-9111** *(revista pela `246` em 2026-12-29: o envio leva à página da convocação, com a confirmação)*: *Na convocação*, o envio MUST manter a conclusão da `118` (a página do enviado, a frase
  que manda olhar os documentos e *Voltar à convocação*); o formulário MUST ganhar o caminho de volta
  à convocação, e *Guardar* MUST levar à convocação.
- **FR-9112**: Confirmação de ato bem-sucedido no percurso do Requerimento MUST usar o tratamento
  visual de sucesso do portal, e não o de pendência; pendência e recusa mantêm os seus.
- **FR-9113**: A caixa do aceite MUST ter a largura do controle e ficar ao lado do rótulo, no mesmo
  padrão das declarações da revisão, a 375, 768 e 1280 px.
- **FR-9114** *(revista pela `246` em 2026-12-29: *Continuar* e *Voltar* também gravam, e sair com resposta por salvar pede confirmação)*: A página MUST dizer, junto das ações, que só *Guardar* e *Enviar* gravam. Sair pelo
  caminho de volta sem guardar MUST NOT pedir confirmação (decisão D-004 da pesquisa).

### 5.2 Atualização (História 2)

- **FR-9115**: *Conferir e atualizar* MUST apresentar os dados enviados como campos editáveis, o texto
  vigente da declaração e o aceite, com a ação primária *Enviar atualização* e a secundária
  *Cancelar*, que volta ao enviado sem gravar.
- **FR-9116**: Abrir a conferência, alterar campos, cancelar, abandonar a página ou ter a tentativa
  recusada MUST NOT criar, alterar ou remover registro; o enviado continua sendo o vigente.
- **FR-9117**: *Enviar atualização* MUST, numa única transação, conferir a autorização da convocação,
  a versão e o texto exibidos, o aceite, a mudança e a completude, e criar o sucessor **já enviado**,
  com a versão aceita, o resumo da declaração, o instante, a convocação autorizadora e a trilha de
  sucessão. Qualquer recusa MUST deixar o banco como estava.
- **FR-9118**: A recusa de uma atualização MUST devolver a conferência com o que a pessoa digitou e a
  razão em palavras.
- **FR-9119**: Duas atualizações concorrentes do mesmo enviado MUST resultar num sucessor só; a
  perdedora MUST ser recusada como conflito, dita em palavras.
- **FR-9120**: Depois de uma atualização, a convocação, o acompanhamento, o dossiê e a exportação de
  matrículas MUST ler o sucessor enviado, e o antecessor MUST continuar legível pelo titular e no
  histórico (UX-059 da `029`).
- **FR-9121**: A aplicação MUST NOT oferecer caminho que crie sucessor em rascunho.
- **FR-9122**: Uma cadeia cujo vigente é um sucessor em rascunho de um enviado, criada antes desta
  feature, MUST ser apresentada ao titular como *atualização iniciada e não enviada*, dizendo que o
  enviado anterior continua registrado; com a escrita admitida, a página MUST oferecer completá-la e
  enviá-la com aceite, pelo mesmo ato de FR-9117. Ela MUST NOT ser promovida a enviada sem aceite, e
  esta feature MUST NOT apagar, alterar ou desconsiderar registro legado.
- **FR-9123**: MUST existir um diagnóstico somente leitura que liste as cadeias de FR-9122, por
  Edital, com o estado da convocação que as autorizou (aberta, prazo decorrido, desfechada, Processo
  em estado final), identificando-as por protocolo e identificador, sem dado declarado, e sem gravar
  nada.

### 5.3 Disponibilidade (História 3)

- **FR-9124**: *Na inscrição*, abrir, gravar e enviar o Requerimento raiz MUST ser admitido somente
  enquanto a inscrição está em rascunho e o Edital recebe inscrições, pela **mesma** pergunta que
  fecha o rascunho da inscrição — inclusive a reabertura por Retificação que prorroga o período.
- **FR-9125**: Com o Processo em estado final, toda escrita do Requerimento MUST ser recusada, em
  qualquer momento declarado e também no sucessor de Requerimento declarado na inscrição; a leitura
  MUST continuar. É a resposta à decisão que a FR-408 da `029` deixou pendente.
- **FR-9126**: *Na convocação*, e na atualização sob convocação, as regras de disponibilidade da `029`
  (FR-373, FR-374, FR-408, FR-411) MUST continuar valendo, e o fim do período de inscrições MUST NOT
  fechar a atualização sob convocação válida.
- **FR-9127**: A disponibilidade MUST ser decidida nos comandos de escrita; a tela MUST ler a mesma
  resposta, e não uma segunda regra.
- **FR-9128**: Com a escrita encerrada pela atividade, a página e o cartão MUST dizer que o envio
  foi encerrado e por quê, MUST NOT oferecer ação de escrita, e MUST NOT dizer que a pessoa não
  consegue enviar a inscrição sem o Requerimento quando a inscrição já não pode ser enviada. O
  rascunho continua legível.
- **FR-9129**: O encerramento que acontece entre abrir o formulário e enviar MUST produzir recusa no
  envio, sem gravar nada.

### 5.4 Cobertura de testes

- **FR-9130**: A suíte MUST ter uma jornada permanente em navegador que, num Edital *na inscrição*,
  vai da vitrine ao comprovante só por ações visíveis nas páginas — sem endereço digitado, sem o
  Voltar do navegador e sem atalho de estado nas etapas intermediárias —, a 375, 768 e 1280 px, e
  afirma o destino depois de guardar e de enviar, as ações de continuidade, as mensagens e a
  ausência de falsa conclusão.
- **FR-9131**: A suíte MUST afirmar o destino de *guardar*, *enviar* e *enviar atualização* nos dois
  momentos declarados, e o estado da convocação, do dossiê e da exportação depois de uma atualização
  enviada e de uma abandonada.

### 5.5 Experiência

- **UX-1141** *(revista pela `246` em 2026-12-29: nas partes do Requerimento, a ação principal é *Continuar*)*: Cada tela do percurso MUST ter uma ação principal só; no Requerimento, *Enviar
  requerimento* (ou *Enviar atualização*); na *Sua inscrição*, *Revisar inscrição*.
- **UX-1142**: A 375 px, depois do envio do Requerimento *na inscrição*, a mensagem e *Revisar
  inscrição* MUST estar visíveis juntas na tela em que a pessoa cai, sem rolagem.
- **UX-1143**: Nenhuma âncora de destino MUST esconder a mensagem do ato que acabou de acontecer.
- **UX-1144**: Nenhuma frase do percurso MUST usar *deferido*, *indeferido*, *homologado* ou *matrícula
  efetivada* (UX-058 da `029`), nem masculino genérico para quem foi convocado; enviar o Requerimento
  MUST NOT ser dito como conclusão da inscrição nem como matrícula.
- **UX-1145**: Os componentes, tokens e folhas MUST ser os do portal; esta feature não cria
  componente visual novo.

## 6. Critérios de sucesso

- **SC-3151**: Num Edital *na inscrição*, a jornada da vitrine ao comprovante se completa, nas três
  larguras, usando somente links e botões das páginas.
- **SC-3152**: Em 100% dos cenários de atualização — enviada, cancelada, abandonada, recusada,
  concorrente —, a convocação, o dossiê e a exportação nunca leem o Requerimento como não enviado
  depois de ele ter sido enviado.
- **SC-3153**: Nenhum caminho da aplicação cria sucessor em rascunho.
- **SC-3154**: Com o período de inscrições encerrado e a inscrição em rascunho, nenhuma escrita do
  Requerimento é aceita, pela tela ou pelo comando.
- **SC-3155**: Toda página do percurso do Requerimento tem um caminho de volta visível, nos cinco
  estados de leitura.
- **SC-3156**: A suíte inteira contra PostgreSQL termina sem falha, e os testes desta feature falham
  quando o comportamento anterior é restaurado.

## 7. Requisitos revistos de outras specs

Revistos por acréscimo, com a redação anterior preservada onde a regra muda:

| Spec | Requisito | Como |
|---|---|---|
| `029` | FR-372 | ganha o fim da escrita (FR-9124) |
| `029` | FR-405 | a explicação do enviado depende também da inscrição (FR-9107) |
| `029` | FR-406 | a volta vale também *na inscrição* (FR-9105, FR-9107) |
| `029` | FR-408 | o Processo em estado final fecha também o sucessor *na inscrição* (FR-9125) |
| `029` | FR-410 | a atualização é ato único (FR-9117) |
| `029` | UX-054 | o anúncio do bloqueio vale também na revisão (FR-9109) |
| `118` | FR-3752 | a volta à convocação vale também no formulário (FR-9111) |
| `177` | A-1 | a jornada do Requerimento sai do registro; a medida do formulário (E12) continua fora |

A `009`/`010` (revisão e inscrição enviada) e a `031` (exportação) não mudam de regra: mudam as
leituras que elas recebem, e os testes de regressão as cobrem.

## 8. Fora do escopo

- **RM-11** — sessão expirada em todo o portal.
- **RM-12** — persistência diante de falha de rede; segue a FR-042 da `009`.
- **RM-13** — duplo clique no envio: não reproduzido; a proteção existente fica.
- **RM-14** — a data de nascimento pedida em três lugares.
- **E12** — a medida do formulário (auditoria do design system de 14/11).
- **O comprovante da inscrição**: ele é documento composto e conferido por resumo; citar o
  Requerimento nele mudaria o documento oficial, e não é necessário para a continuidade.
- **O tratamento dos legados cuja escrita já fechou** — questão aberta na §10.

## 9. Premissas

- A inscrição só tem dois estados, rascunho e enviada.
- O que fecha o rascunho da inscrição é o estado do Edital e o período lido do conteúdo vigente; uma
  Retificação que prorroga reabre os dois.
- Não há acesso aos dados de produção nesta sessão: a investigação dos legados é por análise do
  código e por diagnóstico a executar depois (FR-9123).

## 10. Questão aberta

### Q-1 — O que fazer com o legado cuja escrita já fechou

Cadeias `[enviado, rascunho]` podem existir: pela atualização de hoje e por uma versão anterior que
criava o rascunho no clique. Com a convocação ainda aberta, a FR-9122 deixa a própria pessoa
concluir. Com a escrita fechada, ninguém consegue: o rascunho continua vigente, a pessoa aparece como
não enviada e a exportação do Edital é recusada (SC-149 da `031`).

Esta spec **não decide**, porque toda saída altera registro ou leitura — o que o usuário reservou. A
recomendação e as alternativas estão na pesquisa (decisão D-006), e a decisão depende do resultado
do diagnóstico em produção.
