# Auditoria: confirmar em conjunto as vagas de quem já foi conferido

30/12/2026, sobre a `main` em `b25155cf`. Só diagnóstico e protótipo: nenhuma linha do produto mudou, e nenhuma spec foi aberta.
Tudo foi medido em bancos de teste descartáveis, com pessoas fictícias. O print do relato tem nomes reais e não foi copiado para cá.

- Protótipo navegável: [prototipo.html](auditoria-desfecho-favoravel-em-lote-2026-12-30/prototipo.html)
- Roteiros da simulação: [roteiro/](auditoria-desfecho-favoravel-em-lote-2026-12-30/roteiro/)

## 1. Conclusão

**O operador tem razão.** Para quem está com tudo conferido, o desfecho não pede análise nova: pede que a autoridade confirme, uma vez por
pessoa, o que a conferência já apurou. São 6 cliques e um texto digitado por pessoa.

**O que impede o registro em conjunto é uma decisão nossa, e não uma norma.** A FR-881 da spec `050`, aprovada em 28/09, diz que o aceite
continua individual porque é *"decisão sobre uma pessoa"*. Ela é anterior à conferência documental (`115`, de 04/11) e à regra que recusa o
aceite sem ela (`115` e `211`). Quando foi escrita, o aceite era a única análise. Hoje a análise acontece antes, documento a documento.

**Recomendação:** um registro em conjunto do aceite, com página de conferência e confirmação explícita, para quem está pronto. É a mesma
estrutura do não atendimento em lote, que já existe. Sem tabela, sem migration e sem papel novo.

## 2. O que acontece hoje

A tela do relato foi reproduzida com cinco pessoas: [captura](auditoria-desfecho-favoravel-em-lote-2026-12-30/capturas/01-reproducao.png).

| Passo | Quem pode | O que resolve |
|---|---|---|
| Abrir e conferir cada documento | gestão, presidência ou membro alocado à conferência | se o documento atende ao Edital |
| Registrar o desfecho | só gestão ou presidência | a vaga; o que a pessoa lê; se ela segue à formalização |

Por pessoa, o segundo passo tem três páginas: [a pessoa](auditoria-desfecho-favoravel-em-lote-2026-12-30/capturas/03-pessoa.png),
[a conferência do texto](auditoria-desfecho-favoravel-em-lote-2026-12-30/capturas/04-conferencia.png) e o resultado. O operador escolhe
"Aceite" numa lista e escreve um fundamento do zero.

### O que ainda se decide depois de tudo conforme

1. **Que é a autoridade quem confirma.** O membro que confere pode não ter poder para registrar o desfecho.
2. **Se há algo fora do GPS**, como uma desistência por telefone.
3. **Quando.** Com o prazo correndo, o aceite encerra o que a pessoa ainda podia enviar ou corrigir.

Nada disso exige repetir a análise, e tudo isso exige um ato humano. Por isso o registro em conjunto, e não o automático.

### O GPS já faz isso em dois lugares

- **Consolidar resultados de uma Etapa (`013`)**: avaliações individuais viram Resultado num ato confirmado, inclusive os que eliminam. A
  palavra que o operador procurou, "consolidar", é a desta tela.
- **Não atendimento em lote (`050`, `211`, `216`)**: tira a vaga de várias pessoas num ato. Confirmar a vaga é menos grave e hoje é mais
  trabalhoso.

A Constituição pede, para ação em lote, alcance explícito antes da confirmação e autoria preservada. Não proíbe.

## 3. Esforço

Cliques contados na simulação. "Proposta" inclui abrir a página, confirmar e, quando há documento "não se aplica", marcar a ciência.

| Convocadas | Prontas (exemplo) | Hoje | Proposta | Tempo do registro no servidor |
|---:|---:|---:|---:|---:|
| 5 | 5 | 30 cliques e 5 textos | 2 cliques | 0,06 s |
| 50 | 31 | 186 cliques e 31 textos | 3 cliques | 0,5 s para 50 |
| 300 | 280 | 1.680 cliques e 280 textos | 3 cliques | 2,4 s para 300 |
| 1.000 | 930 | 5.580 cliques e 930 textos | 3 cliques | 8,9 s para 1.000 |

O limite de uma requisição em produção é 120 s. O tempo é da máquina local, com dois documentos por pessoa e sem e-mail. A página do lote que
já existe abre com 1.000 linhas em 0,6 s e 418 KB.

**Há um ganho no histórico.** Cada aceite individual emite uma apuração de vagas nova: 300 aceites deixam 300 apurações. O conjunto emite uma.

## 4. Matriz de elegibilidade

As linhas marcadas com ● foram executadas; as demais vêm da leitura do código. "Hoje" é o que o comando individual responde ao aceite.

| Situação | Hoje | No conjunto | Por quê |
|---|---|---|---|
| ● Obrigatórios conformes, Requerimento enviado | aceita | **entra** | nada falta |
| ● O mesmo, com o prazo em curso | aceita | **entra**, com aviso | é o caso do relato; ver D-1 |
| ● Obrigatório condicional dado como "não se aplica" | exige ciência | **entra**, com os motivos à vista e a ciência | ver D-2 |
| ● Facultativo não enviado | aceita | **entra** | não decide nada |
| ● Requerimento exigido e não enviado | recusa | fora | a pessoa ainda deve |
| ● Documento recebido, sem conferir | recusa | fora | falta a comissão |
| ● Documento pendente, ou reenviado sem conferir | recusa | fora | falta a pessoa ou a comissão |
| ● Obrigatório não enviado, ou condicional sem análise | recusa | fora | idem |
| ● Facultativo enviado sem conferir, ou pendente | aceita | fora | alguém deve olhar antes; o individual continua |
| ● Edital sem documento e sem Requerimento | aceita | fora | o GPS não tem prova nenhuma de que a pessoa atendeu |
| Entrega pessoal registrada como completa pela comissão | aceita | **entra** | a comissão viu os documentos |
| Entrega fora do portal, sem registro | aceita | fora | o GPS não viu nada |
| Lista de documentos incompleta por falha do registro | recusa | fora | não há como saber |
| ● Renúncia à espera de registro | recusa | fora | a pessoa respondeu outra coisa |
| ● Já tem desfecho | recusa | fora | substituir exige motivo |
| Aceite por outra lista do curso | recusa | fora | uma vaga por pessoa (`223`) |
| Vaga da lista já destinada à ampla | recusa | fora | decisão administrativa |
| Chamada para regularizar | outro desfecho | fora | muda também o Resultado da Etapa |
| Convocação reaberta pela comissão | aceita | fora | já é tratamento individual |
| Mais pessoas do que vagas no recorte | aceita | **ninguém entra** | escolher quem fica é decisão |
| Processo encerrado | recusa | fora | nenhum ato cabe |

A regra vale para qualquer modelo de Edital, porque lê o que foi pedido àquela pessoa, e não o tipo do Edital. O GPS já calcula quase tudo: é
o estado *pronta* (`convocacao/domain/resposta.py`). **Mas *pronta* não basta**: ela não olha outra lista, regularização, reabertura nem
excesso de pessoas.

## 5. O que a tela confunde

### Confirmado

| # | Problema | Causa |
|---|---|---|
| P-1 | **Requerimento de Matrícula em duas colunas iguais.** São duas exigências: um arquivo que a comissão cadastrou como documento, e o formulário preenchido no GPS | a coluna do formulário tem nome fixo, e nada distingue as duas (`quadro_da_convocacao.py`, `colunas`) |
| P-2 | **"Enviado: chegou, e ainda não foi conferido" é falso no formulário.** Ele nunca passa por conferência, e a tela parece dizer que falta algo | o mesmo sinal serve às duas colunas |
| P-3 | **Zero em "Decidir uma a uma", com cinco para decidir.** O grupo sai primeiro do prazo; pronta com prazo correndo fica em "Prazo em curso", com a frase "ainda podem enviar" | `convocacao/domain/atendimento.py`, `classificar` |
| P-4 | **"5 com trabalho da comissão" não diz qual trabalho.** Prontas e por conferir contam juntas | `TRABALHO_DA_COMISSAO` |
| P-5 | **A atividade promete uma tarefa e entrega cinco.** "Registrar o desfecho de 5 convocações prontas" abre uma lista sem nenhuma ação para as cinco | `andamento.py` e o quadro |
| P-6 | **Cinco filtros sem uso.** Entre as prontas, ninguém deve documento nem tem pendência | o quadro usa a mesma tabela em todo grupo |

**A ação durante o prazo está certa.** O aceite antecipado é permitido desde a origem; só o não atendimento espera o vencimento.

### Hipóteses, a verificar

- **H-1. O Edital do relato pede o Requerimento duas vezes sem precisar.** Os modelos do GPS trazem o Requerimento como arquivo a anexar, e a
  etapa Inscrição permite ligar também o formulário. Quem faz os dois pede a mesma coisa por dois caminhos. Não abri o Edital real.
  Pergunta ao operador: *o arquivo é outro papel, ou o mesmo Requerimento?*
- **H-2. O arquivo e o formulário podem divergir.** Com o prazo correndo, a pessoa pode atualizar o formulário mesmo depois de o arquivo
  ter sido conferido. A permissão foi confirmada na simulação; se já aconteceu, não sei.

## 6. Alternativas

| | O que é | Avaliação |
|---|---|---|
| A | Encurtar o individual, com aceite e fundamento já preenchidos | Ainda são centenas de confirmações, e contraria a decisão de não pré-escolher um ato irreversível |
| **B** | **Grupo "Prontas para confirmar" e uma página de conferência que lista todas, com caixa para retirar alguém** | **Recomendada** |
| C | Caixas de seleção na tabela, com "selecionar todas" entre páginas | Mais estado e mais código para o mesmo resultado: na B, a lista inteira já está na conferência |
| D | Aceite automático ao conferir o último documento | Quem confere pode não ter autoridade; o último "Conforme" viraria ato irreversível; apaga o autor |

### Como a B funciona

1. O quadro ganha o grupo **Prontas para confirmar**, o primeiro. Ele contém as mesmas pessoas que o registro alcança, seja qual for o prazo.
   Isso resolve P-3 a P-6 sem redesenhar o resto. ([captura](auditoria-desfecho-favoravel-em-lote-2026-12-30/capturas/proposta-quadro.png))
2. O botão abre a **conferência**: quem entra, quem fica de fora e por quê, o prazo, o que foi conferido e por quem, e o texto que cada pessoa
   lerá. Todas vêm marcadas. ([captura](auditoria-desfecho-favoravel-em-lote-2026-12-30/capturas/proposta-conferencia.png))
3. **O fundamento é derivado**, com complemento opcional. O e-mail continua opcional e desmarcado, como no individual.
4. Ao confirmar, o servidor relê tudo. Se algo mudou, **nada é gravado**, e a página diz o quê.
   ([captura](auditoria-desfecho-favoravel-em-lote-2026-12-30/capturas/proposta-recusa.png))
5. O registro individual continua igual, para tudo o que não é aceite de pronta.

Junto, dois rótulos: a coluna passa a **"Requerimento, formulário do GPS"**, com *"não passa por conferência"* (P-1, P-2).

## 7. Impactos e riscos

O laço do conjunto foi executado num roteiro descartável, com a mesma função que o individual usa.

| Tema | Resultado |
|---|---|
| Efeito | **Igual ao individual**: só mudam os identificadores e o instante. Provado |
| Mudança entre a página e o clique | outra pessoa tornou um documento pendente: recusado, **zero desfechos gravados**. Provado |
| Clique repetido | devolve o mesmo resultado, sem gravar de novo. Provado |
| Dois operadores | o segundo é recusado. Provado |
| Falha parcial | não existe: ou todos, ou ninguém. Provado |
| Autoria | um desfecho e uma linha de trilha por pessoa, com o autor; a correlação comum mostra que saíram do mesmo ato |
| Permissão | a mesma do individual; quem só confere continua sem registrar |
| Suplência e chamadas | nenhum convocado novo; uma apuração, com os aceites juntos |
| Portal, formalização, eventos ao ifes-ads | leem o desfecho, que é o mesmo |
| Trava | o Processo fica travado durante o registro, ~9 s com 1.000: outro ato da comissão espera |

**O risco principal é humano:** confirmar 280 sem ler. O que o reduz: só entra quem teve cada documento aberto e julgado por alguém; a página diz
quem conferiu; as exceções não entram. **O aceite não se desfaz**: um erro se corrige por outro desfecho, um a um, com motivo.

**Um limite que já existe e o conjunto expõe:** nada obriga alguém a ler o formulário do Requerimento antes do aceite. A proposta diz isso na
página, e não cria conferência nova.

## 8. Implementação, se aprovada

Uma spec curta e um PR. Muda: a regra de quem entra, com o grupo; o comando do conjunto, ao lado do que já existe; uma página; os dois
rótulos; e o destino da atividade. A parte grande são os testes.

Regras escritas a rever: FR-881 da `050`; a frase *"o aceite continua individual"* na FR-3609 da `115`; e, na `216`, a ordem dos grupos
(FR-12103) e o item fora de escopo sobre decidir várias pessoas. **A conferência de documento continua individual e com o arquivo aberto.**

**Fora, de propósito:** indeferimento, regularização e desistência em conjunto; um ato para vários recortes; seleção entre páginas; conferência
do formulário. O aviso, na composição do Edital, de que o Requerimento foi pedido duas vezes é útil e cabe em outro PR, depois da resposta à H-1.

## 9. Decisões suas

- **D-0. Rever a FR-881 para o aceite de quem está pronto?** Recomendo **sim**. Sem isso, nada do resto acontece.
- **D-1. Quem ainda está no prazo entra?** Recomendo **sim**, com aviso na página. É o caso do relato, e o individual já permite. O custo: a
  pessoa perde os dias que tinha para corrigir algo.
- **D-2. Quem tem "não se aplica" entra?** Recomendo **sim**, com o motivo de cada uma à vista e uma ciência. Em Edital com quitação militar,
  deixá-las de fora excluiria boa parte da turma. A alternativa é mais rígida e mais simples: decidir essas uma a uma.

## 10. O que não foi verificado

O Edital real do relato e o banco de homologação; o uso com pessoas da comissão; leitor de tela; e o tempo com e-mail ligado e no servidor.
As capturas da proposta são do protótipo, e não do produto.
