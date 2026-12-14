# Formato do `detalhe` do evento `IMPORTAR_CONFIGURACAO` (versão 1)

Campo `RegistroAuditoria.detalhe` (JSON). É escrito uma vez, pelo comando de importação, e lido pelo
painel da importação. **Não contém valor normativo** (Princípio II): o rascunho é a fonte.

```json
{
  "versao": 1,
  "contrato": "gps.edital.configuracao/1",
  "arquivo": { "nome": "edital-28-2026.json", "sha256": "…64 hex…", "bytes": 105975 },
  "fonte": { "arquivo": "edital-28-2026.pdf", "paginas": 23 },
  "produzido_por": { "ferramenta": "skill-gps-edital", "versao": "1.0.0" },
  "origens": {
    "6f1c…": { "tipo": "perfil", "ref": "piuma", "rotulo": "Polo Piúma", "pagina": 4, "item": "Quadro 2", "trecho": "POLO PIÚMA | 28 | 2 | 10 | 40" }
  },
  "pendencias": [
    { "tipo": "divergencia_na_fonte", "assunto": "cronograma", "texto": "…", "refs": ["ev-02"], "origem": { "pagina": 16, "trecho": "…" } }
  ],
  "nao_importados": [
    { "tipo": "documento", "ref": "doc-militar", "rotulo": "Certificado de Alistamento Militar", "motivo": "condicao_nao_representavel", "texto": "…", "origem": { "pagina": 8, "trecho": "…" } }
  ],
  "derivados": [
    { "tipo": "perfil", "ref": "piuma", "campo": "codigo", "valor": "P04", "motivo": "o edital não dá código ao Perfil" }
  ],
  "decisoes": [
    { "tipo": "evento", "ref": "ev-01", "rotulo": "Publicação do Edital", "campo": "hora_inicio", "valor": "10:00" }
  ],
  "avisos": [
    { "codigo": "identificacao_divergente", "texto": "O arquivo é do Edital 28/2026; este é o 29/2026." }
  ],
  "extensoes": ["meu_sistema"]
}
```

## Códigos de `nao_importados[].motivo`

| Código | Quando |
|---|---|
| `condicao_nao_representavel` | documento com condição onde o domínio não a admite |
| `obrigatoriedade_incerta` | documento com `obrigatorio` incerto |
| `percentual_nao_declarado` | Regra Normativa com percentual ausente ou incerto |
| `data_do_fundamento_nao_informada` | Regra Normativa sem data, e a pessoa deixou em branco |
| `instante_incerto` | Evento com início ou término incerto |
| `evento_nao_importado_por_decisao` | Evento sem hora que a pessoa decidiu não importar |
| `barema_com_pontuacao_incerta` | algum critério da Etapa com pontuação incerta |
| `limite_incerto` | limite de inscrições incerto |
| `referencia_a_nao_importado` | Etapa sem o Evento, ou critério sem o documento, porque o alvo não foi importado: o objeto vai, sem a ligação |

## Códigos de `avisos[].codigo`

| Código | Quando |
|---|---|
| `identificacao_divergente` | número, ano ou título do arquivo diferente do Edital |
| `contagem_divergente` | contagem anunciada diferente da extraída |
| `quadro_nao_fecha` | soma do quadro diferente das vagas imediatas do Perfil |
| `limite_do_cadastro_declarado` | o edital limita o cadastro de reserva; no GPS o número vem do corte |
| `pagina_alem_do_total` | origem que aponta página além de `fonte.paginas` |
| `extensoes_ignoradas` | o arquivo traz `extensoes` |
