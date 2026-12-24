# O próximo passo do convocado

*De 23/12/2026, sobre a `main` em `261ec74f`, depois do [PR 711](https://github.com/vitofranzosi/processo_seletivo/pull/711).
Diagnóstico, protótipos e recomendação. Nenhum código de produto foi alterado.*

> **Decidido no mesmo dia** pelo usuário: a forma de atender fica no Edital e é herdada no ato; os documentos continuam no Edital;
> o recebimento presencial é opcional; comunicação e atendimento saem na mesma spec. Virou a
> [emenda à `214`](../specs/214-atendimento-da-convocacao/spec.md) e a
> [`217`](../specs/217-comunicacao-e-atendimento-da-convocacao/spec.md). Onde este estudo e as specs divergirem, valem elas.

**Princípio:** o Edital estabelece as regras; o GPS conduz a pessoa ao cumprimento delas.

**Hoje e proposta, lado a lado:** [comparação](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/index.html).

## 1. Conclusão

1. **A crítica procede, e o caso real é pior que o do print.** No único modelo que manda comparecer, a página
   não diz só *"veja o Edital"*: manda **enviar 11 arquivos pelo portal**. Um deles é o requerimento que, segundo
   o próprio Edital, *"será fornecido no ato da matrícula presencial"*.
2. **O caso mais comum é outro: não há nada a fazer.** Três dos seis modelos dizem que a matrícula usa os documentos
   da inscrição e que não é preciso comparecer. Em dois deles, a página manda procurar no Edital algo a fazer; no
   terceiro, pede a todos um documento condicional. Nos três, avisa que a comissão poderá registrar o não
   atendimento.
3. **Quase tudo já está no GPS.** Na entrega pessoal, local, período, documentos, instruções e condições estão
   estruturados. Falta **uma** informação: **como o convocado atende**.
4. **Essa informação precisa ser declarada, e não deduzida do texto.** A palavra *"comparecer"* aparece em quatro
   dos seis modelos. Em três deles, para dizer que **não** é preciso.
5. **Boa parte já está aprovada.** A Entrega C da [`214`](../specs/214-atendimento-da-convocacao/spec.md) prevê a
   orientação escrita ao convocar. Recomendo ajustá-la, e depois levar a pergunta ao Edital.

> **Sobre o print.** O Edital dele é de teste. A frase *"deve comparecer à secretaria, com os documentos
> originais"* foi escrita para a suíte, em `tests/fixtures/jornada_do_convocado.py`. Por isso refiz as telas com o
> texto dos modelos reais.

## 2. O que o GPS já sabe

| O que a pessoa pergunta | Fonte | Estruturado? | Reaproveita sem digitar? |
|---|---|---|---|
| O que faço, **pelo GPS** | documentos e Requerimento pedidos *na convocação* | sim | sim, já é usado |
| O que faço, **fora do GPS** | só o texto das seções de convocação e matrícula | **não** | **não: é a lacuna** |
| Onde | *"Onde acontece"*, no Evento do Cronograma | sim | sim, sabendo qual Evento |
| A partir de quando | início do Evento | sim | sim |
| Até quando | vencimento da convocação | sim | sim, já é usado |
| Horário de atendimento de cada dia | nenhuma; às vezes no texto do local | não | não |
| O que levar | documentos pedidos *na convocação*, com instrução e condição | sim | sim, mas hoje viram campo de envio |
| Com quem falar | canal de atendimento da unidade | sim | sim, já é usado |
| Quem pode ir no lugar | texto da matrícula | não | só como trecho |
| Terminei a minha parte? | envio pelo GPS | sim | sim; fora do GPS, ninguém registra |
| O que vem depois | conferência e desfecho | sim | sim |

`callInformation`, no Perfil, parece servir e não serve: não tem tela, é opaco e está vazio nos modelos.

### Os seis modelos

| Modelo | O que o texto diz ao convocado | Documentos na convocação | Evento com local |
|---|---|---|---|
| Chamada pública por sorteio | comparecer e entregar | 8, mais 3 condicionais | 7 de 7 |
| Ingresso por títulos, com reserva | nada a fazer | — | 0 de 13 |
| Ingresso por sorteio, sem reserva | nada a fazer | — | 0 de 15 |
| Ingresso por sorteio, com reserva | nada a fazer | 1 condicional | 0 de 17 |
| Cadastro de reserva por títulos | assinar a ficha *"disponibilizada no momento da convocação"* | 1 condicional | 0 de 13 |
| Bolsista por carta e entrevista | *"receberá as orientações"* | — | 0 de 5 |

[Derivação completa](estudo-proximo-passo-do-convocado-2026-12-23/roteiro/derivacao.txt), gerada por
[orientacao.py](estudo-proximo-passo-do-convocado-2026-12-23/roteiro/orientacao.py) a partir dos arquivos dos modelos.

## 3. As lacunas

| # | Lacuna | Efeito | Onde resolver |
|---|---|---|---|
| L1 | Ninguém declara **como o convocado atende** | a página não pode dizer *"entregue pessoalmente"* nem *"nada a fazer"* | Edital; e o ato, quando o Edital não diz |
| L2 | Documento pedido *na convocação* **sempre** abre o envio pelo portal | a página contradiz o Edital presencial, e quem entrega em papel [não pode ser aceito](modelos-e-o-atendimento-da-convocacao-2026-12-23.md) | mesma declaração de L1 |
| L3 | O ato não tem onde escrever a orientação | *"receberá as orientações"* não se cumpre no GPS | Entrega C da `214` |
| L4 | O GPS não registra a entrega em papel | a pessoa não tem confirmação | conferência sem arquivo, junto de L2 |
| L5 | O horário diário não é campo | *"das 9h às 17h"* não aparece | campo opcional da Entrega C; não criar outro no Edital |
| L6 | A chamada **para regularizar** é diferente da inicial | *"nada a fazer"* seria falso para quem foi indeferido | nela, a orientação vem sempre do ato |
| L7 | Em dois modelos, um documento **condicional** vira pendência de todos | quem não está na condição lê *"enviar 1 documento"* | o título dizer *"se for o seu caso"*; na entrega 1 |

## 4. Estratégia

**O próximo passo sai da primeira fonte que responder:**

1. **O que está pendente pelo GPS**: corrigir, enviar, preencher.
2. **O que o Edital declara**, com local e período do Evento e a lista de documentos.
3. **O que a comissão escreveu ao convocar.**
4. **Ninguém respondeu:** a página admite, mostra o trecho do Edital e diz com quem falar.

Havendo tarefa pelo GPS e orientação de fora, aparecem as duas.

### A pergunta nova

**Como o convocado atende**, na etapa Perfis, junto de *"Como a convocação é comunicada"*, respondida uma vez para
todos ([protótipo](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/12-elaboracao.html)):

| Resposta | O que a página passa a dizer | O que mais se pergunta |
|---|---|---|
| Pelo GPS | o de hoje, com o título da ação | nada |
| Pessoalmente | *Entregar os documentos pessoalmente*, onde, quando e o que levar, **sem envio pelo portal** | qual Evento |
| Nada a fazer | *Você não precisa fazer nada* | nada |
| A comissão diz em cada convocação | o que ela escrever | nada |

### Quatro regras

- **Não deduzir do texto, nem com busca de palavra nem com IA.** A busca erra em três dos quatro casos que acha.
  O trecho do Edital continua à mão, como referência.
- ***"Nada a fazer"* nunca é padrão.** É a frase que mais custa se estiver errada. Só aparece declarada, e não
  vale na chamada para regularizar.
- **O GPS não diz que a pessoa cumpriu o que ele não viu.** A página diz antes que não haverá confirmação.
- **Uma fonte para página, acompanhamento e e-mail**, no módulo que a Entrega A já criou (`o_que_fazer.py`).

### Correções e retificações

- **A convocação guarda o que mostrou**, com a versão do Edital que citou. Retificação posterior não a reescreve.
- **Mudou o local do Evento depois da convocação:** a comissão vê o aviso e decide corrigir a convocação. A
  correção vai à página e ao e-mail.
- **Chamada nova** lê o Edital vigente.

## 5. Protótipos

| # | Cenário pedido | O que a pessoa lê como próximo passo | O que falta para existir |
|---|---|---|---|
| [1](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/1-entrega-pessoal.html) | Matrícula presencial | Entregar os documentos pessoalmente | a pergunta no Edital |
| [2](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/2-nada-a-fazer.html) | *não estava na lista, e é o mais comum* | Você não precisa fazer nada | a declaração, no Edital ou no ato |
| [3](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/3-requerimento.html) | Requerimento de matrícula | Preencher e enviar o Requerimento de Matrícula | nada |
| [4](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/4-documentos-pelo-gps.html) | Documentos pelo GPS | Corrigir 1 documento e enviar 1 documento | nada |
| [5](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/5-outro-sistema.html) | Atendimento externo | Fazer a matrícula em outro sistema *(hipotético)* | Entrega C |
| [6](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/6-a-comissao-escreve.html) | Atendimento externo | Enviar a documentação da bolsa por e-mail | Entrega C |
| [7](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/7-parte-feita.html) | Obrigações cumpridas e aguardando análise | Aguardar a análise da comissão | nada |
| [8](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/8-prazo-encerrado.html) | Aguardando análise, depois do prazo | Aguardar o resultado | nada, salvo o nome do passo |
| [9](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/9-sem-informacao.html) | Informação insuficiente | Perguntar à equipe de seleção como atender | nada |
| [13](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/13-suplente.html) a [18](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/18-registrar-recebimento.html) | Suplente, recebimento, regularização e condicional | cada um o seu | a `217`; o 17, a A2 |
| [10](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/10-acompanhamento.html) · [11](estudo-proximo-passo-do-convocado-2026-12-23/prototipos/11-email.html) | Acompanhamento e e-mail | o mesmo do 1 | Entrega B, no e-mail |

**Informação contraditória** é a tela de hoje do 1: o texto manda comparecer e a configuração abre o envio. Depois
de publicado, o GPS não tem como saber qual vale. A pergunta na elaboração evita que a contradição nasça.

### O que adotei e o que não adotei da sugestão

| Sugestão | Decisão | Razão |
|---|---|---|
| A ação como título, com onde, quando e o que levar | adotada | é o centro da mudança |
| *"O que acontece depois?"* no bloco | adotada | faltava na página |
| Passos com o nome da ação, e com quem está | adotada | *"Sua parte"* não dizia nada |
| *"Você foi convocado! Parabéns!"* | não | supõe o gênero, e na chamada para regularizar soa como aprovação. Fica *"Você tem uma convocação!"* |
| *"Documentos originais exigidos"* | melhorada | a lista inteira já existe no Edital |
| Prazo dentro do bloco | mantido no cartão | é o do PR 711, e aparece antes |

## 6. Validação

**Leitura a frio.** Um agente de IA, sem contexto do projeto, leu o texto de 12 páginas embaralhadas, sem saber quais
eram de hoje. Respondeu às seis perguntas do pedido usando só a página. **Não substitui pessoas**: serve para achar
defeito antes delas.

| Página | Achou a ação? | Precisou interpretar o Edital? |
|---|---|---|
| **Hoje** · só o Requerimento | sim | não |
| **Hoje** · entrega pessoal | achou a **errada**: enviar 11 documentos | sim |
| **Hoje** · nada a fazer | não: *"transfere ao candidato a tarefa de descobrir se existe tarefa"* | sim |
| **Hoje** · bolsista | não, *"e mesmo interpretando não cheguei a uma resposta"* | sim |
| **Proposta** · 1, 2, 3, 5, 6, 7 e 8 | sim | não |
| **Proposta** · 9, sem informação | sim: perguntar à equipe | não |

O protótipo 4 e as telas 10 a 12 não entraram na primeira leitura.

**O que ela derrubou nos protótipos, já corrigido:**

- *"Confirmar com a equipe"* supunha que a pessoa já soubesse algo. Virou *"Perguntar"*, com o aviso de que o prazo corre.
- *"Nada a fazer **agora**"* deixava dúvida, e a data ao lado parecia prazo.
- *"Preencher"* não dizia *"enviar"*.
- *"Guarde o comprovante"* aparecia só depois do botão que tira a pessoa da página.

### Segunda rodada, com os protótipos corrigidos

Dois leitores novos, cada um com 16 páginas em ordem própria, e uma tela de hoje misturada como controle. Entraram suplente,
recebimento, regularização e documento condicional.

| | Leitor A | Leitor B |
|---|---|---|
| Páginas da proposta em que achou a ação, em 15 | 15 | 15 |
| Em quantas precisou interpretar o Edital para isso | 0 | 0 |
| **Tela de hoje**, o controle | não soube o que fazer | não soube o que fazer |
| *Você não precisa fazer nada* | entendeu, sem risco sério | entendeu, sem dúvida |

**Achar a ação não basta em três delas.** Na de informação insuficiente, os dois souberam a quem perguntar, e não o que é
atender. Na do documento condicional, dependeram de lembrar o que enviaram na inscrição. Nas de entrega e envio por fora,
não souberam como teriam certeza de que terminaram.

**O recebimento registrado responde à última.** A página com ele foi uma das duas sem dúvida nenhuma para o leitor B. É o
argumento mais forte para a equipe usar o registro.

**Mudou por causa dela**, sem nova leitura depois: o aviso para conferir o horário; o que escrever ao perguntar; *"não aparece
nesta página"* no lugar de *"o GPS não recebe"*; e a proposta de aproveitar da inscrição o certificado condicional.

**Continua em aberto:** *"GPS"* não é explicado a quem chega; e *"faltam 5 dias"* aparece ao lado de *"Não falta nada seu"*, por
decisão anterior da `154`.

### O que o desenho não resolve

- Na entrega pessoal, 2 dos 8 itens são formulários entregues no balcão. É o conteúdo do modelo; os protótipos já os mostram
  fora da lista, como a `217` propõe.
- Faltam o horário diário de atendimento e quem pode ir no lugar da pessoa.
- Nenhuma página diz quando sai o resultado: o GPS não sabe.
- *"Poderá registrar o não atendimento"* não diz o que acontece com a vaga. O efeito é do Edital.

**Medido no navegador:** nenhum protótipo rola na horizontal a 1280, 375 e 320 px. A 375 × 812, o próximo
passo, o local e o período aparecem sem rolagem. No protótipo 1, o botão *"Ver o que levar"* termina 24 px abaixo
da primeira tela.

## 7. Impacto

| Quem | Hoje | Com a proposta |
|---|---|---|
| **Quem elabora o Edital** | nenhuma pergunta | uma escolha para todos os Perfis; na entrega pessoal, mais o Evento |
| **A comissão, na entrega pessoal** | nenhum lugar para orientar | nada a digitar: vem do Edital |
| **A comissão, quando o Edital não diz** | idem | escolhe o tipo e escreve; as chamadas seguintes partem da anterior |
| **O candidato** | interpreta o Edital | lê a ação |

**Custo técnico.** Levar a pergunta ao Edital sobe o esquema de 31 para 32 e alcança elaboração, validação,
Retificação, PDF, importação e os seis modelos. A auditoria da operação de convocar já propõe
[outra pergunta](auditoria-operacao-da-convocacao-2026-12-23.md) com o mesmo custo: onde a convocação é publicada.
**As duas devem sair juntas**, com uma versão nova de cada modelo.

## 8. Recomendação de encaminhamento

| Ordem | Entrega | O que resolve | Como entra no SDD | Tamanho |
|---|---|---|---|---|
| 1 | **O bloco "Seu próximo passo"** e os passos com nome, só com o que o GPS já sabe | protótipos 3, 4, 7, 8 e 9 | emenda à `214`, como continuação da Entrega A | pequena, sem migration |
| 2 | **Entrega B da `214`**, o e-mail | 11, com o mesmo título da página | já aprovada | como planejada |
| 3 | **Entrega C da `214`, ajustada**: a comissão escolhe o tipo, inclusive *nada a fazer* | 2, 5 e 6. **Todos os modelos, menos o da entrega pessoal** | emenda à `214` antes do código | como planejada, mais um campo |
| 4 | **Spec nova: o Edital diz como se atende e onde se publica** | 1 e 12, e a pergunta deixa de se repetir | `/speckit-specify` em sessão própria | média, com esquema |

**Por que nesta ordem.** A 1 melhora já o que o GPS sabe. A 3 atende sem mudar norma publicada. A 4 tira a
pergunta da comissão e é a única que resolve a entrega pessoal, porque precisa fechar o envio pelo portal.

**O que muda na `214`.** Duas decisões dela ficam revistas: a orientação ser só do ato, e não perguntar se o
atendimento é presencial. A razão da segunda era que nada dependia da resposta. Agora o título, os passos e o
envio dependem.

**O que se preserva do PR 711:** a estrutura única, a regra da primeira situação que valer, uma ação principal, o
trecho do Edital, o estado em palavra e a desistência no fim.

## 9. As decisões que dependiam de você *(respondidas em 23/12)*

1. **A declaração mora no Edital, com o ato como complemento?** Recomendo sim. A alternativa é só no ato: mais
   simples, mas a comissão responde a mesma coisa em todo Edital.
2. **Os 11 documentos da entrega pessoal continuam no Edital, como lista do que levar?** Recomendo sim. Isso
   **substitui a minha recomendação de hoje cedo**, de tirá-los da configuração: sem eles, alguém teria de
   digitar a lista de novo.
3. **Na entrega pessoal, a comissão registra o recebimento de cada documento em papel?** Não tenho recomendação
   fechada. Registrar daria à pessoa a confirmação que falta, e dá trabalho a quem atende no balcão. É pergunta
   para a equipe.
4. **As duas perguntas novas do Edital saem numa spec só?** Recomendo sim.

## 10. O que não verifiquei

- **Pessoas reais.** A `214` já prevê o teste com cinco pessoas que não conhecem o GPS; os protótipos servem a ele.
- **Editais fora dos seis modelos.** Pode haver outra forma de atender que eles não mostram.
- **Leitor de tela e zoom de 200%** nos protótipos.
- **A chamada para regularizar**, que não tem protótipo: a página deveria dizer o que foi indeferido, e não
  conferi se esse motivo pode ser mostrado ali.
