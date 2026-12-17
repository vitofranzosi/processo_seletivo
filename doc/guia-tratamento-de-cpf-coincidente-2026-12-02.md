# Guia do tratamento de CPF coincidente

## Para que serve este guia

Este guia explica como o GPS trata duas ou mais inscrições enviadas com o mesmo CPF no mesmo Edital. Ele se destina principalmente à presidência da comissão, aos gestores do Processo Seletivo e às equipes de atendimento.

O objetivo da funcionalidade é impedir que a repetição de um CPF produza vantagem indevida em sorteios, avaliações, classificações ou convocações, sem bloquear automaticamente uma pessoa que tenha informado o CPF incorretamente ou cujo CPF tenha sido usado por outra identidade.

> Este é um documento de orientação. O Edital e as normas institucionais aplicáveis continuam sendo a autoridade sobre prazos, critérios e direito de revisão.

A funcionalidade foi percorrida localmente em 02/12/2026, nos cenários previstos para a feature 182. Ela ainda não foi publicada em produção.

> **Simplificado pela feature 193 (16/12/2026).** O tratamento vale para **todo Edital**, sem nenhuma configuração na composição: saíram a seção "CPF coincidente" da etapa de inscrição, os Eventos de evidência e de revisão do cronograma e o e-mail institucional da regra. O documento de identificação só pode ser enviado **durante o período de inscrições**; depois dele, o caso segue para análise com o que já foi recebido. A decisão vale na confirmação, sem prazo de revisão. As etapas seguintes só avançam com o período de inscrições encerrado **e** sem caso pendente. Este guia já descreve o fluxo simplificado.

## O que o sistema faz

Quando uma segunda inscrição é enviada por outra identidade, com o mesmo CPF normalizado, no mesmo Edital, o GPS abre um caso de coincidência de CPF. Rascunhos não entram nessa conferência.

O envio da inscrição continua sendo aceito. A coincidência, sozinha, não prova que houve duplicidade, fraude ou uso indevido. O caso precisa de análise institucional.

O sistema:

- reúne as inscrições relacionadas em um dossiê;
- reaproveita documentos de identificação já entregues na inscrição;
- permite solicitar documento complementar quando necessário;
- registra consulta cadastral manual, manifestação, evidências e fundamentação;
- calcula os efeitos conforme os fatos declarados pela análise, o envio mais recente em cada Perfil e o limite de inscrições publicado no Edital;
- impede que etapas que produzam vantagem usem inscrições enquanto o período de inscrições estiver aberto ou houver caso pendente;
- preserva toda a trilha de decisões e revisões.

O tratamento vale para todo Edital publicado pelo GPS. Não há o que configurar na composição: o prazo do envio é o período de inscrições já previsto no cronograma.

O sistema não:

- usa o CPF como senha ou como prova de controle de uma conta;
- une automaticamente cadastros criados com e-mails diferentes;
- consulta a Receita Federal automaticamente;
- conclui fraude apenas porque o CPF se repetiu;
- apaga ou altera silenciosamente uma inscrição enviada.

## Quem analisa

A presidência da comissão é a responsável normal pela análise. O caso aparece em **Minhas atividades** e também pode ser encontrado no detalhe do Edital, em **Coincidências de CPF**.

Se ainda não houver comissão ou presidência constituída, o caso é direcionado ao gestor, que pode praticar os mesmos atos necessários. A falta de comissão não impede a publicação inicial do Edital.

## Fluxo completo

### 1. Detecção

Depois do segundo envio com o mesmo CPF, o GPS abre o caso e notifica as identidades alcançadas. A tela da comissão mostra o CPF mascarado, os protocolos, os dados declarados, os perfis escolhidos e os horários de envio.

### 2. Documentos de identificação

Se o Edital já exigiu documento oficial com foto e CPF durante a inscrição, esse arquivo é reaproveitado no caso. A comissão pode baixá-lo para conferência.

Quando o documento não existe ou é insuficiente, a identidade é convidada a enviá-lo pela Área do Candidato, em **Ação de identificação**. **O prazo do envio é o fim do período de inscrições** — o mesmo que vale para enviar a inscrição. Se uma Retificação prorrogar as inscrições, o prazo do envio acompanha; se o período for cancelado, o envio se encerra junto.

Enquanto o período de inscrições estiver aberto, a comissão também pode usar **Solicitar complementação** para pedir outro arquivo. Depois do fim do período, nem o candidato envia nem a complementação pode ser pedida: a comissão segue a análise com o que já recebeu.

A ausência de documento não encerra automaticamente o caso nem torna a inscrição sem efeito. A instituição pode decidir de forma fundamentada com os elementos disponíveis, registrando a limitação encontrada.

### 3. Consulta cadastral manual

A consulta cadastral é feita manualmente no serviço oficial usado pela instituição. O GPS registra:

- a situação encontrada;
- a referência de autenticidade;
- o comprovante em PDF, quando disponível;
- a data e o responsável pelo registro.

A situação cadastral do CPF, isoladamente, não comprova quem controla um e-mail e não decide se duas identidades são a mesma pessoa.

### 4. Manifestação

Respostas recebidas pelo canal institucional podem ser registradas como instrução, manifestação ou pedido de revisão. O registro identifica a inscrição a que a informação foi atribuída, a data de recebimento e um resumo institucional.

A falta de resposta não equivale a concordância, mas também não impede uma decisão motivada.

### 5. Decisão institucional

Para cada inscrição, a comissão ou o gestor registra separadamente:

- o **grupo de pessoa**;
- a situação declarada para o CPF;
- a compatibilidade entre a identificação apresentada e o CPF;
- uma observação individual;
- as evidências consideradas.

A fundamentação deve explicar como os documentos, a consulta e as manifestações sustentam a conclusão.

### 6. Prévia e confirmação

Antes de gravar, o GPS mostra a prévia dos efeitos por protocolo. A comissão deve conferir especialmente:

- quem permanecerá com inscrição efetiva;
- qual inscrição ficará sem efeito ou será substituída;
- a razão calculada;
- a inscrição de referência, quando houver.

A confirmação cria uma decisão imutável, que **vale imediatamente**: não há prazo de revisão a esperar para que as etapas seguintes considerem o caso resolvido. Se aparecer informação nova, a correção é feita por revisão, que sucede a decisão anterior sem apagá-la.

### 7. Comunicação e revisão

As identidades alcançadas recebem aviso para consultar a Área do Candidato. Cada pessoa vê apenas o efeito da própria inscrição; dados de outras identidades não são expostos. Quem discordar procura o atendimento informado no Edital — o fluxo não tem canal nem prazo próprios de revisão.

Quando um pedido de revisão é registrado no caso, ele **volta a ficar pendente** e reaparece em **Minhas atividades**, e as etapas que dependem dele voltam a aguardar até a nova decisão. A exceção é a decisão tomada num Edital publicado com a regra antiga, antes da feature 193: para ela vale o prazo de revisão que o Edital publicou, e o pedido recebido depois dele não reabre o caso sozinho — a comissão ainda pode revisar a decisão, se entender cabível. A nova decisão também passa por prévia e confirmação e preserva integralmente a decisão original na trilha.

## O que significa “grupo de pessoa”

O grupo é um número usado apenas dentro do caso para declarar quais identidades a análise concluiu que pertencem à mesma pessoa.

- Mesmo número: a comissão concluiu que as identidades representam a mesma pessoa.
- Números diferentes: a comissão concluiu que são pessoas distintas.

Exemplo: se três inscrições pertencem à mesma pessoa, as três recebem o grupo `1`. Se duas inscrições são de uma pessoa e a terceira é de outra, as duas primeiras recebem `1` e a terceira recebe `2`.

O número não é uma classificação, prioridade ou pontuação. Ele apenas expressa o vínculo entre as identidades para que o GPS calcule os efeitos objetivos.

## Efeitos possíveis

### Mesma pessoa no mesmo Perfil

Somente a inscrição enviada por último permanece efetiva. As anteriores ficam como **substituídas por envio posterior**.

### Mesma pessoa em Perfis diferentes

Permanece a inscrição mais recente em cada Perfil, respeitado o limite total definido no Edital. Se o limite for ultrapassado, permanecem as inscrições mais recentes até o teto publicado.

### Pessoas distintas usando o mesmo CPF

No máximo um grupo de pessoa pode ser declarado compatível com o CPF consultado. A inscrição cuja identificação for incompatível fica **sem efeito por incompatibilidade de identificação**.

A inscrição continua registrada e auditável. Os dados enviados não são corrigidos ou transferidos para outra identidade por esse fluxo.

### CPF informado incorretamente

Quando a identificação apresentada não corresponde ao CPF usado, a inscrição fica sem efeito por incompatibilidade. A situação pode ser declarada como CPF informado incorretamente, com fundamentação e direito de revisão.

### Possível uso indevido

“Possível uso indevido” registra uma suspeita para tratamento institucional. Não é uma conclusão automática de fraude e não autoriza linguagem acusatória sem apuração própria.

### Caso inconclusivo

Se os elementos não permitem uma conclusão segura, o caso continua pendente. As operações que poderiam gerar vantagem permanecem bloqueadas até uma decisão institucional.

## Travas e publicações

A publicação do Edital não depende da existência prévia de comissão e não é bloqueada por essa ausência. Antes de atos que possam produzir vantagem, o GPS confere **duas condições**, e a recusa diz qual delas falta:

1. **o período de inscrições terminou** — enquanto ele corre, pode chegar a inscrição que abre ou reabre um caso;
2. **não há caso pendente** — todos estão decididos ou dissolvidos (por cancelamento de inscrição, por exemplo).

No andamento do Edital, a etapa mostra "aguarda o fim do período de inscrições" na primeira situação e a espera pelos casos de CPF coincidente, com o caminho da fila, na segunda.

Entre os fluxos protegidos estão:

- definição da participação em uma Etapa de avaliação;
- preparação e execução de sorteio;
- cálculo de classificação;
- publicação de resultados e relações que dependam da efetividade;
- convocação e demais atos que consumam inscrições efetivas.

A relação de inscrições recebidas continua registrando todas as inscrições enviadas no prazo. Ela não transforma inscrição recebida em inscrição efetiva, deferida ou homologada. Quando o ato exigir conclusão das coincidências, sua publicação fica bloqueada até que os casos pendentes sejam decididos.

Assim, uma pessoa não recebe duas chances em sorteio nem duas participações na mesma avaliação apenas por ter usado e-mails diferentes: os atos de vantagem consomem a projeção de inscrições efetivas calculada após a decisão institucional.

## O que o candidato vê

Na Área do Candidato, a inscrição pode mostrar:

- **Ação de identificação**, quando há documento ou informação a apresentar;
- o prazo para envio, que é o fim do período de inscrições;
- a inscrição que permanece efetiva;
- a informação de que foi substituída por envio posterior;
- a informação de que ficou sem efeito por incompatibilidade de identificação.

Depois do fim do período de inscrições, a tela não oferece mais o envio e informa que a comissão seguirá a análise com o que já recebeu.

O candidato não vê o nome, e-mail, documento, protocolo ou a decisão individual de outra identidade envolvida no mesmo caso.

## Avisos por e-mail

Os avisos são gravados no momento do ato e enviados pelo despachante de mensagens. Em desenvolvimento nativo, execute manualmente a partir do diretório `backend`:

```bash
python manage.py despachar_avisos
```

No ambiente containerizado:

```bash
docker compose exec app python manage.py despachar_avisos
```

O aceite do servidor de correio não comprova leitura. A Área do Candidato é a fonte da situação e das ações disponíveis.

## Checklist da comissão ou do gestor

Antes de confirmar uma decisão:

1. Confira os protocolos, perfis e horários de envio.
2. Baixe e confira os documentos disponíveis.
3. Registre a consulta cadastral manual e sua referência.
4. Registre as manifestações recebidas pelo canal institucional.
5. Defina os grupos de pessoa.
6. Declare a situação do CPF e a compatibilidade de identificação de cada inscrição.
7. Escreva uma fundamentação que corresponda às evidências marcadas.
8. Gere a prévia e confira cada protocolo, sem se orientar apenas pela ordem visual dos nomes.
9. Confirme a decisão.
10. Depois de eventual manifestação, faça a revisão sem alterar a decisão anterior.

## Perguntas frequentes

### A inscrição é cancelada ou excluída?

Não. Ela permanece como enviada e auditável, mas pode ficar substituída ou sem efeito. O GPS não apaga atos do certame.

### A comissão escolhe livremente qual inscrição vence?

Não. A comissão registra fatos e evidências. O GPS calcula o efeito conforme a regra publicada: envio mais recente no Perfil, limite do Edital e compatibilidade da identificação.

### Duas pessoas distintas podem continuar com inscrições efetivas usando o mesmo CPF?

Não como resultado final do tratamento. No máximo um grupo pode ser compatível com o CPF. Uma identidade incompatível fica sem efeito. Se ainda não for possível decidir, o caso continua pendente e os atos de vantagem permanecem bloqueados.

### A ausência de documento impede qualquer decisão?

Não. Ela deve ser registrada como limitação, mas não impede uma decisão fundamentada com os demais elementos disponíveis.

### A ausência de resposta do candidato impede a decisão?

Não. A decisão institucional pode ser tomada sem tratar o silêncio como concordância.

### O candidato pode enviar o documento depois do fim das inscrições?

Não. O envio fecha junto com o período de inscrições. O caso não se encerra por isso: a comissão ou o gestor decide com o que já recebeu.

### É preciso configurar alguma coisa no Edital?

Não. Desde a feature 193 todo Edital tem o tratamento, e não há Evento de evidência ou de revisão a criar no cronograma. Os Editais publicados antes dela, com a regra antiga, passam a seguir o fluxo simplificado; o texto que eles publicaram continua no PDF. O único efeito que sobra é o prazo de revisão publicado, para as decisões tomadas sob ele: o pedido recebido depois desse prazo não reabre o caso.

### É preciso ter comissão antes de publicar o Edital?

Não. Se a comissão ainda não existir, os casos são dirigidos ao gestor. As travas passam a atuar antes dos atos que usam as inscrições.

### A consulta à Receita Federal é automática?

Não. A consulta é manual e o GPS guarda o registro e o comprovante informado pelo responsável.

### “Possível uso indevido” significa fraude comprovada?

Não. É uma categoria de suspeita e não substitui apuração institucional própria.

## Privacidade, auditoria e retenção

Os documentos de identificação e os comprovantes de consulta contêm dados pessoais e devem ser acessados somente por pessoas autorizadas e para a finalidade do caso. Downloads e decisões precisam seguir as regras institucionais de guarda e acesso.

O GPS preserva decisões, revisões, evidências selecionadas e comunicações como trilha do caso. Desde a feature 193 o Edital não declara prazo de guarda próprio para as evidências, e a eliminação automática por esse prazo deixou de existir. A política definitiva de retenção dos arquivos, inclusive cópias em backup e repositórios externos, ainda depende de definição institucional antes da publicação em produção.

## Referências do projeto

- Especificação: `specs/182-cpf-coincidente-comissao/spec.md`
- Plano: `specs/182-cpf-coincidente-comissao/plan.md`
- Tarefas: `specs/182-cpf-coincidente-comissao/tasks.md`
- Contratos de domínio: `specs/182-cpf-coincidente-comissao/contracts/`
- Roteiro de validação local: `specs/182-cpf-coincidente-comissao/validacao-guiada.md`
- Simplificação: `specs/193-cpf-coincidente-em-todo-edital/spec.md`
- Visão do Sistema: `docs/visao-sistema/index.html`, seção “Coincidências de CPF”
