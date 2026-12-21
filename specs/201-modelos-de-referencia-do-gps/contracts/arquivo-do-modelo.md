# Contrato do arquivo de uma versão — 201

`backend/processo_seletivo/editais/referencia/modelos/<chave>/v<N>.json`, UTF-8, gravado pelo roteiro
de geração (research T-012) com chaves ordenadas e indentação de 2, para o diff do PR ser legível.

```json
{
  "conteudo": {
    "schemaVersion": 29,
    "profiles": ["…"],
    "schedule": ["… cada Evento com id, startAt e endAt absolutos …"],
    "stages": ["…"],
    "sections": ["…"],
    "documentRequirements": ["… sem attachmentId …"],
    "attachments": [],
    "drawMethod": {},
    "…": "o restante de edital_snapshot"
  },
  "origem_das_secoes": {
    "<chave da seção>": "Adaptado do Edital 58/2026 do Cefor/Ifes, item 6"
  },
  "trechos": [
    {"elemento": "sections/key=informacoes-gerais/content", "texto": "cefor.ifes.edu.br",
     "especie": "substituir", "motivo": "endereço da página do Cefor"},
    {"elemento": "profiles/code=MED/name", "texto": "Formação de Mediadores Pedagógicos para EaD",
     "especie": "substituir", "motivo": "curso do Cefor"},
    {"elemento": "profiles/code=MED/competitionModalities/code=PPI/normativeRule/foundation",
     "texto": "Resolução do Conselho Superior do Ifes", "especie": "instituicao",
     "motivo": "vale para toda Unidade do Ifes"}
  ],
  "anexos_esperados": [
    {"rotulo": "ANEXO III", "conteudo": "Termo de consentimento para tratamento de dados pessoais",
     "por_que_nao_vem": "nomeia o controlador, que é da Unidade"}
  ],
  "verificacao": {
    "impedimentos_esperados": ["<código do achado>"],
    "perfis": {
      "<code do Perfil>": {
        "forma": "SORTEIO",
        "efeito": "ordem pelo sorteio; até <alvo> + <excedente> dentro do corte",
        "clausula": "itens 6.3 e 6.10"
      },
      "<code de outro Perfil>": {
        "forma": "PONTUACAO",
        "notas": {"…": "notas fictícias por candidato e Etapa"},
        "ordem_esperada": ["…"],
        "dentro_do_corte": ["…"],
        "clausula": "itens 9.1 e 9.3"
      }
    }
  }
}
```

**Os caminhos de `elemento`** usam as chaves do conteúdo canônico (`competitionModalities`, e não
"modalidades"), e `campo=valor` escolhe o item de uma lista. `schedule` é a própria lista de Eventos
— a primeira redação deste contrato a desenhava como `schedule.events`, que o conteúdo canônico não
tem (corrigido na implementação, em 21/12).

## Regras que o guardião confere (FR-10403, FR-10406, FR-10432, FR-10452)

1. O SHA-256 dos bytes do arquivo é o `resumo_do_arquivo` registrado para `<chave>`, versão `N`.
2. `canonical_sha256(conteudo)` é o `resumo_do_conteudo` registrado.
3. `conteudo.attachments` é vazio, e nenhum `documentRequirements[].attachmentId` é declarado.
4. O Evento da âncora existe em `conteudo.schedule`.
5. Toda seção de `conteudo.sections` tem entrada não vazia em `origem_das_secoes`; `trechos` está
   declarado (a lista vazia vale), cada trecho com `especie` em `instituicao` ou `substituir`, e o
   `texto` de cada trecho está no `elemento` que ele aponta.
9. Todo rótulo de anexo citado no texto do conteúdo ("ANEXO II", "Anexo II") é o `rotulo` de um
   anexo esperado (FR-10457). O texto é o da FR-10448: as seções e também os nomes e as descrições
   de Perfis, Modalidades, Eventos, Etapas e documentos exigidos — o 58/2026 cita o Anexo II no nome
   de um documento. O fundamento da Regra Normativa fica de fora, porque cita outro ato por natureza.
10. Todo Perfil com marco tem entrada em `verificacao.perfis`, e cada entrada tem `clausula`
   (FR-10459).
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
