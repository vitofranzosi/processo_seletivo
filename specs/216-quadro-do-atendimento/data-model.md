# Data model: O quadro do atendimento à convocação (216)

**Nenhuma tabela, coluna ou migration.** Tudo abaixo é valor em memória, derivado do que já existe.

## `Atendimento` — grupo e passo de uma convocação vigente

`classificar(linha)` lê a linha da leitura do recorte, com `resposta` anotada. A primeira condição que vale decide:

| # | Condição | Grupo | Passo |
|---|---|---|---|
| 1 | renúncia à espera de registro, mesmo depois do aceite | `individual` | `renuncia` |
| 2 | com desfecho | `decidida` | `decidida` |
| 3 | sem comunicação enviada com sucesso | `nao_iniciado` | `comunicar` |
| 4 | vencida e alcançada pelo lote (`resposta.entra_no_lote`) | `sem_envio` | `registrar` |
| 5 | vencida, documento a conferir | `individual` | `conferir` |
| 6 | vencida, pronta | `individual` | `pronta` |
| 7 | vencida, as demais | `individual` | `decidir` |
| 8 | prazo correndo ou sem vencimento, documento a conferir | `em_curso` | `conferir` |
| 9 | idem, pronta | `em_curso` | `pronta` |
| 10 | idem, com "não se aplica" a refazer | `em_curso` | `refazer` |
| 11 | idem, com documento pendente | `em_curso` | `pendencia` |
| 12 | idem, faltando documento obrigatório | `em_curso` | `documentos` |
| 13 | idem, faltando só o Requerimento | `em_curso` | `requerimento` |
| 14 | idem, as demais | `em_curso` | `resposta` |

**A renúncia vem antes do desfecho** (linha 1), como no passo de hoje (`208`): quem renunciou depois do aceite tem os dois, e o
que falta é registrar. A FR-12101 da spec é ajustada nessa ordem.

**Um passo principal, e os filtros a que a pessoa atende.** Quem ainda não foi comunicado pode já ter documento aproveitado da
inscrição a conferir, e a providência de conferir o conta hoje. O passo mostrado é `comunicar`; o filtro `conferir` também o
acha. O mesmo vale para `pronta`. Nos demais casos, o filtro é o do passo.

*Trabalho da comissão* em `em_curso` (FR-12104): `conferir`, `pronta` e `refazer`.

### Quem conta cada providência

| Providência ou linha do índice | Consulta |
|---|---|
| Registrar a renúncia | passo `renuncia` |
| Conferir os documentos de N | passo `conferir`, recorte inteiro |
| Registrar o desfecho de N prontas | passo `pronta`, recorte inteiro |
| Decidir, uma a uma, N vencidas | passo `decidir` |
| Registrar o não atendimento de N | grupo `sem_envio` |
| Comunicar N | seção "Mensagens que ainda não saíram", como hoje |
| Índice: vencidas a decidir uma a uma | grupo `individual`, passos `conferir`, `pronta` e `decidir` (sem as renúncias) |
| Índice: aguardando resposta | grupo `em_curso` |
| Índice: com pendência | grupo `em_curso`, filtro de documento pendente |
| Índice: aguardando o envio dos documentos | passo `documentos` |
| Índice: com documento a conferir | passo `conferir`, recorte inteiro |
| Índice: prontas para o desfecho | passo `pronta`, recorte inteiro |
| Índice: com desfecho | grupo `decidida` |

Contando uma pessoa só, o destino é a página dela.

## `SinalDoItem` — a situação de um item na linha

| Sinal | De onde | Conta como falta no cabeçalho |
|---|---|---|
| `nao_enviado` | obrigatório, sem condição, a apresentar | sim |
| `facultativo` | facultativo, a apresentar | não |
| `a_verificar` | obrigatório sob condição, a apresentar | não |
| `enviado` | recebido, enviado pela pessoa nesta chamada | não |
| `reenviado` | complementado | não |
| `aproveitado` | recebido, por referência à inscrição ou a outra chamada | não |
| `pendente` | conferido como pendente | não; conta como pendente |
| `conforme` | conferido como conforme | não |
| `nao_se_aplica` | conferido como não se aplica | não |
| `nao_exigido` | fora da lista da pessoa | não |
| `sem_registro` | lista incompleta por falha (`INDETERMINADA`) | não |

Requerimento: `nao_enviado` (não começado), `comecado` e `enviado`. No cabeçalho, os dois primeiros contam como não enviado.

O pendente que a pessoa **nunca enviou** (a comissão o deu por pendente sem arquivo) mostra `pendente`, com *"não enviado"* na
palavra. Conta nas duas contagens, e entra no filtro de quem não enviou.

## `Consulta` — o que o endereço diz

| Campo | Valores | Inválido |
|---|---|---|
| `grupo` | os cinco, ou vazio | ignora, com aviso |
| `passo` | um ou mais | ignora os desconhecidos, com aviso |
| `entrega` | `tudo`, `parte` | ignora, com aviso |
| `falta` | chave de documento | ignora, com aviso, se nenhuma pessoa do grupo a tem |
| `pendente` | `qualquer`, ou chave de documento | como `falta` |
| `requerimento` | `enviado`, `nao_enviado`, `comecado` | ignora, com aviso |
| `q` | texto | aparado; vazio é sem busca |
| `ordem` | vazio, `documentos` | ignora |
| `pagina` | inteiro | mostra a última que existe |

Sem grupo e sem passo: o primeiro grupo com pessoas (FR-12103). Com passo e sem grupo: o recorte inteiro (FR-12124).

**Tudo e parte** (FR-12120): *tudo* é não haver item devido por enviar, nem o Requerimento pedido na convocação.

## `Coluna` e a troca de relação

Uma coluna por `chave` de documento pedido a alguém do grupo, na ordem do Edital, mais a do Requerimento. **O número de colunas
é do grupo inteiro**, antes de filtro e de página; na vista por passo, do recorte. Até sete, matriz; mais que isso, o que
falta; nenhuma, relação simples.

## A conferência do lote

Lida a cada pedido de `previa_dos_vencidos`: pessoas, fundamento, contagem de fora e assinatura do alcance. O resumo assinado do
texto continua o da `125`. *Igual para todas* é cada campo com um valor só entre as alcançadas: vencimento, envio, conjunto de
itens pedidos.

## A razão da vaga (`155`)

`chamadas_em_curso` passa a trazer, por pessoa, `rotulo`, `ate` e `vencido`. O código `CHAMADA_EM_CURSO` fica. `ate` do
impedimento é o menor vencimento entre as que ainda correm, ou nenhum.

## Gravado

Nada novo. Os desfechos, efeitos, apurações e trilhas são os dos comandos de hoje, com o mesmo conteúdo.
