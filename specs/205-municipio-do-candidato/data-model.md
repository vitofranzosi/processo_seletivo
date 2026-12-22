# Data Model: Município do candidato na inscrição

## `Edital` (`processos`)

| Coluna | Tipo | Regra |
|---|---|---|
| `solicita_municipio` | booleano, padrão `False` | Muda só em elaboração, pelo comando próprio (R-003) |

Migration `processos/0007`. Os Editais existentes recebem `False`.

## `Inscricao` (`inscricoes`)

| Coluna | Tipo | Regra |
|---|---|---|
| `residencia_especie` | texto, padrão `""` | `""`, `MUNICIPIO`, `EXTERIOR`, `NAO_INFORMADA` |
| `residencia_codigo_ibge` | texto de 7, padrão `""` | Só com `MUNICIPIO` |
| `residencia_municipio` | texto de 120, padrão `""` | Nome oficial, só com `MUNICIPIO` |
| `residencia_uf` | texto de 2, padrão `""` | Só com `MUNICIPIO` |

- Restrição `ck_inscricao_residencia`: `MUNICIPIO` exige os três preenchidos; as outras espécies exigem os três
  vazios.
- Migration `inscricoes/0012`. As inscrições existentes recebem `""`: não perguntado.
- A migration acrescenta colunas com padrão constante. Não reescreve inscrição enviada nem dispara o gatilho.
- Nenhuma tabela nova. O número de tabelas append-only não muda.

| Momento | O que acontece |
|---|---|
| Criação do rascunho | Recebe a declaração mais recente da pessoa, se o Edital pergunta na inscrição (R-007) |
| Rascunho | Muda por `gravar_dados`; pode ficar vazia |
| Envio | Exigida quando o Edital pergunta na inscrição |
| Enviada ou cancelada | Imutável |

## `RequerimentoDeMatricula` (`requerimentos`)

Nenhuma coluna nova. Muda só o valor inicial do rascunho novo:

| Declaração mais recente | Município e estado | Resto do endereço |
|---|---|---|
| Requerimento anterior | do anterior | do anterior |
| Inscrição, mesmo município do anterior | do anterior | do anterior |
| Inscrição, município diferente ou sem anterior | da inscrição | em branco |
| Inscrição "Moro fora do Brasil" ou "Prefiro não informar" | como hoje | como hoje |

"Mesmo município" compara estado e nome normalizado.

## Conteúdo publicado

`requestsResidenceMunicipality: boolean`, na raiz. Ver
[contracts/conteudo-publicado.md](contracts/conteudo-publicado.md).

## Lista de municípios

```json
{"estados": [{"uf": "ES", "nome": "Espírito Santo", "municipios": [["3205002", "Serra"]]}]}
```

27 estados e 5.571 municípios. Dentro de cada estado, os nomes normalizados são únicos, e um teste confere.

## Leitura do relatório

| Peça | Conteúdo |
|---|---|
| Linha | rótulo, inscrições, percentual |
| Distribuição | linhas, total, nota, motivo da omissão |
| Seção | distribuição geral, distribuição por oferta (nome, local), oferta escolhida |

Ordem: localidades nomeadas, da maior para a menor; "Outras localidades"; "Prefere não informar"; "Não
identificado". "Fora do Brasil" é uma localidade.
