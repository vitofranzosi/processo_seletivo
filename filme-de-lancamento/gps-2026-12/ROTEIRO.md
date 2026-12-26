# GPS — filme de lançamento, versão 13 (4:35)

Produzido de 24 a 26/12/2026, em treze voltas. A **versão 1** foi recusada pelo responsável pelo produto:
mostrava pouco do sistema e gastava tempo com a metáfora do caminho. A **versão 2** pôs a
profundidade do GPS na frente — a configuração do Edital virou o primeiro ato, e cada capacidade
aparece com a tela real e o nome dela — e passou a partir do discurso que antecede o vídeo. A
**versão 3** veio dos ajustes dele sobre a 2: a revelação do Edital sem o branco parado, a
imutabilidade dita por inteiro, a tese do lado do candidato e o assistente de IA. A **versão 4**
é a 3 com a logo do GPS na abertura e na assinatura. A **versão 5** conta a seleção na ordem
em que ela acontece, alternando os dois lados, e passa a dizer quanto custa operar. A **versão 6**
revê nove falas para o filme dizer também por que o GPS existe. A **versão 7** faz a narração
dizer os dois atributos que as telas já mostravam: flexibilidade e eficiência operacional. A
**versão 8** é de direção de imagem: três modos de mostrar a tela, a operação acontecendo no
quadro e uma fala mais curta. A **versão 9** é de acabamento: as passagens entre a comissão e
quem se candidata viram as duas telas reais lado a lado, o enquadramento passa a ser o do componente,
com a câmera parada, e a narração deixa de nomear uma candidata. A **versão 10** são sete
ajustes de quem viu a 9: os tipos de seleção ditos pelo nome, o Cefor, a inscrição sem "sem senha", a
mesa de avaliação num quadro só, os relatórios, uma fala dividida em duas e as marcas do Ifes Ads e
do GPS animadas no fecho. A **versão 11** é a 10 com a narração refeita no ElevenLabs, na voz
que o responsável escolheu; os efeitos e a música ainda são os antigos. A **versão 12** corrige
nove falas dessa narração que saíam do registro da voz, e o volume entre as falas. A **versão 13**,
esta, é a 12 com os efeitos e a música novos, aprovados de ouvido pelo responsável; a imagem e a
narração são as mesmas.

Histórico: [PROPOSTA-v1.md](PROPOSTA-v1.md) (primeira direção), [PROPOSTA.md](PROPOSTA.md) (direção
visual aprovada). A versão 1 ficou em `out/gps-filme-de-lancamento-v1*.mp4`, `cenas-filme-v1.js` e
`roteiro-filme-v1.js`; as cenas e o roteiro da versão 2, em `cenas-filme-v2.js` e
`roteiro-filme-v2.js` (o MP4 dela foi substituído). A versão 3 ficou inteira: `out/gps-filme-de-lancamento-v3*.mp4`,
`cenas-filme-v3.js`, `roteiro-filme-v3.js` e `roteiro/legendas-filme-v3.*`. A versão 4, do mesmo jeito, com `-v4`
(e a locução dela em `out/voz-f-v4/` e `roteiro/locucao-filme-v4.json`). As versões 5, 6 e 7, com `-v5`, `-v6` e `-v7`
(da 7 ficaram também `film-v7.css` e `proposta/folha-do-filme-v7.jpg`). A versão 8, com `-v8`, e a auditoria dela em `out/auditoria-camera-v8.json`. A versão 9, com `-v9` (e `film-v9.css`, `out/voz-f-v9/`, `out/auditoria-camera-v9.json` e `proposta/folha-do-filme-v9.jpg`). A versão 10, do mesmo jeito, com `-v10`. A versão 11, com `-v11` (e `out/voz-f-v11/`, `out/voz-eleven/falas-v11/`, `out/mix-f-v11.wav` e `roteiro/voz-eleven-v11.json`). A versão 12, com `-v12`: as quatro cópias, `out/mix-f-v12.wav`, `out/trilha-f-v12.wav` e `tools/audio-filme-v12.py` (a imagem, as cenas, o roteiro e as legendas dela são os da 13).

## Entregas

Em `out/`, fora do git:

| Arquivo | O que é |
|---|---|
| `gps-filme-de-lancamento.mp4` | o filme — 1920×1080, 30 fps, H.264 + AAC, 4:35 |
| `gps-filme-de-lancamento-legendado.mp4` | o mesmo, com as legendas queimadas |
| `gps-filme-de-lancamento-sem-locucao.mp4` | imagem, tipografia, música e efeitos — a base para outra voz |
| `gps-filme-de-lancamento-previa-720p.mp4` | cópia leve do legendado (15 MB), para ver em outro aparelho |
| `roteiro/legendas-filme.srt` e `.vtt` | legendas sincronizadas |
| `amostra-passagens-comparacao.mp4` | a amostra que decidiu a versão 9: as passagens da versão 8 e as duas propostas (`?d=p`, `cenas-passagens.js`) |
| `auditoria-camera.json` | a auditoria de enquadramento da versão 12, cuja imagem é a da 13 (`tools/auditar-camera.mjs`) |
| `comparacao-v12/` | três trechos da versão 11 e da 12, um depois do outro e rotulados: a abertura, "Publicado" e o último minuto |

Em `proposta/`: `auditoria-de-enquadramento-v8.jpg` (os cortes da versão 8, com os tempos) e
`enquadramento-antes-e-depois.jpg` (a prova da regra, em quatro tomadas).

![O filme legendado, um quadro a cada 7,6 s](proposta/folha-do-filme.jpg)

## O que mudou

**Da versão 12 para a 13: os efeitos e a música.** Só o som mudou. Os 209 toques sintetizados deram
lugar a 61 entradas de 19 sons gerados para o filme, e os dois loops com o pulso, a uma peça de piano,
cordas e pulso leve composta para a duração dele. O responsável ouviu a prévia com a voz, os efeitos e
a música juntos e aprovou em 26/12 ("Serve sim. Ficou ótimo."). A imagem das três cópias é a da versão
12, quadro a quadro: o som foi trocado sem renderizar de novo. Medido: −16,1 LUFS, faixa de 4,1 LU e
pico de −1,2 dBFS (na 12: −16,2, 3,4 e −1,4). O que foi gerado, o que veio diferente do pedido e como
foi montado está em [ROTEIRO-DE-SOM.md](ROTEIRO-DE-SOM.md), seções 5 e 6.

**Da versão 11 para a 12: a voz fora do registro.** Quem ouviu a versão 11 apontou dois momentos em
que a voz ficava muito mais baixa, grave e rouca, numa passagem brusca. A medição de cada fala
(altura, peso dos graves, limpeza do timbre e volume) achou o mesmo desvio em quatro falas, em duas
regiões do filme, e uma quinta mais branda:

| Fala | Quando | Altura (mediana do filme: 150 Hz) | Volume, contra a mediana | Graves, contra a mediana |
|---|---|---|---|---|
| `n06` "Uma vaga pode mudar uma trajetória." | 0:06 | 93 Hz | −10,7 LU | +13,7 dB |
| `n05` "Quem se candidata acompanha cada passo." | 3:44 | 100 Hz | −9,5 LU | +8,6 dB |
| `g28` "O acesso à educação pública começa…" | 4:07 | 99 Hz | −3,6 LU | +5,6 dB |
| `n07` "O caminho até a sua vaga." | 4:28 | 102 Hz | −8,4 LU | +12,5 dB |
| `g12` "Publicado, o edital não se altera." | 1:26 | 103 Hz | −1,9 LU | dentro da faixa |

- **A causa é a interpretação pedida, e não o acaso da síntese.** As cinco são as falas que eu marquei
  com `[softly]` ou com `[serious] [slowly]`. Nesta voz, essas marcas não baixam só a intensidade:
  levam a fala para um quase sussurro, mais de meia oitava abaixo. O segundo take de cada bloco, gerado com as
  mesmas marcas, repete o desvio nas mesmas falas. As falas marcadas com `[warmly]`, `[confident]` e
  `[friendly]` ficam todas no registro da voz.
- **A mixagem agravava.** `normalizar-voz.py` aplica um ganho único à narração inteira, então a fala
  sussurrada chegava 10 dB abaixo das outras, e a música, que cede sempre os mesmos 8 dB, ficava no
  nível dela: em `n06` e `n07` a voz estava a menos de 1 LU da trilha (a mediana do filme é 12,6).
- **O que foi refeito.** Quatro trechos gerados de novo, na mesma voz e no mesmo modelo, sem marca de
  timbre: a emoção fica na pontuação e nas pausas. Dois takes de cada; a escolha foi pela medida (o
  mais perto da voz predominante, com menos voz rangida e final descendente). Entram nove falas:
  `n06` e `g01`; `g12` e `r01`; `n05`, `c07` e `c08`; `g28`; `n07`. As três vizinhas (`g01`, `r01`,
  `c07`/`c08`) entram junto porque vinham sob a mesma marca ou porque a passagem dentro de um take só
  é contínua. `g29` e `g30` não mudaram. O texto é o mesmo, palavra por palavra
  (`roteiro/voz-eleven-retomadas.json`, `tools/voz-retomadas.py`).
- **O volume entre as falas.** `tools/nivelar-voz.py` leva cada fala 75% do caminho até a mediana (teto
  de 4 dB). Na mixagem, a voz ia de −28,5 a −15,7 LUFS de uma fala para outra; agora vai de −19,0 a
  −17,7.
- **A música sob a voz.** Onde ela ficava a menos de 10 LU da fala (onze falas: na abertura, no lado de
  quem se candidata e no fecho), cede até 4 dB a mais; a maior correção foi de 2,6 dB, em `g29`. Nos
  trechos sem voz, a música é a mesma.
- **O que não mudou:** a linha do tempo, a imagem, as outras 40 falas, os efeitos e a música. As falas
  novas cabem nos mesmos intervalos; só os instantes presos a uma palavra delas foram reacertados.
- **A medida.** Entre as 49 falas, a altura mediana ia de 94 a 208 Hz e agora vai de 108 a 211; o maior
  salto entre falas vizinhas caiu de 11,2 para 8,1 semitons; o peso dos graves, que chegava a +1,1 dB,
  fica abaixo de −8. A fala mais grave continua sendo a primeira (`n06`, 108 Hz), nos dois takes
  novos: é como esta voz lê a frase de abertura. **Nada disso foi ouvido**: são medidas, e o
  julgamento é de quem ouve. As comparações antes e depois, com contexto, estão em
  `out/comparacao-v12/`.

**Da versão 10 para a 11: a narração.** Quem ouviu a versão 10 achou a narração fraca e os efeitos
genéricos. O plano inteiro do som está em [ROTEIRO-DE-SOM.md](ROTEIRO-DE-SOM.md); esta versão cumpre
os dois primeiros passos dele.

- **A voz** foi escolhida de ouvido pelo responsável, entre duas, num teste de quatro frases:
  "Everton - Locutor Caloroso e Confiável", da biblioteca do ElevenLabs, no modelo v4.
- **A narração** foi gerada em dez blocos, com marcações de intenção (a voz baixa na abertura, séria
  em "Publicado, o edital não se altera.", quente na notícia da vaga), e cortada em uma gravação por
  fala, no silêncio entre elas (`tools/voz-eleven.py`). Há dois takes de cada bloco; o filme usa o
  primeiro, e o segundo está no fluxo do ElevenLabs. O texto é o da versão 10.
- **Os tempos.** A voz nova é mais lenta: a narração passou de 178 s para 193 s. Cada fala que ficou
  mais longa empurra o que vem depois, e os intervalos entre as falas são os da versão 10. O filme
  foi de 4:18 a 4:35.
- **Os destaques seguem a voz nova.** O serviço devolve o tempo de cada palavra; os cerca de
  cinquenta instantes do filme que acendem com uma palavra (os modelos, as listas, as três garantias,
  o impedimento, "a vaga") foram reacertados por eles (`roteiro/voz-eleven.json`).
- **O que não mudou:** a imagem, os efeitos sonoros e a música, que continuam os da versão 10. A
  voz nova está sobre a mixagem antiga.
- **A medida.** A auditoria de enquadramento, com legendas, segue sem achados (78 telas, 76 paradas).
  O som só foi medido.


**Da versão 9 para a 10: sete ajustes.** Todos de quem viu a versão 9 inteira. A ordem das cenas, os
três atributos e as outras 40 falas são os da versão 9.

- **A tese nomeia os tipos de seleção.** "No GPS, todas cabem" soava artificial e prometia demais:
  dois modelos do estudo ficaram fora do catálogo. Agora a fala diz "No GPS cabem seleções muito
  diferentes: de estudantes, para cursos FIC e especializações; de vagas remanescentes; de tutores; de
  bolsistas de pesquisa e extensão." — só o que os seis modelos que vêm com o GPS cobrem. Na tela, os
  **seis modelos** entram apagados e cada um acende inteiro quando é dito. Saíram as marcas por
  etiqueta, que se encavalavam. A frase é uma gravação só, em duas legendas (`n08`, `n10`).
- **O assistente de IA roda "na infraestrutura de inteligência artificial do Cefor, no próprio
  Ifes".** É informação do responsável pelo produto; o código só guarda o endereço configurado.
- **A inscrição não diz mais "sem senha"**: "A inscrição leva poucos minutos, no computador ou no
  celular." O rótulo acompanha, e o destaque no celular passou do aviso "Não precisa de senha" para o
  botão "Receber código de acesso". A tela real continua dizendo o que diz.
- **A mesa de avaliação é a tela real, num quadro só.** Na versão 9 eram dois cartões rearrumados (o
  visor e a ficha). Agora é a tela como a avaliadora a vê: o documento aberto à esquerda e, à direita,
  a inscrição e os documentos apresentados. Para caber inteira e legível, a mesma tela foi fotografada
  numa janela mais baixa (1440 × 580), em que o visor acompanha a altura. A fala deixou de dizer "com
  o documento ao lado", que a imagem já diz: "Na avaliação, cada documento enviado está a um clique."
- **Entram os relatórios**, depois do Centro de Controle e antes de "A comissão mantém o controle": "E
  reúne tudo em relatórios: de cada edital e de todas as seleções da unidade." Na tela, o Relatório do
  Edital do próprio certame do filme (os principais números) e o Relatório Consolidado da unidade (o
  conjunto e a tabela por Edital).
- **"Se precisa agir" é dito sobre a tela que pede a ação.** Na versão 9 a fala dizia as três coisas
  de uma vez e a imagem as mostrava uma a uma: "Precisa agir?" entrava três segundos depois da voz, e
  seguiam cinco segundos de silêncio. A fala virou duas — "A cada publicação, sabe o que aconteceu e o
  que vem a seguir." e "Se precisa agir, a tela diz o quê." —, cada uma sobre a sua imagem.
- **As duas marcas no fecho, animadas.** A do Ifes Ads se forma enquanto a locução diz o que ele faz
  (o ponto, as linhas que chegam até ele, o nome); quando a fala passa ao GPS, ela vai para a esquerda
  e a do GPS se desenha à direita: o caminho anda com "organiza o caminho" e o ponto chega com "até a
  vaga". Depois a do Ifes Ads sai e a do GPS **cresce até virar a assinatura**, sem se desenhar de
  novo. A coreografia e as proporções são as do vídeo das duas marcas que o responsável entregou.
- **A duração** passou de 4:08 a 4:18: a enumeração dos tipos (+2,8 s), "do Cefor" (+0,55 s), a mesa
  (+0,8 s), os relatórios (+5,3 s), um segundo para as duas marcas ficarem juntas (+1,3 s) e o
  espelho 0,4 s mais curto.
- **A medida depois de pronto.** A auditoria em movimento, com as legendas: 76 telas, 74 paradas (as
  duas que se movem são os documentos que se escrevem), e **nenhum achado** — o aviso que restava na
  versão 9 (a legenda encostando na moldura do celular grande) sumiu, porque o celular ficou 4% menor
  e mais à direita. O medidor de borda, nos quadros do arquivo legendado: 64 cartões, dois avisos, os mesmos da versão 9 (os botões do critério do barema encostam no alto do cartão, inteiros).
  O que as medidas não veem: se o conjunto agrada, e o som.


**Da versão 8 para a 9: acabamento.** Três pedidos de quem viu a versão 8 em quadros temporizados, e
uma auditoria que confirmou o terceiro.

- **As passagens.** As duas linhas paralelas com o ponto que trocava de linha eram abstratas e
  dependiam da narração. Agora cada passagem são as duas telas reais no mesmo quadro — a da comissão
  à esquerda, num computador; a de quem se candidata à direita, num celular —, com um **fio** ligando a
  mesma coisa nas duas: o Edital publicado e a seleção aberta; o protocolo do comprovante e a linha
  dele na lista de inscrições; "Resultado e recursos · Concluída" e o resultado definitivo no celular.
  As duas telas ficam nítidas enquanto o fio se desenha, da origem para o destino; só depois a de
  destino ganha o quadro, e é ela que leva à cena seguinte. Foram renderizadas duas variantes numa
  amostra (`out/amostra-passagens-comparacao.mp4`); a escolhida foi "lado a lado" — na outra, o desfoque
  de quem cedia a vez atrapalhava justamente reconhecer o protocolo dos dois lados.
- **As falas das passagens** dizem o que atravessa, e não mais "Do outro lado": "E o edital chega a
  quem busca a vaga." · "A inscrição enviada chega à comissão." · "Quem se candidata acompanha cada
  passo."
- **Sem a personagem.** Helena só era nomeada aos 3:20, sem ter sido apresentada. As três falas do
  trecho final falam de quem se candidata ("A cada publicação, sabe o que aconteceu…", "Até a notícia
  mais esperada: a vaga."), e na tela "Publicou, ela já vê." virou "Publicou, chegou.". O nome
  continua aparecendo como uma linha do resultado publicado: é dado da tela.
- **O quadro é o componente.** A auditoria da versão 8 (`tools/auditar-camera.mjs`, a cada 0,1 s)
  mostrou que nenhuma das 38 tomadas de tela ficava parada, que as aproximações cortavam campos,
  botões e frases na borda, que a câmera passava do fim da página em dois pontos e que o rótulo cobria
  a interface em cerca de quinze tomadas (`proposta/auditoria-de-enquadramento-v8.jpg`). Agora cada
  tomada mostra um ou mais **cartões**, e cada cartão é a caixa de um componente da tela real — o
  grupo de campos, a seção, a tabela —, tirada do inventário e ampliada até ocupar a área segura do
  quadro: abaixo da faixa do rótulo e acima da faixa da legenda. Onde a linha inteira do formulário
  deixaria a letra pequena, o filme mostra só os grupos que a fala aponta (o caráter, o peso, a nota
  mínima), cada um inteiro, lado a lado.
- **A câmera fica parada.** Das 67 telas do filme, 65 não se movem. As duas que se movem são os
  documentos que se escrevem — o Edital e o resultado —, em que a câmera acompanha a linha: ali o
  movimento é a demonstração. No celular, a página rola, como rola na mão de quem lê.
- **A cena final ficou espelhada**: o celular à direita e o texto à esquerda, para o celular da 3ª
  passagem ser o mesmo que segue até a vaga. Ele ficou 10% menor que na versão 8, para não ficar
  debaixo da legenda de duas linhas.
- **A duração** passou de 4:07 a 4:08: a 2ª passagem ganhou 0,6 s (as duas telas ligadas antes de a
  comissão ganhar o quadro) e a 3ª cedeu 0,4 s.
- **A medida depois de pronto.** A mesma auditoria, sobre a versão 9 com as legendas ligadas: nenhuma
  câmera fora da página, nenhum rótulo sobre tela, nenhum destaque cortado nem debaixo da legenda. Um
  segundo medidor (`tools/tinta-na-borda.py`) procura, nos quadros do arquivo renderizado, letra
  atravessada pela borda de cada um dos 57 cartões: sobrou só o que é borda de componente (os botões
  do critério do barema encostam no alto do cartão, inteiros). Resta um aviso, que não é corte: de
  3:27 a 3:32 a caixa da legenda de duas linhas encosta 40 px na moldura do celular grande, sem
  cobrir destaque. O que as medidas não veem: se o conjunto agrada, e o som.


**Da versão 7 para a 8: a direção de imagem.** Veio de uma leitura da folha de cenas e das legendas:
o filme tinha 36 tomadas em tela cheia, 30 delas com o rótulo no mesmo canto, e a letra da interface
ficava entre 20 e 24 px num quadro de 1080 — pouco para o fundo de um auditório. O responsável pelo
produto aprovou mexer na imagem e em uma fala, e **não** compactar a configuração: mostrar as
capacidades é o que explica a complexidade de uma seleção.

- **Três modos de mostrar a tela**, alternados: a *visão geral* (a tela de borda a borda, para
  situar); a *aproximação* (a tela numa janela sob a faixa do rótulo, fechada no que a fala aponta, com
  a letra da interface acima de 30 px); e o *recorte* (um pedaço contíguo da tela real, ampliado sobre o
  fundo do filme, com a frase em letra grande). O recorte existia só no painel do assistente; agora
  aparece em "a quem a Etapa se aplica" (heteroidentificação), nas regras do sorteio e no cartão público
  da seleção. Na janela, o rótulo nunca cobre a interface.
- **O destaque acompanha a fala.** As três listas do quadro de vagas, o caráter da Etapa, o peso e a
  nota mínima, os critérios do barema, o desempate e o corte, e os quatro itens da página pública
  (vagas, requisitos, documentos e prazos) acendem quando são ditos. Os tempos vêm da voz
  (`tools/pausas-da-fala.py`).
- **A operação acontece no quadro.** O cartão público da seleção passa de "em breve" a "aberta" e a
  "em andamento, inscrições encerradas", com a data do calendário ao alto; a lista de inscrições se
  preenche; a grade de entrevistas se preenche, linha a linha; um cursor clica os dois botões de
  classificar e os dois de convocar; a ordem aparece, posição a posição; o documento do resultado se
  escreve, como o Edital.
- **A fala do assistente** era a mais longa do filme (8,4 s) e a única com legenda de três linhas:

| Era | Ficou |
|---|---|
| E, se ainda restar dúvida, o assistente de inteligência artificial ajuda a esclarecer, com base no próprio edital, e mostra de onde tirou a resposta. | Se restar dúvida, o assistente de IA responde com base no próprio edital e mostra a fonte. |

  Com ela saiu a frase de tela "Restou dúvida? Pergunte ao edital.": o painel entra quando a fala diz
  "responde". A seguinte ("Ele roda na infraestrutura de inteligência artificial do próprio Ifes.")
  ficou como estava.
- **Rótulo maior** (de 36 para 42 px) e selo "Tela real do GPS" de 17 para 20 px.
- **Duração**: de 4:11 para 4:07. Saíram 3,1 s com a fala do assistente e 1,2 s de dois silêncios (a
  prévia da classificação e o comprovante no celular); entrou 0,6 s para a ordem aparecer. As outras
  45 falas, a ordem das cenas e tudo de 3:20 em diante não mudaram.
- **Corrigido de passagem**: as legendas de "O sistema calcula." e "Quem decide é a comissão." se
  sobrepunham por 0,03 s.

**Da versão 6 para a 7: os atributos, ditos.** O filme tem três blocos-tese — a seleção cabe no GPS
(flexibilidade), o caminho de quem se candidata é simples (experiência do candidato), e operar custa
pouco (eficiência operacional). O primeiro e o terceiro estavam mais nas telas do que na locução.
Seis falas novas ou reescritas; nenhuma cena nova; a recapitulação final dos três atributos foi
avaliada e ficou de fora, por decisão do responsável pelo produto.

| Onde | Era | Ficou |
|---|---|---|
| biblioteca de modelos | Você não começa do zero: parte de um modelo ou de um edital anterior. | **Diferentes públicos. Diferentes critérios. Diferentes formas de seleção.** E você não começa do zero: parte de um modelo ou de um edital anterior. |
| inscrições | As inscrições chegam com os documentos. | As inscrições **abrem e fecham automaticamente, nos prazos do edital,** e já chegam com os documentos. |
| entrevistas | As entrevistas ganham dia, hora e sala para cada pessoa. | **O GPS distribui** as entrevistas: dia, hora e sala para cada pessoa. |
| resultado | O resultado sai como documento oficial. Publicou, está no ar. | **O GPS gera** o documento oficial. Publicou, está no ar. |
| Centro de Controle | A qualquer momento, você sabe onde a seleção está. | A qualquer momento, **o GPS mostra** onde a seleção está **e o que fazer agora.** |
| fim do bloco da comissão | — | **O GPS simplifica a operação. A comissão mantém o controle.** |

- **Os três "Diferentes…" e a tela.** A fala foi gravada em três frases, com pausa entre elas; os
  inícios foram medidos na voz (`tools/pausas-da-fala.py`). No primeiro acende o filtro de públicos
  da biblioteca; a tomada corta para os modelos no segundo, que acende os critérios; no terceiro, as
  formas de seleção.
- **O selo "automático"** entra no rótulo das três coisas que o sistema faz sozinho: inscrições nos
  prazos do edital, distribuição das entrevistas, documento oficial do resultado.
- **A frase do controle** entra em letra grande sobre o Centro de Controle, como "O sistema calcula.
  Quem decide é a comissão." entra sobre a mesa: o bloco abre com o como, prova no meio e fecha com o
  benefício.
- De 3:57 para 4:11.

O que sustenta as falas novas, no código: o período de inscrições é lido do relógio contra as datas
publicadas, sem ato de ninguém; a agenda tem "Preencher automaticamente", que distribui as pessoas
nos horários (a comissão confere e aplica); o PDF do resultado nasce na mesma transação da
publicação; e o Centro de Controle traz "O que fazer agora", com a próxima ação de quem está vendo.

**Da versão 5 para a 6: a narração.** Uma revisão de roteiro trazida pelo responsável pelo produto
apontou que a locução explicava bem o que o GPS faz e pouco por que ele existe. Das doze trocas
propostas, entraram nove, algumas ajustadas para não desfazer pedidos anteriores; ordem e telas são
as da versão 5.

| Onde | Era | Ficou |
|---|---|---|
| abertura | Cada seleção tem as suas regras. No GPS, todas cabem. | **Uma vaga pode mudar uma trajetória.** *(pausa de 1,4 s, a frase sozinha na tela)* E cada seleção tem as suas regras. No GPS, todas cabem. |
| garantias | É o que dá segurança, transparência e credibilidade ao certame. | …e credibilidade, **para quem organiza e para quem concorre.** |
| tese do candidato | …o GPS foi pensado para ser simples, rápido e claro. | Para quem se candidata, **o caminho precisa ser** simples, rápido e claro. |
| Edital | O edital já vem em linguagem simples. | **Um edital feito para ser compreendido.** |
| 3ª troca | Do outro lado, Helena vê cada resultado publicado. | Do outro lado, Helena **acompanha cada passo.** |
| acompanhamento | Cada ato da comissão chega até ela como um próximo passo. E ela sabe se precisa fazer algo. | **A cada publicação, ela sabe o que aconteceu, o que vem a seguir e se precisa agir.** |
| a vaga | Até o último: a vaga. | **Até a notícia que ela esperava: a vaga.** |
| propósito | Menos barreiras entre as pessoas e a educação pública. | **O acesso à educação pública começa muito antes da sala de aula.** |
| assinatura | GPS. Gestão de Processos Seletivos. | …Gestão de Processos Seletivos. **O caminho até a sua vaga.** |

Ficaram como estavam, por decisão registrada na conversa: "Do outro lado, a comissão recebe" (é o
motivo das três trocas), "A configuração se faz uma vez. Depois, é conferir e confirmar" (o pedido
da versão 5) e "O Ifes Ads aproxima as pessoas das oportunidades" (a fórmula do discurso).

- **Cadência do fecho.** As três falas do fim (a vaga, o propósito, a assinatura) foram geradas 6%
  mais devagar. Pausas entre as falas: 5,3 s antes da notícia da vaga, 3,8 s depois dela, 1,6 s
  entre o propósito e o par Ifes Ads/GPS, 2,7 s antes da assinatura.
- **Trilha na passagem.** O piano entra com Helena, recomeça na notícia da vaga e de novo no
  propósito, sem duas frases se cruzarem; a trilha sobe 2 dB da vaga até a assinatura. Medido na
  trilha sem voz: −24,7 LUFS na operação, −20,5 com Helena, −19,4 no propósito, −17,3 na assinatura.
- **Texto na tela** acompanha: a primeira frase em duas linhas, "Para quem organiza e para quem
  concorre" sob as três palavras, e os textos ao lado do celular.
- De 3:47 para 3:57.

**Da versão 4 para a 5: a ordem do fluxo e o custo da operação.** O responsável pelo produto
observou duas coisas. Primeiro, que o filme mostrava tudo o que se configura e deixava a impressão de
que operar daria trabalho, quando é o contrário. Segundo, que a seleção estava contada em dois
mundos separados (a equipe até o fim; depois, o candidato desde o começo), e que a ordem real dá
mais sentido. As cenas são as mesmas, reordenadas, com três trocas de lado:

| Bloco | Lado | O que mostra |
|---|---|---|
| 1 | equipe | configura o Edital inteiro, testa, o GPS confere e escreve, publica; imutabilidade e retificação |
| 2 | quem busca a vaga | a página pública das seleções, vagas e prazos à vista, Edital em linguagem simples, assistente de IA, inscrição sem senha e comprovante |
| 3 | comissão | *Configura uma vez. Depois, é conferir e confirmar*; inscrições, mesa, entrevistas, banca, classificar em dois cliques, publicou e está no ar, recurso, convocar em dois cliques, Centro de Controle |
| 4 | candidata | o resultado publicado no celular, a nota ligada à mesa, a convocação, o próximo passo, a vaga |

- **A troca de lado** é a rota das duas linhas (verde, a equipe; azul, quem busca a vaga), com o
  ponto passando de uma à outra. Antes aparecia uma vez; agora, três, e o fundo acompanha a cor.
- **Entraram**: "você não começa do zero: parte de um modelo ou de um edital anterior"; a conferência
  que impede publicar o que não fecha; a página pública das seleções; a frase da operação; os dois
  cliques de classificar e de convocar, com os botões reais marcados; a página pública do resultado;
  a próxima da fila; o resultado no celular da candidata.
- **Saiu** a tomada da conferência de documentos da convocação ("6 pessoas convocadas").
- **Dez falas novas ou reescritas** (`n01` a `n05`, `g02`, `g19`, `g20`, `g22`, `c07`); as outras 32
  são as da versão 4, em outra ordem. De 3:32 para 3:47.
- **Corrigido de passagem**: o rótulo da capacidade sumia na segunda tomada de mesmo nome (desde a
  versão 2); agora fica.

O que o código confirma, e o que o filme diz por isso (levantamento de 24/12, em templates e regras):

| Afirmação do filme | O que sustenta |
|---|---|
| Classificar leva dois cliques | "Classificar as listas do marco…" e, na conferência, "Classificar 3 listas". Vale para todas as listas de um marco; nota, desempate e corte o sistema calcula |
| Convocar os titulares leva dois cliques | "Conferir antes de convocar as 4" e "Convocar 4 pessoas e enviar 4 mensagens". Na conferência ainda se escolhe quem assina, quando há mais de uma autoridade, e o prazo é opcional |
| O sistema mostra quem é o próximo | a tela da convocação marca a "próxima da fila". Chamar é ato humano |
| Publicou, está no ar | o PDF nasce na mesma transação e a página pública lê a publicação direto |
| O GPS confere as regras e aponta o que não fecha | dezenas de impeditivos de publicação; o da tela é o do sorteio sem extração declarada |
| Parte de um modelo ou de um edital anterior | seis modelos do GPS; "Partir de um Edital anterior" |

O que o filme **não** diz, porque o código não faz: classificar em um clique; sorteio em um clique
(são três passos, e o resultado ainda se publica); publicar o Edital em um clique (são três atos, de
pelo menos duas pessoas); que o GPS lê o PDF de um edital antigo (ele importa um arquivo de
configuração, gerado numa ferramenta de IA externa); e qualquer número de tempo economizado, porque
não há medição com a equipe.

**Da versão 3 para a 4: a logo.** O responsável pelo produto trouxe a identidade visual do GPS
(versão B, revisão 02, de 24/12, ainda "proposta para avaliação"): o caminho verde em degraus, o
ponto vermelho de chegada e a sigla. A marca do filme, que era a sigla em letra, passou a ser essa
logo, desenhada como na vinheta do estudo — um ponto verde se alonga e desenha os degraus; quando o
caminho termina, surge o destino; a sigla chega; depois, *O caminho até a sua vaga*. Aparece duas
vezes: na abertura e na assinatura final, onde a sigla entra quando a locução a diz.

- O desenho é o do arquivo recebido (`marca/GPS-B-v2.svg`, lido por `marca.js`), sem alteração de
  forma. As cores são as que o estudo indica para fundo escuro: `#57CA73`, `#FF373E` e sigla branca.
- Para a vinheta caber, tudo depois dela anda 1,4 s; a última fala espera a sigla; o filme ganha 1 s
  no fim. De 3:29 para 3:32. Texto e telas são os da versão 3.
- O nome por extenso saiu da abertura (a assinatura da marca é logo e frase) e ficou no fecho, quando
  é dito.

![A logo no filme: abertura e assinatura](proposta/folha-da-marca.jpg)

**Da versão 2 para a 3**, pelos ajustes do responsável pelo produto:

| Pedido | O que foi feito |
|---|---|
| A página do Edital ficava em branco antes de se revelar | a revelação começa com o cabeçalho já à vista e desce sem parar |
| "Publicado, não se reescreve" era vago | três tempos: *Publicado, o edital não se altera* · a Retificação real, na página pública, com "o que mudou" · *Segurança. Transparência. Credibilidade.* |
| Faltava a tese do lado do candidato | *Para quem se candidata, simples, rápido e claro* — inscrição sem senha, informação à vista, e a cada ato o próximo passo e se ele pede alguma ação |
| Só celular parecia frágil | a página pública em tela cheia no computador, com o celular ao lado; o assistente também no computador |
| Faltava o assistente de IA | um momento próprio, depois de "o edital já vem em linguagem simples": o painel real, uma pergunta, a resposta e as fontes; "na infraestrutura de IA do próprio Ifes" |
| Podia estender | de 3:02 para 3:29 |

**Da versão 1 para a 2:** a configuração do Edital passou de 20 s e quatro telas para 56 s e onze
tomadas, cada uma com o nome da capacidade na tela, mais um mural com dezenove; entraram listas de
concorrência e cotas, quadro de vagas, etapas, barema na configuração, entrevista,
heteroidentificação, desempate e corte, sorteio, prévia da classificação e agenda de entrevistas; a
rota ficou só na virada; o fecho passou a usar o discurso.

Narração da versão 7: 463 palavras, 170 s de fala em 251.

## O que falta para exibir

1. **O som foi refeito, e aprovado de ouvido.** Quem ouviu a versão 10 achou a narração fraca e os
   efeitos genéricos. A narração (versões 11 e 12), os efeitos e a música (versão 13) foram refeitos
   pelo plano de [ROTEIRO-DE-SOM.md](ROTEIRO-DE-SOM.md), e o responsável aprovou o conjunto em 26/12.
   Falta ouvi-lo no som da sala em que o filme vai ser exibido.
2. **A voz.** É sintética, do ElevenLabs ("Everton - Locutor Caloroso e Confiável", modelo v4),
   escolhida de ouvido pelo responsável, que ouviu e aprovou a narração da versão 12. Os takes foram
   escolhidos sem escuta (o primeiro de cada bloco e, nas nove falas refeitas, o que a medida indicou). Convém confirmar que o plano da conta dá direito de uso
   em exibição pública. A voz anterior (Kokoro, `pf_dora`) ficou em `out/voz-f-v10/`.
3. **A escuta.** Quem montou a mixagem não ouve; o responsável ouviu a prévia em 720p e aprovou. Medido na versão 13: filme a −16,1 LUFS, pico −1,2 dBFS; a música cede
   8 dB sob a fala, e até 4 a mais onde ficaria a menos de 10 LU dela. A pronúncia foi conferida só pelos fonemas que o modelo usou: "FIC" é dito "fique" (escrito por extenso para a voz, que soletrava a sigla) e "Cefor", com o "o" fechado. Isso valia para a voz anterior; na do ElevenLabs, "FIC" também foi escrito "fique", e
   como saíram "GPS", "Ifes Ads" e "Cefor" só a escuta diz.
4. **O direito de uso do som.** A voz, os efeitos e a música foram gerados no ElevenLabs, na conta do
   responsável (plano Creator). Convém confirmar que o plano cobre exibição pública das três coisas. Os
   Apple Loops das versões até a 12 não estão mais no filme.
5. **O assistente de IA aparece como disponível ao candidato.** No código de hoje, a página
   pública com o assistente **não abre em produção** (a regra recusa, à espera dos requisitos de
   abertura); o filme mostra o painel real, no ambiente local, com o selo "Ambiente local de
   desenvolvimento" que a própria tela traz. A resposta mostrada é a de uma **pergunta sugerida**,
   montada dos dados do Edital, que não chama o modelo; a pergunta livre, que chama, não foi feita.
   E "na infraestrutura de inteligência artificial do Cefor, no próprio Ifes" é afirmação do
   responsável pelo produto.
6. **A marca do Ifes Ads em negativo é adaptação deste filme.** Veio o vídeo animado, de fundo branco,
   e não um vetor nem a versão de fundo escuro. O filme usa os quadros do vídeo, separados do branco,
   com as cores que o estudo da marca do GPS indica para fundo escuro (letra branca, verde #57CA73,
   vermelho #FF373E), porque as duas marcas são da mesma família. Quem cuida da marca do Ifes Ads
   precisa aprovar essa versão, ou mandar a oficial. A frase "Oportunidades ao seu alcance." ficou
   fora: no fecho, quem diz o que o Ifes Ads faz é a locução.
7. **O texto do discurso é preliminar**, e o filme o cita em dois pontos: a assinatura *O caminho até
   a sua vaga* e o par *Ifes Ads aproxima / GPS organiza*. A frase sobre barreiras saiu na versão 6;
   a do propósito agora é do filme. Se o discurso mudar, mudam duas linhas
   (`roteiro/locucao-filme.json` e a cena `fecho`).
8. **A logo do GPS é uma proposta em avaliação.** O próprio estudo lista o que falta decidir antes
   do lançamento: o teste de leitura com cinco pessoas e, com a Comunicação do Ifes, o
   enquadramento do GPS e a assinatura institucional. Se o desenho mudar, troca-se o SVG em `marca/`
   e regera-se `marca.js` (`python3 tools/gerar-marca.py`); se a logo não for aprovada, a marca em letra é a das versões até a 3 (`marcaGPS`, em `cenas-filme-v3.js`).
9. **Marca do Ifes/Cefor**: em texto ("Cefor · Ifes"). O estudo propõe a assinatura do IF ao lado do
   GPS e do Ifes Ads; isso pede os arquivos oficiais e a escolha de qual assinatura. Uma projeção de
   teste: não foi feita.

## Roteiro

| Tempo | Fala | Na tela |
|---|---|---|
| 0:00 | — | a logo se desenha: o caminho, o ponto de chegada, a sigla · O caminho até a sua vaga. |
| 0:06 | Uma vaga pode mudar uma trajetória. | a frase, sozinha: *Uma vaga pode mudar uma trajetória.* |
| 0:10 | E cada seleção tem as suas regras. | a frase, sozinha: *Cada seleção tem as suas regras.* |
| 0:13 | No GPS cabem seleções muito diferentes: de estudantes, para cursos FIC e especializações; | entra a segunda linha, *No GPS cabem seleções muito diferentes.*; depois, *Modelos prontos* — os seis modelos que vêm com o GPS (o título e as etiquetas de cada um), apagados: acendem o de cursos FIC e os dois de especialização |
| 0:20 | de vagas remanescentes; de tutores; de bolsistas de pesquisa e extensão. | acendem o da chamada pública para vagas remanescentes, o do cadastro de reserva de tutores e o de bolsista |
| 0:25 | E você não começa do zero: parte de um modelo ou de um edital anterior. | *Modelos prontos* — os dois modelos, inteiros |
| 0:30 | Define os perfis, as vagas e as listas de concorrência: ampla, pessoas com deficiência, pretos, pardos e indígenas. | *Perfis, vagas e listas de concorrência* — as três listas (código, denominação e percentual); depois, o quadro de vagas: cada lista entra quando a fala a diz |
| 0:39 | Monta as etapas que o edital pedir, eliminatórias ou classificatórias, com peso e nota mínima. | *Etapas sob medida* — uma Etapa inteira; depois, três grupos dela: como é concluída (com a nota mínima), o caráter e o peso |
| 0:46 | Pontua por barema, item a item. | *Barema, item a item* — dois critérios do barema, um de cada vez |
| 0:49 | Prevê entrevistas. | *Entrevistas* — a Etapa de entrevista: a legenda e o nome |
| 0:52 | E a banca de heteroidentificação, só para quem concorre pela reserva. | *Heteroidentificação* — a Etapa (legenda, nome e Evento do Cronograma); depois, **recorte** da tela: "A quem a Etapa se aplica · Só as inscrições destas Modalidades · Pretos, Pardos e Indígenas (PPI)", com a frase em letra grande |
| 0:57 | Escolhe como classificar: critérios de desempate, regra de corte, cadastro de reserva. | *Desempate, corte e cadastro de reserva* — os critérios de desempate; depois, a regra de corte, inteira |
| 1:04 | Ou sorteio público, pela Loteria Federal, que qualquer pessoa confere. | **recorte** da tela: "Regras do sorteio" (fonte dos números: Loteria Federal; algoritmo que qualquer pessoa pode refazer), com a frase em letra grande |
| 1:10 | E testa tudo antes de publicar. | o mural das capacidades · *E tudo se testa antes de publicar.* · depois, *Prévia da classificação*: o cabeçalho da simulação e o que a regra daria |
| 1:14 | E o GPS confere as regras e aponta o que não fecha. | *O GPS confere antes de publicar* — "1 impedimento para submeter"; depois, o item que impede, na lista do que falta |
| 1:19 | Então o GPS escreve o edital, em linguagem simples. | *O Edital, escrito pelo GPS* — o documento se escreve, e a câmera acompanha a linha |
| 1:25 | Publicado, o edital não se altera. | as fases de abertura do Edital, no mapa da gestão ("Edital · Concluída · Publicado") · *Publicado, o edital não se altera.* |
| 1:30 | Qualquer mudança é uma retificação, pública e registrada. | *Retificação pública e registrada* — o aviso no alto da página pública; depois, a lista de documentos com a Retificação |
| 1:36 | É o que dá segurança, transparência e credibilidade, para quem organiza e para quem concorre. | as três palavras e, abaixo, *Para quem organiza e para quem concorre.* |
| 1:43 | E o edital chega a quem busca a vaga. | **1ª passagem** — a tela da comissão (o Edital publicado) e, ao lado, o celular de quem se candidata (a seleção aberta), ligadas por um fio |
| 1:46 | Para quem se candidata, o caminho precisa ser simples, rápido e claro. | o celular ganha o quadro · *Para quem se candidata, simples, rápido e claro.* |
| 1:52 | As seleções abertas ficam numa página pública. | *Seleções abertas, em página pública* — a página; depois, o cartão da seleção |
| 1:55 | Vagas, requisitos, documentos e prazos ficam à vista. | *Vagas, requisitos, documentos e prazos à vista* — a vaga inteira e o prazo; cada item acende quando a fala o diz |
| 2:00 | Um edital feito para ser compreendido. | *Edital em linguagem simples* — o sumário do Edital, que são as perguntas de quem vai se inscrever |
| 2:04 | Se restar dúvida, o assistente de IA responde com base no próprio edital e mostra a fonte. | *Assistente de IA* — o painel real, de pé: as perguntas sugeridas; depois a pergunta, a resposta e as fontes |
| 2:10 | Ele roda na infraestrutura de inteligência artificial do Cefor, no próprio Ifes. | *Na infraestrutura de IA do Cefor, no próprio Ifes.*, ao lado do painel |
| 2:15 | A inscrição leva poucos minutos, no computador ou no celular. | *Inscrição no computador ou no celular* — a página da seleção no computador e, ao lado, o celular: do acesso ao comprovante |
| 2:22 | A inscrição enviada chega à comissão. | **2ª passagem** — o celular com o comprovante fica; chega a tela da comissão com a lista de inscrições, e um fio liga o protocolo à linha dele |
| 2:25 | A configuração se faz uma vez. Depois, é conferir e confirmar. | a frase: *Configura uma vez. Depois, é conferir e confirmar.* |
| 2:31 | As inscrições abrem e fecham automaticamente, nos prazos do edital, e já chegam com os documentos. | *Inscrições nos prazos do edital* · automático — **recorte** do cartão público da seleção em três dias do calendário (13/11: "começam em 16/11"; 16/11: "abertas"; 28/11: "encerradas"); depois, *Chegam com os documentos*: a tabela se preenche |
| 2:38 | Na avaliação, cada documento enviado está a um clique. | *Mesa de avaliação* — a tela da avaliadora num quadro só: o diploma aberto à esquerda; à direita, a inscrição e os documentos apresentados, cada um com o seu "Abrir"; depois, a ficha do barema, inteira |
| 2:45 | O sistema calcula. | a frase |
| 2:47 | Quem decide é a comissão. | a frase |
| 2:50 | O GPS distribui as entrevistas: dia, hora e sala para cada pessoa. | *Distribuição das entrevistas* · automático — o que se configurou e o veredito ("cabem todas as 20 pessoas"); depois a grade se preenche, linha a linha |
| 2:57 | A banca de heteroidentificação registra pareceres independentes. | *Banca de heteroidentificação* — a avaliação: "os demais membros não veem o seu parecer" |
| 3:02 | Classificar leva dois cliques: a comissão confere e confirma. | *Classificar · 2 cliques* — o cursor clica o botão do marco e o da conferência; *Classificação por lista*: a ordem aparece, posição a posição |
| 3:09 | O GPS gera o documento oficial. Publicou, está no ar. | *Documento oficial do resultado* · automático — o documento se escreve; *Publicou, está no ar* — o alto da página pública |
| 3:15 | O recurso tem prazo, análise e decisão registrados. | *Recursos* — a peça, com o prazo; depois, a admissibilidade e a decisão |
| 3:20 | Convocar os titulares leva dois cliques, e o sistema mostra quem é o próximo da fila. | *Convocar os titulares · 2 cliques* — quem será convocado e o botão que confere; a página que confirma; *O sistema mostra quem é o próximo* |
| 3:26 | A qualquer momento, o GPS mostra onde a seleção está e o que fazer agora. | *Centro de Controle* — o mapa das fases, inteiro; depois, "O que fazer agora" |
| 3:32 | E reúne tudo em relatórios: de cada edital e de todas as seleções da unidade. | *Relatório do Edital* — o título e os principais números do Edital 900/2026; depois, *Relatório consolidado da unidade* — o conjunto ("Publicados em 2026 — 5 Editais") e a tabela por Edital |
| 3:37 | O GPS simplifica a operação. A comissão mantém o controle. | a frase, sobre o Centro de Controle |
| 3:44 | Quem se candidata acompanha cada passo. | **3ª passagem** — o Centro de Controle, com "Resultado e recursos" concluído, e o celular com o resultado publicado, ligados por um fio; depois o celular ganha o quadro · *Publicou, chegou.* |
| 3:50 | A cada publicação, sabe o que aconteceu e o que vem a seguir. | no celular, o acompanhamento: "O que fazer" · *Sabe o que aconteceu e o que vem a seguir.* · o espelho: a nota no celular e o total "na mesa da comissão" |
| 3:56 | Se precisa agir, a tela diz o quê. | no celular, a convocação: o prazo e "Seu próximo passo · Enviar 1 documento" · *Precisa agir? A tela diz o quê.* |
| 4:00 | Até a notícia mais esperada: a vaga. | no celular, "Vaga aceita" e "Onde você está" · *Até a notícia mais esperada: a vaga.* |
| 4:07 | O acesso à educação pública começa muito antes da sala de aula. | a frase |
| 4:13 | O Ifes Ads aproxima as pessoas das oportunidades. O GPS organiza o caminho até a vaga. | a marca do Ifes Ads se forma com a primeira frase; vai para a esquerda, e a do GPS se desenha à direita com a segunda — o caminho, o ponto de chegada, a sigla |
| 4:23 | GPS. Gestão de Processos Seletivos. | a marca do Ifes Ads sai e a do GPS cresce até o centro: é a assinatura · Gestão de Processos Seletivos |
| 4:28 | O caminho até a sua vaga. | a assinatura, sob a logo · Cefor · Ifes |

## Fidelidade

- **Toda interface é captura real** do código desta branch. Vêm de três fontes, todas fictícias:
  o certame do Edital 900/2026 (18 inscritos, do Edital aos aceites); dois Editais em elaboração
  criados a partir de modelos que vêm com o GPS (sorteio com reserva de vagas e heteroidentificação;
  bolsista por carta e entrevista); e dois cenários de treinamento (agenda de entrevistas e
  verificação da autodeclaração).
- **Nos cenários de treinamento, os nomes foram trocados** para o filme: o sistema os grava como
  "Alice Treinamento C20-01", de propósito, e aqui ganham sobrenomes comuns (`certame/cenarios.py`).
  A agenda foi montada pela própria interface (`tools/montar-agenda*.mjs`).
- **Heteroidentificação**: o filme mostra a banca com pareceres independentes. A verificação **por
  vídeo** não aparece — não está disponível em produção.
- **Sorteio**: o filme mostra a configuração (Loteria Federal como fonte, algoritmo que qualquer
  pessoa refaz), e não um sorteio realizado.
- **Ifes Ads**: a frase é de posicionamento, a do discurso. O filme não afirma integração técnica
  entre os dois sistemas — ela existe no código e está desligada em todo ambiente.
- **No mural**, "Grupos de prioridade" está implementado e aguarda confirmação da procuradoria.
- **A Retificação** mostrada é a do Edital de demonstração do `seed_demo` (outro Edital que não o
  900): é a página pública real de um Edital retificado.
- **Os relatórios** (versão 10): o do Edital é o do certame do filme, com o relógio em 07/01/2027; o
  consolidado é do banco de demonstração (`ps_gps_lancamento`), que tem cinco Editais publicados em
  2026 — o certame do filme tem um só. Dois deles são cenários de treinamento, e a tabela os mostra
  com esse nome. O relatório do Edital traz, fora do que o filme enquadra, a providência "inscrições
  aptas para formalização": a formalização continua fora do filme.
- **A mesa de avaliação** (versão 10) foi fotografada numa janela de 1440 × 580: é a mesma tela, e o
  visor do documento tem a altura da janela. Nada foi rearrumado.
- **Os modelos** (versão 10): a fala nomeia os tipos de seleção que os seis modelos do catálogo
  declaram na sua finalidade. "Profissionais e servidores" e "Outras seleções" são filtros da página
  sem modelo do GPS, e o filme não os diz.
- **As duas marcas no fecho** (versão 10): a do GPS é o vetor do estudo, desenhado pelo filme; a do
  Ifes Ads são os quadros do vídeo entregue, em negativo (ver *O que falta para exibir*). Aparecerem
  lado a lado é posicionamento, como a frase: o filme continua sem afirmar integração técnica.
- **Não aparecem**: renúncia à vaga, formalização, comunicados, suspensão, e qualquer frase de uso
  em produção.
- O documento do Edital que "se escreve" é a prévia que o GPS gera antes da publicação, e a página
  diz isso no topo. Do comprovante só aparece o alto: abaixo vêm CPF, e-mail e telefone fictícios.
- Resíduo visível, pequeno: `cand:demo-900-10` na tela do recurso.
- **O que é montagem, e não comportamento do sistema** (versão 8): o **cursor** que clica; o
  preenchimento **em sequência** da grade de entrevistas, da lista de inscrições e da ordem de
  classificação (a página real chega pronta — o filme descobre as linhas de uma captura só); o
  documento do resultado que "se escreve"; e a **data** ao alto do cartão da seleção. O sistema troca
  de página; não anima. Cada tela mostrada, antes e depois, é captura real.
- **As inscrições que abrem e fecham**: são três capturas da mesma página pública, do mesmo banco, com
  o relógio do servidor em 13/11, 16/11 e 28/11/2026 (`tools/momento.mjs f0antes`, `f0`, `f0fim`). Ninguém
  abriu nem fechou nada entre uma e outra.
- **A agenda**: o filme passa da configuração à grade distribuída. Entre as duas, na interface, há o
  gesto "Preencher automaticamente" (conferir e confirmar), que o filme não mostra; por isso o cursor
  **não** clica nessa passagem.
- **As passagens são montagem** (versão 9): o GPS não mostra a ninguém a tela da comissão e a de quem
  se candidata ao mesmo tempo. Cada tela é captura real; a moldura de computador e de celular, a faixa
  branca no alto do celular e o **fio** são do filme. O fio liga o que é o mesmo dos dois lados — o
  Edital e a seleção, o protocolo, o resultado —, e não afirma que um clique numa tela mude a outra.
- **Um cartão é um retângulo contíguo da captura**, ampliado: a caixa de um componente, com folga.
  Numa mesma tomada podem aparecer dois ou três cartões da **mesma página** que na tela real não são
  vizinhos (o caráter e o peso de uma Etapa; o aviso de retificação e a lista de documentos): o filme
  os aproxima, e não redesenha nenhum.
- **Um recorte é um retângulo contíguo da captura**, ampliado. Nada é redesenhado. No da
  heteroidentificação, o recorte termina antes da opção vizinha ("Pessoa com Deficiência (PcD)"), que
  está desmarcada na tela.
- **"Conferir e confirmar" é o padrão dos atos, e não o trabalho inteiro.** Avaliar documentos, entrevistar
  e julgar recurso continuam sendo trabalho da comissão, e o filme os mostra; a frase fala do que vem
  depois de configurado: classificar, publicar e convocar.
- **Os dois cliques de classificar** aparecem no marco "Classificação para a entrevista" (antes de
  classificado); a ordem que vem em seguida é a do marco final. São o mesmo certame.
- **A página pública de resultado** traz nome, protocolo e pontuação de cada pessoa, como o sistema
  publica. Todos fictícios.

## Como refazer

```bash
cd filme-de-lancamento/gps-2026-12
node tools/cues.mjs                                            # instantes de som e legendas
uv run --no-project --with numpy python tools/montar-musica.py     # a música, cortada e posta na linha do tempo
uv run --no-project --with numpy python tools/efeitos-filme.py     # os efeitos, cada um na sua entrada
uv run --no-project --with numpy --with pyloudnorm python tools/audio-filme.py   # a mixagem com a voz
node tools/render.mjs 30 1 6                                   # os MP4
node tools/auditar-camera.mjs                                  # a auditoria de enquadramento, com legendas
uv run --no-project --with pillow --with numpy python tools/tinta-na-borda.py out/auditoria-camera.json out/gps-filme-de-lancamento-legendado.mp4 /tmp/bordas
uv run --no-project --with numpy --with pillow --with scipy python -I tools/marca-ifes-ads.py   # só se o vídeo da marca do Ifes Ads mudar
uv run --no-project --with numpy python tools/voz-eleven.py    # só se a narração do ElevenLabs mudar: corta os blocos por fala
```

A música (`out/musica/trilha-1.mp3`) e os efeitos (`out/efeitos/bruto/`) não se regeram por comando:
foram gerados no ElevenLabs, e gerar de novo dá outro som e gasta créditos. Por isso os originais são a
única parte de `out/` que está no git (`.gitignore` da pasta): os blocos e as retomadas da narração,
com os tempos de cada palavra, os 57 arquivos de efeito e a peça da música. O que se corta e se monta
deles continua fora. Com `MUSICA=` e `EFEITOS=`
vazios, `audio-filme.py` volta à trilha e aos toques das versões até a 12. Se só o som mudar, não é
preciso renderizar: troca-se a faixa das cópias com `ffmpeg -i <cópia> -i out/mix-f.wav -map 0:v -map 1:a -c:v copy -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 256k`
(a cópia sem locução usa `out/trilha-f.wav`).

A narração do ElevenLabs fica em `out/voz-eleven/` (os blocos baixados, as falas cortadas e
`tempos.json`); depois de cortar, `tools/voz-retomadas.py --usar` (as nove falas refeitas na versão 12), `python3 tools/normalizar-voz.py out/voz-eleven/falas`, `tools/nivelar-voz.py out/voz-eleven/falas/n` (aproxima o volume das falas; a voz em uso é a de `n/nv/`) e copiar
`out/voz-eleven/falas/n/*.wav` para `out/voz-f/`.

`index.html` abre o filme no navegador com som (`python3 -m http.server 8765` nesta pasta).
`node tools/quadros.mjs <pasta> 12.5 60 ...` fotografa instantes soltos.

| Onde | O quê |
|---|---|
| `roteiro/locucao-filme.json` | o texto de cada fala |
| `roteiro-filme.js` | falas, tempos e legendas |
| `cenas-filme.js` | as cenas; a tabela `M`, no topo, é a linha do tempo inteira; `produto` monta as tomadas em cartões, `aparelho` e `fio`, as passagens |
| `marca.js`, `marca/` | a logo do GPS: o SVG recebido e as curvas que o filme desenha (`marcaGPS`, em `cenas-filme.js`); e a do Ifes Ads: o vídeo recebido e a grade de quadros (`marcaAds`) |
| `core.js`, `telas.js`, `main.js`, `film.css` | o motor |
| `capturas/` | as telas (3×) e `manifest.json`, com a caixa de cada elemento |
| `certame/` | os dados: `rodar.sh` (o certame), `mesa.py`, `modelos.py`, `cenarios.py`, `momento.py` |
| `tools/` | captura (`momento.mjs`, `montar-agenda*.mjs`, `hetero.mjs`, `previa.mjs`, `sorteio.mjs`), voz, som, render |

### Trocar a voz

```bash
python3 tools/usar-voz.py out/voz-kokoro/pm_alex/n     # ou pm_santa/n, ou a pasta de uma gravação
```

Copia as falas (um arquivo por `id` de `roteiro/locucao-filme.json`, mono, 48 kHz) para `out/voz-f/`, acerta as durações no
roteiro e avisa se alguma invade a seguinte. Depois, os três comandos acima. As vozes abertas se
regeram com `tools/voz-kokoro.py` e `tools/normalizar-voz.py`; o modelo fica em `out/modelos/kokoro/`.

### Mudar uma fala

Uma fala com mais de uma frase pode pedir pausa entre elas: em `roteiro/locucao-filme.json`, `partes`
(a lista das frases) e `pausa` (segundos) fazem o gerador gravar cada uma à parte; `velocidade`
desacelera uma fala só. `python3 tools/pausas-da-fala.py out/voz-f/<id>.wav` diz onde cada frase
começa, para a cena acender a tela no tempo certo.

Edite o texto em `roteiro/locucao-filme.json`, gere a voz de novo, rode `usar-voz.py` e ajuste o `t`
da fala em `roteiro-filme.js`. As tomadas presas a uma fala (`F.g15.t` e semelhantes) acompanham; as
demais seguem a tabela `M`.

### Refazer uma tela

Cada tela vem de um banco e de um relógio. Os do certame estão em [PROPOSTA.md](PROPOSTA.md), seção 8;
os desta versão:

| Telas | Banco | Como nasce |
|---|---|---|
| composição dos dois Editais derivados de modelos; prévia da classificação | `ps_gps_m_rascunho` | `certame/modelos.py`; `tools/momento.mjs rascunho2`; `tools/previa.mjs` |
| agenda de entrevistas; banca de heteroidentificação; Edital retificado | `ps_gps_lancamento` | `certame/cenarios.py C18 C20`; `tools/montar-agenda.mjs` e `-2.mjs`; `tools/hetero.mjs`; `tools/capturas.mjs` |
| assistente de IA na página do Edital; página pública das seleções | `ps_gps_m_f0` | `certame/.momento` com `ASSISTENTE_NA_PAGINA_DO_EDITAL=true`; `tools/assistente.mjs`; `tools/momento.mjs f0 p_vitrine` |
| o gesto de classificar as listas do marco e a conferência | `ps_gps_m_f3` (de `out/bancos/certame-f3.dump`) | relógio `2026-12-09T08:30`; `tools/momento.mjs f3` |
| os titulares por convocar e a página que confirma | `ps_gps_m_f8` (de `certame-f8.dump`) | relógio `2027-01-04T08:30`; `tools/momento.mjs f8` |
| o relatório do Edital | `ps_gps_certame` | relógio `2027-01-07T10:00`; `IDS=final node tools/momento.mjs rel` |
| o relatório consolidado da unidade | `ps_gps_lancamento` | `SISTEMA=http://localhost:8222 node tools/relatorio.mjs rel_consolidado_l 2026` |
| a mesa de avaliação, num quadro só | `ps_gps_m_mesa` | relógio `2026-12-02T14:00`; `IDS=mesa node tools/momento.mjs mesa2` (janela de 1440 × 580) |

Servidores: `filme-gps-certame` (porta 8223, lê `certame/.momento`) e `filme-gps` (8222), no
`.claude/launch.json`.

O filme saiu em Full HD a 30 fps. O motor aceita `node tools/render.mjs 60 2 6` para 4K a 60 fps;
esse render não foi feito nem testado.
