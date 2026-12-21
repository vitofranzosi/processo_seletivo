# Contrato do arquivo de uma versão — 201

`backend/processo_seletivo/editais/referencia/modelos/<chave>/v<N>.json`, UTF-8, gravado pelo roteiro
de geração (research T-012) com chaves ordenadas e indentação de 2, para o diff do PR ser legível.

```json
{
  "conteudo": {
    "schemaVersion": 29,
    "profiles": ["…"],
    "schedule": {"events": ["… cada Evento com id, startAt e endAt absolutos …"]},
    "stages": ["…"],
    "sections": ["…"],
    "documentRequirements": ["… sem attachmentId …"],
    "attachments": [],
    "drawMethod": {},
    "…": "o restante de edital_snapshot"
  },
  "secoes": {
    "<chave da seção>": {
      "origem": "Adaptado do Edital 58/2026 do Cefor/Ifes, item 6",
      "trechos": [
        {"texto": "cefor.ifes.edu.br", "motivo": "endereço do Cefor"},
        {"texto": "de 10 a 20 de março", "motivo": "data do edital de referência; não se desloca com a âncora"}
      ]
    }
  },
  "verificacao": {
    "impedimentos_esperados": ["<código do achado>"],
    "perfis": {
      "<code do Perfil>": {
        "forma": "SORTEIO",
        "efeito": "ordem pelo sorteio; até <alvo> + <excedente> dentro do corte"
      },
      "<code de outro Perfil>": {
        "forma": "PONTUACAO",
        "notas": {"…": "notas fictícias por candidato e Etapa"},
        "ordem_esperada": ["…"],
        "dentro_do_corte": ["…"]
      }
    }
  }
}
```

## Regras que o guardião confere (FR-10403, FR-10406, FR-10432, FR-10452)

1. O SHA-256 dos bytes do arquivo é o `resumo_do_arquivo` registrado para `<chave>`, versão `N`.
2. `canonical_sha256(conteudo)` é o `resumo_do_conteudo` registrado.
3. `conteudo.attachments` é vazio, e nenhum `documentRequirements[].attachmentId` é declarado.
4. O Evento da âncora existe em `conteudo.schedule.events`.
5. Toda seção de `conteudo.sections` tem entrada em `secoes`, com `origem` não vazia e `trechos`
   declarado (a lista vazia vale).
6. Toda versão no registro tem arquivo, e todo arquivo tem versão no registro.
7. A versão tem `revisao_de_dominio` preenchida no catálogo.
8. `conteudo` não traz extração de sorteio, identificação de Edital, Unidade, comissão, autoridade
   nem agenda (FR-10407).

O guardião confere a **forma**. O que o texto diz, se a lista de trechos está completa e se o efeito
esperado é o certo para o certame são da revisão de domínio (FR-10433).

## Evolução

- Mudar qualquer byte de uma versão lançada é lançar `v<N+1>.json` e registrá-la; a anterior fica.
- O arquivo não se regrava no esquema novo quando a `SCHEMA_VERSION` sobe: `elevar` o lê. Regravar
  é versão nova, revista.
- Retirar um modelo é tirar `atual` do catálogo; arquivos e registro ficam.
