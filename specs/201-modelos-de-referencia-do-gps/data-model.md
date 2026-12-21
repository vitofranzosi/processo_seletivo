# Data Model: Modelos de referência do GPS

**Nenhuma tabela nova, nenhuma coluna nova, nenhuma migration.** O modelo de referência mora no
código (D-001); o que é ato — cada aplicação — mora na trilha, como na `188`.

## Modelo de referência (código, `editais/referencia/catalogo.py`)

| Campo | Tipo | Regra |
|---|---|---|
| `chave` | texto, `[a-z0-9-]+` | única no catálogo; nunca reutilizada, nem depois de o modelo ser retirado |
| `nome` | texto, até 120 | o limite do nome da `188` |
| `finalidade` | texto, até 600 | o limite da finalidade da `188` |
| `categoria` | uma de `ModeloDeEdital.Categoria` | a lista fechada da `188` (FR-9005 da `188`) |
| `edital_de_referencia` | texto | "Edital 58/2026 do Cefor/Ifes" |
| `limitacoes` | lista de textos | as conhecidas, mostradas no detalhe |
| `ancora` | identificador de um Evento do conteúdo, e o rótulo da pergunta | FR-10442 |
| `atual` | inteiro | a versão oferecida; `None` quando o modelo foi retirado (FR-10408) |
| `versoes` | mapa `N → Versão` | toda versão lançada, sem exceção |

## Versão do modelo de referência

| Campo | Onde | Regra |
|---|---|---|
| `numero` | catálogo | 1, 2, 3…; nunca reutilizado |
| `lancada_em` | catálogo | data da entrega que a lança |
| `resumo_do_conteudo` | catálogo | `canonical_sha256(arquivo["conteudo"])`; é o que o evento grava |
| `resumo_do_arquivo` | catálogo | SHA-256 dos bytes do arquivo; é o que o guardião confere |
| `revisao_de_dominio` | catálogo | quem (papel e nome), quando e o que foi revisto; obrigatório (FR-10432) |
| `conferencia` | catálogo | cada limitação de 16/12: confirmada, resolvida ou mudou (FR-10440) |
| `conteudo` | `vN.json` | conteúdo canônico com `schemaVersion`; `attachments` vazio |
| `origem_das_secoes` | `vN.json` | por chave de seção, o edital e o item de que foi adaptada |
| `trechos` | `vN.json` | `elemento`, `texto`, `especie` (`instituicao` ou `substituir`), `motivo` |
| `anexos_esperados` | `vN.json` | `rotulo`, `conteudo`, `por_que_nao_vem` |
| `verificacao` | `vN.json` | impedimentos esperados; por Perfil, a forma da ordem, o efeito esperado da simulação e a cláusula |

Formato detalhado em [contracts/arquivo-do-modelo.md](contracts/arquivo-do-modelo.md).

**Ciclo de vida.** `rascunho no repositório → lançada (no registro) → atual → superada` ou `retirada`.
Lançada é imutável: o guardião compara o resumo do arquivo com o registro. Superada e retirada
continuam no repositório e no registro.

## Evento de aplicação (trilha, `RegistroAuditoria`, existente)

| Campo | Valor |
|---|---|
| `operation` | `APLICAR_MODELO_DE_REFERENCIA` (nova) |
| `permission` | `edital:elaborar` |
| `aggregate` | o Edital de destino |
| `reason` | o resumo do conteúdo |
| `detalhe` | `versao`, `origem`, `chave`, `nome`, `versao_do_modelo`, `lancada_em`, `resumo`, `esquema`, `resumo_aplicado`, `edital_de_referencia`, `ancora{evento, data}`, `revisar[]` (research T-007, T-014) |

## Idempotência (`IdempotencyRecord`, existente)

`operation = "edital:aplicar-modelo-de-referencia:<edital>"`, `payload = {"chave", "ancora"}`. A
versão **não** entra, pela razão da `188`: a chave identifica o pedido, e a repetição devolve o
Edital mesmo que uma entrega tenha trocado a versão no intervalo.

## O que muda em estruturas existentes

- `editais/domain/modelos.py`: `CATEGORIAS_A_REVISAR` ganha `("trechos", "Trechos do edital de
  referência", "conteudo")`.
- `editais/application/reaproveitamento.py`: `copiar_conteudo` extraído de `copiar_versao`, sem
  mudança de comportamento.
- `publicacoes/domain/elevacao.py`: `elevar` ganha o limite `ate=`, com o padrão de hoje (T-014).
