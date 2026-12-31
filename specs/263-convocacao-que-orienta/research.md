# Research: A Convocação que orienta sem repetir

## D-001 — As ações saem do índice, e não de uma segunda conta

O índice da `143` já dizia, para cada linha, quantas pessoas, se há ato, de quem é e para onde leva. A tela passou a mostrar só as linhas com trabalho para quem abriu. Quatro ações o Centro cobrava e o índice não: a apuração para trás, a próxima faixa, o ato que a vaga pede na ocupação e o aviso que não saiu. Entram nas mesmas condições do andamento, e um teste compara as duas telas nos dois sentidos.

## D-002 — Cada pessoa é cobrada uma vez

A comparação achou uma divergência: a vencida com documento a conferir aparecia em "conferir" e em "decidir uma a uma". O Centro conta só a conferência, porque sem ela não há base para o desfecho (`211`). A tela usa a relação dele.

## D-003 — A causa só com prova

O usuário pediu "após desistência" quando houver desistência comprovada. O sistema não guarda qual saída abriu qual vaga. A frase aparece quando não resta outra explicação: toda vaga teve titular convocado, e toda convocação encerrada sem ocupar foi desistência. Na dúvida, a frase é a neutra.

## D-004 — Um nome por ato, em todas as telas

"Chamar a próxima da fila" e "Pedir a faixa seguinte" mudaram também no Centro, em Minhas atividades e no botão da Ocupação. Trocar só aqui daria dois nomes ao mesmo ato, o defeito que a decisão de 22/12/2026 corrigiu. "Suplente" depende da posição: quem uma decisão de recurso pôs à frente, ou quem outra lista já chamou, não é chamado assim.

## D-005 — "Conferir", "Abrir", "Rever" e "agora"

O verbo separa o que abre do que faz. "Conferir" já era a palavra do GPS para a página que não grava nada. Dos botões desta tela, três agem no clique: enviar as mensagens, registrar a publicação e enviar o aviso de pendência. Os três dizem "agora", e nenhum ganhou confirmação a mais.

## D-006 — O rótulo da espécie, só na gestão

"Para vaga que vagou" é o rótulo do modelo, e o portal e o Apoio também o mostram. As telas da gestão passam a dizer "Para vaga disponível", que é a palavra do fundamento que o candidato lê. Mudar o portal é outra decisão.

## D-007 — O grupo vazio some, sem frase no lugar

O protótipo listava numa linha os grupos sem ninguém, e o usuário a achou ruído. A soma dos grupos mostrados é a de pessoas convocadas, e a ausência não deixa dúvida.

## D-008 — O que a revisão do código mudou

A primeira versão passou nos testes e perdia informação em estados raros. A revisão achou, e foi corrigido com teste:

- **O aviso de pendência do dia seguinte.** O botão saía da linha do índice, que só conta quem nunca foi avisado. Sai agora do gesto, que alcança quem não foi avisado hoje.
- **A próxima faixa com a Etapa governada em aberto.** O Centro não a oferece ali, e a tela a dava como ação principal. A primeira correção contou quem ainda não tinha resultado, e a segunda revisão mostrou que isso travaria a faixa para sempre quando alguém sai por outra Etapa. A tela agora pergunta ao próprio andamento, só nesse estado.
- **A razão do que está parado.** Com o formulário no lugar da lista, ela não tinha onde aparecer.
- **"Ela está no prazo", depois de "Há suplente na fila".** Lia-se como se fosse a suplente.
- **O filtro por passo sem volta**, quando só um grupo tem gente.

A comparação com o Centro passou a incluir o nome de cada ação. Em dois casos o erro era do Centro, e foi corrigido lá: oferecer uma faixa que não traria ninguém, e mandar convocar titular com renúncia à espera de registro.
