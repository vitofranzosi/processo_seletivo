# Research: Segurança do não atendimento e do aceite

O que foi lido e medido, e as decisões de desenho. As decisões do usuário estão na [spec](spec.md); as
daqui são de engenharia, e ele as confirma ou troca na aprovação.

## O que o sistema faz hoje, medido

Sondagem de 23/12/2026, sobre a `main` em `bf3e8c20`, contra PostgreSQL, num banco de teste próprio e com
um arquivo de teste descartável, já apagado. Uma convocação por caso, lida nove dias depois de um
vencimento de cinco.

| Caso | Entra no lote hoje? |
|---|---|
| Quatro documentos enviados, nenhum conferido | **sim** |
| Quatro documentos enviados e conformes | **sim** |
| Um enviado, três por enviar | **sim** |
| Quatro enviados, um devolvido como pendente | **sim** |
| Pendente já corrigido | **sim** |
| Nada enviado | sim |
| Nenhum documento e nenhum requerimento pedido | **sim** |
| Só requerimento, enviado | **sim** |
| Só requerimento, em rascunho | sim |
| Só requerimento, ausente | sim |
| Único documento aproveitado da inscrição | **sim** |

Em negrito, os oito que saem com esta spec. E sobre os desfechos:

| Ato | Resultado hoje |
|---|---|
| Aceite com requerimento ausente | **aceito** |
| Aceite com requerimento em rascunho | **aceito** |
| Aceite com requerimento enviado | aceito |
| Aceite sucedendo, com motivo, um não atendimento registrado no lote | aceito pelo domínio; nenhuma tela o oferece |

A última linha corrige uma palavra da tela e da auditoria: o não atendimento **não é irreversível no
domínio**. É irreversível para quem só tem a tela.

## O que o código já oferece

- `alcance.vencidas` é função pura e já exclui a renúncia por razão contada: a exclusão nova entra no
  mesmo lugar.
- `LeituraDocumental` já sabe `houve_apresentacao`, `pedidos` e o estado de cada item, e
  `leituras_por_chamada` lê o recorte inteiro em consultas de número fixo.
- `desfechos_cabiveis` já é a verificação única lida pela tela e pelo comando (`152`): o requerimento
  entra como mais um predicado.
- `vigente_de` já é a leitura da exportação de matrícula.
- `desfechar.py` já tem o padrão de marca conferida pelo comando (`131`, `208`) e o registro dela na
  trilha.
- A ordem de "Minhas atividades" desempata pela ordem de emissão das células: mudar a emissão basta.

## D-001 — A situação da resposta é derivada, e mora na convocação

**Decisão.** Um módulo de domínio puro, `convocacao/domain/resposta.py`, recebe a leitura documental, o
que se sabe do requerimento e a completude da lista, e devolve a situação. Um leitor em
`convocacao/application/resposta.py` monta os insumos do recorte inteiro em consultas de número fixo.
Nada é gravado, salvo o retrato na trilha do ato.

**Por quê.** É a leitura que já existe, com uma pergunta a mais. Coluna nova envelheceria a cada envio, e
o projeto deriva estado em vez de guardá-lo.

**Alternativas descartadas.** *Usar o estado documental da `115`.* Ele diz o que falta à comissão, e não o
que a pessoa fez: "com pendência" cobre quem corrigiu metade e quem nunca enviou. *Contar só documento.*
Ignoraria a convocação que só pede requerimento, que o usuário mandou verificar.

## D-002 — Dever algo e não ter enviado nada: as duas condições

**Decisão.** O lote exige as duas. Só "não enviou nada" alcançaria quem nada tinha a enviar; só "falta
algo" alcançaria a entrega parcial.

**Por quê na dúvida fica de fora.** O custo de deixar alguém fora do lote é um clique a mais da comissão.
O custo de pôr alguém dentro por engano é a vaga da pessoa. Por isso a lista incompleta e o documento
condicional não conferido não bastam para o lote.

**O aproveitado ainda não conferido.** Também fica fora: há trabalho da comissão pendente sobre aquela
pessoa, e foi esse o pedido do usuário. Conferido, ele deixa de segurá-la.

**O condicional.** "Exigido somente quando" depende de um fato que o sistema não confere; quem diz é a
comissão. Um condicional por enviar não prova dever descumprido, e deixa a pessoa *à espera da comissão*. A
conferência aceita os dois registros sem arquivo: *pendente*, que diz que a condição se aplica, ou *não se
aplica*, com motivo.

## D-003 — O lote trava as inscrições antes de recalcular

**Decisão.** Dentro do comando, sob a trava do Processo, o gesto trava as linhas das inscrições
alcançadas, em ordem de identificador, e só então relê as situações e confere a assinatura.

**Por quê.** A apresentação de documento trava **só a inscrição**, e não o Processo. Um envio iniciado um
segundo antes do vencimento pode ainda não ter gravado quando o lote lê: hoje isso não importa, porque o
lote não olha documento; com a regra nova, seria a brecha dela. O requerimento já trava as duas.

**A assinatura não muda de forma.** Ela já assina as identidades alcançadas. Quem envia algo sai do
alcance, a assinatura diverge, e o gesto recusa.

## D-004 — O aceite lê o requerimento pela função da exportação

**Decisão.** `inclusao_sem_requerimento(especie, exigido, enviado)` em `desfechos_cabiveis`, com código
próprio, depois da guarda dos documentos. `exigido` vem do momento declarado na versão que a chamada
citou; `enviado`, de `vigente_de(...).status`, que a exportação já usa. Vale para os dois momentos.

**Por que a versão da chamada.** É a regra da lista de documentos (`115`), e o momento do requerimento
não é retificável: as duas leituras dão o mesmo resultado, e a da chamada é a que o ato citou.

**Por que também no momento "na inscrição".** Ali a inscrição não é enviada sem o requerimento, e a regra
seria redundante, salvo por um caso legado: a atualização que, antes da `189`, criava um sucessor em
rascunho. A exportação o lê como "não enviado"; o aceite precisa ler igual, ou a FR-11531 seria falsa.

**Travas.** O desfecho já detém a do Processo em modo exclusivo, e o envio do requerimento a toma em modo
compartilhado: um espera o outro. Nenhuma trava nova.

## D-005 — O não atendimento só descreve quem não respondeu

**Decisão.** O não atendimento individual é recusado a quem enviou algo, a quem está à espera da comissão e
a quem já satisfez tudo. Não há ciência que dispense. A decisão sobre essas pessoas usa os desfechos que já
existem: aceite, ou indeferimento com o fundamento que diz se a **entrega** foi **incompleta** ou se a
**documentação** está **desconforme**.

**Por quê.** A proposta original era pedir ciência. O usuário a recusou na aprovação: havendo entrega, a
ciência não basta para caracterizar um não atendimento. E a recusa não tira caminho de ninguém: o
indeferimento exclui da ocupação exatamente como o não atendimento, aceita fundamento livre e cobre também
quem entregou no GPS e não cumpriu algo fora dele.

**Onde a declaração ficou.** Só onde o GPS não tem o que olhar: nada exigido pelo sistema, ou lista
incompleta. Aí o registro depende do que a comissão verificou fora, e a marca diz isso. Sem assinatura de
quadro: o quadro é "nada consta", e, se algo chegar, a releitura sob a trava recusa.

**Os três nomes não viram espécie de desfecho.** O vocabulário dos sete é o dos Editais (`019`), e espécie
nova seria migration e norma. A distinção mora no nome mostrado, no fundamento e na trilha.

## D-006 — O aceite não tem exceção

**Decisão.** Recusa, sem ciência que a dispense.

**Por quê.** Foi a decisão do usuário. E a exceção não teria utilidade: o aceito sem requerimento não
entra na planilha, e o aceite fecha o envio. O caminho para quem perdeu o prazo já existe — corrigir a
convocação, que reabre documentos e requerimento e preserva o que chegou.

**Limite conhecido.** A correção é recusada enquanto a apuração estiver obsoleta. A comissão emite a
apuração e corrige; nada novo.

## D-007 — Os casos anteriores: inventariar agora, reabrir só se houver caso

Quem foi aceito sem requerimento não tem saída na tela: o portal fechou o envio, a correção é recusada
para convocação decidida, e a planilha recusa a turma. Quatro caminhos foram estudados:

As alternativas, para o aceite sem requerimento:

| Caminho | Auditável? | Efeito na vaga | Custo | Avaliação |
|---|---|---|---|---|
| **A. Inventário** só de leitura | — | nenhum | um comando | **nesta entrega** |
| **B. Reabertura do requerimento**: ato append-only de quem conduz, com motivo, novo prazo e aviso à pessoa; o envio volta a ser aceito só para ela, e o aceite não muda | sim | nenhum | tabela, ato, tela, texto do portal | o melhor remédio, **se houver caso** |
| **C. Suceder o aceite** por outro desfecho e convocar de novo | sim | tira a pessoa da vaga e a devolve, com duas apurações e o risco de chamar o suplente no intervalo | nenhum código | só em emergência |
| **D. Dispensa nominal** na exportação | sim | nenhum | ato novo | descartado: a planilha exige os dados do requerimento, e a linha sairia vazia |

**Decisão.** Fazer o A. O B fica desenhado aqui e vira spec própria se o inventário, em homologação ou
antes da abertura de produção, achar caso que precise de solução. Não há produção, e construir uma
tabela append-only para zero casos contraria o Princípio V.

O inventário lista também os não atendimentos de quem havia enviado algo: é o mesmo cuidado com o outro
defeito, no mesmo comando.

## D-008 — A vencida fora do lote ganha providência própria

**Decisão.** "Decidir, uma a uma, N convocações vencidas", na natureza Convocação que já existe.

**Por quê.** Quem sai do lote cai em "conferir" ou em "prontas" só se tiver documento nesses estados. A
entrega parcial toda conferida, a pendência não corrigida e a convocação que nada pedia não estariam em
lista nenhuma. A soma da SC-5303 é o que prende isso.

**E "aguardando" para de contar vencida.** Hoje a espera soma "N aguardam documentos" de chamadas cujo
envio já fechou. É parte do L13 da auditoria; o resto dele (o portal que segue dizendo "Convocação
aberta") fica na Frente 2.

## D-009 — A conferência precede o vencimento no passo da chamada

**Decisão.** Em `passo_da_chamada`, chamada vencida com documento a conferir tem o passo de conferir, com
a data do vencimento na frase. O formulário do desfecho deixa de vir aberto nela, e continua disponível.

**Por quê.** A `143` pôs o vencimento antes dos documentos porque o desfecho é o que a Administração deve.
Continua sendo; mas, sem conferir, nem o aceite nem o indeferimento cabem, e o único desfecho que o
seletor aberto oferecia era o errado.

## D-010 — "Anexado" no rascunho inteiro, inclusive no botão

**Decisão.** O botão de cada arquivo passa de "Enviar" a "Anexar", e a falta, de "Ainda não enviado" a
"Ainda não anexado". O portal da convocação não muda.

**Por quê.** Trocar só o resumo deixaria a página dizendo "anexado" ao lado de um botão "Enviar", e o
clique em "Enviar" é o que convence a pessoa de que enviou. O texto "Enviando… não feche esta página",
durante a transferência, vira "Anexando…" pela mesma razão.

**O que não se promete.** A tela não diz que a comissão não vê o rascunho: a gestão vê a lista das
inscrições em preenchimento.
