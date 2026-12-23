# Os modelos de Edital e o atendimento da convocação

*De 23/12/2026, sobre a `main` em `bf3e8c20`. Frente de conteúdo e configuração, separada da spec
[`214`](../specs/214-atendimento-da-convocacao/spec.md). Diagnóstico e proposta: nenhum modelo foi alterado.*

## 1. Conclusão

1. **O modelo de chamada pública não pode ser usado como está.** Quem entrega os documentos pessoalmente,
   como o Edital manda, **não pode ser aceito** e cai na lista do não atendimento. Quem só envia pelo portal,
   sem comparecer, é aceito.
2. **Dois modelos de sorteio prometem um e-mail que o GPS não envia**, e contam o prazo a partir dele.
3. **Um modelo pede na convocação um termo que ninguém configurou**, e dois têm documento condicional com
   prazo que não é o da convocação.
4. **O GPS suporta dois inícios de prazo**, publicação e mensagem, escolhidos por Perfil. Não suporta os dois
   no mesmo Perfil. O texto dos dois modelos pede exatamente isso.

## 2. A reprodução

O Edital foi derivado do modelo real, publicado, com 8 inscritos, relação, sorteio, corte, apuração e 6
convocados numa publicação no GPS. O prazo veio do Evento *"Período para entrega de documentos"*.

| Passo | Resultado |
|---|---|
| Publicar o Edital derivado | nenhum impedimento: **o GPS não acusa a contradição** |
| Convocar | 6 convocados, nenhum e-mail |
| Abrir o portal como convocado | *"Nesta etapa, você envia seus documentos"*, com 11 campos de envio ([tela](modelos-e-o-atendimento-da-convocacao-2026-12-23/portal-pede-envio.jpg)). Nem local, nem horário |
| Comissão marca *conforme* o que recebeu em papel | **recusado**: *"Só se confere como conforme o documento que foi apresentado"* |
| Comissão marca *não se aplica* | **recusado**: o documento não tem condição publicada |
| Comissão registra o aceite de quem entregou tudo em papel | **recusado**: faltam 11 documentos conferidos |
| Comissão registra o aceite de quem só enviou pelo portal | **aceito** |
| Vencido o prazo, abrir o lote do não atendimento | **quem entregou em papel está nele** |

[Registro completo](modelos-e-o-atendimento-da-convocacao-2026-12-23/registro.txt) ·
[Roteiro](modelos-e-o-atendimento-da-convocacao-2026-12-23/reproduzir_modelo_presencial.py)

**A `211` não resolve este caso.** Pela regra dela, quem nada enviou e devia documento continua no lote. Aqui a
pessoa cumpriu, e o GPS não tem como saber. A `214` acrescenta a proteção: havendo orientação de atendimento
fora do GPS, a pessoa sai do lote. O aceite dela continua
barrado até a configuração do Edital ser corrigida. A sessão da `211` conferiu o caso e confirmou o limite.

**A origem.** A revisão do modelo (M2-4) aceitou *"documentos da convocação"* para a entrega presencial, e
registrou que entregar pelo portal contrariaria o item 6.1. O que não se viu então: *"na convocação"*, no GPS,
abre o envio pelo portal, sem outra opção.

## 3. Os seis modelos

| Modelo | O que o texto diz ao convocado | O que está configurado | Situação |
|---|---|---|---|
| **Chamada pública por sorteio** | comparecer pessoalmente, no local do Cronograma | 11 documentos com envio pelo portal | ❌ contraditório |
| **Sorteio, sem reserva** | nada a fazer; para regularizar, e-mail e 2 dias úteis contados dele | publicação, sem e-mail | ❌ promessa não cumprida |
| **Sorteio, com reserva** | o mesmo; e comprovar a graduação em até 30 dias do início do curso | publicação; o comprovante vence com a convocação | ❌ e 🟡 |
| **Cadastro de reserva por títulos** | preencher e assinar a Ficha/Termo, *"disponibilizada no momento da convocação"* | só o certificado, condicional. A Ficha não existe no GPS | 🟡 falta configurar |
| **Títulos, com reserva** | nada a fazer: a matrícula usa os documentos da inscrição | nada | ✅ |
| **Bolsista por carta e entrevista** | *"receberá as orientações para envio de documentação"* | nada, e nenhum lugar para a orientação | 🟡 resolvido pela orientação da `214` |

**O documento condicional** aparece para todos os convocados daqueles dois modelos. A comissão precisa
registrar *"não se aplica"* pessoa por pessoa antes de aceitar. Funciona, mas é trabalho que o texto não anuncia.

## 4. Proposta de correção

### 4.1 Entrega presencial

| Caminho | O que muda | Prós | Contras |
|---|---|---|---|
| **A. Tirar os 11 documentos da configuração** e listá-los no texto | versão 2 do modelo, sem código | resolve já: a página da `214` diz onde e quando, e o aceite deixa de ser barrado | o GPS deixa de conferir documento a documento |
| **B. O documento declara como se entrega**: pelo GPS ou pessoalmente | conteúdo do Edital, composição, PDF, portal e conferência | mantém a lista e a conferência, sem envio no portal | feature própria, com degrau de esquema |
| **C. Permitir a entrega pelo portal** | texto do Edital | sem código | muda a norma do 69/2026: é da unidade |

**Recomendo A agora e B só se a equipe quiser conferir papel no GPS.** Até lá, o detalhe do modelo deveria
avisar da limitação.

### 4.2 E-mail da regularização

O padrão que você prefere: a publicação inicia o prazo, e o e-mail reforça. Redação proposta para os dois
modelos de sorteio:

> **Hoje:** *O candidato convocado, conforme o item 8.2, receberá um e-mail do setor responsável pela seleção
> informando-o da convocação. O candidato terá o prazo de 2 dias úteis, contado a partir da data do recebimento
> do e-mail, para regularizar sua situação.*
>
> **Proposta:** *A convocação de que trata o item 8.2 será publicada na página deste processo seletivo. O
> candidato terá o prazo de 2 (dois) dias úteis, contado da publicação, para regularizar sua situação. O setor
> responsável pela seleção enviará também um e-mail ao candidato, que não substitui a publicação nem altera o
> prazo.*

No modelo com reserva, o item citado é o 10.2. A última frase só é verdadeira depois da `214`.

### 4.3 Os demais

- **Cadastro de reserva:** configurar a Ficha/Termo como documento da convocação, com o formulário anexo, ou
  dizer no texto por onde ela chega.
- **Sorteio com reserva:** o comprovante de graduação vence 30 dias depois do início do curso, e não com a
  convocação. Ele não cabe na lista da convocação; proponho deixá-lo só no texto.

### 4.4 Como lançar

**Uma versão nova por modelo, e uma só.** A auditoria da operação de convocar, feita hoje noutra sessão,
propõe que o Edital declare onde a convocação é publicada, o que também pede versão nova dos seis. As duas
mudanças devem sair juntas, cada uma com a revisão de domínio registrada.

## 5. O início do prazo: o que o domínio suporta

| Forma prevista no Edital | O GPS suporta? | Como |
|---|---|---|
| Da publicação no GPS | sim | o instante da publicação |
| Da publicação em outro site | em parte | conta do **registro** no GPS, e não da data em que saiu lá |
| Do envio da mensagem individual | sim | o instante do envio aceito |
| Do **recebimento** do e-mail | não, por decisão da `019` | o sistema não sabe se chegou; usa o envio |
| Uma forma para a chamada e outra para a regularização | **não** | a forma é declarada por Perfil |
| Prazo em dias úteis | não, por decisão da `019` | a comissão informa a data final |

**O vencimento é sempre uma data que a comissão informa.** O marco decide se o prazo corre e o que a tela diz;
não calcula a data. Por isso padronizar na publicação é mudança de **texto**, e não de código.

**Não proponho estender o domínio** para duas formas no mesmo Perfil. Só dois modelos pediriam isso, e a sua
preferência os elimina.

## 6. Editais já publicados

- **Nada muda sozinho.** A versão nova alcança só Editais criados dela. Um publicado muda por Retificação.
- **Quem conferir:** em homologação, os Editais por publicação cujo texto promete e-mail ou comparecimento.
  Busca de palavra não decide norma: a lista serve para leitura humana.
- **Enquanto não houver Retificação**, a comissão informa um vencimento que respeite o texto do Edital. A `214`
  lembra disso na conferência da regularização, e o e-mail dela diz a data, sem dizer de onde o prazo conta.

## 7. Decisões que dependem de você

1. **Entrega presencial:** caminho A agora? E o B vira spec?
2. **Regularização:** aprova a redação da seção 4.2? A revisão de domínio de cada modelo registra a resposta.
3. **Ficha do bolsista e comprovante de graduação:** confirma a proposta da seção 4.3?
