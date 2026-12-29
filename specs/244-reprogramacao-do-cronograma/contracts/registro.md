# Contrato — os registros na trilha

Duas operações de `RegistroAuditoria`, append-only como toda a trilha.

## `REPROGRAMAR_CRONOGRAMA` (1A)

Uma linha por gravação, na mesma transação do `ALTERAR_RASCUNHO` (FR-14625, FR-14626).

| Campo | Valor |
|---|---|
| `aggregate_type`, `aggregate_id` | `Edital`, o Edital |
| `permission` | `edital:elaborar` |
| `reason` | frase legível: "Cronograma reprogramado — inscrições de 01/12/2025 para 01/03/2027" |
| `detalhe` | abaixo |

```json
{
  "versao": 1,
  "partida": {"evento": "<uuid>", "descricao": "Inscrição com envio de documentos",
              "de": "2025-12-01", "corrigida": null, "para": "2027-03-01"},
  "eventos": [
    {"id": "<uuid>", "inicio": ["2025-12-01", "2027-03-01"], "termino": ["2026-01-11", "2027-04-11"], "a_mao": false}
  ]
}
```

- Só datas. A hora não muda (FR-14613).
- `eventos` traz todos, também os que ficaram na mesma data: a 1B lê as datas de antes daqui.
- `termino` é `null` no Evento pontual. `corrigida` é a data que a pessoa informou no lugar da suspeita.

## `IMPORTAR_CONFIGURACAO` (existente)

*Postergado em 29/12.* O `detalhe` ganharia `"datas": "manter"` ou `"reprogramar"` (FR-14604). A ausência, em importação anterior, é "manter".

## `CONFERIR_TEXTO_DA_EDICAO` (1B, postergada)

| Campo | Valor |
|---|---|
| `reason` | o trecho, até 200 caracteres |
| `detalhe` | `{"versao": 1, "lugar": "<caminho no conteúdo>", "resumo": "<sha256 do trecho>"}` |

A marca vale enquanto o lugar tiver um trecho com aquele resumo (FR-14636). Marcar duas vezes não grava duas linhas para a mesma pessoa.
