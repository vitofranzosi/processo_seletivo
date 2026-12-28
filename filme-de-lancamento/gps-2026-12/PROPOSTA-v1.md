# Vídeo institucional de lançamento do GPS — proposta para aprovação

> **Superada pela revisão de 24/12** ([PROPOSTA.md](PROPOSTA.md)). Fica como registro da primeira
> direção. A demonstração que este texto descreve é hoje `out/gps-demonstracao-A.mp4` (e
> `-A-legendado.mp4`); para refazê-la, os comandos da seção 9 levam `D=a` na frente.

24/12/2026 · primeira entrega (item 9 do pedido). Nada do vídeo completo foi produzido: o que existe é
esta proposta e uma demonstração de 29 segundos. A produção antiga não foi tocada.

**Para ver primeiro:** `out/gps-demonstracao-legendado.mp4` (e `out/gps-demonstracao.mp4`, sem
legendas). Os dois ficam fora do git, como os MP4 do filme anterior.

---

## 1. Diagnóstico do que foi feito em outubro

Havia **duas** produções, feitas no mesmo dia (14/10/2026) por caminhos diferentes:

| | Filme A — "de lançamento" | Filme B — "de apresentação" |
|---|---|---|
| Onde está | `filme-de-lancamento/` (neste repositório) | `~/Projetos/processo-seletivo-video/` (fora do repositório) |
| Duração | 4min38 | 6min54 |
| Motor | compositor próprio em Python (skia → numpy → ffmpeg) | motor HTML quadro a quadro (Chromium headless → ffmpeg) |
| Locução | nenhuma, por decisão | guia, `say -v Luciana` |
| Trilha | Apple Loops do GarageBand | sintetizada (numpy) |
| O que sobrou | roteiro e fontes; **os MP4 e as capturas se perderam** com a worktree | **tudo**: seis MP4 (até 4K/60), 75 capturas, locução, trilha, ferramentas |

**O que continua válido**

- O método: telas reais, dados fictícios, câmera no detalhe, destaque medido no DOM (e não estimado),
  quadro como função pura do tempo, medição de legibilidade e de áudio.
- As regras de fidelidade (nada de matrícula "automática", "o sistema calcula, a comissão decide").
- As lições de 15/10: tela plana em repouso, texto que não cruza imagem, uma ideia por tela,
  linguagem simples na segunda metade.

**O que envelheceu**

- **O nome.** Os dois filmes assinam "Sistema de Processo Seletivo". O produto se chama GPS desde 16/10.
- **A tese.** Os dois gastam de 40 s a 1min10 no problema (ferramentas dispersas). Agora o discurso
  de abertura faz isso; repetir é perder um terço do vídeo.
- **As telas.** A gestão ganhou barra lateral, Centro de Controle e o desenho novo; quase toda
  captura da gestão é de uma interface que não existe mais.
- **A duração e o ritmo.** 4min38 e 6min54 contra os 3 minutos pedidos; o Filme B tem 23 cenas e
  vira inventário.
- **O que se prometia com ressalva.** O assistente de IA ocupava ~30 s; continua piloto interno e
  não abre ao candidato em produção. Os avisos por e-mail, que o filme dizia "desligados", estão
  ligados desde 15/11.
- **A voz.** A locução-guia é robótica; a trilha nunca foi ouvida por ninguém.

**O que reaproveito:** o motor HTML do Filme B (núcleo de animação, servidor de render, medição de
legibilidade) e o padrão de captura com inventário de caixas. Copiei para `gps-2026-12/`; os
originais ficaram como estavam. Do Filme A reaproveito só as decisões de linguagem.

![Folha de contato do Filme B](proposta/folha-do-filme-de-outubro.jpg)

## 2. O GPS de outubro e o de hoje

| | Em 18/10 (filmes) | Hoje (24/12) |
|---|---|---|
| Identidade | "Sistema de Processo Seletivo" | **GPS · Gestão de Processos Seletivos**, com página de entrada própria e a frase *"Do edital ao resultado, a seleção inteira num só lugar."* |
| Começar um Edital | do zero, ou de um Edital anterior | **seis modelos que vêm com o GPS**, biblioteca da instituição, importação por arquivo |
| Antes de publicar | revisão | **prévia da classificação, das cotas e do sorteio** com dados fictícios |
| Condução | Visão Geral | **Centro de Controle**, Minhas atividades, Agenda, "quem faz o quê" |
| Avaliação | mesa com documento | + **barema item a item**, **agenda de entrevistas**, banca da autodeclaração |
| Resultados | resultado do marco | + resultado próprio de cada Etapa, publicação das inscrições, **PDF/A** |
| Convocação | lista e Requerimento | **convocar e publicar num gesto**, envio e conferência de documentos, quadro do atendimento, **próximo passo do convocado**, recebimento presencial |
| Depois | exportação de matrículas | + entrega à formalização, encerramento, validade e prorrogação, relatórios |
| Durante | — | comunicados do Edital, suspensão e retomada das inscrições, Retificação guiada |
| Candidato | inscrição e acompanhamento | + confirmação por e-mail, cancelar a própria inscrição, situação com próximo passo |

**O que o vídeo não mostra, e por quê** (implementado não é o mesmo que disponível):

- Assistente de IA, na gestão ou na página do Edital — piloto; produção recusa a página pública.
- Verificação da autodeclaração por vídeo — produção recusa subir com a chave; falta norma.
- Renúncia à vaga — desligada em produção até as respostas institucionais.
- Peças visuais do Kit de divulgação, integração com o ifes-ads — desligadas.
- Guia do GPS — o catálogo está vazio.
- **Nenhuma frase de uso** ("já utilizado em…", "aprovado pelos usuários"): o sistema está em
  homologação. O vídeo apresenta o que o GPS faz, não o que já fez.

## 3. Conceito: o mesmo caminho, dois percursos

A marca já diz o que o produto faz: **orienta**. O GPS mostra, a cada momento, onde a seleção está
e qual é o próximo passo — e mostra isso a duas pessoas diferentes. Quem conduz vê o Centro de
Controle e "o que depende de você"; quem concorre vê a própria situação e o que fazer em seguida.
É o princípio que o sistema já enuncia: *cada ato praticado na gestão aparece no portal como
situação do candidato ou como publicação.*

O vídeo torna isso visível com um único recurso gráfico, **a rota**: duas linhas que saem do mesmo
ponto (o Edital), correm lado a lado pelos mesmos marcos — Inscrições, Avaliação, Resultado,
Convocação — e se reencontram no destino (a Vaga). Verde, quem conduz. Azul, quem busca a vaga.
A rota nasce na abertura, recolhe-se a uma faixa no topo e fica ali o filme inteiro, com um ponto
"você está aqui" que anda. Ela não é enfeite: é a extensão da linha de etapas que a própria página
de entrada do GPS já desenha.

**Estrutura: ida por quem conduz, volta por quem concorre.** Mantive os seus cinco blocos e os
tempos, com um ajuste: o bloco do candidato não é um capítulo novo, é **a mesma rota percorrida de
novo**, pela linha de baixo. Os marcos são os mesmos; a cada um, a tela do candidato entra ao lado
de uma miniatura do ato institucional que a causou. É isso que faz a plateia reconhecer "é a mesma
trajetória". Considerei alternar as duas perspectivas marco a marco e descartei: a 10 s por lado,
vira a sequência acelerada de telas que o pedido quer evitar.

O discurso apresenta o problema; o vídeo começa na promessa. Não há ato de "caos".

## 4. Roteiro da narração

298 palavras. Na cadência medida da locução-guia (~130 palavras por minuto), são ~2min18 de fala e
~42 s de respiro. Os tempos são alvo; fecham quando a voz final for gravada.

**Abertura — 0:00 a 0:17**
> Toda seleção é um caminho. De um lado, quem conduz: a unidade, a comissão. Do outro, quem busca
> uma vaga. O GPS acompanha os dois, do primeiro ao último passo.

**I. Planejar — 0:17 a 0:50** (quem conduz · Edital)
> O caminho começa antes do edital. A equipe parte de um modelo, e define os perfis, as vagas, as
> etapas e o cronograma. Antes de publicar, testa as regras e vê como a classificação vai se
> comportar. Depois, o próprio sistema escreve o edital, em linguagem simples. E o que foi
> publicado não se reescreve: o que mudar vira retificação.

**II. Conduzir — 0:50 a 1:48** (quem conduz · Inscrições → Convocação)
> Edital publicado, as inscrições chegam, com os documentos. A comissão avalia no próprio sistema:
> o documento ao lado, a pontuação item a item, a agenda das entrevistas. O sistema calcula. Quem
> decide é a comissão.
>
> A classificação segue as regras do edital. E, quando há sorteio, qualquer pessoa pode conferir.
> Cada resultado sai como documento oficial; cada recurso é recebido e respondido ali mesmo.
>
> Para convocar, um botão convoca e publica. Os documentos dos convocados são conferidos e seguem
> para a formalização. E a equipe sabe, a qualquer momento, onde a seleção está, e o que depende de
> cada um.

**III. O mesmo caminho, do outro lado — 1:48 a 2:36** (quem busca a vaga)
> Agora, o mesmo caminho, visto do outro lado. Helena encontra a seleção numa página pública:
> vagas, requisitos, prazos. Entra com o e-mail, sem senha, e faz a inscrição pelo celular.
>
> Dali em diante, não precisa procurar: cada ato da comissão chega até ela como uma situação, e um
> próximo passo. Resultado publicado. Se discordar, recorre pelo próprio sistema. Convocada, abre a
> página e sabe o que fazer: enviar os documentos, e acompanhar até a vaga.

**IV. Encerramento — 2:36 a 3:00**
> Dois percursos, um só caminho. Para a instituição, cada decisão registrada: quem tomou, quando, e
> com base em quê. Para quem concorre, clareza em cada passo.
>
> GPS. Gestão de Processos Seletivos. Do edital ao resultado, a seleção inteira num só lugar.

"Helena" é Helena Prado, candidata fictícia do certame de demonstração (seção 6).

## 5. Storyboard

Faixa da rota sempre no topo (150 px); telas no painel claro; legendas na base.
"Aqui" é o ponto "você está aqui" na rota.

| # | Tempo | O que se vê | Tela real | Som |
|---|---|---|---|---|
| 1 | 0:00–0:04 | Fundo verde profundo. Um ponto nasce; uma linha atravessa o quadro. *"Toda seleção é um caminho."* | — | cama harmônica; um sino por marco |
| 2 | 0:04–0:11 | A linha se abre em dois percursos; os marcos acendem entre eles. Rótulos: QUEM CONDUZ, QUEM BUSCA UMA VAGA | — | sopro na abertura; sinos subindo |
| 3 | 0:11–0:17 | A rota recolhe ao topo. **GPS** · Gestão de Processos Seletivos · Cefor · Ifes | — | grave suave na marca |
| 4 | 0:17–0:27 | Painel claro sobe. Aqui: Edital, linha verde. Biblioteca de modelos → composição; os passos acendem com a fala | Modelos de Edital; composição (Perfis) | pulso leve entra |
| 5 | 0:27–0:36 | A prévia: candidatos fictícios se ordenam, a linha de corte aparece | prévia da classificação | — |
| 6 | 0:36–0:44 | O formulário recua; a página do Edital se compõe ao lado. Resumo e sumário em perguntas | composição (Revisão); PDF do Edital | — |
| 7 | 0:44–0:50 | Três carimbos sobre o Edital — elaborado, homologado, publicado — com nome e hora. Na linha azul da rota, o marco Edital acende: a página pública existe | atos do Edital; página pública | sino na linha azul |
| 8 | 0:50–0:58 | Aqui: Inscrições. A lista de inscritos cresce; um documento se encaixa numa linha | inscrições recebidas | — |
| 9 | 0:58–1:14 | Aqui: Avaliação. A mesa com o documento aberto; câmera vai à ficha de pontuação; a soma aparece. Corte para a agenda de entrevistas. *"O sistema calcula. Quem decide é a comissão."* em tela cheia, 2 s | mesa da avaliação com barema; agenda da Etapa | respiro na frase |
| 10 | 1:14–1:24 | A ordem de classificação; ao lado, a página pública "Verificar este sorteio", três conferências acendem | classificação do marco; verificação pública do sorteio | — |
| 11 | 1:24–1:33 | Aqui: Resultado. O PDF oficial do resultado; um recurso entra pela direita e recebe a decisão | publicação do resultado; recurso recebido | sino na linha azul |
| 12 | 1:33–1:42 | Aqui: Convocação. O botão; a lista de convocados publicada; o quadro "quem enviou o quê"; pacote à formalização | convocação; quadro do atendimento; formalização | — |
| 13 | 1:42–1:48 | A câmera recua: o Centro de Controle do Edital, e "o que depende de você" | Centro de Controle; Minhas atividades | pausa |
| 14 | 1:48–1:52 | O ponto volta ao início da rota e **desce para a linha azul**. A faixa do topo inverte o destaque. *"Agora, o mesmo caminho, visto do outro lado."* | — | a harmonia abre; timbre mais quente |
| 15 | 1:52–2:03 | Celular ao centro; à esquerda, miniatura do ato "Publicado" (cena 7). Vitrine → Edital → código por e-mail → inscrição → comprovante | portal: vitrine, Edital, acesso, inscrição, comprovante (celular) | — |
| 16 | 2:03–2:11 | A rota desce ao centro do quadro: a cada marco, um cartão de situação de Helena, ligado por um fio ao ato da comissão acima | acompanhamento (situação) | um sino por situação |
| 17 | 2:11–2:21 | Resultado no celular; o formulário do recurso; a resposta chega | resultado público; recorrer; recurso | — |
| 18 | 2:21–2:36 | "Você foi convocada": a página diz o que fazer; documentos enviados, conferências marcadas uma a uma. O ponto chega à Vaga | convocação do candidato | acorde de chegada |
| 19 | 2:36–2:50 | As duas linhas se reencontram no destino. À esquerda, a trilha de um ato (quem, quando, norma); à direita, o cartão de Helena | trilha de auditoria; acompanhamento | — |
| 20 | 2:50–3:00 | **GPS** · Gestão de Processos Seletivos · a frase da marca · Cefor · Ifes. A rota inteira, acesa, por baixo | — | resolução e fade |

Regras de montagem: no máximo uma ideia e duas telas por cena; nenhuma tela inteira parada (a
câmera sempre vai a uma região legível); nenhum clique ou digitação encenados, só o estado antes e
depois; todo destaque vem de caixa medida na captura.

## 6. Telas reais e dados

**Certame principal:** o Edital 900/2026 do estudo de 07/11
(`doc/estudo-classificacao-demonstrativa-2026-11-07/reproducao/`) — um só certame, de ponta a ponta,
com 18 candidatos de nome verossímil (Helena Prado, Bruno Taveira…), cotas, quatro Etapas, recurso,
corte, convocação, conferência e segunda chamada, reproduzível fase a fase. É o que permite mostrar
**a mesma** seleção dos dois lados.

Ajustes necessários, numa cópia dentro de `gps-2026-12/` (o estudo fica intacto):

1. o Edital precisa declarar onde publica e como a pessoa atende (regra de 23/12), senão não publica;
2. tirar "DEMO" e "turma demonstrativa" dos títulos — o filme leva o aviso "dados fictícios" por conta própria;
3. trocar os PDFs dos candidatos por documentos fictícios que abram na mesa;
4. acrescentar o que o certame não tem: agenda de entrevistas e entrega à formalização.

**Complemento:** o sorteio vem de um segundo Edital (o do `seed_demo`, com nomes próprios). Os
cenários de treinamento servem de reserva, mas os nomes ("Bernardo Treinamento C11-02") não
aguentam close.

**Não verificado:** se a reprodução roda até o fim no código de hoje. É o primeiro risco da
produção e o primeiro passo depois da aprovação.

Banco: `ps_gps_lancamento`, novo, só deste filme (já criado e semeado para a demonstração). Servidor:
entrada `filme-gps` do `.claude/launch.json`, porta 8222. Os bancos dos filmes antigos (`ps_filme`,
`ps_video`) não foram tocados.

## 7. Identidade audiovisual

- **Cores:** as do sistema — verde `#15803d`, verde profundo `#0c3b24` (o da página de entrada),
  fundo `#f6f7f6`, tinta `#0f1a14`. Dois acentos luminosos só para o fundo escuro: verde `#4ade80`
  (quem conduz) e azul `#8ec5ff` (quem busca), este derivado do azul que o sistema já tem.
- **Tipografia:** Inter, a mesma do Kit de divulgação do GPS. Frases em caixa normal; caixa alta só
  em rótulos curtos.
- **Marca:** o quadrado verde com "GPS" da barra lateral, como assinatura fixa no canto. O GPS não
  tem logotipo desenhado; o vídeo não inventa um.
- **Movimento:** calmo. Entradas por máscara, câmera que desliza, nada de 3D sobre interface.
- **Legibilidade para projetor:** legenda a 40 px em 1080p e frases de tela a partir de 30 px. Os
  rótulos da faixa do topo são menores (~18 px) e ficam a conferir numa projeção de verdade. Antes
  do render final, medição automática do tempo mínimo de leitura de cada texto.
- **Voz:** uma só, em português do Brasil, tom de quem explica a um colega. Sem locução "de comercial".
- **Trilha:** discreta, em tom maior, de autoria própria (sintetizada; não depende de licença).
  Cede 6 dB sob a voz. Cada marco da rota tem uma nota, e as notas sobem ao longo do filme.

## 8. Estratégia técnica

| Etapa | Em outubro | Proposta | Por quê |
|---|---|---|---|
| Roteiro | texto no repositório | igual; falas, tempos e legendas saem de **um** arquivo | legenda e locução nunca divergem |
| Captura | Playwright, 2× | Playwright, **3×**, com inventário de caixas | margem para aproximar a câmera, inclusive em 4K |
| Animação | dois motores | **só o motor HTML** | texto e fontes como no sistema; já tem render 4K, medição de legibilidade e locução. O compositor em Python perdeu as capturas e não tinha voz |
| Composição | quadro a quadro, ffmpeg | igual | determinístico: o mesmo arquivo gera sempre o mesmo vídeo. A demonstração renderizou 870 quadros em 15 s |
| Voz | `say` (guia) | **decisão sua** (abaixo) | é o ponto fraco de outubro |
| Trilha | Apple Loops / síntese | síntese própria, ou faixa licenciada escolhida por você | sem dependência de licença |
| Legendas | não havia | SRT + VTT + versão queimada, do mesmo roteiro | pedido |
| Remotion e afins | recusado por você, duas vezes | **continua fora** | o motor próprio já entrega o que eles entregariam, sem dependência nem licença |

**Voz — o que encontrei.** Não achei comparação independente de vozes sintéticas em português do
Brasil; o que há são páginas de fornecedor. O consenso de mercado põe a ElevenLabs à frente em
naturalidade; entre os modelos abertos que rodam nesta máquina, o Kokoro tem voz em pt-BR e licença
livre. Nenhum dos dois está instalado ou contratado aqui, e **eu não ouço áudio**: não posso julgar
naturalidade. Três caminhos, do melhor para o mais simples:

1. **Locutor ou locutora do Ifes** (ou você). Para um lançamento institucional é o que soa certo.
   Eu entrego o roteiro com as marcações de tempo; o vídeo se ajusta à gravação.
2. **Voz sintética neural**, escolhida por você num teste cego de 20 s (o trecho da demonstração)
   com duas ou três candidatas. Precisa de conta sua no serviço ou da sua autorização para baixar o
   modelo aberto.
3. **Voz do macOS**, como na demonstração. Serve de guia, não de versão final.

**Limite que vale para tudo:** imagem eu confiro quadro a quadro; áudio eu só meço (volume,
equilíbrio entre voz e trilha). A escuta é sua.

## 9. A demonstração

`out/gps-demonstracao-legendado.mp4` — 29 s, 1920×1080, 30 fps. É o trecho 0:00–0:29 do roteiro:
a abertura inteira e o começo de "Planejar".

![Folha de contato da demonstração](proposta/folha-da-demonstracao.jpg)

O que ela prova: a rota e os dois percursos; a marca; a faixa fixa no topo; tela real com câmera e
destaque sincronizados com a fala; legenda; trilha com os sinos dos marcos.

O que ela **não** é: a voz é a guia do macOS (robótica, de propósito provisória); os dados são os do
`seed_demo`, com avisos amarelos na tela de Perfis que o certame final não terá; a trilha foi medida
(voz a −16,8 LUFS, trilha 11 LU abaixo), não ouvida.

Para refazer:

```bash
cd filme-de-lancamento/gps-2026-12
node tools/capturas.mjs                                   # com o servidor "filme-gps" no ar
node tools/cues.mjs                                       # instantes de som e legendas
uv run --no-project --with numpy python tools/audio.py    # trilha, efeitos e mixagem
node tools/render.mjs 30 1 6                              # os dois MP4
```

Pré-visualização com som: `python3 -m http.server 8765` nesta pasta e abrir `index.html`.

## 10. O que preciso que você decida

1. **Estrutura** — ida por quem conduz e volta por quem concorre (proposta), ou alternância marco a marco.
2. **Voz** — locutor(a), sintética neural ou outra. É a decisão que mais muda o resultado.
3. **Frase final** — a da marca, como está na entrada do sistema (*"Do edital ao resultado…"*), ou
   uma nova, já que o GPS hoje vai além do resultado (por exemplo, *"Do edital à vaga…"*). Mudar a
   frase da marca é decisão sua; no roteiro usei a existente.
4. **Formalização** — o roteiro diz que os documentos "seguem para a formalização". A documentação
   marca essa entrega como parcial. Mantenho, suavizo ou tiro?
5. **Marca do Ifes/Cefor** no encerramento — se quiser a oficial, preciso dos arquivos; senão, fica em texto.
6. **Trilha** — a sintetizada, se a escuta aprovar, ou uma faixa licenciada que você indique.
7. **Azul para o candidato** — ou outra cor.

## 11. Depois da aprovação

1. Certame de demonstração de ponta a ponta no banco do filme; capturas de todas as cenas.
2. Cenas 4 a 20, com a medição de legibilidade.
3. Voz final, mixagem, sua escuta.
4. Render: master 4K/60 e 1080p, com e sem legendas; SRT e VTT.
5. Roteiro final e documentação da produção nesta pasta.

---

Fontes da pesquisa de voz: [guia de locução por IA em português do Brasil](https://fluxnote.io/guides/ai-voice-over-portuguese-brazil),
[comparativo de APIs para português](https://dev.to/fredpsantos33/best-text-to-speech-apis-for-portuguese-in-2025-iteratools-vs-elevenlabs-vs-openai-tts-3e74),
[Kokoro em Apple Silicon](https://pypi.org/project/kokoro-mlx/),
[Kokoro, XTTS e Chatterbox comparados](https://localaimaster.com/blog/kokoro-vs-xtts-vs-chatterbox),
[modelos abertos de voz em 2026](https://www.scriptbyai.com/best-open-source-tts-models/).
