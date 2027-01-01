# Dados pessoais: o que a 266 guarda, para quê e até quando

Para a avaliação do encarregado de dados, **antes de ligar a coleta em produção**. Até a resposta, a chave `JORNADA_DE_INSCRICAO` fica desligada lá, e o GPS recusa subir com ela ligada sem a referência da resposta. **Nenhuma resposta existe ainda.**

## Em uma frase

Quem clica em "Inscrever-se" e para no caminho passa a deixar um registro de qual vaga queria e até onde chegou. Depois de trinta dias sem nenhum movimento dela, a limpeza diária retira desse registro o que o liga à conta ou ao e-mail.

## O que é novo

| O quê | Enquanto há ligação | Depois |
|---|---|---|
| A vaga | sim | sim |
| Quem é: o identificador da conta, ou o do pedido de código | sim | **não** |
| Quando clicou, informou o e-mail, confirmou o código, completou os dados e deu o último sinal | sim | **não** |
| Até que etapa chegou | sim | sim |
| Se já tinha conta e cadastro | sim | sim |
| Quanto tempo levou até abrir e até enviar | — | só de quem se inscreveu, sempre arredondado para cima: até enviar, de 1 em 1 minuto até 5, e depois de 5 em 5 minutos, 1 hora ou 1 dia; até abrir, nunca menos de 5 minutos |

Não se guarda nome, CPF, e-mail, aparelho, endereço de rede, página visitada nem de onde a pessoa veio. O identificador do pedido de código leva ao e-mail enquanto o pedido existir, que é um prazo da `235`: até 60 dias para quem nunca entrou.

**A informação que não existia** é a ligação entre uma pessoa e uma vaga em que ela **não** se inscreveu. Quem se inscreveu já está ligado à vaga pela própria inscrição, que não se apaga.

Quando o GPS falha ao gravar um passo, fica anotado só que falhou, em que Edital e quando, sem pessoa nem vaga.

## Para quê

Saber em que etapa as pessoas desistem, para simplificar a inscrição. É número somado por Edital: nenhuma tela mostra quem parou, e ninguém é procurado por isso.

## Até quando, com as exceções

**A regra:** trinta dias depois do **último movimento** da pessoa naquela vaga, na limpeza diária seguinte. Movimento é clicar, pedir código, entrar, completar os dados, abrir, enviar ou cancelar a inscrição. Quem volta antes disso recomeça a contagem.

**O que foge dela:**

| Caso | O que acontece |
|---|---|
| Abriu a inscrição e não enviou | a ligação fica **até o Edital parar de receber inscrições**, ainda que passem muito mais de trinta dias. Edital sem data de término, ou com inscrições suspensas, continua nesse caso |
| A limpeza diária não rodou | a ligação fica até ela rodar. O diagnóstico do ambiente acusa a rotina parada |
| Cópias de segurança | guardam a ligação pelo prazo delas. O manual de implantação propõe cerca de **um ano** de pontos de restauração |
| A chave desligada depois de usada | nada novo se grava, e o que já existe continua a perder a ligação no prazo |

## Por que 30 dias, e não 60

A ligação serve só para reconhecer que quem voltou é a mesma pessoa. Sem ela, quem começa no celular e termina no computador conta como uma desistência e uma conclusão.

| Prazo sem movimento | O que acontece |
|---|---|
| Nenhum | toda troca de aparelho vira desistência falsa |
| 14 dias | é quanto dura a sessão do navegador; quem volta na terceira semana conta em dobro |
| **30 dias** | **cobre um período de inscrições comum, do primeiro ao último dia** |
| 60 dias (a proposta da auditoria) | vinha do prazo do pedido de código, e não da necessidade. O desenho atual não depende mais dele |

**Depois do primeiro Edital, dá para reduzir com evidência**: o GPS passa a saber quanto tempo as pessoas levam para voltar. Não há dado hoje que sustente um número menor.

## O que fica não é anônimo em sentido absoluto

Retirada a ligação, o registro **deixa de apontar para alguém por si só**. Reconhecer uma pessoa ainda pode ser possível cruzando dados, sobretudo para quem tem acesso ao banco:

- **Quem se inscreveu, em vaga pequena.** A duração guardada pode ser comparada com as datas das inscrições. Revelaria a hora aproximada do clique e se a pessoa já tinha conta. O arredondamento reduz isso, e não elimina. Abaixo de cinco minutos ele é menor (`272`): o GPS precisa saber quantas inscrições terminam em 2 ou 3 minutos, que é onde está quem já tem cadastro. Para conter o efeito, o tempo até abrir o formulário continua de cinco em cinco.
- **Quem não se inscreveu, em vaga com um ou dois interessados.** Não há duração nem data, mas quem já souber que alguém tentou se inscrever ali pode deduzir até onde essa pessoa chegou.
- **Pelas cópias de segurança**, enquanto existirem.

## Quem lê

- No banco, só quem opera o servidor.
- Na tela, o Gestor da unidade e a presidência daquele Processo, **só somas**. No Edital com menos de cinco inscrições ativas, aparecem as jornadas que pararam em cada etapa e as inscrições ativas, que o relatório já mostrava. Tempos, cancelamentos e quem já tinha conta não aparecem, e nenhuma conta da página permite deduzir que houve cancelamento ([271](../271-jornada-com-poucas-inscricoes/research.md)).

## O texto para o aviso de privacidade

Proposta, a aprovar ou reescrever:

> Para melhorar a inscrição, registramos até que etapa cada pessoa chega. Depois de 30 dias sem nenhum movimento seu, retiramos desse registro o que o liga à sua conta ou ao seu e-mail. Se você abriu uma inscrição e ainda não a enviou, fazemos isso depois que as inscrições terminam. Nossas cópias de segurança guardam o registro por mais tempo.

## O que se pede ao encarregado

1. Confirmar a finalidade e a base legal.
2. Confirmar os 30 dias sem movimento e a exceção de quem abriu e não enviou, ou dizer outro prazo. Ele está num lugar só no código.
3. Dizer se o prazo das cópias de segurança é compatível.
4. Dizer se o aviso de privacidade do portal precisa do texto acima, e com que palavras.
5. Dizer se aceita a precisão de um minuto abaixo de cinco, ou se ela deve voltar a cinco.
6. Opinar sobre a regra do Edital com poucas inscrições, descrita em "Quem lê": se cinco basta também para quem parou no caminho, de quem nenhum documento publica o nome.

A resposta, quando vier, é citada em `JORNADA_DE_INSCRICAO_VALIDACAO` pelo número do processo ou do documento.
