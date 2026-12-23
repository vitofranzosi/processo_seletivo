> **Cópia do contrato v1 congelado na H17 do ifes-ads**, em
> `ifes-ads/docs/agentes/execucoes/H17-funil-de-conversao-do-processo-seletivo/contrato-api.md`.
> Quem muda o contrato muda lá e recopia aqui. Uma mudança só entra como `versao: 2`, com um período em que as
> duas versões são aceitas. Onde o texto abaixo diz "spec `210`", é esta spec.

# Contrato v1 — API de eventos de conversão (ifes-ads ← GPS)

Este contrato é a fonte única do acordo entre o ifes-ads (H17) e o processo seletivo (spec `210` do GPS). A spec do GPS guarda uma cópia literal, marcada como cópia, e a fonte é o arquivo da H17. Ele **congela** com a aprovação do plano da H17. Depois disso, qualquer mudança exige uma nova versão (`versao: 2`) e um período em que as duas versões são aceitas.

## Visão geral

- Comunicação **de servidor para servidor**, só por HTTPS e só a partir do IP do servidor do GPS.
- **Um evento por requisição.**
- **Quem envia é o GPS**, por um processo agendado, fora da transação de quem pratica o ato. Uma falha aqui nunca afeta inscrição, convocação ou desfecho.
- **Eventos repetidos não têm efeito:** o mesmo `id_evento` enviado de novo é aceito sem alterar nada. O GPS pode tentar de novo sem medo.
- **A ordem não importa:** o ifes-ads aceita eventos em qualquer sequência.

## Requisição

```
POST /api/v1/processo-seletivo/eventos/
Content-Type: application/json; charset=utf-8
X-IfesAds-Cliente: processo-seletivo
X-IfesAds-Timestamp: 1766487790
X-IfesAds-Assinatura: v1=5f0c…(64 hexadecimais)
```

- `X-IfesAds-Timestamp`: o horário **do envio desta requisição**, em segundos desde 1970-01-01 UTC. Não é o horário do ato. Cada nova tentativa leva o horário dela.
- `X-IfesAds-Assinatura`: `v1=` seguido de `hex(HMAC-SHA256(segredo, timestamp + "." + corpo_bruto))`. O corpo é assinado byte a byte, exatamente como foi enviado.
- O corpo tem no máximo **32 KiB**.

### Validação no ifes-ads, nesta ordem

1. Integração ligada (segredo atual configurado). Senão: `503 integracao_desligada`.
2. Corpo dentro do limite. Senão: `413 corpo_grande_demais`.
3. `|agora − timestamp| ≤ 300 s`. Senão: `401 horario_fora_da_janela`.
4. Assinatura válida com o segredo atual **ou** com o anterior, se configurado, comparada em tempo constante. Senão: `401 assinatura_invalida`.
5. Corpo em JSON válido e conforme o tipo. Senão: `400 payload_invalido`, só com os **nomes** dos campos inválidos.
6. `id_evento` inédito. Senão: `200 ja_recebido`, sem nenhum efeito.

## Corpo: campos comuns

| Campo | Tipo | Regra |
|---|---|---|
| `versao` | inteiro | `1` |
| `id_evento` | UUID | **estável para o mesmo fato**: o GPS deriva sempre o mesmo valor para o mesmo ato (ver cada tipo) |
| `tipo` | texto | um dos cinco abaixo |
| `ocorrido_em` | data e hora ISO 8601 com fuso | o instante do ato no GPS |

## Tipos de evento

### `edital_atualizado`

É o retrato do edital, enviado na publicação e em cada mudança de situação ou de título (retificação, encerramento, cancelamento).

```json
{
  "versao": 1,
  "id_evento": "…",
  "tipo": "edital_atualizado",
  "ocorrido_em": "2026-12-22T09:00:00-03:00",
  "edital": {
    "id": "uuid",
    "numero": "12",
    "ano": 2026,
    "titulo": "Processo seletivo para cursos técnicos 2027/1",
    "unidade": "Campus Serra",
    "situacao": "PUBLICADO"
  }
}
```

- `situacao` ∈ {`PUBLICADO`, `ENCERRADO`, `CANCELADO`}.
- O ifes-ads aplica o retrato só se `ocorrido_em` for mais novo que o último aplicado.
- `id_evento` sugerido: UUIDv5 de (`edital.id`, `situacao`, versão publicada).

### `inscricao_enviada`

**É o único tipo com dados pessoais.**

```json
{
  "versao": 1,
  "id_evento": "…",
  "tipo": "inscricao_enviada",
  "ocorrido_em": "2026-12-22T14:03:00-03:00",
  "inscricao": { "id": "uuid", "perfil": { "id": "uuid", "nome": "Técnico em Informática — Serra" } },
  "edital": { "id": "uuid", "numero": "12", "ano": 2026, "titulo": "…", "unidade": "Campus Serra", "situacao": "PUBLICADO" },
  "candidato": {
    "cpf": "12345678909",
    "emails": ["pessoa@exemplo.com", "outro@exemplo.com"]
  }
}
```

- `cpf`: 11 dígitos, sem máscara. Só isso é motivo de `400`. Se o dígito verificador não fechar, a inscrição é aceita e o vínculo usa só os e-mails, porque nenhum lead guarda CPF inválido.
- `emails`: de 0 a 10 endereços, já em minúsculas e sem repetição. São o e-mail da inscrição mais os e-mails confirmados da conta, com o principal primeiro. A lista pode vir vazia, porque uma conta criada por reconciliação pode não ter e-mail confirmado; o CPF é sempre obrigatório. Só a estrutura gera `400`: um valor que não é lista, ou uma lista com mais de 10 itens. Um item que não é texto ou não é um e-mail válido é descartado, e a inscrição é gravada com os demais.
- `edital` vai junto para que o ifes-ads funcione mesmo que o `edital_atualizado` ainda não tenha chegado.
- **Não vão:** nome, data de nascimento, telefone, modalidade de concorrência, documentos e respostas do formulário.
- O ifes-ads usa `cpf` e `emails` **só** para encontrar os leads, dentro da requisição, e não os grava.
- `id_evento` sugerido: UUIDv5 de (`inscricao.id`, `"enviada"`).

### `inscricao_cancelada`

```json
{ "versao": 1, "id_evento": "…", "tipo": "inscricao_cancelada", "ocorrido_em": "…",
  "inscricao": { "id": "uuid" } }
```

`id_evento` sugerido: o `id` do ato de cancelamento.

### `convocada`

Enviado só para a convocação **original** para vaga ou suplência. As correções de uma convocação não geram evento, e a convocação para regularizar também não.

```json
{ "versao": 1, "id_evento": "…", "tipo": "convocada", "ocorrido_em": "…",
  "inscricao": { "id": "uuid" }, "convocacao": { "id": "uuid" } }
```

`id_evento` sugerido: o `id` da convocação.

### `desfecho_da_convocacao`

Enviado para **cada** desfecho, inclusive os que sucedem outro (por exemplo, um aceite seguido de inércia).

```json
{ "versao": 1, "id_evento": "…", "tipo": "desfecho_da_convocacao", "ocorrido_em": "…",
  "inscricao": { "id": "uuid" },
  "desfecho": {
    "id": "uuid",
    "convocacao_id": "uuid",
    "desfecho_anterior_id": null,
    "resultado": "ocupou_vaga",
    "motivo": "aceite"
  } }
```

| Desfecho no GPS | `resultado` | `motivo` |
|---|---|---|
| Aceite | `ocupou_vaga` | `aceite` |
| Regularização | `ocupou_vaga` | `regularizacao` |
| Desistência expressa | `nao_ocupou_vaga` | `desistencia` |
| Não atendimento à convocação | `nao_ocupou_vaga` | `nao_atendimento` |
| Cancelamento de matrícula por inércia | `nao_ocupou_vaga` | `inercia` |
| Indeferimento | `nao_ocupou_vaga` | `outros` |
| Reclassificação | `nao_ocupou_vaga` | `outros` |

- Indeferimento e reclassificação vão como `outros` de propósito, para não revelar modalidade de concorrência.
- O ifes-ads considera vigente, em cada convocação, o desfecho que nenhum outro sucedeu.
- `id_evento` sugerido: o `id` do desfecho.

## Respostas

| Situação | HTTP | Corpo | O que o GPS faz |
|---|---|---|---|
| Evento novo aceito | 202 | `{"situacao": "aceito"}` | marca como entregue |
| `id_evento` já recebido | 200 | `{"situacao": "ja_recebido"}` | marca como entregue |
| Corpo inválido | 400 | `{"erro": "payload_invalido", "campos": ["…"]}` | falha definitiva, com alerta |
| Assinatura inválida | 401 | `{"erro": "assinatura_invalida"}` | falha definitiva, com alerta (credencial errada) |
| Horário fora da janela | 401 | `{"erro": "horario_fora_da_janela"}` | **tenta de novo**, com alerta (relógio) |
| Corpo grande demais | 413 | `{"erro": "corpo_grande_demais"}` | falha definitiva, com alerta |
| Integração desligada | 503 | `{"erro": "integracao_desligada"}` | tenta de novo |
| Outro 5xx, tempo esgotado, sem conexão | — | — | tenta de novo |

- **A resposta não revela se havia lead.** `aceito` significa só "registrado".
- O GPS usa tempo limite de 5 s por chamada.
- Novas tentativas em intervalos crescentes, por até 7 dias. Os intervalos são definidos pela spec `210`.

## Segredo

- Um segredo de pelo menos 32 bytes aleatórios, entregue por canal seguro, nunca por e-mail nem em repositório.
- **Troca do segredo:** o ifes-ads aceita o segredo atual e um anterior. A troca é: (1) configurar o novo segredo como atual no ifes-ads e manter o antigo como anterior; (2) trocar o segredo no GPS; (3) remover o anterior no ifes-ads.

## Ajustes na v1 antes da primeira produção

O contrato congelou com a aprovação do plano. Os ajustes abaixo entraram na própria v1, sem `versao: 2`, porque nenhum dos dois lados tinha ido a produção e não havia eventos gravados. Daqui em diante, vale a regra de versão do início deste documento.

| Data | Ajuste | Impacto no GPS |
|---|---|---|
| 23/12/2026 | CPF com dígito verificador errado é aceito; o vínculo usa só os e-mails | Nenhum no código; atualizar a cópia do contrato |
| 23/12/2026 | Um e-mail inválido na lista é descartado; só a estrutura (não ser lista, ou ter mais de 10 itens) gera `400` | Nenhum no código; atualizar a cópia do contrato |
| 23/12/2026 | A rota passou de `/api/v1/conversoes/eventos/` para `/api/v1/processo-seletivo/eventos/` | Valor de `IFES_ADS_CONVERSOES_URL`, testes e documentação; a assinatura não inclui o caminho |
