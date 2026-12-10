# Contrato do arquivo — `gps.edital.configuracao/1`

**O esquema é um arquivo só**:
[`backend/processo_seletivo/editais/importacao/recursos/esquema.json`](../../../backend/processo_seletivo/editais/importacao/recursos/esquema.json)
(JSON Schema 2020-12). É o mesmo que o GPS usa para validar e o mesmo que vai no pacote da *skill*
(FR-8503, FR-8553). Este documento explica as regras que o esquema não expressa e a política de
versão.

## Coleções

| Coleção | Obrigatória | Cardinalidade | Vira no GPS |
|---|---|---|---|
| `identificacao` | sim | 1 | só conferência |
| `limite_de_inscricoes_por_candidato` | não | 0..1 | `Edital.max_inscricoes_por_candidato` |
| `perfis` | sim | 1..300 | Perfis, Modalidades (até 20 por Perfil), Regra Normativa, quadro |
| `cronograma` | sim (pode ser vazia) | 0..200 | Eventos |
| `etapas` | não | 0..30, até 60 critérios cada | Etapas e barema |
| `documentos` | não | 0..300 | Documentos exigidos |
| `secoes` | não | 0..100 | Seções textuais do catálogo |
| `pendencias` | sim (pode ser vazia) | 0..300 | só o painel |
| `contagens` | não | — | só avisos da conferência |
| `extensoes` | não | até 50 chaves | ignoradas; listadas |

## Regras que o esquema não expressa (camada de leitura)

1. **`ref` única no arquivo inteiro**, em todas as coleções e sub-coleções.
2. **Alvo existente e do tipo certo**: o quadro aponta Modalidade do mesmo Perfil, a Etapa aponta
   Evento, o critério aponta documento, o documento aponta Perfil e as pendências apontam qualquer
   `ref`.
3. **Ampla concorrência**: no máximo uma Modalidade com `ampla_concorrencia: true` por Perfil, e ela
   não aparece em `quadro_de_vagas.reservadas`.
4. **Chave repetida** num objeto JSON e **NaN/Infinity** são recusados.
5. **Tamanho** até 1 MiB e **profundidade** até 32, configuráveis.

## Ausente, incerto e não se aplica

| Campo | Aceita | O que o GPS faz |
|---|---|---|
| `vagas_imediatas`, quantidades do quadro | número · incerto | incerto **impede** a importação: corrija o arquivo |
| `cadastro_de_reserva` | tipo · ausente · incerto | ausente/incerto → **decisão** da conferência |
| `etapa.forma`, `eliminatoria`, `classificatoria` | valor · ausente · incerto | ausente/incerto → **decisão** |
| `instante.hora` | `HH:MM` · ausente | ausente → **decisão**, ou não importar o Evento |
| `instante` inteiro | data+hora · incerto | incerto → Evento **não importado** |
| `regra_normativa.data_do_fundamento` | data · (omitida) | omitida → **decisão** opcional; em branco, Regra não importada |
| `regra_normativa.percentual` | número · ausente · incerto · não se aplica | número e não se aplica importam; ausente/incerto → Regra **não importada** |
| `criterio.pontuacao_maxima` | número · incerto | incerto → barema da Etapa **não importado** |
| `documento.obrigatorio` | sim/não · incerto | incerto → documento **não importado** |
| `limite_de_inscricoes_por_candidato` | valor · ausente · incerto | ausente/incerto → não importado (o campo continua vazio, que é "sem limite declarado") |
| `identificacao.numero`, `ano` | valor · ausente · incerto | só conferência |

## Política de versão

- A versão está em `contrato`. **`gps.edital.configuracao/1`** é a única aceita nesta entrega.
- **Acréscimo compatível** (campo opcional novo, valor novo numa enumeração aberta pelo GPS): mesma
  versão maior. O GPS passa a aceitar o campo; arquivo antigo continua válido.
- **Mudança incompatível** (campo obrigatório novo, significado mudado, campo removido): nova versão
  maior, `gps.edital.configuracao/2`. O GPS que conhece a 2 decide quanto tempo aceita a 1.
- Propriedade desconhecida fora de `extensoes` é recusada, inclusive numa versão aceita: aceitar e
  descartar faria parecer que o conteúdo foi guardado (o mesmo princípio de
  `EditalDraftSerializer.validate`).
- O contrato é **independente** de `SCHEMA_VERSION` do conteúdo canônico: uma versão canônica nova só
  muda o contrato se mudar o que se importa, e então pelo tradutor, não pelo arquivo.

## Mensagens de recusa

Toda recusa diz:
- **o que**: em linguagem de quem compõe;
- **onde**: a `ref` e o nome legível; na forma, o caminho no arquivo;
- **como sair**: corrigir o arquivo, ou decidir na conferência.

Exemplos, que são os textos dos testes:

| Camada | Exemplo |
|---|---|
| leitura | "O arquivo passa de 1 MiB. Divida o edital ou retire as seções de texto mais longas." |
| leitura | "O arquivo usa a versão gps.edital.configuracao/2 do formato; este GPS lê a versão gps.edital.configuracao/1." |
| leitura | "Em perfis › 3 › quadro_de_vagas › reservadas › 0: a referência «vit-ppiq» não existe neste arquivo." |
| tradução | "O Perfil «Polo Vitória» (polo-vitoria) tem vagas imediatas incertas: o Quadro 1 diz 20 e o item 3.1 diz 25. Corrija o arquivo." |
| domínio | "O Evento «Inscrição com envio de documentos» (ev-02): o início não pode ser posterior ao término." |
