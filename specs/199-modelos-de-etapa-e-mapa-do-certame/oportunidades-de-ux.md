# Oportunidades de UI/UX do teste visual (199) — 21/12/2026

**Isto é registro, e não escopo.** Nenhum item abre requisito nem muda código nesta feature. Governança é
do usuário: cada item diz se é polimento ou se pede regra nova, e a decisão de fazer — e quando — é dele.

**O teste.** Foi feito em 21/12/2026 sobre o `fccf7605`, a 1280 px, como `ana.elaboradora`
(Elaborador), no Edital 76/2027 do banco de demonstração `ps_199`. O defeito dos efeitos escondidos na
pontuada de modelo apareceu nesse teste, mas não entra aqui: já foi corrigido no `d336daae`, com
guardião.

**Atualização de 21/12/2026.** A pedido do usuário, os sete itens de polimento foram implementados
na branch `claude/199-implementacao-modelos-e-mapa`, e cada um ganhou teste. Esta tabela diz onde
cada um ficou ([capturas 7 e 8](capturas/)). O **item 2** pedia regra nova: o usuário a aprovou no
mesmo dia, e ela virou a FR-10148 (linha 2 da tabela).

| # | Como ficou |
|---|---|
| 1 | No alto do mapa, a contagem do que impede ("11 impedimentos para submeter — ver o que falta"), com link para a lista. Cada Perfil vem num bloco recolhível, e só o primeiro abre: no 76/2027, o mapa caiu de 4.622 para 2.638 px |
| 2 | Advertência nova da composição, por decisão do usuário (FR-10148): "A Etapa «Prova didática» é classificatória, e nenhum marco a enumera". Nasce na validação, ao lado da Etapa sem Evento; o mapa a põe no ponto da Etapa, e "O que falta para submeter" a lista. Não impede, e cala sem marco nenhum e na Etapa restrita ([captura 9](capturas/09-mapa-classificatoria-fora-dos-marcos.jpg)) |
| 3 | Na Etapa restrita, "Classificatória" e "Peso" perdem a marca de sugestão, e o aviso do modelo ganha o grupo **Ajuste** ("Desmarque «Classificatória»", "Apague o Peso"), que some quando a pessoa ajusta. A regra que recusa continua a de antes |
| 4 | A caixa que o modelo deixa desmarcada não leva mais a marca de sugestão |
| 5 | Com "Sim" e a nota mínima vazia, o campo da nota ganha o contorno da decisão a confirmar, e o "Ir ao campo" leva a ele |
| 6 | O seletor do Evento da Etapa mostra o período inteiro e não repete o tipo: "Avaliação · 02/02/2027 08:00 a 04/02/2027 18:00 — Entrevista" |
| 7 | A passagem fica entre um ponto e o seguinte, com uma seta. A etiqueta continua em texto para leitor de tela |
| 8 | No passo Etapas, a decisão a confirmar fica só no aviso do cartão. A Revisão continua com todas |

| # | Oportunidade | Natureza |
|---|---|---|
| 1 | O mapa empurra "O que falta para submeter" para longe | polimento |
| 2 | O mapa não avisa a nota que não entra em classificação nenhuma | regra nova: **aprovada pelo usuário em 21/12** |
| 3 | A sugestão da Entrevista conflita com a restrição a Modalidades | polimento, ligado ao C-17 |
| 4 | A marca "sugestão" numa caixa desmarcada engana | polimento |
| 5 | "Elimina?" fica longe da nota mínima | polimento |
| 6 | O seletor de Evento não mostra o término | polimento |
| 7 | O mapa não tem setas entre os pontos | polimento |
| 8 | A mesma pendência aparece duas vezes no passo Etapas | polimento; avaliar com o item 1 |

## 1. O mapa empurra "O que falta para submeter" para longe

- **O que se viu.** O mapa vem antes de "O que falta para submeter" (FR-10126). Num Edital com dois
  Perfis, a lista do que impede a submissão fica a umas seis telas do alto da Revisão.
- **Evidência.** No 76/2027, com dois Perfis, o mapa mede 4.622 px, e "O que falta para submeter"
  começa por volta de y = 5.133.
- **O que a mudança pediria.** Pode ser um resumo no alto da Revisão ("N impedimentos — ver"), com
  link para a lista. Ou o mapa recolhido por Perfil, aberto só no primeiro. Nenhuma das duas muda o
  que a Revisão diz; muda só a ordem de leitura.
- **Natureza.** Polimento.

## 2. O mapa não avisa a nota que não entra em classificação nenhuma

- **O que se viu.** A nota de uma Etapa classificatória que nenhum marco enumera não entra em
  classificação nenhuma. O mapa mostra a sequência e a etiqueta "classificatória", mas não diz que
  aquela nota não vai a lugar nenhum. É justamente a pergunta a que ele responde: "do jeito que
  montei, o certame anda como imagino?".
- **Evidência.** No 76/2027, a Prova didática ("classificatória · peso 2"), a Verificação e a
  Entrevista vêm depois do único marco, "Classificação final", que não as enumera.
- **O que a mudança pediria.** Uma advertência nova, da composição ou do mapa: "a Etapa «X» é
  classificatória, e nenhum marco a enumera". O mapa só põe no ponto as advertências que já existem
  (D-009); para dizer isso, alguém precisa decidir que é advertência.
- **Natureza.** **Regra nova — decisão do usuário.** Se aprovada, entra pelo lugar de onde as
  advertências saem, e não pelo mapa.

## 3. A sugestão da Entrevista conflita com a restrição a Modalidades

- **O que se viu.** No modelo Entrevista, ao trocar para "Só as inscrições destas Modalidades", a
  "Classificatória" e o "Peso 1" que o modelo sugeriu viram impedimentos. O cartão só diz isso
  depois de gravar.
- **Evidência.** Mensagens da Revisão do 76/2027: a Etapa «…» "alcança só algumas Modalidades e não
  pode ser classificatória" e "… não pode ter peso". A conferência é a que já existe, código
  `alcance_em_papel_de_todos` em `editais/domain/validation.py`.
- **O que a mudança pediria.** Ao restringir, tirar a marca de sugestão dos dois campos e dizer na
  hora, no aviso do modelo, que a Etapa restrita não classifica. O script do cartão já recalcula o
  estado a cada mudança de alcance; o aviso ganharia um item.
- **Natureza.** Polimento, ligado ao C-17 (a tela acompanhar a configuração). A regra que recusa já
  existe; a mudança só a antecipa.

## 4. A marca "sugestão" numa caixa desmarcada engana

- **O que se viu.** Na heteroidentificação, a linha "☐ Classificatória SUGESTÃO" se lê como "o
  modelo sugere classificatória", quando a sugestão é "não".
- **Evidência.** O cartão do modelo de heteroidentificação, com "Classificatória" desmarcada e a
  marca ao lado ([captura 3](capturas/03-cartao-da-verificacao.jpg)).
- **O que a mudança pediria.** Não marcar como sugestão a caixa que o modelo deixa desmarcada. Ou
  dizer "sugestão: não".
- **Natureza.** Polimento.

## 5. "Elimina?" fica longe da nota mínima

- **O que se viu.** A pergunta "Elimina quem ficar abaixo da nota mínima?" fica na coluna Caráter. A
  nota mínima está do outro lado do cartão, dentro de "Como esta Etapa é concluída". Com a resposta
  "Sim", a nota mínima não ganha destaque, embora continue cobrada. O protótipo v3 a destacava.
- **Evidência.** O cartão da Entrevista de modelo ([captura 2](capturas/02-cartao-da-entrevista.jpg)).
- **O que a mudança pediria.** Destacar a nota mínima quando "Sim" está marcado, como o protótipo
  fazia, ou aproximar os dois campos no cartão de modelo.
- **Natureza.** Polimento.

## 6. O seletor de Evento não mostra o término

- **O que se viu.** Os Eventos de período, inclusive o que o "Novo Evento" acabou de criar, aparecem
  no seletor só com o início. Quem criou o período não confere o que criou. O rótulo também repete o
  tipo.
- **Evidência.** No 76/2027, "Avaliação · 02/02/2027 08:00 — Avaliação — Entrevista". O término, 04/02,
  foi gravado: conferido no banco. O rótulo sem término é anterior a esta feature; o "Novo Evento" o
  tornou mais visível.
- **O que a mudança pediria.** Mostrar o período inteiro no rótulo da opção, como os seletores das
  publicações próprias já fazem, e não repetir o tipo quando a descrição começa por ele.
- **Natureza.** Polimento.

## 7. O mapa não tem setas entre os pontos

- **O que se viu.** "Elimina", "move entre listas" e "corte" aparecem como etiqueta no pé de cada
  ponto, e não como passagem entre um ponto e o seguinte, como no protótipo v3.
- **Evidência.** As capturas do mapa ([4](capturas/04-mapa-marco-e-etapas.jpg),
  [5](capturas/05-mapa-verificacao-a-confirmar.jpg)), comparadas com a v3.
- **O que a mudança pediria.** Desenhar a passagem entre os pontos, na folha, mantendo o texto para
  leitor de tela.
- **Natureza.** Polimento.

## 8. A mesma pendência aparece duas vezes no passo Etapas

- **O que se viu.** As decisões a confirmar aparecem no alto do passo, como "Impede · Confirme, na
  Etapa…", e também no aviso do próprio cartão.
- **Evidência.** O passo Etapas do 76/2027, com a verificação pendente.
- **O que a mudança pediria.** Deixar a decisão só no aviso do cartão, que já tem o caminho até o
  campo, ou dobrar as do alto num resumo. "O que falta para submeter", na Revisão, continua com
  todas (FR-10143).
- **Natureza.** Polimento. Avaliar junto com o item 1, porque os dois tratam de onde a pendência se
  lê.
