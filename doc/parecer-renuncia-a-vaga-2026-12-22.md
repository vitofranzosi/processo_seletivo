# Parecer: renúncia voluntária à vaga pela área do candidato

22/12/2026 · análise sobre a `main` em `5506cbf9` · nenhuma linha de código de produção foi alterada

> **Aprovado pelo usuário em 22/12/2026.** As decisões viraram a spec
> [`208`](../specs/208-renuncia-a-vaga/spec.md), que prevalece sobre este texto onde os dois diferem. O texto abaixo fica
> como foi aprovado, com os wireframes da época.
>
> | Decisão | Resposta |
> |---|---|
> | D1, todas as listas do mesmo curso | Sim, no âmbito da mesma inscrição. Outras inscrições não mudam |
> | D2, cancelar o pedido até o registro | **Não**, ao contrário do que este parecer recomendava. Confirmada, a renúncia é definitiva para a pessoa, e a comissão trata a exceção |
> | D3, depois do aceite | Permitir no âmbito do processo seletivo, respeitado o Edital |
> | Próxima convocação | Ato separado da comissão, nunca automático |
> | Comprovante | No portal e por e-mail |
> | D4, D5 e D6, e os fundamentos de D1 a D3 | Sem resposta institucional ainda: são as pendências PN-1 a PN-7 da spec |

## 1. Conclusão

**A funcionalidade é viável, e boa parte dela já está especificada.** A spec
[156](../specs/156-comunicacao-do-desfecho/spec.md), de 11/11, já especifica a desistência pelo
portal, com decisões tomadas pelo usuário. Essa parte nunca foi implementada: as tarefas T027 a T041
estão abertas.

Três pontos decidem o próximo passo:

1. **Falta uma regra institucional antes do código.** Hoje, quem desiste numa lista pode ser chamado
   de novo para o mesmo curso por outra lista. Enquanto isso não se resolver, a tela não consegue dizer
   com verdade o que a pessoa está perdendo.
2. **Depois do aceite não há saída, nem para a comissão.** O sistema aceita registrar a desistência de
   quem já tinha aceitado a vaga, mas nenhuma tela oferece esse gesto.
3. **A spec 156 é anterior ao padrão de confirmação forte do GPS.** O cancelamento da inscrição
   (spec 190, de 15/12) já resolve código por e-mail, ciência, comprovante e auditoria. Vale reutilizá-lo.

**Recomendação:** uma spec nova e pequena, que retome a parte da desistência da 156 e a revise. Ela
deve começar depois das decisões D1 e D2 da seção 8.

## 2. O que existe hoje

| Pergunta | Resposta | Onde |
|---|---|---|
| Existe desistência no sistema? | Sim, como um dos sete desfechos da convocação ("Desistência expressa"). **Só a comissão registra.** | `convocacao/domain/nomes.py`, `convocacao/application/desfechar.py` |
| A pessoa pode desistir pelo portal? | Não. Ela só lê "A comissão registrou a sua desistência". | `portal/desfecho.py`, `portal/situacao.py` |
| Fica prova do pedido? | Não. O sistema guarda quem registrou, quando e o fundamento escrito, mas não a manifestação da pessoa. | `convocacao/models.py` |
| E quem não responde? | Nada acontece sozinho. Vencido o prazo, a comissão registra o "Não atendimento", individualmente ou em lote. | `convocacao/domain/desfechos_cabiveis.py` |
| E quem não entrega os documentos? | Indeferimento, com fundamento, ou não atendimento depois do vencimento. | o mesmo |
| E quem aceita e desaparece? | "Cancelamento de matrícula por inércia", que exige um atestado de fato externo. | `convocacao/application/atestar.py` |

**O ciclo da pessoa convocada.** A convocação passa por prazo não iniciado, prazo em curso, vencimento
decorrido e desfecho registrado. Aceite e regularização incluem a pessoa. Os outros cinco desfechos
(indeferimento, desistência, não atendimento, inércia e reclassificação) a retiram de quem ocupa vaga.

**O efeito nas vagas.** O registro da desistência retira a pessoa da ocupação na mesma transação e, na
maioria dos casos, já emite a apuração seguinte. A vaga volta à fila **da mesma lista**. Ninguém é
convocado automaticamente: chamar a próxima pessoa é sempre um ato da comissão (FR-279 e FR-280 da 019).

### Dois problemas confirmados na execução

**Problema 1: a desistência não alcança as outras listas da mesma pessoa.** Uma cotista concorre ao
mesmo tempo na ampla e na lista reservada. Se desiste da vaga da ampla, volta à
reservada e, conforme a posição, pode ser convocada de novo para o curso que recusou. Rodei o teste que fixa esse
comportamento (`test_a_desistencia_na_ampla_reapura_a_reservada_no_mesmo_ato`), e ele passa: é o que o
sistema faz hoje, de propósito, na falta de regra em contrário. O
[estudo de 07/11](estudo-concorrencia-concomitante-2026-11-07.md) já pedia essa decisão (DC1), que
continua aberta.

**Problema 2: a desistência depois do aceite não tem tela.** O comando interno a aceita, desde que haja
motivo, e preserva o aceite no histórico (conferi com um teste descartável). Mas o formulário da gestão
só aparece em convocação sem desfecho. A spec 152 já registrou esse achado para a inércia. Os Editais 28,
35, 57, 58, 59, 77 e 78/2026 preveem chamada de suplentes "em caso de desistência de alunos
matriculados". É, portanto, um caso real sem caminho.

## 3. O que a spec 156 decidiu e o que o pedido acrescenta

| Tema | Spec 156 (11/11) | Este pedido | Encaminhamento sugerido |
|---|---|---|---|
| Natureza | É **pedido**; vale quando a comissão registra | Ato formal da pessoa | Manter. O pedido é o ato formal e fica guardado; o registro lhe dá efeito |
| Desfazer | Cancelável até o registro | Sem desfazer unilateralmente | **Decisão D2** |
| Confirmação | Só uma caixa de ciência | Confirmação reforçada | Adotar o padrão da 190: código, ciência e botão que diz o que faz |
| Comprovante e e-mail | Só o protocolo na tela | Ambos | Acrescentar. O e-mail exige rever a FR-084 da 010, que lista as mensagens permitidas |
| Outras listas | Não trata | Distinguir vaga e processo | **Decisão D1** |
| Depois do aceite | Não trata | Não menciona | Segunda entrega (**D3**) |
| Motivo da desistência | Não pergunta | Não menciona | Manter sem motivo: não muda o efeito e evita coletar dado desnecessário |

O sistema já tem um ato vizinho: o cancelamento da inscrição. Ele só existe até o fim das inscrições, e
a inscrição convocada não pode ser cancelada. Os dois atos não se sobrepõem.

## 4. Regras de negócio propostas

### Quatro situações que não podem ser confundidas

| Situação | Quem age | O que alcança |
|---|---|---|
| **Desistência da vaga** (esta proposta) | A pessoa pede e a comissão registra | O curso daquela inscrição, em todas as listas dela (se D1 = sim) |
| Cancelamento da inscrição (já existe) | A pessoa, até o fim das inscrições | Uma inscrição |
| Não atendimento ou inércia (já existem) | A comissão, por falta de resposta | A convocação |
| Desistência de todo o processo seletivo | Não proponho criar | Seria a soma das desistências, uma por inscrição |

No GPS, cada inscrição é para um Perfil (curso, polo ou função). Desistir de uma **nunca** muda as
outras, e a tela deve dizer isso nomeando as que continuam.

### Regras

1. **Quem:** só a pessoa titular da inscrição, autenticada. Para qualquer outra, a página não existe.
2. **Quando:** convocação visível no portal, sem desfecho e sem pedido pendente, com o processo não
   encerrado. Vale também depois do vencimento, enquanto a comissão não registrar outro desfecho.
3. **Prazo:** o pedido não suspende nem prorroga o prazo, e a pessoa pode continuar enviando documentos.
4. **Efeito:** nenhum na vaga até o registro da comissão. O registro cita o protocolo do pedido.
5. **Próxima convocação:** nunca automática.
6. **Depois do registro:** o portal não desfaz. Erro ou contestação vai à comissão, que decide e
   registra a correção com motivo, preservando o histórico.
7. **Configuração por Edital:** não recomendo uma chave de ligar e desligar. O direito de avisar que não
   quer a vaga não depende do certame, e o cancelamento da inscrição já segue essa linha. O Edital pode
   descrever o procedimento em texto.

### Situações excepcionais

| Situação | Tratamento proposto |
|---|---|
| Clique duplo ou duas abas | Um pedido só; a repetição mostra o protocolo do primeiro |
| A pessoa cancela enquanto a comissão registra | Vale o primeiro que concluir; o outro recebe a explicação |
| A comissão vai registrar outro desfecho com pedido pendente | A tela avisa e pede ciência (já na 156) |
| Não atendimento em lote | Quem tem pedido pendente fica de fora (já na 156) |
| A convocação é corrigida depois do pedido | O pedido acompanha a chamada (já na 156) |
| Duas convocações abertas, em listas diferentes | Depende de D1; se a resposta for sim, um pedido encerra as duas |
| Recurso pendente da mesma pessoa | Desistir não extingue o recurso; a comissão vê os dois |
| Pessoa menor de idade | O cadastro a aceita, e o GPS não registra responsável legal: **D5** |
| Sem acesso ao e-mail da conta | Canal presencial: a comissão registra e anota a origem |
| Pessoa diz que não foi ela | A comissão analisa com código, data e credencial; todas as credenciais da conta são avisadas |
| A próxima pessoa já foi convocada | Essa convocação não se desfaz (FR-282 da 019); reintegrar alguém exige decisão administrativa |
| Aceite já entregue ao setor de matrícula | O arquivo entregue não volta: o setor precisa ser avisado (**D3**) |
| Processo encerrado | Não há oferta; orientar ao atendimento |

## 5. Fluxo funcional

```mermaid
flowchart TD
  A[Convocação aberta no portal] --> B[Desistir desta vaga]
  B --> C[Consequências<br/>nada foi feito ainda]
  C -->|Voltar sem desistir| A
  C --> D[Código por e-mail + ciência + botão]
  D --> E[Pedido registrado<br/>protocolo, comprovante, e-mail]
  E -->|cancela antes do registro| A
  E --> F[A comissão vê o pedido e registra]
  F --> G[Desistência com efeito<br/>a vaga volta à fila da lista]
  G --> H[A comissão convoca a próxima pessoa<br/>em outro ato]
```

**Por que não dar efeito imediato ao clique?** Seria mais rápido, mas deixaria a vaga mudar de mãos sem
que ninguém da comissão visse, inclusive em conta usada por outra pessoa. O intervalo até o registro
também absorve o arrependimento. O custo é a comissão precisar agir, e por isso o pedido deve aparecer
em "O que fazer agora" (já previsto na 156).

## 6. Wireframes

Montados sobre o HTML e as folhas de estilo reais do portal e da gestão. As telas são propostas, e os
nomes, fictícios. Há versões de computador na [pasta das imagens](parecer-renuncia-a-vaga-2026-12-22/).

Uso **"desistir da vaga"** nas telas porque é a palavra dos Editais e a mais simples. "Renúncia" pode
constar do comprovante, se a Procuradoria preferir.

### 6.1 Convocação vigente e acesso à desistência

O começo da página não muda: prazo e pendências continuam em primeiro lugar. A desistência fica no fim,
como ação secundária.

| Começo da página (como hoje) | Fim da página (seção nova) |
|---|---|
| <img src="parecer-renuncia-a-vaga-2026-12-22/1-convocacao-vigente-celular.png" width="300" alt="Página da convocação no celular, com o prazo e o que falta enviar"> | <img src="parecer-renuncia-a-vaga-2026-12-22/2-acesso-celular.png" width="300" alt="Fim da página da convocação, com a seção Não vai ocupar esta vaga e o botão Desistir desta vaga"> |

### 6.2 Consequências e confirmação

Voltar é a ação principal. O código só serve para esta desistência. A frase "em nenhuma lista" depende
de D1.

| Consequências | Confirmação |
|---|---|
| <img src="parecer-renuncia-a-vaga-2026-12-22/3-consequencias-celular.png" width="300" alt="Tela que explica o que acontece e o que não muda se a pessoa desistir"> | <img src="parecer-renuncia-a-vaga-2026-12-22/4-confirmacao-celular.png" width="300" alt="Tela com o código recebido por e-mail, a declaração de ciência e o botão Enviar meu pedido de desistência"> |

### 6.3 Comprovante e situação posterior

| Pedido enviado | Desistência registrada |
|---|---|
| <img src="parecer-renuncia-a-vaga-2026-12-22/5a-pedido-enviado-celular.png" width="300" alt="Pedido enviado, com protocolo, comprovante e a opção de cancelar"> | <img src="parecer-renuncia-a-vaga-2026-12-22/5b-desistencia-registrada-celular.png" width="300" alt="Desistência registrada pela comissão, com comprovante e orientação para quem não a reconhece"> |

### 6.4 Área administrativa

O pedido vira o próximo passo do cartão da pessoa. Antes de registrar, a comissão lê o que muda, o que
não muda e quem é a próxima da fila.

<img src="parecer-renuncia-a-vaga-2026-12-22/6-gestao-computador.png" width="760" alt="Cartão da convocação na gestão, com o pedido de desistência e o formulário para registrá-la">

**Acessibilidade.** As telas reutilizam os componentes do portal, com rótulos visíveis, foco e textos que
não dependem da cor. Não houve rolagem horizontal a 375 px. Falta validar com pessoas e leitor de tela.

## 7. Impactos

### Arquitetura

- **Dados:** duas tabelas novas que só recebem inclusão, o pedido e o cancelamento do pedido. O modelo
  está na 156; o número da migration prevista já foi usado por outra e precisa ser refeito.
- **Portal:** rotas de consequências, confirmação, resultado e comprovante, no padrão da 190.
- **Código por e-mail:** uma finalidade nova, vinculada à convocação.
- **Ocupação:** é o ponto mais delicado. Se D1 for "todas as listas", muda a conta de quem ocupa a
  reservada, e o teste citado na seção 2 muda junto. Convém ser um incremento próprio, antes da tela.
- **E-mail:** o recibo do pedido seria a décima situação da FR-084 da 010. O aviso do registro já está
  previsto na 156, mas também não foi implementado.

### Operação

| Área | Impacto |
|---|---|
| Comissão | Ganha a tarefa "Registrar a desistência pedida" e deixa de transcrever e-mails |
| Lista de espera e classificação | A classificação não muda; a fila da lista avança |
| Publicações já feitas | Nenhuma se altera: a relação de convocados mostra quem foi convocado, e não quem respondeu |
| Requerimento de matrícula e documentos | Ficam guardados; quem desiste sai do conjunto a formalizar |
| Relatórios | A desistência já é contada; seria possível separar as pedidas pelo portal |
| Auditoria | Pedido, cancelamento e registro, com data, horário e credencial, sem endereço de e-mail na trilha |

## 8. Decisões necessárias

As duas primeiras bloqueiam a especificação.

| | Pergunta | Recomendação | Quem decide |
|---|---|---|---|
| **D1** | Desistir da vaga vale para **todas as listas** do mesmo curso? | **Sim.** O item 8.8 dos Editais 28, 35 e 57/2026 fala em desistir "de realizar o curso", e não de uma lista. É um indício, não uma regra: o item trata só de quem está em vaga reservada. | Cefor, com a pós-graduação; é a DC1 do estudo de 07/11 |
| **D2** | A pessoa pode cancelar o pedido **até** a comissão registrar? | **Sim, como já decidido na 156.** Antes do registro, nada mudou para ninguém. A alternativa, irrevogável desde o envio, reabre aquela decisão. | Usuário, com a Procuradoria |
| **D3** | Como desiste quem **já aceitou**? Até quando pelo GPS, e a partir de quando no registro acadêmico? | Pelo GPS até a entrega ao setor de matrícula; depois, no setor. Começar pelo gesto da comissão. | Cefor e registro acadêmico |
| **D4** | O código por e-mail basta como assinatura, ou é preciso Gov.br? | Começar com o código, como no cancelamento da inscrição. | Procuradoria e TI |
| **D5** | Quem é menor de idade pode desistir pelo portal? | Não oferecer o botão e encaminhar ao atendimento, até haver resposta. | Procuradoria |
| **D6** | Os próximos Editais devem dizer como desistir, por qual canal e com que efeito? | **Sim.** Nenhum dos Editais lidos diz. | Cefor |

### O que as normas dizem

- **Lei nº 9.784/1999, art. 51** (lido no Planalto): o interessado pode, por manifestação escrita,
  desistir do pedido ou renunciar a direitos disponíveis, e o ato só alcança quem o fez. É o melhor apoio
  para a funcionalidade. **Não diz que a renúncia é irrevogável.**
- **Decreto nº 10.543/2020, art. 4º:** define os níveis de assinatura eletrônica. Não cita desistência de
  vaga; por isso D4 fica com a Procuradoria.
- **Resolução CS/Ifes nº 10/2017:** se uma pessoa cotista desiste da vaga **reservada**, a vaga vai à
  próxima cotista (art. 1º, § 3º; art. 2º, § 3º). O GPS já faz isso. Ela **não responde** D1, e os casos
  omissos cabem ao Conselho Superior (art. 12). Vale só para a pós-graduação. Os Editais citam "§ 3º do
  artigo 10", mas a regra está no art. 1º; vale corrigir nos próximos.

Esta leitura é técnica e não substitui a manifestação da Procuradoria.

## 9. Recomendação para o fluxo SDD

**Abrir uma spec nova**, em vez de implementar a 156 como está ou começar do zero. Ela deve citar e
revisar os requisitos FR-6418 a FR-6427, FR-6443 e FR-6444 da 156, para não haver duas regras vigentes
sobre o mesmo ato. As demais partes da 156 seguem o próprio caminho.

| Ordem | Entrega | Depende de |
|---|---|---|
| 1 | Alcance da desistência entre as listas | D1 |
| 2 | Pedido pelo portal, com confirmação reforçada, comprovante, e-mail e registro pela comissão | 1, D2, D4 e D5 |
| 3 | Desistência depois do aceite, primeiro na gestão e depois no portal | D3 |

A entrega 3 na gestão pode ser antecipada: o comando já existe e falta a tela. Enquanto D1 não sai, a
comissão deve conferir as outras listas da pessoa antes de convocar a próxima.

## 10. Como foi verificado

- **Leitura:** código, specs 010, 019, 115, 117, 149, 152, 156, 187 e 190, o estudo de 07/11, os Editais
  citados e as normas acima.
- **Execução:** as telas reais da convocação em seis situações, num banco de teste, além dos testes de
  ocupação e de inércia citados.
- **Não feito:** protótipo navegável, teste com candidatos e consulta à Procuradoria ou ao registro
  acadêmico.
