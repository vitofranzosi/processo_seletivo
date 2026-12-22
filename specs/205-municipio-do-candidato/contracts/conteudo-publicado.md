# Contrato: a escolha no conteúdo publicado

*A versão é a próxima livre na integração (R-002).*

```json
"requestsResidenceMunicipality": true
```

| Aspecto | Regra |
|---|---|
| Presença | Sempre presente, `true` ou `false` |
| Ausência nas versões anteriores | Elevada para `false` |
| Retificação | Não retificável, com razão escrita no contrato de mutabilidade |
| Publicação | Outro tipo de valor é impeditivo `restricao_violada` |
| Reaproveitamento e Modelos de Edital | Copiada pela função que copia o limite e o Requerimento |
| Assistente do Edital | Nenhuma pergunta fixa trata dela; a frase publicada entra na fonte da pergunta livre |
| Revisão | Uma linha, "Município e estado do candidato": "Solicitados na inscrição", "Solicitados no Requerimento de Matrícula" ou "Não solicitados" |

## Onde se pergunta

| `requestsResidenceMunicipality` | `matriculationRequest.moment` | Onde |
|---|---|---|
| `false` | qualquer | nenhum lugar |
| `true` | `AT_ENROLLMENT` | Requerimento de Matrícula |
| `true` | `AT_CALL` ou nulo | Sua inscrição |

## Frase no PDF, na seção da inscrição

- **Na inscrição**: "No ato da inscrição, a pessoa informa o município e o estado em que reside, ou
  declara que prefere não informar. A informação destina-se a conhecer a distribuição geográfica dos
  inscritos e não interfere na classificação."
- **No Requerimento**: "O município e o estado informados no Requerimento de Matrícula destinam-se também a
  conhecer a distribuição geográfica dos inscritos e não interferem na classificação."
- **Não solicitado**: nenhuma frase.
