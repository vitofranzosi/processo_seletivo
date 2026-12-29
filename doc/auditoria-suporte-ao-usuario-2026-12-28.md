# Auditoria da capacidade de suporte ao usuário — 28/12/2026

Sobre a `main` em `4c2ac6ef2`. O pedido chegou como texto colado: auditar, executar, demonstrar e
propor, **sem implementar**. Na auditoria, nada no produto foi alterado.

> **Revisto no mesmo dia, depois do parecer do usuário.** A proposta é uma **tela de consulta para a
> equipe**, e não um sistema de chamados: o candidato escreve para o e-mail do Edital, quem lê essa
> caixa consulta o GPS e responde pelo mesmo e-mail. O nome passou de "Atendimento" para "Consulta de candidato", e depois
> para **"Apoio ao atendimento"**. A primeira versão da tela subiu de prioridade, e a decisão sobre quem perdeu o
> e-mail (D-4) passou a ser anterior à produção. O registro (P0) é a spec
> [`235`](../specs/235-registro-do-que-se-perde/spec.md). O e-mail de contato por Edital está sendo
> resolvido em outra frente, e esta proposta conta com ele.

> **Implementado em 28/12/2026.** O usuário aprovou as propostas com ajustes, e as specs `235` (registro) e
> [`236`](../specs/236-apoio-ao-atendimento/spec.md) (tela) foram construídas. A tela se chama **Apoio ao atendimento**,
> porque também serve às dúvidas da equipe, e o identificador do erro, **código de referência**. As 29 perguntas foram
> refeitas: **24 se resolvem pela tela, eram 8** — veja o
> [comparativo](auditoria-suporte-ao-usuario-2026-12-28/comparativo.md). O texto abaixo é o da auditoria, de antes.

| Anexo | O que traz |
|---|---|
| [A — Inventário](auditoria-suporte-ao-usuario-2026-12-28/inventario.md) | O que o GPS registra, onde, por quanto tempo e quem lê |
| [B — Perguntas](auditoria-suporte-ao-usuario-2026-12-28/perguntas.md) | O que foi executado e a matriz de 30 perguntas × capacidade de hoje |
| [C — E-mails](auditoria-suporte-ao-usuario-2026-12-28/emails.md) | Rastreabilidade das dezessete situações de envio |
| [D — Comparativo](auditoria-suporte-ao-usuario-2026-12-28/comparativo.md) | As mesmas 29 perguntas depois da `235` e da `236`, com as telas reais |
| [Protótipo](auditoria-suporte-ao-usuario-2026-12-28/prototipo/index.html) | Nove telas navegáveis, com as folhas de estilo do GPS |
| [Capturas](auditoria-suporte-ao-usuario-2026-12-28/capturas/) | Dez do sistema de hoje, sete do protótipo |
| [Evidências](auditoria-suporte-ao-usuario-2026-12-28/evidencias/) | Os roteiros executados e as saídas |

## 1. A resposta

**Se o GPS entrasse em produção amanhã, o suporte atenderia bem o que acontece depois da inscrição e
mal o que acontece na porta de entrada.**

Depois da inscrição, o GPS já responde: por que a pessoa está naquela posição, se foi convocada, se
o e-mail da convocação saiu e por que não saiu, o que falta entregar. As specs `212` a `231`
construíram isso, e funciona — reproduzi "não recebi minha convocação" até a frase "não saiu: o
servidor de correio recusou a mensagem" e o botão de reenviar.

Na porta de entrada, não. Três limitações pesam mais que todas as outras:

1. **A tentativa que o sistema recusa não deixa rastro.** Uma candidata fictícia fez onze gestos para
   se inscrever; seis foram recusados — dois deles tentativas de envio — e nenhum dos seis ficou em
   lugar algum: nem na trilha, nem no banco, nem no log. Se alguém disser "tentei enviar às 16h58 e
   o prazo acabou às 17h", o GPS não confirma nem desmente.
2. **O pedido de código de acesso é apagado na madrugada seguinte.** Enquanto existe, guarda o
   endereço, a hora e se o correio aceitou — a `222` acrescentou isso. Rodei a limpeza diária com o
   relógio um dia adiante: os vinte pedidos sumiram. "Pedi o código ontem e não chegou" não tem
   resposta nem para quem tem acesso ao banco.
3. **Quem atende não tem por onde olhar.** Não existe papel só de leitura: ler a ficha de uma
   inscrição exige ser **Gestor**, que também cancela Edital e gere comissão. Não existe busca de
   candidato entre Editais, e **nenhuma tela procura por e-mail** — que é a credencial. Boa parte do
   que o banco já guarda (os eventos do rascunho, a falha da confirmação por e-mail, os e-mails da
   conta, o endereço e o código de recusa de cada aviso) não aparece em tela nenhuma.

Das 29 perguntas avaliadas, 8 se resolvem pela tela, 8 em parte, 4 só com terminal e 8 não têm
resposta; o que resta — "deu erro na inscrição" — cai num dos dois últimos grupos, conforme tenha
sido falha do sistema ou recusa.

**O que resolver primeiro** é o que não se recupera depois: passar a gravar as tentativas recusadas,
guardar os pedidos de código por mais que um dia, mostrar um código na página de erro, e
registrar os e-mails que hoje saem sem deixar marca. São cinco mudanças pequenas e sem tela (§7,
P0). A tela de consulta vem em seguida, numa primeira versão enxuta: ela lê o que o P0 grava.

## 2. Como foi feita

- **Leitura**: quatro levantamentos independentes do código — e-mails; trilha, log e erro; jornada
  do candidato; gestão e papéis —, com arquivo e linha. Estão consolidados no anexo A.
- **Execução**: banco isolado, papéis próprios, os cenários de treinamento `C02`, `C03`, `C08` a
  `C12` e `C26`, pessoas fictícias, e um servidor de correio de mentira que aceita, recusa por
  endereço (550 e 452) ou sai do ar. As telas da gestão foram percorridas no navegador; a jornada do
  candidato, por um cliente HTTP em processo sobre o mesmo banco, o que permitiu anotar o log de
  cada passo. Nenhuma mensagem saiu da máquina.
- **O que não foi executado** está na §10.

## 3. O que o GPS já tem

O anexo A traz tudo. O essencial:

| Onde está | Exemplos |
|---|---|
| **Em tela, e bom** | Percurso da pessoa (`230`); por que esta ordem (`228`, `229`); convocação da pessoa, com a situação do aviso e o reenvio (`214`, `231`); Minhas atividades; página 403 que diz a quem pedir; Diagnóstico do ambiente (`222`, `224`) |
| **No banco, sem tela** | Abrir, salvar, anexar, remover e enviar a inscrição; a confirmação por e-mail que falhou; os e-mails da conta e qual é o principal; o endereço, a hora e o código SMTP de cada tentativa de aviso; o pedido de código (por um dia) |
| **Só no log** | O erro 500; por que o código não saiu; o pedido barrado por limite; a falha dos e-mails de cancelamento e renúncia |
| **Em lugar nenhum** | Envio de inscrição recusado; upload recusado; recurso recusado; o arquivo que foi substituído; a troca do e-mail principal; a correção de nome ou CPF; a entrada e a saída do candidato |

A última linha é a que importa: uma tela se constrói depois, um fato que não foi gravado não volta.

## 4. E-mails

Dezessete situações de envio, em três regimes (anexo C):

- **A fila dos avisos** (treze origens) guarda tudo, para sempre: o texto, o endereço congelado, cada
  tentativa, o código da recusa. Reproduzido: `FALHA_DEFINITIVA SMTPRecipientsRefused 550`. A tela
  mostra só "1 — falha".
- **As síncronas com registro** (código de acesso, confirmação da inscrição, convocação individual,
  convite, mensagem de teste) guardam cada uma um pedaço diferente.
- **As síncronas sem registro** — mudança de credencial, aviso de cancelamento, recibo da renúncia,
  renúncia sem efeito, caso de CPF à equipe — não deixam nada. São justamente as que acompanham atos
  irreversíveis.

Em nenhuma se sabe se a mensagem **chegou**. O GPS entrega ao servidor de correio do Ifes e recebe uma
resposta; daí em diante é do correio. O que encurta essa distância, em ordem de custo: guardar o
`Message-ID` e a resposta do servidor (para o setor de correio rastrear); um endereço de devolução
que alguém leia; e nada além disso. Confirmação de leitura não se busca.

Um achado da execução que não estava em nenhuma leitura: **o código de acesso é a única confirmação
de entrega que o GPS tem**. Quando a pessoa digita o código, a mensagem chegou. O protótipo usa isso.

## 5. Histórico de atividades — o que gravar e o que não

O pedido distingue cinco coisas, e a distinção organiza a proposta:

| O que é | Para quem | No GPS hoje | O que fazer |
|---|---|---|---|
| **Trilha de auditoria** — atos consumados, imutável | Auditor, controle | Completa para os atos; exclui de propósito a jornada do candidato das telas | Não mexer na regra; só ler por pessoa |
| **Histórico por pessoa** — atos e **tentativas**, por pessoa | Quem atende | Não existe | É a lacuna. Compõe-se da trilha, dos avisos e de um registro novo das recusas |
| **Log técnico** | Infraestrutura | JSON no journald, sem correlação no erro | Levar a correlação a toda linha |
| **Monitoramento** | Infraestrutura, administrador | Diagnóstico do ambiente | Acrescentar as contagens de recusa |
| **Telemetria de uso** | Produto | Não existe | **Não recomendo** agora |

O que **vale gravar**: a tentativa recusada de um ato que tem prazo ou consequência — enviar a
inscrição, anexar documento, recorrer, enviar o requerimento, cancelar, renunciar —, com o instante,
o motivo e a correlação; o pedido de código e o seu desfecho; a entrada; a mudança de cadastro.

O que **não vale**: cada página aberta, cada clique, o conteúdo do que foi digitado, o endereço de
rede em claro, o arquivo recusado. Custam espaço e expõem a pessoa, e nenhuma das trinta perguntas
precisou deles. A única leitura de página que se justifica já é gravada: abrir a convocação.

O que **nunca se terá**: o que não chegou ao servidor — conexão que caiu, aba fechada, arquivo que o
nginx recusou por tamanho antes de a aplicação ver. A tela de consulta tem de dizer isso, para
que ausência de registro não vire prova de que a pessoa não tentou.

## 6. Ver como o usuário

Não existe, e **recomendo não construir como no Moodle**. Num certame, o que o candidato faz no portal
é ato com autoria: enviar, cancelar, recorrer, renunciar. Uma sessão em nome dele — mesmo "somente
leitura" — passa pelas mesmas rotas, e basta um caminho esquecido para alguém da equipe praticar um
ato como candidato. O seletor de identidade do desenvolvimento mostra o risco: produção recusa subir
com ele ligado, e é a decisão certa.

O que quem responde precisa não é a tela do candidato; é a **resposta** que a tela daria. E o GPS já
calcula essa resposta, ação por ação: por que o rascunho não envia, por que não cabe recurso, por que
o requerimento não abre, por que a renúncia não é oferecida. Há sete funções dessas, espalhadas
(anexo A.4). A proposta as reúne num bloco — "o que ela consegue fazer agora" —, com o motivo de
cada ação indisponível. É o que o Moodle resolve com o "acessar como", sem o risco.

| Modalidade | Recomendação |
|---|---|
| O que a pessoa consegue fazer agora, e por quê não | **Sim** — P1; reúne regras que já existem |
| Bases de acesso de alguém da equipe | **Sim** — P1; é a leitura de "Minhas atividades" por um terceiro |
| Reproduzir a jornada em ambiente isolado | **Já existe**: os cenários de treinamento (`134`) e a homologação |
| Reconstruir uma situação passada | Em parte: a linha do tempo mostra o que houve; o estado da tela naquele instante, não |
| Visualização fiel do portal como a pessoa | **Não agora**; só se o bloco acima se mostrar insuficiente |
| Acesso assistido, praticando atos | **Não** |

## 7. A proposta

Uma página, **Apoio ao atendimento**, na gestão. Ela só lê. O protótipo tem nove telas; comece pelo [roteiro](auditoria-suporte-ao-usuario-2026-12-28/prototipo/index.html).

| Hoje | Proposta |
|---|---|
| ![](auditoria-suporte-ao-usuario-2026-12-28/capturas/02-busca-por-email-nao-acha.jpg) A busca por e-mail não acha a inscrição | ![](auditoria-suporte-ao-usuario-2026-12-28/capturas/p1-endereco-sem-conta.jpg) O endereço digitado errado, com os três pedidos |
| ![](auditoria-suporte-ao-usuario-2026-12-28/capturas/03-ficha-da-inscricao.jpg) A ficha: enviada, e o arquivo final | ![](auditoria-suporte-ao-usuario-2026-12-28/capturas/p2-pessoa-carla.jpg) O resumo, as mensagens e a linha do tempo, com as recusas |
| ![](auditoria-suporte-ao-usuario-2026-12-28/capturas/05-aviso-com-falha.jpg) O aviso: "1 — falha" | ![](auditoria-suporte-ao-usuario-2026-12-28/capturas/p3-pessoa-bernardo.jpg) O aviso de que ele provavelmente não consegue entrar |

Em cada bloco do protótipo, uma etiqueta diz de onde vem o dado: **já gravado hoje** ou **registro
novo**. Ela é a parte mais importante do protótipo, porque separa o que é só tela do que depende de
passar a gravar.

### P0 — antes da produção: o que não se recupera depois

Nenhum destes itens tem tela. Tamanho relativo: **P** (dias), **M** (uma spec pequena), **G** (uma
spec inteira).

| # | O que | Por que não espera | Tam. |
|---|---|---|---|
| **P0-1** | **Gravar a tentativa recusada** do candidato: enviar inscrição, anexar, recorrer, requerimento, cancelar, renunciar. Instante, operação, motivo, correlação; para arquivo, o requisito e o tamanho — nunca o nome, que costuma ter dado pessoal, nem o conteúdo | É a única prova de "tentei dentro do prazo". Tem de ser gravada **fora** da transação do comando, que desfaz tudo na recusa | M |
| **P0-2** | **Guardar o pedido de código** por mais que um dia, e gravar no banco o pedido barrado por limite, com o endereço | Hoje some às 03:30. É a pergunta mais provável do primeiro dia | P |
| **P0-3** | **Código de referência** na página de erro do sistema, com o horário; e a correlação em toda linha do log | O identificador já existe, no cabeçalho que ninguém vê. Sem ele, um erro relatado não se acha | P |
| **P0-4** | **Registro uniforme de cada e-mail enviado**: situação, endereço usado, instante, resultado, código da recusa, `Message-ID` | Cinco mensagens saem sem deixar marca; as outras, cada uma de um jeito. A mensagem de teste da `224` já tem o molde | M |
| **P0-5** | **Eventos de cadastro que faltam**: trocar o principal, corrigir nome, CPF ou nascimento (o fato, não o valor), reconciliar e retomar; e tamanho e resumo do arquivo em cada `ANEXAR` e `REMOVER` | "Qual versão foi recebida" e "para onde foi o aviso" dependem disso | P |
| **P0-6** | **Procedimento** escrito: quem responde o quê, e o que fazer com quem perdeu o e-mail (D-4) | Já era a pendência `CA-17`. Não é código | P |

`P0-1`, `P0-2` e `P0-4` criam dado pessoal novo ou o guardam por mais tempo: dependem das decisões
D-2 e D-3 (§9).

### P1 — a rotina de quem responde

| # | O que | Tam. |
|---|---|---|
| **P1-1** | **Ajustes nas telas que já existem**: a busca da lista de inscrições aceita e-mail; o aviso mostra endereço, hora e código da recusa; a lista de avisos mostra quantos falharam; a ficha da inscrição mostra a confirmação por e-mail, o e-mail principal atual e o link para o percurso | P |
| **P1-2** | **A tela Apoio ao atendimento, primeira versão**: procurar por nome, CPF, e-mail, protocolo ou código de referência; e a página da pessoa, com resumo, **se ela consegue entrar**, inscrições, mensagens (um resultado, detalhes ao abrir) e linha do tempo (20 mais recentes, filtro por Edital) | G |
| **P1-3** | **"O que ela consegue fazer agora"**: reúne as sete regras de disponibilidade num bloco | M |
| **P1-4** | **A pessoa da equipe**: bases de acesso, o que não aparece e por quê | M |
| **P1-5** | **No portal, para o próprio candidato**: "Sua participação" com tudo o que ele fez; as mensagens enviadas e a que falhou; a frase que diz por que não cabe recurso; e a sugestão quando o domínio do e-mail parece digitado errado | M |
| **P1-6** | **Uma permissão de consulta** e a decisão de quem a recebe (D-1) | P |
| **P1-7** | **Resposta sugerida para copiar**, com modelos fixos sobre fatos registrados, para as perguntas mais comuns. Vai ao endereço cadastrado: quem escreve de outro pode não ser a pessoa | P |

### P2 — depois

| # | O que | Observação |
|---|---|---|
| P2-1 | Sinais no Diagnóstico: recusas por motivo e por Edital | Fica possível com o P0-1 |
| P2-2 | Leitura das devoluções de e-mail | Depende do correio do Ifes aceitar um endereço de retorno |
| P2-3 | Ato institucional de corrigir cadastro: trocar o e-mail de quem perdeu o acesso, corrigir CPF | É ato do certame, com norma: quem autoriza, com que prova. Pode subir de prioridade — D-4 |
| P2-4 | Abas e mais filtros na página da pessoa | Só se o volume real pedir |

### A ordem

1. **P0**, o registro: sem ele, a tela não tem o que mostrar sobre a porta de entrada.
2. **P1-2 enxuta, com P1-6 e P1-7**, ainda na preparação para produção. Recomendei antes deixá-la
   para depois das primeiras perguntas reais e mudei de posição: sem ela, "não recebi o código", a
   pergunta mais provável do primeiro dia, dependeria de alguém no servidor.
3. **O resto do P1**, conforme o uso: as ações possíveis (P1-3), a equipe (P1-4) e o portal (P1-5).

## 8. Papéis, segurança e privacidade

**Um papel novo, de leitura.** Hoje, para ler a ficha é preciso ser Gestor. Um papel de consulta, com
permissão própria e escopo de unidade, separa quem responde de quem decide. No GPS se concede papel, e
não permissão avulsa: dividir a consulta em várias permissões só ajudaria com vários papéis.

| Capacidade | Consulta (novo) | Gestor | Presidência | Auditor | Adm. institucional | Infraestrutura |
|---|---|---|---|---|---|---|
| Procurar pessoa na unidade | ✓ | ✓ | só no Processo dela | — | — | — |
| Ver conta, inscrições, linha do tempo, mensagens | ✓ | ✓ | só no Processo dela | — | — | — |
| CPF completo e nascimento | com motivo | com motivo (já é assim) | — | — | — | — |
| Abrir documento da inscrição | — | ✓ (já é assim) | — | — | — | — |
| Reenviar mensagem | a confirmação, se a D-5 permitir | idem | aviso da convocação (já é assim) | — | — | — |
| Bases de acesso de alguém da equipe | ✓ | ✓ | — | ✓ | ✓ | — |
| Ver quem consultou quem | — | — | — | ✓ | — | — |
| Código de referência → registro técnico | o resumo | o resumo | — | — | ✓ | o log, pelo servidor |
| Alterar qualquer coisa do candidato | **nunca** | não | não | não | não | não |

O que a proposta assume, e deve ser confirmado:

- **Toda consulta a uma pessoa fica na trilha**, com quem consultou e quando — como abrir a ficha da
  inscrição já fica. O Auditor vê as de todos.
- **Mascaramento**: CPF mascarado por padrão; endereço de e-mail abreviado nas listas; nenhum código
  de acesso, nenhum conteúdo de documento, nenhuma pilha de erro, nenhum endereço de rede.
- **Quem pergunta pode não ser a pessoa.** A resposta vai ao endereço cadastrado, ou é genérica.
- **A busca** pede três letras do nome ou do e-mail, e CPF e protocolo inteiros; mostra só a própria
  unidade e um número limitado de resultados.
- **O endereço tentado e nunca provado é dado de alguém** — talvez de um terceiro, no caso do
  e-mail digitado errado. Pede a guarda mais curta de todas.
- **Guarda**: o que é novo (tentativas, pedidos de código, registro de envios) não é ato do certame
  e tem prazo (D-2).
- **LGPD**: a finalidade é atender o titular e instruir recurso. Vale ouvir o encarregado sobre a
  base legal e os prazos antes de ligar o P0-1, o P0-2 e o P0-4. A transparência ajuda: com o P1-5,
  o candidato vê o mesmo registro que a equipe.

**Infraestrutura e desempenho.** Volume pequeno: uma dezena de linhas por candidato a mais. Duas ou
três tabelas novas, fora das append-only do certame, e uma rotina de limpeza a mais. A busca por
nome usa "contém"; no tamanho do Cefor serve, e numa escala de Ifes inteiro pede índice próprio. A
trilha só tem índice por agregado: a linha do tempo consulta por inscrição e por identidade, o que
cabe nele.

## 9. Decisões que dependem de você

| # | Decisão | O que eu faria |
|---|---|---|
| **D-1** | Quem atende no primeiro nível — um papel de consulta novo, ou a permissão dada a quem já é Gestor ou preside? | O papel novo. Com a equipe de duas ou três pessoas, a mesma pessoa pode acumular; o que importa é a leitura não exigir o poder de cancelar Edital |
| **D-2** | Por quanto tempo guardar pedidos de código, tentativas recusadas e registro de envios | Um ano; 30 dias para o endereço que nunca entrou. É a `Q-REG-1` da `235`: um prazo fixo é mais simples do que acompanhar a validade de cada seleção |
| **D-3** | Guardar o pedido de código por mais tempo contraria a `010`? | Relida, não: a `FR-033` manda permitir a limpeza, e não fixa a hora. O que muda é o prazo da rotina. Fica a pergunta de quando começar a gravar, a `Q-REG-2` |
| **D-4** | Quem perdeu o acesso ao e-mail, ou tem o CPF errado depois do envio: o que a instituição faz, com que prova, autorizado por quem? A FR-090 da `010` deixou a recuperação fora da versão | **Decidir antes da produção.** Um convocado cuja caixa recusa mensagens não recebe o código, não entra, e o prazo corre; no Edital que atende pelo portal, a comissão nem registra o recebimento presencial. O procedimento já resolve; o ato no sistema pode vir depois |
| **D-5** | A gestão pode reenviar a confirmação da inscrição? A FR-8364 da `181` só permite à titular | Sim, para o endereço da inscrição, com trilha; pede mudar a FR-8364 |
| **D-6** | O correio do Ifes aceita um endereço de retorno próprio, e alguém lê essa caixa? | Perguntar ao setor de correio; sem isso, o P2-2 não existe |
| **D-7** | Confirma a recomendação de **não** fazer o "acessar como"? | — |
| **D-8** | Uma spec ou várias | Duas: o registro (P0-1 a P0-5), que precisa entrar antes; e a tela de consulta, em seguida |

## 10. O que eu não faria, e os limites desta auditoria

**Das sugestões recebidas, não seguiria:**

- **Um sistema de chamados.** O GPS responde "o que aconteceu com esta pessoa"; a conversa
  continua no e-mail do Edital.
- **"E-mail não confirmado"** como situação da pessoa. No GPS o endereço só vira conta depois de
  provado pelo código: não existe e-mail não confirmado. Existe endereço que pediu código e nunca
  entrou — e é isso que o protótipo mostra.
- **Entregue, devolvida e lida** como colunas. O GPS não sabe; a tela diz até onde sabe.
- **Uma tela para a TI.** O que a infraestrutura precisa é do código de referência e da correlação
  no log; o resto ela já tem.
- **"Simular jornada"** como funcionalidade nova: os cenários de treinamento já fazem isso.
- **Navegação e telemetria de uso.** Ver §5.

**Limites:**

- A execução foi em desenvolvimento, sem nginx, sem journald e sem o correio do Ifes. O que depende
  deles — o 413 do nginx, o registro de acesso, a retenção do journal, o comportamento real do
  servidor de correio — vem da leitura do manual de implantação.
- A página do Diagnóstico do ambiente não foi aberta no navegador: ela recusa a sessão de
  demonstração. O diagnóstico foi executado pelo comando.
- A reconciliação de contas e a tela "Seus dados" pedem CPF num formulário, e não as percorri pela
  interface; as pessoas fictícias foram registradas pelo código de teste do próprio projeto.
- A verificação por vídeo vem desligada e não foi avaliada.
- Os tamanhos do roteiro são relativos, e nenhuma das propostas foi conferida contra todas as specs
  que toca — a `010`, a `181` e a `230`, em especial, têm requisitos escritos que o P0-2, o D-5 e o
  P1-1 alteram.
- O banco `ps_suporte_41ad2a` e os papéis `ps_sup_owner` e `ps_sup_runtime` ficaram no cluster local
  e podem ser apagados.
