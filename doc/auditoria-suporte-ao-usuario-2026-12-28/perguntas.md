# Anexo B — Perguntas simuladas e o que a equipe consegue responder hoje

Executado em 28/12/2026, num banco isolado (`ps_suporte_41ad2a`), com pessoas fictícias, os cenários
de treinamento da `134` e um servidor de correio de mentira que aceita, recusa por endereço (550,
452) ou sai do ar. Nenhuma mensagem saiu da máquina. Os roteiros estão em [`evidencias/`](evidencias/)
e as capturas em [`capturas/`](capturas/).

Quem lê o e-mail do Edital recebe só a reclamação. Para cada pergunta: o que ele abre, o que acha e o que consegue
responder — **sem terminal**.

## B.1 O que foi reproduzido, passo a passo

### Acesso

| O que se fez | O que a pessoa viu | O que ficou gravado |
|---|---|---|
| Pediu código para `maria.silva@gmial.com` | "Se este endereço puder ser utilizado, enviaremos um código" ([captura](capturas/01-codigo-pedido-tela-neutra.jpg)) | Banco: pedido com `envio=aceito`. O correio de mentira recebeu a mensagem; num correio real ela se perderia |
| Pediu código para endereço que o correio recusa (550) | **A mesma tela** | Banco: `envio=nao-enviado`. Log: `envio_de_codigo_falhou (SMTPRecipientsRefused)`, sem endereço |
| Pediu código com o correio fora do ar | **A mesma tela** | Banco: `envio=nao-enviado`. Log: a classe do erro |
| Errou o código cinco vezes | "Código incorreto. Restam 4 tentativas…" até "As tentativas deste código acabaram e ele foi cancelado — mesmo o código certo não vale mais" | Banco: contador em 5. Nenhum instante de cada erro |
| Pediu de novo antes de 1 minuto, sete vezes | "Ainda não enviamos outro código — o pedido anterior foi há pouco" | **Nenhuma linha nova.** Log: `espera_de_reenvio`, sem o endereço |
| Rodou a limpeza diária com o relógio 26 h adiante | — | "removidos: … **20 pedidos de código**". A tabela ficou vazia |

Depois da madrugada, nenhuma das linhas acima existe. A pergunta "pedi o código ontem e não chegou"
não tem resposta nem para quem tem acesso ao banco.

### Inscrição — Carla, no Edital SIM02 (aberto)

| O que se fez | O que a pessoa viu | Evento na trilha |
|---|---|---|
| Abriu a inscrição | a tela do rascunho | `CRIAR` |
| Avançou com telefone truncado | "Confira o telefone: informe o DDD e o número…" | **nenhum** |
| Guardou concorrência e telefone | "Escolha guardada…" | `GRAVAR` (sem dizer o que mudou) |
| **Enviou sem o documento** | "Falta enviar: Documento de identificação com foto." | **nenhum** |
| Anexou foto renomeada para `.pdf` | "Este arquivo é uma imagem (JPEG), e não um PDF…" | **nenhum** |
| Anexou PDF de 11 MB | "O arquivo tem 11,0 MB e o limite é 10,0 MB…" | **nenhum** |
| Enviou o formulário sem arquivo | "Escolha um arquivo em PDF." | **nenhum** |
| Anexou `rg-frente.pdf` | o documento na lista | `ANEXAR` (só o requisito) |
| Substituiu por `rg-frente-e-verso.pdf` | o documento novo | `ANEXAR`, idêntico ao anterior; **a linha e o arquivo antigos sumiram** |
| **Enviou sem as declarações** | "As duas declarações são obrigatórias…" | **nenhum** |
| Enviou, com o correio fora do ar | comprovante, e "Não conseguimos enviar a confirmação para…" | `SUBMETER` e `CONFIRMAR_POR_EMAIL` «não enviada» |

Onze gestos, seis eventos. **As seis recusas — duas delas tentativas de envio — não deixaram rastro
nenhum**: resposta 200, nenhuma linha no banco, nenhuma linha no log. Se o prazo tivesse encerrado
entre a segunda recusa e o envio, não haveria como mostrar que ela tentou antes.

### O que o Gestor vê dessa mesma inscrição

- Procurou pelo e-mail dela na lista de inscrições: **"Nenhuma inscrição recebida corresponde a este
  filtro"** — a busca é por nome, protocolo ou CPF ([captura](capturas/02-busca-por-email-nao-acha.jpg)).
- Abriu a ficha: enviada às 17h29, dados, o arquivo final com resumo
  ([captura](capturas/03-ficha-da-inscricao.jpg)). **Não aparece** que a confirmação por e-mail
  falhou, que houve substituição, nem as tentativas.
- O Auditor abriu a trilha do Edital: quatro atos do Edital, **nenhum dos seis eventos da Carla**
  ([captura](capturas/08-trilha-do-edital-sem-os-atos-da-candidata.jpg)). E não abre a ficha: "Você
  não tem permissão para isto" ([captura](capturas/09-auditor-nao-abre-a-ficha.jpg)).

### Outros

| O que se fez | Resultado |
|---|---|
| Forçou a abertura de inscrição no SIM03, encerrado | 409 "Esta seleção não está recebendo inscrições". Nenhum evento; no log, `Conflict: /selecoes/…/inscrever`, sem dizer quem |
| Diego abriu rascunho no SIM02 e parou | Portal: "Inscrição não enviada · Continuar inscrição". Gestão: aparece em "Em preenchimento — 1", abaixo das recebidas, sem protocolo e com "0 de 1" documentos. Trilha: `CRIAR` e `GRAVAR` |
| Recorreu sem fundamentação (SIM08) | "Recurso sem fundamentação não é peça…". Nenhum evento |
| Recorreu com fundamentação | Protocolo `REC-2026-U5E6AMFP`, um evento |
| Abriu o acompanhamento no SIM09 (definitivo) | Nenhum link de recorrer, e nenhuma frase dizendo por quê. `GET /recorrer` volta ao acompanhamento |
| Despachou avisos com o correio fora do ar | "a conexão não se abriu. Nada saiu". **Nenhuma tentativa gravada** nos dez destinatários; só a rotina diz "falha" |
| Despachou com um endereço recusado (550) e outro adiado (452) | Banco: `FALHA_DEFINITIVA SMTPRecipientsRefused 550` e `FALHA_TEMPORARIA … 452`, com o endereço de cada um |
| Abriu o aviso recusado, na gestão | "1 — falha" e o texto enviado ([captura](capturas/05-aviso-com-falha.jpg)). Sem endereço, hora ou código |
| Abriu a convocação da pessoa | **"Aviso por e-mail: não saiu: o servidor de correio recusou a mensagem." e o botão "Reenviar o aviso"** ([captura](capturas/07-convocacao-da-pessoa-aviso-recusado.jpg)) |
| O convocado entrou no portal | "Você tem uma convocação!", prazo, próximo passo. A leitura ficou na trilha (`CONVOCACAO_LER`) |
| O convocado com endereço recusado pediu código | Não recebeu — e viu a tela de sempre |
| Carla acrescentou outro e-mail e o tornou principal | Trilha: `ASSOCIAR_CREDENCIAL`, com escopo vazio e sem o endereço. **Tornar principal: nenhum evento.** A ficha da inscrição continua mostrando o e-mail antigo |
| Entrou com um endereço nunca usado | "Você ainda não possui inscrições" — nasceu outra pessoa, sem ligação com a primeira |
| Provocou um erro 500 | "O sistema falhou ao abrir esta página… fale com o atendimento". O identificador existe no cabeçalho `X-Correlation-ID`; **a página não o mostra** |
| O avaliador abriu "Minhas atividades" | "Nada depende de você agora", com as Etapas e comissões dele ([captura](capturas/10-minhas-atividades-do-avaliador.jpg)) |
| Rodou o Diagnóstico do ambiente | "19 códigos pedidos: 13 aceitos, 6 não enviados"; "1 inscrição… 1 sem confirmação enviada"; "6 aceitos, 1 em nova tentativa, 2 que não saíram" |

O Diagnóstico enxergou as três falhas provocadas — como contagem, sem dizer de quem.

## B.2 Matriz — pergunta × capacidade de hoje

Legenda: **Resolve** — a equipe responde pela tela. **Em parte** — responde algo, falta o que
importa. **Só com terminal** — a informação existe no banco ou no log. **Não há como** — o fato não é
registrado. A coluna "papel" é o que a pessoa precisaria ter.

| # | Pergunta | Hoje | Por onde | Papel | O que falta |
|---|---|---|---|---|---|
| 1 | Não estou recebendo o código | **Só com terminal**, e só no mesmo dia | — | — | Tela; guarda além da madrugada; motivo da falha |
| 2 | Tento entrar e não consigo | **Só com terminal**, no mesmo dia | — | — | Idem; o instante de cada erro; os pedidos barrados por limite |
| 3 | Digitei meu e-mail errado | **Não há como** localizar | — | — | Busca por endereço tentado. Não há o que corrigir: a conta nem nasceu |
| 4 | Perdi o acesso ao e-mail cadastrado | **Não há como** resolver | — | — | Um ato institucional de troca de endereço (decisão D-4) |
| 5 | Fiz a inscrição e ela não aparece | **Resolve**, se for rascunho ou outro Edital | Lista de inscrições → rascunhos | Gestor | Busca entre Editais e por e-mail; se entrou por outro endereço, há duas contas e nada as liga |
| 6 | Não recebi o comprovante | **Em parte** | Ficha: vê que foi enviada | Gestor | A falha do e-mail só a titular vê; a gestão não reenvia |
| 7 | Deu erro na inscrição | **Só com terminal** (500) / **Não há como** (recusa) | — | — | Código de referência na página; registro das recusas |
| 8 | Tentei enviar antes do encerramento | **Não há como** | Ficha: só o instante do envio que deu certo | Gestor | Registro das tentativas recusadas, com instante e motivo |
| 9 | Não consegui anexar um documento | **Não há como** | — | — | Registro do upload recusado: nome, tamanho, motivo |
| 10 | Enviei um documento e ele não aparece | **Em parte** | Ficha: o arquivo atual | Gestor | Histórico de anexos e remoções (está na trilha, sem tela) |
| 11 | Substituí e quero saber qual foi recebido | **Em parte** | Ficha: nome, hora e resumo do atual | Gestor | O anterior não existe mais. Na convocação, todas as versões ficam |
| 12 | Não vejo minha classificação | **Resolve** | Percurso; publicações do marco | Gestão da comissão, Auditor | — |
| 13 | Minha classificação está errada | **Resolve** | Percurso e "por que esta ordem" (`228`, `230`) | Gestão da comissão, Auditor | O candidato não vê o motivo da posição |
| 14 | Não consigo recorrer | **Em parte** | Cronograma e publicações | Gestão da comissão | O portal não diz por que o link sumiu; a recusa não é gravada |
| 15 | Não recebi minha convocação | **Resolve** | Convocação da pessoa: situação do aviso e reenvio | Gestão da comissão | Endereço, hora e código da recusa; o caminho até a tela |
| 16 | Não aparece a opção de aceitar a vaga | **Resolve**, por explicação | — | — | Não existe o botão: quem registra é a comissão. Falta o procedimento escrito |
| 17 | Preenchi o requerimento e nada avançou | **Em parte** | Convocação da pessoa; ficha | Gestão da comissão | O rascunho do requerimento não tem instante nem trilha |
| 18 | Entreguei os documentos e sigo com pendência | **Resolve** | Convocação da pessoa: item, situação, motivo | Gestão, conferente | — |
| 19 | Sou da comissão e minha tarefa não aparece | **Em parte** | "Minhas atividades" — só para a própria pessoa | — | Ler as bases de acesso de outra pessoa |
| 20 | Sou gestor e não consigo fazer tal operação | **Em parte** | A página 403 diz a quem pedir | — | Nem sempre diz qual base falta; o 404 não diz nada, de propósito |
| 21 | O sistema deu um erro inesperado | **Só com terminal** | — | — | Código de referência; correlação no log |
| 22 | Vários candidatos relatam o mesmo problema | **Em parte** | Diagnóstico do ambiente | Administrador institucional | Só correio e rotinas; nada sobre recusas, uploads ou erros |
| 23 | Recebi e-mail de uma seleção em que não me inscrevi | **Não há como** localizar | — | — | Busca por endereço |
| 24 | Meu nome ou CPF está errado | **Não há como** resolver depois do envio | — | — | Ato institucional de correção (D-4) |
| 25 | Tenho duas contas | **Não há como** | — | — | Ver os e-mails de uma conta; a reconciliação é só da própria pessoa |
| 26 | Cancelei sem querer | **Resolve**, por explicação | Ficha: cancelada, com motivo e hora | Gestor | É irreversível; no prazo, faz outra |
| 27 | Não recebi o aviso de cancelamento ou da renúncia | **Não há como** | — | — | Esses envios não são registrados |
| 28 | Meu e-mail mudou; para onde vão os avisos? | **Só com terminal** | — | — | A ficha mostra o e-mail antigo |
| 29 | O prazo dizia uma coisa e mudou | **Resolve** | Histórico do Edital, Retificações, comunicados | público | — |
| 30 | Não consigo assistir ou enviar o vídeo da verificação | não avaliado | — | — | A verificação por vídeo vem desligada |

**Em números:** de 29 perguntas avaliadas, 8 se resolvem pela tela, 8 em parte, 4 só com terminal,
8 não têm resposta, e 1 — o erro na inscrição — fica entre os dois últimos, conforme tenha sido falha do sistema ou recusa. Os que se resolvem estão quase todos **depois** da inscrição — classificação,
convocação, documentos —, onde as specs `212` a `231` investiram. Os que não têm resposta estão na
**porta de entrada**: acesso, e-mail, tentativa de envio.

## B.3 O que cada resposta custa, hoje

| Pergunta | Passos | Quem consegue |
|---|---|---|
| Não recebi a convocação | Processo → Edital → marco → convocação → pessoa: 5 telas | quem gere a comissão |
| Não recebi o comprovante | Processo → Edital → inscrições → procurar → ficha: 5 telas, e a resposta não está lá | Gestor |
| Não recebo o código | `ssh`, `psql`, uma consulta por e-mail — antes das 03:30 | infraestrutura |
| Deu erro às 16h58 | `ssh`, `journalctl` por horário, casar com o registro do nginx pelo relógio | infraestrutura |

Não confundir ausência de registro com prova de que a pessoa não tentou: hoje, para a tentativa
recusada e para o que não chegou ao servidor, **não há registro em nenhum dos dois casos**.
