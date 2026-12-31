# Governança de acessos: papéis em dois níveis e concessão de vários papéis de uma vez

> **O que veio depois.** Este texto é a primeira rodada, de 30/12/2026, e fica como foi escrito. O que saiu dela: a `254` (vários papéis numa operação), a `256` (o Processo não encerra devendo cumprimento a quem recorreu), a `259` (papel na unidade ou num Processo só) e a `260` (conceder numa página, no PR 825). O estado de cada uma está em `specs/<pasta>/estado.md`.
>
> | Documento | O que é |
> |---|---|
> | [rodada-2.md](rodada-2.md) | a segunda rodada: correções, evidências administrativas e o desenho dos dois níveis |
> | [encerramento.md](encerramento.md) | a reprodução do defeito que a `256` corrigiu |
> | [acessos-antes-e-depois.pdf](acessos-antes-e-depois.pdf) | o que mudou até a `259`, com telas |
> | [dar-acesso-avaliacao.pdf](dar-acesso-avaliacao.pdf) e [prototipo-dar-acesso.html](prototipo-dar-acesso.html) | a avaliação que levou à `260` |
> | [conceder-numa-pagina-final.pdf](conceder-numa-pagina-final.pdf) | as telas e as medidas da `260` |

30/12/2026. **Só auditoria.** Nada do produto mudou, não há PR e não há spec. Os protótipos são arquivos soltos, sem ligação com o código.

**Uma ressalva de escopo.** O pedido fala em "manter o escopo da auditoria anterior". O texto dessa auditoria anterior não chegou a esta sessão, e não o achei em sessão nenhuma nem no repositório. Trabalhei com o que este pedido descreve. Se o anterior tinha itens que não estão aqui, eles ficaram de fora.

**Corrigido na segunda rodada.** Duas afirmações deste documento estavam erradas, e a [segunda rodada](rodada-2.md) as reproduz e corrige: "três pessoas participam para um Edital chegar a público" (o piso é duas), e "o Edital continua retificável depois do encerramento" (não continua; o recurso, sim, continua julgável). A recomendação sobre quem designa no Processo também mudou lá.

Protótipos, para abrir no navegador:

- [prototipo-concessao.html](prototipo-concessao.html): conceder e retirar várias responsabilidades numa operação, e a visão consolidada dos acessos de uma pessoa. A faixa amarela alterna entre a Frente A (só a unidade) e a Frente B (unidade ou Processo).
- [prototipo-equipe.html](prototipo-equipe.html): as responsabilidades por Processo, na página Equipe da `250`. A faixa alterna entre três realidades de unidade e entre quem monta a equipe e quem administra os acessos.

## 1. Respostas diretas

| Pergunta | Resposta |
|---|---|
| O modelo de dois níveis é adequado ao Ifes? | **Como destino, sim. Como próxima entrega, não.** Ele descreve bem a comissão por portaria. Mas a evidência é um relato: o GPS tem uma unidade registrada, o Cefor, e nenhum campus o usou. |
| Estamos criando complexidade desnecessária? | **Se fizermos tudo agora, sim.** Metade do problema do campus a `249` resolveu hoje: quem integra a comissão entra, vê só o Processo dela e sai com ele. O que falta são quatro atos, e não treze papéis. |
| Quais papéis precisam dos dois níveis? | **Quatro, no máximo:** Elaborador, Homologador, Publicador e Julgador de recursos. Com necessidade clara, dois: Julgador e Elaborador. Os outros nove ficam como estão. |
| A concessão múltipla pode sair já, sozinha? | **Sim.** Não toca autorização, só a tela e um comando novo que chama os que existem. Nenhum requisito exige uma confirmação por papel. |
| Dá para aproveitar a estrutura sem reescrever a autorização? | **Sim, com um custo que não é pequeno.** Não há ponto único por onde os dois níveis entrem. Entram família por família, no molde que a casa já usa em seis lugares: "permissão da unidade **ou** vínculo neste objeto". |
| Como evitar que vire burocracia? | Três regras: o que vale para a unidade se concede uma vez e não se repete por Processo; o que vale para um Processo termina com ele, sem ninguém retirar; e a tela mostra o conjunto de uma pessoa, em vez de um papel por vez. |
| O que fazer primeiro? | **A concessão múltipla, e três leituras que não mexem em autorização** (seção 9). Os dois níveis esperam um campus real mostrar a portaria dele. |

## 2. O que foi verificado

**No código.**

- A concessão recebe um papel por chamada: `conceder(ator, *, pessoa, escopo, papel, motivo, …)`, em `seguranca/application/acessos.py:284`. A tela envia um `<select name="papel">` único (`acessos_conceder.html`), e a view lê um `papel` só (`interface/acessos.py:370`).
- O modelo acumula papéis sem dificuldade: `Vinculo` é pessoa × escopo × papel, e a mesma pessoa pode ter vários (`seguranca/models.py:61`). O limite é da tela, e não do dado.
- O ator é montado a cada requisição, com as permissões dos papéis **da unidade ativa** (`interface/identidade.py`, `_resolucao_institucional`). `Actor.can(permissao)` e `require_permission` não recebem objeto: perguntam só "tem a permissão?".
- São 76 chamadas a `require_permission`, 149 a `.can(` e 35 a `require_authorization_base`. Nos comandos, a permissão é conferida na primeira linha, antes de o Edital ser carregado.

**Na tela real.** Subi o GPS num banco descartável, com a entrada de homologação, e um roteiro de navegador concedeu três papéis à mesma pessoa ([roteiros/medir.py](roteiros/medir.py)):

| Para dar três papéis a João | Hoje (medido) | Protótipo (medido) |
|---|---|---|
| Cliques | 12, mais 3 escolhas no seletor | 8 |
| Buscas da mesma pessoa | 3 | 1 |
| Motivos digitados | 3 | 1 |
| Conferências | 3 | 1 |
| Páginas carregadas | 12 | 5 |
| Envios ao servidor | 9 | 3 |

O ganho em cliques é modesto. O ganho real é outro: hoje quem concede nunca vê o conjunto. A tela não lembra a pessoa entre um papel e outro, o seletor não diz o que ela já tem, e o papel repetido só é recusado depois de "Conferir" ([captura](capturas/atual-07-papel-repetido.png)). A lista tem uma linha por vínculo, de modo que João aparece três vezes ([captura](capturas/atual-05-tres-papeis.png)).

**Nas decisões já registradas.** Três pesam mais que as outras:

- **Quem concede papel é o Administrador de acessos, separado do Gestor.** Você decidiu isso em 30/10 (proposta 3 da `106`, repetida na `107`). O estudo de identidade registrou a alternativa e o motivo da recusa: "o Gestor concede ao cúmplice que lhe concede de volta".
- **Papel não decorre da comissão** (`249`, FR-15206), e quem entra só pela comissão não tem permissão nenhuma (FR-15201). Você aceitou que quem conduz dê **entrada**. Não aceitou que dê **permissão**.
- **Mecanismo novo só para problema concreto, e não para possibilidade futura** (`110`, D-002, com a frase "vale daqui em diante").

## 3. Frente A: conceder vários papéis de uma vez

### O feedback procede

O que a pessoa relatou é exato, e a tabela acima mede. A spec `196` trata o acúmulo de papéis como caso comum na equipe de duas ou três pessoas, e a tela trata como exceção.

### A proposta

Trocar "conceder um papel" por "definir as responsabilidades de uma pessoa":

1. A lista de Acessos passa a ter **uma linha por pessoa**, com as responsabilidades dela e um "Alterar".
2. Busca-se a pessoa uma vez. O resultado traz o e-mail, por causa dos homônimos, e o que ela já tem.
3. A página da pessoa mostra o que ela tem e por quê, e as responsabilidades em caixas de seleção, agrupadas pela natureza do trabalho. Cada caixa traz a frase do que permite. O que já tem vem marcado. **Desmarcar é retirar**: incluir e retirar saem na mesma conferência.
4. Uma conferência só: passa a ter, deixa de ter, continua com, e a consequência.
5. Um motivo, e uma confirmação.

### Os pontos que o pedido mandou avaliar

| Ponto | Avaliação |
|---|---|
| Papéis ou responsabilidades? | **O nome do papel, com a frase do que ele permite ao lado.** O nome é o que está na portaria, no manual e na trilha; trocá-lo por uma lista de capacidades criaria um segundo vocabulário. O agrupamento por natureza dá a linguagem de negócio. |
| Papéis já concedidos | Vêm marcados, com "já tem". Não há como pedir de novo o que existe. |
| Concessão redundante | Deixa de existir como erro: a tela parte do estado atual. |
| Combinações incompatíveis | **Não há combinação proibida.** A regra é do ato: uma só pessoa não elabora, homologa e publica o mesmo Edital (`001`, FR-021). Acumular os três papéis é permitido e comum. A tela avisa, e não bloqueia. |
| Autoconcessão | Continua recusada. A própria pessoa não aparece na busca, e a linha dela na lista não tem "Alterar". |
| Revogação indevida | Desmarcar por engano aparece na conferência como "deixa de ter", em destaque, antes de gravar. |
| Falha parcial | **Ou tudo, ou nada.** Uma alteração de acesso que grava metade deixa a pessoa num estado que ninguém conferiu. |
| Concorrência | O comando atual já tranca a pessoa. Se o acesso mudou entre a conferência e a confirmação, nada é gravado e a conferência volta com o que ainda falta. O protótipo simula isso. |
| Trilha | **Um registro por papel**, como hoje: um vínculo e um evento para cada um. |
| Correlação | Já existe e é por requisição. Vários papéis num envio saem com a mesma, sem campo novo. Há dois precedentes no código. |
| Motivo | Um para a operação, repetido em cada registro. Nenhum requisito pede um motivo por papel. |

### O que A toca nas specs

A `107` pede que toda concessão passe por uma tela de confirmação que mostre "pessoa, unidade, papel, alcance e consequência" (FR-3116). O texto está no singular, e convém emendá-lo. A Constituição já cobre o caso: ato sobre vários objetos mostra o alcance antes da confirmação e preserva a autoria de cada registro.

## 4. Frente B: papéis em dois níveis

### O que o GPS já tem

A decisão por objeto não é novidade aqui. Ela existe em seis lugares, sempre na forma "permissão da unidade **ou** vínculo neste objeto":

| Onde | Como decide | Como termina |
|---|---|---|
| Gerir a comissão | `comissao:gerir` na unidade, ou presidir este Processo | remoção, ou fim do Processo |
| Comunicado do Edital | papel, ou presidência | idem |
| Aviso aos candidatos | papel, ou gestão da comissão | idem |
| Avaliar | só a alocação na Etapa | inativação |
| Conferir documentos | gestão, ou alocação por Perfil | revogação |
| **Formalização** | **papel na unidade e designação por Edital**, as duas juntas | revogação com motivo |

A Formalização é o precedente mais próximo: papel dado pela administração de acessos, designação por Edital dada pela presidência, entre quem já tem o papel. Foi decisão sua, de 12/11.

### Matriz de papéis por nível

| Papel | Unidade | Processo | Por quê |
|---|---|---|---|
| Elaborador | sim | **sim** | No campus, quem redige é a própria comissão. Hoje, para isso, a pessoa ganha a edição dos rascunhos da unidade inteira. |
| Julgador de recursos | sim | **sim** | A portaria costuma nomear quem julga os recursos daquele certame. Hoje quem tem o papel julga os de todos. |
| Homologador | sim | possível | Homologar é controle. Tende a ser pessoa fixa da unidade. Só faz sentido por Processo se a portaria nomear quem homologa. |
| Publicador | sim | possível | Idem. Publicar é ato da instituição. |
| Gestor | sim | não | Cria e encerra Processos; está acima deles. "Gestor de um Processo" é a presidência, que já existe. |
| Presidência e membros | — | sim | Como hoje (`011`, `249`, `250`). |
| Avaliador | — | por Etapa | Como hoje. Não vejo razão para um avaliador da unidade. |
| Conferência de documentos | — | por Perfil | Como hoje. |
| Formalização | sim, sem efeito sozinho | por Edital | Como hoje (`117`). |
| Captação | sim | por Edital, por convite | Como hoje (`233`). |
| Apoio ao atendimento | sim | não | O alcance é a inscrição na unidade, e há dado pessoal. Por Edital seria outra regra de leitura. |
| Auditor, Exportador, Comunicação | sim | não | Não achei caso que peça o recorte. |
| Administrador de acessos | sim | não | Dá acesso e não conduz. |
| Administrador institucional | institucional | não | Só pela implantação. |

Não proponho papel por Edital, por Etapa nem por Perfil para os quatro primeiros. A comissão é do Processo, e a `117` mostrou o custo do recorte fino: desligar alguém passa a exigir retirada Edital por Edital.

### Quem concede e quem retira

A hipótese do pedido é: a administração de acessos concede na unidade, o Gestor concede no Processo. **Ela contraria a sua decisão de 30/10**, e o risco é concreto. Hoje, para um Edital chegar a público, três pessoas participam: quem conduz, quem dá o acesso e ao menos mais uma no ato. Se o Gestor puder nomear o homologador e o publicador do próprio Processo, bastam duas. O controlado passa a escolher quem o controla.

| Responsabilidade | Na unidade | No Processo: recomendação |
|---|---|---|
| Elaborar | Administração de acessos | **Quem monta a equipe** (Gestor ou presidência). Redigir não produz efeito sozinho: sem homologação e publicação, nada sai. |
| Homologar, publicar, julgar | Administração de acessos | **Administração de acessos.** São atos de controle. |
| Comissão, presidência, Etapas | — | Gestor ou presidência, como hoje |
| Formalização | Administração de acessos | Presidência ou administração de acessos, como hoje |

Quem concede retira, pela mesma regra. Ninguém designa a si mesmo, como já vale na Formalização. A decisão é sua, e está na seção 10.

### Regras de composição e de encerramento

1. **O que a pessoa pode é a soma das origens.** Nenhuma origem subtrai de outra.
2. **Cada origem tem vida própria.** Retirar uma não mexe nas demais.
3. **O que vem do Processo é lido do estado, e não gravado como papel.** É a regra da `249`.
4. **A suspensão vence tudo:** a da unidade, naquela unidade; a institucional, em todas.
5. **O impedimento é do ato e compara a pessoa**, qualquer que seja a origem do acesso.
6. **Cada unidade é um mundo.** A pessoa age na unidade ativa, e nada de uma vaza para outra.
7. **Tudo vale na ação seguinte**, com a sessão aberta. Já é assim: nada de papel fica na sessão.

Os onze exemplos do pedido:

| # | Caso | Resultado |
|---|---|---|
| 1 | Maria, Elaboradora da unidade | Elabora em todos os Processos, inclusive os futuros. |
| 2 | João, Elaborador só do Processo A | Elabora no A. O B responde como inexistente. |
| 3 | Pedro, Publicador da unidade e presidente do A | Publica em todos e conduz o A. As duas origens somam. |
| 4 | Ana, Homologadora do A e Elaboradora do B | Cada uma no seu Processo. Não homologa no B nem elabora no A. |
| 5 | Carlos, o mesmo papel pela unidade e pelo Processo | Não ganha nada a mais. A designação diz que ele **responde** por aquele Processo (ver abaixo). |
| 6 | Perde o papel da unidade, mantém a designação | Continua no Processo designado, e só nele. |
| 7 | Sai da comissão, mantém o papel da unidade | Continua com o papel. Perde só o que era da comissão. |
| 8 | O Processo é encerrado | As designações dele deixam de valer. As dos outros não mudam. Há uma exceção a decidir (seção 10, D-4). |
| 9 | Tem a autorização, mas está impedida | A autorização não muda. O ato é recusado, com o motivo, como hoje. |
| 10 | Suspensa na unidade | Nada vale ali, de origem nenhuma, até a reversão. Nada é retirado. |
| 11 | Responsabilidades em unidades distintas | Troca de unidade na barra. Cada uma com o que é seu. |

### Exceção negativa: não

O pedido manda não criar "impedir alguém com papel da unidade de atuar em tal Processo" sem necessidade concreta. Não achei essa necessidade. O conflito de interesse já tem tratamento no ato: sete razões de impedimento no julgamento de recurso, o impedimento do avaliador e a segregação do Edital. Uma lista de exclusão criaria precedência entre regras, que é o que torna um sistema de permissões difícil de explicar.

### Autorizado e responsável

Hoje a diferença existe só para os vínculos nominais. Para os papéis da unidade, não:

- Cinco Homologadores, um Edital submetido: **a mesma linha aparece para os cinco**, em "Requerem sua ação". Ninguém assume, e a tela não diz quantos outros a veem.
- A `196` sabia disso e registrou: com duas ou três pessoas, tudo bem; "numa unidade maior isso vira ruído, e a decisão de restringir volta com evidência da comissão real". A mesma spec proíbe a página de gravar tarefa ou responsável.

Os dois níveis respondem a isso sem estado novo: **a designação no Processo é o que diz quem responde.**

- Quem foi designado vê a atividade como "designada a você".
- Quem só tem o papel na unidade continua podendo, e vê "responsável: fulano".
- Sem designação, tudo fica como hoje.

Isso dá sentido ao caso 5: designar quem já pode não muda o acesso, muda a responsabilidade. Não proponho um botão "assumir". Ele gravaria tarefa, que a `196` proíbe, e a designação já resolve.

Há um passo mais barato, que não depende dos dois níveis: a linha dizer "disponível a você e a mais 4". É só texto.

## 5. Atual e proposto

| | Hoje | Proposto |
|---|---|---|
| Vários papéis à mesma pessoa | um por vez, com busca, motivo e conferência repetidos | uma operação |
| Incluir e retirar juntos | não: são telas diferentes | sim, na mesma conferência |
| Lista de Acessos | uma linha por vínculo | uma linha por pessoa |
| Elaborar, homologar, publicar, julgar | só na unidade inteira | na unidade, ou num Processo |
| Fim do acesso de quem veio para um certame | alguém precisa lembrar de revogar | termina com o Processo |
| Quem responde pelo ato, entre vários autorizados | ninguém | quem foi designado no Processo |
| Equipe do Processo | mostra, da unidade, só quem publica e quem julga | mostra as quatro responsabilidades, com quem responde e quem também pode |
| Quem concede papel | administração de acessos | administração de acessos; no Processo, a elaboração por quem monta a equipe |

## 6. A interface

### As três alternativas

| | Como é | Avaliação |
|---|---|---|
| A | Acessos da unidade para os papéis gerais; Equipe do Processo para os específicos | Simples, mas quem olha uma pessoa não vê o todo, e quem olha um Processo não vê quem vem da unidade. |
| B | Uma tela só de concessão, com a escolha do nível | É onde se concede a mais sem querer. No exemplo do pedido, "Em todos os processos da unidade" vem marcado. O erro mais caro fica a um clique de distância. |
| **C** | Cada área com a sua tela, as mesmas peças e uma visão consolidada da pessoa | **Recomendada.** Quem monta a equipe trabalha no Processo e não consegue conceder além dele. Quem administra acessos vê a pessoa inteira. |

Duas regras de desenho, tiradas da `250`:

- **Nenhum alcance vem marcado.** Como a presidência, que ninguém recebe por omissão.
- **A tela do Processo só oferece o Processo.** Para valer na unidade, o caminho é Acessos, e a tela diz isso.

### As perguntas do operador

| Pergunta | Onde se responde no protótipo |
|---|---|
| Quem pode trabalhar neste Processo? | Equipe: "Quem pode trabalhar neste Processo", em três grupos |
| Quem foi designado só para ele? | O primeiro dos três grupos, e a marca "Responsável" |
| Quem pode elaborar, homologar, publicar? | Uma linha para cada, em "Do Processo" |
| Quem responde por cada atividade? | A marca "Responsável"; sem ela, a linha diz "ninguém responde por este Processo em particular" |
| Por que esta pessoa tem acesso? | "por quê?", ao lado de cada nome; e a página da pessoa, em Acessos |
| O que acontece se eu remover? | O painel de retirar: o que acontece e quem continua podendo |
| Quais acessos permanecem? | O mesmo painel: "o que a pessoa mantém" |

A lista não cresce com a unidade. Quem vem da unidade aparece agrupado por responsabilidade, com "e mais N", e nunca como linha na tabela de pessoas.

A página Equipe da `250` é aproveitada inteira. A vista "Responsabilidades" já separa o que é do Processo, de cada Etapa, do Edital e da unidade. A proposta acrescenta quatro linhas ao primeiro bloco.

## 7. Simulações

Custos unitários: a concessão de hoje foi medida (4 cliques, 1 escolha, 2 campos e 3 envios por papel). A revogação de hoje foi lida do template, e não medida: 2 cliques, 1 campo, 2 envios. Os do protótipo foram medidos nele. O resto é multiplicação, e as hipóteses de cada cenário estão na primeira coluna.

| Cenário | Hoje | Só a Frente A | Com os dois níveis |
|---|---|---|---|
| **Equipe permanente.** 6 pessoas, 10 papéis, 10 Processos por ano | 10 concessões, uma vez. Por Processo, nada. | 6 operações, uma vez | Igual à Frente A. **Nada por Processo**, e é o teste que o modelo tem de passar |
| **10 Processos, equipes independentes.** 4 pessoas por Processo, cada uma com um papel | 40 concessões e 40 revogações por ano. Enquanto dura, cada pessoa alcança os outros 9 Processos: 360 pares pessoa e Processo indevidos | Igual a hoje: com um papel por pessoa, A não ajuda | 40 designações. Nenhuma revogação. Nenhum alcance indevido |
| **Híbrido.** Homologador e Publicador fixos; elaboração e recursos por Processo | 22 concessões, 20 revogações, 180 pares indevidos | Igual a hoje | 2 concessões e 20 designações |
| **Um servidor com quatro papéis** | 16 cliques, 4 escolhas, 4 buscas, 4 motivos, 12 envios | 9 cliques, 1 busca, 1 motivo, 3 envios | Igual à Frente A |
| **Um servidor com papéis diferentes em cinco Processos** | Não se expressa. O que dá é conceder na unidade a soma dos papéis: pode tudo em todos | Igual a hoje | 5 designações, uma em cada Processo |
| **Mesmo papel pela unidade e pelo Processo** | Não existe | Não existe | Não muda o acesso; define quem responde |
| **Comissão de 40** | 5 cliques, com a lista colada (medido na `250`) | Igual | Igual, mais até 4 linhas de responsabilidade. Não são 40 linhas |

**Tempo.** Não cronometrei pessoas. Pelo modelo de teclas (cerca de 2,7 s por clique, 0,3 s por caractere, e a leitura da conferência), três papéis levam por volta de um minuto e meio hoje, e 40 segundos no protótipo. É estimativa.

**Risco de erro.** Hoje: repetir o papel, pular um e não notar, esquecer a revogação ao fim do certame. Com a Frente A, os dois primeiros somem. O terceiro só some com os dois níveis.

**A leitura honesta.** Para a equipe permanente, os dois níveis não trazem ganho nenhum. Trazem para o campus, e o ganho ali é de segurança, e não de cliques: hoje a pessoa chamada para um certame alcança todos.

## 8. Arquitetura e impacto

### Não há ponto único

- `Actor.can` e `require_permission` não olham objeto. Se a permissão de "Homologador do Processo A" fosse somada ao ator, valeria na unidade inteira.
- Somá-la só nas rotas que trazem o Processo no endereço parece barato, e **vaza**. O middleware que faz algo parecido hoje (`porta_do_nao_publicado`) decide leitura, e não ato, e não cobre as rotas de recurso, de inscrição e de aviso, os fragmentos que recebem o Edital por parâmetro, nem os envios com o identificador no corpo. O reaproveitamento lê um segundo Edital, de outro Processo.
- Os comandos conferem a permissão antes de carregar o Edital. Para decidir por Processo, a conferência tem de vir depois.

### A menor alteração que atende

1. **Uma tabela nova, só de inclusão, para a designação no Processo**, com a revogação dela. É o molde da Formalização. **Não uma coluna em `Vinculo`:** todo leitor de vínculo vigente passaria a tratar a designação como papel da unidade se esquecesse um filtro. Na tabela nova, o esquecimento nega; na coluna, concede.
2. **O ator continua sem permissão a mais.** Ele passa a carregar as designações, lidas na mesma consulta que já traz papéis, comissões e suspensões. O teto de duas consultas por ação se mantém.
3. **Uma função por família**, no molde de `pode_gerir_comissao`: permissão da unidade, ou designação neste Processo, devolvendo a base que vai à trilha.
4. **A leitura do não publicado** ganha uma linha: designado lê o conteúdo daquele Processo. Quem só tem designação entra como quem entra só pela comissão.

O tamanho, por família, pelo levantamento do código:

| Família | Pontos de ato | Observação |
|---|---|---|
| Julgar recursos | 3 | A menor. O Julgador não lê rascunho, e isso simplifica. |
| Comunicado e aviso | 1 cada | Já decidem por Processo. É acrescentar uma base. |
| Publicar | 5 comandos | Edital, Retificação e três de resultado, sem carregador comum. |
| Homologar | 3 atos do Edital e as transições da Retificação | Tamanho médio. |
| Elaborar | 19 comandos, 14 carregadores | A maior. Pede antes juntar os carregadores num só. |
| Listas e sinais | Minhas atividades, a faixa de trabalho, "quem faz o quê", Supervisão | Leem por unidade. São o que mais muda. |

É uma revisão das autorizações de quatro famílias, e não uma reescrita do sistema. Mas não é pequena, e o risco é o de toda mudança de permissão: o erro não aparece como falha, aparece como acesso a mais. A rede que existe ajuda: há um teste que varre toda rota da gestão.

### O que fica como está

O catálogo de papéis, a concessão na unidade, a comissão, a suspensão, a segregação, os impedimentos, a entrada institucional e a API administrativa, que usa token e não recebe designação.

### Emendas prováveis

`106` (FR-3017), `112` (FR-3502 a FR-3504), `161` (FR-6907), `196` (FR-9805, FR-9812), `249` (FR-15200, FR-15201, FR-15215) e `250` (FR-15322, FR-15325). Mais duas tabelas só de inclusão, de 103 para 105.

## 9. Ordem recomendada

| # | Entrega | Mexe em autorização? | Depende de quê |
|---|---|---|---|
| 1 | **Concessão múltipla**, com a lista por pessoa | Não | Nada. Pode começar já |
| 2 | **Equipe: o bloco "Da unidade" completo.** Hoje mostra quem publica e quem julga. Faltam quem elabora, quem homologa e quem conduz, e "quem pode trabalhar neste Processo" | Não, só leitura | Nada |
| 3 | **Minhas atividades: "disponível a você e a mais N"** | Não, só texto | Nada |
| 4 | **Página da pessoa completa:** Etapas, conferência e Formalização, que hoje não aparecem nela | Não | Nada |
| 5 | **Julgador por Processo** | Sim, a menor família | Um campus real, e D-1 a D-4 |
| 6 | **Elaborador por Processo** | Sim, a maior | O item 5 em uso |
| 7 | Homologador e Publicador por Processo | Sim | Uma portaria real que os nomeie |
| — | Portaria da comissão | — | Estudo próprio |

Os itens 1 a 4 são independentes entre si e podem andar em paralelo. Nenhum cria retrabalho para os dois níveis: o protótipo mostra a mesma tela da concessão recebendo "onde vale" depois, sem mudar o resto.

Os itens 2 e 4 respondem a cinco das nove perguntas do operador, sem tocar em permissão: quem pode trabalhar no Processo, quem elabora, quem homologa, quem publica e por que a pessoa tem acesso.

**Sobre a portaria.** Hoje ela é texto livre no motivo da concessão. A comissão não tem campo para ela, por decisão da `011`: o sistema guarda quem tem acesso operacional, e não a composição formal. Um campo opcional de ato ao constituir a equipe é barato. Um registro de portarias é outro produto.

## 10. Decisões que dependem de você

| # | Decisão | Opções | Recomendação |
|---|---|---|---|
| D-1 | Quem designa no Processo | (a) só a administração de acessos; (b) quem monta a equipe designa a elaboração, e a administração de acessos o resto; (c) o Gestor designa tudo | **(b).** A (c) altera a sua decisão de 30/10 e reduz de três para duas as pessoas necessárias para publicar um Edital |
| D-2 | Fazer os dois níveis agora, ou esperar um campus | — | **Esperar.** Fazer já os itens 1 a 4 |
| D-3 | Quais papéis admitem o Processo | os quatro; ou só Julgador e Elaborador | Começar pelos dois |
| D-4 | Quando a designação termina | com o encerramento; ou só com o cancelamento | **A decidir com cuidado.** O recurso continua julgável e o Edital continua retificável depois do encerramento (`196`, FR-9803). Se a designação acabar no encerramento, o julgador designado perde o recurso pendente. Os protótipos dizem "termina com o Processo" e deixam isso em aberto |
| D-5 | Designar quem já tem o papel na unidade define o responsável? | sim; ou a designação só serve a quem não tem o papel | Sim. É a resposta mais barata para "quem responde" |
| D-6 | A concessão múltipla | tudo ou nada; motivo único; incluir e retirar na mesma conferência | As três, como no protótipo |
| D-7 | O designado precisa integrar a comissão? | sim; não | Não. Quem homologa e quem julga costuma ser de fora dela, e para o julgador isso já é decisão da `018` |
| D-8 | Ato ou portaria na constituição da equipe | nada; campo opcional; registro próprio | Campo opcional, e só se um campus pedir |

## 11. O que não foi provado

- **A realidade dos campi.** Tudo o que se diz aqui sobre comissão por portaria vem do pedido. Nenhuma portaria real foi lida, e nenhum campus foi ouvido.
- **Os protótipos não foram vistos por quem administra acessos.** As contagens de cliques são de roteiro, e não de pessoas.
- **O tempo é estimado**, e não cronometrado.
- **O tamanho da Frente B** vem de um levantamento por leitura do código, sem implementar nada. As contagens de pontos por família podem variar.
- **A entrada foi pelo provedor de homologação**, e não pelo diretório do Ifes.
- **Leitor de tela:** os protótipos usam a marcação da gestão, mas não foram usados com um.

## Como repetir

- A medição da tela real: banco descartável `ps_auditoria_governanca`, [roteiros/semear.py](roteiros/semear.py) e [roteiros/medir.py](roteiros/medir.py), com o servidor na porta 8297 e `GESTAO_PROVEDOR_INSTITUCIONAL=tests.homologacao.provedor.ProvedorDeHomologacao`. Os caminhos de saída dentro dos roteiros são os desta sessão, e pedem ajuste.
- Os protótipos: `python3 roteiros/montar.py` lê as folhas reais da gestão e a casca que o GPS respondeu, e grava os dois arquivos. [roteiros/conferir_prototipos.py](roteiros/conferir_prototipos.py) os percorre e grava as [capturas](capturas/).
