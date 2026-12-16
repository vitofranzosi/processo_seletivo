# Contrato das telas (191)

O que cada tela promete ao candidato. Os testes verificam estes pontos.

## `GET /inscricoes/` — Minhas inscrições (`portal:inscricoes`)

| Situação | Resposta |
|---|---|
| Sem pendência | 200, a lista |
| Com pendência, primeira abertura do acesso | 302 para `portal:identificacao` da pendência da FR-9322; grava a marca do acesso |
| Com pendência, marca já gravada | 200, a lista com `section.pendencias-de-identificacao` antes dos cartões |
| `?todas=1` | 200, a lista; grava a marca |

O bloco do topo tem, por pendência: o processo, o Edital, o prazo e o link "Enviar documento de
identificação" para a tela da pendência. O cartão pendente tem o selo `atencao` "Confirme sua
identidade" e a ação principal "Enviar documento de identificação".

## `GET /inscricoes/<id>/identificacao/` — tela da pendência (`portal:identificacao`)

Continua 404 para quem não é titular (FR-9325). Grava a marca do acesso.

| Situação | O que a tela mostra |
|---|---|
| Pendente | `section.acao-da-pessoa` primeiro, com `h2` "➜ Confirme sua identidade", o motivo da FR-9300, a instrução do Edital, o prazo e o formulário; depois "Por que isso aconteceu" (FR-9302, FR-9303) |
| Pendente e a `190` admite cancelar | também `section.sair-pelo-cancelamento`, com o link `portal:cancelar-inscricao` "Cancelar esta inscrição" (FR-9330, FR-9331) |
| Documento recebido | `section.situacao-da-identificacao` neutra "Documento recebido"; o formulário de substituição continua dentro do prazo |
| Prazo vencido sem documento | `section.situacao-da-identificacao` neutra com o prazo encerrado |
| Caso dissolvido | `section.situacao-da-identificacao` neutra com `NADA_A_ENVIAR`; sem motivo e sem cancelamento |
| Documento reaproveitado | `section.situacao-da-identificacao` neutra |
| Qualquer | link "Ver todas as minhas inscrições" para `portal:inscricoes?todas=1` |

Nenhum estado mostra Perfil, protocolo, e-mail, nome, data ou quantidade de outra inscrição, nem as
palavras da UX-1161.

## `GET /inscricoes/<id>/comprovante` — comprovante

O aviso "Há uma ação de identificação para esta inscrição. Ela não cancela o envio." termina com o
link "Ver a ação de identificação e o prazo" (FR-9305).

## `GET /meus-dados` — Seus dados

O campo `#data_nascimento`, quando editável, tem `data-data`, `data-calendario`, `data-minima` e
`data-maxima` (ISO) e carrega `portal/data.js`. Somente leitura, não tem `data-calendario`. O resto do
campo é o da `180`: `type="text"`, `inputmode="numeric"`, `autocomplete="bday"`, a dica e a recusa.

## `data.js`

- Digitação: `07031998` → `07/03/1998`; `07/03/1998` → `07/03/1998`; `1998-03-07` e `7/3/1998` →
  `07/03/1998`.
- Ícone de calendário dentro do campo, à direita, como nos campos de data da gestão, com o nome
  acessível "Escolher no calendário"; criado pelo script.
- `<dialog class="calendario">`: passos década → ano → mês → dia, com o título "Escolha o ano",
  "Escolha o mês" ou "Escolha o dia" e uma região `aria-live` que anuncia a escolha.
- Datas fora de `[data-minima, data-maxima]` desabilitadas.
- Escolher o dia preenche o campo, fecha o diálogo e devolve o foco ao campo. "Fechar" e `Esc` não
  alteram o campo.
