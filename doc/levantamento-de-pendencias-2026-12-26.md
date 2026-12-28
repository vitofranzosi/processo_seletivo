# Levantamento — o que ficou em aberto, sem implementação

**Data:** 26/12/2026 · **Base:** `main` em `a0d7cc8dd` · **Natureza:** levantamento, só de leitura.
Nenhum arquivo de `backend/` nem de `specs/` foi alterado. Governança é do usuário.

> **Não vira escopo por estar escrito aqui.** Priorizar é do usuário.

**A pergunta que este documento responde:** *o que o GPS tem registrado como pendente e que não foi
implementado?*

## Depois da força-tarefa de 26 e 27/12

O que segue abaixo é o retrato de **antes** dela, e fica como estava. A
[`225`](../specs/225-forca-tarefa-de-pendencias/spec.md) resolveu o que dava para resolver sem decisão de
fora. O controle está no [`tasks.md`](../specs/225-forca-tarefa-de-pendencias/tasks.md).

**Seção 1, especificado e não construído.** Entraram: a leitura do não publicado (`112`), a revisão do não
atendimento (`212`) e o lembrete (`213`), aprovadas pelo usuário em 26/12; o e-mail do desfecho (`156`, desligado em
produção), o aviso a quem avalia (`179`), a ordem e a prévia do cronograma (`144`), a ciência do prazo
(`152`), a tela da Retificação (`123`), a sequência de convocação retificável (`184`), as telas da renúncia (`208`), o que faltava da `214`, e os testes da `131` e
da `150`. **Continuam:** `158`, `169` e `039`; o alto contraste
do sistema operacional entrou, e o tema próprio da `002` depende do design system do SUAP; os tutoriais do
Guia são da equipe; os modelos 5 e 7. A destinação da vaga (`155`), feita e retirada da `225` à espera de
mais uma revisão, entrou em 27/12, corrigida.

**Seção 2, problema sem correção.** Continuam, dos dez da tabela: a regra de combinar notas; o setor da
formalização sem devolver impedimento nem receber aviso, por não haver caso real; a prorrogação coletiva
de prazo, a planilha da entrega e o e-mail de documentos recebidos, que são do roadmap; e, dos restos da
auditoria, o gesto único da lista vazia. O aceito numa lista e indeferido noutra não nasce mais desde a
`223`.

**Seção 2.1, os 20 achados abertos.** Continuam: marco esquecido na publicação; a base da Retificação sob
vigência futura (hoje a tela avisa antes); o concurso que a Caixa não realiza; a frase do Edital sobre o
empate; o presidente suspenso; o sorteio condicionado; a combinação de notas; o requisito sem comprovante;
os dois campos do Edital sem forma; sete dos dez itens do Edital de bolsista; a release do assistente; a
câmera real. A cota vazia que não revertia ficou resolvida em 27/12 na reversão por esgotamento; por saldo,
espera a D-015 da `155`. Os números de requisito repetidos ficam numa lista fechada, que um guardião impede de crescer.

**O que a própria força-tarefa achou, e não estava aqui.** Dois modelos do GPS trazem a verificação de PPI
e PcD numa ordem em que o indeferido continua ocupando vaga reservada. Incluir alguém na comissão pelo
e-mail criava um acesso que nunca abria, e foi corrigido. Nomes com letras fora da fonte saem com `?`.

**Seções 3, 4 e 5** não mudaram: dependem da instituição, da infraestrutura e de pessoas. As decisões do
usuário estão em
[`decisoes-para-o-usuario.md`](../specs/225-forca-tarefa-de-pendencias/decisoes-para-o-usuario.md).

---

## Como foi feito, e o que isso vale

Três fontes, lidas em paralelo: as tarefas `- [ ]` de `specs/*/tasks.md` (435 linhas abertas, em 74
specs), os registros de `doc/` (auditorias, achados, estudos e decisões) e o código (`settings` de
produção, marcas de "a fazer"). O código não tem `TODO` nem `FIXME`, e o GitHub não tinha PR nem
issue aberto neste dia: a pendência deste projeto mora nas specs e em `doc/`.

**A caixa da tarefa e a linha de `Status` não são medida.** Quatro specs estão implementadas com
todas as caixas desmarcadas, e outras tantas dizem "Draft" ou "só documental" depois de entregues
(ver *O que parece aberto e não está*, no fim). Por isso o que está nas seções 1 e 2 foi conferido
por busca do símbolo, do arquivo ou do identificador que a tarefa nomeia. **Busca que não acha não
é prova de ausência**: quem for implementar um item confere de novo antes.

**Houve três passadas a mais no mesmo dia**, a pedido do usuário, sobre o que a anterior deixava sem
conferir. A segunda: os achados sem marca de resolução, os restos da auditoria da fase final, o
armazenamento e a branch da `155`. A terceira: os achados que **diziam** estar resolvidos, os registros
antigos, a `156` e a reprodução de um achado. A quarta: a suíte, a medição do Centro do Edital no
navegador, o Edital de bolsista item a item, quatro pontos soltos e a planilha de validação da equipe.

**A suíte, sobre este commit:** 29.318 passam, 25 pulam, 43 falham e 1 arquivo não carrega. **As 44 são
do ambiente em que rodou, e não do produto:** faltava ali a `python-ldap`, que é dependência declarada.
Os mesmos arquivos, com o ambiente do `uv.lock`, passam todos (186 passam; 7 pulam por falta do `slapd`
na máquina). O lint está limpo nos dois passos.

Três marcas dizem o quanto cada linha foi conferida:

- **conferido** — a busca foi repetida à mão depois da leitura;
- **pela leitura** — veio da varredura das tarefas ou dos documentos, com a evidência citada, sem
  segunda conferência;
- **não confirmado** — o registro diz que falta, e a busca não fechou a questão.

---

## 1. Especificado, e não construído

| O que falta, em palavras simples | Spec | O que existe e o que não existe | Conferência |
|---|---|---|---|
| Dar destino à vaga reservada que ficou sem ocupante | `155` | Só a entrega mínima: declarar "vaga não preenchida" e desfazer. Faltam o ato de destinar, a terceira resposta de reversão no Edital, a lista sem concorrente com publicação conjunta e a seção "Destinação das vagas" no portal e no relatório (T004, T011–T018, T023–T026, T029, T038–T046). T047–T050 esperam a regra da reversão por saldo, que é do usuário. **A entrega completa não se perdeu**: a branch `claude/155-destinacao-completa`, que as tarefas citam, foi apagada, mas a **tag** `155-destinacao-completa` existe, local e no GitHub, em `091f2346f` (12/11). Ela é ancestral da `main`: o código entrou e saiu no mesmo PR, em quatro commits de retirada (19 arquivos, 2.948 linhas). Está 1.136 commits atrás da `main`; recuperar é reaplicar, e não mesclar. | conferido |
| Avisar o candidato por e-mail do desfecho da convocação | `156` | Não há origem de aviso de desfecho em `avisos/` (T042–T050). O resto da spec existe: as 22 tarefas marcadas foram achadas no código (as frases do desfecho, o fundamento recolhido, a varredura de vocabulário, o prazo no e-mail), a T019 foi feita por outro caminho na `214`, e as fases 8 e 9 foram absorvidas pela `208`. Além do e-mail, faltam: tirar a assinatura padrão "a comissão do certame", que segue em três lugares (T020–T022), e a prévia em duas camadas na conferência do texto (T038). O `README` diz "sem código", e está errado. | conferido |
| Lembrar o convocado antes de o prazo acabar | `213` | Só a spec, sem plano nem tarefas. Espera sete respostas do usuário (Q-LN-1 a Q-LN-7). | conferido |
| Avisar os avaliadores da programação das entrevistas, e das mudanças | `179` | O Incremento 1 (a programação) está entregue; o Incremento 2 inteiro, não (T039–T053). | conferido |
| Ordenar o cronograma por data de início e ver a prévia compacta no topo | `144` | Só o incremento A existe (ocultar a linha no PDF). Faltam T018–T026 e T029. | conferido |
| Exigir uma marca de ciência ao indeferir com o prazo ainda correndo | `152` | O predicado `exige_ciencia_do_prazo` existe no domínio; o caso de uso, a view e o template não o chamam (T012–T015). | conferido |
| Definir quem pode ler, na gestão, o que ainda não foi publicado | `112` | Não implementada (0 de 35). **Trava o papel Comunicação**, que não se atribui a ninguém antes dela (`interface/identidade.py`). Espera a revisão do usuário e as pendências de produto da spec. | conferido |
| Achar o campo, conferir e voltar na tela da Retificação | `123` | Só a spec na `main` (0 de 42). Há um rascunho de código em `origin/claude/123-implementacao`, um commit de 13/11, fora da `main`. | conferido |
| Retificar a sequência de convocação já publicada | `184` | `editais/domain/mutabilidade.py` a declara não retificável, por faltar o campo na tela (T040). Dois requisitos vizinhos esperam a regra de prevalência, que é institucional. | conferido |
| Tornar sem efeito um não atendimento registrado por engano | `212` | Só a spec. Espera cinco respostas do usuário (Q-RNA-1 a Q-RNA-5). | conferido |
| Passar a vaga entre cotas antes de ela ir para a ampla | `158` | Só a spec, sem plano. Oito perguntas abertas (P-1 a P-8). | pela leitura |
| Habilitar a verificação por vídeo pela interface | `169` | Só a spec. | conferido |
| Catálogo de modalidades no Edital | `039` | Só a spec, e ela mesma registra conflito com a decisão de 25/09; o destino é do usuário. | pela leitura |
| Alto contraste e modo para daltonismo | `002` | Nenhuma regra de contraste forçado nem tema nas folhas (T055). | conferido |

Menores, do mesmo tipo:

- **O Guia do GPS não tem tutorial nenhum.** `guia/tutoriais.toml` está vazio de propósito; os
  tutoriais chegam leva a leva (`203`). *Conferido.*
- **Os modelos 5 e 7 da biblioteca não existem.** O catálogo tem seis; os dois esperam os grupos de
  prioridade (`201`, `204`). *Conferido.*
- **Renúncia à vaga, telas da comissão.** O ato funciona; o refinamento das telas da gestão, não
  (`208`, T060–T061). *Pela leitura.*
- **Atendimento da convocação.** Falta o lembrete sobre o prazo na conferência da regularização por
  publicação (`214`, T039) e a leitura comum entre portal e gestão (T013). Cinco dos dez testes de
  ponta a ponta da spec não foram achados. *Pela leitura; os testes, não confirmado.*
- **Documento condicional sem teste de orçamento de consultas** (`131`, T031): a funcionalidade
  existe, o teste próprio não. *Pela leitura.*
- **Envio de vários documentos**: falta o caso "Recebemos 3 de 4" na jornada no navegador (`150`,
  T035). *Pela leitura.*

## 2. Problema registrado, sem correção

Nenhum destes tem spec. Estão em `doc/`, como achado ou como item de auditoria.

| O problema | Onde está registrado | Conferência |
|---|---|---|
| **Edital mal configurado publica sem aviso.** Sete casos: verificação de autodeclaração que não tira ninguém da reserva, eliminatória com nota mínima zero, cronograma público dizendo "acontecendo agora" sem resultado publicado, entre outros. | `achado-configuracao-aceita-em-silencio.md` (17/12) | conferido: os sete seguem (2.1) |
| **Quem foi aceito numa lista e indeferido noutra some do pacote da formalização.** A spec foi autorizada pelo usuário para depois da `218`, da `219` e da `220`, e não existe. A `223` reduz os casos novos, não os antigos. | `estudo-aptidao-por-lista-2026-12-24.md` | conferido |
| **Etapa com nota e dois avaliadores por candidato não fecha resultado**: falta regra publicável de como combinar as notas. | `achado-combinacao-de-notas-2026-11-16.md` | conferido: a recusa segue em `resultados/domain/regra.py` |
| **Erro interno não chega a ninguém e não tem página institucional**: não há `handler500`, `ADMINS` nem `500.html`. | `auditoria-prontidao-para-producao-2026-12-24.md` (L-09) | conferido |
| **Candidato que baixa o próprio documento recebe erro genérico se o arquivo sumiu do disco.** | idem (L-07) | conferido: `portal/arquivos.py` abre o arquivo sem tratar a ausência |
| **"Documentação do Sistema" quebra em produção**: o pacote leva só `backend` e `implantacao` (`ps-construir`), a página lê `docs/visao-sistema`, e `interface/documentacao.py` não trata a ausência. | idem (L-12), e R-7 do parecer do armazenamento | conferido |
| **O setor da formalização não consegue devolver um impedimento à comissão, nem é avisado por e-mail.** A `218` deixou os dois fora, por não haver caso real. | `auditoria-formalizacao-2026-12-24.md` (E2, E3) | pela leitura |
| **Fluxo documental**: prorrogação coletiva de prazo, planilha da entrega, e-mail de "recebemos seus documentos", documento pedido numa Etapa intermediária. | `roadmap-fluxo-documental-2026-12-23.md` | pela leitura |
| **Arquivos dos candidatos**, quatro riscos abertos. **R-2**: nenhuma rotina lista arquivo sem registro nem registro sem arquivo. **R-3**: o arquivo confirmado pode se perder numa queda de energia — o armazenamento é o `FileSystemStorage` puro, e o único `fsync` do código é o da sonda do diagnóstico. **R-4**: os arquivos nascem `0644`, o padrão do Django, e só a pasta raiz os protege. **R-5**: o reenvio na convocação não tem teto de versões, e o manual não tem limite de requisições no nginx. O **R-1** (disco cheio) foi resolvido pelo diagnóstico da `222`, que mede espaço e inodes; o **R-6** (limites do nginx) está no manual. | `parecer-armazenamento-de-arquivos-2026-12-22.md` | conferido |
| **Restos da auditoria da fase final**, seis, todos abertos. **AC-08**: lista de cota sem ninguém custa cinco atos de dois papéis; depende da `155` e da `158`. **AC-09**: atos irreversíveis confirmam com cores diferentes — convocar, cortar e classificar em vermelho; aceitar, indeferir e encerrar no botão comum (só o não atendimento em lote passou a vermelho). **AC-10**: o Centro do Edital ficou longo, e abre na fase de Classificação quando o ato urgente é de Convocação. **AC-11**: nenhum cenário de treinamento tem Requerimento de Matrícula. **AC-14**: encerrado o Edital, o suplente continua lendo "Aguardando chamada", sem saber até quando pode ser chamado — a decisão de 16/12 manteve a frase, e a validade da `187` não aparece ali. **AC-15**: "Sequência de convocação" aparece na ocupação de todo Perfil com cotas, antes de haver vaga a repartir. | `auditoria-consolidada-fase-final-2026-12-23.md` | conferido no código, os seis. No AC-08, o gesto único da lista vazia é a parte da `155` que saiu da entrega. No AC-10, a regra que escolhe a fase aberta (`interface/centro.py`, `fase_consultada`) não mudou. **Medido no navegador** em 26/12: de 3.138 a 3.507 px de altura nos cinco cenários posteriores às inscrições, a 1366 de largura (a auditoria mediu 3.485 num deles), e de 5.639 a 6.298 px a 390; no C11, com convocação em curso, a fase aberta é a Classificação e a coluna da direita fica em branco por mais da metade da altura do bloco. No AC-15, a seção aparece para todo Perfil que reparte vagas entre modalidades, sem olhar se há vaga surgida |

### 2.1. Os 66 achados de `doc/`, um a um

São 66 arquivos de achado. Conferidos contra o código de hoje: **19 continuam abertos, 9 foram
resolvidos em parte, 30 foram resolvidos, e 8 não são defeito ou ficaram como estão por decisão**.

**A palavra no arquivo não é medida, nos dois sentidos.** Dos 22 que não dizem "resolvido" em lugar
nenhum, 7 estavam resolvidos. Dos 44 que trazem alguma palavra de resolução, **em 9 ela engana**: o
arquivo diz "não foi corrigido", ou "corrigida" fala de outra coisa. E três dizem "não corrigido" com
a correção já no código.

**Continuam abertos (19)**

| Achado | O que acontece, em palavras simples | Conferência |
|---|---|---|
| `configuracao-aceita-em-silencio` (17/12) | Sete configurações erradas publicam sem aviso. A mais grave: a verificação de autodeclaração restrita a uma cota e não eliminatória publica, e o indeferimento não tira ninguém da reserva. As outras: a Revisão não avisa da etapa de que nenhum ato depende; o portal a mostra ao candidato como "falta um passo seu"; o cronograma público diz "acontecendo agora" pela data, sem resultado publicado; o parecer da etapa pontuada parece decisão; eliminatória com nota mínima zero é aceita; marco de classificação esquecido não se acrescenta por Retificação. | conferido |
| `retificacao-invalida-a-publicacao-das-inscricoes` | Em Edital com CPF coincidente decidido, **toda** Retificação, mesmo só de datas, deixa as Etapas impedidas até republicarem as inscrições, e isso volta a cada Retificação. Só há o contorno manual. Três saídas esperam decisão. | conferido |
| `retificacao-imediata-sobre-vigencia-futura` (16/12) | Havendo uma Retificação publicada que só vale no futuro, a tela "Retificar" monta a próxima sobre o valor futuro; a publicação é recusada depois de três pessoas trabalharem, e refazer não adianta. Corrigir de imediato um campo que a Retificação futura também altera não tem caminho pela tela. | conferido |
| `reabilitado-antes-do-marco-nao-alcanca-o-corte` | Quem foi eliminado numa Etapa anterior e ganha o recurso depois de o corte sair: a tela do corte continua "em dia", e a faixa antiga pode deixar de fora justamente quem teve o direito reconhecido. Um teste prende esse comportamento, à espera da escolha entre três saídas, desde 07/10. | conferido |
| `documento-ligado-nao-contem-a-versao-vigente` | A página pública liga, como "Ler o Edital completo (PDF)", o documento da última Retificação publicada. Com duas Retificações sobre a mesma base, esse PDF não traz a outra: o candidato lê na página o cronograma certo e baixa um "Edital completo" sem uma mudança em vigor. Quatro opções sem escolha. | conferido |
| `reservada-vazia-nao-reverte` (21/10) | Se ninguém se inscreve numa cota, a vaga não vai para a ampla, mesmo com o Edital mandando reverter. A comissão só pode declará-la não preenchida. Decidido na `155`, e é a parte dela que saiu da entrega. | conferido |
| `cadeia-de-substituicao-inexecutavel-contra-a-caixa` (04/11) | Se o concurso da Loteria declarado no Edital não acontece, o sistema responde "tente de novo" para sempre e nunca passa ao concurso seguinte: o erro da Caixa é lido como falha de acesso. Só se resolve por Retificação e relação nova. A mensagem melhorou com a `116`; o comportamento, não. | conferido |
| `empate-estrito-tem-tres-leituras` | Quem escolhe "A faixa para no alvo" entende que o sistema corta no número. O sistema se recusa a emitir o corte enquanto houver empate, e o Edital publicado diz "esse número não é ultrapassado" sem dizer qual. Surpresa no dia do corte; falta decidir qual texto muda. | conferido |
| `comissao-suspensa-e-deriva-do-orcamento` | Com o presidente suspenso, o sistema continua tratando a comissão como tendo presidência, e nenhuma tela avisa que ela está parada. No mesmo registro: o detalhe do Edital passou a fazer onze consultas a mais por certame, e a origem nunca foi investigada — os tetos do teste só subiram. | conferido |
| `sorteio-condicionado-no-texto-e-incondicional-no-sistema` (12/10) | O Edital pode dizer "sorteio só se houver mais inscritos que vagas", e o sistema sorteia sempre. O resultado é o mesmo; o texto publicado promete o que o sistema não faz. Sem decisão. | conferido |
| `combinacao-de-notas` (16/11) | Etapa com nota e dois avaliadores por candidato não fecha resultado: o Edital não tem como declarar a regra de combinar as notas. Registrado sem escopo, por decisão. | conferido |
| `objeto-inteiro-troca-estrutural-e-derivado` (28/09) | Numa Retificação, o código de um Perfil ou de um marco não se altera sozinho, mas passa se o objeto inteiro for substituído. **Reproduzido no código de hoje**, na gramática e na guarda que o ato usa: as duas trocas são aceitas. Nenhuma das outras guardas do ato olha esses campos. Espera decisão do usuário. | reproduzido, sem banco |
| `requisito-sem-comprovante-correspondente` (12/10) | O Edital pode exigir um requisito de dezesseis Perfis e pedir o comprovante só de um, sem aviso. No modelo, requisito é lista de textos, o documento se liga a um Perfil só, e nada liga um ao outro. Três perguntas sem decisão. | conferido no modelo |
| `objeto-normativo-sem-forma` | Dois campos do Edital ("informações sobre a classificação" e "sobre a convocação") são gravados no conteúdo oficial sem que nenhuma tela ou PDF os mostre, e não podem ser retificados. Falta decidir: dar forma e exibir, ou parar de emitir. | conferido |
| `identificadores-duplicados-133-134` | Dezessete números de requisito significam coisas diferentes em duas specs de número 134, e o teste de rastreabilidade não percebe. Uma citação no código é ambígua. Renumerar ou criar guardião não foi decidido. | conferido |
| `release-sem-o-grupo-do-assistente` (14/10) | A release não instala a biblioteca de que o assistente precisa. A escolha entre três opções é do usuário, e a `222` encareceu uma delas. | conferido |
| `documento-nao-percebido-com-camera-real` (16/11) | No vídeo da autodeclaração, a foto do documento não é percebida com câmera de verdade; a pessoa segue pelo botão. Falta a matriz de navegadores e aparelhos. | conferido |
| `suite-em-sqlite` | `make test`, sem variável, roda em SQLite e falha em casos que não são defeito do produto. Está documentado como armadilha; nenhum dos três caminhos foi escolhido. | pela leitura |
| `seed-demo-numero-nao-numerico` (15/09) | O comando de demonstração promete aceitar número de Edital não numérico e quebra. Só afeta quem monta demonstração. | conferido |

**Resolvidos em parte (9)**

| Achado | O que foi feito, e o que ficou | Conferência |
|---|---|---|
| `edital-89-2026-bolsista-no-catalogo` | Das 24 adaptações do Edital de bolsista, **7 atendidas, 3 em parte, 4 contornadas pelo modelo de referência e 10 abertas** (seção 2.3). | as 24 pela leitura; três conferidas |
| `duas-avaliacoes-sem-regra-de-combinacao` | A publicação recusa o Edital que ficaria sem saída (`046`), e a Etapa decisória ganhou regra de deliberação (`165`). Ficou a regra de combinar **notas**: é o `combinacao-de-notas`, acima. | pela leitura |
| `dupla-ocupacao` (24/12) | O sistema recusa a segunda chamada e o segundo aceite (`223`). Ficou a decisão institucional de em qual lista a pessoa fica (seção 3). | conferido |
| `documento-troca-caractere-por-interrogacao` | O Edital e a Retificação normalizam ou recusam o caractere fora do repertório. O comprovante de inscrição e os documentos de divulgação ainda imprimem `?` em nome de candidato com letra rara; Edital criado com caractere inválido no número não publica nem se corrige. | pela leitura |
| `reenvio-da-convocacao-sugere-prazo-novo` | A mensagem já não sugere prazo novo (`156`). O cartão da convocação ainda mostra só a data do último envio: depois de um reenvio, ninguém vê ali quando a primeira mensagem saiu. | pela leitura |
| `fonte-real-do-sorteio-sem-gatilho` (10/09) | A `222` criou a verificação "Fonte pública do sorteio". Ela só roda no diagnóstico completo, e a rotina de cinco minutos não o pede; o teste contra a Caixa continua atrás de uma chave. Uma mudança de formato na Caixa só aparece se alguém rodar o completo à mão. | conferido |
| `atribuicoes-repetidas-por-polo` (15/09) | Duplicar Perfil (`043`) poupa a digitação, e o PDF imprime uma vez as atribuições comuns (`064`, `068`). Corrigir as atribuições de um Edital publicado com dezesseis polos ainda são dezesseis alterações iguais. | conferido |
| `filtro-de-concorrencia-sem-perfil` | O rótulo ambíguo foi corrigido. Com um Perfil selecionado, o filtro ainda oferece as modalidades dos outros Perfis, e escolher uma devolve "nenhuma inscrição". | pela leitura |
| `teste-com-data-em-utc` | O teste que falhou foi corrigido. Nada impede o próximo: teste novo que compare data em UTC com a tela quebra o CI entre 21h e meia-noite de Brasília. | pela leitura |

**Resolvidos (30)**

Conferidos no código de hoje, por leitura. Os três primeiros dizem "não corrigido" ou nada no
arquivo, e estão resolvidos.

| Achado | Resolvido por |
|---|---|
| `correcao-da-convocacao-pela-gestao` | `120` (o arquivo ainda diz "não corrigido") |
| `cronograma-de-edital-cancelado` | correção de dezembro no portal (o arquivo ainda diz "aprovado para investigação") |
| `objeto-que-nasce-so-pelo-metodo` | `048` (o arquivo não diz) |
| `numeros-da-ocupacao-espremidos` | `055` |
| `igualdade-da-soma-sem-a-ampla-declarada` | `027` |
| `documento-condicional-no-portal` | `044`, e a recusa do recorte ambíguo |
| `o-que-mudou-cala-campos-retificaveis` | correção de 27/09, com guardião |
| `porta-da-convocacao-pela-ocupacao` | correção de 28/09 |
| `comunicacao-ao-convocado` | `121` e `134`; o aviso de pendência sai por gesto, por decisão de 08/11 |
| `instrucao-do-recurso-na-tela-de-julgamento` | `197` |
| `ampla-declarada-nao-remapeada` | correção no reaproveitamento, com testes |
| `etapa-governada-nao-remapeada` | idem |
| `coluna-numerica-dos-resultados` | `058` |
| `resumo-na-secao-das-matriculas` | `058` |
| `lista-e-conducao-a-375px` | `058` e `129` (não medido no navegador) |
| `consolidado-datado-quebra-linha` | teste de integração próprio |
| `convocacao-nao-normaliza-o-recorte` | correção nas três portas da convocação |
| `corte-nasce-obsoleto-apos-recurso` | `061` |
| `documento-cala-parte-do-corte` | o PDF passou a dizer o corte inteiro |
| `etapa-perfis-recusa-acima-de-mil-campos` | o teto foi a 13.000, com guardião; o maior Edital previsto envia 6.113 |
| `evento-acrescentado-sem-local` | o Local entrou no Evento novo da Retificação |
| `faixa-de-sucesso-do-sorteio` | uma frase por comando no console do sorteio |
| `ocorrencia-trava-a-etapa-seguinte` | regra de prontidão própria, com teste; `013` emendada |
| `pdfa-da-185-e-da-187-fora-do-verapdf` | os dois exemplares entraram no lote do veraPDF |
| `recurso-oferecido-no-silencio-do-marco` | `209`. Resta uma pergunta de produto: a página pública do resultado não diz "não cabe recurso" quando o Edital o nega; só o PDF diz |
| `relacao-do-sorteio-congela-com-inscricoes-abertas` | a relação e a prévia recusam com inscrições em curso |
| `repeticao-da-correcao-fixada` | a reserva vem antes da elegibilidade no julgamento |
| `revisao-nao-mostra-a-classificacao` | a Revisão ganhou o bloco da Classificação |
| `sorteio-com-extracao-no-dia-do-congelamento` | `102`, e a correção do fuso |
| `valor-de-fato-sem-gatilho` | gatilho próprio; três tabelas vizinhas ficaram como estavam, por decisão de 25/09 |

**Não são defeito, ou ficaram como estão por decisão (8)**

| Achado | Por quê |
|---|---|
| `anexo-sem-destinatario` (08/09) | A página pública lista os anexos sem dizer para que serve cada um. Reclassificado como "não é defeito" na consolidação |
| `grade-dos-cartoes` (08/09) | As colunas dos formulários não se alinham entre linhas. A `055` proíbe a troca por grade |
| `versao-vigente-intermitente-no-test-documento` (29/09) | Um teste falhou uma vez. Hipótese registrada, sem recorrência |
| `marca-de-cpf-repetido-alarga-a-lista` | Fechado pelo usuário em 01/10: a marca fica |
| `f8-textos-que-saem-da-tela` | O que era só tela foi corrigido pela `058`. "vaga(s)" e "dia(s)" continuam nos textos que vão para ato e registro, de propósito |
| `composicao-da-distribuicao` (16/11) | A tela da Distribuição segue com os mesmos componentes; sem escopo por decisão de 16/11, à espera das pendências do design system (`175`) |
| `achados-editais-externos` | Treze perguntas de domínio, e não defeitos. **Seis seguem sem nada no sistema**: impugnação do Edital por qualquer cidadão, processo derivado de outro, autopontuação como teto, inscrição feita fora do sistema, turmas, e requisito por vias alternativas. Quatro em parte, três atendidas. Entre as em parte, o requisito que a pessoa só declara: o sistema o publica, e não diz à comissão nem ao candidato quais requisitos são conferidos |
| `achados-importacao-estruturada` (10/12) | Seis limites da importação por arquivo, todos de pé: Evento exige hora; condição só em documento da convocação; a norma exige data; a máxima da Etapa é a soma dos critérios; o quadro é por quantidade; não há "não declarado" no cadastro de reserva. Quem importa ainda completa à mão |

### 2.2. As pendências dos registros antigos

Três documentos anteriores a novembro listavam pendências que ninguém tinha conferido contra o estado
de hoje. O grosso do código fechou; o que sobra é quase todo resposta de fora.

**Fechadas desde então**: "Cefor/Ifes" fixo nas telas e nos e-mails, o canal de atendimento por
unidade e a segunda unidade (`109`); cadastrar unidade pela aplicação (`110`); ler a trilha
administrativa (`108`); a entrada pelo diretório institucional, no código (`186`); diagnosticar
correio, avisos e falhas (`222`, `224`); qual é o documento oficial (decisão de 28/09: o PDF do
sistema, hoje PDF/A).

**Continuam abertas — resposta da instituição**

| O que falta | O que trava |
|---|---|
| Onde e como o ato é assinado: o Cefor não disse se aceita o PDF sem assinatura digital | A validade do Edital que o sistema publica |
| Base legal e política de retenção e descarte, com o encarregado de dados | Receber dado real |
| Autorização do Ifes para o LDAP em produção | A equipe entrar na gestão em produção |
| Formato e dono da numeração do Edital: hoje é texto livre, e "89" e "089" contam como números diferentes | — |
| Códigos de modalidade do Registro Acadêmico: a exportação aceita só `AC` e `PPI` | A exportação de matrículas, que para em código desconhecido no fim do certame |
| Substituto e delegação de autoridade; exportação da trilha; quem responde pelo correio e pela base de CEP; quando entra a segunda unidade | Nada, para o Cefor sozinho |

**Continuam abertas — decisão do usuário**

- **O sorteio, cinco decisões da segunda entrega.** A `207` as deixou fora. Sortear só entre
  habilitados (o sistema ainda recusa); **conferir a data da extração contra o concurso** (hoje um
  Edital publica com extração em dia sem sorteio, se ninguém ler o aviso); prazo mínimo para congelar
  a relação; tirar pontuação e desempate do marco por sorteio (o cartão ainda oferece Etapas e critérios de desempate, e o que se preenche ali sai no Edital); apontar todas as faltas de uma vez (o
  sistema para na primeira).
- **Sete perguntas da `109` e três da `108`**, que só valem a partir da segunda unidade.
- **A API ainda diz "Cefor"** em duas mensagens, e uma frase de validação diz "todo Edital do Cefor".

**Continuam abertas — código, pequenas**

- O identificador do membro da comissão não é verificado: a própria tela avisa, e é ele que dá
  acesso à pessoa. *(conferido)*
- O cartão da vitrine mostra a sigla atual da unidade em Edital antigo, e não a publicada.
- A vigência retroativa de autoridade é aceita ao cadastrar e recusada ao encerrar.
- **A confirmação da inscrição por e-mail que falha não aparece para a equipe**: nem no diagnóstico, nem
  em tela da gestão. Só o próprio candidato a vê, e pode pedir de novo. *(conferido)*
- **A mesma pessoa pode elaborar e homologar o próprio Edital**; só a publicação exige outra. É a regra
  de hoje, escrita no código; a mais estrita foi proposta em outubro e não foi adotada. *(conferido)*

**Continua aberta — operação**

- Cadastrar as autoridades do Cefor antes da primeira publicação: sem isso o sistema não publica, e o
  manual de implantação não lembra o passo.

### 2.3. O Edital de bolsista, o que ainda não cabe

As dez abertas do achado do Edital 89/2026, para quem elabora:

- mobilidade, curso de formação, bolsa e regras de vagas não têm seção própria;
- a reserva conjunta de 25% da Portaria CAPES não se declara: fica só no texto;
- critério "sim ou não" não cabe: o fato declarado é data ou número inteiro;
- escolher "Nenhuma" para a ampla concorrência gera um aviso que contradiz a Revisão;
- a lista de fatos do desempate mistura os de todos os Perfis;
- ligar um documento ao formulário-modelo exige cadastrar o Anexo e voltar ao passo anterior;
- todo Evento pede hora: o Edital que só tem datas sai com "às 00h";
- o tipo do Evento é digitado, sem lista de sugestões;
- o PDF único com vários anexos se separa fora do sistema, um arquivo por Anexo;
- o código do Processo é inventado por quem cadastra.

Em parte: o subtítulo dentro da seção sai em caixa alta, sem destaque; "vale a última inscrição" pede
cancelar a primeira; e documento condicional só existe na convocação.

### 2.4. A planilha de validação da equipe

Lida em 26/12, sem alteração. É o checklist do primeiro Edital a ir para produção (vagas
remanescentes do TMD). **Dos 104 itens que se aplicam, 7 estão conformes na primeira passada e nenhum
na segunda.** O critério de liberação da equipe são as duas.

**O que ela pede e o sistema não tem**

- **Recuperar o acesso ou trocar o e-mail do cadastro.** Não há caminho no sistema; a `010` deixou a
  recuperação manual e institucional. A escolha do mecanismo é da equipe.
- **Nome social e identidade de gênero** no Requerimento de Matrícula. A `029` os deixou para spec
  própria, que não existe.
- **Marcar, em qualquer etapa, se o resultado dela se publica.** A `185` atende só a etapa decisória
  restrita a uma modalidade.
- **A ordem do sorteio publicada antes das etapas, e o parecer do avaliador decidindo na Prova de
  Títulos.** São observações da equipe; o quanto a configuração de hoje já atende não foi avaliado.

**Onde a planilha e o sistema discordam**

- **Telefone:** o item 3.05 espera inscrição **sem** telefone; desde a `206`, o envio o exige. Quem
  executar o roteiro vai registrar falha onde houve decisão posterior.
- **Tarefas já feitas, e ainda abertas lá:** a entrada institucional (`186`) e a data de nascimento com
  "Conferir identidade" (`180`).

**Bloqueadores que são da equipe**: data de publicação, prazo e pares da dupla conferência, minuta do
Edital, papéis no ambiente real e validação da planilha de matrícula com o setor acadêmico.

## 3. Pronto, e desligado à espera de decisão de fora

O código existe. O que falta não é programação.

| O que está desligado | O que espera |
|---|---|
| **Renúncia à vaga pelo portal** (`208`) — desligada em produção | As respostas da Procuradoria e do Cefor às perguntas institucionais da spec. Ligar pede citar o registro delas. |
| **Verificação da autodeclaração por vídeo** (`166`) e **detecção do giro do rosto** (`176`) — produção recusa subir com elas | Ato do Conselho Superior, protocolo da CPVA e Edital que cite o vídeo; para o giro, a validação do tratamento com a CPVA e o encarregado de dados. |
| **Assistente na página pública do Edital** (`074`, `170`) — não abre em produção nem por ato | Os doze requisitos da abertura, cujo cadastro ficou para a entrega da abertura em produção. |
| **Envio de eventos ao ifes-ads** (`210`) — desligado em todo ambiente | A menção na política de privacidade institucional do Ifes, e o teste de ponta a ponta com o outro sistema. |
| **Entrada institucional pelo LDAP** (`186`) — implementada | A autorização institucional para produção. |
| **Papel Comunicação** (`111`) — existe e não se atribui | A `112`, da seção 1. |

Decisões que travam comportamento já em uso:

- **Em qual lista fica quem foi chamado por duas do mesmo curso.** A `223` recusa a segunda chamada;
  a pessoa impedida continua na fila, e quem vem depois só é chamado com a precedência declarada
  (`achado-dupla-ocupacao-2026-12-24.md`).
- **Documento publicado com dado pessoal não pode ser retirado do ar.** O risco foi aceito por
  escrito em 17/12; as perguntas ao jurídico e ao encarregado seguem abertas
  (`liberacao-dos-comunicados-2026-12-16.md`).
- **Respostas do Registro Acadêmico sobre a exportação de matrículas** (`031`, T001–T003).
- **A relação entre verificações e capacidades do diagnóstico** foi implementada como proposta, e
  espera revisão de quem conhece a operação (`222`, T098).
- **Pendências do design system** — indicadores no celular, fichas, larguras, desfazer a folha do
  piloto (`175`, T017 e T018).

## 4. Preparação para produção

O GPS só roda em homologação. A lista é da auditoria de 24/12 e da decisão do diagnóstico do mesmo
dia; nenhum dos critérios tem registro de cumprimento.

- **Backup externo**, com uma restauração ensaiada.
- **Ensaio da implantação numa VM limpa**: nginx, certificado, firewall, systemd e os scripts de
  `implantacao/` nunca rodaram em servidor real.
- **Correio real**: validar a entrega numa caixa externa, e um monitor que alerte sem depender do
  próprio correio.
- **Política de retenção e descarte de dados pessoais**, que é do Cefor com o encarregado.
- **Autoridades do Cefor cadastradas**, e a anotação de quem tem o papel de Administrador
  institucional em cada ambiente.
- **Limites de envio e de exportação** conferidos entre o proxy e a aplicação; a carga nunca foi
  medida em ambiente implantado.
- **De empacotamento** *(conferido)*: o `gunicorn` é instalado por versão fixa no script de
  construção e está fora do `uv.lock`; não há `STATIC_ROOT` nas settings.
- **Menores**: o pré-voo acusa uma recusa por vez; não há sonda de conexão para a Caixa, o serviço do
  assistente e o ifes-ads; não há etiqueta de release nem imagem de produção em contêiner.

## 5. Validação com pessoas

Cerca de trinta tarefas abertas são deste tipo, e nenhuma é código. A mais pesada: **ninguém da
comissão, nenhum candidato e nenhum leitor de tela percorreu a fase final**
(`auditoria-consolidada-fase-final-2026-12-23.md`).

**O teste operacional assistido, pedido desde a consolidação de 15/10, não tem registro no
repositório**: o roteiro de 27/09, o de 13/11 (ficha em branco) e os da `196` e da `198`, de 18/12, são
só roteiros. **Mas a equipe começou a sua própria validação**, na planilha da seção 2.4: sete itens
conformes, dois com melhoria apontada em 18/11, e nada ainda de inscrição, recursos, convocação e
formalização. Além dela, houve a validação guiada do LDAP, em 14/12, e o relato de uso que originou a
`150`.

| Tipo | Specs e tarefas |
|---|---|
| Teste com pessoas da equipe ou do público | `094` T039 · `099` T028 · `110` T051 · `134` T018 · `160` T037 · `168` T023 · `172` T041, T042 · `175` T016 · `196` T059 · `198` T030a · `201` T058 · `205` T052 · `207` T032 · `208` T050 · `209` T053 · `211` T046 · `214` T086 · `215` T044 · `216` T087 · `217` T085 |
| Leitor de tela e aparelho real | `002` T053, T054 · `150` T040 · `174` (as quatro) · `176` T041 · `208` T049 |
| Revisão por setor de fora | `070` T046 (setor de seleção) · `071` T065 · `111` T034, T035 e `119` T056 (Comunicação) · `117` H03 e `205` T051 (proteção de dados) · `031` T038 (Registro Acadêmico) |
| Conferência em homologação ou na VM | `117` H01, H02 · `119` T044 · `134` T017 · `210` T053 · `211` T043 · `222` T095, T096 · `224` T099, T100 · `071` T058–T060 (sem acesso à GPU) |
| Percurso à mão no navegador | `013` T063 · `044` T065 · `074` T013 · `122` T040 · `162` T046 · `160` T002, T036 |

---

## O que parece aberto e não está

Para a próxima pessoa não refazer a conta.

- **Implementadas com todas as caixas desmarcadas:** `034`, `036`, `038` e `140`.
- **Implementadas, com `Status` velho na spec:** `118` e `121` ("só documental"), `186` e `195`.
- **`154`:** o `Status` diz que a segunda história não foi implementada; ela existe
  (`portal/obrigacoes.py`, `test_convocacao_depois_do_envio.py`).
- **`119` e `196`:** implementadas; o `README` ainda as dá como não implementadas, e a `121` também.
- **Caixa aberta de tarefa já resolvida:** `187` T040 · `047` T036 · `064` T034 · `055` T034 ·
  `057` T041 · `209` T054 · `217` T071.
- **Achados que dizem "não corrigido" e estão corrigidos:** `correcao-da-convocacao-pela-gestao`,
  `cronograma-de-edital-cancelado` e `objeto-que-nasce-so-pelo-metodo`.
- **O `README` dá a `156` como "sem código"**, e 22 das tarefas dela estão no código.
- **Retiradas por decisão, e não pendentes:** `095` T030 · `110` T019 e T020 · `196` T050 e T052.
- **Cerca de sessenta tarefas abertas são fechamento** — rodar a suíte, abrir o PR, a nota das
  Novidades — de specs que já estão na `main`. Não se conferiu, uma a uma, se a suíte e o PR de fato
  aconteceram.

## Limites deste levantamento

- **Teste verde não prova cada achado resolvido.** A suíte passou, mas nem todo achado tem teste
  próprio; os demais se apoiam na leitura do código.
- **A troca pelo objeto inteiro foi reproduzida sem banco**, na gramática das alterações e na guarda que
  o ato usa. Não foi exercida pela API com um Edital publicado.
- **Só o Centro do Edital foi aberto no navegador**, em seis cenários de treinamento.
- **Das 24 adaptações do Edital de bolsista, três foram conferidas duas vezes**; as outras, uma.
- **Conversas com a equipe e worktrees de outras sessões** não foram lidas.
