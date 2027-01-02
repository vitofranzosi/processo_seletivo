# Feature Specification: Nada se perde em "Sua inscrição"

**Feature Branch**: `claude/275-nada-se-perde`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, sobre a auditoria de simplificação da inscrição (`doc/auditoria-simplificacao-da-inscricao-2027-01-01.md`).

> **Faixa de identificadores.** Abre em **FR-18000**, **SC-11000** e **UX-6500**.

## Por que esta feature existe

A auditoria reproduziu quatro perdas na tela em que a pessoa mais trabalha:

1. escolher dois arquivos e anexar um apagava o outro, sem aviso;
2. escolher e tocar em "Revisar inscrição" seguia sem anexar nada;
3. o telefone digitado sumia se a página recarregasse, na mesma tela que promete guardar;
4. depois de cada documento, quem usa teclado ou leitor de tela voltava ao começo da página.

E cada documento pedia um toque a mais, em "Anexar".

## User Scenarios

### US1 — Escolher o arquivo já anexa (P1)

1. **When** a pessoa escolhe um PDF, **Then** ele sobe na hora, com progresso, e o item passa a mostrar o nome, a data e "Substituir ou remover".
2. **Given** um arquivo subindo, **When** ela escolhe outro, **Then** os dois chegam.
3. **Given** arquivos subindo, **When** ela toca em "Revisar inscrição", **Then** a página espera e segue sozinha.
4. **Given** uma falha, **Then** o arquivo continua escolhido, com o motivo e "Tentar de novo".

### US2 — O que se responde fica guardado (P1)

1. **When** a pessoa sai do campo do telefone, ou vai a outro aplicativo, **Then** ele fica guardado, e a tela o diz.
2. Vale também para o grupo de prioridade e para onde a pessoa mora.

### Edge Cases

- **Sem JavaScript**: o botão "Anexar" continua na tela, e os campos se gravam ao avançar, como antes.
- **Sem internet**: o campo espera a conexão voltar, e a tela diz que ainda não guardou.
- **A página aparece antes dos scripts**, na conexão lenta: o arquivo escolhido e o campo respondido nesse intervalo são anexados e guardados quando eles chegam.
- **Foto no lugar de PDF**: a recusa aparece no item, com o passo a passo, e continua lá quando outro documento chega.
- **"Revisar" com algo por anexar**: a página fica, aponta qual e diz por quê. Um segundo toque segue sem ele: o documento pode ser facultativo.
- **Trocar a modalidade com arquivo subindo**: a página espera terminar antes de recarregar. Com um arquivo que falhou, pergunta antes de perdê-lo.
- **Remover e escolher outro em seguida, ou escolher duas vezes o mesmo documento**: fica o último.
- **A lista mudou noutra aba**: a resposta traz a lista inteira, e o documento novo aparece.
- **Fechar a página no meio**: o navegador pergunta. O que não chegou inteiro não conta como anexado.
- **Duas abas**: cada uma manda só o campo que mudou nela, e nenhuma desfaz a outra.
- **Campo pela metade, ou celular com um dígito a menos**: não se guarda, não apaga o que havia, e a tela diz o que falta.
- **Dois pedidos no ar**: o mais antigo, atrasado na rede, não vence o mais novo.
- **A conexão pendura, sem cair**: depois de um minuto sem sinal, a tela diz que falhou e oferece tentar de novo.
- **A janela de escolher aberta enquanto outro documento chega**: o arquivo escolhido nela também sobe.
- **Prazo encerrado com a tela aberta**: nada se guarda, e a tela diz por quê.
- **Retificação por reconhecer**: guardar um campo não a reconhece. Só avançar o faz.

## Requirements

- **FR-18000**: Com JavaScript, escolher o arquivo MUST anexá-lo, sem outro toque.
- **FR-18001**: Anexar, substituir ou remover um documento MUST NOT apagar o arquivo escolhido noutro.
- **FR-18002**: Arquivos escolhidos em sequência MUST ser todos anexados, e a contagem MUST terminar certa.
- **FR-18003**: "Revisar inscrição" e a troca de modalidade MUST esperar os arquivos que estão subindo, dizendo isso. Se algo não foi anexado, "Revisar" MUST ficar na página, apontar qual e dizer como seguir sem ele, e a troca de modalidade MUST perguntar antes de perder o arquivo.
- **FR-18004**: Sair da página com arquivo subindo MUST perguntar antes.
- **FR-18005**: Se o envio falhar, o arquivo MUST continuar escolhido, com o motivo e o caminho para tentar de novo.
- **FR-18006**: Sem JavaScript, o botão "Anexar" MUST continuar a funcionar.
- **FR-18007**: O telefone, o grupo de prioridade e onde a pessoa mora MUST ser guardados ao sair do campo e ao trocar de aplicativo, só com o campo que mudou.
- **FR-18008**: Guardar um campo MUST NOT gravar a modalidade, descartar documento, nem reconhecer Retificação, e MUST NOT registrar na trilha o que não mudou.
- **FR-18009**: O que está pela metade MUST NOT ser guardado, e MUST NOT apagar o que havia.
- **FR-18011**: Um pedido que chega atrasado MUST NOT substituir um mais novo, e MUST NOT descartar os outros campos que vieram com ele. Guardar MUST NOT escrever na sessão: "Sair" logo em seguida sai.
- **FR-18010**: A tela MUST dizer que guardou, ou por que não guardou. Nada MUST ser guardado no navegador.
- **UX-6500**: Depois de anexar, o foco MUST ficar no documento, e MUST NOT ser tirado de quem já foi a outro campo.
- **UX-6501**: A tela MUST avisar, antes da escolha, que o arquivo é anexado na hora.
  *(Emendada pela `288` em 01/01/2027, por decisão do usuário: o aviso saiu. A pessoa vê o arquivo anexado e pode trocá-lo ou removê-lo.)*

## Success Criteria

- **SC-11000**: As quatro perdas da auditoria deixam de acontecer, no navegador, inclusive com a conexão lenta.
- **SC-11001**: Cada documento pede um toque a menos.

## Fora do escopo

A foto do documento, que é estudo à parte. O envio de documentos da convocação, que continua com o botão. Os dados que alguns Editais pedem na revisão, congelados no envio: se a página recarregar ali, continuam a ser digitados de novo.
