# Matriz: todos os e-mails do GPS

O que cada um registra, onde se lê e o que guarda. A suíte confere que todo tipo do código está aqui (FR-14131).

**Os três registros**

| Registro | O que guarda | Por quanto tempo |
|---|---|---|
| **Envios** (`EnvioDeMensagem`, `235`) | Tipo, endereço, pessoa e inscrição quando há, instante, resultado, código da resposta e identificador. Uma linha por envio | 365 dias; 60 para o endereço que nunca concluiu a entrada |
| **Fila** (`Aviso`, `DestinatarioDoAviso`, `TentativaDeEnvio`, `ResultadoDaTentativa`, `066`) | O mesmo, por tentativa, mais o assunto e o texto. A queda da conexão e a interrupção, na trilha e na própria fila | Sem prazo: é registro de ato |
| **Mensagem de teste** (`MensagemDeTeste`, `224`) | Quem pediu, instante, resultado, classe da recusa e se chegou | 90 dias; o evento na trilha fica |

**Resultados possíveis**: aceita pelo servidor, recusada, não saiu (inclusive por falta de conexão) e não se sabe. Nunca "entregue" nem "lida".

## Pelo registro de envios

| Tipo | Mensagem | Para quem | Onde se lê | Guarda o texto? | Lacuna antes da `239` |
|---|---|---|---|---|---|
| `CODIGO_DE_ACESSO` | Código para entrar, acrescentar e-mail, cancelar ou renunciar | Quem pediu | Apoio: pessoa, ou e-mail sem conta | **Nunca**: levaria o código | — |
| `MUDANCA_NO_ACESSO` | E-mail acrescentado, removido ou trocado; conclusão da recuperação de acesso | O principal; na conclusão, os que saíram da conta | Apoio: pessoa | Não | — |
| `PEDIDO_DE_RECUPERACAO` | Pediram para trocar o e-mail da conta | Todos os e-mails da conta | Apoio: pessoa | Não | — |
| `CONFIRMACAO_DA_INSCRICAO` | Comprovante do envio | E-mail principal | Apoio: pessoa e ficha; portal | Não; o comprovante está no portal | L-5 |
| `AVISO_DE_CANCELAMENTO` | A inscrição foi cancelada | Todos os e-mails da conta | Apoio: pessoa | Não | — |
| `RECIBO_DA_RENUNCIA` | Recibo da renúncia à vaga | Todos os e-mails da conta | Apoio: pessoa | Não; o comprovante está no portal | — |
| `RENUNCIA_SEM_EFEITO` | A renúncia deixou de valer | Todos os e-mails da conta | Apoio: pessoa | Não | — |
| `CONVOCACAO` | Convocação por mensagem individual | A pessoa convocada | Apoio: pessoa; tela da convocação | Não; guarda qual modelo a compôs | — |
| `CPF_COINCIDENTE_A_EQUIPE` | Há um novo caso de CPF coincidente | Presidência ou Gestores | Apoio: página da equipe | Não | **L-1** |
| `CONVITE_PARA_ACOMPANHAR` | Convite para acompanhar as inscrições | Quem foi convidado | "Quem acompanha as inscrições", só o último aceito | Não | **L-2** |
| `CODIGO_PARA_ACOMPANHAR` | Código de quem acompanha | Quem foi convidado | Não aparece; a própria pessoa lê na hora se não saiu | **Nunca** | **L-3** |

## Pela fila dos avisos

Todas guardam o assunto e o texto, e se leem na página do aviso e, desde a `239`, no Apoio. A lacuna **L-4**, a falta de conexão, valia para todas.

| Origem | Mensagem | Para quem | Onde se lê |
|---|---|---|---|
| `RESULTADO` | Há resultado publicado | Quem a publicação considerou | Aviso; Apoio: pessoa |
| `CHAMADA` | Há chamada publicada | Os chamados | Aviso; Apoio: pessoa |
| `CONVOCACAO` | A convocação foi publicada | Cada convocado | Aviso; tela da convocação; Apoio: pessoa |
| `PENDENCIA` | Há documento da convocação para revisar | Quem tem pendência | Aviso; Apoio: pessoa |
| `LEMBRETE` | O prazo da convocação está acabando | Quem ainda precisa agir | Aviso; Apoio: pessoa |
| `RECEBIMENTO` | Recebemos o que você enviou | Quem completou a entrega | Aviso; Apoio: pessoa |
| `DESFECHO` | Há resultado da convocação | A pessoa | Aviso; Apoio: pessoa |
| `AGENDA` | O horário da pessoa na Etapa | Cada pessoa agendada | Aviso; Apoio: pessoa, sem o endereço da sala |
| `PASSO` | O passo de uma Etapa restrita | As listas alcançadas | Aviso; Apoio: pessoa |
| `COINCIDENCIA` | Acompanhamento, decisão ou revisão do CPF coincidente | Os candidatos do caso | Aviso; Apoio: pessoa |
| `SUSPENSAO` | As inscrições foram suspensas | Quem tem rascunho ou inscrição | Aviso; Apoio: pessoa |
| `RETOMADA` | As inscrições voltaram | Quem tem rascunho | Aviso; Apoio: pessoa |
| `PROGRAMACAO` | A programação de entrevistas | Quem avalia | Aviso; Apoio: página da equipe |

## Pela mensagem de teste

| Mensagem | Para quem | Onde se lê | Guarda o texto? |
|---|---|---|---|
| Mensagem de teste do ambiente (`224`) | O Administrador que a pediu | Diagnóstico do ambiente; trilha | Não |

## O que não é e-mail do GPS, ou não envia

- `sendtestemail`, do Django, no terminal do servidor: ferramenta da infraestrutura, sem rastro no banco (EC-6).
- A sonda de correio do diagnóstico: abre e fecha a conexão, sem mensagem.
- Resultado definitivo de recurso e Retificação do Edital: **não geram e-mail**, por regra anterior.

## O que continua de fora, depois da `239`

| O que | Por quê |
|---|---|
| Entregue ou lida | O GPS não tem como saber. Só o código digitado prova o recebimento |
| Se o próprio registro falhar, a mensagem sai e fica só a linha de erro no log | Barrar o envio impediria a entrada de todos (EC-1) |
| O histórico dos convites não tem tela | Está no banco, para quem opera. A tela dos convites já diz se o último saiu |
| O registro da mensagem de teste não guarda o identificador | A página pede que a pessoa diga se chegou, o que vale mais |
