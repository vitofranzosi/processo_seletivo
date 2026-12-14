# Data Model — 183 Importação da configuração do Edital por arquivo

**Nenhuma tabela, coluna ou migration nova.** Tudo o que a importação grava cabe em estruturas que já
existem, e é essa a decisão (`D-004`, `D-009`, `D-010`).

## O que a importação escreve

| Onde | O quê | Por quem |
|---|---|---|
| `PerfilVaga`, `ModalidadeConcorrencia`, `RegraNormativa`, `LinhaDoQuadroDeVagas`, `EventoCronograma`, `EtapaAvaliacao`, `CriterioAvaliacao`, `DocumentoExigido`, `SecaoEdital` | o rascunho | `replace_draft` (`editais/application/draft.py:222`), uma chamada |
| `Edital.max_inscricoes_por_candidato` | o limite de inscrições | regra `teto_declarado` (`editais/domain/teto.py:23`), na mesma transação, como o reaproveitamento (`reaproveitamento.py:365-372`) |
| `Edital.revision` | +1 | o `compare_and_swap` de `replace_draft` |
| `RegistroAuditoria` | `ALTERAR_RASCUNHO` (o de `replace_draft`, com `reason` = área) **e** `IMPORTAR_CONFIGURACAO` | `record_event` |
| `IdempotencyRecord` | a reserva da confirmação | `shared/idempotency.reserve` |

A marca de conferência escreve só um `RegistroAuditoria` `CONFERIR_IMPORTACAO`.

## Evento `IMPORTAR_CONFIGURACAO`

`RegistroAuditoria` (`auditoria/models.py:6`), *append-only* por gatilho e privilégio.

| Campo | Valor |
|---|---|
| `operation` | `IMPORTAR_CONFIGURACAO` |
| `permission` | `edital:elaborar` |
| `aggregate_type` / `aggregate_id` | `Edital` / o Edital de destino |
| `previous_revision` / `new_revision` | antes e depois da importação |
| `reason` | `"<arquivo> · gps.edital.configuracao/1 · sha256 <hex>"`, a frase que a trilha exibe |
| `idempotency_key` | a chave da confirmação |
| `detalhe` | o documento abaixo |

### `detalhe` (versão 1)

Formato completo em [contracts/detalhe-da-importacao.md](contracts/detalhe-da-importacao.md).

```text
versao: 1
contrato: "gps.edital.configuracao/1"
arquivo: {nome, sha256, bytes}
fonte: {arquivo, paginas, sha256?, observacao?}        # o que o arquivo declara
produzido_por: {ferramenta, versao?, em?}
origens: {<uuid do objeto>: {tipo, ref, rotulo, pagina, item?, trecho}}
pendencias: [{tipo, assunto, texto, refs, origem}]     # declaradas pelo produtor
nao_importados: [{tipo, ref, rotulo, motivo, origem?}]
derivados: [{tipo, ref, campo, valor, motivo}]
decisoes: [{tipo, ref, rotulo, campo, valor, origem?}] # o que a pessoa decidiu na conferência
avisos: [{codigo, texto}]                              # divergências de identificação e de contagem
extensoes: [<nomes das chaves>]                        # nunca o conteúdo
```

**Nenhum valor normativo** entra no `detalhe`: nem vaga, nem data, nem texto de seção. Os valores
estão no rascunho, que é a fonte única (Princípio II). O `rotulo` é o nome legível do objeto no
momento da importação, para que o painel diga o que era um objeto removido depois.

**Tamanho.** A prova mediu de 11 a 34 KB por edital. O teto teórico, pelos limites do contrato, fica
abaixo de 400 KB.

## Evento `CONFERIR_IMPORTACAO`

| Campo | Valor |
|---|---|
| `operation` | `CONFERIR_IMPORTACAO` |
| `permission` | `edital:elaborar` |
| `aggregate` | o Edital; a revisão não muda |
| `detalhe` | `{"importacao": "<event_id da importação>", "item": "pendencia:<i>" \| "nao_importado:<i>"}` |

## Leituras

- **A importação de um Edital**: o `IMPORTAR_CONFIGURACAO` mais recente, por `aggregate_id`, usando
  o índice `(aggregate_type, aggregate_id, occurred_at)` (`auditoria/models.py:29`).
- **As marcas**: os `CONFERIR_IMPORTACAO` do mesmo Edital cujo `detalhe.importacao` é o evento lido.
- **A origem vigente**: para cada `uuid` de `origens`, o objeto com esse `id` no rascunho atual;
  ausente quer dizer removido depois da importação.

## Estado da conferência (não persistido)

| Elemento | Onde vive | Validade |
|---|---|---|
| O conteúdo do arquivo | campo oculto em base64 | a requisição |
| As decisões | campos do formulário | a requisição |
| O vínculo | assinatura `django.core.signing`, sal `editais.importacao.v1` | 2 horas |

Componentes assinados: `sha256(conteúdo)`, `sha256(decisões canônicas)`, Edital, revisão, sujeito,
escopo, contrato.

## Regras de validação (onde cada uma mora)

| Regra | Camada | Lugar |
|---|---|---|
| Tamanho, UTF-8, chave repetida, profundidade, NaN | leitura | `editais/importacao/leitura.py` |
| Forma, tipos, enumerações, cardinalidades, propriedade desconhecida | leitura | `recursos/esquema.json` |
| `ref` única, alvo existente e do tipo certo, ampla única por Perfil e fora das reservadas | leitura | `leitura.py` |
| Incerto em quantidade, decisões pedidas, não importados, derivados, conversão de tipos | tradução | `editais/importacao/traducao.py` |
| Invariantes do rascunho | domínio | `replace_draft` e os validadores que ele chama |
| Completude para publicar | completude | `validate_for_publication`, por `interface.views._pendencias` |
