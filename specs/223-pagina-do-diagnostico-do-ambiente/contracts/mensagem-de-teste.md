# Contrato — a mensagem de teste

O único gesto desta feature com efeito fora do sistema (FR-12537 a FR-12550). O insumo visual é a
[tela de confirmação do protótipo](../../../doc/auditoria-prontidao-para-producao-2026-12-24/prototipo/mensagem-de-teste.html).

## 1. A confirmação

`GET administracao-do-ambiente/mensagem-de-teste`. Título: "Enviar mensagem de teste". Subtítulo:
"Uma mensagem sai pelo correio do sistema para a sua caixa institucional. Ela prova que o servidor
de correio aceita o envio."

Seção "O que vai acontecer", com a consequência **antes** do botão (FR-12541, UX-3807):

| Rótulo | Valor |
|---|---|
| Destinatário | o e-mail da entrada institucional de quem pede, e "Não se envia a outro endereço." |
| Remetente | o remetente configurado do sistema |
| Assunto | o da seção 3 |
| Limite | "3 mensagens de teste por hora, para todo o sistema. Restam N." |

E a lista:

- "Nenhum candidato recebe nada, e nenhum Edital é tocado."
- "O teste fica no histórico do diagnóstico e na trilha de auditoria, com o seu nome e o
  resultado."
- "Aceita pelo servidor não é entregue. Depois de receber a mensagem, volte e informe o
  recebimento."
- "O teste vale por 7 dias."

Os gestos: o botão "Enviar a mensagem de teste" e a ligação "Voltar sem enviar".

**Não há campo.** O formulário leva só a proteção contra requisição forjada (FR-12537, D-007).

**Quando o envio não pode acontecer**, a confirmação aparece sem o botão, com o motivo:

| Caso | Texto |
|---|---|
| sem e-mail na entrada institucional | "A sua entrada institucional não trouxe um endereço de e-mail. Sem ele, não há para onde enviar o teste." |
| o correio não entrega | "O correio deste ambiente não entrega mensagens. O teste só existe onde há servidor de correio configurado." |
| limite atingido | "As 3 mensagens de teste desta hora já foram enviadas. A próxima pode sair a partir das HH:MM." |

## 2. O envio

`POST` na mesma rota. Nesta ordem:

1. a permissão, o escopo e a recusa da demonstração, no caso de uso;
2. o destinatário, lido da pessoa (D-007); sem ele, a recusa;
3. o correio do ambiente entrega? Senão, a recusa;
4. sob a trava do limite: contar a última hora; no limite, a recusa; abaixo dele, **gravar a
   tentativa** (D-008);
5. enviar, por conexão própria, com tempo-limite de 10 segundos, a um destinatário, sem cópia
   (FR-12542, D-006);
6. atualizar a tentativa com o desfecho (FR-12544);
7. gravar o evento na trilha, aceito ou não (FR-12545);
8. redirecionar para a página, com a resposta do gesto.

A falha em qualquer passo depois do quarto deixa a tentativa contada e "não aceita". Nenhuma falha
desfaz nem altera outra coisa.

**O que o envio nunca faz:** passar pela fila dos avisos; enviar a mais de um endereço; repetir a
tentativa sozinho; escrever em tabela do certame (FR-12562).

## 3. A mensagem

Texto simples, sem marcação e sem anexo.

**Assunto:** `[GPS] Mensagem de teste — <endereço público do sistema>`

**Corpo:**

```
Esta é uma mensagem de teste do GPS, o sistema de processos seletivos.

Você a pediu na página "Diagnóstico do ambiente", em 24/12/2026 às 10:11.
Ambiente: produção — selecao.exemplo.ifes.edu.br
Referência do teste: K7M2Q9XA

Ela prova que o servidor de correio aceitou o envio. Para registrar que ela
chegou, volte à página e informe o recebimento: se estava na caixa de entrada
ou no lixo eletrônico.

Se você não pediu este teste, avise a administração do sistema. Esta mensagem
não dá acesso a nada, e não pede resposta.
```

| A mensagem traz | A mensagem não traz |
|---|---|
| o sistema e o ambiente | link, de qualquer espécie (FR-12543) |
| o instante do pedido | o veredito, o nome de uma verificação ou o endereço de um servidor |
| a referência, que a página também mostra | segredo |
| o que fazer depois | dado de candidato, de Edital ou de outra pessoa da equipe |

O endereço público aparece como texto, e não como link. A referência não é segredo: serve para a
pessoa reconhecer qual teste é, e não confirma nada sozinha.

## 4. O desfecho do envio

| O servidor | `envio` | `recusa` | Na tela |
|---|---|---|---|
| aceitou a mensagem | `aceita` | — | "Aceita pelo servidor em DD/MM, HH:MM." |
| recusou a conta ou a senha | `nao-aceita` | `autenticacao` | "Não aceita: o servidor recusou a conta do sistema." |
| recusou o remetente | `nao-aceita` | `remetente` | "Não aceita: o servidor recusou o remetente." |
| recusou o destinatário | `nao-aceita` | `destinatario` | "Não aceita: o servidor recusou o destinatário." |
| não respondeu à conexão | `nao-aceita` | `conexao` | "Não aceita: não foi possível conectar ao servidor." |
| não respondeu no tempo | `nao-aceita` | `tempo-esgotado` | "Não aceita: o servidor não respondeu em 10 segundos." |
| outro erro | `nao-aceita` | `outra` | "Não aceita: o envio falhou. O detalhe está no registro do servidor." |

A resposta crua do servidor de correio **não é guardada nem escrita em lugar nenhum**: o log
recebe a classe do erro, o ponto do código em que ele nasceu e, quando há, o código numérico da
resposta (FR-12563).

*Revisto na implementação, em 24/12/2026.* A primeira redação mandava a resposta crua ao log, sem a
senha. A `222` fixou, depois, que nenhum log do diagnóstico leva a mensagem de uma exceção, porque
ela repete a conta técnica e o endereço de quem ia receber; a mensagem de teste segue a mesma
regra, que é a mais estrita das duas.

## 5. O recebimento

`POST administracao-do-ambiente/mensagens-de-teste/<uuid>/recebimento`, com a resposta num campo de
valores fechados.

| Resposta | `recebimento` | Degrau 4 |
|---|---|---|
| "Chegou à caixa de entrada" | `caixa-de-entrada` | operacional, nível "confirmado por pessoa" |
| "Chegou ao lixo eletrônico" | `lixo-eletronico` | atenção |
| "Não chegou" | `nao-chegou` | falha |

Regras (FR-12547, FR-12548):

- só quem pediu a mensagem;
- só mensagem `aceita`;
- só dentro dos 7 dias;
- pode ser informado de novo, e vale o último;
- cada registro grava um evento na trilha;
- valor fora dos três é recusado, sem gravar.

## 6. A validade

Um teste vale por 7 dias a contar do pedido (FR-12546). Depois disso:

- os degraus três e quatro voltam a "não verificado", com "O último teste foi em DD/MM/AAAA.";
- o recebimento não pode mais ser informado;
- a linha continua no histórico até os 90 dias.

## 7. A norma

A mensagem de teste é a décima terceira situação da `FR-084` da `010` (FR-12561, D-017). O módulo
que a envia declara a data da revisão, e o guardião das situações de mensagem ganha:

- o par do módulo e da situação, na lista declarada;
- o teste que confere, na norma escrita, a revisão desta feature, a data, "**treze**", e a redação
  anterior preservada, a que dizia "**doze**".
