# `GET /gestao/central-de-captacao/dados`

Leitura da tela, e não contrato com outro sistema: muda junto com a página. Parâmetro opcional: `editais=28/2026,58/2026`,
que restringe e nunca amplia o que quem consulta alcança.

- `200` com o retrato, `Cache-Control: no-store`.
- `403` sem a permissão nem a chave, com o corpo `{"erro": "sem_acesso"}`. A tela se recarrega, e a página decide o que mostrar.
- `404` com a central desligada.

A unidade é a da pessoa ou a do link da televisão (`234`).

```json
{
  "versao": "3f9a1c0b7d21",
  "lido_em": "2027-04-20T14:32:10-03:00",
  "inscricoes_por_vaga_desejadas": 4,
  "nao_encontrados": [],
  "totais": {
    "abertas": 1, "suspensas": 0, "selecoes": 1, "selecoes_com_municipio": 1,
    "inscricoes": 612, "hoje": 41, "vagas": 280, "elegiveis": 612, "cadastro_de_reserva": true,
    "territorio": { "omitido": false, "municipios_alcancados": 44, "alcancados_no_es": 40,
                    "municipios": [{ "codigo": "3205002", "nome": "Serra", "uf": "ES", "inscricoes": 34 }],
                    "outras_localidades": 47, "fora_do_brasil": 2, "prefere_nao_informar": 31, "nao_identificado": 0 }
  },
  "selecoes": [
    {
      "id": "…", "numero": "28", "ano": 2026, "titulo": "…", "unidade": "Cefor",
      "periodo": { "estado": "aberto", "inicio": "…", "fim": "…" },
      "inscricoes": 612, "hoje": 41, "vagas": 280, "elegiveis": 612, "cadastro_de_reserva": true,
      "por_dia": [{ "dia": "2027-04-19", "saldo": 571 }],
      "por_hora": [{ "hora": 14, "saldo": 6 }],
      "territorio": null,
      "ofertas": [{ "id": "…", "codigo": "P01", "nome": "Polo Iúna", "localidade": "", "inscricoes": 61 }]
    }
  ]
}
```

- `elegiveis`: inscrições em ofertas com vaga imediata, o numerador da razão.
- `por_dia`: o saldo acumulado ao fim de cada dia com movimento. `por_hora`: a variação em cada hora de hoje.
- `territorio`: `null` quando o Edital não pergunta; `{"omitido": true}` quando pergunta e há gente de menos para mostrar.
- A oferta tem os mesmos números da seleção, no recorte dela.
- `versao`: muda quando a página muda, e a tela se recarrega.
