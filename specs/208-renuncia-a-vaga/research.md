# Research: Renúncia à vaga pela área do candidato

As decisões técnicas, com a razão e a alternativa descartada. As decisões de negócio do usuário estão em
"Clarifications", na [spec](spec.md). Caminhos sem prefixo são de `backend/processo_seletivo/`.

## D-001 — Dois atos: a renúncia da pessoa e o registro da comissão

**Decisão**: a renúncia é um registro próprio (`RenunciaAVaga`), definitivo para a pessoa. O efeito na vaga nasce do
desfecho `DESISTENCIA_EXPRESSA`, que já existe e passa a citar a renúncia.

**Por quê**: o usuário pediu as duas coisas: que a pessoa não desfaça o ato e que a comissão preserve a análise e o
registro. A FR-273 da `019` já faz do desfecho um ato de quem conduz. O intervalo até o registro é a janela para tratar
uso indevido da conta sem ter movido vaga nenhuma.

**Descartado**: gravar o desfecho no clique da pessoa. Seria mais rápido, mas a vaga mudaria de mãos sem que ninguém da
comissão visse, e a ocupação passaria a ser mexida por um ator sem permissão de condução.

## D-002 — O alcance é do efeito, e não de várias linhas de efeito

**Decisão**: `EfeitoDeOcupacao` ganha a coluna `alcance`, `RECORTE` (padrão, o de hoje) ou `PERFIL`. A desistência
expressa grava o efeito dela com `PERFIL`. As outras listas do Perfil leem os efeitos de alcance `PERFIL` gravados nas
irmãs, como a reservada já lê hoje os efeitos da ampla.

**Por quê**: um fato, uma linha. O desfecho continua com um efeito só. As linhas antigas nascem com `RECORTE`, e por isso
a regra nova não reinterpreta ato antigo (D-005). A `ocupacao` continua sem saber o que é convocação: ela sabe que uma
exclusão alcança o Perfil.

**Descartado**: gravar um efeito por lista. Listas criadas ou ordenadas depois ficariam sem o efeito, e o histórico
mostraria N exclusões para um ato. Também descartado: a `ocupacao` perguntar à `convocacao` se houve renúncia, porque
inverteria a dependência que `tests/test_dependencia_da_ocupacao.py` guarda.

## D-003 — A desistência exclui em todas as listas, e a reservada continua como estava

**Decisão**: duas regras.

1. O efeito de alcance `PERFIL` conta como exclusão em **todas** as listas do Perfil, pela mesma conta de hoje: a pessoa fica
   na janela, excluída. Se ela ocupava vaga ali, a vaga fica faltando, e alguém precisa convocar. Se não ocupava, nada muda.
2. Na reservada, a conta de quem saiu dela por ocupar pela ampla **deixa de lado** os efeitos `PERFIL`. Quem desistiu da vaga
   da ampla continua fora da reservada, em vez de voltar a ela.

Na fila, quem tem efeito `PERFIL` em qualquer lista conta como encerrado em todas. É o que impede a pessoa antes
reclassificada numa lista de voltar ao fim da fila.

**Por quê**: o teste `test_a_desistencia_na_ampla_reapura_a_reservada_no_mesmo_ato` mostra o que acontece hoje: quem desiste da
ampla volta à reservada, ocupa a posição dela e empurra para fora quem já contava como ocupante. Com a regra 2, a reservada
não se move. Com a regra 1, ninguém sobe sem convocação, que é a promoção silenciosa que a `019` eliminou.

**Conferido em 22/12/2026** com as funções de `ocupacao/domain/apuracao.py`, em 57.702 situações sorteadas com duas listas, com
efeitos anteriores e desistência numa lista ou nas duas (21.469 casos): nenhuma outra pessoa entrou nem saiu, em lista nenhuma.
O ensaio não cobre empate, corte, eliminação na Etapa nem mais de uma reserva; a T003 os cobre.

**Descartado**, com o mesmo ensaio: tirar a pessoa da sequência antes da janela nas outras listas. A primeira redação desta
decisão fazia isso. Ela tirava a vaga de outra pessoa em 2.198 dos casos, e em 5.655 sem a exceção da ampla, porque quem subia
na ampla deixava a reservada sem ato nenhum.

## D-004 — A mudança mora na leitura dos efeitos

**Decisão**: `efeitos_do_recorte` (`ocupacao/application/efeitos.py`) passa a devolver os efeitos do recorte **e** os de alcance
`PERFIL` das outras listas e marcos do Perfil, na ordem do registro. `selectors.ocupantes_da_ampla` ignora os `PERFIL`, e é o
único lugar que o faz. A fila soma a `encerrados` quem tem efeito `PERFIL`.

**Por quê**: as contas de `apuracao.py` não mudam de assinatura. A emissão, a destinação, a declaração de vaga não preenchida
(`155`) e o contexto da convocação já leem por essa porta e passam a ver a desistência sem código próprio. Um leitor novo também
a verá.

**Atenção na implementação**: a prévia da classificação usa candidatos fictícios e não tem efeitos `PERFIL`; não muda.

## D-005 — O acervo não é relido

**Decisão**: a regra vale daqui em diante. Efeitos antigos ficam `RECORTE`. A conferência da convocação avisa quando a
pessoa tem desistência anterior à regra no mesmo Perfil (FR-11207). Um comando só de leitura,
`inventariar_desistencias`, lista esses casos na implantação.

**Por quê**: a Constituição proíbe reinterpretar ato pela regra vigente. O estudo de 07/11 já pedia regra de transição
explícita e recomendava "daqui em diante, mais o inventário".

## D-006 — As apurações das outras listas saem no mesmo ato, nos dois sentidos

**Decisão**: `_apuracoes_das_reservadas`, em `convocacao/application/desfechar.py`, passa a percorrer todas as outras listas do
marco, e não só as reservadas quando o ato é da ampla. As condições não mudam: só quando a única causa é o efeito, sem mover
vaga, em *savepoint*.

**A obsolescência não ganha consulta nem chave.** Os ids dos efeitos `PERFIL` lidos entram em `efeitosLidos`, como os do recorte,
e a porta do efeito em `_registros_posteriores` passa a filtrar pelo recorte **ou** pelo alcance `PERFIL`. Apuração anterior a
esta feature não leu nenhum, e nenhum existia: a leitura é a mesma.

**Mais de um marco**: o alcance é o Perfil, e por isso vale em todo marco dele que tenha apuração. A apuração no mesmo ato
percorre as listas do marco da convocação, como hoje. A de outro marco fica obsoleta, com a causa, e se emite na ocupação.

## D-007 — Um registro encerra todas as convocações da inscrição no Perfil

**Decisão**: o registro percorre as convocações vigentes da inscrição no Perfil. As em aberto e as que têm desfecho de
inclusão recebem, cada uma, o próprio `DESISTENCIA_EXPRESSA`, na mesma transação. Onde havia inclusão, o novo sucede o
anterior, com motivo derivado.

**Por quê**: hoje a mesma inscrição pode ter convocação em aberto em duas listas, porque a guarda de
`_em_aberto_da_pessoa` é por lista. Fechar só uma deixaria a outra pedindo resposta de quem renunciou. As constraints de
desfecho único por convocação continuam valendo sem mudança.

## D-008 — Com renúncia à espera, dois caminhos e nenhum terceiro

**Decisão**: enquanto a renúncia está à espera, `registrar` recusa outra espécie, e a correção (`120`), a convocação nova e
o lote a deixam de fora ou recusam. Os caminhos são registrar ou tornar sem efeito.

**Por quê**: a `156` admitia outro desfecho com uma ciência. Agora a renúncia é definitiva para a pessoa, e indeferi-la ou
dar por não atendida deixaria um ato formal sem resposta e perderia o alcance entre listas. Se a comissão discorda da
renúncia, precisa dizer por quê, e isso é torná-la sem efeito.

## D-009 — A fila da outra lista para, em vez de pular

**Decisão**: se a próxima pessoa de outra lista tem renúncia à espera, o gesto de convocar é recusado e aponta para o
registro. A fila não a pula.

**Por quê**: a renúncia não tem efeito na vaga antes do registro (FR-11232). Pular e depois tornar sem efeito deixaria
uma ordem furada, que convocação já feita não conserta. O custo é um clique que a comissão já deve.

## D-010 — Um mecanismo de confirmação para os dois atos

**Decisão**: extrair de `inscricoes/application/cancelamento.py` para `identidade/application/confirmacao.py`:
`principal_da_conta`, `pedir_codigo(conta, finalidade, alvo, origem)` e
`conferir(conta, finalidade, alvo, codigo, ciente)`, que devolve a falta ou o desafio consumido. O cancelamento passa a
chamá-los. A finalidade nova é `RENUNCIAR_A_VAGA`, com alvo na inscrição. O envio "a toda credencial da conta" também se
extrai, para `identidade/application/mensagem.py`.

**Por quê**: diretriz 6 do usuário. O código, os limites, a contagem de tentativas e a regra de que código errado é
resultado, e não exceção, têm de ser os mesmos. A prova é a suíte da `190` passar sem mudar (SC-5005).

**Descartado**: uma classe abstrata de "ato irreversível". Dois usos não pagam a abstração, e cada ato tem a sua admissão,
as suas travas e o seu registro.

## D-011 — A confirmação leva a assinatura do que foi mostrado

**Decisão**: a página das consequências calcula um resumo das convocações alcançadas, dos estados delas e da versão do
texto. A confirmação o envia de volta, e o comando o compara antes de ler o código.

**Por quê**: a pessoa confirma o que leu. Se surgiu convocação em outra lista, ela precisa ver antes. É a disciplina da
prévia da correção da convocação (`120`). Comparar antes do código não gasta tentativa (FR-11226).

## D-012 — O texto da declaração fica gravado

**Decisão**: a renúncia guarda o texto exato da declaração confirmada.

**Por quê**: é a prova do que a pessoa aceitou, e o texto da tela pode mudar depois. Também faz o comprovante sair sempre
igual (SC-5009).

## D-013 — As travas

**Decisão**: a renúncia toma, nesta ordem, o Processo compartilhado e a Inscrição exclusiva. **Não trava o Edital.** O
Requerimento da chamada, que hoje trava só o Processo, passa a travar também a Inscrição, na mesma ordem, e relê a renúncia. O registro e a decisão tomam o Processo exclusivo, pelo `comando_de_comissao`, e depois a Inscrição. A
unicidade da renúncia válida por inscrição é conferida sob a trava da Inscrição.

**Por quê**: Processo compartilhado contra exclusivo serializa pessoa e comissão. Duas ações da própria pessoa são as duas
compartilhadas no Processo, e é a Inscrição que as serializa. Travar Processo e Edital juntos já produziu deadlock no
Requerimento, contado no topo de `requerimentos/application/preencher.py`; a renúncia não precisa disso, porque grava a mesma
versão que leu. A unicidade depende da ausência de linha
em outra tabela, a da decisão, e não cabe em índice; é o mesmo caso da designação da `117`. Nenhuma tabela append-only
recebe `FOR UPDATE`, porque o papel de runtime não tem esse privilégio nelas (`tests/guardiao_de_travas.py`).

## D-014 — A passagem ao setor é lida dos registros que já existem

**Decisão**: passagem é a inscrição constar, como incluída, de uma `ExportacaoDeFormalizacao` (`117`) ou de uma
`GeracaoDeArquivo` (`031`). São duas perguntas, com respostas diferentes:

- **Fecha a oferta no portal** só a passagem **posterior ao aceite** vigente. O arquivo do resultado definitivo pode incluir
  classificados antes de qualquer convocação, e contar esse arquivo fecharia a oferta no instante do aceite.
- **Pede a ciência da comissão** qualquer passagem, porque os dados saíram do mesmo jeito.

**Por quê**: são os dois momentos em que dado da pessoa sai do GPS para quem faz a matrícula, e os dois já ficam gravados.
O GPS não sabe se a matrícula foi feita. O limite é hipótese a validar (PN-5 da spec), e por isso a leitura fica numa função
só: `formalizacao/application/saida_da_pessoa.py`, módulo novo. O `passagem.py` que já existe conta outra coisa, as situações
da `153`.

**Atenção na implementação**: `tests/test_matriculas_e_ponta.py` proíbe importar `matriculas`, mesmo dentro de função. A leitura
usa a relação reversa do Edital, `geracoes_de_matricula`, sem import. O campo `requerimentos` dela guarda o requerimento, e não
a inscrição. A `convocacao` importa a leitura dentro da função, porque a `formalizacao` já importa a `convocacao`.

## D-015 — Quem renunciou não sai em pacote nem arquivo novo, mesmo antes do registro

**Decisão**: a renúncia à espera tira a pessoa de pacote e arquivo novos (FR-11236), com a razão dita. Imediatamente antes de
gravar o registro da saída, as duas exportações travam as Inscrições incluídas (`FOR SHARE`, em ordem de identificador) e
conferem de novo renúncia e desistência. Se algo mudou, recusam, e a pessoa que exporta refaz a conferência.

**Por quê**: não é efeito na vaga, é minimização. Mandar ao setor documentos de quem renunciou a título definitivo seria
tratamento sem finalidade. Hoje nenhuma das duas exportações trava Processo nem Inscrição, e sem a conferência final a corrida
entre renunciar e exportar ficaria aberta.

As duas populações do arquivo de matrícula contam: a dos convocados já deixa de fora quem saiu, e a do **resultado definitivo**
não olha desfecho nenhum. Nela saem a desistência de alcance `PERFIL` e a renúncia válida, com a razão dita.

## D-016 — As duas mensagens saem na hora, e não pela fila dos avisos

**Decisão**: o recibo e o aviso de renúncia sem efeito saem depois do commit, no molde do aviso da `190`, com modelo de
texto e de HTML. Não usam a fila da `066` nem as chaves dela.

**Por quê**: são recibos do próprio ato, como o do cancelamento e o do envio. A fila existe para avisos em lote que alguém
decide mandar, e pode ser desligada: um recibo de ato definitivo não pode depender disso. O segundo aviso também precisa
sair na hora, porque o prazo da convocação volta a importar.

## D-017 — O comprovante descreve a renúncia, e nunca o andamento

**Decisão**: o comprovante sai de `inscricoes/infrastructure/comprovante_pdf.py`, com composição própria e os componentes
do comprovante do cancelamento, em PDF/A-2 nível U. Lê só colunas da renúncia e do conteúdo publicado que ela cita.
O código de verificação usa a chave dos outros comprovantes, com o prefixo `renuncia`.

**Por quê**: se dissesse "registrada" ou "sem efeito", o arquivo mudaria com o tempo, e a pessoa teria dois comprovantes
diferentes do mesmo ato. A situação atual é do portal.

## D-018 — Sem motivo e sem canal estruturado

**Decisão**: a pessoa não informa motivo (mantida a razão da `156`: minimização). A desistência recebida por outro meio
continua com fundamento em texto, com ajuda que pede como e quando a pessoa se manifestou, sem campos novos.

**Por quê**: o motivo não muda efeito nenhum. Campos de canal e data viram coluna quando alguém precisar filtrar por eles.

## D-019 — Idade pela inscrição, e ausência não barra

**Decisão**: a idade se calcula de `Inscricao.data_nascimento` na data local do ato. Sem a data, a oferta vale.

**Por quê**: é o dado congelado no envio (`180`). As inscrições anteriores a ela não o têm, e barrar todas trocaria um caso
raro por uma recusa sem razão que a tela saiba explicar.

## D-020 — O que a 7ª decisão da 156 supunha deixou de existir

**Decisão**: com renúncia válida, os envios param no portal e nos comandos.

**Por quê**: a 7ª decisão manteve os envios porque a pessoa podia cancelar o pedido e cumprir. Sem cancelamento, o envio
não tem para que servir, e guardaria dado pessoal novo de quem saiu. É consequência da decisão nova do usuário, marcada
para ele conferir na aprovação.

## D-021 — Reverter depois do registro fica fora, com o caminho anotado

**Decisão**: nenhum gesto desfaz renúncia registrada.

**Por quê**: a reversão tem dois casos. Para quem tinha aceite, o comando já admite suceder o desfecho. Para quem não
tinha, seria preciso emitir convocação nova na mesma chamada, com prazo novo, e conferir se alguém já foi convocado para a
vaga. É regra de negócio sem dono definido (PN-7 da spec). Se vier, o desenho natural é a correção por sucessão da `120`,
admitida sobre a chamada encerrada por renúncia.

## D-022 — Uma chave para a feature inteira, e a produção não a liga sozinha

**Decisão**: `RENUNCIA_A_VAGA` nasce ligada em `base.py` e desligada em `production.py`. Ligada em produção sem
`RENUNCIA_A_VAGA_VALIDACAO`, o sistema recusa subir. A chave governa o que se **grava** daqui em diante; a leitura não a consulta.

**Por quê**: o usuário pediu, na aprovação, a garantia de que nada chegue a Edital real antes das validações. O alcance entre
listas depende da PN-4, e por isso entra na mesma chave que o portal. Uma variável só poderia ser ligada por engano; a segunda
obriga a citar o documento das respostas. A leitura fica fora da chave pela razão da `194`: desligar uma chave que desfizesse ato
gravado seria revogá-lo sem ato.

**Descartado**: habilitar Edital a Edital, como o assistente (`170`). As perguntas são da instituição, e não de um Edital
(FR-11216).

## D-023 — A desistência que alcançou o Perfil não é sucedida

**Decisão**: `desfechar` recusa suceder uma desistência de alcance `PERFIL` por outro desfecho.

**Por quê**: o comando aceitava qualquer sucessão com motivo. Um aceite que sucedesse a desistência incluiria a pessoa numa
lista e a deixaria excluída nas outras. Nenhuma tela oferecia esse gesto, e a revisão do ato registrado é a PN-7. Isto corrige a
D-021, que dizia que o comando já o admitia para quem tinha aceite.

## D-024 — A desistência na frase da consequência, e recolhida no fim

**Decisão** (23/12/2026). Duas aparições, com papéis diferentes. A frase que diz o que acontece a quem não atende ganha a alternativa:
"Se não quiser a vaga, você pode desistir dela.". O bloco do fim passa a ser recolhido, com a ação em contorno vermelho.

**Por quê.** A oferta estava a 2.765 px do topo num celular, e quem não a via ficava em silêncio até o prazo vencer, com a vaga parada.
O usuário recusou um link em destaque no topo, porque competiria com atender à convocação. A frase da consequência é o ponto em que a
pessoa já está lendo o que acontece se não agir: a alternativa cabe ali sem bloco, sem cor e depois da ação principal.

**A forma do fim é a da spec do atendimento da convocação**, a de número 214, em trabalho noutra sessão: ela reorganiza a página
inteira e contratou o bloco recolhido "Não vou ocupar esta vaga". Adotá-la agora evita desenhar duas vezes. O contorno vermelho,
decidido depois dela, fica dentro do bloco: fechado, não compete com nada.

**Sem a consequência, em "O que fazer"**: a chamada sem documento não a diz, e o bloco recolhido seria o único caminho. **Com aceite em
outra lista, nada**: "a vaga" seria lida como a desta convocação, e a renúncia alcança a já aceita. O bloco do fim continua, e diz que a
pessoa já aceitou.

**Descartado**: link no alto da página; levar o link da frase ao bloco recolhido, que chegaria fechado em parte dos navegadores e
pediria mais dois cliques. As consequências não alteram nada, e a ação principal delas é voltar.

## D-025 — Uma composição só, com a gramática dos passos

**Decisão** (23/12/2026). `portal/_situacao_da_renuncia.html` é incluído pela página da renúncia e pela da convocação. Os dados vêm do
ato e da versão que ele cita, como os do comprovante. O andamento usa a lista de passos da mesma spec do atendimento, com os nomes dela
("Sua parte", "Com a comissão") e a mesma classe, `passos-da-convocacao`, para que ela a estenda em vez de criar outra.

**Por quê.** A tela dizia o ato da pessoa e o da comissão num parágrafo, e a convocação repetia o parágrafo noutro desenho. O e-mail e o
PDF já separavam os campos.

**Não é estado novo**: "à espera", "registrada" e "encerrada sem registro" são as situações da FR-11235, lidas dos mesmos registros.

## Riscos

| Risco | Tratamento |
|---|---|
| Mudar a conta da ocupação sem querer | Entrega própria, primeiro PR. Os testes de ocupação e convocação existentes têm de passar; só muda o que fixa a volta à reservada, com o porquê anotado |
| Quadro com reversão: o registro moveria vaga | Mantida a recusa atual: a apuração fica pendente, e o movimento é ato próprio |
| Mais consultas na condução | Renúncias lidas por conjunto, uma consulta por recorte; `SC-090` da `019` e os orçamentos existentes continuam valendo |
| Mais consultas no portal | Uma, e só na página da convocação; a lista de inscrições não muda |
| Conflito com a `156` em andamento | As emendas já estão nela; as tarefas da US5 e da US6 saíram |
