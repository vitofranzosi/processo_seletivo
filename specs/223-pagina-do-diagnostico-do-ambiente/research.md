# Research: Diagnóstico do ambiente — a página do Administrador institucional

As decisões de desenho desta feature. Cada uma diz o que se decidiu, por quê, e o que se descartou.
As que dependem de resposta do usuário dizem qual pergunta da spec as governa. O código lido para
decidir é o da `main` em `2e4eab76a`; a `222`, que é a base, ainda não tem código.

---

## D-001 — A página mora em `interface`, e a regra em `diagnostico`

**Decisão.** A view, o template e a folha ficam na app `interface`, como as de "Unidades" e de
"Assistente do Edital". Os casos de uso — conferir a permissão, ler, pedir a verificação, enviar a
mensagem de teste, registrar o recebimento, montar o histórico — ficam em
`diagnostico/application/`. A view é a segunda barreira, e não a primeira.

**Por quê.** É o molde de `interface/habilitacao_do_assistente.py`: a tela chama o caso de uso, que
confere tudo de novo. Um teste de autorização chama o caso de uso sem tela e prova a recusa.

**Consequência para a `222`.** O guardião de dependência dela admite só os comandos de rotina e a
rota de monitoramento como quem importa `diagnostico`. Esta feature acrescenta à lista os módulos
da página, que são ponta de entrada como um comando: nenhum ato do certame os importa. A lista
continua fechada, e o teste continua recusando qualquer outro import.

**Descartado.** Uma app `interface_do_diagnostico`. Seria a primeira tela da gestão fora de
`interface`, com a moldura, a navegação e a identidade duplicadas.

## D-002 — A permissão entra no papel pelo caminho das três anteriores

**Decisão.** `ambiente:diagnosticar` é acrescentada à lista do Administrador institucional em
`seguranca/acessos.py`, e conferida com o escopo institucional num `exigir_permissao` do caso de
uso. O item da barra entra em `SECOES_DE_ACESSO`, depois de "Assistente do Edital". O passo zero do
quickstart lista quem tem o papel e registra a autorização expressa antes do deploy.

**Por quê.** É o que a `110`, a `170` e a `188` fizeram, pela mesma razão: um papel novo pediria um
mecanismo de designação novo. A permissão distinta permite mudá-la de papel depois sem tocar a
página.

**Descartado.** Reaproveitar `unidade:administrar`. A página mostra o endereço dos servidores e o
que está quebrado, e quem cadastra unidade não precisa disso para cadastrar unidade.

## D-003 — O que pesa no veredito sai da consolidação, e não do template

**Decisão.** A página nomeia as verificações que determinam o veredito e as que determinam cada
capacidade. Essa lista é devolvida pela função de consolidação da `222`, junto do veredito, e a
página só a escreve.

**Por quê.** A `FR-12452` da `222` proíbe refazer a conta fora do núcleo. Filtrar "crítica e em
falha" no template seria a mesma regra escrita duas vezes, e a segunda divergiria na primeira
mudança da primeira.

**O que isso pede.** A saída legível da `222` já conta "uma crítica em falha, duas críticas não
verificadas". Esta feature precisa dos nomes, e não só da contagem. Se a `222` for implementada
devolvendo só a contagem, a primeira tarefa desta feature é estender a consolidação, no domínio
dela, com teste por tabela de casos.

## D-004 — Os degraus três e quatro ficam fora do catálogo

**Decisão.** A mensagem de teste e o recebimento não são verificações do catálogo da `222`. Eles
aparecem nos degraus, com situação própria, e não entram no veredito nem nas capacidades. A página
o diz, e mostra a falha deles junto do veredito. **É a alternativa (a) da `Q-PAG-1`, confirmada em
24/12/2026.**

**Por quê.** O veredito é lido pelo monitor externo de cinco em cinco minutos. Uma evidência que
depende de gesto de pessoa e vence em sete dias faria o veredito oscilar pelo calendário de quem
lembra de testar, e não pelo estado do ambiente. E o catálogo é da `222`: mudá-lo é decisão do
usuário, e não desta spec.

**O custo, dito.** Um correio que conecta, autentica e recusa a mensagem convive com o veredito
"pronto" até o primeiro pedido de código real. A ressalva junto do veredito existe por isso.

**Se a resposta for (b).** A `222` ganha as verificações `mensagem-de-teste` e, se o usuário
quiser, `recebimento-da-mensagem`, de criticidade importante, que leem o registro desta feature. A
tabela da `FR-12535` passa ao contrato da `222`, a `FR-12536` cai, e a página deixa de ter situação
própria: mostra o resultado, como nos outros degraus.

## D-005 — A mensagem de teste é um caso de uso de `diagnostico`, num módulo que as verificações não importam

**Decisão.** `diagnostico/application/mensagem_de_teste.py` é o único módulo da app que envia
mensagem. O registro é uma tabela própria, `MensagemDeTeste`. Um teste recusa que o catálogo, as
sondas e a execução da `222` importem esse módulo.

**Por quê.** A `222` proíbe que uma verificação envie mensagem. A mensagem de teste não é
verificação: é um gesto de pessoa, com confirmação e trilha. Ela mora na mesma app porque é o mesmo
assunto, o mesmo papel e a mesma retenção, e a separação que importa é a de import.

**Descartado.** (a) Pô-la em `avisos`: é a fila dos candidatos, e a spec exige que o teste passe
fora dela. (b) Uma app nova para um módulo e uma tabela.

## D-006 — O envio é direto, síncrono e com tempo-limite

**Decisão.** A mensagem sai por uma conexão própria com o correio configurado, com tempo-limite de
10 segundos, sem silenciar a falha. O desfecho é o que o servidor respondeu: aceita, ou a classe da
recusa. Nada passa pela fila dos avisos nem pelo despacho.

**Por quê.** O que o teste prova é o terceiro degrau: o servidor aceita. Passar pela fila provaria
a fila, que tem verificação própria na `222`, e mostraria "pendente" em vez de uma resposta.

**A classe, e não a mensagem do erro.** A resposta de um servidor de correio pode citar a conta
técnica. O registro e a tela guardam a classe da recusa ("autenticação recusada", "remetente
recusado", "tempo esgotado", "conexão recusada"). **O texto cru não vai a lugar nenhum** — nem ao
log, que recebe a classe do erro e o código numérico da resposta: é a regra que a `222` fixou para
todo log do diagnóstico, e a implementação a seguiu no lugar da primeira redação desta decisão, que
mandava o texto cru ao log.

**O tempo-limite é por resposta do servidor.** Os 10 segundos são o tempo-limite do soquete, como o
da verificação de conexão da `222`: valem para cada passo da conversa, e não para o envio inteiro.

## D-007 — O destinatário é lido da pessoa, e nunca da requisição

**Decisão.** O endereço é o e-mail do registro da pessoa da entrada institucional, o mesmo que a
barra mostra. A view não lê campo de endereço, e o caso de uso não tem parâmetro de endereço.

**Por quê.** É o que torna a mensagem de teste inútil para quem quiser usar o correio do Ifes para
escrever a terceiros. Um parâmetro ignorado é mais fraco do que um parâmetro que não existe.

**Consequência.** Sem e-mail no registro da pessoa, não há teste. A página diz que a entrada
institucional não trouxe endereço, e não oferece digitar um.

## D-008 — O limite e o intervalo são contados no banco, sob trava

**Decisão.** As mensagens de teste da última hora são contadas na tabela delas, sob uma trava
consultiva de transação, e o registro é gravado **antes** do envio. O intervalo entre verificações
pedidas é lido da última execução com origem "pessoa". Toda tentativa conta para o limite, aceita
ou não.

**Por quê.** Contador em memória não vale entre os processos da aplicação. Gravar antes de enviar
faz com que duas confirmações simultâneas não passem as duas pelo limite.

**Descartado.** Limite por pessoa. O que se protege é o servidor de correio e a caixa de quem
recebe, e hoje o papel é de uma ou duas pessoas.

## D-009 — A verificação pedida roda dentro do pedido da página

**Decisão.** O POST chama a mesma execução do comando, espera, e redireciona para a página com o
resultado. Não há fila nem página de progresso.

**Por quê.** A execução tem teto de 30 segundos na `222`, e o servidor de aplicação do manual
admite pedidos de 120. O sistema não tem fila de tarefas, e criar uma para um gesto de meio minuto
seria a maior peça desta feature.

**Sem script.** A página funciona inteira sem JavaScript. O segundo clique durante a espera esbarra
na trava de execução única e no intervalo, e recebe a resposta "há uma verificação em curso".

**Descartado.** Gravar um pedido e deixar a rotina de cinco minutos executá-lo. A pessoa esperaria
cinco minutos pelo que leva trinta segundos.

## D-010 — O relatório usa o compositor dos documentos gerenciais

**Decisão.** O relatório é composto por `interface/diagramacao.py`, o compositor do relatório do
Edital e do consolidado, num módulo `interface/diagnostico_do_ambiente_pdf.py`. Ele entra no lote
de conformidade como mais um exemplar, no nível dos outros dois relatórios.

**Por quê.** O relatório é uma página de cartões e tabelas, e é o que esse compositor desenha. Ele
já usa a fonte e a métrica do Edital, já sai em PDF/A com estrutura marcada, e já é determinístico.

**Descartado.** O escritor do Edital (`render_documento`). É um paginador de texto corrido: as
oito capacidades sairiam como lista e cada verificação como parágrafo, e a tabela, que é o que o
leitor do relatório procura, se perderia.

**A contagem do lote.** Na base desta spec são dezesseis exemplares, e este seria o décimo sétimo.
Uma frente sem merge já acrescenta um. O número certo se acerta no merge, e o texto que o cita no
guia do repositório é atualizado na implementação.

## D-011 — O relatório não é guardado: o que fica é a emissão, na trilha

**Decisão.** Cada relatório tem um identificador de emissão, impresso nele. O evento da trilha
guarda o identificador, quem gerou, o instante e o resumo criptográfico do arquivo. O arquivo vai
para quem pediu e não fica no servidor. A geração é um POST, porque grava.

**Por quê.** Guardar o arquivo criaria um acervo de documentos com endereço de servidor, sem
leitor. O resumo basta para conferir, depois, que o anexo do checklist é o que o sistema emitiu.

**Determinismo.** A composição não embute relógio: a mesma leitura, com o mesmo identificador e o
mesmo instante de emissão, dá os mesmos bytes. É o que o teste confere.

## D-012 — O histórico é uma leitura, e a mudança de veredito se acha na consulta

**Decisão.** `diagnostico/application/historico.py` junta três fontes: as execuções completas; as
execuções contínuas cujo veredito difere do da contínua anterior; e as mensagens de teste, com o
envio e o recebimento como fatos separados. Ordena, corta em vinte e devolve.

**Por quê.** A verificação contínua grava 288 execuções por dia. Uma linha por execução encheria o
histórico em uma hora e meia; uma linha por mudança é o que a pessoa quer saber. A comparação com a
linha anterior é uma função de janela sobre o índice que a `222` já cria.

**O limite de 90 dias** é o da retenção da `222`. O histórico não promete mais do que o registro
guarda; o que é mais antigo está na trilha de auditoria.

## D-013 — Os eventos da trilha usam o registro operacional como agregado

**Decisão.** Quatro operações novas na trilha, no escopo institucional, com a permissão
`ambiente:diagnosticar`: a verificação pedida, com a execução como agregado e o veredito no
detalhe; a mensagem de teste e o recebimento, com a mensagem como agregado; e o relatório, com a
emissão como agregado e o resumo no detalhe.

**Por quê.** A trilha é append-only e é a que a auditoria lê. O registro operacional é apagado em
90 dias; o evento fica, e por isso leva no detalhe o que importa: o veredito, o desfecho, o resumo.

**O que o detalhe não leva.** Endereço de e-mail, evidência de verificação, endereço de servidor.

## D-014 — A folha é um arquivo da tela, e as classes novas são poucas

**Decisão.** `interface/static/interface/telas/diagnostico_do_ambiente.css`, pelo bloco
`estilo_da_pagina`. O ponto de partida é o `diagnostico.css` do protótipo, sem o selo. A moldura, o
veredito, a tabela rolável, os botões e os avisos são os da folha comum.

**Por quê.** A política de conteúdo recusa estilo embutido, em silêncio. E o guardião de
acessibilidade exige regra na folha para toda classe citada no template.

**Atenção a três guardiões**, já pagos em outras telas: a folha lida como texto, que reprova `}}`
e `%}` em CSS; a varredura que lê comentário, que reprova prosa com marca de template; e o
`fieldset` que alarga a página a 375 px. Os degraus e as capacidades são listas, e não tabelas.

## D-015 — O grupo do correio é desenhado pelos degraus, na ordem do comando

**Decisão.** Os grupos seguem a ordem da saída do comando da `222`. No grupo do correio, a lista
numerada dos cinco degraus substitui as linhas da configuração, da conexão e da entrada dos
candidatos, que são os degraus um, dois e cinco. A fila dos avisos vem depois, como linha do grupo.

**Por quê.** Mostrar os degraus **e** as três linhas seria dizer a mesma coisa duas vezes, com
risco de as duas divergirem na tela. A ordem do comando faz a página e o terminal serem a mesma
leitura para duas pessoas ao telefone.

**O protótipo fazia diferente**: punha as rotinas e o correio antes, e a mensagem de teste como
linha da tabela. O protótipo é insumo, e é anterior aos cinco degraus do parecer.

## D-016 — A retenção é a da `222`, e a limpeza ganha uma parte

**Decisão.** As mensagens de teste com mais de 90 dias são apagadas pelo comando de limpeza que a
`222` cria, como quinta parte dele, com o mesmo isolamento entre as partes.

**Por quê.** O histórico da página não olha além de 90 dias, e a trilha guarda o fato. Uma tabela
operacional que nunca se limpa é a que alguém, um dia, toma por acervo.

**Fora do append-only.** A mensagem é atualizada no lugar quando o recebimento é informado. A
contagem das tabelas protegidas não muda com esta feature.

## D-017 — A `FR-084` da `010` é revisada antes do código

**Decisão.** A norma passa a admitir treze situações, com a redação anterior preservada, na data de
24/12/2026 e com vigência na implementação. O módulo que envia declara a data numa constante, e o
guardião das situações ganha o par e o teste da revisão no mesmo commit.

**Por quê.** A regra tem o mecanismo de revisão escrito dentro dela, e as oito revisões anteriores
foram feitas assim. Um envio novo sem a revisão reprova a suíte, que é para isso que ela conta.

**O que delimita a décima terceira.** Não é comunicação com candidato: o destinatário é quem pediu,
integrante da equipe, e não se escolhe. Não leva dado de ninguém. Só sai por gesto de pessoa, depois
da confirmação, e tem limite contado. Nenhum ato do certame a dispara.

## D-018 — O que esta feature decide sobre ajuda e operação

**Decisão.** A página não ganha tutorial no Guia do GPS nem natureza em Minhas atividades. Ganha
uma nota nas Novidades, dirigida a quem tem a permissão, escrita na implementação pela curadoria do
projeto. **São as alternativas (a) da `Q-PAG-2` e da `Q-PAG-3`, confirmadas em
24/12/2026.**

**Por quê.** O Guia não traz tutorial das páginas vizinhas do mesmo papel. Uma pendência em Minhas
atividades faria a página inicial de uma pessoa depender da leitura do diagnóstico, e é o monitor
externo que tem de alertar quando o GPS não consegue.

## D-019 — O que ficou de fora, e por quê

- **Registrar pela tela o teste de entrada com a caixa externa.** O roteiro de implantação o
  mantém, feito por uma pessoa no portal. Ele aparece sozinho no quinto degrau, como entrada
  concluída na última hora, e o relatório gerado nesse intervalo o registra.
- **Baixar a saída estruturada pela página.** Quem precisa dela tem o comando.
- **Comparar duas execuções lado a lado.** O histórico diz quando o veredito mudou; o que mudou se
  lê no relatório de cada momento.
- **Avisar a pessoa quando a verificação termina.** Ela está esperando a página.
- **Página de progresso com script.** Ver a decisão sobre a verificação dentro do pedido.

---

## O que esta feature pede à `222`

Nada disto muda a spec da `222`. São pontos de encaixe que a implementação dela precisa deixar, ou
que a primeira fase desta acrescenta:

| O quê | Onde | Decisão |
|---|---|---|
| A lista do guardião de dependência admite os módulos da página | o guardião de ponta da `222` | D-001 |
| A consolidação devolve as verificações que determinam o veredito e cada capacidade | o domínio da `222` | D-003 |
| A execução aceita a origem "pessoa" e o autor | a execução da `222`, cujo modelo já os prevê | D-009 |
| A leitura consolidada devolve o ambiente, a versão e as duas execuções mais recentes | a leitura da `222` | D-001 |
| A limpeza ganha a parte das mensagens de teste | o comando de limpeza da `222` | D-016 |
