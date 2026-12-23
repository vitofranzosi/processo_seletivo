# Curadoria do Guia do GPS

*Desde a [`203`](../specs/203-guia-do-gps/spec.md), 21/12/2026.* Este guia é para quem prepara os tutoriais
da página **Guia do GPS**. O arquivo é
[`backend/processo_seletivo/guia/tutoriais.toml`](../backend/processo_seletivo/guia/tutoriais.toml). Ele está
vazio até a primeira leva (o GUIA-2), e publicar um tutorial é editar esse arquivo e abrir um PR.

O Guia é irmão das Novidades ([`curadoria-das-novidades.md`](curadoria-das-novidades.md)), mas responde outra
pergunta. As Novidades dizem **o que mudou**. A Documentação do Sistema diz **como o GPS funciona**. O Guia
diz **como faço uma tarefa**, passo a passo.

## As três regras que não se negociam

**Nenhum tutorial de funcionalidade inexistente ou desligada em produção.** Se a tela ainda vai mudar,
porque uma onda do plano de evolução mexe nela, o tutorial espera.

**O rótulo é escrito como a tela o escreve, entre « ».** É ele que a pessoa procura na tela, e é ele que a
suíte confere.

**Nada de captura de tela.** Uma imagem envelhece calada, e nenhum teste a confere. Quem quer ver a tela de
verdade pratica no cenário de treinamento que o tutorial indica.

## Quem faz o quê

*Decisões do usuário em 21/12/2026 (`Q-GUIA-1` e `Q-GUIA-3` da 203).*

1. **Alguém da equipe redige** o passo a passo em texto livre, no modelo abaixo. Quem redige é quem faz a
   tarefa no dia a dia, e escreve na língua de quem opera, sem aprender o formato do arquivo.
2. **Quem desenvolve transcreve** o rascunho para o arquivo, roda os guardiões e abre o PR. A descrição do PR
   diz quem redigiu. O nome não vai para o arquivo.
3. **Quem redigiu lê o PR** e confere se a transcrição diz o que ela quis dizer.
4. **Outra pessoa da equipe**, que não redigiu, lê o tutorial pela diretriz deste guia antes do merge. Se as
   duas não concordarem sobre o tom, o usuário decide.

## O modelo do rascunho

Copie, preencha e mande para quem desenvolve. Texto livre: não precisa acertar o formato.

```text
Tarefa (com um verbo):        Convocar os classificados e conferir os documentos
Quando se faz:                Depois do resultado definitivo, quando o Edital tem vaga a preencher.
Quem faz:                     a presidência da comissão
O que precisa estar pronto:   o resultado definitivo publicado
Os passos (até dez):
  1. Em "Minhas atividades", abra ...
  2. ...
O que acontece depois:        os candidatos recebem o aviso; quem confere os documentos é ...
Como as pessoas pedem isso:   "chamar os aprovados", "convocar"
```

Escreva o nome do botão, da aba ou do campo **exatamente** como aparece na tela, e entre aspas. Quem
transcreve troca as aspas por « ».

## O caminho no repositório

1. **Transcrever.** Uma tabela `[[tutorial]]` e uma `[[tutorial.passo]]` por passo, na ordem em que as
   tarefas acontecem no certame. Os campos estão no comentário do topo do arquivo e no
   [contrato](../specs/203-guia-do-gps/contracts/catalogo-do-guia.md).
2. **Escolher o cenário de treinamento** em que a tarefa se pratica do primeiro ao último passo
   ([`doc/cenarios-de-treinamento/`](cenarios-de-treinamento/), C01 a C25). Os rótulos são os que a tela
   mostra **naquele cenário**.
3. **Rodar os guardiões**, de `backend/`:

   ```bash
   uv run pytest -q tests/guia/test_catalogo.py tests/guia/test_producao.py
   make test-pg DB_NAME=<o banco da sua worktree> PYTEST_ADDOPTS="tests/guia -q"
   ```

   Cada reprovação diz o tutorial, o passo e o que falta.
4. **Abrir o PR**, dizendo quem redigiu, e pedir as duas leituras.

## O que os guardiões provam, e o que não provam

Os guardiões montam o cenário do tutorial, entram como cada papel de cada passo e procuram cada rótulo no
**conteúdo** da tela — fora da barra, do título da página, do que está escondido e da própria linha do
Guia —, com as configurações no valor de produção. **Eles provam que a tela, o papel, o rótulo, o cenário e a
configuração citados existem, e que produção os tem.** Se alguém renomear um botão, o PR dessa mudança não
passa sem corrigir o tutorial.

**Eles não provam que a instrução ensina a tarefa certa**, na ordem certa, para a pessoa certa. Um tutorial
pode citar só rótulos que existem e ainda assim ensinar errado. Isso é a leitura da equipe (passos 3 e 4 de
*Quem faz o quê*). Também é a pergunta 4 da seção "Operação e ajuda" de toda spec que muda uma tela citada.

## Os casos que pedem cuidado

- **O rótulo muda com o estado** ("Publicar a agenda" vira "Agenda publicada"): cite o que a pessoa vê no
  momento do passo. Um rótulo que só aparece depois de um passo anterior executado vai como texto, sem « ».
- **O rótulo leva número ou nome** ("Convocar os 3 titulares"): marque só a parte fixa, «Convocar os». O
  arquivo recusa número dentro da marca.
- **A tarefa precisa de dois estados do certame:** são duas tarefas, e dois tutoriais.
- **O passo é ir pela barra** ("Na barra, abra Agenda"): a suíte procura o rótulo só no **conteúdo** da
  tela, e não na barra, de modo que «Agenda» marcado nesse passo reprova. Escreva o nome da seção da
  barra **sem** as « », e ponha a tela no passo: a página do Guia já mostra "Tela: Agenda" e o link
  "Abrir a tela" a quem a alcança. Se quiser conferir que se chegou, marque um rótulo **da tela de
  destino** ("Na barra, abra Agenda; a página abre em «Agenda da unidade»").
- **Uma rota desenha várias telas** (as seis etapas da composição são `interface:compor-etapa`): diga
  qual no passo, com `parametros = { etapa = "cronograma" }`. Sem isso, o link "Passo a passo" apareceria
  em todas, e a conferência não sabe montar o endereço. Parâmetro que a rota não tem, ou valor que ela
  recusa, reprova.
- **A tela pede um identificador** além do Edital e do Processo (a Etapa, a convocação): o guardião diz
  que ainda não sabe resolvê-lo. Resolva junto com o primeiro tutorial que precisar dele, em
  `backend/tests/guia/conferencia.py`.
- **O papel ainda não tem ator nos cenários:** acrescente a linha em `backend/tests/guia/atores.py`.
- **Tela citada sem bloco recolhido de ajuda:** o link "Passo a passo no Guia do GPS" não aparece nela, e
  tudo bem. Dar ajuda a uma tela é decisão da spec dela. Registre a lacuna aqui:

  *Lacunas registradas:* **Minhas atividades** não tem bloco de ajuda da tela (o "Onde encontro as
  outras operações?" responde uma pergunta própria, e não é a ajuda da tela), e por isso não mostra o
  link do Guia.

## O tom

Vale a diretriz das Novidades, com uma diferença. **Fora das « »**, use as palavras de quem opera, nunca as
do sistema ("marco", "recorte", "derivação" e as outras que a suíte recusa). **Dentro das « »**, use o
rótulo como a tela o escreve, mesmo que seja uma palavra do sistema, porque é ela que a pessoa vai procurar.

- O título nomeia a tarefa por um verbo de quem a pratica, em até 80 caracteres: "Convocar os classificados
  e conferir os documentos".
- O resumo diz quando a tarefa se faz, em uma ou duas frases, em até 300 caracteres.
- Cada passo é uma ação, em até 400 caracteres, e o tutorial tem no máximo dez passos.
- Até cinco palavras de busca, com o jeito como a equipe pede a tarefa ("mudar uma data" para uma
  Retificação).
- Nenhum nome de pessoa, nem o dos atores fictícios dos cenários: chame pelo papel ("a presidência").

## Lista da revisão

- [ ] A tarefa existe e está ligada em produção, e nenhuma onda do plano vai mudar a tela dela agora?
- [ ] Quem redigiu é da equipe, e a descrição do PR o diz?
- [ ] Quem redigiu leu a transcrição?
- [ ] Outra pessoa da equipe leu o tom pela diretriz?
- [ ] Os guardiões passam, inclusive a conferência no cenário (`make test-pg`)?
- [ ] Lido em voz alta para alguém da comissão, o passo a passo se entende de primeira?
- [ ] Seguindo só o tutorial, no cenário indicado, a tarefa se completa sem ajuda?
- [ ] Nenhuma captura, nenhum nome de pessoa, nenhuma palavra do sistema fora das « »?
