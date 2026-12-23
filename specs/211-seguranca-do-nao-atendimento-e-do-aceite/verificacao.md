# Verificação: Segurança do não atendimento e do aceite

Executada em 23/12/2026, na branch da implementação, contra PostgreSQL.

## O cenário da auditoria, repetido

O mesmo roteiro de carga da auditoria, num banco próprio: 100 convocados, cinco documentos e o Requerimento
de Matrícula, e o relógio um dia depois do vencimento. Na auditoria, duas convocações já tinham sido
decididas à mão antes do lote; aqui, nenhuma. Por isso são 99 vencidas, e não 97.

| O que se mediu | Antes (auditoria) | Agora |
|---|---|---|
| Pessoas que o lote alcança | 97 de 97 | **15 de 99**, as que nada enviaram |
| Pessoas com alguma entrega alcançadas | 83 | **0**; as 84 ficam para decisão individual |
| Primeira providência sobre as vencidas | não atendimento de 97 | conferir os documentos de 84 |
| Vagas liberadas pelo clique | 97 | 15; as outras 84 pessoas, e a que não foi comunicada, continuam ocupando |

Depois de conferir três pessoas, a soma das providências continuou 99, sem repetição: 81 a conferir, 1 pronta,
2 a decidir uma a uma e 15 sem envio.

Pela tela, na mesma base:

- entrega completa e requerimento enviado: *pronta para o desfecho*, e o aceite gravou;
- entrega parcial conferida: *entrega incompleta*; o não atendimento saiu do seletor, e o comando o recusou com
  toda marca; o indeferimento trouxe os três documentos e o requerimento, cada um com a razão;
- o candidato que entregou tudo deixou de ler que "o prazo terminou sem que ela fosse atendida";
- a seção do lote em 375 px não transborda.

Capturas: [o lote e as vencidas](capturas/01-lote-e-vencidas.png) ·
[o índice](capturas/02-indice-da-convocacao.png) · [entrega incompleta](capturas/03-entrega-incompleta.png) ·
[pronta](capturas/04-pronta-para-o-desfecho.png) · [Minhas atividades](capturas/05-minhas-atividades.png) ·
[o rascunho, antes e depois do prazo](capturas/06-rascunho-antes-e-depois-do-prazo.png).

**O que a verificação nas telas corrigiu:** o formulário do lote estava abaixo da lista das 84 pessoas que ele
não alcança; a numeração de dois dígitos saía cortada; e, em 375 px, a marca do rascunho ficava sozinha numa
linha.

## Os testes

Suíte inteira: ver o fim desta seção. Dos casos novos, três provam o que não se vê na tela:

- **RT-23**, um arquivo a meio caminho quando o lote é confirmado: o lote espera, relê e recusa. Retirada a
  trava, o teste falha com os dois atos gravados;
- **RT-34**, o requerimento sendo enviado durante o aceite: um espera o outro;
- **RT-44**, a leitura custa o mesmo com uma e com duas convocações, e no cenário dos 100 foram **7 consultas
  com 3 chamadas e 7 com 100**, e os orçamentos de consulta da tela e do
  andamento em escala continuam os mesmos.

Quatro testes antigos registravam aceite sem o Requerimento, em Edital que o exige. Eles usavam o aceite só
para fechar a chamada, e passaram a usar o indeferimento.

**Suíte inteira**, em 23/12/2026, depois da última mudança de código, contra PostgreSQL, em quatro fatias e com o
grupo `navegador`: 26 909 passaram, 34 pularam, 1 falha esperada que já existia, 4 falharam e 3 deram erro. Outras
duas suítes rodavam no mesmo cluster, com carga 33: as causas foram *out of shared memory* no PostgreSQL e três
tetos de tempo. **Repetidos sozinhos, os sete passaram**, junto dos arquivos deles (212 casos). O JavaScript passou
inteiro (325).

O `seed_demo` e os cenários de treinamento foram carregados num banco novo, e o inventário deu zero neles; o C19 não
carrega sem a chave dele, como antes.

**A análise de consistência e a convergência**, feitas depois da primeira versão, acharam a entrega em papel sem
requisito (FR-11517), quatro casos de regressão sem teste, uma divergência entre o data-model e o código, e quatro
acertos de texto. Estão nas tarefas T047 a T052. O aviso na tela: [captura](capturas/07-aviso-das-entregas-em-papel.png).

**A revisão de código do PR**, em 23/12/2026, achou três defeitos, corrigidos nas tarefas T053 a T055: o envio do
Requerimento que um rascunho legado sucedeu não contava como resposta; a chamada nova de quem o tinha enviado em
chamada anterior nascia "pronta"; e o inventário acusava o não atendimento correto de quem o enviou depois. Cada um
tem teste que reprova o código anterior (RT-67 a RT-69). Depois da correção rodaram os diretórios tocados, e não a
suíte inteira: 10 007 passaram, 1 pulou, nenhuma falha.

## Casos históricos (Q-1)

| Onde | Resultado |
|---|---|
| Banco de desenvolvimento desta máquina, em transação só de leitura | nenhuma convocação e nenhum desfecho: **nenhum caso** |
| Homologação | **não verificado**: não tenho acesso. O comando está pronto |

O banco de desenvolvimento está atrás das migrations, e o comando não roda nele; a contagem foi por consulta
direta. Nada foi gravado.

**A regularização, se houver caso.** Nenhum registro se altera em silêncio:

- *não atendimento de quem tinha respondido*: a [`212`](../212-revisao-do-nao-atendimento/spec.md);
- *aceite sem requerimento*: a reabertura do requerimento, caminho B da D-007 do
  [research](research.md). É ato novo, com motivo, prazo e autor, e o aceite não muda. Vira spec se o
  inventário achar caso.

## Limite conhecido: a entrega em papel

Achado por outra sessão em 23/12/2026 e conferido no arquivo do modelo `chamada-publica-por-sorteio/v1.json`:
11 documentos obrigatórios com o momento *na convocação*, e o texto do Edital manda "comparecer pessoalmente".
Quem entregar em papel fica sem envio no GPS e entra no lote, como entrava antes da `211`. E a comissão não
consegue conferir como conforme um documento sem arquivo, regra da `115`, de modo que o aceite também não cabe.
**A `211` não corrige este caso.** Nenhum outro modelo pede mais de um documento na convocação.

## O que falta, e é de pessoas

- SC-5306: cinco pessoas diante do rascunho.
- O inventário em homologação, e outra vez antes de abrir produção.
- Depois do merge: a Visão do Sistema e a nota das Novidades.
