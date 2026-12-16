# Contratos: os atos dos comunicados

Todos os atos de escrita passam por `comando_de_comunicado` (research T-005), nesta ordem:

1. transação;
2. trava do Processo, no escopo;
3. autorização;
4. `aceita_comunicado`;
5. chave de disponibilidade;
6. idempotência.

As recusas são `DomainError` com `code` estável, que a tela traduz. Fora do escopo, a resposta é sempre
404.

## Recusas comuns

| Código | Quando | HTTP |
|---|---|---|
| (404) | Edital ou rascunho fora do escopo; chave desligada nas rotas da gestão | 404 |
| `sem_permissao` | no escopo, sem a capacidade (conforme o inventário da `033`) | 403 |
| `comunicado_indisponivel` | Edital ainda não publicado | 409 |
| `comunicado_em_edital_cancelado` | Edital ou Processo `CANCELADO` | 409 |

## criar_rascunho

**Entrada**: `edital_id`, `idempotency_key`. **Capacidade**: elaborar.

**Efeito**: um `RascunhoDeComunicado` vazio, `revisao = 1`, com o evento
`COMUNICADO_RASCUNHO_CRIAR`.

**Saída**: o id do rascunho.

## gravar_rascunho

**Entrada**: `rascunho_id`, `revisao_lida`, `titulo`, `texto`, `autoridade_id?`, `motivo_do_sem_efeito?`.
**Capacidade**: elaborar.

**Efeito**: `UPDATE` condicionado à revisão (T-012), sem trilha.

**Saída**: a nova revisão e os **avisos** de `problemas()`: limite, vazio, caractere sem grafia e CPF,
cada um com campo e linha.

**Recusas**:

- `rascunho_alterado` (409), com `alterado_por` e `alterado_em` da gravação que ganhou;
- `rascunho_encerrado`, se descartado ou publicado.

Gravar **não** recusa por CPF nem por caractere. Só avisa (FR-9454, FR-9462).

## descartar_rascunho

**Entrada**: `rascunho_id`, `idempotency_key`. **Capacidade**: elaborar.

**Efeito**: `situacao = DESCARTADO`, `descartado_por` e `descartado_em`, com o evento
`COMUNICADO_RASCUNHO_DESCARTAR`.

**Disponível também** com o Edital cancelado (FR-9457). É a única escrita que a recusa de estado não
alcança.

## preparar_substituto

**Entrada**: `comunicado_id`, `motivo`, `idempotency_key`. **Capacidade**: elaborar.

**Efeito**: um rascunho com título e texto do alvo, `alvo` e motivo.

**Recusas**:

- `comunicado_ja_sem_efeito`;
- `alvo_so_sem_efeito` (FR-9446);
- `motivo_invalido` (fora de 10 a 1.000 caracteres).

## desligar_do_alvo

**Entrada**: `rascunho_id`, `revisao_lida`. **Capacidade**: elaborar.

**Efeito**: zera `alvo` e `motivo_do_sem_efeito` juntos (a `ck_rascunho_motivo` exige os dois ao mesmo
tempo) e incrementa a revisão. O rascunho segue como comunicado comum, com o texto que já tinha. Sem
trilha, como toda gravação de rascunho.

**Quando**: é a saída da FR-9458, oferecida quando o alvo já foi tornado sem efeito por outro ato. Também
serve para desistir da substituição e aproveitar o texto.

**Recusas**: `rascunho_alterado`; `rascunho_encerrado`; `rascunho_sem_alvo`.

## Só tornar sem efeito: sem rascunho

O caminho sem substituto **não grava rascunho**. Nada há para escrever: o texto é gerado do alvo e do
motivo. Assim ninguém precisa da capacidade de elaborar para seguir o caminho, e não sobra rascunho que só
quem elabora poderia descartar (FR-9410, FR-9442).

**O texto gerado**:

- título: "Fica sem efeito o Comunicado nº N";
- texto: "Fica sem efeito o Comunicado nº N, «título», publicado em dd/mm/aaaa. Motivo: …".

### previa_do_sem_efeito

**Entrada**: `comunicado_id`, `motivo`. **Capacidade**: publicar. É leitura, sem escrita.

**Saída**: a mesma da `previa`, com o texto gerado. A assinatura cobre o alvo, o motivo, a autoridade, o
número e a data (T-006).

**Recusas**: `comunicado_ja_sem_efeito`; `alvo_so_sem_efeito`; `motivo_invalido`.

### publicar_sem_efeito

**Entrada**:

- `comunicado_id` e `motivo`;
- `assinatura_da_previa`;
- `declaracao_marcada`;
- `autoridade_id`;
- `idempotency_key`.

**Capacidade**: publicar.

**Sequência**: a de `publicar`, sem o passo do rascunho, com `so_sem_efeito = true`. O motivo passa pela
mesma conferência de caractere e de CPF que o texto.

## previa

**Entrada**: `rascunho_id`. **Capacidade**: elaborar **ou** publicar. É leitura, sem escrita.

**Saída**:

- o PDF de prévia, com `marca="PRÉVIA"`;
- o item como apareceria em "Edital e documentos";
- o número que receberia;
- os avisos de `problemas()`;
- os endereços que ficam sem link no PDF (FR-9422);
- a **assinatura da prévia** (T-006).

## publicar

**Entrada**:

- `rascunho_id`;
- `assinatura_da_previa`;
- `declaracao_marcada`, que tem de ser `true`;
- `autoridade_id`;
- `idempotency_key`.

**Capacidade**: publicar.

**Sequência** (uma transação, sob a trava do Processo, FR-9434):

1. **Rascunho**: existe, é deste Edital e está em `RASCUNHO` (o `publicar_sem_efeito` pula este passo).
2. **Conteúdo**: título, texto e motivo válidos, ou recusa:
   - `titulo_invalido`, `texto_invalido`;
   - `caractere_sem_grafia` (com o caractere e a linha);
   - `comunicado_com_cpf` (com a linha e o número mascarado).
3. **Autoridade**: habilitada e vigente na unidade, no instante, ou `autoridade_nao_habilitada`.
4. **Alvo**, quando há (o mesmo Edital é garantido também pela FK composta):
   - não tornado sem efeito, ou `comunicado_ja_sem_efeito`, nomeando o ato;
   - não `so_sem_efeito`, ou `alvo_so_sem_efeito`.
5. **Número**: `max + 1`.
6. **Assinatura**: recomposta e comparada; a diferença recusa com `previa_desatualizada`.
7. **Declaração**: marcada, ou `declaracao_ausente`.
8. **Documento**: composto com `estrito=True` e `com_links=True`. Uma falha recusa com
   `composicao_falhou`, e nada é gravado (FR-9455).
9. **Gravação**: o `Comunicado`, com os resumos, a autoridade e a unidade congeladas, a declaração e
   `processo_encerrado`; e o `publicado_como` no rascunho.
10. **Trilha**: `COMUNICADO_PUBLICAR`, com número, resumos, autoridade, alvo, motivo e
    `processo_encerrado`, sem o texto.

**Saída**: o comunicado (id, número). A repetição pela mesma chave devolve o mesmo comunicado
(FR-9451). Um `IntegrityError` de número ou de alvo vira 409.

## Leituras

| Leitura | Quem | O quê |
|---|---|---|
| `publicos_do_edital(edital, agora)` | portal: lista, página, PDF | a única leitura pública (T-019): número, título, data, autoridade, situação; sem os bytes |
| `documento_publico(edital, numero)` | rota do PDF | os bytes gravados, com ETag = `documento_hash` |
| `do_centro(edital, ator)` | cartão do Centro | os três mais recentes, o total, os rascunhos se o ator os vê |
| `da_gestao(edital, ator)` | página dos comunicados | rascunhos em `RASCUNHO` e todos os publicados |
| `detalhe(comunicado, ator)` | detalhe | o ato, a situação, a declaração, as ações do papel |
| `do_relatorio(edital)` | Relatório do Edital e PDF | documentos com resumo, endereço e situação |

## Rotas

| Rota | Nome | Acesso |
|---|---|---|
| `/gestao/editais/<uuid>/comunicados/` | `interface:comunicados` | elaborar ou publicar |
| `/gestao/editais/<uuid>/comunicados/novo` (POST) | `interface:comunicado-novo` | elaborar |
| `/gestao/editais/<uuid>/comunicados/rascunhos/<uuid>/` | `interface:comunicado-rascunho` | GET: elaborar (edita) ou publicar (lê). POST com `acao=previa` (elaborar: grava e mostra a prévia) ou `acao=publicar` (publicar), numa página só (UX-1206) |
| `…/rascunhos/<uuid>/previa.pdf` | `interface:comunicado-previa-pdf` | elaborar ou publicar; `no-store` |
| `…/rascunhos/<uuid>/descartar` (POST) | `interface:comunicado-descartar` | elaborar |
| `/gestao/editais/<uuid>/comunicados/<n>/` | `interface:comunicado` | elaborar ou publicar |
| `/gestao/editais/<uuid>/comunicados/<n>/sem-efeito` | `interface:comunicado-sem-efeito` | elaborar (substituto) ou publicar (só sem efeito, com a prévia e a publicação na mesma página) |
| `/selecoes/<edital>/comunicados/<n>/` | `portal:comunicado` | público |
| `/selecoes/<edital>/comunicados/<n>/documento.pdf` | `portal:comunicado-documento` | público, bytes gravados |

A forma exata do segmento público do Edital segue a de `portal:prorrogacao-da-validade`
(`portal/urls.py:242-247`). Cada `raise Http404` novo ganha linha em
`specs/033-navegacao-por-capacidade/inventario-das-negativas.md`.
