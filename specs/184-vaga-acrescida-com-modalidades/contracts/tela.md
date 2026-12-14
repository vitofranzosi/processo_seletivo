# Contrato: a tela (incremento A)

Tudo na ocupação do marco (`/gestao/editais/<id>/marcos/<marco>/ocupacao/`), CSP sem inline, padrão
POST-redirect-GET, conferência antes de todo ato.

## Bloco "Sequência de convocação" (Perfil com Modalidade e reserva)

- **Sem sequência**: a frase da recusa (UX-1083) e o botão *"Transcrever a sequência do Edital"*.
- **Com sequência**: as posições em ordem, por extenso, as consumidas com o acréscimo que as
  consumiu, a próxima livre destacada (UX-1080); fundamento, autor e instante; a regra de fim; a
  reversão transcrita, se houver; *"Substituir a sequência"*.
- **Convocação externa declarada e história pendente**: aviso e *"Registrar que a história está completa"*.

Rotas:

| Rota | Método | O que faz |
|---|---|---|
| `…/ocupacao/sequencia/` | GET | formulário da transcrição |
| `…/ocupacao/sequencia/` | POST sem `confirmar` | conferência: a sequência lida, posição a posição |
| `…/ocupacao/sequencia/` | POST com `confirmar=1` | o ato |
| `…/ocupacao/historia/` | POST | conferência e ato da história registrada |
| `…/ocupacao/acrescimo-no-perfil/` | POST | conferência e ato do acréscimo do Perfil |
| `…/ocupacao/desfazer-lote/` | POST | conferência e ato do desfazimento do lote |
| `…/convocacao/chamada-externa/` | GET/POST | formulário, conferência e ato da chamada externa |

## A conferência do acréscimo do Perfil (UX-1081)

Uma linha por vaga: *"3ª posição → PPIQ: Maria S., 1ª da ordem da PPIQ"*; *"2ª posição → PcD: a ordem
da PcD não alcança ninguém para esta vaga. O Perfil declara a reversão …"* ou *"… não declara destino:
a vaga fica faltando na PcD. A passagem à posição seguinte depende de decisão institucional ainda não
tomada."* Conflito D-007: a lista de pessoas e recortes, com *"chamada pendente"* ou *"ocupação
confirmada"*, e o botão de confirmar **ausente**. Botões com número (UX-1082): *"Acrescentar 5
vagas"*, *"Desfazer 1 vaga"*, *"Registrar a sequência de 5 posições"*.

## A chamada externa

Campos: pessoa (da ordem do recorte), fundamento, data do ato original, documento comprobatório,
vencimento opcional. A conferência repete os três dados e diz que nada será enviado ao candidato.
