# Data Model: Modelos de etapa e mapa do certame (199)

Uma entidade nova, só de rascunho; nada muda nas entidades do conteúdo normativo. O catálogo dos
modelos e o mapa não se gravam.

## ContextoDosModelosDeEtapa (novo · `editais`)

O que a `Q-COMP-2` decidiu guardar: o mínimo para preservar o contexto e as confirmações pendentes.

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | identidade |
| `edital` | `OneToOne(Edital)`, `CASCADE` | um registro por Edital; nasce na primeira gravação do passo Etapas com Etapa de modelo |
| `etapas` | JSON | `{"<id da Etapa>": {"modelo": "<chave>", "confirmadas": {"<campo>": "<contexto>"}}}` |
| `atualizado_em` | datetime | a última regravação |

- **Chave do JSON**: a identidade da Etapa, estável entre gravações. Sem chave estrangeira para
  `EtapaAvaliacao`, porque `replace_draft` recria as Etapas a cada gravação de qualquer passo (R-003).
- **`modelo`**: uma das seis chaves do catálogo (`entrevista`, `heteroidentificacao`,
  `analise_documental`, `analise_de_titulos`, `prova_objetiva`, `prova_didatica`). "Em branco" não
  grava nada.
- **`campo`**: `eliminatory`, `unfavorableOutcomeEffect` ou `absenceEffect` (FR-10111).
- **`contexto`**: a cadeia de R-004 no instante da confirmação.
- **Regravação**: a gravação do passo Etapas substitui o JSON inteiro pelas Etapas do formulário; a
  Etapa removida sai do JSON. As gravações dos outros passos não o tocam.
- **Fora do conteúdo**: não entra em `edital_snapshot`, no resumo canônico, na `RevisaoEdital`, na
  versão publicada, no PDF nem na API do rascunho (FR-10141).
- **Escrita**: só por quem tem `edital:elaborar`, com o Edital em elaboração e o Processo aceitando
  mudança — as mesmas condições de `replace_draft`, na mesma transação.
- **Não é append-only** e não conta no `M` do `provisionar_papeis`; não tem gatilho. Não é dado
  normativo: é o estado da composição, como o próprio rascunho relacional que `replace_draft`
  substitui.

## Catálogo dos modelos (código, não banco · `editais/domain/modelos_de_etapa.py`)

Cada modelo: `chave`, `nome` (o da escolha), `descricao` (uma linha), `valores` (dicionário no
formato de `ler_etapas`, os *sugeridos*), `a_completar` (campos) e `a_confirmar` (decisões que nascem
sem resposta). Os valores são os da *Tabela dos modelos* da spec. "Em branco" é a ausência de
modelo.

## Decisão crítica e contexto (derivados)

- **Visível**: `eliminatory` na forma pontuada; os dois efeitos com alcance restrito e caráter
  eliminatório.
- **Contexto** (`contexto(etapa, campo)`): `PONTUADA` para `eliminatory`; `"<forma>|R:<códigos
  ordenados>"` para os efeitos.
- **Pendente** (`pendentes(etapa, registro)`): visível e não confirmada no contexto atual; mais
  `eliminatory` respondido "Sim" sem nota mínima.

## Estado do campo no cartão (derivado, não gravado)

| Estado | Regra |
|---|---|
| *sugerido* | a Etapa tem modelo, e o valor do campo é o valor sugerido pelo modelo |
| *a completar* | a Etapa tem modelo, e o campo de `a_completar` está vazio (Evento, Modalidades do alcance restrito, Eventos das publicações próprias) |
| *a confirmar* | a decisão está em `pendentes` |

## Mapa do certame (derivado, não gravado)

`Mapa` por Perfil → lista de `Ponto`:

| Campo | De onde |
|---|---|
| `tipo` | `inscricao`, `etapa`, `marco`, `conducao` |
| `titulo`, `datas` | nome da Etapa/marco; Evento vinculado |
| `resumo` | campos da Etapa (forma, rótulos, caráter, alcance, peso, deliberação, efeitos) ou do marco (ordem, corte, Etapa alimentada) |
| `participa`, `prossegue`, `candidato_ve` | as três colunas, em frases compostas da configuração (FR-10129) |
| `passagem` | `elimina`, `move entre listas`, `corte`, ou nada |
| `publicacoes` | lista de `{tipo, nome, data}` com os seis tipos da FR-10132 |
| `avisos` | as pendências de `_pendencias` cujo caminho cai no ponto |
| `a_confirmar` | as decisões pendentes da Etapa (FR-10144) |

## Mudanças de leitura em código existente (sem mudança de entidade)

- `ler_etapas`: lê `etapa-N-modelo`, `etapa-N-eliminaResposta` e os `etapa-N-contexto-<campo>`;
  distingue ausência de presença vazia nos efeitos (R-007); lê o "Novo Evento" do Evento da Etapa.
- `com_eventos_da_publicacao_propria`: cria também o Evento da execução (R-009).
- `submit_edital`: soma os achados de confirmação aos bloqueantes (R-008).
