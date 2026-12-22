# Contrato: portal

## "Sua inscrição" — `GET portal:inscricao`

- O rótulo é "Telefone", com a marca de obrigatório. A palavra "opcional" não aparece (UX-2700).
- Logo abaixo do campo, uma frase de finalidade, sempre visível (FR-11019, UX-2701):
  "A comissão usa este número para falar com você sobre esta seleção."
- O campo é obrigatório para o navegador (`required`), e continua com a máscara.
- O campo pede o número nacional (`autocomplete="tel-national"`) e aceita vinte caracteres: o número
  colado com `+55` cabe inteiro, e a máscara o devolve sem o código do país.
- **Valor do campo**: o telefone do rascunho; se vazio, o ponto de partida (ver `data-model.md`).
- **Nunca**: o telefone de outra identidade, ainda que com o mesmo CPF (FR-11012).

## "Sua inscrição" — `POST portal:inscricao`

| Entrada | Resultado |
|---|---|
| telefone inválido (qualquer `acao`) | fica na tela; nada é gravado; o digitado volta ao campo (FR-11008) |
| `acao=guardar`, telefone vazio ou válido | grava e volta à tela, como hoje (FR-11002) |
| seguir, telefone válido | grava e vai à revisão |
| seguir, telefone vazio | **grava o resto**, fica na tela, recusa junto ao campo, foco no campo (FR-11003) |

Mensagens (UX-2702):

- vazio ao seguir: "Informe seu telefone com DDD, como (27) 99999-0000."
- inválido: "Confira o telefone: informe o DDD e o número, como (27) 99999-0000."

Nenhuma das duas diz "deixe em branco".

## Revisão — `GET portal:revisao`

- A linha "Telefone" aparece sempre em "Seus dados": o número, ou "Falta informar." com o link
  "Informar em Sua inscrição", que leva ao campo (FR-11004).
- Sem telefone válido, a revisão mostra a recusa e **não** oferece o formulário de envio.
- As demais pendências (documentos, Requerimento, teto, prazo, Retificação) ficam como estão.

## O comando — `enviar_inscricao`

| Código | Status | Quando | Frase |
|---|---|---|---|
| `phone_required` | 422 | a inscrição não tem telefone válido | "Falta informar um telefone válido em Sua inscrição." |

- Vem depois de `birth_date_required` e antes de `missing_required_documents` (FR-11005).
- Vale para todo chamador (FR-11001).
- Nada é gravado: a inscrição continua rascunho, com a mesma revisão.

## Comprovante

Não muda (FR-11017). A linha do telefone continua aparecendo quando a inscrição o tem.

## O que continua sem telefone

A confirmação por e-mail, os avisos, a área pública e tudo o que se publica (FR-11020).
