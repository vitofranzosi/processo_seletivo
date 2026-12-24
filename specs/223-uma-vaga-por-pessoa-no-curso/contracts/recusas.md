# Contrato: as recusas (223)

| Código | HTTP | Quando | Onde |
|---|---|---|---|
| `chamada_em_outro_recorte` | 409 | convocação nova de quem tem convocação em aberto ou aceite por outra lista do Perfil | `convocar`, o gesto dos titulares, a conferência e a chamada externa |
| `aceite_em_outra_lista` | 409 | aceite ou regularização de quem já tem um em outra lista do Perfil | `desfechar`, e a nota do formulário |

`chamada_em_outro_recorte` já existia na chamada externa da `184`. Ela é conferida depois da renúncia à espera e da desistência do
curso, e antes da ordem e do déficit. `precedencia_na_ordem` mantém o código e nomeia quem está impedido à frente.

A prévia dos titulares ganha o motivo de parada `outra_lista`, com a frase em `detalhe`.
