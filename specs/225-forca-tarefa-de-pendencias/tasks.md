# Controle da força-tarefa

Um só lugar: frente, situação, decisões tomadas por delegação e verificação. Quem edita é a coordenação.

| Frente | Onda | Situação |
|---|---|---|
| A — Operação | 1 | integrada; 6.470 testes da frente; scripts e nginx sem ensaio num servidor |
| B — Composição e Revisão | 1 | integrada; 14.413 testes da frente, e a Revisão e o cartão no navegador |
| C — Cronograma | 1 | integrada; 7.793 testes da frente, e a jornada a 1440 e 375 px |
| D — Retificação | 1 | integrada; 15.342 testes da frente, e a tela no navegador; o ciclo até publicar, pela API |
| E — Convocação | 1 | integrada; 6.989 testes da frente, telas no navegador e e-mail entregue a um servidor de teste |
| F — Portal | 1 | integrada; 12.875 testes da frente e cinco cenários no navegador a 375 e 1280 px |
| G — Telas da gestão | 1 | integrada; 9.126 testes da frente, alto contraste em cinco telas, Centro medido de novo |
| H — `179`, aviso ao avaliador | 2 | integrada; 37 casos novos, C20 no navegador e e-mail entregue de verdade |
| L — restos pequenos | 2 | integrada; 262 páginas medidas a 375 e 1280 px, nenhuma rola de lado |
| I — `123`, UX da Retificação | 2 | integrada; 8.548 testes da frente, e a jornada no navegador a 1440 e 375 px |
| J — `155`, destinação da vaga | 2 | retirada desta entrega; **concluída em 27/12**, em `claude/destinacao-da-vaga`, com o achado corrigido |
| K — cenário com Requerimento | 2 | integrada; C26, percorrido no portal, na gestão e no setor |

## Decisões tomadas por delegação

- **C**: a ordenação diz o resultado em texto visível, e não só ao leitor de tela.
- **C**: as sugestões de tipo do Evento são uma lista fixa em grafia de Edital; os modelos guardam códigos, que não servem de sugestão.
- **F**: a Etapa restrita e eliminatória continua como passo do candidato, mesmo sem ato que a leia: o Edital publicou o efeito da ausência.
- **F**: o período de recurso também aguarda, porque é o resultado preliminar que o abre.
- **F**: expirada a validade, o suplente deixa de ler promessa de chamada, que o GPS já recusa.
- **F**: a FR-12755 já se cumpria: a fonte embutida só tem as letras do cp1252, e nenhuma delas vira interrogação. O que falta é ampliar a fonte, e foi para as decisões.
- **A**: o alerta de 5xx não conta o 503, que é manutenção ou entrada indisponível.
- **A**: limite no nginx por IP de 20 páginas por segundo e 60 envios por minuto, folgado por causa dos polos atrás de um endereço só. Falta medir em homologação.
- **A**: a fonte do sorteio em falha vira ressalva no diagnóstico, e não e-mail.
- **A**: o roteiro de construção não constrói mais commit anterior a esta entrega; voltar atrás continua sendo reativar a release que está no servidor.
- **D**: a publicação das inscrições compara quem estava no ato e sob quais decisões, e não a situação do item, que muda por recurso e criaria um bloqueio novo.
- **D**: a sequência de convocação se corrige e se retira por Retificação, mas não nasce por ela; quem não a publicou continua transcrevendo.
- **D**: vaga já destinada fica na lista em que está; mudar a posição dela gera aviso.
- **B**: sob sorteio, a combinação de notas some sempre, com o valor preservado; o critério de desempate já declarado continua à vista, para ser retirado.
- **B**: o aviso da Etapa de que nada depende só aparece antes de publicar, e cala onde outro aviso já diz a causa.
- **B**: no acréscimo de critério pela Retificação, a lista continua com os fatos de todos os Perfis, porque o marco se escolhe no mesmo formulário.
- **G**: o corte só fica obsoleto por quem a ordem de agora leria; sem isso, quem outra eliminação deixa fora o obsoletaria para sempre.
- **G**: a comissão aceita o e-mail e grava o identificador interno, porque é ele que o acesso confere. Antes, digitar o e-mail incluía alguém que nunca entraria.
- **G**: encerrar Edital e Processo confirma em vermelho; convocar, publicar, cortar e classificar, na cor comum.
- **G**: "Precisa fazer outra coisa?" foi para a coluna em branco do Centro. A `198` deixava o lugar do cartão para o usuário decidir: a mudança está dita a ele, e se desfaz numa linha.
- **I**: das 42 tarefas da `123`, ficaram fora os Editais fictícios próprios e o teste de orçamento; o índice fixo por Perfil espera o uso da busca.
- **E**: a ciência do prazo mora na conferência do desfecho, junto da declaração da `211`, para não pedir duas marcas.
- **E**: o Requerimento pedido e não enviado conta como documento por enviar, como na `211`.
- **E**: o registro da renúncia não oferece o e-mail do resultado: a pessoa já recebeu o recibo.
- **E**: a T021 da `156` não se faz: a `134`, revista depois dela, proíbe o gerador de alterar a unidade.
- **H**: o destinatário do aviso é a inscrição **ou** o membro da comissão, por regra do banco; os leitores afetados ganharam teste de comportamento, e não uma guarda que os lista.
- **H**: quem foi incluído na comissão pelo e-mail antes de ter conta aparece como "sem e-mail": a Mesa também não abriria para essa pessoa.
- **H**: entrevista que já aconteceu não gera aviso.
- **L**: as pendências do design system (`175`) fecham assim: dois indicadores por linha no celular; as fichas, as larguras de coluna, a folha do piloto e a fotografia ficam como estão, porque nada mudaria para quem usa.
- **L**: dez das onze consultas a mais do detalhe do Edital têm origem conhecida, e são de funções entregues; só uma era repetição, e saiu. Sem cache novo.

## Verificação

- **Integração das sete primeiras frentes**, em 26/12: 29.530 testes passam e 3 falham, os três corrigidos. Dois eram contagem do diagnóstico; o terceiro era real: a página pública do resultado relia três vezes a mesma norma.
- **Revisão independente**, em 26/12, por quem não escreveu o código: sete defeitos reproduzidos e corrigidos, cada um com teste que falhava antes. Um era grave: com o Processo encerrado, o portal prometeria ao suplente uma chamada que o GPS recusa. As recusas de produção foram comparadas em 1.242 configurações, antes e depois, com o mesmo resultado.
- **A destinação da vaga saiu da entrega.** Três revisões independentes, cada uma com achado sério: com duas cotas, destinar uma mudava quem ocupa a outra; a correção mexia na reversão por saldo; e a trava seguinte paralisava o certame depois de um indeferimento comum. As duas primeiras estão corrigidas; a terceira tem a correção descrita abaixo. É código que decide quem ocupa vaga pública, e a coordenação preferiu não o entregar na pressa. A suíte passava em todas as rodadas: quem achou foi a revisão.
  - **O que falta na branch**, em `recusar_cota_alem_das_vagas`: parar o marco inteiro só com efetiva negativa ou quando o quadro da cota encolheu desde a apuração vigente; quando alguém volta à lista, recusar só a apuração daquela cota, com frase própria. Depois, nova revisão.
  - **Corrigido em 27/12**, em `claude/destinacao-da-vaga`: a trava ficou como descrita acima, com teste de cada
    caso. A destinação também passou a perguntar o prazo de toda Etapa que tirou alguém da lista, e a esperar
    a verificação da reserva, regras que entraram na `main` depois dela.
  - **O que já está provado nela**: 100 certames, por saldo e silentes, apuram os mesmos números que antes.
- **Suíte inteira sobre a versão da entrega**, em 26/12, contra PostgreSQL, com o navegador e o LDAP: 29.723 passam, 36 pulados, nenhuma falha. Lint limpo e nenhuma migration faltando.

## As três aprovadas em 26/12

| Spec | O que entrou | Revisão independente |
|---|---|---|
| `112` | quem lê o não publicado, numa porta só, antes de toda rota da gestão | duas rodadas: quatro achados, corrigidos; nenhum conteúdo vazou, e ninguém perdeu acesso ao publicado, em 15 perfis, mais avaliador e formalização |
| `212` | revisão do não atendimento registrado por engano | duas rodadas: quatro achados e duas pontas, corrigidos; 185 certames sem revisão idênticos aos de antes |
| `213` | lembrete automático e comprovante de recebimento | três rodadas: treze achados, corrigidos; matriz de comunicação e vencimento, hora a hora, sem buraco |

- Suíte inteira com as três: 30.020 passam e 2 falham, as duas de teste (um dublê vazio e uma lista literal), corrigidas e refeitas. Depois disso só mudaram os dois testes e documentos.
- As tabelas protegidas passam de 98 a **99**.
- **Na implantação**: o primeiro nome público de `DJANGO_ALLOWED_HOSTS` precisa ser o do portal, e quem estiver a até dois dias do vencimento recebe o lembrete na primeira execução.

## A versão 4 dos dois modelos de ingresso com reserva (decisão 17)

A verificação de PPI e PcD vem antes da análise documental, com o cronograma junto. Um certame simulado em cada modelo prova que o
indeferido e o ausente saem da reserva, ficam na ampla, e a vaga vai ao próximo; na versão 3, os dois ocupavam. O preço, todos os inscritos
da cota passarem pela verificação, está na limitação do modelo, no
[registro](../../doc/revisao-de-dominio-dos-modelos-de-referencia/verificacao-antes-da-analise.md) e na decisão 28.

## A verificação espera desde o começo (decisão 30)

- **FR-12767**: a Etapa restrita e eliminatória retém quem ela alcança desde o começo.
- **FR-12768**, achada ao testar a primeira: com cotista à espera, o Centro dava a análise por feita e oferecia "Apurar a ocupação"; no modelo
  por títulos, a apuração passava as duas vagas da PPI para a ampla, sem volta. Já acontecia com a verificação feita em parte.
- **Revisão independente**: a primeira forma servia aos dois modelos e falhava em outros Editais. Seis achados, corrigidos com teste em
  `test_espera_pela_verificacao.py`: a ordem que lê a Etapa seguinte saía sem os cotistas; a lista sem corte cedia a vaga; a espera só valia
  na Etapa vizinha; a recusa contava quem já tinha sido verificado ou eliminado; o Centro escondia a convocação em curso; e um Edital sem
  verificação mudava.
- **Segunda revisão**: quatro formas de Edital sem verificação antes de outra Etapa ficaram idênticas, consultas inclusive. Três achados,
  corrigidos: o sorteio com Etapa de habilitação ainda cedia a vaga; com dois marcos, quem ficou fora do corte travava a apuração; e a ordem
  que lê a Etapa seguinte saía pelo gesto do marco sem os cotistas.
- **Terceira**: com dois marcos e só o corte da ampla emitido, a correção acima reabria a perda da vaga; e a relação do sorteio ainda se
  congelava sem os cotistas. Corrigidos.
- **Liberada** pelo revisor na quarta passada. Suíte inteira sobre a versão final (`553abc722`): 30.046 passam, 36 pulados, nenhuma falha.
- **O que fica, e não perde vaga**: em casos raros o Centro oferece uma apuração que o comando recusa, dizendo o motivo (reversão por
  esgotamento com a lista vazia, reversão transcrita), ou espera a verificação de um suplente com a reserva já cheia.
- **Edital em andamento**: o cotista cujos documentos já tinham sido deferidos sem verificação continua na vaga, como antes. O resultado
  dado não se desfaz; a comissão precisa verificá-lo.

## Depois do merge

- Novidades: a regra da casa pede os PRs já na `main`. Assuntos: Retificação que não para a avaliação; busca de campo; cronograma em ordem; avisar quem avalia; Revisão que avisa a Etapa sem efeito; comissão pelo e-mail; cenário do Requerimento.
- `docs/visao-sistema`: trocar "branch da 225, antes do merge" pelo PR.
- Em homologação: ensaiar `implantacao/` e o nginx, medir o limite de requisições, e rodar `inventariar_arquivos`.
