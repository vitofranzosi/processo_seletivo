# Contrato: telas e mensagens

## Gestão: Recuperar o acesso (nova)

`GET` e `POST` em `/gestao/apoio-ao-atendimento/pessoas/<conta>/recuperar`, nome `interface:apoio-recuperar`. Resposta privada, sem cache.

| Quem | Resposta |
|---|---|
| Sem `apoio:consultar`, ou sem `recuperacao:pedir` nem `recuperacao:aprovar` | 403 |
| Conta fora do alcance da unidade | 404, igual à inexistente |
| Os demais | a página |

**O que a página mostra**, pela situação:

| Situação | Conteúdo |
|---|---|
| Não cabe recuperar | por quê, e o que a pessoa faz |
| Nenhuma em aberto | os pedidos anteriores, se houver, e o formulário de um novo |
| À espera | o pedido, os fatos, "Aprovar" para quem pode e não pediu, e "Encerrar" |
| Aprovada | até quando vale, e "Encerrar" |
| Terminadas | as anteriores, com data, hora e autor de cada passo |

**Atos**, pelo campo `acao`:

| `acao` | Campos | Permissão | Recusas, na própria página, com os campos preservados |
|---|---|---|---|
| `pedir` | `email`, `prova`, `recebido_em`, `motivo`; `requerimento` (240) | `recuperacao:pedir` | e-mail inválido; "já é desta conta: a pessoa pode entrar por ele"; "este e-mail não pode ser usado, peça outro"; prova ou motivo em falta; data futura; já há pedido em aberto |
| `aprovar` | `recuperacao` | `recuperacao:aprovar` | quem pediu não aprova (403); já decidida; a conta deixou de caber |
| `encerrar` | `recuperacao`, `motivo` | qualquer das duas | motivo em falta; já efetivada, com a hora |

Ato aceito redireciona para a página. `recuperacao` diz sobre qual o ato recai: o de uma página antiga não alcança outra.

**Textos fixos**: "O pedido não suspende prazo nem reserva vaga." · "Ao entrar pelo e-mail novo, todos os e-mails de hoje saem da conta." · "Só o requerimento assinado se anexa. Cópia de documento, nunca: se a pessoa mandou, apague." (240) · "Não escreva e-mail, CPF nem telefone no motivo."

**Quando não cabe**

| Caso | Texto |
|---|---|
| Sem inscrição, só começada, ou todas canceladas | "Não há inscrição enviada a recuperar. A pessoa pode entrar com outro e-mail e começar de novo." |
| O mesmo, com outra conta de mesmo CPF ao alcance | "Não há inscrição enviada nesta conta. Há outra com o mesmo CPF: veja se é nela que a pessoa se inscreveu", com o link |
| Inscrição noutra unidade | "Esta conta não pode ser recuperada por esta página. Leve o caso à direção da unidade." O texto não diz que há outra unidade (EC-1 da `236`) |

## Gestão: telas alteradas

- **Página da pessoa**: "Perdeu todos os e-mails? Recuperar o acesso", junto de "Consegue entrar no portal?", a quem tem uma das duas permissões; e "Reenviar a confirmação a" com o endereço que será usado.
- **Página do aviso**: o endereço para onde a mensagem foi, e não o da confirmação, quando diferem.
- **Ficha da inscrição**: o rótulo "E-mail" vira "E-mail na inscrição". A do CPF coincidente fica: a coluna já se chama "Dados declarados".

## Portal: telas alteradas

| Tela | O que muda |
|---|---|
| Comprovante e Minhas inscrições | o convite do segundo e-mail, um trecho só para as duas, depois do que a pessoa veio ver e sem cor de aviso |
| Minhas inscrições, vazia | "Já se inscreveu com outro e-mail? Entre com ele. Se o perdeu, fale com…" |
| Código de acesso | "Não abre mais este e-mail?", com os três caminhos |
| Participação anterior | com recuperação aprovada: "A instituição aprovou este e-mail para uma conta que já existe. Para entrar nela, confirme o CPF da inscrição." |
| Remover e-mail | "Quem estiver com a conta aberta em outro aparelho precisará entrar de novo." |

Sessão encerrada é igual a sessão ausente: cada página responde como já responde a quem não entrou. O comprovante e a convocação levam à entrada e voltam; a lista e a conta levam à entrada.

## Mensagens

| Mensagem | Quando | A quem | O que diz |
|---|---|---|---|
| **Pedido de recuperação** (nova) | registrado o pedido | todos os e-mails da conta | "Pediram para trocar o e-mail da sua conta por an•••@…. Nada mudou ainda. Se não foi você, fale agora com…" |
| **Mudança no acesso** (existe) | efetivada | todos os que saíram | "A sua conta passou a abrir por an•••@…. Este endereço não a abre mais e não receberá outros avisos dela. Se não foi você, fale agora com…. Para desfazer, será preciso provar quem você é." |

Nenhuma traz link que altere algo.
