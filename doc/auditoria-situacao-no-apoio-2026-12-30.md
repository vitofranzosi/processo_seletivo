# Apoio ao atendimento: o que foi entregue, e como ficou

30/12/2026. Fecha a especificação `247` e o que a antecedeu: a auditoria de 29/12, a proposta e as correções urgentes. Tudo foi medido no sistema em execução, com dados fictícios e correio falso.

## Em uma linha

Nas mesmas 50 ligações, o atendente resolve ou encaminha certo, só com o Apoio, **45 (90%)**. Eram 20 (40%) em 29/12, e nenhuma resposta saiu errada.

## O que mudou para quem atende

1. **Vê o que a pessoa vê.** O bloco "Sua situação" do portal aparece inteiro, com as mesmas palavras, sem nenhum link que funcione.
2. **Sabe de quem é a vez.** Cada inscrição tem uma etiqueta, e a primeira da lista é a que vence antes.
3. **Responde sem investigar.** Ao lado ficam os documentos, um por linha, com o que falta ou por que voltou; o local e o horário; e a quem encaminhar.
4. **Lê o que não pode dizer** no mesmo lugar em que a informação está, e não só no alto da página.
5. **Entende o que aconteceu.** A história mostra o que a instituição publicou, conferiu e decidiu. Nove pedidos de código viram uma linha, e a falha do sistema aparece primeiro.

![Uma pessoa com seis inscrições](auditoria-situacao-no-apoio-2026-12-30/capturas/marina.png)

![Convocada, com um documento devolvido](auditoria-situacao-no-apoio-2026-12-30/capturas/convocada-com-devolucao.png)

![Sem acesso ao e-mail, com prazo correndo](auditoria-situacao-no-apoio-2026-12-30/capturas/sem-acesso.png)

![Verificação e recurso](auditoria-situacao-no-apoio-2026-12-30/capturas/verificacao-e-recurso.png)

Há também a [renúncia](auditoria-situacao-no-apoio-2026-12-30/capturas/renuncia.png), a [falha do sistema](auditoria-situacao-no-apoio-2026-12-30/capturas/falha-do-sistema.png), a [convocação indeferida](auditoria-situacao-no-apoio-2026-12-30/capturas/indeferida.png) e a [tela de 375 px](auditoria-situacao-no-apoio-2026-12-30/capturas/marina-375.png).

## As 50 ligações

| Resultado | 29/12 | Protótipo | 30/12 |
|---|---|---|---|
| Resolvida | 18 | 36 | **38** |
| Encaminhada certo | 2 | 6 | **7** |
| Resolvida fora do Apoio | 9 | 2 | **2** |
| Em parte | 17 | 4 | **3** |
| Inconclusiva | 3 | 2 | **0** |
| Incorreta | 1 | 0 | **0** |

| Assunto | Ligações | 29/12 | Protótipo | 30/12 |
|---|---|---|---|---|
| Acesso e cadastro | 9 | 8 | 7 | 8 |
| Inscrição | 11 | 5 | 10 | 10 |
| Avaliação, classificação e recursos | 11 | 1 | 9 | 9 |
| Convocação e formalização | 14 | 4 | 14 | 14 |
| Comunicações, mudanças e terceiros | 5 | 2 | 2 | 4 |

**Como ler:**

- Os atendentes são agentes de IA, com instruções de quem nunca viu o GPS, e a nota é minha. O teste com pessoas é o próximo passo.
- Pelo placar deles, mais severo, são 34 resolvidas, 3 encaminhadas, 12 em parte e 1 não conseguida. A diferença é quase toda de respostas certas que mandam ler no portal o que não se diz por telefone.
- Foram duas rodadas no sistema real. A primeira achou defeitos que o protótipo não mostrava, e a tabela traz a segunda, depois das correções. Quatro acertos pequenos vieram depois dela e não foram medidos: o aviso de CPF incompleto, a contagem de pedidos repetidos na página do endereço, de quem se exige o documento condicional, e a regra de não dizer a modalidade a ninguém.

As três que ficaram em parte: quem não lembra e-mail nenhum e nunca enviou inscrição; qual de dois arquivos iguais, enviados no mesmo minuto, está valendo; e o nome da etapa de quem está em lista reservada, que a tela esconde de propósito.

A [matriz completa](auditoria-situacao-no-apoio-2026-12-30/matriz.md) tem as 50, e a pasta `ligacoes/`, as respostas.

## Desempenho

| Inscrições | 29/12 | 30/12, com a situação e a história | Tempo |
|---|---|---|---|
| 1 | 107 consultas | **86** | 0,07 s |
| 5 | 220 | **179** | 0,13 s |
| 12 | 511 | **394** | 0,29 s |
| 30 | 1.034 | **781** | 0,53 s |

A página faz mais e consulta menos, porque cada fato é lido uma vez por abertura. O mesmo vale para o "Acompanhar" do portal: em 170 inscrições, 6.332 consultas viraram 3.967. O tempo é de leitura, numa máquina de desenvolvimento.

A suíte reprova o custo por inscrição que crescer, com 1, 5, 12 e 30.

**Ainda é muito para trinta inscrições.** A maior repetição que sobrou são três consultas por resultado de etapa, para achar o prazo de recurso. Lê-las em lote mexe na conta que também decide se um recurso é aceito, e por isso ficou registrada como mudança própria.

## O portal do candidato

Saiu num PR à parte ([791](https://github.com/vitofranzosi/processo_seletivo/pull/791)), já na `main`:

- **Cores pelo significado.** "Indeferido na convocação" era verde, com sinal de visto. Agora verde é só o favorável; âmbar espera a pessoa; azul, a comissão; vermelho é a decisão contrária; cinza, o que terminou sem ser contra ela.
- **Sete ofertas que o sistema recusava** deixaram de aparecer. A mais grave: com as inscrições suspensas, a tela do cancelamento prometia nova inscrição, e o cancelamento não se desfaz.

![As cores do portal](auditoria-situacao-no-apoio-2026-12-30/capturas/portal-cores.png)

## Segurança e sigilo

- Nenhuma permissão, rota de escrita ou dado novo. Abrir a página continua registrando a consulta e não registra que a pessoa abriu a convocação.
- O bloco do portal não leva endereço nenhum, e a suíte confere isso em toda situação.
- Parecer, voto e deliberação não aparecem. O endereço da sala virtual e a nota no e-mail, também não.
- **O nome da lista reservada não aparece**, nem o do documento e o da etapa que só existem para quem está nela. Nas 174 inscrições da base, nenhum escapou.
- **O limite disso:** a página do Edital é pública e diz os nomes. Num Edital com uma lista reservada só, quem souber que a pessoa está em "lista reservada" sabe qual é. E a etapa reservada da pessoa se deduz do cronograma.

## O que a revisão achou, e foi corrigido

Uma revisão independente do código encontrou doze pontos, sete importantes. Os que mais pesariam:

- o nome do documento da lista reservada escapava nos Editais que o recortam por código, como os modelos do GPS;
- o recurso ainda no prazo aparecia como "encerrado" a quem já tinha recorrido;
- a data de uma etapa já vencida podia aparecer como o prazo da convocação.

## Regressões

As partes da suíte que a mudança toca rodaram localmente, sem falha: Apoio, portal, convocação, recursos, divulgação, avisos, identidade e os guardiões de folha e de vocabulário. A suíte inteira roda no CI de cada PR.

O texto do bloco é igual no portal e no Apoio nas 174 inscrições, fora os nomes trocados. O "Acompanhar" tem o mesmo HTML de antes em 170 inscrições, e as mesmas fotos, pixel a pixel, em 8 telas e dois tamanhos.

Duas frases do portal mudaram: o motivo da eliminação agora começa em maiúscula e termina com ponto.

## Decisões da instituição, antes da produção

A tela já se comporta do modo mais fechado enquanto elas não vêm.

1. **Como confirmar quem liga.** A tela mostra a proposta por nível de informação, e diz que é proposta.
2. **Se quem atende pode ler o nome da lista reservada.** Autorizado, é uma linha no código, e volta a resposta da ligação B05.
3. **Quem corrige nome e CPF depois do envio.** A tela encaminha à comissão do Edital.

## O que ficou registrado, sem mexer

- **Recurso com caso de CPF sem decisão:** o portal oferece, o sistema recusa enquanto a comissão não decide, e o prazo corre. Se deve parar é regra do certame.
- **"Renúncia à vaga confirmada"** se lê depressa como "vaga confirmada". Os dois atendentes que a leram tropeçaram. É o texto do portal, do comprovante e do recibo, e mudar pede os três juntos.
- **A frase da deliberação** da verificação é difícil no portal: "deliberou Não confirmada por não haver unanimidade Confirmada".
- **O recurso** é oferecido em até três frases quase iguais, uma por resultado. Juntar as de mesmo prazo ajudaria a pessoa e quem atende.

## Próximo passo

O [roteiro para duas pessoas do Cefor](roteiro-de-homologacao-do-apoio.md): dez ligações, 45 minutos, com a resposta certa ao lado e o critério para passar.
