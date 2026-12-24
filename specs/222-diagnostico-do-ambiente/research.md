# Research: Diagnóstico do ambiente — o núcleo de verificações

As decisões de desenho desta feature. Cada uma diz o que se decidiu, por quê, e o que se descartou.
O que foi medido vem da [auditoria de 24/12/2026](../../doc/auditoria-prontidao-para-producao-2026-12-24.md)
e da prova de conceito anexa a ela, que rodou dezessete verificações em 774 ms.

---

## D-001 — Uma app própria, que só lê as outras

**Decisão.** As verificações moram numa app nova, `diagnostico`. Ela importa as outras apps para
ler, e nenhuma app a importa — com a exceção única da D-002.

**Por quê.** É a direção que a integração com o ifes-ads já usa: uma ponta que observa, e que
nenhum ato chama. Com ela, o isolamento da `FR-12400` deixa de ser disciplina e vira estrutura: um
teste de dependência recusa o import fora da lista.

**Descartado.** Espalhar uma verificação em cada app ("cada um confere o seu"). Seria mais
próximo do código conferido, e faria todo app depender do contrato do diagnóstico.

## D-002 — O registro de execução das rotinas é importado só por comandos

**Decisão.** O modelo do registro de execução fica em `diagnostico`, e a função que o grava,
`diagnostico.rotinas.registrar`, é importada só por arquivos de `management/commands/`. O teste de
dependência admite esse import e mais nenhum.

**Por quê.** Um comando de rotina é ponta de entrada, como uma view: não é ato do certame, e nada o
importa. O que a `FR-12400` protege são os atos.

**Descartado.** (a) Pôr o modelo em `shared`, que não é app instalada e não tem modelos: seria a
primeira tabela sem dono. (b) Gravar por `apps.get_model`, sem import: esconderia a dependência do
teste que existe para mostrá-la. (c) Deixar o registro por conta do systemd e lê-lo do journal: a
aplicação não lê o journal, e não deve passar a ler.

## D-003 — O catálogo é código, e os limiares também

**Decisão.** O catálogo de verificações, a criticidade, a aplicabilidade, a dependência das
capacidades, as tolerâncias das rotinas e os limites de volume são constantes do código. Só duas
coisas vêm do ambiente: a lista de volumes a conferir e o local das evidências.

**Por quê.** São regra, e não configuração, como o mapa de papéis de `seguranca/acessos.py`: uma
tolerância editável por variável é uma verificação que alguém afrouxa para o alerta parar. E cada
variável nova é mais uma que o pré-voo de produção teria de explicar.

**Descartado.** Uma variável por limiar. O ajuste que o Ifes pedir entra por mudança revisada, e a
tabela da spec muda junto.

## D-004 — Tempo-limite cooperativo, sem thread e sem sinal

**Decisão.** Cada verificação que fala com a rede recebe o tempo-limite da biblioteca que usa
(correio, diretório, fonte do sorteio). As que falam com o banco rodam com o limite de instrução da
sessão ajustado para a transação. A amostra de integridade confere o prazo entre um documento e
outro. O prazo da execução inteira é conferido entre uma verificação e a seguinte.

**Por quê.** Thread por verificação obrigaria a abrir uma conexão de banco por thread e a decidir o
que fazer com a que não volta. Sinal não funciona nos workers da aplicação.

**O resultado atrasado.** Só o positivo é anulado (FR-12411, revisada). A falha que chega depois do
tempo continua sendo falha, e a conexão do correio usa meio segundo a menos que o limite, para a
queda por tempo esgotado ser dita pela própria sonda.

**Dentro de uma transação de quem chamou**, cada sonda roda num ponto de salvamento: sem ele, um
erro de banco numa verificação abortaria a transação e derrubaria as seguintes. Achado da revisão
de código.

**Limite conhecido.** Uma leitura de disco que trave no sistema de arquivos não é interrompida. No
servidor do manual o disco é local, e o caso é o do volume com defeito, que a verificação local do
servidor já cobre por outro caminho.

## D-005 — Uma execução por vez, e a segunda não espera

**Decisão.** Trava consultiva de sessão no banco, como a do despacho dos avisos. Quem não a obtém
termina na hora, sem gravar execução, com a mensagem "há outra verificação em curso".

**Por quê.** Duas execuções simultâneas dobrariam a carga sobre o correio e o diretório sem
acrescentar informação. Esperar empilharia execuções quando uma demora.

## D-006 — Duas tabelas operacionais, fora do append-only

**Decisão.** `ExecucaoDoDiagnostico` e `ExecucaoDeRotina` não entram em `TABELAS_APPEND_ONLY`. A
segunda é atualizada no lugar, com uma linha por rotina. A primeira é apagada depois de 90 dias,
pela limpeza. A contagem `N de M` do provisionamento continua em 98.

**Por quê.** Não são ato do certame nem dado normativo, e a regra "nada é excluído" é sobre esse
dado — a Constituição e o `AGENTS.md` fazem a mesma distinção para os registros do piloto do
assistente. Um registro de execução append-only cresceria 105 mil linhas por ano por rotina de
minuto, para guardar o que o journal já guarda.

**Descartado.** Guardar só a última execução do diagnóstico. A interface da feature seguinte
mostra um histórico curto, e a comparação "antes e depois da implantação" precisa das anteriores.

## D-007 — O resultado de uma execução é um documento só

**Decisão.** Os resultados de uma execução ficam num campo estruturado da própria execução, com o
veredito e as capacidades já calculados. Não há tabela de resultados.

**Por quê.** A verificação contínua roda a cada cinco minutos. Uma linha por resultado daria perto
de 570 mil linhas em 90 dias; uma linha por execução dá 26 mil. Nenhuma consulta desta feature nem
da seguinte filtra por verificação através do tempo: lê-se a última execução contínua e a última
completa.

**Consequência.** Na leitura, o único cálculo é a validade (`FR-12455`): o resultado vencido vira
"não verificado" e o veredito é refeito pela mesma função da gravação. É a única vez em que a
consolidação roda fora da execução, e é o mesmo código.

## D-008 — A evidência da infraestrutura é um arquivo que a aplicação só lê

**Decisão.** Um diretório declarado por `DIAGNOSTICO_EVIDENCIAS_DIR`, com um arquivo por evidência,
no formato `chave=valor` que o `REVISION` da release já usa. O dono é root, o grupo é o da
aplicação, e o modo é somente leitura para ela. O formato está em
[contracts/evidencias-da-infraestrutura.md](contracts/evidencias-da-infraestrutura.md).

**Por quê.** Não dá privilégio novo: a aplicação lê quatro arquivos pequenos. Não cria protocolo:
quem grava é um `printf` no fim de um script que já roda como root.

**A regra de confiança.** A aplicação não tem como provar quem gravou o arquivo. O que ela consegue
recusar é o caso em que **ela mesma** poderia ter gravado: diretório ou arquivo com escrita para o
usuário da aplicação é "não verificado". É a mesma recusa que o provedor LDAP já aplica ao arquivo
de senha gravável.

**Descartado.** (a) A aplicação ler o destino do backup ou rodar `restic snapshots`: é o privilégio
que o parecer proibiu. (b) Uma API para a infraestrutura gravar evidências: pediria autenticação de
máquina, que a API administrativa ainda não tem. (c) Registrar a evidência por uma tela: seria a
palavra de uma pessoa no lugar de um fato do servidor, e a tela é da feature seguinte.

## D-009 — A verificação externa é lida do registro de acesso do proxy

**Decisão.** O script de verificação local, que roda como root, procura no registro de acesso do
nginx a última consulta vinda da origem do monitoramento e grava a evidência.

**Por quê.** O monitor externo não precisa aprender a gravar no GPS, e o GPS não precisa gravar em
banco a cada consulta de saúde.

**Limite conhecido.** A evidência diz que o monitor **consultou**, e não que o monitor **alertaria**.
A frase da verificação diz isso.

## D-010 — O alerta independente do correio é um endereço que o monitor consulta

**Decisão.** Um endereço operacional novo, `/diagnostico`, ao lado de `/health` e de `/readiness`.
Ele responde o veredito da última verificação contínua e a idade dele, com 200 quando o veredito é
"pronto" ou "pronto com ressalvas" e 503 nos outros casos. Lê o registro, e não executa nada.

**Por quê.** O manual já exige um monitor externo, e ele tem o canal de alerta dele. Fazer o
veredito chegar por esse canal resolve o alerta do correio sem inventar um segundo meio de envio
dentro do GPS. Se a própria rotina da verificação parar, o resultado vence e o endereço passa a
responder 503: o silêncio também alerta.

**Restrição.** No proxy, como o `/readiness`: só a origem do monitoramento alcança. A resposta não
tem nome de componente, de modo que um vazamento da restrição revela pouco.

**Descartado.** (a) Um webhook do GPS para um serviço de mensagens: mais um segredo, mais um
destino externo e mais uma coisa que cai. (b) Engordar o `/readiness`: ele tira a instância do ar
quando falha, e correio fora do ar não é motivo para derrubar a vitrine.

## D-011 — A versão é lida do arquivo que a implantação já grava

**Decisão.** A aplicação lê `REVISION`, ao lado de `backend/`, onde o `ps-construir` o grava com o
commit e a data da construção. O caminho é configurável por `VERSAO_ARQUIVO`, para o contêiner.

**Por quê.** O arquivo existe e tem o formato certo. Nenhuma etapa nova de construção.

**Descartado.** Chamar `git` em execução: a release não leva o repositório.

## D-012 — O desfecho do envio do código é um campo do pedido

**Decisão.** `DesafioDeAcesso` ganha o campo `envio`, com três valores: vazio, aceito e não
enviado. `enviar_codigo` passa a devolver o desfecho, e quem o chama grava no pedido. A falha ao
gravar não muda a resposta ao candidato.

**Por quê.** O pedido já existe, já guarda o endereço e já é apagado pela limpeza. O campo novo não
é dado pessoal e não vive mais do que o pedido.

**Consequência.** A janela de observação é de uma hora, porque a limpeza apaga os pedidos
encerrados com mais de uma hora. É a janela da `FR-12428`.

**A resposta ao candidato não muda.** A mensagem neutra que a `010` exige continua igual nos dois
casos: o desfecho é lido só pelo diagnóstico.

## D-013 — A limpeza vira um comando, em `seguranca`

**Decisão.** `limpar_registros_expirados`, na app `seguranca`, ao lado de
`limpar_reservas_de_entrada`. Ele roda as quatro partes — sessões, pedidos de código, reservas de
entrada e execuções antigas do diagnóstico —, cada uma no seu `try`, e grava um registro de
execução que diz qual falhou. Sai com erro se alguma falhou.

**Achado na implementação.** A exclusão das execuções antigas mora em `diagnostico.rotinas`, e não
no comando: o guardião de dependência recusou o comando que importava o modelo do diagnóstico, e
com razão — o módulo que os comandos podem importar é um só (D-002).

**Por quê.** Hoje a unidade do manual encadeia três comandos: se o primeiro falha, os outros não
rodam (`L-11`), e um deles é uma função chamada por `shell -c`. A app `diagnostico` não é o lugar:
ela só lê.

## D-014 — Os scripts moram em `implantacao/`, e a suíte confere a sintaxe

**Decisão.** Uma pasta `implantacao/` na raiz, com `sbin/` (os `ps-*`) e `systemd/` (as unidades).
O manual passa a mandar instalar a partir dela. Um teste da suíte roda `bash -n` em cada script e
confere que toda unidade chama um script que existe. O job de lint ganha o `shellcheck`.

**Por quê.** O teste na suíte roda em toda máquina de quem desenvolve, sem ferramenta nova. O
`shellcheck` fica no CI porque não está em toda máquina.

**O que não entra.** A configuração do nginx e a do gunicorn continuam no manual: têm o domínio e
os caminhos do servidor dentro, e versioná-las pede um mecanismo de modelo que esta feature não
precisa criar.

**O pacote.** O `ps-construir` passa a extrair `backend/` e `implantacao/`. O `ps-ativar` instala
os scripts e as unidades da release que ativa, para que a versão deles seja sempre a do código.

## D-015 — Quatro códigos de saída

**Decisão.** `0` para "pronto" e "pronto com ressalvas"; `1` para "não comprovado"; `2` para
"comprometido"; `3` quando a execução foi impossível, inclusive quando outra estava em curso.

**Por quê.** A verificação local do servidor precisa separar "alguém tem de agir agora" de "falta
evidência". No primeiro dia, tudo o que depende de histórico está como "não verificado", e um
alerta a cada cinco minutos por isso ensinaria a operação a ignorá-lo.

**Como a verificação local usa.** Alerta no `2`. Alerta no `3` quando ele se repete em duas
execuções seguidas: uma só pode ser a verificação completa que alguém pediu na mesma hora. O `1`
vira alerta só quando persiste por mais de 24 horas.

## D-016 — A amostra de integridade fica fora da verificação contínua

**Decisão.** Ela só roda na verificação completa, lê no máximo 200 documentos, 256 MiB e 10
segundos, e reaproveita um resultado com menos de uma hora.

**Por quê.** É a única verificação que lê arquivo de candidato, e a única cujo custo cresce com o
uso. O parecer pediu limite de tempo, de volume e de carga, "em especial nos períodos críticos".
Tirá-la do conjunto periódico cumpre isso sem que o código precise saber o que é um período
crítico: nenhuma leitura de documento acontece sem alguém pedir, e pedir duas vezes na mesma hora
não lê duas vezes.

**Descartado.** Detectar período de inscrições aberto e reduzir a amostra. Seria regra de domínio
dentro do diagnóstico, para economizar o que o teto já economiza.

## D-017 — "Condicional ao certame" é uma leitura, e começa com um caso

**Decisão.** A aplicabilidade condicional é uma função de leitura que responde se existe Edital
vigente que use o recurso. O primeiro caso, e por ora o único, é o sorteio pela Loteria Federal.

**Por quê.** O parecer pediu a diferenciação, e ela não existe sem pelo menos um caso real. A fonte
do sorteio é o caso mais claro: só importa a quem sorteia, e só no dia.

**Por que só na completa.** É a única verificação que consulta um serviço de terceiro. Consultá-lo
de cinco em cinco minutos, de um servidor do Ifes, é carga que a Caixa não pediu.

## D-018 — A dependência das capacidades é uma tabela do contrato

**Decisão.** A lista das verificações de que cada capacidade depende está em
[contracts/verificacoes.md](contracts/verificacoes.md), e o catálogo em código é conferido contra
ela por teste.

**Por quê.** É a parte da feature que mais pede revisão de quem conhece a operação. Numa tabela, a
revisão é uma leitura. Em código, seria uma releitura de vinte e seis declarações.

## D-019 — Correio e diretório entram na verificação contínua

**Decisão.** A conexão do correio e a do diretório institucional rodam a cada execução contínua.

**Por quê.** São as duas dependências que derrubam uma capacidade inteira sem deixar rastro, e o
custo é uma conexão a cada cinco minutos. No diretório, a verificação usa a conta técnica, e não
conta para o limite de tentativas por pessoa.

**A conferir na homologação.** Se o setor de correio ou a equipe do diretório considerarem a
frequência excessiva, a alternativa é a contínua reaproveitar o resultado por quinze minutos, como
a amostra de integridade reaproveita por uma hora.

## D-020 — O que ficou de fora, e por quê

- **O pré-voo que lista todas as recusas de produção.** Mexe na ordem de carga das settings, que é
  a barreira de segurança mais antiga do projeto. Merece spec própria.
- **A verificação do serviço do assistente e do destino dos eventos de conversão.** Os dois nascem
  desligados e têm comando de situação. Entram quando forem ligados em produção.
- **A conferência completa dos documentos.** Continua sendo o `ps-conferir-documentos`, que passa a
  ser versionado pela D-014 e roda depois de uma restauração.
