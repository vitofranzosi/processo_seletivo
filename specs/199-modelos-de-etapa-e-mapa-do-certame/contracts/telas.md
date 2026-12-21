# Contrato das telas (199)

O que cada tela mostra e envia. Rótulos entre aspas são texto de tela; o vocabulário é o da v3
aprovada.

## 1. Passo Etapas — "Acrescentar Etapa"

- No lugar do botão de hoje, um `details.acrescentar-etapa` com o resumo **"Acrescentar Etapa"**.
  Aberto: o título "Começar de um modelo?", a frase "O modelo preenche o cartão com um ponto de
  partida, e tudo continua editável. Só o que elimina alguém ou o tira da reserva fica para você
  confirmar." e sete botões, um por linha — o nome em negrito e a descrição da *Tabela dos modelos*.
  "Em branco" por último.
- Cada botão: `hx-get` para `fragmento-etapa?modelo=<chave>` (vazio em "Em branco"), `hx-target`
  na lista, `hx-swap="beforeend"`; o `details` fecha depois da escolha.
- Somente leitura: o painel não aparece, como o botão de hoje.

## 2. Cartão da Etapa de modelo

Igual ao cartão de hoje, mais:

- **Aviso acima dos campos** (`.aviso-do-modelo`, `role="status"`), fora dos campos do cartão:
  - "Configuração do modelo «<nome>» aplicada. Os valores marcados como sugestão são um ponto de
    partida: mude o que não servir." — "Nada foi gravado." só antes da primeira gravação;
  - **Confirme** — "decide quem é eliminado ou perde a reserva; o modelo não responde por você:" e um
    item por decisão pendente, cada um com o link "Ir ao campo";
  - **Complete** — "o modelo não tem como saber:" e um item por campo a completar, com "Ir ao campo";
  - as ações "Escolher outro modelo" (abre o painel do item 1 para trocar este cartão) e "Começar em
    branco".
  - Sem pendência nem campo a completar, o aviso some.
- **Marcas de estado**: o campo *sugerido* leva a classe `sugerido-pelo-modelo` e, no rótulo, a marca
  em texto "sugestão"; o *a completar*, `a-completar-do-modelo` e "a completar"; a decisão *a
  confirmar*, `a-confirmar-do-modelo` e "a confirmar". A cor nunca é o único sinal (UX-1800).
- **Campos ocultos**: `etapa-N-modelo` (a chave) e, por decisão crítica, `etapa-N-contexto-<campo>`
  (R-005).
- **Na pontuada**, no lugar da caixa "Eliminatória": o grupo "Elimina quem ficar abaixo da nota
  mínima?", com "Sim — é eliminatória" (`SIM`) e "Não" (`NAO`), de nome `etapa-N-eliminaResposta`.
- **Os efeitos** nascem sem opção marcada quando pendentes.
- **Troca de modelo com campo mudado**: o botão "Escolher outro modelo" e o "Começar em branco"
  pedem, no próprio aviso, um segundo clique — "O que você digitou neste cartão se perde. Trocar
  mesmo assim?" — e não um `confirm()` nativo, que o painel do aplicativo suprime.

## 3. Evento do Cronograma da Etapa (todo cartão)

- O seletor ganha, por último, **"Novo Evento neste Cronograma"** (`novo`), e abaixo dele, só com
  essa opção marcada, "Início do novo Evento" (`etapa-N-evento-inicio`) e "Término (opcional)"
  (`etapa-N-evento-fim`), como nas publicações próprias.
- Recusa: ao lado do seletor, com o nome da Etapa; o digitado volta.

## 4. "Como preencher estes campos"

- Passo Etapas: entradas novas **Modelos de etapa**, **Caráter**, **Peso**, **A quem a Etapa se
  aplica** e **Efeito na reserva**; a de **Documento que comprova** diz que os documentos se
  cadastram no passo Inscrição, que vem depois.
- Passo Cronograma: o bloco novo, com **Evento**, **Período de inscrições**, **Evento sem término**,
  **Eventos criados pelas Etapas** e **Evento associado a uma Etapa**.

## 5. Revisão — "Como este Edital vai andar"

- Seção acima de "O que falta para submeter", só com o Edital antes da publicação.
- Uma frase: "Lido da configuração; nada é gravado aqui. Para simular números, use a Simulação do
  processo seletivo, no passo Classificação." (link para o passo).
- A legenda das seis publicações, com a marca e o nome de cada tipo.
- Por Perfil, um `section` com o título "Perfil <código> — <nome>" e o resumo das vagas; dentro, uma
  lista ordenada de pontos. Cada ponto:
  - título (`h4`) com a categoria ("Inscrição", "Etapa N", "Marco N", "Condução"), o nome e as datas;
  - o resumo da configuração em uma linha;
  - uma lista de definição com as três colunas: **Quem participa**, **Quem prossegue**, **O que o
    candidato vê**;
  - a passagem ("elimina", "move entre listas", "corte"), em texto;
  - as publicações do ponto, cada uma com a marca do tipo, o nome e quando acontece — a data do
    Evento, o prazo relativo do recurso do marco, ou "no ato, depois da publicação";
  - as decisões *a confirmar* da Etapa;
  - os avisos do ponto, cada um com o link para corrigir.
- A 375 px as três colunas empilham, sem rolagem horizontal (UX-1802).
