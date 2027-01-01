# Feature Specification: A jornada de inscrição, do clique ao envio

**Feature Branch**: `claude/gps-institutional-value-7efe4a`

**Created**: 2026-12-31

**Status**: direção e implementação aprovadas pelo usuário em 31/12/2026, sobre a [auditoria](../../doc/auditoria-jornada-de-inscricao-2026-12-31.md) do mesmo dia. **A coleta em produção espera o encarregado de dados** ([dados-pessoais.md](dados-pessoais.md)).

> **Faixa de identificadores.** Abre em **FR-17000**, **SC-10000** e **UX-5500**. Os tetos medidos em 31/12/2026, em todas as worktrees, eram dezesseis mil novecentos e sete, nove mil novecentos e três e cinco mil e quatrocentos, os três da spec de número 265, ainda noutra worktree.

## Por que esta feature existe

Uma das promessas do GPS é que se inscrever seja simples. Hoje ele não consegue mostrar se a cumpre: só conta a partir da inscrição aberta, e quem para no e-mail, no código ou em "Seus dados" não aparece em número nenhum. Na prova da auditoria, 59 de cada 100 inscrições abertas chegavam ao envio, mas só 38 de cada 100 jornadas começadas.

A pergunta que a feature responde: **de cada 100 jornadas começadas, quantas chegaram ao envio, e onde as outras pararam?**

A `024` deixou essa medição fora do escopo dela (D-008) e pediu decisão própria. Esta é a decisão: mede-se do clique em "Inscrever-se" em diante. Abrir página continua sem registro nenhum.

## As decisões do usuário (31/12/2026)

1. Medir desde o clique.
2. Ligar a vaga à pessoa por prazo curto: desenho aprovado, ativação condicionada à validação institucional.
3. Usar a trilha para medir pausas, só somadas.
4. Gravar antes do primeiro processo em produção, validada a coleta.
5. Mostrar no Relatório do Edital, sem menu nem painel novo, com o título "Jornada de inscrição".

## Palavras

- **Jornada**: uma pessoa a caminho de uma vaga. Quem escolhe duas vagas tem duas.
- **Conclusão**: a jornada chegou a enviar a inscrição, ainda que ela tenha sido cancelada depois.
- **Dispensada**: a etapa que a pessoa não precisou fazer, por já estar na conta ou já ter o cadastro completo.
- **Não avançou**: ficou na etapa, e as inscrições acabaram. Antes disso, está "ainda nesta etapa".

## Fora do escopo

Ferramenta de analytics, visita a páginas, aparelho, origem do clique, mensagem a quem parou, integração com o Ifes Ads, painel e relatório de vários Editais, e a seção no PDF. A mudança do segundo clique é estudo à parte ([doc](../../doc/estudo-segundo-clique-2026-12-31.md)).

## User Scenarios

### US1 — A gestão sabe quantas jornadas se concluem e onde as outras param (P1)

1. **Given** inscrições encerradas, **When** o Gestor abre o Relatório do Edital, **Then** lê quantas jornadas começaram, quantas chegaram ao envio, a taxa e o principal ponto de interrupção.
2. **Given** inscrições abertas, **Then** a mesma tabela diz onde cada jornada está, e nenhuma é chamada de interrompida.
3. **Given** gente que já tinha conta, **Then** uma observação diz que as etapas incluem quem não precisou delas, e a conclusão de novos e antigos sai separada.

### US2 — Quem se inscreve não percebe a medição (P1)

1. **Given** a gravação que falha, demora ou encontra a tabela travada, **When** a pessoa clica, **Then** ela segue para a tela seguinte.
2. **Given** a medição desligada, **Then** nada se grava e a jornada é a mesma.

### US3 — Quem parou deixa de ser identificável (P1)

1. **Given** uma jornada parada há mais de trinta dias, **When** a limpeza diária roda, **Then** resta só a vaga, a etapa, o começo e as durações, e os números do Edital não mudam.

### Edge Cases

- **Outro aparelho, depois do e-mail**: é a mesma jornada. **Antes do e-mail**: são duas, e a página o diz.
- **Reenvio do código e e-mail corrigido**: a mesma jornada.
- **Computador compartilhado**: "Sair" encerra a jornada da sessão, e clicar de novo depois de alguém informar o e-mail começa outra. Contam como uma só as duas pessoas que clicam na mesma vaga antes de a primeira informar o e-mail, e quem entra pelo cabeçalho depois de alguém largar uma vaga a meio caminho, sem "Sair".
- **Quem volta a clicar e desiste antes de informar o e-mail outra vez**: conta duas, porque não se sabe se é a mesma pessoa.
- **Código barrado pelo limite de envios**: o e-mail foi informado, e conta.
- **Troca do e-mail da conta, recuperação de acesso e contas juntadas**: a jornada continua da mesma pessoa.
- **Perfil retirado por Retificação**: as jornadas dele continuam no total, e aparecem somadas à parte.
- **Edital cancelado**: a seção diz que cada jornada ficou onde estava, sem apontar interrupção.
- **Clique em duas vagas antes de entrar**: a etapa é da vaga a caminho da qual a pessoa entrou.
- **Cancelar e refazer**: uma jornada só, com um cancelamento e uma reinscrição.
- **Inscrição sem clique medido** (falha, ou anterior à medição): conta nas etapas, e a página diz quantas são. Passando de 5%, a taxa não se calcula.
- **Edital aberto por meses, prorrogado ou retomado**: o prazo corre do último movimento, e não do clique nem do fim. O rascunho espera o Edital parar de receber.
- **Volta depois de fechada**: começa outra jornada. É o custo do prazo curto. Se o período reabrir depois disso e a pessoa enviar, o total a conta, e o grupo de quem começou continua a dizer que não enviou.
- **Edital com menos de cinco inscrições enviadas**: a seção só diz que omite, ainda que muita gente tenha clicado. É a regra da `100`, por inteiro.
- **Medição fora do ar**: cada passo perdido fica anotado, e a página o diz. Se o próprio portal estiver fora, ninguém clica, e não há o que medir.
- **Endereço inventado, vaga que não recebe**: não é jornada.
- **Robô**: conta, contido só pelo limite de envios do nginx.

## Requirements

### O que se grava

- **FR-17000**: O clique em "Inscrever-se nesta vaga" MUST começar uma jornada, uma por vaga em cada sessão, quando a vaga existe e recebe inscrição.
- **FR-17001**: A jornada MUST guardar quando a pessoa informou o e-mail, confirmou o código e completou "Seus dados" a caminho daquela vaga.
- **FR-17002**: A etapa dispensada MUST ser gravada como dispensada, e MUST NOT ganhar instante.
- **FR-17003**: A jornada MUST guardar com que cadastro a pessoa começou: primeiro acesso, conta com cadastro incompleto ou cadastro completo. Quem parou antes do código MUST ficar sem essa informação.
- **FR-17004**: A gravação MUST ficar fora do ato da pessoa, MUST desistir em até 0,3 segundo por comando, com espera de trava de até 0,1 segundo, e MUST NOT mudar a resposta quando falha.
- **FR-17005**: "Sair" MUST encerrar a jornada da sessão.
- **FR-17006**: Abrir página MUST NOT gravar nada, e a medição MUST NOT guardar aparelho, endereço de rede, origem do clique, nome, CPF nem e-mail.
- **FR-17007**: O registro de falha MUST trazer só o passo e a classe do erro.

### O que se conta

- **FR-17020**: O passo que não se consegue gravar MUST ficar anotado noutra tabela, com o Edital, o passo e o instante, e sem pessoa nem vaga. Fica só no registro técnico a falha ao ligar jornadas à conta, que não pertence a um Edital só: ela pode separar os dois aparelhos da mesma pessoa.
- **FR-17008**: Quem abriu e quem enviou MUST ser contado pelas inscrições, e MUST NOT depender da medição.
- **FR-17009**: As linhas da mesma pessoa na mesma vaga MUST contar uma vez, juntadas pela conta ou pelo e-mail do pedido de código. O clique de quem já tinha inscrição na vaga MUST NOT começar jornada.
- **FR-17010**: Conclusão, cancelamento, reinscrição e inscrição ativa MUST ser números separados.
- **FR-17011**: Com menos de 95% das inscrições abertas medidas, a taxa MUST NOT ser calculada, e a página MUST dizer quantas foram.
- **FR-17021**: Havendo passo perdido, a página MUST dizer quantos e entre que datas, ainda que nenhum clique tenha sido gravado. Passando de 5% das jornadas, contado cada passo perdido como uma jornada que faltou, a taxa MUST NOT ser calculada, ainda que toda inscrição aberta tenha o clique medido.

### O que se esquece

- **FR-17012**: A jornada sem movimento há mais de trinta dias MUST perder a conta, o pedido de código e todos os instantes, e MUST ganhar outra identidade. As durações de quem se inscreveu MUST ser arredondadas. O banco MUST recusar jornada fechada com qualquer um deles.
- **FR-17013**: O prazo MUST contar do último movimento da pessoa naquela vaga, em qualquer aparelho. Clicar ou pedir código de novo é movimento, ainda que ela não avance.
- **FR-17014**: A jornada de quem abriu e não enviou MUST esperar o Edital parar de receber.
- **FR-17015**: Fechar MUST NOT mudar nenhum número do Edital, nem repetido, nem por duas limpezas ao mesmo tempo, nem interrompido no meio.
- **FR-17016**: O prazo MUST estar num lugar só.

### Quando se grava

- **FR-17017**: A medição MUST ter uma chave. Desligada, nada se grava, e o que já se mediu continua legível e continua a se fechar.
- **FR-17018**: Em produção a chave MUST nascer desligada, e ligá-la MUST exigir a referência da resposta do encarregado de dados.
- **FR-17019**: Nenhuma regra do certame MUST ler a jornada: só o portal escreve, a limpeza fecha e o relatório lê.

### O que se mostra

- **FR-17030**: Com as inscrições abertas ou suspensas, a seção MUST dizer "ainda nesta etapa" e MUST NOT apontar interrupção. Depois do fim, MUST dizer "não avançaram" e o ponto em que mais jornadas pararam. Empate de duas MUST dizer as duas, e de três MUST NOT dizer nenhuma.
- **FR-17031**: A seção MUST destacar jornadas iniciadas, jornadas concluídas e taxa de conclusão, com o total ao lado da taxa, e MUST dizer que concluída é a que chegou ao envio, ainda que cancelada depois.
- **FR-17032**: A seção MUST chamar jornada de jornada, e MUST NOT afirmar número de pessoas nem prometer que cada uma conta uma vez só.
- **FR-17033**: A seção MUST seguir a omissão da `099` e da `100`: a vaga pequena, a do complemento e o Edital inteiro abaixo de cinco inscrições enviadas. A mesma conta MUST valer para o grupo de começo com menos de cinco jornadas.
- **FR-17034**: Os tempos MUST ser medianas, ditas como medianas: "Identificação e cadastro" (do clique à abertura), "Preenchimento da inscrição" (da abertura ao envio) e "Tempo total de inscrição" (do clique ao envio). A página MUST dizer que o tempo inclui todas as pausas e que as partes não precisam somar o total. MUST NOT aparecer com menos de cinco.
- **FR-17035**: A seção MUST aparecer só na página, e o PDF MUST NOT ler a jornada.
- **FR-17036**: A retomada MUST ser a inscrição que ficou doze horas sem ato e teve outro depois, dita só em soma.
- **FR-17037**: Sem medição, a seção MUST dizer que não houve. Com a chave desligada e nada medido, MUST NOT aparecer.

### A experiência

- **UX-5503**: Havendo etapa dispensada, a seção MUST dizê-lo numa observação só, sem número, e MUST NOT repeti-la em cada linha. Os rótulos MUST ser compreensíveis para quem não conhece as telas do portal: "cadastro", e não "Seus dados".
- **UX-5500**: A ordem MUST ser: os três números, a interrupção, a tabela, e o resto recolhido.
- **UX-5501**: A barra MUST repetir a coluna "Do total", funcionar sob a política de conteúdo e sumir no celular, com a coluna "Do total": ali ficam a etapa e as duas contagens, e a taxa está no cartão.
- **UX-5502**: A 375 px a página MUST NOT rolar de lado, e nenhuma coluna da tabela das etapas MUST ficar cortada.

## Success Criteria

- **SC-10000**: As 26 pessoas da auditoria, pelas telas, contam o que o roteiro fez em todas as etapas, menos uma a mais no clique, que é a troca de aparelho antes do e-mail.
- **SC-10001**: Os números de um Edital são idênticos antes e depois de fechar.
- **SC-10002**: Com a tabela travada por outra conexão, o clique responde em menos de um segundo.
- **SC-10003**: As consultas da leitura não crescem com as jornadas, e 20 mil se leem em menos de um segundo.
- **SC-10004**: Oito pessoas clicando juntas não perdem nenhum clique, com e sem a limpeza rodando.
